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


# ---------------------------------------------------------------- listar

def _tres_origens(tmp_path, monkeypatch):
    """Uma família em cada lugar: DM Sans vem com o plugin, Archivo Black foi adicionada, Montserrat é do sistema."""
    plugin, sistema = tmp_path / "plugin", tmp_path / "sistema"
    plugin.mkdir()
    sistema.mkdir()
    for nome in os.listdir(BUNDLE):
        if nome.startswith("DMSans"):
            shutil.copy(os.path.join(BUNDLE, nome), plugin / nome)
    shutil.copy(os.path.join(BUNDLE, "Montserrat[wght].ttf"), sistema / "Montserrat[wght].ttf")
    shutil.copy(os.path.join(BUNDLE, "ArchivoBlack-Regular.ttf"), sistema / "ArchivoBlack-Regular.ttf")
    real = BUNDLE
    monkeypatch.setattr(fontes, "BUNDLE", str(plugin))
    monkeypatch.setattr(fontes, "_pastas_sistema", lambda: [str(sistema)])
    fontes.adicionar(os.path.join(real, "ArchivoBlack-Regular.ttf"))


def test_listar_diz_de_onde_vem_cada_familia_e_os_pesos_que_ela_tem(dados, tmp_path, monkeypatch):
    _tres_origens(tmp_path, monkeypatch)
    lista = fontes.listar()
    assert [(f["familia"], f["origem"]) for f in lista] == [
        ("DM Sans", "plugin"),
        ("Archivo Black", "adicionada"),   # a cópia da pessoa responde, a do sistema não repete
        ("Montserrat", "sistema"),
    ]
    dm, archivo, montserrat = lista
    assert archivo == {"familia": "Archivo Black", "origem": "adicionada", "pesos": [400], "italico": False}
    assert dm["italico"] is True and montserrat["italico"] is False
    (faixa,) = montserrat["pesos"]                        # fonte variável: a faixa do eixo de peso
    assert faixa == [100, 900]
    assert fontes.descrever(lista).splitlines() == [
        "DM Sans · %s · itálico · vem com o plugin" % fontes._pesos_em_texto(dm["pesos"]),
        "Archivo Black · 400 · você adicionou",
        "Montserrat · 100 a 900 · instalada no computador",
    ]


def test_pesos_de_arquivos_soltos_saem_em_ordem_sem_repetir():
    faces = [{"peso_min": 700, "peso_max": 700}, {"peso_min": 400, "peso_max": 400},
             {"peso_min": 400, "peso_max": 400}, {"peso_min": 200, "peso_max": 800}]
    assert fontes._pesos(faces) == [[200, 800], 400, 700]
    assert fontes._pesos_em_texto([400, 700]) == "400, 700"
    assert fontes._pesos_em_texto([[200, 800], 400]) == "200 a 800, 400"


def test_resumir_mostra_as_do_plugin_e_as_da_pessoa_e_conta_as_do_sistema(dados, tmp_path, monkeypatch):
    _tres_origens(tmp_path, monkeypatch)
    linhas = fontes.resumir(fontes.listar()).splitlines()
    assert [l.split(" · ")[0] for l in linhas[:-1]] == ["DM Sans", "Archivo Black"]
    assert "Montserrat" not in "\n".join(linhas)
    assert "1 família" in linhas[-1] and "--todas" in linhas[-1] and "--busca" in linhas[-1]
    varias = fontes.listar() + [{"familia": "Outra", "origem": "sistema", "pesos": [400], "italico": False}]
    assert "2 famílias" in fontes.resumir(varias).splitlines()[-1]
    sem = [f for f in fontes.listar() if f["origem"] != "sistema"]
    assert "nenhuma" in fontes.resumir(sem).splitlines()[-1].lower()


def test_busca_filtra_pelo_nome_nas_tres_origens(dados, tmp_path, monkeypatch):
    _tres_origens(tmp_path, monkeypatch)
    assert [f["familia"] for f in fontes.listar("  SANS ")] == ["DM Sans"]
    assert [f["familia"] for f in fontes.listar("a")] == ["DM Sans", "Archivo Black", "Montserrat"]
    assert [(f["familia"], f["origem"]) for f in fontes.listar("montse")] == [("Montserrat", "sistema")]
    assert fontes.listar("nao tem essa") == []


