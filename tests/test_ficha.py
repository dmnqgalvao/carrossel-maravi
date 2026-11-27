"""A ficha de estilo: o esqueleto que o motor imprime, a conferência no `--gravar` e a identidade que sai dela."""

import importlib.util
import json
import os
import re

import pymupdf
import pytest
from PIL import Image

from motor import cli, ficha, marca, referencia
from motor.referencia import ErroReferencia

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_spec = importlib.util.spec_from_file_location("marca_de_mentira", os.path.join(RAIZ, "tools", "marca_de_mentira.py"))
mentira = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(mentira)

POST = "https://www.instagram.com/p/ABC123/"

# a ficha de exemplo do plano, palavra por palavra
EXEMPLO = """# Estilo de Loja Verde

ficha: 2
referências: ref-1 (24 páginas, com medidas de texto), post-1 (7 páginas, só imagem)

## Identidade
- paleta: fundo_claro #f4efe6, fundo_escuro #1f2a24, texto_claro #ffffff, texto_escuro #1f2a24, acento #d9a441, acento2 nenhum [medido: ref-1; post-1]
- fonte que grita: Playfair Display 700, serifada de alto contraste [medido: ref-1]
- fonte que conversa: Work Sans 400, sem serifa neutra [medido: ref-1]
- caixa do título: alta [visto: ref-1 p1 p8 p15]
- margem: 96 px [medido: ref-1]
- cantos: retos [visto: ref-1 p3 p10; post-1 p2]
- enfeite: medio; tarja no título de quase todo card, nenhum desenho [visto: ref-1 p2 p9 p16]
- assinatura: arroba @suamarca em inf_esq, uns 22 px, em todos os cards [visto: ref-1 p1 p2 p3]
- traço fixo: moldura de 24 px em acento nos cards claros [medido: post-1 p2 p4 p6]

## Capa
- foto: cheia, com gente, rosto no terço de cima [visto: ref-1 p1 p8 p15]
- o que carrega: uma palavra de 150 a 170 px, 3 vezes o apoio [medido: ref-1 p1 p8]
- texto: 5 a 9 palavras, no terço de baixo, à esquerda [medido: ref-1 p1 p8 p15]
- acento na capa: não [visto: ref-1 p1 p8 p15]

## Miolo
- formas: card partido em metade dos cards, foto cheia em um terço, tipografia no resto [visto: ref-1; post-1]
- onde a foto entra: à direita no card partido, painel de 50%; janela nunca [visto: ref-1 p2 p4 p9]
- bloco de texto: coluna de 45% a 55%, à esquerda, muda de altura a cada card [medido: ref-1]
- destaque: tarja em acento na conclusão da frase [visto: ref-1 p2 p9 p16]
- série: número gigante, título e uma frase; a composição gira [visto: ref-1 p9 p10 p11]

## Fecho
- como termina: foto cheia de atmosfera com a chamada numa tarja [visto: ref-1 p7 p14 p21]

## Ritmo
- cards por carrossel: 6 a 8 [medido: ref-1; post-1]
- o que alterna: foto cheia e card partido; claro e escuro [visto: ref-1; post-1]

## Fotos
- tratamento: sem filtro [visto: ref-1; post-1]
- película: fundo_escuro, uns 0,4, no card todo [visto: ref-1 p1 p7]
- legibilidade: escurecer [visto: ref-1 p1 p7 p8]

## Recursos
- elementos que se repetem: selo redondo no alto da capa; seta desenhada entre título e corpo [visto: ref-1 p1 p8 p15]

## Nunca
- degradê colorido [visto: ref-1; post-1]
- o selo antigo [dito]

## Medidas
- título do miolo: 64 a 72 px [medido: ref-1]
- corpo: 38 a 42 px [medido: ref-1]
- palavras por card: alvo 28, teto 45 [medido: ref-1]

## Dúvidas
- fonte que grita: a referência post-1 é só imagem; qual é a fonte do título?
"""


def refs_falsas(dados, nome, paginas):
    """Referências guardadas sem passar pelo `guardar`: só o que a conferência olha (rótulo e páginas)."""
    raiz = os.path.join(dados, "marcas", marca.slug(nome), "referencias")
    for rotulo, n in paginas.items():
        pasta = os.path.join(raiz, rotulo, "paginas")
        os.makedirs(pasta)
        for i in range(1, n + 1):
            Image.new("RGB", (8, 10), (200, 200, 200)).save(os.path.join(pasta, "p%03d.jpg" % i))
        with open(os.path.join(raiz, rotulo, "medidas.json"), "w", encoding="utf-8") as f:
            json.dump([{"l": 1080, "a": 1350, "imagens": 1, "textos": [],
                        "imagem": {"chapadas": [], "moldura": None, "foto": None, "grafismo": [],
                                   "forma": "tipografia", "fundo": "claro"}}] * n, f)


