"""A gaveta particular: os catálogos de formas (.md) e os elementos (imagens e SVG) que a pessoa guardou.

Fica em <dados>/repertorio/, fora do plugin e fora dos projetos: é material dela (templates que ela comprou,
anotações dela). Os catálogos ficam na raiz da gaveta e os elementos em `elementos/`. Nada aqui sai do
computador: `usar` só copia um elemento pra dentro de um projeto."""

import os
import shutil

from motor import dados_dir, dentro, gravar_por_troca
from motor import marca as _marca
from motor import projeto as _projeto


class ErroRepertorio(Exception):
    pass


CATALOGO = ".md"
LIMITE_DO_TITULO = 1 << 16     # a primeira linha de título é procurada só no começo do catálogo


def pasta():
    """A gaveta: <dados>/repertorio/ (não cria nada)."""
    return os.path.join(dados_dir(), "repertorio")


def _pasta_elementos():
    return os.path.join(pasta(), "elementos")


def _conferir_gaveta():
    """A gaveta e a pasta de elementos, quando existem, são pastas de verdade dentro da pasta de dados."""
    for caminho, raiz, nome in ((pasta(), dados_dir(), "repertorio/"), (_pasta_elementos(), pasta(), "repertorio/elementos/")):
        if os.path.islink(caminho) or (os.path.lexists(caminho) and not dentro(caminho, raiz)):
            raise ErroRepertorio("a pasta %s da sua gaveta é um atalho pra outro lugar. Apague esse atalho e rode de "
                                 "novo: o plugin só lê e grava dentro da gaveta (%s)." % (nome, pasta()))


def _nome_simples(nome, o_que):
    """O nome de um arquivo da gaveta, sem pasta nenhuma no caminho (nem `..`)."""
    if not isinstance(nome, str) or not nome or nome in (".", "..") or "/" in nome or "\\" in nome \
            or nome.startswith(".") or "\0" in nome:
        raise ErroRepertorio("%r não é o nome de um %s da gaveta: use só o nome do arquivo, como aparece em "
                             "cm repertorio listar" % (nome, o_que))
    return nome


def _arquivos(base, serve):
    """Os nomes dos arquivos de verdade (sem atalho, sem oculto) da pasta, em ordem."""
    if not os.path.isdir(base):
        return []
    return sorted(n for n in os.listdir(base) if not n.startswith(".") and serve(n)
                  and os.path.isfile(os.path.join(base, n)) and not os.path.islink(os.path.join(base, n)))


def _titulo(caminho):
    """A primeira linha de título (`# …`) do catálogo, sem os `#`; None se não tem."""
    with open(caminho, encoding="utf-8", errors="replace") as f:
        for linha in f.read(LIMITE_DO_TITULO).splitlines():
            if linha.startswith("#"):
                return linha.lstrip("#").strip() or None
    return None


def listar():
    """{"catalogos": [{nome, tamanho, titulo}], "elementos": [nomes]}; None se a gaveta ainda não existe."""
    _conferir_gaveta()
    if not os.path.isdir(pasta()):
        return None
    catalogos = [{"nome": n, "tamanho": os.path.getsize(os.path.join(pasta(), n)), "titulo": _titulo(os.path.join(pasta(), n))}
                 for n in _arquivos(pasta(), lambda n: n.lower().endswith(CATALOGO))]
    elementos = _arquivos(_pasta_elementos(), lambda n: n.lower().endswith(_marca.EXTENSOES_ELEMENTO))
    return {"catalogos": catalogos, "elementos": elementos}


def _tamanho(n):
    return "%d bytes" % n if n < 1024 else ("%.1f KB" % (n / 1024.0)).replace(".", ",")


def descrever(lista):
    """O texto do `cm repertorio`: os catálogos (nome, tamanho, título) e os elementos."""
    if lista is None:
        return "você ainda não tem repertório particular (guarde com: cm repertorio guardar <arquivo ou pasta>)"
    linhas = ["gaveta: %s" % pasta(), "catálogos (%d):" % len(lista["catalogos"])]
    linhas += ["  %s · %s%s" % (c["nome"], _tamanho(c["tamanho"]), " · " + c["titulo"] if c["titulo"] else "")
               for c in lista["catalogos"]] or ["  nenhum"]
    linhas.append("elementos (%d):" % len(lista["elementos"]))
    linhas += ["  " + n for n in lista["elementos"]] or ["  nenhum"]
    return "\n".join(linhas)


def mostrar(nome):
    """O texto de um catálogo da gaveta (o nome com ou sem `.md`)."""
    _conferir_gaveta()
    nome = _nome_simples(nome, "catálogo")
    if not nome.lower().endswith(CATALOGO):
        nome += CATALOGO
    caminho = os.path.join(pasta(), nome)
    if os.path.islink(caminho):
        raise ErroRepertorio("%s é um atalho pra outro arquivo: o plugin só lê o que está dentro da gaveta" % nome)
    if not os.path.isfile(caminho) or not dentro(caminho, pasta()):
        existem = [c["nome"] for c in (listar() or {}).get("catalogos", [])]
        raise ErroRepertorio("não achei o catálogo %s na gaveta (tem: %s)" % (nome, ", ".join(existem) or "nenhum"))
    with open(caminho, encoding="utf-8", errors="replace") as f:
        return f.read()


