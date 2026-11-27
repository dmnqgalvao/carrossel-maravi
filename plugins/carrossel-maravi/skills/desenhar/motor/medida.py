"""Medida de uma página que é só imagem: as cores lisas, onde fica a foto, a moldura e a forma estimada.

O card é dividido numa grade. Célula lisa é a que tem quase todos os pixels da mesma cor; as cores lisas que
voltam em várias células são as cores do design. O que fica perto dessas cores é chapada ou grafismo (texto,
ícone, forma); o resto é candidato a foto, e só vira foto um bloco grande, com detalhe. A forma do card
(tipografia, foto cheia, card partido, foto em janela, cartão sobre foto) sai de quanto a foto ocupa e de quantas
bordas ela e o resto (o painel liso) tocam.

Limite conhecido: céu e parede lisos de uma foto contam como cor lisa, então foto cheia com muito céu pode
sair como card partido. A forma é estimativa pra conferir na folha, e a paleta do `resumir` só fica com cor que
volta em mais de uma página.
"""

from collections import Counter

import numpy as np

LARGURA_NORMAL = 1080      # as espessuras saem em px de um card de 1080 de largura

# moldura
MOLDURA_TOL = 10           # diferença, em algum canal, pra um pixel ser da cor da borda
MOLDURA_CHEIA = 0.97       # quanto de uma linha precisa ser da cor da borda
MOLDURA_MIN = 3            # espessura mínima, em px num card de 1080
MOLDURA_MAX = 0.25         # espessura máxima, em fração do lado
MOLDURA_DIFERENCA = 0.20   # o quanto as quatro espessuras podem diferir
MOLDURA_DENTRO = 0.50      # se o miolo for mais que isto da cor da borda, é margem de card liso, não moldura
MOLDURA_RESPIRO = 2        # px a mais tirados do miolo, pela emenda borrada do JPEG

# grade
COLUNAS, LINHAS = 24, 30
LISA_TOL = 5               # célula lisa: pixels a até isto da cor mediana dela…
LISA_CHEIA = 0.97          # …nesta fração
COR_TOL = 5                # células lisas desta distância são a mesma cor
COR_MIN = 0.015            # cor do design: lisa em pelo menos esta fração das células
GRAFISMO_TOL = 10          # pixel "da cor do design"
GRAFISMO_UMA = 0.50        # grafismo: metade dos pixels numa cor do design…
GRAFISMO_DUAS = 0.85       # …ou duas cores do design somando isto
FOTO_MIN = 0.06            # bloco de foto: pelo menos esta fração do card…
DETALHE = 8.0              # …e desvio de luminância de pelo menos isto…
DETALHE_PARTE = 0.25       # …em pelo menos esta fração das células do bloco
FOTO_CHEIA = 0.85          # foto nesta fração ou mais: foto cheia
FOTO_CHEIA_BORDAS = 0.70   # foto que toca as quatro bordas e passa disto também é foto cheia
PARTIDO_BORDAS = 2         # card partido: o painel (o que não é foto) encosta em pelo menos isto de bordas;
                           # o painel solto no meio da foto é cartão sobre foto
CLARO = 0.5                # luminância (0 a 1) a partir da qual o fundo é claro

# resumo
PALETA_TOL = 10            # cores de páginas diferentes a até isto são a mesma
PALETA_PAGINAS = 2         # a paleta fica com cor que volta em pelo menos isto de páginas…
PALETA_POUCAS = 4          # …ou em todas, quando há menos páginas que isto

_LUM = np.array([0.299, 0.587, 0.114])


def _lum(px):
    """Luminância (0 a 255) de pixels n×3. Sem `@`: o matmul do numpy desta máquina solta avisos à toa."""
    return (px * _LUM).sum(axis=1)


def _hex(cor):
    return "#%02x%02x%02x" % tuple(int(round(c)) for c in cor)


def _rgb(cor):
    return np.array([int(cor[i:i + 2], 16) for i in (1, 3, 5)], dtype=float)


def _matriz(img):
    return np.asarray(img.convert("RGB"), dtype=np.int16)


