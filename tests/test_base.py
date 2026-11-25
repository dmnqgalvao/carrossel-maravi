"""A base de design que a skill lê antes de compor: estrutura, esquemas, privacidade e exemplos.

Os exemplos em json dos documentos são conferidos contra o esquema de verdade (`projeto.validar`),
contra a lista de campos que o motor conhece e contra as regras do `conferir` que não dependem de medida."""

import ast
import importlib.util
import inspect
import json
import os
import re
import sys
import xml.etree.ElementTree as ET

import pytest

from motor import conferir, projeto

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SKILL = os.path.join(RAIZ, "plugins", "carrossel-maravi", "skills", "desenhar")
BASE = os.path.join(SKILL, "base")
ESQUEMAS = os.path.join(BASE, "esquemas")
GERADOR = os.path.join(RAIZ, "tools", "gerar_esquemas.py")

CASOS = ["personagem-e-fato", "lista-em-serie", "lista-no-card", "comparacao", "processo", "numero",
         "dado-denso", "frase-de-efeito", "pergunta-e-resposta", "prova", "historia", "texto-literario", "tecnico"]
RECEITAS = ["capa"] + CASOS + ["fecho"]
# formas que valem pra qualquer tipo de conteúdo: têm seção e esquema como as receitas, mas não são `tipo` de card
FORMAS = ["card-partido"]
PARTES = ["Quando", "Peças", "Variações", "Quanto cabe", "Esquema"]
CARD_L, CARD_A = 1080, 1350

# A lista de termos que não podem aparecer (nomes de quem serviu de referência) é privada:
# fica em `.termos-privados.txt` na raiz, fora do git. Uma expressão regular por linha; `#` é comentário.
TERMOS_PRIVADOS = os.path.join(RAIZ, ".termos-privados.txt")
ARROBA = re.compile(r"@\w{3,}")
ARROBA_GENERICA = "@suamarca"

# os campos que o motor conhece (projeto.py e app/card.js); `validar` deixa passar chave desconhecida
CAMPOS_CARD = {"id", "papel", "tipo", "fundo", "pecas"}
CAMPOS_FUNDO = {"cor": {"tipo", "cor"}, "foto": {"tipo", "arquivo", "enq", "trat"}}
CAMPOS_COMUNS = {"id", "tipo", "x", "y", "l", "a", "rot"}
CAMPOS_TEXTO = {"trechos", "tam", "papel", "entrelinha", "alinhamento", "caixa", "espaco_letras", "apoio", "sangra"}
CAMPOS_TRECHO = {"t", "voz", "peso", "italico", "sublinhado", "cor", "marca_texto"}
CAMPOS_PECA = {
    "texto": CAMPOS_TEXTO,
    "foto": {"arquivo", "enq", "trat", "raio"},
    "recorte": {"arquivo", "enq"},
    "forma": {"forma", "cor", "contorno", "raio"},
    "tarja": {"cor", "raio", "pad", "texto", "ancora"},
    "desenho": {"svg", "arquivo"},
}
CAMPOS_ENQ = {"x", "y", "zoom"}
CAMPOS_TRAT = {"escurecer", "degrade", "desfoque"} | set(projeto.AJUSTES_COR)


def _ler(*partes):
    with open(os.path.join(BASE, *partes), encoding="utf-8") as f:
        return f.read()


def _secoes(texto):
    """{título: corpo} de cada seção `## ` de um markdown (sem olhar dentro de blocos de código)."""
    secoes, atual, em_codigo = {}, None, False
    for linha in texto.splitlines():
        if linha.startswith("```"):
            em_codigo = not em_codigo
        if not em_codigo and linha.startswith("## "):
            atual = linha[3:].strip()
            secoes[atual] = []
        elif atual is not None:
            secoes[atual].append(linha)
    return {k: "\n".join(v) for k, v in secoes.items()}


def _parte(corpo, nome):
    """O trecho de uma receita que começa no rótulo `**nome**` e vai até o rótulo seguinte."""
    m = re.search(r"^\*\*%s[.:]?\*\*" % re.escape(nome), corpo, re.M)
    assert m, "falta a parte **%s**" % nome
    resto = corpo[m.end():]
    fim = re.search(r"^\*\*(%s)[.:]?\*\*" % "|".join(re.escape(p) for p in PARTES), resto, re.M)
    return resto[:fim.start()] if fim else resto


def _blocos_json(texto):
    return [json.loads(b) for b in re.findall(r"```json\n(.*?)```", texto, re.S)]


def _receitas():
    return _secoes(_ler("conteudo-para-forma.md"))


def _exemplos():
    """[(arquivo, card)] de todo bloco json dos três documentos."""
    saida = []
    for nome in ("regras.md", "conteudo-para-forma.md", "conceitos.md"):
        saida += [(nome, card) for card in _blocos_json(_ler(nome))]
    return saida


def _cobre_o_card(p):
    return p["x"] <= 0 and p["y"] <= 0 and p["x"] + p["l"] >= CARD_L and p["y"] + p["a"] >= CARD_A


def _paineis(card):
    """As formas que fazem de painel: retângulo cheio de cor, com pelo menos um quarto do card."""
    return [p for p in card.get("pecas", []) if p["tipo"] == "forma" and p["forma"] == "ret" and p.get("cor")
            and p["l"] * p["a"] >= 0.25 * CARD_L * CARD_A]


def _partido(card):
    """Card partido: fundo de cor, uma foto que não cobre o card inteiro e um painel liso."""
    fotos = [p for p in card.get("pecas", []) if p["tipo"] == "foto" and not _cobre_o_card(p)]
    return (card.get("fundo") or {}).get("tipo", "cor") == "cor" and bool(fotos) and bool(_paineis(card))


def _arranjo(card):
    """Em que parte do card o painel fica."""
    painel = _paineis(card)[0]
    if painel["l"] >= CARD_L:
        return "faixa em cima" if painel["y"] <= 0 else "faixa embaixo"
    return "painel à esquerda" if painel["x"] <= 0 else "painel à direita"


def _gerador():
    spec = importlib.util.spec_from_file_location("gerar_esquemas", GERADOR)
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo


# ---------------------------------------------------------------- estrutura

