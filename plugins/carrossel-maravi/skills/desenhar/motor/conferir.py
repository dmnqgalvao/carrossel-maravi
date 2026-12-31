"""Conferir: regras de design checadas por código, pra pegar erro antes de a pessoa ver o carrossel.

`regras` é pura (recebe medidas, análises de foto e fundos prontos); `rodar` junta tudo."""

import math
import os
import posixpath
import re

from motor import foto as _foto
from motor import editorial as _editorial, geometria, marca as _marca
from motor.projeto import contar_palavras

CARD_L = geometria.CARD_L
CARD_A = geometria.CARD_A
FOLGA_ROSTO = 0.06
MIN_CORPO = 30
CONTRASTE_TITULO = 2.0   # texto com tam >= 60: a cor de acento clara em letra grande é identidade, não defeito
CONTRASTE_GRANDE = 3.0   # texto com tam >= 48
CONTRASTE_NORMAL = 4.5
TAM_TITULO = 60
TAM_GRANDE = 48
MAX_FAMILIAS = 2
MAX_TAMANHOS = 3
GRADE_LAYOUT = 54
MIN_LAYOUT_REPETIDO = 4
TOL = 0.5
LADO_ESQ = 440           # centro do bloco de texto abaixo disso: texto à esquerda
LADO_DIR = 640           # acima disso: texto à direita
MIN_MESMO_LADO = 3
# desvio-padrão da luminância (0 a 255) da própria foto sob o texto, acima do qual ela é movimentada ali.
# Massa escura aguenta mais textura sob um texto claro: o limite depende da média da luminância do mesmo pedaço.
LIMITE_MOVIMENTO = 33.0          # com a média de MEDIA_CLARA pra cima
LIMITE_MOVIMENTO_ESCURO = 58.0   # com a média até MEDIA_ESCURA; entre as duas, interpolação linear
MEDIA_ESCURA = 75.0
MEDIA_CLARA = 110.0
LADO_MEDIDA = 200           # o recorte da foto é reduzido a no máximo isto no lado maior antes de medir
MIN_CRUZAMENTO = 0.15       # fração da menor caixa: acima disso dois blocos "se cruzam"
FOLGA_ASSINATURA = 12       # px entre um texto e a assinatura
DENTRO_DA_TARJA = 0.8       # fração do texto que cai dentro da tarja pra valer como "dentro dela"
COBRE_TEXTO = 0.95          # fração do texto que uma forma cheia cobre pra esconder a foto ali
MIN_ALTURA_OCUPADA = 0.38   # fração da altura do card que o conteúdo de um card só de tipografia ocupa
MIN_PARTIDOS_SEGUIDOS = 4   # cards partidos um atrás do outro, daqui pra cima, viram aviso
PARTIDO_MIN = 0.25          # card partido: a foto cobre desta fração do card…
PARTIDO_MAX = 0.80          # …até esta
PARTIDO_BORDAS = 2          # …e encosta em pelo menos tantas bordas dele
TOL_BORDA = 2               # px de folga pra dizer que a foto encosta na borda
RESPIRO_DA_ASSINATURA = 64  # px livres entre o fim de um texto e o topo da assinatura do pé
PE_DO_CARD = 1100           # assinatura com y acima disto está no pé do card
FOLGA_DA_MOLDURA = 8        # a moldura abraça o card: as bordas dela ficam a menos disto das do card
MARGEM_DA_MOLDURA = 72      # px livres entre a borda de dentro da moldura e o texto
ROT_LEVE = 10               # graus: até aqui a peça torta conta pela caixa dela sem a rotação
LADOS = ("à esquerda", "em cima", "à direita", "embaixo")
FOTOS = ("foto", "video")   # o vídeo conta como foto (pela análise do quadro do meio e pelo quadro parado)
LIMITE_INSTAGRAM = 60       # s: o Instagram corta o vídeo de um card de carrossel acima disto
ADESIVO_BRANCO = 0.6        # fração da borda de um recorte que é branca: acima disso é contorno de adesivo (A21)
ADESIVO_LADO = 600          # o recorte é reduzido a isto no lado maior antes de medir a borda
ADESIVO_ANEL = 7            # px (no recorte reduzido) da borda que se mede: um contorno grosso enche esse anel
SATURADO_S = 0.45           # saturação (0 a 1) do fundo acima da qual ele é cor forte (A22)…
SATURADO_V = 0.35           # …com a luminosidade acima disto (preto e cinza escuro não contam)
FAIXA_DO_FUNDO = 40         # px da borda do card onde se mede a cor do fundo
ALINHADO = 2                # px: bordas a até isto uma da outra estão alinhadas
QUASE_ALINHADO = 23         # px: de ALINHADO até isto é "quase alinhado" (E8); designer alinha ou desencontra de vez
DESENCONTRO = 24            # px: o desencontro de propósito começa aqui (a mensagem do E8 sugere)
SOMBRA_DURA = 24            # px: a forma igual, deslocada até isto e posta antes, é a sombra dura de outra
SOMBRA_TAMANHO = 4          # px: diferença de tamanho até isto entre a sombra e a peça que ela acompanha
DENTRO_DO_PAINEL = 4        # px de tolerância pra dizer que uma caixa cabe dentro da outra
FOLGA_MINIMA = 24           # px: folga menor que isto entre o conteúdo e a borda do painel é "quase encostando" (E9)
FOLGA_TORTA_LADOS = 24      # px: diferença entre a folga da esquerda e a da direita do painel acima disto é E9
FOLGA_TORTA_ALTURA = 40     # px: diferença entre a folga de cima e a de baixo acima disto…
FOLGA_PROPORCAO = 1.6       # …com a maior passando disto vezes a menor, é E9
FIO = 16                    # px: forma ret mais fina que isto num dos lados é fio, não painel
MIUDO = 200                 # px: desenho com os dois lados até isto é objeto pequeno de junção: fica fora do E8
MESMO_PEDACO = 0.5          # fração da área em comum entre dois recortes da mesma foto: daqui pra cima é o mesmo pedaço (A25)
FUNDO_DE_COESAO = 0.6       # escurecer daqui pra cima (ou qualquer desfoque): a foto repetida é fundo de propósito (A25)
ESTICA_MAX = 1.25           # px do card por px da foto acima disto: a foto aparece esticada e borrada (A26)
VIDEO_MINIMO = 3            # s: vídeo de card mais curto que isto passa batido (A27)


# ---------------------------------------------------------------- ajudantes

def _campos(peca):
    """Os campos de texto de uma peça texto ou tarja (a tarja guarda os dela em `texto`)."""
    if peca["tipo"] == "texto":
        return peca
    if peca["tipo"] == "tarja":
        return peca.get("texto") or {}
    return {}


def _trechos(peca):
    return _campos(peca).get("trechos") or []


def _papel(peca):
    return _campos(peca).get("papel")


def _tam(peca):
    return _campos(peca).get("tam") or 0


def _sangra(peca):
    return bool(peca.get("sangra") or _campos(peca).get("sangra"))


def _trecho_cor(m, tr):
    return _marca.cor(m, tr.get("cor") or "texto_escuro")


def _fundo(card):
    return card.get("fundo") or {"tipo": "cor", "cor": "fundo_claro"}


def _nome_card(i, card):
    return "card %d (%s)" % (i + 1, card.get("papel", "meio"))


def _trecho_curto(peca, n=28):
    t = re.sub(r"\s+", " ", "".join(tr.get("t", "") for tr in _trechos(peca))).strip()
    t = t if len(t) <= n else t[:n].rstrip() + "…"
    return "“%s”" % t


def _nome_peca(peca):
    if peca["tipo"] == "desenho":
        return "o elemento %s" % posixpath.basename(peca.get("arquivo") or "desenhado")
    if peca["tipo"] == "tarja":
        return "a tarja %s" % _trecho_curto(peca)
    if _papel(peca) == "titulo":
        return "o título %s" % _trecho_curto(peca)
    return "o texto %s" % _trecho_curto(peca)


def _de_peca(peca):
    """'da tarja …', 'do título …', 'do texto …' (o 'de' já contraído com o artigo)."""
    nome = _nome_peca(peca)
    return ("da" if nome.startswith("a ") else "do") + nome[1:]


def _lista(itens):
    itens = [str(i) for i in itens]
    return itens[0] if len(itens) == 1 else "%s e %s" % (", ".join(itens[:-1]), itens[-1])


def _maiuscula(s):
    return s[:1].upper() + s[1:]


def _achado(nivel, regra, card, peca, msg):
    return {"nivel": nivel, "regra": regra, "card": card["id"] if card else None,
            "peca": peca["id"] if peca else None, "msg": msg}


def _lugar_calmo(analise):
    """Descreve a melhor área calma da foto com o vocabulário de foto.descrever; None se não há."""
    calma = (analise or {}).get("calma") or []
    if not calma:
        return None
    cx, cy = _foto._centro(calma[0])
    h = _foto._terco(cx, ("à esquerda", "no centro", "à direita"))
    v = _foto._terco(cy, ("no alto", "no meio", "embaixo"))
    return h if v == "no meio" else "%s, %s" % (h, v)


class _Ctx:
    def __init__(self, projeto, medidas, analises, fundos, fotos=None, adesivos=None):
        self.adesivos = adesivos or {}
        self.marca = _marca.completar(projeto.get("marca") or {})
        self.cards = projeto.get("cards") or []
        self.ideia = (projeto.get("ideia") or "").strip()
        self.analises = analises or {}
        self.fundos = fundos or {}
        self.fotos = fotos or {}
        self.medidas = {(m["card"], m["peca"]): m for m in (medidas or [])}

    def medida(self, card, peca):
        return self.medidas.get((card["id"], peca["id"]))

    def textos(self, card):
        """[(peca, medida)] de textos e tarjas, na ordem das camadas."""
        return [(p, self.medida(card, p)) for p in card.get("pecas", []) if p["tipo"] in ("texto", "tarja")]


# ---------------------------------------------------------------- erros (só oito barram: E1, E2, E3 aqui; E7 a E11 com a margem)

def _e1(ctx):
    for i, card in enumerate(ctx.cards):
        pecas = card.get("pecas", [])
        fundo = _fundo(card)
        for k, p in enumerate(pecas):
            m = ctx.medida(card, p) if p["tipo"] in ("texto", "tarja") else None
            if not m or m["l"] * m["a"] <= 0:
                continue
            if any(q["tipo"] == "recorte" for q in pecas[k + 1:]):
                continue  # palavra atrás da pessoa, de propósito
            abaixo = ([fundo] if fundo.get("tipo") in FOTOS else []) + \
                [q for q in pecas[:k] if q["tipo"] in FOTOS]
            for f in abaixo:
                analise = ctx.analises.get(f.get("arquivo"))
                if not analise or not analise.get("rosto"):
                    continue
                caixa = geometria.img_para_card(analise["rosto"], analise["l"], analise["a"], dict(f, rot=0))
                if caixa is None:
                    continue
                x, y, l, a = caixa
                ex, ey = l * FOLGA_ROSTO, a * FOLGA_ROSTO
                rosto = (x - ex, y - ey, l + 2 * ex, a + 2 * ey)
                if geometria.intersecao((m["x"], m["y"], m["l"], m["a"]), rosto) > 0.02 * m["l"] * m["a"]:
                    lugar = _lugar_calmo(analise)
                    dica = ("mova pra área calma da foto (%s)" % lugar) if lugar else \
                        "mova pra fora do rosto (esta foto não tem área calma: pense em outra foto ou outro enquadramento)"
                    yield _achado("erro", "E1", card, p, "%s do %s está em cima do rosto: %s."
                                  % (_maiuscula(_nome_peca(p)), _nome_card(i, card), dica))
                    break


def _tam_real(p, m):
    """O tamanho com que a letra saiu: no texto em curva, o que ficou depois de encolher pra caber no arco."""
    if m and m.get("tam") is not None:
        return min(_tam(p), m["tam"])
    return _tam(p)


def _e2(ctx):
    for i, card in enumerate(ctx.cards):
        for p, m in ctx.textos(card):
            if _papel(p) == "corpo" and _tam(p) < MIN_CORPO:
                yield _achado("erro", "E2", card, p, "%s do %s está com tamanho %s, pequeno demais pro corpo (mínimo %d): aumente."
                              % (_maiuscula(_nome_peca(p)), _nome_card(i, card), _tam(p), MIN_CORPO))
            elif _em_curva(p) and m and m.get("tam") is not None and _papel(p) != "assinatura" \
                    and _tam_real(p, m) < MIN_CORPO:
                yield _achado("erro", "E2", card, p, "%s do %s está em curva e encolheu pra %s pra caber no arco, pequeno "
                              "demais (mínimo %d): alargue a coluna, aumente a curva ou encurte a linha."
                              % (_maiuscula(_nome_peca(p)), _nome_card(i, card), round(_tam_real(p, m), 1), MIN_CORPO))


def _mediana(imagem, caixa):
    import numpy as np
    x0, y0 = max(0, int(caixa[0])), max(0, int(caixa[1]))
    x1 = min(imagem.width, int(caixa[0] + caixa[2] + 0.999))
    y1 = min(imagem.height, int(caixa[1] + caixa[3] + 0.999))
    if x1 <= x0 or y1 <= y0:
        return None
    pedaco = np.asarray(imagem.convert("RGB").crop((x0, y0, x1, y1))).reshape(-1, 3)
    return tuple(int(v) for v in np.median(pedaco, axis=0))


