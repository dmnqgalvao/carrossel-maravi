"""O quadro do post num print de tela: tira a interface em volta (cabeçalho, legenda, ícones, a folga de um
print de região) e deixa só a imagem do card.

A cor da interface é a que domina o alto e o pé do print. O que difere dela vira máscara, e a caixa que
envolve a máscara perde, uma linha ou coluna por vez, a borda menos preenchida, até as quatro bordas estarem
cheias: só as bordas contam, então um bloco da cor da interface no meio do post não atrapalha. Quando não
dá pra achar (post da cor da interface, tela sem cor lisa), é erro pedindo a caixa à mão (`--caixa`), nunca um
recorte errado em silêncio.
"""

import math
import os

import numpy as np
from PIL import Image, ImageOps

from . import foto

PROPORCOES = (("4:5", 0.8), ("3:4", 0.75), ("1:1", 1.0))
QUALIDADE = 92
_LADO = 400          # a análise é feita com o lado maior reduzido a isto
_FAIXA = 0.02        # alto e pé do print, onde se lê a cor da interface
_DOMINIO = 0.60      # quanto dessas faixas a cor da interface precisa ocupar
_DIFERENCA = 14      # diferença, em algum canal, pra um pixel não ser da interface
_CHEIA = 0.90        # borda que já é do post
_MINIMO = 0.10       # caixa menor que isto do print não é post
_AJUSTE = 0.06       # o quanto a proporção pedida pode cortar
_FOLGA_NOME = 0.03   # folga pra dar nome à proporção da caixa achada
_COBRE = 0.90        # print que já tem a proporção: a caixa achada só vale se cobrir isto de cada lado (é folga)
_VAZIA = 0.02        # linha ou coluna da caixa com menos que isto fora da cor da interface: é vão, não post
_ALTA = 1.5          # caixa achada mais alta que isto vezes a largura não é quadro de post (juntou o que vem embaixo)
_EXEMPLO = "--caixa=x,y,l,a, em fração do print (ex. --caixa=0.05,0.12,0.90,0.70)"


class ErroQuadro(Exception):
    """Não deu pra achar ou recortar o quadro; a frase diz como passar a caixa à mão."""


def proporcao_de(l, a, folga=0.02):
    """O nome da proporção (de PROPORCOES) mais perto de l × a, se estiver dentro da folga; senão None."""
    if l <= 0 or a <= 0:
        return None
    r = l / a
    perto = [(abs(r - alvo) / alvo, nome) for nome, alvo in PROPORCOES if abs(r - alvo) / alvo <= folga]
    return min(perto)[1] if perto else None


def caixa_de_fracao(texto, largura, altura):
    """(x, y, l, a) em px a partir de "x,y,l,a" em fração do print (0 a 1)."""
    erro = ErroQuadro("a caixa precisa de quatro números de 0 a 1, separados por vírgula: x,y,largura,altura "
                      "(ex. --caixa=0.05,0.12,0.90,0.70); recebi %r" % texto)
    partes = (texto or "").split(",")
    if len(partes) != 4:
        raise erro
    try:
        x, y, l, a = (float(p.strip()) for p in partes)
    except ValueError:
        raise erro
    if not all(math.isfinite(v) for v in (x, y, l, a)) or x < 0 or y < 0 or l <= 0 or a <= 0 \
            or x + l > 1 + 1e-6 or y + a > 1 + 1e-6:
        raise erro
    px, py = round(x * largura), round(y * altura)
    pl = min(round(l * largura), largura - px)
    pa = min(round(a * altura), altura - py)
    if pl < 1 or pa < 1:
        raise erro
    return (px, py, pl, pa)


def _ajustar(caixa, nome):
    """Corta por igual dos dois lados pra caixa ficar na proporção pedida, se o corte for de até 6%."""
    alvos = dict(PROPORCOES)
    if nome not in alvos:
        raise ErroQuadro("proporção %r: use uma de %s" % (nome, ", ".join(alvos)))
    alvo = alvos[nome]
    x, y, l, a = caixa
    if l / a > alvo:
        nova = max(1, round(a * alvo))
        corte, x, l = (l - nova) / l, x + (l - nova) // 2, nova
    else:
        nova = max(1, round(l / alvo))
        corte, y, a = (a - nova) / a, y + (a - nova) // 2, nova
    if corte > _AJUSTE:
        raise ErroQuadro("o quadro achado está longe de %s (precisaria cortar %d%%): confira a proporção do post "
                         "ou passe a caixa à mão com %s" % (nome, round(corte * 100), _EXEMPLO))
    return (x, y, l, a)


