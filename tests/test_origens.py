"""`cm referencia trazer`: classifica pelo site de verdade, traz Drive e arquivo direto, e o resto vira pendente
sem nenhum pedido. Sem internet: o Drive é dublê e o resto fala com o servidor de mentira em 127.0.0.1."""

import io
import json
import os

import pytest
from PIL import Image

from motor import buscar, cli, origens, rede, referencia
from motor.foto import ErroFoto
from motor.referencia import ErroReferencia


def png(cor=(200, 10, 10), tamanho=(30, 40)):
    b = io.BytesIO()
    Image.new("RGB", tamanho, cor).save(b, "PNG")
    return b.getvalue()


def jpg(cor=(10, 120, 200)):
    b = io.BytesIO()
    Image.new("RGB", (30, 40), cor).save(b, "JPEG")
    return b.getvalue()


def pdf(paginas=2):
    import pymupdf
    doc = pymupdf.open()
    for _ in range(paginas):
        doc.new_page(width=810, height=1012.5).insert_text((81, 200), "Oi", fontsize=30)
    dados = doc.tobytes()
    doc.close()
    return dados


def referencias(dados, slug="m"):
    raiz = os.path.join(dados, "marcas", slug, "referencias")
    return sorted(os.listdir(raiz)) if os.path.isdir(raiz) else []


def origem_json(info):
    with open(os.path.join(info["pasta"], "origem.json"), encoding="utf-8") as f:
        return json.load(f)


@pytest.fixture
def drive(monkeypatch):
    """Dublê do Drive. `pasta`: [(id, caminho, conteúdo)] da listagem; `arquivo`: (nome, conteúdo) de um link
    de arquivo; `baixados` guarda o que foi pedido."""
    estado = {"pasta": [], "arquivo": ("arquivo.png", png()), "baixados": [], "listados": []}

    def listar(url):
        estado["listados"].append(url)
        if isinstance(estado["pasta"], Exception):
            raise estado["pasta"]
        return [(i, c) for i, c, _ in estado["pasta"]]

    def baixar(id_ou_url, pasta):
        estado["baixados"].append(id_ou_url)
        achado = [(c, corpo) for i, c, corpo in estado["pasta"] if i == id_ou_url]
        nome, corpo = achado[0] if achado else estado["arquivo"]
        caminho = os.path.join(pasta, os.path.basename(nome))
        with open(caminho, "wb") as f:
            f.write(corpo)
        return caminho

    monkeypatch.setattr(buscar, "_listar_drive", listar)
    monkeypatch.setattr(buscar, "_baixar_do_drive", baixar)
    return estado


@pytest.fixture
def sem_rede(monkeypatch):
    """Qualquer pedido de rede falha o teste."""
    def proibido(*a, **k):
        pytest.fail("fez pedido de rede: %r" % (a,))
    monkeypatch.setattr(rede, "baixar", proibido)
    monkeypatch.setattr(rede, "permitido", proibido)
    monkeypatch.setattr(rede, "_abrir", proibido)


# ---------------------------------------------------------------- classificar

@pytest.mark.parametrize("origem,tipo", [
    ("prints/01.png", "local"),
    ("/tmp/pasta de prints", "local"),
    ("https://drive.google.com/drive/folders/abc?usp=sharing", "drive_pasta"),
    ("https://drive.google.com/file/d/xyz/view", "drive_arquivo"),
    ("https://docs.google.com/presentation/d/xyz/edit", "drive_arquivo"),
    ("https://exemplo.com/a.jpg", "arquivo_direto"),
    ("http://exemplo.com/fotos/b.JPEG?x=1", "arquivo_direto"),
    ("https://exemplo.com/c.webp", "arquivo_direto"),
    ("https://exemplo.com/manual.pdf", "arquivo_direto"),
    ("https://exemplo.com/blog/post", "pagina"),
    ("https://www.canva.com/pt_br/", "pagina"),
    ("https://br.pinterest.com/pin/123456/", "pinterest_pin"),
    ("https://pinterest.com/pin/123456/", "pinterest_pin"),
    ("https://pin.it/abc123", "pinterest_pin"),
    ("https://www.pinterest.com/suamarca/ideias/", "pinterest_pasta"),
    ("https://pinterest.co.uk/search/pins/?q=x", "pinterest_pasta"),
    ("https://www.instagram.com/p/ABC123/", "instagram_post"),
    ("https://instagram.com/reel/ABC123/?igsh=x", "instagram_post"),
    ("https://www.instagram.com/suamarca/p/ABC123/", "instagram_post"),
    ("https://instagr.am/p/ABC123/", "instagram_post"),
    ("https://www.instagram.com/suamarca/", "instagram_perfil"),
    ("https://scontent.cdninstagram.com/v/t51/a.jpg", "instagram_midia"),
    ("https://scontent-gru1-1.xx.fbcdn.net/v/a.jpg", "instagram_midia"),
    ("https://www.canva.com/design/DAAAAAAAAAA/view", "canva"),
    ("https://canva.link/abc", "canva"),
])
def test_classificar(origem, tipo):
    assert tipo in origens.TIPOS
    assert origens.classificar(origem) == tipo


