import os
import shutil
import urllib.request

import pytest

from motor import fontes, marca
from motor.fontes import ErroFonte

BUNDLE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                      "plugins", "carrossel-maravi", "skills", "desenhar", "fontes")


def test_achar_fonte_que_vem_junto(dados):
    achados = fontes.achar("Montserrat")
    assert achados
    assert all(os.path.isabs(a["arquivo"]) and os.path.exists(a["arquivo"]) for a in achados)


def test_achar_ignora_caixa_e_espacos(dados):
    assert fontes.achar("  montserrat ") == fontes.achar("Montserrat")


def test_achar_devolve_normal_e_italico(dados):
    achados = fontes.achar("DM Sans")
    assert sorted(a["italico"] for a in achados) == [False, True]


def test_fonte_estatica_tem_peso_unico(dados):
    (a,) = fontes.achar("Archivo Black")
    assert a["peso_min"] == a["peso_max"] == 400


def test_fonte_variavel_declara_faixa_de_pesos(dados):
    normal = [a for a in fontes.achar("Bricolage Grotesque") if not a["italico"]][0]
    assert normal["peso_min"] < normal["peso_max"]
    css = fontes.css(marca.completar({}))
    assert "font-weight: %d %d" % (normal["peso_min"], normal["peso_max"]) in css
    assert 'font-family: "Bricolage Grotesque"' in css and 'font-family: "DM Sans"' in css


def test_faltando(dados):
    m = marca.completar({})
    m["fontes"]["grita"]["familia"] = "Fonte Que Nao Existe"
    assert fontes.faltando(m) == ["Fonte Que Nao Existe"]
    assert fontes.faltando(marca.completar({})) == []


def test_adicionar_le_nome_interno(dados, tmp_path):
    origem = tmp_path / "qualquer.ttf"
    shutil.copy(os.path.join(BUNDLE, "ArchivoBlack-Regular.ttf"), origem)
    r = fontes.adicionar(str(origem))
    assert r["familia"] == "Archivo Black"
    assert r["pesos"] == [400]
    assert os.path.exists(os.path.join(dados, "fontes", "qualquer.ttf"))


def test_adicionar_variavel_informa_faixa(dados):
    r = fontes.adicionar(os.path.join(BUNDLE, "Montserrat[wght].ttf"))
    assert r["familia"] == "Montserrat"
    assert r["pesos"][0] < r["pesos"][-1]


def test_adicionar_rejeita_o_que_nao_e_fonte(dados, tmp_path):
    lixo = tmp_path / "x.ttf"
    lixo.write_bytes(b"nao sou fonte")
    with pytest.raises(ErroFonte):
        fontes.adicionar(str(lixo))
    with pytest.raises(ErroFonte):
        fontes.adicionar(str(tmp_path / "nao-existe.ttf"))


def test_fonte_da_pessoa_vem_antes_da_que_vem_junto(dados, tmp_path):
    origem = tmp_path / "meu.ttf"
    shutil.copy(os.path.join(BUNDLE, "ArchivoBlack-Regular.ttf"), origem)
    fontes.adicionar(str(origem))
    # a cópia da pessoa responde pelo nome da família
    assert [os.path.basename(a["arquivo"]) for a in fontes.achar("Archivo Black")] == ["meu.ttf"]


def test_indice_do_sistema_fica_em_cache(dados):
    fontes.achar("Fonte Que Nao Existe")
    indice = os.path.join(dados, "fontes", ".indice.json")
    assert os.path.exists(indice)
    antes = os.path.getmtime(indice)
    fontes.achar("Outra Que Nao Existe")
    assert os.path.getmtime(indice) == antes