def _reduzida(img):
    """(array int16 da imagem reduzida, escala x, escala y)."""
    l, a = img.size
    s = min(1.0, _LADO / max(l, a))
    if s < 1:
        img = img.resize((max(1, round(l * s)), max(1, round(a * s))), Image.BOX)
    arr = np.asarray(img, dtype=np.int16)
    return arr, arr.shape[1] / l, arr.shape[0] / a


def _detectar(img):
    """A caixa (x, y, l, a) em px do quadro, achada pela cor da interface; ErroQuadro se não der."""
    arr, sx, sy = _reduzida(img)
    h, w = arr.shape[:2]
    f = max(1, round(h * _FAIXA))
    faixas = np.concatenate([arr[:f].reshape(-1, 3), arr[-f:].reshape(-1, 3)])
    q = faixas // 8
    codigo = q[:, 0] * 1024 + q[:, 1] * 32 + q[:, 2]
    valores, contagem = np.unique(codigo, return_counts=True)
    mais = contagem.argmax()
    if contagem[mais] / len(codigo) < _DOMINIO:
        raise ErroQuadro("não achei a cor da interface (o alto e o pé do print não são lisos), então não sei onde "
                         "o post começa. Passe a caixa do post à mão com %s" % _EXEMPLO)
    cor = faixas[codigo == valores[mais]].mean(axis=0)
    mascara = (np.abs(arr - cor) > _DIFERENCA).any(axis=2)
    ys, xs = np.nonzero(mascara)
    pequeno = ErroQuadro("não achei o quadro do post (ele parece ter a cor da interface em volta). Passe a caixa "
                         "do post à mão com %s" % _EXEMPLO)
    if not len(ys):
        raise pequeno
    y0, y1, x0, x1 = int(ys.min()), int(ys.max()) + 1, int(xs.min()), int(xs.max()) + 1
    while y1 - y0 > 2 and x1 - x0 > 2:
        bordas = ((mascara[y0, x0:x1].mean(), "cima"), (mascara[y1 - 1, x0:x1].mean(), "baixo"),
                  (mascara[y0:y1, x0].mean(), "esquerda"), (mascara[y0:y1, x1 - 1].mean(), "direita"))
        cheio, lado = min(bordas)
        if cheio >= _CHEIA:
            break
        if lado == "cima":
            y0 += 1
        elif lado == "baixo":
            y1 -= 1
        elif lado == "esquerda":
            x0 += 1
        else:
            x1 -= 1
    if (x1 - x0) * (y1 - y0) < _MINIMO * w * h:
        raise pequeno
    dentro = mascara[y0 + 1:y1 - 1, x0 + 1:x1 - 1]
    if dentro.size and (dentro.mean(axis=1).min() <= _VAZIA or dentro.mean(axis=0).min() <= _VAZIA):
        raise ErroQuadro("o quadro achado tem um vão da cor da interface atravessando de ponta a ponta: deve ter "
                         "juntado o post com a legenda ou com o post seguinte. Passe a caixa à mão com %s"
                         % _EXEMPLO)
    l, a = img.size
    caixa = (round(x0 / sx), round(y0 / sy), min(l, round(x1 / sx)), min(a, round(y1 / sy)))
    fina = _refinar(img, cor, caixa, (math.ceil(1 / sx) + 1, math.ceil(1 / sy) + 1))
    if fina is not None:
        px0, py0, px1, py1 = fina
    elif x1 - x0 > 4 and y1 - y0 > 4:   # a linha da emenda mistura post e interface: fica de fora
        px0, py0 = round((x0 + 1) / sx), round((y0 + 1) / sy)
        px1, py1 = min(l, round((x1 - 1) / sx)), min(a, round((y1 - 1) / sy))
    else:
        px0, py0, px1, py1 = caixa
    return (px0, py0, px1 - px0, py1 - py0)