@pytest.mark.parametrize("origem", ["https://instagram.com.exemplo.com/p/x/",
                                    "https://exemplo.com/?u=drive.google.com/folders/x",
                                    "https://exemplo.com/instagram.com/p/x/",
                                    "https://naoinstagram.com/p/x/",
                                    "https://pinterest.exemplo.com/pin/1/",
                                    "https://drive.google.com.exemplo.com/drive/folders/x"])
def test_site_parecido_nao_engana(origem):
    assert origens.classificar(origem) == "pagina"


@pytest.mark.parametrize("origem", ["ftp://drive.google.com/x", "file:///etc/hosts", "javascript:alert(1)",
                                    "data:image/png;base64,AAAA", "https:///so-caminho"])
def test_esquema_estranho_e_erro(dados, origem, sem_rede, tmp_path):
    with pytest.raises(ErroReferencia):
        origens.classificar(origem)
    boa = tmp_path / "a.png"
    boa.write_bytes(png())
    with pytest.raises(ErroReferencia):                   # erro antes de qualquer pedido, mesmo com origem boa antes
        origens.trazer("m", [str(boa), origem])
    assert referencias(dados) == []


# ---------------------------------------------------------------- Drive

def test_drive_pasta_lista_filtra_e_ordena(dados, drive):
    drive["pasta"] = [("c", "card 10.png", png((1, 1, 1))), ("v", "video.mp4", b"\0\0\0\x18ftypmp42"),
                      ("b", "card 2.jpg", jpg()), ("s", "sub/a.pdf", pdf(2)), ("n", "nota.txt", b"oi"),
                      ("a", "card 1.png", png((2, 2, 2)))]
    r = origens.trazer("m", ["https://drive.google.com/drive/folders/abc"])
    assert drive["baixados"] == ["a", "b", "c", "s"]
    assert r["pendentes"] == [] and r["guardado"]["paginas"] == 5
    assert r["origens"] == [{"origem": "https://drive.google.com/drive/folders/abc", "tipo": "drive_pasta",
                             "arquivos": ["card 1.png", "card 2.jpg", "card 10.png", "sub/a.pdf"]}]
    o = origem_json(r["guardado"])
    assert o["de"] == ["https://drive.google.com/drive/folders/abc"]
    assert o["arquivos"] == [{"nome": "card 1.png", "paginas": [1, 1]}, {"nome": "card 2.jpg", "paginas": [2, 2]},
                             {"nome": "card 10.png", "paginas": [3, 3]}, {"nome": "sub/a.pdf", "paginas": [4, 5]}]
    assert len(o["trazido_em"]) == 10 and o["trazido_em"][4] == "-"
    assert referencias(dados) == ["ref-1"]


def test_drive_pasta_sem_nada_que_sirva(dados, drive):
    drive["pasta"] = [("v", "video.mov", b"x"), ("n", "nota.txt", b"y")]
    with pytest.raises(ErroReferencia, match="não tem PDF nem imagem"):
        origens.trazer("m", ["https://drive.google.com/drive/folders/abc"])
    assert drive["baixados"] == [] and referencias(dados) == []
    drive["pasta"] = ErroFoto("não consegui baixar do Google Drive (x). Confira se o link está aberto para "
                              "qualquer pessoa com o link.")
    with pytest.raises(ErroReferencia, match="qualquer pessoa com o link"):
        origens.trazer("m", ["https://drive.google.com/drive/folders/abc"])
    assert referencias(dados) == []


