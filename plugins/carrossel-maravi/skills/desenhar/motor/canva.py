"""O PDF que abre editável no Canva (`cm exportar <prj> canva`), sem conector nem API.

Sai do mesmo desenho da tela e do PNG: o Chromium imprime `app/pdf.html`, onde o fundo, as fotos, os
recortes, os desenhos e as sombras entram como imagens já tratadas (camadas tiradas pelo `render.Sessao`),
formas ficam vetor e texto continua texto. O que o importador do Canva estraga e como o PDF evita está no
`app/pdf.js` e no plano da etapa 2 ("O PDF do Canva").

Fontes: o Chromium põe fonte variável no PDF como desenho (Type3, sem nome), e o Canva só reconhece fonte pelo
nome. Por isso cada combinação de família, peso, itálico e tamanho usada vira uma fonte estática (fontTools),
com o nome no padrão do Google Fonts (`BricolageGrotesque-ExtraBold`), só com as letras do carrossel e com a
caixa da fonte igual à altura das letras (head.yMin/yMax = descendente/ascendente: com a caixa gigante de
algumas fontes o Canva deslocava o texto).
"""

import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from motor import fontes, gravar_por_troca, projeto, render

ALTURA_PAGINA = 1349.3          # com 1350 o Canva cria a página com 1351
ROTACOES = (0.03, -0.03, 0.06, -0.06, 0.09, -0.09)
# as famílias que vêm com o plugin, todas testadas no import do Canva (ele já tem cada uma, com o mesmo nome)
FONTES_TESTADAS = ("Archivo Black", "Arimo", "Bricolage Grotesque", "DM Sans", "DM Serif Display", "Figtree",
                   "Hanken Grotesk", "Instrument Serif", "Montserrat", "Playfair Display", "Plus Jakarta Sans",
                   "Rubik", "Work Sans")
AVISO_JUSTIFICADO = "se um texto vier com as palavras espaçadas, troque o alinhamento no Canva"
APP_DO_CANVA = "/Applications/Canva.app"
AVISO_VIDEO = ("o card %d tem vídeo: no Canva ele chega como imagem; troque pelo vídeo exportado (%02d.mp4) ou suba o "
               "vídeo no Canva")
JPG_QUALIDADE = 92
CURVA_MINIMA = 0.5     # graus: abaixo disso o card.js desenha o texto reto (a mesma conta de lá)

NOMES_TEXTO = {"titulo": "o título", "corpo": "o texto", "detalhe": "o detalhe", "assinatura": "a assinatura"}
NOMES_PESO = {100: "Thin", 200: "ExtraLight", 300: "Light", 400: "Regular", 500: "Medium", 600: "SemiBold",
              700: "Bold", 800: "ExtraBold", 900: "Black"}
_EMOJI = re.compile("[\U0001F000-\U0001FAFF\U00002600-\U000027BF\U00002B00-\U00002BFF\U0001F1E6-\U0001F1FF"
                    "️‍]")


# ---------------------------------------------------------------- abrir

def mostrar_na_pasta(caminho):
    """Mostra o arquivo na pasta dele (Mac: Finder com ele selecionado; Windows: Explorer; Linux: a pasta).
    False se o sistema não abriu."""
    caminho = os.path.abspath(caminho)
    if sys.platform == "darwin":
        cmd = ["open", "-R", caminho] if os.path.isfile(caminho) else ["open", caminho]
    elif sys.platform.startswith("win"):
        cmd = ["explorer", "/select,", caminho] if os.path.isfile(caminho) else ["explorer", caminho]
    else:
        cmd = ["xdg-open", caminho if os.path.isdir(caminho) else os.path.dirname(caminho)]
    try:
        r = subprocess.run(cmd, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                           timeout=20)
    except (OSError, subprocess.SubprocessError):
        return False
    # o explorer devolve 1 mesmo quando abre
    return r.returncode == 0 or sys.platform.startswith("win")


def abrir_no_canva(pdf):
    """Abre o PDF no app do Canva (só no Mac, e só se o app existe). False se não deu."""
    if sys.platform != "darwin" or not os.path.isdir(APP_DO_CANVA):
        return False
    try:
        r = subprocess.run(["open", "-a", "Canva", os.path.abspath(pdf)], stdin=subprocess.DEVNULL,
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=60)
    except (OSError, subprocess.SubprocessError):
        return False
    return r.returncode == 0


