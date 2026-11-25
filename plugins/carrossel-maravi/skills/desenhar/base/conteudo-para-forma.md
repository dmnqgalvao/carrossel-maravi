# Do conteúdo pra forma

O layout de um card sai do que a copy traz e da foto que ele tem, não de um molde. Este arquivo tem uma receita por tipo de conteúdo e, antes delas, o que vale pra qualquer card com foto: a escada que decide onde o texto vai e o card partido. Use assim:

1. Pra cada card da copy, descubra o que ele traz (a parte **Quando** de cada receita diz como reconhecer) e grave o nome da receita no campo `tipo` do card. Se um card parece ser de dois tipos, ele tem duas ideias: a regra 8 manda dividir.
2. Parta do exemplo, sem copiar o exemplo. Os números dele servem pra uma foto e uma marca; onde o texto vai quem decide é a foto do card (seção "Antes de posicionar") e o acabamento quem decide é a marca (linha *Marca* de cada receita).
3. Não use a mesma receita, nem a mesma composição, em todos os cards só porque funcionou no primeiro. O que uma série repete é o conjunto de texto; a composição só se repete quando as fotos têm o mesmo enquadramento (receita `lista-em-serie`). Todo o resto varia (regra 15, avisos A7 e A8).

| a copy do card traz… | receita |
|---|---|
| o gancho (primeiro card) | `capa` |
| uma pessoa, um lugar ou uma coisa, e um fato sobre ela | `personagem-e-fato` |
| uma lista de itens equivalentes que ocupa vários cards: um item por card, ou três a quatro itens curtos por card | `lista-em-serie` (no card, grave `tipo: "lista"`) |
| uma lista curta, de três a cinco itens, que cabe inteira num card só | `lista-no-card` |
| dois lados: certo e errado, mito e verdade, antes e depois | `comparacao` |
| passos, fases, uma sequência no tempo | `processo` |
| um número que sozinho já é a notícia | `numero` |
| contexto ou dado que pede mais texto, ou uma tabela | `dado-denso` |
| uma frase que precisa de peso: opinião, virada, citação | `frase-de-efeito` |
| uma pergunta e a resposta dela | `pergunta-e-resposta` |
| um resultado, um depoimento, um print | `prova` |
| um momento de uma história contada em ordem | `historia` |
| poema, trecho literário | `texto-literario` |
| algo que só se entende vendo: planta, pele, tela, peça, procedimento | `tecnico` |
| o fecho (último card) | `fecho` |

Depois de classificar os cards, olhe a sequência inteira antes de compor o primeiro:

- **Abre e fecha com foto.** O miolo é que varia.
- **Case cada foto com um card, começando pela capa.** Se só uma das fotos tem rosto, ela é a da capa: rosto é o que faz parar de rolar, e gasto no último card ele não trabalha. O fecho fica então com a foto de atmosfera ou a mais ampla (o lugar, a cena de longe, a figura de costas). Com duas ou mais fotos de rosto, capa e fecho podem ter rosto, de preferência da mesma série. No miolo, cada card fica com a foto que tem a ver com o texto dele; no empate, a que tem mais área calma vai pro card com mais texto. Não repita foto, a não ser que a repetição seja o conceito.
- **Alterne foto cheia e card partido, claro e escuro.** Quando todo card tem foto, o ritmo vem daí: um card de foto cheia, que pesa como escuro, e depois um card partido (a foto numa parte, um painel liso na outra, o texto no painel), que entra como o claro da sequência. Vários cards seguidos de foto cheia com o texto por cima viram uma massa só, por melhor que cada um esteja. Dois cards partidos seguidos trocam de arranjo. Nenhum trecho de três cards seguidos resolvido do mesmo jeito.
- **O bloco de texto muda de lugar.** Nunca três cards seguidos com o bloco no mesmo lugar: nem do mesmo lado (o `conferir` avisa, A8; card de `tipo: "lista"` e bloco centralizado ele não conta, então aí é com o olho), nem na mesma altura (só o olho). O pé do card não é o lugar padrão do texto: é um dos lugares, e só quando a área calma daquela foto está ali. Se as fotos têm o assunto sempre do mesmo lado, o texto cairia sempre do lado oposto: saia disso com um card partido, em que o lado do painel é você quem escolhe, ou intercale um card de cor com o bloco no centro.
- **Série repete o conjunto; o resto alterna tudo.** Itens paralelos levam as mesmas peças de texto, nos mesmos tamanhos, e a composição acompanha a foto de cada item (receita `lista-em-serie`). Explicação e história trocam de fundo e de composição a cada card (foto, cor clara, cor escura, acento), sem dois vizinhos iguais.
- **Depois de dois ou três cards com foto, um respiro** só de tipografia (`frase-de-efeito`), e o inverso: no meio de vários cards de cor, uma foto.
- **Um eixo por card.** Tudo à esquerda, ou tudo centralizado, ou tudo à direita. A exceção é a diagonal de dois blocos, que é de propósito.
- **Dois cards cheios em seguida cansam.** Se a copy pôs dois textos longos juntos, dê a eles fundos e composições bem diferentes.

## Antes de posicionar: o que a foto diz

`cm fotos <prj> --json` devolve, pra cada foto: `l` e `a` (tamanho em px), `pessoa` e `rosto` (caixas `{x, y, l, a}`, ou `null` quando não há), `calma` (até 5 áreas sem a pessoa, da melhor pra pior, cada uma com `nota` de 0 a 1 e `lum`, a luz média de 0 a 1; pode vir vazia) e `lum_media`. Tudo em **fração da foto**, não em px do card. Em imagem sem gente (objeto, cenário, ilustração) a análise costuma inventar `pessoa` e `rosto`: corrija antes de usar (passo 6 do `SKILL.md`). Pra levar uma caixa da foto pro card (a foto sempre cobre a caixa dela inteira; um `fundo` de foto é a caixa 0, 0, 1080, 1350):

```text
escala   = maior entre (caixa.l ÷ foto.l) e (caixa.a ÷ foto.a), vezes enq.zoom
janela.x = enq.x × foto.l − (caixa.l ÷ escala) ÷ 2, preso entre 0 e foto.l − caixa.l ÷ escala   (igual em y)
no card:   x = caixa.x + (fração.x × foto.l − janela.x) × escala       l = fração.l × foto.l × escala
```

Foto 4:5 de fundo com zoom 1 é o caso fácil: fração × 1080 na horizontal, fração × 1350 na vertical. Foto mais larga que isso perde as laterais, e `enq.x` escolhe o pedaço que fica. Isso é ferramenta: mexer no `enq` empurra o assunto pra um lado e abre espaço pro texto no outro, sem tratar a foto.

**A escada: onde o texto vai num card com foto.** Desça os degraus em ordem e pare no primeiro que serve:

- **(a) Há área calma do tamanho do bloco:** o texto vai nela, direto, e a foto fica inteira e sem tratamento. É o melhor caso: foto e texto no mesmo quadro, sem um pisar no outro. Antes de dizer que não há, mexa no `enq` (zoom e ponto focal empurram o assunto e abrem espaço) e veja se outra foto do carrossel serve melhor a este card.
- **(b) Não há, ou o assunto enche o quadro:** card partido (seção seguinte). A foto vai pra uma parte do card, com o assunto inteiro, e o texto pra um painel liso na outra. É o caso do padrão que ocupa a foto toda (a prateleira cheia, a fachada, a estampa, a mesa posta), do objeto que vai de borda a borda e da foto em que a única área calma é menor que o bloco.
- **(c) A foto precisa ficar inteira:** só aí, foto cheia com o modo de legibilidade da marca (regra 18), pouco texto e o bloco no terço oposto ao `rosto`. Precisa ficar inteira a foto da capa, a do fecho e a foto que é o próprio conteúdo do card (os dois lados de uma comparação, o lugar que o card apresenta). Este degrau é o último porque escurecer e degradê salvam o contraste, mas não tiram o texto de cima do assunto: a letra passa a ser lida e a foto deixa de ser vista.

O `conferir` mede esse defeito (A10, texto sobre parte movimentada da foto). Ele olha a foto como veio, sem tratamento, então escurecer mais não cala o aviso: o que resolve é levar o bloco pra área calma ou partir o card. Na capa e no fecho, onde a foto fica inteira, um título curto e grande pode ficar com o aviso depois que você já levou o bloco pro trecho mais calmo que a foto tem e conferiu na folha que ele se lê; aí diga o motivo à pessoa em uma linha. No miolo, A10 se resolve.

**Onde o bloco cabe**, nos degraus (a) e (c):

- **Meça o bloco.** A receita dá a largura da coluna (`l`) e a escala de `regras.md` dá o tamanho da letra pela quantidade de texto. A altura é linhas × `tam` × `entrelinha`, e cabem mais ou menos `l ÷ (tam × 0,47)` letras por linha (de 0,5 a 0,6 em fonte de título pesada; algarismo é mais largo, uns 0,65; some 12% em caixa alta). É estimativa pra escolher o lugar; `cm medir` devolve a altura real.
- **Ache onde ele cabe.** Leve as áreas de `calma` pro card, desconte a margem e fique com a primeira de `nota` 0,5 ou mais em que o bloco cabe inteiro. Abaixo de 0,5 a área não é calma: um título curto e grande ainda aguenta uma de 0,4, texto corrido não, e o card desce pro degrau (b).
- **O alinhamento segue o lado.** Área na esquerda do card: `alinhamento: "esq"` e `x` na margem. Na direita: `"dir"`, com `x + l` na margem direita. No meio, ou foto simétrica: `"centro"`. Por isso o bloco muda de lugar e de alinhamento de um card pro outro, e é isso que tira a cara de molde.
- **A cor sai da luz da área.** `lum` abaixo de 0,4: texto claro direto. Acima de 0,6: texto escuro direto. No meio, a área é calma mas não dá contraste a nenhuma das duas cores: aí o modo da marca resolve, porque o que falta é só contraste. Foto escura em que a pessoa some pede `sombras` antes de qualquer texto (seção "Ajuste de cor da foto" de `regras.md`).
- **Letra grande em coluna estreita.** Card com foto e até 30 palavras leva corpo de 44 pra cima, numa coluna de 40% a 65% do card (num painel de card partido, a largura do painel menos as margens), com quebra à mão a cada duas a quatro palavras. O defeito a evitar é o contrário: linha larga com letra pequena, que deita o texto no pé da foto como uma legenda.
- **Quebre as linhas à mão desde a primeira versão** (`\n`), no sentido da frase (regra 9). Texto deixado pra quebrar sozinho dá sempre os mesmos dois defeitos: artigo ou preposição pendurado no fim de uma linha, e última linha de uma palavra só. O `linhas` do `cm medir` mostra se a caixa ainda quebrou alguma por conta própria.
- **Zona proibida.** A caixa do `rosto` com 6% de folga pra cada lado (é o que o E1 confere) e o objeto principal da foto: o prato, o produto, o detalhe que o texto comenta. O objeto o código não conhece; confira na prévia.

**Vale em todo exemplo deste arquivo:**