def test_drive_arquivo_que_nao_e_pdf_nem_imagem(dados, drive):
    drive["arquivo"] = ("apresentacao.pptx", b"PK\x03\x04" + b"\0" * 50)
    with pytest.raises(ErroReferencia) as e:
        origens.trazer("m", ["https://docs.google.com/presentation/d/xyz/edit"])
    assert "PDF" in str(e.value) and "apresentacao.pptx" in str(e.value)
    assert drive["listados"] == [] and referencias(dados) == []


def test_drive_confere_o_conteudo_e_nao_a_extensao(dados, drive):
    drive["pasta"] = [("a", "a.png", jpg()), ("b", "b.jpg", b"<html>nao sou imagem</html>")]
    with pytest.raises(ErroReferencia, match="b.jpg"):
        origens.trazer("m", ["https://drive.google.com/drive/folders/abc"])
    assert referencias(dados) == []
    drive["pasta"] = [("a", "a.png", jpg())]                 # jpg com nome de png entra como jpg
    r = origens.trazer("m", ["https://drive.google.com/drive/folders/abc"])
    assert r["guardado"]["paginas"] == 1 and origem_json(r["guardado"])["arquivos"][0]["nome"] == "a.png"


# ---------------------------------------------------------------- endereço direto

def test_arquivo_direto_vai_pra_referencias_da_marca(dados, servidor):
    servidor.rotas["/a.jpg"] = (200, {"Content-Type": "image/jpeg"}, jpg())
    servidor.rotas["/b.pdf"] = (200, {}, pdf(3))
    r = origens.trazer("Loja Verde", [servidor.url("/a.jpg"), servidor.url("/b.pdf")], rotulo="feed")
    info = r["guardado"]
    assert info["pasta"] == os.path.join(dados, "marcas", "loja-verde", "referencias", "feed")
    assert info["paginas"] == 4 and r["pendentes"] == []
    assert [o["tipo"] for o in r["origens"]] == ["arquivo_direto", "arquivo_direto"]
    assert origem_json(info)["arquivos"] == [{"nome": servidor.url("/a.jpg"), "paginas": [1, 1]},
                                             {"nome": servidor.url("/b.pdf"), "paginas": [2, 4]}]
    assert referencias(dados, "loja-verde") == ["feed"]


def test_pagina_sem_imagem_vira_pendente(dados, servidor):
    servidor.rotas["/post"] = (200, {"Content-Type": "text/html"}, b"<html><body>oi</body></html>")
    r = origens.trazer("m", [servidor.url("/post")])
    assert r["guardado"] is None
    assert r["pendentes"] == [{"origem": servidor.url("/post"), "tipo": "pagina", "frase": origens.PASSES["pagina"]}]
    assert referencias(dados) == []


def test_site_que_fecha_vira_pendente(dados, servidor):
    servidor.rotas["/robots.txt"] = (200, {}, b"User-agent: *\nDisallow: /\n")
    r = origens.trazer("m", [servidor.url("/a.jpg")])
    assert r["guardado"] is None and r["pendentes"][0]["tipo"] == "pagina"
    assert servidor.caminhos() == ["/robots.txt"]


def test_instagram_canva_e_pasta_do_pinterest_nao_fazem_pedido(dados, sem_rede, drive):
    links = ["https://www.instagram.com/p/ABC123/", "https://www.instagram.com/suamarca/",
             "https://scontent.cdninstagram.com/v/a.jpg", "https://www.canva.com/design/DAAAAAAAAAA/view",
             "https://www.pinterest.com/suamarca/ideias/"]
    r = origens.trazer("m", links)
    assert r["guardado"] is None
    assert [(p["origem"], p["tipo"]) for p in r["pendentes"]] == [
        (links[0], "instagram_post"), (links[1], "instagram_perfil"), (links[2], "instagram_midia"),
        (links[3], "canva"), (links[4], "pinterest_pasta")]
    for p in r["pendentes"]:
        assert p["frase"] == origens.PASSES[p["tipo"]]
    assert "PDF" in origens.PASSES["canva"] and "login" in origens.PASSES["instagram_post"]
    assert drive["baixados"] == [] and drive["listados"] == [] and referencias(dados) == []


def test_redirecionamento_pro_instagram_para_sem_pedido(dados, servidor):
    servidor.rotas["/curto"] = (302, {"Location": "https://www.instagram.com/p/ABC123/"}, b"")
    r = origens.trazer("m", [servidor.url("/curto")])
    assert r["guardado"] is None
    assert r["pendentes"] == [{"origem": servidor.url("/curto"), "tipo": "instagram_post",
                               "frase": origens.PASSES["instagram_post"]}]
    assert servidor.caminhos() == ["/robots.txt", "/curto"]


