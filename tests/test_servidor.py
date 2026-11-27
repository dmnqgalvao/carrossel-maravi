"""O servidor da tela, sem navegador: endereço, Host, CSP, o que ele serve e o que ele recusa."""

import os
import re

import pytest

from ajuda_sistema import WINDOWS, grupo_novo, pedir_pra_fechar
from ajuda_tela import cards_de_exemplo, criar_fotos, pedido, resposta
from motor import cli, projeto
from motor.servidor import CSP, Servidor


@pytest.fixture
def prj(tmp_path, dados):
    pasta = os.path.join(str(tmp_path), "prj")
    os.makedirs(os.path.join(pasta, "fotos"))
    cards = cards_de_exemplo()
    criar_fotos(pasta, cards)
    projeto.gravar(pasta, {"versao": 1, "nome": "teste", "marca": {}, "cards": cards})
    return pasta


@pytest.fixture
def srv(prj):
    s = Servidor(prj, conferir=False).iniciar()
    yield s
    s.parar()


def test_escuta_so_em_127(srv):
    assert srv.http.server_address[0] == "127.0.0.1"
    assert srv.url == "http://127.0.0.1:%d/" % srv.porta
    assert srv.endereco == srv.url + "#s=" + srv.segredo
    assert len(srv.segredo) >= 40


def test_porta_livre_cada_um_a_sua(prj):
    a, b = Servidor(prj, conferir=False).iniciar(), Servidor(prj, conferir=False).iniciar()
    try:
        assert a.porta and b.porta and a.porta != b.porta
        assert a.segredo != b.segredo
        assert pedido(a, "GET", "/api/versao")[0] == 200 and pedido(b, "GET", "/api/versao")[0] == 200
    finally:
        a.parar()
        b.parar()


@pytest.mark.parametrize("host", ["exemplo.com", "localhost:{porta}", "127.0.0.1:1"])
def test_host_trocado_e_recusado(srv, host):
    for rota in ("/", "/api/projeto", "/api/versao", "/p/fotos/azul.jpg", "/app/card.js"):
        status, dados = pedido(srv, "GET", rota, cabecalhos={"Host": host.format(porta=srv.porta)})
        assert (status, dados.get("erro")) == (403, "host"), rota


def test_pagina_tem_csp_sem_internet(srv):
    status, cab, corpo = resposta(srv, "/")
    assert status == 200 and b"card.js" in corpo
    csp = cab["content-security-policy"]
    assert csp == CSP
    assert "default-src 'none'" in csp and "connect-src 'self'" in csp
    assert not re.search(r"https?:|\*", csp)
    assert cab["x-frame-options"] == "DENY"
    assert cab["x-content-type-options"] == "nosniff"


def test_api_projeto_traz_marca_completa_e_versao(srv, prj):
    status, dados = pedido(srv, "GET", "/api/projeto")
    assert status == 200
    assert dados["versao"] == projeto.versao(prj)
    m = dados["projeto"]["marca"]
    assert m["cores"]["acento"] and m["fontes"]["grita"]["familia"] and m["margem"]
    assert [c["id"] for c in dados["projeto"]["cards"]] == ["c1", "c2", "c3"]
    assert dados["falta_fonte"] == []
    assert dados["guias"] == {"c1": {"margens": [108] * 4, "assinatura": None},
                              "c2": {"margens": [108] * 4, "assinatura": None},
                              "c3": {"margens": [108] * 4, "assinatura": 1136}}
    assert "@font-face" in dados["css_fontes"]
    _, cab, _ = resposta(srv, "/api/projeto")
    assert cab["cache-control"] == "no-store" and cab["referrer-policy"] == "no-referrer"


def test_api_projeto_traz_a_faixa_de_peso_de_cada_voz(srv):
    fontes_ = pedido(srv, "GET", "/api/projeto")[1]["fontes"]
    assert fontes_["grita"] == {"familia": "Bricolage Grotesque", "peso_min": 200, "peso_max": 800, "italico": False}
    assert fontes_["conversa"] == {"familia": "DM Sans", "peso_min": 100, "peso_max": 1000, "italico": True}
    assert "extra" not in fontes_


def test_fonte_so_do_sistema_vai_de_100_a_900(srv, monkeypatch):
    from motor import fontes as _fontes
    monkeypatch.setattr(_fontes, "achar", lambda familia: [
        {"arquivo": "/x.ttf", "peso_min": 400, "peso_max": 400, "italico": False, "sistema": True}])
    f = pedido(srv, "GET", "/api/projeto")[1]["fontes"]["grita"]
    assert (f["peso_min"], f["peso_max"]) == (100, 900)


