"""Gera os esquemas de `base/esquemas/`: um wireframe 1080 x 1350, em cinzas, por receita.

Cada esquema sai do card de exemplo (o primeiro bloco json) da receita em
`base/conteudo-para-forma.md`, então a caixa do desenho é a caixa do exemplo.
Depois de mexer num exemplo, rode de novo (o teste `tests/test_base.py` avisa se esquecer):

    python tools/gerar_esquemas.py

Só usa a biblioteca padrão. A altura dos textos é uma estimativa (o motor mede de verdade com `cm medir`).
"""

import json
import os
import re

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASE = os.path.join(RAIZ, "plugins", "carrossel-maravi", "skills", "desenhar", "base")
RECEITAS = os.path.join(BASE, "conteudo-para-forma.md")
ESQUEMAS = os.path.join(BASE, "esquemas")

CARD_L, CARD_A, MARGEM = 1080, 1350, 108
# largura média de uma letra, em fração do tamanho da fonte (as fontes que vêm junto ficam por aqui)
LETRA = {"grita": 0.5, "conversa": 0.45, "extra": 0.45}
CINZA = {"fundo_claro": "#f2f2f2", "fundo_escuro": "#4d4d4d", "texto_claro": "#ffffff",
         "texto_escuro": "#333333", "acento": "#b3b3b3", "acento2": "#cccccc"}
FOTO, TRACO, ROTULO = "#8c8c8c", "#333333", "#1a1a1a"
PAPEL = {"titulo": "título", "corpo": "corpo", "detalhe": "detalhe", "assinatura": "assinatura"}


def receitas(texto):
    """[(slug, card)]: o primeiro bloco json de cada seção `## ` do documento."""
    saida, slug, em_codigo, bloco = [], None, False, None
    vistos = set()
    for linha in texto.splitlines():
        if linha.startswith("```"):
            if not em_codigo and linha.strip() == "```json" and slug and slug not in vistos:
                bloco = []
            elif em_codigo and bloco is not None:
                saida.append((slug, json.loads("\n".join(bloco))))
                vistos.add(slug)
                bloco = None
            em_codigo = not em_codigo
        elif em_codigo:
            if bloco is not None:
                bloco.append(linha)
        elif linha.startswith("## "):
            slug = linha[3:].strip()
    return saida


# ---------------------------------------------------------------- estimativa do texto

def _linhas(campos, largura):
    """Larguras estimadas (px) de cada linha do texto quebrado em `largura` (None = não quebra)."""
    tam = campos["tam"]
    alta = campos.get("caixa") == "alta"
    palavras = []  # (largura, quebra_antes)
    for tr in campos["trechos"]:
        leve = 0.8 if (tr.get("peso") or 500) < 400 else 1  # peso leve é mais estreito
        fator = LETRA[tr["voz"]] * (1.12 if alta else 1) * leve * tam
        for i, pedaco in enumerate(tr["t"].split("\n")):
            if i:
                palavras.append((0, True))
            palavras += [(len(p) * fator, False) for p in pedaco.split(" ") if p]
    espaco = 0.26 * tam
    linhas, atual = [], 0
    for larg, quebra in palavras:
        if quebra:
            linhas.append(atual)
            atual = 0
        elif atual and largura and atual + espaco + larg > largura:
            linhas.append(atual)
            atual = larg
        else:
            atual = atual + espaco + larg if atual else larg
    linhas.append(atual)
    return linhas


def _passo(campos):
    return campos["tam"] * campos.get("entrelinha", 1.2)


# ---------------------------------------------------------------- desenho

def _n(v):
    return str(int(round(v)))


def _ret(x, y, l, a, **attrs):
    extra = "".join(' %s="%s"' % (k.replace("_", "-"), v) for k, v in sorted(attrs.items()))
    return '<rect x="%s" y="%s" width="%s" height="%s"%s/>' % (_n(x), _n(y), _n(l), _n(a), extra)