def test_redirecionamento_pro_drive_segue_pelo_drive(dados, servidor, drive):
    servidor.rotas["/curto"] = (301, {"Location": "https://drive.google.com/file/d/xyz/view"}, b"")
    r = origens.trazer("m", [servidor.url("/curto")])
    assert drive["baixados"] == ["https://drive.google.com/file/d/xyz/view"]
    assert r["origens"][0]["tipo"] == "drive_arquivo" and r["guardado"]["paginas"] == 1
    assert origem_json(r["guardado"])["de"] == [servidor.url("/curto")]


def test_mistura_guarda_o_que_deu_e_lista_o_pendente(dados, servidor, tmp_path):
    servidor.rotas["/a.png"] = (200, {}, png())
    local = tmp_path / "print.png"
    local.write_bytes(png((5, 5, 5)))
    r = origens.trazer("m", [str(local), "https://www.instagram.com/p/ABC123/", servidor.url("/a.png")])
    assert r["guardado"]["paginas"] == 2
    assert [p["tipo"] for p in r["pendentes"]] == ["instagram_post"]
    assert [o["tipo"] for o in r["origens"]] == ["local", "instagram_post", "arquivo_direto"]
    o = origem_json(r["guardado"])
    assert o["de"] == ["print.png", servidor.url("/a.png")]
    assert [a["nome"] for a in o["arquivos"]] == ["print.png", servidor.url("/a.png")]


def test_de_troca_as_origens_no_origem_json(dados, tmp_path):
    pasta = tmp_path / "prints"
    pasta.mkdir()
    (pasta / "01.png").write_bytes(png())
    (pasta / "02.png").write_bytes(png((1, 1, 1)))
    r = origens.trazer("m", [str(pasta)], rotulo="post-1", de="https://www.instagram.com/p/ABC123/")
    o = origem_json(r["guardado"])
    assert o["de"] == ["https://www.instagram.com/p/ABC123/"]
    assert o["arquivos"] == [{"nome": "01.png", "paginas": [1, 1]}, {"nome": "02.png", "paginas": [2, 2]}]


def test_erro_no_meio_nao_deixa_resto(dados, servidor, tmp_path):
    servidor.rotas["/a.png"] = (200, {}, png())
    with pytest.raises(ErroReferencia, match="404"):
        origens.trazer("m", [servidor.url("/a.png"), servidor.url("/sumiu.png")])
    assert referencias(dados) == []
    (tmp_path / "x.txt").write_text("oi")
    with pytest.raises(ErroReferencia, match="x.txt"):         # o guardar recusa depois de baixar: some igual
        origens.trazer("m", [servidor.url("/a.png"), str(tmp_path / "x.txt")])
    assert referencias(dados) == []


def test_limite_de_quantidade(dados, servidor, drive, monkeypatch):
    monkeypatch.setattr(origens, "LIMITE_ARQUIVOS", 2)
    for n in "abc":
        servidor.rotas["/%s.png" % n] = (200, {}, png())
    with pytest.raises(ErroReferencia, match="limite é 2"):
        origens.trazer("m", [servidor.url("/%s.png" % n) for n in "abc"])
    assert "/c.png" not in servidor.caminhos() and referencias(dados) == []
    drive["pasta"] = [(n, "%s.png" % n, png()) for n in "xyz"]
    with pytest.raises(ErroReferencia, match="limite é 2"):
        origens.trazer("m", ["https://drive.google.com/drive/folders/abc"])
    assert drive["baixados"] == [] and referencias(dados) == []


def test_referencias_que_e_atalho_pra_fora_e_recusada(dados, servidor, tmp_path):
    fora = tmp_path / "fora"
    fora.mkdir()
    os.makedirs(os.path.join(dados, "marcas", "m"))
    os.symlink(str(fora), os.path.join(dados, "marcas", "m", "referencias"))
    servidor.rotas["/a.png"] = (200, {}, png())
    with pytest.raises(ErroReferencia, match="atalho"):
        origens.trazer("m", [servidor.url("/a.png")])
    assert os.listdir(str(fora)) == [] and servidor.pedidos == []


def test_rotulo_invalido_e_erro_antes_de_baixar(dados, servidor):
    servidor.rotas["/a.png"] = (200, {}, png())
    with pytest.raises(ErroReferencia, match="rótulo"):
        origens.trazer("m", [servidor.url("/a.png")], rotulo="Post 1")
    assert servidor.pedidos == []


