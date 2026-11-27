"""Prova de estilo: uma amostra composta pela ficha, ao lado de um post da referência.

`amostra` prepara o projeto da amostra a partir de um carrossel da referência: a forma de cada card, uma foto
de mentira no lugar de cada foto (cinza com manchas, a luz média medida, a proporção da caixa medida; nenhum
pixel da referência entra no projeto) e, de PDF, o texto do post. `comparar` monta o lado a lado: uma linha por
pasta (a referência, a amostra), miniaturas de 300 px de largura com a proporção de cada imagem.
"""

import os
import re
import shutil
import tempfile

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

from motor import dentro, estrutura, gravar_por_troca, projeto, referencia
from motor.foto import importar
from motor.previa import AMARELO, FONTE, FUNDO
from motor.referencia import ErroReferencia

MINIATURA_L = 300
MARGEM = 12
ROTULO_A = 40
ROTULO_TAM = 22
QUALIDADE = 88
EXTENSOES = (".jpg", ".jpeg", ".png")

# a foto de mentira
FOTO_LADO = 1600           # px do lado maior
FOTO_MANCHAS = 7
FOTO_VARIACAO = 28         # quanto as manchas sobem ou descem a luz (0 a 255)
FOTO_PALAVRA = 10          # quanto a palavra FOTO se afasta da luz em volta: bem apagada
CARD_L = 1080


# ---------------------------------------------------------------- comparar

def _natural(nome):
    return [int(p) if p.isdigit() else p.lower() for p in re.split(r"(\d+)", nome)]


def imagens_de(pasta, intervalo=None):
    """Os jpg e png da pasta em ordem natural (`p2` antes de `p10`), sem as folhas de contato nem os ocultos.
    `intervalo` é (de, até), contando a partir de 1 na lista."""
    if not os.path.isdir(pasta):
        raise ErroReferencia("não achei a pasta %s" % pasta)
    nomes = sorted((n for n in os.listdir(pasta)
                    if n.lower().endswith(EXTENSOES) and not n.startswith(".") and not n.lower().startswith("folha")
                    and os.path.isfile(os.path.join(pasta, n))), key=_natural)
    if not nomes:
        raise ErroReferencia("a pasta %s não tem imagem (jpg ou png)" % pasta)
    if intervalo is not None:
        de, ate = intervalo
        if de < 1 or ate < de or ate > len(nomes):
            raise ErroReferencia("intervalo %d-%d fora da pasta %s, que tem %d imagens" % (de, ate, pasta, len(nomes)))
        nomes = nomes[de - 1:ate]
    return [os.path.join(pasta, n) for n in nomes]


def _fonte():
    f = ImageFont.truetype(FONTE, ROTULO_TAM)
    try:
        f.set_variation_by_name("Bold")
    except Exception:  # sem suporte a fonte variável: segue no peso padrão
        pass
    return f


def _miniatura(caminho):
    try:
        with Image.open(caminho) as im:
            im = im.convert("RGB")
            a = max(1, round(MINIATURA_L * im.height / im.width))
            return im.resize((MINIATURA_L, a), Image.LANCZOS)
    except OSError as e:
        raise ErroReferencia("não consegui abrir a imagem %s (%s)" % (caminho, e))


