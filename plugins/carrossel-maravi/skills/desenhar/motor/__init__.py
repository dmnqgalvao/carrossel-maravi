"""Motor do carrossel maravi."""

import os


def dados_dir():
    """Pasta de dados do plugin (respeita CARROSSEL_MARAVI_DADOS); é criada se não existir."""
    d = os.environ.get("CARROSSEL_MARAVI_DADOS") or os.path.join(os.path.expanduser("~"), ".carrossel-maravi")
    os.makedirs(d, exist_ok=True)
    return d
