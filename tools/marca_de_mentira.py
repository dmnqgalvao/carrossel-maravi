"""Uma marca inventada, com a verdade escrita em `ESPEC`, pra testar a medida das referências de imagem.

`carrossel(n)` desenha o carrossel `n` (1 ou 2) em cards de 1080 x 1350: capa de "foto" de ruído com película
escura e palavra grande; miolo alternando card partido, tipografia com moldura e foto em janela; fecho escuro
com tarja. As fotos são ruído desenhado aqui, nenhuma vem de fora. Pra olhar os cards:

    python tools/marca_de_mentira.py <pasta>

grava `<pasta>/carrossel-1/01.png`… e `<pasta>/carrossel-2/01.png`….
"""

import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FONTES = os.path.join(RAIZ, "plugins", "carrossel-maravi", "skills", "desenhar", "fontes")
L, A = 1080, 1350
CLARO, ESCURO, ACENTO = "#f4efe6", "#1f2a24", "#d9a441"
MOLDURA = 24
MARGEM = 96

ESPEC = {
    "paleta": {"fundo_claro": CLARO, "fundo_escuro": ESCURO, "acento": ACENTO},
    "moldura": {"cor": ACENTO, "esp": MOLDURA, "onde": "cards claros"},
    "assinatura": {"texto": "@suamarca", "posicao": "inf_esq"},
    "cards": 5,
    # card a card: a forma, o fundo e se tem moldura
    "carrosseis": {
        1: [{"forma": "foto-cheia", "fundo": "foto", "moldura": False},
            {"forma": "card-partido", "fundo": "escuro", "moldura": False},
            {"forma": "tipografia", "fundo": "claro", "moldura": True},
            {"forma": "foto-em-janela", "fundo": "claro", "moldura": True},
            {"forma": "tipografia", "fundo": "escuro", "moldura": False}],
        2: [{"forma": "foto-cheia", "fundo": "foto", "moldura": False},
            {"forma": "foto-em-janela", "fundo": "claro", "moldura": True},
            {"forma": "card-partido", "fundo": "escuro", "moldura": False},
            {"forma": "tipografia", "fundo": "claro", "moldura": True},
            {"forma": "tipografia", "fundo": "escuro", "moldura": False}],
    },
}


def _fonte(nome, tam):
    return ImageFont.truetype(os.path.join(FONTES, nome), tam)


def _grita(tam):
    return _fonte("ArchivoBlack-Regular.ttf", tam)


def _conversa(tam):
    return _fonte("WorkSans[wght].ttf", tam)