def test_treze_casos_mais_capa_e_fecho():
    secoes = _receitas()
    for slug in RECEITAS + FORMAS:
        assert slug in secoes, "falta a seção ## %s" % slug
        corpo = secoes[slug]
        posicoes = []
        for parte in PARTES:
            m = re.search(r"^\*\*%s[.:]?\*\*" % re.escape(parte), corpo, re.M)
            assert m, "%s: falta a parte **%s**" % (slug, parte)
            posicoes.append(m.start())
        assert posicoes == sorted(posicoes), "%s: as partes estão fora de ordem" % slug
        assert "(esquemas/%s.svg)" % slug in _parte(corpo, "Esquema"), "%s: falta o link do esquema" % slug


def test_cada_receita_diz_como_posicionar_e_como_muda_com_a_marca():
    for slug, corpo in _receitas().items():
        if slug not in RECEITAS:
            continue
        for termo in ("calma", "rosto", "seco", "medio", "enfeitado", "titulo_caixa"):
            assert termo in corpo, "%s: não fala de `%s`" % (slug, termo)
        assert _parte(corpo, "Variações").count("\n- ") >= 2, "%s: precisa de pelo menos duas variações" % slug
        assert re.search(r"\d+ (a \d+ )?palavras", _parte(corpo, "Quanto cabe")), "%s: quanto cabe, em palavras" % slug


def test_regras_tem_as_quatro_secoes():
    secoes = _secoes(_ler("regras.md"))
    for titulo in ("Sempre", "Depende da marca", "Medidas de partida", "Nunca"):
        assert titulo in secoes, "falta a seção ## %s" % titulo

    def numeros(titulo):
        return [int(n) for n in re.findall(r"^(\d+)\. ", secoes[titulo], re.M)]

    assert numeros("Sempre") == list(range(1, 16))
    assert numeros("Depende da marca") == list(range(16, 22))
    assert numeros("Nunca") == list(range(23, 31))
    for campo in ("fontes", "cores", "titulo_caixa", "legibilidade", "enfeite", "cantos", "assinatura",
                  "texto.alvo", "texto.teto", "margem", "observacoes"):
        assert campo in secoes["Depende da marca"], "Depende da marca: não cita o campo `%s`" % campo
    for nivel in ("seco", "medio", "enfeitado"):
        assert nivel in secoes["Depende da marca"]
    assert "108" in secoes["Medidas de partida"] and "|" in secoes["Medidas de partida"]


def test_regras_dizem_o_que_o_conferir_pega():
    """Os códigos saem do módulo: regra nova no `conferir` sem linha em `regras.md` quebra aqui."""
    texto = _ler("regras.md")
    codigos = [f.__name__.lstrip("_").upper() for f in conferir.REGRAS]
    assert all(re.match(r"^[EA]\d+$", c) for c in codigos) and {"E1", "A9", "A10", "A11"} <= set(codigos)
    for codigo in codigos:
        assert re.search(r"`conferir %s`" % codigo, texto), "regras.md não diz que regra o %s do conferir confere" % codigo
    assert "só o olho" in texto


def test_conceitos_ensina_o_metodo_com_doze_exemplos():
    texto = _ler("conceitos.md")
    tabelas = [t.strip().splitlines() for t in re.findall(r"(?:^\|.*\n)+", texto, re.M)]
    tabelas = [t for t in tabelas if "gancho" in t[0].lower()]
    assert len(tabelas) == 1, "conceitos.md precisa de uma tabela de exemplos que começa pela coluna do gancho"
    cabecalho = [c.strip().lower() for c in tabelas[0][0].strip("|").split("|")]
    assert len(cabecalho) == 3 and "gancho" in cabecalho[0] and "motivo" in cabecalho[1]
    exemplos = tabelas[0][2:]
    assert len(exemplos) == 12
    for l in exemplos:
        colunas = l.strip("|").split("|")
        assert len(colunas) == 3 and all(c.strip() for c in colunas), "exemplo fora das três colunas: %s" % l
    assert "regra 22" in texto
    for termo in ("capa", "fecho", "projeto.conceito"):
        assert termo in texto
    assert any("não forçar" in t.lower() for t in _secoes(texto)), "falta a seção de quando não forçar um conceito"


def test_tamanho_cabe_na_leitura():
    """O modelo lê os três inteiros a cada carrossel, e consulta a página de campos."""
    for nome, teto in (("regras.md", 250), ("conteudo-para-forma.md", 900), ("conceitos.md", 200),
                       ("referencia.md", 150), ("pecas.md", 160)):
        assert len(_ler(nome).splitlines()) <= teto, "%s passou de %d linhas" % (nome, teto)


def test_referencia_tem_as_secoes():
    """Os oito pontos de `referencia.md`, em ordem, e os comandos e seções do `estilo.md` que o modelo vai citar."""
    texto = _ler("referencia.md")
    titulos = list(_secoes(texto))
    esperado = ["De onde vêm", "Guardar", "O que separar", "Medir", "O que perguntar", "Escrever o estilo",
                "Como usar depois", "Limite ético"]
    assert len(titulos) == 8, titulos
    for n, (titulo, trecho) in enumerate(zip(titulos, esperado), 1):
        assert titulo.startswith("%d. " % n) and trecho in titulo, "ponto %d: %r" % (n, titulo)
    for comando in ("cm referencia guardar", "cm referencia estilo", "cm referencia listar", "--gravar",
                    "--paginas", "cm marca criar", "estilo.md"):
        assert comando in texto, "referencia.md não cita `%s`" % comando
    for secao in ("Identidade", "Capa", "Miolo", "Fecho", "Ritmo", "Fotos", "Recursos", "Nunca", "Medidas"):
        assert "`## %s`" % secao in texto, "referencia.md não descreve a seção %s do estilo.md" % secao
    for termo in ("medidas.json", "folhas", "50 páginas", "600 páginas", "estimativa", "E1", "E2", "E3", "regras.md"):
        assert termo in texto, "referencia.md não fala de %s" % termo


# ---------------------------------------------------------------- o que o motor sabe fazer com a foto e a marca

def _trats(card):
    """Todo `trat` de foto do card: o do fundo e o de cada peça foto."""
    fundo = card.get("fundo") or {}
    return [fundo.get("trat") or {}] + [p.get("trat") or {} for p in card.get("pecas", []) if p["tipo"] == "foto"]


def test_regras_ensina_os_ajustes_de_cor():
    texto = _ler("regras.md")
    assert sorted(projeto.AJUSTES_COR) == ["brilho", "contraste", "realces", "saturacao", "sombras"]
    for campo in projeto.AJUSTES_COR:
        assert "`%s`" % campo in texto, "regras.md não ensina o ajuste `%s`" % campo
    for termo in ("escurecer", "degrade", "preto e branco"):
        assert termo in texto


