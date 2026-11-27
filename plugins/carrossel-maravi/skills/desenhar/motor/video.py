"""Vídeo dentro do card: trazer pro projeto, conferir, tirar o quadro parado e achar o ffmpeg.

O vídeo mora em `fotos/` junto das fotos (as mesmas regras de contenção). O quadro parado de um segundo `s`
fica em `fotos/.analise/<arquivo>.quadro-<ms>.jpg` (ms = s · 1000 arredondado; a mesma conta do card.js) e é o
que a prévia, o PNG e o Canva mostram; a análise de pessoa, rosto e área calma roda no quadro do meio.

O ffmpeg vem do pacote `imageio-ffmpeg` (o instalador põe) ou do sistema. Sem ele o vídeo entra no projeto, mas
não dá pra tirar o quadro nem exportar o MP4: a mensagem pede pra rodar o instalador.

Todo subprocesso do ffmpeg passa por `rodar` (um lugar só, pra juntar com o que o Windows precisar).
"""

import math
import os
import re
import shutil
import subprocess
import tempfile

from motor import sistema
from motor.foto import ErroFoto
from motor.projeto import EXTENSOES_VIDEO as EXTENSOES
LIMITE_BYTES = 500 * 1024 * 1024
LIMITE_SEGUNDOS = 90
LADO_MAXIMO = 8192            # px: vídeo maior que isto de lado não entra (a análise não abriria o quadro)
QUADROS_GUARDADOS = 6         # quadros parados tirados na hora (tela) guardados por vídeo
LIMITE_INSTAGRAM = 60           # o Instagram corta o vídeo de um card de carrossel acima disto
QUADROS_POR_SEGUNDO = 30
TEMPO_INFO = 60                 # s pra ler o cabeçalho de um vídeo
TEMPO_QUADRO = 120              # s pra tirar um quadro
_INSTALADOR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "instalar.py")
SEM_FFMPEG = ("falta o ffmpeg, a peça do plugin que lê e monta vídeo. Rode o instalador de novo: %s \"%s\""
              % (sistema.comando_python(), sistema.caminho_pra_comando(_INSTALADOR)))
# marcas de arquivo (ftyp) que são foto, não vídeo
_MARCAS_DE_FOTO = (b"heic", b"heix", b"mif1", b"msf1", b"avif", b"avis")


class ErroVideo(ErroFoto):
    """Erro de vídeo, com a frase pronta pra pessoa (é um ErroFoto: quem trata foto trata vídeo)."""


# ---------------------------------------------------------------- ffmpeg

def ffmpeg():
    """O caminho do ffmpeg (o do imageio-ffmpeg, senão o do sistema), ou None."""
    try:
        import imageio_ffmpeg
        caminho = imageio_ffmpeg.get_ffmpeg_exe()
        if caminho and os.path.isfile(caminho):
            return caminho
    except Exception:   # pacote ausente, ou sem binário pra este sistema
        pass
    return shutil.which("ffmpeg")


def precisa_do_ffmpeg():
    caminho = ffmpeg()
    if not caminho:
        raise ErroVideo(SEM_FFMPEG)
    return caminho


def rodar(argumentos, tempo=None):
    """Roda o ffmpeg com `argumentos` e devolve (código, saída de erro em texto). Sem janela no Windows, sem
    entrada, e com tempo-limite (estourou: ErroVideo)."""
    exe = precisa_do_ffmpeg()
    try:
        processo = subprocess.Popen([exe, "-hide_banner", "-nostdin"] + list(argumentos), stdin=subprocess.DEVNULL,
                                    stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, **sistema.sem_janela())
    except OSError as e:
        raise ErroVideo("não consegui rodar o ffmpeg (%s). %s" % (e.strerror or e, SEM_FFMPEG))
    try:
        _, erro = processo.communicate(timeout=tempo)
    except subprocess.TimeoutExpired:
        sistema.matar_arvore(processo)
        processo.communicate()
        raise ErroVideo("o ffmpeg demorou demais e foi interrompido (o computador está lento?): tente de novo")
    except BaseException:
        sistema.matar_arvore(processo)   # interrompido no meio (Ctrl+C, a tela fechando): o ffmpeg não fica solto
        processo.communicate()
        raise
    return processo.returncode, erro.decode("utf-8", "replace")


