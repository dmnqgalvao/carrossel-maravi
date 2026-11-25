# Do conteúdo pra forma

O layout de um card sai do que a copy traz, não de um molde. Este arquivo tem uma receita por tipo de conteúdo. Use assim:

1. Pra cada card da copy, descubra o que ele traz (a parte **Quando** de cada receita diz como reconhecer) e grave o nome da receita no campo `tipo` do card. Se um card parece ser de dois tipos, ele tem duas ideias: a regra 8 manda dividir.
2. Parta do exemplo, sem copiar o exemplo. Os números dele servem pra uma foto e uma marca; a posição quem decide é a foto do card (seção seguinte) e o acabamento quem decide é a marca (linha *Marca* de cada receita).
3. Não use a mesma receita em todos os cards só porque ela funcionou no primeiro. Lista repete o layout de propósito; todo o resto varia (regra 15 e aviso A7).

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
- **Lista é série, o resto alterna.** Itens paralelos repetem o layout. Explicação e história trocam de fundo e de layout a cada card (foto, cor clara, cor escura, acento), sem dois vizinhos iguais.
- **Depois de dois ou três cards de foto, um respiro** só de tipografia (`frase-de-efeito`), e o inverso: no meio de vários cards de cor, uma foto.
- **Case cada foto com um card.** A foto mais forte (rosto, olhar pra câmera) vai pra capa; uma da mesma série fecha; no miolo, a foto que tem a ver com o texto do card, e, no empate, a que tem mais área calma vai pro card com mais texto. Não repita foto, a não ser que a repetição seja o conceito.
- **Um eixo por card.** Tudo à esquerda, ou tudo centralizado, ou tudo à direita. A exceção é a diagonal de dois blocos, que é de propósito.
- **Varie o lado do bloco.** Texto do mesmo lado em três cards seguidos vira trilho, e o `conferir` avisa (A8; série de `tipo: "lista"` e bloco centralizado não contam). Quando as fotos têm o assunto sempre do mesmo lado, o texto cai sempre do lado oposto, e o esquema não inverte foto. As saídas: ponha a foto como peça numa metade do card, com o `enq.x` centrando a pessoa ali, e o texto na outra metade, sobre cor, do lado que estava faltando (é a variação "pessoa de um lado" das receitas, com o lado trocado); ou aproxime com `zoom`, centre a pessoa com `enq.x` e ponha o bloco centralizado, em cima ou embaixo; ou intercale um card de cor com o bloco no centro ou do outro lado.
- **Dois cards cheios em seguida cansam.** Se a copy pôs dois textos longos juntos, dê a eles fundos e layouts bem diferentes.

## Antes de posicionar: o que a foto diz

`cm fotos <prj> --json` devolve, pra cada foto: `l` e `a` (tamanho em px), `pessoa` e `rosto` (caixas `{x, y, l, a}`, ou `null` quando não há), `calma` (até 5 áreas sem a pessoa, da melhor pra pior, cada uma com `nota` de 0 a 1 e `lum`, a luz média de 0 a 1; pode vir vazia) e `lum_media`. Tudo em **fração da foto**, não em px do card. Pra levar uma caixa da foto pro card (a foto sempre cobre a caixa dela inteira; um `fundo` de foto é a caixa 0, 0, 1080, 1350):

```text
escala   = maior entre (caixa.l ÷ foto.l) e (caixa.a ÷ foto.a), vezes enq.zoom
janela.x = enq.x × foto.l − (caixa.l ÷ escala) ÷ 2, preso entre 0 e foto.l − caixa.l ÷ escala   (igual em y)
no card:   x = caixa.x + (fração.x × foto.l − janela.x) × escala       l = fração.l × foto.l × escala
```

Foto 4:5 de fundo com zoom 1 é o caso fácil: fração × 1080 na horizontal, fração × 1350 na vertical. Foto mais larga que isso perde as laterais, e `enq.x` escolhe o pedaço que fica. Isso é ferramenta: mexer no `enq` empurra a pessoa pra um lado e abre espaço pro texto no outro, sem tratar a foto.

**Onde o bloco de texto vai**, em toda receita que põe texto sobre foto:

