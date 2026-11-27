"""A gaveta particular: catálogos de formas (.md) e elementos (imagens e SVG) que a pessoa guardou."""

import json
import os
import subprocess
import sys

import pytest
from PIL import Image

from motor import conferir, projeto, repertorio
from motor.repertorio import ErroRepertorio

CLI = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                   "plugins", "carrossel-maravi", "skills", "desenhar", "motor", "cli.py")
SVG = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 10 10"><rect width="10" height="10"/></svg>'


def rodar(dados, *args, **kw):
    env = dict(os.environ, CARROSSEL_MARAVI_DADOS=dados)
    return subprocess.run([sys.executable, CLI] + list(args), capture_output=True, encoding="utf-8", env=env, **kw)


def _png(caminho, cor=(200, 40, 40)):
    os.makedirs(os.path.dirname(str(caminho)), exist_ok=True)
    Image.new("RGB", (20, 20), cor).save(str(caminho))


def _material(tmp_path):
    """Uma pasta como a que vem de um pack: catálogos, imagens, SVG e o que não entra."""
    pasta = tmp_path / "material"
    pasta.mkdir()
    (pasta / "capas.md").write_text("# Capas que eu guardei\n\numa forma por linha\n", encoding="utf-8")
    (pasta / "listas.md").write_text("sem título no começo\n# depois\n", encoding="utf-8")
    _png(pasta / "fita.png")
    (pasta / "seta.svg").write_text(SVG, encoding="utf-8")
    (pasta / "notas.txt").write_text("não entra", encoding="utf-8")
    (pasta / "falsa.png").write_bytes(b"isto nao e png")
    (pasta / "quebrado.md").write_bytes(b"\xff\xfe\x00 nao e texto \xff")
    (pasta / ".DS_Store").write_bytes(b"x")
    os.symlink(str(pasta / "fita.png"), str(pasta / "atalho.png"))
    _png(pasta / "sub" / "dentro.png")
    return pasta


def _prj(tmp_path):
    return projeto.novo(str(tmp_path), "Gaveta")


# ---------------------------------------------------------------- listar

def test_sem_gaveta_lista_vazio_e_nao_cria_a_pasta(dados):
    assert repertorio.listar() is None
    assert not os.path.exists(os.path.join(dados, "repertorio"))
    r = rodar(dados, "repertorio")
    assert r.returncode == 0, r.stderr
    assert "você ainda não tem repertório particular" in r.stdout
    assert rodar(dados, "repertorio", "listar").stdout == r.stdout
    saida = json.loads(rodar(dados, "repertorio", "--json").stdout)
    assert saida["catalogos"] == [] and saida["elementos"] == [] and saida["existe"] is False
    assert json.loads(rodar(dados, "repertorio", "listar", "--json").stdout) == saida
    assert not os.path.exists(os.path.join(dados, "repertorio"))


def test_guardar_e_listar(dados, tmp_path):
    material = _material(tmp_path)
    r = repertorio.guardar([str(material)])
    assert r["guardados"] == ["capas.md", "listas.md", "elementos/fita.png", "elementos/seta.svg"]
    motivos = dict(r["recusados"])
    assert sorted(motivos) == ["atalho.png", "falsa.png", "notas.txt", "quebrado.md"]
    assert "atalho" in motivos["atalho.png"] and "abre" in motivos["falsa.png"] and "texto" in motivos["quebrado.md"]
    assert ".md" in motivos["notas.txt"]
    gaveta = os.path.join(dados, "repertorio")
    assert sorted(os.listdir(gaveta)) == ["capas.md", "elementos", "listas.md"]
    assert sorted(os.listdir(os.path.join(gaveta, "elementos"))) == ["fita.png", "seta.svg"]
    lista = repertorio.listar()
    assert [c["nome"] for c in lista["catalogos"]] == ["capas.md", "listas.md"]
    capas, listas = lista["catalogos"]
    assert capas["titulo"] == "Capas que eu guardei" and listas["titulo"] == "depois"
    assert capas["tamanho"] == os.path.getsize(os.path.join(gaveta, "capas.md"))
    assert lista["elementos"] == ["fita.png", "seta.svg"]
    texto = rodar(dados, "repertorio").stdout
    assert "capas.md" in texto and "Capas que eu guardei" in texto and "fita.png" in texto
    saida = json.loads(rodar(dados, "repertorio", "--json").stdout)
    assert saida["existe"] is True and saida["elementos"] == ["fita.png", "seta.svg"]


def test_guardar_troca_o_de_mesmo_nome(dados, tmp_path):
    material = _material(tmp_path)
    repertorio.guardar([str(material / "capas.md"), str(material / "fita.png")])
    (material / "capas.md").write_text("# Outra versão\n", encoding="utf-8")
    _png(material / "fita.png", (0, 255, 0))
    repertorio.guardar([str(material / "capas.md"), str(material / "fita.png")])
    assert repertorio.mostrar("capas") == "# Outra versão\n"
    with Image.open(os.path.join(dados, "repertorio", "elementos", "fita.png")) as im:
        assert im.convert("RGB").getpixel((5, 5)) == (0, 255, 0)
    assert sorted(os.listdir(os.path.join(dados, "repertorio"))) == ["capas.md", "elementos"]   # nada provisório


