import json
import os
import subprocess
import sys

import pymupdf
import pytest
from PIL import Image

from motor import marca, projeto
from motor.marca import ErroMarca

CLI = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                   "plugins", "carrossel-maravi", "skills", "desenhar", "motor", "cli.py")


def rodar(dados, *args):
    env = dict(os.environ, CARROSSEL_MARAVI_DADOS=dados)
    return subprocess.run([sys.executable, CLI] + list(args), capture_output=True, encoding="utf-8", env=env)


def test_completar_preenche_padroes():
    m = marca.completar({"nome": "x"})
    assert m["margem"] == 108 and m["texto"]["teto"] == 50 and m["texto"]["alvo"] == 30
    assert m["cores"]["acento"] == "#fb76b2" and m["cores"]["acento2"] is None
    assert m["fontes"]["grita"] == {"familia": "Bricolage Grotesque", "peso": 800}
    assert m["assinatura"] == {"tipo": "nenhuma"} and m["observacoes"] == []


def test_completar_mistura_sem_mexer_no_padrao():
    m = marca.completar({"cores": {"acento": "#112233"}, "fontes": {"grita": {"familia": "Rubik"}}})
    assert m["cores"]["acento"] == "#112233" and m["cores"]["fundo_claro"] == "#f7f7f7"
    assert m["fontes"]["grita"] == {"familia": "Rubik", "peso": 800}
    m["cores"]["fundo_claro"] = "#000000"
    m["observacoes"].append("x")
    assert marca.PADRAO["cores"]["fundo_claro"] == "#f7f7f7" and marca.PADRAO["observacoes"] == []


def test_padrao_e_valido():
    assert marca.validar(marca.completar({})) == []


def test_validar_rejeita_cor_ruim():
    m = marca.completar({})
    m["cores"]["acento"] = "rosa"
    erros = marca.validar(m)
    assert erros and "cores.acento" in erros[0]


def test_validar_rejeita_legibilidade_desconhecida():
    m = marca.completar({})
    m["legibilidade"] = "neon"
    assert any("legibilidade" in e for e in marca.validar(m))


def test_marca_que_nao_trata_foto():
    """`legibilidade` sombra ou suporte, ou um recado nas observações, dizem que a foto não leva película nem degradê."""
    assert not marca.nao_trata_foto({})                                  # o padrão continua tratando
    assert marca.completar({})["legibilidade"] == "escurecer"
    for modo in ("sombra", "suporte"):
        assert marca.nao_trata_foto({"legibilidade": modo})
    for recado in ("sem degradê nas fotos", "Sem película", "não quero degradê em nenhuma foto",
                   "nada de película", "não escurecer a foto", "nada de degradê nem película nas fotos"):
        assert marca.nao_trata_foto({"observacoes": [recado]}), recado
    for recado in ("nada de degradê roxo", "degradê colorido nunca", "fotos sem filtro"):
        assert not marca.nao_trata_foto({"observacoes": [recado]}), recado


def test_validar_outros_campos():
    m = marca.completar({})
    m["fontes"]["conversa"] = None
    m["texto"] = {"alvo": 20, "teto": 10}
    m["assinatura"] = {"tipo": "arroba", "texto": "@x", "posicao": "meio"}
    m["cantos"] = "bicudos"
    erros = " ".join(marca.validar(m))
    for campo in ("fontes.conversa", "texto.teto", "assinatura.posicao", "cantos"):
        assert campo in erros


def test_salvar_listar_ler(dados):
    pasta = marca.salvar(marca.completar({"nome": "Minha Marca", "cores": {"acento": "#123456"}}))
    assert os.path.isdir(os.path.join(pasta, "elementos"))
    assert os.path.exists(os.path.join(dados, "marcas", "minha-marca", "marca.json"))
    assert marca.listar() == ["Minha Marca"]
    assert marca.ler("Minha Marca")["cores"]["acento"] == "#123456"
    assert marca.ler("minha-marca")["nome"] == "Minha Marca"


