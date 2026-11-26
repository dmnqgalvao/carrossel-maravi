"""Referências de uma marca: guarda e mede designs existentes pra o modelo aprender o estilo deles.

Entra arquivo local (PDF do Canva, prints e imagens do Instagram, pastas deles). Nada vai pra rede e
nada é gravado fora de `<dados>/marcas/<slug>/`. Em `referencias/<rótulo>/` ficam as páginas
(540 px de largura), as folhas de contato, as medidas por página e um resumo. O estilo que o modelo
escreve depois fica em `<dados>/marcas/<slug>/estilo.md`.
"""

import json
import os
import re
import shutil
import statistics
import tempfile
from collections import Counter

from PIL import Image, ImageOps

from motor import foto, marca, previa
from motor.foto import ErroFoto
from motor.projeto import contar_palavras

LIMITE_PAGINAS = 600
LARGURA_PAGINA = 540
LARGURA_NORMAL = 1080
POR_FOLHA = 20
QUALIDADE = 85
EXTENSOES = (".pdf",) + foto.EXTENSOES
_PREFIXO = re.compile(r"^[A-Z]{6}\+")


class ErroReferencia(Exception):
    """Erro de referência, com mensagem pronta pra mostrar à pessoa."""


# ---------------------------------------------------------------- origens

def _expandir(origens):
    """Lista de arquivos (PDF ou imagem) na ordem dada; pasta entra ordenada pelo nome, sem descer."""
    if not origens:
        raise ErroReferencia("passe pelo menos um PDF, imagem ou pasta de imagens")
    arquivos = []
    for origem in origens:
        if os.path.isdir(origem):
            nomes = sorted(n for n in os.listdir(origem)
                           if not n.startswith(".") and n.lower().endswith(EXTENSOES)
                           and os.path.isfile(os.path.join(origem, n)))
            if not nomes:
                raise ErroReferencia("a pasta %s não tem PDF nem imagem (pdf, jpg, png, webp, heic)" % origem)
            arquivos += [os.path.join(origem, n) for n in nomes]
        elif os.path.isfile(origem):
            if not origem.lower().endswith(EXTENSOES):
                raise ErroReferencia("%s não é PDF nem imagem (pdf, jpg, png, webp, heic)" % origem)
            arquivos.append(origem)
        else:
            raise ErroReferencia("não achei %s" % origem)
    return arquivos


def _abrir_pdf(caminho):
    import pymupdf
    try:
        doc = pymupdf.open(caminho)
    except Exception as e:
        raise ErroReferencia("não consegui abrir o PDF %s: %s" % (caminho, e))
    if doc.needs_pass:
        doc.close()
        raise ErroReferencia("o PDF %s tem senha" % caminho)
    return doc


def _plano(arquivos, paginas, origens):
    """[(arquivo, número da página no PDF ou None)] com os números originais; confere os limites antes de renderizar."""
    if paginas is not None and not (len(arquivos) == 1 and arquivos[0].lower().endswith(".pdf")
                                    and os.path.isfile(origens[0])):
        raise ErroReferencia("--paginas só vale quando você passa um único PDF")
    plano = []
    for arquivo in arquivos:
        if not arquivo.lower().endswith(".pdf"):
            plano.append((arquivo, None))
            continue
        doc = _abrir_pdf(arquivo)
        try:
            total = doc.page_count
        finally:
            doc.close()
        if paginas is None:
            numeros = range(1, total + 1)
        else:
            de, ate = paginas
            if de < 1 or ate < de or ate > total:
                raise ErroReferencia("intervalo %d-%d fora do PDF, que tem %d páginas" % (de, ate, total))
            numeros = range(de, ate + 1)
        plano += [(arquivo, n) for n in numeros]
        if len(plano) > LIMITE_PAGINAS:
            break
    if len(plano) > LIMITE_PAGINAS:
        raise ErroReferencia("são páginas demais de uma vez (o limite é %d por chamada). "
                             "Passe um intervalo, por exemplo --paginas 1-200." % LIMITE_PAGINAS)
    return plano