def test_versao_muda_quando_o_arquivo_muda(srv, prj):
    v1 = pedido(srv, "GET", "/api/versao")[1]["versao"]
    assert pedido(srv, "GET", "/api/versao")[1]["versao"] == v1      # ninguém gravou: igual
    projeto.mudar_card(prj, "c2", {"fundo": {"tipo": "cor", "cor": "#00ff00"}})
    _, dados = pedido(srv, "GET", "/api/versao")
    assert dados["versao"] != v1
    # sem conferidor (conferir=False) o campo diz que não há resultado nem rodada
    assert dados["conferir"] == {"versao": None, "rodando": False} and dados["tarefa"] is None


def test_versao_igual_a_do_projeto(srv, prj):
    assert pedido(srv, "GET", "/api/versao")[1]["versao"] == projeto.versao(prj)


def test_foto_do_projeto_e_servida(srv, prj):
    status, cab, corpo = resposta(srv, "/p/fotos/azul.jpg")
    with open(os.path.join(prj, "fotos", "azul.jpg"), "rb") as f:
        assert (status, corpo) == (200, f.read())
    assert cab["content-type"] == "image/jpeg"
    assert cab["cache-control"] == "no-cache" and cab["etag"]
    status, _, corpo = resposta(srv, "/p/fotos/azul.jpg", {"If-None-Match": cab["etag"]})
    assert (status, corpo) == (304, b"")


def test_so_imagem_e_servida(srv, prj):
    os.makedirs(os.path.join(prj, "fotos", ".analise"))
    for nome in ("x.jpg.json", "x.jpg.recorte.png"):
        with open(os.path.join(prj, "fotos", ".analise", nome), "wb") as f:
            f.write(b"\x89PNG qualquer")
    with open(os.path.join(prj, "fotos", ".escondida.jpg"), "wb") as f:
        f.write(b"\xff\xd8\xff")
    for rota in ("/p/projeto.json", "/p/fotos/.analise/x.jpg.json", "/p/fotos/.escondida.jpg", "/app/render.html",
                 "/app/tela.html", "/p/", "/nada"):
        assert resposta(srv, rota)[0] == 404, rota
    assert resposta(srv, "/p/fotos/.analise/x.jpg.recorte.png")[0] == 200   # o recorte da foto passa


@pytest.mark.parametrize("rota", ["/p/../projeto.json", "/p/%2e%2e/%2e%2e/x.jpg", "/p/fotos/..%2f..%2fx.jpg",
                                  "/app/../motor/cli.py", "/app/%2e%2e/motor/cli.py", "/p/fotos//azul.jpg"])
def test_caminho_pra_fora_e_recusado(srv, prj, rota):
    with open(os.path.join(os.path.dirname(prj), "x.jpg"), "wb") as f:
        f.write(b"\xff\xd8\xff fora")
    status, _, corpo = resposta(srv, rota)
    assert status == 404 and b"fora" not in corpo and b"import" not in corpo


def test_atalho_pra_fora_e_recusado(srv, prj, tmp_path):
    fora = os.path.join(str(tmp_path), "fora.jpg")
    with open(fora, "wb") as f:
        f.write(b"\xff\xd8\xff segredo")
    os.symlink(fora, os.path.join(prj, "fotos", "a.jpg"))
    status, _, corpo = resposta(srv, "/p/fotos/a.jpg")
    assert status == 404 and b"segredo" not in corpo


@pytest.mark.parametrize("atalho, alvo", [("fotos/pj.png", "projeto.json"),
                                           ("fotos/oculto.png", "fotos/.analise/outro.json"),
                                           ("fotos/escondida.jpg", "fotos/.escondida.jpg")])
def test_atalho_pra_arquivo_do_projeto_que_nao_se_mostra(srv, prj, atalho, alvo):
    """As regras de extensão e de arquivo escondido valem pro arquivo de verdade, não só pro nome do atalho."""
    destino = os.path.join(prj, alvo)
    os.makedirs(os.path.dirname(destino), exist_ok=True)
    if not os.path.exists(destino):
        with open(destino, "w") as f:
            f.write('{"segredo": 1}')
    os.symlink(destino, os.path.join(prj, atalho))
    status, _, corpo = resposta(srv, "/p/" + atalho)
    assert status == 404 and b"segredo" not in corpo and b"cards" not in corpo


