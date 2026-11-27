"""Rede fechada: só http(s), robots.txt respeitado, limites, tipo pelo conteúdo, nada de resto em disco.

Sem internet: tudo fala com um servidor de mentira em 127.0.0.1 (fixture `servidor`)."""

import io
import os

import pytest
from PIL import Image

from motor import rede


def png(tamanho=(30, 40), cor=(200, 10, 10)):
    b = io.BytesIO()
    Image.new("RGB", tamanho, cor).save(b, "PNG")
    return b.getvalue()


def jpg(tamanho=(30, 40)):
    b = io.BytesIO()
    Image.new("RGB", tamanho, (10, 120, 200)).save(b, "JPEG")
    return b.getvalue()


PDF = b"%PDF-1.4\n1 0 obj<<>>endobj\ntrailer<<>>\n%%EOF\n"
HTML = b"<!doctype html><html><head><title>oi</title></head><body>pagina</body></html>"


def vazia(pasta):
    return [n for n in os.listdir(str(pasta))] == []


def test_baixa_imagem_e_da_a_extensao_pelo_conteudo(servidor, tmp_path):
    servidor.rotas["/foto"] = (200, {"Content-Type": "text/plain"}, png())
    r = rede.baixar(servidor.url("/foto"), str(tmp_path), "001")
    assert r["tipo"] == "png" and r["caminho"] == str(tmp_path / "001.png")
    assert r["bytes"] == len(png()) and r["url_final"] == servidor.url("/foto")
    assert os.listdir(str(tmp_path)) == ["001.png"]
    servidor.rotas["/b.png"] = (200, {"Content-Type": "image/png"}, jpg())
    assert rede.baixar(servidor.url("/b.png"), str(tmp_path), "002")["caminho"].endswith("002.jpg")


def test_pdf_passa(servidor, tmp_path):
    servidor.rotas["/a"] = (200, {"Content-Type": "application/octet-stream"}, PDF)
    r = rede.baixar(servidor.url("/a"), str(tmp_path), "x")
    assert r["tipo"] == "pdf" and r["caminho"].endswith("x.pdf")


@pytest.mark.parametrize("url", ["file:///etc/hosts", "ftp://exemplo.com/a.jpg", "data:image/png;base64,AAAA",
                                 "javascript:alert(1)"])
def test_so_http_e_https(servidor, tmp_path, url):
    with pytest.raises(rede.ErroRede, match="http"):
        rede.baixar(url, str(tmp_path), "x")
    assert vazia(tmp_path) and servidor.pedidos == []


def test_recusa_endereco_interno_sem_pedido(servidor, tmp_path, monkeypatch):
    monkeypatch.setattr(rede, "PERMITIR_HOST_INTERNO", False)
    servidor.rotas["/foto"] = (200, {}, png())
    for url in (servidor.url("/foto"), servidor.url("/foto").replace("127.0.0.1", "localhost")):
        with pytest.raises(rede.ErroRede, match="rede interna"):
            rede.baixar(url, str(tmp_path), "x")
        with pytest.raises(rede.ErroRede, match="rede interna"):
            rede.permitido(url)
    assert servidor.pedidos == [] and vazia(tmp_path)


def test_limite_pelo_cabecalho_e_pelo_corpo(servidor, tmp_path, monkeypatch):
    grande = png((300, 300), (1, 2, 3)) + b"\0" * 5000
    monkeypatch.setattr(rede, "LIMITE_IMAGEM", 2000)
    servidor.rotas["/cab"] = (200, {}, grande)                               # Content-Length passa do limite
    with pytest.raises(rede.ErroRede, match="limite"):
        rede.baixar(servidor.url("/cab"), str(tmp_path), "a")
    servidor.rotas["/corpo"] = (200, {"Content-Length": None}, grande)     # sem tamanho: para ao passar
    with pytest.raises(rede.ErroRede, match="limite"):
        rede.baixar(servidor.url("/corpo"), str(tmp_path), "b")
    assert vazia(tmp_path)
    monkeypatch.setattr(rede, "LIMITE_PDF", 10)
    monkeypatch.setattr(rede, "LIMITE_IMAGEM", 10)
    servidor.rotas["/pdf"] = (200, {}, PDF)
    with pytest.raises(rede.ErroRede, match="grande demais|limite"):
        rede.baixar(servidor.url("/pdf"), str(tmp_path), "c")
    assert vazia(tmp_path)