# ---------------------------------------------------------------- linha de comando

def test_cli_trazer_sai_com_0_4_e_2(dados, servidor, capsys):
    servidor.rotas["/a.png"] = (200, {}, png())
    assert cli.main(["referencia", "trazer", "m", servidor.url("/a.png")]) == 0
    saida = capsys.readouterr()
    assert saida.out.splitlines()[0].endswith("folha_001-001.jpg") and "páginas: 1" in saida.out
    assert saida.err == ""

    insta = "https://www.instagram.com/p/ABC123/"
    assert cli.main(["referencia", "trazer", "m", servidor.url("/a.png"), insta, "--rotulo", "post-1"]) == 4
    saida = capsys.readouterr()
    assert "folha_001-001.jpg" in saida.out
    assert saida.err.strip() == "%s: %s" % (insta, origens.PASSES["instagram_post"])

    assert cli.main(["referencia", "trazer", "m", insta]) == 4
    saida = capsys.readouterr()
    assert saida.out == "" and saida.err.startswith(insta + ": post do Instagram")

    assert cli.main(["referencia", "trazer", "m", "ftp://exemplo.com/a.jpg"]) == 2
    saida = capsys.readouterr()
    assert "http" in saida.err and saida.out == ""

    assert cli.main(["referencia", "listar", "m"]) == 0
    linhas = capsys.readouterr().out.splitlines()
    assert linhas == ["post-1: 1 páginas, só imagem, de %s" % servidor.url("/a.png"),
                      "ref-1: 1 páginas, só imagem, de %s" % servidor.url("/a.png")]


def test_cli_trazer_json(dados, servidor, capsys):
    servidor.rotas["/a.png"] = (200, {}, png())
    insta = "https://www.instagram.com/p/ABC123/"
    assert cli.main(["referencia", "trazer", "m", servidor.url("/a.png"), insta, "--json"]) == 4
    saida = capsys.readouterr()
    d = json.loads(saida.out)
    assert d["guardado"]["paginas"] == 1 and d["pendentes"][0]["tipo"] == "instagram_post"
    assert [o["tipo"] for o in d["origens"]] == ["arquivo_direto", "instagram_post"]
    assert saida.err.startswith(insta + ": ")


def test_cli_trazer_paginas_e_de(dados, tmp_path, capsys):
    arquivo = tmp_path / "a.pdf"
    arquivo.write_bytes(pdf(4))
    assert cli.main(["referencia", "trazer", "m", str(arquivo), "--paginas", "2-3", "--de",
                     "https://www.canva.com/design/DAAAAAAAAAA/view"]) == 0
    capsys.readouterr()
    info = referencia.listar("m")[0]
    assert info["paginas"] == 2 and info["de"] == ["https://www.canva.com/design/DAAAAAAAAAA/view"]


# ---------------------------------------------------------------- página pela imagem dos metadados

def html_com(cabeca):
    return ("<!doctype html><html><head>%s</head><body>post</body></html>" % cabeca).encode()


def test_pagina_com_og_image_guarda_a_imagem(dados, servidor):
    servidor.rotas["/post/1"] = (200, {"Content-Type": "text/html; charset=utf-8"},
                                 html_com('<meta property="og:image" content="/img/capa.png">'))
    servidor.rotas["/img/capa.png"] = (200, {"Content-Type": "image/png"}, png())
    r = origens.trazer("m", [servidor.url("/post/1")], rotulo="pagina")
    assert r["pendentes"] == [] and r["guardado"]["paginas"] == 1
    assert r["origens"] == [{"origem": servidor.url("/post/1"), "tipo": "pagina",
                             "arquivos": [servidor.url("/post/1")]}]
    assert servidor.caminhos() == ["/robots.txt", "/post/1", "/img/capa.png"]
    assert referencias(dados) == ["pagina"]


def test_arquivo_direto_que_e_pagina_tambem_le_os_metadados(dados, servidor):
    servidor.rotas["/a.jpg"] = (200, {"Content-Type": "text/html"},
                                html_com('<meta name="twitter:image" content="/de-verdade.jpg">'))
    servidor.rotas["/de-verdade.jpg"] = (200, {}, jpg())
    r = origens.trazer("m", [servidor.url("/a.jpg")])
    assert r["pendentes"] == [] and r["guardado"]["paginas"] == 1