def test_salvar_recusa_marca_invalida_e_ler_recusa_inexistente(dados):
    with pytest.raises(ErroMarca):
        marca.salvar({"nome": "ruim", "legibilidade": "neon"})
    with pytest.raises(ErroMarca):
        marca.salvar({"nome": "!!!"})
    with pytest.raises(ErroMarca):
        marca.ler("nao existe")
    assert marca.listar() == []


def test_aplicar_copia_para_o_projeto(dados, tmp_path):
    marca.salvar(marca.completar({"nome": "Verde", "cores": {"acento": "#00aa00"}}))
    prj = projeto.novo(str(tmp_path), "Dica")
    marca.aplicar(prj, "Verde")
    assert projeto.ler(prj)["marca"]["cores"]["acento"] == "#00aa00"
    assert marca.completar(projeto.ler(prj)["marca"])["margem"] == 108


def test_cor_resolve_nome_e_hex():
    m = marca.completar({})
    assert marca.cor(m, "acento") == "#fb76b2"
    assert marca.cor(m, "#112233") == "#112233"
    with pytest.raises(ErroMarca):
        marca.cor(m, "acento2")
    with pytest.raises(ErroMarca):
        marca.cor(m, "rosa")


def _perto(a, b, tol=8):
    return all(abs(x - y) <= tol for x, y in zip(a, b))


def _rgb(h):
    return tuple(int(h[i:i + 2], 16) for i in (1, 3, 5))


def test_sugerir_imagem(tmp_path):
    im = Image.new("RGB", (100, 100), (255, 0, 0))
    im.paste((0, 0, 255), (50, 0, 100, 100))
    im.save(tmp_path / "s.png")
    r = marca.sugerir(str(tmp_path / "s.png"))
    cores = [_rgb(c) for c in r["cores"]]
    assert len(cores) <= 6 and r["fontes"] == []
    assert any(_perto(c, (255, 0, 0)) for c in cores) and any(_perto(c, (0, 0, 255)) for c in cores)


def test_sugerir_pdf_ordena_fontes_pelo_uso(tmp_path):
    doc = pymupdf.open()
    pg = doc.new_page()
    pg.insert_text((72, 100), "oi", fontname="helv", fontsize=20)
    pg.insert_text((72, 200), "um texto bem mais comprido aqui", fontname="tibo", fontsize=20)
    pg.draw_rect(pymupdf.Rect(0, 400, 595, 842), color=None, fill=(0, 0.5, 0.2))
    doc.save(str(tmp_path / "b.pdf"))
    r = marca.sugerir(str(tmp_path / "b.pdf"))
    assert r["fontes"][0].startswith("Times") and r["fontes"][1].startswith("Helvetica")
    assert any(_perto(_rgb(c), (0, 128, 51), 40) for c in r["cores"])


def test_sugerir_tira_prefixo_de_subconjunto():
    assert marca._sem_prefixo("ABCDEF+Montserrat-Bold") == "Montserrat-Bold"
    assert marca._sem_prefixo("Montserrat-Bold") == "Montserrat-Bold"
    assert marca._sem_prefixo("Abcdef+x") == "Abcdef+x"


def test_sugerir_recusa_o_que_nao_conhece(tmp_path):
    (tmp_path / "x.txt").write_text("oi")
    with pytest.raises(ErroMarca):
        marca.sugerir(str(tmp_path / "x.txt"))
    with pytest.raises(ErroMarca):
        marca.sugerir(str(tmp_path / "nao-existe.png"))