# ---------------------------------------------------------------- uma página

def _hex(cor):
    return "#%06x" % cor


def _sem_prefixo(nome):
    return _PREFIXO.sub("", nome)


def _textos(pagina, k):
    """Spans da página normalizados pra largura 1080. Sombra (mesmo texto na mesma posição) fica só na última cópia."""
    saida = []
    for bloco in pagina.get_text("dict")["blocks"]:
        for linha in bloco.get("lines", []):
            for span in linha["spans"]:
                texto = span["text"].strip()
                if not texto:
                    continue
                x0, y0, x1, y1 = span["bbox"]
                item = {"t": texto, "fonte": _sem_prefixo(span.get("font") or ""), "tam": round(span["size"] * k, 1),
                        "cor": _hex(span["color"]), "x": round(x0 * k, 1), "y": round(y0 * k, 1),
                        "l": round((x1 - x0) * k, 1), "a": round((y1 - y0) * k, 1)}
                chave = (item["t"], round(item["x"]), round(item["y"]))
                saida = [s for s in saida if (s["t"], round(s["x"]), round(s["y"])) != chave]
                saida.append(item)
    return saida


def _pagina_pdf(doc, numero):
    """(imagem PIL de 540 px de largura, medidas da página)."""
    import pymupdf
    pagina = doc[numero - 1]
    k = LARGURA_NORMAL / pagina.rect.width
    esc = LARGURA_PAGINA / pagina.rect.width
    pix = pagina.get_pixmap(matrix=pymupdf.Matrix(esc, esc), alpha=False)
    img = Image.frombytes("RGB", (pix.width, pix.height), pix.samples)
    medida = {"l": LARGURA_NORMAL, "a": round(pagina.rect.height * k), "imagens": len(pagina.get_images()),
              "textos": _textos(pagina, k)}
    return img, medida


def _pagina_imagem(caminho):
    try:
        img = foto._abrir(caminho)
    except ErroFoto as e:
        raise ErroReferencia(str(e))
    img = ImageOps.exif_transpose(img)
    if img.mode in ("RGBA", "LA", "P"):
        fundo = Image.new("RGB", img.size, "#ffffff")
        rgba = img.convert("RGBA")
        fundo.paste(rgba, mask=rgba.getchannel("A"))
        img = fundo
    img = img.convert("RGB")
    a = max(1, round(img.height * LARGURA_PAGINA / img.width))
    medida = {"l": LARGURA_NORMAL, "a": round(img.height * LARGURA_NORMAL / img.width), "imagens": 1, "textos": []}
    return img.resize((LARGURA_PAGINA, a), Image.LANCZOS), medida


# ---------------------------------------------------------------- resumo

def _palavras(medida):
    """Palavras de uma página, com a conta do motor. Cada texto medido é uma caixa: conta sozinho, sem emendar
    no vizinho."""
    return sum(contar_palavras([t]) for t in medida["textos"])


def _resumo(medidas, fundos):
    formatos = Counter("%dx%d" % (m["l"], m["a"]) for m in medidas)
    textos = [t for m in medidas for t in m["textos"]]
    por_fonte = {}
    for t in textos:
        f = por_fonte.setdefault(t["fonte"], {"letras": 0, "tam": Counter()})
        n = len("".join(t["t"].split()))
        f["letras"] += n
        f["tam"][round(t["tam"])] += n
    fontes = [{"nome": nome, "letras": f["letras"], "tamanhos": [t for t, _ in f["tam"].most_common(3)]}
              for nome, f in sorted(por_fonte.items(), key=lambda kv: (-kv[1]["letras"], kv[0]))]
    cores = Counter()
    for t in textos:
        cores[t["cor"]] += len("".join(t["t"].split()))
    com_texto = [m for m in medidas if m["textos"]]
    palavras = [_palavras(m) for m in com_texto]
    if palavras:
        pal = {"mediana": statistics.median(palavras), "min": min(palavras), "max": max(palavras)}
        pal = {k: int(v) if v == int(v) else v for k, v in pal.items()}
    else:
        pal = {"mediana": None, "min": None, "max": None}
    margem = Counter(round(t["x"]) for t in textos).most_common(1)
    return {"paginas": len(medidas), "formatos": dict(formatos.most_common()), "fontes": fontes,
            "cores_texto": [c for c, _ in cores.most_common(6)],
            "cores_fundo": [c for c, _ in fundos.most_common(6)],
            "palavras_por_pagina": pal, "margem_esquerda": margem[0][0] if margem else None}


