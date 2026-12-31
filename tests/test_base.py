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
FORMAS = ["foto-em-janela", "card-partido"]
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
CAMPOS_COMUNS = {"id", "tipo", "x", "y", "l", "a", "rot", "colagem"}
CAMPOS_TEXTO = {"trechos", "tam", "papel", "entrelinha", "alinhamento", "caixa", "espaco_letras", "apoio", "sangra"}
CAMPOS_TRECHO = {"t", "voz", "peso", "italico", "sublinhado", "cor", "marca_texto", "alcas"}
CAMPOS_PECA = {
    "texto": CAMPOS_TEXTO | {"curva"},
    "foto": {"arquivo", "enq", "trat", "raio"},
    "recorte": {"arquivo", "enq"},
    "forma": {"forma", "cor", "contorno", "raio"},
    "tarja": {"cor", "raio", "pad", "texto", "ancora"},
    "desenho": {"svg", "arquivo"},
}
CAMPOS_ENQ = {"x", "y", "zoom"}
CAMPOS_TRAT = {"escurecer", "degrade", "desfoque", "cor", "degrade_de"} | set(projeto.AJUSTES_COR)
# os arquivos que a marca traz (fita, textura, mascote) entram como peça `desenho`, com um nome genérico
ELEMENTO_DA_MARCA = re.compile(r"^marca/elementos/[a-z0-9-]+\.(png|svg)$")
TEXTURA = "marca/elementos/textura.png"   # a textura da marca, como `fundo` de foto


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
    for titulo in ("Sempre", "Depende da marca", "Medidas de partida", "Evite"):
        assert titulo in secoes, "falta a seção ## %s" % titulo

    def numeros(titulo):
        return [int(n) for n in re.findall(r"^(\d+)\. ", secoes[titulo], re.M)]

    assert numeros("Sempre") == list(range(1, 16))
    assert numeros("Depende da marca") == list(range(16, 22))
    assert numeros("Evite") == list(range(23, 33))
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


def test_so_tres_erros_e_o_resto_e_decisao():
    """Erro barra sempre; aviso é decisão de design. Os códigos rebaixados têm a linha de equivalência, e nenhum
    documento cita o código antigo fora dela."""
    texto = _ler("regras.md")
    for antigo, novo in conferir.ANTIGOS.items():
        assert "antigo %s → %s" % (antigo, novo) in texto, "falta a equivalência %s → %s" % (antigo, novo)
    for doc in ("regras.md", "SKILL.md"):
        corpo = _skill_md() if doc == "SKILL.md" else texto
        assert re.search(r"[Ee]rro: o motor barra e você corrige sempre", corpo), doc
        assert re.search(r"[Aa]viso: decisão de design", corpo) and "quando é intencional" in corpo, doc
    for nome, corpo in _todos_os_textos_da_skill().items():
        for antigo in conferir.ANTIGOS:
            fora = [l for l in corpo.splitlines() if re.search(r"\b%s\b" % antigo, l) and "antigo %s" % antigo not in l]
            assert not fora, "%s ainda cita %s: %s" % (nome, antigo, fora[0][:80])


FUNDAMENTOS = ["Grade", "Alinhamento", "Proximidade", "Respiro", "Hierarquia", "Contraste", "Repetição e consistência",
               "Equilíbrio e peso visual", "Tipografia básica", "Foto"]


def test_fundamentos_existem_tem_as_secoes_e_mandam():
    """Os princípios básicos de design, cada um com o princípio, como aparece no card e o erro típico; lidos
    primeiro a cada carrossel, e a revisão começa por eles."""
    texto = _ler("fundamentos.md")
    secoes = _secoes(texto)
    for nome in FUNDAMENTOS:
        assert nome in secoes, "fundamentos.md não tem a seção %s" % nome
        for parte in ("**Princípio:**", "**No card:**", "**Erro típico:**"):
            assert parte in secoes[nome], "a seção %s não tem %s" % (nome, parte)
    assert "mandam mais que as receitas e o repertório" in texto
    for codigo in ("E7", "E8", "E9", "E10", "E11", "A23", "A24"):
        assert codigo in texto, "fundamentos.md não diz que o %s confere" % codigo
    assert re.search(r"30 a 45 caracteres", secoes["Tipografia básica"]) and "viúva" in secoes["Tipografia básica"]
    assert re.search(r"3 a 23 px", secoes["Alinhamento"]) and "24 px ou mais" in secoes["Alinhamento"]
    assert "linha de base ou pelo centro" in secoes["Alinhamento"]
    skill = _skill_md()
    leia = skill[skill.find("Leia inteiros, a cada carrossel"):]
    assert leia.find("`base/fundamentos.md`") != -1 and leia.find("`base/fundamentos.md`") < leia.find("`base/regras.md`"), \
        "fundamentos.md é o primeiro da lista do que se lê inteiro"
    base, = [l for l in skill.splitlines() if l.startswith("- Base de design:")]
    assert base.index("`fundamentos.md`") < base.index("`regras.md`")
    assert "fundamentos.md" in _ler("direcao-de-arte.md").split("## O checklist")[0], "a revisão não começa pelos fundamentos"


def test_rotacao_e_assinatura_na_base():
    """Orgânico não suspende a margem nem autoriza girar; a assinatura não sai do lugar."""
    regras = re.sub(r"\s+", " ", _ler("regras.md"))
    assert re.search(r"[Oo]rgânico[^.]*não é licença", regras) and "orgânico vem da foto" in regras
    assert "A assinatura não sai do lugar" in regras and "assinatura só sai do lugar" not in regras
    # a faixa do E8 e o `sangra` dizem a mesma coisa no código e na base
    assert "De 0 a 2 px é alinhado; de 3 a 23 px" in regras and "de 24 px pra cima é desencontro" in regras
    assert "3 a 20" not in regras and "3 a 23 px" in _skill_md()
    assert "só quando a peça encosta na borda do card" in regras and "Só vale se a peça encosta na borda" in _ler("pecas.md")
    assert "respeita a margem da esquerda e da direita" in regras
    acabamento = _secoes(_ler("direcao-de-arte.md"))["Acabamento de revista"]
    for termo in ("Um eixo por card", "bordas de peças vizinhas", "assinatura fixa", "nada girado sem pedido"):
        assert termo in acabamento, termo
    capa = _receitas()["capa"]
    assert re.search(r"sem cupom, cartão", capa) and "no máximo 2 palavras em cor de acento" in capa
    assert "**Emenda em degradê:**" in _receitas()["card-partido"]
    formas = _repertorio()
    assert "Tarja que pisa no cartão" in formas["cartao-sobre-foto"] and "Número-notícia" in formas["cartao-sobre-foto"]
    assert "Escada de blocos" in formas["tarja-por-linha"] and "por deslocamento" in formas["lista-em-zigue-zague"]


def test_direcao_de_arte_tem_o_checklist_e_o_metodo():
    texto = _ler("direcao-de-arte.md")
    perguntas = re.findall(r"^- \*\*(.+?)\*\*", _secoes(texto)["O checklist"], re.M)
    assert perguntas == ["A capa para o dedo?", "Dá pra entender em 1 segundo o que é?", "A hierarquia está clara?",
                         "O ritmo alterna entre os cards?", "A ideia visual está presente e não virou enfeite?",
                         "Tem pelo menos um momento de surpresa?", "O último card fecha?",
                         "Qual é o card mais fraco, e por quê?"]
    for termo in ("cm revisar", "previa/revisao.jpg", "--achou", "--mudou", "--mais-fraco", "uma vez", "1/6",
                  "Exemplo inventado"):
        assert termo in texto, "direcao-de-arte.md não fala de %s" % termo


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
                       ("referencia.md", 200), ("pecas.md", 200), ("repertorio.md", 650),
                       ("direcao-de-arte.md", 70), ("fundamentos.md", 120), ("estilos.md", 260)):
        assert len(_ler(nome).splitlines()) <= teto, "%s passou de %d linhas" % (nome, teto)


def test_referencia_tem_as_secoes():
    """Os onze pontos de `referencia.md`, em ordem, e os comandos e seções do `estilo.md` que o modelo vai citar."""
    texto = _ler("referencia.md")
    titulos = list(_secoes(texto))
    esperado = ["De onde vêm", "Pelo navegador", "Guardar", "O que separar", "Medir", "O que perguntar",
                "Escrever o estilo", "Como usar depois", "Fazer igual a um post", "Provar o estilo", "Limite ético"]
    assert len(titulos) == len(esperado), titulos
    for n, (titulo, trecho) in enumerate(zip(titulos, esperado), 1):
        assert titulo.startswith("%d. " % n) and trecho in titulo, "ponto %d: %r" % (n, titulo)
    for comando in ("cm referencia guardar", "cm referencia estilo", "cm referencia listar", "--gravar",
                    "--paginas", "cm marca criar", "estilo.md", "cm referencia trazer", "código 4"):
        assert comando in texto, "referencia.md não cita `%s`" % comando
    for secao in ("Identidade", "Capa", "Miolo", "Fecho", "Ritmo", "Fotos", "Recursos", "Nunca", "Medidas"):
        assert "`## %s`" % secao in texto, "referencia.md não descreve a seção %s do estilo.md" % secao
    for termo in ("medidas.json", "folhas", "50 páginas", "600 páginas", "estimativa", "E1", "E2", "E3", "regras.md"):
        assert termo in texto, "referencia.md não fala de %s" % termo
    for termo in ("--recortar", "--caixa", "só leitura", "login", "um por vez"):   # o roteiro do navegador
        assert termo in texto.lower(), "referencia.md não fala de %s" % termo
    for termo in ("cm referencia ficha", "--identidade", "[medido:", "[visto:", "[dito]", "[dúvida]",
                  "`## Dúvidas`", "ficha: 2"):                                     # a ficha de estilo
        assert termo in texto, "referencia.md não fala de %s" % termo


def test_referencia_ensina_a_fazer_igual_a_um_post():
    """A seção do "faz igual a esse post": o comando, o rascunho, onde vão capa e fecho, e o que não cede."""
    corpo = next(v for k, v in _secoes(_ler("referencia.md")).items() if "Fazer igual a um post" in k)
    for termo in ("cm referencia estrutura", "--rascunho", "--gravar", "capa", "fecho", "E1", "regra 8",
                  "× 1080", "× 1350", "identidade", "rosto"):
        assert termo in corpo, "a seção Fazer igual a um post não fala de %s" % termo
    from motor import estrutura
    for forma in estrutura.FORMAS_DO_REPERTORIO:
        assert "`%s`" % forma in corpo, "a seção não diz que a forma %s vale" % forma
        assert "## " + forma in _ler("repertorio.md"), "a forma %s não é do repertório" % forma


def test_referencia_ensina_a_provar_o_estilo():
    """A seção da prova de estilo: os dois comandos, que a amostra não é pra postar e que se compõe sem reabrir."""
    corpo = next(v for k, v in _secoes(_ler("referencia.md")).items() if "Provar o estilo" in k)
    for termo in ("cm referencia amostra", "cm referencia comparar", "não é pra postar", "sem reabrir", "E1",
                  "corrija a ficha", "fotos originais"):
        assert termo in corpo, "a seção Provar o estilo não fala de %s" % termo


def test_ficha_campos_batem_com_o_motor():
    """Todo campo que o `--gravar` exige (e os opcionais) está explicado em `referencia.md`, entre crases."""
    from motor import ficha
    texto = _ler("referencia.md")
    for secao, campos in ficha.ORDEM.items():
        assert "`## %s`" % secao in texto, "referencia.md não descreve a seção %s da ficha" % secao
        for campo in campos:
            assert "`%s`" % campo in texto, "referencia.md não explica o campo `%s` (%s)" % (campo, secao)
    for secao in ficha.SECOES:
        assert "`## %s`" % secao in texto, "referencia.md não descreve a seção %s da ficha" % secao


