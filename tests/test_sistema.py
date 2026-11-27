"""O que muda de sistema pra sistema. Os caminhos do Windows rodam aqui com dublês (`sistema.windows`
trocado, `os.startfile` de mentira); os testes marcados `skipif(not WINDOWS)` rodam de verdade no CI do Windows."""

import importlib.util
import io
import os
import subprocess
import sys

import pytest

from ajuda_sistema import WINDOWS
from motor import fontes, foto, projeto, render, servidor, sistema, trocar
from motor.foto import ErroFoto

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
INSTALADOR = os.path.join(RAIZ, "plugins", "carrossel-maravi", "skills", "desenhar", "instalar.py")


@pytest.fixture
def prj(tmp_path, dados):
    from ajuda_tela import cards_de_exemplo, criar_fotos
    pasta = os.path.join(str(tmp_path), "prj")
    os.makedirs(os.path.join(pasta, "fotos"))
    cards = cards_de_exemplo()
    criar_fotos(pasta, cards)
    projeto.gravar(pasta, {"versao": 1, "nome": "teste", "marca": {}, "cards": cards})
    return pasta


@pytest.fixture
def no_windows(monkeypatch):
    monkeypatch.setattr(sistema, "windows", lambda: True)
    monkeypatch.setattr(sistema, "mac", lambda: False)


# ---------------------------------------------------------------- nomes que o Windows reserva

@pytest.mark.parametrize("nome", ["con", "CON", "nul", "Aux", "prn", "com1", "LPT9", "con.jpg", "nul.tar.gz"])
def test_nome_reservado(nome):
    assert sistema.nome_reservado(nome) and sistema.fora_do_reservado(nome) == nome + "-1"


@pytest.mark.parametrize("nome", ["console", "conta", "nulo", "auxilio", "com", "com10", "c1", "", "a-con"])
def test_nome_comum_nao_e_reservado(nome):
    assert not sistema.nome_reservado(nome) and sistema.fora_do_reservado(nome) == nome


def test_slug_foge_do_nome_reservado():
    assert projeto.slug("Con") == "con-1" and projeto.slug("Nul!") == "nul-1" and projeto.slug("Consultório") == "consultorio"


def test_id_reservado_e_recusado():
    erros = projeto.validar({"versao": 1, "nome": "x", "cards": [{"id": "nul", "papel": "capa", "pecas": []}]})
    assert any("cards[0].id" in e or ".id:" in e for e in erros), erros


def test_nome_da_foto_que_chega_foge_do_reservado():
    assert servidor.nome_limpo("aux.jpg") == "aux-1" and servidor.nome_limpo("praia.jpg") == "praia"


@pytest.mark.skipif(WINDOWS, reason="no Windows nem dá pra ter um CON.jpg pra trazer (vem de link ou de outro sistema)")
def test_foto_importada_foge_do_reservado(tmp_path, prj):
    from PIL import Image
    origem = str(tmp_path / "CON.jpg")
    Image.new("RGB", (40, 50), (200, 10, 10)).save(origem)
    assert foto.importar(origem, prj) == "fotos/con-1.jpg"


# ---------------------------------------------------------------- processos

def test_grupo_proprio_no_unix(monkeypatch):
    monkeypatch.setattr(sistema, "windows", lambda: False)
    assert sistema.grupo_proprio() == {"start_new_session": True}


def test_grupo_proprio_no_windows(no_windows):
    assert sistema.grupo_proprio() == {"creationflags": getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0x200)}


class _Processo:
    pid = 4321

    def __init__(self):
        self.vivo, self.mortes = True, 0

    def poll(self):
        return None if self.vivo else 1

    def kill(self):
        self.mortes += 1
        self.vivo = False


def test_matar_arvore_no_windows_usa_o_taskkill(no_windows, monkeypatch):
    p, chamadas = _Processo(), []

    def run(argv, **kw):
        chamadas.append(argv)
        p.vivo = False
    monkeypatch.setattr(sistema.subprocess, "run", run)
    sistema.matar_arvore(p)
    assert chamadas == [["taskkill", "/T", "/F", "/PID", "4321"]] and p.mortes == 0