def test_css_codifica_espaco_e_acento(tmp_path, monkeypatch):
    pasta = tmp_path / "ação fontes"
    monkeypatch.setenv("CARROSSEL_MARAVI_DADOS", str(pasta))
    (pasta / "fontes").mkdir(parents=True)
    shutil.copy(os.path.join(BUNDLE, "ArchivoBlack-Regular.ttf"), pasta / "fontes" / "Meu Arquivo.ttf")
    m = marca.completar({})
    m["fontes"]["grita"] = {"familia": "Archivo Black", "peso": 400}
    css = fontes.css(m)
    urls = [l.split('url("')[1].split('")')[0] for l in css.splitlines() if "url(" in l]
    gritadas = [u for u in urls if "Meu%20Arquivo" in u]
    assert gritadas and all(" " not in u and "ç" not in u and "ã" not in u for u in urls)
    with urllib.request.urlopen(gritadas[0]) as r:
        assert len(r.read()) > 1000


def _colecao(destino, faces):
    """Monta um .ttc mínimo com as fontes dadas (bytes), acertando os offsets das tabelas."""
    import struct
    n = len(faces)
    inicio = 12 + 4 * n
    offs, corpo = [], b""
    for dados in faces:
        offs.append(inicio + len(corpo))
        nt = struct.unpack(">H", dados[4:6])[0]
        novo = bytearray(dados)
        for i in range(nt):
            p = 12 + 16 * i + 8
            novo[p:p + 4] = struct.pack(">I", struct.unpack(">I", dados[p:p + 4])[0] + offs[-1])
        corpo += bytes(novo)
    with open(destino, "wb") as f:
        f.write(b"ttcf" + struct.pack(">II", 0x00010000, n) + struct.pack(">%dI" % n, *offs) + corpo)


def test_colecao_ttc_do_sistema_e_achada_sem_font_face(dados, tmp_path, monkeypatch):
    sistema = tmp_path / "sistema"
    sistema.mkdir()
    bruto = open(os.path.join(BUNDLE, "ArchivoBlack-Regular.ttf"), "rb").read()
    _colecao(str(sistema / "Colecao.ttc"), [bruto, bruto])
    monkeypatch.setattr(fontes, "_pastas_sistema", lambda: [str(sistema)])
    vazia = tmp_path / "vazia"
    vazia.mkdir()
    monkeypatch.setattr(fontes, "BUNDLE", str(vazia))  # a família só existe na coleção
    achados = fontes.achar("Archivo Black")
    assert len(achados) == 2 and all(a["sistema"] is True for a in achados)
    assert all(a["arquivo"].endswith("Colecao.ttc") for a in achados)
    m = marca.completar({"fontes": {"grita": {"familia": "Archivo Black", "peso": 400}}})
    assert "Archivo Black" not in fontes.css(m)
    assert fontes.achar("Archivo Black") == achados  # segunda vez vem do cache


def test_familia_do_sistema_nao_falta_nem_gera_font_face(dados, tmp_path, monkeypatch):
    sistema = tmp_path / "sistema"
    sistema.mkdir()
    bruto = open(os.path.join(BUNDLE, "ArchivoBlack-Regular.ttf"), "rb").read()
    _colecao(str(sistema / "Colecao.ttc"), [bruto, bruto])
    monkeypatch.setattr(fontes, "_pastas_sistema", lambda: [str(sistema)])
    vazia = tmp_path / "vazia"
    vazia.mkdir()
    monkeypatch.setattr(fontes, "BUNDLE", str(vazia))
    m = marca.completar({"fontes": {"grita": {"familia": "Archivo Black", "peso": 400},
                                    "conversa": {"familia": "Archivo Black", "peso": 400}}})
    assert fontes.faltando(m) == []
    assert fontes.css(m) == ""


def test_familia_que_vem_junto_continua_com_font_face(dados, tmp_path, monkeypatch):
    sistema = tmp_path / "sistema"
    sistema.mkdir()
    monkeypatch.setattr(fontes, "_pastas_sistema", lambda: [str(sistema)])
    a = fontes.achar("DM Sans")
    assert a and all(x["sistema"] is False for x in a)
    css = fontes.css(marca.completar({}))
    assert css.count("@font-face") == len(fontes.achar("Bricolage Grotesque")) + len(a)
