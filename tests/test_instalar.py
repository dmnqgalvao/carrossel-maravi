"""O instalador (roda com o python3 do sistema; aqui os passos demorados viram dublês)."""

import importlib.util
import json
import os
import sys

import pytest

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
INSTALADOR = os.path.join(RAIZ, "plugins", "carrossel-maravi", "skills", "desenhar", "instalar.py")


@pytest.fixture
def instalar(dados, monkeypatch):
    spec = importlib.util.spec_from_file_location("instalar_teste", INSTALADOR)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    monkeypatch.delenv("CARROSSEL_MARAVI_CHROMIUM", raising=False)
    monkeypatch.setattr("sys.argv", ["instalar.py"])
    # venv e bibliotecas já prontos
    py = mod.python_do_venv(os.path.join(dados, "venv"))
    os.makedirs(os.path.dirname(py))
    open(py, "w").close()
    monkeypatch.setattr(mod, "criar_venv", lambda pasta: pytest.fail("o venv já existe"))
    monkeypatch.setattr(mod, "venv_inteiro", lambda py: True)
    monkeypatch.setattr(mod, "bibliotecas_ok", lambda py, dev: True)
    return mod


def _ultima_linha(capsys):
    return json.loads(capsys.readouterr().out.strip().splitlines()[-1])


def test_instalador_nao_importa_o_motor():
    with open(INSTALADOR, encoding="utf-8") as f:
        texto = f.read()
    assert "import motor" not in texto and "from motor" not in texto


def test_instalador_baixa_de_novo_se_o_navegador_sumiu(instalar, dados, monkeypatch, capsys):
    perguntas, baixou = [], []
    monkeypatch.setattr(instalar, "navegador_abre", lambda py: (perguntas.append(py) or bool(baixou), "sumiu"))
    monkeypatch.setattr(instalar, "baixar_navegador", lambda py: baixou.append(py) or True)
    instalar.main()
    assert len(baixou) == 1 and perguntas
    assert _ultima_linha(capsys)["ok"] is True
    # navegador no lugar: não baixa de novo
    instalar.main()
    assert len(baixou) == 1
    assert not os.path.exists(os.path.join(dados, "navegador-ok"))   # marcador que ninguém lia saiu


def test_instalador_navegador_que_nao_baixa_responde_json(instalar, monkeypatch, capsys):
    monkeypatch.setattr(instalar, "navegador_abre", lambda py: (False, "x"))
    monkeypatch.setattr(instalar, "baixar_navegador", lambda py: False)
    with pytest.raises(SystemExit) as e:
        instalar.main()
    assert e.value.code == 4
    r = _ultima_linha(capsys)
    assert r["ok"] is False and "navegador" in r["erro"]


def test_instalador_venv_falhando_responde_json(dados, monkeypatch, capsys):
    spec = importlib.util.spec_from_file_location("instalar_teste2", INSTALADOR)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    monkeypatch.setattr("sys.argv", ["instalar.py"])

    def quebra(*a, **k):
        raise OSError("sem espaço no disco")
    monkeypatch.setattr(mod.venv, "create", quebra)
    with pytest.raises(SystemExit) as e:
        mod.main()
    assert e.value.code != 0
    saida = capsys.readouterr()
    r = json.loads(saida.out.strip().splitlines()[-1])
    assert r["ok"] is False and "sem espaço no disco" in r["erro"]
    assert "Traceback" not in saida.out + saida.err


class _R:
    def __init__(self, code=0, out="", err=""):
        self.returncode, self.stdout, self.stderr = code, out, err


def test_navegador_bom_nao_e_declarado_quebrado_pelo_texto_do_playwright(instalar, monkeypatch, capsys):
    """A reprodução do revisor: se o texto do `playwright install --dry-run` muda, a conferência antiga caía
    no Chromium cheio (que o --only-shell nunca instala) e saía com 4 numa instalação boa."""
    def run(cmd, **k):
        codigo = cmd[-1] if cmd[1] == "-c" else ""
        if "--dry-run" in codigo:            # a consulta antiga: texto novo, sem a linha "headless"
            return _R(out="Install location: /lugar/novo/chromium-9999\n")
        if "executable_path" in codigo:
            return _R(out="/nao/existe/chromium\n")
        if "launch" in codigo:               # abrir de verdade: o navegador abre
            return _R()
        return _R()                          # playwright install
    monkeypatch.setattr(instalar.subprocess, "run", run)
    instalar.main()
    assert _ultima_linha(capsys)["ok"] is True