- Os tamanhos de cada exemplo são os da faixa de palavras dele na escala de `regras.md` ("Medidas de partida"). Seu card tem mais texto que o exemplo? Desça pra faixa seguinte. Tem menos? Suba. E confira com `cm medir`: em card sem foto, o texto ocupa de metade a dois terços da altura.
- Diga a `cor` de cada trecho. Sem ela o texto sai em `texto_escuro` e some em foto ou fundo escuro.
- Texto com `papel: "titulo"` recebe a caixa da marca sozinho (`titulo_caixa`). Escreva como veio na copy.
- A ordem das peças é a camada: a primeira fica mais ao fundo.
- Deixe o `a` do texto de fora; `cm medir` grava a altura real. Use essa altura pra colar uma peça na outra.
- Na `tarja`, o `x` é a borda esquerda. Pra alinhar pela direita ou pelo centro, use `"ancora": "dir"` (o `x` vira a borda direita: 972 encosta na margem) ou `"centro"`, sem medir a largura dela. Frase de apoio em tarja tem de 55% a 65% do tamanho do título do card.
- Foto que não pode ser cortada (print, planta, produto) vai numa caixa com a mesma proporção da imagem.
- No `trat` de uma foto, escreva só o que muda. O que fica de fora vale o padrão: a foto como veio.
- Os exemplos usam a marca padrão (título em caixa normal, cantos retos). Só a capa e o fecho mostram a assinatura; se a marca tem uma, ela entra em todos os cards (regra 20).
- Todos os campos de card, fundo e peça, com os valores que aceitam e o padrão de cada um, estão em `pecas.md`.

## card-partido

**Quando:** é o degrau (b) da escada, a foto sem área calma do tamanho do bloco ou com o assunto enchendo o quadro, e é a outra metade do ritmo: num carrossel em que todo card tem foto, ele alterna com a foto cheia. Vale pra qualquer tipo de conteúdo. `card-partido` não é um `tipo`: o card continua com o `tipo` da receita do conteúdo dele (`lista`, `personagem-e-fato`, `historia`…), e é dela que saem as peças de texto.

**Peças:** a foto numa parte do card, um painel liso de cor na outra, e o texto inteiro no painel. Nenhum texto sobre a foto, e por isso nenhum tratamento nela. Dois exemplos: painel claro à esquerda, e faixa escura em cima com a foto embaixo.

```json
{"papel": "meio", "tipo": "personagem-e-fato", "fundo": {"tipo": "cor", "cor": "fundo_claro"},
 "pecas": [
  {"tipo": "foto", "x": 540, "y": 0, "l": 540, "a": 1350, "arquivo": "fotos/folhagem.jpg", "enq": {"x": 0.5, "y": 0.5, "zoom": 1}},
  {"tipo": "forma", "forma": "ret", "x": 0, "y": 0, "l": 540, "a": 1350, "cor": "fundo_claro"},
  {"tipo": "texto", "x": 108, "y": 390, "l": 378, "tam": 72, "papel": "titulo", "entrelinha": 1.05, "trechos": [{"t": "A jiboia\nnão pede\nmuito.", "voz": "grita", "cor": "texto_escuro"}]},
  {"tipo": "texto", "x": 108, "y": 650, "l": 378, "tam": 46, "papel": "corpo", "entrelinha": 1.3, "trechos": [{"t": "Ela só quer\no que tinha\nna mata: ", "voz": "conversa", "cor": "texto_escuro"}, {"t": "sombra,\nar úmido", "voz": "conversa", "peso": 700, "cor": "texto_escuro"}, {"t": " e terra\nque nunca seca\nde vez.", "voz": "conversa", "cor": "texto_escuro"}]}
 ]}
```

```json
{"papel": "meio", "tipo": "historia", "fundo": {"tipo": "cor", "cor": "fundo_escuro"},
 "pecas": [
  {"tipo": "foto", "x": 0, "y": 600, "l": 1080, "a": 750, "arquivo": "fotos/vitrine.jpg", "enq": {"x": 0.5, "y": 0.55, "zoom": 1}},
  {"tipo": "forma", "forma": "ret", "x": 0, "y": 0, "l": 1080, "a": 600, "cor": "fundo_escuro"},
  {"tipo": "texto", "x": 108, "y": 120, "l": 620, "tam": 46, "papel": "corpo", "entrelinha": 1.3, "trechos": [{"t": "Às cinco da manhã\no forno já está aceso.", "voz": "conversa", "cor": "texto_claro"}]},
  {"tipo": "texto", "x": 108, "y": 276, "l": 700, "tam": 76, "papel": "titulo", "entrelinha": 1.05, "trechos": [{"t": "Quando a loja abre,\no pão ainda\n", "voz": "grita", "cor": "texto_claro"}, {"t": "está quente.", "voz": "grita", "cor": "acento"}]}
 ]}
```

- *Fixo:* três peças antes do texto, nesta ordem. O `fundo` do card na cor do painel (é por ele que o `conferir` lê a alternância de claro e escuro). A foto como peça `foto`, na caixa da parte dela, nunca como `fundo`: o `enq` enquadra dentro da caixa da peça. O painel como `forma` `ret` cheia, na cor do fundo, cobrindo a outra parte. A emenda é reta e seca: sem fio, sem sombra, sem degradê. O texto do painel segue a escala e a regra da coluna estreita: título e corpo na largura do painel menos as margens, quebrados à mão a cada duas a quatro palavras. Num painel lateral, com 378 de coluna, cabem de 8 a 10 letras por linha de título em 72 (duas palavras curtas) e umas 17 por linha de corpo em 46; palavra de título com 10 letras ou mais pede o painel mais largo ou o título em 68, nunca a palavra estourando a coluna (E6). Num card partido, quem ocupa o card é a foto mais o bloco: o bloco não precisa encher o painel, e fica bem com um terço a dois terços da altura dele.
- *Posição:* são quatro arranjos, e estes são os pontos de partida de cada um:

  | arranjo | foto (`x, y, l, a`) | painel (`x, y, l, a`) | coluna de texto |
  |---|---|---|---|
  | painel à esquerda | 540, 0, 540, 1350 | 0, 0, 540, 1350 | `x` 108, `l` 378 |
  | painel à direita | 0, 0, 540, 1350 | 540, 0, 540, 1350 | `x` 594, `l` 378 |
  | foto em cima, faixa embaixo | 0, 0, 1080, 740 | 0, 740, 1080, 610 | `x` 108, `l` de 560 a 700, `y` a partir de 800 |
  | foto embaixo, faixa em cima | 0, 600, 1080, 750 | 0, 0, 1080, 600 | `x` 108, `l` de 560 a 700, `y` de 120 a 520 |

  Escolha o arranjo pela foto, depois pelo vizinho. Assunto em pé (uma pessoa, uma garrafa, uma porta) pede painel lateral: a parte da foto é uma caixa alta, de 540 × 1350. Assunto deitado (uma mesa, uma paisagem, um objeto largo) pede faixa: a parte da foto é uma caixa larga. Se a pessoa da foto olha pra um lado, o painel fica do lado pra onde ela olha. E dois cards partidos próximos não repetem o arranjo: troque o lado do painel, ou passe do painel lateral pra faixa. A emenda pode andar: o painel vai de 45% a 60% do card quando o texto pede mais largura e a foto aguenta ficar mais estreita (a coluna de texto acompanha).

  **Enquadre a foto na parte dela.** A caixa da foto corta muito: numa foto 4:5, a caixa alta de 540 × 1350 mostra só metade da largura, e a caixa larga de 1080 × 740 mostra pouco mais da metade da altura. Ponha em `enq.x` e `enq.y` o centro do assunto (em fração da foto), pra ele cair no meio da parte, e confira na prévia que ele aparece inteiro, com folga, e que nenhum rosto encosta na emenda. Assunto mais largo que a metade da foto não cabe na caixa alta: use a faixa. `zoom` acima de 1 fecha no assunto quando ele é pequeno na foto.

  O bloco fica centrado na altura do painel lateral, ou alinhado com o assunto da foto (o título na altura do rosto ou do objeto). Na faixa, o bloco começa a uns 60 px da borda de fora e termina a pelo menos 40 px da emenda. A assinatura fica inteira no painel ou inteira na foto: se a posição da marca cai em cima da emenda (`inf_centro` num painel lateral), centre-a na largura do painel naquele card.
- *Peça que atravessa a emenda:* uma peça só, e gigante (a letra ou o número de 220 a 280 que carrega o card), pode ficar a cavalo na emenda: a maior parte no painel e de um quarto a um terço da altura dela por cima da foto. Ela costura as duas partes, que sem isso podem parecer dois cards colados, e numa faixa ainda devolve ao título e à frase a altura que ocuparia. Na ordem das peças vem depois da foto e do painel. Com a faixa começando em y 740 e um número de 260 com `entrelinha` 0,9 (caixa de 234 de altura), `y` 670 põe 70 px dele sobre a foto. Atravessa só num trecho da borda da foto que não tenha o assunto (nunca um rosto, nunca o objeto), e só essa peça: título e frase ficam inteiros no painel. O `conferir` pode avisar A10 nela, porque mede todo texto que encosta em foto: se na folha a peça se lê inteira, mantenha o aviso e diga o motivo à pessoa em uma linha; se não, deslize a peça ao longo da emenda até um trecho mais calmo, ou recue-a pro painel.
- *Marca:* o painel usa uma cor da paleta: `fundo_claro`, `fundo_escuro` ou, com parcimônia, `acento`. Claro ou escuro quem decide é o ritmo, não a foto: a foto cheia já é o escuro da sequência, então o painel costuma ser o claro. Dois cards partidos vizinhos podem ter o painel da mesma cor, desde que mudem de arranjo; o `conferir` avisa A5 mesmo assim, porque lê o `fundo` e não vê a foto, e esse aviso pode ficar, com o motivo dito à pessoa. A cor de acento só entra em texto onde tem contraste com o painel (o `conferir` E3 mede): se ela some no painel claro, a palavra em acento vai pros cards de painel escuro. `seco`: painel liso e mais nada, com a palavra ou o número que carrega o card em `acento`. `medio`: uma tarja pequena pode sentar na emenda, com o rótulo do card. `enfeitado`: a emenda pode inclinar (uma `forma` da cor do painel com `rot` de 2 ou 3 graus cobrindo a divisa) e um elemento da marca pode ficar sobre ela. Com `titulo_caixa: "alta"`, o título do painel lateral desce pra 58 a 64, pra caber em 378. Se a marca tem moldura (o traço fixo da marca, em `regras.md`), ela entra por cima da foto e do painel, e o texto recua pra dentro dela.

**Variações:**