def test_pagina_sem_metadado_vira_pendente(dados, servidor):
    servidor.rotas["/post"] = (200, {"Content-Type": "text/html"},
                               html_com('<meta property="og:title" content="oi">'
                                        '<meta property="og:image" content="javascript:alert(1)">'))
    r = origens.trazer("m", [servidor.url("/post")])
    assert r["guardado"] is None
    assert r["pendentes"] == [{"origem": servidor.url("/post"), "tipo": "pagina", "frase": origens.PASSES["pagina"]}]
    assert servidor.caminhos() == ["/robots.txt", "/post"] and referencias(dados) == []


def test_pagina_fechada_pelo_robots_vira_pendente(dados, servidor):
    servidor.rotas["/robots.txt"] = (200, {}, b"User-agent: carrossel-maravi\nDisallow: /posts/\n")
    servidor.rotas["/posts/1"] = (200, {"Content-Type": "text/html"},
                                  html_com('<meta property="og:image" content="/a.png">'))
    r = origens.trazer("m", [servidor.url("/posts/1")])
    assert r["guardado"] is None and r["pendentes"][0]["tipo"] == "pagina"
    assert servidor.caminhos() == ["/robots.txt"]


def test_og_image_em_site_fechado_vira_pendente(dados, servidor):
    servidor.rotas["/robots.txt"] = (200, {}, b"User-agent: *\nDisallow: /fechado/\n")
    servidor.rotas["/post"] = (200, {"Content-Type": "text/html"},
                               html_com('<meta property="og:image" content="/fechado/a.png">'))
    servidor.rotas["/fechado/a.png"] = (200, {}, png())
    r = origens.trazer("m", [servidor.url("/post")])
    assert r["guardado"] is None
    assert r["pendentes"] == [{"origem": servidor.url("/post"), "tipo": "pagina", "frase": origens.PASSES["pagina"]}]
    assert servidor.caminhos() == ["/robots.txt", "/post"] and referencias(dados) == []


@pytest.mark.parametrize("problema", ["404", "quebrada", "html"])
def test_og_image_que_nao_vem_vira_pendente(dados, servidor, problema):
    servidor.rotas["/post"] = (200, {"Content-Type": "text/html"},
                               html_com('<meta property="og:image" content="/capa">'))
    if problema == "quebrada":
        servidor.rotas["/capa"] = (200, {}, png()[:40])
    elif problema == "html":   # a imagem é outra página: não segue os metadados dela
        servidor.rotas["/capa"] = (200, {"Content-Type": "text/html"},
                                   html_com('<meta property="og:image" content="/outra.png">'))
        servidor.rotas["/outra.png"] = (200, {}, png())
    r = origens.trazer("m", [servidor.url("/post")])
    assert r["guardado"] is None and [p["tipo"] for p in r["pendentes"]] == ["pagina"]
    assert "/outra.png" not in servidor.caminhos() and referencias(dados) == []


def test_og_image_que_aponta_pro_instagram_nao_e_pedida(dados, servidor):
    servidor.rotas["/post"] = (200, {"Content-Type": "text/html"},
                               html_com('<meta property="og:image" content="https://scontent.cdninstagram.com/v/a.jpg">'))
    servidor.rotas["/redireciona"] = (200, {"Content-Type": "text/html"},
                                      html_com('<meta property="og:image" content="/pula">'))
    servidor.rotas["/pula"] = (302, {"Location": "https://www.instagram.com/p/ABC123/"}, b"")
    r = origens.trazer("m", [servidor.url("/post"), servidor.url("/redireciona")])
    assert r["guardado"] is None and [p["tipo"] for p in r["pendentes"]] == ["pagina", "pagina"]
    assert servidor.caminhos() == ["/robots.txt", "/post", "/redireciona", "/pula"]


def test_pin_tenta_como_pagina_e_usa_a_frase_do_pinterest(dados, monkeypatch):
    perguntados = []

    def robots_fecha(url, pode=None):
        perguntados.append(url)
        return False

    def proibido(*a, **k):
        pytest.fail("fez pedido de rede: %r" % (a,))
    monkeypatch.setattr(rede, "PERMITIR_HOST_INTERNO", True)   # não resolve o nome do site
    monkeypatch.setattr(rede, "permitido", robots_fecha)
    monkeypatch.setattr(rede, "_abrir", proibido)
    pin = "https://www.pinterest.com/pin/123456/"
    r = origens.trazer("m", [pin])
    assert perguntados == [pin]
    assert r["guardado"] is None
    assert r["pendentes"] == [{"origem": pin, "tipo": "pinterest_pin", "frase": origens.PASSES["pinterest_pin"]}]
    assert "Pinterest" in origens.PASSES["pinterest_pin"]