def test_comparacao_tem_exemplo_em_preto_e_branco():
    cards = _blocos_json(_receitas()["comparacao"])
    assert any(t.get("saturacao") == 0 for card in cards for t in _trats(card)), \
        "a receita comparacao precisa de um exemplo com saturacao 0 de um lado"
    assert any(t.get("saturacao", 1) == 1 for t in _trats(cards[0])[1:]), "e o outro lado fica em cor"


NEGA_PB = re.compile(r"\b(não|nao|sem|nem|nunca)\b[^.\n]{0,40}\b(preto e branco|p&b)\b"
                     r"|\b(preto e branco|p&b)\b[^.\n]{0,30}\b(não|nao)\b (existe|tem|dá|funciona)", re.I)


def test_ninguem_diz_que_nao_tem_preto_e_branco():
    for nome in ("regras.md", "conteudo-para-forma.md", "conceitos.md"):
        m = NEGA_PB.search(_ler(nome))
        assert not m, "%s ainda diz que não há preto e branco: %r" % (nome, m.group(0))
    assert NEGA_PB.search("O motor não faz preto e branco; apagar é escurecer.")
    assert not NEGA_PB.search("Preto e branco é `saturacao: 0`. Não precisa de mais nada.")


def test_logo_e_elementos_tem_caminho_certo():
    texto = _ler("regras.md")
    for caminho in ("marca/logo", "marca/elementos/"):
        assert caminho in texto, "regras.md não diz onde fica `%s`" % caminho
    assert "cm marca aplicar" in texto and "cm marca mostrar" in texto


def test_assinatura_tem_as_seis_posicoes():
    from motor import marca
    secao = _secoes(_ler("regras.md"))["Depende da marca"]
    assert len(marca.POSICOES) == 6
    for posicao in marca.POSICOES:
        assert "`%s`" % posicao in secao, "a regra da assinatura não dá a posição `%s`" % posicao


# ---------------------------------------------------------------- precisão do que os documentos afirmam

DOCS = ("regras.md", "conteudo-para-forma.md", "conceitos.md")


def test_recorte_sai_igual_a_foto_sem_limite_de_escurecer():
    """O recorte leva o tratamento inteiro da foto de origem: não há mais limite de escurecimento."""
    for nome in DOCS:
        texto = _ler(nome)
        assert "0,25" not in texto, "%s ainda traz o limite de 0,25" % nome
        m = re.search(r"(mas não|não herda|nem)[^.\n]{0,30}`escurecer`", texto)
        assert not m, "%s ainda diz que o recorte não leva o escurecer: %r" % (nome, m.group(0))
    capa = _receitas()["capa"]
    for termo in ("`recorte`", "`desfoque`", "`escurecer`", "`degrade`", "`fundo`"):
        assert termo in _parte(capa, "Variações"), "a variação do recorte não fala de %s" % termo


def test_o_caminho_do_recorte_tem_exemplo_concreto():
    texto = _ler("conteudo-para-forma.md")
    assert "`fotos/.analise/capa.jpg.recorte.png`" in texto and "`fotos/capa.jpg`" in texto


def test_desenho_diz_que_o_svg_e_limpo_e_sem_internet():
    texto = _ler("conceitos.md")
    for termo in ("internet", "script"):
        assert termo in texto, "conceitos.md não fala de %s no svg de um desenho" % termo


def test_realces_nao_promete_salvar_area_estourada():
    texto = _ler("regras.md")
    assert "segura o que está estourado" not in texto
    assert "continua branco" in texto


def test_regra_20_da_as_contas_do_logo():
    secao = _secoes(_ler("regras.md"))["Depende da marca"]
    for conta in ("540 − l ÷ 2", "972 − l", "1280 − a"):
        assert conta in secao, "a regra da assinatura não dá a conta `%s`" % conta
    assert "proporção do arquivo" in secao


def _faixas(padrao, texto):
    m = re.search(padrao, texto)
    assert m, "não achei as faixas no texto: %s" % padrao
    return [int(n) for n in m.groups()]


def test_historia_nao_admite_razao_abaixo_da_tabela():
    """Qualquer par tirado das faixas da receita respeita a razão título ÷ corpo das medidas de partida."""
    historia = _receitas()["historia"]
    c0, c1, f0, f1 = _faixas(r"contexto de (\d+) a (\d+), frase forte de (\d+) a (\d+)", historia)
    assert f0 / float(c1) >= 1.5 and f1 / float(c0) <= 2, "historia: as faixas admitem razão fora de 1,5 a 2"
    (_, _, t0, t1, b0, b1), = [f for f in _escala() if f[0] == 16]
    assert t0 <= f0 and f1 <= t1, "historia: frase forte fora da faixa de título de 16 a 30 palavras"
    assert b0 <= c0 and c1 <= b1, "historia: contexto fora da faixa de corpo de 16 a 30 palavras"
    # em caixa alta vale a exceção escrita em regras.md: título até 46 e razão a partir de 1,25
    f0, f1, c0, c1 = _faixas(r"frase forte desce pra (\d+) a (\d+) e o contexto pra (\d+) a (\d+)", historia)
    excecao = _secoes(_ler("regras.md"))["Medidas de partida"]
    assert "caixa alta" in excecao and "até 46" in excecao and "1,25" in excecao
    assert f0 >= 46 and f0 / float(c1) >= 1.25 and c0 >= 36


def test_tarja_de_titulo_segue_o_tamanho_de_titulo():
    """A linha da tarja na tabela de medidas não pode contradizer as receitas que põem título em tarja,
    e dá a proporção de partida pra frase de apoio não ficar miúda ao lado de um título grande."""
    medidas = _secoes(_ler("regras.md"))["Medidas de partida"]
    linha = [l for l in medidas.splitlines() if l.startswith("| texto dentro de tarja")]
    assert len(linha) == 1 and "título" in linha[0]
    assert "30 a 46" not in linha[0], "a faixa antiga deixava a tarja miúda"
    assert re.search(r"\d+% a \d+% do título", linha[0]), "falta a proporção da tarja em relação ao título do card"


# ---------------------------------------------------------------- a letra do tamanho certo