def _regra(n):
    m = re.search(r"^%d\. \*\*.*?(?=^\d+\. \*\*|^## )" % n, _ler("regras.md"), re.M | re.S)
    assert m, "falta a regra %d" % n
    return m.group(0)


def _paragrafo(texto, comeco):
    linhas = [l for l in texto.splitlines() if comeco in l]
    assert len(linhas) == 1, "esperava um parágrafo com %r, achei %d" % (comeco, len(linhas))
    return linhas[0]


def test_regras_e_receitas_leem_a_ficha():
    """Cada lugar da base que decide algo que a ficha registra diz que a ficha manda ali."""
    regras = _ler("regras.md")
    secoes = _secoes(regras)
    assert "seção Capa da ficha" in _regra(3)
    assert "`como termina`" in _regra(13)
    assert "`o que alterna`" in _regra(15)
    assert "o campo `película` da ficha" in _paragrafo(regras, "**A cor da película.**")
    assert "`acento na capa`" in _paragrafo(regras, "**Acento na capa.**")
    assert "`traço fixo`" in _paragrafo(regras, "**Traço fixo da marca.**")
    assert "`tratamento`" in secoes["Ajuste de cor da foto"]
    assert "Marca com ficha" in secoes["Medidas de partida"] and "30" in secoes["Medidas de partida"]

    cpf = _ler("conteudo-para-forma.md")
    lista = cpf.split("Depois de classificar os cards", 1)[1].split("\n\n", 2)[1]
    assert lista.startswith("- **Marca com ficha de estilo:**"), lista[:80]
    escada = _paragrafo(cpf, "**A escada: três formas de pôr a foto no card.**")
    assert "`formas`" in escada and "`onde a foto entra`" in escada and "não pula degrau" in escada
    receitas = _receitas()
    marca_da_capa = _paragrafo(receitas["capa"], "- *Marca:*")
    assert "`o que carrega`" in marca_da_capa and "`acento na capa`" in marca_da_capa
    assert "`como termina`" in _paragrafo(receitas["fecho"], "- *Marca:*")
    assert "`série`" in receitas["lista-em-serie"]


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


def _palavras(card):
    return sum(n for papel, _, n in _textos(card) if papel != "assinatura")


def _blocos_de_texto(card):
    return [p for p in card["pecas"] if p["tipo"] == "texto" and p["papel"] != "assinatura"]


def _elementos(card):
    """As peças `desenho` que são arquivo da marca (`marca/elementos/…`)."""
    return [p for p in card.get("pecas", []) if p["tipo"] == "desenho" and "marca/elementos/" in p.get("arquivo", "")]


def _enfeitado_cheio(card):
    """O card enfeitado cheio: foto, etiqueta em tarja e elemento da marca no mesmo card."""
    tipos = set(p["tipo"] for p in card.get("pecas", []))
    return {"foto", "tarja"} <= tipos and bool(_elementos(card))


CORPO_DO_ENFEITADO_CHEIO = (34, 38)


def _fecho_quieto(card):
    """O fecho só com a chamada: sem foto, sem desenho, um bloco de texto só. É quieto de propósito, como o poema."""
    return (card.get("papel") == "fecho" and not _tem_foto(card) and len(_blocos_de_texto(card)) == 1
            and all(p["tipo"] == "texto" for p in card["pecas"]))


def _palavras_pra_escala(slug, card, cards_da_secao):
    """Quantas palavras escolhem a faixa. Na foto em janela o conjunto é fixo: quem escolhe é o card mais cheio."""
    if slug == "foto-em-janela":
        return max(_palavras(c) for c in cards_da_secao)
    return _palavras(card)


def _tipograficos():
    """[(slug, card)] dos exemplos só de tipografia: fundo de cor, sem foto, fora o card quieto e o fecho
    (que o A9 não mede: sem foto, ele é só a chamada, ou os elementos da marca com a chamada embaixo)."""
    saida = []
    for slug, corpo in _receitas().items():
        for card in _blocos_json(corpo) if slug in RECEITAS else []:
            so_cor = (card.get("fundo") or {}).get("tipo", "cor") == "cor"
            quieto = card.get("tipo") == TIPOGRAFICO_QUIETO or card.get("papel") == "fecho"
            if so_cor and not any(p["tipo"] == "foto" for p in card["pecas"]) and not quieto:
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
        cards = _blocos_json(corpo) if slug in RECEITAS + FORMAS else []
        for card in cards:
            if card.get("tipo") == TIPOGRAFICO_QUIETO or _fecho_quieto(card):
                continue
            textos = _textos(card)
            palavras = _palavras_pra_escala(slug, card, cards)
            faixa = [f for f in escala if f[0] <= palavras <= f[1]]
            assert len(faixa) == 1, "%s: %d palavras não cabem em faixa nenhuma" % (slug, palavras)
            _, _, t0, t1, b0, b1 = faixa[0]
            if _enfeitado_cheio(card):   # a exceção escrita em regras.md: o corpo cede espaço às outras peças
                b0, b1 = CORPO_DO_ENFEITADO_CHEIO
            etiquetas = [p["texto"]["tam"] for p in card["pecas"] if p["tipo"] == "tarja"] if _enfeitado_cheio(card) else []
            for papel, tam, n in textos:
                gigante = (n == 1 and tam >= GLIFO_GIGANTE) or tam in etiquetas
                if papel == "titulo" and slug not in TITULO_FORA_DA_ESCALA and not gigante:
                    assert t0 <= tam <= t1, "%s (%d palavras): título %s fora de %d a %d" % (slug, palavras, tam, t0, t1)
                if papel == "corpo" and slug != "capa":
                    assert b0 <= tam <= b1, "%s (%d palavras): corpo %s fora de %d a %d" % (slug, palavras, tam, b0, b1)
            vistos += 1
    assert vistos >= len(RECEITAS) - 1
    excecao = _secoes(_ler("regras.md"))["Medidas de partida"]
    assert re.search(r"enfeitado[^\n]*%d a %d" % CORPO_DO_ENFEITADO_CHEIO, excecao), "a exceção do card enfeitado cheio não está escrita"
    assert "card mais cheio" in excecao, "a escala não diz que o conjunto fixo de uma série segue o card mais cheio"


def test_corpo_de_card_com_foto_e_pouco_texto_fica_no_alto_da_faixa():
    """Card com foto e até 30 palavras: corpo de 44 pra cima (linha larga com letra pequena é o defeito)."""
    medidas = _secoes(_ler("regras.md"))["Medidas de partida"]
    assert re.search(r"até 30 palavras[^.\n]*44", medidas), "Medidas de partida não dá o corpo do card com foto"
    assert "linha larga com letra pequena" in _ler("regras.md").lower()
    vistos = 0
    for slug, corpo in _receitas().items():
        cards = _blocos_json(corpo) if slug in RECEITAS + FORMAS else []
        for card in cards:
            soltos = [p for p in card["pecas"] if p["tipo"] == "texto" and p["papel"] == "corpo"]
            palavras = _palavras_pra_escala(slug, card, cards)
            if not _tem_foto(card) or palavras > 30 or not soltos or _enfeitado_cheio(card):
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
    achados = [a for a in conferir.rodar(pasta) if a["regra"] in ("A9", "A17", "A18")]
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
                  "paleta", "atravessa", "A10", "não é um `tipo`", "palavra mais comprida", "46%", "54%", "A18", "A12"):
        assert termo in corpo, "a receita do card partido não fala de %s" % termo
    assert "A5" not in corpo, "o A5 não acusa mais card com foto: a receita não precisa mandar manter o aviso"
    # os quatro arranjos têm exemplo em algum lugar do documento
    assert set(_arranjo(c) for _, c in _exemplos() if _partido(c)) == {
        "painel à esquerda", "painel à direita", "faixa em cima", "faixa embaixo"}


def _escada():
    """(o texto da seção, [os três degraus, cada um numa linha], o que vem depois do terceiro)."""
    antes = _receitas()["Antes de posicionar: o que a foto diz"]
    onde = [antes.find(t) for t in ("**(1)", "**(2)", "**(3)")]
    assert -1 not in onde and onde == sorted(onde), "faltam os três degraus da escada, em ordem"
    degraus = [antes[i:].split("\n")[0] for i in onde]   # cada degrau é um item da lista, numa linha só
    return antes, degraus, antes[onde[2] + len(degraus[2]):]


def test_escada_tem_tres_formas_na_ordem():
    """Foto por foto: a que é o conteúdo aparece inteira; a de cena com área calma fica cheia; sem área calma, parte."""
    antes, (um, dois, tres), depois = _escada()
    for termo in ("conteúdo", "inteira", "janela", "print", "produto", "`foto-em-janela`"):
        assert termo in um, "o primeiro degrau não fala de %s" % termo
    for termo in ("área calma", "foto cheia", "não parta", "película"):
        assert termo in dois, "o segundo degrau não fala de %s" % termo
    for termo in ("card partido", "área calma", "`card-partido`"):
        assert termo in tres, "o terceiro degrau não fala de %s" % termo
    assert "card partido" not in um + dois, "o card partido só aparece no último degrau"
    assert "legibilidade" not in um + dois + tres, "o modo de legibilidade da marca não é degrau da escada"
    cabeca = [l for l in antes[:antes.find("**(1)")].split("\n") if l.strip(" -")][-1]   # o parágrafo que abre a escada
    assert "foto por foto" in cabeca and "sem pular" in cabeca
    # depois de decidir card a card, o conjunto: mistura, o caminho de volta, o A12, e capa e fecho de foto cheia
    for termo in ("mistura", "tudo partido", "A12", "mesmo arranjo", "Capa e fecho", "foto cheia", "legibilidade"):
        assert termo in depois, "o que vem depois da escada não fala de %s" % termo
    for nome in DOCS + ("pecas.md", "referencia.md"):
        texto = _ler(nome)
        m = re.search(r"aplique o modo de legibilidade|Sem área calma: modo de legibilidade", texto)
        assert not m, "%s ainda manda tratar a foto antes de partir o card: %r" % (nome, m.group(0))
        m = re.search(r"degraus? \([abc]\)", texto)
        assert not m, "%s ainda cita a escada antiga: %r" % (nome, m.group(0))


def test_excecao_do_a10_tem_medida():
    """Quando um título fica com o A10: até 6 palavras e 90 px pra cima. Parágrafo nunca. Igual nos três lugares."""
    medida = re.compile(r"até 6 palavras[^.\n]{0,40}`tam` de 90 pra cima")
    with open(os.path.join(SKILL, "SKILL.md"), encoding="utf-8") as f:
        skill = f.read()
    lugares = {"conteudo-para-forma.md": _escada()[2], "regras.md": _linha_da_regra(10), "SKILL.md": skill}
    for nome, texto in lugares.items():
        junto = re.sub(r"\s+", " ", texto)
        assert medida.search(junto), "%s não dá a medida da exceção do A10" % nome
        assert re.search(r"parágrafo nunca", junto, re.I), "%s não diz que parágrafo nunca se enquadra" % nome


def _caixas_de_foto(card):
    return [(p["x"], p["y"], p["l"], p["a"]) for p in card["pecas"] if p["tipo"] == "foto"]


def _encosta_em_borda(caixa, folga=0):
    x, y, l, a = caixa
    return x <= folga or y <= folga or x + l >= CARD_L - folga or y + a >= CARD_A - folga


