"""Peças prontas da colagem editorial (`cm editorial`): montam, com as peças que o motor já tem (desenho SVG, foto,
forma, texto, tarja), os acabamentos de revista-colagem que não são um tipo de peça:

- `janela`: janela de programa com faixa colorida e os botões × − + desenhados;
- `polaroide`: foto com a borda branca larga embaixo e a sombra assada;
- `post`: moldura de post tracejada (bolinha de perfil, três pontos) com a foto dentro e a sombra assada;
- `teclas`: cada caractere numa tecla girada;
- `citacao`: caixa tracejada pastel + avatar redondo + texto + etiqueta com o nome.

As alças de seleção do marca-texto não estão aqui: são o campo `alcas` do trecho (o motor desenha onde a palavra
caiu). Tudo é puro: `montar(nome, params, marca)` devolve a lista de peças. A sombra é um filtro do próprio SVG do desenho
(vai "assada" no PNG e no Canva). Peças que giram juntas (a foto dentro da polaroide) giram em volta do mesmo centro.
"""

import math

from motor import marca as _marca

TRACO = 2.5            # traço fino da linguagem (2–3 px a 1080)
MARGEM_SOMBRA = 26     # folga em volta da forma pra sombra caber no desenho
SOMBRA = {"dy": 8, "blur": 8, "opacidade": 0.22}
TINTA = "#232323"
PAPEL = "#fcfcfc"
PASTEIS = {"rosa": "#ffe1f7", "lima": "#f3ffc4", "lilas": "#ece2ff", "azul": "#e3eaff"}


class ErroEditorial(Exception):
    pass


def _cor(m, valor, padrao):
    v = padrao if valor is None else valor
    if isinstance(v, str) and v in PASTEIS:
        return PASTEIS[v]
    try:
        return _marca.cor(m or {}, v)
    except _marca.ErroMarca as e:
        raise ErroEditorial(str(e))


def _num(params, campo, padrao=None, obrigatorio=False):
    v = params.get(campo, padrao)
    if v is None and obrigatorio:
        raise ErroEditorial("%s: obrigatório" % campo)
    if v is not None and (isinstance(v, bool) or not isinstance(v, (int, float))):
        raise ErroEditorial("%s: precisa ser número" % campo)
    return v


def _caixa(params):
    return tuple(_num(params, c, obrigatorio=True) for c in ("x", "y", "l", "a"))


def _f(v):
    return ("%.1f" % v).rstrip("0").rstrip(".")


def _svg(l, a, corpo, sombra=False):
    defs = ""
    if sombra:
        defs = ('<defs><filter id="s" x="-30%%" y="-30%%" width="160%%" height="160%%">'
                '<feGaussianBlur stdDeviation="%s"/></filter></defs>' % _f(SOMBRA["blur"]))
    return '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 %s %s">%s%s</svg>' % (_f(l), _f(a), defs, corpo)


def _sombra_rect(x, y, l, a, raio):
    return ('<rect x="%s" y="%s" width="%s" height="%s" rx="%s" fill="#000" opacity="%s" filter="url(#s)"/>'
            % (_f(x), _f(y + SOMBRA["dy"]), _f(l), _f(a), _f(raio), SOMBRA["opacidade"]))


def _girar(ponto, centro, graus):
    r = math.radians(graus)
    dx, dy = ponto[0] - centro[0], ponto[1] - centro[1]
    return (centro[0] + dx * math.cos(r) - dy * math.sin(r), centro[1] + dx * math.sin(r) + dy * math.cos(r))


def _com_sombra(x, y, l, a, corpo_sem_sombra, raio, rot):
    """Um desenho com a forma (l × a) e a sombra assada, numa caixa com folga igual dos quatro lados: o centro do
    desenho é o centro da forma, então gira junto com o que estiver dentro dela."""
    m = MARGEM_SOMBRA
    corpo = _sombra_rect(m, m, l, a, raio) + '<g transform="translate(%s %s)">%s</g>' % (_f(m), _f(m), corpo_sem_sombra)
    return {"tipo": "desenho", "x": round(x - m), "y": round(y - m), "l": round(l + 2 * m), "a": round(a + 2 * m),
            "rot": rot, "svg": _svg(l + 2 * m, a + 2 * m, corpo, sombra=True)}


def _foto_dentro(arquivo, enq, caixa_moldura, caixa_foto, rot, raio=0):
    """A foto dentro de uma moldura girada: o centro dela gira em volta do centro da moldura."""
    mx, my, ml, ma = caixa_moldura
    fx, fy, fl, fa = caixa_foto
    cx, cy = _girar((fx + fl / 2, fy + fa / 2), (mx + ml / 2, my + ma / 2), rot)
    p = {"tipo": "foto", "x": round(cx - fl / 2), "y": round(cy - fa / 2), "l": round(fl), "a": round(fa),
         "rot": rot, "arquivo": arquivo}
    if enq:
        p["enq"] = enq
    if raio:
        p["raio"] = raio
    return p


# ---------------------------------------------------------------- peças

