"""Lê o --junitxml do pytest e emite UMA anotação de erro do GitHub com os testes que falharam.

    python .github/anotar_falhas.py <junit.xml> "<título>"

Por teste: o nome e as 3 primeiras linhas da mensagem de erro. As anotações se leem pela API pública
(check-runs/<job>/annotations), sem login; o log inteiro, não."""

import sys
import xml.etree.ElementTree as ET

LIMITE = 60000


def _escapar(texto):
    return texto.replace("%", "%25").replace("\r", "").replace("\n", "%0A")


def main(caminho, titulo):
    try:
        raiz = ET.parse(caminho).getroot()
    except (OSError, ET.ParseError) as e:
        print("::error title=%s::não li o %s (%s)" % (_escapar(titulo).replace(":", "%3A").replace(",", "%2C"),
                                                     caminho, _escapar(str(e))))
        return
    partes = []
    for caso in raiz.iter("testcase"):
        for tipo in ("failure", "error"):
            falha = caso.find(tipo)
            if falha is None:
                continue
            nome = "%s::%s" % (caso.get("classname", ""), caso.get("name", ""))
            # a mensagem curta e, depois, as linhas "E ..." do traceback (o que o pytest diz que deu errado)
            corpo_falha = (falha.text or "").splitlines()
            linhas = [l for l in (falha.get("message") or "").splitlines() if l.strip()]
            linhas += [l for l in corpo_falha if l.startswith("E ")]
            linhas += [l for l in corpo_falha[-2:] if l.strip()]   # o arquivo:linha do fim
            vistas = []
            for l in (l.strip() for l in linhas):
                if l not in vistas:
                    vistas.append(l)
            linhas = vistas[:3]
            partes.append("[%s] %s\n  %s" % (tipo, nome, "\n  ".join(l.strip()[:400] for l in linhas)))
    corpo = "%d falha(s)\n" % len(partes) + "\n".join(partes)
    if len(corpo) > LIMITE:
        corpo = corpo[:LIMITE] + "\n(cortado)"
    titulo = _escapar(titulo).replace(":", "%3A").replace(",", "%2C")
    print("::error title=%s::%s" % (titulo, _escapar(corpo)))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