def _rotulo(x, y, texto):
    """Etiqueta com fundo branco, pra ser lida em cima de qualquer cinza."""
    largura = len(texto) * 12.5 + 20
    x = min(max(x, 4), CARD_L - largura - 4)
    y = min(max(y, 4), CARD_A - 36)
    return (_ret(x, y, largura, 32, fill="#ffffff", stroke=TRACO, stroke_width=1)
            + '<text x="%s" y="%s" font-size="22" fill="%s">%s</text>' % (_n(x + 10), _n(y + 23), ROTULO, texto))


def _barras(campos, x, y, l, cor):
    """Uma barra por linha de texto, da altura visual da letra, no alinhamento da peça."""
    saida = []
    passo, tam = _passo(campos), campos["tam"]
    for i, larg in enumerate(_linhas(campos, l)):
        larg = min(larg, l) if l else larg
        if larg <= 0:
            continue
        alinh = campos.get("alinhamento", "esq")
        bx = x if alinh == "esq" else x + (l - larg) / 2.0 if alinh == "centro" else x + l - larg
        by = y + i * passo + (passo - tam * 0.7) / 2.0
        saida.append(_ret(bx, by, larg, tam * 0.7, fill=cor, rx=_n(min(8, tam * 0.1))))
    return "".join(saida)


def _cor_do_texto(campos):
    return CINZA.get(campos["trechos"][0].get("cor", "texto_escuro"), "#333333")


def _peca_texto(p):
    linhas = _linhas(p, p["l"])
    a = p.get("a") or len(linhas) * _passo(p)
    cor = _cor_do_texto(p)
    contorno = TRACO if cor != "#ffffff" else "#ffffff"
    nome = "%s %s" % (PAPEL[p["papel"]], _n(p["tam"]))
    return (_ret(p["x"], p["y"], p["l"], a, fill="none", stroke=contorno, stroke_width=2, stroke_dasharray="10 8")
            + _barras(p, p["x"], p["y"], p["l"], cor) + _rotulo(p["x"], p["y"] - 36, nome)), a


def _peca_tarja(p):
    t = p["texto"]
    pad = p.get("pad") or {"x": 24, "y": 12}
    dentro = (p["l"] - 2 * pad["x"]) if p.get("l") else None
    linhas = _linhas(t, dentro)
    l = p.get("l") or max(linhas) + 2 * pad["x"]
    a = len(linhas) * _passo(t) + 2 * pad["y"]
    raio = min(p.get("raio", 0), a / 2.0)
    nome = "tarja · %s %s" % (PAPEL[t["papel"]], _n(t["tam"]))
    return (_ret(p["x"], p["y"], l, a, fill=CINZA.get(p["cor"], "#b3b3b3"), stroke=TRACO, stroke_width=2, rx=_n(raio))
            + _barras(t, p["x"] + pad["x"], p["y"] + pad["y"], l - 2 * pad["x"], _cor_do_texto(t))
            + _rotulo(p["x"], p["y"] - 36, nome)), a, l


def _cruz(x, y, l, a):
    return ('<path d="M%s %s L%s %s M%s %s L%s %s" stroke="#bfbfbf" stroke-width="2" fill="none"/>'
            % (_n(x), _n(y), _n(x + l), _n(y + a), _n(x + l), _n(y), _n(x), _n(y + a)))


