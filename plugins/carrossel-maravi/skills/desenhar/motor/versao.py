"""A versão do plugin: a instalada (do plugin.json do próprio plugin) e o aviso de versão nova.

A publicada vem do plugin.json da `main` no GitHub, por `rede.ler_json` (só https, pequeno, sem nada da
pessoa no pedido), no máximo uma vez a cada 24 horas: o resultado fica em `<dados>/versao.json`, e falha
também conta como consulta (sem internet, não tenta a cada carrossel). O aviso nunca atrapalha: `checar`
não levanta; qualquer problema vira "sem versão nova".
"""

import json
import os
import re
import time

from . import dados_dir, gravar_por_troca, rede

URL_PUBLICADA = ("https://raw.githubusercontent.com/dmnqgalvao/carrossel-maravi/main/"
                 "plugins/carrossel-maravi/.claude-plugin/plugin.json")
# o que a documentação do Claude Code manda rodar no terminal (marketplace de terceiro não se atualiza sozinho)
COMANDO = ("claude plugin marketplace update carrossel-maravi && "
           "claude plugin update carrossel-maravi@carrossel-maravi")
INTERVALO = 24 * 60 * 60
_PLUGIN_JSON = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(
    os.path.abspath(__file__))))), ".claude-plugin", "plugin.json")
_SEMVER = re.compile(r"(\d+)\.(\d+)\.(\d+)")


def instalada():
    """A versão do plugin.json deste plugin."""
    with open(_PLUGIN_JSON, encoding="utf-8") as f:
        return json.load(f)["version"]


def numeros(v):
    """(maior, menor, correção) de uma versão "X.Y.Z", ou None se não for uma."""
    m = _SEMVER.fullmatch(v) if isinstance(v, str) else None
    return tuple(int(n) for n in m.groups()) if m else None


def mais_nova(publicada, instalada):
    """A publicada é maior que a instalada? Versão que não é X.Y.Z nunca é."""
    p, i = numeros(publicada), numeros(instalada)
    return bool(p and i and p > i)


def _caminho():
    return os.path.join(dados_dir(), "versao.json")


def _guardado(agora):
    """O versao.json se é de menos de 24 horas atrás (e não do futuro), ou None."""
    try:
        with open(_caminho(), encoding="utf-8") as f:
            g = json.load(f)
        quando = g["consultado_em"]
        if isinstance(quando, (int, float)) and not isinstance(quando, bool) and 0 <= agora - quando < INTERVALO:
            return g
    except Exception:
        pass
    return None


def _consultar(agora):
    """Pede a publicada e guarda; na falha guarda a hora e mantém a publicada que já se sabia."""
    try:
        publicada = rede.ler_json(URL_PUBLICADA).get("version")
        publicada = publicada if numeros(publicada) else None
    except Exception:
        publicada = None
    if publicada is None:
        try:
            with open(_caminho(), encoding="utf-8") as f:
                publicada = json.load(f).get("publicada")
        except Exception:
            pass
        publicada = publicada if numeros(publicada) else None
    g = {"consultado_em": agora, "publicada": publicada}
    try:
        def gravar(tmp):
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump(g, f)
        gravar_por_troca(_caminho(), gravar)
    except Exception:
        pass
    return g


def aviso(publicada, tenho):
    return ("tem versão nova do carrossel maravi: %s (você tem %s). Pra atualizar: %s (no terminal), "
            "e depois abra uma sessão nova." % (publicada, tenho, COMANDO))


def checar():
    """{"instalada", "publicada", "nova", "aviso", "comando"}, consultando a publicada no máximo uma vez por
    dia. Levanta só se não der pra ler a instalada (quem chama decide calar)."""
    tenho = instalada()
    agora = time.time()
    g = _guardado(agora) or _consultar(agora)
    publicada = g.get("publicada") if numeros(g.get("publicada")) else None
    nova = mais_nova(publicada, tenho)
    return {"instalada": tenho, "publicada": publicada, "nova": nova,
            "aviso": aviso(publicada, tenho) if nova else None, "comando": COMANDO}
