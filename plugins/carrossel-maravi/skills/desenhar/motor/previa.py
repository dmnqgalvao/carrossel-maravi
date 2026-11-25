"""Prévia: uma folha de contato com todos os cards numa imagem só.

É o que o modelo olha pra julgar a composição antes de mostrar pra pessoa.
Sai em `<projeto>/previa/`: um JPG por card (540 px de largura) e `folha.jpg`.
"""

import os
import shutil
import tempfile

from PIL import Image, ImageDraw, ImageFont

from motor import projeto
from motor.render import SKILL, ErroRender, Sessao

COLUNAS = 5
MINIATURA_L = 320
MARGEM = 8
FUNDO = "#1b1b1b"
AMARELO = "#ffd400"
ROTULO_TAM = 20
ROTULO_A = 30
FONTE = os.path.join(SKILL, "fontes", "Montserrat[wght].ttf")
QUALIDADE = 88


def _fonte():
    f = ImageFont.truetype(FONTE, ROTULO_TAM)
    try:
        f.set_variation_by_name("Bold")
    except Exception:  # sem suporte a fonte variável: segue no peso padrão
        pass
    return f


def montar_folha(rotulos, imagens):
    """Folha de contato: uma miniatura de 320 px de largura por imagem, com o rótulo em amarelo em cima.

    `rotulos` e `imagens` (caminhos) andam juntos. Miniatura mais alta que o dobro da largura é
    encolhida pra caber; a célula tem a altura da maior miniatura."""
    minis = []
    for caminho in imagens:
        with Image.open(caminho) as im:
            im = im.convert("RGB")
            a = round(MINIATURA_L * im.size[1] / im.size[0])
            if a > 2 * MINIATURA_L:
                l, a = max(1, round(MINIATURA_L * 2 * MINIATURA_L / a)), 2 * MINIATURA_L
            else:
                l = MINIATURA_L
            minis.append(im.resize((l, a), Image.LANCZOS))
    celula_a = ROTULO_A + max(m.size[1] for m in minis)
    linhas = (len(minis) + COLUNAS - 1) // COLUNAS
    largura = COLUNAS * (MINIATURA_L + MARGEM) + MARGEM
    altura = linhas * (celula_a + MARGEM) + MARGEM
    folha = Image.new("RGB", (largura, altura), FUNDO)
    desenho = ImageDraw.Draw(folha)
    fonte = _fonte()
    for i, (rotulo, mini) in enumerate(zip(rotulos, minis)):
        x = MARGEM + (i % COLUNAS) * (MINIATURA_L + MARGEM)
        y = MARGEM + (i // COLUNAS) * (celula_a + MARGEM)
        desenho.text((x, y + ROTULO_A // 2), rotulo, font=fonte, fill=AMARELO, anchor="lm")
        folha.paste(mini, (x, y + ROTULO_A))
    return folha


def _folha(cards, imagens):
    """cards: [{id, papel}]; imagens: caminhos dos JPG na mesma ordem."""
    return montar_folha(["%s · %s" % (c["id"], c["papel"]) for c in cards], imagens)


def gerar(pasta_prj):
    """Gera `previa/<id>.jpg` de cada card e `previa/folha.jpg`; devolve os caminhos relativos ao projeto."""
    pasta = os.path.abspath(pasta_prj)
    cards = projeto.ler(pasta)["cards"]
    if not cards:
        raise ErroRender("o projeto não tem nenhum card, então não há o que mostrar na prévia.")
    destino = os.path.join(pasta, "previa")
    tmp = tempfile.mkdtemp(prefix="cm-previa-")
    try:
        with Sessao(pasta) as s:
            pngs = s.png(tmp, escala=0.5)
        os.makedirs(destino, exist_ok=True)
        jpgs = []
        for card, png in zip(cards, pngs):
            caminho = os.path.join(destino, card["id"] + ".jpg")
            with Image.open(png) as im:
                im.convert("RGB").save(caminho, "JPEG", quality=QUALIDADE)
            jpgs.append(caminho)
        folha = os.path.join(destino, "folha.jpg")
        _folha(cards, jpgs).save(folha, "JPEG", quality=QUALIDADE)
        guardar = set(os.path.basename(c) for c in jpgs) | {"folha.jpg"}
        for nome in os.listdir(destino):
            if nome not in guardar:
                os.remove(os.path.join(destino, nome))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    return {"folha": "previa/folha.jpg", "cards": ["previa/" + os.path.basename(c) for c in jpgs]}