- **Meça o bloco.** A receita dá a largura da coluna (`l`) e a escala de `regras.md` dá o tamanho da letra pela quantidade de texto. A altura é linhas × `tam` × `entrelinha`, e cabem mais ou menos `l ÷ (tam × 0,45)` letras por linha (0,5 em fonte de título pesada; algarismo é mais largo, uns 0,65; some 12% em caixa alta). É estimativa pra escolher o lugar; `cm medir` devolve a altura real.
- **Ache onde ele cabe.** Leve as áreas de `calma` pro card, desconte a margem e fique com a primeira em que o bloco cabe inteiro. Área com `nota` abaixo de 0,5 é só meio calma: aguenta um título, não aguenta texto corrido sem apoio.
- **O alinhamento segue o lado.** Área na esquerda do card: `alinhamento: "esq"` e `x` na margem. Na direita: `"dir"`, com `x + l` na margem direita. No meio, ou foto simétrica: `"centro"`. Por isso o bloco muda de lugar e de alinhamento de um card pro outro, e é isso que tira a cara de molde.
- **A cor sai da luz da área.** `lum` abaixo de 0,4: texto claro direto. Acima de 0,6: texto escuro direto. No meio, ou com nota baixa: entra o modo de legibilidade da marca (regra 18). Foto escura em que a pessoa some pede `sombras` antes de qualquer texto (seção "Ajuste de cor da foto" de `regras.md`).
- **Não coube em área nenhuma?** Nesta ordem: mexa no `enq` da foto pra abrir espaço; troque as fotos entre os cards (a que tem mais área calma vai pro card com mais texto); aplique o modo de legibilidade da marca e ponha o bloco no terço oposto ao `rosto` (rosto na parte de cima do card, com o centro antes de 45% da altura: bloco embaixo; senão, bloco em cima); por último, tire o texto de cima da foto com a receita `dado-denso`.
- **Quebre as linhas à mão desde a primeira versão** (`\n`), no sentido da frase (regra 9). Texto deixado pra quebrar sozinho dá sempre os mesmos dois defeitos: artigo ou preposição pendurado no fim de uma linha, e última linha de uma palavra só. O `linhas` do `cm medir` mostra se a caixa ainda quebrou alguma por conta própria.
- **Zona proibida.** A caixa do `rosto` com 6% de folga pra cada lado (é o que o E1 confere) e o objeto principal da foto: o prato, o produto, o detalhe que o texto comenta. O objeto o código não conhece; confira na prévia.

**Vale em todo exemplo abaixo:**

- Os tamanhos de cada exemplo são os da faixa de palavras dele na escala de `regras.md` ("Medidas de partida"). Seu card tem mais texto que o exemplo? Desça pra faixa seguinte. Tem menos? Suba. E confira com `cm medir`: em card sem foto, o texto ocupa de metade a dois terços da altura.
- Diga a `cor` de cada trecho. Sem ela o texto sai em `texto_escuro` e some em foto ou fundo escuro.
- Texto com `papel: "titulo"` recebe a caixa da marca sozinho (`titulo_caixa`). Escreva como veio na copy.
- A ordem das peças é a camada: a primeira fica mais ao fundo.
- Deixe o `a` do texto de fora; `cm medir` grava a altura real. Use essa altura pra colar uma peça na outra.
- Na `tarja`, o `x` é a borda esquerda. Pra alinhar pela direita ou pelo centro, use `"ancora": "dir"` (o `x` vira a borda direita: 972 encosta na margem) ou `"centro"`, sem medir a largura dela. Frase de apoio em tarja tem de 55% a 65% do tamanho do título do card.
- Foto que não pode ser cortada (print, planta, produto) vai numa caixa com a mesma proporção da imagem.
- No `trat` de uma foto, escreva só o que muda. O que fica de fora vale o padrão: a foto como veio.
- Os exemplos usam a marca padrão (título em caixa normal, cantos retos). Só a capa e o fecho mostram a assinatura; se a marca tem uma, ela entra em todos os cards (regra 20).

## capa

**Quando:** é o primeiro card. A copy traz o gancho: uma frase curta que promete, provoca ou pergunta, às vezes com um aparte entre parênteses.