def test_atalho_pra_imagem_do_projeto_e_servido(srv, prj):
    os.symlink(os.path.join(prj, "fotos", "azul.jpg"), os.path.join(prj, "fotos", "outra.jpg"))
    assert resposta(srv, "/p/fotos/outra.jpg")[0] == 200


def test_svg_vai_com_sandbox(srv, prj):
    with open(os.path.join(prj, "fotos", "d.svg"), "w") as f:
        f.write('<svg xmlns="http://www.w3.org/2000/svg"><script>alert(1)</script></svg>')
    status, cab, _ = resposta(srv, "/p/fotos/d.svg")
    assert status == 200 and cab["content-type"] == "image/svg+xml"
    assert "sandbox" in cab["content-security-policy"] and "default-src 'none'" in cab["content-security-policy"]


def test_fonte_da_marca_pelo_indice(srv):
    _, dados = pedido(srv, "GET", "/api/projeto")
    urls = re.findall(r'url\("([^"]+)"\)', dados["css_fontes"])
    assert urls and all(re.match(r"^/fontes/\d+/[^/]+$", u) for u in urls)
    status, cab, corpo = resposta(srv, urls[0])
    assert status == 200 and cab["content-type"].startswith("font/") and len(corpo) > 1000
    n, nome = urls[0].split("/")[2:]
    assert resposta(srv, "/fontes/999/%s" % nome)[0] == 404
    assert resposta(srv, "/fontes/%s/outra.ttf" % n)[0] == 404
    assert resposta(srv, "/fontes/%s/..%%2f%s" % (n, nome))[0] == 404


def test_sem_cors(srv):
    rotas = [("GET", "/"), ("GET", "/api/projeto"), ("GET", "/api/versao"), ("GET", "/p/fotos/azul.jpg"),
             ("GET", "/app/card.js"), ("GET", "/nada"), ("OPTIONS", "/api/projeto"), ("PUT", "/api/projeto"),
             ("POST", "/api/fotos")]
    for metodo, rota in rotas:
        _, cab, _ = resposta(srv, rota, {"Origin": "https://exemplo.com",
                                         "Access-Control-Request-Method": "PUT"}, metodo=metodo)
        assert not [k for k in cab if k.startswith("access-control-")], (metodo, rota)


def test_projeto_quebrado_vira_500_com_frase(srv, prj):
    with open(os.path.join(prj, projeto.ARQUIVO), "w") as f:
        f.write("{ quebrado")
    status, dados = pedido(srv, "GET", "/api/projeto")
    assert status == 500 and dados["erro"] == "projeto" and "quebrado" in dados["msg"]
    assert pedido(srv, "GET", "/api/versao")[0] == 200


def test_cli_servir_projeto_que_nao_existe_sai_com_2(tmp_path, capsys):
    assert cli.main(["servir", str(tmp_path / "nao-existe"), "--sem-abrir"]) == 2
    assert "não é a pasta de um projeto" in capsys.readouterr().err



# ---------------------------------------------------------------- o segredo não passa pela linha de comando

class _Para(Exception):
    pass


def test_servir_abre_um_arquivo_e_o_segredo_nao_vai_no_argv(prj, monkeypatch, capsys):
    from motor import servidor
    chamadas, vistos = [], {}

    def run(argv, **kw):
        chamadas.append(list(argv))
        alvo = argv[-1]
        st = os.stat(alvo)
        vistos.update(modo=st.st_mode & 0o777, pasta=os.stat(os.path.dirname(alvo)).st_mode & 0o777,
                      conteudo=open(alvo, encoding="utf-8").read(), alvo=alvo)

        class R:
            returncode = 0
        return R()

    def esperar():
        raise KeyboardInterrupt

    monkeypatch.setattr(servidor.sys, "platform", "darwin")
    monkeypatch.setattr(servidor.subprocess, "run", run)
    original = servidor.Servidor     # sem o conferidor: no Windows o parar dele chamaria o taskkill pelo mesmo run
    monkeypatch.setattr(servidor, "Servidor", lambda pasta, porta=0: original(pasta, porta=porta, conferir=False))
    monkeypatch.setattr(servidor, "_esperar", esperar)
    monkeypatch.setattr(servidor.webbrowser, "open", lambda *a, **k: (_ for _ in ()).throw(_Para()))
    servidor.servir(prj)
    saida = capsys.readouterr().out
    segredo = re.search(r"#s=(\S+)", saida).group(1)          # a linha do terminal continua com o endereço
    assert len(chamadas) == 1 and chamadas[0][:2] == ["open", "-a"]
    assert not any(segredo in parte for parte in chamadas[0])
    assert vistos["alvo"].endswith(".html")
    if not WINDOWS:   # no Windows a permissão é a da pasta temporária da pessoa, que já é só dela
        assert vistos["modo"] == 0o600 and vistos["pasta"] == 0o700
    assert segredo in vistos["conteudo"] and "location.replace" in vistos["conteudo"]
    assert not os.path.exists(vistos["alvo"]) and not os.path.exists(os.path.dirname(vistos["alvo"]))   # apagado