def comparar(saida, linhas):
    """O lado a lado: `linhas` = [(rótulo, [caminhos])], uma linha por rótulo, com o rótulo em amarelo em cima
    e as miniaturas sem esticar. Grava o JPG em `saida` (trocando, nunca seguindo um atalho) e devolve
    (largura, altura)."""
    if not saida.lower().endswith((".jpg", ".jpeg")):
        raise ErroReferencia("o lado a lado sai em JPG: termine o nome com .jpg")
    if len(linhas) < 2:
        raise ErroReferencia("pra comparar são duas linhas ou mais (a referência e a amostra)")
    for rotulo, caminhos in linhas:
        if not caminhos:
            raise ErroReferencia("a linha %s está sem imagem" % rotulo)
    pasta = os.path.dirname(os.path.abspath(saida))
    if not os.path.isdir(pasta):
        raise ErroReferencia("não achei a pasta %s" % pasta)
    minis = [(rotulo, [_miniatura(c) for c in caminhos]) for rotulo, caminhos in linhas]
    colunas = max(len(m) for _, m in minis)
    alturas = [ROTULO_A + max(m.height for m in ms) for _, ms in minis]
    largura = MARGEM + colunas * (MINIATURA_L + MARGEM)
    altura = MARGEM + sum(a + MARGEM for a in alturas)
    folha = Image.new("RGB", (largura, altura), FUNDO)
    desenho = ImageDraw.Draw(folha)
    fonte = _fonte()
    y = MARGEM
    for (rotulo, ms), a in zip(minis, alturas):
        desenho.text((MARGEM, y + ROTULO_A // 2), rotulo, font=fonte, fill=AMARELO, anchor="lm")
        for i, m in enumerate(ms):
            folha.paste(m, (MARGEM + i * (MINIATURA_L + MARGEM), y + ROTULO_A))
        y += a + MARGEM
    try:
        gravar_por_troca(saida, lambda t: folha.save(t, "JPEG", quality=QUALIDADE))
    except OSError as e:
        raise ErroReferencia("não consegui gravar %s (%s)" % (saida, e.strerror or e))
    return largura, altura


# ---------------------------------------------------------------- amostra

def foto_de_mentira(largura, altura, lum, semente=0):
    """Uma foto cinza de `largura` x `altura`, com manchas suaves, luz média `lum` (0 a 1) e a palavra FOTO
    bem apagada no meio. Não tem cor: é só pra ocupar o lugar e a luz da foto de verdade."""
    rng = np.random.RandomState(semente)
    pl, pa = max(2, largura // 16), max(2, altura // 16)
    yy, xx = np.mgrid[:pa, :pl]
    campo = np.zeros((pa, pl))
    for _ in range(FOTO_MANCHAS):
        cx, cy, r = rng.uniform(0, pl), rng.uniform(0, pa), rng.uniform(0.15, 0.4) * max(pl, pa)
        campo += rng.uniform(-1, 1) * np.exp(-((xx - cx) ** 2 + (yy - cy) ** 2) / (2.0 * r * r))
    if np.abs(campo).max() > 0:
        campo = campo / np.abs(campo).max()
    alvo = min(max(lum, 0.0), 1.0) * 255
    pequena = Image.fromarray(np.clip(alvo + FOTO_VARIACAO * campo, 0, 255).astype(np.uint8))
    img = pequena.resize((largura, altura), Image.BICUBIC).filter(ImageFilter.GaussianBlur(4))
    d = ImageDraw.Draw(img)
    fonte = ImageFont.truetype(FONTE, max(12, min(largura, altura) // 6))
    tom = alvo + FOTO_PALAVRA if alvo < 128 else alvo - FOTO_PALAVRA
    d.text((largura / 2, altura / 2), "FOTO", font=fonte, fill=int(round(tom)), anchor="mm")
    arr = np.asarray(img, dtype=float)
    arr = np.clip(arr + (alvo - arr.mean()), 0, 255)     # acerta a luz média depois das manchas e da palavra
    return Image.fromarray(arr.astype(np.uint8)).convert("RGB")


def _tirar_amostra_antiga(prj, nome):
    """Apaga `fotos/<nome>` e a análise dela, se forem arquivos de dentro do projeto (atalho não é seguido)."""
    for rel in (os.path.join("fotos", nome), os.path.join("fotos", ".analise", nome + ".json"),
                os.path.join("fotos", ".analise", nome + ".recorte.png")):
        caminho = os.path.join(prj, rel)
        if os.path.lexists(caminho) and not os.path.islink(caminho) and os.path.isfile(caminho) \
                and dentro(caminho, prj):
            os.remove(caminho)


def _texto(medida):
    """As linhas do texto da página, de cima pra baixo (só de PDF), ou None."""
    if not medida["textos"]:
        return None
    return [t["t"] for t in sorted(medida["textos"], key=lambda t: (round(t["y"]), t["x"]))]


def amostra(nome_marca, rotulo, pasta_prj, paginas=None):
    """Prepara o projeto da amostra a partir do carrossel `rotulo` (ou das `paginas` dele):
    [{"pagina", "forma", "foto": "fotos/amostra-NN.jpg" | None, "texto": [linhas] | None, "imagem": página}].
    Cada foto da referência vira uma foto de mentira em `fotos/`, com a proporção da caixa e a luz medidas."""
    if not os.path.isfile(os.path.join(pasta_prj, projeto.ARQUIVO)):
        raise ErroReferencia("%s não é a pasta de um projeto (falta o %s). Crie com cm novo e passe a pasta dele."
                             % (pasta_prj, projeto.ARQUIVO))
    medidas = referencia.medidas(nome_marca, rotulo)
    numeros = estrutura._numeros(nome_marca, rotulo, medidas)
    indices = estrutura._escolher(numeros, paginas, rotulo)
    pasta_paginas = os.path.join(referencia._pasta_referencias(nome_marca), rotulo, "paginas")
    tmp = tempfile.mkdtemp(prefix="cm-amostra-")
    saida = []
    try:
        for i in indices:
            m, n = medidas[i], numeros[i]
            foto = m["imagem"].get("foto")
            rel = None
            if foto:
                c = foto["caixa"]
                l, a = c["l"] * CARD_L, c["a"] * CARD_L * m["a"] / float(m["l"])
                k = FOTO_LADO / max(l, a)
                nome = "amostra-%02d.jpg" % n
                origem = os.path.join(tmp, nome)
                foto_de_mentira(max(1, round(l * k)), max(1, round(a * k)), foto["lum"], semente=n) \
                    .save(origem, "JPEG", quality=90)
                _tirar_amostra_antiga(pasta_prj, nome)
                rel = importar(origem, pasta_prj)
            saida.append({"pagina": n, "forma": m["imagem"]["forma"], "foto": rel, "texto": _texto(m),
                          "imagem": os.path.join(pasta_paginas, "p%03d.jpg" % n)})
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    return saida


def descrever(paginas):
    """Uma linha por página: a forma, a foto de mentira e o texto (ou onde lê-lo)."""
    linhas = []
    for p in paginas:
        foto = "foto %s" % p["foto"] if p["foto"] else "sem foto"
        texto = ("texto: " + " / ".join(p["texto"])) if p["texto"] else "leia o texto em %s" % p["imagem"]
        linhas.append("p%d %s: %s; %s" % (p["pagina"], p["forma"], foto, texto))
    return "\n".join(linhas)