def test_cli_marca_e_fonte(dados, tmp_path):
    r = rodar(dados, "marca", "criar", "Azul", "--json", '{"cores": {"acento": "#0000ff"}}')
    assert r.returncode == 0, r.stderr
    assert "Azul" in rodar(dados, "marca", "listar").stdout
    assert json.loads(rodar(dados, "marca", "mostrar", "Azul").stdout)["cores"]["acento"] == "#0000ff"
    prj = projeto.novo(str(tmp_path), "Dica")
    assert rodar(dados, "marca", "aplicar", prj, "Azul").returncode == 0
    assert projeto.ler(prj)["marca"]["cores"]["acento"] == "#0000ff"
    assert rodar(dados, "fonte", "conferir", prj).returncode == 0
    ruim = rodar(dados, "marca", "criar", "Ruim", "--json", '{"legibilidade": "neon"}')
    assert ruim.returncode == 2 and "legibilidade" in ruim.stderr
    r = rodar(dados, "marca", "mostrar", "nao-existe")
    assert r.returncode == 2 and r.stderr


def test_cli_fonte_conferir_acusa_faltando(dados, tmp_path):
    prj = projeto.novo(str(tmp_path), "Dica")
    m = marca.completar({})
    m["fontes"]["grita"]["familia"] = "Fonte Que Nao Existe"
    d = projeto.ler(prj)
    d["marca"] = m
    projeto.gravar(prj, d)
    r = rodar(dados, "fonte", "conferir", prj)
    assert r.returncode == 3 and "Fonte Que Nao Existe" in r.stderr


def test_texto_e_palavras_por_card():
    assert marca.validar(marca.completar({"texto": {"alvo": 9, "teto": 21}})) == []
    for ruim in ({"alvo": 0, "teto": 5}, {"alvo": 10, "teto": 5}, {"alvo": 2.5, "teto": 9}):
        assert any("texto" in e for e in marca.validar(marca.completar({"texto": ruim}))), ruim


# ---------------------------------------------------------------- logo e elementos

def _png(caminho, cor=(255, 0, 0)):
    os.makedirs(os.path.dirname(str(caminho)), exist_ok=True)
    Image.new("RGB", (40, 20), cor).save(str(caminho))


def _marca_com_logo(tmp_path, nome="Logo Teste"):
    origem = tmp_path / "material" / "meu logo.png"
    _png(origem)
    pasta = marca.salvar(marca.completar(
        {"nome": nome, "assinatura": {"tipo": "logo", "arquivo": str(origem), "posicao": "inf_dir"}}))
    _png(os.path.join(pasta, "elementos", "onda.png"), (0, 0, 255))
    _png(os.path.join(pasta, "elementos", "estrela fina.png"), (0, 255, 0))
    return pasta


def test_salvar_copia_logo_para_a_pasta_da_marca(dados, tmp_path):
    pasta = _marca_com_logo(tmp_path)
    assert os.path.isfile(os.path.join(pasta, "logo.png"))
    assert marca.ler("Logo Teste")["assinatura"]["arquivo"] == "logo.png"
    # salvar de novo o que foi lido mantém o logo que já está na pasta
    marca.salvar(marca.ler("Logo Teste"))
    assert marca.ler("Logo Teste")["assinatura"]["arquivo"] == "logo.png"


def test_salvar_logo_inexistente_da_erro(dados, tmp_path):
    falta = str(tmp_path / "nao tem.png")
    with pytest.raises(ErroMarca) as e:
        marca.salvar(marca.completar({"nome": "Sem", "assinatura": {"tipo": "logo", "arquivo": falta,
                                                                   "posicao": "inf_dir"}}))
    assert falta in str(e.value)
    assert marca.listar() == []


def test_aplicar_copia_logo_e_elementos(dados, tmp_path):
    _marca_com_logo(tmp_path)
    prj = projeto.novo(str(tmp_path), "Dica")
    marca.aplicar(prj, "Logo Teste")
    assert os.path.isfile(os.path.join(prj, "marca", "logo.png"))
    assert sorted(os.listdir(os.path.join(prj, "marca", "elementos"))) == ["estrela fina.png", "onda.png"]
    assert projeto.ler(prj)["marca"]["assinatura"]["arquivo"] == "marca/logo.png"