def test_pagina_de_entrada_escapa_o_endereco():
    from motor.servidor import pagina_de_entrada
    import shutil
    caminho, pasta = pagina_de_entrada('http://127.0.0.1:1/#s=a"<b>')
    try:
        conteudo = open(caminho, encoding="utf-8").read()
        assert '"<b>' not in conteudo.split("<script>")[0]
        assert '<script>location.replace("http://127.0.0.1:1/#s=a\\"<b>")</script>' in conteudo
    finally:
        shutil.rmtree(pasta)


# ---------------------------------------------------------------- fechar por SIGTERM e conexão parada

_SERVIR = r"""
import sys
sys.path.insert(0, sys.argv[1])
from motor import servidor
Original = servidor.Servidor
servidor.Servidor = lambda pasta, porta=0: Original(pasta, porta=porta, conferir=False)
servidor.abrir_no_navegador = lambda caminho: print("entrada " + caminho, flush=True)
servidor.servir(sys.argv[2])
print("fechou", flush=True)
"""


def test_sigterm_fecha_como_ctrl_c_e_apaga_a_entrada(prj, dados):
    import subprocess
    import sys
    skill = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                         "plugins", "carrossel-maravi", "skills", "desenhar")
    p = subprocess.Popen([sys.executable, "-c", _SERVIR, skill, prj], stdout=subprocess.PIPE,
                         stderr=subprocess.PIPE, encoding="utf-8", env=dict(os.environ, CARROSSEL_MARAVI_DADOS=dados),
                         **grupo_novo())
    try:
        entrada = None
        for linha in p.stdout:
            if linha.startswith("entrada "):
                entrada = linha.split(" ", 1)[1].strip()
                break
        assert entrada and os.path.exists(entrada)
        pedir_pra_fechar(p)                  # SIGTERM; no Windows, o Ctrl+Break
        resto, erro = p.communicate(timeout=20)
    finally:
        if p.poll() is None:
            p.kill()
    assert p.returncode == 0, erro
    assert "fechou" in resto
    assert not os.path.exists(os.path.dirname(entrada))      # a pasta com o segredo saiu


def test_corpo_que_nao_chega_inteiro_nao_prende_a_conexao(prj, monkeypatch):
    import socket
    import time
    from motor import servidor
    monkeypatch.setattr(servidor, "TEMPO_LEITURA", 0.5)
    s = Servidor(prj, conferir=False).iniciar()
    try:
        con = socket.create_connection(("127.0.0.1", s.porta), timeout=10)
        con.sendall(("PUT /api/projeto HTTP/1.1\r\nHost: %s\r\nX-Maravi-Segredo: %s\r\n"
                     "Content-Type: application/json\r\nContent-Length: 100\r\n\r\n{\"cards\":" % (s.host, s.segredo))
                    .encode("ascii"))
        inicio = time.time()
        recebido = b""
        while True:
            parte = con.recv(4096)
            if not parte:
                break
            recebido += parte
        con.close()
        assert time.time() - inicio < 5
        assert recebido.startswith(b"HTTP/1.0 408") or recebido.startswith(b"HTTP/1.1 408"), recebido[:80]
        # e o servidor continua atendendo
        status, _ = pedido(s, "GET", "/api/versao")
        assert status == 200
    finally:
        s.parar()


# ---------------------------------------------------------------- `cm servir` de novo reaproveita a tela aberta

_SERVIR_SEM_ABRIR = r"""
import sys
sys.path.insert(0, sys.argv[1])
from motor import servidor
Original = servidor.Servidor
servidor.Servidor = lambda pasta, porta=0: Original(pasta, porta=porta, conferir=False)
servidor.servir(sys.argv[2], abrir=False)
print("fechou", flush=True)
"""

