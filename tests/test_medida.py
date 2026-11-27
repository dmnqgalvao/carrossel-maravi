import importlib.util
import io
import os

import pytest
from PIL import Image, ImageDraw

from motor import medida

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_spec = importlib.util.spec_from_file_location("marca_de_mentira", os.path.join(RAIZ, "tools", "marca_de_mentira.py"))
mentira = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(mentira)


def como_guardado(card):
    """O card como o `referencia.guardar` grava: 540 px de largura, JPEG."""
    pequeno = card.resize((540, round(card.height * 540 / card.width)), Image.LANCZOS)
    buf = io.BytesIO()
    pequeno.save(buf, "JPEG", quality=85)
    buf.seek(0)
    return Image.open(buf).convert("RGB")


_cache = {}


def cards(n):
    if n not in _cache:
        _cache[n] = [como_guardado(c) for c in mentira.carrossel(n)]
    return _cache[n]


def rgb(cor):
    return tuple(int(cor[i:i + 2], 16) for i in (1, 3, 5))


def perto(a, b, tol=8):
    return all(abs(x - y) <= tol for x, y in zip(rgb(a), rgb(b)))


def test_card_de_tipografia():
    m = medida.medir(cards(1)[2])
    assert m["forma"] == "tipografia" and m["foto"] is None and m["fundo"] == "claro"
    assert perto(m["chapadas"][0]["cor"], mentira.CLARO) and m["chapadas"][0]["fracao"] > 0.5
    assert m["grafismo"], "o título e o corpo são grafismo"
    for c in m["grafismo"]:
        assert set(c) == {"x", "y", "l", "a"} and all(0 <= c[k] <= 1 for k in c)


def test_card_escuro():
    m = medida.medir(cards(1)[4])
    assert m["forma"] == "tipografia" and m["fundo"] == "escuro" and m["foto"] is None
    cores = [c["cor"] for c in m["chapadas"]]
    assert perto(cores[0], mentira.ESCURO)
    assert any(perto(c, mentira.ACENTO) for c in cores), "a tarja é cor lisa"


def test_moldura_e_medida_e_nao_vira_foto():
    for card in (cards(1)[2], cards(1)[3], cards(2)[1], cards(2)[3]):
        m = medida.moldura(card)
        assert m is not None and perto(m["cor"], mentira.ACENTO)
        assert abs(m["esp"] - mentira.MOLDURA) <= 3
        assert set(m) == {"cor", "esp"}
    m = medida.medir(cards(1)[2])
    assert m["moldura"] == medida.moldura(cards(1)[2])
    assert m["foto"] is None, "a moldura não é foto"


def test_numero_gigante_nao_e_foto():
    m = medida.medir(cards(2)[3])
    assert m["forma"] == "tipografia" and m["foto"] is None
    assert any(c["a"] > 0.3 for c in m["grafismo"]), "o número gigante vira um grafismo alto"


def test_card_partido_da_a_caixa_da_foto():
    m = medida.medir(cards(1)[1])
    assert m["forma"] == "card-partido" and m["fundo"] == "escuro" and m["moldura"] is None
    c = m["foto"]["caixa"]
    assert abs(c["x"] - 0.5) <= 0.05 and c["y"] <= 0.05 and abs(c["l"] - 0.5) <= 0.05 and c["a"] >= 0.95
    assert 0.4 <= m["foto"]["fracao"] <= 0.55 and 0 < m["foto"]["lum"] < 1
    m = medida.medir(cards(2)[2])                        # foto à esquerda
    assert m["forma"] == "card-partido" and m["foto"]["caixa"]["x"] <= 0.05


def test_foto_em_janela():
    m = medida.medir(cards(1)[3])
    assert m["forma"] == "foto-em-janela" and m["fundo"] == "claro"
    c = m["foto"]["caixa"]
    assert abs(c["x"] - 160 / 1080) <= 0.05 and abs(c["y"] - 360 / 1350) <= 0.05
    assert abs(c["l"] - 760 / 1080) <= 0.06 and abs(c["a"] - 620 / 1350) <= 0.06


def test_foto_cheia():
    for n in (1, 2):
        m = medida.medir(cards(n)[0])
        assert m["forma"] == "foto-cheia" and m["fundo"] == "foto" and m["moldura"] is None
        assert m["foto"]["fracao"] >= 0.7 and m["foto"]["lum"] < 0.5    # película escura


def _cartao_sobre_foto(margem=100, painel="#f4efe6"):
    """Foto com ruído no card todo e um painel liso arredondado no meio, a `margem` px dos quatro lados."""
    import numpy as np
    rng = np.random.default_rng(7)
    base = np.linspace(60, 200, 1350)[:, None, None] + rng.normal(0, 30, (1350, 1080, 3))
    card = Image.fromarray(np.clip(base + np.array([30, 0, -20]), 0, 255).astype("uint8"))
    d = ImageDraw.Draw(card)
    d.rounded_rectangle((margem, margem, 1080 - margem, 1350 - margem), radius=48, fill=painel)
    d.text((margem + 80, margem + 120), "um titulo", fill="#1f2a24")
    return como_guardado(card)