def test_matar_arvore_sem_taskkill_ainda_mata_o_processo(no_windows, monkeypatch):
    p = _Processo()
    monkeypatch.setattr(sistema.subprocess, "run", lambda *a, **k: (_ for _ in ()).throw(FileNotFoundError()))
    sistema.matar_arvore(p)
    assert p.mortes == 1


def test_matar_arvore_de_processo_que_ja_acabou_nao_faz_nada(no_windows, monkeypatch):
    p = _Processo()
    p.vivo = False
    monkeypatch.setattr(sistema.subprocess, "run", lambda *a, **k: pytest.fail("não era pra rodar nada"))
    sistema.matar_arvore(p)


_PAI = r"""
import subprocess, sys
neto = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(120)"])
print(neto.pid, flush=True)
neto.wait()
"""


def _vivo(pid):
    if WINDOWS:
        import ctypes
        h = ctypes.windll.kernel32.OpenProcess(0x100000, False, pid)   # SYNCHRONIZE
        if not h:
            return False
        try:
            return ctypes.windll.kernel32.WaitForSingleObject(h, 0) == 0x102   # WAIT_TIMEOUT: ainda rodando
        finally:
            ctypes.windll.kernel32.CloseHandle(h)
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    try:   # um zumbi (filho do processo que já morreu) conta como morto
        estado = subprocess.run(["ps", "-o", "stat=", "-p", str(pid)], capture_output=True, encoding="utf-8").stdout
        return bool(estado.strip()) and not estado.strip().startswith("Z")
    except OSError:
        return True


def test_matar_arvore_leva_o_neto_junto():
    """De verdade: o processo do `cm` abriu outro (como o Chromium); os dois morrem."""
    import time
    pai = subprocess.Popen([sys.executable, "-c", _PAI], stdout=subprocess.PIPE, encoding="utf-8",
                           **sistema.grupo_proprio())
    try:
        neto = int(pai.stdout.readline())
        assert _vivo(neto)
        sistema.matar_arvore(pai)
        pai.wait(timeout=20)
        fim = time.time() + 20
        while _vivo(neto) and time.time() < fim:
            time.sleep(0.1)
        assert not _vivo(neto)
    finally:
        if pai.poll() is None:
            pai.kill()


# ---------------------------------------------------------------- abrir arquivo e navegador

def test_abrir_com_o_padrao_no_windows_usa_o_startfile(no_windows, monkeypatch, tmp_path):
    abertos = []
    monkeypatch.setattr(sistema.os, "startfile", abertos.append, raising=False)
    monkeypatch.setattr(sistema.subprocess, "run", lambda *a, **k: pytest.fail("no Windows não roda comando"))
    assert sistema.abrir_com_o_padrao(str(tmp_path)) is True
    assert abertos == [os.path.abspath(str(tmp_path))]


def test_abrir_com_o_padrao_que_falha_responde_false(no_windows, monkeypatch, tmp_path):
    def falha(caminho):
        raise OSError("sem programa pra isso")
    monkeypatch.setattr(sistema.os, "startfile", falha, raising=False)
    assert sistema.abrir_com_o_padrao(str(tmp_path)) is False


