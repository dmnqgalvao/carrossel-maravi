# carrossel maravi

Plugin do Claude Code que diagrama carrosséis de Instagram a partir da copy, das fotos e da identidade da marca. Você conversa em português, ele divide o texto em cards, desenha, confere e devolve as imagens em 1080 × 1350.

## Instalar

Na aba **Code** do aplicativo do Claude no computador, cole esta mensagem e envie (aceite quando ele pedir permissão pra rodar um comando):

```
Instala o plugin carrossel-maravi deste link: https://github.com/dmnqgalvao/carrossel-maravi. Faz tudo você pelo terminal (se o comando claude não existir, usa o programa da variável CLAUDE_CODE_EXECPATH) e, se faltar o Git, me ajuda a instalar.
```

Depois abra uma sessão nova.

<details><summary>Prefere pelo comando?</summary>

Um de cada vez, e o segundo só depois que o primeiro disser que deu certo:

```
/plugin marketplace add dmnqgalvao/carrossel-maravi
```

```
/plugin install carrossel-maravi@carrossel-maravi
```

</details>

Abra uma sessão nova e escreva: `maravi: faz esse carrossel pra mim`, com a copy, as fotos e a marca.

## Ler mais

- **[Manual](MANUAL.md)**: como usar, do primeiro carrossel aos ajustes.
- [O que o plugin faz e o que ainda não faz](plugins/carrossel-maravi/README.md)
- [Licença MIT](LICENSE) e [avisos de terceiros](NOTICES.md)

Depois de montar, ele abre uma tela no seu navegador pra você ajustar com o mouse e exportar as imagens ou um PDF que abre editável no Canva.

Tudo roda no seu computador: marcas, fotos e carrosséis não saem dele.

Feito por Domi Galvão · [domigalvao.com](https://domigalvao.com)