def test_foto_em_janela_tem_receita_e_tres_exemplos():
    secoes = _receitas()
    assert "foto-em-janela" in secoes, "falta a seção ## foto-em-janela"
    ordem = list(secoes)
    assert ordem.index("foto-em-janela") < ordem.index("capa"), "a foto em janela vem antes das receitas"
    assert abs(ordem.index("foto-em-janela") - ordem.index("card-partido")) == 1, "e fica junto do card partido"
    corpo = secoes["foto-em-janela"]
    cards = _blocos_json(corpo)
    assert len(cards) >= 3, "pelo menos três exemplos"
    margem = 108
    for card in cards:
        assert card["fundo"]["tipo"] == "cor", "a janela fica sobre fundo liso"
        janelas = _caixas_de_foto(card)
        assert janelas, "todo exemplo tem a foto como peça"
        for janela in janelas:
            assert not _encosta_em_borda(janela, margem - 1), "a janela %s não respeita a margem de %d" % (janela, margem)
        assert not any(t for t in _trats(card)[1:] if t), "a foto em janela não leva tratamento"
        for p in _blocos_de_texto(card):   # o canto do texto nunca cai dentro de uma janela
            assert not any(x <= p["x"] < x + l and y <= p["y"] < y + a for x, y, l, a in janelas), p["trechos"][0]["t"][:20]
    assert len(set(c["fundo"]["cor"] for c in cards)) == 1, "o fundo liso é o mesmo em todos os cards"
    assert len(_conjunto(cards[0])) >= 2 and all(_conjunto(c) == _conjunto(cards[0]) for c in cards), \
        "o conjunto de texto (peças, tamanhos, pesos) é o mesmo em todos"
    assert len(set(tuple(_caixas_de_foto(c)) for c in cards)) == len(cards), "nenhum exemplo repete o arranjo de outro"

    def arranjo(card):
        textos, janelas = _blocos_de_texto(card), _caixas_de_foto(card)
        if all(t["x"] >= x + l or t["x"] + t["l"] <= x for t in textos for x, _, l, _ in janelas):
            return "ao lado"
        return "texto embaixo" if all(t["y"] >= y + a for t in textos for _, y, _, a in janelas) else "texto em cima"

    assert set(arranjo(c) for c in cards) == {"ao lado", "texto embaixo", "texto em cima"}
    assert any(len(_caixas_de_foto(c)) == 2 for c in cards), "um dos exemplos tem duas janelas lado a lado"
    for card in cards:
        if arranjo(card) == "ao lado":
            assert all(320 <= t["l"] <= 380 for t in _blocos_de_texto(card)), "a coluna ao lado da janela tem de 320 a 380"
    for termo in ("margem", "proporção", "conjunto", "card mais cheio", "A5", "`cantos`", "topo da janela", "um terço",
                  "320 a 380", "duas a quatro palavras", "não é um `tipo`", "arranjo"):
        assert termo in corpo, "a receita da foto em janela não fala de %s" % termo


def test_fecho_tem_tres_saidas():
    """Foto de atmosfera com a chamada numa tarja de acento; só a chamada, quieta; ou o elemento da marca fechando o conceito."""
    corpo = _receitas()["fecho"]
    cards = _blocos_json(corpo)
    assert all(c["papel"] == "fecho" for c in cards)
    com_foto = cards[0]
    assert com_foto["fundo"]["tipo"] == "foto", "o primeiro exemplo é o fecho de foto cheia"
    tarja, = [p for p in com_foto["pecas"] if p["tipo"] == "tarja"]
    assert tarja["cor"] == "acento" and tarja.get("ancora") == "centro", "a chamada vai numa tarja de acento, centrada"
    titulo, = [p for p in com_foto["pecas"] if p["tipo"] == "texto" and p["papel"] == "titulo"]
    assert titulo["y"] < tarja["y"] and titulo["alinhamento"] == "centro", "o título do fecho fica acima da tarja, centrado"
    quietos = [c for c in cards if _fecho_quieto(c)]
    assert quietos, "falta o exemplo do fecho só com a chamada"
    chamada, = _blocos_de_texto(quietos[0])
    assert chamada["alinhamento"] == "centro" and all(tr["cor"] == "acento" for tr in chamada["trechos"])
    assert 500 < chamada["y"] < 700, "a chamada fica no meio do card"
    enfeitados = [c for c in cards if len(_elementos(c)) >= 3]
    assert enfeitados, "falta o exemplo em que o elemento da marca fecha o conceito"
    chamada = _blocos_de_texto(enfeitados[0])[-1]
    assert all(chamada["y"] > e["y"] + e["a"] - 1 for e in _elementos(enfeitados[0])), "a chamada vem embaixo dos elementos"
    partes = _parte(corpo, "Peças")
    for n in ("**(1)", "**(2)", "**(3)"):
        assert n in partes, "a receita do fecho não numera a saída %s" % n
    for termo in ("atmosfera", "`tarja`", "acento", "seca", "quieto", "A9", "enfeitada", "`conceitos.md`"):
        assert termo in partes, "as saídas do fecho não falam de %s" % termo
    assert re.search(r"[Cc]ard partido[^.\n]*só[^.\n]*não tem área calma", corpo), "falta dizer quando o fecho pode partir"


def test_pelicula_na_cor_da_marca_esta_ensinada():
    """`trat.cor` e `degrade_de`: na página de campos (conferida contra o `validar`), na regra 18 e nas referências."""
    pecas = _ler("pecas.md")
    assert any(l.startswith("| `cor` |") and "`#000000`" in l for l in pecas.splitlines()), \
        "pecas.md não tem a linha do `cor` do tratamento"
    lado = [l for l in pecas.splitlines() if l.startswith("| `degrade_de`")]
    assert len(lado) == 1 and all("`%s`" % v in lado[0] for v in projeto.LADOS_DEGRADE)
    assert "55%" in lado[0] or "55%" in [l for l in pecas.splitlines() if l.startswith("| `degrade`")][0]
    regra = _linha_da_regra(18)
    for termo in ("`trat.cor`", "`trat.degrade_de`", "`fundo_escuro`", "preto", "`estilo.md`", "`observacoes`", "referências"):
        assert termo in regra, "a regra 18 não fala de %s" % termo
    assert "só protege texto no terço de baixo" not in regra, "o degradê já não vem só de baixo"
    assert "o preto de legibilidade" not in _ler("regras.md"), "o degradê de legibilidade pode ser da cor da marca"
    assert "película" in _ler("referencia.md"), "ao estudar referências, olhe a cor da película"
    usam = [t for _, card in _exemplos() for t in _trats(card) if t.get("cor")]
    assert usam and all(t["cor"] in projeto.NOMES_PALETA for t in usam), "falta um exemplo com a película na cor da marca"


def test_capa_em_dois_blocos_contorna_a_pessoa():
    capa = _receitas()["capa"]
    variacao, = [c for c in _blocos_json(_parte(capa, "Variações")) if any(p["tipo"] == "recorte" for p in c["pecas"])]
    assert variacao["fundo"]["tipo"] == "foto"
    titulos = _blocos_de_texto(variacao)
    assert len(titulos) == 3
    alto, resto = titulos[0], titulos[1:]
    assert alto["tam"] >= 150 and alto["y"] < 250 and alto["tam"] == max(t["tam"] for t in titulos), "a linha que carrega vai enorme no alto"
    assert all(t["y"] > 675 for t in resto), "o resto vai embaixo"
    assert len(set((t["alinhamento"], t["x"] + t["l"]) for t in resto)) == 1 and resto[0]["alinhamento"] != alto.get("alinhamento", "esq"), \
        "o resto alinha pela mesma borda, do lado oposto"
    assert resto[1]["tam"] < resto[0]["tam"], "o complemento é menor"
    assert len(set((tr["voz"], tr.get("peso")) for t in titulos for tr in t["trechos"])) == 1, "tudo no mesmo peso"
    ordem = [p["tipo"] for p in variacao["pecas"]]
    assert ordem.index("recorte") == 1, "o recorte vem logo depois da linha do alto, que passa atrás da cabeça"
    regra = _linha_da_regra(3)
    for termo in ("sempre que existe foto", "todas as letras", "gerar", "foto real"):
        assert termo in regra, "a regra 3 não fala de %s" % termo


def test_moldura_vale_pra_card_de_fundo_liso_claro():
    regras = _secoes(_ler("regras.md"))["Depende da marca"]
    traco, = [l for l in regras.splitlines() if "moldura" in l and "`observacoes`" in l]
    assert "fundo liso claro" in traco and "capa" in traco and "fecho" in traco


def test_conjunto_da_serie_pode_trocar_o_acento():
    """A série mantém peças, tamanhos e pesos; a cor de acento troca com o fundo pra manter o contraste."""
    for nome in DOCS:
        m = re.search(r"tamanhos, pesos e cores|de peso ou de cor de um card", _ler(nome))
        assert not m, "%s ainda diz que a cor do conjunto nunca muda: %r" % (nome, m.group(0))
    fixo, = [l for l in _receitas()["lista-em-serie"].splitlines() if l.startswith("- *Fixo:*")]
    for termo in ("acento", "contraste", "conjunto"):
        assert termo in fixo
    assert re.search(r"cor de acento pode trocar", _receitas()["card-partido"])


def test_enfeitado_o_elemento_da_marca_carrega_o_conceito():
    conceitos = _ler("conceitos.md")
    for termo in ("variações", "uma variação por item", "na ordem", "sangr", "reúne"):
        assert termo in conceitos, "conceitos.md não fala de %s" % termo
    serie = _receitas()["lista-em-serie"]
    cheios = [c for c in _blocos_json(serie) if _enfeitado_cheio(c)]
    assert len(cheios) == 1, "falta o exemplo do item enfeitado com foto de produto"
    card = cheios[0]
    assert card["tipo"] == "lista"
    tarja, = [p for p in card["pecas"] if p["tipo"] == "tarja"]
    assert tarja.get("rot") and -5 <= tarja["rot"] <= 5 and tarja["texto"]["tam"] >= 120, "a etiqueta é enorme e levemente girada"
    assert any(e["l"] >= CARD_L and e["a"] >= CARD_A for e in _elementos(card)), "a moldura da marca é um desenho do tamanho do card"
    assert len(_elementos(card)) >= 2, "a moldura e a personagem"
    assert all(ELEMENTO_DA_MARCA.match(e["arquivo"]) for e in _elementos(card))
    foto, = _caixas_de_foto(card)
    assert not _encosta_em_borda(foto), "a foto fica dentro da moldura, sem encostar na borda do card"
    assert foto[2] * foto[3] >= 0.4 * CARD_L * CARD_A, "a foto é grande"
    corpos = [p["tam"] for p in card["pecas"] if p["tipo"] == "texto" and p["papel"] == "corpo"]
    assert corpos and all(CORPO_DO_ENFEITADO_CHEIO[0] <= c <= CORPO_DO_ENFEITADO_CHEIO[1] for c in corpos)
    for termo in ("mesmo enquadramento", "uma variação por item", "`rot`", "moldura"):
        assert termo in serie, "a receita da série não fala de %s" % termo


