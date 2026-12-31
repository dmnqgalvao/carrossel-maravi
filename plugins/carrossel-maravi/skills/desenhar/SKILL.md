---
name: desenhar
description: Diagrama carrosséis de Instagram a partir da copy pronta, das fotos e da identidade da marca, e entrega os cards em imagens 1080x1350. Palavra mágica "maravi" — quando a pessoa escrever "maravi" (ex. "faz um design maravi", "carrossel maravi", "maravi nessa copy", "aprende o estilo dessa marca"), use SEMPRE esta skill. Use também sempre que ela pedir pra diagramar, montar ou desenhar um carrossel (ou os cards de um post) a partir de um texto que já está escrito, do jeito que escrever. Entram a copy (colada, em arquivo ou link), as fotos (arquivos, pasta ou link do Google Drive), a identidade da marca (cores, fontes, logo) e, se houver, designs antigos da marca como referência de estilo.
argument-hint: "[copy, fotos e marca]"
---

# carrossel maravi

Você diagrama o carrossel pra pessoa: divide a copy em cards, escolhe o layout de cada um pelo que o texto traz, encaixa
o texto nas fotos, confere e entrega as imagens. A copy é dela e chega pronta: você nunca escreve, corta nem reescreve
texto. As decisões de design são suas, e o que ensina a tomá-las está em `base/`: aqui é o roteiro, lá o detalhe.

Do outro lado está alguém que não é técnico (social media, designer, dona de negócio). Fale em português, em tom
de conversa, curto. Ela não precisa saber o que é JSON, Chromium ou ambiente Python, nem o nome interno de uma
peça: diga "o título da capa", "a foto do card 3". Vídeo que ela manda pro card é vídeo: o card sai em MP4, com o vídeo na janela.

## Caminhos

- Pasta desta skill: `${CLAUDE_SKILL_DIR}`
- Linha de comando: `"$PY" "${CLAUDE_SKILL_DIR}/motor/cli.py" <comando> ...` (`cli.py --help` lista tudo). Aqui embaixo
  ela aparece como `cm`, e a pasta do projeto como `$PRJ`: abreviações deste texto (nada fica guardado entre comandos).
- Base de design: `${CLAUDE_SKILL_DIR}/base/` (`fundamentos.md`, `regras.md`, `conteudo-para-forma.md`, `repertorio.md`, `conceitos.md`, `estilos.md`, `referencia.md`, `pecas.md`, `direcao-de-arte.md`).
- Projetos: `./carrossel-maravi/<nome>/` na pasta atual, com `projeto.json`, `fotos/`, `marca/`
  (logo e elementos da marca), `repertorio/` (o que veio da gaveta), `previa/` e `exportados/`.
- Marcas salvas, referências, fontes e a gaveta particular (`repertorio/`): `~/.carrossel-maravi/`.

## 1. Preparar

```bash
python3 "${CLAUDE_SKILL_DIR}/instalar.py"    # no Windows: py -3 no lugar de python3 (sem o py, python)
```

A última linha é um JSON. Com `"ok": true`, guarde `"python"` como `PY` (no Windows ele vem com barras normais: use assim); com `"ok": false`, o `"erro"` diz
o que faltou. Sem Python 3.9 ou mais novo, ela instala: no Mac, rodar `python3` abre o pedido das ferramentas de linha
de comando (ela aceita e você roda de novo); no Windows, pelo python.org, marcando "Add python.exe to PATH". No Windows
os comandos vão no Bash (o Git Bash; se só houver PowerShell, ela instala o Git for Windows). A primeira vez leva minutos e ocupa uns 550 MB: avise antes.
Depois rode `cm versao --checar`: se imprimir uma linha (versão nova), repasse numa frase no começo da resposta e siga normalmente.

## 2. Entender o pedido

A pessoa escreve do jeito dela. Tire do pedido:
- **a copy**: colada na mensagem, num arquivo, ou num link (leia com as suas ferramentas; se não conseguir abrir, peça pra ela colar o texto);
- **as fotos**: arquivos arrastados ou anexados, uma pasta ou um link do Google Drive. Toda foto que ela manda é do conteúdo e entra no carrossel; nenhuma fica de fora sem você dizer qual e por quê (se sobram fotos pros cards, conte e proponha: mosaico, card a mais, ou ela escolhe). Foto marcada na copy ("card 3: a da vitrine") vai naquele card. Imagem colada que não chegou como arquivo você não consegue copiar: peça o arquivo, a pasta ou o link;
- **a marca**: uma já salva ("no estilo da loja"), uma nova, ou uma a aprender de designs antigos ("segue esse Canva", "aprende desse perfil");
- **pedidos soltos**: "capa com a foto da vitrine", "sem rosa", "bem limpo", "7 cards", "faz igual a esse post" (seguir card a card um post das referências: `base/referencia.md`, seção 9).