def test_painel_liso_no_meio_da_foto_e_cartao_sobre_foto():
    m = medida.medir(_cartao_sobre_foto())
    assert m["forma"] == "cartao-sobre-foto", m["forma"]
    assert m["foto"] is not None and perto(m["chapadas"][0]["cor"], "#f4efe6")


def test_painel_encostado_em_duas_bordas_continua_card_partido():
    import numpy as np
    rng = np.random.default_rng(3)
    card = Image.fromarray(np.clip(rng.normal(120, 40, (1350, 1080, 3)), 0, 255).astype("uint8"))
    ImageDraw.Draw(card).rectangle((0, 700, 1080, 1350), fill="#f4efe6")      # faixa embaixo: três bordas
    assert medida.medir(como_guardado(card))["forma"] == "card-partido"
    card = Image.fromarray(np.clip(rng.normal(120, 40, (1350, 1080, 3)), 0, 255).astype("uint8"))
    ImageDraw.Draw(card).rectangle((440, 600, 1080, 1350), fill="#f4efe6")    # canto: duas bordas
    assert medida.medir(como_guardado(card))["forma"] == "card-partido"


def test_sem_moldura_devolve_none():
    for card in (cards(1)[0], cards(1)[1], cards(1)[4]):
        assert medida.moldura(card) is None
    liso = Image.new("RGB", (540, 675), mentira.CLARO)      # card liso com texto: margem não é moldura
    ImageDraw.Draw(liso).rectangle((48, 48, 492, 300), fill=mentira.ESCURO)
    assert medida.moldura(liso) is None
    assert medida.moldura(Image.new("RGB", (540, 675), mentira.CLARO)) is None


def _pagina(*cores):
    return {"chapadas": [{"cor": c, "fracao": f} for c, f in cores], "moldura": None, "forma": "tipografia",
            "fundo": "claro"}


def test_resumir_paleta_so_com_cor_que_volta():
    lista = [_pagina(("#f4efe6", 0.8), ("#ff0000", 0.1)), _pagina(("#f6f0e4", 0.7), ("#1f2a24", 0.2)),
             _pagina(("#f4efe6", 0.6), ("#1f2a24", 0.3)), _pagina(("#f4efe6", 0.9)), _pagina(("#1f2a24", 0.9))]
    p = medida.resumir(lista)["paleta"]
    assert [x["paginas"] for x in p] == [[1, 2, 3, 4], [2, 3, 5]], "o vermelho de uma página só fica de fora"
    assert perto(p[0]["cor"], "#f4efe6", 2) and perto(p[1]["cor"], "#1f2a24", 0)
    assert abs(p[0]["fracao"] - (0.8 + 0.7 + 0.6 + 0.9) / 5) <= 0.01
    # com menos de 4 páginas, a cor precisa estar em todas
    p = medida.resumir(lista[1:4])["paleta"]
    assert [x["paginas"] for x in p] == [[1, 2, 3]]
    assert [x["paginas"] for x in medida.resumir(lista[:3], numeros=[5, 6, 7])["paleta"]] == [[5, 6, 7]]
    assert medida.resumir([])["paleta"] == []


def test_resumir_conta_formas_e_moldura():
    r = medida.resumir([medida.medir(c) for c in cards(1)])
    espec = mentira.ESPEC["carrosseis"][1]
    contas = {}
    for c in espec:
        contas[c["forma"]] = contas.get(c["forma"], 0) + 1
    assert r["formas"] == contas
    assert r["fundos"] == {"foto": 1, "escuro": 2, "claro": 2}
    assert r["moldura"]["paginas"] == [i for i, c in enumerate(espec, 1) if c["moldura"]]
    assert perto(r["moldura"]["cor"], mentira.ACENTO) and abs(r["moldura"]["esp"] - mentira.MOLDURA) <= 3
    assert medida.resumir([medida.medir(cards(1)[0])])["moldura"] is None


def test_espec_bate_com_o_medido():
    todas = cards(1) + cards(2)
    medidas = [medida.medir(c) for c in todas]
    espec = mentira.ESPEC["carrosseis"][1] + mentira.ESPEC["carrosseis"][2]
    assert [m["forma"] for m in medidas] == [c["forma"] for c in espec]
    assert [m["fundo"] for m in medidas] == [c["fundo"] for c in espec]
    assert [m["moldura"] is not None for m in medidas] == [c["moldura"] for c in espec]
    paleta = [p["cor"] for p in medida.resumir(medidas)["paleta"]]
    for cor in mentira.ESPEC["paleta"].values():
        assert any(perto(p, cor) for p in paleta), "%s não saiu na paleta %s" % (cor, paleta)


def test_marca_de_mentira_grava_os_cards(tmp_path):
    mentira.main(str(tmp_path))
    assert sorted(os.listdir(tmp_path / "carrossel-2")) == ["01.png", "02.png", "03.png", "04.png", "05.png"]
    with Image.open(tmp_path / "carrossel-1" / "01.png") as im:
        assert im.size == (1080, 1350)
    with pytest.raises(ValueError):
        mentira.carrossel(3)