def test_tela_no_windows_abre_a_entrada_com_o_navegador_padrao(prj, no_windows, monkeypatch, capsys):
    """No Windows a página de entrada (com o segredo) abre pelo programa padrão do .html; nada vai em linha
    de comando."""
    vistos = {}

    def startfile(caminho):
        with open(caminho, encoding="utf-8") as f:
            vistos.update(caminho=caminho, conteudo=f.read())
    monkeypatch.setattr(sistema.os, "startfile", startfile, raising=False)
    monkeypatch.setattr(servidor.subprocess, "run", lambda *a, **k: pytest.fail("no Windows não roda comando"))
    monkeypatch.setattr(servidor.webbrowser, "open", lambda *a, **k: pytest.fail("abriu pelo webbrowser"))
    monkeypatch.setattr(servidor, "_esperar", lambda: (_ for _ in ()).throw(KeyboardInterrupt()))
    original = servidor.Servidor
    monkeypatch.setattr(servidor, "Servidor", lambda pasta, porta=0: original(pasta, porta=porta, conferir=False))
    servidor.servir(prj)
    saida = capsys.readouterr().out
    segredo = saida.split("#s=", 1)[1].split()[0]
    assert vistos["caminho"].endswith(".html") and segredo in vistos["conteudo"]
    assert not os.path.exists(vistos["caminho"])            # apagado quando a tela fecha


def test_navegador_sem_startfile_usa_a_url_do_arquivo(monkeypatch, tmp_path):
    monkeypatch.setattr(sistema, "mac", lambda: False)
    monkeypatch.setattr(sistema, "windows", lambda: False)
    abertos = []
    monkeypatch.setattr(servidor.webbrowser, "open", lambda url: abertos.append(url) or True)
    pagina = tmp_path / "com espaço.html"
    pagina.write_text("<p>oi</p>", encoding="utf-8")
    assert servidor.abrir_no_navegador(str(pagina)) is True
    assert abertos == [pagina.resolve().as_uri()] or abertos == [pagina.absolute().as_uri()]
    assert "%20" in abertos[0]


@pytest.mark.parametrize("url", ["C:/x.jpg", "fotos/C:x.jpg", "fotos/a.jpg:escondido.jpg", "fotos/a%3A.jpg"])
def test_endereco_com_letra_de_disco_ou_fluxo_escondido_e_recusado(url):
    assert servidor._segmentos(url) is None


@pytest.mark.parametrize("origem", ["C:\\Users\\ana\\prints do feed", "D:/fotos/capa.jpg", "c:\\x.pdf"])
def test_caminho_do_windows_e_arquivo_local_e_nao_link(origem):
    from motor import origens
    assert origens.classificar(origem) == "local"


def test_fontes_do_windows(monkeypatch):
    monkeypatch.setattr(fontes.sys, "platform", "win32")
    monkeypatch.setenv("WINDIR", "D:\\Win")
    monkeypatch.setenv("LOCALAPPDATA", "D:\\Users\\ana\\AppData\\Local")
    pastas = fontes._pastas_sistema()
    assert pastas[0].replace("\\", "/") == "D:/Win/Fonts"
    assert pastas[1].replace("\\", "/").endswith("AppData/Local/Microsoft/Windows/Fonts")


# ---------------------------------------------------------------- textos, saída e gravação

def test_saida_em_utf8_no_windows(no_windows, monkeypatch):
    bruto = io.BytesIO()
    fluxo = io.TextIOWrapper(bruto, encoding="cp1252")
    monkeypatch.setattr(sistema.sys, "stdout", fluxo)
    monkeypatch.setattr(sistema.sys, "stderr", io.TextIOWrapper(io.BytesIO(), encoding="cp1252"))
    sistema.saida_em_utf8()
    fluxo.write("ção → ok")
    fluxo.flush()
    assert bruto.getvalue().decode("utf-8") == "ção → ok"


def test_instalador_no_windows_manda_rodar_com_py(no_windows):
    frase = render.rodar_instalador()
    assert frase.startswith('py -3 "') and "\\" not in frase and frase.endswith('instalar.py"')


def test_instalador_fora_do_windows_manda_rodar_com_python3(monkeypatch):
    monkeypatch.setattr(sistema, "windows", lambda: False)
    assert render.rodar_instalador() == 'python3 "%s"' % render.INSTALADOR