- **Muito texto (35 palavras ou mais):** é a receita `dado-denso`, o arranjo de foto em cima e faixa embaixo com título e parágrafo.
- **Série com uma imagem diferente por item:** o conjunto de texto se repete e o arranjo gira a cada card (receita `lista-em-serie`).
- **Pessoa numa metade:** as variações "pessoa de um lado" das receitas que põem o texto sobre cor são este card: o painel lateral leva as peças da receita (as barras da lista, os passos, a pergunta e a resposta), mais estreitas.
- **Painel em `acento`:** um por carrossel, no card que vira a história ou fecha a série, com o texto na cor que tem contraste com ele.
- **Imagem que não aguenta corte nenhum** (print, planta baixa, produto fotografado inteiro): não é card partido. A imagem vai inteira numa caixa com a proporção dela, sobre cor (receitas `prova` e `tecnico`).

**Quanto cabe:** 10 a 30 palavras num painel lateral; até 50 palavras na faixa (com mais de 35, pela receita `dado-denso`).

**Esquema:** [esquemas/card-partido.svg](esquemas/card-partido.svg)

## capa

**Quando:** é o primeiro card. A copy traz o gancho: uma frase curta que promete, provoca ou pergunta, às vezes com um aparte entre parênteses.

**Peças:** foto no card todo, quase sempre com gente, e pouco texto por cima. Uma palavra ou um número do gancho carrega a capa, de 2 a 4 vezes maior que o resto (regras 3 e 4). Se só uma das fotos do carrossel tem rosto, é ela que vem pra cá (regra 13).

```json
{"papel": "capa", "tipo": "capa",
 "fundo": {"tipo": "foto", "arquivo": "fotos/capa.jpg", "enq": {"x": 0.5, "y": 0.4, "zoom": 1}, "trat": {"escurecer": 0.2, "degrade": 0, "desfoque": 0}},
 "pecas": [
  {"tipo": "texto", "x": 108, "y": 150, "l": 620, "tam": 54, "papel": "corpo", "trechos": [{"t": "5 erros que estão", "voz": "conversa", "cor": "texto_claro"}]},
  {"tipo": "texto", "x": 108, "y": 216, "l": 864, "tam": 160, "papel": "titulo", "entrelinha": 0.95, "trechos": [{"t": "matando", "voz": "grita", "cor": "texto_claro"}]},
  {"tipo": "texto", "x": 372, "y": 890, "l": 600, "tam": 160, "papel": "titulo", "entrelinha": 0.95, "alinhamento": "dir", "trechos": [{"t": "a sua\njiboia", "voz": "grita", "cor": "texto_claro"}]},
  {"tipo": "texto", "x": 108, "y": 1245, "l": 400, "tam": 22, "papel": "assinatura", "caixa": "alta", "espaco_letras": 0.08, "trechos": [{"t": "@suamarca", "voz": "conversa", "cor": "texto_claro"}]}
 ]}
```

- *Fixo:* a foto é o `fundo`; são duas escalas de texto e só duas (apoio de 46 a 62, palavra-chave de 110 a 200; um número sozinho pode passar de 260). A palavra-chave é a que faz a pessoa parar de rolar, não a primeira da frase.
- *Posição:* o título mora em cima ou embaixo, quase nunca no meio. Leve o `rosto` pro card: rosto na parte de cima (centro antes de 45% da altura), bloco no terço de baixo (y de 780 a 1150); rosto embaixo, bloco no terço de cima (y de 140 a 450). Se o gancho tem duas partes e a `calma` tem área em cima e embaixo, parta o título em dois blocos na diagonal, contornando o rosto, como no exemplo: em cima à esquerda, embaixo à direita. A capa é o degrau (c) da escada, porque a foto fica inteira: se ela não tem área calma, entra o modo de legibilidade da marca, com o título inteiro no terço oposto ao rosto.
- *Marca:* com `titulo_caixa: "alta"` a letra alarga: palavra-chave de 90 a 135 e entrelinha de 0,9 a 1,0. `seco`: sem forma nenhuma; o destaque é o tamanho, e a palavra-chave pode ir em `acento`. `medio`: as palavras de ligação podem ir numa tarja de cantos retos, ou a palavra-chave vai em `acento` (uma das duas coisas). `enfeitado`: tarja inclinada de 3 a 6 graus, selo curto acima do título, palavra-chave em cor.

**Variações:**

- **Pessoa de um lado da foto:** o texto todo vira uma coluna no lado oposto (`l` de 430 a 520), alinhada pra borda de fora (`"dir"` se a coluna está à direita), e pode ocupar a altura inteira, porque o rosto não está ali.
- **Palavra atrás da pessoa:** a palavra-chave gigante passa por trás da cabeça ou do ombro. Depois do texto entra uma peça `recorte` com o mesmo `arquivo` e o mesmo `enq` do fundo, em `x 0, y 0, l 1080, a 1350`. Só vale quando a pessoa cobre menos de um terço das letras e a palavra continua legível. Só use em foto que a análise diz que tem `pessoa`. O motor gera o recorte sozinho na primeira vez que desenha o card, e o recorte sai igual à foto de origem (a primeira peça `foto` do card com o mesmo `arquivo`; se não há, o `fundo` de foto): mesmos ajustes de cor, mesmo `desfoque`, mesmo `escurecer` e mesmo `degrade`, cortados no contorno da pessoa. Por mais escura que a foto esteja, a pessoa casa com o fundo, e a palavra parece mesmo passar por trás dela. Se a foto não tem pessoa, o desenho para com um erro que diz a foto e o card: tire a peça `recorte` e fique com outra variação. Se a foto for trocada por outra com o mesmo nome, o recorte antigo continua lá. O arquivo dele leva o nome inteiro da foto, com a extensão: pra `fotos/capa.jpg` é `fotos/.analise/capa.jpg.recorte.png`. Apague esse arquivo e desenhe de novo. O E1 não acusa texto que está embaixo de um `recorte`.
- **Número gigante:** quando o gancho começa por número ("5 erros", "3 sinais"), o número vai sozinho de 260 a 390 e o resto do título, de 68 a 105, encosta nele.
- **Foto sem pessoa** (objeto, ambiente): título na melhor área calma; a zona proibida é o objeto.
- **Sem foto nenhuma:** capa de tipografia em fundo de cor. Título centralizado em 3 a 6 linhas curtas (2 ou 3 palavras por linha), de 114 a 170, com o centro do bloco no meio do card e um destaque só. O `conferir` avisa (A6): mantenha e conte pra pessoa que uma foto ali prenderia mais.

**Quanto cabe:** 6 a 12 palavras no título, em 2 a 4 linhas; com aparte, até 18 palavras no card. O que passar disso é assunto do segundo card.

**Esquema:** [esquemas/capa.svg](esquemas/capa.svg)

## personagem-e-fato

**Quando:** o card apresenta alguém (ou um lugar, um produto) e conta um fato sobre ele: tem um nome ou um sujeito claro, e existe uma foto desse sujeito.

**Peças:** a foto do sujeito e um bloco só, com até três degraus: o fato em título, o complemento em corpo e, se a copy tiver, uma linha de fecho em itálico. O bloco vai na área calma ao lado do sujeito; quando a foto não tem uma, o card parte (seção `card-partido`).

```json
{"papel": "meio", "tipo": "personagem-e-fato",
 "fundo": {"tipo": "foto", "arquivo": "fotos/pessoa.jpg", "enq": {"x": 0.6, "y": 0.5, "zoom": 1}},
 "pecas": [
  {"tipo": "texto", "x": 108, "y": 300, "l": 440, "tam": 68, "papel": "titulo", "entrelinha": 1.05, "trechos": [{"t": "A Lia abriu\no ateliê com\num forno\nemprestado.", "voz": "grita", "cor": "texto_claro"}]},
  {"tipo": "texto", "x": 108, "y": 620, "l": 440, "tam": 44, "papel": "corpo", "entrelinha": 1.3, "trechos": [{"t": "Hoje são três fornos,\n", "voz": "conversa", "cor": "texto_claro"}, {"t": "duas turmas", "voz": "conversa", "peso": 700, "cor": "texto_claro"}, {"t": "\npor semana e fila\nde espera pra aula\nde sábado.", "voz": "conversa", "cor": "texto_claro"}]},
  {"tipo": "texto", "x": 108, "y": 930, "l": 440, "tam": 30, "papel": "detalhe", "trechos": [{"t": "O forno emprestado\nainda funciona.", "voz": "conversa", "italico": true, "cor": "texto_claro"}]}
 ]}
```

- *Fixo:* um bloco só, os três textos na mesma coluna e no mesmo alinhamento. Com as 30 palavras do exemplo, título de 68 a 72 e corpo de 44 a 46, em linhas de duas a quatro palavras, e fecho de 30; com mais de 30 palavras, título de 60 a 68 e corpo de 38 a 42. O nome ou o dado que importa ganha peso dentro do corpo (regra 6), não cor.
- *Posição:* pela escada. O exemplo é o degrau (a): a foto é larga, o `enq.x` de 0,6 fica com o pedaço em que a pessoa está à direita, e o bloco é uma coluna (`l` de 420 a 520) na área calma do outro lado, alinhada pra borda de fora e centrada na altura do tronco, sem tratamento nenhum na foto. Meça o bloco (aqui, uns 440 × 700) e procure em `calma` a primeira área em que ele cabe, longe do `rosto`; se a área calma está em cima ou embaixo da pessoa, o bloco deita nela, com `l` de até 700. Sem área desse tamanho é o degrau (b): card partido, com a pessoa inteira numa parte e o bloco no painel.
- *Marca:* `seco` e `medio` ficam como no exemplo. `enfeitado`: o nome do personagem pode virar a peça grande (de 110 a 190, na voz que grita) com a descrição colada embaixo, e a pessoa pode ganhar um `recorte` por cima de uma forma de cor. Com `titulo_caixa: "alta"`, título de 58 a 62.

**Variações:**

- **Sem área calma do tamanho do bloco:** card partido. Pessoa em pé: painel lateral, com o `enq.x` no centro dela. Pessoa sentada, ou cena larga: foto em cima e faixa embaixo.
- **Área calma só em cima ou só embaixo:** o bloco vai nela, com o título começando em y 150 (em cima) ou entre y 740 e 900 (embaixo), e a caixa do rosto livre.
- **Muito texto (35 palavras ou mais):** receita `dado-denso`.

**Quanto cabe:** 20 a 34 palavras sobre a foto ou num painel lateral. Abaixo de 20, a receita `frase-de-efeito` sobre foto resolve melhor.

**Esquema:** [esquemas/personagem-e-fato.svg](esquemas/personagem-e-fato.svg)

## lista-em-serie

**Quando:** a copy é uma lista de itens do mesmo peso (dicas, erros, sinais, produtos, lugares) que ocupa vários cards seguidos. É a lista que atravessa cards; a que cabe inteira num card só, no meio de cards de outros tipos, é `lista-no-card`.

**Peças:** um conjunto de texto só, igual em todos os cards da série: as mesmas peças, na mesma ordem, com os mesmos tamanhos, pesos e cores. No exemplo, o número do item, gigante, o título curto do item e uma frase de explicação. De um card pro outro mudam o texto e a foto; a composição se repete ou gira conforme as fotos (linha *Posição*). Quantos itens por card depende do item: se cada um tem foto própria ou pede explicação (mais de umas 12 palavras), é um item por card, como nos exemplos; se os itens são curtos e não têm foto, vão três por card, quatro no máximo (primeira variação). Grave `tipo: "lista"` nesses cards: é assim que o `conferir` sabe que é uma série (o A7 não acusa a repetição e o A8 não conta esses cards).