def test_aplicar_de_novo_substitui(dados, tmp_path):
    pasta = _marca_com_logo(tmp_path)
    prj = projeto.novo(str(tmp_path), "Dica")
    marca.aplicar(prj, "Logo Teste")
    os.remove(os.path.join(pasta, "elementos", "onda.png"))
    with open(os.path.join(prj, "fotos", "minha.txt"), "w") as f:
        f.write("fica")
    marca.aplicar(prj, "Logo Teste")
    assert os.listdir(os.path.join(prj, "marca", "elementos")) == ["estrela fina.png"]
    assert os.path.isfile(os.path.join(prj, "fotos", "minha.txt"))
    assert sorted(n for n in os.listdir(prj) if n.startswith(".marca")) == []  # nada provisório sobrando


def test_aplicar_marca_sem_logo_traz_so_elementos(dados, tmp_path):
    pasta = marca.salvar(marca.completar({"nome": "Arroba", "assinatura": {"tipo": "arroba", "texto": "@exemplo",
                                                                          "posicao": "inf_dir"}}))
    _png(os.path.join(pasta, "elementos", "a.png"))
    prj = projeto.novo(str(tmp_path), "Dica")
    marca.aplicar(prj, "Arroba")
    assert os.listdir(os.path.join(prj, "marca")) == ["elementos"]
    assert projeto.ler(prj)["marca"]["assinatura"]["texto"] == "@exemplo"


def test_cli_mostrar_lista_elementos(dados, tmp_path):
    _marca_com_logo(tmp_path)
    r = rodar(dados, "marca", "mostrar", "Logo Teste")
    assert r.returncode == 0, r.stderr
    assert json.loads(r.stdout)["elementos"] == ["estrela fina.png", "onda.png"]


def test_listar_sem_marcas_diz_isso(dados):
    r = rodar(dados, "marca", "listar")
    assert r.returncode == 0 and r.stdout.strip() == "nenhuma marca salva"
    marca.salvar(marca.completar({"nome": "Uma"}))
    assert rodar(dados, "marca", "listar").stdout.strip() == "Uma"


def test_salvar_ignora_elementos(dados):
    # o JSON do `marca mostrar` traz `elementos`; salvar de volta não grava essa chave
    m = dict(marca.completar({"nome": "Com Elementos"}), elementos=["a.svg"])
    pasta = marca.salvar(m)
    with open(os.path.join(pasta, "marca.json"), encoding="utf-8") as f:
        assert "elementos" not in json.load(f)
    assert "elementos" not in marca.ler("Com Elementos")
    assert m["elementos"] == ["a.svg"]        # não altera o que recebeu
    r = rodar(dados, "marca", "criar", "Outra", "--json", '{"elementos": ["x.png"], "margem": 90}')
    assert r.returncode == 0, r.stderr
    assert "elementos" not in marca.ler("Outra") and marca.ler("Outra")["margem"] == 90


def test_ajuda_lista_listar_e_mostrar(tmp_path):
    geral = rodar(str(tmp_path), "--help").stdout
    assert "listar" in geral and "mostrar" in geral
    da_marca = rodar(str(tmp_path), "marca", "--help").stdout
    assert "listar" in da_marca and "mostrar" in da_marca


# ---------------------------------------------------------------- mudar uma marca salva

def _azul():
    return marca.salvar(marca.completar({"nome": "Azul", "cores": {"acento": "#0000ff"}, "observacoes": ["primeira"],
                                         "assinatura": {"tipo": "arroba", "texto": "@exemplo", "posicao": "inf_dir"}}))


def test_mudar_mescla_um_nivel(dados):
    pasta = _azul()
    assert marca.mudar("Azul", {"cores": {"fundo_escuro": "#101040"}, "enfeite": "medio",
                                "fontes": {"grita": {"peso": 700}}, "assinatura": {"posicao": "sup_esq"}}) == pasta
    m = marca.ler("azul")
    assert m["cores"]["fundo_escuro"] == "#101040" and m["cores"]["acento"] == "#0000ff"
    assert m["enfeite"] == "medio" and m["nome"] == "Azul"
    assert m["fontes"]["grita"] == {"familia": "Bricolage Grotesque", "peso": 700}
    assert m["assinatura"] == {"tipo": "arroba", "texto": "@exemplo", "posicao": "sup_esq"}
    assert m["observacoes"] == ["primeira"]