def test_origem_json_guarda_a_pagina(dados, servidor):
    servidor.rotas["/post"] = (200, {"Content-Type": "text/html"},
                               html_com('<meta property="og:image" content="/c.png">'))
    servidor.rotas["/c.png"] = (200, {}, png())
    r = origens.trazer("m", [servidor.url("/post")])
    o = origem_json(r["guardado"])
    assert o["de"] == [servidor.url("/post")]
    assert o["arquivos"] == [{"nome": servidor.url("/post"), "paginas": [1, 1]}]
    assert servidor.url("/c.png") not in json.dumps(o)


def test_robots_da_pagina_que_redireciona_pro_instagram_vira_pendente(dados, servidor, monkeypatch):
    real = rede._abrir

    def abrir(url):
        if rede._site(url)[1] != "127.0.0.1":
            pytest.fail("pediu %s" % url)
        return real(url)
    monkeypatch.setattr(rede, "_abrir", abrir)
    servidor.rotas["/robots.txt"] = (302, {"Location": "https://www.instagram.com/robots.txt"}, b"")
    servidor.rotas["/post"] = (200, {"Content-Type": "text/html"}, html_com(""))
    r = origens.trazer("m", [servidor.url("/post")])
    assert r["guardado"] is None and [p["tipo"] for p in r["pendentes"]] == ["pagina"]
    assert servidor.caminhos() == ["/robots.txt"]


def test_origem_local_guarda_so_o_nome(dados, tmp_path):
    pasta = tmp_path / "prints"
    pasta.mkdir()
    (pasta / "01.png").write_bytes(png())
    solto = tmp_path / "solto.png"
    solto.write_bytes(png((1, 1, 1)))
    r = origens.trazer("m", [str(pasta) + os.sep, str(solto)])
    o = origem_json(r["guardado"])
    assert o["de"] == ["prints", "solto.png"]
    assert str(tmp_path) not in json.dumps(o)


# ---------------------------------------------------------------- prints do navegador: --recortar

def prints(pasta, quantos=2):
    """Prints falsos de celular, um claro e um escuro, com post 4:5 de cor lisa: (pasta, [cores dos posts])."""
    from test_quadro import tela
    pasta.mkdir()
    cores = [(217, 164, 65), (40, 90, 160), (190, 60, 60)][:quantos]
    for i, cor in enumerate(cores, 1):
        interface = (255, 255, 255) if i % 2 else (0, 0, 0)
        tela(interface, cor, (1170, 2532), (0, 420, 1170, 1462)).save(str(pasta / ("%02d.png" % i)))
    return str(pasta), cores


def _dominante(caminho):
    with Image.open(caminho) as im:
        return tuple(int(v) for v in im.convert("RGB").resize((1, 1), Image.BOX).getpixel((0, 0)))


def test_trazer_com_recortar_guarda_so_o_quadro(dados, tmp_path):
    pasta, cores = prints(tmp_path / "prints")
    r = origens.trazer("m", [pasta], rotulo="post-1", de="https://www.instagram.com/p/ABC123/", recortar="auto")
    info = r["guardado"]
    assert info["paginas"] == 2
    assert [x["como"] for x in r["recortes"]] == ["achado", "achado"]
    assert [x["origem"] for x in r["recortes"]] == ["01.png", "02.png"]
    for n, cor in enumerate(cores, 1):
        pagina = os.path.join(info["pasta"], "paginas", "p%03d.jpg" % n)
        with Image.open(pagina) as im:
            assert abs(im.size[0] / im.size[1] - 0.8) < 0.01, im.size
        # a página é quase toda o post: o retângulo escuro do título puxa um pouco a média
        assert max(abs(a - b) for a, b in zip(_dominante(pagina), cor)) < 40
    o = origem_json(info)
    assert o["de"] == ["https://www.instagram.com/p/ABC123/"]
    assert [a["nome"] for a in o["arquivos"]] == ["01.png", "02.png"]
    assert [n for n in os.listdir(os.path.join(dados, "marcas", "m", "referencias")) if n.startswith(".")] == []


