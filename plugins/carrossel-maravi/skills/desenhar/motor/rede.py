"""Rede fechada: baixa um arquivo público e direto (imagem ou PDF), com contenção.

Só `http` e `https`; site que resolve pra endereço que não é público é recusado; o `robots.txt` do site é
respeitado (agente `carrossel-maravi`); redirecionamento é seguido à mão, conferindo cada salto; sem cookie e
sem `Referer`; o corpo é lido em pedaços até o limite do tipo; o tipo sai dos primeiros bytes (nunca do
endereço nem do cabeçalho); imagem é aberta pelo Pillow pra conferir; nada é executado. Qualquer falha apaga
o que foi gravado. De uma página, `imagem_dos_metadados` acha a imagem de capa (og:image e parentes), que se
baixa do mesmo jeito. `ler_json` lê um JSON pequeno só por https (o aviso de versão nova).
"""

import ipaddress
import json
import os
import re
import socket
import urllib.error
import urllib.request
import urllib.robotparser
import warnings
from html.parser import HTMLParser
from urllib.parse import urljoin, urlsplit

from PIL import Image

from . import foto

AGENTE = "carrossel-maravi"
MB = 1024 * 1024
LIMITE_IMAGEM = 30 * MB
LIMITE_PDF = 200 * MB
LIMITE_HTML = 3 * MB
LIMITE_ROBOTS = 512 * 1024
LIMITE_CABECA = 256 * 1024     # do HTML, só o começo (até o </head>) é lido atrás dos metadados
LIMITE_JSON = 64 * 1024
LIMITE_PIXELS = 60_000_000
MAX_SALTOS = 5
TEMPO = 30
PERMITIR_HOST_INTERNO = False   # só os testes ligam (servidor de mentira em 127.0.0.1)

EXTENSAO = {"jpg": ".jpg", "png": ".png", "webp": ".webp", "heic": ".heic", "pdf": ".pdf"}
_PEDACO = 64 * 1024
_REDIRECIONA = (301, 302, 303, 307, 308)
_robots = {}    # (esquema, site, porta) -> RobotFileParser, lido uma vez por processo


class ErroRede(Exception):
    """Erro de rede, com frase pronta pra mostrar à pessoa."""


class Fechado(ErroRede):
    """O site não deixa robô (robots.txt), ou respondeu 401 ou 403."""


class Desvio(ErroRede):
    """O endereço (ou um salto dele) foi recusado por `pode`: quem chamou decide o que fazer com `.url`."""

    def __init__(self, url):
        super().__init__("o endereço levou pra %s" % url)
        self.url = url


class NaoEArquivo(ErroRede):
    """O que veio não é imagem nem PDF. `.html` traz o texto (até LIMITE_HTML) quando é uma página."""

    def __init__(self, url_final, html=None):
        super().__init__("%s não é imagem nem PDF" % url_final)
        self.url_final = url_final
        self.html = html


# ---------------------------------------------------------------- tipo pelo conteúdo

def _tipo_dos_bytes(b):
    if b[:3] == b"\xff\xd8\xff":
        return "jpg"
    if b[:8] == b"\x89PNG\r\n\x1a\n":
        return "png"
    if b[:4] == b"RIFF" and b[8:12] == b"WEBP":
        return "webp"
    if b[4:8] == b"ftyp" and b[8:12] in (b"heic", b"heix", b"mif1", b"msf1"):
        return "heic"
    if b[:5] == b"%PDF-":
        return "pdf"
    return None


def tipo_do_arquivo(caminho):
    """"jpg", "png", "webp", "heic", "pdf" ou None, pelos primeiros bytes do arquivo."""
    with open(caminho, "rb") as f:
        return _tipo_dos_bytes(f.read(16))


def _limite(tipo):
    return LIMITE_PDF if tipo == "pdf" else LIMITE_IMAGEM


def _mb(n):
    return "%d MB" % max(1, round(n / MB)) if n >= MB else "%d KB" % max(1, round(n / 1024))