Dois itens da mesma série, com o mesmo conjunto: o primeiro numa foto que tem área calma (foto cheia), o segundo numa foto sem área calma (card partido).

```json
{"papel": "meio", "tipo": "lista",
 "fundo": {"tipo": "foto", "arquivo": "fotos/fruta.jpg"},
 "pecas": [
  {"tipo": "texto", "x": 108, "y": 120, "l": 378, "tam": 260, "papel": "titulo", "entrelinha": 0.9, "trechos": [{"t": "2", "voz": "grita", "cor": "acento"}]},
  {"tipo": "texto", "x": 108, "y": 372, "l": 520, "tam": 72, "papel": "titulo", "entrelinha": 1.05, "trechos": [{"t": "Troque\no suco pela\n", "voz": "grita", "cor": "texto_claro"}, {"t": "fruta inteira", "voz": "grita", "cor": "acento"}]},
  {"tipo": "texto", "x": 108, "y": 630, "l": 520, "tam": 46, "papel": "corpo", "entrelinha": 1.3, "trechos": [{"t": "A fibra fica, a fome\ndemora a voltar\ne você ", "voz": "conversa", "cor": "texto_claro"}, {"t": "mastiga", "voz": "conversa", "peso": 700, "cor": "texto_claro"}, {"t": ", o que\njá ajuda a saciar.", "voz": "conversa", "cor": "texto_claro"}]}
 ]}
```

```json
{"papel": "meio", "tipo": "lista", "fundo": {"tipo": "cor", "cor": "fundo_escuro"},
 "pecas": [
  {"tipo": "foto", "x": 0, "y": 0, "l": 540, "a": 1350, "arquivo": "fotos/cafe-da-manha.jpg", "enq": {"x": 0.5, "y": 0.5, "zoom": 1}},
  {"tipo": "forma", "forma": "ret", "x": 540, "y": 0, "l": 540, "a": 1350, "cor": "fundo_escuro"},
  {"tipo": "texto", "x": 594, "y": 290, "l": 378, "tam": 260, "papel": "titulo", "entrelinha": 0.9, "trechos": [{"t": "3", "voz": "grita", "cor": "acento"}]},
  {"tipo": "texto", "x": 594, "y": 542, "l": 378, "tam": 72, "papel": "titulo", "entrelinha": 1.05, "trechos": [{"t": "Comece\no dia com\n", "voz": "grita", "cor": "texto_claro"}, {"t": "proteína", "voz": "grita", "cor": "acento"}]},
  {"tipo": "texto", "x": 594, "y": 800, "l": 378, "tam": 46, "papel": "corpo", "entrelinha": 1.3, "trechos": [{"t": "Ovo, iogurte\nou queijo cedo\nseguram a fome\n", "voz": "conversa", "cor": "texto_claro"}, {"t": "até o almoço", "voz": "conversa", "peso": 700, "cor": "texto_claro"}, {"t": ".", "voz": "conversa", "cor": "texto_claro"}]}
 ]}
```

- *Fixo:* o conjunto. Quem passa os cards reconhece a série por ele, e não pela posição: por isso nenhuma peça dele muda de tamanho, de peso ou de cor de um card pro outro. No exemplo: o número de 220 a 280 na voz que grita, o título do item de 68 a 76 e a frase de 44 a 48, pras 24 palavras do card. O número e a palavra-chave do título vão em `acento`, e são juntos o único destaque do card (regra 5); dentro da frase, só peso. A numeração é o número gigante, ou vai dentro do título ("2. Troque o suco"), nunca num canto como "2/5".
- *Posição:* depende das fotos da série.
  - **As fotos têm o mesmo enquadramento** (o mesmo tipo de foto, com o assunto no mesmo lugar: cinco pratos vistos de cima, cinco retratos na mesma parede): a composição se repete. Compare a `calma` de todas as fotos e fique com a zona que aparece em mais delas. Numa foto em que o `rosto` cai ali, mude o `enq` daquela foto antes de mexer na composição; se nem assim, espelhe o bloco naquele card (mesmo y, lado oposto).
  - **Cada item tem uma imagem com composição própria** (um objeto aqui, um cenário ali, uma textura que enche o quadro): a composição gira a cada card, obedecendo à foto. Passe cada foto pela escada: se tem área calma, foto cheia com o conjunto nela (primeiro exemplo); se não tem, card partido no arranjo que deixa o assunto inteiro (segundo exemplo). E não repita o arranjo do card anterior. Uma série de quatro itens pode sair assim: painel à esquerda; foto em cima com a faixa embaixo e o número atravessando a emenda; painel à direita; foto cheia com o conjunto na área calma.

  O que acompanha a composição é só a arrumação do conjunto: empilhado (número, título, frase) num painel lateral ou numa coluna; numa faixa, o número à esquerda (`x` 108, atravessando a emenda) e o título e a frase ao lado dele (`x` 330, `l` 640). O painel fica na cor em que o acento se lê (o E3 acusa quando não se lê). Se é a clara, os cards partidos da série são claros e a foto cheia faz o escuro. Se é a escura, como na marca destes exemplos, a série fica toda escura, e o ritmo vem do arranjo, que muda a cada card.
- *Marca:* `seco`: como nos exemplos, sem tarja nem caixa. `medio`: o título do item pode ir numa `tarja` em `acento`, com o número dentro dela ("2. Troque o suco") no lugar do número gigante. `enfeitado`: a tarja pode inclinar 2 ou 3 graus e o número pode ir numa etiqueta própria. Com `titulo_caixa: "alta"`, título de 58 a 64 pra caber nas mesmas linhas.

**Variações:**

- **Três ou quatro itens por card:** pra lista comprida de itens curtos (seis itens ou mais, cada um com até umas 12 palavras e sem foto própria). Cada card leva três itens, quatro no máximo, num molde só: as peças são as do exemplo de `lista-no-card` (título e uma barra por item), no mesmo lugar em todos os cards, porque sem foto não há o que a composição seguir. Quando a lista não cabe, ela continua no card seguinte com o mesmo molde; a letra não diminui e nenhum card fica com cinco. O título se repete igual em todos, a numeração dos itens segue de um card pro outro, e o que varia é a cor do fundo ou das barras. Todos os cards com `tipo: "lista"`.
- **Fotos de origens diferentes:** antes de compor, aproxime as fotos da série com os ajustes de cor (seção "Ajuste de cor da foto" de `regras.md`), pra parecerem feitas no mesmo dia. O mesmo ajuste vale pra série inteira; não trate uma foto de cada jeito.
- **Sem foto:** fundo de cor que alterna a cada card (claro, escuro, acento) com a mesma composição: o número e o título de 76 a 96 no alto, fio fino, explicação de 44 a 48, com o bloco ocupando de metade a dois terços da altura.
- **Itens de uma palavra só:** a foto no card todo e só a palavra, de 110 a 140, na área calma. A foto explica o resto.
- **Depois da série, quebre:** o card seguinte larga o conjunto e muda de fundo, pra marcar que a lista acabou.

**Quanto cabe:** 12 a 30 palavras por card com um item (título de 2 a 8, explicação de 8 a 22); 30 a 50 palavras por card com três ou quatro itens.

**Esquema:** [esquemas/lista-em-serie.svg](esquemas/lista-em-serie.svg)

## lista-no-card

**Quando:** três a cinco itens curtos e paralelos que pertencem ao mesmo card: checklist, requisitos, sinais, o que está incluso. Cada item tem um nome e, às vezes, um complemento; ao todo, até umas 12 palavras. É a lista que começa e acaba neste card; se ela continua no card seguinte, é série (`lista-em-serie`).

**Peças:** um título e os itens, cada um na sua barra. Lista vira objeto (barra, caixa, etiqueta); marcador de bolinha nunca (regra 25).

```json
{"papel": "meio", "tipo": "lista-no-card", "fundo": {"tipo": "cor", "cor": "fundo_escuro"},
 "pecas": [
  {"tipo": "texto", "x": 108, "y": 170, "l": 864, "tam": 84, "papel": "titulo", "entrelinha": 1.05, "trechos": [{"t": "Pra sua primeira aula,\ntraga só isso:", "voz": "grita", "cor": "texto_claro"}]},
  {"tipo": "forma", "forma": "ret", "x": 108, "y": 420, "l": 864, "a": 216, "cor": "fundo_claro"},
  {"tipo": "texto", "x": 148, "y": 456, "l": 784, "tam": 68, "papel": "titulo", "entrelinha": 1.0, "trechos": [{"t": "Meia antiderrapante", "voz": "grita", "cor": "texto_escuro"}]},
  {"tipo": "texto", "x": 148, "y": 538, "l": 784, "tam": 44, "papel": "corpo", "trechos": [{"t": "A sua é melhor.", "voz": "conversa", "cor": "texto_escuro"}]},
  {"tipo": "forma", "forma": "ret", "x": 108, "y": 664, "l": 864, "a": 216, "cor": "fundo_claro"},
  {"tipo": "texto", "x": 148, "y": 700, "l": 784, "tam": 68, "papel": "titulo", "entrelinha": 1.0, "trechos": [{"t": "Garrafa de água", "voz": "grita", "cor": "texto_escuro"}]},
  {"tipo": "texto", "x": 148, "y": 782, "l": 784, "tam": 44, "papel": "corpo", "trechos": [{"t": "Tem bebedouro pra encher.", "voz": "conversa", "cor": "texto_escuro"}]},
  {"tipo": "forma", "forma": "ret", "x": 108, "y": 908, "l": 864, "a": 216, "cor": "fundo_claro"},
  {"tipo": "texto", "x": 148, "y": 944, "l": 784, "tam": 68, "papel": "titulo", "entrelinha": 1.0, "trechos": [{"t": "Dez minutos de folga", "voz": "grita", "cor": "texto_escuro"}]},
  {"tipo": "texto", "x": 148, "y": 1026, "l": 784, "tam": 44, "papel": "corpo", "trechos": [{"t": "Pra chegar com calma.", "voz": "conversa", "cor": "texto_escuro"}]}
 ]}
```

- *Fixo:* barras da mesma largura e altura, com o mesmo vão entre elas (28). Em cada barra, o nome do item em tamanho de título (64 a 72, na voz que grita) e o complemento em corpo (40 a 46) logo abaixo; o título do card de 76 a 88. São três tamanhos, e é o teto (regra 7). Cada barra é uma `forma` com os textos por cima, e não uma `tarja`: a tarja abraça o texto e deixaria cada barra de uma largura. Título e barras, juntos, vão de y 170 a uns 1120: a lista ocupa o card.
- *Posição:* em fundo de cor o bloco inteiro (título e barras) fica centrado na altura do card, ou um pouco acima. Sobre foto, a lista toda entra numa caixa clara só, encaixada na melhor área de `calma` e longe do `rosto`; se a caixa não cabe em área nenhuma, a foto sai e o fundo vira cor.
- *Marca:* `seco`: no lugar das barras cheias, um fio fino (`forma: "linha"`) entre os itens. `medio`: barras como no exemplo, ou caixas só de contorno fino. `enfeitado`: etiquetas inclinadas e sobrepostas (variação abaixo), cor alternando entre as barras. `titulo_caixa` vale pro título e pro nome de cada item; o complemento fica em caixa normal. Em caixa alta, título de 66 a 74 e nomes de 54 a 60.