# ---------------------------------------------------------------- folhas

def _folhas(pasta, numeros):
    """Folhas de contato de 20 páginas em `folhas/`; devolve os caminhos."""
    os.makedirs(os.path.join(pasta, "folhas"))
    caminhos = []
    for i in range(0, len(numeros), POR_FOLHA):
        grupo = numeros[i:i + POR_FOLHA]
        folha = previa.montar_folha(["p%d" % n for n in grupo],
                                    [os.path.join(pasta, "paginas", "p%03d.jpg" % n) for n in grupo])
        caminho = os.path.join(pasta, "folhas", "folha_%03d-%03d.jpg" % (grupo[0], grupo[-1]))
        folha.save(caminho, "JPEG", quality=QUALIDADE)
        caminhos.append(caminho)
    return caminhos


# ---------------------------------------------------------------- guardar

def _gravar_json(caminho, dados):
    with open(caminho, "w", encoding="utf-8") as f:
        json.dump(dados, f, ensure_ascii=False, indent=2)


def _pasta_referencias(nome_marca):
    return os.path.join(marca.pasta_da_marca(nome_marca), "referencias")


def _rotulo(raiz, rotulo):
    if rotulo is None:
        n = 1
        while os.path.exists(os.path.join(raiz, "ref-%d" % n)):
            n += 1
        return "ref-%d" % n
    limpo = re.sub(r"[^a-z0-9]+", "-", rotulo.lower()).strip("-") if isinstance(rotulo, str) else ""
    if not limpo or limpo != rotulo:
        raise ErroReferencia("rótulo inválido: use letras minúsculas, números e hífen (ex.: ref-1, feed-2026)")
    return limpo


def guardar(nome_marca, origens, rotulo=None, paginas=None):
    """Guarda e mede as referências em `<dados>/marcas/<slug>/referencias/<rótulo>/`.

    `origens`: PDFs, imagens ou pastas (sem descer). `paginas`: (de, até) de um PDF só, com os
    números originais das páginas. Devolve {"pasta", "paginas", "folhas", "resumo"}."""
    raiz = _pasta_referencias(nome_marca)
    arquivos = _expandir(origens)
    plano = _plano(arquivos, paginas, origens)
    rotulo = _rotulo(raiz, rotulo)
    os.makedirs(raiz, exist_ok=True)
    tmp = tempfile.mkdtemp(prefix=".tmp-", dir=raiz)
    try:
        os.makedirs(os.path.join(tmp, "paginas"))
        medidas, numeros, fundos = [], [], Counter()
        doc, doc_de = None, None
        try:
            for i, (arquivo, num_pdf) in enumerate(plano):
                if num_pdf is None:
                    img, medida = _pagina_imagem(arquivo)
                else:
                    if doc_de != arquivo:
                        if doc is not None:
                            doc.close()
                        doc, doc_de = _abrir_pdf(arquivo), arquivo
                    try:
                        img, medida = _pagina_pdf(doc, num_pdf)
                    except Exception as e:  # página danificada: o PyMuPDF não diz de outro jeito
                        raise ErroReferencia("não consegui ler a página %d de %s (%s). Exporte o PDF de novo "
                                             "ou passe só as outras páginas com --paginas."
                                             % (num_pdf, os.path.basename(arquivo),
                                                (str(e).splitlines() or [type(e).__name__])[0]))
                numero = num_pdf if paginas is not None else i + 1
                img.save(os.path.join(tmp, "paginas", "p%03d.jpg" % numero), "JPEG", quality=QUALIDADE)
                fundos.update(marca.cores_dominantes(img, 3)[:2])
                medidas.append(medida)
                numeros.append(numero)
        finally:
            if doc is not None:
                doc.close()
        _folhas(tmp, numeros)
        resumo = _resumo(medidas, fundos)
        _gravar_json(os.path.join(tmp, "medidas.json"), medidas)
        _gravar_json(os.path.join(tmp, "resumo.json"), resumo)
        destino = os.path.join(raiz, rotulo)
        if os.path.isdir(destino):
            shutil.rmtree(destino)
        os.replace(tmp, destino)
    except OSError as e:  # disco cheio, sem permissão
        shutil.rmtree(tmp, ignore_errors=True)
        raise ErroReferencia("não consegui gravar a referência em %s (%s)" % (raiz, e.strerror or e))
    except BaseException:
        shutil.rmtree(tmp, ignore_errors=True)
        raise
    folhas = [os.path.join(destino, "folhas", n) for n in sorted(os.listdir(os.path.join(destino, "folhas")))]
    return {"pasta": destino, "paginas": len(medidas), "folhas": folhas, "resumo": resumo}