def conferir_arquivo(caminho, nome=None):
    """Confere um arquivo já em disco: tipo pelo conteúdo, tamanho do tipo e, se é imagem, se abre e quantos
    pixels tem. `nome` é como a frase chama o arquivo. Devolve o tipo; levanta ErroRede (sem apagar: quem
    gravou apaga)."""
    nome = nome or os.path.basename(caminho)
    tipo = tipo_do_arquivo(caminho)
    if tipo is None:
        raise ErroRede("%s não é imagem nem PDF (pdf, jpg, png, webp, heic)" % nome)
    if os.path.getsize(caminho) > _limite(tipo):
        raise ErroRede("%s passou do limite de %s pra %s" % (nome, _mb(_limite(tipo)), tipo.upper()))
    if tipo in ("pdf", "heic"):   # PDF o guardar abre; HEIC o Pillow não abre (no Mac o guardar converte)
        return tipo
    demais = ErroRede("%s tem pixels demais (o limite é %d milhões)" % (nome, LIMITE_PIXELS // 1_000_000 or 1))
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", Image.DecompressionBombWarning)
            with Image.open(caminho) as im:
                if im.width * im.height > LIMITE_PIXELS:
                    raise demais
                im.verify()
    except ErroRede:
        raise
    except Image.DecompressionBombError:
        raise demais
    except Exception:   # o Pillow levanta de tudo um pouco com imagem quebrada
        raise ErroRede("%s veio quebrada: não abre como imagem" % nome)
    return tipo


# ---------------------------------------------------------------- endereço

def _site(url):
    partes = urlsplit(url)
    return partes.scheme.lower(), (partes.hostname or "").lower(), partes.port


def _host_publico(host):
    try:
        infos = socket.getaddrinfo(host, None)
    except (socket.gaierror, UnicodeError):
        raise ErroRede("não achei o site %s: confira o link e a internet" % host)
    for info in infos:
        try:
            ip = ipaddress.ip_address(info[4][0].split("%")[0])
        except ValueError:
            return False
        if not ip.is_global:
            return False
    return bool(infos)


def _conferir_endereco(url):
    """Esquema http(s), com site, e site público. Levanta ErroRede."""
    try:
        esquema, host, _ = _site(url)
    except ValueError:
        raise ErroRede("endereço inválido: %s" % url)
    if esquema not in ("http", "https"):
        raise ErroRede("só abro endereços http ou https: %s" % url)
    if not host:
        raise ErroRede("endereço sem site: %s" % url)
    if not PERMITIR_HOST_INTERNO and not _host_publico(host):
        raise ErroRede("não abro endereço da rede interna nem do próprio computador: %s" % url)


class _SemSeguir(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a, **k):
        return None   # o 3xx volta como HTTPError e o salto é conferido à mão


_ACEITA = "image/*, application/pdf, text/html;q=0.8, */*;q=0.5"


def _abrir(url, aceita=_ACEITA, tempo=TEMPO):
    """Um pedido só, sem seguir redirecionamento, sem cookie, sem Referer. Devolve a resposta;
    3xx e erros HTTP vêm como urllib.error.HTTPError."""
    op = urllib.request.OpenerDirector()
    for h in (urllib.request.ProxyHandler(), urllib.request.HTTPHandler(),
              urllib.request.HTTPSHandler(context=foto._contexto_ssl()), urllib.request.HTTPDefaultErrorHandler(),
              _SemSeguir(), urllib.request.HTTPErrorProcessor()):
        op.add_handler(h)
    op.addheaders = [("User-Agent", AGENTE)]
    pedido = urllib.request.Request(url, headers={"Accept": aceita})
    try:
        return op.open(pedido, timeout=tempo)
    except urllib.error.HTTPError:
        raise
    except (urllib.error.URLError, OSError, ValueError) as e:
        motivo = getattr(e, "reason", e)
        raise ErroRede("não consegui abrir %s (%s). Confira o link e a internet." % (url, motivo))


def _seguir(url, conferir_salto, **abrir):
    """(resposta 2xx, url final), seguindo até MAX_SALTOS redirecionamentos; cada endereço passa por
    `conferir_salto(url)` antes do pedido. `abrir` vai pro `_abrir` (aceita, tempo)."""
    for _ in range(MAX_SALTOS + 1):
        conferir_salto(url)
        try:
            return _abrir(url, **abrir), url
        except urllib.error.HTTPError as e:
            local = e.headers.get("Location") if e.code in _REDIRECIONA else None
            if not local:
                raise
            e.close()
            url = urljoin(url, local.strip())
    raise ErroRede("o endereço redireciona mais de %d vezes" % MAX_SALTOS)


# ---------------------------------------------------------------- robots.txt

class _RobotsFora(Exception):
    """O robots.txt redirecionou pra um endereço que não se pede."""


def _ler_robots(url, pode=None):
    esquema, host, porta = _site(url)
    raiz = "%s://%s%s/robots.txt" % (esquema, host if ":" not in host else "[%s]" % host,
                                      ":%d" % porta if porta else "")
    rp = urllib.robotparser.RobotFileParser()

    def conferir_salto(u):
        # outro site só com o `pode` dizendo que sim (sem `pode`, nunca); fora disso é robots fechado
        if (pode is not None and not pode(u)) or (pode is None and _site(u)[1] != host):
            raise _RobotsFora(u)
        _conferir_endereco(u)

    try:
        resp, _ = _seguir(raiz, conferir_salto)
    except _RobotsFora:
        rp.disallow_all = True
        return rp
    except urllib.error.HTTPError as e:
        e.close()
        if e.code in (401, 403) or e.code >= 500:
            rp.disallow_all = True
        else:
            rp.allow_all = True
        return rp
    with resp:
        corpo = resp.read(LIMITE_ROBOTS)
    rp.parse(corpo.decode("utf-8", errors="replace").splitlines())
    return rp


def permitido(url, pode=None):
    """O robots.txt do site deixa o agente `carrossel-maravi` pegar este endereço? 404 libera; 401, 403 e 5xx
    fecham; falha de conexão levanta ErroRede. Lido uma vez por site por processo. Redirecionamento do
    robots.txt só é seguido pra onde `pode(url)` deixa (sem `pode`, só no mesmo site); fora disso, fecha."""
    _conferir_endereco(url)
    chave = _site(url)
    if chave not in _robots:
        _robots[chave] = _ler_robots(url, pode)
    return _robots[chave].can_fetch(AGENTE, url)


# ---------------------------------------------------------------- baixar

def _ler_inicio(resp):
    inicio = b""
    while len(inicio) < 16:
        pedaco = resp.read(_PEDACO)
        if not pedaco:
            break
        inicio += pedaco
    return inicio


def _eh_html(resp, inicio):
    if "html" in (resp.headers.get("Content-Type") or "").lower():
        return True
    cabeca = inicio[:512].lstrip(b"\xef\xbb\xbf \t\r\n").lower()
    return cabeca.startswith((b"<!doctype html", b"<html", b"<head", b"<!--"))


def _html(resp, inicio):
    corpo = inicio
    while len(corpo) < LIMITE_HTML:
        pedaco = resp.read(_PEDACO)
        if not pedaco:
            break
        corpo += pedaco
    charset = resp.headers.get_content_charset() or "utf-8"
    try:
        return corpo[:LIMITE_HTML].decode(charset, errors="replace")
    except LookupError:
        return corpo[:LIMITE_HTML].decode("utf-8", errors="replace")


def _tamanho_declarado(resp):
    try:
        return int(resp.headers.get("Content-Length"))
    except (TypeError, ValueError):
        return None


def baixar(url, pasta, nome, pode=None):
    """Baixa uma imagem ou um PDF público pra `<pasta>/<nome>.<extensão do tipo>`.

    `pode(url) -> bool` é perguntado no endereço e em cada salto (False levanta Desvio com o salto).
    Devolve {"caminho", "tipo", "bytes", "url_final"}. Levanta Fechado, Desvio, NaoEArquivo ou ErroRede."""
    def conferir_salto(u):
        if pode is not None and not pode(u):   # antes do DNS: o Instagram vira Desvio sem consulta nenhuma
            raise Desvio(u)
        _conferir_endereco(u)
        if not permitido(u, pode):
            raise Fechado("o site de %s não deixa robô baixar esse endereço" % u)

    try:
        resp, final = _seguir(url, conferir_salto)
    except urllib.error.HTTPError as e:
        e.close()
        if e.code in (401, 403):
            raise Fechado("%s pede login ou não deixa baixar (%d)" % (url, e.code))
        raise ErroRede("%s respondeu %d: confira se o link está certo e aberto" % (url, e.code))
    caminho = None
    try:
        with resp:
            declarado = _tamanho_declarado(resp)
            if declarado is not None and declarado > max(LIMITE_PDF, LIMITE_IMAGEM):
                raise ErroRede("%s é grande demais (%s)" % (url, _mb(declarado)))
            inicio = _ler_inicio(resp)
            tipo = _tipo_dos_bytes(inicio)
            if tipo is None:
                raise NaoEArquivo(final, _html(resp, inicio) if _eh_html(resp, inicio) else None)
            limite = _limite(tipo)
            if declarado is not None and declarado > limite:
                raise ErroRede("%s passou do limite de %s pra %s" % (url, _mb(limite), tipo.upper()))
            caminho = os.path.join(pasta, nome + EXTENSAO[tipo])
            total = len(inicio)
            with open(caminho, "xb") as f:
                f.write(inicio)
                while total <= limite:
                    pedaco = resp.read(_PEDACO)
                    if not pedaco:
                        break
                    total += len(pedaco)
                    if total > limite:
                        break
                    f.write(pedaco)
            if total > limite:
                raise ErroRede("%s passou do limite de %s pra %s" % (url, _mb(limite), tipo.upper()))
        conferir_arquivo(caminho, url)
    except BaseException as e:
        if caminho is not None and os.path.lexists(caminho):
            os.remove(caminho)
        if isinstance(e, (OSError, ValueError)) and not isinstance(e, ErroRede):
            raise ErroRede("não consegui baixar %s (%s)" % (url, e))
        raise
    return {"caminho": caminho, "tipo": tipo, "bytes": total, "url_final": final}


# ---------------------------------------------------------------- JSON pequeno por https

def ler_json(url, tempo=5):
    """O JSON de um endereço https público, até LIMITE_JSON. Cada salto de redirecionamento é conferido
    (https e site público); sem robots.txt (é um arquivo só, pedido uma vez por dia), sem cookie, sem
    Referer, só o agente `carrossel-maravi` no cabeçalho. Levanta ErroRede (http só com os testes, em
    127.0.0.1)."""
    def conferir_salto(u):
        try:
            esquema = urlsplit(u).scheme.lower()
        except ValueError:
            raise ErroRede("endereço inválido: %s" % u)
        if esquema != "https" and not (PERMITIR_HOST_INTERNO and esquema == "http"):
            raise ErroRede("só leio esse arquivo por https: %s" % u)
        _conferir_endereco(u)

    try:
        resp, _ = _seguir(url, conferir_salto, aceita="application/json", tempo=tempo)
    except urllib.error.HTTPError as e:
        e.close()
        raise ErroRede("%s respondeu %d" % (url, e.code))
    try:
        with resp:
            corpo = resp.read(LIMITE_JSON + 1)
    except OSError as e:
        raise ErroRede("não consegui ler %s (%s)" % (url, e))
    if len(corpo) > LIMITE_JSON:
        raise ErroRede("%s passou do limite de %s" % (url, _mb(LIMITE_JSON)))
    try:
        return json.loads(corpo.decode("utf-8"))
    except ValueError:
        raise ErroRede("%s não é JSON" % url)


# ---------------------------------------------------------------- imagem nos metadados da página

_METADADOS = (("meta", "og:image:secure_url"), ("meta", "og:image"), ("meta", "twitter:image"), ("link", "image_src"))


class _Metadados(HTMLParser):
    """Guarda o primeiro endereço de cada campo de `_METADADOS` (o texto como veio, sem resolver)."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.achados = {}

    def handle_starttag(self, tag, attrs):
        a = {k: (v or "").strip() for k, v in attrs if k}
        if tag == "meta":
            campos = {(a.get("property") or "").lower(), (a.get("name") or "").lower()}
            valor = a.get("content")
        elif tag == "link":
            campos = set((a.get("rel") or "").lower().split())
            valor = a.get("href")
        else:
            return
        for campo in campos:
            if valor and (tag, campo) in _METADADOS:
                self.achados.setdefault((tag, campo), []).append(valor)

    handle_startendtag = handle_starttag


def _absoluto(valor, url_base):
    try:
        url = urljoin(url_base, valor)
        esquema, host, _ = _site(url)
    except ValueError:
        return None
    return url if esquema in ("http", "https") and host else None


_FIM_DA_CABECA = re.compile(r"</head|<body", re.IGNORECASE)
_TAG_DE_METADADO = re.compile(r"<(?:meta|link)\b[^<>]*>", re.IGNORECASE)


def _cabeca(html):
    """Só as tags <meta> e <link> do começo do HTML, fora de comentário: até o primeiro </head> ou <body>,
    no máximo LIMITE_CABECA. O HTMLParser do 3.9 é quadrático em tag que nunca fecha ('<a<a<a…'), então ele
    nunca vê o resto da página; e a expressão acima anda sempre pra frente (nada de `<` nem `>` dentro dela)."""
    html = (html or "")[:LIMITE_CABECA]
    sem_comentario, i = [], 0
    while True:                    # comentário não vale; o que nunca fecha vai até o fim
        j = html.find("<!--", i)
        sem_comentario.append(html[i:] if j < 0 else html[i:j])
        if j < 0:
            break
        k = html.find("-->", j + 4)
        if k < 0:
            break
        i = k + 3
    html = "".join(sem_comentario)
    fim = _FIM_DA_CABECA.search(html)
    if fim:
        html = html[:fim.start()]
    return "".join(_TAG_DE_METADADO.findall(html))


def imagem_dos_metadados(html, url_base):
    """O endereço da imagem de capa que a página declara, ou None. Ordem: og:image:secure_url, og:image
    (property ou name), twitter:image, <link rel="image_src">; dentro de um campo vale o primeiro. Relativo
    vira absoluto a partir de `url_base`; só sai http ou https com site. HTML quebrado não derruba. Só a
    cabeça da página conta (até o </head>, no máximo 256 KB)."""
    leitor = _Metadados()
    try:
        leitor.feed(_cabeca(html))
        leitor.close()
    except Exception:   # o HTMLParser é tolerante, mas não promete nada com lixo: fica o que já leu
        pass
    for chave in _METADADOS:
        for valor in leitor.achados.get(chave, []):
            url = _absoluto(valor, url_base)
            if url:
                return url
    return None