def _refinar(img, cor, caixa, raio):
    """As bordas da caixa achada na imagem reduzida, acertadas no tamanho real: em cada lado, procura perto da
    borda (até `raio` px) a primeira linha ou coluna, de fora pra dentro, que já é do post (90% fora da cor da
    interface), e tira mais 1 px, a emenda que mistura post e interface. Sem isso, um quadro de print de
    celular perde uns 6 px de cada lado, e a moldura da marca sai medida mais fina. None se algum lado não
    acertar (fica o recorte de antes)."""
    x0, y0, x1, y1 = caixa
    rx, ry = raio
    l, a = img.size
    if x1 - x0 <= 4 * rx or y1 - y0 <= 4 * ry:
        return None
    ex0, ey0, ex1, ey1 = max(0, x0 - rx), max(0, y0 - ry), min(l, x1 + rx), min(a, y1 + ry)
    arr = np.asarray(img.crop((ex0, ey0, ex1, ey1)), dtype=np.int16)
    mascara = (np.abs(arr - cor) > _DIFERENCA).any(axis=2)
    # as faixas do meio de cada lado, longe dos cantos (que podem ser arredondados)
    meio_x = slice(x0 + 2 * rx - ex0, x1 - 2 * rx - ex0)
    meio_y = slice(y0 + 2 * ry - ey0, y1 - 2 * ry - ey0)

    def primeira(cheias, de, ate, passo):
        for i in range(de, ate, passo):
            if 0 <= i < len(cheias) and cheias[i]:
                return i
        return None

    linhas = mascara[:, meio_x].mean(axis=1) >= _CHEIA
    colunas = mascara[meio_y, :].mean(axis=0) >= _CHEIA
    cima = primeira(linhas, y0 - ry - ey0, y0 + ry - ey0 + 1, 1)
    baixo = primeira(linhas, y1 + ry - ey0 - 1, y1 - ry - ey0 - 2, -1)
    esq = primeira(colunas, x0 - rx - ex0, x0 + rx - ex0 + 1, 1)
    dir_ = primeira(colunas, x1 + rx - ex0 - 1, x1 - rx - ex0 - 2, -1)
    if None in (cima, baixo, esq, dir_):
        return None
    return (ex0 + esq + 1, ey0 + cima + 1, ex0 + dir_, ey0 + baixo)


def _borda_neutra(img):
    """A borda de fora do print é uma cor só, branca ou quase preta, como a interface de um app ou site?"""
    arr, _, _ = _reduzida(img)
    anel = np.concatenate([arr[0], arr[-1], arr[:, 0], arr[:, -1]])
    cor = np.median(anel, axis=0)
    if (np.abs(anel - cor) <= _DIFERENCA).all(axis=1).mean() < 0.95:
        return False
    return cor.max() - cor.min() <= 16 and (cor.min() >= 225 or cor.max() <= 45)


def _resultado(caixa, como, proporcao):
    if proporcao is not None:
        caixa = _ajustar(caixa, proporcao)
    return {"caixa": tuple(int(v) for v in caixa), "como": como,
            "proporcao": proporcao or proporcao_de(caixa[2], caixa[3], _FOLGA_NOME) or "livre"}


def _de_regiao(img, caixa):
    """O print é só a região do quadro, com uma folga lisa em volta (a caixa cobre 90% de cada lado)?"""
    l, a = img.size
    return caixa[2] >= _COBRE * l and caixa[3] >= _COBRE * a and _borda_neutra(img)