**Variações:**

- **Itens com explicação** (31 a 50 palavras no card): o item inteiro vai em corpo de 40 a 42, em duas linhas por barra, com o começo em peso forte, e o título desce pra 62 a 68. Se a copy tiver uma linha de fecho, ela vem depois da última barra, no mesmo corpo.
- **Quatro ou cinco itens:** barras mais baixas, de uma linha, com o item inteiro em corpo de 44 a 48.
- **Etiquetas tortas** (só em marca `enfeitado`): pra itens de 1 a 4 palavras, cada item numa `tarja` com `rot` de 2 a 5 graus, alternando o sinal e o recuo (esquerda, direita, centro), encostando uma na outra. O `conferir` vai avisar A2, porque conta cada tarja como um destaque: aqui pode manter, desde que mais nada no card esteja destacado. As etiquetas de uma lista inclinam juntas e contam como a peça inclinada do card (regra 21).
- **Com foto e pessoa de um lado:** a foto ocupa o card, a pessoa fica no lado dela e as barras, mais estreitas (`l` de 480 a 540), empilham no lado oposto.
- **Passou de cinco itens:** deixou de ser esta receita. A lista vira série: dois ou mais cards no mesmo molde, com três ou quatro itens cada e `tipo: "lista"` (receita `lista-em-serie`). A fonte não diminui.

**Quanto cabe:** 20 a 50 palavras: título, 3 a 5 itens de 2 a 12 palavras cada e, se a copy tiver, uma linha de fecho.

**Esquema:** [esquemas/lista-no-card.svg](esquemas/lista-no-card.svg)

## comparacao

**Quando:** a copy põe dois lados frente a frente: certo e errado, mito e verdade, antes e depois, expectativa e realidade, "acham que é isso, mas é aquilo".

**Peças:** o card dividido ao meio, um lado pra cada coisa, com a mesma estrutura dos dois lados pra comparação ser imediata. Aqui as fotos são o conteúdo e ficam inteiras: é o degrau (c) da escada, e as frases vão por cima delas.

```json
{"papel": "meio", "tipo": "comparacao", "fundo": {"tipo": "cor", "cor": "fundo_escuro"},
 "pecas": [
  {"tipo": "foto", "x": 0, "y": 0, "l": 1080, "a": 675, "arquivo": "fotos/planta.jpg", "trat": {"saturacao": 0, "degrade": 0.8}},
  {"tipo": "foto", "x": 0, "y": 675, "l": 1080, "a": 675, "arquivo": "fotos/planta.jpg", "trat": {"degrade": 0.8}},
  {"tipo": "texto", "x": 108, "y": 462, "l": 864, "tam": 72, "papel": "titulo", "entrelinha": 1.1, "alinhamento": "centro", "trechos": [{"t": "✕ Regar todo dia,\nno mesmo horário", "voz": "grita", "cor": "texto_claro"}]},
  {"tipo": "texto", "x": 108, "y": 1137, "l": 864, "tam": 72, "papel": "titulo", "entrelinha": 1.1, "alinhamento": "centro", "trechos": [{"t": "✓ Regar quando a terra\nsecar dois dedos", "voz": "grita", "cor": "texto_claro"}]}
 ]}
```

- *Fixo:* a divisa no meio exato (y 675); as duas frases com o mesmo tamanho (de 64 a 84: são dois blocos dividindo o card, e por isso ficam abaixo da faixa de título), o mesmo alinhamento e a mesma distância da base da sua metade. É a mesma foto nas duas metades: em cima em preto e branco (`saturacao: 0`), que é o lado "errado", e embaixo em cor, o lado "certo". Como a única diferença entre as metades é a cor, a comparação se lê antes do texto. Com duas fotos diferentes vale igual: a do lado errado vai em preto e branco. O ✕ e o ✓ do exemplo são texto, na cor do texto. Emoji também é texto: `saturacao: 0` só mexe na foto, então um ❌ continuaria vermelho em cima da metade cinza. Se a copy veio com emoji, ou você aceita a cor dele ali, ou troca pelo sinal de texto (✕ e ✓; ✔ e ✖ saem como emoji) e conta pra pessoa; confira na prévia. O degradê é o mesmo nas duas e só segura a frase. O `fundo` de cor fica todo coberto pelas fotos: se o A5 reclamar dele por causa do card vizinho, é alarme falso.
- *Posição:* cada frase fica na base da sua metade, que é onde o degradê protege. Com a mesma foto nas duas metades, o `enq` das duas é igual, pra elas mostrarem o mesmo pedaço. Confira o `rosto` e a `calma` da foto dentro de cada metade: se o rosto cai na base, mude o `enq.y` pra ele subir; se as duas fotos têm a área calma no topo, as duas frases sobem juntas. Nunca uma em cima e outra embaixo.
- *Marca:* `seco`: sem emoji; um rótulo pequeno em caixa alta ("antes", "depois", de 26 a 30, `papel: "detalhe"`) acima de cada frase. `medio`: um sinal no começo de cada frase, como no exemplo (❌ e ✅ quando as duas metades estão em cor). `enfeitado`: cada frase numa tarja, com cores diferentes pros dois lados. Com `titulo_caixa: "alta"`, frases de 56 a 70.

**Variações:**

- **Sem foto:** as duas metades em cores da paleta (o `fundo` numa cor e uma `forma` cobrindo a outra metade). As duas frases no mesmo tamanho, de 68 a 88, cada uma centrada na sua metade e ocupando boa parte dela; a metade do lado "certo" fica com a cor mais viva.
- **Pessoa de um lado da foto:** a divisa vira vertical (x 540). A pessoa ocupa uma metade inteira e os dois lados da comparação empilham na outra, sobre cor, separados por um fio.
- **Vários pares curtos:** duas colunas (x 108 e x 564, `l` 408 cada) com um cabeçalho em peso forte, três pares de 2 a 5 palavras e a conclusão centralizada embaixo.
- **Série de comparações:** um par por card, mesmo layout, alternando a dupla de cores a cada card (`tipo: "lista"`).

**Quanto cabe:** 12 a 20 palavras com fotos (6 a 10 por metade); 25 a 35 palavras sem foto.

**Esquema:** [esquemas/comparacao.svg](esquemas/comparacao.svg)

## processo

**Quando:** a copy tem ordem: passo a passo, fases, linha do tempo, "primeiro… depois…", causa e efeito. Tirar um passo do lugar quebra o sentido.

**Peças:** uma linha que carrega os passos, com um marco em cada um. O desenho mostra a ordem; o texto não precisa dizer "em seguida".

```json
{"papel": "meio", "tipo": "processo", "fundo": {"tipo": "cor", "cor": "fundo_claro"},
 "pecas": [
  {"tipo": "texto", "x": 108, "y": 160, "l": 864, "tam": 88, "papel": "titulo", "entrelinha": 1.05, "trechos": [{"t": "Seu primeiro mês,\nsemana por semana", "voz": "grita", "cor": "texto_escuro"}]},
  {"tipo": "forma", "forma": "ret", "x": 126, "y": 484, "l": 4, "a": 500, "cor": "texto_escuro"},
  {"tipo": "forma", "forma": "elipse", "x": 108, "y": 464, "l": 40, "a": 40, "cor": "acento"},
  {"tipo": "texto", "x": 196, "y": 450, "l": 740, "tam": 68, "papel": "titulo", "entrelinha": 1.0, "trechos": [{"t": "Semana 1", "voz": "grita", "cor": "texto_escuro"}]},
  {"tipo": "texto", "x": 196, "y": 528, "l": 740, "tam": 44, "papel": "corpo", "entrelinha": 1.3, "trechos": [{"t": "Teste de nível e uma conversa.", "voz": "conversa", "cor": "texto_escuro"}]},
  {"tipo": "forma", "forma": "elipse", "x": 108, "y": 714, "l": 40, "a": 40, "cor": "acento"},
  {"tipo": "texto", "x": 196, "y": 700, "l": 740, "tam": 68, "papel": "titulo", "entrelinha": 1.0, "trechos": [{"t": "Semanas 2 e 3", "voz": "grita", "cor": "texto_escuro"}]},
  {"tipo": "texto", "x": 196, "y": 778, "l": 740, "tam": 44, "papel": "corpo", "entrelinha": 1.3, "trechos": [{"t": "Duas aulas por semana.", "voz": "conversa", "cor": "texto_escuro"}]},
  {"tipo": "forma", "forma": "elipse", "x": 108, "y": 964, "l": 40, "a": 40, "cor": "acento"},
  {"tipo": "texto", "x": 196, "y": 950, "l": 740, "tam": 68, "papel": "titulo", "entrelinha": 1.0, "trechos": [{"t": "Semana 4", "voz": "grita", "cor": "texto_escuro"}]},
  {"tipo": "texto", "x": 196, "y": 1028, "l": 740, "tam": 44, "papel": "corpo", "entrelinha": 1.3, "trechos": [{"t": "Primeira conversa inteira em inglês.", "voz": "conversa", "cor": "texto_escuro"}]}
 ]}
```

- *Fixo:* a linha (uma `forma` retangular de 4 de largura), um marco por passo (`elipse`) e o mesmo vão entre os passos (250). O nome de cada passo vai em tamanho de título (64 a 72) e a explicação em corpo (40 a 46) logo abaixo; o título do card, de 80 a 92. São três tamanhos, e é o teto (regra 7). O marco fica alinhado com o nome do passo. Do título ao último passo, o diagrama ocupa uns dois terços da altura.
- *Posição:* em fundo de cor, a linha fica na margem esquerda e o texto à direita dela. Sobre foto, o diagrama inteiro precisa de uma área de `calma` do tamanho dele, longe do `rosto`; se não houver, o processo vai pra fundo de cor e a foto fica pra outro card. Diagrama em cima de foto movimentada ninguém lê.
- *Marca:* `seco`: linha e marcos na cor do texto (o acento fica guardado pra palavra que carrega o card). `medio`: marcos em `acento`, como no exemplo. `enfeitado`: cada passo numa caixa com o número grande, as caixas ligadas por setas (`desenho` com um SVG de seta). Com `titulo_caixa: "alta"`, título de 68 a 78 e nomes dos passos de 54 a 60.

**Variações:**

