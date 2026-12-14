"""Conferir: regras de design checadas por código, pra pegar erro antes de a pessoa ver o carrossel.

`regras` é pura (recebe medidas, análises de foto e fundos prontos); `rodar` junta tudo."""

import os
import posixpath
import re

from motor import foto as _foto
from motor import geometria, marca as _marca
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


# ---------------------------------------------------------------- erros (só estes três barram)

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
                              "%s do %s tem pouco contraste com o fundo (%.1f, o mínimo é %.1f): use a sombra atrás do texto ou um bloco chapado (tarja ou painel), ou troque a cor do texto ou do fundo."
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
    rot = p.get("rot") or 0
    if abs(rot) <= ROT_LEVE:
        return (p["x"], p["y"], p["l"], p["a"])
    return geometria.caixa_girada(p["x"], p["y"], p["l"], p["a"], p["x"] + p["l"] / 2.0, p["y"] + p["a"] / 2.0, rot)


def _caixa_do_texto(p, m):
    """A caixa medida de um texto ou tarja pra conta da margem. Tarja levemente torta conta sem a rotação."""
    rot = p.get("rot") or 0
    if p["tipo"] == "tarja" and rot and abs(rot) <= ROT_LEVE and m.get("largura") and m.get("altura"):
        cx, cy = m["x"] + m["l"] / 2.0, m["y"] + m["a"] / 2.0
        return (cx - m["largura"] / 2.0, cy - m["altura"] / 2.0, m["largura"], m["altura"])
    return _caixa(m)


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


NOMES_NA_BORDA = {"forma": "O painel", "foto": "A foto", "desenho": "O elemento", "video": "O vídeo"}


def _nome_na_borda(p):
    """'A foto x.jpg', 'O elemento mascote.png', 'O painel': a peça sem texto, dita pelo arquivo quando tem um."""
    arquivo = os.path.basename(p.get("arquivo") or "")
    return NOMES_NA_BORDA[p["tipo"]] + (" " + arquivo if arquivo else "")


def _quase_encostando(ctx, i, card):
    """Painel, foto e elemento: ou sangram (tocam a borda do card ou passam dela) ou respeitam a margem."""
    margem = ctx.marca["margem"]
    pecas = card.get("pecas", [])
    molduras_com_furo = [k for k, p in enumerate(pecas) if p["tipo"] == "desenho" and p.get("arquivo") and _tem_caixa(p)
                         and _cobre_o_card(_caixa_reta(p))]
    escondidas = max(molduras_com_furo) if molduras_com_furo else -1     # o que vem antes fica atrás dela
    for k, p in enumerate(pecas):
        if k < escondidas or p["tipo"] not in NOMES_NA_BORDA or not _tem_caixa(p) or _logo_da_assinatura(ctx, p):
            continue
        if p["tipo"] == "forma" and (p.get("forma") == "linha" or not p.get("cor")):
            continue        # fio e forma só de contorno (a moldura) não são painel
        caixa = _caixa_reta(p)
        if _cobre_o_card(caixa):
            continue
        perto = ["a %d px %s" % (d, LADOS[n]) for n, d in enumerate(_ate_as_bordas(caixa))
                 if TOL_BORDA < d < margem - TOL_BORDA]
        if perto:
            yield _achado("aviso", "A3", card, p,
                          "%s do %s está quase encostando na borda (%s): ou sangra pra fora do card, ou recua pra "
                          "margem de %d px." % (_nome_na_borda(p), _nome_card(i, card), _lista(perto), margem))


def _a3(ctx):
    for i, card in enumerate(ctx.cards):
        margens, da_moldura = _margens(ctx, card)
        assinatura = _topo_da_assinatura_do_pe(ctx, card)
        for p, m in ctx.textos(card):
            if not m or _papel(p) == "assinatura":
                continue
            caixa = _caixa_do_texto(p, m)
            fim = caixa[1] + caixa[3]
            colado = assinatura is not None and fim > assinatura - RESPIRO_DA_ASSINATURA + TOL
            if colado:
                onde = "termina a %d px da assinatura" % int(assinatura - fim) if fim <= assinatura \
                    else "desce até a altura da assinatura"
                yield _achado("aviso", "A3", card, p,
                              "%s do %s %s (o mínimo é %d px acima dela): o texto está colado na assinatura, suba o "
                              "bloco ou encurte." % (_maiuscula(_nome_peca(p)), _nome_card(i, card), onde, RESPIRO_DA_ASSINATURA))
            if _sangra(p):
                continue
            faltas = _ate_as_bordas(caixa)
            fora = [n for n in range(4) if faltas[n] < margens[n] - TOL and not (colado and LADOS[n] == "embaixo")]
            if fora:
                maior = max(margens[n] for n in fora)
                yield _achado("aviso", "A3", card, p, "%s do %s invade a margem de %d px%s %s: recue o texto pra dentro."
                              % (_maiuscula(_nome_peca(p)), _nome_card(i, card), maior,
                                 " (contada de dentro da moldura)" if da_moldura else "", _lista(LADOS[n] for n in fora)))
        for achado in _quase_encostando(ctx, i, card):
            yield achado


def guias(projeto, medidas=None):
    """{card_id: {"margens": [esq, cima, dir, baixo], "assinatura": y | None}}: as linhas que a tela desenha por
    cima do card. A mesma conta do A3: as margens da marca (ou de dentro da moldura) e, se há assinatura no pé,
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
                    "use a sombra atrás do texto ou um bloco chapado." \
                    if card.get("papel") == "capa" else \
                    "leve o bloco pra área calma, use a sombra atrás do texto ou um bloco chapado, " \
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
                              "%s do %s leva %s, e a marca não trata a foto: tire e use a sombra atrás do texto "
                              "ou um bloco chapado." % (onde, _nome_card(i, card), " e ".join(feito)))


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


REGRAS = [_e1, _e2, _e3, _a1, _a2, _a3, _a4, _a5, _a6, _a7, _a8, _a9, _a10, _a11, _a12, _a13, _a14, _a15,
          _a16, _a17, _a18, _a19, _a20, _a21, _a22]

# Só três regras barram (erro): texto em cima do rosto, letra de corpo pequena demais e pouco contraste. As outras
# que já foram erro viraram aviso com código novo; quem citava o antigo acha aqui o novo (e em regras.md).
ANTIGOS = {"E4": "A16", "E5": "A17", "E6": "A18"}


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
