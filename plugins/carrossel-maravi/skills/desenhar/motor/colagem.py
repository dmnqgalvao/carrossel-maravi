"""O montador de colagem (`cm colagem`): fotos e objetos recortados sobrepostos, com rotação leve, escala variada e
sobreposição de verdade, dentro de uma área do card.

A colagem não é tipo de peça: é um arranjo de peças `foto` (a foto inteira, na proporção dela) e `desenho` (o
PNG transparente de `cm recorte objeto`, ou um elemento da marca) com `rot` e camadas. As peças que o montador
põe levam `"colagem": true`: rodar de novo troca só elas.

Três arranjos, diferentes de verdade:

1. **espalhada**: as peças numa grade solta, cada uma fora do eixo, encostando e passando por cima das vizinhas
   (a mesa com as fotos jogadas);
2. **pilha**: um monte só no meio da área, as peças grandes, uma em cima da outra, viradas pra lados opostos
   (o maço de fotos na mão);
3. **diagonal**: uma fila que atravessa a área de um canto ao outro, crescendo, cada uma pisando na anterior
   (o caminho que leva o olho até o fim).

Regras que o montador cumpre: tudo dentro da área e da margem segura da marca (pela caixa da peça girada);
`rot` de −8 a 8 graus; sem rosto coberto (nem o de uma foto da colagem por uma peça de cima, nem o da foto de
fundo do card); a área calma pro texto fica livre (sem `--area`, a colagem fica fora dos textos do card; card
sem texto deixa a faixa de cima pro título). A mesma semente dá o mesmo arranjo. Nada de fita, moldura polaroid
ou papel rasgado: enfeite só se a marca pedir, e aí é você que põe.
"""

import math
import os
import random

from PIL import Image

from motor import dentro, foto, geometria, projeto
from motor.projeto import ErroProjeto

CARD_L, CARD_A = geometria.CARD_L, geometria.CARD_A
VARIACOES = {1: "espalhada", 2: "pilha", 3: "diagonal"}
ROT_MAXIMA = 8.0
ROT_MINIMA = 2.0                # abaixo disso a peça parece reta por engano
COBERTURA = {1: 0.72, 2: 0.26, 3: 0.55}  # soma das áreas das peças ÷ área (na pilha, a área de cada peça ÷ área)
FAIXA_DO_TITULO = 0.3           # card sem texto: a colagem deixa livre este pedaço de cima da área segura
LADO_MINIMO = 300               # px: pedaço de área calma menor que isto não serve pra colagem
FOLGA_ROSTO = 0.06              # a mesma folga do E1
TENTATIVAS = 300
MIN_PECAS, MAX_PECAS = 2, 12
PASTAS_DE_DESENHO = ("recortes", "marca", "repertorio")


class ErroColagem(ErroProjeto):
    pass


# ---------------------------------------------------------------- o que entra

def _item(pasta, nome):
    """{arquivo, tipo, l, a, rosto} de uma foto (fotos/) ou de um PNG recortado (recortes/, marca/, repertorio/)."""
    rel = nome.replace("\\", "/")
    if "/" not in rel:
        rel = "fotos/" + rel if os.path.isfile(os.path.join(pasta, "fotos", rel)) else "recortes/" + rel
    caminho = os.path.join(pasta, *rel.split("/"))
    if ".." in rel.split("/") or ":" in rel or not os.path.isfile(caminho) or not dentro(caminho, pasta):
        raise ErroColagem("não achei %s no projeto: use o nome de uma foto de fotos/ ou o caminho que o "
                          "cm recorte objeto imprimiu (recortes/…)" % nome)
    try:
        with Image.open(caminho) as im:
            transparente = im.mode in ("RGBA", "LA", "PA") or "transparency" in im.info
    except (OSError, ValueError):
        transparente = False   # HEIC e afins: quem abre é o foto
    try:
        l, a = foto.tamanho_orientado(caminho)   # como aparece no card (EXIF de lado troca largura e altura)
    except (foto.ErroFoto, OSError, ValueError) as e:
        raise ErroColagem("não consegui abrir %s (%s)" % (nome, e))
    desenho = rel.split("/")[0] in PASTAS_DE_DESENHO or transparente
    rosto, analisada = None, True
    if not desenho and rel.split("/")[0] == "fotos":
        # só a análise guardada (a do `cm fotos`): montar a colagem não roda o modelo
        analise = foto.analise_guardada(pasta, rel)
        analisada = analise is not None
        if analise and analise.get("rosto"):
            rosto = (analise["rosto"], analise["l"], analise["a"])
    return {"arquivo": rel, "tipo": "desenho" if desenho else "foto", "l": l, "a": a, "rosto": rosto,
            "analisada": analisada}