**Peças:** foto no card todo, quase sempre com gente, e pouco texto por cima. Uma palavra ou um número do gancho carrega a capa, de 2 a 4 vezes maior que o resto (regras 3 e 4).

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
- *Posição:* o título mora em cima ou embaixo, quase nunca no meio. Leve o `rosto` pro card: rosto na parte de cima (centro antes de 45% da altura), bloco no terço de baixo (y de 780 a 1150); rosto embaixo, bloco no terço de cima (y de 140 a 450). Se o gancho tem duas partes e a `calma` tem área em cima e embaixo, parta o título em dois blocos na diagonal, contornando o rosto, como no exemplo: em cima à esquerda, embaixo à direita. Sem área calma: modo de legibilidade da marca e o título inteiro no terço oposto ao rosto.
- *Marca:* com `titulo_caixa: "alta"` a letra alarga: palavra-chave de 90 a 135 e entrelinha de 0,9 a 1,0. `seco`: o destaque é só tamanho e peso, sem forma nenhuma. `medio`: as palavras de ligação podem ir numa tarja de cantos retos, ou a palavra-chave vai em `acento` (uma das duas coisas). `enfeitado`: tarja inclinada de 3 a 6 graus, selo curto acima do título, palavra-chave em cor.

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

**Peças:** a foto do sujeito no card todo e um bloco só, com até três degraus: o fato em título, o complemento em corpo e, se a copy tiver, uma linha de fecho em itálico.

```json
{"papel": "meio", "tipo": "personagem-e-fato",
 "fundo": {"tipo": "foto", "arquivo": "fotos/pessoa.jpg", "trat": {"escurecer": 0, "degrade": 0.8, "desfoque": 0}},
 "pecas": [
  {"tipo": "texto", "x": 108, "y": 750, "l": 800, "tam": 68, "papel": "titulo", "entrelinha": 1.05, "trechos": [{"t": "A Lia abriu o ateliê com\num forno emprestado.", "voz": "grita", "cor": "texto_claro"}]},
  {"tipo": "texto", "x": 108, "y": 915, "l": 760, "tam": 40, "papel": "corpo", "entrelinha": 1.3, "trechos": [{"t": "Hoje são ", "voz": "conversa", "cor": "texto_claro"}, {"t": "três fornos", "voz": "conversa", "peso": 700, "cor": "texto_claro"}, {"t": ", duas turmas\npor semana e fila de espera\npra aula de sábado.", "voz": "conversa", "cor": "texto_claro"}]},
  {"tipo": "texto", "x": 108, "y": 1095, "l": 760, "tam": 30, "papel": "detalhe", "trechos": [{"t": "O forno emprestado ainda funciona.", "voz": "conversa", "italico": true, "cor": "texto_claro"}]}
 ]}
```

- *Fixo:* um bloco só, os três textos na mesma coluna e no mesmo alinhamento; com as 31 palavras do exemplo, título de 60 a 68 em 2 linhas, corpo de 38 a 42 em 3 linhas e fecho de 30; com 30 palavras ou menos, título de 68 a 84 e corpo de 40 a 46. O nome ou o dado que importa ganha peso dentro do corpo (regra 6), não cor.
- *Posição:* o bloco precisa de uns 800 × 440. Procure em `calma` a primeira área em que ele cabe. O mais comum é o `rosto` no terço de cima e o bloco embaixo, com o título começando entre y 740 e 900; suba ou desça o bloco até a caixa do rosto ficar livre. O exemplo usa `legibilidade: "degrade"`, que só protege a parte de baixo da foto; se o bloco tiver que subir, troque por `escurecer` ou por `apoio: "sombra"`.
- *Marca:* `seco` e `medio` ficam como no exemplo. `enfeitado`: o nome do personagem pode virar a peça grande (de 110 a 190, na voz que grita) com a descrição colada embaixo, e a pessoa pode ganhar um `recorte` por cima de uma forma de cor. Com `titulo_caixa: "alta"`, título de 54 a 60.

**Variações:**

- **Pessoa de um lado da foto:** o bloco vira coluna no lado oposto, com `l` de 480 a 560 (metade do card), alinhado pra borda de fora e centrado na altura do tronco.
- **Rosto embaixo ou no meio:** bloco no topo, a partir de y 150, com escurecimento ou sombra no lugar do degradê.
- **Foto sem área calma e muito texto:** não force; use `dado-denso` (foto em cima, faixa de cor embaixo).

**Quanto cabe:** 25 a 48 palavras. Abaixo de 20, a receita `frase-de-efeito` sobre foto resolve melhor.

