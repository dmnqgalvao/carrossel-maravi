"""O montador de colagem (`cm colagem`): as peças ficam dentro da área e da margem, a semente repete o arranjo, as
três variações são arranjos diferentes, nenhum rosto fica coberto e o texto do card fica livre."""

import json
import os

import pytest
from PIL import Image, ImageDraw

from motor import cli, colagem, geometria, projeto

MARGEM = 108


@pytest.fixture
def prj(tmp_path, dados):
    pasta = projeto.novo(str(tmp_path), "colagem")
    fotos = os.path.join(pasta, "fotos")
    for i, tam in enumerate([(1200, 900), (900, 1200), (1000, 1000), (1200, 800)], 1):
        Image.new("RGB", tam, (40 * i, 90, 160)).save(os.path.join(fotos, "f%d.jpg" % i))
    # a análise que o `cm fotos` guarda: só a f2 tem rosto
    os.makedirs(os.path.join(fotos, ".analise"), exist_ok=True)
    for i, tam in enumerate([(1200, 900), (900, 1200), (1000, 1000), (1200, 800)], 1):
        tem = i == 2
        with open(os.path.join(fotos, ".analise", "f%d.jpg.json" % i), "w", encoding="utf-8") as f:
            json.dump({"l": tam[0], "a": tam[1], "lum_media": 0.4, "calma": [],
                       "pessoa": {"x": 0.2, "y": 0.1, "l": 0.6, "a": 0.9} if tem else None,
                       "rosto": {"x": 0.35, "y": 0.12, "l": 0.3, "a": 0.22} if tem else None}, f)
    os.makedirs(os.path.join(pasta, "recortes"))
    obj = Image.new("RGBA", (300, 400), (0, 0, 0, 0))
    ImageDraw.Draw(obj).ellipse((20, 20, 280, 380), fill=(200, 40, 40, 255))
    obj.save(os.path.join(pasta, "recortes", "xicara-0123456789.png"))
    cards = [{"id": "c1", "papel": "capa", "fundo": {"tipo": "cor", "cor": "fundo_claro"}, "pecas": []},
             {"id": "c2", "papel": "meio", "fundo": {"tipo": "cor", "cor": "fundo_escuro"}, "pecas": [
                 {"tipo": "texto", "x": 108, "y": 140, "l": 864, "a": 180, "tam": 80, "papel": "titulo",
                  "trechos": [{"t": "o que tem\ndentro", "voz": "grita", "cor": "texto_claro"}]},
                 {"tipo": "texto", "x": 108, "y": 1245, "l": 400, "tam": 22, "papel": "assinatura",
                  "trechos": [{"t": "@suamarca", "voz": "conversa", "cor": "texto_claro"}]}]}]
    projeto.compor(pasta, cards)
    return pasta


FOTOS = ["f1.jpg", "f2.jpg", "f3.jpg", "recortes/xicara-0123456789.png", "f4.jpg"]


def _girada(p):
    return geometria.caixa_girada(p["x"], p["y"], p["l"], p["a"], p["x"] + p["l"] / 2.0, p["y"] + p["a"] / 2.0, p["rot"])


def _dentro(c, area, folga=1e-6):
    return (c[0] >= area[0] - folga and c[1] >= area[1] - folga and c[0] + c[2] <= area[0] + area[2] + folga
            and c[1] + c[3] <= area[1] + area[3] + folga)


def _inter(a, b):
    x0, y0 = max(a[0], b[0]), max(a[1], b[1])
    x1, y1 = min(a[0] + a[2], b[0] + b[2]), min(a[1] + a[3], b[1] + b[3])
    return max(0, x1 - x0) * max(0, y1 - y0)