def _de_fora_pra_dentro(cheias):
    """Quantas linhas seguidas, a partir da primeira, estão cheias."""
    falhas = np.flatnonzero(~cheias)
    return int(falhas[0]) if falhas.size else int(cheias.size)


def _moldura(a):
    """({"cor", "esp"}, (topo, base, esquerda, direita) em px da imagem) ou (None, None)."""
    h, w = a.shape[:2]
    borda = np.concatenate([a[0], a[-1], a[:, 0], a[:, -1]])
    cor = np.median(borda, axis=0)
    perto = np.abs(a - cor).max(axis=2) <= MOLDURA_TOL
    linhas = perto.mean(axis=1) >= MOLDURA_CHEIA
    colunas = perto.mean(axis=0) >= MOLDURA_CHEIA
    lados = (_de_fora_pra_dentro(linhas), _de_fora_pra_dentro(linhas[::-1]),
             _de_fora_pra_dentro(colunas), _de_fora_pra_dentro(colunas[::-1]))
    k = LARGURA_NORMAL / w
    t, b, e, d = lados
    if min(lados) * k < MOLDURA_MIN or max(t, b) >= h * MOLDURA_MAX or max(e, d) >= w * MOLDURA_MAX:
        return None, None
    if max(lados) - min(lados) > MOLDURA_DIFERENCA * max(lados):
        return None, None
    if perto[t:h - b, e:w - d].mean() > MOLDURA_DENTRO:
        return None, None
    return {"cor": _hex(cor), "esp": int(round(sum(lados) / 4 * k))}, lados


def moldura(img):
    """A moldura de cor lisa em volta do card, {"cor": "#rrggbb", "esp": px num card de 1080}, ou None."""
    return _moldura(_matriz(img))[0]