**Esquema:** [esquemas/personagem-e-fato.svg](esquemas/personagem-e-fato.svg)

## lista-em-serie

**Quando:** a copy é uma lista de itens do mesmo peso (dicas, erros, sinais, produtos, lugares) que ocupa vários cards seguidos. É a lista que atravessa cards no mesmo molde; a que cabe inteira num card só, no meio de cards de outros tipos, é `lista-no-card`.

**Peças:** um layout só, repetido igual em todos os cards da série. De um card pro outro mudam a foto (ou a cor do fundo) e o texto, mais nada. Quantos itens por card depende do item: se cada um tem foto própria ou pede explicação (mais de umas 12 palavras), é um item por card, como no exemplo; se os itens são curtos e não têm foto, vão três por card, quatro no máximo (primeira variação). Grave `tipo: "lista"` nesses cards: é assim que o `conferir` sabe que a repetição é de propósito e não dispara o A7.

```json
{"papel": "meio", "tipo": "lista",
 "fundo": {"tipo": "foto", "arquivo": "fotos/item.jpg"},
 "pecas": [
  {"tipo": "tarja", "x": 108, "y": 720, "cor": "acento", "pad": {"x": 28, "y": 18}, "texto": {"tam": 72, "papel": "titulo", "entrelinha": 1.05, "trechos": [{"t": "2. Troque o suco\npela fruta inteira", "voz": "grita", "cor": "texto_escuro"}]}},
  {"tipo": "forma", "forma": "ret", "x": 108, "y": 907, "l": 720, "a": 202, "cor": "fundo_claro"},
  {"tipo": "texto", "x": 136, "y": 930, "l": 664, "tam": 40, "papel": "corpo", "entrelinha": 1.3, "trechos": [{"t": "A fibra fica, a fome demora mais\npra voltar e você ", "voz": "conversa", "cor": "texto_escuro"}, {"t": "mastiga", "voz": "conversa", "peso": 700, "cor": "texto_escuro"}, {"t": ",\no que já ajuda a saciar.", "voz": "conversa", "cor": "texto_escuro"}]}
 ]}
```

- *Fixo:* a estrutura (título do item + explicação), os tamanhos e a posição, iguais em todos os cards da série. A numeração vai dentro do título ("2."), nunca num canto como "2/5". Com as 26 palavras do exemplo, título de 68 a 76 e explicação de 40 a 44. O exemplo usa `legibilidade: "suporte"`: título numa `tarja` e explicação sobre uma `forma` colada embaixo dela (o `y` da forma é o `y` da tarja mais a altura que o `cm medir` devolveu).
- *Posição:* escolha uma posição que sirva pra série inteira. Compare a `calma` de todas as fotos e fique com a zona que aparece em mais delas (em geral o terço de baixo, à esquerda). Numa foto em que o `rosto` cai ali, mude o `enq` daquela foto antes de mexer no layout. Se nem assim, espelhe o bloco naquele card (mesmo y, lado oposto): espelhar é a única variação que a série aceita.
- *Marca:* `seco`: sem tarja nem caixa; título e corpo direto na foto escurecida, à esquerda, com o título em peso forte. `medio`: como no exemplo, com cantos retos. `enfeitado`: a tarja pode inclinar 2 ou 3 graus e o número pode sair do título pra uma etiqueta própria. Com `titulo_caixa: "alta"`, título de 58 a 64 pra caber nas mesmas 2 linhas.

**Variações:**

- **Três ou quatro itens por card:** pra lista comprida de itens curtos (seis itens ou mais, cada um com até umas 12 palavras e sem foto própria). Cada card leva três itens, quatro no máximo, num molde só: as peças são as do exemplo de `lista-no-card` (título e uma barra por item), no mesmo lugar em todos os cards. Quando a lista não cabe, ela continua no card seguinte com o mesmo molde; a letra não diminui e nenhum card fica com cinco. O título se repete igual em todos, a numeração dos itens segue de um card pro outro, e o que varia é a cor do fundo ou das barras. Todos os cards com `tipo: "lista"`.
- **Pessoa de um lado da foto:** o bloco vai pro lado oposto e a série inteira segue esse lado; se a pessoa troca de lado entre as fotos, o bloco espelha junto.
- **Fotos de origens diferentes:** antes de compor, aproxime as fotos da série com os ajustes de cor (seção "Ajuste de cor da foto" de `regras.md`), pra parecerem feitas no mesmo dia. O mesmo ajuste vale pra série inteira; não trate uma foto de cada jeito.
- **Sem foto:** fundo de cor que alterna a cada card (claro, escuro, acento) com o mesmo layout: título de 76 a 96 no alto, fio fino, explicação de 44 a 48, com o bloco ocupando de metade a dois terços da altura.
- **Itens de uma palavra só:** a foto no card todo e só a palavra, de 110 a 140, na área calma. A foto explica o resto.
- **Depois da série, quebre:** o card seguinte muda de fundo e de layout, pra marcar que a lista acabou.