@pytest.fixture
def com_refs(dados):
    refs_falsas(dados, "Loja Verde", {"ref-1": 24, "post-1": 7})
    return dados


def trocar(texto, antes, depois):
    assert antes in texto, antes
    return texto.replace(antes, depois, 1)


def erros(texto, nome="Loja Verde"):
    return ficha.conferir(nome, texto)["erros"]


def um_erro(texto, *trechos):
    e = erros(texto)
    assert len(e) == 1, e
    for t in trechos:
        assert t in e[0], e
    return e[0]


def guardar_carrossel(tmp_path, n, rotulo, de=None):
    pasta = tmp_path / ("carrossel-%d" % n)
    pasta.mkdir()
    for i, card in enumerate(mentira.carrossel(n), 1):
        card.save(str(pasta / ("%02d.png" % i)))
    prov = {"de": [de]} if de else None
    return referencia.guardar("Loja Verde", [str(pasta)], rotulo=rotulo, proveniencia=prov)


def fazer_pdf(caminho, paginas, largura=810, altura=1012.5):
    """paginas: lista de listas de (texto, x, y, tamanho)."""
    doc = pymupdf.open()
    for textos in paginas:
        pg = doc.new_page(width=largura, height=altura)
        for texto, x, y, tam in textos:
            pg.insert_text((x, y), texto, fontsize=tam, fontname="helv")
    doc.save(str(caminho))
    doc.close()
    return str(caminho)


def pdf_de_carrossel(tmp_path):
    """Capa, três cards de miolo e fecho; margem de 81 de 810 (108 num card de 1080), título 51 (68) e corpo 30 (40)."""
    corpo = "uma frase de corpo com sete palavras"
    miolo = [("Título", 81, 200, 51), (corpo, 81, 400, 30), (corpo, 81, 450, 30), (corpo, 81, 500, 30)]
    return fazer_pdf(tmp_path / "feed.pdf", [[("Capa grande", 81, 600, 120)], miolo, miolo, miolo,
                                             [("Fecho", 81, 600, 60)]])


# ---------------------------------------------------------------- o esqueleto

def _ficha_do_esqueleto(texto):
    linhas = texto.splitlines()
    inicio = next(i for i, l in enumerate(linhas) if l.startswith("# Estilo de "))
    return linhas[:inicio], linhas[inicio:]


def test_esqueleto_tem_as_secoes_e_os_campos_na_ordem(dados, tmp_path):
    guardar_carrossel(tmp_path, 1, "post-1")
    texto = ficha.esqueleto("Loja Verde")
    medido, linhas = _ficha_do_esqueleto(texto)
    assert linhas[0] == "# Estilo de Loja Verde"
    assert "ficha: 2" in linhas and any(l.startswith("referências: post-1 (5 páginas, só imagem)") for l in linhas)
    secoes = [l[3:] for l in linhas if l.startswith("## ")]
    assert secoes == list(ficha.SECOES) and len(secoes) == 10
    for secao in ficha.SECOES:
        i = linhas.index("## " + secao)
        fim = next((j for j in range(i + 1, len(linhas)) if linhas[j].startswith("## ")), len(linhas))
        campos = [re.match(r"^- ([^:]+):", l).group(1) for l in linhas[i + 1:fim] if l.startswith("- ")]
        assert campos == list(ficha.ORDEM.get(secao, ())), (secao, campos)
    for secao, obrigatorios in ficha.CAMPOS.items():
        assert set(obrigatorios) <= set(ficha.ORDEM[secao])
    assert set(ficha.OPCIONAIS) == {"série", "acento na capa"}
    # o bloco medido vem antes e não se confunde com a ficha
    assert medido and any("cores lisas" in l for l in medido) and any("estimativa" in l for l in medido)
    assert any("#f4efe6" in l for l in medido)
    # o esqueleto ainda não passa: tem `?` onde só o olho responde
    assert any("?" in e for e in ficha.conferir("Loja Verde", "\n".join(linhas))["erros"])