# ---------------------------------------------------------------- o que é vídeo

def eh_video(nome):
    return not nome.startswith(".") and nome.lower().endswith(EXTENSOES)


def tipo_do_video(primeiros):
    """A extensão (".mp4", ".mov", ".webm") pelos primeiros bytes, ou None se não é vídeo."""
    if primeiros[:4] == b"\x1a\x45\xdf\xa3":
        return ".webm"
    if primeiros[4:8] == b"ftyp" and len(primeiros) >= 12:
        marca = primeiros[8:12]
        if marca in _MARCAS_DE_FOTO:
            return None
        return ".mov" if marca == b"qt  " else ".mp4"
    return None


# Só as linhas da estrutura que o ffmpeg escreve contam, ancoradas no começo da linha com a indentação exata: o
# texto livre (metadados como o título, que o ffmpeg escreve como "    title           : …", e as continuações
# deles, que começam com espaços e ": ") nunca vira duração, tamanho ou giro.
_DURACAO = re.compile(r"^  Duration: (\d+):(\d{2}):(\d{2}(?:\.\d+)?),", re.M)
# (os metadados do arquivo vêm com 4 espaços, os de cada fluxo com 8: só a linha do fluxo tem 2)
_FLUXO = re.compile(r"^  Stream #0:\d+[^:\n]*: (Video|Audio): ([^\n]*)$", re.M)
_TAMANHO = re.compile(r"(?:^|, )(\d{1,6})x(\d{1,6})(?= |,|$)")
_GIRO = re.compile(r"^ +displaymatrix: rotation of (-?\d+(?:\.\d+)?) degrees\s*$|^ +rotate +: (-?\d+)\s*$", re.M)


def ler_info(texto):
    """{l, a, duracao, som} do que o `ffmpeg -i` escreve; None se não tem vídeo. l e a já com o giro do celular."""
    fluxos = _FLUXO.findall(texto)
    imagens = [d for tipo, d in fluxos if tipo == "Video" and _TAMANHO.search(d)]
    if not imagens:
        return None
    t = _TAMANHO.search(imagens[0])
    l, a = int(t.group(1)), int(t.group(2))
    g = _GIRO.search(texto)
    if g and int(round(abs(float(g.group(1) or g.group(2))))) % 180 == 90:
        l, a = a, l
    d = _DURACAO.search(texto)
    duracao = int(d.group(1)) * 3600 + int(d.group(2)) * 60 + float(d.group(3)) if d else None
    return {"l": l, "a": a, "duracao": duracao, "som": any(tipo == "Audio" for tipo, _ in fluxos)}


def info(caminho):
    """{l, a, duracao, som} do vídeo; ErroVideo se não é vídeo (ou o ffmpeg falta)."""
    _, texto = rodar(["-i", caminho], TEMPO_INFO)
    dados = ler_info(texto)
    if dados is None:
        raise ErroVideo("não consegui ler o vídeo %s: confira se ele abre no computador, ou exporte em MP4"
                        % os.path.basename(caminho))
    return dados


def _mb(n):
    return n // (1024 * 1024)