def test_miudezas_da_segunda_prova():
    regra = _linha_da_regra(21)
    tabela = [_celulas(l) for l in regra.splitlines() if l.strip().startswith("|")]
    coluna = tabela[0].index("`seco`")
    formas, = [l for l in tabela if l[0] == "formas"]
    for termo in ("painel", "moldura", "janela"):
        assert termo in formas[coluna], "o seco não diz que aceita %s: %r" % (termo, formas[coluna])
    assert "dois cantos" in _linha_da_regra(20), "a assinatura em dois cantos não está na regra 20"
    regras = _ler("regras.md")
    assert re.search(r"`conferir A5`[^.]*sem foto", regras), "regras.md não diz que o A5 só vale pra card sem foto"
    assert re.search(r"`conferir A9`[^.]*fecho", regras), "regras.md não diz que o A9 não mede o fecho"
    assert re.search(r"`conferir A12`[^.]*quatro", regras), "regras.md não diz o que o A12 confere"
    texto = _ler("conteudo-para-forma.md")
    for linha in texto.splitlines():
        if re.search(r"mesmo layout", linha) and re.match(r"- \*\*Série de (comparações|perguntas)", linha):
            assert "sem foto" in linha.lower(), "falta dizer que a série de mesmo layout é a sem foto: %r" % linha[:60]
    assert "alarme falso" not in texto, "o A5 já não acusa card com foto: o recado do alarme falso saiu"


def test_legibilidade_e_o_padrao_e_nao_o_unico_modo():
    regra = _linha_da_regra(18)
    for termo in ("padrão", "card partido", "`suporte`", "inteira"):
        assert termo in regra, "a regra 18 não fala de %s" % termo
    regra10 = _linha_da_regra(10)
    assert "card partido" in regra10 and "`conferir A10`" in regra10


def test_legibilidade_tem_ordem_e_marca_que_nao_trata_foto():
    """Área calma, enquadramento, bloco chapado, card partido e só então película; na marca que não trata a foto, nenhuma."""
    regra = re.sub(r"\s+", " ", _linha_da_regra(18))
    ordem = [regra.find(t) for t in ("área calma", "mude o enquadramento", "bloco chapado", "card partido", "película ou degradê")]
    assert -1 not in ordem and ordem == sorted(ordem), "a regra 18 não dá a ordem da legibilidade"
    assert "não é saída padrão" in regra and "`conferir A28`" in regra, "a sombra na letra só na marca que a escolheu"
    assert "apagam a foto" in regra, "a regra 18 não diz o motivo de tratar a foto por último"
    nao_trata, = re.findall(r"\*\*Marca que não trata a foto\.\*\*[^\n]*", _linha_da_regra(18))
    for termo in ("`sombra`", "`suporte`", "`observacoes`", "`estilo.md`", "sem degradê", "sem película",
                  "`escurecer`", "`degrade`", "`conferir A14`"):
        assert termo in nao_trata, "a marca que não trata a foto não fala de %s" % termo
    assert "texto_claro" in _linha_da_regra(20) and "canto" in _linha_da_regra(20), "a cor da assinatura por canto"
    cpf = _ler("conteudo-para-forma.md")
    assert cpf.count("na marca que trata a foto") >= 3 and "nunca na marca que não trata a foto" in cpf
    assert "não trata a foto" in _ler("pecas.md") and "`nenhuma` quer dizer que a marca não trata a foto" in _ler("referencia.md")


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
            "apoio", "sangra", "contorno", "esp", "ancora", "pad", "svg", "rot", "formato", "conceito", "degrade_de"} <= campos
    assert len(campos) >= 50 and all(re.match(r"^[a-z_]+$", c) for c in campos), sorted(campos)
    for campo in sorted(campos):
        assert "`%s`" % campo in texto, "pecas.md não explica o campo `%s`" % campo
    valores = (projeto.PAPEIS_CARD + projeto.TIPOS_PECA + projeto.PAPEIS_TEXTO + projeto.VOZES + projeto.ALINHAMENTOS
               + projeto.CAIXAS + projeto.FORMAS + projeto.NOMES_PALETA + projeto.LADOS_DEGRADE + ("sombra",))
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


def _erro_do_card(a):
    """Erro de um card. Os exemplos medidos juntos são carrosséis diferentes, então a assinatura que muda de
    lugar entre eles (E11) não é erro de ninguém."""
    return a["nivel"] == "erro" and a["regra"] != "E11"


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
    ruins = [a for a in achados if _erro_do_card(a) or a["regra"] in ("A10", "A11")]
    assert ruins == [], [a["msg"] for a in ruins]
    # a contraprova: os mesmos textos com a mesma foto no card todo, sem painel, disparam o A10 em todos os cards
    cheios = [dict(card, fundo={"tipo": "foto", "arquivo": [p for p in card["pecas"] if p["tipo"] == "foto"][0]["arquivo"]},
                   pecas=[p for p in card["pecas"] if p["tipo"] == "texto"]) for card in cards]
    achados = _medir_e_conferir(pasta, cheios, fotos)
    assert set(a["card"] for a in achados if a["regra"] == "A10") == set(c["id"] for c in cards)


def _com_ids(cards):
    return [dict(card, id="c%d" % i, pecas=[dict(p, id="p%d" % j) for j, p in enumerate(card["pecas"], 1)])
            for i, card in enumerate(cards, 1)]


def _arquivos_proprios(cards):
    """Cada card com as fotos dele só pra ele (`fotos/c3-nome.jpg`): dois exemplos com `fotos/capa.jpg` não se misturam."""
    saida = []
    for card in cards:
        def proprio(arquivo, cid=card["id"]):
            pasta, nome = os.path.split(arquivo)
            return "%s/%s-%s" % (pasta, cid, nome) if pasta == "fotos" else arquivo
        card = dict(card, pecas=[dict(p, arquivo=proprio(p["arquivo"])) if p["tipo"] in ("foto", "recorte") else p
                                 for p in card["pecas"]])
        if card.get("fundo", {}).get("tipo") == "foto":
            card["fundo"] = dict(card["fundo"], arquivo=proprio(card["fundo"]["arquivo"]))
        saida.append(card)
    return saida


def _fotos_de(card):
    """[(a peça foto ou o fundo de foto, índice da peça ou -1)] do card."""
    fotos = [(card["fundo"], -1)] if card.get("fundo", {}).get("tipo") == "foto" else []
    return fotos + [(p, k) for k, p in enumerate(card["pecas"]) if p["tipo"] == "foto"]


def _desenhar_arquivos(pasta, cards, calmas=None):
    """Grava os arquivos que os cards citam: cada foto movimentada no quadro inteiro, no tamanho da caixa dela
    (com zoom, um pouco maior), o recorte de cada `recorte` e um PNG liso pra cada elemento da marca.

    `calmas` ({arquivo: [(x, y, l, a, cor)]}, em px do card) pinta trechos lisos na foto: é a área calma em que
    o texto pousa. Devolve {arquivo: imagem}, como o `conferir.regras` espera."""
    from PIL import Image
    from motor import geometria
    fotos = {}
    for card in cards:
        for f, _ in _fotos_de(card):
            px, py, pl, pa, _rot = geometria.caixa_da_peca(f)
            img = _foto_movimentada(len(fotos)).resize((int(pl), int(pa)), Image.NEAREST)
            sx, sy, sl, sa = geometria.janela_da_foto(img.width, img.height, pl, pa, f.get("enq") or {})
            k = sl / float(pl)
            for x, y, l, a, cor in (calmas or {}).get(f["arquivo"], []):
                caixa = [int(sx + (x - px) * k) - 2, int(sy + (y - py) * k) - 2,
                         int(sx + (x + l - px) * k) + 3, int(sy + (y + a - py) * k) + 3]
                img.paste(cor, tuple(max(0, v) for v in caixa))
            os.makedirs(os.path.dirname(os.path.join(pasta, f["arquivo"])), exist_ok=True)
            img.save(os.path.join(pasta, f["arquivo"]), quality=92)
            fotos[f["arquivo"]] = img
        for p in card["pecas"]:
            if p["tipo"] == "recorte":     # a silhueta: uma coluna no meio da foto, pra o motor não chamar o modelo
                pessoa = Image.new("RGBA", (int(p["l"]), int(p["a"])), (0, 0, 0, 0))
                pessoa.paste((90, 80, 70, 255), (int(p["l"] * 0.35), int(p["a"] * 0.12), int(p["l"] * 0.65), int(p["a"])))
                destino = os.path.join(pasta, "fotos", ".analise", os.path.basename(p["arquivo"]) + ".recorte.png")
                os.makedirs(os.path.dirname(destino), exist_ok=True)
                pessoa.save(destino)
            elif p["tipo"] == "desenho" and p.get("arquivo"):
                destino = os.path.join(pasta, p["arquivo"])
                os.makedirs(os.path.dirname(destino), exist_ok=True)
                # elemento do tamanho do card: a moldura, vazada no meio; os outros: uma figura cheia
                vazado = p["l"] >= CARD_L and p["a"] >= CARD_A
                el = Image.new("RGBA", (int(p["l"]), int(p["a"])), (236, 228, 214, 255) if vazado else (120, 96, 150, 255))
                if vazado:
                    el.paste((0, 0, 0, 0), (90, 90, CARD_L - 90, 900))
                el.save(destino)
    return fotos


def _calma_que_da_contraste(texto, arquivo=""):
    """A cor da área calma (escura ou clara) em que todos os trechos do texto se leem, na marca padrão.

    Numa foto, o claro é um claro de foto. Na textura da marca (arquivo de `marca/`), o trecho liso é o claro
    da paleta dela: a textura é feita na cor da marca, e é sobre ele que o acento em letra grande se lê."""
    from motor import geometria, marca
    padrao = marca.completar({})
    cores = [marca.cor(padrao, tr["cor"]) for tr in texto["trechos"]]
    claro = (247, 247, 247) if arquivo.startswith("marca/") else (226, 220, 210)
    assert not arquivo.startswith("marca/") or "#%02x%02x%02x" % claro == padrao["cores"]["fundo_claro"]
    return max(((58, 54, 50), claro), key=lambda fundo: min(geometria.contraste(c, fundo) for c in cores))


def _medir_exemplos(pasta, cards):
    """Mede e confere os cards com a marca padrão. Onde um texto pousa direto na foto, a foto é calma ali, na
    luz que dá contraste a ele (é a premissa de toda receita: o texto vai na área calma), e movimentada em todo
    o resto. Devolve os achados e os pousos, [(card, peça)]."""
    from motor import render
    os.makedirs(os.path.join(pasta, "fotos"), exist_ok=True)
    _desenhar_arquivos(pasta, cards)
    projeto.gravar(pasta, {"versao": 1, "nome": "exemplos", "marca": {}, "cards": cards})
    with render.Sessao(pasta) as s:
        medidas = {(m["card"], m["peca"]): m for m in s.medir()}
    calmas, pousos = {}, []
    for card in cards:
        for k, p in enumerate(card["pecas"]):
            if p["tipo"] != "texto":   # o texto de dentro da tarja pousa na tarja
                continue
            m = medidas[(card["id"], p["id"])]
            caixa = (m["x"], m["y"], m["l"], m["a"])
            f = conferir._foto_sob(card, k, caixa)
            if f is not None:
                calmas.setdefault(f["arquivo"], []).append(caixa + (_calma_que_da_contraste(p, f["arquivo"]),))
                pousos.append((card["id"], p["id"]))
    fotos = _desenhar_arquivos(pasta, cards, calmas)
    with render.Sessao(pasta) as s:
        lista = s.medir()
        fundos = {c["id"]: s.fundo_sem_texto(c["id"]) for c in cards}
        return conferir.regras(s.projeto, lista, {}, fundos, fotos), pousos


