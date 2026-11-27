"""`cm versao`: a versão instalada e o aviso de versão nova, sem atrapalhar o carrossel.

Sem internet: a versão publicada vem de um servidor de mentira em 127.0.0.1 (fixture `servidor`)."""

import getpass
import json
import os

import pytest

from motor import cli, rede, versao

INSTALADA = versao.instalada()
DIA = 24 * 60 * 60


def manifesto(v):
    return json.dumps({"name": "carrossel-maravi", "version": v}).encode()


def maior(v):
    a, b, c = versao.numeros(v)
    return "%d.%d.%d" % (a, b, c + 1)


def menor(v):
    a, b, c = versao.numeros(v)
    return "%d.%d.%d" % (a, b - 1, c) if b else "0.0.0"


@pytest.fixture
def publicada(servidor, dados, monkeypatch):
    """publicada(corpo, status=200): serve `corpo` no endereço da versão publicada."""
    monkeypatch.setattr(versao, "URL_PUBLICADA", servidor.url("/plugin.json"))

    def servir(corpo, status=200):
        servidor.rotas["/plugin.json"] = (status, {"Content-Type": "text/plain"}, corpo)
    return servir


def rodar(capsys, *args):
    codigo = cli.main(["versao"] + list(args))
    saida = capsys.readouterr()
    return codigo, saida.out, saida.err


def test_versao_instalada_vem_do_plugin_json():
    pasta = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(versao.__file__))))
    with open(os.path.join(pasta, ".claude-plugin", "plugin.json"), encoding="utf-8") as f:
        assert INSTALADA == json.load(f)["version"]


def test_cm_versao_imprime_a_instalada(capsys, dados):
    assert rodar(capsys) == (0, INSTALADA + "\n", "")
    codigo, out, _ = rodar(capsys, "--json")
    assert codigo == 0 and json.loads(out) == {"instalada": INSTALADA}


@pytest.mark.parametrize("a,b,esperado", [
    ("0.2.1", "0.2.2", True), ("0.2.1", "0.10.0", True), ("0.9.9", "1.0.0", True),
    ("0.2.1", "0.2.1", False), ("0.2.1", "0.2.0", False), ("1.0.0", "0.99.99", False),
    ("0.2.1", "lixo", False), ("0.2.1", "", False), ("0.2.1", None, False), ("0.2.1", 3, False),
    ("0.2.1", "0.3", False), ("0.2.1", "0.3.0-beta", False), ("lixo", "9.9.9", False)])
def test_compara_versao_semantica(a, b, esperado):
    assert versao.mais_nova(b, a) is esperado


def test_versao_maior_publicada_avisa(capsys, publicada):
    nova = maior(INSTALADA)
    publicada(manifesto(nova))
    codigo, out, err = rodar(capsys, "--checar")
    assert codigo == 0 and err == ""
    linhas = out.splitlines()
    assert len(linhas) == 1
    assert linhas[0].startswith("tem versão nova do carrossel maravi: %s (você tem %s). Pra atualizar: "
                                % (nova, INSTALADA))
    assert versao.COMANDO in linhas[0]


def test_versao_maior_em_json(capsys, publicada):
    nova = maior(INSTALADA)
    publicada(manifesto(nova))
    codigo, out, _ = rodar(capsys, "--checar", "--json")
    r = json.loads(out)
    assert codigo == 0
    assert r["instalada"] == INSTALADA and r["publicada"] == nova and r["nova"] is True
    assert r["aviso"].startswith("tem versão nova") and r["comando"] == versao.COMANDO


@pytest.mark.parametrize("corpo,status", [
    (manifesto(INSTALADA), 200),                     # igual
    (manifesto(menor(INSTALADA)), 200),              # menor
    (manifesto("dez"), 200),                         # versão inválida
    (b"{nao e json", 200),                           # arquivo inválido
    (b"[1, 2]", 200),                                # JSON sem versão
    (manifesto("99.0.0"), 404),                      # fora do lugar
    (manifesto("99.0.0"), 500)])                     # site com defeito
def test_sem_versao_nova_nao_diz_nada(capsys, publicada, corpo, status):
    publicada(corpo, status)
    assert rodar(capsys, "--checar") == (0, "", "")
    codigo, out, err = rodar(capsys, "--checar", "--json")
    r = json.loads(out)
    assert codigo == 0 and err == "" and r["nova"] is False and r["aviso"] is None


def test_fora_do_ar_e_silencio(capsys, servidor, dados, monkeypatch):
    url = servidor.url("/plugin.json")
    servidor.http.shutdown()
    servidor.http.server_close()
    monkeypatch.setattr(versao, "URL_PUBLICADA", url)
    assert rodar(capsys, "--checar") == (0, "", "")


def test_qualquer_defeito_e_silencio(capsys, dados, monkeypatch):
    def quebra(*a, **k):
        raise RuntimeError("defeito qualquer")
    monkeypatch.setattr(rede, "ler_json", quebra)
    assert rodar(capsys, "--checar") == (0, "", "")
    monkeypatch.setattr(versao, "instalada", quebra)
    assert rodar(capsys, "--checar") == (0, "", "")
    assert rodar(capsys, "--checar", "--json") == (0, "", "")


def test_arquivo_grande_demais_e_silencio(capsys, publicada, monkeypatch):
    monkeypatch.setattr(rede, "LIMITE_JSON", 100)
    publicada(json.dumps({"version": maior(INSTALADA), "x": "a" * 500}).encode())
    assert rodar(capsys, "--checar") == (0, "", "")