TIPOGRAFICO_QUIETO = "texto-literario"
# receitas em que o título não sai da escala: a capa (palavra-chave de 2 a 4 vezes o resto), o número
# (o algarismo é o card) e a comparação (dois blocos iguais dividem a altura)
TITULO_FORA_DA_ESCALA = ("capa", "numero", "comparacao")
GLIFO_GIGANTE = 200   # título de uma palavra só deste tamanho pra cima é a letra ou o número que carrega o card


def _escala():
    """[(de, até, título mín, título máx, corpo mín, corpo máx)] da tabela por quantidade de texto de `regras.md`."""
    medidas = _secoes(_ler("regras.md"))["Medidas de partida"]
    faixas = []
    for de, ate, t0, t1, b0, b1 in re.findall(
            r"^\| (?:até|(\d+) a) (\d+) \| (\d+) a (\d+) \| (\d+) a (\d+) \|$", medidas, re.M):
        faixas.append((int(de or 0), int(ate), int(t0), int(t1), int(b0), int(b1)))
    return faixas


def _textos(card):
    """[(papel, tam, palavras)] de cada texto e tarja do card."""
    saida = []
    for p in card.get("pecas", []):
        campos = p if p["tipo"] == "texto" else p.get("texto") if p["tipo"] == "tarja" else None
        if campos:
            saida.append((campos["papel"], campos["tam"], sum(len(tr["t"].split()) for tr in campos["trechos"])))
    return saida


def _tem_foto(card):
    return (card.get("fundo") or {}).get("tipo") == "foto" or any(p["tipo"] == "foto" for p in card.get("pecas", []))


def _tipograficos():
    """[(slug, card)] dos exemplos só de tipografia: fundo de cor, sem foto, fora o card quieto."""
    saida = []
    for slug, corpo in _receitas().items():
        for card in _blocos_json(corpo) if slug in RECEITAS else []:
            so_cor = (card.get("fundo") or {}).get("tipo", "cor") == "cor"
            if so_cor and not any(p["tipo"] == "foto" for p in card["pecas"]) and card.get("tipo") != TIPOGRAFICO_QUIETO:
                saida.append((slug, card))
    return saida


def test_medidas_tem_a_escala_por_quantidade_de_texto():
    assert _escala() == [(0, 15, 90, 140, 44, 56), (16, 30, 68, 96, 40, 48), (31, 50, 55, 68, 36, 42)]
    texto = _ler("regras.md")
    assert "O texto ocupa o card" in texto, "regras.md não traz o princípio do texto que ocupa o card"
    for termo in ("metade a dois terços", "área calma", "texto-literario", "38%", "`cm medir`"):
        assert termo in texto, "o princípio do texto que ocupa o card não fala de %s" % termo


def test_exemplos_seguem_a_escala():
    """Título e corpo de cada exemplo ficam na faixa da quantidade de texto do card (assinatura e detalhe fora)."""
    escala = _escala()
    assert escala, "não achei a tabela da escala em regras.md"
    vistos = 0
    for slug, corpo in _receitas().items():
        for card in _blocos_json(corpo) if slug in RECEITAS + FORMAS else []:
            if card.get("tipo") == TIPOGRAFICO_QUIETO:
                continue
            textos = _textos(card)
            palavras = sum(n for papel, _, n in textos if papel != "assinatura")
            faixa = [f for f in escala if f[0] <= palavras <= f[1]]
            assert len(faixa) == 1, "%s: %d palavras não cabem em faixa nenhuma" % (slug, palavras)
            _, _, t0, t1, b0, b1 = faixa[0]
            for papel, tam, n in textos:
                gigante = n == 1 and tam >= GLIFO_GIGANTE
                if papel == "titulo" and slug not in TITULO_FORA_DA_ESCALA and not gigante:
                    assert t0 <= tam <= t1, "%s (%d palavras): título %s fora de %d a %d" % (slug, palavras, tam, t0, t1)
                if papel == "corpo" and slug != "capa":
                    assert b0 <= tam <= b1, "%s (%d palavras): corpo %s fora de %d a %d" % (slug, palavras, tam, b0, b1)
            vistos += 1
    assert vistos >= len(RECEITAS) - 1


def test_corpo_de_card_com_foto_e_pouco_texto_fica_no_alto_da_faixa():
    """Card com foto e até 30 palavras: corpo de 44 pra cima (linha larga com letra pequena é o defeito)."""
    medidas = _secoes(_ler("regras.md"))["Medidas de partida"]
    assert re.search(r"até 30 palavras[^.\n]*44", medidas), "Medidas de partida não dá o corpo do card com foto"
    assert "linha larga com letra pequena" in _ler("regras.md").lower()
    vistos = 0
    for slug, corpo in _receitas().items():
        for card in _blocos_json(corpo) if slug in RECEITAS + FORMAS else []:
            soltos = [p for p in card["pecas"] if p["tipo"] == "texto" and p["papel"] == "corpo"]
            palavras = sum(n for papel, _, n in _textos(card) if papel != "assinatura")
            if not _tem_foto(card) or palavras > 30 or not soltos:
                continue
            for p in soltos:
                assert p["tam"] >= 44, "%s (%d palavras, com foto): corpo %s abaixo de 44" % (slug, palavras, p["tam"])
            vistos += 1
    assert vistos >= 5


@pytest.mark.navegador
def test_receitas_tipograficas_ocupam_o_card(tmp_path, dados):
    """Medido de verdade: nenhum exemplo só de tipografia dispara o A9, e o texto ocupa pelo menos metade da altura."""
    from motor import render
    exemplos = _tipograficos()
    assert set(s for s, _ in exemplos) >= {"lista-no-card", "processo", "numero", "frase-de-efeito", "pergunta-e-resposta"}
    cards = [dict(card, id="c%d" % i, pecas=[dict(p, id="p%d" % j) for j, p in enumerate(card["pecas"], 1)])
             for i, (_, card) in enumerate(exemplos, 1)]
    pasta = str(tmp_path / "prj")
    projeto.gravar(pasta, {"versao": 1, "nome": "receitas", "marca": {}, "cards": cards})
    achados = [a for a in conferir.rodar(pasta) if a["regra"] in ("A9", "E5", "E6")]
    assert achados == [], [a["msg"] for a in achados]
    medidas = render.medir(pasta)
    for (slug, _), card in zip(exemplos, cards):
        # só título e corpo: a fonte do dado no pé e a assinatura não enchem o card
        conta = set(p["id"] for p in card["pecas"]
                    if (p.get("texto") or p).get("papel") in ("titulo", "corpo"))
        caixas = [m for m in medidas if m["card"] == card["id"] and m["peca"] in conta]
        altura = max(m["y"] + m["a"] for m in caixas) - min(m["y"] for m in caixas)
        assert altura >= 0.5 * 1350, "%s: o texto ocupa só %d%% da altura do card" % (slug, 100 * altura / 1350)


