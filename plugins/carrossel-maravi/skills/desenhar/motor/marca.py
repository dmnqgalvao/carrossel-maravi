"""Identidade de marca: cores, as duas vozes de fonte e as chaves de estilo."""

import copy
import json
import os
import re
import shutil
import tempfile
from collections import Counter

from motor import dados_dir, dentro, gravar_por_troca, trocar
from motor.projeto import NOMES_PALETA, _mesclar, slug

CAIXAS = ("normal", "alta", "minusculas")
LEGIBILIDADES = ("escurecer", "degrade", "sombra", "suporte")
ENFEITES = ("seco", "medio", "enfeitado")
CANTOS = ("retos", "arredondados")
POSICOES = ("sup_esq", "sup_centro", "sup_dir", "inf_esq", "inf_centro", "inf_dir")
TIPOS_ASSINATURA = ("nenhuma", "arroba", "logo")

PADRAO = {
    "nome": "padrão",
    "cores": {
        "fundo_claro": "#f7f7f7",
        "fundo_escuro": "#2b2b2b",
        "texto_claro": "#ffffff",
        "texto_escuro": "#2b2b2b",
        "acento": "#fb76b2",
        "acento2": None,
    },
    "fontes": {
        "grita": {"familia": "Bricolage Grotesque", "peso": 800},
        "conversa": {"familia": "DM Sans", "peso": 400},
        "extra": None,
    },
    "titulo_caixa": "normal",
    "legibilidade": "escurecer",
    "enfeite": "seco",
    "cantos": "retos",
    "assinatura": {"tipo": "nenhuma"},
    "texto": {"alvo": 30, "teto": 50},
    "margem": 108,
    "observacoes": [],
}

_HEX = re.compile(r"^#[0-9a-fA-F]{6}$")
# o recado da marca que não quer a foto tratada: "sem degradê", "sem película", "não quero degradê", "nada de película"
# ("nada de degradê roxo" fala do degradê colorido de enfeite, não da película da foto)
_SEM_TRATAR = re.compile(r"\b(sem|nada de|não quero|nao quero|nunca)\s+(degrad[eê]|pel[ií]cula)(?!\s+(roxo|colorid))"
                         r"|\bn[ãa]o\s+(quero\s+)?(escurecer|degrad[eê]|pel[ií]cula)", re.I)
# os modos de legibilidade que não mexem na foto
SEM_TRATAR_FOTO = ("sombra", "suporte")
_PREFIXO = re.compile(r"^[A-Z]{6}\+")


class ErroMarca(Exception):
    """Erro de marca, com mensagem pronta pra mostrar à pessoa."""


# ---------------------------------------------------------------- esquema

def _misturar(base, extra):
    """Cópia de `base` com `extra` por cima; objetos se misturam, o resto substitui."""
    if not isinstance(base, dict) or not isinstance(extra, dict):
        return copy.deepcopy(extra)
    r = copy.deepcopy(base)
    for k, v in extra.items():
        r[k] = _misturar(base[k], v) if isinstance(base.get(k), dict) and isinstance(v, dict) else copy.deepcopy(v)
    return r


def completar(parcial):
    """Marca inteira: o padrão com `parcial` por cima. Nunca altera `parcial` nem PADRAO."""
    if not isinstance(parcial, dict):
        return copy.deepcopy(PADRAO)
    m = _misturar(PADRAO, parcial)
    if isinstance(parcial.get("assinatura"), dict):
        m["assinatura"] = copy.deepcopy(parcial["assinatura"])
    return m