def test_consulta_uma_vez_a_cada_24_horas(capsys, servidor, publicada, monkeypatch, dados):
    nova = maior(INSTALADA)
    publicada(manifesto(nova))
    agora = [1_000_000.0]
    monkeypatch.setattr(versao.time, "time", lambda: agora[0])
    assert "tem versão nova" in rodar(capsys, "--checar")[1]
    assert servidor.caminhos() == ["/plugin.json"]
    with open(os.path.join(dados, "versao.json"), encoding="utf-8") as f:
        guardado = json.load(f)
    assert guardado == {"consultado_em": 1_000_000.0, "publicada": nova}

    agora[0] += DIA - 60                              # quase um dia depois: usa o guardado
    publicada(manifesto(INSTALADA))
    assert "tem versão nova" in rodar(capsys, "--checar")[1]
    assert len(servidor.pedidos) == 1

    agora[0] += 120                                   # passou de um dia: consulta de novo
    assert rodar(capsys, "--checar") == (0, "", "")
    assert len(servidor.pedidos) == 2


def test_falha_tambem_espera_24_horas(capsys, servidor, publicada, monkeypatch):
    publicada(b"", 500)
    agora = [5_000_000.0]
    monkeypatch.setattr(versao.time, "time", lambda: agora[0])
    rodar(capsys, "--checar")
    rodar(capsys, "--checar")
    assert len(servidor.pedidos) == 1                 # sem internet, não tenta a cada carrossel
    agora[0] += DIA + 1
    publicada(manifesto(maior(INSTALADA)))
    assert "tem versão nova" in rodar(capsys, "--checar")[1]
    assert len(servidor.pedidos) == 2


def test_falha_nao_apaga_a_versao_ja_sabida(capsys, servidor, publicada, monkeypatch):
    nova = maior(INSTALADA)
    publicada(manifesto(nova))
    agora = [5_000_000.0]
    monkeypatch.setattr(versao.time, "time", lambda: agora[0])
    rodar(capsys, "--checar")
    agora[0] += DIA + 1
    publicada(b"", 500)
    assert "tem versão nova" in rodar(capsys, "--checar")[1]


def test_guardado_estragado_ou_do_futuro_consulta_de_novo(capsys, servidor, publicada, monkeypatch, dados):
    publicada(manifesto(maior(INSTALADA)))
    caminho = os.path.join(dados, "versao.json")
    monkeypatch.setattr(versao.time, "time", lambda: 1_000_000.0)
    for guardado in ("{lixo", json.dumps([1]), json.dumps({"consultado_em": "ontem", "publicada": "9.9.9"}),
                     json.dumps({"consultado_em": 1_000_000.0 + DIA * 30, "publicada": INSTALADA})):
        with open(caminho, "w", encoding="utf-8") as f:
            f.write(guardado)
        antes = len(servidor.pedidos)
        assert "tem versão nova" in rodar(capsys, "--checar")[1]
        assert len(servidor.pedidos) == antes + 1


def test_depois_de_atualizar_o_aviso_some_sem_consultar(capsys, servidor, publicada, monkeypatch):
    nova = maior(INSTALADA)
    publicada(manifesto(nova))
    rodar(capsys, "--checar")
    monkeypatch.setattr(versao, "instalada", lambda: nova)
    assert rodar(capsys, "--checar") == (0, "", "")
    assert len(servidor.pedidos) == 1


def test_nada_da_pessoa_vai_no_pedido(capsys, servidor, publicada, dados):
    publicada(manifesto(maior(INSTALADA)))
    rodar(capsys, "--checar")
    assert servidor.caminhos() == ["/plugin.json"]    # nada de robots.txt, nada de parâmetro
    cab = servidor.pedidos[0]["cabecalhos"]
    assert set(cab) <= {"Host", "User-Agent", "Accept", "Accept-Encoding", "Connection"}
    assert cab["User-Agent"] == "carrossel-maravi"
    assert "Cookie" not in cab and "Referer" not in cab
    pessoais = {getpass.getuser(), os.path.expanduser("~"), dados, os.getcwd(), INSTALADA}
    tudo = servidor.pedidos[0]["caminho"] + " ".join(cab.values())
    for dado in pessoais:
        assert dado not in tudo


def test_endereco_publicado_e_o_do_github_em_https():
    assert versao.URL_PUBLICADA == ("https://raw.githubusercontent.com/dmnqgalvao/carrossel-maravi/main/"
                                    "plugins/carrossel-maravi/.claude-plugin/plugin.json")


@pytest.mark.parametrize("url", ["http://exemplo.com/plugin.json", "file:///etc/hosts", "ftp://exemplo.com/a"])
def test_ler_json_so_https(url, monkeypatch):
    monkeypatch.setattr(rede, "PERMITIR_HOST_INTERNO", False)
    with pytest.raises(rede.ErroRede, match="https"):
        rede.ler_json(url)


def test_ler_json_recusa_rede_interna(servidor, monkeypatch):
    servidor.rotas["/a"] = (200, {}, b"{}")
    monkeypatch.setattr(rede, "PERMITIR_HOST_INTERNO", False)
    with pytest.raises(rede.ErroRede):
        rede.ler_json(servidor.url("/a").replace("http:", "https:"))
    assert servidor.pedidos == []


def test_ler_json_segue_redirecionamento_conferido(servidor):
    servidor.rotas["/velho"] = (301, {"Location": "/novo"}, b"")
    servidor.rotas["/novo"] = (200, {}, b'{"version": "1.2.3"}')
    assert rede.ler_json(servidor.url("/velho")) == {"version": "1.2.3"}
    servidor.rotas["/fora"] = (302, {"Location": "file:///etc/hosts"}, b"")
    with pytest.raises(rede.ErroRede):
        rede.ler_json(servidor.url("/fora"))