def _motivo_de_recusa(caminho):
    """Por que o arquivo não entra na gaveta; None se entra."""
    if os.path.islink(caminho):
        return "é um atalho pra outro arquivo: guarde o arquivo de verdade"
    if not os.path.isfile(caminho):
        return "não é um arquivo"
    baixo = caminho.lower()
    if baixo.endswith(CATALOGO):
        try:
            with open(caminho, "rb") as f:
                f.read().decode("utf-8")
        except UnicodeDecodeError:
            return "não abre como texto (o catálogo é um .md em UTF-8)"
        return None
    if baixo.endswith(_marca.EXTENSOES_ELEMENTO):
        return _marca._motivo_de_recusa(caminho)
    return "não é catálogo nem elemento (entram .md, png, jpg, webp e svg)"


def _destino(nome):
    """O caminho relativo à gaveta: o catálogo na raiz, a imagem e o SVG em elementos/."""
    return nome if nome.lower().endswith(CATALOGO) else "elementos/" + nome


def guardar(origens):
    """Copia catálogos (.md), imagens e SVGs pra gaveta (cria a pasta; o de mesmo nome é trocado).

    Cada origem é um arquivo ou uma pasta (sem entrar nas subpastas). Arquivo pedido pelo nome que não serve
    (atalho, outro tipo, não abre) é erro e nada entra; numa pasta, o que não serve fica de fora e vem listado.
    Devolve {"guardados": [caminhos relativos à gaveta], "recusados": [(nome, motivo)]}."""
    _conferir_gaveta()
    entram, recusados = {}, []
    for origem in origens:
        if os.path.islink(os.path.normpath(origem)):        # normpath: `pasta/` também é o atalho `pasta`
            raise ErroRepertorio("%s é um atalho: guarde o arquivo ou a pasta de verdade" % origem)
        if os.path.isdir(origem):
            for n in sorted(os.listdir(origem)):
                caminho = os.path.join(origem, n)
                if n.startswith(".") or os.path.isdir(caminho) and not os.path.islink(caminho):
                    continue
                motivo = _motivo_de_recusa(caminho)
                if motivo:
                    recusados.append((n, motivo))
                else:
                    entram[_destino(n)] = caminho
        elif os.path.lexists(origem):
            motivo = _motivo_de_recusa(origem)
            if motivo:
                raise ErroRepertorio("%s não entra na gaveta: %s" % (origem, motivo))
            entram[_destino(os.path.basename(origem))] = origem
        else:
            raise ErroRepertorio("não achei %s" % origem)
    if not entram:
        raise ErroRepertorio("não achei nada pra guardar (entram catálogos .md e elementos png, jpg, webp e svg)")
    for sub in sorted(set(os.path.dirname(d) for d in entram)):
        os.makedirs(os.path.join(pasta(), sub), exist_ok=True)
    _conferir_gaveta()                                   # criada agora: continua sendo pasta de verdade
    ordem = sorted(entram, key=lambda d: (d.startswith("elementos/"), d))
    for destino in ordem:
        try:
            gravar_por_troca(os.path.join(pasta(), destino), lambda tmp, de=entram[destino]: shutil.copyfile(de, tmp))
        except OSError as e:
            raise ErroRepertorio("não consegui copiar %s (%s)" % (entram[destino], e.strerror or e))
    return {"guardados": ordem, "recusados": recusados}


def usar(pasta_prj, elemento):
    """Copia um elemento da gaveta pra <projeto>/repertorio/ e devolve o caminho pra peça (`repertorio/<nome>`)."""
    if not os.path.isfile(os.path.join(pasta_prj, _projeto.ARQUIVO)):
        raise ErroRepertorio("%s não é a pasta de um projeto (falta o %s). Crie com cm novo ou confira o caminho."
                             % (pasta_prj, _projeto.ARQUIVO))
    _conferir_gaveta()
    if isinstance(elemento, str) and elemento.startswith("elementos/"):
        elemento = elemento[len("elementos/"):]
    nome = _nome_simples(elemento, "elemento")
    origem = os.path.join(_pasta_elementos(), nome)
    if os.path.islink(origem):
        raise ErroRepertorio("%s é um atalho pra outro arquivo: o plugin só usa o que está dentro da gaveta" % nome)
    if not os.path.isfile(origem) or not dentro(origem, _pasta_elementos()):
        existem = (listar() or {}).get("elementos", [])
        raise ErroRepertorio("não achei o elemento %s na gaveta (tem: %s)" % (nome, ", ".join(existem) or "nenhum"))
    destino = os.path.join(pasta_prj, "repertorio")
    if os.path.islink(destino) or not dentro(destino, pasta_prj):
        raise ErroRepertorio("a pasta repertorio/ do projeto aponta pra fora dele (é um atalho). Apague esse atalho e "
                             "rode de novo: o plugin só grava dentro da pasta do projeto.")
    os.makedirs(destino, exist_ok=True)
    try:
        gravar_por_troca(os.path.join(destino, nome), lambda tmp: shutil.copyfile(origem, tmp))
    except OSError as e:
        raise ErroRepertorio("não consegui copiar %s (%s)" % (nome, e.strerror or e))
    return "repertorio/" + nome