# ---------------------------------------------------------------- palavras

def _texto_de(p):
    return p["texto"] if p["tipo"] == "tarja" else p


def _nome_da_peca(p):
    """“o título “Quer janela.””, “a tarja “na tarja””."""
    t = _texto_de(p)
    copy = " ".join("".join(tr["t"] for tr in t["trechos"]).split())
    if len(copy) > 32:
        copy = copy[:30].rstrip() + "…"
    nome = "a tarja" if p["tipo"] == "tarja" else NOMES_TEXTO.get(t.get("papel"), "o texto")
    return "%s “%s”" % (nome, copy)


def _de(nome):
    """“de” + o nome da peça, com a contração: “do título”, “da tarja”."""
    for artigo, junto in (("o ", "do "), ("a ", "da ")):
        if nome.startswith(artigo):
            return junto + nome[len(artigo):]
    return "de " + nome


def em_curva(p):
    """Texto em curva (o importador do Canva não leva texto em caminho: ele vai como imagem)."""
    return p["tipo"] == "texto" and abs(p.get("curva") or 0) >= CURVA_MINIMA


def _tem_fonte(familia):
    chave = " ".join(familia.split()).casefold()
    return any(" ".join(f.split()).casefold() == chave for f in FONTES_TESTADAS)


def _avisos_do_projeto(dados):
    """Um aviso por caso, dizendo o card: o que o import não leva ou não acompanha."""
    avisos = []
    for i, card in enumerate(dados["cards"], 1):
        onde = "card %d: " % i
        if (card.get("fundo") or {}).get("tipo") == "video" or any(p["tipo"] == "video" for p in card["pecas"]):
            avisos.append(AVISO_VIDEO % (i, i))
        recorte = desenho = False
        for p in card["pecas"]:
            if p["tipo"] == "recorte" and not recorte:
                recorte = True
                avisos.append(onde + "a pessoa recortada vai como imagem por cima da foto: se trocar a foto no "
                              "Canva, o recorte não acompanha")
            elif p["tipo"] == "desenho" and not desenho:
                desenho = True
                avisos.append(onde + "o desenho vai como imagem (no Canva não dá pra mudar a cor dele)")
            if p["tipo"] not in ("texto", "tarja"):
                continue
            t = _texto_de(p)
            nome = _nome_da_peca(p)
            if em_curva(p):
                avisos.append(onde + "%s em curva vai como imagem (o Canva não importa texto em curva): pra mudar "
                              "a letra, escreva no Canva e use Efeitos › Curvar" % nome)
                continue
            if t.get("espaco_letras"):
                avisos.append(onde + "o espaço entre as letras %s não vai pro Canva (ele ignora); "
                              "acerte lá se precisar" % _de(nome))
            if any(_EMOJI.search(tr["t"]) for tr in t["trechos"]):
                avisos.append(onde + "%s tem emoji, que o Canva troca por imagem ou tira" % nome)
            if t.get("sangra"):
                avisos.append(onde + "%s sai pela borda do card: no Canva, a linha que ficar fora da página some"
                              % nome)
            if any(tr.get("marca_texto") for tr in t["trechos"]):
                avisos.append(onde + "o marca-texto %s vai como retângulo à parte: se mudar o texto no Canva, "
                              "ajuste o retângulo" % _de(nome))
            if any(tr.get("alcas") for tr in t["trechos"]):
                avisos.append(onde + "as alças de seleção %s vão como formas à parte: se mudar o texto no Canva, "
                              "ajuste as alças" % _de(nome))
            if any(tr.get("sublinhado") for tr in t["trechos"]):
                avisos.append(onde + "o sublinhado %s vai como traço à parte: se mudar o texto no Canva, "
                              "ajuste o traço" % _de(nome))
    return avisos


def _avisos_da_pagina(dados, achados, avisos):
    """Os avisos que só o desenho sabe (texto com linha fora da página), sem repetir o que já foi dito."""
    posicao = {c["id"]: (i, c) for i, c in enumerate(dados["cards"], 1)}
    for a in achados:
        if a.get("regra") != "fora_da_pagina" or a.get("card") not in posicao:
            continue
        i, card = posicao[a["card"]]
        p = next((q for q in card["pecas"] if q["id"] == a.get("peca")), None)
        if p is None:
            continue
        frase = "card %d: %s sai pela borda do card: no Canva, a linha que ficar fora da página some" % (
            i, _nome_da_peca(p))
        if frase not in avisos:
            avisos.append(frase)