@pytest.mark.navegador
def test_exemplos_medidos_sem_erro_nem_a10_nem_a11(tmp_path, dados):
    """Todo exemplo de `conteudo-para-forma.md`, desenhado de verdade com a marca padrão: nenhum erro (palavra que
    estoura a coluna, texto fora do card, contraste), nenhum texto em parte movimentada, nenhum bloco atropelado,
    nada fora da margem, colado na assinatura ou quase encostando na borda (E7), nada quase alinhado (E8), nenhum
    painel com a folga torta (E9) e, na ordem em que estão no
    documento, nenhuma fila de cards partidos (A12)."""
    exemplos = [(slug, card) for slug, corpo in _receitas().items() for card in _blocos_json(corpo)]
    assert len(exemplos) >= 28
    cards = _arquivos_proprios(_com_ids([card for _, card in exemplos]))
    achados, pousos = _medir_exemplos(str(tmp_path / "prj"), cards)
    de = {card["id"]: slug for (slug, _), card in zip(exemplos, cards)}
    ruins = [(de[a["card"]], a["msg"]) for a in achados if _erro_do_card(a) or a["regra"] in ("A10", "A11", "A12")]
    assert ruins == [], ruins
    # na foto em janela, no card partido e no item enfeitado nenhum texto pousa em foto: a foto ali é toda movimentada
    sem_pouso = set(c["id"] for (slug, card), c in zip(exemplos, cards)
                    if slug == "foto-em-janela" or _partido(card) or _enfeitado_cheio(card))
    assert len(sem_pouso) >= 8 and not [p for p in pousos if p[0] in sem_pouso]


@pytest.mark.navegador
def test_series_de_janela_e_de_item_enfeitado_sem_aviso_de_ritmo(tmp_path, dados):
    """Seis cards seguidos de foto em janela no mesmo fundo liso, e cinco itens enfeitados com o mesmo layout:
    é o que a base ensina, então nem o A5 (fundo repetido), nem o A7, nem o A12 (card partido demais) falam."""
    janelas = _blocos_json(_receitas()["foto-em-janela"])[:3]
    item, = [c for c in _blocos_json(_receitas()["lista-em-serie"]) if _enfeitado_cheio(c)]
    for nome, serie in (("janelas", janelas + janelas), ("itens", [item] * 5)):
        cards = _arquivos_proprios(_com_ids(serie))
        achados, _ = _medir_exemplos(str(tmp_path / nome), cards)
        ruins = [a["msg"] for a in achados if _erro_do_card(a) or a["regra"] in ("A5", "A7", "A9", "A10", "A11", "A12")]
        assert ruins == [], (nome, ruins)
    # a contraprova do A12: os exemplos de card partido, em fila, avisam
    partidos = [card for _, card in _exemplos() if _partido(card)][:4]
    achados, _ = _medir_exemplos(str(tmp_path / "partidos"), _arquivos_proprios(_com_ids(partidos)))
    assert [a["regra"] for a in achados if a["regra"] == "A12"] == ["A12"]


# ---------------------------------------------------------------- o que a terceira prova mostrou

def _skill_md():
    with open(os.path.join(SKILL, "SKILL.md"), encoding="utf-8") as f:
        return f.read()


def _linha(corpo, rotulo):
    linha, = [l for l in corpo.splitlines() if l.startswith("- *%s:*" % rotulo)]
    return linha


def test_massa_escura_conta_como_area_calma():
    """Texto curto e claro sobre a massa escura da foto, mesmo com textura: protege-se o ponto de interesse."""
    _, (_, dois, _), depois = _escada()
    for termo in ("massa escura", "20 palavras", "ponto de interesse", "textura", "centrado", "abertura", "fecho"):
        assert termo in dois, "o degrau da foto cheia não fala de %s" % termo
    regra = _linha_da_regra(10)
    for termo in ("massa escura", "20 palavras", "ponto de interesse"):
        assert termo in regra, "a regra 10 não fala de %s" % termo
    fecho = _receitas()["fecho"]
    assert re.search(r"[Cc]ard partido[^.\n]*só[^.\n]*não tem área calma nem massa escura do tamanho do bloco", fecho)
    assert re.search(r"fecho[^.\n]*parte", depois), "depois da escada, falta ligar 'fora da escada' com o fecho que parte"
    assert "escur" in re.search(r"`conferir A10`[^*]*", regra).group(0), "a regra 10 não diz que o A10 aguenta mais na foto escura"
    assert "massa escura" in _skill_md()


def _tem_quem_grita(card):
    """O card tem título, letra ou número gigante, ou tarja: alguém já grita ali."""
    return any(papel == "titulo" for papel, _, _ in _textos(card)) or any(p["tipo"] == "tarja" for p in card["pecas"])


def test_corpo_vai_liso_no_card_que_ja_tem_quem_grita():
    """Nos originais da designer nenhum corpo tem palavra em negrito: o peso dentro do corpo é pro card só de corpo."""
    vistos = 0
    for nome, card in _exemplos():
        if not _tem_quem_grita(card):
            continue
        for p in card["pecas"]:
            campos = p if p["tipo"] == "texto" else p.get("texto") if p["tipo"] == "tarja" else None
            if campos and campos["papel"] == "corpo":
                vistos += 1
                assert all(tr.get("peso") is None for tr in campos["trechos"]), \
                    "%s: corpo com negrito num card que já tem título: %r" % (nome, campos["trechos"][0]["t"][:30])
    assert vistos >= 12
    regra = _linha_da_regra(6)
    for termo in ("liso", "título", "tarja", "só tem corpo", "veio marcada"):
        assert termo in regra, "a regra 6 não fala de %s" % termo
    texto = _ler("conteudo-para-forma.md")
    for velha in ("ganha peso dentro do corpo", "com a ação em peso forte", "com o começo em peso forte",
                  "dentro da frase, só peso"):
        assert velha not in texto, "conteudo-para-forma.md ainda ensina negrito no corpo: %r" % velha
    assert re.search(r"corpo[^.\n]*liso|liso[^.\n]*corpo", _secoes(_ler("regras.md"))["O que só o olho pega"])


def test_acento_claro_em_titulo_grande_sobre_fundo_claro():
    """Com o E3 de 60 pra cima em 2,0, o título da série em janela e a chamada do fecho quieto vão em acento no claro."""
    janela = _receitas()["foto-em-janela"]
    for card in _blocos_json(janela):
        titulos = [p for p in _blocos_de_texto(card) if p["papel"] == "titulo"]
        assert card["fundo"]["cor"] == "fundo_claro" and titulos
        assert all(p["tam"] >= conferir.TAM_TITULO and all(tr["cor"] == "acento" for tr in p["trechos"]) for p in titulos), \
            "na janela, o título do item vai em acento, de 60 pra cima"
    marca = _linha(janela, "Marca")
    assert "`acento`" in marca and "60" in marca and "E3" in marca
    assert "some no fundo claro" not in marca, "o acento claro já passa em título de 60 pra cima"
    quietos = [c for c in _blocos_json(_receitas()["fecho"]) if _fecho_quieto(c)]
    assert [c["fundo"]["cor"] for c in quietos] == ["fundo_claro", "fundo_escuro"], \
        "o fecho quieto padrão é o de fundo claro; o de fundo escuro fica como variação"
    for card in quietos:
        chamada, = _blocos_de_texto(card)
        assert chamada["tam"] >= conferir.TAM_TITULO and all(tr["cor"] == "acento" for tr in chamada["trechos"])
    regras = _ler("regras.md")
    assert re.search(r"`conferir E3`[^.]*2,0", regras), "regras.md não diz o mínimo de contraste do texto de 60 pra cima"
    assert re.search(r"`fundo_escuro`[^.\n]*`texto_escuro`", _skill_md().split("## 3. A marca")[1].split("## 4.")[0]), \
        "o passo de criar a marca não diz o que vai em `fundo_escuro` na marca sem cor escura"


def test_capa_dois_blocos_primeiro_e_capa_com_elemento():
    capa = _receitas()["capa"]
    fixo = _linha(capa, "Fixo")
    assert "só duas" not in fixo and "o teto da regra 7" in fixo, "a linha Fixo da capa contradiz a variação em dois blocos"
    assert "tamanho da exceção" in capa and "área calma que existir" in capa, "falta a saída do apoio em foto sem área calma"
    variacao, = [l for l in capa.splitlines() if l.startswith("- **Título em dois blocos")]
    for termo in ("primeira opção", "acima e abaixo", "mesmo peso", "mesma cor", "0,2"):
        assert termo in variacao, "a variação em dois blocos não fala de %s" % termo
    cores = set(tr["cor"] for c in _blocos_json(_parte(capa, "Variações")) if any(p["tipo"] == "recorte" for p in c["pecas"])
                for p in _blocos_de_texto(c) for tr in p["trechos"])
    assert len(cores) == 1, "na capa em dois blocos tudo vai na mesma cor"
    assert "escolha de marca" in _linha(capa, "Marca")
    # capa tipográfica com o elemento da marca, sobre a textura dela: existe, e o A6 não fala
    com_elemento = [c for c in _blocos_json(capa) if c["fundo"].get("arquivo") == TEXTURA]
    assert len(com_elemento) == 1 and len(_elementos(com_elemento[0])) >= 2
    card = dict(com_elemento[0], id="c1", pecas=[dict(p, id="p%d" % i) for i, p in enumerate(com_elemento[0]["pecas"], 1)])
    assert conferir.regras({"versao": 1, "nome": "x", "marca": {}, "cards": [card]}, [], {}, {}) == []
    assert any(e["x"] < 0 or e["y"] < 0 or e["x"] + e["l"] > CARD_L or e["y"] + e["a"] > CARD_A for e in _elementos(card)), \
        "na capa, os elementos sangram pra fora do card"
    # "sempre que existe foto" virou "sempre que existe foto livre pra ela", em todo lugar
    for nome, texto in (("regras.md", _ler("regras.md")), ("conteudo-para-forma.md", _ler("conteudo-para-forma.md")),
                        ("SKILL.md", _skill_md())):
        junto = re.sub(r"\s+", " ", texto)
        assert "sempre que existe foto livre" in junto, "%s não diz 'sempre que existe foto livre pra ela'" % nome
        assert not re.search(r"sempre que existe foto(?! livre)", junto), "%s ainda diz 'sempre que existe foto', sem o 'livre'" % nome
    assert re.search(r"`conferir A6`[^.]*elemento", _linha_da_regra(3))


def test_item_enfeitado_tem_personagem_grande_sobre_a_textura():
    serie = _receitas()["lista-em-serie"]
    card, = [c for c in _blocos_json(serie) if _enfeitado_cheio(c)]
    assert card["fundo"] == {"tipo": "foto", "arquivo": TEXTURA}, "o fundo do item enfeitado é a textura da marca"
    foto, = _caixas_de_foto(card)
    personagem, = [e for e in _elementos(card) if e["a"] < CARD_A]
    assert 0.35 * CARD_A <= personagem["a"] <= 0.45 * CARD_A, "a personagem tem de 35% a 45% da altura do card"
    assert personagem["y"] < foto[1] + foto[3] - 100 and personagem["y"] + personagem["a"] > foto[1] + foto[3], \
        "a personagem sobe por cima da foto"
    textos = [p for p in card["pecas"] if p["tipo"] == "texto"]
    assert all(t["x"] + t["l"] <= personagem["x"] for t in textos), "o texto fica do lado oposto, sem entrar na personagem"
    variacao, = [l for l in serie.splitlines() if l.startswith("- **Item enfeitado")]
    for termo in ("35% a 45%", "de propósito", "furo", "`cm furo ", "prévia", "se estreita",
                  "mesmo `rot`", "centro", "duas vezes", "A12", "marca/elementos/"):
        assert termo in variacao, "a variação do item enfeitado não fala de %s" % termo
    assert "35% a 45%" in _ler("conceitos.md")
    # fecho enfeitado: sobre a textura, a chamada é um bloco só
    fecho, = [c for c in _blocos_json(_receitas()["fecho"]) if len(_elementos(c)) >= 3]
    assert fecho["fundo"] == {"tipo": "foto", "arquivo": TEXTURA}
    assert len(_blocos_de_texto(fecho)) == 1 and not any(p["tipo"] == "tarja" for p in fecho["pecas"])
    assert 2 <= "".join(tr["t"] for tr in _blocos_de_texto(fecho)[0]["trechos"]).count("\n") + 1 <= 3
    assert re.search(r"um bloco só[^.\n]*sem[^.\n]*tarjas", _receitas()["fecho"])
    assert re.search(r"`fundo` de foto[^.\n]*marca/elementos/", _linha_da_regra(21)), "a regra 21 não ensina a textura como fundo"