- **Um passo por card:** a mesma linha horizontal atravessa todos os cards na mesma altura (`forma: "linha"` de x 0 a 1080) e o marco anda pra direita a cada card. Nome do passo de 68 a 96 e explicação de 40 a 48, pela escala. No fecho, o marco chega ao fim.
- **Fases que avançam, entre cards:** uma `forma` de cor que cresce de card em card (ocupa 25% do card no primeiro passo, 50% no segundo, 75% no terceiro). A divisa entre as duas cores pode ser uma diagonal: a `forma` maior que o card, com `rot` de 6 a 10 graus, andando um pouco a cada card.
- **Com foto e pessoa de um lado:** a pessoa fica no lado dela e a linha do tempo desce pelo lado oposto, com `l` de texto de 420 a 480 e no máximo três passos.
- **Sequência de decisão** ("se sim… se não…"): caixas de contorno ligadas por linhas, de cima pra baixo, com no máximo quatro caixas.
- **Diagonal que avança, num card só:** os passos descem em escada. Cada bloco começa mais à direita e mais abaixo que o anterior, sempre com o mesmo deslocamento (no exemplo, 160 pra direita e 280 pra baixo), a mesma largura e o mesmo `alinhamento: "esq"`: os blocos andam, o eixo de leitura não muda. Um traço curto em cima de cada bloco marca o degrau. Três passos, quatro no máximo, e o último bloco ainda termina dentro da margem direita. O exemplo tem 44 palavras e por isso mora na faixa de 31 a 50: título de 68 e os passos em corpo de 42, com o começo em peso forte.

```json
{"papel": "meio", "tipo": "processo", "fundo": {"tipo": "cor", "cor": "fundo_escuro"},
 "pecas": [
  {"tipo": "texto", "x": 108, "y": 150, "l": 864, "tam": 68, "papel": "titulo", "entrelinha": 1.05, "trechos": [{"t": "Do pedido à sua mesa,\nem três passos", "voz": "grita", "cor": "texto_claro"}]},
  {"tipo": "forma", "forma": "ret", "x": 108, "y": 400, "l": 72, "a": 6, "cor": "acento"},
  {"tipo": "texto", "x": 108, "y": 426, "l": 540, "tam": 42, "papel": "corpo", "entrelinha": 1.3, "trechos": [{"t": "Você escolhe o sabor.", "voz": "conversa", "peso": 700, "cor": "texto_claro"}, {"t": "\nA gente confirma a data\nno mesmo dia.", "voz": "conversa", "cor": "texto_claro"}]},
  {"tipo": "forma", "forma": "ret", "x": 268, "y": 680, "l": 72, "a": 6, "cor": "acento"},
  {"tipo": "texto", "x": 268, "y": 706, "l": 540, "tam": 42, "papel": "corpo", "entrelinha": 1.3, "trechos": [{"t": "A massa descansa.", "voz": "conversa", "peso": 700, "cor": "texto_claro"}, {"t": "\nDois dias de geladeira,\nsem pressa.", "voz": "conversa", "cor": "texto_claro"}]},
  {"tipo": "forma", "forma": "ret", "x": 428, "y": 960, "l": 72, "a": 6, "cor": "acento"},
  {"tipo": "texto", "x": 428, "y": 986, "l": 540, "tam": 42, "papel": "corpo", "entrelinha": 1.3, "trechos": [{"t": "O bolo sai do forno.", "voz": "conversa", "peso": 700, "cor": "texto_claro"}, {"t": "\nE chega na sua casa\naté as dez da manhã.", "voz": "conversa", "cor": "texto_claro"}]}
 ]}
```

**Quanto cabe:** 20 a 50 palavras num card com três ou quatro passos (até 12 palavras por passo); 19 a 38 palavras quando é um passo por card.

**Esquema:** [esquemas/processo.svg](esquemas/processo.svg)

## numero

**Quando:** um número é a notícia do card: uma porcentagem, um total, um prazo, um preço. Se você tirar o número, o card perde o motivo de existir.

**Peças:** o número vira o maior elemento do card, na voz que grita, e a frase que o explica vem embaixo, em corpo.

```json
{"papel": "meio", "tipo": "numero", "fundo": {"tipo": "cor", "cor": "fundo_escuro"},
 "pecas": [
  {"tipo": "texto", "x": 108, "y": 250, "l": 864, "tam": 400, "papel": "titulo", "entrelinha": 0.9, "trechos": [{"t": "72%", "voz": "grita", "cor": "acento"}]},
  {"tipo": "texto", "x": 108, "y": 670, "l": 640, "tam": 48, "papel": "corpo", "entrelinha": 1.35, "trechos": [{"t": "dos alunos chegam dizendo\nque ", "voz": "conversa", "cor": "texto_claro"}, {"t": "já tentaram de tudo", "voz": "conversa", "peso": 700, "cor": "texto_claro"}, {"t": ".\nQuase todos tinham\ntentado sozinhos.", "voz": "conversa", "cor": "texto_claro"}]},
  {"tipo": "texto", "x": 108, "y": 1190, "l": 864, "tam": 26, "papel": "detalhe", "trechos": [{"t": "Pesquisa interna com as turmas de 2026", "voz": "conversa", "cor": "texto_claro"}]}
 ]}
```

- *Fixo:* o número de 280 a 400, com entrelinha de 0,9 e a unidade junto ("72%", "R$ 0", "3 dias"); a explicação embaixo dele, em corpo pela escala (48 no exemplo), numa coluna estreita (`l` de 560 a 660) e quebrada à mão em linhas curtas; a fonte do dado, se houver, pequena no pé (de 24 a 28), longe do bloco. Número e explicação, juntos, ocupam pelo menos metade da altura do card. O número em `acento` é o destaque do card: nada mais ganha cor.
- *Posição:* em fundo de cor, número e explicação formam um bloco só, um pouco acima do centro. Sobre foto, o número precisa da maior área de `calma` (ele é largo: "72%" em 400 ocupa uns 800 de largura) e nunca encosta no `rosto`; se a área só comporta 200 de altura, o número desce pra esse tamanho e a receita deixa de valer a pena: prefira fundo de cor.
- *Marca:* `seco`: como no exemplo, com o número em `acento` como único destaque do card. `medio`: igual. `enfeitado`: a explicação numa caixa de cor embaixo do número, ou o número dentro de uma caixa de contorno com um fio ligando à explicação. `titulo_caixa` não muda algarismo; só confira a unidade ("mil", "dias").

**Variações:**

- **Dois números que se comparam:** um em cima do outro, o mesmo tamanho (de 220 a 280), cada um com a sua linha de explicação; o que importa em `acento`, o outro na cor do texto.
- **Com foto e pessoa de um lado:** o número e a explicação empilham no lado oposto, com o número de 200 a 260 pra caber em meia largura.
- **Número dentro da frase:** quando o dado é detalhe e não notícia, ele fica no corpo, só com peso forte. Não use esta receita.

**Quanto cabe:** um número e 12 a 30 palavras de explicação.

**Esquema:** [esquemas/numero.svg](esquemas/numero.svg)

## dado-denso

**Quando:** o card traz contexto, história ou explicação que pede 35 palavras ou mais, e a foto que existe não tem área calma pra tudo isso. Ou a copy é uma tabela disfarçada: dias e horários, categoria e valor.

**Peças:** foto e texto em áreas separadas. É o card partido de foto em cima e faixa embaixo (seção `card-partido`), com título e parágrafo na faixa.

```json
{"papel": "meio", "tipo": "dado-denso", "fundo": {"tipo": "cor", "cor": "fundo_escuro"},
 "pecas": [
  {"tipo": "foto", "x": 0, "y": 0, "l": 1080, "a": 740, "arquivo": "fotos/contexto.jpg", "enq": {"x": 0.5, "y": 0.35, "zoom": 1}},
  {"tipo": "forma", "forma": "ret", "x": 0, "y": 740, "l": 1080, "a": 610, "cor": "fundo_escuro"},
  {"tipo": "texto", "x": 108, "y": 790, "l": 864, "tam": 64, "papel": "titulo", "entrelinha": 1.05, "trechos": [{"t": "De onde vem o grão\nque você toma aqui", "voz": "grita", "cor": "texto_claro"}]},
  {"tipo": "texto", "x": 108, "y": 950, "l": 864, "tam": 42, "papel": "corpo", "entrelinha": 1.3, "trechos": [{"t": "Compramos de ", "voz": "conversa", "cor": "texto_claro"}, {"t": "duas famílias produtoras", "voz": "conversa", "peso": 700, "cor": "texto_claro"}, {"t": "\nda mesma serra, safra por safra.\nCada lote chega com a data da colheita\ne é torrado na semana em que\nvai pro balcão.", "voz": "conversa", "cor": "texto_claro"}]}
 ]}
```

- *Fixo:* a foto ocupa 55% da altura (de 0 a 740) e o texto fica inteiro na faixa, que é uma `forma` na cor do `fundo`; título de 60 a 68 em 2 linhas e corpo de 38 a 42 em até 5 linhas, os dois à esquerda na margem. Com tanto texto as linhas são mais longas que num painel lateral, e é por isso que a faixa serve aqui.
- *Posição:* aqui `rosto` e `calma` servem pra enquadrar a foto, não pra achar lugar pro texto. A caixa da foto é larga e baixa, então a foto perde em cima e embaixo: ajuste `enq.y` até o centro do rosto ficar entre 35% e 45% da altura da caixa. Se a pessoa sai cortada no queixo ou na testa, aumente a caixa da foto (até 800 de altura); se com isso o texto não couber mais na faixa, proponha dividir o card.
- *Marca:* `seco`: como no exemplo, sem mais nada. `medio`: uma tarja pequena na emenda entre foto e faixa, com o rótulo do card. `enfeitado`: faixa em `acento`, emenda inclinada (uma `forma` com `rot` de 2 ou 3 graus cobrindo a divisa). Com `titulo_caixa: "alta"`, título de 54 a 58.

**Variações:**

- **Invertido:** faixa em cima, foto embaixo (as medidas estão em `card-partido`). Use quando o card vizinho já tem a foto em cima.
- **Pessoa em pé:** a divisão vira vertical: painel de 55% a 60% da largura, foto no resto com a pessoa inteira. O lado alterna a cada card.
- **Tabela:** em fundo de cor, uma linha por registro, com o rótulo numa `forma` à esquerda (`l` 240) e o conteúdo à direita; texto de 34 a 40, de 5 a 7 linhas. Conteúdo que tem estrutura (dia e horário, categoria e valor) nunca fica em parágrafo.

**Quanto cabe:** 35 a 50 palavras com foto. É o teto do padrão; acima disso só se o `texto.teto` da marca permitir.

**Esquema:** [esquemas/dado-denso.svg](esquemas/dado-denso.svg)

## frase-de-efeito

**Quando:** o card é uma frase só, e ela precisa de peso: opinião, virada do raciocínio, citação, a tese do carrossel. Não tem lista nem explicação.

**Peças:** tipografia grande em fundo de cor, e mais nada. A parte da frase que fecha a ideia ganha peso.

```json
{"papel": "meio", "tipo": "frase-de-efeito", "fundo": {"tipo": "cor", "cor": "acento"},
 "pecas": [
  {"tipo": "texto", "x": 108, "y": 310, "l": 864, "tam": 116, "papel": "titulo", "entrelinha": 1.05, "trechos": [{"t": "Você não precisa\nde mais disciplina.\nPrecisa de\n", "voz": "grita", "peso": 300, "cor": "texto_escuro"}, {"t": "um horário\nque caiba\nna sua vida.", "voz": "grita", "cor": "texto_escuro"}]}
 ]}
```