def test_html_vira_nao_e_arquivo_com_o_texto(servidor, tmp_path):
    servidor.rotas["/a.jpg"] = (200, {"Content-Type": "text/html; charset=utf-8"}, HTML)
    with pytest.raises(rede.NaoEArquivo) as e:
        rede.baixar(servidor.url("/a.jpg"), str(tmp_path), "x")
    assert "pagina" in e.value.html and e.value.url_final == servidor.url("/a.jpg")
    servidor.rotas["/sem-tipo"] = (200, {"Content-Type": None}, b"\n  " + HTML)   # sem cabeçalho: pelo começo
    with pytest.raises(rede.NaoEArquivo) as e:
        rede.baixar(servidor.url("/sem-tipo"), str(tmp_path), "y")
    assert e.value.html is not None and "<title>oi</title>" in e.value.html
    assert vazia(tmp_path)


def test_zip_e_recusado_sem_resto_em_disco(servidor, tmp_path):
    servidor.rotas["/foto.jpg"] = (200, {"Content-Type": "image/jpeg"}, b"PK\x03\x04" + b"\0" * 200)
    with pytest.raises(rede.NaoEArquivo) as e:
        rede.baixar(servidor.url("/foto.jpg"), str(tmp_path), "x")
    assert e.value.html is None and vazia(tmp_path)


def test_imagem_quebrada_e_recusada(servidor, tmp_path):
    servidor.rotas["/q.png"] = (200, {}, png()[:16] + b"lixo" * 50)
    with pytest.raises(rede.ErroRede, match="quebrada"):
        rede.baixar(servidor.url("/q.png"), str(tmp_path), "x")
    assert vazia(tmp_path)


def test_imagem_com_pixels_demais_e_recusada(servidor, tmp_path, monkeypatch):
    monkeypatch.setattr(rede, "LIMITE_PIXELS", 100)
    servidor.rotas["/g.png"] = (200, {}, png((20, 20)))
    with pytest.raises(rede.ErroRede, match="pixels demais"):
        rede.baixar(servidor.url("/g.png"), str(tmp_path), "x")
    assert vazia(tmp_path)


def test_redirecionamento_confere_cada_salto(servidor, tmp_path):
    servidor.rotas["/r1"] = (302, {"Location": "/r2"}, b"")
    servidor.rotas["/r2"] = (301, {"Location": servidor.url("/fim.png")}, b"")
    servidor.rotas["/fim.png"] = (200, {}, png())
    r = rede.baixar(servidor.url("/r1"), str(tmp_path), "a")
    assert r["url_final"] == servidor.url("/fim.png") and r["tipo"] == "png"

    for n in range(6):                                    # 6 saltos: um a mais que o MAX_SALTOS
        servidor.rotas["/s%d" % n] = (302, {"Location": "/s%d" % (n + 1)}, b"")
    servidor.rotas["/s6"] = (200, {}, png())
    with pytest.raises(rede.ErroRede, match="redireciona"):
        rede.baixar(servidor.url("/s0"), str(tmp_path), "b")
    assert "/s6" not in servidor.caminhos()

    servidor.rotas["/arq"] = (302, {"Location": "file:///etc/hosts"}, b"")
    with pytest.raises(rede.ErroRede, match="http"):
        rede.baixar(servidor.url("/arq"), str(tmp_path), "c")

    servidor.rotas["/longe"] = (302, {"Location": "https://www.instagram.com/p/ABC123/"}, b"")
    with pytest.raises(rede.Desvio) as e:
        rede.baixar(servidor.url("/longe"), str(tmp_path), "d", pode=lambda u: "instagram" not in u)
    assert e.value.url == "https://www.instagram.com/p/ABC123/"
    with pytest.raises(rede.Desvio):                       # o próprio endereço também passa pelo `pode`
        rede.baixar(servidor.url("/fim.png"), str(tmp_path), "e", pode=lambda u: False)
    assert os.listdir(str(tmp_path)) == ["a.png"]