def _linhas_de_tabela(corpo, cabecalho):
    """As linhas (em células) da tabela de `corpo` cujo cabeçalho começa por `cabecalho`."""
    linhas = [l.strip() for l in corpo.splitlines() if l.strip().startswith("|")]
    inicio = [i for i, l in enumerate(linhas) if _celulas(l)[0] == cabecalho][0]
    saida = []
    for l in linhas[inicio + 2:]:
        if set(l) <= set("|- "):
            break
        saida.append(_celulas(l))
    return saida


def test_janela_tem_medidas_pra_foto_9_16_e_4_5():
    janela = _receitas()["foto-em-janela"]
    tabela = _linhas_de_tabela(janela, "arranjo")
    proporcoes = {"9:16": 9 / 16.0, "3:4": 3 / 4.0, "4:3": 4 / 3.0, "4:5": 4 / 5.0}
    vistas = []
    for linha in tabela:
        (nome, valor), = [(n, v) for n, v in proporcoes.items() if n in linha[1]]
        vistas.append((nome, "duas" in linha[0]))
        caixas = re.findall(r"(\d+) × (\d+)", linha[1]) or [re.findall(r"\d+", linha[1])[2:4]]
        for l, a in caixas[:1]:
            assert abs(int(l) / float(a) - valor) < 0.01, "%s: a caixa %s × %s não tem a proporção %s" % (linha[0], l, a, nome)
    assert ("9:16", False) in vistas and ("9:16", True) in vistas and any(n == "4:5" for n, _ in vistas), vistas
    for linha in tabela:   # toda janela da tabela respeita a margem
        for x, y, l, a in re.findall(r"(\d+), (\d+), (\d+), (\d+)", linha[1]):
            assert not _encosta_em_borda((int(x), int(y), int(l), int(a)), 107), linha[0]
    cabe = _parte(janela, "Quanto cabe")
    assert "45 palavras" in cabe and "14 linhas" in cabe, "ao lado de uma janela vertical cabe mais texto"


@pytest.mark.navegador
def test_altura_da_letra_gigante_e_a_que_o_medir_devolve(tmp_path, dados):
    """A conta da peça que atravessa a emenda usa a altura medida, não `tam` × `entrelinha`."""
    partido = _receitas()["card-partido"]
    m = re.search(r"número de 260 com `entrelinha` 0,9[^.]*?mede (\d+) de altura", partido)
    assert m, "a receita do card partido não diz quanto mede o número de 260"
    numero = {"id": "p1", "tipo": "texto", "x": 108, "y": 120, "l": 378, "tam": 260, "papel": "titulo", "entrelinha": 0.9,
              "trechos": [{"t": "2", "voz": "grita", "cor": "acento"}]}
    card = {"id": "c1", "papel": "meio", "fundo": {"tipo": "cor", "cor": "fundo_escuro"}, "pecas": [numero]}
    pasta = str(tmp_path / "prj")
    projeto.gravar(pasta, {"versao": 1, "nome": "letra", "marca": {}, "cards": [card]})
    from motor import render
    with render.Sessao(pasta) as s:
        medida, = s.medir()
    assert abs(medida["a"] - int(m.group(1))) <= 1, "o documento diz %s e o medir devolve %s" % (m.group(1), medida["a"])
    assert "234" not in partido, "234 é `tam` × `entrelinha`, não a altura que sai"
    assert "`cm medir`" in _linha(partido, "Peça que atravessa a emenda")


def test_card_partido_assinatura_e_titulo_em_pecas():
    partido = _receitas()["card-partido"]
    posicao = partido[partido.find("- *Posição:*"):partido.find("- *Peça que atravessa")]
    assert re.search(r"assinatura[^.]*nunca sobre o assunto da foto", posicao), "no card partido a assinatura não vai sobre o assunto da foto"
    # a assinatura não muda de lugar no card partido (E11): é o arranjo que se escolhe pra ela cair no liso
    for termo in ("mesmo x, o mesmo y e o mesmo estilo", "`conferir E11`", "trecho liso", "sem mover a assinatura"):
        assert termo in posicao, "no card partido, a assinatura: falta %s" % termo
    assert "alinhada com o texto" not in posicao, "a assinatura não muda de posição horizontal pra acompanhar o texto"
    assert "ou inteira na foto" not in partido
    fixo = _linha(_receitas()["lista-em-serie"], "Fixo")
    for termo in ("preposição", "letra gigante", "mesmo conjunto"):
        assert termo in fixo, "a série não diz que o título pode se partir em peças (%s)" % termo
    assert "A assinatura não sai do lugar" in _linha_da_regra(20)


def test_miudezas_da_terceira_prova():
    regra10 = _linha_da_regra(10)
    assert re.search(r"peça gigante[^.]*emenda", regra10), "a exceção do A10 na regra 10 não cita a peça gigante na emenda"
    regra18 = _linha_da_regra(18)
    assert "regra 10" in regra18, "falta a frase que liga a regra 18 à regra 10 sobre o miolo"
    pelicula, = [l for l in regra18.splitlines() if "**A cor da película.**" in l]
    for termo in ("`fundo_escuro`", "0,15", "acento"):
        assert termo in pelicula, "a cor da película não tem critério claro (%s)" % termo
    assert "ou com o acento escuro, se é ele que a marca usa" not in pelicula
    regras = _ler("regras.md")
    assert re.search(r"`conferir E1`[^*]*`fotos/`", _linha_da_regra(1)) and "A0" in _linha_da_regra(1)
    pecas = _ler("pecas.md")
    medir = _secoes(pecas)["O que o `cm medir` devolve"]
    for campo in ("card", "peca", "x", "y", "l", "a", "linhas", "estoura", "largura", "altura"):
        assert "`%s`" % campo in medir, "pecas.md não diz o que é o `%s` do `cm medir`" % campo
    assert "`rot`" in medir and "girad" in medir
    for termo in ("`cm marca elementos", "`cm marca mudar", "`cm fonte listar`", TEXTURA.rsplit("/", 1)[0]):
        assert termo in pecas, "pecas.md não fala de %s" % termo
    fundo = [l for l in _secoes(pecas)["Fundo"].splitlines() if l.startswith("| `arquivo`")][0]
    assert "marca/elementos/" in fundo, "pecas.md não diz que a textura da marca pode ser o fundo"


# ---------------------------------------------------------------- o fecho da rodada de provas: uma regra só

def _todos_os_textos_da_skill():
    """{nome: texto} de `base/*.md` e do `SKILL.md`."""
    textos = {n: _ler(n) for n in sorted(os.listdir(BASE)) if n.endswith(".md")}
    textos["SKILL.md"] = _skill_md()
    return textos


def test_acento_na_capa_e_a_mesma_regra_nos_tres_lugares():
    """Capa sobre foto: título numa cor só. Palavra em acento só se a marca faz isso ou se ela é o conceito e volta."""
    regra = _linha_da_regra(21)
    tabela = [_celulas(l) for l in regra.splitlines() if l.strip().startswith("|")]
    seco = [l for l in tabela if l[0] == "destaque"][0][tabela[0].index("`seco`")]
    assert "miolo" in seco and "fecho" in seco and "capa" not in seco, "na tabela, o acento do seco é do miolo e do fecho: %r" % seco
    lugares = {"regras.md, regra 21": [l for l in regra.splitlines() if "**Acento na capa.**" in l][0],
               "conceitos.md, o filtro": [l for l in _ler("conceitos.md").splitlines() if l.startswith("- **Cabe no enfeite")][0],
               "receita capa, linha Marca": _linha(_receitas()["capa"], "Marca")}
    for nome, texto in lugares.items():
        for termo in ("cor só", "a marca diz", "conceito", "cards seguintes"):
            assert termo in texto, "%s não diz %r" % (nome, termo)
        assert re.search(r"`observacoes`[^.]*`estilo\.md`|`estilo\.md`[^.]*`observacoes`", texto), "%s: onde a marca diz" % nome
    assert "mesmo peso" in lugares["receita capa, linha Marca"]
    velha = re.compile(r"\(a palavra-chave da capa,|na palavra que carrega o card\), sem objeto")
    for nome, texto in _todos_os_textos_da_skill().items():
        assert not velha.search(texto), "%s ainda põe o acento do seco na palavra-chave da capa" % nome


def test_fecho_quieto_fica_no_fundo_do_miolo():
    fecho = _receitas()["fecho"]
    saida2, = [l for l in _parte(fecho, "Peças").splitlines() if l.startswith("- **(2)")]
    for termo in ("mesmo fundo do miolo", "um fundo só", "alterna claro e escuro"):
        assert termo in saida2, "a saída 2 do fecho não fala de %s" % termo
    marca = _linha(fecho, "Marca")
    assert "fundo do miolo" in marca and "é o padrão" not in marca, "a linha Marca do fecho ainda dá o claro como padrão fixo"
    variacao, = [l for l in fecho.splitlines() if l.startswith("- **Fecho quieto em fundo escuro")]
    assert "alterna claro e escuro" in variacao and "fecha no escuro" not in variacao
    # o conceito que volta gigante em acento é o destaque: a chamada vai lisa
    fixo = _linha(fecho, "Fixo")
    assert re.search(r"motivo do conceito[^.]*`acento`[^.]*destaque[^.]*sem tarja", fixo), \
        "o fecho não diz que, com o motivo do conceito em acento, a chamada vai sem tarja"


def _linhas_do_corpo(p):
    return "".join(tr["t"] for tr in p["trechos"]).count("\n") + 1


def test_corpo_corrido_tem_5_linhas_fora_das_duas_excecoes():
    regra = _linha_da_regra(25)
    for termo in ("5 linhas", "janela vertical", "14 linhas", "item enfeitado", "até 6"):
        assert termo in regra, "a regra 25 não fala de %s" % termo
    vistos = set()
    for slug, corpo in _receitas().items():
        for card in _blocos_json(corpo):
            if card.get("tipo") == TIPOGRAFICO_QUIETO:      # verso não é corpo corrido
                continue
            janelas = _caixas_de_foto(card)
            for p in _blocos_de_texto(card):
                if p["papel"] != "corpo":
                    continue
                ao_lado_de_janela_vertical = slug == "foto-em-janela" and any(
                    a > 1.5 * l and (p["x"] >= x + l or p["x"] + p["l"] <= x) for x, _, l, a in janelas)
                teto = 14 if ao_lado_de_janela_vertical else 6 if _enfeitado_cheio(card) else 5
                vistos.add(teto)
                assert _linhas_do_corpo(p) <= teto, "%s: corpo de %d linhas (o teto ali é %d): %r" % (
                    slug, _linhas_do_corpo(p), teto, p["trechos"][0]["t"][:30])
    assert vistos == {5, 6, 14}