def _celulas(area):
    """A grade, de uma vez: (pixels N×P×3, cor mediana N×3, é lisa N, desvio da luminância N, ys, xs), com as
    células na ordem de leitura e `ys`, `xs` as bordas delas. Cada célula tem o mesmo número de pixels (sobra
    menos de um pixel por célula, que fica de fora)."""
    h, w = area.shape[:2]
    ys = (np.arange(LINHAS + 1) * h) // LINHAS
    xs = (np.arange(COLUNAS + 1) * w) // COLUNAS
    ch, cw = max(1, h // LINHAS), max(1, w // COLUNAS)
    iy = np.minimum(ys[:-1, None] + np.arange(ch), h - 1)
    ix = np.minimum(xs[:-1, None] + np.arange(cw), w - 1)
    px = area[iy[:, :, None, None], ix[None, None, :, :]]          # LINHAS, ch, COLUNAS, cw, 3
    px = px.transpose(0, 2, 1, 3, 4).reshape(LINHAS * COLUNAS, ch * cw, 3)
    mediana = np.median(px, axis=1)
    lisa = (np.abs(px - mediana[:, None, :]).max(axis=2) <= LISA_TOL).mean(axis=1) >= LISA_CHEIA
    desvio = (px * _LUM).sum(axis=2).std(axis=1)
    return px, mediana, lisa, desvio, ys, xs


def _agrupar(cores, tol, pesos=None):
    """Grupos gulosos de cores próximas: [{"cor": média ponderada, "membros": [índices]}]."""
    pesos = [1.0] * len(cores) if pesos is None else pesos
    grupos = []
    for i, cor in enumerate(cores):
        for g in grupos:
            if np.abs(g["soma"] / g["peso"] - cor).max() <= tol:
                g["soma"] = g["soma"] + cor * pesos[i]
                g["peso"] += pesos[i]
                g["membros"].append(i)
                break
        else:
            grupos.append({"soma": cor * pesos[i], "peso": pesos[i], "membros": [i]})
    for g in grupos:
        g["cor"] = g["soma"] / g["peso"] if g["peso"] else g["soma"]
    return grupos


def _componentes(marcadas):
    """Grupos de células vizinhas (pelos lados) marcadas na grade: [[(linha, coluna)]]."""
    vistas, grupos = set(), []
    for inicio in sorted(marcadas):
        if inicio in vistas:
            continue
        grupo, pilha = [], [inicio]
        vistas.add(inicio)
        while pilha:
            i, j = pilha.pop()
            grupo.append((i, j))
            for v in ((i - 1, j), (i + 1, j), (i, j - 1), (i, j + 1)):
                if v in marcadas and v not in vistas:
                    vistas.add(v)
                    pilha.append(v)
        grupos.append(grupo)
    return grupos


def _toca(grupo):
    """Quantas bordas da grade o grupo de células toca."""
    return ((min(i for i, _ in grupo) == 0) + (max(i for i, _ in grupo) == LINHAS - 1)
            + (min(j for _, j in grupo) == 0) + (max(j for _, j in grupo) == COLUNAS - 1))


def _bordas_do_painel(da_foto):
    """Quantas bordas o painel toca: o maior pedaço do card que não é foto (chapada e grafismo juntos)."""
    resto = {(i, j) for i in range(LINHAS) for j in range(COLUNAS)} - da_foto
    pedacos = _componentes(resto)
    return _toca(max(pedacos, key=len)) if pedacos else 0


def medir(img):
    """A medida de uma página que é imagem:

    {"moldura": {"cor", "esp"} | None,
     "chapadas": [{"cor", "fracao"}] (cores lisas do card, a moldura junto, da mais presente pra menos),
     "foto": {"fracao", "caixa": {x, y, l, a em fração do card}, "lum" (0 a 1)} | None,
     "grafismo": [caixas em fração do card] (texto, ícone, forma, letra gigante),
     "forma": "tipografia" | "foto-cheia" | "card-partido" | "foto-em-janela" | "cartao-sobre-foto"
              (estimativa),
     "fundo": "claro" | "escuro" | "foto"}.
    Com moldura, a grade cobre só o miolo."""
    a = _matriz(img)
    h, w = a.shape[:2]
    mold, lados = _moldura(a)
    x0 = y0 = 0
    area = a
    if mold is not None:
        t, b, e, d = lados
        r = MOLDURA_RESPIRO
        y0, x0 = t + r, e + r
        area = a[y0:h - b - r, x0:w - d - r]
    ah, aw = area.shape[:2]
    parte = ah * aw / float(h * w)          # o miolo medido, em fração do card
    px, mediana, lisa, desvio, ys, xs = _celulas(area)
    total = len(px)

    lisas = [int(n) for n in np.flatnonzero(lisa)]
    grupos = _agrupar([mediana[n] for n in lisas], COR_TOL)
    cores = []                              # as cores do design: (cor, células chapadas)
    chapada_de = {}
    for g in grupos:
        if len(g["membros"]) >= COR_MIN * total:
            cores.append((g["cor"], len(g["membros"])))
            for m in g["membros"]:
                chapada_de[lisas[m]] = len(cores) - 1

    if cores:   # quanto de cada célula está perto de cada cor do design, da cor mais perto pra menos
        perto = np.sort(np.stack([(np.abs(px - cor).max(axis=2) <= GRAFISMO_TOL).mean(axis=1)
                                  for cor, _ in cores], axis=1), axis=1)[:, ::-1]
        e_grafismo = (perto[:, 0] >= GRAFISMO_UMA) | (perto[:, :2].sum(axis=1) >= GRAFISMO_DUAS)
    else:
        e_grafismo = np.zeros(total, dtype=bool)
    classe = {n: "chapada" if n in chapada_de else "grafismo" if e_grafismo[n] else "foto" for n in range(total)}

    def caixa(grupo):
        i0, i1 = min(i for i, _ in grupo), max(i for i, _ in grupo)
        j0, j1 = min(j for _, j in grupo), max(j for _, j in grupo)
        return {"x": round(float(x0 + xs[j0]) / w, 3), "y": round(float(y0 + ys[i0]) / h, 3),
                "l": round(float(xs[j1 + 1] - xs[j0]) / w, 3), "a": round(float(ys[i1 + 1] - ys[i0]) / h, 3)}

    blocos = []
    for grupo in _componentes({divmod(n, COLUNAS) for n, c in classe.items() if c == "foto"}):
        detalhe = sum(1 for i, j in grupo if desvio[i * COLUNAS + j] >= DETALHE)
        if len(grupo) >= FOTO_MIN * total and detalhe >= DETALHE_PARTE * len(grupo):
            blocos.append(grupo)
        else:
            for i, j in grupo:
                classe[i * COLUNAS + j] = "grafismo"

    foto = None
    forma = "tipografia"
    if blocos:
        da_foto = [c for g in blocos for c in g]
        fracao = len(da_foto) / float(total)
        pixels = px[[i * COLUNAS + j for i, j in da_foto]].reshape(-1, 3)
        foto = {"fracao": round(fracao * parte, 3), "caixa": caixa(da_foto),
                "lum": round(float(_lum(pixels).mean()) / 255, 2)}
        toca = _toca(da_foto)
        if fracao >= FOTO_CHEIA or (toca == 4 and fracao > FOTO_CHEIA_BORDAS):
            forma = "foto-cheia"
        elif toca <= 1:
            forma = "foto-em-janela"
        elif _bordas_do_painel(set(da_foto)) >= PARTIDO_BORDAS:
            forma = "card-partido"
        else:
            forma = "cartao-sobre-foto"

    chapadas = [(cor, n / float(total) * parte) for cor, n in cores]
    if mold is not None:
        chapadas.append((_rgb(mold["cor"]), 1 - parte))
    juntas = _agrupar([c for c, _ in chapadas], COR_TOL, [f for _, f in chapadas])
    chapadas = sorted(({"cor": _hex(g["cor"]), "fracao": round(g["peso"], 3)} for g in juntas),
                      key=lambda c: -c["fracao"])

    if forma == "foto-cheia":
        fundo = "foto"
    else:
        base = [cor for cor, _ in sorted(cores, key=lambda c: -c[1])]
        lum = float(_lum(base[0][None, :])[0]) / 255 if base else float(_lum(area.reshape(-1, 3)).mean()) / 255
        fundo = "claro" if lum >= CLARO else "escuro"

    grafismo = [caixa(g) for g in _componentes({divmod(n, COLUNAS) for n, c in classe.items() if c == "grafismo"})]
    return {"moldura": mold, "chapadas": chapadas, "foto": foto, "grafismo": grafismo, "forma": forma,
            "fundo": fundo}


def resumir(lista, numeros=None):
    """O resumo das medidas de várias páginas (`numeros`: os números delas, 1, 2… se não vier):

    {"paleta": [{"cor", "paginas", "fracao"}] (cores lisas que voltam, da mais presente pra menos; `fracao` é a
     média da área delas por página), "formas": {forma: n}, "fundos": {fundo: n},
     "moldura": {"paginas", "cor", "esp"} | None}."""
    numeros = list(range(1, len(lista) + 1)) if numeros is None else list(numeros)
    cores, de, pesos = [], [], []
    for numero, m in zip(numeros, lista):
        for c in m["chapadas"]:
            cores.append(_rgb(c["cor"]))
            de.append(numero)
            pesos.append(max(c["fracao"], 1e-6))
    minimo = len(lista) if len(lista) < PALETA_POUCAS else PALETA_PAGINAS
    paleta = []
    for g in _agrupar(cores, PALETA_TOL, pesos):
        paginas = sorted({de[i] for i in g["membros"]})
        if len(paginas) >= max(minimo, 1):
            paleta.append({"cor": _hex(g["cor"]), "paginas": paginas, "fracao": round(g["peso"] / len(lista), 3)})
    paleta.sort(key=lambda p: (-len(p["paginas"]), -p["fracao"]))

    com_moldura = [(n, m["moldura"]) for n, m in zip(numeros, lista) if m["moldura"]]
    mold = None
    if com_moldura:
        mold = {"paginas": [n for n, _ in com_moldura],
                "cor": _hex(np.median([_rgb(m["cor"]) for _, m in com_moldura], axis=0)),
                "esp": int(round(float(np.median([m["esp"] for _, m in com_moldura]))))}
    return {"paleta": paleta, "formas": dict(Counter(m["forma"] for m in lista).most_common()),
            "fundos": dict(Counter(m["fundo"] for m in lista).most_common()), "moldura": mold}