def listar(nome_marca):
    """[{"rotulo", "paginas", "medidas_de_texto"}] das referências guardadas, na ordem dos rótulos."""
    raiz = _pasta_referencias(nome_marca)
    if not os.path.isdir(raiz):
        return []
    saida = []
    for nome in sorted(os.listdir(raiz), key=lambda n: [int(p) if p.isdigit() else p for p in re.split(r"(\d+)", n)]):
        arq = os.path.join(raiz, nome, "medidas.json")
        if nome.startswith(".") or not os.path.isfile(arq):
            continue
        with open(arq, encoding="utf-8") as f:
            medidas = json.load(f)
        saida.append({"rotulo": nome, "paginas": len(medidas), "medidas_de_texto": any(m["textos"] for m in medidas)})
    return saida


# ---------------------------------------------------------------- estilo

def _arquivo_estilo(nome_marca):
    return os.path.join(marca.pasta_da_marca(nome_marca), "estilo.md")


def estilo(nome_marca):
    """O texto do `estilo.md` da marca, ou None se ainda não existe."""
    try:
        with open(_arquivo_estilo(nome_marca), encoding="utf-8") as f:
            return f.read()
    except FileNotFoundError:
        return None


def gravar_estilo(nome_marca, texto):
    """Grava (substituindo, de forma atômica) o `estilo.md` da marca e devolve o caminho."""
    if not isinstance(texto, str) or not texto.strip():
        raise ErroReferencia("o estilo está vazio")
    caminho = _arquivo_estilo(nome_marca)
    pasta = os.path.dirname(caminho)
    os.makedirs(pasta, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix=".estilo-", suffix=".tmp", dir=pasta)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write(texto)
        os.replace(tmp, caminho)
    except BaseException:
        if os.path.exists(tmp):
            os.remove(tmp)
        raise
    return caminho


# ---------------------------------------------------------------- texto pra pessoa

def descrever(resumo):
    """O resumo em linhas legíveis."""
    linhas = ["páginas: %d" % resumo["paginas"],
              "formatos: " + ", ".join("%s (%d)" % kv for kv in resumo["formatos"].items())]
    if resumo["fontes"]:
        linhas.append("fontes:")
        for f in resumo["fontes"]:
            linhas.append("  %s: %d letras, tamanhos mais comuns %s" % (f["nome"], f["letras"],
                                                                      ", ".join(str(t) for t in f["tamanhos"])))
        linhas.append("cores do texto: " + ", ".join(resumo["cores_texto"]))
        p = resumo["palavras_por_pagina"]
        linhas.append("palavras por página: mediana %s, de %s a %s" % (p["mediana"], p["min"], p["max"]))
        linhas.append("margem esquerda: %s px" % resumo["margem_esquerda"])
    else:
        linhas.append("sem texto medido (só imagem): tamanhos e margem são estimativa a olho")
    linhas.append("cores de fundo: " + ", ".join(resumo["cores_fundo"]))
    return "\n".join(linhas)