# ---------------------------------------------------------------- fontes estáticas

def _precisa_do_fonttools():
    try:
        import fontTools  # noqa: F401
    except ImportError:
        raise render.ErroRender(
            "falta uma peça do plugin pra preparar as fontes do PDF (fontTools). Rode o instalador de novo: "
            + render.rodar_instalador())


def _fonte_da_voz(m, voz):
    f = m["fontes"].get(voz) or (m["fontes"].get("conversa") if voz == "extra" else None)
    return f


def _usos(dados):
    """{(familia, peso, italico, tam): letras} de cada trecho do carrossel."""
    m = dados["marca"]
    usos = {}
    for card in dados["cards"]:
        for p in card["pecas"]:
            if p["tipo"] not in ("texto", "tarja"):
                continue
            t = _texto_de(p)
            for tr in t["trechos"]:
                f = _fonte_da_voz(m, tr["voz"])
                if not f:
                    continue
                peso = f["peso"] if tr.get("peso") is None else tr["peso"]
                chave = (f["familia"], peso, bool(tr.get("italico")), t["tam"])
                letras = usos.setdefault(chave, set())
                letras.update(tr["t"] + tr["t"].upper() + tr["t"].lower())
    return usos


def _arquivo(familia, peso, italico):
    """O arquivo (da pessoa ou do plugin) que desenha esse peso e estilo, ou None (fonte só do sistema)."""
    faces = [a for a in fontes.achar(familia) if not a["sistema"]]
    if not faces:
        return None
    mesmas = [a for a in faces if a["italico"] == italico] or faces

    def distancia(a):
        return 0 if a["peso_min"] <= peso <= a["peso_max"] else min(abs(peso - a["peso_min"]),
                                                                       abs(peso - a["peso_max"]))
    return min(mesmas, key=lambda a: (distancia(a), a["arquivo"]))


def _nome_do_estilo(peso, italico):
    nome = NOMES_PESO.get(int(round(peso / 100.0)) * 100 if 100 <= peso <= 900 else 400, "Regular")
    if italico:
        nome = "Italic" if nome == "Regular" else nome + "Italic"
    return nome


def _renomear(f, familia, peso, italico):
    """Os nomes no padrão das estáticas do Google Fonts (família, estilo, nome PostScript)."""
    estilo = _nome_do_estilo(peso, italico)
    estilo_legivel = re.sub(r"(?<=[a-z])(?=[A-Z])", " ", estilo)
    ribbi = estilo in ("Regular", "Bold", "Italic", "BoldItalic")
    ps = re.sub(r"[^A-Za-z0-9]", "", familia) + "-" + estilo
    nomes = {
        1: familia if ribbi else "%s %s" % (familia, estilo_legivel.replace(" Italic", "")),
        2: {"Regular": "Regular", "Bold": "Bold", "Italic": "Italic", "BoldItalic": "Bold Italic"}.get(
            estilo, "Italic" if italico else "Regular"),
        3: "%s;carrossel-maravi" % ps,
        4: "%s %s" % (familia, estilo_legivel) if estilo != "Regular" else "%s Regular" % familia,
        6: ps,
        16: familia,
        17: estilo_legivel,
    }
    tabela = f["name"]
    tabela.names = [n for n in tabela.names if n.nameID not in nomes and n.nameID != 25]
    for nid, texto in nomes.items():
        tabela.setName(texto, nid, 3, 1, 0x409)
    os2 = f["OS/2"]
    os2.usWeightClass = int(round(peso))
    sel = os2.fsSelection & ~(1 | 32 | 64)
    sel |= (1 if italico else 0) | (32 if estilo.startswith("Bold") else 0) | (64 if estilo == "Regular" else 0)
    os2.fsSelection = sel
    f["head"].macStyle = (1 if estilo.startswith("Bold") else 0) | (2 if italico else 0)
    return ps