def test_mudar_observacoes_com_mais_acrescenta(dados):
    _azul()
    marca.mudar("Azul", {"observacoes": "+ assinatura nos dois cantos de cima"})
    marca.mudar("Azul", {"observacoes": "+   nunca usa sombra  "})
    assert marca.ler("Azul")["observacoes"] == ["primeira", "assinatura nos dois cantos de cima", "nunca usa sombra"]
    marca.mudar("Azul", {"observacoes": ["só esta"]})
    assert marca.ler("Azul")["observacoes"] == ["só esta"]
    for ruim in ("sem o mais na frente", "+ ", "+sem espaço"):
        with pytest.raises(ErroMarca) as e:
            marca.mudar("Azul", {"observacoes": ruim})
        assert '"+ ' in str(e.value)
    assert marca.ler("Azul")["observacoes"] == ["só esta"]


def test_mudar_null_volta_ao_padrao(dados):
    _azul()
    marca.mudar("Azul", {"cores": {"acento": None, "acento2": "#00ff00"}, "margem": 90})
    m = marca.ler("Azul")
    assert m["cores"]["acento"] == marca.PADRAO["cores"]["acento"] and m["cores"]["acento2"] == "#00ff00"
    marca.mudar("Azul", {"cores": {"acento2": None}, "margem": None, "assinatura": None})
    m = marca.ler("Azul")
    assert m["cores"]["acento2"] is None and m["margem"] == 108 and m["assinatura"] == {"tipo": "nenhuma"}


def test_mudar_valida_antes_de_gravar(dados):
    pasta = _azul()
    antes = open(os.path.join(pasta, "marca.json"), encoding="utf-8").read()
    for ruim in ({"legibilidade": "neon"}, {"cores": {"acento": "azul"}}, {"cores": "#000000"}, ["x"], {"texto": {"teto": 3}}):
        with pytest.raises(ErroMarca):
            marca.mudar("Azul", ruim)
    assert open(os.path.join(pasta, "marca.json"), encoding="utf-8").read() == antes
    with pytest.raises(ErroMarca) as e:
        marca.mudar("Azul", {"nome": "Verde"})
    assert "nome" in str(e.value) and marca.listar() == ["Azul"]
    marca.mudar("Azul", {"nome": "Azul", "elementos": ["x.png"]})    # o que o `marca mostrar` devolve entra sem atrito
    assert "elementos" not in marca.ler("Azul")
    with pytest.raises(ErroMarca):
        marca.mudar("Nao Existe", {"margem": 90})


def test_mudar_aceita_o_nome_atual_em_outra_caixa(dados):
    """Quem digita o nome da marca em minúsculas (ou sem acento) junto com a mudança não esbarra no erro do nome."""
    pasta = marca.salvar(marca.completar({"nome": "Café Azul"}))
    for mesmo in ("café azul", "CAFÉ AZUL", "cafe-azul", "Café Azul"):
        assert marca.mudar("Café Azul", {"nome": mesmo, "margem": 96}) == pasta
        m = marca.ler("Café Azul")
        assert m["nome"] == "Café Azul" and m["margem"] == 96      # o nome guardado fica como estava
        marca.mudar("Café Azul", {"margem": 108})
    assert marca.listar() == ["Café Azul"]
    for outro in ("Café Verde", "", 3, None):
        with pytest.raises(ErroMarca) as e:
            marca.mudar("Café Azul", {"nome": outro, "margem": 90})
        assert "nome" in str(e.value)
    assert marca.ler("Café Azul")["margem"] == 108 and marca.listar() == ["Café Azul"]