# ---------------------------------------------------------------- o que a primeira prova ensinou

def _linha_da_regra(n):
    """O parágrafo da regra `n` de `regras.md` (com a tabela e as linhas recuadas que vêm junto)."""
    m = re.search(r"^%d\. .*?(?=^\d+\. |^## |\Z)" % n, _ler("regras.md"), re.M | re.S)
    assert m, "não achei a regra %d" % n
    return m.group(0)


def _conjunto(card):
    """As peças de texto do card, na ordem, sem posição: papel, tamanho, entrelinha e voz e peso de cada trecho."""
    return [(p["papel"], p["tam"], p.get("entrelinha"), [(tr["voz"], tr.get("peso")) for tr in p["trechos"]])
            for p in card["pecas"] if p["tipo"] == "texto" and p["papel"] != "assinatura"]


def _lugares(card):
    return [(p["x"], p["y"]) for p in card["pecas"] if p["tipo"] == "texto" and p["papel"] != "assinatura"]


def test_card_partido_tem_receita_e_dois_exemplos():
    secoes = _receitas()
    assert "card-partido" in secoes, "falta a seção ## card-partido"
    assert list(secoes).index("card-partido") < list(secoes).index("capa"), "o card partido vem antes das receitas"
    corpo = secoes["card-partido"]
    partidos = [c for c in _blocos_json(corpo) if _partido(c)]
    assert len(partidos) >= 2, "pelo menos dois exemplos com foto numa parte e painel liso na outra"
    assert len(set(_arranjo(c) for c in partidos)) >= 2, "os exemplos mostram arranjos diferentes"
    for card in partidos:
        painel = _paineis(card)[0]
        assert card["fundo"]["cor"] == painel["cor"], "o fundo do card leva a cor do painel"
        for p in card["pecas"]:
            if p["tipo"] != "texto":
                continue
            dentro = (painel["x"] <= p["x"] and p["x"] + p["l"] <= painel["x"] + painel["l"]
                      and painel["y"] <= p["y"] < painel["y"] + painel["a"])
            assert dentro, "%s: o texto %r fica no painel, não na foto" % (_arranjo(card), p["trechos"][0]["t"][:20])
    for termo in ("painel à esquerda", "painel à direita", "foto em cima", "foto embaixo", "`enq`", "emenda",
                  "paleta", "atravessa", "A10", "não é um `tipo`"):
        assert termo in corpo, "a receita do card partido não fala de %s" % termo
    # os quatro arranjos têm exemplo em algum lugar do documento
    assert set(_arranjo(c) for _, c in _exemplos() if _partido(c)) == {
        "painel à esquerda", "painel à direita", "faixa em cima", "faixa embaixo"}


def test_escada_poe_o_card_partido_antes_do_tratamento():
    """Sobre foto: área calma; senão card partido; foto cheia com o modo da marca só quando a foto fica inteira."""
    antes = _receitas()["Antes de posicionar: o que a foto diz"]
    degraus = [antes.find(t) for t in ("**(a)", "**(b)", "**(c)")]
    assert -1 not in degraus and degraus == sorted(degraus), "faltam os três degraus da escada, em ordem"
    a, b, c = [antes[i:].split("\n")[0] for i in degraus]   # cada degrau é um item da lista, numa linha só
    assert "área calma" in a and "card partido" in b and "legibilidade" in c
    assert "legibilidade" not in a + b, "o modo de legibilidade só entra no último degrau"
    for termo in ("capa", "fecho", "contraste", "assunto"):
        assert termo in c, "o último degrau não fala de %s" % termo
    for nome in DOCS:
        m = re.search(r"aplique o modo de legibilidade|Sem área calma: modo de legibilidade", _ler(nome))
        assert not m, "%s ainda manda tratar a foto antes de partir o card: %r" % (nome, m.group(0))


def test_legibilidade_e_o_padrao_e_nao_o_unico_modo():
    regra = _linha_da_regra(18)
    for termo in ("padrão", "card partido", "`suporte`", "inteira"):
        assert termo in regra, "a regra 18 não fala de %s" % termo
    regra10 = _linha_da_regra(10)
    assert "card partido" in regra10 and "`conferir A10`" in regra10


def test_ritmo_alterna_foto_cheia_e_card_partido():
    regra = _linha_da_regra(15)
    for termo in ("card partido", "claro", "escuro", "três cards seguidos", "pé do card", "`conferir A8`", "`conferir A7`"):
        assert termo in regra, "a regra 15 não fala de %s" % termo
    sequencia = _ler("conteudo-para-forma.md").split("## Antes de posicionar")[0]
    for termo in ("foto cheia", "card partido", "A8"):
        assert termo in sequencia, "o bloco de ritmo de conteudo-para-forma.md não fala de %s" % termo


def test_serie_ensina_conjunto_fixo_e_composicao_que_gira():
    corpo = _receitas()["lista-em-serie"]
    cards = [c for c in _blocos_json(corpo) if c.get("tipo") == "lista"]
    cheias = [c for c in cards if c["fundo"]["tipo"] == "foto"]
    partidos = [c for c in cards if _partido(c)]
    assert cheias and partidos, "a série mostra um item em foto cheia e um em card partido"
    assert len(_conjunto(cheias[0])) >= 3
    assert _conjunto(cheias[0]) == _conjunto(partidos[0]), "o conjunto de texto é o mesmo nos dois itens"
    assert _lugares(cheias[0]) != _lugares(partidos[0]), "e a composição muda de um pro outro"
    for termo in ("conjunto", "gira", "mesmo enquadramento", "composição"):
        assert termo in corpo, "a receita da série não fala de %s" % termo
    velha = re.compile(r"repete\w* o layout|repetido igual|mesmo layout com a foto mudando|um layout só", re.I)
    for nome in DOCS + ("referencia.md",):
        m = velha.search(_ler(nome))
        assert not m, "%s ainda diz que a série repete o layout: %r" % (nome, m.group(0))


