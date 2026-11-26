"""Furo: a caixa da parte transparente de um PNG de moldura, em px do card.

A moldura da marca é um arquivo com um furo por onde a foto aparece, posto num `desenho` do tamanho do card.
Pra pôr a foto atrás dela é preciso saber onde o furo cai. `medir` acha a maior região transparente do
arquivo e a devolve em px do card, como ela fica com o arquivo desenhado em 0, 0, 1080 x 1350 (inteiro e
centrado na caixa, do jeito que o `desenho` desenha). Furo orgânico não é retângulo: junto com a caixa vem a
largura dele em três alturas.
"""

import os

from PIL import Image

from motor import dentro, geometria
from motor.foto import ErroFoto

ALFA_DO_FURO = 16                 # alfa (0 a 255) abaixo do qual o pixel é furo
ALTURAS = ((0.25, "a um quarto da altura"), (0.5, "no meio"), (0.75, "a três quartos da altura"))


def _arquivo_do_projeto(pasta_prj, arquivo):
    """(caminho, caminho relativo ao projeto) de um arquivo que está dentro da pasta do projeto.

    `arquivo` pode ser relativo ao projeto (`marca/elementos/moldura.png`), relativo à pasta atual ou inteiro.
    O que resolve pra fora do projeto, por `..` ou por atalho, é recusado."""
    candidatos = [arquivo] if os.path.isabs(arquivo) else [os.path.join(pasta_prj, arquivo), arquivo]
    for caminho in candidatos:
        if not os.path.isfile(caminho):
            continue
        if not dentro(caminho, pasta_prj):
            raise ErroFoto("%s fica fora da pasta do projeto: o furo só é medido em arquivo de dentro dela "
                           "(os elementos da marca ficam em marca/elementos/)" % arquivo)
        rel = os.path.relpath(os.path.realpath(caminho), os.path.realpath(pasta_prj))
        return caminho, rel.replace(os.sep, "/")
    raise ErroFoto("não achei %s no projeto (use o caminho a partir da pasta dele, como marca/elementos/moldura.png)"
                   % arquivo)


def _transparente(caminho, nome):
    """Matriz (alto x largo) de verdadeiro onde o pixel é furo; ErroFoto se o arquivo não abre ou não tem furo."""
    import numpy as np
    try:
        with Image.open(caminho) as im:
            im.load()
            tem_alfa = im.mode in ("RGBA", "LA", "PA") or "transparency" in im.info
            alfa = np.asarray(im.convert("RGBA").getchannel("A")) if tem_alfa else None
    except (OSError, ValueError, Image.DecompressionBombError):
        raise ErroFoto("não consegui abrir %s como imagem: o furo é medido num PNG com parte transparente" % nome)
    if alfa is None or not (alfa < ALFA_DO_FURO).any():
        raise ErroFoto("%s não tem parte transparente, então não tem furo pra medir: a moldura é um PNG com o "
                       "furo transparente" % nome)
    return alfa < ALFA_DO_FURO


def _trechos(linha):
    """[(x0, x1)] dos trechos seguidos de verdadeiro numa linha (x1 fica fora do trecho)."""
    import numpy as np
    bordas = np.diff(np.concatenate(([0], linha.astype("int8"), [0])))
    return list(zip(np.flatnonzero(bordas == 1).tolist(), np.flatnonzero(bordas == -1).tolist()))