def test_navegador_abre_roda_o_chromium_de_verdade(instalar, monkeypatch):
    chamadas = []

    def run(cmd, **k):
        chamadas.append(cmd)
        return _R(1, err="Traceback ...\nplaywright._impl._errors.Error: Executable doesn't exist at /x\n")
    monkeypatch.setattr(instalar.subprocess, "run", run)
    ok, motivo = instalar.navegador_abre("py-do-venv")
    assert not ok and "Executable doesn't exist" in motivo
    assert chamadas[0][:2] == ["py-do-venv", "-c"] and "chromium.launch()" in chamadas[0][2]


def test_linux_sem_bibliotecas_do_sistema_diz_o_comando(instalar, monkeypatch, capsys):
    monkeypatch.setattr(instalar.platform, "system", lambda: "Linux")
    monkeypatch.setattr(instalar, "navegador_abre",
                        lambda py: (False, "Host system is missing dependencies to run browsers."))
    monkeypatch.setattr(instalar, "baixar_navegador", lambda py: True)
    with pytest.raises(SystemExit) as e:
        instalar.main()
    assert e.value.code == 4
    assert "playwright install-deps chromium" in _ultima_linha(capsys)["erro"]


def test_venv_pela_metade_e_refeito(dados, monkeypatch, capsys):
    spec = importlib.util.spec_from_file_location("instalar_teste3", INSTALADOR)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    monkeypatch.setattr("sys.argv", ["instalar.py"])
    monkeypatch.delenv("CARROSSEL_MARAVI_CHROMIUM", raising=False)
    pasta = os.path.join(dados, "venv")
    py = mod.python_do_venv(pasta)
    os.makedirs(os.path.dirname(py))
    open(py, "w").close()                    # o python existe, o pip não
    open(os.path.join(pasta, "lixo"), "w").close()
    criados = []

    def criar(p):
        criados.append(p)
        assert not os.path.exists(os.path.join(p, "lixo"))
    monkeypatch.setattr(mod, "criar_venv", criar)
    monkeypatch.setattr(mod, "venv_inteiro", lambda py_: bool(criados))
    monkeypatch.setattr(mod, "bibliotecas_ok", lambda py_, dev: True)
    monkeypatch.setattr(mod, "navegador_abre", lambda py_: (True, ""))
    mod.main()
    assert criados == [pasta]
    assert json.loads(capsys.readouterr().out.strip().splitlines()[-1])["ok"] is True


def test_pacotes_tem_teto_e_certifi(instalar):
    nomes = {}
    for p in instalar.PACOTES:
        nome = p.split(">")[0].split("<")[0]
        nomes[nome] = p
    assert {"playwright", "onnxruntime", "numpy", "pillow", "pymupdf", "fonttools", "gdown", "certifi",
            "imageio-ffmpeg"} == set(nomes)
    for nome, p in nomes.items():
        if nome != "certifi":                # a versão do certifi é a data dos certificados
            assert "<" in p, p
    assert "certifi" in instalar.IMPORTS


def test_pip_falhando_diz_a_versao_do_python(instalar, monkeypatch, capsys):
    monkeypatch.setattr(instalar, "bibliotecas_ok", lambda py, dev: False)
    monkeypatch.setattr(instalar, "instalar_bibliotecas", lambda py, dev: False)
    with pytest.raises(SystemExit) as e:
        instalar.main()
    assert e.value.code == 3
    erro = _ultima_linha(capsys)["erro"]
    assert "Python %d.%d" % sys.version_info[:2] in erro and "3.9" in erro


def test_instalador_nao_baixa_o_modelo():
    with open(INSTALADOR, encoding="utf-8") as f:
        texto = f.read()
    assert "huggingface" not in texto and "modnet" not in texto.lower()


def test_venv_usa_link_pro_python_fora_do_windows(dados, monkeypatch):
    """Python por atalho (uv, Homebrew): o venv copiado não achava a biblioteca padrão e o ensurepip caía."""
    spec = importlib.util.spec_from_file_location("instalar_teste4", INSTALADOR)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    pedidos = []
    monkeypatch.setattr(mod.venv, "create", lambda pasta, **k: pedidos.append(k))
    mod.criar_venv(os.path.join(dados, "venv"))
    assert pedidos == [{"with_pip": True, "symlinks": os.name != "nt"}]