def _minimo_de_contraste(tam):
    """O contraste mínimo de um texto depende do tamanho da letra: quanto maior, menos ela precisa."""
    if tam >= TAM_TITULO:
        return CONTRASTE_TITULO
    return CONTRASTE_GRANDE if tam >= TAM_GRANDE else CONTRASTE_NORMAL


def _e3(ctx):
    for i, card in enumerate(ctx.cards):
        imagem = ctx.fundos.get(card["id"])
        if imagem is None:
            continue
        for p, m in ctx.textos(card):
            if not m:
                continue
            fundo = _mediana(imagem, (m["x"], m["y"], m["l"], m["a"]))
            if fundo is None:
                continue
            minimo = _minimo_de_contraste(_tam_real(p, m))
            razoes = [geometria.contraste(_trecho_cor(ctx.marca, tr), fundo) for tr in _trechos(p)]
            if razoes and min(razoes) < minimo:
                yield _achado("erro", "E3", card, p,
                              "%s do %s tem pouco contraste com o fundo (%.1f, o mínimo é %.1f): leve o texto pra uma parte da foto que dê contraste (mude o lugar ou o enquadramento), use um bloco chapado (tarja ou painel), ou troque a cor do texto ou do fundo."
                              % (_maiuscula(_nome_peca(p)), _nome_card(i, card), min(razoes), minimo))


# ---------------------------------------------------------------- avisos que já foram erro (ANTIGOS)

def _familia(ctx, voz):
    f = ctx.marca["fontes"].get(voz or "conversa") or ctx.marca["fontes"]["conversa"]
    return f["familia"]


def _a16(ctx):
    """Mais de duas famílias de fonte no card (antigo E4)."""
    for i, card in enumerate(ctx.cards):
        familias = []
        for p, _ in ctx.textos(card):
            for tr in _trechos(p):
                if tr.get("voz") == "extra" and p["tipo"] == "tarja":
                    continue
                fam = _familia(ctx, tr.get("voz"))
                if fam not in familias:
                    familias.append(fam)
        if len(familias) > MAX_FAMILIAS:
            yield _achado("aviso", "A16", card, None, "O %s usa %d famílias de fonte (%s): o normal é no máximo %d."
                          % (_nome_card(i, card), len(familias), ", ".join(familias), MAX_FAMILIAS))


def _a17(ctx):
    """Texto ou tarja que sai do card sem `sangra` (antigo E5)."""
    for i, card in enumerate(ctx.cards):
        for p, m in ctx.textos(card):
            if not m or _sangra(p):
                continue
            if m["x"] < -TOL or m["y"] < -TOL or m["x"] + m["l"] > CARD_L + TOL or m["y"] + m["a"] > CARD_A + TOL:
                yield _achado("aviso", "A17", card, p, "%s do %s sai do card: puxe pra dentro (ou marque como sangra, se for de propósito)."
                              % (_maiuscula(_nome_peca(p)), _nome_card(i, card)))


def _a18(ctx):
    """Uma palavra mais larga que a caixa (antigo E6)."""
    for i, card in enumerate(ctx.cards):
        for p, m in ctx.textos(card):
            if m and m.get("estoura"):
                yield _achado("aviso", "A18", card, p, "Uma palavra %s do %s é mais larga que a caixa: alargue a caixa ou diminua o tamanho."
                              % (_de_peca(p), _nome_card(i, card)))


# ---------------------------------------------------------------- avisos

def _a1(ctx):
    for i, card in enumerate(ctx.cards):
        tams = {round(_tam(p)) for p, _ in ctx.textos(card) if _papel(p) != "assinatura"}
        if len(tams) > MAX_TAMANHOS:
            yield _achado("aviso", "A1", card, None, "O %s usa %d tamanhos de letra (%s): reduza pra no máximo %d."
                          % (_nome_card(i, card), len(tams), ", ".join(str(t) for t in sorted(tams)), MAX_TAMANHOS))


def _grupos(trechos, chave):
    """Quantos grupos de trechos seguidos têm `chave` verdadeira."""
    n, dentro = 0, False
    for tr in trechos:
        if chave(tr):
            n += 0 if dentro else 1
            dentro = True
        else:
            dentro = False
    return n


def _destaques(ctx, p):
    if p["tipo"] == "tarja":
        return 1
    trechos = p.get("trechos") or []
    n = _grupos(trechos, lambda t: t.get("sublinhado")) + _grupos(trechos, lambda t: t.get("marca_texto"))
    pesos = {}
    for tr in trechos:
        c = _trecho_cor(ctx.marca, tr)
        pesos[c] = pesos.get(c, 0) + len(tr.get("t", "").strip())
    if pesos:
        dominante = max(pesos, key=lambda c: pesos[c])
        n += _grupos(trechos, lambda t: _trecho_cor(ctx.marca, t) != dominante)
    return n


DESTAQUES_DE_RUIDO = 4    # mais de um destaque pode (um manda, os outros apoiam); a partir daqui é ruído


def _a2(ctx):
    for i, card in enumerate(ctx.cards):
        total = sum(_destaques(ctx, p) for p, _ in ctx.textos(card))
        if total >= DESTAQUES_DE_RUIDO:
            yield _achado("aviso", "A2", card, None,
                          "O %s tem %d destaques (sublinhado, marca-texto, cor diferente, tarja): com quatro ou mais já "
                          "é ruído. Deixe um mandar e só o que apoia ele; tire o resto." % (_nome_card(i, card), total))


def _ate_as_bordas(caixa):
    """Quanto falta da caixa (x, y, l, a) até cada borda do card, na ordem de LADOS; negativo: passou dela."""
    x, y, l, a = caixa
    return (x, y, CARD_L - (x + l), CARD_A - (y + a))


def _tem_caixa(p):
    return all(_numero(p.get(k)) for k in ("x", "y", "l", "a"))