def test_mudar_o_tipo_da_assinatura_troca_ela_inteira(dados, tmp_path):
    pasta = _azul()
    logo = tmp_path / "material" / "logo novo.png"
    _png(logo)
    marca.mudar("Azul", {"assinatura": {"tipo": "logo", "arquivo": str(logo), "posicao": "sup_dir"}})
    assert marca.ler("Azul")["assinatura"] == {"tipo": "logo", "arquivo": "logo.png", "posicao": "sup_dir"}
    assert os.path.isfile(os.path.join(pasta, "logo.png"))
    marca.mudar("Azul", {"margem": 96})                    # o logo que já está na pasta continua valendo
    assert marca.ler("Azul")["assinatura"]["arquivo"] == "logo.png" and marca.ler("Azul")["margem"] == 96


def test_cli_marca_mudar(dados):
    pasta = _azul()
    r = rodar(dados, "marca", "mudar", "Azul", "--json", '{"cores": {"fundo_escuro": "#101040"}, "observacoes": "+ segunda"}')
    assert r.returncode == 0 and r.stdout.strip() == pasta, r.stderr
    m = marca.ler("Azul")
    assert m["cores"]["fundo_escuro"] == "#101040" and m["observacoes"] == ["primeira", "segunda"]
    r = rodar(dados, "marca", "mudar", "Azul", "--json", '{"enfeite": "barroco"}')
    assert r.returncode == 2 and "enfeite" in r.stderr
    assert rodar(dados, "marca", "mudar", "Azul", "--json", "{").returncode == 2
    assert rodar(dados, "marca", "mudar", "Azul").returncode == 2      # sem --json não há o que mudar


# ---------------------------------------------------------------- trazer elementos

SVG = '<svg viewBox="0 0 10 10" xmlns="http://www.w3.org/2000/svg"><circle cx="5" cy="5" r="4"/></svg>'


def _material(tmp_path):
    pasta = tmp_path / "material"
    _png(pasta / "moldura.png")
    _png(pasta / "Textura Papel.JPG", (10, 20, 30))
    (pasta / "selo.svg").write_text(SVG, encoding="utf-8")
    (pasta / "notas.txt").write_text("não é imagem", encoding="utf-8")
    (pasta / ".DS_Store").write_bytes(b"x")
    (pasta / "falsa.png").write_bytes(b"isto nao e png")
    os.symlink(str(pasta / "moldura.png"), str(pasta / "atalho.png"))
    _png(pasta / "sub" / "dentro.png")
    return pasta


def test_trazer_elementos_de_arquivo_e_de_pasta(dados, tmp_path):
    pasta = _azul()
    material = _material(tmp_path)
    r = marca.trazer_elementos("Azul", [str(material / "selo.svg")])
    assert r == {"trazidos": ["selo.svg"], "recusados": []}
    r = marca.trazer_elementos("Azul", [str(material)])
    assert r["trazidos"] == ["Textura Papel.JPG", "moldura.png", "selo.svg"]
    assert sorted(n for n, _ in r["recusados"]) == ["atalho.png", "falsa.png", "notas.txt"]
    motivos = dict(r["recusados"])
    assert "atalho" in motivos["atalho.png"] and "imagem" in motivos["notas.txt"] and "abre" in motivos["falsa.png"]
    assert marca.elementos("Azul") == ["Textura Papel.JPG", "moldura.png", "selo.svg"]
    with Image.open(os.path.join(pasta, "elementos", "Textura Papel.JPG")) as im:
        assert im.getpixel((5, 5))[2] > 20