**Quanto cabe:** 16 a 35 palavras por card com um item (título de 4 a 10, explicação de 10 a 25); 30 a 50 palavras por card com três ou quatro itens.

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

**Peças:** o card partido ao meio, um lado pra cada coisa, com a mesma estrutura dos dois lados pra comparação ser imediata.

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
- *Marca:* `seco`: linha e marcos na cor do texto, sem acento. `medio`: marcos em `acento`, como no exemplo. `enfeitado`: cada passo numa caixa com o número grande, as caixas ligadas por setas (`desenho` com um SVG de seta). Com `titulo_caixa: "alta"`, título de 68 a 78 e nomes dos passos de 54 a 60.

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
- *Marca:* `seco`: o número na cor do texto, e o destaque é só o tamanho. `medio`: número em `acento`, como no exemplo. `enfeitado`: a explicação numa caixa de cor embaixo do número, ou o número dentro de uma caixa de contorno com um fio ligando à explicação. `titulo_caixa` não muda algarismo; só confira a unidade ("mil", "dias").

**Variações:**

- **Dois números que se comparam:** um em cima do outro, o mesmo tamanho (de 220 a 280), cada um com a sua linha de explicação; o que importa em `acento`, o outro na cor do texto.
- **Com foto e pessoa de um lado:** o número e a explicação empilham no lado oposto, com o número de 200 a 260 pra caber em meia largura.
- **Número dentro da frase:** quando o dado é detalhe e não notícia, ele fica no corpo, só com peso forte. Não use esta receita.

**Quanto cabe:** um número e 12 a 30 palavras de explicação.

**Esquema:** [esquemas/numero.svg](esquemas/numero.svg)

## dado-denso

**Quando:** o card traz contexto, história ou explicação que pede 35 palavras ou mais, e a foto que existe não tem área calma pra tudo isso. Ou a copy é uma tabela disfarçada: dias e horários, categoria e valor.

**Peças:** foto e texto em áreas separadas. A foto ocupa uma parte do card e uma faixa de cor garante o contraste do texto.

```json
{"papel": "meio", "tipo": "dado-denso", "fundo": {"tipo": "cor", "cor": "fundo_escuro"},
 "pecas": [
  {"tipo": "foto", "x": 0, "y": 0, "l": 1080, "a": 740, "arquivo": "fotos/contexto.jpg", "enq": {"x": 0.5, "y": 0.35, "zoom": 1}},
  {"tipo": "texto", "x": 108, "y": 790, "l": 864, "tam": 64, "papel": "titulo", "entrelinha": 1.05, "trechos": [{"t": "De onde vem o grão\nque você toma aqui", "voz": "grita", "cor": "texto_claro"}]},
  {"tipo": "texto", "x": 108, "y": 950, "l": 864, "tam": 42, "papel": "corpo", "entrelinha": 1.3, "trechos": [{"t": "Compramos de ", "voz": "conversa", "cor": "texto_claro"}, {"t": "duas famílias produtoras", "voz": "conversa", "peso": 700, "cor": "texto_claro"}, {"t": "\nda mesma serra, safra por safra.\nCada lote chega com a data da colheita\ne é torrado na semana em que\nvai pro balcão.", "voz": "conversa", "cor": "texto_claro"}]}
 ]}
```