Pergunte só o que falta e muda o resultado, uma coisa de cada vez. Sem copy não há carrossel: peça. Ela não disse a
marca: se só há uma salva, use e avise; se há várias ou nenhuma, pergunte. Decida sozinho: o nome do projeto, quantos
cards, o layout, o conceito, que foto vai em que card. **Sem material, não invente o genérico:** veio só a copy, sem foto, marca nem referência? Antes de desenhar, peça uma vez, numa mensagem só, as fotos, a marca (ou o @ do perfil, ou prints do feed) e 1 a 3 referências de que ela gosta. Sem nada disso, siga de tipografia e diga numa linha que foto e referência melhoram muito o resultado.

```bash
cm novo "<nome curto>"        # cria ./carrossel-maravi/<nome>/ e imprime a pasta: guarde como PRJ
```

## 3. A marca

A identidade decide fontes, cores e o quanto de enfeite cabe, então vem antes de compor.
`cm marca listar` mostra as marcas salvas. Se a marca do pedido já está lá, é só aplicar no
projeto (comandos mais abaixo). Se não está, são dois caminhos:

**Nova, sem referência.** Defina na conversa, em uma ou duas mensagens: as cores (fundo claro,
fundo escuro, texto claro, texto escuro, acento), a fonte dos títulos e a do texto, a caixa do
título, a assinatura (logo ou arroba, e o canto) e se o estilo é mais seco ou mais enfeitado.
Marca sem cor escura própria: `fundo_escuro` recebe o `texto_escuro`, pra painel e película saírem dela.
Como o texto fica legível na foto (`legibilidade`) e quanto texto vai por card (`texto`) quase ninguém responde
em abstrato: proponha você (marca que não quer foto tratada, sem degradê nem película, leva `suporte`; `sombra`, só se ela pedir).
São chutes de partida, acertados com `cm marca mudar` depois de ver as fotos e o primeiro carrossel, sem refazer a
marca. Se ela tem um manual ou um post da marca, `cm marca sugerir <pdf ou imagem>` tira dali fontes e cores. Salve:

```bash
cm marca criar "<marca>" --json '{
  "cores": {"fundo_claro": "#f4efe6", "fundo_escuro": "#1f2a24", "texto_claro": "#ffffff",
            "texto_escuro": "#1f2a24", "acento": "#d9a441", "acento2": null},
  "fontes": {"grita": {"familia": "Playfair Display", "peso": 700},
             "conversa": {"familia": "Work Sans", "peso": 400}, "extra": null},
  "titulo_caixa": "normal", "legibilidade": "escurecer", "enfeite": "medio", "cantos": "retos",
  "assinatura": {"tipo": "arroba", "posicao": "inf_esq", "texto": "@suamarca"},
  "texto": {"alvo": 30, "teto": 50}, "margem": 108, "observacoes": ["sem verde-limão"]}'
```

O que cada campo quer dizer e os valores que aceita estão em `base/regras.md`, seção "Depende da
marca" (regras 16 a 21). Campo que faltar fica com o padrão. O comando imprime a pasta da marca:
logo vai em `"assinatura": {"tipo": "logo", "posicao": "inf_dir", "arquivo": "<caminho do logo>"}`
(o arquivo é copiado pra lá). Fita, selo, textura, moldura ou mascote da marca (PNG ou SVG) entram
com `cm marca elementos "<marca>" --trazer <arquivo ou pasta>` (sem `--trazer`, ele lista). Traço que
a marca desenha sempre (moldura em volta do card, faixa, canto) e assinatura em dois cantos (entra
como duas peças: regra 20) vão escritos nas `observacoes`. `marca criar` num nome que já existe
substitui a marca inteira. Pra mexer numa marca salva, mude só o campo, com
`cm marca mudar "<marca>" --json '{"cores": {"acento": "#c0392b"}, "observacoes": "+ nunca usa sombra"}'`:
só o que veio muda, e `"+ texto"` acrescenta uma observação. A mudança vale pra todos os projetos da
marca dali em diante (diga isso à pessoa); o projeto aberto pega com `marca aplicar` de novo.