def test_trazer_elementos_troca_o_de_mesmo_nome_e_chega_no_projeto(dados, tmp_path):
    pasta = _azul()
    material = _material(tmp_path)
    marca.trazer_elementos("Azul", [str(material / "moldura.png")])
    _png(material / "moldura.png", (0, 255, 0))
    marca.trazer_elementos("Azul", [str(material / "moldura.png")])
    with Image.open(os.path.join(pasta, "elementos", "moldura.png")) as im:
        assert im.convert("RGB").getpixel((5, 5)) == (0, 255, 0)
    assert sorted(os.listdir(os.path.join(pasta, "elementos"))) == ["moldura.png"]     # nada provisório sobrando
    prj = projeto.novo(str(tmp_path), "Dica")
    marca.aplicar(prj, "Azul")
    assert os.path.isfile(os.path.join(prj, "marca", "elementos", "moldura.png"))


def test_trazer_elementos_recusa_o_arquivo_pedido_que_nao_serve(dados, tmp_path):
    _azul()
    material = _material(tmp_path)
    for ruim, trecho in (("notas.txt", "imagem"), ("atalho.png", "atalho"), ("falsa.png", "abre"), ("nao-existe.png", "achei")):
        with pytest.raises(ErroMarca) as e:
            marca.trazer_elementos("Azul", [str(material / "moldura.png"), str(material / ruim)])
        assert trecho in str(e.value) and ruim in str(e.value)
    assert marca.elementos("Azul") == []                 # um pedido ruim no meio: nada entra
    vazia = tmp_path / "vazia"
    vazia.mkdir()
    (vazia / "notas.txt").write_text("x")
    with pytest.raises(ErroMarca):
        marca.trazer_elementos("Azul", [str(vazia)])
    os.symlink(str(material), str(tmp_path / "atalho-de-pasta"))
    with pytest.raises(ErroMarca):
        marca.trazer_elementos("Azul", [str(tmp_path / "atalho-de-pasta")])
    with pytest.raises(ErroMarca):
        marca.trazer_elementos("Nao Existe", [str(material / "moldura.png")])


def test_trazer_elementos_nao_grava_fora_da_pasta_da_marca(dados, tmp_path):
    pasta = _azul()
    material = _material(tmp_path)
    fora = tmp_path / "fora"
    fora.mkdir()
    os.rmdir(os.path.join(pasta, "elementos"))
    os.symlink(str(fora), os.path.join(pasta, "elementos"))
    with pytest.raises(ErroMarca) as e:
        marca.trazer_elementos("Azul", [str(material / "moldura.png")])
    assert "atalho" in str(e.value) and os.listdir(str(fora)) == []
    # um atalho no lugar do arquivo de destino é trocado, nunca seguido
    os.remove(os.path.join(pasta, "elementos"))
    os.makedirs(os.path.join(pasta, "elementos"))
    vitima = fora / "vitima.png"
    vitima.write_bytes(b"intacta")
    os.symlink(str(vitima), os.path.join(pasta, "elementos", "moldura.png"))
    marca.trazer_elementos("Azul", [str(material / "moldura.png")])
    assert vitima.read_bytes() == b"intacta" and not os.path.islink(os.path.join(pasta, "elementos", "moldura.png"))


def test_cli_marca_elementos(dados, tmp_path):
    _azul()
    material = _material(tmp_path)
    r = rodar(dados, "marca", "elementos", "Azul")
    assert r.returncode == 0 and r.stdout.strip() == "nenhum elemento"
    r = rodar(dados, "marca", "elementos", "Azul", "--trazer", str(material), str(material / "sub" / "dentro.png"))
    assert r.returncode == 0, r.stderr
    assert r.stdout.splitlines()[:4] == ["Textura Papel.JPG", "dentro.png", "moldura.png", "selo.svg"]
    assert "ficou de fora" in r.stdout and "notas.txt" in r.stdout and ".DS_Store" not in r.stdout
    assert rodar(dados, "marca", "elementos", "Azul").stdout.splitlines() == ["Textura Papel.JPG", "dentro.png", "moldura.png", "selo.svg"]
    r = rodar(dados, "marca", "elementos", "Azul", "--trazer", str(material / "notas.txt"))
    assert r.returncode == 2 and "notas.txt" in r.stderr
    assert rodar(dados, "marca", "elementos", "Nao Existe").returncode == 2
