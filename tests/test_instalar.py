"""O instalador (roda com o python3 do sistema; aqui os passos demorados viram dublês)."""

import importlib.util
import json
import os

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
    monkeypatch.setattr(mod, "bibliotecas_ok", lambda py, dev: True)
    return mod


def _ultima_linha(capsys):
    return json.loads(capsys.readouterr().out.strip().splitlines()[-1])


def test_instalador_nao_importa_o_motor():
    with open(INSTALADOR, encoding="utf-8") as f:
        texto = f.read()
    assert "import motor" not in texto and "from motor" not in texto


def test_instalador_baixa_de_novo_se_o_navegador_sumiu(instalar, dados, monkeypatch, capsys):
    open(os.path.join(dados, "navegador-ok"), "w").close()      # marcador de uma instalação antiga
    perguntas, baixou = [], []
    monkeypatch.setattr(instalar, "navegador_instalado", lambda py: perguntas.append(py) or bool(baixou))
    monkeypatch.setattr(instalar, "baixar_navegador", lambda py: baixou.append(py) or True)
    instalar.main()
    assert len(baixou) == 1 and perguntas
    assert _ultima_linha(capsys)["ok"] is True
    # navegador no lugar: não baixa de novo
    instalar.main()
    assert len(baixou) == 1


def test_instalador_navegador_que_nao_baixa_responde_json(instalar, monkeypatch, capsys):
    monkeypatch.setattr(instalar, "navegador_instalado", lambda py: False)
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


def test_navegador_instalado_pergunta_ao_playwright(instalar, tmp_path, monkeypatch):
    """A conta de verdade: o caminho vem do Playwright do venv (aqui, um Python dublê que responde)."""
    exe = tmp_path / "chrome"
    respostas = {"caminho": str(exe)}

    class R:
        def __init__(self, out, code=0):
            self.stdout, self.returncode = out, code

    def run(cmd, **k):
        assert cmd[0] == "py-do-venv"
        return R(respostas["caminho"] + "\n")
    monkeypatch.setattr(instalar.subprocess, "run", run)
    assert instalar.navegador_instalado("py-do-venv") is False
    exe.write_text("")
    assert instalar.navegador_instalado("py-do-venv") is True
    respostas["caminho"] = ""
    assert instalar.navegador_instalado("py-do-venv") is False