def _card(dados, ref):
    ref = str(ref)
    if ref.isascii() and ref.isdigit():
        n = int(ref)
        if not 1 <= n <= len(dados["cards"]):
            raise ErroColagem("não existe o card %s (o projeto tem %d)" % (ref, len(dados["cards"])))
        return dados["cards"][n - 1]
    for c in dados["cards"]:
        if c["id"] == ref:
            return c
    raise ErroColagem("não existe o card %s" % ref)


# ---------------------------------------------------------------- a área

def _area_segura(marca):
    m = (marca or {}).get("margem") or 108
    return (m, m, CARD_L - 2 * m, CARD_A - 2 * m)


def _inter(a, b):
    x0, y0 = max(a[0], b[0]), max(a[1], b[1])
    x1, y1 = min(a[0] + a[2], b[0] + b[2]), min(a[1] + a[3], b[1] + b[3])
    return (x0, y0, x1 - x0, y1 - y0) if x1 > x0 and y1 > y0 else None


def _caixa_do_texto(p):
    """A caixa do texto: a altura medida (`a`, do `cm medir`) ou, sem ela, a conta pelas linhas escritas."""
    t = p["texto"] if p["tipo"] == "tarja" else p
    linhas = "".join(tr["t"] for tr in t["trechos"]).count("\n") + 1
    a = p.get("a") or t["tam"] * (t.get("entrelinha") or 1.2) * linhas
    l = p.get("l") or CARD_L - p["x"]
    return (p["x"], p["y"], l, a)


def _area_calma(card, segura):
    """A maior parte da área segura fora dos textos do card (sem a assinatura). Card sem texto: a área segura sem a
    faixa de cima, que fica pro título."""
    textos = [_caixa_do_texto(p) for p in card["pecas"]
              if p["tipo"] in ("texto", "tarja") and (p["texto"] if p["tipo"] == "tarja" else p).get("papel") != "assinatura"
              and not p.get("colagem")]
    x, y, l, a = segura
    if not textos:
        faixa = a * FAIXA_DO_TITULO
        return (x, y + faixa, l, a - faixa), "a faixa de cima ficou livre pro título"
    tx0 = min(t[0] for t in textos)
    ty0 = min(t[1] for t in textos)
    tx1 = max(t[0] + t[2] for t in textos)
    ty1 = max(t[1] + t[3] for t in textos)
    folga = 40
    candidatos = [(x, y, l, ty0 - folga - y), (x, ty1 + folga, l, y + a - ty1 - folga),
                  (x, y, tx0 - folga - x, a), (tx1 + folga, y, x + l - tx1 - folga, a)]
    candidatos = [c for c in candidatos if c[2] >= LADO_MINIMO and c[3] >= LADO_MINIMO]
    if not candidatos:
        return segura, "o texto ocupa o card: a colagem vai na área segura inteira, confira se não cobriu o texto"
    return max(candidatos, key=lambda c: c[2] * c[3]), "fora do texto do card"


def ler_area(texto):
    try:
        v = tuple(float(p) for p in str(texto).split(","))
    except ValueError:
        v = ()
    if len(v) != 4 or v[2] <= 0 or v[3] <= 0:
        raise ErroColagem("--area: precisa de x,y,l,a em px do card (1080 × 1350), como 108,500,864,700")
    return v


# ---------------------------------------------------------------- arranjos

def _girada(c):
    return geometria.caixa_girada(c["x"], c["y"], c["l"], c["a"], c["x"] + c["l"] / 2.0, c["y"] + c["a"] / 2.0,
                                  c["rot"])


def _prender(c, area):
    """Põe a peça (pela caixa girada) dentro da área, mexendo o mínimo."""
    gx, gy, gl, ga = _girada(c)
    ax, ay, al, aa = area
    dx = (ax - gx) if gx < ax else min(0, (ax + al) - (gx + gl))
    dy = (ay - gy) if gy < ay else min(0, (ay + aa) - (gy + ga))
    c["x"] += dx
    c["y"] += dy