@pytest.mark.parametrize("variacao", [1, 2, 3])
@pytest.mark.parametrize("semente", [0, 7, 1234])
def test_pecas_dentro_da_area_e_da_margem(prj, variacao, semente):
    area = (200, 400, 700, 760)
    r = colagem.montar(prj, "c1", FOTOS, area=area, variacao=variacao, semente=semente, gravar=False)
    assert len(r["pecas"]) == len(FOTOS) and r["arranjo"] == colagem.VARIACOES[variacao]
    segura = (MARGEM, MARGEM, 1080 - 2 * MARGEM, 1350 - 2 * MARGEM)
    for p in r["pecas"]:
        c = _girada(p)
        assert _dentro(c, area) and _dentro(c, segura), (variacao, semente, p)
        assert -8 <= p["rot"] <= 8 and abs(p["rot"]) >= 2 and p["colagem"] is True
    tipos = {p["arquivo"]: p["tipo"] for p in r["pecas"]}
    assert tipos["recortes/xicara-0123456789.png"] == "desenho" and tipos["fotos/f1.jpg"] == "foto"
    # a foto entra inteira: a caixa tem a proporção dela
    f1 = next(p for p in r["pecas"] if p["arquivo"] == "fotos/f1.jpg")
    assert abs(f1["l"] / f1["a"] - 1200 / 900.0) < 0.03


def test_a_semente_repete_e_outra_semente_muda(prj):
    a = colagem.montar(prj, "c1", FOTOS, variacao=1, semente=42, gravar=False)
    b = colagem.montar(prj, "c1", FOTOS, variacao=1, semente=42, gravar=False)
    c = colagem.montar(prj, "c1", FOTOS, variacao=1, semente=43, gravar=False)
    assert a["pecas"] == b["pecas"]
    assert a["pecas"] != c["pecas"]


def test_tres_variacoes_sao_arranjos_diferentes(prj):
    area = (108, 450, 864, 790)
    r = {v: colagem.montar(prj, "c1", FOTOS[:4], area=area, variacao=v, semente=3, gravar=False)["pecas"]
         for v in (1, 2, 3)}

    def espalhamento(pecas):
        cx = [p["x"] + p["l"] / 2 for p in pecas]
        cy = [p["y"] + p["a"] / 2 for p in pecas]
        mx, my = sum(cx) / len(cx), sum(cy) / len(cy)
        return sum(((x - mx) ** 2 + (y - my) ** 2) ** 0.5 for x, y in zip(cx, cy)) / len(cx)

    # a pilha junta tudo no meio; a espalhada e a diagonal abrem
    assert espalhamento(r[2]) < 0.6 * espalhamento(r[1]) and espalhamento(r[2]) < 0.6 * espalhamento(r[3])
    # a diagonal anda numa direção só: os centros sobem (ou descem) junto com o x
    d = sorted(r[3], key=lambda p: p["x"])
    ys = [p["y"] + p["a"] / 2 for p in d]
    assert ys == sorted(ys) or ys == sorted(ys, reverse=True)


def test_sobreposicao_de_verdade(prj):
    for v in (1, 2, 3):
        pecas = colagem.montar(prj, "c1", FOTOS, variacao=v, semente=5, gravar=False)["pecas"]
        for i, p in enumerate(pecas):
            outras = [q for j, q in enumerate(pecas) if j != i]
            assert any(_inter(_girada(p), _girada(q)) > 0 for q in outras), (v, p["arquivo"])


def test_rosto_nao_fica_coberto(prj):
    for v in (1, 2, 3):
        for s in range(6):
            r = colagem.montar(prj, "c1", FOTOS, variacao=v, semente=s, gravar=False)
            assert not r["avisos"], r["avisos"]
            pecas = r["pecas"]
            k = next(i for i, p in enumerate(pecas) if p["arquivo"] == "fotos/f2.jpg")
            p = dict(pecas[k])
            rosto = geometria.img_para_card({"x": 0.35, "y": 0.12, "l": 0.3, "a": 0.22}, 900, 1200, p)
            for q in pecas[k + 1:]:
                assert _inter(rosto, _girada(q)) <= 0.02 * rosto[2] * rosto[3], (v, s, q["arquivo"])


def test_sem_area_fica_fora_do_texto_e_sem_texto_deixa_a_faixa_do_titulo(prj):
    r = colagem.montar(prj, "c2", FOTOS[:3], variacao=1, gravar=False)
    titulo = (108, 140, 864, 180)
    for p in r["pecas"]:
        assert _inter(_girada(p), titulo) == 0
    assert r["area"]["y"] >= 140 + 180
    capa = colagem.montar(prj, "c1", FOTOS[:3], variacao=2, gravar=False)
    assert capa["area"]["y"] > MARGEM + 300 and "título" in capa["motivo"]