**Nova, com referência** (link do Drive, do Canva, do Instagram ou do Pinterest, prints, designs). Siga `base/referencia.md`
inteiro antes de qualquer card. Em resumo: `cm referencia trazer <marca> <link, pdf, imagem ou pasta>… [--rotulo R]` traz e
mede (só arquivo local: `cm referencia guardar`); Instagram e Pinterest vêm pelo navegador dela, um post por vez, com `--recortar`
(`cm referencia listar <marca>` mostra o que já veio). Abra todas as folhas, preencha a ficha de `cm referencia ficha <marca>`, mostre
com as Dúvidas, grave com `cm referencia estilo <marca> --gravar estilo.md` e passe a identidade (`--identidade`) pro `cm marca criar`. Depois ofereça a prova de estilo: `cm referencia amostra` e `cm referencia comparar` (seção 10 de `base/referencia.md`).

Em qualquer caso:

```bash
cm marca aplicar "$PRJ" "<marca>"   # copia a identidade, o logo e os elementos pro projeto
cm fonte conferir "$PRJ"            # sai com erro se a marca pede fonte que não tem arquivo
cm marca mostrar "<marca>"          # leia as `observacoes` e veja os `elementos` antes de compor
```

`cm fonte listar` mostra as famílias do plugin e as que ela mandou, com os pesos de cada uma (as do
computador vêm com `--todas`). Se o `fonte conferir` acusar uma fonte, **pare e consiga o arquivo** (`.ttf` ou
`.otf`) antes de compor: fonte aberta (do Google Fonts, por exemplo) ela baixa da página da fonte; fonte
paga, ela manda. Guarde com `cm fonte adicionar <arquivo>` (ele responde o nome da família, e é esse que
vai na marca). Se ela mandar seguir sem o arquivo, ache a mais parecida com `cm fonte listar --busca <trecho>` e diga qual entrou no lugar, e que é aproximação.

## 4. Dividir a copy em cards

- Copy já dividida ("card 1", "slide 2", blocos separados): respeite a divisão. Copy corrida: divida por ideia, uma por
  card, com o gancho na capa e o convite no fecho.
- Não mude uma palavra. Emoji, pontuação, aspas e seta que vieram na copy ficam como vieram (aspa reta
  não vira curva); "arrasta pro lado", numeração de card e "siga" que a copy não tem você não acrescenta. Escreva os títulos como
  vieram: a caixa alta ou minúscula da marca o motor aplica sozinho. Só a quebra de linha dentro do card é sua, porque é diagramação.
- Um card passou do `texto.teto` da marca (palavras por card)? Não diminua a letra nem corte: mostre onde dividiria em dois e pergunte. É a única pergunta deste passo.

## 5. Ler a base e decidir

Leia inteiros, a cada carrossel, porque é deles que sai o layout: `base/fundamentos.md` (os princípios básicos de design, que mandam mais que as receitas e o repertório), `base/regras.md` (as regras, os
campos da marca e as medidas), `base/conteudo-para-forma.md` (as três formas de pôr a foto no card
e uma receita por tipo de conteúdo, com exemplos pra adaptar), `base/repertorio.md` (formas a mais pra montar
essas receitas, menos óbvias, pra uma ou duas por carrossel), `base/conceitos.md` (o conceito visual) e `base/estilos.md` (a linguagem do carrossel).
Se a marca tem estilo aprendido (a ficha), leia também: `cm referencia estilo <marca>`; e, se o pedido foi "faz igual a esse post", a estrutura dele: `cm referencia estrutura <marca> <rótulo>`.
Onde o estilo e as regras gerais discordam, vale o estilo, menos nos erros que o `cm conferir` barra.

Logo antes de escolher as formas, rode `cm repertorio`: é a gaveta particular dela, com templates e elementos que
ela guardou (`cm repertorio guardar <arquivo ou pasta>…` põe coisa nova). Se tiver catálogo, leia o que serve a esta
copy com `cm repertorio mostrar <nome>`: uma forma de lá pode entrar, adaptada às regras daqui; um elemento entra com
`cm repertorio usar "$PRJ" <elemento>`, que copia pro projeto e imprime o caminho pra peça `desenho` ou `foto`
(`cm repertorio listar --json` dá a lista crua). O que está na gaveta é material dela: não copie pra fora do
computador dela nem cite (nome de pack, de autor, de página) em nada que vá pro público.