def _peca(p):
    """(svg da peça, largura, altura) no sistema do card, sem a rotação."""
    tipo = p["tipo"]
    x, y, l, a = p["x"], p["y"], p.get("l", 0), p.get("a", 0)
    if tipo == "texto":
        corpo, a = _peca_texto(p)
    elif tipo == "tarja":
        corpo, a, l = _peca_tarja(p)
    elif tipo == "foto":
        corpo = (_ret(x, y, l, a, fill=FOTO, stroke=TRACO, stroke_width=2, rx=_n(p.get("raio", 0))) + _cruz(x, y, l, a)
                 + _rotulo(x + 12, y + 12, "foto"))
    elif tipo == "recorte":
        corpo = (_ret(x, y, l, a, fill="none", stroke="#ffffff", stroke_width=3, stroke_dasharray="4 10")
                 + _rotulo(x + l - 260, y + a - 48, "recorte da pessoa"))
    elif tipo == "forma" and p["forma"] == "linha":
        ct = p.get("contorno") or {}
        cor = CINZA.get(ct.get("cor") or p.get("cor") or "texto_escuro", TRACO)
        corpo = '<line x1="%s" y1="%s" x2="%s" y2="%s" stroke="%s" stroke-width="%s"/>' % (
            _n(x), _n(y), _n(x + l), _n(y), cor, _n(max(ct.get("esp", 2), 2)))
    elif tipo == "forma":
        ct = p.get("contorno")
        attrs = {"fill": CINZA.get(p.get("cor"), "none") if p.get("cor") else "none"}
        if ct:
            attrs.update(stroke=CINZA.get(ct["cor"], TRACO), stroke_width=_n(max(ct["esp"], 2)))
        if p["forma"] == "elipse":
            extra = "".join(' %s="%s"' % (k.replace("_", "-"), v) for k, v in sorted(attrs.items()))
            corpo = '<ellipse cx="%s" cy="%s" rx="%s" ry="%s"%s/>' % (_n(x + l / 2.0), _n(y + a / 2.0), _n(l / 2.0), _n(a / 2.0), extra)
        else:
            corpo = _ret(x, y, l, a, rx=_n(min(p.get("raio", 0), l / 2.0, a / 2.0)), **attrs)
        if l >= 200 and a >= 100:  # forma grande ganha rótulo; marco e fio se explicam sozinhos
            corpo += _rotulo(x + l - 100, y + 8, "forma")
    else:  # desenho
        corpo = (_ret(x, y, l, a, fill="none", stroke=TRACO, stroke_width=2, stroke_dasharray="3 6")
                 + _rotulo(x + 8, y + 8, "desenho"))
    return corpo, l, a


def svg(card, slug=""):
    """O wireframe do card: fundo, guias de margem e uma caixa rotulada por peça, na ordem das camadas."""
    fundo = card.get("fundo") or {"tipo": "cor", "cor": "fundo_claro"}
    partes = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1080 1350" font-family="Helvetica, Arial, sans-serif">',
              "<title>%s</title>" % slug]
    if fundo["tipo"] == "foto":
        partes.append(_ret(0, 0, CARD_L, CARD_A, fill=FOTO) + _cruz(0, 0, CARD_L, CARD_A))
    else:
        partes.append(_ret(0, 0, CARD_L, CARD_A, fill=CINZA.get(fundo["cor"], "#f2f2f2")))
    for p in card.get("pecas", []):
        corpo, l, a = _peca(p)
        giro = ""
        if p.get("rot"):
            giro = ' transform="rotate(%s %s %s)"' % (p["rot"], _n(p["x"] + l / 2.0), _n(p["y"] + a / 2.0))
        partes.append('<g class="peca peca-%s"%s>%s</g>' % (p["tipo"], giro, corpo))
    if fundo["tipo"] == "foto":
        partes.append(_rotulo(CARD_L - 230, 12, "foto de fundo"))
    partes.append(_ret(MARGEM, MARGEM, CARD_L - 2 * MARGEM, CARD_A - 2 * MARGEM, fill="none", stroke="#666666",
                       stroke_width=1, stroke_dasharray="2 10"))
    partes.append(_ret(1, 1, CARD_L - 2, CARD_A - 2, fill="none", stroke=TRACO, stroke_width=2))
    partes.append("</svg>")
    return "\n".join(partes) + "\n"


def main():
    with open(RECEITAS, encoding="utf-8") as f:
        lista = receitas(f.read())
    os.makedirs(ESQUEMAS, exist_ok=True)
    for slug, card in lista:
        if not re.match(r"^[a-z0-9-]+$", slug):
            continue
        with open(os.path.join(ESQUEMAS, slug + ".svg"), "w", encoding="utf-8") as f:
            f.write(svg(card, slug))
        print("esquemas/%s.svg" % slug)


if __name__ == "__main__":
    main()