def janela(params, m):
    """Janela de programa: papel claro, faixa colorida no topo e os botões × − + desenhados. O conteúdo (lista,
    texto, foto) vai por cima, dentro da área que começa em y + faixa + 24."""
    x, y, l, a = _caixa(params)
    faixa = _cor(m, params.get("faixa"), "rosa")
    fundo = _cor(m, params.get("fundo"), PAPEL)
    tinta = _cor(m, params.get("tinta"), "texto_escuro")
    h = _num(params, "altura_faixa", 54)
    raio = 18
    b, gap, bx0, by = 26, 34, 18, (h - 26) / 2
    corpo = ['<rect x="0" y="0" width="{l}" height="{a}" rx="{r}" fill="{f}"/>'.format(l=_f(l), a=_f(a), r=raio, f=fundo),
             '<path d="M0 {r} a{r} {r} 0 0 1 {r} -{r} h{w} a{r} {r} 0 0 1 {r} {r} v{v} h-{l} z" fill="{c}"/>'.format(
                 r=raio, w=_f(l - 2 * raio), v=_f(h - raio), l=_f(l), c=faixa),
             '<line x1="0" y1="{h}" x2="{l}" y2="{h}" stroke="{t}" stroke-width="{e}"/>'.format(h=_f(h), l=_f(l), t=tinta, e=TRACO)]
    for i in range(3):
        bx = bx0 + i * gap
        corpo.append('<rect x="%s" y="%s" width="%d" height="%d" rx="4" fill="%s" stroke="%s" stroke-width="2"/>'
                     % (_f(bx), _f(by), b, b, fundo, tinta))
    cx, cy = bx0 + b / 2, by + b / 2
    k = 6
    corpo.append(('<path d="M{a} {b} L{c} {d} M{a} {d} L{c} {b} M{e} {y} H{f} M{g} {y} H{h} M{i} {b} V{d}" '
                  'stroke="{t}" stroke-width="2.4" stroke-linecap="round" fill="none"/>').format(
        a=_f(cx - k), c=_f(cx + k), b=_f(cy - k), d=_f(cy + k), y=_f(cy),
        e=_f(cx + gap - k), f=_f(cx + gap + k), g=_f(cx + 2 * gap - k), h=_f(cx + 2 * gap + k), i=_f(cx + 2 * gap), t=tinta))
    corpo.append('<rect x="{e}" y="{e}" width="{l}" height="{a}" rx="{r}" fill="none" stroke="{t}" stroke-width="{w}"/>'.format(
        e=_f(TRACO / 2), l=_f(l - TRACO), a=_f(a - TRACO), r=raio, t=tinta, w=TRACO))
    return [_com_sombra(x, y, l, a, "".join(corpo), raio, _num(params, "rot", 0))]


def polaroide(params, m):
    """Foto (x, y, l, a é a caixa da FOTO) com borda branca e base larga, girada `rot` e com sombra assada."""
    x, y, l, a = _caixa(params)
    arquivo = params.get("arquivo")
    if not arquivo:
        raise ErroEditorial("arquivo: obrigatório (a foto, fotos/nome.jpg)")
    rot = _num(params, "rot", -3)
    borda, base = _num(params, "borda", 16), _num(params, "base", 64)
    W, H = l + 2 * borda, a + borda + base
    mx, my = x - borda, y - borda
    cartao = '<rect x="0" y="0" width="%s" height="%s" rx="3" fill="#ffffff"/>' % (_f(W), _f(H))
    return [_com_sombra(mx, my, W, H, cartao, 3, rot),
            _foto_dentro(arquivo, params.get("enq"), (mx, my, W, H), (x, y, l, a), rot)]


def post(params, m):
    """Moldura de post tracejada: cartão branco com traço tracejado, bolinha de perfil e três pontos no topo, e a
    foto dentro (x, y, l, a é a caixa da MOLDURA)."""
    x, y, l, a = _caixa(params)
    arquivo = params.get("arquivo")
    if not arquivo:
        raise ErroEditorial("arquivo: obrigatório (a foto, fotos/nome.jpg)")
    rot = _num(params, "rot", 0)
    tinta = _cor(m, params.get("tinta"), "texto_escuro")
    perfil = _cor(m, params.get("perfil"), "lima")
    topo, lado = 50, 12
    corpo = ('<rect x="{e}" y="{e}" width="{l}" height="{a}" rx="14" fill="#ffffff" stroke="{t}" stroke-width="{w}" '
             'stroke-dasharray="9 7"/>'
             '<circle cx="27" cy="25" r="13" fill="{p}" stroke="{t}" stroke-width="2"/>').format(
        e=_f(TRACO / 2), l=_f(l - TRACO), a=_f(a - TRACO), t=tinta, w=TRACO, p=perfil)
    for i in range(3):
        corpo += '<circle cx="%s" cy="25" r="3" fill="%s"/>' % (_f(l - 27 - i * 12), tinta)
    return [_com_sombra(x, y, l, a, corpo, 14, rot),
            _foto_dentro(arquivo, params.get("enq"), (x, y, l, a), (x + lado, y + topo, l - 2 * lado, a - topo - lado),
                         rot, raio=8)]