def test_robots_fecha_e_nao_pede_o_arquivo(servidor, tmp_path):
    servidor.rotas["/robots.txt"] = (200, {}, b"User-agent: *\nDisallow: /\n")
    servidor.rotas["/a.png"] = (200, {}, png())
    with pytest.raises(rede.Fechado):
        rede.baixar(servidor.url("/a.png"), str(tmp_path), "x")
    assert servidor.caminhos() == ["/robots.txt"] and vazia(tmp_path)


def test_robots_fecha_so_pro_agente_do_plugin(servidor, tmp_path):
    servidor.rotas["/robots.txt"] = (200, {}, b"User-agent: carrossel-maravi\nDisallow: /privado/\n")
    servidor.rotas["/privado/a.png"] = (200, {}, png())
    servidor.rotas["/aberto/a.png"] = (200, {}, png())
    assert rede.permitido(servidor.url("/aberto/a.png")) is True
    assert rede.permitido(servidor.url("/privado/a.png")) is False


def test_robots_404_libera(servidor, tmp_path):
    servidor.rotas["/a.png"] = (200, {}, png())
    assert rede.baixar(servidor.url("/a.png"), str(tmp_path), "x")["tipo"] == "png"
    assert servidor.caminhos() == ["/robots.txt", "/a.png"]


@pytest.mark.parametrize("status", [401, 403, 500, 503])
def test_robots_403_fecha(servidor, tmp_path, status):
    servidor.rotas["/robots.txt"] = (status, {}, b"nao")
    servidor.rotas["/a.png"] = (200, {}, png())
    assert rede.permitido(servidor.url("/a.png")) is False
    with pytest.raises(rede.Fechado):
        rede.baixar(servidor.url("/a.png"), str(tmp_path), "x")
    assert "/a.png" not in servidor.caminhos()


def test_robots_e_lido_uma_vez_por_site(servidor, tmp_path):
    servidor.rotas["/robots.txt"] = (200, {}, b"User-agent: *\nAllow: /\n")
    servidor.rotas["/a.png"] = (200, {}, png())
    servidor.rotas["/b.png"] = (200, {}, png())
    rede.baixar(servidor.url("/a.png"), str(tmp_path), "a")
    rede.baixar(servidor.url("/b.png"), str(tmp_path), "b")
    assert servidor.caminhos().count("/robots.txt") == 1


def test_robots_sem_conexao_e_erro(tmp_path, monkeypatch):
    import socket
    monkeypatch.setattr(rede, "PERMITIR_HOST_INTERNO", True)
    monkeypatch.setattr(rede, "_robots", {})
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    porta = s.getsockname()[1]
    s.close()                                              # porta fechada: ninguém atende
    with pytest.raises(rede.ErroRede, match="não consegui abrir"):
        rede.permitido("http://127.0.0.1:%d/a.png" % porta)
    assert rede._robots == {}


@pytest.mark.parametrize("status", [401, 403])
def test_401_e_403_viram_fechado(servidor, tmp_path, status):
    servidor.rotas["/a.png"] = (status, {}, b"entre")
    with pytest.raises(rede.Fechado):
        rede.baixar(servidor.url("/a.png"), str(tmp_path), "x")
    assert vazia(tmp_path)


def test_404_vira_erro_com_frase(servidor, tmp_path):
    with pytest.raises(rede.ErroRede) as e:
        rede.baixar(servidor.url("/sumiu.png"), str(tmp_path), "x")
    assert not isinstance(e.value, rede.Fechado)
    assert "404" in str(e.value) and "confira" in str(e.value) and vazia(tmp_path)


def test_nao_manda_cookie_nem_referer(servidor, tmp_path):
    servidor.rotas["/r"] = (302, {"Location": "/a.png", "Set-Cookie": "sessao=1"}, b"")
    servidor.rotas["/a.png"] = (200, {"Set-Cookie": "outra=2"}, png())
    rede.baixar(servidor.url("/r"), str(tmp_path), "x")
    rede.baixar(servidor.url("/a.png"), str(tmp_path), "y")
    for p in servidor.pedidos:
        nomes = {k.lower() for k in p["cabecalhos"]}
        assert "cookie" not in nomes and "referer" not in nomes, p
        assert p["cabecalhos"]["User-Agent"] == rede.AGENTE == "carrossel-maravi"