def _maior_regiao(furo):
    """A maior região ligada (pelos lados, não pela quina) de verdadeiro em `furo`.

    Devolve ((x0, y0, x1, y1), trechos por linha): a caixa em px da imagem (x1 e y1 ficam fora) e, pra cada
    linha da imagem, os trechos (x0, x1) dessa região. Varre a imagem linha a linha juntando cada trecho aos
    que encostam nele na linha de cima, o que custa pouco mesmo em arquivo grande."""
    pai, area, caixa = [], [], []

    def raiz(r):
        while pai[r] != r:
            pai[r] = pai[pai[r]]
            r = pai[r]
        return r

    def juntar(a, b):
        a, b = raiz(a), raiz(b)
        if a == b:
            return a
        pai[b] = a
        area[a] += area[b]
        ca, cb = caixa[a], caixa[b]
        caixa[a] = (min(ca[0], cb[0]), min(ca[1], cb[1]), max(ca[2], cb[2]), max(ca[3], cb[3]))
        return a

    linhas, acima = [], []
    for y in range(furo.shape[0]):
        atuais, k = [], 0
        for x0, x1 in _trechos(furo[y]):
            r = len(pai)
            pai.append(r)
            area.append(x1 - x0)
            caixa.append((x0, y, x1, y + 1))
            while k < len(acima) and acima[k][1] <= x0:
                k += 1
            n = k
            while n < len(acima) and acima[n][0] < x1:
                r = juntar(acima[n][2], r)
                n += 1
            atuais.append((x0, x1, r))
        linhas.append(atuais)
        acima = atuais
    maior = max(range(len(pai)), key=lambda r: area[r] if pai[r] == r else -1)
    return caixa[maior], [[(x0, x1) for x0, x1, r in linha if raiz(r) == maior] for linha in linhas]


def medir(pasta_prj, arquivo):
    """{"arquivo", "x", "y", "l", "a", "larguras", "imagem"} do furo de um arquivo do projeto, em px do card.

    `x`, `y`, `l`, `a`: a caixa da maior região com alfa abaixo de 16. `larguras`: [{"em", "y", "x", "l"}] com o
    que o furo mede, de ponta a ponta, na linha que fica a um quarto, no meio e a três quartos da altura dele.
    `imagem`: o tamanho do arquivo em px."""
    caminho, rel = _arquivo_do_projeto(pasta_prj, arquivo)
    furo = _transparente(caminho, rel)
    alt, larg = furo.shape
    (x0, y0, x1, y1), linhas = _maior_regiao(furo)
    escala = min(geometria.CARD_L / float(larg), geometria.CARD_A / float(alt))    # inteiro na caixa do card…
    dx = (geometria.CARD_L - larg * escala) / 2.0                                   # …e centrado nela
    dy = (geometria.CARD_A - alt * escala) / 2.0
    larguras = []
    for fracao, _ in ALTURAS:
        y = min(y1 - 1, y0 + int((y1 - y0) * fracao))
        trechos = linhas[y]
        esq, dir_ = min(t[0] for t in trechos), max(t[1] for t in trechos)
        larguras.append({"em": fracao, "y": round(dy + y * escala), "x": round(dx + esq * escala),
                         "l": round((dir_ - esq) * escala)})
    return {"arquivo": rel, "x": round(dx + x0 * escala), "y": round(dy + y0 * escala),
            "l": round((x1 - x0) * escala), "a": round((y1 - y0) * escala), "larguras": larguras,
            "imagem": {"l": larg, "a": alt}}


def descrever(r):
    """O furo em linhas legíveis: a caixa e a largura em cada uma das três alturas."""
    linhas = ["furo: x %d, y %d, l %d, a %d (px do card, com o arquivo num desenho de 0, 0, 1080 x 1350)"
              % (r["x"], r["y"], r["l"], r["a"])]
    for (_, onde), q in zip(ALTURAS, r["larguras"]):
        linhas.append("largura %s (y %d): %d, a partir de x %d" % (onde, q["y"], q["l"], q["x"]))
    im = r["imagem"]
    if abs(im["l"] * geometria.CARD_A - im["a"] * geometria.CARD_L) > max(im["l"], im["a"]):
        linhas.append("o arquivo tem %d x %d, fora da proporção do card: as medidas valem com ele inteiro e "
                      "centrado nessa caixa, como o desenho desenha" % (im["l"], im["a"]))
    return "\n".join(linhas)