def test_capa_fica_com_o_unico_rosto():
    regra = _linha_da_regra(13)
    for termo in ("só uma", "capa", "atmosfera", "duas ou mais"):
        assert termo in regra, "a regra 13 não fala de %s" % termo
    fecho = _parte(_receitas()["fecho"], "Peças")
    assert "atmosfera" in fecho and "só uma" in fecho
    assert "de preferência o rosto da capa" not in _ler("conteudo-para-forma.md")
    sequencia = _ler("conteudo-para-forma.md").split("## Antes de posicionar")[0]
    assert re.search(r"só uma[^.\n]*rosto[^.\n]*capa", sequencia), "o casamento de fotos e cards não dá o rosto único à capa"


def _celulas(linha):
    return [c.strip() for c in linha.strip().strip("|").split("|")]


def test_seco_permite_cor_de_acento_na_palavra_que_carrega():
    regra = _linha_da_regra(21)
    tabela = [_celulas(l) for l in regra.splitlines() if l.strip().startswith("|")]
    coluna = tabela[0].index("`seco`")
    destaque, = [l for l in tabela if l[0] == "destaque"]
    assert "acento" in destaque[coluna] and "único" in destaque[coluna], "o seco não permite a cor de acento: %r" % destaque[coluna]
    velha = re.compile(r"`seco`: [^.\n]*(o destaque é só|nada mais|na cor do texto, e o destaque)")
    for nome in DOCS:
        m = velha.search(_ler(nome))
        assert not m, "%s ainda proíbe cor no seco: %r" % (nome, m.group(0))
    for slug in ("capa", "numero", "frase-de-efeito"):
        marca = [l for l in _receitas()[slug].splitlines() if l.startswith("- *Marca:*")][0]
        seco = re.search(r"`seco`: ([^.]*)\.", marca).group(1)
        assert "acento" in seco, "%s: a linha do seco não diz onde a cor de acento pode entrar" % slug


def test_traco_fixo_da_marca_tem_onde_morar():
    """Moldura, faixa ou canto que a marca usa sempre: escrito nas observações ou no estilo, desenhado com forma."""
    regras = _secoes(_ler("regras.md"))["Depende da marca"]
    tracos = [l for l in regras.splitlines() if "moldura" in l and "`observacoes`" in l]
    assert len(tracos) == 1, "falta a linha do traço fixo da marca (moldura, faixa, canto)"
    for termo in ("`estilo.md`", "`forma`", "`contorno`"):
        assert termo in tracos[0], "a linha do traço fixo da marca não fala de %s" % termo
    assert "moldura" in _ler("referencia.md")


def _texto_constante(no):
    """A string de um nó `ast` que é um literal de texto (ou o índice que embrulha um, no Python 3.8); senão None."""
    no = getattr(no, "value", no) if type(no).__name__ == "Index" else no
    return no.value if isinstance(no, ast.Constant) and isinstance(no.value, str) else None


def _campos_que_a_validacao_le():
    """Todo nome de campo que `projeto.validar` confere, tirado do código da validação (e não de uma lista daqui)."""
    campos = set(projeto.AJUSTES_COR)
    for func in ast.walk(ast.parse(inspect.getsource(projeto))):
        if not (isinstance(func, ast.FunctionDef) and (func.name.startswith("_val_") or func.name == "validar")):
            continue
        for no in ast.walk(func):
            achados = []
            if isinstance(no, ast.Call) and getattr(no.func, "id", "") == "_checar":
                achados.append(no.args[3])                         # _checar(erros, caminho, obj, "campo", …)
            elif isinstance(no, ast.Call) and getattr(no.func, "attr", "") == "get" and no.args:
                achados.append(no.args[0])                         # obj.get("campo")
            elif isinstance(no, ast.For) and isinstance(no.iter, ast.Tuple):
                achados += no.iter.elts                            # for k in ("x", "y", "zoom")
            elif isinstance(no, ast.Compare) and any(isinstance(o, (ast.In, ast.NotIn)) for o in no.ops):
                achados.append(no.left)                            # "campo" in obj
            elif isinstance(no, ast.Subscript):
                achados.append(no.slice)                           # obj["campo"]
            campos |= set(t for t in map(_texto_constante, achados) if t)
    return campos


def test_pecas_md_cobre_todos_os_campos():
    texto = _ler("pecas.md")
    campos = _campos_que_a_validacao_le()
    assert {"papel", "fundo", "enq", "zoom", "trat", "escurecer", "saturacao", "trechos", "marca_texto", "espaco_letras",
            "apoio", "sangra", "contorno", "esp", "ancora", "pad", "svg", "rot", "formato", "conceito"} <= campos
    assert len(campos) >= 50 and all(re.match(r"^[a-z_]+$", c) for c in campos), sorted(campos)
    for campo in sorted(campos):
        assert "`%s`" % campo in texto, "pecas.md não explica o campo `%s`" % campo
    valores = (projeto.PAPEIS_CARD + projeto.TIPOS_PECA + projeto.PAPEIS_TEXTO + projeto.VOZES + projeto.ALINHAMENTOS
               + projeto.CAIXAS + projeto.FORMAS + projeto.NOMES_PALETA + ("sombra",))
    for valor in valores:
        assert "`%s`" % valor in texto, "pecas.md não dá o valor `%s`" % valor
    for titulo in ("Card", "Fundo", "Texto", "Foto", "Recorte", "Forma", "Tarja", "Desenho"):
        assert any(t.startswith(titulo) for t in _secoes(texto)), "pecas.md não tem a seção %s" % titulo


def _foto_movimentada(semente):
    """Manchas de claro e escuro de 16 px no quadro inteiro: uma foto cheia de detalhe, sem área calma."""
    import numpy as np
    from PIL import Image
    base = np.random.RandomState(semente).randint(28, 229, size=(85, 68)).astype("uint8")
    return Image.fromarray(base).resize((1088, 1360), Image.NEAREST).crop((0, 0, CARD_L, CARD_A)).convert("RGB")


def _medir_e_conferir(pasta, cards, fotos):
    from motor import render
    projeto.gravar(pasta, {"versao": 1, "nome": "partidos", "marca": {}, "cards": cards})
    with render.Sessao(pasta) as s:
        medidas = s.medir()
        fundos = {c["id"]: s.fundo_sem_texto(c["id"]) for c in cards}
        return conferir.regras(s.projeto, medidas, {}, fundos, fotos)