def conferir(caminho):
    """Confere pelo conteúdo que é vídeo, o tamanho e a duração. Devolve a extensão pelo conteúdo e o info
    (None sem ffmpeg: aí só o conteúdo e o tamanho são conferidos)."""
    nome = os.path.basename(caminho)
    try:
        tamanho = os.path.getsize(caminho)
        with open(caminho, "rb") as f:
            primeiros = f.read(16)
    except OSError as e:
        raise ErroVideo("não consegui abrir %s (%s)" % (nome, e.strerror or e))
    if tamanho > LIMITE_BYTES:
        raise ErroVideo("o vídeo %s tem %d MB, mais que o limite de %d MB: corte ou reduza e mande de novo"
                        % (nome, _mb(tamanho), _mb(LIMITE_BYTES)))
    ext = tipo_do_video(primeiros)
    if ext is None:
        raise ErroVideo("%s não é um vídeo que eu leia: mande MP4, MOV, M4V ou WEBM" % nome)
    if not ffmpeg():
        return ext, None
    dados = info(caminho)
    if max(dados["l"], dados["a"]) > LADO_MAXIMO:
        raise ErroVideo("o vídeo %s tem %d × %d px, maior que o limite de %d px de lado: exporte em 4K ou menos "
                        "e mande de novo" % (nome, dados["l"], dados["a"], LADO_MAXIMO))
    if dados["duracao"] is not None and dados["duracao"] > LIMITE_SEGUNDOS:
        raise ErroVideo("o vídeo %s tem %d s, mais que o limite de %g s: corte antes de mandar (o Instagram "
                        "aceita até %d s por card)" % (nome, math.ceil(dados["duracao"]), LIMITE_SEGUNDOS,
                                                       LIMITE_INSTAGRAM))
    return ext, dados


def importar(origem, pasta_prj, mover=False):
    """Confere o vídeo e copia pra `fotos/` com um nome livre (nunca sobrescreve). Devolve `fotos/nome`.
    `mover`: a origem já está dentro de fotos/ (o envio da tela) e é só trocada de lugar, sem cópia."""
    from motor import foto
    if not os.path.isdir(pasta_prj):
        raise ErroVideo("não achei a pasta do projeto: %s" % pasta_prj)
    ext, _ = conferir(origem)
    propria = os.path.splitext(origem)[1].lower()
    if propria in EXTENSOES:
        ext = propria
    pasta = foto._pasta_do_projeto(pasta_prj, "fotos")
    os.makedirs(pasta, exist_ok=True)
    stem = os.path.splitext(os.path.basename(origem))[0].lower() or "video"
    fd, tmp = tempfile.mkstemp(prefix=".cm-", suffix=ext, dir=pasta)
    os.close(fd)
    try:
        if mover:
            os.replace(origem, tmp)
        else:
            shutil.copyfile(origem, tmp)
        nome = foto._nome_livre(pasta, stem, ext)
        os.replace(tmp, os.path.join(pasta, nome))
    except OSError as e:
        raise ErroVideo("não consegui copiar o vídeo (%s)" % (e.strerror or e))
    finally:
        if os.path.lexists(tmp):
            os.remove(tmp)
    return "fotos/" + nome


# ---------------------------------------------------------------- campos da peça

def inicio(p):
    return float(p.get("inicio") or 0)


def fim(p, duracao):
    """O fim do corte (o fim do vídeo se não tem, ou se passa dele)."""
    f = p.get("fim")
    if f is None or (duracao is not None and f > duracao):
        return duracao
    return float(f)


def segundo_do_quadro(p):
    """O segundo do quadro parado: `quadro`, ou o começo do corte."""
    q = p.get("quadro")
    return float(q) if q is not None else inicio(p)


def milissegundos(s):
    return int(math.floor(float(s) * 1000 + 0.5))


def arquivo_do_quadro(arquivo, segundos):
    """fotos/x.mp4, 1.5 -> fotos/.analise/x.mp4.quadro-1500.jpg (a mesma conta do card.js)."""
    c = arquivo.replace("\\", "/")
    pasta, _, nome = c.rpartition("/")
    return "%s.analise/%s.quadro-%d.jpg" % (pasta + "/" if pasta else "", nome, milissegundos(segundos))


_QUADRO = re.compile(r"\A(?P<video>[^/.][^/]*)\.quadro-(?P<ms>\d{1,9})\.jpg\Z", re.I)


def do_quadro(nome):
    """('x.mp4', segundos) de um nome de quadro ('x.mp4.quadro-1500.jpg'), ou None."""
    m = _QUADRO.match(nome)
    if not m or not eh_video(m.group("video")):
        return None
    return m.group("video"), int(m.group("ms")) / 1000.0