def test_esqueleto_traz_o_medido_com_marcador(dados, tmp_path):
    guardar_carrossel(tmp_path, 1, "post-1", de=POST)
    guardar_carrossel(tmp_path, 2, "post-2", de=POST.replace("ABC123", "DEF456"))
    referencia.guardar("Loja Verde", [pdf_de_carrossel(tmp_path)], rotulo="feed")
    _, linhas = _ficha_do_esqueleto(ficha.esqueleto("Loja Verde"))
    campo = {re.match(r"^- ([^:]+):", l).group(1): l for l in linhas if l.startswith("- ")}

    m = re.match(r"^- traço fixo: moldura de (\d+) px em (#[0-9a-f]{6}) \[medido: post-1 (p\d+ ?)+; post-2 (p\d+ ?)+\]$",
                 campo["traço fixo"])
    assert m, campo["traço fixo"]
    assert abs(int(m.group(1)) - 24) <= 3
    assert all(abs(int(m.group(2)[i:i + 2], 16) - int(mentira.ACENTO[i:i + 2], 16)) <= 8 for i in (1, 3, 5))
    assert "p3" in campo["traço fixo"] and "p4" in campo["traço fixo"]       # os cards claros do carrossel 1

    assert campo["margem"] == "- margem: 108 px [medido: feed]"
    assert campo["corpo"] == "- corpo: 40 px [medido: feed]"
    assert campo["título do miolo"] == "- título do miolo: 68 px [medido: feed]"
    assert campo["palavras por card"] == "- palavras por card: alvo 22, teto 22 [medido: feed]"
    assert campo["cards por carrossel"] == "- cards por carrossel: 5 [medido: post-1; post-2]"
    # o que só o olho responde fica com `?` e sem marcador
    assert campo["caixa do título"].startswith("- caixa do título: ?") and "[" not in campo["caixa do título"]
    assert campo["paleta"].startswith("- paleta: fundo_claro ?")


def test_esqueleto_sem_referencia_e_erro(dados):
    with pytest.raises(ErroReferencia, match="cm referencia trazer"):
        ficha.esqueleto("Loja Verde")
    assert cli.main(["referencia", "ficha", "Loja Verde"]) == 2


# ---------------------------------------------------------------- a conferência

def test_ficha_do_exemplo_passa(com_refs):
    assert ficha.conferir("Loja Verde", EXEMPLO) == {"erros": [], "duvidas": []}
    caminho = referencia.gravar_estilo("Loja Verde", EXEMPLO)
    assert referencia.estilo("Loja Verde") == EXEMPLO and caminho.endswith("estilo.md")


def test_falta_secao(com_refs):
    sem = re.sub(r"## Recursos\n- [^\n]*\n\n", "", EXEMPLO)
    um_erro(sem, "## Recursos")


def test_secao_fora_de_ordem(com_refs):
    texto = trocar(EXEMPLO, "## Capa", "## TROCA").replace("## Miolo", "## Capa", 1).replace("## TROCA", "## Miolo", 1)
    assert any("ordem" in e for e in erros(texto)), erros(texto)
    assert any("## Final" in e for e in erros(trocar(EXEMPLO, "## Fecho", "## Final")))
    assert any("repetida" in e for e in erros(trocar(EXEMPLO, "## Fecho", "## Fecho\n\n## Fecho")))


def test_falta_campo(com_refs):
    um_erro(re.sub(r"- margem: [^\n]*\n", "", EXEMPLO), "margem", "Identidade")
    # os opcionais podem faltar
    sem = re.sub(r"- (série|acento na capa): [^\n]*\n", "", EXEMPLO)
    assert erros(sem) == []
    # campo que a seção não tem
    e = erros(trocar(EXEMPLO, "- tratamento:", "- tratamento da pele:"))
    assert any("tratamento da pele" in x for x in e) and any("falta o campo" in x and "tratamento" in x for x in e), e


def test_campo_sem_marcador(com_refs):
    um_erro(trocar(EXEMPLO, "- cantos: retos [visto: ref-1 p3 p10; post-1 p2]", "- cantos: retos"), "cantos", "marcador")
    um_erro(trocar(EXEMPLO, "- o selo antigo [dito]", "- o selo antigo"), "marcador")
    um_erro(trocar(EXEMPLO, "[visto: ref-1 p1 p7 p8]", "[visto: ]"), "legibilidade")
    um_erro(trocar(EXEMPLO, "[visto: ref-1 p1 p7 p8]", "[achei]"), "legibilidade")


def test_interrogacao_nao_passa(com_refs):
    um_erro(trocar(EXEMPLO, "- margem: 96 px [medido: ref-1]", "- margem: ? [medido: ref-1]"), "margem", "?")
    um_erro(trocar(EXEMPLO, "- margem: 96 px [medido: ref-1]", "- margem: [medido: ref-1]"), "margem")


def test_rotulo_que_nao_existe(com_refs):
    um_erro(trocar(EXEMPLO, "[visto: ref-1 p3 p10; post-1 p2]", "[visto: ref-1 p3 p10; post-9 p2]"), "post-9", "cantos")