- *Fixo:* uma peça de texto só, de 90 a 140, em 3 a 6 linhas quebradas à mão no sentido da frase; o fecho em peso forte e o resto em peso leve da mesma fonte. Se a fonte que grita só tem um peso, o destaque vira sublinhado no fecho. O bloco fica centrado na altura do card e ocupa pelo menos metade dela: se não ocupa, a frase cresce ou quebra em mais linhas.
- *Posição:* em fundo de cor, alinhe à esquerda na margem ou centralize; decida pelo card vizinho, pra não repetir. Sobre foto, só quando existe uma área de `calma` grande (pelo menos metade do card, com `nota` acima de 0,7) e longe do `rosto`; aí a frase desce pra 60 a 88 e segue o alinhamento do lado em que está.
- *Marca:* `seco`: o fecho da frase em peso forte, em sublinhado ou em `acento`, uma coisa só. `medio`: o fecho pode ir com `marca_texto`, ou uma tarja pequena com um aparte embaixo. `enfeitado`: o bloco inteiro pode girar de 3 a 6 graus, ou a palavra final vai numa etiqueta inclinada. `titulo_caixa: "alta"` pede tamanho de 78 a 118 e entrelinha 1,0; com `"minusculas"` a frase perde a maiúscula inicial, e é assim mesmo.

**Variações:**

- **Frase inteira sublinhada:** pra uma afirmação que tem que soar definitiva, todos os trechos com `sublinhado`, sem troca de peso.
- **Com um aparte:** uma linha pequena (de 44 a 52, voz que conversa) acima ou abaixo da frase, pra frase que precisa de uma introdução.
- **Sobre foto de clima, ou com a pessoa de um lado:** a frase vira coluna na área calma (`l` de 480 a 620), de 60 a 88, com uma a três frases curtas descendo em escada.

**Quanto cabe:** 5 a 30 palavras. O ponto bom fica entre 8 e 20; acima de 15, a frase desce pra faixa de 68 a 96.

**Esquema:** [esquemas/frase-de-efeito.svg](esquemas/frase-de-efeito.svg)

## pergunta-e-resposta

**Quando:** o card tem uma pergunta (a que o público faz, um mito entre aspas, uma dúvida) e a resposta dela, juntas.

**Peças:** o card em duas metades de cores diferentes: a pergunta em cima, grande, e a resposta embaixo, em corpo. A troca de cor separa as duas vozes sem precisar escrever "pergunta" e "resposta".

```json
{"papel": "meio", "tipo": "pergunta-e-resposta", "fundo": {"tipo": "cor", "cor": "fundo_claro"},
 "pecas": [
  {"tipo": "forma", "forma": "ret", "x": 0, "y": 675, "l": 1080, "a": 675, "cor": "fundo_escuro"},
  {"tipo": "texto", "x": 108, "y": 245, "l": 864, "tam": 88, "papel": "titulo", "entrelinha": 1.05, "alinhamento": "centro", "trechos": [{"t": "“Posso comer fruta\nà noite?”", "voz": "grita", "cor": "texto_escuro"}]},
  {"tipo": "texto", "x": 130, "y": 887, "l": 820, "tam": 48, "papel": "corpo", "entrelinha": 1.3, "alinhamento": "centro", "trechos": [{"t": "Pode.", "voz": "conversa", "peso": 700, "cor": "texto_claro"}, {"t": " O que pesa é o total do dia,\nnão o relógio. Fruta à noite\nsó vira problema quando entra\nno lugar do jantar.", "voz": "conversa", "cor": "texto_claro"}]}
 ]}
```

- *Fixo:* a divisa no meio (y 675), e cada texto centrado na vertical dentro da sua metade: o `y` é o topo da metade mais (675 − a altura do texto) ÷ 2, com a altura que o `cm medir` devolveu. Nenhum dos dois fica preso num y fixo, senão a metade sobra vazia quando o texto é curto. Pergunta de 68 a 96 em até 3 linhas; resposta de 40 a 48 em 3 a 5 linhas quebradas à mão, numa coluna um pouco mais estreita que a pergunta. Resposta curta cresce dentro da escala (até 56 quando o card inteiro tem até 15 palavras) e quebra em linhas mais curtas, pra ocupar a metade dela.
- *Posição:* a receita é de fundo de cor e não depende de foto. Se a pergunta for sobre uma foto, ela ocupa a metade de cima (a foto como peça de 0 a 675) e a pergunta vai na área de `calma` dessa metade, longe do `rosto`; a resposta continua embaixo, sobre cor.
- *Marca:* `seco`: duas cores neutras da paleta (claro e escuro), como no exemplo. `medio`: a metade da resposta em `acento`. `enfeitado`: a pergunta dentro de uma caixa que imita um balão ou uma janela (uma `forma` com contorno), a resposta fora dela. Com `titulo_caixa: "alta"`, pergunta de 58 a 80.

**Variações:**

- **Série de perguntas:** um par por card, com o mesmo layout e a dupla de cores alternando (claro e escuro, acento e claro). Grave `tipo: "lista"`.
- **Tudo no meio, com silêncio:** em marca contemplativa, pergunta (de 72) e resposta (de 44) centralizadas no meio do card, num fundo de uma cor só, com muito vazio em cima e embaixo.
- **Com foto e pessoa de um lado:** a divisa vira vertical. A pessoa fica numa metade e pergunta e resposta empilham na outra, sobre cor, com a pergunta de 60 a 76.

**Quanto cabe:** 25 a 46 palavras: pergunta de 5 a 10, resposta de 18 a 38.

**Esquema:** [esquemas/pergunta-e-resposta.svg](esquemas/pergunta-e-resposta.svg)

## prova

**Quando:** a copy aponta pra um resultado e existe a evidência: um print de mensagem, uma métrica, uma foto do resultado, um depoimento.

**Peças:** a evidência real entra como peça gráfica, grande e inteira. Uma frase de contexto em cima e um comentário curto numa tarja, encostado nela.

```json
{"papel": "meio", "tipo": "prova", "fundo": {"tipo": "cor", "cor": "fundo_escuro"},
 "pecas": [
  {"tipo": "texto", "x": 108, "y": 190, "l": 864, "tam": 72, "papel": "titulo", "entrelinha": 1.05, "trechos": [{"t": "Três semanas depois,\nela mandou isso:", "voz": "grita", "cor": "texto_claro"}]},
  {"tipo": "foto", "x": 150, "y": 410, "l": 780, "a": 520, "arquivo": "fotos/print.jpg"},
  {"tipo": "tarja", "x": 400, "y": 880, "cor": "acento", "pad": {"x": 28, "y": 18}, "texto": {"tam": 42, "papel": "corpo", "entrelinha": 1.25, "trechos": [{"t": "Ela não mudou a rotina.\nMudou o horário da aula.", "voz": "conversa", "cor": "texto_escuro"}]}}
 ]}
```

- *Fixo:* o print é uma peça `foto` com a proporção exata da imagem (`l ÷ a` da caixa igual a `l ÷ a` que o `cm fotos` devolveu), senão ele é cortado; ocupa de 65% a 75% da largura do card. A tarja com o comentário sobrepõe um canto do print, e é o único destaque do card. Título de 68 a 80; comentário de 40 a 46, que são de 55% a 65% do título, pra tarja não ficar miúda ao lado dele. Pra encostar a tarja na margem direita, ou centrá-la embaixo do print, use `ancora` em vez de calcular a largura dela.
- *Posição:* em fundo de cor: título no alto, print no meio, tarja mordendo o canto de baixo do print. Um print não tem `rosto` nem `calma` que interessem, mas a foto de fundo pode ter: se o print vai sobre uma foto, ele e o texto ficam fora da caixa do rosto, e a foto leva `desfoque` de 12 a 24 e `escurecer` de 0,5 pra virar só clima.
- *Marca:* `seco`: print reto, sem tarja; o comentário vira corpo solto embaixo dele. `medio`: como no exemplo. `enfeitado`: print inclinado 2 ou 3 graus, dois prints sobrepostos, cantos arredondados se a marca tiver. Com `titulo_caixa: "alta"`, título de 58 a 68.

**Variações:**

- **Depoimento sem print:** a fala entre aspas dentro de uma caixa clara (uma `forma` com o `texto` de 44 a 52 por cima, ocupando de metade a dois terços da altura) e o nome de quem falou em `detalhe`, de 26 a 30.
- **Dois prints:** empilhados e desencontrados (um encostado à esquerda, outro à direita), cada um com 60% da largura.
- **Com foto e pessoa de um lado:** a pessoa fica no lado dela e o print, menor (`l` de 460 a 520), vai no lado oposto, com a tarja embaixo dele.

**Quanto cabe:** 18 a 30 palavras, fora o que está escrito no print.

**Esquema:** [esquemas/prova.svg](esquemas/prova.svg)

## historia

**Quando:** a copy conta uma história em ordem, em primeira pessoa ou sobre um caso, e cada card é um momento dela. Não são itens paralelos: se trocar a ordem, a história quebra.

**Peças:** uma foto diferente por card e duas vozes: o contexto, leve, na voz que conversa, e a frase que importa, um degrau maior, na voz que grita. Layout e fundo mudam a cada card, de propósito.

```json
{"papel": "meio", "tipo": "historia",
 "fundo": {"tipo": "foto", "arquivo": "fotos/bastidor.jpg"},
 "pecas": [
  {"tipo": "texto", "x": 108, "y": 160, "l": 560, "tam": 44, "papel": "corpo", "entrelinha": 1.3, "apoio": "sombra", "trechos": [{"t": "Minha avó nunca pesou\num ingrediente na vida.", "voz": "conversa", "cor": "texto_claro"}]},
  {"tipo": "texto", "x": 192, "y": 900, "l": 780, "tam": 72, "papel": "titulo", "entrelinha": 1.1, "alinhamento": "dir", "apoio": "sombra", "trechos": [{"t": "Levei dez anos\npra entender que\na receita era a mão.", "voz": "grita", "cor": "texto_claro"}]}
 ]}
```

- *Fixo:* as duas vozes e a proporção entre elas (contexto de 42 a 46, frase forte de 70 a 80; qualquer par dessas faixas dá razão de 1,5 a 1,9). No exemplo os dois blocos estão em áreas calmas e a foto fica intacta; o `apoio: "sombra"` de cada bloco é o modo da marca, e só entra porque a luz dessas áreas é média.
- *Posição:* é a receita em que a posição mais muda. Passe a foto de cada card pela escada. Com área calma em cima e embaixo, os dois blocos vão em diagonal (em cima à esquerda, embaixo à direita, como no exemplo), com o `rosto` livre no meio; com uma área só, os dois vão juntos nela, o contexto em cima da frase forte. Sem área calma, card partido, com as duas vozes no painel (segundo exemplo de `card-partido`). Ao longo da história, alterne foto cheia e card partido, e não repita a posição do card anterior.
- *Marca:* `seco`: como no exemplo. `medio`: um fio fino (`forma: "linha"` com `rot`) ligando os dois blocos da diagonal. `enfeitado`: a frase forte numa tarja por linha, ou um elemento da marca marcando o card. Com `titulo_caixa: "alta"`, a frase forte desce pra 60 a 66 e o contexto pra 42 a 44 (razão de 1,36 a 1,57; é a exceção da caixa alta, escrita em "Quando sair da faixa" de `regras.md`).