def test_tipo_do_arquivo(tmp_path):
    casos = {"a": png(), "b": jpg(), "c": PDF, "d": b"RIFF\0\0\0\0WEBPVP8 ", "e": b"\0\0\0\x18ftypheic\0\0",
             "f": HTML, "g": b"PK\x03\x04"}
    for nome, corpo in casos.items():
        (tmp_path / nome).write_bytes(corpo)
    assert [rede.tipo_do_arquivo(str(tmp_path / n)) for n in sorted(casos)] == \
        ["png", "jpg", "pdf", "webp", "heic", None, None]


# ---------------------------------------------------------------- imagem nos metadados da página

def _pagina(cabeca):
    return "<!doctype html><html><head>%s</head><body>oi</body></html>" % cabeca


def test_metadados_na_ordem_de_preferencia():
    base = "https://exemplo.com/post/1"
    todos = ['<link rel="image_src" href="https://exemplo.com/d.jpg">',
             '<meta name="twitter:image" content="https://exemplo.com/c.jpg">',
             '<meta property="og:image" content="https://exemplo.com/b.jpg">',
             '<meta property="og:image:secure_url" content="https://exemplo.com/a.jpg">']
    for i, esperado in enumerate(["d", "c", "b", "a"]):
        html = _pagina("".join(todos[:i + 1]))
        assert rede.imagem_dos_metadados(html, base) == "https://exemplo.com/%s.jpg" % esperado
    assert rede.imagem_dos_metadados(_pagina('<meta name="og:image" content="https://exemplo.com/b.jpg">'),
                                     base) == "https://exemplo.com/b.jpg"
    assert rede.imagem_dos_metadados(_pagina('<META PROPERTY="OG:IMAGE" CONTENT=" https://exemplo.com/b.jpg ">'),
                                     base) == "https://exemplo.com/b.jpg"
    assert rede.imagem_dos_metadados(_pagina('<link rel="shortcut image_src" href="/e.jpg">'),
                                     base) == "https://exemplo.com/e.jpg"
    dois = _pagina('<meta property="og:image" content="https://exemplo.com/1.jpg">'
                   '<meta property="og:image" content="https://exemplo.com/2.jpg">')
    assert rede.imagem_dos_metadados(dois, base) == "https://exemplo.com/1.jpg"   # o primeiro do campo vale
    assert rede.imagem_dos_metadados(_pagina('<meta property="og:title" content="oi">'), base) is None
    assert rede.imagem_dos_metadados("", base) is None


def test_html_que_trava_o_parser_e_lido_rapido():
    """O HTMLParser do 3.9 é quadrático em tag que nunca fecha: só a cabeça, e só as tags de metadado, chegam
    a ele."""
    import time
    base = "https://exemplo.com/post"
    inicio = time.monotonic()
    assert rede.imagem_dos_metadados("<a" * 50000, base) is None
    assert rede.imagem_dos_metadados("<html><head>" + "<a" * 200000, base) is None
    capa = '<meta property="og:image" content="https://exemplo.com/a.jpg">'
    assert rede.imagem_dos_metadados("<html><head>" + capa + "<a" * 50000, base) == "https://exemplo.com/a.jpg"
    assert time.monotonic() - inicio < 2
    # depois do </head>, ou do <body> quando não há </head>, não vale; nem depois de 256 KB
    assert rede.imagem_dos_metadados("<html><head></head><body>" + capa, base) is None
    assert rede.imagem_dos_metadados("<html><body>" + capa, base) is None
    assert rede.imagem_dos_metadados("<html><head>" + " " * rede.LIMITE_CABECA + capa, base) is None
    assert rede.imagem_dos_metadados("<head><!-- " + capa + " -->" + capa.replace("a.jpg", "b.jpg"), base) == \
        "https://exemplo.com/b.jpg"
    assert rede.imagem_dos_metadados("<head>" + "<!--" * 60000, base) is None


def test_metadado_relativo_vira_absoluto():
    base = "https://exemplo.com/blog/post/"
    assert rede.imagem_dos_metadados(_pagina('<meta property="og:image" content="capa.png">'), base) == \
        "https://exemplo.com/blog/post/capa.png"
    assert rede.imagem_dos_metadados(_pagina('<meta property="og:image" content="/img/capa.png">'), base) == \
        "https://exemplo.com/img/capa.png"
    assert rede.imagem_dos_metadados(_pagina('<meta property="og:image" content="//cdn.exemplo.com/c.png">'),
                                     base) == "https://cdn.exemplo.com/c.png"


