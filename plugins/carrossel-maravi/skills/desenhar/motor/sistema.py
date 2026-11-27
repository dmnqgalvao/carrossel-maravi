"""O que muda de um sistema pro outro (Mac, Windows, Linux): abrir arquivo, matar processo, nomes proibidos.

Tudo que pergunta "que sistema é este?" passa por `windows()` e `mac()`, que os testes trocam por dublês."""

import os
import re
import subprocess
import sys


def windows():
    return os.name == "nt"


def mac():
    return sys.platform == "darwin"


# nomes que o Windows reserva pra aparelhos: não viram arquivo nem pasta, nem com extensão (`con.jpg`)
_RESERVADO = re.compile(r"\A(con|prn|aux|nul|com[0-9¹²³]|lpt[0-9¹²³])(\..*)?\Z", re.IGNORECASE)


def nome_reservado(nome):
    """`nome` (com ou sem extensão) é um dos que o Windows não deixa usar como arquivo?"""
    return bool(_RESERVADO.match(nome or ""))


def fora_do_reservado(nome):
    """O nome como veio, ou com um `-1` no fim se é reservado no Windows (vale em todo sistema: o projeto
    feito no Mac abre no Windows)."""
    return nome + "-1" if nome_reservado(nome) else nome


def comando_python():
    """Como se chama o Python do sistema numa linha de comando (pras frases que mandam rodar o instalador)."""
    return "py -3" if windows() else "python3"


def caminho_pra_comando(caminho):
    """O caminho como vai numa linha de comando: no Windows com barras normais, que o Git Bash, o PowerShell e
    o cmd entendem (a barra invertida some no Bash)."""
    return caminho.replace("\\", "/") if windows() else caminho


def grupo_proprio():
    """Os argumentos do Popen que põem o processo num grupo só dele, pra `matar_arvore` levar junto o que ele
    abrir (o Chromium do `cm conferir` e do `cm exportar`)."""
    if windows():
        return {"creationflags": getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0x200)}
    return {"start_new_session": True}


def sem_janela():
    """Os argumentos do Popen que não abrem janela de terminal no Windows (o ffmpeg, rodado de dentro do `cm`).
    O processo continua no grupo de quem o chamou: parar o `cm exportar` leva ele junto."""
    if windows():
        return {"creationflags": getattr(subprocess, "CREATE_NO_WINDOW", 0x08000000)}
    return {}


def matar_arvore(processo):
    """Mata o processo e tudo que ele abriu: no Unix o grupo inteiro; no Windows a árvore (`taskkill /T /F`)."""
    if processo.poll() is not None:
        return
    try:
        if windows():
            subprocess.run(["taskkill", "/T", "/F", "/PID", str(processo.pid)], stdin=subprocess.DEVNULL,
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=30)
        else:
            import signal
            os.killpg(processo.pid, signal.SIGKILL)
    except (OSError, subprocess.SubprocessError):
        pass
    if processo.poll() is None:
        try:
            processo.kill()
        except OSError:
            pass


def abrir_com_o_padrao(caminho):
    """Abre o arquivo ou a pasta com o programa padrão do sistema. False se não deu."""
    caminho = os.path.abspath(caminho)
    if windows():
        try:
            os.startfile(caminho)   # noqa: só existe no Windows
            return True
        except (OSError, AttributeError):
            return False
    cmd = ["open", caminho] if mac() else ["xdg-open", caminho]
    try:
        r = subprocess.run(cmd, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                           timeout=20)
    except (OSError, subprocess.SubprocessError):
        return False
    return r.returncode == 0


def saida_em_utf8():
    """A saída do `cm` sempre em UTF-8: no Windows ela sairia na página de código do sistema, e os acentos
    chegariam trocados no Claude e na tela (que lê a saída do `cm conferir` e do `cm exportar`)."""
    if not windows():
        return
    for fluxo in (sys.stdout, sys.stderr):
        reconfigurar = getattr(fluxo, "reconfigure", None)
        if reconfigurar is not None:
            try:
                reconfigurar(encoding="utf-8", errors="replace")
            except (ValueError, OSError):
                pass