def test_listar_tem_as_que_vem_junto_e_bate_com_achar(dados, tmp_path, monkeypatch):
    vazio = tmp_path / "sistema"
    vazio.mkdir()
    monkeypatch.setattr(fontes, "_pastas_sistema", lambda: [str(vazio)])
    lista = fontes.listar()
    familias = [f["familia"] for f in lista]
    assert {"Bricolage Grotesque", "DM Sans", "Montserrat", "Archivo Black"} <= set(familias)
    assert familias == sorted(familias, key=str.casefold) and len(set(familias)) == len(familias)
    assert all(f["origem"] == "plugin" and fontes.achar(f["familia"]) for f in lista)
    for f in lista:                                       # os pesos são os dos arquivos que o `achar` devolve
        faces = fontes.achar(f["familia"])
        assert f["pesos"] == fontes._pesos(faces) and f["italico"] == any(a["italico"] for a in faces)


def _cm(dados, *args):
    import subprocess
    import sys
    cli = os.path.join(os.path.dirname(BUNDLE), "motor", "cli.py")
    return subprocess.run([sys.executable, cli, "fonte", "listar"] + list(args), capture_output=True, encoding="utf-8",
                          env=dict(os.environ, CARROSSEL_MARAVI_DADOS=dados))


def test_cli_fonte_listar_curto(dados):
    """Sem opção: as do plugin e as da pessoa com os pesos, e uma linha contando as do computador."""
    import json
    r = _cm(dados)
    assert r.returncode == 0, r.stderr
    linhas = r.stdout.splitlines()
    do_plugin = [f for f in fontes.listar() if f["origem"] != "sistema"]
    assert len(linhas) == len(do_plugin) + 1
    assert "Archivo Black · 400 · vem com o plugin" in linhas
    assert any(l.startswith("DM Sans · ") and " · itálico · " in l for l in linhas)
    assert "--todas" in linhas[-1] and "--busca" in linhas[-1] and "instalada" not in "\n".join(linhas[:-1])
    completa = json.loads(_cm(dados, "--json").stdout)       # o --json continua trazendo tudo
    assert completa == fontes.listar()
    assert {"familia": "Archivo Black", "origem": "plugin", "pesos": [400], "italico": False} in completa


def test_cli_fonte_listar_todas_e_busca(dados):
    import json
    todas = _cm(dados, "--todas")
    assert todas.returncode == 0, todas.stderr
    assert len(todas.stdout.splitlines()) == len(fontes.listar()) and "--busca" not in todas.stdout
    r = _cm(dados, "--busca", "archivo bl")
    assert r.returncode == 0 and r.stdout.splitlines() == ["Archivo Black · 400 · vem com o plugin"]
    assert json.loads(_cm(dados, "--busca", "archivo bl", "--json").stdout) == \
        [{"familia": "Archivo Black", "origem": "plugin", "pesos": [400], "italico": False}]
    r = _cm(dados, "--busca", "fonte que nao existe")
    assert r.returncode == 0 and "fonte que nao existe" in r.stdout and len(r.stdout.splitlines()) == 1
    assert json.loads(_cm(dados, "--busca", "fonte que nao existe", "--json").stdout) == []


def test_css_com_url_de(dados):
    m = marca.completar({})
    vistos = []

    def url_de(caminho):
        vistos.append(caminho)
        return "/fontes/%d/x.ttf" % (len(vistos) - 1)

    css = fontes.css(m, url_de=url_de)
    assert vistos and all(os.path.isabs(c) and os.path.isfile(c) for c in vistos)
    assert set(vistos) == {os.path.realpath(a["arquivo"]) for f in fontes.familias(m) for a in fontes.achar(f)}
    urls = [l.split('url("')[1].split('")')[0] for l in css.splitlines() if "url(" in l]
    assert urls == ["/fontes/%d/x.ttf" % i for i in range(len(vistos))]
    assert "file:" not in css and fontes.css(m).count("file://") == len(vistos)