@pytest.mark.navegador
def test_exemplos_de_card_partido_sem_a10_nem_a11(tmp_path, dados):
    """Medido de verdade, com a foto cheia de detalhe: o texto de todo card partido está no painel liso."""
    exemplos = [card for _, card in _exemplos() if _partido(card)]
    assert len(exemplos) >= 4
    cards = [dict(card, id="c%d" % i, pecas=[dict(p, id="p%d" % j) for j, p in enumerate(card["pecas"], 1)])
             for i, card in enumerate(exemplos, 1)]
    pasta = str(tmp_path / "prj")
    os.makedirs(os.path.join(pasta, "fotos"))
    fotos = {}
    for card in cards:
        for p in card["pecas"]:
            if p["tipo"] == "foto" and p["arquivo"] not in fotos:
                fotos[p["arquivo"]] = _foto_movimentada(len(fotos))
                fotos[p["arquivo"]].save(os.path.join(pasta, p["arquivo"]), quality=92)
    achados = _medir_e_conferir(pasta, cards, fotos)
    ruins = [a for a in achados if a["nivel"] == "erro" or a["regra"] in ("A10", "A11")]
    assert ruins == [], [a["msg"] for a in ruins]
    # a contraprova: os mesmos textos com a mesma foto no card todo, sem painel, disparam o A10 em todos os cards
    cheios = [dict(card, fundo={"tipo": "foto", "arquivo": [p for p in card["pecas"] if p["tipo"] == "foto"][0]["arquivo"]},
                   pecas=[p for p in card["pecas"] if p["tipo"] == "texto"]) for card in cards]
    achados = _medir_e_conferir(pasta, cheios, fotos)
    assert set(a["card"] for a in achados if a["regra"] == "A10") == set(c["id"] for c in cards)


# ---------------------------------------------------------------- esquemas

def test_esquemas_existem_e_sao_1080x1350():
    for slug in RECEITAS + FORMAS:
        caminho = os.path.join(ESQUEMAS, slug + ".svg")
        assert os.path.exists(caminho), "falta o esquema %s.svg" % slug
        with open(caminho, encoding="utf-8") as f:
            svg = f.read()
        assert 'viewBox="0 0 1080 1350"' in svg
        ET.fromstring(svg)  # é XML bem formado
        for cor in re.findall(r"#[0-9a-fA-F]{6}\b", svg):
            assert cor[1:3] == cor[3:5] == cor[5:7], "%s.svg: %s não é cinza" % (slug, cor)
    sobrando = set(n for n in os.listdir(ESQUEMAS) if not n.startswith(".")) - set(s + ".svg" for s in RECEITAS + FORMAS)
    assert not sobrando, "esquema sem receita: %s" % ", ".join(sorted(sobrando))


def test_esquemas_correspondem_ao_exemplo_da_receita():
    gerador = _gerador()
    secoes = _receitas()
    for slug in RECEITAS + FORMAS:
        card = _blocos_json(_parte(secoes[slug], "Peças"))[0]
        with open(os.path.join(ESQUEMAS, slug + ".svg"), encoding="utf-8") as f:
            svg = f.read()
        assert len(re.findall(r'class="peca', svg)) == len(card["pecas"]), "%s.svg: caixas diferentes do exemplo" % slug
        assert svg == gerador.svg(card, slug), "%s.svg está velho: rode python tools/gerar_esquemas.py" % slug


# ---------------------------------------------------------------- privacidade

def _arquivos_publicos():
    """Tudo que a skill publica de texto de design: `base/` inteira e o `SKILL.md`, quando existir."""
    arquivos = []
    for pasta, _, nomes in os.walk(BASE):
        arquivos += [os.path.join(pasta, n) for n in nomes if not n.startswith(".")]
    skill_md = os.path.join(SKILL, "SKILL.md")
    if os.path.exists(skill_md):  # só existe depois da Task 9
        arquivos.append(skill_md)
    return arquivos


def _termos_privados():
    """As expressões da lista privada; None se o arquivo não está nesta máquina."""
    if not os.path.exists(TERMOS_PRIVADOS):
        return None
    with open(TERMOS_PRIVADOS, encoding="utf-8") as f:
        linhas = [l.strip() for l in f.read().splitlines()]
    return [l for l in linhas if l and not l.startswith("#")]


def _achados(arquivos, padroes):
    """[(arquivo, trecho)] de cada lugar em que um dos padrões casa, sem diferenciar maiúsculas."""
    achados = []
    for caminho in arquivos:
        with open(caminho, encoding="utf-8") as f:
            texto = f.read()
        for padrao in padroes:
            m = re.search(padrao, texto, re.I)
            if m:
                achados.append((os.path.basename(caminho), m.group(0)))
    return achados


def _arrobas(texto):
    return ARROBA.findall(texto.replace(ARROBA_GENERICA, ""))


def test_sem_nome_de_cliente():
    padroes = _termos_privados()
    if padroes is None:
        pytest.skip("a lista privada de termos (%s) não está nesta máquina" % os.path.basename(TERMOS_PRIVADOS))
    assert padroes, "a lista privada de termos está vazia"
    arquivos = _arquivos_publicos()
    assert len(arquivos) >= 3 + len(RECEITAS)
    assert _achados(arquivos, padroes) == []


def test_sem_nome_de_cliente_pula_quando_a_lista_nao_existe(monkeypatch, tmp_path):
    monkeypatch.setattr(sys.modules[__name__], "TERMOS_PRIVADOS", str(tmp_path / "nao-existe.txt"))
    with pytest.raises(pytest.skip.Exception, match="lista privada"):
        test_sem_nome_de_cliente()


def test_a_lista_privada_aceita_comentario_e_pega_o_termo(monkeypatch, tmp_path):
    lista = tmp_path / "termos.txt"
    lista.write_text("# comentário\n\n\\bzorblax\\b\n  quixote sa  \n", encoding="utf-8")
    monkeypatch.setattr(sys.modules[__name__], "TERMOS_PRIVADOS", str(lista))
    assert _termos_privados() == ["\\bzorblax\\b", "quixote sa"]
    limpo, sujo = tmp_path / "limpo.md", tmp_path / "sujo.md"
    limpo.write_text("o zorblaxo passou, e o quixote também", encoding="utf-8")
    sujo.write_text("feito pra Zorblax e pra QUIXOTE SA", encoding="utf-8")
    assert _achados([str(limpo)], _termos_privados()) == []
    assert _achados([str(sujo)], _termos_privados()) == [("sujo.md", "Zorblax"), ("sujo.md", "QUIXOTE SA")]