def test_serie_cresce_a_janela_antes_de_encolher_o_corpo():
    janela = _receitas()["foto-em-janela"]
    for nome, fixo in (("foto-em-janela", _linha(janela, "Fixo")), ("lista-em-serie", _linha(_receitas()["lista-em-serie"], "Fixo"))):
        for termo in ("abaixo de 40", "branco", "48%", "antes de o corpo encolher"):
            assert termo in fixo, "%s, linha Fixo: falta %s" % (nome, termo)
    # a coluna ao lado da janela ganhou folga: 360, com a janela um pouco menor
    tabela = _linhas_de_tabela(janela, "arranjo")
    ao_lado = [l for l in tabela if "coluna" in l[0]]
    assert len(ao_lado) == 3 and all("360" in l[2] and "350" not in l[2] for l in ao_lado), [l[2] for l in ao_lado]
    assert "350" not in janela, "sobrou a coluna de 350 na foto em janela"
    card = _blocos_json(janela)[0]
    (x, y, l, a), = _caixas_de_foto(card)
    textos = _blocos_de_texto(card)
    assert all(t["l"] == 360 for t in textos) and all(t["x"] + t["l"] == CARD_L - 108 for t in textos)
    assert 40 <= textos[0]["x"] - (x + l) <= 56 and abs(l / float(a) - 9 / 16.0) < 0.005


def test_estimativa_do_bloco_manda_conferir_no_medir():
    antes = _receitas()["Antes de posicionar: o que a foto diz"]
    meca, = [l for l in antes.splitlines() if l.startswith("- **Meça o bloco.**")]
    for termo in ("0,47", "largura normal", "0,52 a 0,56", "0,42", "condensada", "`linhas`", "`\\n`", "piso", "15%"):
        assert termo in meca, "'Meça o bloco' não fala de %s" % termo
    assert "0,5 a 0,6" not in meca, "sobrou o fator antigo da fonte de título"
    medir = _secoes(_ler("pecas.md"))["O que o `cm medir` devolve"]
    assert "piso" in medir and "15%" in medir, "pecas.md não diz que `tam` × `entrelinha` é piso"
    partido = _linha(_receitas()["card-partido"], "Fixo")
    assert re.search(r"marca padrão[^.]*`cm medir`|`cm medir`[^.]*marca padrão", partido), \
        "as letras por linha do painel valem pra fonte da marca padrão: com outra, quem diz é o `cm medir`"


def test_item_capa_e_fecho_enfeitados_como_ela_faz(tmp_path):
    from PIL import Image
    from motor import furo
    serie = _receitas()["lista-em-serie"]
    variacao, = [l for l in serie.splitlines() if l.startswith("- **Item enfeitado")]
    for termo in ("`cm furo ", "`enq`", "escondida", "670", "diminua o título", "depois do `medir`", "encostar no painel",
                  "sangra pela borda"):
        assert termo in variacao, "a variação do item enfeitado não fala de %s" % termo
    for velha in ("ferramenta de leitura de imagem", "estime a caixa", "passar um pouco da margem"):
        assert velha not in variacao, "a variação do item enfeitado ainda diz %r" % velha
    # a caixa da foto do exemplo cobre o furo que o `cm furo` acha na moldura (a de teste tem o furo de 90 a 990 e a 900)
    card, = [c for c in _blocos_json(serie) if _enfeitado_cheio(c)]
    pasta = str(tmp_path / "prj")
    projeto.gravar(pasta, {"versao": 1, "nome": "t", "cards": []})
    _desenhar_arquivos(pasta, [card])
    moldura, = [e for e in _elementos(card) if e["l"] >= CARD_L and e["a"] >= CARD_A]
    f = furo.medir(pasta, moldura["arquivo"])
    (x, y, l, a), = _caixas_de_foto(card)
    assert x < f["x"] and y < f["y"] and x + l > f["x"] + f["l"] and y + a > f["y"] + f["a"], "a foto é um pouco maior que o furo"
    # capa enfeitada
    capa, = [l for l in _receitas()["capa"].splitlines() if l.startswith("- **Tipográfica, com o elemento da marca")]
    for termo in ("aparte", "segunda voz", "segunda cor", "sem tarja", "40% a 45%", "assinatura"):
        assert termo in capa, "a capa enfeitada não fala de %s" % termo
    exemplo, = [c for c in _blocos_json(_receitas()["capa"]) if c["fundo"].get("arquivo") == TEXTURA]
    tams = sorted(set(p["tam"] for p in _blocos_de_texto(exemplo)))
    assert len(tams) == 2 and 0.40 <= tams[0] / float(tams[1]) <= 0.45, "o título empilhado varia o tamanho das palavras: %s" % tams
    assinatura, = [p for p in exemplo["pecas"] if p["tipo"] == "texto" and p["papel"] == "assinatura"]
    assert not any(e["x"] < assinatura["x"] + assinatura["l"] and assinatura["x"] < e["x"] + e["l"]
                   and e["y"] < assinatura["y"] + 40 and assinatura["y"] < e["y"] + e["a"] for e in _elementos(exemplo)), \
        "os elementos espalhados deixam livre o lugar da assinatura"
    # fecho enfeitado
    fecho = _receitas()["fecho"]
    fixo = _linha(fecho, "Fixo")
    for termo in ("voz de título", "segunda cor", "um terço a 40%"):
        assert termo in fixo, "o fecho enfeitado não fala de %s" % termo
    exemplo, = [c for c in _blocos_json(fecho) if len(_elementos(c)) >= 3]
    assert all(CARD_A / 3.0 <= e["a"] <= 0.4 * CARD_A for e in _elementos(exemplo)), "as personagens têm de um terço a 40% da altura"
    chamada, = _blocos_de_texto(exemplo)
    assert all(tr["voz"] == "grita" for tr in chamada["trechos"]) and len(set(tr["cor"] for tr in chamada["trechos"])) == 2
    assert "um terço a 40%" in _ler("conceitos.md")
    # até duas peças tortas, na marca que pede
    regra = _linha_da_regra(21)
    inclinacao, = [l for l in regra.splitlines() if l.strip().startswith("| inclinação")]
    assert "até duas" in inclinacao and "sinais opostos" in inclinacao


def test_foto_de_cena_em_janela_moldura_e_letra_de_largura_variavel():
    antes, degraus, _ = _escada()
    assert re.search(r"assunto centrado e inteiro[^.]*janela", degraus[2]), "a escada não dá a janela pra foto de cena que não aguenta corte"
    traco, = [l for l in _secoes(_ler("regras.md"))["Depende da marca"].splitlines() if "moldura" in l and "`observacoes`" in l]
    assert re.search(r"foto cheia[^.]*clar[oa] ou escur[oa][^.]*não leva", traco), "a moldura não entra em card de foto cheia, claro ou escuro"
    posicao = _linha(_receitas()["lista-em-serie"], "Posição") + _receitas()["lista-em-serie"]
    assert re.search(r"I[^.]*estreito[^.]*D[^.]*largo", posicao) and re.search(r"`x`[^.]*`cm medir`[^.]*não de um número fixo", posicao), \
        "a série não diz que o `x` do texto ao lado da letra sai do `medir`"
    marca = _linha(_receitas()["foto-em-janela"], "Marca")
    assert re.search(r"[Dd]e 48 a 59[^.]*3,0[^.]*abaixo de 48[^.]*4,5", marca), "a linha Marca da janela não dá os três mínimos do E3"
    assert "Abaixo de 60 ele volta a pedir 3,0" not in marca


def test_margem_nos_quatro_lados_e_nada_quase_encostando():
    regra = _linha_da_regra(14)
    for termo in ("quatro lados", "y 108", "y 1242", "64 px", "y 1181", "moldura", "72 px", "ou sangra ou respeita a margem",
                  "erro de alinhamento", "grade do perfil", "`sangra: true`", "abaixo da escala", "`conferir E7`", "`conferir A17`",
                  "`conferir E8`", "`conferir E9`", "`conferir E10`", "`conferir E11`", "`conferir A23`", "`conferir A24`"):
        assert termo in regra, "a regra 14 não fala de %s" % termo
    assert "Margem lateral" not in _ler("regras.md"), "a margem já não é só lateral"
    assert str(conferir.RESPIRO_DA_ASSINATURA) + " px" in regra and str(conferir.MARGEM_DA_MOLDURA) + " px" in regra
    assert "y %d" % (CARD_A - 108 - 0) in regra and "y %d" % (1245 - conferir.RESPIRO_DA_ASSINATURA) in regra
    medidas = _secoes(_ler("regras.md"))["Medidas de partida"]
    assert "nos quatro lados" in medidas and "1181" in medidas
    olho = _secoes(_ler("regras.md"))["O que só o olho pega"]
    assert "quase encostando" in olho
    assert re.search(r"72 px[^.]*regra 14", _linha_da_regra(21)), "o traço fixo não diz de onde a margem conta no card com moldura"
    vale = _receitas()["Antes de posicionar: o que a foto diz"]
    regra_dos_exemplos, = [l for l in vale.splitlines() if l.startswith("- Ou sangra ou respeita a margem")]
    for termo in ("y 108", "y 1242", "y 1181", "E7"):
        assert termo in regra_dos_exemplos
    serie = _receitas()["lista-em-serie"]
    assert "A personagem ou sangra pela borda de verdade ou fica dentro da margem; encostar no painel pode." in serie


def test_exemplos_ou_sangram_ou_respeitam_a_margem():
    """Sem medir: em todo exemplo, painel, foto e elemento ou tocam a borda (ou passam dela) ou começam na margem, e
    nenhum texto começa acima da margem. O teste de navegador confere o resto (onde o texto termina)."""
    for nome, card in _exemplos():
        card = dict(card, id="c1", pecas=[dict(p, id="p%d" % i) for i, p in enumerate(card.get("pecas", []), 1)])
        achados = [a for a in conferir.regras({"versao": 1, "nome": "x", "marca": {}, "cards": [card]}, [], {}, {})
                   if a["regra"] in ("E7", "E8", "E9")]
        assert achados == [], "%s, card %s: %s" % (nome, card.get("tipo"), [a["msg"] for a in achados])
        for p in card["pecas"]:
            if p["tipo"] in ("texto", "tarja") and (p.get("papel") or p.get("texto", {}).get("papel")) != "assinatura":
                assert p["y"] >= 108 and p["x"] >= 108, "%s, card %s: %s começa fora da margem" % (nome, card.get("tipo"), p["id"])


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
    cores += [t.get("cor") for t in _trats(card)]   # a cor da película e do degradê
    return [c for c in cores if c is not None]


def test_exemplos_usam_a_paleta_e_fotos_genericas():
    for nome, card in _exemplos():
        for cor in _cores(card):
            assert cor in projeto.NOMES_PALETA, "%s, card %s: cor %s fora da paleta" % (nome, card.get("tipo"), cor)
        fotos = [card["fundo"]] if card.get("fundo", {}).get("tipo") == "foto" else []
        fotos += [p for p in card.get("pecas", []) if p["tipo"] in ("foto", "recorte")]
        for f in fotos:   # foto do material, ou a textura da marca cobrindo área
            assert re.match(r"^fotos/[a-z0-9-]+\.jpg$", f["arquivo"]) or (f["tipo"] == "foto" and f["arquivo"] == TEXTURA), \
                "%s: arquivo %s" % (nome, f["arquivo"])
        for p in card.get("pecas", []):
            if p["tipo"] == "desenho" and "arquivo" in p:
                assert ELEMENTO_DA_MARCA.match(p["arquivo"]), "%s: arquivo %s" % (nome, p["arquivo"])
        for p in card.get("pecas", []):
            if p["tipo"] in ("texto", "tarja"):
                texto = p if p["tipo"] == "texto" else p["texto"]
                # sem `cor` o trecho sai em texto_escuro: o exemplo diz a cor sempre, pra ensinar o hábito
                assert all("cor" in tr for tr in texto["trechos"]), "%s, card %s: trecho sem cor" % (nome, card.get("tipo"))