def _foto(l, a, semente):
    """Uma "foto" de ruído: degradê de duas cores, manchas, textura graúda e grão, sem nenhuma área lisa."""
    rng = np.random.RandomState(semente)
    pl, pa = l // 4 + 1, a // 4 + 1                 # o que é suave é desenhado pequeno e ampliado
    c1, c2 = rng.randint(40, 200, 3), rng.randint(40, 200, 3)
    t = np.linspace(0, 1, pa)[:, None, None]
    suave = c1 * (1 - t) + c2 * t + np.zeros((pa, pl, 3))
    yy, xx = np.ogrid[:pa, :pl]
    for _ in range(6):
        cx, cy, r = rng.randint(0, pl), rng.randint(0, pa), rng.randint(pl // 8, pl // 3)
        peso = np.exp(-((xx - cx) ** 2 + (yy - cy) ** 2) / (2.0 * r * r))[..., None]
        suave = suave * (1 - 0.5 * peso) + rng.randint(0, 255, 3) * 0.5 * peso
    img = _ampliar(suave, l, a)
    # textura graúda (sobrevive à redução pra 540 px, como o detalhe de uma foto) e grão fino
    img += _ampliar(rng.normal(0, 40, (a // 8 + 1, l // 8 + 1, 3)) + 128, l, a) - 128
    img += rng.normal(0, 20, (a, l, 3))
    return Image.fromarray(np.clip(img, 0, 255).astype(np.uint8))


def _ampliar(m, l, a):
    pequena = Image.fromarray(np.clip(m, 0, 255).astype(np.uint8))
    return np.asarray(pequena.resize((l, a), Image.BICUBIC), dtype=float)


def _assinatura(d, cor):
    d.text((MARGEM, A - MARGEM), "@suamarca", font=_conversa(22), fill=cor, anchor="ls")


def _texto(d, x, y, linhas, fonte, cor, entre):
    for i, linha in enumerate(linhas):
        d.text((x, y + i * entre), linha, font=fonte, fill=cor)


def _com_moldura():
    card = Image.new("RGB", (L, A), ACENTO)
    ImageDraw.Draw(card).rectangle((MOLDURA, MOLDURA, L - MOLDURA - 1, A - MOLDURA - 1), fill=CLARO)
    return card


def _capa(n):
    card = Image.blend(_foto(L, A, 10 + n), Image.new("RGB", (L, A), ESCURO), 0.4)
    d = ImageDraw.Draw(card)
    d.text((MARGEM, 900), "Rotina" if n == 1 else "Pausa", font=_grita(160), fill=CLARO)
    _texto(d, MARGEM, 1110, ["o que muda quando", "você começa cedo"], _conversa(44), CLARO, 56)
    _assinatura(d, CLARO)
    return card


def _partido(n, foto_a_direita):
    card = Image.new("RGB", (L, A), ESCURO)
    x_foto = L // 2 if foto_a_direita else 0
    card.paste(_foto(L // 2, A, 20 + n), (x_foto, 0))
    d = ImageDraw.Draw(card)
    x = MARGEM if foto_a_direita else L // 2 + 64
    d.text((x, 300), "Passo um", font=_grita(64), fill=CLARO)
    _texto(d, x, 420, ["separe o que", "importa antes", "de começar o dia"], _conversa(38), CLARO, 52)
    _assinatura(d, CLARO if foto_a_direita else ESCURO)
    return card


def _tipografia(numero_gigante):
    card = _com_moldura()
    d = ImageDraw.Draw(card)
    if numero_gigante:
        d.text((MARGEM, 120), "3", font=_grita(640), fill=ACENTO)
        d.text((MARGEM, 900), "Três hábitos", font=_grita(72), fill=ESCURO)
        _texto(d, MARGEM, 1010, ["que cabem numa manhã", "sem pressa nenhuma"], _conversa(40), ESCURO, 54)
    else:
        d.text((MARGEM, 220), "O que ninguém", font=_grita(72), fill=ESCURO)
        d.text((MARGEM, 310), "te conta", font=_grita(72), fill=ESCURO)
        _texto(d, MARGEM, 480, ["começar devagar também", "é começar. o corpo", "agradece e a cabeça",
                                "acompanha no tempo dela", "sem cobrança"], _conversa(40), ESCURO, 56)
    _assinatura(d, ESCURO)
    return card


def _janela(n):
    card = _com_moldura()
    card.paste(_foto(760, 620, 30 + n), (160, 360))
    d = ImageDraw.Draw(card)
    d.text((MARGEM, 180), "Antes do café", font=_grita(64), fill=ESCURO)
    _texto(d, MARGEM, 1040, ["um copo de água e", "cinco minutos de luz"], _conversa(38), ESCURO, 52)
    _assinatura(d, ESCURO)
    return card


def _fecho():
    card = Image.new("RGB", (L, A), ESCURO)
    d = ImageDraw.Draw(card)
    _texto(d, MARGEM, 380, ["Gostou?", "Tem mais amanhã"], _grita(64), CLARO, 90)
    d.rectangle((MARGEM, 640, L - MARGEM, 820), fill=ACENTO)
    d.text((MARGEM + 48, 690), "salve pra depois", font=_grita(56), fill=ESCURO)
    _assinatura(d, CLARO)
    return card


def carrossel(n):
    """Os cinco cards do carrossel `n` (1 ou 2), imagens PIL de 1080 x 1350, na ordem do `ESPEC`."""
    if n == 1:
        return [_capa(1), _partido(1, True), _tipografia(False), _janela(1), _fecho()]
    if n == 2:
        return [_capa(2), _janela(2), _partido(2, False), _tipografia(True), _fecho()]
    raise ValueError("só existem os carrosséis 1 e 2")


def main(pasta):
    for n in (1, 2):
        destino = os.path.join(pasta, "carrossel-%d" % n)
        os.makedirs(destino, exist_ok=True)
        for i, card in enumerate(carrossel(n), 1):
            card.save(os.path.join(destino, "%02d.png" % i))
        print(destino)


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("uso: python tools/marca_de_mentira.py <pasta>")
    main(sys.argv[1])