def _estatica(arquivo, peso, italico, tam, letras, destino):
    """Grava em `destino` a fonte estática (só com `letras`) e devolve (nome PostScript, peso do arquivo)."""
    from fontTools import subset
    from fontTools.ttLib import TTFont
    from fontTools.varLib import instancer
    f = TTFont(arquivo)
    familia = f["name"].getBestFamilyName()
    opcoes = subset.Options()
    opcoes.layout_features = ["*"]
    opcoes.name_IDs = ["*"]
    opcoes.name_languages = ["*"]
    opcoes.notdef_outline = True
    opcoes.glyph_names = False
    opcoes.hinting = False
    sub = subset.Subsetter(opcoes)
    sub.populate(text="".join(sorted(letras | {" "})))
    sub.subset(f)
    peso_arquivo = f["OS/2"].usWeightClass
    if "fvar" in f:
        lugar = {}
        for eixo in f["fvar"].axes:
            alvo = {"wght": peso, "opsz": tam, "ital": 1 if italico else 0}.get(eixo.axisTag, eixo.defaultValue)
            lugar[eixo.axisTag] = min(max(alvo, eixo.minValue), eixo.maxValue)
        f = instancer.instantiateVariableFont(f, lugar)
        peso_arquivo = lugar.get("wght", peso_arquivo)
    ps = _renomear(f, familia, peso_arquivo, italico)
    # a caixa da fonte igual à altura das letras (o Canva posiciona o texto por ela)
    f["head"].yMin = f["hhea"].descent
    f["head"].yMax = f["hhea"].ascent
    f.recalcBBoxes = False
    f.save(destino)
    return ps, peso_arquivo


def _fontes_estaticas(dados, pasta_tmp):
    """(css, {"familia|peso|italico|tam": família estática}): uma estática por combinação usada."""
    os.makedirs(os.path.join(pasta_tmp, "fontes"), exist_ok=True)
    usos = _usos(dados)
    faces = {chave: _arquivo(chave[0], chave[1], chave[2]) for chave in usos}
    letras_do_arquivo = {}   # as letras de todos os usos de um arquivo (uma estática serve a vários trechos)
    for chave, face in faces.items():
        if face is not None:
            letras_do_arquivo.setdefault(face["arquivo"], set()).update(usos[chave])
    feitas = {}          # (arquivo, peso, italico, tam) -> família estática
    mapa, blocos = {}, []
    for familia, peso, italico, tam in sorted(usos, key=repr):
        face = faces[(familia, peso, italico, tam)]
        if face is None:
            continue
        chave = (face["arquivo"], peso, italico, tam)
        if chave not in feitas:
            nome = "cmpdf-%d" % len(feitas)
            destino = os.path.join(pasta_tmp, "fontes", nome + ".ttf")
            _, peso_css = _estatica(face["arquivo"], peso, face["italico"], tam,
                                    letras_do_arquivo[face["arquivo"]], destino)
            feitas[chave] = nome
            blocos.append('@font-face {\n  font-family: "%s";\n  src: url("%s");\n  font-weight: %d;\n'
                          '  font-style: %s;\n}' % (nome, Path(destino).as_uri(), int(round(peso_css)),
                                                   "italic" if face["italico"] else "normal"))
        mapa["%s|%s|%d|%s" % (familia, _num_js(peso), 1 if italico else 0, _num_js(tam))] = feitas[chave]
    return "\n".join(blocos), mapa


def _num_js(v):
    """O número como o JS escreve (800, não 800.0)."""
    return str(int(v)) if float(v).is_integer() else repr(float(v))


# ---------------------------------------------------------------- camadas

def _gravar_camada(im, caminho_sem_ext):
    """JPG se a imagem é toda opaca (fundo, foto reta), PNG se tem transparência (recorte, desenho,
    sombra, foto girada ou de cantos redondos)."""
    alfa = im.getchannel("A")
    if alfa.getextrema()[0] == 255:
        caminho = caminho_sem_ext + ".jpg"
        im.convert("RGB").save(caminho, quality=JPG_QUALIDADE)
    else:
        caminho = caminho_sem_ext + ".png"
        im.save(caminho)
    return caminho


def _cor_do_fundo(m, valor):
    hexa = valor if valor.startswith("#") else m["cores"][valor]
    return tuple(int(hexa[i:i + 2], 16) for i in (1, 3, 5))