def test_pagina_que_nao_existe(com_refs):
    um_erro(trocar(EXEMPLO, "[medido: post-1 p2 p4 p6]", "[medido: post-1 p2 p4 p8]"), "p8", "post-1")
    um_erro(trocar(EXEMPLO, "[medido: post-1 p2 p4 p6]", "[medido: post-1 p2 x4]"), "x4")


def test_duvida_sem_pergunta(com_refs):
    texto = trocar(EXEMPLO, "- cantos: retos [visto: ref-1 p3 p10; post-1 p2]", "- cantos: retos [dúvida]")
    um_erro(texto, "cantos", "Dúvidas")


def test_duvida_em_aberto_grava_e_avisa(com_refs, tmp_path, capsys):
    texto = trocar(EXEMPLO, "- fonte que grita: Playfair Display 700, serifada de alto contraste [medido: ref-1]",
                   "- fonte que grita: Playfair Display 700, serifada de alto contraste [dúvida]")
    texto = trocar(texto, "- cantos: retos [visto: ref-1 p3 p10; post-1 p2]", "- cantos: retos [visto: post-1 p2] [dúvida]")
    texto += "- cantos: os cantos são retos mesmo, ou é a foto que corta?\n"
    assert ficha.conferir("Loja Verde", texto) == {"erros": [], "duvidas": ["fonte que grita", "cantos"]}
    arquivo = tmp_path / "estilo.md"
    arquivo.write_text(texto, encoding="utf-8")
    assert cli.main(["referencia", "estilo", "Loja Verde", "--gravar", str(arquivo)]) == 0
    saida = capsys.readouterr().out.splitlines()
    assert saida[0].endswith(os.path.join("loja-verde", "estilo.md"))
    assert saida[1] == "2 dúvidas em aberto: fonte que grita, cantos"


@pytest.mark.parametrize("antes,depois", [
    ("- caixa do título: alta", "- caixa do título: grande"),
    ("- cantos: retos", "- cantos: redondos"),
    ("- enfeite: medio", "- enfeite: muito"),
    ("- legibilidade: escurecer", "- legibilidade: clarear"),
    ("- película: fundo_escuro", "- película: cinza"),
])
def test_valor_fora_da_lista(com_refs, antes, depois):
    campo = antes[2:].split(":")[0]
    um_erro(trocar(EXEMPLO, antes, depois), campo)


def test_arroba_fora_da_assinatura(com_refs):
    um_erro(trocar(EXEMPLO, "- o selo antigo [dito]", "- o selo antigo do @perfilqualquer [dito]"), "@perfilqualquer")
    um_erro(trocar(EXEMPLO, "ficha: 2", "ficha: 2\nfeito a partir de @outraconta"), "@outraconta")
    # na assinatura pode
    assert erros(trocar(EXEMPLO, "arroba @suamarca", "arroba @suamarca.oficial")) == []


def test_ficha_sem_a_linha_da_versao(com_refs):
    um_erro(trocar(EXEMPLO, "ficha: 2\n", ""), "ficha: 2")
    um_erro(trocar(EXEMPLO, "ficha: 2\n", "ficha: 1\n"), "ficha: 2")


def test_gravar_com_erro_nao_grava(com_refs):
    with pytest.raises(ErroReferencia) as e:
        referencia.gravar_estilo("Loja Verde", trocar(EXEMPLO, "- cantos: retos [visto: ref-1 p3 p10; post-1 p2]",
                                                      "- cantos: retos"))
    assert "cantos" in str(e.value) and "\n" in str(e.value)
    assert referencia.estilo("Loja Verde") is None
    assert [n for n in os.listdir(os.path.join(com_refs, "marcas", "loja-verde")) if n != "referencias"] == []


# ---------------------------------------------------------------- a identidade

def test_identidade_sai_da_ficha():
    m = ficha.identidade(EXEMPLO)
    assert m == {
        "cores": {"fundo_claro": "#f4efe6", "fundo_escuro": "#1f2a24", "texto_claro": "#ffffff",
                  "texto_escuro": "#1f2a24", "acento": "#d9a441", "acento2": None},
        "fontes": {"grita": {"familia": "Playfair Display", "peso": 700},
                   "conversa": {"familia": "Work Sans", "peso": 400}},
        "titulo_caixa": "alta", "cantos": "retos", "enfeite": "medio", "legibilidade": "escurecer",
        "margem": 96, "texto": {"alvo": 28, "teto": 45},
        "assinatura": {"tipo": "arroba", "texto": "@suamarca", "posicao": "inf_esq"},
    }
    assert marca.validar(dict(m, nome="Loja Verde")) == []
    sem = ficha.identidade(trocar(EXEMPLO, "- assinatura: arroba @suamarca em inf_esq, uns 22 px, em todos os cards",
                                  "- assinatura: nenhuma"))
    assert sem["assinatura"] == {"tipo": "nenhuma"}