**Variações:**

- **Pessoa de um lado da foto:** os dois blocos empilham no lado oposto, alinhados pra borda de fora.
- **Sem foto pra esse momento:** fundo de cor, alternando claro, escuro e acento ao longo da história; contexto e frase forte à esquerda, na margem, um embaixo do outro.
- **Card de respiro:** no meio de três ou mais fotos seguidas, um card só de tipografia (receita `frase-de-efeito`) com a virada da história.
- **A frase continua:** quando a copy quebra uma oração entre dois cards, o primeiro termina sem ponto e o seguinte começa no mesmo tamanho e voz. Não acrescente reticências que a copy não tem.

**Quanto cabe:** 19 a 36 palavras sobre foto; até o `texto.teto` da marca em fundo de cor.

**Esquema:** [esquemas/historia.svg](esquemas/historia.svg)

## texto-literario

**Quando:** poema, trecho de livro, carta, uma citação longa em que o ritmo das linhas é do autor.

**Peças:** silêncio. Uma peça de texto pequena, num canto do card, e todo o resto vazio.

```json
{"papel": "meio", "tipo": "texto-literario", "fundo": {"tipo": "cor", "cor": "fundo_claro"},
 "pecas": [
  {"tipo": "texto", "x": 108, "y": 366, "l": 600, "tam": 42, "papel": "corpo", "entrelinha": 1.45, "trechos": [{"t": "a casa acorda antes de mim\na chaleira já sabe\no que eu ainda não disse\n\nfico um pouco na porta\naprendendo o silêncio\ncom quem mora nele", "voz": "conversa", "cor": "texto_escuro"}]}
 ]}
```

- *Fixo:* uma peça só, na voz que conversa, de 40 a 43, alinhada à esquerda na margem, começando por volta de y 366 e ocupando só a metade esquerda da largura. Mais da metade do card fica vazia, e é esse vazio que faz o texto ser lido devagar. É o único card quieto do carrossel: aqui o vazio é intenção, e por isso o A9 do `conferir` não vale pra este `tipo`. Não use este `tipo` pra calar o A9 de outro conteúdo. As quebras de linha são as do original (`\n`): não re-quebre verso pra caber.
- *Posição:* fundo claro da marca, sem foto. Sobre foto só se ela tiver uma área de `calma` bem grande (nota acima de 0,8, uns 60% do card) e sem `rosto` por perto; o texto fica do mesmo tamanho, no canto dessa área, e a foto não recebe tratamento.
- *Marca:* esta receita ignora o nível de enfeite: é sempre como `seco`, mesmo em marca `medio` ou `enfeitado`. Sem tarja, sem sublinhado, sem destaque e, se a posição da assinatura atrapalhar o vazio, sem assinatura neste card. Use `papel: "corpo"` em tudo, pra que o `titulo_caixa` da marca não mexa nas letras do autor.

**Variações:**

- **Texto longo:** uma estrofe por card, todas no mesmo lugar, sem numerar.
- **Com título e crédito:** o título do poema pode abrir o primeiro card (de 96 a 128, voz que conversa, peso leve) e o crédito fecha o último, em `detalhe` de 22 a 26, no pé à esquerda.
- **Com foto e pessoa de um lado:** o texto vai no lado oposto, pequeno, com a foto escurecida por igual se o modo da marca for esse. Nunca tarja atrás de verso.

**Quanto cabe:** 25 a 35 palavras por card, em 5 a 9 linhas.

**Esquema:** [esquemas/texto-literario.svg](esquemas/texto-literario.svg)

## tecnico

**Quando:** o assunto precisa ser visto pra ser entendido: uma planta baixa, a textura de uma pele ou de uma folha, uma tela de aplicativo, um detalhe de acabamento, o passo de um procedimento. A imagem é o conteúdo, e o texto é legenda.

**Peças:** a imagem real, grande e inteira, sobre fundo claro. Embaixo, a legenda curta, e a medida ou o dado, se houver, um degrau acima.

```json
{"papel": "meio", "tipo": "tecnico", "fundo": {"tipo": "cor", "cor": "fundo_claro"},
 "pecas": [
  {"tipo": "foto", "x": 140, "y": 110, "l": 800, "a": 760, "arquivo": "fotos/detalhe.jpg"},
  {"tipo": "texto", "x": 108, "y": 910, "l": 864, "tam": 72, "papel": "titulo", "alinhamento": "centro", "trechos": [{"t": "2 dedos de terra seca", "voz": "grita", "cor": "texto_escuro"}]},
  {"tipo": "forma", "forma": "linha", "x": 440, "y": 1014, "l": 200, "a": 0, "contorno": {"cor": "texto_escuro", "esp": 2}},
  {"tipo": "texto", "x": 160, "y": 1042, "l": 760, "tam": 44, "papel": "corpo", "entrelinha": 1.3, "alinhamento": "centro", "trechos": [{"t": "é a hora de regar. Antes disso,\na raiz ainda tem água.", "voz": "conversa", "cor": "texto_escuro"}]}
 ]}
```

- *Fixo:* a imagem ocupa de 50% a 65% do card, numa caixa com a proporção dela (nada de cortar o que é pra ser visto), sem moldura e sem tratamento; texto fora da imagem, centralizado embaixo; o dado de 68 a 76, a legenda de 42 a 46 em 1 ou 2 linhas.
- *Posição:* o texto não vai sobre a imagem, então `calma` não escolhe o lugar dele. Use `pessoa` e `rosto` só pra enquadrar: se a imagem tem gente, o `enq` centra no detalhe técnico (a mão, a pele, a peça) e não no rosto.
- *Marca:* `seco`: como no exemplo. `medio`: uma anotação sobre a imagem (variação abaixo). `enfeitado`: a imagem pode ganhar uma forma de cor por trás, deslocada, e os rótulos viram etiquetas. Com `titulo_caixa: "alta"`, o dado desce pra 58 a 64.

**Variações:**

- **Imagem anotada:** a imagem no card todo e, sobre ela, uma `forma: "elipse"` só de contorno em volta do detalhe, um fio (`forma: "linha"`) saindo dela e um rótulo pequeno numa tarja na ponta do fio, posto numa área de `calma`.
- **Duas imagens comparadas:** uma em cima da outra, a frase no meio e um rótulo de 30 em cada uma.
- **Pessoa de um lado da foto** (um procedimento sendo feito): a foto ocupa 45% da largura do lado da pessoa e uma faixa de cor no outro lado leva título e legenda, à esquerda.

**Quanto cabe:** 5 a 17 palavras; até 30 palavras com anotações.

**Esquema:** [esquemas/tecnico.svg](esquemas/tecnico.svg)

## fecho

**Quando:** é o último card. A copy fecha a ideia e, quase sempre, termina numa pergunta ou num convite.

**Peças:** o card volta pra foto, com a frase de fecho em tamanho de título e a chamada menor, logo abaixo, em tom de conversa (regra 13). Qual foto: se só uma das fotos do carrossel tem rosto, ela ficou na capa, e o fecho usa a de atmosfera ou a mais ampla (o lugar, a cena de longe, a figura de costas); com duas ou mais, o rosto volta aqui, em outra foto da mesma série.

```json
{"papel": "fecho", "tipo": "fecho",
 "fundo": {"tipo": "foto", "arquivo": "fotos/fecho.jpg", "trat": {"escurecer": 0.35, "degrade": 0, "desfoque": 0}},
 "pecas": [
  {"tipo": "texto", "x": 108, "y": 160, "l": 800, "tam": 88, "papel": "titulo", "entrelinha": 1.0, "trechos": [{"t": "Qual desses\nvocê já cometeu?", "voz": "grita", "cor": "texto_claro"}]},
  {"tipo": "texto", "x": 108, "y": 366, "l": 620, "tam": 44, "papel": "corpo", "entrelinha": 1.3, "trechos": [{"t": "Me conta aqui embaixo\nque eu te ajudo a ", "voz": "conversa", "cor": "texto_claro"}, {"t": "salvar\na sua planta", "voz": "conversa", "peso": 700, "cor": "texto_claro"}, {"t": ".", "voz": "conversa", "cor": "texto_claro"}]},
  {"tipo": "texto", "x": 108, "y": 1245, "l": 400, "tam": 22, "papel": "assinatura", "caixa": "alta", "espaco_letras": 0.08, "trechos": [{"t": "@suamarca", "voz": "conversa", "cor": "texto_claro"}]}
 ]}
```

- *Fixo:* dois degraus: o fecho de 68 a 96 em 2 ou 3 linhas, e a chamada de 40 a 48 (com mais de 30 palavras no card, 60 a 68 e 36 a 42). A chamada nunca é o maior texto do card e nunca vira botão; a ação que importa ganha peso dentro da frase. Uma ação só por fecho, e só a que a copy trouxe: não invente "siga" nem "salve".
- *Posição:* é o degrau (c) da escada, como a capa: a foto fica inteira. Com rosto: rosto em cima, bloco embaixo; rosto embaixo, bloco em cima (o exemplo). Em foto de atmosfera, o bloco vai na maior área de `calma`, longe da figura. Os dois textos ficam juntos. Se a capa pôs o título embaixo, tente fechar com o bloco em cima, e o inverso: os dois cards se respondem.
- *Marca:* `seco`: como no exemplo. `medio`: a chamada numa tarja de cantos retos, encostada no fecho, com o texto em 55% a 65% do tamanho dele (e `ancora` quando o bloco alinha à direita ou ao centro). `enfeitado`: a tarja pode inclinar. Com `titulo_caixa: "alta"`, fecho de 58 a 82. Em qualquer nível, é aqui que o conceito do carrossel volta (ver `conceitos.md`).

**Variações:**

- **Pessoa de um lado da foto:** fecho e chamada viram coluna no lado oposto (`l` de 430 a 520), como na capa.
- **Só a pergunta:** quando o fecho é uma pergunta curta e nada mais, ela vai sozinha, de 110 a 140, sublinhada, na área calma.
- **O último card ainda é conteúdo:** se a copy termina com o último item da lista e a chamada na última linha, mantenha o layout do miolo e ponha a chamada no fim, destacada (peso forte, `acento` ou tarja). Não crie um card a mais só pra chamada.
- **Sem foto pra fechar:** card calmo de tipografia, no mesmo fundo da capa ou com o motivo do conceito voltando. O que não pode é fechar num card institucional, com logo grande e "curta e siga" (regra 28).

**Quanto cabe:** 15 a 40 palavras.

**Esquema:** [esquemas/fecho.svg](esquemas/fecho.svg)