_SKILL = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                      "plugins", "carrossel-maravi", "skills", "desenhar")


def _ligar(prj, dados):
    """(processo, endereço) de um `servir` de verdade, noutro processo, sem abrir navegador."""
    import subprocess
    import sys
    p = subprocess.Popen([sys.executable, "-c", _SERVIR_SEM_ABRIR, _SKILL, prj], stdout=subprocess.PIPE,
                         stderr=subprocess.PIPE, encoding="utf-8", env=dict(os.environ, CARROSSEL_MARAVI_DADOS=dados),
                         **grupo_novo())
    for linha in p.stdout:
        if linha.startswith("tela aberta em "):
            return p, linha.split("tela aberta em ", 1)[1].strip()
    p.kill()
    raise AssertionError("o servir não imprimiu o endereço: %s" % p.stderr.read())


def _fechar(p):
    if p.poll() is None:
        pedir_pra_fechar(p)
        try:
            p.communicate(timeout=20)
        finally:
            if p.poll() is None:
                p.kill()


def _da_tela(t, p):
    """O `.tela.json` é do processo `p`? No Windows o python.exe do venv é um lançador que abre o Python de
    verdade como outro processo: lá o pid gravado é o do filho, e o que se confere é que é um pid."""
    return isinstance(t["pid"], int) and t["pid"] > 0 if WINDOWS else t["pid"] == p.pid


def _tela_json(prj):
    import json
    with open(os.path.join(prj, ".tela.json"), encoding="utf-8") as f:
        return json.load(f)


def test_servir_de_novo_repete_o_endereco(prj, dados):
    import subprocess
    import sys
    p, endereco = _ligar(prj, dados)
    try:
        assert re.match(r"\Ahttp://127\.0\.0\.1:\d+/#s=\S+\Z", endereco)
        t = _tela_json(prj)
        assert _da_tela(t, p) and endereco == "http://127.0.0.1:%d/#s=%s" % (t["porta"], t["segredo"])
        r = subprocess.run([sys.executable, os.path.join(_SKILL, "motor", "cli.py"), "servir", prj, "--sem-abrir"],
                           capture_output=True, encoding="utf-8", timeout=30, env=dict(os.environ, CARROSSEL_MARAVI_DADOS=dados))
        assert r.returncode == 0, r.stderr
        assert "tela aberta em %s" % endereco in r.stdout and "já estava aberta" in r.stdout
        assert _tela_json(prj) == t                       # o arquivo continua o da tela de verdade
    finally:
        _fechar(p)
    assert p.returncode == 0
    assert not os.path.exists(os.path.join(prj, ".tela.json"))     # fechou: o arquivo sai


@pytest.mark.parametrize("conteudo", ["morto", "quebrado", "vivo-sem-tela"])
def test_tela_json_de_processo_morto_e_trocado(prj, dados, conteudo):
    import json
    import socket
    import subprocess
    import sys
    caminho = os.path.join(prj, ".tela.json")
    if conteudo == "morto":
        morto = subprocess.Popen([sys.executable, "-c", "pass"])
        morto.wait()
        with socket.socket() as s:      # uma porta que ninguém escuta
            s.bind(("127.0.0.1", 0))
            porta = s.getsockname()[1]
        texto = json.dumps({"porta": porta, "segredo": "velho", "pid": morto.pid})
    elif conteudo == "vivo-sem-tela":
        # o processo existe (este aqui), mas a porta não responde como a tela
        texto = json.dumps({"porta": 1, "segredo": "velho", "pid": os.getpid()})
    else:
        texto = "{isso não é json"
    with open(caminho, "w", encoding="utf-8") as f:
        f.write(texto)
    p, endereco = _ligar(prj, dados)
    try:
        t = _tela_json(prj)
        assert _da_tela(t, p) and t["segredo"] != "velho" and "#s=velho" not in endereco
    finally:
        _fechar(p)


@pytest.mark.skipif(WINDOWS, reason="permissão 0600 é do Unix; no Windows vale a da pasta do projeto")
def test_tela_json_e_so_da_dona(prj, dados):
    import stat
    p, _ = _ligar(prj, dados)
    try:
        modo = stat.S_IMODE(os.stat(os.path.join(prj, ".tela.json")).st_mode)
        assert modo == 0o600
    finally:
        _fechar(p)