def garantir_quadro(pasta_prj, arquivo, segundos):
    """O caminho do JPG do quadro (tirado agora, se ainda não tem). O vídeo precisa estar em fotos/ do projeto."""
    from motor import dentro, gravar_por_troca
    pasta_prj = os.path.realpath(pasta_prj)
    nome = os.path.basename(arquivo.replace("\\", "/"))
    video = os.path.join(pasta_prj, "fotos", nome)
    if not eh_video(nome) or not os.path.isfile(video) or not dentro(video, pasta_prj):
        raise ErroVideo("não achei o vídeo %s em fotos/ do projeto" % arquivo)
    destino = os.path.join(pasta_prj, *arquivo_do_quadro("fotos/" + nome, segundos).split("/"))
    if os.path.isfile(destino) and os.path.getmtime(destino) >= os.path.getmtime(video):
        return destino
    analise = os.path.dirname(destino)
    if not dentro(analise, pasta_prj):
        raise ErroVideo("a pasta fotos/.analise/ aponta pra fora do projeto (é um atalho): apague o atalho")
    os.makedirs(analise, exist_ok=True)
    precisa_do_ffmpeg()
    s = max(0.0, float(segundos))

    def tirar(tmp, s):
        codigo, texto = rodar(["-y", "-ss", "%.3f" % s, "-i", video, "-frames:v", "1", "-q:v", "2",
                               "-f", "image2", "-c:v", "mjpeg", tmp], TEMPO_QUADRO)
        return codigo == 0 and os.path.getsize(tmp) > 0

    def gravar(tmp):
        if tirar(tmp, s):
            return
        # depois do fim do vídeo não tem quadro: vale o último
        d = info(video)["duracao"] or 0
        for antes_do_fim in (1.0 / QUADROS_POR_SEGUNDO, 0.25, 0.5, d):
            if tirar(tmp, max(0.0, min(s, d - antes_do_fim))):
                return
        raise ErroVideo("não consegui tirar o quadro de %.2f s do vídeo %s" % (s, nome))
    try:
        gravar_por_troca(destino, gravar)
    except OSError as e:
        raise ErroVideo("não consegui gravar o quadro do vídeo %s (%s)" % (nome, e.strerror or e))
    return destino


def limpar_quadros(pasta_prj, arquivo, manter=QUADROS_GUARDADOS, ficam=()):
    """Apaga os quadros parados mais antigos do vídeo, deixando os `manter` mais novos e os de `ficam` (segundos
    em uso no projeto). Quem precisar de um apagado tira de novo."""
    nome = os.path.basename(arquivo.replace("\\", "/"))
    analise = os.path.join(pasta_prj, "fotos", ".analise")
    try:
        achados = [n for n in os.listdir(analise) if (do_quadro(n) or ("",))[0] == nome]
    except OSError:
        return
    preservar = set(os.path.basename(arquivo_do_quadro("fotos/" + nome, s)) for s in ficam)
    achados.sort(key=lambda n: os.path.getmtime(os.path.join(analise, n)), reverse=True)
    for n in achados[manter:]:
        if n not in preservar:
            try:
                os.remove(os.path.join(analise, n))
            except OSError:
                pass


def imagem_do_meio(pasta_prj, arquivo):
    """A imagem (PIL) do quadro do meio do vídeo: é nela que a análise de pessoa e rosto roda."""
    from PIL import Image
    caminho = os.path.join(pasta_prj, "fotos", os.path.basename(arquivo))
    d = info(caminho)["duracao"] or 0
    with Image.open(garantir_quadro(pasta_prj, arquivo, d / 2.0)) as img:
        img.load()
        return img.convert("RGB")


def videos_do_card(card):
    """As peças vídeo do card, de baixo pra cima, com o fundo de vídeo (como peça do card inteiro) primeiro."""
    saida = []
    f = card.get("fundo") or {}
    if f.get("tipo") == "video":
        saida.append(dict(f, id="", x=0, y=0, l=1080, a=1350))
    saida += [p for p in card.get("pecas") or [] if p.get("tipo") == "video"]
    return saida