def test_exemplos_obedecem_as_regras_que_ensinam():
    """As regras do conferir que não dependem de medir no navegador: E2, A16, A1, A2, A4 e A6."""
    for nome, card in _exemplos():
        card = dict(card, id="c1", pecas=[dict(p, id="p%d" % i) for i, p in enumerate(card.get("pecas", []), 1)])
        achados = conferir.regras({"versao": 1, "nome": "x", "marca": {}, "cards": [card]}, [], {}, {})
        assert achados == [], "%s, card %s: %s" % (nome, card.get("tipo"), [a["msg"] for a in achados])



# ---------------------------------------------------------------- o repertório de formas e as quatro decisões

PARTES_DO_REPERTORIO = ["Quando", "Montagem", "Texto", "Foto", "O que varia", "Erro comum", "Quanto cabe"]
# os avisos que uma forma do repertório mantém de propósito, com o motivo escrito nela
AVISOS_DO_REPERTORIO = {("empilhado-com-etiqueta", "A11"), ("colagem-editorial", "A24")}


def _repertorio():
    return _secoes(_ler("repertorio.md"))


def _exemplos_do_repertorio():
    """[(forma, card)] de todo bloco json de `repertorio.md`, na ordem do documento."""
    return [(slug, card) for slug, corpo in _repertorio().items() for card in _blocos_json(corpo)]


def test_repertorio_tem_as_formas_no_formato_das_receitas():
    formas = _repertorio()
    assert len(formas) >= 10, "o repertório tem %d formas" % len(formas)
    for slug, corpo in formas.items():
        assert re.match(r"^[a-z]+(-[a-z]+)*$", slug), "%s: o título da forma é um nome curto, como o das receitas" % slug
        posicoes = [corpo.find("**%s:**" % parte) for parte in PARTES_DO_REPERTORIO]
        assert -1 not in posicoes, "%s: faltam %s" % (slug, [p for p, i in zip(PARTES_DO_REPERTORIO, posicoes) if i < 0])
        assert posicoes == sorted(posicoes), "%s: as partes fora de ordem" % slug
        assert _blocos_json(corpo), "%s: falta o exemplo json" % slug
        quando = corpo[posicoes[0]:posicoes[1]]
        assert re.search(r"variação[^.]* `[a-z-]+`|`tipo", quando), "%s: o Quando não diz de que receita é variação" % slug
    cabeca = _ler("repertorio.md").split("\n## ")[0]
    assert "conteudo-para-forma.md" in cabeca and "cm repertorio" in cabeca


def test_exemplos_do_repertorio_validam_e_usam_o_que_o_motor_conhece():
    for slug, card in _exemplos_do_repertorio():
        assert projeto.validar({"versao": 1, "nome": "x", "cards": [card]}) == [], slug
        assert _campos_estranhos(card) == [], slug
        for cor in _cores(card):
            assert cor in projeto.NOMES_PALETA, "%s: cor %s fora da paleta" % (slug, cor)
        fotos = [card["fundo"]] if card.get("fundo", {}).get("tipo") == "foto" else []
        for f in fotos + [p for p in card["pecas"] if p["tipo"] in ("foto", "recorte")]:
            assert re.match(r"^fotos/[a-z0-9-]+\.jpg$", f["arquivo"]), "%s: arquivo %s" % (slug, f["arquivo"])
        for p in card["pecas"]:
            if p["tipo"] in ("texto", "tarja"):
                texto = p if p["tipo"] == "texto" else p["texto"]
                assert all("cor" in tr for tr in texto["trechos"]), "%s: trecho sem cor" % slug


def test_exemplos_do_repertorio_obedecem_as_regras_sem_medir():
    """Margem nos quatro lados (o que não sangra começa dentro dela) e as regras que não dependem de medir; só os
    avisos que a forma mantém de propósito ficam, e a receita diz qual é."""
    formas = _repertorio()
    for slug, card in _exemplos_do_repertorio():
        card = dict(card, id="c1", pecas=[dict(p, id="p%d" % i) for i, p in enumerate(card["pecas"], 1)])
        achados = conferir.regras({"versao": 1, "nome": "x", "marca": {}, "cards": [card]}, [], {}, {})
        sobra = [a["msg"] for a in achados if (slug, a["regra"]) not in AVISOS_DO_REPERTORIO or a["nivel"] == "erro"]
        assert sobra == [], (slug, sobra)
        for p in card["pecas"]:
            texto = p if p["tipo"] == "texto" else p.get("texto", {})
            if p["tipo"] in ("texto", "tarja") and texto.get("papel") != "assinatura" and not p.get("sangra"):
                assert p["y"] >= 108 and p["x"] >= 108, "%s: %s começa fora da margem" % (slug, p["id"])
    for slug, regra in AVISOS_DO_REPERTORIO:
        assert regra in formas[slug], "%s mantém o %s e não diz por quê" % (slug, regra)


@pytest.mark.navegador
def test_exemplos_do_repertorio_medidos_sem_erro(tmp_path, dados):
    """Desenhados de verdade, na ordem do documento: nenhum erro, nada fora da margem nem colado na assinatura (E7),
    nada quase alinhado (E8), nenhuma folga torta (E9),
    nenhum texto em parte movimentada da foto (A10), nenhum bloco atropelado (A11) e nenhuma fila de partidos (A12),
    fora o aviso que a forma mantém de propósito."""
    exemplos = _exemplos_do_repertorio()
    cards = _arquivos_proprios(_com_ids([card for _, card in exemplos]))
    achados, _ = _medir_exemplos(str(tmp_path / "prj"), cards)
    de = {card["id"]: slug for (slug, _), card in zip(exemplos, cards)}
    ruins = [(de[a["card"]], a["regra"], a["msg"]) for a in achados
             if _erro_do_card(a) or (a["regra"] in ("A10", "A11", "A12") and (de[a["card"]], a["regra"]) not in AVISOS_DO_REPERTORIO)]
    assert ruins == [], ruins
    # o A11 que fica é o da etiqueta pisando no título, e só ele
    a11 = [a for a in achados if a["regra"] == "A11"]
    assert [de[a["card"]] for a in a11] == ["empilhado-com-etiqueta"] and "tarja" in a11[0]["msg"]


@pytest.mark.navegador
def test_exemplo_da_colagem_editorial_medido_sem_erro(tmp_path, dados):
    """Os três layouts prontos de `exemplos/colagem-editorial.cards.json`, desenhados de verdade: nenhum erro (a
    margem, o quase alinhado, a folga torta, o giro, a assinatura), mesmo montados com o `cm editorial`."""
    with open(os.path.join(SKILL, "base", "exemplos", "colagem-editorial.cards.json"), encoding="utf-8") as f:
        cards = _arquivos_proprios(_com_ids(json.load(f)))
    achados, _ = _medir_exemplos(str(tmp_path / "prj"), cards)
    erros = [(a["card"], a["regra"], a["msg"]) for a in achados if a["nivel"] == "erro"]
    assert erros == [], erros


def test_um_destaque_manda_e_os_outros_apoiam():
    """Decisão 4: mais de um destaque pode; a regra vira hierarquia, e o A2 avisa só a partir de quatro."""
    regra = _linha_da_regra(5)
    for termo in ("manda", "apoia", "quatro", "`conferir A2`"):
        assert termo in regra, "a regra 5 não fala de %s" % termo
    assert conferir.DESTAQUES_DE_RUIDO == 4
    velhas = re.compile(r"Um destaque por card|fique com um só|licença pra dois destaques|seriam dois destaques|"
                        r"conta cada tarja como um destaque|Dois destaques brigam|tarja ali seria um segundo destaque|"
                        r"não vira um segundo destaque|O `conferir` vai avisar A2")
    for nome, texto in _todos_os_textos_da_skill().items():
        m = velhas.search(texto)
        assert not m, "%s ainda tem a regra antiga: %r" % (nome, m.group(0))


def test_escada_tem_o_ramo_da_foto_de_textura():
    """Decisão 1: foto sem rosto e sem assunto aceita o cartão por cima; com rosto ou assunto, a escada segue."""
    _, (_, _, tres), _ = _escada()
    for termo in ("textura", "sem rosto", "assunto", "cartão", "`cartao-sobre-foto`", "repertorio.md"):
        assert termo in tres, "o terceiro degrau não fala de %s" % termo
    for n in (2, 18):
        assert "textura" in _linha_da_regra(n), "a regra %d não fala do cartão sobre a foto de textura" % n
    assert "textura" in _skill_md().split("## 7. Compor")[1].split("## 8.")[0]


def test_capa_recortada_sobre_cor_e_excecao_escrita():
    """Decisão 2: a capa de foto cheia continua a primeira; a recortada sobre cor é exceção, bem menos."""
    capa = _receitas()["capa"]
    linha, = [l for l in capa.splitlines() if l.startswith("- **Pessoa recortada sobre cor")]
    for termo in ("exceção", "bem menos", "fundo", "enfeitado", "`pessoa-recortada-sobre-cor`", "A6"):
        assert termo in linha, "a variação recortada da capa não fala de %s" % termo
    assert "recortada" in _linha_da_regra(3) and "bem menos" in _linha_da_regra(3)


def test_mosaico_dois_por_dois_entra_na_regra_da_foto_grande():
    """Decisão 3: mosaico pode, o ideal é 2 × 2."""
    regra = _linha_da_regra(12)
    assert "mosaico" in regra and "2 × 2" in regra
    assert "2 × 2" in _repertorio()["mosaico"]


def test_skill_manda_ler_o_repertorio_junto_com_as_receitas():
    texto = _skill_md()
    paragrafo, = [p for p in texto.split("\n\n") if "base/conteudo-para-forma.md" in p and "Leia inteiros" in p]
    assert "base/repertorio.md" in paragrafo, "o SKILL.md manda ler o repertório no mesmo momento das receitas"
    decidir = re.sub(r"\s+", " ", texto.split("## 5. Ler a base e decidir")[1].split("## 6.")[0])
    assert decidir.find("cm repertorio") < decidir.find("1. **Classifique"), "a gaveta vem antes de escolher as formas"
    for trecho in ("cm repertorio mostrar", "cm repertorio usar", "material", "fora do computador"):
        assert trecho in decidir, "o passo de decidir não fala de %s" % trecho


def test_estilos_tem_as_linguagens_no_formato():
    """Cada linguagem de `estilos.md` diz como se reconhece, por que funciona, com que peças se monta,
    o que se repete no carrossel, pra que serve e o erro que mata; e o arquivo é lido junto com a base."""
    texto = _ler("estilos.md")
    nomes = re.findall(r"^## ([a-z-]+)$", texto, re.M)
    assert len(nomes) >= 10, "estilos.md precisa de pelo menos dez linguagens"
    blocos = re.split(r"^## ", texto, flags=re.M)
    for bloco in blocos:
        nome = bloco.split("\n", 1)[0]
        if nome not in nomes:
            continue
        for campo in ("**Reconhece:**", "**Por que funciona:**", "**Monta com:**", "**No carrossel:**", "**Serve:**", "**Cuidado:**"):
            assert campo in bloco, "a linguagem %s não tem %s" % (nome, campo)
    tabela = texto.split("## Como escolher", 1)[1]
    for nome in nomes:
        assert "`%s`" % nome in tabela, "a tabela de escolha não aponta %s" % nome
    skill = open(os.path.join(SKILL, "SKILL.md"), encoding="utf-8").read()
    assert "base/estilos.md" in skill and "`estilos.md`" in skill
    assert "estilos.md" in _ler("conceitos.md")