def _camadas(s, dados, pasta_tmp):
    from PIL import Image
    camadas = {}
    m = dados["marca"]

    def guardar(chave, im, caixa, nome):
        caminho = _gravar_camada(im, os.path.join(pasta_tmp, nome))
        x, y, l, a = caixa
        camadas[chave] = {"url": Path(caminho).as_uri(), "x": x, "y": y, "l": l, "a": a}

    for n, card in enumerate(dados["cards"]):
        f = card["fundo"]
        if f["tipo"] in ("foto", "video"):
            im, caixa = s.camada(card["id"])
            fundo = Image.new("RGBA", im.size, (255, 255, 255, 255))
            fundo.alpha_composite(im)
            guardar(card["id"], fundo, caixa, "%02d-fundo" % n)
        else:
            im = Image.new("RGBA", (render.CARD_L, render.CARD_A), _cor_do_fundo(m, f["cor"]) + (255,))
            guardar(card["id"], im, (0, 0, render.CARD_L, render.CARD_A), "%02d-fundo" % n)
        for k, p in enumerate(card["pecas"]):
            if p["tipo"] in ("foto", "recorte", "desenho", "video") or em_curva(p):
                im, caixa = s.camada(card["id"], p["id"])
                guardar("%s/%s" % (card["id"], p["id"]), im, caixa, "%02d-%02d" % (n, k))
            elif p["tipo"] in ("texto", "tarja") and _texto_de(p).get("apoio") == "sombra":
                im, caixa = s.camada(card["id"], p["id"], so_sombra=True)
                guardar("%s/%s/sombra" % (card["id"], p["id"]), im, caixa, "%02d-%02d-sombra" % (n, k))
    return camadas


# ---------------------------------------------------------------- o PDF

def _embutidas(pdf):
    """(nomes das fontes com nome no PDF, quantas foram como desenho Type3)."""
    import pymupdf as fitz
    nomes, desenho = set(), 0
    with fitz.open(pdf) as doc:
        paginas = len(doc)
        for pagina in doc:
            for f in pagina.get_fonts():
                if f[2] == "Type3":
                    desenho += 1
                elif f[3]:
                    nomes.add(f[3].split("+")[-1])
    return sorted(nomes), desenho, paginas


def gerar(pasta, destino=None):
    """O PDF do carrossel pro Canva: {"pdf", "paginas", "fontes": [{"familia", "o_canva_tem"}], "avisos",
    "embutidas"}. Destino padrão: exportados/<nome do projeto>-canva.pdf. As camadas e as fontes estáticas
    ficam numa pasta exportados/.canva-XXXX/, apagada sempre no fim (com erro também)."""
    _precisa_do_fonttools()
    pasta = os.path.abspath(pasta)
    exportados = render.pasta_de_saida(pasta, "exportados")
    os.makedirs(exportados, exist_ok=True)
    nome = projeto.slug(projeto.ler(pasta).get("nome") or "") or "carrossel"
    destino = os.path.abspath(destino) if destino else os.path.join(exportados, nome + "-canva.pdf")
    tmp = tempfile.mkdtemp(prefix=".canva-", dir=exportados)
    try:
        with render.Sessao(pasta) as s:
            dados = s.projeto
            camadas = _camadas(s, dados, tmp)
            css, mapa = _fontes_estaticas(dados, tmp)
            pdf_tmp = os.path.join(tmp, "saida.pdf")
            montado = s.imprimir_pdf(camadas, pdf_tmp, {
                "cssFontes": s._css + "\n" + css, "fontes": mapa, "rotacoes": list(ROTACOES),
                "altura": ALTURA_PAGINA})
        embutidas, como_desenho, paginas = _embutidas(pdf_tmp)
        try:
            gravar_por_troca(destino, lambda t: shutil.copyfile(pdf_tmp, t))
        except OSError as e:
            raise render.ErroRender("não consegui gravar %s (%s)" % (destino, e.strerror or e))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    familias = fontes.familias(dados["marca"])
    lista = [{"familia": f, "o_canva_tem": _tem_fonte(f)} for f in familias]
    avisos = ["suba a fonte %s no Canva antes de importar, ou ela chega trocada" % f["familia"]
              for f in lista if not f["o_canva_tem"]]
    do_projeto = _avisos_do_projeto(dados)
    if como_desenho and not any("emoji" in a for a in do_projeto):   # emoji sempre vai como desenho
        avisos.append("alguma letra foi pro PDF como desenho, não como texto (fonte variável instalada no "
                      "computador): no Canva esse texto pode chegar como imagem")
    avisos += do_projeto
    _avisos_da_pagina(dados, (montado or {}).get("avisos", []), avisos)
    avisos.append(AVISO_JUSTIFICADO)
    return {"pdf": destino, "paginas": paginas, "fontes": lista, "avisos": avisos, "embutidas": embutidas}
