"""Ligar e fechar um `cm servir` de verdade noutro processo, do jeito de cada sistema.

No Unix fecha com SIGTERM (ou SIGINT, o Ctrl+C); no Windows o SIGTERM mata na hora, sem fechar a tela direito,
então lá o processo nasce num grupo próprio e recebe o Ctrl+Break (que a tela trata como o Ctrl+C)."""

import os
import signal
import subprocess

WINDOWS = os.name == "nt"


def grupo_novo():
    """Os argumentos do Popen pra poder mandar o Ctrl+Break depois (só no Windows; no Unix, nada)."""
    return {"creationflags": subprocess.CREATE_NEW_PROCESS_GROUP} if WINDOWS else {}


def pedir_pra_fechar(p, sinal=signal.SIGTERM):
    """Pede pro `servir` fechar como quem aperta Ctrl+C: o `sinal` no Unix, o Ctrl+Break no Windows."""
    if WINDOWS:
        os.kill(p.pid, signal.CTRL_BREAK_EVENT)
    else:
        p.send_signal(sinal)