def test_identidade_pula_o_que_nao_entende():
    texto = trocar(EXEMPLO, "- fonte que grita: Playfair Display 700, serifada", "- fonte que grita: uma serifada fina")
    texto = trocar(texto, "- cantos: retos", "- cantos: meio a meio")
    texto = trocar(texto, "- margem: 96 px", "- margem: larga")
    texto = trocar(texto, "alvo 28, teto 45", "umas 30")
    texto = trocar(texto, "acento #d9a441", "acento dourado")
    texto = trocar(texto, "- assinatura: arroba @suamarca em inf_esq", "- assinatura: logo no canto")
    texto = trocar(texto, "- legibilidade: escurecer [visto: ref-1 p1 p7 p8]", "- legibilidade: degrade [dúvida]")
    m = ficha.identidade(texto)
    assert "grita" not in m["fontes"] and m["fontes"]["conversa"]["familia"] == "Work Sans"
    for campo in ("cantos", "margem", "texto", "assinatura", "legibilidade"):
        assert campo not in m, campo
    assert "acento" not in m["cores"] and m["cores"]["fundo_claro"] == "#f4efe6"
    assert marca.validar(dict(m, nome="x")) == []
    assert ficha.identidade("# Estilo antigo\n\nqualquer coisa\n") == {}


# ---------------------------------------------------------------- estilo antigo e linha de comando

def test_estilo_antigo_ainda_e_lido(dados, capsys):
    pasta = os.path.join(dados, "marcas", "loja-verde")
    os.makedirs(pasta)
    with open(os.path.join(pasta, "estilo.md"), "w", encoding="utf-8") as f:
        f.write("# Estilo\n\n## Identidade\n\nfio fino em volta\n")
    assert "fio fino" in referencia.estilo("Loja Verde")
    assert cli.main(["referencia", "estilo", "Loja Verde"]) == 0
    assert "fio fino" in capsys.readouterr().out
    assert cli.main(["referencia", "estilo", "Loja Verde", "--identidade"]) == 2
    assert "ficha" in capsys.readouterr().err


def test_cli_ficha_gravar_e_identidade(dados, tmp_path, capsys):
    guardar_carrossel(tmp_path, 1, "ref-1")
    refs_falsas(dados, "Loja Verde", {"post-1": 7})
    for n in range(2, 25):                      # o exemplo cita até a p21 de ref-1
        Image.new("RGB", (8, 10)).save(os.path.join(dados, "marcas", "loja-verde", "referencias", "ref-1",
                                                    "paginas", "p%03d.jpg" % n))
    assert cli.main(["referencia", "ficha", "Loja Verde"]) == 0
    saida = capsys.readouterr().out
    assert "# Estilo de Loja Verde" in saida and "## Dúvidas" in saida and "cores lisas" in saida

    assert cli.main(["referencia", "estilo", "Loja Verde", "--identidade"]) == 2   # ainda não tem ficha
    assert "cm referencia estilo" in capsys.readouterr().err

    arquivo = tmp_path / "estilo.md"
    arquivo.write_text(trocar(EXEMPLO, "- margem: 96 px", "- margem: ?"), encoding="utf-8")
    assert cli.main(["referencia", "estilo", "Loja Verde", "--gravar", str(arquivo)]) == 2
    assert "margem" in capsys.readouterr().err and referencia.estilo("Loja Verde") is None

    arquivo.write_text(EXEMPLO, encoding="utf-8")
    assert cli.main(["referencia", "estilo", "Loja Verde", "--gravar", str(arquivo)]) == 0
    assert capsys.readouterr().out.splitlines()[1] == "nenhuma dúvida em aberto"

    assert cli.main(["referencia", "estilo", "Loja Verde", "--identidade"]) == 0
    parcial = json.loads(capsys.readouterr().out)
    assert parcial["cores"]["acento"] == "#d9a441" and parcial["margem"] == 96
    assert cli.main(["marca", "criar", "Loja Verde", "--json", json.dumps(parcial)]) == 0
    capsys.readouterr()
    assert marca.ler("Loja Verde")["fontes"]["grita"] == {"familia": "Playfair Display", "peso": 700}

    assert cli.main(["referencia", "estilo", "Loja Verde"]) == 0
    assert capsys.readouterr().out.rstrip("\n") == EXEMPLO.rstrip("\n")