def test_recortar_com_pdf_e_erro(dados, tmp_path):
    pasta, _ = prints(tmp_path / "prints", 1)
    arquivo = tmp_path / "a.pdf"
    arquivo.write_bytes(pdf(2))
    with pytest.raises(ErroReferencia, match="PDF"):
        origens.trazer("m", [pasta, str(arquivo)], recortar="auto")
    assert referencias(dados) == []


def test_recortar_que_nao_acha_o_quadro_e_erro_sem_resto(dados, tmp_path):
    from test_quadro import tela
    pasta, _ = prints(tmp_path / "prints", 1)
    tela((255, 255, 255), (255, 255, 255), (1170, 2532), (0, 420, 1170, 1462)).save(os.path.join(pasta, "02.png"))
    with pytest.raises(ErroReferencia) as e:
        origens.trazer("m", [pasta], recortar="auto")
    assert "02.png" in str(e.value) and "--caixa" in str(e.value)
    assert referencias(dados) == []


def test_recortar_vale_pro_que_veio_de_link(dados, servidor):
    from test_quadro import tela
    b = io.BytesIO()
    tela((255, 255, 255), (217, 164, 65), (1170, 2532), (0, 420, 1170, 1462)).save(b, "PNG")
    servidor.rotas["/print.png"] = (200, {}, b.getvalue())
    r = origens.trazer("m", [servidor.url("/print.png")], recortar="auto")
    assert r["recortes"][0]["origem"] == servidor.url("/print.png")
    assert origem_json(r["guardado"])["arquivos"][0]["nome"] == servidor.url("/print.png")


def test_proporcao_sem_recortar_e_erro(dados, tmp_path):
    pasta, _ = prints(tmp_path / "prints", 1)
    with pytest.raises(ErroReferencia, match="--recortar"):
        origens.trazer("m", [pasta], proporcao="4:5")


def test_cli_caixa_implica_recortar(dados, tmp_path, capsys):
    pasta, _ = prints(tmp_path / "prints", 1)
    assert cli.main(["referencia", "trazer", "m", pasta, "--caixa", "0,0.1659,1,0.5774"]) == 0
    saida = capsys.readouterr()
    assert "01.png: caixa dada, 4:5" in saida.out
    with Image.open(os.path.join(dados, "marcas", "m", "referencias", "ref-1", "paginas", "p001.jpg")) as im:
        assert abs(im.size[0] / im.size[1] - 0.8) < 0.01
    assert cli.main(["referencia", "trazer", "m", pasta, "--recortar", "--proporcao", "4:5", "--rotulo", "post-1"]) == 0
    assert "01.png: quadro achado, 4:5" in capsys.readouterr().out
    assert cli.main(["referencia", "trazer", "m", pasta, "--caixa", "0,0,2,1"]) == 2
    assert "--caixa" in capsys.readouterr().err


def test_frases_citam_o_recortar():
    for tipo in ("pagina", "pinterest_pin", "pinterest_pasta", "instagram_post", "instagram_perfil",
                 "instagram_midia"):
        assert "--recortar" in origens.PASSES[tipo], tipo
    assert "Pelo navegador da pessoa" in origens.PASSES["instagram_post"]
    assert "--de <link>" in origens.PASSES["instagram_post"]


def test_cli_recorte_duvidoso_sai_com_2_sem_resto(dados, tmp_path, capsys):
    """O print com legenda e o post seguinte no pé: código 2 pedindo a caixa, nunca 0 com a caixa errada."""
    from test_quadro import _post_legenda_e_bloco
    pasta = tmp_path / "prints"
    pasta.mkdir()
    _post_legenda_e_bloco((255, 255, 255), 600, True).save(str(pasta / "01.png"))
    assert cli.main(["referencia", "trazer", "m", str(pasta), "--recortar"]) == 2
    saida = capsys.readouterr()
    assert "01.png" in saida.err and "--caixa=" in saida.err and saida.out == ""
    assert referencias(dados) == []
    # caixa com número negativo, escrita com `=`, chega ao motor e é recusada com a frase da caixa
    assert cli.main(["referencia", "trazer", "m", str(pasta), "--caixa=-0.1,0,0.5,0.5"]) == 2
    assert "x,y,largura,altura" in capsys.readouterr().err
    # e a caixa certa resolve
    assert cli.main(["referencia", "trazer", "m", str(pasta), "--caixa=0.1838,0.1377,0.6316,0.3898"]) == 0
    assert "caixa dada, 3:4" in capsys.readouterr().out