1. **Classifique cada card** pela tabela do começo de `conteudo-para-forma.md` e olhe a sequência
   inteira: que foto abre e que foto fecha, o que alterna de um card pro outro, onde entra um respiro.
2. **Veja o gosto dela**: `cm gosto ver <marca>` (e `cm gosto ver`, de todas, se a marca tem pouco) e abra a imagem. O
   que ela gostou puxa os caminhos; o que não gostou não volta. Diga numa linha o que levou em conta.
3. **Três caminhos** (`conceitos.md`, "A ideia visual" e "Três caminhos", com os comandos): três conceitos com ideia e
   capa diferentes de verdade, só a capa e o card 2 de cada (`cm caminhos salvar`, depois `cm caminhos folha "$PRJ"`).
   Mostre a folha com o link da tela e **espere ela escolher**, a única espera do fluxo: na tela ("quero esse") ou no
   chat (`cm caminhos escolher "$PRJ" <nome>`; `cm caminhos listar "$PRJ"` diz qual foi). Escolher grava o conceito e a
   ideia e imprime o arquivo com os 2 cards: o começo do `cards.json`. Misturar ("a capa do ousado com o card 2 do
   seguro") é `cm conceito` e `cm compor` direto, sem `escolher`. As fotos que já chegaram vêm antes (passo 6).
4. **Sem caminhos** ("faz direto", "sem rascunho", "faz igual a esse post"): `cm conceito "$PRJ" "<frase>" --ideia
   "<objeto ou cena>"` (ou `--sem-ideia "<motivo>"`); no ajuste de um carrossel que já existe, sem inventar ideia:
   `--sem-ideia "ajuste de carrossel existente"`. Duas linhas pra ela, e siga. A peça da capa com a ideia leva `"ideia": true`.

## 6. Fotos

```bash
cm fotos "$PRJ" --trazer <arquivo, pasta ou link do Drive> ...   # foto ou vídeo: copia pra fotos/ e analisa
cm fotos "$PRJ" --ver                                            # folha de conferência da análise
cm fotos "$PRJ" --json                                           # os números da análise
```

A primeira análise baixa um modelo de 25 MB que acha a pessoa na foto: avise antes. Link do Drive precisa estar aberto
pra "qualquer pessoa com o link" (se falhar, peça pra ela abrir ou mandar os arquivos). As fotos entram em `fotos/` com o
nome em minúsculas, e é esse o `arquivo` dos cards (`fotos/nome.jpg`). `--trazer` nunca sobrescreve (nome repetido vira
`nome-2.jpg`); se você trocar um arquivo dentro de `fotos/`, rode com `--refazer`, senão vale a análise da foto antiga.
Vídeo (mp4, mov, m4v, webm; até 90 s) entra igual e vira peça (ou fundo) `video`: corte, capa e som em `base/pecas.md`.

**Confira a análise antes de compor, sempre.** `--ver` grava `fotos/.analise/conferencia.jpg` e
imprime o caminho: abra com a sua ferramenta de leitura de imagem. Em cada foto, a caixa ciano é a
pessoa, a vermelha é o rosto e as verdes, numeradas, são as áreas calmas. Compare caixa por caixa
com o que a foto mostra. O motivo: o `conferir` confia nessa análise pra barrar texto em cima de
rosto, então análise errada dá erro falso num card que está certo, ou deixa um rosto de verdade
sem proteção. E ela erra: põe o rosto no ombro e, em imagem sem gente (objeto, cenário, ilustração),
quase sempre inventa uma pessoa e um rosto. Aí corrija os dois pra `null` e decida onde o texto vai
olhando a imagem e a folha, não as caixas. Print de tela que vai em janela é o caso extremo: a análise não
serve pra ele, então corrija pra sem pessoa e siga. Erra também pro outro lado: pessoa real que ela não viu (de
costas, pequena, no escuro) você marca à mão; e quando o assunto enche o quadro ela pode dar a foto
inteira como área calma, então olhe a foto antes de confiar na caixa verde. Onde errou, corrija:

```bash
cm fotos "$PRJ" --corrigir vaso.jpg --json '{"pessoa": null, "rosto": null}'    # não tem ninguém ali
cm fotos "$PRJ" --corrigir retrato.jpg --json '{"pessoa": {"x": 0.5, "y": 0.1, "l": 0.45, "a": 0.9}, "rosto": {"x": 0.62, "y": 0.14, "l": 0.2, "a": 0.18}}'
```

As duas chaves são obrigatórias, e cada uma é `null` ou uma caixa em fração da foto (0 a 1). A
correção vale dali em diante, as áreas calmas são refeitas, e `--ver` de novo mostra como ficou.
`cm fotos "$PRJ" --descartar-correcao <arquivo>` volta à análise automática.

A mesma folha mostra o que cada foto traz (pra ver de perto, abra o arquivo da foto). Case cada
foto com um card pelo que `conteudo-para-forma.md` ensina: a capa é de foto cheia sempre que existe
foto livre pra ela (se cada foto é o conteúdo de um item e a marca tem elemento próprio, a capa é
tipográfica, com ele), e se só uma tem rosto, ela é da capa (recado da marca que proíbe gerar ou inventar
a pessoa não proíbe a foto real que veio: ela só fica fora se a pessoa pediu com todas as letras). Só entram as
fotos que a pessoa mandou: você não busca em banco nem gera imagem, e card sem foto vira tipografia.
Fotos de origens diferentes, ou escuras demais: "Ajuste de cor da foto", em `regras.md`.

## 7. Compor

Escreva os cards num arquivo `"$PRJ/cards.json"`: uma lista, um objeto por card, com `papel` (`capa`, `meio` ou
`fecho`), `tipo` (o nome da receita), `fundo` e `pecas`, no formato dos exemplos de `conteudo-para-forma.md` (todos os
campos, com valores e padrões: `base/pecas.md`). Parta do exemplo da receita e adapte à foto e à marca. Como a foto
entra sai da escada, percorrida foto por foto, sem pular degrau: a que é o conteúdo (print, produto) aparece inteira,
numa foto em janela; a de cena com área calma ou massa escura fica de foto cheia, com o texto ali (texto curto e claro
sobre massa escura vale, mesmo com textura); só a de cena sem nenhuma das duas vira card partido (a de textura, sem
rosto nem assunto, leva um cartão de leitura por cima: `base/repertorio.md`). Capa e fecho com foto são de foto cheia (a
capa com a pessoa recortada sobre cor é exceção, bem menos usada). Com foto de cena em todo card o esperado é mistura:
saiu tudo partido, volte às fotos. O corpo vai liso, sem negrito, no card que já tem título ou tarja (regra 6). O
acabamento sai da marca, a assinatura entra em todos os cards (regra 20), e a legibilidade segue a ordem da regra 18
(enquadramento e bloco antes da película, sem sombra na letra, preta sem `trat.cor`). Duas coisas desde a primeira versão: o tamanho da letra sai da
quantidade de texto (a escala de "Medidas de partida", em `regras.md`: pouco texto, letra grande), e a quebra de linha é
feita à mão (`\n`), no sentido da frase, em coluna estreita. Antes de escrever coordenadas, escolha a grade do carrossel (margem, colunas, eixo) e reuse os mesmos x em todos os cards (`fundamentos.md`). O ciclo:

```bash
cm compor "$PRJ" "$PRJ/cards.json"   # troca todos os cards do projeto e imprime os ids que deu
cm medir "$PRJ"                      # desenha, mede cada texto e grava a altura real dele
cm conferir "$PRJ"                   # regras de design: erros (E…) e avisos (A…)
cm previa "$PRJ"                     # imprime o caminho da folha de contato (previa/folha.jpg)
```

- **`compor`** imprime uma linha por card, com o id, o papel e as peças: `c3 meio: p1 foto, p2 forma, p3 texto`. É por
  esses ids que `cm peca` e `cm card` acham as coisas; o `cm resumo` repete quando precisar.
- **`medir`** existe porque o tamanho de um texto só se sabe depois de desenhado. Use o `a` que ele devolve pra encostar
  uma peça na outra (o `y` da de baixo é o `y` + `a` da de cima; tarja alinhada à direita ou ao centro leva `ancora`,
  sem conta de largura) e `linhas` e `estoura` pra ver se a quebra saiu como você quis. E veja quanto da altura o bloco
  ocupa: em card sem foto, de metade a dois terços; menos que isso, a letra sobe dentro da faixa.
- **`conferir`** sai com código 1 quando há erro. Erro: o motor barra e você corrige sempre (oito: E1 rosto, E2 corpo
  pequeno, E3 contraste, E7 margem, E8 quase alinhado, E9 folga torta, E10 giro diferente, E11 assinatura que muda). Aviso: decisão de design; você mantém quando é intencional e diz por quê em uma linha quando
  mostrar, e corrige quando foi descuido. `regras.md` diz o que cada código olha; `--json` traz card e peça. Os que mais aparecem:
  - E1 onde não há rosto é análise errada: volte ao passo 6 e corrija a foto, não o card.
  - E3, texto sem contraste: o mínimo cai com a letra (4,5; 3,0 de 48 pra cima; 2,0 de 60 pra cima), e
    por isso o título grande pode ir no acento claro sobre fundo claro, e o corpo não.
  - E7, margem: o bloco fica na área segura (em cima e embaixo, e 64 px acima da assinatura do pé), e painel, foto e elemento ou sangram ou recuam pra margem.
    Resolve-se recuando, não com letra abaixo da escala; a mensagem dá o número. O que vai na borda de propósito leva `sangra: true` (raro, igual em todos os cards). A17 (antigo E5): texto saindo do card sem `sangra`; A18 (antigo E6): palavra mais larga que a caixa.
  - E8, quase alinhado (3 a 23 px): encoste no x que a mensagem diz, ou desencontre 24 px ou mais. E9, folga torta: use a caixa que a mensagem dá. E10, peças
    sobrepostas com `rot` diferentes: girem juntas ou fiquem retas (A24: girar só com pedido; orgânico não é girar). E11, assinatura igual em todos os cards: falta contraste, escureça o pé da foto.
  - A6, capa sem foto, recorte nem elemento da marca: fica quando não veio foto livre pra capa, e você conta.
  - A2, quatro destaques ou mais no card: evite, a não ser que um mande e os outros apoiem de verdade; mosaico pode, de preferência 2 × 2.
  - A5, dois cards vizinhos sem foto com o mesmo fundo liso: troque a cor de um (card com foto ele não conta).
  - A8, três cards seguidos com o texto do mesmo lado: troque o lado num deles (`conteudo-para-forma.md`). A9, card de
    cor com o conteúdo em menos de 38% da altura: suba a letra; não troque o `tipo` pra `texto-literario` pra calar.
  - A10, texto sobre parte movimentada da foto: leve o bloco pra área calma ou parta o card. Escurecer mais não adianta,
    porque ele mede a foto sem tratamento (na massa escura ele já aguenta mais textura). Só fica num título de capa ou
    de fecho com até 6 palavras e `tam` de 90 pra cima (ou na peça gigante que atravessa a emenda de propósito), e você
    conta. Parágrafo nunca se enquadra. A capa não parte (nela o aviso sugere o trecho calmo, outro enquadramento
    ou um bloco chapado); o fecho sem área calma parte.
  - A11, blocos que se cruzam, ou texto colado na assinatura: afaste pelo `a` do `medir`; num card partido, a assinatura
    vai pro painel. Na etiqueta que pisa no título (`base/repertorio.md`) a sobreposição é a forma: o aviso fica.
  - A12, quatro ou mais cards partidos seguidos: a escada foi pulada. Volte às fotos: foto cheia onde há área calma.
  - A13, vídeo acima de 60 s depois do corte: acerte `inicio` e `fim`. A14, película em marca que não trata foto. A21, recorte com borda branca. A22, texto em fundo forte. A25, a mesma foto em dois cards: troque (fundo desfocado ou escuro repetido de propósito não conta). A26, foto esticada: janela menor ou arquivo maior. A27, vídeo com menos de 3 s. A28, sombra atrás da letra: tire e mude o lugar do texto.
- **`previa`**: abra a folha com a sua ferramenta de leitura de imagem e olhe. Pra ver um card de perto, abra
  `previa/<id do card>.jpg`. Passe pela lista "O que só o olho pega", no fim de `regras.md`, card por card: são os
  defeitos que nenhum código acusa (texto em cima do produto, palavra sozinha na última linha, três blocos seguidos no
  pé, a mesma forma de foto em todos os cards).

Corrija no `cards.json`, rode `compor` e o ciclo de novo, até o `conferir` não ter erro e a folha estar boa pelo seu olho.
**Nunca mostre à pessoa um carrossel que você não olhou**: o `conferir` limpo só diz que nada grosseiro quebrou.

O que ajuda no caminho:
- Peça `recorte` (a palavra da capa passando por trás da pessoa): o motor gera na primeira vez que desenha o card (avise:
  demora). Só pessoa. Objeto (produto, xícara): `cm recorte objeto "$PRJ" <foto> [--ponto x,y]` dá o PNG pra uma peça `desenho`; colagem de fotos e objetos: `cm colagem "$PRJ" <card> --fotos …` (`repertorio.md`, `colagem`).
- Peça `desenho`: só entra o que está escrito no SVG e imagem de dentro do projeto; nada vem da internet. Título em
  curva (o carimbo, a palavra que abraça o prato): `curva` no texto, em graus (`base/pecas.md`).
- Colagem editorial: `repertorio.md` (`colagem-editorial`); peças prontas no `cm editorial` e `"alcas": true` (`pecas.md`).
- Moldura com furo: `cm furo "$PRJ" marca/elementos/<arquivo>` dá a caixa do furo em px do card; a foto vai atrás, com `enq`.
- Enquanto você compõe, o `cards.json` é a sua fonte. Depois que mexer com `cm peca` ou `cm card` (passo 10), o projeto
  passou na frente: pra recompor, pegue antes os cards de `cm ler`.

## 8. Revisar (diretora de arte)

Antes de mostrar, uma vez por entrega (a primeira e todo pedido grande), siga `base/direcao-de-arte.md`: rode `cm revisar
"$PRJ"` (grava `previa/revisao.jpg`, os cards lado a lado e a capa a 1/6, e imprime escala, texto, arranjo e ideia), abra
a folha e responda ao checklist de lá, card por card, e à lista "O que reprovou em carrossel de verdade". Refaça o card mais fraco **uma vez** (ou diga numa linha por que ele
já está no ponto), rode o ciclo do passo 7 e grave: `cm revisar "$PRJ" --achou="…" --mudou="…" --mais-fraco N`. Só então
mostre.

## 9. Mostrar

Mostre a folha de contato (abra o arquivo pra ela, se der, e diga o caminho) e explique em três linhas: o conceito, por
que os cards ficaram assim, e os avisos que você manteve e por quê, sem comandos nem medidas. Mais uma linha: o que a
revisão mudou. Toda entrega (a primeira, cada ajuste, a exportação) termina com o link da tela, inteiro, numa linha só:
rode `cm servir "$PRJ"` em segundo plano (aberta, só repete o endereço; fechada, abre de novo). Lá ela mexe e exporta.

## 10. Ajustes pedidos no chat

O que ela mexe na tela já está no projeto: releia com `cm resumo "$PRJ"` (os ids) e `cm ler "$PRJ"` (tudo)
antes de mudar, mude só o que ela pediu e nunca desfaça o que ela fez na tela:

```bash
cm peca mudar "$PRJ" c1 p2 --json '{"tam": 170}'                    # "título da capa maior"
cm peca mudar "$PRJ" c3 p1 --json '{"trat": {"saturacao": 0}}'      # "foto do 3 em preto e branco"
cm card mudar "$PRJ" c1 --json '{"fundo": {"trat": {"brilho": 1.1}}}'                # foto de fundo
cm card mudar "$PRJ" c1 --json '{"fundo": {"trat": {"cor": "fundo_escuro"}}}'   # película na cor da marca
cm card mudar "$PRJ" c4 --json '{"fundo": {"tipo": "cor", "cor": "fundo_escuro"}}'   # troca o fundo
cm peca adicionar "$PRJ" c2 --json '{...}' --posicao 0              # peça nova; 0 é a camada do fundo
cm peca remover "$PRJ" c2 p4
cm card mover "$PRJ" c4 1                                           # posição conta do 0: vira o 2º card
cm card duplicar "$PRJ" c3                                          # imprime o id da cópia
cm card remover "$PRJ" c5
cm card adicionar "$PRJ" --json '{...card inteiro...}' --posicao 2
```

- `peca mudar` e `card mudar` mesclam os campos que são objeto (`trat`, `enq`, `pad`, `contorno`, `fundo`, o `texto` da
  tarja): mande só o que muda, e o resto fica como estava. `null` devolve um campo ao padrão (`{"trat": {"saturacao":
  null}}`). Lista é trocada inteira: pra mudar uma palavra, mande os `trechos` completos. Texto novo só se ela ditou.
- `card mudar` mexe em `papel`, `tipo` e `fundo`, sem tocar nas peças. Trocar o `tipo` do fundo (de cor
  pra foto, ou o contrário) substitui o fundo inteiro. Peça não troca de `tipo`: remova e adicione outra.
- Foto nova: `cm fotos "$PRJ" --trazer ...`, confira a análise dela (passo 6) e reposicione o
  texto, porque o rosto e a área calma mudaram.
- Ajuste de cor a pedido ("mais contraste na capa", "clareia essa") é o `trat` da foto, nas
  faixas de `regras.md`. Se deixar a pele laranja ou o céu estourado, vá até onde fica bom e diga.
- "Gostei do card 3", "não gostei da capa": `cm gosto marcar "$PRJ" 3 gostei --nota="<o porquê dela>"` (ou `nao`; `--nota=` com o igual, porque a nota pode começar com hífen);
  `cm gosto desmarcar "$PRJ" 3` tira, `cm gosto listar <marca> --json` mostra e `cm gosto imagem "$PRJ" 3` refaz a imagem.
- Capa reprovada duas vezes: 2 ou 3 opções lado a lado, mesma foto e mesma copy (`direcao-de-arte.md`). Pedido grande (outro conceito, outra divisão da copy): recomponha pelo passo 7 e revise (passo 8). Mudança na
  marca (uma cor, uma fonte): `cm marca mudar` e `marca aplicar` de novo, e o ciclo; como as cores
  entram pelo nome, o carrossel inteiro muda junto, e os próximos da marca também.

Depois de qualquer mudança, o ciclo de novo: `cm medir`, `cm conferir`, `cm previa`, olhar a
folha, e só então mostrar, com o link da tela de novo. Se o pedido quebra uma regra que é erro (texto em cima do rosto, letra
de corpo abaixo de 30, texto sem contraste), não entregue com erro: diga em uma linha por que
não fica bom e ofereça o mais perto disso que funciona. Se é só aviso, a decisão é dela.

## 11. Exportar

```bash
cm exportar "$PRJ" png      # exportados/01.png, 02.mp4 (card com vídeo), 03.png… em 1080x1350
cm exportar "$PRJ" canva    # um PDF que abre editável no Canva: o caminho, as fontes e os avisos
```

Exporte quando ela pedir ou disser que está bom, só com o `conferir` sem erro e a última folha olhada; diga a pasta e mande o link da tela (os
números são a ordem de postar; exportar de novo troca os antigos). Pro Canva: o caminho do PDF, as fontes que ela sobe no
Canva antes (as do "suba no Canva") e as duas linhas: 1. Criar design → Importar arquivo e escolha o PDF (ou arraste pra
página inicial); 2. vira design editável de 1080 × 1350: confira os textos. Card com vídeo vai como imagem: troca pelo MP4.

## Se algo der errado

| código | quer dizer |
|---|---|
| 0 | deu certo |
| 1 | o `cm conferir` achou erro de design |
| 2 | erro do projeto, da marca, da foto, da referência ou do desenho: a frase diz o que corrigir |
| 3 | falta o arquivo de uma fonte (no `cm fonte conferir` e ao desenhar) |
| 4 | o motor não traz esse link sozinho: a frase diz o que você faz (navegador da pessoa, conector, ou pedir os arquivos) |
| 70 | defeito do plugin: não repita o comando; conte pra pessoa o que saiu e que é um erro do plugin |

- **"falta o arquivo da fonte: X"**: a marca pede uma fonte que o computador não tem (ou que o navegador não usa). Peça o
  arquivo (passo 3); não troque por outra sem ela dizer que pode. **"não consegui abrir foto.heic"**: no Mac o motor
  converte, nos outros peça em JPG. **"não consegui abrir o navegador invisível"**: rode o instalador (passo 1) e repita.
- **"a foto X não tem pessoa pra recortar"**: a análise (ou a sua correção) diz que não há pessoa: tire a peça `recorte`.
  **"não consegui baixar o modelo…"**: sem internet, peça pra ela conectar; se fala de certificado, rode o instalador. Sem a
  análise o `conferir` avisa (A0, só pra foto de `fotos/`) que não olhou texto em cima de rosto: confira você, na folha.
- **"projeto inválido"**, **"--json inválido"** ou **"não consegui abrir a imagem X"**: a frase traz o campo errado ou o
  arquivo que não está no projeto; `cm fotos "$PRJ"` lista os nomes das fotos.