def _rot(rng, sinal=None):
    v = rng.uniform(ROT_MINIMA, ROT_MAXIMA)
    if sinal is None:
        sinal = rng.choice((-1, 1))
    return round(sinal * v, 1)


def _tamanhos(itens, area, cobertura, rng, escalas):
    """(l, a) de cada peça: a proporção do arquivo, a escala sorteada e a soma das áreas = cobertura × área."""
    al, aa = area[2], area[3]
    fs = [rng.uniform(*escalas) for _ in itens]
    soma = sum(f * f for f in fs)
    s = math.sqrt(cobertura * al * aa / soma)
    tams = []
    for it, f in zip(itens, fs):
        r = it["l"] / float(it["a"])
        tams.append([s * f * math.sqrt(r), s * f / math.sqrt(r)])
    # nenhuma maior que a área (com a rotação máxima, a caixa girada ainda cabe)
    folga = math.cos(math.radians(ROT_MAXIMA)) * 0.86
    k = min(1.0, min(min(al * folga / l, aa * folga / a) for l, a in tams))
    return [(l * k, a * k) for l, a in tams]


def _espalhada(itens, area, rng):
    ax, ay, al, aa = area
    n = len(itens)
    colunas = max(1, int(round(math.sqrt(n * al / aa))))
    linhas = int(math.ceil(n / float(colunas)))
    tams = _tamanhos(itens, area, COBERTURA[1], rng, (0.8, 1.2))
    celulas = [(i % colunas, i // colunas) for i in range(n)]
    rng.shuffle(celulas)
    pecas = []
    for (l, a), (cx, cy) in zip(tams, celulas):
        cl, ca = al / colunas, aa / linhas
        mx = ax + cl * (cx + 0.5) + rng.uniform(-0.18, 0.18) * cl
        my = ay + ca * (cy + 0.5) + rng.uniform(-0.18, 0.18) * ca
        pecas.append({"x": mx - l / 2, "y": my - a / 2, "l": l, "a": a, "rot": _rot(rng)})
    return pecas


def _pilha(itens, area, rng):
    ax, ay, al, aa = area
    tams = _tamanhos(itens, area, COBERTURA[2] * len(itens), rng, (0.9, 1.1))   # cada peça grande, uma por cima da outra
    cx, cy = ax + al / 2.0, ay + aa / 2.0
    sinal = rng.choice((-1, 1))
    pecas = []
    for i, (l, a) in enumerate(tams):
        dx = rng.uniform(-0.16, 0.16) * al
        dy = rng.uniform(-0.12, 0.12) * aa
        pecas.append({"x": cx + dx - l / 2, "y": cy + dy - a / 2, "l": l, "a": a, "rot": _rot(rng, sinal)})
        sinal = -sinal
    return pecas


def _diagonal(itens, area, rng):
    ax, ay, al, aa = area
    n = len(itens)
    tams = _tamanhos(itens, area, COBERTURA[3], rng, (0.75, 0.85))
    cresce = [0.85 + 0.3 * i / max(1, n - 1) for i in range(n)]       # de 85% a 115%, do começo ao fim
    tams = [(l * f, a * f) for (l, a), f in zip(tams, cresce)]
    descendo = rng.random() < 0.5            # ↘ ou ↗
    l0, a0 = tams[0]
    l1, a1 = tams[-1]
    x0, x1 = ax + l0 / 2, ax + al - l1 / 2
    y0, y1 = (ay + a0 / 2, ay + aa - a1 / 2) if descendo else (ay + aa - a0 / 2, ay + a1 / 2)
    sinal = 1 if descendo else -1
    pecas = []
    for i, (l, a) in enumerate(tams):
        t = i / float(max(1, n - 1))
        mx = x0 + (x1 - x0) * t + rng.uniform(-0.04, 0.04) * al
        my = y0 + (y1 - y0) * t + rng.uniform(-0.04, 0.04) * aa
        pecas.append({"x": mx - l / 2, "y": my - a / 2, "l": l, "a": a, "rot": _rot(rng, sinal)})
    return pecas


ARRANJOS = {1: _espalhada, 2: _pilha, 3: _diagonal}


def _sobrepoe(a, b):
    ia = _inter(_girada(a), _girada(b))
    return ia is not None and ia[2] * ia[3] > 0.04 * min(a["l"] * a["a"], b["l"] * b["a"])


def _juntar(pecas, area):
    """Sobreposição de verdade: a peça que ficou sozinha anda na direção da mais perto até encostar e passar."""
    for _ in range(12):
        sozinhas = [i for i, p in enumerate(pecas) if not any(_sobrepoe(p, q) for j, q in enumerate(pecas) if j != i)]
        if not sozinhas:
            return
        for i in sozinhas:
            p = pecas[i]
            centro = (p["x"] + p["l"] / 2, p["y"] + p["a"] / 2)
            outras = [q for j, q in enumerate(pecas) if j != i]
            alvo = min(outras, key=lambda q: (q["x"] + q["l"] / 2 - centro[0]) ** 2 + (q["y"] + q["a"] / 2 - centro[1]) ** 2)
            p["x"] += 0.3 * (alvo["x"] + alvo["l"] / 2 - centro[0])
            p["y"] += 0.3 * (alvo["y"] + alvo["a"] / 2 - centro[1])
            _prender(p, area)


# ---------------------------------------------------------------- rosto

def _rosto_no_card(item, peca):
    if not item["rosto"]:
        return None
    ret, l, a = item["rosto"]
    p = dict(peca, enq={"x": 0.5, "y": 0.5, "zoom": 1})
    c = geometria.img_para_card(ret, l, a, p)
    if c is None:
        return None
    x, y, cl, ca = c
    return (x - cl * FOLGA_ROSTO, y - ca * FOLGA_ROSTO, cl * (1 + 2 * FOLGA_ROSTO), ca * (1 + 2 * FOLGA_ROSTO))


def _rosto_do_fundo(pasta, card):
    f = card.get("fundo") or {}
    if f.get("tipo") != "foto" or not str(f.get("arquivo", "")).startswith("fotos/"):
        return None
    analise = foto.analise_guardada(pasta, f["arquivo"])
    if not analise or not analise.get("rosto"):
        return None
    return geometria.img_para_card(analise["rosto"], analise["l"], analise["a"], f)


def _rostos_cobertos(itens, pecas, rosto_fundo):
    """Quantos rostos ficam cobertos: o de cada foto por uma peça de cima, e o do fundo por qualquer peça."""
    n = 0
    for i, (it, p) in enumerate(zip(itens, pecas)):
        r = _rosto_no_card(it, p)
        if r and any((_inter(r, _girada(q)) or (0, 0, 0, 0))[2] * (_inter(r, _girada(q)) or (0, 0, 0, 0))[3]
                     > 0.02 * r[2] * r[3] for q in pecas[i + 1:]):
            n += 1
    if rosto_fundo:
        n += sum(1 for q in pecas if _inter(rosto_fundo, _girada(q)))
    return n


def _com_rosto_por_cima(itens, pecas):
    """A ordem das camadas com as fotos de rosto por cima (as outras não cobrem o rosto delas)."""
    ordem = sorted(range(len(itens)), key=lambda i: (itens[i]["rosto"] is not None, i))
    return [itens[i] for i in ordem], [pecas[i] for i in ordem]


# ---------------------------------------------------------------- tudo junto

def arranjar(itens, area, variacao, semente, rosto_fundo=None):
    """(itens na ordem das camadas, peças {x, y, l, a, rot}, rostos cobertos). Pura: mesma entrada, mesma saída."""
    melhor = None
    for tentativa in range(TENTATIVAS):
        rng = random.Random("%d/%d/%d" % (semente, variacao, tentativa))
        pecas = ARRANJOS[variacao](itens, area, rng)
        for p in pecas:
            _prender(p, area)
        if variacao == 1:
            _juntar(pecas, area)
        ordem, pecas = _com_rosto_por_cima(itens, pecas)
        cobertos = _rostos_cobertos(ordem, pecas, rosto_fundo)
        if melhor is None or cobertos < melhor[2]:
            melhor = (ordem, pecas, cobertos)
        if cobertos == 0:
            break
    return melhor


def _peca(it, p):
    base = {"tipo": it["tipo"], "x": int(round(p["x"])), "y": int(round(p["y"])), "l": int(round(p["l"])),
            "a": int(round(p["a"])), "rot": p["rot"], "arquivo": it["arquivo"], "colagem": True}
    if it["tipo"] == "foto":
        base["enq"] = {"x": 0.5, "y": 0.5, "zoom": 1}
    return base


def _dentro_inteiro(p, area):
    """Depois de arredondar pra px inteiros, a caixa girada pode passar da área por menos de 1 px: empurra pra
    dentro (e, se não couber, encolhe 1 px) até nenhum pedaço passar."""
    ax, ay, al, aa = area
    for _ in range(4):
        gx, gy, gl, ga = _girada(p)
        dx = math.ceil(ax - gx) if gx < ax else (-math.ceil(gx + gl - (ax + al)) if gx + gl > ax + al else 0)
        dy = math.ceil(ay - gy) if gy < ay else (-math.ceil(gy + ga - (ay + aa)) if gy + ga > ay + aa else 0)
        if not dx and not dy:
            return p
        p["x"] += dx
        p["y"] += dy
        g2 = _girada(p)
        if g2[0] < ax or g2[1] < ay or g2[0] + g2[2] > ax + al or g2[1] + g2[3] > ay + aa:
            p["l"], p["a"] = p["l"] - 1, p["a"] - 1
    return p


def montar(pasta, card_ref, nomes, area=None, variacao=1, semente=0, gravar=True):
    """Monta a colagem no card e devolve {card, variacao, arranjo, semente, area, motivo, pecas, avisos, gravado}."""
    pasta = os.path.abspath(pasta)
    if variacao not in VARIACOES:
        raise ErroColagem("--variacao: 1 (espalhada), 2 (pilha) ou 3 (diagonal)")
    if not MIN_PECAS <= len(nomes) <= MAX_PECAS:
        raise ErroColagem("a colagem leva de %d a %d imagens (vieram %d)" % (MIN_PECAS, MAX_PECAS, len(nomes)))
    with projeto.trava(pasta):
        dados = projeto.ler(pasta)
        card = _card(dados, card_ref)
        itens = [_item(pasta, n) for n in nomes]
        segura = _area_segura(dados.get("marca"))
        avisos = ["a foto %s não foi analisada (rode cm fotos): não olhei se tem rosto nela" % it["arquivo"]
                  for it in itens if not it["analisada"]]
        if area is None:
            area, motivo = _area_calma(card, segura)
        else:
            dentro_da_margem = _inter(area, segura)
            if dentro_da_margem is None:
                raise ErroColagem("a --area fica toda fora da margem segura do card (%d px): mude a área" % segura[0])
            if dentro_da_margem != tuple(area):
                avisos.append("a área passava da margem segura: ficou só a parte de dentro dela")
            if min(dentro_da_margem[2], dentro_da_margem[3]) < LADO_MINIMO:
                raise ErroColagem("a --area é pequena demais pra uma colagem (dentro da margem ficou %d × %d px; o "
                                  "mínimo é %d px de cada lado): aumente a área" % (round(dentro_da_margem[2]),
                                                                                round(dentro_da_margem[3]), LADO_MINIMO))
            area, motivo = dentro_da_margem, "a área pedida"
        ordem, pecas, cobertos = arranjar(itens, area, variacao, int(semente), _rosto_do_fundo(pasta, card))
        if cobertos:
            avisos.append("não achei arranjo que deixasse todos os rostos livres (%d coberto%s): tente outra semente, "
                          "outra área ou menos fotos" % (cobertos, "s" if cobertos > 1 else ""))
        novas = [_dentro_inteiro(_peca(it, p), area) for it, p in zip(ordem, pecas)]
        resultado = {"card": card["id"], "variacao": variacao, "arranjo": VARIACOES[variacao], "semente": int(semente),
                     "area": {"x": round(area[0]), "y": round(area[1]), "l": round(area[2]), "a": round(area[3])},
                     "motivo": motivo, "pecas": novas, "avisos": avisos, "gravado": False}
        if not gravar:
            return resultado
        resto = [p for p in card["pecas"] if not p.get("colagem")]
        primeiro_texto = next((k for k, p in enumerate(resto) if p["tipo"] in ("texto", "tarja")), len(resto))
        card["pecas"] = resto[:primeiro_texto] + [dict(p) for p in novas] + resto[primeiro_texto:]
        projeto._dar_ids_peca(card)
        projeto.gravar(pasta, dados)
        resultado["pecas"] = [p for p in card["pecas"] if p.get("colagem")]
        resultado["gravado"] = True
        return resultado