def _num(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def _enum(erros, m, campo, opcoes):
    if m.get(campo) not in opcoes:
        erros.append("%s: precisa ser um de: %s" % (campo, ", ".join(opcoes)))


def _validar_fonte(erros, caminho, f, pode_ser_nula):
    if f is None:
        if not pode_ser_nula:
            erros.append("%s: obrigatória" % caminho)
        return
    if not isinstance(f, dict):
        erros.append("%s: precisa ser objeto {familia, peso}" % caminho)
        return
    if not isinstance(f.get("familia"), str) or not f["familia"].strip():
        erros.append("%s.familia: precisa ser o nome da fonte" % caminho)
    if not _num(f.get("peso")) or not 1 <= f["peso"] <= 1000:
        erros.append("%s.peso: precisa ser número de 1 a 1000" % caminho)


def validar(m):
    """Lista de problemas (vazia = válida). Campos que faltam valem o padrão."""
    if not isinstance(m, dict):
        return ["marca: precisa ser objeto"]
    m = completar(m)
    erros = []
    if not isinstance(m["nome"], str) or not m["nome"].strip():
        erros.append("nome: precisa ser texto")
    if not isinstance(m["cores"], dict):
        erros.append("cores: precisa ser objeto")
    else:
        for nome in NOMES_PALETA:
            v = m["cores"].get(nome)
            if v is None and nome == "acento2":
                continue
            if not isinstance(v, str) or not _HEX.match(v):
                erros.append("cores.%s: precisa ser #rrggbb" % nome)
    if not isinstance(m["fontes"], dict):
        erros.append("fontes: precisa ser objeto")
    else:
        _validar_fonte(erros, "fontes.grita", m["fontes"].get("grita"), False)
        _validar_fonte(erros, "fontes.conversa", m["fontes"].get("conversa"), False)
        _validar_fonte(erros, "fontes.extra", m["fontes"].get("extra"), True)
    _enum(erros, m, "titulo_caixa", CAIXAS)
    _enum(erros, m, "legibilidade", LEGIBILIDADES)
    _enum(erros, m, "enfeite", ENFEITES)
    _enum(erros, m, "cantos", CANTOS)
    a = m["assinatura"]
    if not isinstance(a, dict) or a.get("tipo") not in TIPOS_ASSINATURA:
        erros.append("assinatura.tipo: precisa ser um de: " + ", ".join(TIPOS_ASSINATURA))
    elif a["tipo"] != "nenhuma":
        if a.get("posicao") not in POSICOES:
            erros.append("assinatura.posicao: precisa ser um de: " + ", ".join(POSICOES))
        campo = "texto" if a["tipo"] == "arroba" else "arquivo"
        if not isinstance(a.get(campo), str) or not a[campo]:
            erros.append("assinatura.%s: obrigatório" % campo)
    t = m["texto"]
    if not isinstance(t, dict) or not _num(t.get("alvo")) or not _num(t.get("teto")):
        erros.append("texto: precisa ser {alvo, teto} com números")
    elif not isinstance(t["alvo"], int) or not isinstance(t["teto"], int) or t["alvo"] < 1:
        erros.append("texto: alvo e teto são palavras por card, inteiros, com alvo 1 ou mais")
    elif t["teto"] < t["alvo"]:
        erros.append("texto.teto: não pode ser menor que o alvo")
    if not _num(m["margem"]) or m["margem"] < 0:
        erros.append("margem: precisa ser número, 0 ou mais")
    if not isinstance(m["observacoes"], list) or not all(isinstance(o, str) for o in m["observacoes"]):
        erros.append("observacoes: precisa ser lista de textos")
    return erros


def nao_trata_foto(m):
    """A marca não quer a foto tratada pra legibilidade (nada de `escurecer` nem `degrade`)? Diz isso o modo
    `legibilidade` `sombra` ou `suporte`, ou um recado nas `observacoes` ("sem degradê", "sem película")."""
    m = completar(m if isinstance(m, dict) else {})
    if m.get("legibilidade") in SEM_TRATAR_FOTO:
        return True
    obs = m.get("observacoes") if isinstance(m.get("observacoes"), list) else []
    return any(isinstance(o, str) and _SEM_TRATAR.search(o) for o in obs)


def conferir_do_projeto(m):
    """A marca que veio no projeto.json, completa; ErroMarca com os campos errados se não for válida."""
    erros = validar(m)
    if erros:
        raise ErroMarca("a marca do projeto (campo marca do projeto.json) está inválida:\n"
                        + "\n".join("marca." + e for e in erros)
                        + "\nAplique de novo uma marca salva (cm marca aplicar) ou corrija esses campos.")
    return completar(m)


def cor(m, valor):
    """Nome da paleta ou #rrggbb -> #rrggbb."""
    if isinstance(valor, str) and _HEX.match(valor):
        return valor.lower()
    if valor in NOMES_PALETA:
        c = completar(m)["cores"].get(valor)
        if not c:
            raise ErroMarca("a marca não tem a cor %s" % valor)
        return c
    raise ErroMarca("cor %r não é #rrggbb nem nome da paleta (%s)" % (valor, ", ".join(NOMES_PALETA)))


# ---------------------------------------------------------------- biblioteca de marcas

def _pasta_marcas():
    return os.path.join(dados_dir(), "marcas")


def _pasta(nome):
    s = slug(nome) if isinstance(nome, str) else ""
    if not s:
        raise ErroMarca("nome de marca inválido: use letras ou números")
    return os.path.join(_pasta_marcas(), s)


def pasta_da_marca(nome):
    """Pasta da marca em <dados>/marcas/<slug>/ (não cria nada)."""
    return _pasta(nome)


def _logo_de(m, pasta):
    """Caminho absoluto do logo da marca (relativo à pasta da marca, ou absoluto); None sem logo."""
    a = m["assinatura"]
    if a.get("tipo") != "logo":
        return None
    arq = a["arquivo"]
    return arq if os.path.isabs(arq) else os.path.join(pasta, arq)


def salvar(m):
    """Grava a marca (completa) em <dados>/marcas/<slug>/ e devolve essa pasta.

    Logo fora da pasta da marca é copiado pra lá como logo.<ext>; `assinatura.arquivo` guarda o
    caminho relativo à pasta da marca. Um caminho relativo vale a partir da pasta da marca, se
    o arquivo estiver lá, ou da pasta atual. A chave `elementos` (que o `marca mostrar` acrescenta)
    é ignorada: os elementos são arquivos da pasta da marca, não parte da identidade."""
    if isinstance(m, dict):
        m = {k: v for k, v in m.items() if k != "elementos"}
    m = completar(m)
    erros = validar(m)
    if erros:
        raise ErroMarca("marca inválida:\n" + "\n".join(erros))
    pasta = _pasta(m["nome"])
    logo = None
    if m["assinatura"]["tipo"] == "logo":
        logo = _logo_de(m, pasta)
        if not os.path.isfile(logo):
            logo = os.path.abspath(m["assinatura"]["arquivo"])
        if not os.path.isfile(logo):
            raise ErroMarca("não achei o logo %s" % m["assinatura"]["arquivo"])
    os.makedirs(os.path.join(pasta, "elementos"), exist_ok=True)
    if logo is not None:
        if not dentro(logo, pasta):
            destino = os.path.join(pasta, "logo" + os.path.splitext(logo)[1])
            shutil.copyfile(logo, destino)
            logo = destino
        m["assinatura"]["arquivo"] = os.path.relpath(logo, pasta).replace(os.sep, "/")
    fd, tmp = tempfile.mkstemp(prefix=".marca-", suffix=".tmp", dir=pasta)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write(json.dumps(m, ensure_ascii=False, indent=2) + "\n")
        trocar(tmp, os.path.join(pasta, "marca.json"))
    except BaseException:
        if os.path.exists(tmp):
            os.remove(tmp)
        raise
    return pasta


MAIS = "+ "    # em `mudar`, observação que começa assim entra no fim da lista em vez de trocar a lista


def _observacoes(atuais, valor):
    """As observações depois da mudança: a lista nova, ou as atuais com a de `"+ texto"` no fim."""
    if isinstance(valor, str):
        nova = valor[len(MAIS):].strip() if valor.startswith(MAIS) else ""
        if not nova:
            raise ErroMarca('observacoes: pra acrescentar uma, escreva "+ texto" (com o + e um espaço na frente); '
                            "pra trocar todas, passe a lista inteira")
        return list(atuais) + [nova]
    return valor


def mudar(nome, mudancas):
    """Mescla campos numa marca guardada, valida, grava e devolve a pasta dela.

    Como o `card mudar`: nos campos que são objeto (cores, fontes, texto, assinatura) só o que veio muda, e
    `null` devolve o campo ao padrão. Assinatura que muda de `tipo` é trocada inteira. Observação
    escrita como `"+ texto"` entra no fim da lista. O nome não muda por aqui (ele dá o nome da pasta): `nome`
    nas mudanças só passa se for o da própria marca, em qualquer caixa, e o guardado fica como estava."""
    atual = ler(nome)
    if not isinstance(mudancas, dict):
        raise ErroMarca("mudanças: precisa ser um objeto com os campos da marca que mudam")
    mudancas = {k: v for k, v in mudancas.items() if k != "elementos"}
    if "nome" in mudancas:      # o mesmo nome em outra caixa ou sem acento é a mesma marca (a pasta é o slug)
        nome_novo = mudancas.pop("nome")
        if not isinstance(nome_novo, str) or slug(nome_novo) != slug(atual["nome"]):
            raise ErroMarca("não dá pra mudar o nome de uma marca por aqui: crie outra com cm marca criar")
    if "observacoes" in mudancas:
        mudancas["observacoes"] = _observacoes(atual["observacoes"], mudancas["observacoes"])
    assinatura = mudancas.get("assinatura")
    if isinstance(assinatura, dict) and "tipo" in assinatura and assinatura["tipo"] != atual["assinatura"].get("tipo"):
        atual["assinatura"] = {}                 # arroba <-> logo: a nova substitui a antiga inteira
    return salvar(_mesclar(atual, mudancas))    # null tira o campo e o salvar completa com o padrão


EXTENSOES_ELEMENTO = (".png", ".jpg", ".jpeg", ".webp", ".svg")


def _motivo_de_recusa(caminho):
    """Por que o arquivo não entra como elemento da marca; None se entra."""
    if os.path.islink(caminho):
        return "é um atalho pra outro arquivo: traga o arquivo de verdade"
    if not os.path.isfile(caminho):
        return "não é um arquivo"
    if not caminho.lower().endswith(EXTENSOES_ELEMENTO):
        return "não é imagem nem SVG (entram png, jpg, webp e svg)"
    try:
        if caminho.lower().endswith(".svg"):
            with open(caminho, "rb") as f:
                if b"<svg" not in f.read(1 << 20).lower():
                    return "não abre como SVG"
        else:
            from PIL import Image
            with Image.open(caminho) as im:
                im.verify()
    except Exception:           # o Pillow levanta de tudo quando o arquivo não é o que a extensão diz
        return "não abre como imagem"
    return None


def trazer_elementos(nome, origens):
    """Copia imagens e SVGs pra `elementos/` da marca guardada (cria a pasta; o de mesmo nome é trocado).

    Cada origem é um arquivo ou uma pasta (sem entrar nas subpastas). Arquivo pedido pelo nome que não serve
    (atalho, não é imagem, não abre) é erro e nada entra; numa pasta, o que não serve fica de fora e vem
    listado. Devolve {"trazidos": [nomes], "recusados": [(nome, motivo)]}."""
    pasta = _pasta(nome)
    ler(nome)                                    # a marca precisa existir
    destino = os.path.join(pasta, "elementos")
    if os.path.islink(destino) or not dentro(destino, pasta):
        raise ErroMarca("a pasta elementos/ da marca %s aponta pra fora dela (é um atalho). Apague esse atalho e "
                        "rode de novo: o plugin só grava dentro da pasta da marca." % nome)
    entram, recusados = {}, []
    for origem in origens:
        if os.path.islink(os.path.normpath(origem)):          # normpath: `pasta/` também é o atalho `pasta`
            raise ErroMarca("%s é um atalho: traga o arquivo ou a pasta de verdade" % origem)
        if os.path.isdir(origem):
            for n in sorted(os.listdir(origem)):
                caminho = os.path.join(origem, n)
                if n.startswith(".") or os.path.isdir(caminho) and not os.path.islink(caminho):
                    continue
                motivo = _motivo_de_recusa(caminho)
                if motivo:
                    recusados.append((n, motivo))
                else:
                    entram[n] = caminho
        elif os.path.exists(origem):
            motivo = _motivo_de_recusa(origem)
            if motivo:
                raise ErroMarca("%s não entra como elemento: %s" % (origem, motivo))
            entram[os.path.basename(origem)] = origem
        else:
            raise ErroMarca("não achei %s" % origem)
    if not entram:
        raise ErroMarca("não achei imagem nem SVG pra trazer (entram png, jpg, webp e svg)")
    os.makedirs(destino, exist_ok=True)
    for n in sorted(entram):
        try:
            gravar_por_troca(os.path.join(destino, n), lambda tmp, de=entram[n]: shutil.copyfile(de, tmp))
        except OSError as e:
            raise ErroMarca("não consegui copiar %s (%s)" % (entram[n], e.strerror or e))
    return {"trazidos": sorted(entram), "recusados": recusados}


def _ler_arquivo(arq):
    try:
        with open(arq, encoding="utf-8") as f:
            return json.load(f)
    except OSError as e:
        raise ErroMarca("não consegui abrir %s: %s" % (arq, e))
    except ValueError as e:
        raise ErroMarca("%s está quebrado (%s)" % (arq, e))


def listar():
    """Nomes das marcas guardadas, em ordem alfabética."""
    base = _pasta_marcas()
    if not os.path.isdir(base):
        return []
    nomes = []
    for d in sorted(os.listdir(base)):
        arq = os.path.join(base, d, "marca.json")
        if os.path.isfile(arq):
            nome = _ler_arquivo(arq).get("nome")
            nomes.append(nome if isinstance(nome, str) and nome else d)
    return nomes


def ler(nome):
    """Marca guardada (completa). Aceita o nome ou o slug."""
    arq = os.path.join(_pasta(nome), "marca.json")
    if not os.path.isfile(arq):
        raise ErroMarca("não existe a marca %r (guardadas: %s)" % (nome, ", ".join(listar()) or "nenhuma"))
    return completar(_ler_arquivo(arq))


def elementos(nome):
    """Arquivos da pasta elementos/ da marca (caminhos relativos a ela), em ordem."""
    base = os.path.join(_pasta(nome), "elementos")
    achados = []
    for raiz, _, arquivos in os.walk(base):
        for a in arquivos:
            achados.append(os.path.relpath(os.path.join(raiz, a), base).replace(os.sep, "/"))
    return sorted(achados)


def _tirar(caminho):
    if os.path.islink(caminho) or os.path.isfile(caminho):
        os.remove(caminho)
    elif os.path.isdir(caminho):
        shutil.rmtree(caminho)


def aplicar(pasta_prj, nome):
    """Copia a marca guardada para projeto["marca"], e o logo e os elementos para <projeto>/marca/.

    O logo vira marca/logo.<ext> e os elementos ficam em marca/elementos/ com o nome que têm.
    Aplicar de novo troca a pasta marca/ inteira; nada fora dela é apagado. Roda dentro da trava do projeto."""
    from motor import projeto
    with projeto.trava(pasta_prj):
        _aplicar(pasta_prj, nome)


def _aplicar(pasta_prj, nome):
    from motor import projeto
    m = ler(nome)
    origem = _pasta(nome)
    dados = projeto.ler(pasta_prj)
    logo = _logo_de(m, origem)
    if logo is not None and not os.path.isfile(logo):
        raise ErroMarca("não achei o logo da marca %s: %s" % (m["nome"], logo))
    destino = os.path.join(pasta_prj, "marca")
    if not dentro(destino, pasta_prj):
        raise ErroMarca("a pasta marca/ do projeto aponta pra fora dele (é um atalho). Apague esse atalho e "
                        "rode de novo: o plugin só grava dentro da pasta do projeto.")
    tmp = tempfile.mkdtemp(prefix=".marca-", dir=pasta_prj)
    try:
        pasta_elementos = os.path.join(origem, "elementos")
        if os.path.isdir(pasta_elementos):
            # atalho não entra no projeto: nem o arquivo de fora, nem o próprio atalho
            shutil.copytree(pasta_elementos, os.path.join(tmp, "elementos"),
                            ignore=lambda d, nomes: [n for n in nomes if os.path.islink(os.path.join(d, n))])
        else:
            os.makedirs(os.path.join(tmp, "elementos"))
        if logo is not None:
            nome_logo = "logo" + os.path.splitext(logo)[1]
            shutil.copyfile(logo, os.path.join(tmp, nome_logo))
            m["assinatura"]["arquivo"] = "marca/" + nome_logo
        _tirar(destino)
        trocar(tmp, destino)
    except BaseException:
        shutil.rmtree(tmp, ignore_errors=True)
        raise
    dados["marca"] = m
    projeto.gravar(pasta_prj, dados)


# ---------------------------------------------------------------- sugestões a partir de um material

def _sem_prefixo(nome):
    """Tira o prefixo de subconjunto de PDF (ABCDEF+Fonte)."""
    return _PREFIXO.sub("", nome)


def _hex(rgb):
    return "#%02x%02x%02x" % tuple(rgb[:3])


def _cores_dominantes(im, n=6):
    from PIL import Image
    im = im.convert("RGB")
    im.thumbnail((200, 200))
    q = im.quantize(colors=n, method=Image.MEDIANCUT)
    pal = q.getpalette()
    usados = sorted(q.getcolors(), reverse=True)  # [(quantidade, índice)]
    return [_hex(pal[i * 3:i * 3 + 3]) for _, i in usados][:n]


def cores_dominantes(im, n=6):
    """Até `n` cores (#rrggbb) de uma imagem PIL, da mais presente pra menos."""
    return _cores_dominantes(im, n)


def _sugerir_pdf(caminho):
    import pymupdf
    try:
        doc = pymupdf.open(caminho)
    except Exception as e:
        raise ErroMarca("não consegui abrir o PDF %s: %s" % (caminho, e))
    try:
        uso = Counter()
        for pagina in doc:
            for bloco in pagina.get_text("dict")["blocks"]:
                for linha in bloco.get("lines", []):
                    for span in linha["spans"]:
                        n = len(span["text"].strip())
                        if n and span.get("font"):
                            uso[_sem_prefixo(span["font"])] += n
        cores = []
        if doc.page_count:
            from PIL import Image
            pix = doc[0].get_pixmap(matrix=pymupdf.Matrix(0.5, 0.5), alpha=False)
            cores = _cores_dominantes(Image.frombytes("RGB", (pix.width, pix.height), pix.samples))
    finally:
        doc.close()
    return {"fontes": [f for f, _ in sorted(uso.items(), key=lambda kv: (-kv[1], kv[0]))], "cores": cores}


def sugerir(caminho):
    """{"fontes": [...do mais usado ao menos], "cores": ["#hex", ... até 6]} a partir de PDF ou imagem."""
    if not os.path.isfile(caminho):
        raise ErroMarca("não achei o arquivo %s" % caminho)
    if caminho.lower().endswith(".pdf"):
        return _sugerir_pdf(caminho)
    from PIL import Image
    try:
        with Image.open(caminho) as im:
            return {"fontes": [], "cores": _cores_dominantes(im)}
    except OSError:
        raise ErroMarca("%s não é PDF nem imagem que eu consiga abrir" % caminho)