def test_sem_arroba_de_verdade():
    for caminho in _arquivos_publicos():
        with open(caminho, encoding="utf-8") as f:
            arrobas = _arrobas(f.read())
        assert arrobas == [], "%s tem %s (só %s pode)" % (os.path.relpath(caminho, SKILL), arrobas, ARROBA_GENERICA)


@pytest.mark.parametrize("texto, arrobas", [
    ("fale com @suamarca", []), ("e-mail a@b.co", []), ("nota 10 @ 2", []),
    ("siga @fulana", ["@fulana"]), ("@suamarca e @outra_loja", ["@outra_loja"]),
])
def test_a_regra_da_arroba(texto, arrobas):
    assert _arrobas(texto) == arrobas


# ---------------------------------------------------------------- exemplos

def test_cada_receita_tem_um_card_de_exemplo():
    secoes = _receitas()
    for slug in RECEITAS:
        blocos = _blocos_json(_parte(secoes[slug], "Peças"))
        assert blocos, "%s: falta o bloco json em Peças" % slug
        esperado = {"capa": "capa", "fecho": "fecho"}.get(slug, "meio")
        assert blocos[0].get("papel") == esperado, "%s: o exemplo tem que ser um card `%s`" % (slug, esperado)


def test_exemplos_json_passam_na_validacao():
    exemplos = _exemplos()
    assert len(exemplos) >= len(RECEITAS)
    for nome, card in exemplos:
        erros = projeto.validar({"versao": 1, "nome": "x", "cards": [card]})
        assert erros == [], "%s, card %s: %s" % (nome, card.get("tipo"), erros)


def _campos_estranhos(card):
    ruins = []

    def conferir_chaves(onde, obj, permitidas):
        ruins.extend("%s.%s" % (onde, k) for k in obj if k not in permitidas)

    conferir_chaves("card", card, CAMPOS_CARD)
    fundo = card.get("fundo")
    if fundo:
        conferir_chaves("fundo", fundo, CAMPOS_FUNDO[fundo["tipo"]])
        conferir_chaves("fundo.enq", fundo.get("enq", {}), CAMPOS_ENQ)
        conferir_chaves("fundo.trat", fundo.get("trat", {}), CAMPOS_TRAT)
    for i, p in enumerate(card.get("pecas", [])):
        onde = "pecas[%d]" % i
        conferir_chaves(onde, p, CAMPOS_COMUNS | CAMPOS_PECA[p["tipo"]])
        conferir_chaves(onde + ".enq", p.get("enq", {}), CAMPOS_ENQ)
        conferir_chaves(onde + ".trat", p.get("trat", {}), CAMPOS_TRAT)
        conferir_chaves(onde + ".pad", p.get("pad", {}), {"x", "y"})
        conferir_chaves(onde + ".contorno", p.get("contorno") or {}, {"cor", "esp"})
        texto = p if p["tipo"] == "texto" else p.get("texto") if p["tipo"] == "tarja" else None
        if texto:
            if p["tipo"] == "tarja":
                conferir_chaves(onde + ".texto", texto, CAMPOS_TEXTO)
            for j, tr in enumerate(texto["trechos"]):
                conferir_chaves("%s.trechos[%d]" % (onde, j), tr, CAMPOS_TRECHO)
    return ruins


def test_exemplos_so_usam_campos_que_o_motor_conhece():
    for nome, card in _exemplos():
        assert _campos_estranhos(card) == [], "%s, card %s" % (nome, card.get("tipo"))


def test_o_teste_de_campos_pega_erro_de_digitacao():
    card = {"papel": "meio", "pecas": [{"tipo": "texto", "x": 0, "y": 0, "l": 10, "tam": 40, "papel": "corpo",
                                         "alinhameto": "esq", "trechos": [{"t": "a", "voz": "conversa", "negrito": True}]}]}
    assert _campos_estranhos(card) == ["pecas[0].alinhameto", "pecas[0].trechos[0].negrito"]


def _cores(card):
    """Toda cor usada no card (fora de SVG de desenho, que só entende hex)."""
    cores = []
    if card.get("fundo", {}).get("tipo") == "cor":
        cores.append(card["fundo"]["cor"])
    for p in card.get("pecas", []):
        cores += [p.get("cor"), (p.get("contorno") or {}).get("cor")]
        texto = p if p["tipo"] == "texto" else p.get("texto") if p["tipo"] == "tarja" else None
        for tr in (texto or {}).get("trechos", []):
            cores += [tr.get("cor"), tr.get("marca_texto")]
    return [c for c in cores if c is not None]


def test_exemplos_usam_a_paleta_e_fotos_genericas():
    for nome, card in _exemplos():
        for cor in _cores(card):
            assert cor in projeto.NOMES_PALETA, "%s, card %s: cor %s fora da paleta" % (nome, card.get("tipo"), cor)
        fotos = [card["fundo"]] if card.get("fundo", {}).get("tipo") == "foto" else []
        fotos += [p for p in card.get("pecas", []) if p["tipo"] in ("foto", "recorte")]
        for f in fotos:
            assert re.match(r"^fotos/[a-z0-9-]+\.jpg$", f["arquivo"]), "%s: arquivo %s" % (nome, f["arquivo"])
        for p in card.get("pecas", []):
            if p["tipo"] in ("texto", "tarja"):
                texto = p if p["tipo"] == "texto" else p["texto"]
                # sem `cor` o trecho sai em texto_escuro: o exemplo diz a cor sempre, pra ensinar o hábito
                assert all("cor" in tr for tr in texto["trechos"]), "%s, card %s: trecho sem cor" % (nome, card.get("tipo"))


def test_exemplos_obedecem_as_regras_que_ensinam():
    """As regras do conferir que não dependem de medir no navegador: E2, E4, A1, A2, A4 e A6."""
    for nome, card in _exemplos():
        card = dict(card, id="c1", pecas=[dict(p, id="p%d" % i) for i, p in enumerate(card.get("pecas", []), 1)])
        achados = conferir.regras({"versao": 1, "nome": "x", "marca": {}, "cards": [card]}, [], {}, {})
        assert achados == [], "%s, card %s: %s" % (nome, card.get("tipo"), [a["msg"] for a in achados])