def test_metadado_com_esquema_estranho_e_ignorado():
    base = "https://exemplo.com/post"
    for estranho in ("javascript:alert(1)", "data:image/png;base64,AAAA", "file:///etc/hosts",
                     "ftp://exemplo.com/a.jpg", "http://", ""):
        html = _pagina('<meta property="og:image" content="%s">' % estranho)
        assert rede.imagem_dos_metadados(html, base) is None, estranho
        html = _pagina('<meta property="og:image" content="%s">'
                       '<meta name="twitter:image" content="https://exemplo.com/t.jpg">' % estranho)
        assert rede.imagem_dos_metadados(html, base) == "https://exemplo.com/t.jpg", estranho


@pytest.mark.parametrize("html", [
    "<html><head><meta property='og:image' content='https://exemplo.com/a.jpg'",   # cortado no meio
    "<<<>>><meta property=og:image content=https://exemplo.com/a.jpg><//head>&#xffffffff;",
    "<html><head><meta property=\"og:image\"></head></html>",                       # sem content
    "\x00�<!-- nunca fecha <meta property='og:image' content='https://exemplo.com/b.jpg'>",
    "<![CDATA[ x <meta property='og:image' content='https://exemplo.com/a.jpg'>",
])
def test_html_quebrado_nao_derruba(html):
    r = rede.imagem_dos_metadados(html, "https://exemplo.com/")
    assert r is None or r == "https://exemplo.com/a.jpg"


# ---------------------------------------------------------------- robots.txt que redireciona

@pytest.fixture
def so_local(monkeypatch):
    """Pedido a site que não é o servidor de mentira falha o teste (e nunca sai pra internet)."""
    real = rede._abrir

    def abrir(url):
        if rede._site(url)[1] != "127.0.0.1":
            pytest.fail("pediu %s" % url)
        return real(url)
    monkeypatch.setattr(rede, "_abrir", abrir)


def test_robots_redireciona_pro_instagram_nenhum_pedido_ao_instagram(servidor, tmp_path, so_local):
    servidor.rotas["/robots.txt"] = (301, {"Location": "https://www.instagram.com/robots.txt"}, b"")
    servidor.rotas["/a.png"] = (200, {}, png())
    with pytest.raises(rede.Fechado):
        rede.baixar(servidor.url("/a.png"), str(tmp_path), "x")
    with pytest.raises(rede.Fechado):    # com `pode` que recusa o Instagram, também fecha
        rede.baixar(servidor.url("/a.png"), str(tmp_path), "y", pode=lambda u: "instagram" not in u)
    assert servidor.caminhos() == ["/robots.txt"] and vazia(tmp_path)


def test_robots_segue_redirecionamento_so_no_mesmo_site(servidor, tmp_path, so_local, monkeypatch):
    servidor.rotas["/robots.txt"] = (302, {"Location": "/robots-novo.txt"}, b"")
    servidor.rotas["/robots-novo.txt"] = (200, {}, b"User-agent: *\nDisallow: /privado/\n")
    assert rede.permitido(servidor.url("/a.png")) is True
    assert rede.permitido(servidor.url("/privado/a.png")) is False
    monkeypatch.setattr(rede, "_robots", {})
    outro = servidor.url("/robots-novo.txt").replace("127.0.0.1", "localhost")
    servidor.rotas["/robots.txt"] = (302, {"Location": outro}, b"")
    assert rede.permitido(servidor.url("/a.png")) is False          # outro site sem `pode`: fecha sem pedir
    assert servidor.caminhos().count("/robots-novo.txt") == 1


def test_pode_vem_antes_do_dns(tmp_path, monkeypatch):
    def sem_dns(*a, **k):
        pytest.fail("consultou o DNS: %r" % (a,))
    monkeypatch.setattr(rede.socket, "getaddrinfo", sem_dns)
    with pytest.raises(rede.Desvio) as e:
        rede.baixar("https://www.instagram.com/p/ABC123/", str(tmp_path), "x", pode=lambda u: False)
    assert e.value.url == "https://www.instagram.com/p/ABC123/" and vazia(tmp_path)