def _numero(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def _moldura(card):
    """A moldura do card: uma `forma` `ret` só de contorno que abraça o card (a menos de 8 px das quatro bordas)."""
    for p in card.get("pecas", []):
        if p["tipo"] == "forma" and p.get("forma") == "ret" and not p.get("cor") and p.get("contorno") \
                and _tem_caixa(p) and all(abs(d) < FOLGA_DA_MOLDURA for d in _ate_as_bordas(_caixa_reta(p))):
            return p
    return None


def _margens(ctx, card):
    """(a margem de cada lado, na ordem de LADOS; se ela vem da moldura). A da marca vale nos quatro lados; em card
    com moldura ela se conta da borda de dentro do traço, com 72 px dali, e nunca fica menor que a da marca."""
    margem = ctx.marca["margem"]
    moldura = _moldura(card)
    if moldura is None:
        return (margem,) * 4, False
    esp = moldura["contorno"].get("esp") or 0
    lados = tuple(max(margem, max(d, 0) + esp + MARGEM_DA_MOLDURA) for d in _ate_as_bordas(_caixa_reta(moldura)))
    return lados, any(v > margem for v in lados)


def _caixa_reta(p):
    """A caixa de uma forma, foto ou desenho pra conta das bordas: a dela, sem a rotação, se a inclinação é leve
    (a ponta que 3 graus empurram pra fora não é invasão); torta de verdade, a caixa reta que a contém."""
    x, y, l, a = p["x"], p["y"], p["l"], p["a"]
    if _sombra_assada(p):       # a folga que o `cm editorial` deixa pra sombra caber não é a caixa que se vê
        m = _editorial.MARGEM_SOMBRA
        x, y, l, a = x + m, y + m, l - 2 * m, a - 2 * m
    rot = p.get("rot") or 0
    if abs(rot) <= ROT_LEVE:
        return (x, y, l, a)
    return geometria.caixa_girada(x, y, l, a, x + l / 2.0, y + a / 2.0, rot)


def _sombra_assada(p):
    """O desenho do `cm editorial` com a sombra assada (janela, polaroide, post, teclas): a caixa dele tem
    MARGEM_SOMBRA px de folga em volta da forma."""
    svg = p.get("svg") if p["tipo"] == "desenho" else None
    m = _editorial.MARGEM_SOMBRA
    return isinstance(svg, str) and '<filter id="s"' in svg and min(p["l"], p["a"]) > 2 * m


def _caixa_do_texto(p, m):
    """A caixa medida de um texto ou tarja pra conta da margem. Tarja ou texto levemente tortos contam sem a
    rotação (a ponta que 3 graus empurram pra fora não é invasão)."""
    rot = p.get("rot") or 0
    if not rot or abs(rot) > ROT_LEVE:
        return _caixa(m)
    if p["tipo"] == "tarja" and m.get("largura") and m.get("altura"):
        cx, cy = m["x"] + m["l"] / 2.0, m["y"] + m["a"] / 2.0
        return (cx - m["largura"] / 2.0, cy - m["altura"] / 2.0, m["largura"], m["altura"])
    if p["tipo"] == "texto" and not _em_curva(p) and _numero(p.get("x")) and _numero(p.get("y")) \
            and m.get("largura") and m.get("altura"):
        return _tinta_sem_giro(p, m, rot)
    return _caixa(m)


def _tinta_sem_giro(p, m, rot):
    """A tinta do texto sem a rotação. A medida do texto girado é a caixa reta que contém a tinta girada em volta
    do centro da peça (x + largura/2, y + altura/2): desfaz o giro no centro e no tamanho."""
    t = math.radians(rot)
    c, sn = math.cos(t), abs(math.sin(t))
    W, H = m["l"], m["a"]
    den = c * c - sn * sn
    w = max((W * c - H * sn) / den, 0)
    h = max((H * c - W * sn) / den, 0)
    px, py = p["x"] + m["largura"] / 2.0, p["y"] + m["altura"] / 2.0
    gx, gy = m["x"] + W / 2.0 - px, m["y"] + H / 2.0 - py       # o centro girado, relativo ao pivô
    cx = px + gx * math.cos(-t) - gy * math.sin(-t)
    cy = py + gx * math.sin(-t) + gy * math.cos(-t)
    return (cx - w / 2.0, cy - h / 2.0, w, h)


def _caixa_texto_bloco(p, m):
    """A caixa de um texto pro alinhamento e a folga: alinhado à esquerda, a coluna (x..x+l), porque a esquerda é
    a linha que ele tem; centralizado ou à direita, a tinta medida (sem a rotação leve), porque a coluna é só uma
    conta e o que se vê é o texto."""
    tinta = _caixa_do_texto(p, m)
    if (p.get("alinhamento") or "esq") in ("centro", "dir") or not _numero(p.get("l")):
        return tinta
    return (p["x"], tinta[1], p["l"], tinta[3])


def _logo_da_assinatura(ctx, p):
    """A peça é o logo que assina o card (o `desenho` com o arquivo de `marca.assinatura`)?"""
    assinatura = ctx.marca.get("assinatura") or {}
    return p["tipo"] == "desenho" and assinatura.get("tipo") == "logo" and bool(p.get("arquivo")) \
        and p.get("arquivo") == assinatura.get("arquivo")


def _topo_da_assinatura_do_pe(ctx, card):
    """O y do topo da assinatura que está no pé do card (texto de papel assinatura, ou o logo); None se não há."""
    topos = []
    for p in card.get("pecas", []):
        if p["tipo"] == "texto" and p.get("papel") == "assinatura":
            m = ctx.medida(card, p)
            y = m["y"] if m else p.get("y")
        elif _logo_da_assinatura(ctx, p):
            y = p.get("y")
        else:
            continue
        if _numero(y) and y > PE_DO_CARD:
            topos.append(y)
    return min(topos) if topos else None


def _cobre_o_card(caixa):
    return all(d <= TOL_BORDA for d in _ate_as_bordas(caixa))


def _encosta_na_borda(caixa):
    return any(d <= TOL_BORDA for d in _ate_as_bordas(caixa))


def _caixas_da_peca(ctx, card, p):
    """As caixas que dizem onde a peça está: no texto, a coluna e a tinta medida; na tarja, a caixa medida; no
    resto, a caixa reta. [] quando não dá pra saber (texto sem medida, peça sem caixa)."""
    if p["tipo"] in ("texto", "tarja"):
        m = ctx.medida(card, p)
        if not m:
            return []
        caixas = [_caixa_do_texto(p, m)]
        if p["tipo"] == "texto" and _numero(p.get("x")) and _numero(p.get("l")):
            caixas.append((p["x"], caixas[0][1], p["l"], caixas[0][3]))
        return caixas
    return [_caixa_reta(p)] if _tem_caixa(p) else []


def _sangra_valida(ctx, card, p):
    """`sangra: true` só vale na peça que encosta na borda do card (até TOL_BORDA) ou passa dela. Sem medida,
    vale o que está escrito."""
    if not _sangra(p):
        return False
    caixas = _caixas_da_peca(ctx, card, p)
    return not caixas or any(_encosta_na_borda(c) for c in caixas)


def _sangra_solta(ctx, i, card):
    """E7 próprio: a peça marcou `sangra` mas não encosta em borda nenhuma."""
    for p in card.get("pecas", []):
        if _sangra(p) and not _sangra_valida(ctx, card, p):
            caixa = _caixas_da_peca(ctx, card, p)[0]
            perto = min(range(4), key=lambda n: _ate_as_bordas(caixa)[n])
            yield _achado("erro", "E7", card, p,
                          "%s do %s marcou `sangra` mas não encosta na borda (está a %d px %s): encoste na borda "
                          "(%s) ou tire o `sangra` e respeite a margem."
                          % (_maiuscula(_nome_qualquer(p)), _nome_card(i, card), _px(_ate_as_bordas(caixa)[perto]),
                             LADOS[perto], _encostar(p, caixa, perto)))


def _encostar(p, caixa, n):
    """'o x pra 0', 'a largura pra 510'…: o que encosta a peça na borda do lado n (a caixa medida anda junto)."""
    d = _ate_as_bordas(caixa)[n]
    if n == 0:
        return "o x pra %d" % _px(p["x"] - d)
    if n == 1:
        return "o y pra %d" % _px(p["y"] - d)
    if p["tipo"] in ("texto", "tarja") or not _numero(p.get("l")):
        return ("o x pra %d" % _px(p["x"] + d)) if n == 2 else ("o y pra %d" % _px(p["y"] + d))
    return ("a largura pra %d" % _px(p["l"] + d)) if n == 2 else ("a altura pra %d" % _px(p["a"] + d))


NOMES_NA_BORDA = {"forma": "O painel", "foto": "A foto", "desenho": "O elemento", "video": "O vídeo"}


def _nome_na_borda(p):
    """'A foto x.jpg', 'O elemento mascote.png', 'O painel': a peça sem texto, dita pelo arquivo quando tem um."""
    arquivo = os.path.basename(p.get("arquivo") or "")
    if p["tipo"] == "forma" and p.get("forma") not in (None, "ret"):
        return "A forma"            # a bolinha, a elipse: não é painel
    return NOMES_NA_BORDA[p["tipo"]] + (" " + arquivo if arquivo else "")


def _px(v):
    """Um número de px pra mensagem: inteiro, sem '.0'."""
    return int(round(v))


def _quase_encostando(ctx, i, card):
    """Painel, foto, elemento e vídeo: ou sangram (tocam a borda do card ou passam dela, ou levam `sangra: true`)
    ou respeitam a margem. A mensagem dá os dois números que resolvem: o que recua pra margem e o que encosta."""
    margem = ctx.marca["margem"]
    pecas = card.get("pecas", [])
    escondidas = _atras_da_moldura(ctx, card)     # o que vem antes da moldura com furo fica atrás dela
    for k, p in enumerate(pecas):
        if k < escondidas or p["tipo"] not in NOMES_NA_BORDA or not _tem_caixa(p) or _logo_da_assinatura(ctx, p) \
                or _sangra(p):
            continue
        if p["tipo"] == "forma" and (p.get("forma") == "linha" or not p.get("cor")):
            continue        # fio e forma só de contorno (a moldura) não são painel
        caixa = _caixa_reta(p)
        if _cobre_o_card(caixa):
            continue
        lados = [(n, d) for n, d in enumerate(_ate_as_bordas(caixa)) if TOL_BORDA < d < margem - TOL_BORDA]
        if not lados:
            continue
        perto = ["a %d px %s" % (d, LADOS[n]) for n, d in lados]
        perto_de = {n for n, _ in lados}
        recua = _numeros_da_borda(p, caixa, perto_de, margem, margem)
        encosta = _numeros_da_borda(p, caixa, perto_de, 0, margem)
        yield _achado("erro", "E7", card, p,
                      "%s do %s está quase encostando na borda (%s): recue pra margem de %d px (%s) ou sangre até a "
                      "borda (%s)." % (_nome_na_borda(p), _nome_card(i, card), _lista(perto), margem, _lista(recua),
                                       _lista(encosta)))


def _numeros_da_borda(p, caixa, lados, margem, margem_real):
    """O x, o y, a largura e a altura que levam os `lados` da caixa pra `margem` px da borda (0: encosta), com os
    dois lados de um eixo contados juntos (o y que desce encurta a altura também). A caixa pode ser menor que a
    peça (a sombra assada do desenho editorial): a diferença vai junto."""
    x, y, l, a = caixa
    dx, dy = x - p["x"], y - p["y"]             # da peça até a caixa que se vê
    dl, da = p["l"] - l, p["a"] - a
    margem_do = (margem, margem, CARD_L - margem, CARD_A - margem)     # na ordem de LADOS

    def eixo(ini, fim, lado_ini, lado_fim, total, outra_margem):
        """(início, fim) novos num eixo. Um lado só: a peça anda inteira, se o outro lado continua na margem ou
        além; senão (ele encostaria, sangraria ou cairia na faixa da margem), ou com os dois lados, ela encolhe ou
        cresce."""
        if lado_ini in lados and lado_fim in lados:
            return margem_do[lado_ini], margem_do[lado_fim]
        if lado_ini in lados:
            novo = margem_do[lado_ini]
            resto = total - (fim + novo - ini)
            return (novo, fim + novo - ini) if resto >= outra_margem - TOL_BORDA else (novo, fim)
        if lado_fim in lados:
            novo = margem_do[lado_fim]
            resto = ini + novo - fim
            return (ini + novo - fim, novo) if resto >= outra_margem - TOL_BORDA else (ini, novo)
        return ini, fim

    x0, x1 = eixo(x, x + l, 0, 2, CARD_L, margem_real)
    y0, y1 = eixo(y, y + a, 1, 3, CARD_A, margem_real)
    partes = []
    if _px(x0) != _px(x):
        partes.append("o x pra %d" % _px(x0 - dx))
    if _px(y0) != _px(y):
        partes.append("o y pra %d" % _px(y0 - dy))
    if _px(x1 - x0) != _px(l):
        partes.append("a largura pra %d" % _px(x1 - x0 + dl))
    if _px(y1 - y0) != _px(a):
        partes.append("a altura pra %d" % _px(y1 - y0 + da))
    return partes


def _base(p, caixa):
    """(x, y) de onde as contas da mensagem partem: no texto, a caixa medida (é a coluna); na tarja, o x e o y
    escritos na peça (o x dela depende da `ancora`), que andam junto com a caixa."""
    if p["tipo"] == "texto":
        return caixa[0], caixa[1]
    return p["x"], p["y"]


def _onde_cabe(p, caixa, margens, fora=(0, 1, 2, 3)):
    """O que muda na peça pra caixa (de um texto ou tarja) caber na área segura: ['o x pra 108', …]. Só os lados
    em `fora` contam como invadidos; a largura da área segura vem das margens dos dois lados."""
    x, y, l, a = caixa
    esq, cima, dir_, baixo = margens
    bx, by = _base(p, caixa)
    passa_esq = esq - x if 0 in fora else -CARD_L         # positivo: invade
    passa_dir = x + l - (CARD_L - dir_) if 2 in fora else -CARD_L
    passa_cima = cima - y if 1 in fora else -CARD_A
    passa_baixo = y + a - (CARD_A - baixo) if 3 in fora else -CARD_A
    area = CARD_L - esq - dir_
    partes = []
    if p["tipo"] == "texto" and not _em_curva(p):
        # a coluna: o x encosta na margem e a largura encolhe até a margem do outro lado
        # o x e a largura são os da coluna (o texto alinhado à direita ou no centro anda com ela)
        cx = p["x"] if _numero(p.get("x")) and _numero(p.get("l")) else bx
        inicio = math.ceil(cx + max(passa_esq, 0) - TOL)
        if passa_esq > TOL:
            partes.append("o x pra %d" % inicio)
        if passa_dir > TOL:
            partes.append("a largura pra %d" % math.floor(CARD_L - dir_ - max(inicio, cx) + TOL))
    elif (passa_esq > TOL or passa_dir > TOL) and l > area + TOL:
        # nenhum x resolve: a tarja é mais larga que a área segura
        partes.append("a largura da tarja (`l` %d: o texto quebra dentro dela) ou um texto mais curto" % _px(area)
                      if p["tipo"] == "tarja" else "um texto mais curto ou menor (a peça é mais larga que a área segura)")
    elif passa_esq > TOL:
        partes.append("o x pra %d" % math.ceil(bx + passa_esq - TOL))
    elif passa_dir > TOL:
        partes.append("o x pra %d" % math.floor(bx - passa_dir + TOL))
    if passa_cima > TOL:
        partes.append("o y pra %d ou mais" % math.ceil(by + passa_cima - TOL))
    if passa_baixo > TOL:
        partes.append("o y pra %d ou menos" % math.floor(by - passa_baixo + TOL))
    return partes


def _e7(ctx):
    """Margem (antigo A3): texto ou tarja fora da área segura, texto colado na assinatura do pé, e painel, foto,
    elemento ou vídeo quase encostando na borda. Barra: a mensagem diz o número que resolve."""
    for i, card in enumerate(ctx.cards):
        margens, da_moldura = _margens(ctx, card)
        assinatura = _topo_da_assinatura_do_pe(ctx, card)
        for p, m in ctx.textos(card):
            if not m:
                continue
            e_assinatura = _papel(p) == "assinatura"
            caixa = _caixa_do_texto(p, m)
            fim = caixa[1] + caixa[3]
            limite = None if assinatura is None else assinatura - RESPIRO_DA_ASSINATURA
            colado = not e_assinatura and limite is not None and fim > limite + TOL
            if colado:
                onde = "termina a %d px da assinatura" % int(assinatura - fim) if fim <= assinatura \
                    else "desce até a altura da assinatura"
                yield _achado("erro", "E7", card, p,
                              "%s do %s %s (o mínimo é %d px acima dela): o texto está colado na assinatura, suba o "
                              "bloco (o y pra %d ou menos) ou encurte."
                              % (_maiuscula(_nome_peca(p)), _nome_card(i, card), onde, RESPIRO_DA_ASSINATURA,
                                 math.floor(_base(p, caixa)[1] - (fim - limite) + TOL)))
            if _sangra(p):
                continue        # a que encosta passa; a solta leva o E7 dela (_sangra_solta)
            faltas = _ate_as_bordas(caixa)
            # a assinatura mora na faixa da margem em cima e embaixo (o pé, o cabeçalho), mas não dos lados
            lados = (0, 2) if e_assinatura else range(4)
            fora = [n for n in lados if faltas[n] < margens[n] - TOL and not (colado and LADOS[n] == "embaixo")]
            if fora:
                yield _invade(i, card, p, caixa, margens, fora, da_moldura)
        for achado in _logo_fora_da_margem(ctx, i, card, margens, da_moldura):
            yield achado
        for achado in _sangra_solta(ctx, i, card):
            yield achado
        for achado in _quase_encostando(ctx, i, card):
            yield achado


def _invade(i, card, p, caixa, margens, fora, da_moldura):
    nome = _maiuscula(_nome_peca(p)) if p["tipo"] in ("texto", "tarja") else _nome_na_borda(p)
    return _achado("erro", "E7", card, p, "%s do %s invade a margem de %d px%s %s: %s%s."
                   % (nome, _nome_card(i, card), max(margens[n] for n in fora),
                      " (contada de dentro da moldura)" if da_moldura else "", _lista(LADOS[n] for n in fora),
                      "mude " + _lista(_onde_cabe(p, caixa, margens, fora)),
                      " (ou sangre: encoste na borda e marque `sangra`)" if _papel(p) == "assinatura"
                      or p["tipo"] == "desenho" else ""))


def _logo_fora_da_margem(ctx, i, card, margens, da_moldura):
    """O logo que assina respeita a margem da esquerda e da direita, como o texto da assinatura."""
    for p in card.get("pecas", []):
        if not _logo_da_assinatura(ctx, p) or not _tem_caixa(p) or _sangra(p):
            continue
        caixa = _caixa_reta(p)
        faltas = _ate_as_bordas(caixa)
        fora = [n for n in (0, 2) if faltas[n] < margens[n] - TOL]
        if fora:
            yield _invade(i, card, p, caixa, margens, fora, da_moldura)


def _nome_qualquer(p):
    """O nome de qualquer peça pra mensagem, com artigo minúsculo: 'a foto x.jpg', 'o painel', 'a tarja …'."""
    if p["tipo"] in NOMES_NA_BORDA and p["tipo"] != "desenho":
        nome = _nome_na_borda(p)
        return nome[:1].lower() + nome[1:]
    if p["tipo"] == "recorte":
        return "o recorte %s" % os.path.basename(p.get("arquivo") or "")
    return _nome_bloco(p)


def _painel(p):
    """`forma ret` com cor de preenchimento: o painel, a caixa chapada. A forma fina (até FIO px num dos lados) é
    fio, linha de diagrama: não é painel."""
    return p["tipo"] == "forma" and p.get("forma") == "ret" and bool(p.get("cor")) and _tem_caixa(p) \
        and min(p["l"], p["a"]) > FIO


def _sombras(pecas):
    """Os índices das peças que são a sombra dura (a placa atrás) de outra: uma `forma` posta antes de uma foto,
    vídeo, desenho ou painel, com cada borda a até SOMBRA_DURA px da borda dela e sobrando de um lado só em cada
    eixo (deslocada, do mesmo tamanho até SOMBRA_TAMANHO px, ou maior só pra um canto). A sombra é efeito da peça da
    frente, não um bloco nem uma caixa com folga; a placa que sobra dos dois lados de um eixo é moldura (E9)."""
    saida = set()
    for k, p in enumerate(pecas):
        if p["tipo"] != "forma" or p.get("forma") == "linha" or not _tem_caixa(p):
            continue
        for q in pecas[k + 1:]:
            if not (q["tipo"] in FOTOS or q["tipo"] in ("desenho", "forma")) or not _tem_caixa(q):
                continue
            esq, cima = q["x"] - p["x"], q["y"] - p["y"]
            dir_, baixo = p["x"] + p["l"] - q["x"] - q["l"], p["y"] + p["a"] - q["y"] - q["a"]
            bordas = (esq, cima, dir_, baixo)
            if max(abs(d) for d in bordas) <= SOMBRA_DURA and max(abs(d) for d in bordas) > SOMBRA_TAMANHO \
                    and not (esq > SOMBRA_TAMANHO and dir_ > SOMBRA_TAMANHO) \
                    and not (cima > SOMBRA_TAMANHO and baixo > SOMBRA_TAMANHO):
                saida.add(k)
                break
            if 0 < max(abs(d) for d in bordas) <= SOMBRA_TAMANHO and abs(q["l"] - p["l"]) <= SOMBRA_TAMANHO \
                    and abs(q["a"] - p["a"]) <= SOMBRA_TAMANHO:
                saida.add(k)        # quase do tamanho, um tiquinho deslocada: também é a placa atrás
                break
    return saida


def _atras_da_moldura(ctx, card):
    """O índice da moldura com furo (um desenho de arquivo que cobre o card): o que vem antes dela fica escondido;
    -1 se não há."""
    pecas = card.get("pecas", [])
    k = [n for n, p in enumerate(pecas) if p["tipo"] == "desenho" and p.get("arquivo") and _tem_caixa(p)
         and _cobre_o_card(_caixa_reta(p))]
    return max(k) if k else -1


def _bloco(ctx, card, p):
    """(caixa, bordas) de uma peça que conta pro alinhamento, ou None. `bordas` é {"esq", "dir", "centro", "topo"}
    só com as linhas que a peça tem de verdade: o texto alinhado à esquerda tem só a esquerda (o lado direito dele
    é a borda irregular das linhas); a borda que toca ou passa da borda do card não é linha de alinhamento."""
    if (p.get("rot") and abs(p["rot"]) > ROT_LEVE) or p.get("colagem") or _sangra_valida(ctx, card, p):
        return None
    if p["tipo"] in ("texto", "tarja"):
        m = ctx.medida(card, p)
        if p["tipo"] == "texto":
            if not _numero(p.get("x")) or not _numero(p.get("l")):
                return None
            tinta = _caixa_do_texto(p, m) if m else None
            y = tinta[1] if tinta else p.get("y")
            a = tinta[3] if tinta else (p.get("a") or 0)
            caixa = (p["x"], y if _numero(y) else 0, p["l"], a if _numero(a) else 0)
            al = p.get("alinhamento") or "esq"
            linhas = {"esq": ("esq",), "dir": ("dir",), "centro": ("centro",)}.get(al, ("esq",))
        else:
            if not m:
                return None
            caixa = _caixa_do_texto(p, m)
            linhas = ("esq", "dir", "centro")
    elif p["tipo"] in FOTOS or (p["tipo"] == "desenho") or _painel(p):
        if not _tem_caixa(p):
            return None
        caixa = _caixa_reta(p)
        if p["tipo"] == "desenho" and (_cobre_o_card(caixa) or max(p["l"], p["a"]) <= MIUDO or _logo_da_assinatura(ctx, p)):
            return None     # o fundo desenhado, o objeto pequeno que prende uma junção e o logo (que é a assinatura)
        linhas = ("esq", "dir", "centro")
    else:
        return None
    x, y, l, a = caixa
    bordas = {}
    toca_esq, toca_dir = x <= TOL_BORDA, x + l >= CARD_L - TOL_BORDA
    if "esq" in linhas and not toca_esq:
        bordas["esq"] = x
    if "dir" in linhas and not toca_dir:
        bordas["dir"] = x + l
    if "centro" in linhas and toca_esq == toca_dir:
        bordas["centro"] = x + l / 2.0
    if y > TOL_BORDA:
        bordas["topo"] = y
    return caixa, bordas


def _contem(a, b, tol=DENTRO_DO_PAINEL):
    """A caixa `a` contém a caixa `b` inteira (com `tol` px de folga)."""
    return b[0] >= a[0] - tol and b[1] >= a[1] - tol and b[0] + b[2] <= a[0] + a[2] + tol \
        and b[1] + b[3] <= a[1] + a[3] + tol


def _lado_a_lado(a, b):
    """Sem sobreposição na horizontal e com sobreposição na vertical."""
    separados = a[0] + a[2] <= b[0] or b[0] + b[2] <= a[0]
    return separados and min(a[1] + a[3], b[1] + b[3]) > max(a[1], b[1])


VERBOS_DO_E8 = {"esq": ("começa em x", "encoste %s em x %d"), "dir": ("termina em x", "faça %s terminar em x %d"),
                "centro": ("está centrad%s em x", "centralize %s em x %d"), "topo": ("começa em y", "leve %s pro y %d")}
ORDEM_DO_E8 = ["esq", "dir", "centro", "topo"]


def _tamanhos_diferentes(p, q):
    """Dois textos (ou tarjas) de letra diferente: o topo da caixa não é linha comum (o número grande ao lado do
    item menor se alinha pela linha de base ou pelo centro, no olho)."""
    return p["tipo"] in ("texto", "tarja") and q["tipo"] in ("texto", "tarja") and abs(_tam(p) - _tam(q)) > TOL


def _x_escrito(mover, c, alvo):
    """' (o x dela pra 140)' quando o número que se escreve na peça não é a própria linha: a tarja com `ancora`
    no centro ou à direita, o texto centralizado ou à direita, a borda direita de uma foto."""
    p, _, bordas = mover
    if c == "topo" or not _numero(p.get("x")):
        return ""
    novo = p["x"] + (alvo - bordas[c])
    if _px(novo) == _px(alvo):
        return ""
    return " (o x d%s pra %d)" % ("ela" if _genero(p) == "a" else "ele", _px(novo))


def _e8(ctx):
    """Quase alinhado: dois blocos do mesmo card com a esquerda, a direita, o centro (ou o topo, lado a lado) a
    mais de 2 e até 24 px um do outro. Designer alinha de vez ou desencontra de vez."""
    for i, card in enumerate(ctx.cards):
        margens, _ = _margens(ctx, card)
        linha_da_grade = {"esq": margens[0], "dir": CARD_L - margens[2], "centro": CARD_L / 2.0, "topo": margens[1]}
        pecas = card.get("pecas", [])
        sombras, escondidas = _sombras(pecas), _atras_da_moldura(ctx, card)
        blocos = []
        for n, p in enumerate(pecas):
            b = _bloco(ctx, card, p) if n not in sombras and n >= escondidas else None
            if b:
                blocos.append((p, b[0], b[1]))
        dono = _conteineres(blocos)
        for k, (p, cp, bp) in enumerate(blocos):
            for j in range(k + 1, len(blocos)):
                q, cq, bq = blocos[j]
                if _contem(cp, cq) or _contem(cq, cp):
                    continue        # um dentro do outro: é folga (E9), não alinhamento
                if dono[k] != dono[j]:
                    continue        # o que está dentro de uma caixa se alinha com o que está na mesma caixa
                topo = _lado_a_lado(cp, cq) and not _tamanhos_diferentes(p, q)
                criterios = ["esq", "dir", "centro"] + (["topo"] if topo else [])
                difs = [(abs(bp[c] - bq[c]), c) for c in criterios if c in bp and c in bq]
                if not difs or any(d <= ALINHADO for d, _ in difs):
                    continue        # já alinhados por uma das linhas
                # no empate, a esquerda, depois a direita, depois o centro
                quase = sorted((d, ORDEM_DO_E8.index(c)) for d, c in difs if d <= QUASE_ALINHADO)
                if not quase:
                    continue
                c = ORDEM_DO_E8[quase[0][1]]
                ref, mover = _referencia(c, (p, cp, bp), (q, cq, bq), linha_da_grade[c], margens)
                diz, faz = VERBOS_DO_E8[c]
                alvo = ref[2][c]
                yield _achado("erro", "E8", card, mover[0],
                              "%s do %s %s %d e %s em %s %d: %s%s (ou desencontre de vez, %d px ou mais)."
                              % (_maiuscula(_nome_qualquer(mover[0])), _nome_card(i, card),
                                 diz.replace("%s", _genero(mover[0])), _px(mover[2][c]),
                                 _nome_qualquer(ref[0]), "y" if c == "topo" else "x", _px(alvo),
                                 faz % (_nome_qualquer(mover[0]), _px(alvo)), _x_escrito(mover, c, alvo),
                                 DESENCONTRO))


def _conteineres(blocos):
    """Pra cada bloco, o índice da menor caixa (painel ou desenho) que o contém inteiro; None se está solto no card."""
    saida = []
    for k, (_, c, _) in enumerate(blocos):
        donos = [(o[1][2] * o[1][3], j) for j, o in enumerate(blocos) if j != k and (_painel(o[0]) or o[0]["tipo"] == "desenho")
                 and o[1][2] * o[1][3] > c[2] * c[3] and _contem(o[1], c)]
        saida.append(min(donos)[1] if donos else None)
    return saida


def _referencia(c, a, b, linha, margens):
    """(referência, a que se move) de um par quase alinhado pela linha `c`: fica quem está na linha da grade
    (a margem, o centro do card); senão quem respeita a margem; senão o maior."""
    na_linha = [x for x in (a, b) if abs(x[2][c] - linha) <= ALINHADO]
    if len(na_linha) == 1:
        ref = na_linha[0]
    else:
        dentro = [x for x in (a, b) if all(d >= margens[n] - TOL for n, d in enumerate(_ate_as_bordas(x[1])))]
        if len(dentro) == 1:
            ref = dentro[0]
        else:
            ref = max((a, b), key=lambda x: x[1][2] * x[1][3])
    return ref, (b if ref is a else a)


def _e9(ctx):
    """Folga torta: o painel não abraça o conteúdo (de um lado sobra muito mais que do outro, ou quase encosta)."""
    for i, card in enumerate(ctx.cards):
        pecas = card.get("pecas", [])
        sombras = _sombras(pecas)
        margens, _ = _margens(ctx, card)
        for k, pn in enumerate(pecas):
            if not _painel(pn) or pn.get("colagem") or _sangra(pn) or abs(pn.get("rot") or 0) > ROT_LEVE \
                    or k in sombras:
                continue
            caixa = (pn["x"], pn["y"], pn["l"], pn["a"])
            if any(d <= TOL_BORDA for d in _ate_as_bordas(caixa)):
                continue        # encosta na borda do card: é uma parte do card (o painel do card partido), não caixa
            dentro, sem_medida = [], False
            for j, q in enumerate(pecas[k + 1:], k + 1):
                if j in sombras:
                    continue        # a placa atrás de uma foto lá dentro anda com ela
                b = _caixa_de_conteudo(ctx, card, q)
                if b and _contem(caixa, b):
                    dentro.append((q, b))
                elif b is None and q["tipo"] in ("texto", "tarja") and _numero(q.get("x")) and _numero(q.get("y")) \
                        and _contem(caixa, (q["x"], q["y"], 0, 0)):
                    sem_medida = True       # um texto cai no painel e não foi medido: não dá pra saber a folga
            if not dentro or sem_medida:
                continue
            u = _uniao([b for _, b in dentro])
            esq, cima = u[0] - caixa[0], u[1] - caixa[1]
            dir_, baixo = caixa[0] + caixa[2] - u[2], caixa[1] + caixa[3] - u[3]
            problemas = []
            if min(esq, dir_, cima, baixo) < FOLGA_MINIMA - TOL:
                problemas.append("o conteúdo quase encosta na borda da caixa (folga de %d px; o mínimo é %d)"
                                 % (_px(min(esq, dir_, cima, baixo)), FOLGA_MINIMA))
            if abs(esq - dir_) > FOLGA_TORTA_LADOS:
                problemas.append("sobra %d px à esquerda e %d à direita" % (_px(esq), _px(dir_)))
            if abs(cima - baixo) > FOLGA_TORTA_ALTURA and max(cima, baixo) > FOLGA_PROPORCAO * max(min(cima, baixo), 1):
                problemas.append("sobra %d px em cima e %d embaixo" % (_px(cima), _px(baixo)))
            if not problemas:
                continue
            lado = max(FOLGA_MINIMA, _px(min(esq, dir_)))
            alto = max(FOLGA_MINIMA, _px(cima))
            nova = (_px(u[0] - lado), _px(u[1] - alto), _px(u[2] - u[0] + 2 * lado), _px(u[3] - u[1] + 2 * alto))
            folga = "folga de %d nos quatro lados" % lado if lado == alto else \
                "folga de %d dos lados e %d em cima e embaixo" % (lado, alto)
            fora = [n for n, d in enumerate(_ate_as_bordas(nova)) if d < margens[n] - TOL]
            if fora:
                # a caixa que abraça sairia da margem (o E7 barraria): o painel fica na área segura e o conteúdo
                # vem pra dentro dele
                yield _achado("erro", "E9", card, pn,
                              "%s do %s não abraça o que tem dentro: %s. A caixa que abraça sairia da margem: deixe o "
                              "painel em x %s e traga o conteúdo pra dentro (%s), com %s."
                              % (_maiuscula(_nome_qualquer(pn)), _nome_card(i, card), _lista(problemas),
                                 *_painel_na_margem(nova, u, margens, lado, alto, dentro), folga))
                continue
            yield _achado("erro", "E9", card, pn,
                          "%s do %s não abraça o que tem dentro: %s. Deixe o painel em x %d, y %d, l %d, a %d (%s)."
                          % (_maiuscula(_nome_qualquer(pn)), _nome_card(i, card), _lista(problemas),
                             nova[0], nova[1], nova[2], nova[3], folga))


def _painel_na_margem(nova, u, margens, lado, alto, dentro):
    """(caixa do painel dita na mensagem, o que muda no conteúdo) quando a caixa que abraça sairia da margem: o
    painel encolhe até a área segura e o conteúdo encolhe junto, pra caber com a mesma folga."""
    x0 = max(nova[0], margens[0])
    y0 = max(nova[1], margens[1])
    x1 = min(nova[0] + nova[2], CARD_L - margens[2])
    y1 = min(nova[1] + nova[3], CARD_A - margens[3])
    painel = "%d, y %d, l %d, a %d" % (_px(x0), _px(y0), _px(x1 - x0), _px(y1 - y0))
    cx0, cx1 = x0 + lado, x1 - lado
    textos = [q for q, _ in dentro if q["tipo"] == "texto"]
    if len(dentro) == 1 and textos:
        conteudo = "o texto em x %d, l %d" % (_px(cx0), _px(cx1 - cx0))
        if _px(y0 + alto) != _px(u[1]):
            conteudo += ", y %d" % _px(y0 + alto)
    else:
        conteudo = "o conteúdo entre x %d e x %d" % (_px(cx0), _px(cx1))
        if _px(y0 + alto) != _px(u[1]):
            conteudo += ", a partir de y %d" % _px(y0 + alto)
    return painel, conteudo


def _caixa_de_conteudo(ctx, card, q):
    """A caixa de uma peça que pode estar dentro de um painel: texto pela coluna (x..x+l) e a altura medida, tarja
    pela caixa medida, o resto pela caixa dele (sem a rotação, se é leve)."""
    if q["tipo"] == "texto":
        m = ctx.medida(card, q)
        if not m or not _numero(q.get("x")) or not _numero(q.get("l")):
            return None
        x, y, l, a = _caixa_texto_bloco(q, m)
        # a meia entrelinha de cima e de baixo é ar da linha, não tinta: a folga se conta da letra
        meia = max(((_campos(q).get("entrelinha") or 1.2) - 1) * _tam(q) / 2.0, 0)
        if a > 2 * meia:
            y, a = y + meia, a - 2 * meia
        return (x, y, l, a)
    if q["tipo"] == "tarja":
        m = ctx.medida(card, q)
        return _caixa_do_texto(q, m) if m else None
    if q["tipo"] == "forma" and not _painel(q):
        return None         # fio, contorno, bolinha: acabamento da caixa, não conteúdo
    return _caixa_reta(q) if _tem_caixa(q) else None


def _eixo_da_assinatura(ctx, card, p):
    """(x, y) de onde a assinatura encosta: a borda do lado do alinhamento (o centro, se centralizada)."""
    m = ctx.medida(card, p) if p["tipo"] == "texto" else None
    x, l = p.get("x"), p.get("l") or 0
    y = m["y"] if m else p.get("y")
    if not _numero(x) or not _numero(y):
        return None
    if p["tipo"] == "texto":
        al = p.get("alinhamento") or "esq"
        x = x + l if al == "dir" else x + l / 2.0 if al == "centro" else x
    return (x, y)


def _padrao(valores):
    """O valor mais comum (dentro de 2 px); no empate, o que aparece primeiro."""
    return max(valores, key=lambda v: (sum(1 for w in valores if abs(w - v) <= ALINHADO), -valores.index(v)))


def _a23(ctx):
    """Série desalinhada: o título que começa num x diferente por poucos px de um card pro outro. O padrão é o
    valor mais comum. (A assinatura que muda de lugar é o E11.)"""
    titulos = []
    for i, card in enumerate(ctx.cards):
        for p in card.get("pecas", []):
            if p["tipo"] == "texto" and p.get("papel") == "titulo" and not _sangra(p) \
                    and (p.get("alinhamento") or "esq") == "esq" and _numero(p.get("x")):
                titulos.append((i, card, p, p["x"]))
                break
    if len(titulos) < 2:
        return
    padrao = _padrao([t[3] for t in titulos])
    for i, card, p, x in titulos:
        if ALINHADO < abs(x - padrao) <= QUASE_ALINHADO:
            yield _achado("aviso", "A23", card, p,
                          "%s do %s começa em x %d, e nos outros cards o título começa em x %d: use o mesmo x "
                          "(a série se alinha numa grade só)." % (_maiuscula(_nome_peca(p)), _nome_card(i, card),
                                                                 _px(x), _px(padrao)))


def _e_assinatura(ctx, p):
    """A peça assina o card: texto de papel assinatura, tarja com o texto de papel assinatura, ou o logo."""
    if p["tipo"] in ("texto", "tarja"):
        return _papel(p) == "assinatura"
    return _logo_da_assinatura(ctx, p)


def _estilo_da_assinatura(p):
    """O que não muda na assinatura de um card pro outro: o tipo de peça e a letra (tamanho, voz, peso, caixa,
    espaço entre letras, alinhamento). A cor pode trocar com o fundo, pra dar contraste."""
    if p["tipo"] == "desenho":
        return ("logo", p.get("arquivo"), p.get("l"), p.get("a"))
    c = _campos(p)
    trechos = tuple((tr.get("voz"), tr.get("peso"), bool(tr.get("italico"))) for tr in c.get("trechos") or [])
    return (p["tipo"], c.get("tam"), c.get("caixa") or "normal", c.get("espaco_letras") or 0,
            c.get("alinhamento") or "esq", trechos, p.get("cor") if p["tipo"] == "tarja" else None)


def _e11(ctx):
    """Assinatura fixa: o mesmo lugar (x e y), o mesmo estilo e a mesma caixa (solta no card, ou num cartão) em
    todos os cards. Mudar de canto, entrar num cartão ou numa tarja num card só é erro."""
    assinaturas = []
    for i, card in enumerate(ctx.cards):
        pecas = card.get("pecas", [])
        for k, p in enumerate(pecas):
            if not _e_assinatura(ctx, p):
                continue
            eixo = _eixo_da_assinatura(ctx, card, p)
            if not eixo:
                break
            caixa = _caixa_de_conteudo(ctx, card, p) or (eixo[0], eixo[1], 0, 0)
            num_cartao = any(_painel(q) and _contem(_caixa_reta(q), caixa) for q in pecas[:k])
            assinaturas.append((i, card, p, eixo, _estilo_da_assinatura(p), num_cartao))
            break
    if len(assinaturas) < 2:
        return
    px = _padrao([a[3][0] for a in assinaturas])
    py = _padrao([a[3][1] for a in assinaturas])
    estilos = [a[4] for a in assinaturas]
    estilo = max(estilos, key=lambda e: (estilos.count(e), -estilos.index(e)))
    cartoes = [a[5] for a in assinaturas]
    cartao = max(cartoes, key=lambda c: (cartoes.count(c), -cartoes.index(c)))
    for i, card, p, (x, y), est, num_cartao in assinaturas:
        mudou = []
        if abs(x - px) > ALINHADO:
            mudou.append("o x %d (nos outros, %d)" % (_px(x), _px(px)))
        if abs(y - py) > ALINHADO:
            mudou.append("o y %d (nos outros, %d)" % (_px(y), _px(py)))
        if est != estilo:
            mudou.append("o estilo (a peça, o tamanho ou a letra não são os dos outros cards)")
        if num_cartao != cartao:
            mudou.append("dentro de um cartão" if num_cartao else "fora do cartão em que ela fica nos outros")
        if mudou:
            yield _achado("erro", "E11", card, p,
                          "A assinatura do %s mudou: %s. Ela fica igual em todos os cards: mesmo x, mesmo y, mesmo "
                          "estilo e mesma caixa. Se falta contraste no pé, escureça a foto ali (película ou degradê), "
                          "nunca mude a assinatura." % (_nome_card(i, card), _lista(mudou)))


def _gira(p):
    """A peça conta como girada pro E10 e o A24: conteúdo torto (texto, tarja, foto, vídeo, painel, desenho
    feito em svg). Fica de fora o que a colagem montou, o objeto recortado e o elemento da marca (desenho de
    arquivo), o fio e o giro em quartos de volta (estrutura)."""
    if p.get("colagem") or p["tipo"] == "recorte" or (p["tipo"] == "desenho" and p.get("arquivo")):
        return False
    if p["tipo"] == "forma" and p.get("forma") == "linha":
        return False
    return True


def _rot(p):
    r = p.get("rot") or 0
    return 0 if abs(r) % 90 < TOL or abs(r) % 90 > 90 - TOL else r


def _pecas_que_giram(ctx, card):
    """[(peça, caixa)] das peças de conteúdo do card que podem girar, com a caixa sem a rotação."""
    pecas = card.get("pecas", [])
    escondidas = _atras_da_moldura(ctx, card)
    saida = []
    for k, p in enumerate(pecas):
        if k < escondidas or not _gira(p):
            continue
        caixa = _caixa_de_conteudo(ctx, card, p) if p["tipo"] in ("texto", "tarja") else \
            (_caixa_sem_giro(p) if _tem_caixa(p) else None)
        if caixa is None or (p["tipo"] != "texto" and _cobre_o_card(caixa)):
            continue
        saida.append((p, caixa))
    return saida


def _caixa_sem_giro(p):
    return _caixa_reta(dict(p, rot=0))


def _e10(ctx):
    """Peças que se sobrepõem com inclinações diferentes: o grupo que gira, gira junto, com o mesmo `rot`."""
    for i, card in enumerate(ctx.cards):
        # o par só conta entre forma, tarja, texto e foto: o enfeite girado (desenho: adesivo, estrela) é recurso
        # da marca enfeitada, e a assinatura (o texto dela e o logo) fica fora
        itens = [(p, c) for p, c in _pecas_que_giram(ctx, card)
                 if p["tipo"] in ("forma", "tarja", "texto", "foto") and not _e_assinatura(ctx, p)]
        for k, (p, a) in enumerate(itens):
            for q, b in itens[k + 1:]:
                if abs(_rot(p) - _rot(q)) <= TOL or geometria.intersecao(a, b) <= 0:
                    continue
                yield _achado("erro", "E10", card, q,
                              "%s do %s (%s) pisa n%s (%s): peças que se sobrepõem giram juntas, com o mesmo "
                              "`rot`, ou ficam as duas retas. Mude o `rot` dela pra %s."
                              % (_maiuscula(_nome_qualquer(q)), _nome_card(i, card), _giro(q),
                                 _nome_qualquer(p), _giro(p), _g(_rot(p))))


def _giro(p):
    return ("girad%s %s graus" % (_genero(p), _g(_rot(p)))) if _rot(p) else "ret" + _genero(p)


def _genero(p):
    return "a" if _nome_qualquer(p).startswith("a ") else "o"


def _g(v):
    return ("%.1f" % v).rstrip("0").rstrip(".").replace(".", ",")


_PEDE_GIRO = re.compile(r"girad|tort[oa]|inclinad|colagem", re.I)


def marca_pede_giro(m):
    """A marca pede peça girada: `enfeite` `enfeitado` (regra 21) ou um recado nas `observacoes` ("etiquetas
    tortas", "peças giradas", "colagem")."""
    m = m or {}
    obs = m.get("observacoes")
    return m.get("enfeite") == "enfeitado" or \
        any(isinstance(o, str) and _PEDE_GIRO.search(o) for o in (obs if isinstance(obs, list) else []))


def _a24(ctx):
    """Rotação demais: mais de uma peça girada num card, ou peça girada em mais de dois cards, na marca que não
    pede peça torta."""
    if marca_pede_giro(ctx.marca):
        return
    com_giro = []
    for i, card in enumerate(ctx.cards):
        giradas = [p for p, _ in _pecas_que_giram(ctx, card) if _rot(p)]
        if giradas:
            com_giro.append((i, card))
        if len(giradas) > 1:
            yield _achado("aviso", "A24", card, giradas[0],
                          "O %s tem %d peças giradas: gire só com pedido ou quando a marca tem isso; orgânico não é "
                          "girar (o orgânico vem da foto e da montagem, com tudo bem alinhado)."
                          % (_nome_card(i, card), len(giradas)))
    if len(com_giro) > 2:
        yield _achado("aviso", "A24", com_giro[0][1], None,
                      "Os cards %s têm peça girada: gire só com pedido ou quando a marca tem isso; orgânico não é "
                      "girar." % _lista(i + 1 for i, _ in com_giro))


def guias(projeto, medidas=None):
    """{card_id: {"margens": [esq, cima, dir, baixo], "assinatura": y | None}}: as linhas que a tela desenha por
    cima do card. A mesma conta do E7: as margens da marca (ou de dentro da moldura) e, se há assinatura no pé,
    o y até onde um texto pode descer (o topo dela menos RESPIRO_DA_ASSINATURA)."""
    ctx = _Ctx(projeto, medidas, {}, {})
    saida = {}
    for card in ctx.cards:
        margens, _ = _margens(ctx, card)
        topo = _topo_da_assinatura_do_pe(ctx, card)
        saida[card["id"]] = {"margens": list(margens),
                             "assinatura": None if topo is None else topo - RESPIRO_DA_ASSINATURA}
    return saida


def _palavras(peca):
    return contar_palavras(_trechos(peca))


def _a4(ctx):
    teto = ctx.marca["texto"]["teto"]
    for i, card in enumerate(ctx.cards):
        n = sum(_palavras(p) for p, _ in ctx.textos(card) if _papel(p) != "assinatura")
        if n > teto:
            yield _achado("aviso", "A4", card, None, "O %s tem %d palavras (o teto da marca é %d): corte texto ou divida em dois cards."
                          % (_nome_card(i, card), n, teto))


def _tem_imagem(card):
    return any(p["tipo"] in FOTOS + ("recorte",) for p in card.get("pecas", []))


def _a5(ctx):
    def cor_do(c):
        """A cor do fundo de um card liso; None se o fundo é foto ou se o card tem foto (em janela, numa parte)."""
        f = _fundo(c)
        if f.get("tipo") != "cor" or _tem_imagem(c):
            return None
        return _marca.cor(ctx.marca, f.get("cor") or "fundo_claro")
    for i in range(1, len(ctx.cards)):
        a, b = cor_do(ctx.cards[i - 1]), cor_do(ctx.cards[i])
        if a and a == b:
            yield _achado("aviso", "A5", ctx.cards[i], None, "O %s e o %s têm o mesmo fundo liso: varie a cor ou use uma foto."
                          % (_nome_card(i - 1, ctx.cards[i - 1]), _nome_card(i, ctx.cards[i])))


def _foto_ou_elemento(peca):
    """Peça foto ou recorte (a pessoa recortada é foto), ou desenho que vem de arquivo (a ilustração ou o elemento da marca)."""
    return peca["tipo"] in FOTOS + ("recorte",) or (peca["tipo"] == "desenho" and bool(peca.get("arquivo")))


def _a6(ctx):
    for i, card in enumerate(ctx.cards):
        if card.get("papel") == "capa" and _fundo(card).get("tipo") not in FOTOS \
                and not any(_foto_ou_elemento(p) for p in card.get("pecas", [])):
            yield _achado("aviso", "A6", card, None, "O %s não tem foto nem elemento da marca: capa com foto prende mais o olhar."
                          % _nome_card(i, card))


def _assinatura_layout(card):
    return (_fundo(card).get("tipo"),
            tuple((p["tipo"], round(p.get("x", 0) / float(GRADE_LAYOUT)), round(p.get("y", 0) / float(GRADE_LAYOUT)))
                  for p in card.get("pecas", [])))


def _a7(ctx):
    grupos = {}
    for i, card in enumerate(ctx.cards):
        if card.get("papel") == "meio":
            grupos.setdefault(_assinatura_layout(card), []).append((i, card))
    for membros in grupos.values():
        if len(membros) >= MIN_LAYOUT_REPETIDO and any(c.get("tipo") != "lista" for _, c in membros):
            pos = ", ".join(str(i + 1) for i, _ in membros)
            yield _achado("aviso", "A7", membros[0][1], None,
                          "Os cards %s têm o mesmo layout: mude a posição das peças em alguns pra criar ritmo." % pos)


def _uniao(caixas):
    """(x0, y0, x1, y1) da união de caixas (x, y, l, a); None se não há nenhuma."""
    if not caixas:
        return None
    return (min(c[0] for c in caixas), min(c[1] for c in caixas),
            max(c[0] + c[2] for c in caixas), max(c[1] + c[3] for c in caixas))


def _lado(ctx, card):
    """'esq', 'dir' ou None (centro, sem texto, ou card de lista) do bloco de título e corpo."""
    if card.get("tipo") == "lista":
        return None
    u = _uniao([(m["x"], m["y"], m["l"], m["a"]) for p, m in ctx.textos(card)
                if m and _papel(p) in ("titulo", "corpo")])
    if u is None:
        return None
    centro = (u[0] + u[2]) / 2.0
    return "esq" if centro < LADO_ESQ else "dir" if centro > LADO_DIR else None


def _a8(ctx):
    seq = []   # [(i, card)] seguidos com o texto do mesmo lado

    def fechar():
        if len(seq) >= MIN_MESMO_LADO:
            lado = "à esquerda" if _lado(ctx, seq[0][1]) == "esq" else "à direita"
            yield _achado("aviso", "A8", seq[0][1], None,
                          "Os cards %s têm o texto do mesmo lado (%s): espelhe um deles pra criar ritmo."
                          % (_lista(i + 1 for i, _ in seq), lado))
    for i, card in enumerate(ctx.cards):
        lado = _lado(ctx, card)
        if lado is None or (seq and _lado(ctx, seq[-1][1]) != lado):
            for a in fechar():
                yield a
            seq = []
        if lado is not None:
            seq.append((i, card))
    for a in fechar():
        yield a


def _caixa_no_card(x, y, l, a):
    x0, y0 = max(0.0, x), max(0.0, y)
    x1, y1 = min(float(CARD_L), x + l), min(float(CARD_A), y + a)
    return (x0, y0, x1 - x0, y1 - y0) if x1 > x0 and y1 > y0 else None


def _a9(ctx):
    for i, card in enumerate(ctx.cards):
        if card.get("tipo") == "texto-literario" or card.get("papel") == "fecho" \
                or _fundo(card).get("tipo") != "cor" or any(p["tipo"] in FOTOS for p in card.get("pecas", [])):
            continue  # o card quieto de propósito (poema, fecho só com a chamada) e o card com foto não contam
        caixas = [(m["x"], m["y"], m["l"], m["a"]) for p, m in ctx.textos(card) if m and _papel(p) != "assinatura"]
        if not caixas:
            continue  # card sem texto não conta
        for p in card.get("pecas", []):
            if p["tipo"] in ("forma", "desenho") and all(k in p for k in ("x", "y", "l", "a")):
                caixas.append(geometria.caixa_girada(p["x"], p["y"], p["l"], p["a"], p["x"] + p["l"] / 2.0,
                                                     p["y"] + p["a"] / 2.0, p.get("rot", 0) or 0))
        caixas = [c for c in (_caixa_no_card(*c) for c in caixas) if c]
        u = _uniao(caixas)
        altura = (u[3] - u[1]) if u else 0
        if altura < MIN_ALTURA_OCUPADA * CARD_A:
            yield _achado("aviso", "A9", card, None,
                          "O conteúdo do %s ocupa só %d%% da altura do card e o resto fica vazio: aumente o texto "
                          "dentro dos tamanhos da marca ou deixe o bloco ocupar o card. Se o vazio for de propósito, "
                          "pode deixar assim." % (_nome_card(i, card), int(100.0 * altura / CARD_A)))   # truncado: 37,9% sai 37%, nunca o limite


def _caixa(m):
    return (m["x"], m["y"], m["l"], m["a"])


def _dentro(menor, maior, fracao=DENTRO_DA_TARJA):
    """A maior parte da caixa `menor` cai dentro da caixa `maior`."""
    area = menor[2] * menor[3]
    return area > 0 and geometria.intersecao(menor, maior) >= fracao * area


def _foto_sob(card, k, caixa):
    """A foto que aparece sob o texto (peça de índice k): a `foto` mais alta abaixo dele que cruza a caixa,
    senão o fundo de foto. None se não há, ou se uma forma cheia entre a foto e o texto a esconde."""
    pecas = card.get("pecas", [])
    achada, indice = None, -1
    for n in range(k - 1, -1, -1):
        p = pecas[n]
        if p["tipo"] in FOTOS and geometria.intersecao(caixa, geometria.caixa_da_peca(p)[:4]) > 0:
            achada, indice = p, n
            break
    if achada is None:
        if _fundo(card).get("tipo") not in FOTOS:
            return None
        achada = _fundo(card)
    for q in pecas[indice + 1:k]:
        if q["tipo"] == "forma" and q.get("forma") != "linha" and q.get("cor") and all(c in q for c in ("x", "y", "l", "a")) \
                and _dentro(caixa, geometria.caixa_girada(q["x"], q["y"], q["l"], q["a"], q["x"] + q["l"] / 2.0,
                                                         q["y"] + q["a"] / 2.0, q.get("rot", 0) or 0), COBRE_TEXTO):
            return None
    return achada


def _luz_da_foto(imagem, f, caixa):
    """(média, desvio-padrão) da luminância (0 a 255) da foto, como está no arquivo, sem tratamento, sob `caixa`
    (em px do card); None se a caixa não pega a foto."""
    import numpy as np
    px, py, pl, pa, _ = geometria.caixa_da_peca(f)
    sx, sy, sl, sa = geometria.janela_da_foto(imagem.width, imagem.height, pl, pa, f.get("enq") or {})
    x0, y0 = max(caixa[0], px), max(caixa[1], py)
    x1, y1 = min(caixa[0] + caixa[2], px + pl), min(caixa[1] + caixa[3], py + pa)
    if x1 <= x0 or y1 <= y0:
        return None
    k = sl / float(pl)
    ix0, iy0 = int(sx + (x0 - px) * k), int(sy + (y0 - py) * k)
    ix1, iy1 = int(sx + (x1 - px) * k + 0.999), int(sy + (y1 - py) * k + 0.999)
    ix0, iy0 = max(0, ix0), max(0, iy0)
    ix1, iy1 = min(imagem.width, ix1), min(imagem.height, iy1)
    if ix1 <= ix0 or iy1 <= iy0:
        return None
    recorte = imagem.convert("L").crop((ix0, iy0, ix1, iy1))
    if max(recorte.size) > LADO_MEDIDA:
        esc = LADO_MEDIDA / float(max(recorte.size))
        recorte = recorte.resize((max(1, round(recorte.width * esc)), max(1, round(recorte.height * esc))))
    pedaco = np.asarray(recorte, dtype=float)
    return float(pedaco.mean()), float(pedaco.std())


def _limite_de_movimento(media):
    """O desvio que a foto aguenta sob um texto, pela média da luminância do pedaço: massa escura aguenta mais."""
    if media <= MEDIA_ESCURA:
        return LIMITE_MOVIMENTO_ESCURO
    if media >= MEDIA_CLARA:
        return LIMITE_MOVIMENTO
    fracao = (media - MEDIA_ESCURA) / (MEDIA_CLARA - MEDIA_ESCURA)
    return LIMITE_MOVIMENTO_ESCURO + fracao * (LIMITE_MOVIMENTO - LIMITE_MOVIMENTO_ESCURO)


def _a10(ctx):
    for i, card in enumerate(ctx.cards):
        tarjas = [_caixa(m) for p, m in ctx.textos(card) if p["tipo"] == "tarja" and m]
        for k, p in enumerate(card.get("pecas", [])):
            m = ctx.medida(card, p) if p["tipo"] == "texto" else None
            if not m or p.get("papel") not in ("titulo", "corpo"):
                continue
            caixa = _caixa(m)
            if any(_dentro(caixa, t) for t in tarjas):
                continue
            f = _foto_sob(card, k, caixa)
            imagem = ctx.fotos.get(f.get("arquivo")) if f else None
            if imagem is None:
                continue
            luz = _luz_da_foto(imagem, f, caixa)
            if luz is not None and luz[1] > _limite_de_movimento(luz[0]):
                # a capa não parte (a foto dela é o card inteiro): as saídas dela são outras
                saida = "leve o bloco pro trecho calmo da foto ou troque o enquadramento; se ainda falta leitura, " \
                    "use um bloco chapado." \
                    if card.get("papel") == "capa" else \
                    "leve o bloco pra área calma, mude o enquadramento, use um bloco chapado, " \
                    "ou ponha um painel liso atrás (card partido)."
                yield _achado("aviso", "A10", card, p, "%s do %s (%s) está sobre uma parte movimentada da foto: %s"
                              % (_maiuscula(_nome_peca(p)), _nome_card(i, card), p["papel"], saida))


def _distancia(a, b):
    """Distância (px) entre duas caixas; 0 se se tocam ou cruzam."""
    dx = max(a[0] - (b[0] + b[2]), b[0] - (a[0] + a[2]), 0)
    dy = max(a[1] - (b[1] + b[3]), b[1] - (a[1] + a[3]), 0)
    return (dx * dx + dy * dy) ** 0.5


def _nome_bloco(peca):
    if _papel(peca) == "assinatura":
        return "a assinatura %s" % _trecho_curto(peca)
    return _nome_peca(peca)


def _a11(ctx):
    for i, card in enumerate(ctx.cards):
        itens = [(p, _caixa(m)) for p, m in ctx.textos(card) if m]
        for k, (p, a) in enumerate(itens):
            for q, b in itens[k + 1:]:
                if (p["tipo"] == "tarja" and _dentro(b, a)) or (q["tipo"] == "tarja" and _dentro(a, b)):
                    continue  # o texto que está dentro da tarja
                menor = min(a[2] * a[3], b[2] * b[3])
                cruza = geometria.intersecao(a, b) > MIN_CRUZAMENTO * menor
                ass = (_papel(p) == "assinatura") != (_papel(q) == "assinatura")
                dist = _distancia(a, b)
                perto_da_assinatura = ass and dist <= FOLGA_ASSINATURA
                if not (cruza or perto_da_assinatura):
                    continue
                dois = "%s e %s" % (_nome_bloco(p), _nome_bloco(q))
                if cruza:
                    msg = "%s do %s se cruzam: afaste um do outro." % (_maiuscula(dois), _nome_card(i, card))
                else:
                    msg = "%s do %s estão a %d px um do outro (o mínimo é %d): dê mais respiro até a assinatura." \
                        % (_maiuscula(dois), _nome_card(i, card), int(dist), FOLGA_ASSINATURA)
                yield _achado("aviso", "A11", card, p, msg)


def _partido(card):
    """Card partido: fundo de cor e uma peça `foto` que cobre parte do card encostada em duas bordas ou mais.

    A foto em janela (não encosta em borda) e a foto que cobre quase o card todo ficam de fora."""
    if _fundo(card).get("tipo") != "cor":
        return False
    for p in card.get("pecas", []):
        if p["tipo"] not in FOTOS or not all(k in p for k in ("x", "y", "l", "a")):
            continue
        caixa = _caixa_no_card(p["x"], p["y"], p["l"], p["a"])
        if caixa is None:
            continue
        x, y, l, a = caixa
        fracao = l * a / float(CARD_L * CARD_A)
        bordas = sum((x <= TOL_BORDA, y <= TOL_BORDA, x + l >= CARD_L - TOL_BORDA, y + a >= CARD_A - TOL_BORDA))
        if PARTIDO_MIN - 1e-9 <= fracao <= PARTIDO_MAX + 1e-9 and bordas >= PARTIDO_BORDAS:
            return True
    return False


def _a12(ctx):
    seq = []   # [(i, card)] partidos seguidos

    def fechar():
        if len(seq) >= MIN_PARTIDOS_SEGUIDOS:
            yield _achado("aviso", "A12", seq[0][1], None,
                          "Os cards %s são todos partidos (foto numa parte, painel liso na outra), um atrás do outro: "
                          "use foto cheia onde a foto tem uma área calma do tamanho do texto, ou foto em janela."
                          % _lista(i + 1 for i, _ in seq))
    for i, card in enumerate(ctx.cards):
        if _partido(card):
            seq.append((i, card))
            continue
        for a in fechar():
            yield a
        seq = []
    for a in fechar():
        yield a


def _a13(ctx):
    """Vídeo que, depois do corte, passa do que o Instagram aceita num card de carrossel."""
    for i, card in enumerate(ctx.cards):
        fundo = _fundo(card)
        for v in ([fundo] if fundo.get("tipo") == "video" else []) + \
                [p for p in card.get("pecas", []) if p["tipo"] == "video"]:
            duracao = (ctx.analises.get(v.get("arquivo")) or {}).get("duracao")
            if not duracao:
                continue
            fim = v.get("fim") if v.get("fim") is not None and v["fim"] < duracao else duracao
            corte = fim - (v.get("inicio") or 0)
            if corte > LIMITE_INSTAGRAM:
                yield _achado("aviso", "A13", card, v if v.get("id") else None,
                              "O vídeo do %s tem %d s depois do corte: o Instagram corta o vídeo de um card de "
                              "carrossel em %d s. Corte (início e fim) até caber." % (_nome_card(i, card),
                                                                                         int(corte + 0.999),
                                                                                         LIMITE_INSTAGRAM))


def _a14(ctx):
    """Película ou degradê numa marca que não trata a foto (`legibilidade` sombra ou suporte, ou o recado dela)."""
    if not _marca.nao_trata_foto(ctx.marca):
        return
    for i, card in enumerate(ctx.cards):
        fundo = _fundo(card)
        fotos = [(fundo, None)] if fundo.get("tipo") in ("foto", "video") else []
        fotos += [(p, p) for p in card.get("pecas", []) if p["tipo"] in ("foto", "video")]
        for f, peca in fotos:
            trat = f.get("trat") or {}
            feito = [nome for campo, nome in (("escurecer", "película"), ("degrade", "degradê"))
                     if _numero(trat.get(campo)) and trat[campo] > 0]
            if feito:
                tipo = "O vídeo" if f["tipo"] == "video" else "A foto"
                onde = tipo + (" de fundo" if peca is None else " %s" % peca.get("id", ""))
                yield _achado("aviso", "A14", card, peca,
                              "%s do %s leva %s, e a marca não trata a foto: tire e mude o enquadramento "
                              "ou use um bloco chapado." % (onde, _nome_card(i, card), " e ".join(feito)))


def _a15(ctx):
    """A ideia visual gravada (`cm conceito --ideia`) não está em nenhuma peça da capa: nenhuma leva `ideia: true`,
    nem o fundo. Só aviso: quem diz se a ideia está ali é quem marca a peça."""
    if not ctx.ideia:
        return
    for i, card in enumerate(ctx.cards):
        if card.get("papel") != "capa":
            continue
        if _fundo(card).get("ideia") is True or any(p.get("ideia") is True for p in card.get("pecas", [])):
            continue
        yield _achado("aviso", "A15", card, None,
                      "Pelas peças marcadas, a ideia visual não aparece na capa (%s): ponha a ideia no %s e marque "
                      'com "ideia": true a peça que a carrega (ou o fundo, se é a foto dele).' % (ctx.ideia, _nome_card(i, card)))


def _em_curva(p):
    return p["tipo"] == "texto" and abs(p.get("curva") or 0) >= 0.5


def _a19(ctx):
    """Texto em curva com marca-texto: a faixa de cor não acompanha a curva (não aparece)."""
    for i, card in enumerate(ctx.cards):
        for p in card.get("pecas", []):
            if _em_curva(p) and any(tr.get("marca_texto") for tr in _trechos(p)):
                yield _achado("aviso", "A19", card, p, "%s do %s está em curva e tem marca-texto: a faixa de cor não "
                              "acompanha a curva e não aparece. Tire o marca-texto ou deixe o texto reto."
                              % (_maiuscula(_nome_peca(p)), _nome_card(i, card)))


def _a20(ctx):
    """Texto em curva maior que o arco: o motor encolheu a letra até caber (nenhuma letra some)."""
    for i, card in enumerate(ctx.cards):
        for p, m in ctx.textos(card):
            if _em_curva(p) and m and m.get("tam") is not None and m["tam"] < _tam(p) - 0.5:
                yield _achado("aviso", "A20", card, p, "%s do %s não cabia no arco: o motor reduziu a letra de %s para %s "
                              "pra nenhuma letra sumir. Pra voltar ao tamanho, alargue a coluna, aumente a curva ou "
                              "encurte a linha." % (_maiuscula(_nome_peca(p)), _nome_card(i, card), _tam(p),
                                                     round(m["tam"], 1)))


def borda_de_adesivo(caminho):
    """Que fração da borda de um PNG recortado é branca (0 a 1); None se não tem transparência. Recorte limpo dá
    perto de 0; o recorte com contorno branco de adesivo, perto de 1."""
    from PIL import Image, ImageChops, ImageFilter
    try:
        im = Image.open(caminho)
        im.load()
    except Exception:
        return None
    if "A" not in im.getbands() and im.mode != "P":
        return None
    im = im.convert("RGBA")
    im.thumbnail((ADESIVO_LADO, ADESIVO_LADO))
    alfa = im.getchannel("A").point(lambda v: 255 if v > 128 else 0)
    if alfa.getextrema()[0] == 255:
        return None
    dentro = alfa.filter(ImageFilter.MinFilter(2 * ADESIVO_ANEL + 1))
    anel = ImageChops.subtract(alfa, dentro)
    rgb = im.convert("RGB")
    total = branco = 0
    for (r, g, b), a in zip(rgb.getdata(), anel.getdata()):
        if a:
            total += 1
            if min(r, g, b) >= 225 and max(r, g, b) - min(r, g, b) <= 25:
                branco += 1
    return branco / total if total else None


def _a21(ctx):
    """Objeto ou pessoa recortada (PNG) com contorno branco grosso de adesivo: o recorte da linguagem é limpo."""
    for i, card in enumerate(ctx.cards):
        for p in card.get("pecas", []):
            if p["tipo"] != "desenho" or not p.get("arquivo"):
                continue
            fracao = ctx.adesivos.get(p["arquivo"])
            if fracao is not None and fracao >= ADESIVO_BRANCO:
                yield _achado("aviso", "A21", card, p,
                              "%s do %s tem contorno ou fundo branco (%d%% da borda é branca): use o recorte "
                              "limpo, sem borda de adesivo, com a sombra suave (cm recorte objeto de novo a partir "
                              "da foto)."
                              % (_maiuscula(_nome_peca(p)), _nome_card(i, card), round(fracao * 100)))


def _saturacao_da_borda(imagem):
    """(saturação, luminosidade) medianas da faixa da borda do card (onde quase sempre só há o fundo)."""
    from PIL import ImageStat
    l, a = imagem.size
    f = FAIXA_DO_FUNDO
    hsv = imagem.convert("HSV")
    s, v = [], []
    for caixa in ((0, 0, l, f), (0, a - f, l, a), (0, f, f, a - f), (l - f, f, l, a - f)):
        st = ImageStat.Stat(hsv.crop(caixa))
        s.append(st.median[1])
        v.append(st.median[2])
    s.sort()
    v.sort()
    return s[1] / 255.0, v[1] / 255.0


def _card_de_texto(card):
    """Card de meio cujo conteúdo é texto: tem corpo e nenhuma foto do conteúdo (textura e elemento não contam)."""
    if card.get("papel") == "capa":
        return False
    pecas = card.get("pecas", [])
    if not any(p["tipo"] == "texto" and p.get("papel") == "corpo" for p in pecas):
        return False
    fotos = [p for p in pecas if p["tipo"] in FOTOS + ("recorte",)]
    return not any(not _sem_analise(p.get("arquivo") or "") for p in fotos)


_PAPEL_CLARO = re.compile(r"fundo claro|papel claro|colagem editorial|sem fundo (saturado|colorido|chapado)", re.I)


def marca_de_papel_claro(m):
    """A marca pede o card de texto no papel claro (um recado nas `observacoes`: "fundo claro", "papel claro",
    "colagem editorial", "sem fundo saturado")?"""
    obs = (m or {}).get("observacoes")
    return any(isinstance(o, str) and _PAPEL_CLARO.search(o) for o in (obs if isinstance(obs, list) else []))


def _a22(ctx):
    """Card de texto num fundo de cor forte chapada, na marca de papel claro: a cor forte vem das fotos, dos
    marca-textos e das etiquetas."""
    if not marca_de_papel_claro(ctx.marca):
        return
    for i, card in enumerate(ctx.cards):
        imagem = ctx.fundos.get(card["id"])
        if imagem is None or not _card_de_texto(card):
            continue
        sat, luz = _saturacao_da_borda(imagem)
        if sat >= SATURADO_S and luz >= SATURADO_V:
            yield _achado("aviso", "A22", card, None,
                          "O %s é de texto e está num fundo de cor forte chapada: passe pro papel claro (ou o "
                          "card moldura: fundo pastel com uma janela clara por cima) e leve a cor pro marca-texto, "
                          "as etiquetas e as fotos." % _nome_card(i, card))


def _decimal(v):
    return ("%.1f" % v).replace(".", ",")


def _fotos_do_card(card):
    """[(foto ou fundo, peça ou None)] das fotos e vídeos do card, o fundo primeiro."""
    fundo = _fundo(card)
    itens = [(fundo, None)] if fundo.get("tipo") in FOTOS else []
    return itens + [(p, p) for p in card.get("pecas", []) if p["tipo"] in FOTOS]


def _desfocada_ou_escura(f):
    """A foto entra como fundo de coesão: borrada, ou escurecida a ponto de virar textura."""
    trat = f.get("trat") or {}
    return (_numero(trat.get("desfoque")) and trat["desfoque"] > 0) or \
        (_numero(trat.get("escurecer")) and trat["escurecer"] >= FUNDO_DE_COESAO)


def _nome_da_midia(f):
    return "%s %s" % ("o vídeo" if f["tipo"] == "video" else "a foto", posixpath.basename(f.get("arquivo") or ""))


def _recorte_visivel(ctx, f):
    """(x, y, l, a) em fração da imagem do pedaço da foto que aparece na caixa, pelo `enq`. Sem o tamanho da foto,
    conta como se ela tivesse a proporção da caixa."""
    _, _, pl, pa, _ = geometria.caixa_da_peca(f)
    analise = ctx.analises.get(f.get("arquivo")) or {}
    larg, alt = analise.get("l"), analise.get("a")
    if not (_numero(larg) and _numero(alt)) and ctx.fotos.get(f.get("arquivo")) is not None:
        larg, alt = ctx.fotos[f["arquivo"]].size
    if not (_numero(larg) and _numero(alt)) or larg <= 0 or alt <= 0:
        larg, alt = pl, pa
    if pl <= 0 or pa <= 0:
        return (0.0, 0.0, 1.0, 1.0)
    sx, sy, sl, sa = geometria.janela_da_foto(larg, alt, pl, pa, f.get("enq") or {})
    return (sx / larg, sy / alt, sl / larg, sa / alt)


def _mesmo_pedaco(a, b):
    """Os dois recortes mostram o mesmo pedaço da foto: a área em comum passa de MESMO_PEDACO da menor."""
    menor = min(a[2] * a[3], b[2] * b[3])
    return menor > 0 and geometria.intersecao(a, b) >= MESMO_PEDACO * menor


def _a25(ctx):
    """A mesma foto nítida, no mesmo pedaço, em dois cards ou mais. Pedaços bem diferentes da mesma foto (o
    panorama dividido entre cards) não contam, nem a foto da colagem. O vídeo conta pelo trecho (o mesmo vídeo
    cortado em outro trecho é outra imagem). Textura e elemento (marca/, repertorio/) e o fundo desfocado ou
    escurecido não contam."""
    usos, ordem = {}, []
    for i, card in enumerate(ctx.cards):
        for f, peca in _fotos_do_card(card):
            arq = f.get("arquivo")
            if not arq or _sem_analise(arq) or _desfocada_ou_escura(f) or (peca or {}).get("colagem"):
                continue
            chave = (arq, f.get("inicio") or 0, f.get("fim")) if f["tipo"] == "video" else (arq,)
            if chave not in usos:
                usos[chave] = []
                ordem.append(chave)
            usos[chave].append((i, card, peca, _recorte_visivel(ctx, f)))
    for chave in ordem:
        lista = usos[chave]
        achado = None
        for k, (i, card, peca, r) in enumerate(lista):
            for (j, _, _, r0) in lista[:k]:
                if j != i and _mesmo_pedaco(r, r0):
                    achado = (i, card, peca, r)
                    break
            if achado:
                break
        if not achado:
            continue
        i, card, peca, r = achado
        cards = sorted({j for j, _, _, r0 in lista if _mesmo_pedaco(r, r0)})
        f = (peca or _fundo(card))
        yield _achado("aviso", "A25", card, peca,
                      "%s aparece igual nos cards %s: no mesmo carrossel, cada foto entra uma vez. Troque por outra "
                      "foto. Um pedaço bem diferente da mesma foto (o panorama dividido entre cards) pode; e, se a "
                      "repetição é de propósito pra dar unidade ao miolo, deixe a foto de fundo desfocada ou bem "
                      "escurecida." % (_maiuscula(_nome_da_midia(f)), _lista(j + 1 for j in cards)))


def _vista(f):
    """O que decide quanto a foto estica: o arquivo, a caixa e o enquadramento (o recorte igual à foto dá o mesmo)."""
    enq = f.get("enq") or {}
    return (f.get("arquivo"), tuple(geometria.caixa_da_peca(f)[:4]),
            enq.get("x", 0.5), enq.get("y", 0.5), max(float(enq.get("zoom", 1)), 1.0))


def _a26(ctx):
    """Foto (ou vídeo, ou pessoa recortada) mostrada bem maior que a resolução que tem: sai borrada no card.
    Usa o tamanho da análise (ou da imagem aberta); sem nenhum dos dois, pula. Fundo desfocado não conta."""
    for i, card in enumerate(ctx.cards):
        itens = _fotos_do_card(card)
        vistos = {_vista(f) for f, _ in itens}
        itens += [(p, p) for p in card.get("pecas", []) if p["tipo"] == "recorte" and _vista(p) not in vistos]
        for f, peca in itens:
            arq = f.get("arquivo")
            if not arq or _sem_analise(arq) or (_numero((f.get("trat") or {}).get("desfoque")) and f["trat"]["desfoque"] > 0):
                continue
            analise = ctx.analises.get(arq) or {}
            larg, alt = analise.get("l"), analise.get("a")
            if not (_numero(larg) and _numero(alt)) and ctx.fotos.get(arq) is not None:
                larg, alt = ctx.fotos[arq].size
            if not (_numero(larg) and _numero(alt)) or larg <= 0 or alt <= 0:
                continue
            _, _, pl, pa, _ = geometria.caixa_da_peca(f)
            if pl <= 0 or pa <= 0:
                continue
            _, _, sl, _ = geometria.janela_da_foto(larg, alt, pl, pa, f.get("enq") or {})
            estica = pl / float(sl)
            if estica <= ESTICA_MAX + 1e-9:
                continue
            k = ESTICA_MAX / estica
            g = "o" if f["tipo"] == "video" else "a"
            yield _achado("aviso", "A26", card, peca,
                          "%s do %s tem %d × %d px e aparece esticad%s %s vezes: vai sair borrad%s. Do jeito que "
                          "está enquadrad%s, %s aguenta uma caixa de até %d × %d px; ponha numa janela menor, tire o "
                          "zoom ou peça o arquivo em tamanho maior."
                          % (_maiuscula(_nome_da_midia(f)), _nome_card(i, card), larg, alt, g, _decimal(estica), g, g,
                             "ele" if g == "o" else "ela", int(pl * k), int(pa * k)))


def _a27(ctx):
    """Vídeo que, depois do corte, dura menos de 3 s: passa batido e parece engasgo."""
    for i, card in enumerate(ctx.cards):
        for v, peca in _fotos_do_card(card):
            if v["tipo"] != "video":
                continue
            duracao = (ctx.analises.get(v.get("arquivo")) or {}).get("duracao")
            fim = v.get("fim")
            if fim is None or (duracao and fim > duracao):
                fim = duracao
            if not _numero(fim):
                continue
            corte = fim - (v.get("inicio") or 0)
            if 0 < corte < VIDEO_MINIMO:
                yield _achado("aviso", "A27", card, peca,
                              "O vídeo do %s dura %s s depois do corte: com menos de %d s ele passa batido e parece "
                              "engasgo. Deixe %d s ou mais (início e fim), ou use uma foto."
                              % (_nome_card(i, card), _decimal(corte), VIDEO_MINIMO, VIDEO_MINIMO))


def _a28(ctx):
    """Sombra (a mancha borrada) atrás do texto numa marca que não escolheu esse modo: suja a foto."""
    if ctx.marca.get("legibilidade") == "sombra":
        return
    for i, card in enumerate(ctx.cards):
        for p in card.get("pecas", []):
            if p["tipo"] in ("texto", "tarja") and _campos(p).get("apoio") == "sombra":
                yield _achado("aviso", "A28", card, p,
                              "%s do %s tem sombra atrás da letra, e a marca não pediu: a mancha suja a foto. Tire e "
                              "leve o texto pra uma parte escura ou calma da foto (mude o lugar ou o enquadramento), "
                              "ou use um bloco chapado." % (_maiuscula(_nome_peca(p)), _nome_card(i, card)))


REGRAS = [_e1, _e2, _e3, _e7, _e8, _e9, _e10, _e11, _a1, _a2, _a4, _a5, _a6, _a7, _a8, _a9, _a10, _a11, _a12,
          _a13, _a14, _a15, _a16, _a17, _a18, _a19, _a20, _a21, _a22, _a23, _a24, _a25, _a26, _a27, _a28]

# Só oito regras barram (erro): texto em cima do rosto, letra de corpo pequena demais, pouco contraste, margem,
# quase alinhado, folga torta, peças sobrepostas giradas cada uma de um jeito e a assinatura que muda de lugar. Os códigos que mudaram de nome (erro que virou aviso, e o aviso da margem que virou
# erro) ficam aqui: quem citava o antigo acha o novo (e em regras.md).
ANTIGOS = {"E4": "A16", "E5": "A17", "E6": "A18", "A3": "E7"}


def regras(projeto, medidas, analises, fundos, fotos=None, adesivos=None):
    """Achados {nivel, regra, card, peca, msg}, por card na ordem do projeto, erros antes dos avisos."""
    ctx = _Ctx(projeto, medidas, analises, fundos, fotos, adesivos)
    achados = [a for regra in REGRAS for a in regra(ctx)]
    posicao = {c["id"]: i for i, c in enumerate(ctx.cards)}
    achados.sort(key=lambda a: (posicao.get(a["card"], -1), a["nivel"] != "erro"))  # estável: mantém a ordem das regras
    return achados


# ---------------------------------------------------------------- tudo junto

PASTAS_SEM_ANALISE = ("marca", "repertorio", "recortes")   # o que a marca trouxe, a gaveta particular e os objetos recortados


def _sem_analise(arquivo):
    """O arquivo vem de marca/ (textura, elemento, logo) ou de repertorio/ (elemento da gaveta)? Vale o caminho
    normalizado: `./marca/x` também é."""
    partes = posixpath.normpath(arquivo.replace("\\", "/")).split("/")
    return len(partes) > 1 and partes[0] in PASTAS_SEM_ANALISE


def _fotos_usadas(projeto):
    """Os arquivos de foto que os cards usam, sem repetir. Só o que vem de marca/ ou de repertorio/ (textura,
    elemento) fica de fora: não tem rosto pra proteger nem área calma pra medir. Todo o resto vai pra análise, e o que ela não
    conseguir abrir sai no A0 (`./fotos/x.jpg` e `Fotos/x.jpg` são fotos escritas de outro jeito, não exceção)."""
    usadas = []
    for card in projeto["cards"]:
        itens = ([card["fundo"]] if card.get("fundo", {}).get("tipo") in FOTOS else []) + \
            [p for p in card.get("pecas", []) if p["tipo"] in FOTOS + ("recorte",)]
        for f in itens:
            if f.get("arquivo") and not _sem_analise(f["arquivo"]) and f["arquivo"] not in usadas:
                usadas.append(f["arquivo"])
    return usadas


def _quadros_usados(projeto):
    """{arquivo do vídeo: segundo do quadro parado} (o do primeiro uso no projeto)."""
    from motor import video
    saida = {}
    for card in projeto["cards"]:
        for v in video.videos_do_card(card):
            saida.setdefault(v["arquivo"], video.segundo_do_quadro(v))
    return saida


def rodar(pasta_prj):
    """Mede o projeto, analisa as fotos e aplica as regras."""
    from motor import render
    with render.Sessao(pasta_prj) as s:
        projeto = s.projeto
        medidas = s.medir()
        fundos = {c["id"]: s.fundo_sem_texto(c["id"]) for c in projeto["cards"]}
    analises, falhas = {}, []
    for arquivo in _fotos_usadas(projeto):
        try:
            analises[arquivo] = _foto.analisar(pasta_prj, arquivo)
        except _foto.ErroFoto as e:
            falhas.append("%s (%s)" % (arquivo, e))
    fotos = {}
    quadros = _quadros_usados(projeto)
    for arquivo in _fotos_usadas(projeto):
        try:
            nome = os.path.basename(arquivo)
            if arquivo in quadros:   # vídeo: a imagem que se mede é o quadro parado (o que a prévia mostra)
                from motor import video
                caminho = video.garantir_quadro(pasta_prj, arquivo, quadros[arquivo])
                fotos[arquivo] = _foto._abrir_da_pasta(caminho, nome)
            else:
                fotos[arquivo] = _foto._abrir_da_pasta(os.path.join(pasta_prj, "fotos", nome), nome)
        except _foto.ErroFoto:
            pass  # a falha já foi dita pelo A0
    adesivos = {}
    for card in projeto["cards"]:
        for p in card.get("pecas", []):
            arq = p.get("arquivo") if p["tipo"] == "desenho" else None
            if arq and arq not in adesivos and arq.lower().endswith((".png", ".webp")):
                adesivos[arq] = borda_de_adesivo(os.path.join(pasta_prj, arq))
    achados = regras(projeto, medidas, analises, fundos, fotos, adesivos)
    if falhas:
        achados.insert(0, {"nivel": "aviso", "regra": "A0", "card": None, "peca": None,
                           "msg": "Não consegui analisar as fotos: %s. A regra do texto em cima do rosto não foi conferida."
                                  % "; ".join(falhas)})
    return achados


def cards_de(pasta_prj):
    """Os cards do projeto (pra formatar dar a posição de cada um); [] se não deu pra ler."""
    from motor import projeto
    try:
        return projeto.ler(pasta_prj)["cards"]
    except projeto.ErroProjeto:
        return []


def formatar(achados, cards=None):
    """Texto pra mostrar: achados agrupados por card, erros primeiro.

    Com `cards` (os do projeto) o cabeçalho de cada grupo diz a posição e o papel: `card 2 (meio)`."""
    nomes = {c["id"]: _nome_card(i, c) for i, c in enumerate(cards or [])}
    if not achados:
        return "tudo certo: nenhuma regra de design foi quebrada."
    ordem, por_card = [], {}
    for a in achados:
        if a["card"] not in por_card:
            por_card[a["card"]] = []
            ordem.append(a["card"])
        por_card[a["card"]].append(a)
    linhas = []
    for card in ordem:
        linhas.append("geral" if card is None else nomes.get(card, "card %s" % card))
        for a in sorted(por_card[card], key=lambda a: a["nivel"] != "erro"):
            linhas.append("  %s %s: %s" % ("ERRO " if a["nivel"] == "erro" else "aviso", a["regra"], a["msg"]))
    n_erros = sum(1 for a in achados if a["nivel"] == "erro")
    linhas.append("%d erro(s), %d aviso(s)." % (n_erros, len(achados) - n_erros))
    return "\n".join(linhas)