- *Fixo:* a foto ocupa 55% da altura (de 0 a 740) e o texto fica inteiro na faixa; título de 60 a 68 em 2 linhas e corpo de 38 a 42 em até 5 linhas, os dois à esquerda na margem. É a única receita em que o texto não depende da foto pra ser lido.
- *Posição:* aqui `rosto` e `calma` servem pra enquadrar a foto, não pra achar lugar pro texto. A caixa da foto é larga e baixa, então a foto perde em cima e embaixo: ajuste `enq.y` até o centro do rosto ficar entre 35% e 45% da altura da caixa. Se a pessoa sai cortada no queixo ou na testa, aumente a caixa da foto (até 800 de altura); se com isso o texto não couber mais na faixa, proponha dividir o card.
- *Marca:* `seco`: como no exemplo, sem mais nada. `medio`: uma tarja pequena na emenda entre foto e faixa, com o rótulo do card. `enfeitado`: faixa em `acento`, emenda inclinada (uma `forma` com `rot` de 2 ou 3 graus cobrindo a divisa). Com `titulo_caixa: "alta"`, título de 54 a 58.

**Variações:**

- **Invertido:** faixa em cima, foto embaixo. Use no meio de uma sequência de cards iguais, pra quebrar o ritmo.
- **Pessoa de um lado da foto:** a divisão vira vertical: faixa de cor em 55% da largura no lado vazio, foto nos outros 45% com a pessoa. O lado alterna a cada card.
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
- *Marca:* `seco`: peso ou sublinhado, nada mais. `medio`: o fecho pode ir com `marca_texto`, ou uma tarja pequena com um aparte embaixo. `enfeitado`: o bloco inteiro pode girar de 3 a 6 graus, ou a palavra final vai numa etiqueta inclinada. `titulo_caixa: "alta"` pede tamanho de 78 a 118 e entrelinha 1,0; com `"minusculas"` a frase perde a maiúscula inicial, e é assim mesmo.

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

- *Fixo:* as duas vozes e a proporção entre elas (contexto de 42 a 46, frase forte de 70 a 80; qualquer par dessas faixas dá razão de 1,5 a 1,9). O exemplo usa `legibilidade: "sombra"`: a foto fica intacta e cada bloco leva `apoio: "sombra"`.
- *Posição:* é a receita em que a posição mais muda. Em cada card, veja as áreas de `calma` da foto: se há uma em cima e outra embaixo, os dois blocos vão em diagonal (em cima à esquerda, embaixo à direita, como no exemplo), com o `rosto` livre no meio; se há uma área só, os dois blocos vão juntos nela, o contexto em cima da frase forte. Não repita a posição do card anterior, a não ser que a foto obrigue.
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

**Peças:** o card volta pra foto, de preferência o rosto da capa em outra foto da mesma série, com a frase de fecho em tamanho de título e a chamada menor, logo abaixo, em tom de conversa (regra 13).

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
- *Posição:* como na capa, pelo `rosto`: rosto em cima, bloco embaixo; rosto embaixo, bloco em cima (o exemplo); os dois textos juntos, na melhor área de `calma`. Se a capa pôs o título embaixo, tente fechar com o bloco em cima, e o inverso: os dois cards se respondem.
- *Marca:* `seco`: como no exemplo. `medio`: a chamada numa tarja de cantos retos, encostada no fecho, com o texto em 55% a 65% do tamanho dele (e `ancora` quando o bloco alinha à direita ou ao centro). `enfeitado`: a tarja pode inclinar. Com `titulo_caixa: "alta"`, fecho de 58 a 82. Em qualquer nível, é aqui que o conceito do carrossel volta (ver `conceitos.md`).

**Variações:**

- **Pessoa de um lado da foto:** fecho e chamada viram coluna no lado oposto (`l` de 430 a 520), como na capa.
- **Só a pergunta:** quando o fecho é uma pergunta curta e nada mais, ela vai sozinha, de 110 a 140, sublinhada, na área calma.
- **O último card ainda é conteúdo:** se a copy termina com o último item da lista e a chamada na última linha, mantenha o layout do miolo e ponha a chamada no fim, destacada (peso forte, `acento` ou tarja). Não crie um card a mais só pra chamada.
- **Sem foto pra fechar:** card calmo de tipografia, no mesmo fundo da capa ou com o motivo do conceito voltando. O que não pode é fechar num card institucional, com logo grande e "curta e siga" (regra 28).

**Quanto cabe:** 15 a 40 palavras.

**Esquema:** [esquemas/fecho.svg](esquemas/fecho.svg)