def test_guardar_recusa_o_arquivo_pedido_que_nao_serve(dados, tmp_path):
    material = _material(tmp_path)
    for ruim, trecho in (("notas.txt", ".md"), ("atalho.png", "atalho"), ("falsa.png", "abre"),
                         ("quebrado.md", "texto"), ("nao-existe.md", "achei")):
        with pytest.raises(ErroRepertorio) as e:
            repertorio.guardar([str(material / "capas.md"), str(material / ruim)])
        assert trecho in str(e.value) and ruim in str(e.value)
    assert repertorio.listar() is None                  # um pedido ruim no meio: nada entra
    vazia = tmp_path / "vazia"
    vazia.mkdir()
    (vazia / "notas.txt").write_text("x")
    with pytest.raises(ErroRepertorio):
        repertorio.guardar([str(vazia)])
    os.symlink(str(material), str(tmp_path / "atalho-de-pasta"))
    with pytest.raises(ErroRepertorio) as e:
        repertorio.guardar([str(tmp_path / "atalho-de-pasta") + "/"])
    assert "atalho" in str(e.value)


def test_guardar_nao_grava_fora_da_gaveta(dados, tmp_path):
    material = _material(tmp_path)
    fora = tmp_path / "fora"
    fora.mkdir()
    # a gaveta inteira é um atalho pra fora
    os.symlink(str(fora), os.path.join(dados, "repertorio"))
    with pytest.raises(ErroRepertorio) as e:
        repertorio.guardar([str(material / "capas.md")])
    assert "atalho" in str(e.value) and os.listdir(str(fora)) == []
    with pytest.raises(ErroRepertorio):
        repertorio.listar()
    os.remove(os.path.join(dados, "repertorio"))
    # a pasta de elementos é um atalho pra fora
    os.makedirs(os.path.join(dados, "repertorio"))
    os.symlink(str(fora), os.path.join(dados, "repertorio", "elementos"))
    with pytest.raises(ErroRepertorio) as e:
        repertorio.guardar([str(material / "fita.png")])
    assert "atalho" in str(e.value) and os.listdir(str(fora)) == []
    os.remove(os.path.join(dados, "repertorio", "elementos"))
    # um atalho no lugar do arquivo de destino é trocado, nunca seguido
    vitima = fora / "vitima.md"
    vitima.write_text("intacta", encoding="utf-8")
    os.symlink(str(vitima), os.path.join(dados, "repertorio", "capas.md"))
    repertorio.guardar([str(material / "capas.md")])
    assert vitima.read_text(encoding="utf-8") == "intacta"
    assert not os.path.islink(os.path.join(dados, "repertorio", "capas.md"))


# ---------------------------------------------------------------- mostrar

def test_mostrar_aceita_com_e_sem_md(dados, tmp_path):
    repertorio.guardar([str(_material(tmp_path) / "capas.md")])
    assert repertorio.mostrar("capas") == repertorio.mostrar("capas.md") == "# Capas que eu guardei\n\numa forma por linha\n"
    r = rodar(dados, "repertorio", "mostrar", "capas")
    assert r.returncode == 0 and r.stdout.startswith("# Capas que eu guardei")
    r = rodar(dados, "repertorio", "mostrar", "nao-tem")
    assert r.returncode == 2 and "capas.md" in r.stderr     # diz o que existe


@pytest.mark.parametrize("nome", ["../segredo", "../segredo.md", "sub/capas", "/etc/passwd", "..", ".", "", "a\\b"])
def test_mostrar_recusa_nome_que_sai_da_gaveta(dados, tmp_path, nome):
    repertorio.guardar([str(_material(tmp_path) / "capas.md")])
    (tmp_path / "segredo.md").write_text("não era pra ler", encoding="utf-8")
    with pytest.raises(ErroRepertorio):
        repertorio.mostrar(nome)


def test_mostrar_nao_segue_atalho_pra_fora(dados, tmp_path):
    repertorio.guardar([str(_material(tmp_path) / "capas.md")])
    segredo = tmp_path / "segredo.md"
    segredo.write_text("não era pra ler", encoding="utf-8")
    os.symlink(str(segredo), os.path.join(dados, "repertorio", "atalho.md"))
    with pytest.raises(ErroRepertorio) as e:
        repertorio.mostrar("atalho")
    assert "atalho" in str(e.value)
    assert [c["nome"] for c in repertorio.listar()["catalogos"]] == ["capas.md"]   # o atalho nem aparece


# ---------------------------------------------------------------- usar