def _conferir_achado(img, caixa, proporcao):
    """Recusa a caixa achada que não parece o quadro de um post: mais alta que 1,5 vez a largura, ou, num
    print de tela inteira (não de região) e sem `proporcao` pedida, fora de 4:5, 3:4 e 1:1. É o caso do
    descascar que juntou a legenda ou o post seguinte: melhor pedir a caixa do que recortar errado."""
    l, a = caixa[2], caixa[3]
    if a > _ALTA * l:
        raise ErroQuadro("o quadro achado (%d × %d) é alto demais pra um post: deve ter juntado a legenda ou o "
                         "post seguinte. Passe a caixa à mão com %s" % (l, a, _EXEMPLO))
    if proporcao is None and proporcao_de(l, a, _FOLGA_NOME) is None and not _de_regiao(img, caixa):
        raise ErroQuadro("o quadro achado (%d × %d) não tem a proporção de um post (4:5, 3:4 ou 1:1): pode ter "
                         "juntado a legenda, ícones ou o post seguinte. Passe a caixa à mão com %s, ou a "
                         "proporção com --proporcao" % (l, a, _EXEMPLO))


def achar(img, proporcao=None):
    """{"caixa": (x, y, l, a) em px, "como": "inteiro" | "achado", "proporcao": "4:5" | "3:4" | "1:1" | "livre"}.

    Imagem que já tem a proporção de um post fica inteira, a menos que tenha em volta uma borda lisa branca ou
    quase preta (a folga de um print de região) e o quadro achado dentro cubra 90% de cada lado: moldura de
    cor da marca e foto em janela num card branco ficam. `proporcao` ("4:5", "3:4" ou "1:1") ajusta a caixa,
    cortando até 6%. Quadro achado sem proporção de post só passa (como "livre") num print de região; num
    print de tela inteira é erro pedindo a caixa (`_conferir_achado`)."""
    img = img.convert("RGB")
    l, a = img.size
    if proporcao_de(l, a) is not None:
        if _borda_neutra(img):
            try:
                c = _detectar(img)
            except ErroQuadro:
                c = None
            if c is not None and proporcao_de(c[2], c[3], _FOLGA_NOME) and c[2] >= _COBRE * l and c[3] >= _COBRE * a:
                return _resultado(c, "achado", proporcao)
        return _resultado((0, 0, l, a), "inteiro", proporcao)
    caixa = _detectar(img)
    _conferir_achado(img, caixa, proporcao)
    return _resultado(caixa, "achado", proporcao)


def recortar(arquivos, destino, caixa=None, proporcao=None, nomes=None):
    """Recorta o quadro de cada print e grava `001.jpg`, `002.jpg`… em `destino`, na ordem dada.

    `caixa`: "x,y,l,a" em fração do print, a mesma pra todos (então os prints têm de ser do mesmo tamanho);
    sem ela, o quadro é achado em cada um. `nomes` ({caminho: nome}) dá o nome que vai nas mensagens de erro.
    Devolve [{"origem", "arquivo", "caixa", "como", "proporcao"}]. Erro em qualquer print apaga o que já foi
    gravado."""
    feitos, tamanho, caixa_px = [], None, None
    try:
        for i, origem in enumerate(arquivos, 1):
            nome = (nomes or {}).get(origem) or os.path.basename(origem)
            try:
                img = ImageOps.exif_transpose(foto._abrir(origem)).convert("RGB")   # print de celular girado
            except foto.ErroFoto as e:
                raise ErroQuadro(str(e))
            try:
                if caixa is not None:
                    if tamanho is None:
                        tamanho, caixa_px = img.size, caixa_de_fracao(caixa, *img.size)
                    elif img.size != tamanho:
                        raise ErroQuadro("uma caixa vale pra prints do mesmo tamanho: este tem %d × %d e o primeiro "
                                         "%d × %d. Passe os de cada tamanho numa chamada, com a caixa de cada um"
                                         % (img.size + tamanho))
                    r = _resultado(caixa_px, "caixa", proporcao)
                else:
                    r = achar(img, proporcao)
            except ErroQuadro as e:
                raise ErroQuadro("%s: %s" % (nome, e))
            x, y, l, a = r["caixa"]
            arquivo = os.path.join(destino, "%03d.jpg" % i)
            img.crop((x, y, x + l, y + a)).save(arquivo, "JPEG", quality=QUALIDADE)
            feitos.append(dict(r, origem=origem, arquivo=arquivo))
    except BaseException:
        for r in feitos:
            try:
                os.remove(r["arquivo"])
            except OSError:
                pass
        raise
    return feitos