def teclas(params, m):
    """Cada caractere de `texto` numa tecla (lado `tam`), girando de leve uma pra cada lado."""
    texto = params.get("texto")
    if not isinstance(texto, str) or not texto.strip():
        raise ErroEditorial("texto: obrigatório (os caracteres das teclas)")
    if len(texto) > 10:
        raise ErroEditorial("texto: até 10 caracteres (uma palavra curta, um ano)")
    x, y = _num(params, "x", obrigatorio=True), _num(params, "y", obrigatorio=True)
    s = _num(params, "tam", 146)
    gap = _num(params, "gap", 12)
    rots = params.get("rots") or [-4, 3, -2, 4, -3]
    cor = _cor(m, params.get("cor"), "acento2")
    tinta = _cor(m, params.get("tinta"), "texto_escuro")
    voz = params.get("voz", "grita")
    pecas = []
    for i, ch in enumerate(texto):
        xx, rr = x + i * (s + gap), rots[i % len(rots)]
        if ch == " ":
            continue
        corpo = ('<rect x="0" y="0" width="{s}" height="{s}" rx="26" fill="{t}"/>'
                 '<rect x="1.5" y="-6.5" width="{i}" height="{j}" rx="25" fill="{c}" stroke="{t}" stroke-width="3"/>').format(
            s=_f(s), i=_f(s - 3), j=_f(s - 6), t=tinta, c=cor)
        pecas.append(_com_sombra(xx, y, s, s, corpo, 26, rr))
        tam = round(s * 0.62)
        pecas.append({"tipo": "texto", "x": round(xx), "y": round(y - 6 + (s - 6 - tam * 1.1) / 2), "l": round(s),
                      "tam": tam, "papel": "titulo", "entrelinha": 1.1, "alinhamento": "centro", "rot": rr,
                      "trechos": [{"t": ch, "voz": voz, "cor": "texto_escuro"}]})
    return pecas


def citacao(params, m):
    """Caixa tracejada pastel (x, y, l, a) com avatar redondo no topo, o texto no meio e a etiqueta com o nome na
    borda de baixo."""
    x, y, l, a = _caixa(params)
    fundo = _cor(m, params.get("fundo"), "rosa")
    tinta = _cor(m, params.get("tinta"), "texto_escuro")
    texto = params.get("texto")
    if not isinstance(texto, str) or not texto.strip():
        raise ErroEditorial("texto: obrigatório (a fala)")
    d = _num(params, "avatar_tam", 104)
    tam = _num(params, "tam", 34)
    caixa = ('<rect x="{e}" y="{e}" width="{l}" height="{a}" rx="22" fill="{f}" stroke="{t}" stroke-width="{w}" '
             'stroke-dasharray="10 8"/>').format(e=_f(TRACO / 2), l=_f(l - TRACO), a=_f(a - TRACO), f=fundo, t=tinta,
                                                  w=TRACO)
    pecas = [{"tipo": "desenho", "x": round(x), "y": round(y), "l": round(l), "a": round(a), "svg": _svg(l, a, caixa)}]
    topo = y + 40
    if params.get("avatar"):
        ax, ay = x + l / 2 - d / 2, y - d / 2
        pecas += [{"tipo": "foto", "x": round(ax), "y": round(ay), "l": round(d), "a": round(d), "raio": round(d / 2),
                   "arquivo": params["avatar"], **({"enq": params["enq"]} if params.get("enq") else {})},
                  {"tipo": "forma", "forma": "elipse", "x": round(ax), "y": round(ay), "l": round(d), "a": round(d),
                   "contorno": {"cor": "texto_escuro", "esp": TRACO}}]
        topo = y + d / 2 + 28
    pecas.append({"tipo": "texto", "x": round(x + 36), "y": round(topo), "l": round(l - 72), "tam": tam,
                  "papel": "corpo", "entrelinha": 1.3, "alinhamento": "centro",
                  "trechos": [{"t": texto, "voz": params.get("voz", "conversa"), "cor": "texto_escuro"}]})
    if params.get("nome"):
        pecas.append({"tipo": "tarja", "x": round(x + l / 2), "y": round(y + a - 26), "ancora": "centro",
                      "cor": _cor(m, params.get("etiqueta"), "lima"), "raio": 6, "pad": {"x": 18, "y": 6},
                      "texto": {"tam": 28, "papel": "detalhe", "trechos": [
                          {"t": params["nome"], "voz": params.get("voz_etiqueta", "conversa"), "cor": "texto_escuro"}]}})
    return pecas


PECAS = {"janela": janela, "polaroide": polaroide, "post": post, "teclas": teclas,
         "citacao": citacao}


def montar(nome, params, marca=None):
    if nome not in PECAS:
        raise ErroEditorial("peça %r não existe: %s" % (nome, ", ".join(sorted(PECAS))))
    if not isinstance(params, dict):
        raise ErroEditorial("--json: precisa ser um objeto")
    return PECAS[nome](params, marca or {})