def test_instalar_entrega_o_python_com_barras_normais_no_windows(monkeypatch):
    spec = importlib.util.spec_from_file_location("instalar_sistema", INSTALADOR)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    monkeypatch.setattr(mod.platform, "system", lambda: "Windows")
    py = mod.python_do_venv("C:\\Users\\ana\\.carrossel-maravi\\venv")
    assert py.endswith("python.exe") and "Scripts" in py
    assert mod.caminho_pra_comando("C:\\Users\\ana\\venv\\Scripts\\python.exe") == "C:/Users/ana/venv/Scripts/python.exe"


def test_trocar_espera_quem_le_largar_no_windows(no_windows, monkeypatch, tmp_path):
    origem, destino = tmp_path / "a.tmp", tmp_path / "a.json"
    origem.write_text("novo", encoding="utf-8")
    destino.write_text("velho", encoding="utf-8")
    replace, tentativas = os.replace, []

    def replace_ocupado(a, b):
        tentativas.append(1)
        if len(tentativas) < 3:
            raise PermissionError(13, "o arquivo está aberto em outro processo")
        replace(a, b)
    monkeypatch.setattr(os, "replace", replace_ocupado)
    trocar(str(origem), str(destino))
    assert len(tentativas) == 3 and destino.read_text(encoding="utf-8") == "novo"


def test_trocar_fora_do_windows_nao_insiste(monkeypatch, tmp_path):
    monkeypatch.setattr(sistema, "windows", lambda: False)
    monkeypatch.setattr(os, "replace", lambda a, b: (_ for _ in ()).throw(PermissionError(13, "não")))
    with pytest.raises(PermissionError):
        trocar(str(tmp_path / "a"), str(tmp_path / "b"))


def test_heic_fora_do_mac_diz_que_so_converte_no_mac(tmp_path, prj, monkeypatch):
    monkeypatch.setattr(sistema, "mac", lambda: False)
    origem = tmp_path / "IMG_0001.heic"
    origem.write_bytes(b"\0\0\0\x18ftypheic" + b"\0" * 64)
    with pytest.raises(ErroFoto) as e:
        foto.importar(str(origem), prj)
    assert "IMG_0001.heic" in str(e.value) and "JPG" in str(e.value) and "Mac" in str(e.value)


@pytest.mark.skipif(not WINDOWS, reason="a trava por arquivo é a do Windows")
def test_trava_do_windows_fica_escondida(prj):
    import ctypes
    with projeto.trava(prj):
        pass
    caminho = os.path.join(os.path.realpath(prj), projeto.ARQUIVO_TRAVA)
    atributos = ctypes.windll.kernel32.GetFileAttributesW(caminho)
    assert atributos != -1 and atributos & 0x2


def test_ler_o_projeto_espera_quem_troca_no_windows(no_windows, monkeypatch, tmp_path):
    """No Windows, abrir o projeto.json no instante em que outro processo o troca dá PermissionError: a leitura
    (do projeto e da versão) tenta de novo em vez de quebrar."""
    import builtins
    from motor import projeto
    pasta = str(tmp_path / "prj")
    projeto.gravar(pasta, {"versao": 1, "nome": "teste", "cards": []})
    abrir, falhas = builtins.open, []

    def abrir_ocupado(caminho, *a, **k):
        if str(caminho).endswith(projeto.ARQUIVO) and len(falhas) < 2:
            falhas.append(1)
            raise PermissionError(13, "o arquivo está sendo trocado por outro processo")
        return abrir(caminho, *a, **k)
    monkeypatch.setattr(builtins, "open", abrir_ocupado)
    assert projeto.ler(pasta)["nome"] == "teste" and len(falhas) == 2
    falhas.clear()
    projeto._versoes.clear()
    assert len(projeto.versao(pasta)) == 16 and len(falhas) == 2


def test_ler_fora_do_windows_nao_insiste(monkeypatch, tmp_path):
    import builtins
    from motor import ler_bytes
    monkeypatch.setattr(sistema, "windows", lambda: False)
    monkeypatch.setattr(builtins, "open", lambda *a, **k: (_ for _ in ()).throw(PermissionError(13, "não")))
    with pytest.raises(PermissionError):
        ler_bytes(str(tmp_path / "a"))