def test_usar_copia_o_elemento_pro_projeto(dados, tmp_path):
    material = _material(tmp_path)
    repertorio.guardar([str(material)])
    prj = _prj(tmp_path)
    assert repertorio.usar(prj, "fita.png") == "repertorio/fita.png"
    assert repertorio.usar(prj, "elementos/seta.svg") == "repertorio/seta.svg"
    assert sorted(os.listdir(os.path.join(prj, "repertorio"))) == ["fita.png", "seta.svg"]
    r = rodar(dados, "repertorio", "usar", prj, "fita.png")
    assert r.returncode == 0 and r.stdout.strip() == "repertorio/fita.png"
    r = rodar(dados, "repertorio", "usar", prj, "nao-tem.png")
    assert r.returncode == 2 and "fita.png" in r.stderr
    r = rodar(dados, "repertorio", "usar", str(tmp_path / "nao-e-projeto"), "fita.png")
    assert r.returncode == 2 and "projeto" in r.stderr


@pytest.mark.parametrize("nome", ["../fora.png", "elementos/../../fora.png", "sub/fita.png", "/tmp/fita.png", "..", ""])
def test_usar_recusa_nome_que_sai_da_gaveta(dados, tmp_path, nome):
    repertorio.guardar([str(_material(tmp_path) / "fita.png")])
    _png(os.path.join(dados, "fora.png"))
    with pytest.raises(ErroRepertorio):
        repertorio.usar(_prj(tmp_path), nome)


def test_usar_nao_segue_atalho(dados, tmp_path):
    material = _material(tmp_path)
    repertorio.guardar([str(material / "fita.png")])
    prj = _prj(tmp_path)
    # um elemento da gaveta que é atalho pra fora não entra no projeto
    _png(tmp_path / "de-fora.png")
    os.symlink(str(tmp_path / "de-fora.png"), os.path.join(dados, "repertorio", "elementos", "atalho.png"))
    with pytest.raises(ErroRepertorio) as e:
        repertorio.usar(prj, "atalho.png")
    assert "atalho" in str(e.value) and not os.path.exists(os.path.join(prj, "repertorio", "atalho.png"))
    assert repertorio.listar()["elementos"] == ["fita.png"]
    # a pasta repertorio/ do projeto apontando pra fora: nada é gravado lá
    fora = tmp_path / "fora"
    fora.mkdir()
    os.symlink(str(fora), os.path.join(prj, "repertorio"))
    with pytest.raises(ErroRepertorio) as e:
        repertorio.usar(prj, "fita.png")
    assert "atalho" in str(e.value) and os.listdir(str(fora)) == []
    os.remove(os.path.join(prj, "repertorio"))
    # um atalho no lugar do arquivo de destino é trocado, nunca seguido
    os.makedirs(os.path.join(prj, "repertorio"))
    vitima = fora / "vitima.png"
    vitima.write_bytes(b"intacta")
    os.symlink(str(vitima), os.path.join(prj, "repertorio", "fita.png"))
    repertorio.usar(prj, "fita.png")
    assert vitima.read_bytes() == b"intacta" and not os.path.islink(os.path.join(prj, "repertorio", "fita.png"))


# ---------------------------------------------------------------- o conferir trata repertorio/ como marca/

@pytest.mark.parametrize("arquivo, isento", [
    ("repertorio/fita.png", True),
    ("./repertorio/fita.png", True),
    ("repertorio\\fita.png", True),
    ("repertorios/fita.png", False),
    ("fotos/repertorio/a.jpg", False),
])
def test_arquivo_do_repertorio_nao_vai_pra_analise(arquivo, isento):
    card = {"id": "c1", "papel": "meio", "tipo": "lista", "fundo": {"tipo": "foto", "arquivo": arquivo}, "pecas": []}
    assert conferir._fotos_usadas({"versao": 1, "nome": "t", "marca": {}, "cards": [card]}) == ([] if isento else [arquivo])


@pytest.mark.navegador
def test_elemento_do_repertorio_desenha_sem_aviso_de_analise(dados, tmp_path, monkeypatch):
    from motor import foto
    material = _material(tmp_path)
    repertorio.guardar([str(material / "fita.png")])
    prj = _prj(tmp_path)
    caminho = repertorio.usar(prj, "fita.png")
    textura = {"tipo": "foto", "arquivo": caminho}
    card = {"papel": "capa", "tipo": "capa", "fundo": textura, "pecas": [
        {"tipo": "desenho", "x": 108, "y": 700, "l": 400, "a": 400, "arquivo": caminho},
        {"tipo": "texto", "x": 108, "y": 300, "l": 700, "tam": 120, "papel": "titulo",
         "trechos": [{"t": "Oi", "voz": "grita", "cor": "texto_claro"}]}]}
    projeto.compor(prj, [card])

    def analisar(p, a):
        raise AssertionError("não era pra analisar %s" % a)
    monkeypatch.setattr(foto, "analisar", analisar)
    achados = conferir.rodar(prj)
    assert not {"A0", "A6", "E1"} & set(a["regra"] for a in achados), achados