def test_grava_no_card_atras_do_texto_e_troca_a_colagem_anterior(prj):
    r = colagem.montar(prj, 2, FOTOS[:3], variacao=3, semente=1)
    assert r["gravado"]
    card = projeto.ler(prj)["cards"][1]
    tipos = [p["tipo"] for p in card["pecas"]]
    assert tipos == ["foto", "foto", "foto", "texto", "texto"]
    assert all(p["id"] for p in card["pecas"]) and len(set(p["id"] for p in card["pecas"])) == 5
    colagem.montar(prj, "c2", FOTOS[:2], variacao=1, semente=2)
    card = projeto.ler(prj)["cards"][1]
    assert sum(1 for p in card["pecas"] if p.get("colagem")) == 2 and len(card["pecas"]) == 4
    antes = projeto.ler(prj)
    colagem.montar(prj, "c2", FOTOS, variacao=2, gravar=False)
    assert projeto.ler(prj) == antes


def test_foto_sem_analise_avisa_e_nao_roda_o_modelo(prj, monkeypatch):
    from motor import foto
    os.remove(os.path.join(prj, "fotos", ".analise", "f3.jpg.json"))
    monkeypatch.setattr(foto, "analisar", lambda *a, **k: pytest.fail("a colagem não roda o modelo"))
    r = colagem.montar(prj, "c1", FOTOS, gravar=False)
    assert any("f3.jpg" in a and "cm fotos" in a for a in r["avisos"])


def test_erros_com_frase(prj):
    with pytest.raises(colagem.ErroColagem, match="não achei"):
        colagem.montar(prj, "c1", ["f1.jpg", "nao-existe.jpg"])
    with pytest.raises(colagem.ErroColagem, match="de 2 a 12"):
        colagem.montar(prj, "c1", ["f1.jpg"])
    with pytest.raises(colagem.ErroColagem, match="card 9"):
        colagem.montar(prj, "9", FOTOS)
    with pytest.raises(colagem.ErroColagem, match="--area"):
        colagem.ler_area("1,2,3")
    with pytest.raises(colagem.ErroColagem, match="fora da margem"):
        colagem.montar(prj, "c1", FOTOS, area=(0, 0, 60, 60))
    with pytest.raises(colagem.ErroColagem, match="não achei"):
        colagem.montar(prj, "c1", ["f1.jpg", "../fora.jpg"])


def test_cli(prj, capsys):
    assert cli.main(["colagem", prj, "1", "--fotos"] + FOTOS[:3] + ["--variacao", "2", "--semente", "9", "--so-mostrar"]) == 0
    saida = capsys.readouterr().out
    pecas = json.loads(saida[:saida.rindex("]") + 1])
    assert len(pecas) == 3 and "pilha" in saida and "não gravei" in saida
    assert not any(p.get("colagem") for p in projeto.ler(prj)["cards"][0]["pecas"])
    assert cli.main(["colagem", prj, "c1", "--fotos"] + FOTOS[:3] + ["--area", "108,500,864,700", "--json"]) == 0
    r = json.loads(capsys.readouterr().out)
    assert r["gravado"] and r["area"] == {"x": 108, "y": 500, "l": 864, "a": 700}
    assert cli.main(["colagem", prj, "c1", "--fotos", "f1.jpg"]) == 2


def test_foto_com_exif_de_lado_entra_em_pe(prj):
    im = Image.new("RGB", (1200, 800), (90, 120, 160))
    exif = Image.Exif()
    exif[274] = 6                       # girar 90°: aparece 800 × 1200
    im.save(os.path.join(prj, "fotos", "deitada.jpg"), exif=exif)
    r = colagem.montar(prj, "c1", ["deitada.jpg", "f1.jpg"], gravar=False)
    p = next(p for p in r["pecas"] if p["arquivo"] == "fotos/deitada.jpg")
    assert abs(p["l"] / p["a"] - 800 / 1200.0) < 0.03


def test_area_pequena_demais_e_recusada(prj):
    with pytest.raises(colagem.ErroColagem, match="pequena demais"):
        colagem.montar(prj, "c1", FOTOS, area=(200, 400, 120, 900))
