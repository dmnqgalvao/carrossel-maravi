# Repertório de formas

`conteudo-para-forma.md` diz que receita cada card pede. Este arquivo traz formas a mais pra montar essas receitas: maneiras de compor que fogem do arranjo de sempre (texto numa área calma, foto em janela, card partido) e deixam o carrossel coeso, mas diferente de um molde. Leia os dois juntos: lá você decide o que o card é; aqui você escolhe, quando servir, um jeito menos óbvio de montar.

Como usar:

- Cada forma diz de que receita é variação e que `tipo` gravar no card (o da receita do conteúdo). A escada da foto, as regras e as medidas de partida continuam valendo aqui: uma forma deste arquivo não dispensa área calma, margem nem contraste.
- Uma ou duas formas daqui por carrossel bastam. Elas chamam atenção porque são poucas; um carrossel feito só delas vira catálogo.
- Os exemplos usam a marca padrão, como os de `conteudo-para-forma.md`, e passam no `conferir` sem erro. Os avisos que ficam estão escritos na receita, com o motivo.
- O que a pessoa guardou na gaveta particular (`cm repertorio`) é outra coisa: são catálogos dela, que você lê no computador dela e não cita em nada que vá pro público.

## frase-partida

**Quando:** a frase do card tem duas metades que se respondem (pergunta e resposta, "não é isso, é aquilo", promessa e condição), de 8 a 14 palavras, e existe uma foto que ilustra a virada. É variação de `frase-de-efeito` (grave esse `tipo`) e serve também de capa sem rosto.

**Montagem:** fundo de cor. A primeira metade da frase em cima, a foto no meio, a segunda metade embaixo, no mesmo eixo. Com foto deitada, a foto é uma faixa de borda a borda (`x` 0, `y` 420, `l` 1080, `a` 500), a primeira metade começa em `y` 150 e a segunda logo depois da faixa, com o mesmo respiro que a de cima tem até ela. Com foto em pé, uma janela 4:5 no centro (`x` 324, `y` 430, `l` 432, `a` 540) e a segunda metade a partir de `y` 1030.

```json
{"papel": "meio", "tipo": "frase-de-efeito", "fundo": {"tipo": "cor", "cor": "fundo_claro"},
 "pecas": [
  {"tipo": "texto", "x": 108, "y": 150, "l": 864, "tam": 92, "papel": "titulo", "entrelinha": 1.0, "trechos": [{"t": "Pão bom não é\no que cresce mais", "voz": "grita", "cor": "texto_escuro"}]},
  {"tipo": "foto", "x": 0, "y": 420, "l": 1080, "a": 500, "arquivo": "fotos/fornada.jpg", "enq": {"x": 0.5, "y": 0.5, "zoom": 1}},
  {"tipo": "texto", "x": 108, "y": 1006, "l": 864, "tam": 92, "papel": "titulo", "entrelinha": 1.0, "trechos": [{"t": "é o que esperou\na noite inteira.", "voz": "grita", "cor": "acento"}]}
 ]}
```

**Texto:** as duas metades no mesmo tamanho, de 90 a 120, em duas linhas cada; a conclusão leva a cor de acento (ou o peso). Uma linha de apoio de 40 a 44 embaixo, só se a copy tiver.

**Foto:** sem tratamento e sem texto por cima. A faixa encosta nas duas bordas, então o `conferir` conta o card como partido (A12, se vier em fila com outros).

**O que varia:** a faixa sobe ou desce até 80 px conforme o tamanho de cada metade; em marca `enfeitado`, a última linha de cima pode morder de 30 a 50 px o topo da faixa, num trecho sem rosto nem objeto; no lugar da foto pode ir um elemento da marca.

**Erro comum:** partir a frase no meio de uma ideia (a quebra é onde a frase respira); foto com menos de um terço da altura do card, que vira selo; um terceiro tamanho de título.

**Quanto cabe:** 8 a 14 palavras na frase, mais uma linha de apoio.

## palavra-que-sangra

**Quando:** capa, ou abertura de bloco, em que uma palavra de 4 a 8 letras é o tema. Também o nome de alguém num card de apresentação (`personagem-e-fato`). É variação de `capa`.

**Montagem:** foto cheia (ou cor). A palavra numa peça de texto mais larga que o card, com `sangra: true`, centrada, ancorada na base: o pé das letras sai de 15% a 25% da altura delas pra baixo do card, e as letras das pontas perdem no máximo um terço. O aparte fica colado em cima dela, na margem da esquerda. O rosto fica no terço de cima, e a assinatura sobe pra borda de cima nesse card (no pé ela cairia na palavra).

```json
{"papel": "capa", "tipo": "capa", "fundo": {"tipo": "foto", "arquivo": "fotos/samambaia.jpg", "enq": {"x": 0.5, "y": 0.4, "zoom": 1}, "trat": {"escurecer": 0.2}},
 "pecas": [
  {"tipo": "texto", "x": 108, "y": 85, "l": 400, "tam": 22, "papel": "assinatura", "caixa": "alta", "espaco_letras": 0.08, "trechos": [{"t": "@suamarca", "voz": "conversa", "cor": "texto_claro"}]},
  {"tipo": "texto", "x": 108, "y": 1030, "l": 700, "tam": 58, "papel": "corpo", "entrelinha": 1.1, "trechos": [{"t": "plantas que gostam de", "voz": "conversa", "cor": "texto_claro"}]},
  {"tipo": "texto", "x": -80, "y": 1104, "l": 1240, "tam": 340, "papel": "titulo", "entrelinha": 0.9, "alinhamento": "centro", "sangra": true, "trechos": [{"t": "sombra", "voz": "grita", "cor": "texto_claro"}]}
 ]}
```

**Texto:** são dois tamanhos e mais nada: a palavra, de 300 a 420 numa fonte larga como a do exemplo (até 520 em fonte condensada), com `entrelinha` 0,9, e o aparte de 54 a 62. Quem decide o tamanho é a largura: confira no `cm medir` que a palavra passa de 1080 em no máximo uns 120 px (de 40 a 60 de cada lado); `estoura` verdadeiro quer dizer que a caixa ficou mais estreita que a palavra, e aí a caixa alarga, não a letra.

**Foto:** a palavra fica em cima da parte de baixo da foto, que precisa de massa escura ou calma ali (degrau 2 da escada), com uma película leve se faltar contraste. O `y` sai do `medir`: a altura que ele devolve é a da linha, e o pé das letras fica a uns 10% dela acima do fim da caixa.

**O que varia:** ancorada no topo (corta em cima), pra foto com o assunto embaixo; numa série, a mesma palavra abre cada bloco, com um número pequeno no alto.

**Erro comum:** palavra comprida (com mais de 8 letras o corte come letra inteira e ela não se lê); cortar mais de um quarto da altura; esquecer o `sangra` (o `conferir` avisa A17).

**Quanto cabe:** uma palavra e um aparte de 3 a 6 palavras.

## empilhado-com-etiqueta

**Quando:** capa de marca `enfeitado` (ou `medio`, sem inclinar), com tema de 2 a 4 palavras e uma pergunta ou aparte curto. Vai bem com foto escura sem rosto no centro, ou sobre cor. É variação de `capa`.

**Montagem:** uma palavra por linha, de 2 a 4 linhas, enchendo de 70% a 85% da largura (`x` 108, `l` 864), com `entrelinha` de 0,82 a 0,9. Por cima da base da última linha, uma `tarja` reta com o aparte, cobrindo no máximo um quinto da altura das letras, num trecho em que a palavra continua legível, e desencontrada de vez do x do título (24 px ou mais), nunca quase alinhada com ele. A tarja vem depois do título na lista. Tarja torta por cima do título reto é o que o `conferir E10` barra: peças que se sobrepõem giram juntas ou ficam retas.

```json
{"papel": "capa", "tipo": "capa", "fundo": {"tipo": "foto", "arquivo": "fotos/sala.jpg", "enq": {"x": 0.5, "y": 0.5, "zoom": 1}, "trat": {"escurecer": 0.3}},
 "pecas": [
  {"tipo": "texto", "x": 108, "y": 330, "l": 864, "tam": 300, "papel": "titulo", "entrelinha": 0.85, "trechos": [{"t": "Sem\nmedo", "voz": "grita", "cor": "texto_claro"}]},
  {"tipo": "tarja", "x": 470, "y": 790, "cor": "acento", "pad": {"x": 28, "y": 12}, "texto": {"tam": 52, "papel": "titulo", "trechos": [{"t": "de falar errado?", "voz": "conversa", "cor": "texto_escuro"}]}},
  {"tipo": "texto", "x": 108, "y": 1245, "l": 400, "tam": 22, "papel": "assinatura", "caixa": "alta", "espaco_letras": 0.08, "trechos": [{"t": "@suamarca", "voz": "conversa", "cor": "texto_claro"}]}
 ]}
```

**Texto:** linhas de 200 a 300 (até 370 em fonte condensada); o aparte na tarja de 46 a 56. Aqui a tarja fica bem abaixo dos 55% do título, de propósito: o título é palavra-bloco. Título numa cor só; a tarja é o segundo destaque, e apoia.

**Foto:** escura, ou com película, de 0,2 a 0,3: o bloco ocupa o meio do card. Sem área calma do tamanho dele, é sobre cor.

**O que varia:** a tarja troca de ponta (esquerda ou direita) conforme o lado livre da foto; as linhas alternam `texto_claro` e `acento` quando a marca pinta título (aí a tarja vai em `fundo_claro`). Na marca que pede peça torta (regra 21), título e tarja giram juntos, com o mesmo `rot`.

**Erro comum:** etiqueta tapando a letra que decide a palavra; etiqueta centrada embaixo do título, que vira legenda; etiqueta girada num ângulo e o título noutro; mais de uma etiqueta. O `conferir` avisa A11 (a tarja cruza o título): a sobreposição é a forma, então o aviso fica, e você conta à pessoa em uma linha.

**Quanto cabe:** 2 a 4 palavras no título e um aparte de até 5.

## tarja-por-linha

**Quando:** capa ou fecho em que a foto fica cheia e não tem área calma do tamanho do título; ou frase que se lê em 2 a 4 pedaços (pergunta, pausa, resposta). É variação de `capa` e de `fecho`.

**Montagem:** cada linha da frase é uma `tarja` própria, com a largura do texto (`l` 0) e `pad` de 24 a 28 na horizontal e de 8 a 12 na vertical. As tarjas encostam uma na outra (o `y` de cada uma é o `y` da anterior mais a altura que o `medir` deu, com −4 a +6 de folga) e andam em degrau: `x` 108, 150, 108. O bloco vai no terço oposto ao rosto.

```json
{"papel": "fecho", "tipo": "fecho", "fundo": {"tipo": "foto", "arquivo": "fotos/forno.jpg", "enq": {"x": 0.5, "y": 0.35, "zoom": 1}},
 "pecas": [
  {"tipo": "tarja", "x": 108, "y": 820, "cor": "fundo_claro", "pad": {"x": 26, "y": 10}, "texto": {"tam": 72, "papel": "titulo", "trechos": [{"t": "Sábado tem", "voz": "grita", "cor": "texto_escuro"}]}},
  {"tipo": "tarja", "x": 150, "y": 925, "cor": "fundo_claro", "pad": {"x": 26, "y": 10}, "texto": {"tam": 72, "papel": "titulo", "trechos": [{"t": "forno aberto.", "voz": "grita", "cor": "texto_escuro"}]}},
  {"tipo": "tarja", "x": 108, "y": 1030, "cor": "acento", "pad": {"x": 26, "y": 10}, "texto": {"tam": 72, "papel": "titulo", "trechos": [{"t": "Vem ver sair?", "voz": "grita", "cor": "texto_escuro"}]}},
  {"tipo": "texto", "x": 108, "y": 1245, "l": 400, "tam": 22, "papel": "assinatura", "caixa": "alta", "espaco_letras": 0.08, "trechos": [{"t": "@suamarca", "voz": "conversa", "cor": "texto_claro"}]}
 ]}
```

**Texto:** de 60 a 88 quando é o título; de 40 a 46 quando é legenda sobre uma foto que é o conteúdo. Uma voz só.

**Foto:** cheia e sem tratamento: a tarja é que dá a leitura, por isso a forma serve à foto sem área calma (o texto em tarja o A10 não mede). Ainda assim, nenhuma tarja em cima do rosto ou do objeto.

**O que varia:** todas na mesma cor, ou a última em `acento` (ela é o destaque que manda; as outras apoiam); em `enfeitado`, todas com o mesmo `rot` de 1 a 3 graus (o bloco gira junto: cada tarja num ângulo é o que o `conferir E10` barra); alinhadas pela direita com `ancora: "dir"`. Em marca `seco`, a mesma ideia sai com `marca_texto` nos trechos de uma peça de texto só. **Escada de blocos:** o degrau vale também pra título e corpo do mesmo argumento, colados um no outro, com o de baixo deslocado 24 px ou mais (aqui, 42); nunca em cantos opostos do card nem separados pela foto, que aí deixam de ser um bloco só.

**Erro comum:** mais de quatro linhas (com quatro tarjas o A2 já avisa ruído); linhas de larguras muito diferentes (quebre de novo, pra ficarem parecidas); tarja em cima do rosto.

**Quanto cabe:** 6 a 12 palavras, em 2 a 4 linhas.

## cartao-sobre-foto

**Quando:** card de meio com 25 a 45 palavras sobre uma foto de textura: sem rosto e sem assunto, em que nenhum ponto pede pra ser visto (terra, tecido, madeira, papel, água, folhagem fechada). É o ramo da escada pra essa foto: ela não tem área calma, mas também não tem o que proteger, então não precisa partir. Foto com rosto ou com um assunto segue a escada (área calma, senão card partido). Marca `medio` ou `enfeitado`; na `seco`, só se o cartão tem os cantos e a cor dela. Grave o `tipo` da receita do conteúdo.

**Montagem:** foto cheia, sem tratamento. Um cartão (`forma` `ret` em `fundo_claro`, com o `raio` dos `cantos` da marca) com título e corpo dentro, a uns 54 px da borda dele. Ponto de partida: `x` 150, `y` 190, `l` de 600 a 780, a altura do bloco mais as duas margens de dentro, e o resto da foto livre.

```json
{"papel": "meio", "tipo": "pergunta-e-resposta", "fundo": {"tipo": "foto", "arquivo": "fotos/terra.jpg", "enq": {"x": 0.5, "y": 0.5, "zoom": 1}},
 "pecas": [
  {"tipo": "forma", "forma": "ret", "x": 150, "y": 190, "l": 640, "a": 580, "cor": "fundo_claro"},
  {"tipo": "texto", "x": 204, "y": 244, "l": 532, "tam": 68, "papel": "titulo", "entrelinha": 1.05, "trechos": [{"t": "Quando trocar\nde vaso", "voz": "grita", "cor": "texto_escuro"}]},
  {"tipo": "texto", "x": 204, "y": 430, "l": 532, "tam": 44, "papel": "corpo", "entrelinha": 1.3, "trechos": [{"t": "A raiz saiu pelo furo,\na água escorre direto\ne a planta parou de crescer.\nTroque por um vaso\nsó um número maior.", "voz": "conversa", "cor": "texto_escuro"}]}
 ]}
```

**Texto:** título de 60 a 68, corpo de 40 a 44, como num card de cor. O cartão abraça o bloco: a largura é a da coluna do texto mais as duas margens de dentro, e a altura é a do bloco que o `medir` deu mais as mesmas margens em cima e embaixo (folga igual nos quatro lados: `conferir E9`).

**Foto:** é ela que decide se a forma vale: abra a folha de conferência e confira que a análise não achou pessoa e que nada ali é o assunto. O cartão cobre de 25% a 45% do card; o `conferir` não mede o texto que está sobre uma `forma` cheia (A10).

**O que varia:** cartão embaixo, com a foto livre em cima; cartão estreito num lado (`l` 440, `a` 620); cartão escuro com texto claro. No máximo um por carrossel.

- **Tarja que pisa no cartão:** uma etiqueta (o assunto, a data) presa na borda de cima: o `x` da tarja é o `x` do cartão (ou 24 px pra fora dele), e o `y` é o topo do cartão menos metade da altura da tarja que o `medir` deu. Reta, como o cartão.
- **Número-notícia:** o número que é a notícia ("R$ 35 a hora", "3x mais") numa tarja de uma linha só, mais larga que o cartão e cruzando ele simétrica: o centro da tarja no centro do cartão (`ancora: "centro"`, `x` = `x` do cartão + metade do `l` dele), sobrando o mesmo tanto dos dois lados.

**Erro comum:** usar em foto que tem rosto ou assunto (aí é card partido, `conteudo-para-forma.md`); cartão com mais da metade do card (aí é card partido); escurecer a foto e ainda pôr cartão; cartão inclinado com título e corpo (cada peça gira no seu centro e o texto sai do cartão).

**Quanto cabe:** 25 a 45 palavras.

## mosaico

**Quando:** as fotos valem pelo conjunto, e não uma a uma: bastidores do mês, favoritos, o que chegou na loja. O ideal é de quatro, num 2 × 2; outras grades só quando o conjunto pede (seis fotos que só fazem sentido juntas). Grave o `tipo` do conteúdo (`historia`, `lista-no-card`).

**Montagem:** grade sem margem, com vão de 24 na cor do fundo. No 2 × 2, células de 528 × 663 em `x` 0 e 552, `y` 0 e 687. Três levam foto e uma leva uma `forma` de cor (`acento`, `fundo_escuro`) com o título dentro, na margem do card.

```json
{"papel": "meio", "tipo": "historia", "fundo": {"tipo": "cor", "cor": "fundo_claro"},
 "pecas": [
  {"tipo": "forma", "forma": "ret", "x": 0, "y": 0, "l": 528, "a": 663, "cor": "acento"},
  {"tipo": "texto", "x": 108, "y": 300, "l": 380, "tam": 68, "papel": "titulo", "entrelinha": 1.0, "trechos": [{"t": "O que saiu\ndo forno\nem junho", "voz": "grita", "cor": "texto_escuro"}]},
  {"tipo": "foto", "x": 552, "y": 0, "l": 528, "a": 663, "arquivo": "fotos/broa.jpg"},
  {"tipo": "foto", "x": 0, "y": 687, "l": 528, "a": 663, "arquivo": "fotos/sonho.jpg"},
  {"tipo": "foto", "x": 552, "y": 687, "l": 528, "a": 663, "arquivo": "fotos/rosca.jpg"}
 ]}
```

**Texto:** só o título, de 64 a 84, na célula de cor, respeitando a margem do card; nenhuma legenda nas fotos.

**Foto:** do mesmo dia e da mesma luz, ou aproximadas com o ajuste de série (`regras.md`, "Ajuste de cor da foto"). Cada célula enquadra o assunto no meio dela com o `enq`. É a exceção da regra 12: aqui a foto é menor porque o conjunto é o conteúdo.

**O que varia:** qual célula é a de texto (ela troca de lugar se houver dois mosaicos); três colunas de 344 com a do meio de cor, título e uma lista curta; cantos arredondados com a grade recuada pra margem; com quatro fotos, o título vai no card anterior.

**Erro comum:** fotos de luz e cor desencontradas; título por cima das fotos; legenda em toda célula; mais de seis fotos; mosaico na capa no lugar da foto cheia.

**Quanto cabe:** um título de 4 a 8 palavras.

## tres-enquadramentos

**Quando:** só existe uma foto boa e o card pede ritmo, ou a ideia é mesmo a repetição ("olha de perto", "todo dia a mesma coisa"). É variação de `tecnico` ou de `personagem-e-fato`.

**Montagem:** a mesma foto em três peças `foto` lado a lado, cada uma com o seu `enq`: a cena (zoom 1), o meio (zoom de 1,5 a 1,8) e o detalhe (zoom de 2,2 a 2,6). Janelas em pé de 272 × 560 (as maiores que cabem três na largura), em `x` 108, 404 e 700, com o título em cima e uma ou duas linhas de corpo embaixo.

```json
{"papel": "meio", "tipo": "tecnico", "fundo": {"tipo": "cor", "cor": "fundo_escuro"},
 "pecas": [
  {"tipo": "texto", "x": 108, "y": 160, "l": 864, "tam": 96, "papel": "titulo", "entrelinha": 1.0, "trechos": [{"t": "Olha o esmalte\nde perto", "voz": "grita", "cor": "texto_claro"}]},
  {"tipo": "foto", "x": 108, "y": 430, "l": 272, "a": 560, "arquivo": "fotos/caneca.jpg", "enq": {"x": 0.5, "y": 0.5, "zoom": 1}},
  {"tipo": "foto", "x": 404, "y": 430, "l": 272, "a": 560, "arquivo": "fotos/caneca.jpg", "enq": {"x": 0.55, "y": 0.45, "zoom": 1.7}},
  {"tipo": "foto", "x": 700, "y": 430, "l": 272, "a": 560, "arquivo": "fotos/caneca.jpg", "enq": {"x": 0.6, "y": 0.4, "zoom": 2.5}},
  {"tipo": "texto", "x": 108, "y": 1050, "l": 760, "tam": 46, "papel": "corpo", "entrelinha": 1.3, "trechos": [{"t": "Cada caneca sai do forno\ncom um desenho que não se repete.", "voz": "conversa", "cor": "texto_claro"}]}
 ]}
```

**Texto:** título de 90 a 120; corpo de 44 a 48, em uma ou duas linhas.

**Foto:** com resolução pra aguentar o zoom 2,5 (mais de 2000 px no lado menor); o `enq` de cada janela vai no ponto que ela mostra, e o do detalhe é o que dá sentido ao card.

**O que varia:** três tiras deitadas de 1080 × 450 empilhadas (`y` 0, 450, 900), com uma linha curta em cada, alternando o lado; duas janelas em vez de três.

**Erro comum:** três recortes quase iguais (a diferença de zoom tem que saltar aos olhos); aproximar além do que a foto aguenta; repetir a forma em outro card do mesmo carrossel.

**Quanto cabe:** 10 a 20 palavras.

## conversa-em-baloes

**Quando:** a copy traz a dúvida de alguém e a resposta, em tom de conversa, com até 35 palavras. Marca `medio` ou `enfeitado`. É variação de `pergunta-e-resposta`.

**Montagem:** fundo de cor, título curto no alto. O balão da pergunta é uma `tarja` clara de largura fixa, à esquerda e mais alta (`x` 108, `l` de 620 a 700, `raio` 36, `pad` 36 por 28). O da resposta é uma `tarja` em `acento`, à direita e mais baixa (`ancora: "dir"`, `x` 972), com o `y` no fim do primeiro mais 60. A cauda de cada um é um `desenho` de triângulo de uns 44 × 34, colado no pé do balão, na cor dele (o hex da marca no SVG).

```json
{"papel": "meio", "tipo": "pergunta-e-resposta", "fundo": {"tipo": "cor", "cor": "fundo_escuro"},
 "pecas": [
  {"tipo": "texto", "x": 108, "y": 240, "l": 760, "tam": 80, "papel": "titulo", "entrelinha": 1.05, "trechos": [{"t": "A dúvida que\nmais chega aqui", "voz": "grita", "cor": "texto_claro"}]},
  {"tipo": "tarja", "x": 108, "y": 560, "l": 680, "raio": 36, "cor": "fundo_claro", "pad": {"x": 36, "y": 28}, "texto": {"tam": 48, "papel": "corpo", "entrelinha": 1.3, "trechos": [{"t": "Dá pra aprender com\nduas aulas por semana?", "voz": "conversa", "cor": "texto_escuro"}]}},
  {"tipo": "tarja", "x": 972, "y": 800, "l": 700, "ancora": "dir", "raio": 36, "cor": "acento", "pad": {"x": 36, "y": 28}, "texto": {"tam": 48, "papel": "corpo", "entrelinha": 1.3, "trechos": [{"t": "Dá. ", "voz": "conversa", "peso": 700, "cor": "texto_escuro"}, {"t": "Desde que as duas\nexistam toda semana.", "voz": "conversa", "cor": "texto_escuro"}]}},
  {"tipo": "desenho", "x": 170, "y": 738, "l": 44, "a": 34, "svg": "<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 44 34'><polygon points='0,0 44,0 6,34' fill='#f7f7f7'/></svg>"},
  {"tipo": "desenho", "x": 866, "y": 978, "l": 44, "a": 34, "svg": "<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 44 34'><polygon points='0,0 44,0 38,34' fill='#fb76b2'/></svg>"}
 ]}
```

**Texto:** os dois balões de 44 a 48, com o começo da resposta em peso forte; título de 68 a 80. As duas tarjas são a estrutura do card, e a resposta, em acento, é o destaque que manda.

**Foto:** não leva. Com foto, a pergunta e a resposta voltam pra receita `pergunta-e-resposta`.

**O que varia:** pergunta num card e resposta no seguinte, quando a resposta é longa; numa série, a dupla de cores alterna.

**Erro comum:** mais de três balões; balão com a largura do card, que vira caixa; os dois do mesmo lado; imitar aplicativo de mensagem (hora, "visto", ícone de marca nenhuma): o balão é forma de conversa.

**Quanto cabe:** 15 a 35 palavras.

## ficha-de-serie

**Quando:** a série apresenta tipos, perfis ou itens com nome próprio, sem foto por item ("os cinco clientes de toda padaria"). É variação sem foto de `lista-em-serie` (grave `tipo: "lista"`).

**Montagem:** tudo centrado no eixo do card, de cima pra baixo: o rótulo do item em caixa alta com letras abertas, o nome, o apelido em itálico, um fio curto (`linha` de 200 em `x` 440) e o corpo em 4 ou 5 linhas numa coluna de 640 (`x` 220). O bloco inteiro fica centrado na altura do card; se a marca tem um elemento, ele entra no pé.

```json
{"papel": "meio", "tipo": "lista", "fundo": {"tipo": "cor", "cor": "acento"},
 "pecas": [
  {"tipo": "texto", "x": 108, "y": 330, "l": 864, "tam": 30, "papel": "detalhe", "caixa": "alta", "espaco_letras": 0.14, "alinhamento": "centro", "trechos": [{"t": "tipo 02", "voz": "conversa", "cor": "texto_escuro"}]},
  {"tipo": "texto", "x": 108, "y": 390, "l": 864, "tam": 100, "papel": "titulo", "entrelinha": 1.0, "alinhamento": "centro", "trechos": [{"t": "O de sempre", "voz": "grita", "cor": "texto_escuro"}]},
  {"tipo": "texto", "x": 108, "y": 515, "l": 864, "tam": 46, "papel": "corpo", "alinhamento": "centro", "trechos": [{"t": "nem olha a vitrine", "voz": "conversa", "italico": true, "cor": "texto_escuro"}]},
  {"tipo": "forma", "forma": "linha", "x": 440, "y": 625, "l": 200, "a": 0, "contorno": {"cor": "texto_escuro", "esp": 3}},
  {"tipo": "texto", "x": 220, "y": 670, "l": 640, "tam": 46, "papel": "corpo", "entrelinha": 1.35, "alinhamento": "centro", "trechos": [{"t": "Chega no mesmo horário,\npede o mesmo pão\ne já deixa o troco contado.\nSe o pão dele acabou,\no dia começou errado.", "voz": "conversa", "cor": "texto_escuro"}]}
 ]}
```

**Texto:** rótulo de 28 a 30 (`papel: "detalhe"`); nome de 84 a 100; apelido e corpo no mesmo tamanho, de 42 a 46. Quem manda no tamanho do nome é o item de nome mais comprido, e vale pra todos.

**Foto:** não leva; é a série de quando não há foto por item.

**O que varia:** só o texto e a cor do fundo, que alterna a cada card (`acento`, `fundo_claro`, `fundo_escuro`). Nenhuma peça muda de lugar nem de tamanho.

**Erro comum:** diminuir o nome quando ele é comprido; pôr o número num canto como paginação; trocar o lugar das peças de um card pro outro.

**Quanto cabe:** 20 a 35 palavras por ficha.

## lista-em-zigue-zague

**Quando:** três ou quatro itens curtos (até 8 palavras cada) numa ordem frouxa: dicas, sinais, cuidados. Marca `medio` ou `enfeitado`. É variação de `lista-no-card`.

**Montagem:** título no alto (`y` 150). Caixas iguais de 520 × 170 alternando o lado, com passo de 200: `x` 108, `y` 430; `x` 452, `y` 630; `x` 108, `y` 830; `x` 452, `y` 1030. O número de cada item, grande, colado do lado de fora da caixa e com o topo no topo dela: à direita das da esquerda (`x` 660) e à esquerda das da direita (alinhado pela direita, terminando em `x` 420).

```json
{"papel": "meio", "tipo": "lista-no-card", "fundo": {"tipo": "cor", "cor": "fundo_claro"},
 "pecas": [
  {"tipo": "texto", "x": 108, "y": 150, "l": 820, "tam": 76, "papel": "titulo", "entrelinha": 1.05, "trechos": [{"t": "Sinais de que ela\nquer sair do sol", "voz": "grita", "cor": "texto_escuro"}]},
  {"tipo": "forma", "forma": "ret", "x": 108, "y": 430, "l": 520, "a": 170, "cor": "fundo_escuro"},
  {"tipo": "texto", "x": 140, "y": 460, "l": 456, "tam": 42, "papel": "corpo", "entrelinha": 1.25, "trechos": [{"t": "Folha amarelando\nde baixo pra cima", "voz": "conversa", "cor": "texto_claro"}]},
  {"tipo": "texto", "x": 660, "y": 430, "l": 120, "tam": 88, "papel": "titulo", "entrelinha": 1.0, "trechos": [{"t": "1", "voz": "grita", "cor": "acento"}]},
  {"tipo": "forma", "forma": "ret", "x": 452, "y": 630, "l": 520, "a": 170, "cor": "fundo_escuro"},
  {"tipo": "texto", "x": 484, "y": 660, "l": 456, "tam": 42, "papel": "corpo", "entrelinha": 1.25, "trechos": [{"t": "Mancha seca e marrom\nno meio da folha", "voz": "conversa", "cor": "texto_claro"}]},
  {"tipo": "texto", "x": 300, "y": 630, "l": 120, "tam": 88, "papel": "titulo", "entrelinha": 1.0, "alinhamento": "dir", "trechos": [{"t": "2", "voz": "grita", "cor": "acento"}]},
  {"tipo": "forma", "forma": "ret", "x": 108, "y": 830, "l": 520, "a": 170, "cor": "fundo_escuro"},
  {"tipo": "texto", "x": 140, "y": 860, "l": 456, "tam": 42, "papel": "corpo", "entrelinha": 1.25, "trechos": [{"t": "Terra secando\nem um dia só", "voz": "conversa", "cor": "texto_claro"}]},
  {"tipo": "texto", "x": 660, "y": 830, "l": 120, "tam": 88, "papel": "titulo", "entrelinha": 1.0, "trechos": [{"t": "3", "voz": "grita", "cor": "acento"}]},
  {"tipo": "forma", "forma": "ret", "x": 452, "y": 1030, "l": 520, "a": 170, "cor": "fundo_escuro"},
  {"tipo": "texto", "x": 484, "y": 1060, "l": 456, "tam": 42, "papel": "corpo", "entrelinha": 1.25, "trechos": [{"t": "Folha nova nascendo\nmenor que a de antes", "voz": "conversa", "cor": "texto_claro"}]},
  {"tipo": "texto", "x": 300, "y": 1030, "l": 120, "tam": 88, "papel": "titulo", "entrelinha": 1.0, "alinhamento": "dir", "trechos": [{"t": "4", "voz": "grita", "cor": "acento"}]}
 ]}
```

**Texto:** título de 72 a 84; número de 80 a 96, em `acento`; o item de 40 a 42, em duas linhas, dentro da caixa a 32 px da borda.

**Foto:** não leva.

**O que varia:** caixas cheias e de contorno alternadas; em `enfeitado`, cada item numa `tarja` de largura fixa, e uma seta curva (`desenho`) de uma pra outra. O zigue-zague é por deslocamento: dois x fixos que se alternam (108 e 452), nunca ângulos alternados.

**Erro comum:** cinco itens ou mais (vira série); caixas de alturas diferentes; caixas giradas uma pra cada lado; um terceiro x que quase bate com um dos dois.

**Quanto cabe:** 20 a 40 palavras.

## grade-de-quatro

**Quando:** quatro itens do mesmo peso, cada um com um nome e uma linha: pilares, etapas, serviços, turmas. É variação de `lista-no-card`.

**Montagem:** título no alto (`y` 150, duas linhas). Quatro células de 420 × 330 com vão de 24: `x` 108 e 552, `y` 430 e 784. Em cada uma, o número e o nome na primeira linha (duas peças, o nome a uns 60 px do número) e a descrição embaixo, a 32 px da borda da célula.

```json
{"papel": "meio", "tipo": "lista-no-card", "fundo": {"tipo": "cor", "cor": "fundo_claro"},
 "pecas": [
  {"tipo": "texto", "x": 108, "y": 150, "l": 820, "tam": 76, "papel": "titulo", "entrelinha": 1.05, "trechos": [{"t": "Como é uma\nsemana aqui", "voz": "grita", "cor": "texto_escuro"}]},
  {"tipo": "forma", "forma": "ret", "x": 108, "y": 430, "l": 420, "a": 330, "cor": "fundo_escuro"},
  {"tipo": "texto", "x": 140, "y": 462, "l": 60, "tam": 60, "papel": "titulo", "entrelinha": 1.0, "trechos": [{"t": "1", "voz": "grita", "cor": "acento"}]},
  {"tipo": "texto", "x": 200, "y": 462, "l": 296, "tam": 60, "papel": "titulo", "entrelinha": 1.0, "trechos": [{"t": "Aula", "voz": "grita", "cor": "texto_claro"}]},
  {"tipo": "texto", "x": 140, "y": 552, "l": 356, "tam": 38, "papel": "corpo", "entrelinha": 1.3, "trechos": [{"t": "Duas por semana,\nem turma pequena,\nsempre à noite.", "voz": "conversa", "cor": "texto_claro"}]},
  {"tipo": "forma", "forma": "ret", "x": 552, "y": 430, "l": 420, "a": 330, "contorno": {"cor": "texto_escuro", "esp": 3}},
  {"tipo": "texto", "x": 584, "y": 462, "l": 60, "tam": 60, "papel": "titulo", "entrelinha": 1.0, "trechos": [{"t": "2", "voz": "grita", "cor": "acento"}]},
  {"tipo": "texto", "x": 644, "y": 462, "l": 296, "tam": 60, "papel": "titulo", "entrelinha": 1.0, "trechos": [{"t": "Conversa", "voz": "grita", "cor": "texto_escuro"}]},
  {"tipo": "texto", "x": 584, "y": 552, "l": 356, "tam": 38, "papel": "corpo", "entrelinha": 1.3, "trechos": [{"t": "Meia hora só\nfalando, sem livro\nnem caderno.", "voz": "conversa", "cor": "texto_escuro"}]},
  {"tipo": "forma", "forma": "ret", "x": 108, "y": 784, "l": 420, "a": 330, "contorno": {"cor": "texto_escuro", "esp": 3}},
  {"tipo": "texto", "x": 140, "y": 816, "l": 60, "tam": 60, "papel": "titulo", "entrelinha": 1.0, "trechos": [{"t": "3", "voz": "grita", "cor": "acento"}]},
  {"tipo": "texto", "x": 200, "y": 816, "l": 296, "tam": 60, "papel": "titulo", "entrelinha": 1.0, "trechos": [{"t": "Tarefa", "voz": "grita", "cor": "texto_escuro"}]},
  {"tipo": "texto", "x": 140, "y": 906, "l": 356, "tam": 38, "papel": "corpo", "entrelinha": 1.3, "trechos": [{"t": "Um áudio curto,\ngravado em casa,\nquando der.", "voz": "conversa", "cor": "texto_escuro"}]},
  {"tipo": "forma", "forma": "ret", "x": 552, "y": 784, "l": 420, "a": 330, "cor": "fundo_escuro"},
  {"tipo": "texto", "x": 584, "y": 816, "l": 60, "tam": 60, "papel": "titulo", "entrelinha": 1.0, "trechos": [{"t": "4", "voz": "grita", "cor": "acento"}]},
  {"tipo": "texto", "x": 644, "y": 816, "l": 296, "tam": 60, "papel": "titulo", "entrelinha": 1.0, "trechos": [{"t": "Revisão", "voz": "grita", "cor": "texto_claro"}]},
  {"tipo": "texto", "x": 584, "y": 906, "l": 356, "tam": 38, "papel": "corpo", "entrelinha": 1.3, "trechos": [{"t": "Toda sexta, o que\nficou difícil volta\npra roda.", "voz": "conversa", "cor": "texto_claro"}]}
 ]}
```

**Texto:** título de 72 a 80; número e nome no mesmo tamanho, de 60 a 64 (o número em `acento`, numa peça só dele, e de 60 pra cima: de 48 a 59 o acento claro pede contraste de 3,0 e quase nunca passa); descrição de 36 a 38, em até três linhas.

**Foto:** não leva.

**O que varia:** as células em xadrez (duas cheias na diagonal, duas de contorno), como no exemplo, ou todas iguais; a leitura é em Z.

**Erro comum:** seis ou nove células (a letra cai abaixo de 30: são dois cards); um quarto tamanho pro número (A1); descrições de comprimentos muito diferentes.

**Quanto cabe:** 30 a 50 palavras.

## pessoa-recortada-sobre-cor

**Quando:** é a exceção da capa (regra 3), usada bem menos que a foto cheia: a melhor foto da pessoa tem um fundo que não serve (bagunça, cor fora da paleta), ou a marca é `enfeitado` e trabalha com colagem. Capa, virada ou fecho. Só em foto que a análise diz que tem `pessoa`. É variação de `capa`.

**Montagem:** fundo de cor. O título em escada nos 40% de cima: a primeira linha na margem, a segunda deslocada pra direita (uns 150 px), de modo que o pé dela encoste no alto da cabeça. Depois do título, na lista, a peça `recorte`, grande, saindo pela base e pela borda do lado da pessoa, com o `enq` no tronco: o que da última linha cair atrás da cabeça fica coberto (no máximo um terço das letras). Um aparte curto em coluna ao lado da cabeça (`x` 108, `l` 300). A assinatura vai por último na lista, fora da pessoa.

```json
{"papel": "capa", "tipo": "capa", "fundo": {"tipo": "cor", "cor": "acento"},
 "pecas": [
  {"tipo": "texto", "x": 108, "y": 140, "l": 864, "tam": 176, "papel": "titulo", "entrelinha": 0.95, "trechos": [{"t": "Dez anos", "voz": "grita", "cor": "texto_escuro"}]},
  {"tipo": "texto", "x": 260, "y": 307, "l": 712, "tam": 176, "papel": "titulo", "entrelinha": 0.95, "trechos": [{"t": "de barro", "voz": "grita", "cor": "texto_escuro"}]},
  {"tipo": "recorte", "x": 220, "y": 400, "l": 860, "a": 950, "arquivo": "fotos/ceramista.jpg", "enq": {"x": 0.5, "y": 0.4, "zoom": 1}},
  {"tipo": "texto", "x": 108, "y": 640, "l": 300, "tam": 44, "papel": "corpo", "entrelinha": 1.25, "trechos": [{"t": "o ateliê\nfaz festa\nno sábado", "voz": "conversa", "cor": "texto_escuro"}]},
  {"tipo": "texto", "x": 108, "y": 1245, "l": 400, "tam": 22, "papel": "assinatura", "caixa": "alta", "espaco_letras": 0.08, "trechos": [{"t": "@suamarca", "voz": "conversa", "cor": "texto_escuro"}]}
 ]}
```

**Texto:** título de 150 a 240, numa cor só; aparte de 40 a 46.

**Foto:** o recorte sai da foto inteira (o motor gera na primeira vez que desenha, e demora um pouco por foto). Foto de pessoa nítida, sem cabelo solto contra fundo parecido, que denuncia o recorte; o `enq` escolhe o pedaço do corpo que aparece.

**O que varia:** o lado da pessoa (o título vai pro lado oposto); duas pessoas lado a lado; três pessoas em grupo, sobrepostas em profundidade (a da frente maior), saindo pela base e ocupando o terço de baixo de uma coluna, com o texto na outra (cada uma é uma peça `recorte`, de foto nítida e boa resolução: pessoa recortada pequena e borrada denuncia); no fecho, o recorte subindo de baixo, com a chamada em cima.

**Erro comum:** usar como capa padrão (a primeira opção continua sendo a foto cheia); pessoa boiando no meio do card (o recorte sai por uma borda); o título inteiro atrás da pessoa.

**Quanto cabe:** 4 a 8 palavras no título e um aparte de até 8.

## colagem

**Quando:** variação de `historia` ou de `lista-no-card` (grave o `tipo` do conteúdo): várias fotos que valem juntas e têm cara de coisa de verdade em cima da mesa. Serve pro bastidor do mês, pra coleção, pro "o que tem dentro" (da bolsa, da caixa, do kit) e pra várias provas de uma vez (prints, depoimentos). Não serve quando cada foto precisa ser lida (passo a passo, antes e depois: aí é série ou mosaico), pra foto de rosto que pede a cara inteira, na marca `seco` de foto cheia, nem na capa (a foto cheia segura mais). Uma por carrossel.

**Montagem:** quem monta é o `cm colagem "$PRJ" <card> --fotos …`: posição, escala, `rot` de −8 a 8 e camadas, dentro da área (sem `--area`, fora do texto do card) e da margem. Tem três arranjos (`--variacao 1` espalhada, `2` pilha, `3` diagonal), e `--semente` sorteia outro. O objeto recortado (`cm recorte objeto`) entra como `desenho` e é o que mais dá cara de colagem: ele sai do retângulo. Nada de fita, moldura polaroid ou papel rasgado: só se a marca pedir (nas `observacoes` ou no estilo), e aí como elemento da marca.

```json
{"papel": "meio", "tipo": "historia", "fundo": {"tipo": "cor", "cor": "fundo_claro"},
 "pecas": [
  {"tipo": "foto", "x": 487, "y": 920, "l": 401, "a": 301, "rot": 2.4, "arquivo": "fotos/bancada.jpg", "colagem": true},
  {"tipo": "foto", "x": 491, "y": 472, "l": 301, "a": 402, "rot": -3.2, "arquivo": "fotos/forma.jpg", "colagem": true},
  {"tipo": "foto", "x": 191, "y": 443, "l": 386, "a": 386, "rot": -5.5, "arquivo": "fotos/massa.jpg", "colagem": true},
  {"tipo": "desenho", "x": 117, "y": 830, "l": 415, "a": 290, "rot": 3.7, "arquivo": "recortes/rolo-3f9a0c1d2e.png", "colagem": true},
  {"tipo": "texto", "x": 108, "y": 130, "l": 760, "tam": 84, "papel": "titulo", "entrelinha": 1.0, "trechos": [{"t": "O que entrou\nno pão de hoje", "voz": "grita", "cor": "texto_escuro"}]}
 ]}
```

**Texto:** título no alto, fora da colagem, de 72 a 100, e no máximo uma frase curta de apoio. Nada escrito em cima das fotos.

**Foto:** inteira, na proporção dela (o montador faz a caixa assim), e da mesma luz, ou aproximada pelo ajuste de série (`regras.md`). O rosto de uma foto não fica embaixo de outra peça: o montador põe a foto de rosto por cima e foge do rosto da foto de fundo.

**O que varia:** o arranjo (espalhada, pilha, diagonal); a área (embaixo do título, ao lado do texto, o card inteiro com o texto num cartão); quantas peças (de 3 a 6 é o ponto); um objeto recortado grande saltando por cima das fotos.

**Erro comum:** mais de 6 peças, que vira bagunça; todas do mesmo tamanho e no mesmo ângulo, que vira grade torta; texto por cima da colagem; enfeite de scrapbook sem a marca pedir; colagem em todo card.

**Quanto cabe:** um título de 3 a 8 palavras, ou um título e uma frase.

## faixa-de-midias

**Quando:** variação de `prova` (grave esse `tipo`): duas a quatro mídias que provam a mesma coisa juntas (prints de comentário, posts de outras marcas, telas de um app, fotos de um mesmo evento) e que não precisam ser lidas uma a uma, letra por letra. É o card "evidência": título, a faixa de mídias e o texto que explica, tudo no mesmo eixo.

**Montagem:** fundo de cor clara. Título centralizado no alto (`y` 130). Embaixo dele, uma faixa de mídias que vai de margem a margem: tamanhos um pouco diferentes, as das pontas com o topo na mesma linha e a do meio mais alta, cada uma pisando uns 18 px na vizinha, e a do meio por último na lista, pra ficar na frente. Todas retas: mídia que pisa na outra com outro ângulo é o `conferir E10`. O texto do corpo vem centralizado, de largura cheia, a uns 60 px do pé da mídia mais baixa.

```json
{"papel": "meio", "tipo": "prova", "fundo": {"tipo": "cor", "cor": "fundo_claro"},
 "pecas": [
  {"tipo": "texto", "x": 108, "y": 130, "l": 864, "tam": 100, "papel": "titulo", "alinhamento": "centro", "entrelinha": 0.92, "trechos": [{"t": "Três padarias\nfizeram igual", "voz": "grita", "cor": "texto_escuro"}]},
  {"tipo": "foto", "x": 116, "y": 402, "l": 292, "a": 500, "raio": 16, "arquivo": "fotos/print-um.jpg"},
  {"tipo": "foto", "x": 664, "y": 402, "l": 292, "a": 470, "raio": 16, "arquivo": "fotos/print-tres.jpg"},
  {"tipo": "foto", "x": 390, "y": 384, "l": 300, "a": 560, "raio": 16, "arquivo": "fotos/print-dois.jpg"},
  {"tipo": "texto", "x": 108, "y": 1010, "l": 864, "tam": 44, "papel": "corpo", "alinhamento": "centro", "entrelinha": 1.3, "trechos": [{"t": "Nenhuma delas baixou o preço. ", "voz": "conversa", "cor": "texto_escuro"}, {"t": "Todas passaram a mostrar a fornada da manhã.", "voz": "conversa", "peso": 700, "cor": "texto_escuro", "marca_texto": "acento"}]}
 ]}
```

**Texto:** título de 80 a 110, em 2 ou 3 linhas de largura parecida, entrelinha apertada (0,9 a 0,95); corpo de 40 a 44, centralizado, com no máximo um trecho em marca-texto, e a oração inteira, não uma palavra.

**Foto:** prints e telas inteiros, na proporção deles (a caixa segue a mídia), com cantos arredondados (`raio` 12 a 20). Tudo da mesma natureza: três prints, ou três fotos. Uma etiqueta pequena com a fonte (o @ ou o nome) pode encostar na borda de baixo de uma delas, numa tarja de `detalhe`; nas três vira ruído.

**O que varia:** na marca que pede peça torta, as três giram juntas, com o mesmo `rot`; duas mídias grandes em vez de três; quatro, em duas alturas; a faixa sangrando no topo do card, com o título e o texto embaixo; a mídia dentro do objeto do conceito (a tela de uma TV, de um celular), quando a marca tem essa moldura (`cm furo`).

**Erro comum:** mídias do mesmo tamanho, enfileiradas certinhas, que viram grade de galeria; faixa que não enche a largura e deixa buraco dos lados; mais de quatro, que obriga a letra dos prints a ficar ilegível; texto por cima das mídias.

**Quanto cabe:** título de 3 a 7 palavras e um corpo de 15 a 30.

## janela-de-programa

**Quando:** variação de `lista-no-card` (grave esse `tipo`): uma lista curta (de 3 a 6 itens) ou um "o que vai onde" que fica melhor dentro de uma moldura de interface, como uma janela de computador ou um bloco de notas. Combina com copy de bastidor, rotina, checklist, "o que tem na minha pasta". Uma por carrossel.

**Montagem:** fundo de cor (a de acento, ou uma cor da marca). Por cima, uma janela clara de cantos arredondados com traço fino escuro, ocupando quase o card todo dentro da margem. No alto da janela, a barra: três bolinhas pequenas à esquerda e um fio que separa a barra do conteúdo. Dentro, o título e a lista, a uns 48 px da borda da janela.

```json
{"papel": "meio", "tipo": "lista-no-card", "fundo": {"tipo": "cor", "cor": "acento"},
 "pecas": [
  {"tipo": "forma", "forma": "ret", "x": 108, "y": 160, "l": 864, "a": 960, "cor": "fundo_claro", "contorno": {"cor": "texto_escuro", "esp": 3}, "raio": 24},
  {"tipo": "forma", "forma": "elipse", "x": 144, "y": 196, "l": 22, "a": 22, "contorno": {"cor": "texto_escuro", "esp": 3}},
  {"tipo": "forma", "forma": "elipse", "x": 180, "y": 196, "l": 22, "a": 22, "contorno": {"cor": "texto_escuro", "esp": 3}},
  {"tipo": "forma", "forma": "elipse", "x": 216, "y": 196, "l": 22, "a": 22, "contorno": {"cor": "texto_escuro", "esp": 3}},
  {"tipo": "forma", "forma": "linha", "x": 108, "y": 252, "l": 864, "a": 0, "contorno": {"cor": "texto_escuro", "esp": 3}},
  {"tipo": "texto", "x": 156, "y": 300, "l": 768, "tam": 96, "papel": "titulo", "entrelinha": 0.92, "trechos": [{"t": "O que vai na\nmala da feira", "voz": "grita", "cor": "texto_escuro"}]},
  {"tipo": "texto", "x": 156, "y": 560, "l": 768, "tam": 48, "papel": "corpo", "entrelinha": 1.75, "trechos": [{"t": "1. ", "voz": "grita", "cor": "texto_escuro"}, {"t": "Toalha de linho pra forrar a mesa\n", "voz": "conversa", "cor": "texto_escuro"}, {"t": "2. ", "voz": "grita", "cor": "texto_escuro"}, {"t": "Os potes já com etiqueta\n", "voz": "conversa", "cor": "texto_escuro"}, {"t": "3. ", "voz": "grita", "cor": "texto_escuro"}, {"t": "Troco em moeda, sempre\n", "voz": "conversa", "cor": "texto_escuro"}, {"t": "4. ", "voz": "grita", "cor": "texto_escuro"}, {"t": "Uma placa com o preço grande\n", "voz": "conversa", "cor": "texto_escuro"}, {"t": "5. ", "voz": "grita", "cor": "texto_escuro"}, {"t": "Amostra pra quem passa", "voz": "conversa", "cor": "texto_escuro"}]}
 ]}
```

**Texto:** título de 72 a 90, em duas linhas; os itens de 44 a 52, um por linha, com o número na voz que grita e o resto na que conversa. Entrelinha de 1,6 pra cima: a lista respira dentro da janela.

**Foto:** não precisa. Se tiver, uma foto pequena dentro da janela, ao lado dos itens (coluna de uns 40%), ou um print no lugar da lista.

**O que varia:** a barra em cor da marca (uma `ret` cheia no alto, antes do fio); a janela menor, deixando a cor do fundo aparecer embaixo com uma frase solta; duas janelas sobrepostas e levemente giradas pra "o que vai onde" (uma por lugar); a janela com "×  −  +" escrito em `detalhe` no lugar das bolinhas.

**Erro comum:** janela em todo card (é um momento, não a moldura do carrossel); traço grosso; itens longos que quebram em duas linhas e bagunçam a lista; texto encostando na borda da janela.

**Quanto cabe:** de 3 a 6 itens de até 7 palavras.

## citacao-com-avatar

**Quando:** variação de `prova` (grave esse `tipo`): um depoimento, uma fala de cliente, de especialista ou de quem viveu a história, que precisa ter dono. A citação é o card. Só quando a pessoa deu a fala e existe foto dela (ou um avatar que ela usa). Depoimento que chegou por mensagem entra como o print de verdade (receita `prova`), não redigitado aqui.

**Montagem:** fundo claro. Uma caixa de cor da marca, de cantos arredondados e traço fino, com uma sombra dura (a mesma caixa, escura, deslocada uns 16 px pra baixo e pra direita, antes dela na lista). A foto da pessoa, redonda, pisa metade pra fora da borda de cima da caixa, no centro. A fala vai centralizada dentro da caixa; o nome, numa pílula escura presa na borda de baixo. Uma linha de contexto embaixo, fora da caixa.

```json
{"papel": "meio", "tipo": "prova", "fundo": {"tipo": "cor", "cor": "fundo_claro"},
 "pecas": [
  {"tipo": "forma", "forma": "ret", "x": 148, "y": 356, "l": 816, "a": 560, "cor": "texto_escuro", "raio": 28},
  {"tipo": "forma", "forma": "ret", "x": 132, "y": 340, "l": 816, "a": 560, "cor": "acento", "contorno": {"cor": "texto_escuro", "esp": 3}, "raio": 28},
  {"tipo": "foto", "x": 442, "y": 240, "l": 196, "a": 196, "raio": 98, "arquivo": "fotos/cliente.jpg", "enq": {"x": 0.5, "y": 0.35, "zoom": 1.4}},
  {"tipo": "texto", "x": 188, "y": 490, "l": 704, "tam": 64, "papel": "titulo", "alinhamento": "centro", "entrelinha": 1.15, "trechos": [{"t": "“Eu achava que era o preço. ", "voz": "conversa", "cor": "texto_escuro"}, {"t": "Era a foto do pão", "voz": "conversa", "peso": 700, "cor": "texto_escuro"}, {"t": " que ninguém via.”", "voz": "conversa", "cor": "texto_escuro"}]},
  {"tipo": "tarja", "x": 540, "y": 874, "ancora": "centro", "cor": "texto_escuro", "raio": 40, "pad": {"x": 28, "y": 12}, "texto": {"tam": 30, "papel": "detalhe", "caixa": "alta", "espaco_letras": 0.08, "trechos": [{"t": "Rita, padaria de bairro", "voz": "conversa", "cor": "texto_claro"}]}},
  {"tipo": "texto", "x": 108, "y": 1000, "l": 864, "tam": 44, "papel": "corpo", "alinhamento": "centro", "entrelinha": 1.3, "trechos": [{"t": "Três meses depois, a fornada da manhã acaba antes das nove.", "voz": "conversa", "cor": "texto_escuro"}]}
 ]}
```

**Texto:** a fala de 56 a 68, centralizada, com o pedaço que importa em negrito (não em outra cor: a caixa já é a cor); o nome de 26 a 32 em caixa alta, aberto; o contexto de 38 a 42.

**Foto:** o rosto da pessoa, recortado em círculo pelo `raio` (metade do lado), com o `enq` e o `zoom` no rosto. Sem rosto, sem esta forma: a citação vira `frase-de-efeito` com o nome embaixo.

**O que varia:** a caixa com traço pontilhado em vez de sombra; duas falas curtas, em duas caixas menores, desencontradas; a foto num canto da caixa em vez do centro; a fala sem caixa, grande, com aspas gigantes da cor de acento.

**Erro comum:** fala longa (passou de 30 palavras, é um parágrafo, não uma citação); foto sem rosto ou pequena demais pra reconhecer; sombra macia e borrada, que tira o ar de recorte; nome inventado ou fala que a pessoa não disse.

**Quanto cabe:** fala de 8 a 25 palavras e uma linha de contexto.

## colagem-editorial

**Quando:** não é a forma de um card, é uma **linguagem pro carrossel inteiro**, de revista-colagem: papel claro, fotos em grupo, objetos pequenos do assunto, etiquetas e marca-texto. Use quando a marca pede esse jeito (`observacoes` ou ficha de estilo) ou o conceito é "álbum, revista, fanzine, diário de época". As formas `faixa-de-midias`, `janela-de-programa` e `citacao-com-avatar` são peças dela; aqui está como o carrossel todo se comporta. Grave no card o `tipo` da receita do conteúdo (`prova`, `lista-no-card`…).

**Montagem:**
- **Fundo:** papel claro quadriculado (a textura da marca, como `marca/elementos/papel.jpg`, ou `fundo_claro`) na maioria dos cards. **A cor forte nunca é o fundo chapado de um card de texto**: vem das fotos, do marca-texto e das etiquetas (`conferir A22`). Variação, uma ou duas por carrossel: o card **moldura**, fundo pastel com uma janela clara por cima (`cm editorial janela`: faixa colorida e botões × − +), pra citação, lista e "o que vai onde". A capa pode ser de cor.
- **Traço:** fino, de 2 a 3 px, escuro, às vezes tracejado (moldura de post, caixa de citação). Nada de contorno grosso preto em tudo.
- **Grade:** duas colunas reais (cerca de 48% cada, calha de 40 px). Título no topo, à esquerda ou centralizado. O corpo em **2 blocos que andam em Z** entre as imagens: o bloco A embaixo do título numa coluna, o bloco B mais abaixo na outra.
- **Caixa de texto só em três lugares:** a citação (`cm editorial citacao`: caixa tracejada pastel, avatar redondo, etiqueta com o nome), o destaque de um bloco e a janela-lista. Texto solto no papel é o normal.
- **Objetos:** pequenos (60 a 200 px), de 4 a 8 por card, **nas junções** entre texto e foto (prendendo o canto de uma polaroide, entre o título e a fila de fotos, no canto de um bloco), e cada um ligado ao assunto daquele card (o card do rock leva palheta e MP3; o da fotografia, a câmera). **Proibido objeto aleatório pra preencher vazio**: vazio sem objeto do assunto é respiro.
- **Etiquetas:** pequenas (26 a 30), na fonte mono ou pixel da marca (`voz: "extra"` dentro de tarja), fundo pastel, presas na borda de baixo das fotos, retas ou com o mesmo `rot` da foto em que estão presas (peças que se sobrepõem giram juntas: `conferir E10`).
- **Capa:** letra-adesivo no título (fill colorido + linha escura fina + borda creme + linha escura + sombra: receita em `pecas.md`), uma palavra ou ano em teclas (`cm editorial teclas`), objetos da época em volta e a pessoa recortada no centro, **na foto de hoje** (foto antiga dela na capa só se pedirem).
- **Ritmo:** capa-adesivo → título + texto numa coluna, fotos na outra, pessoas embaixo → título central + fila de 3 + texto central → colagem no topo + título + 2 colunas (texto | citação) → janela-lista no card moldura → título + texto, post-moldura, texto → fecho centralizado com o trio de pessoas.

Os três layouts mais usados (fila de 3, colagem no topo com citação, card moldura de citação) estão prontos em `base/exemplos/colagem-editorial.cards.json`, montados com o `cm editorial`. Um card de miolo, só com peças simples (com o `cm editorial` as polaroides ganham a sombra assada):

```json
{"papel": "meio", "tipo": "prova", "fundo": {"tipo": "cor", "cor": "fundo_claro"},
 "pecas": [
  {"tipo": "texto", "x": 108, "y": 120, "l": 864, "tam": 84, "papel": "titulo", "entrelinha": 0.98, "trechos": [{"t": "A feira virou ", "voz": "grita", "cor": "texto_escuro"}, {"t": "ponto de encontro", "voz": "grita", "cor": "texto_escuro", "marca_texto": "acento", "alcas": true}]},
  {"tipo": "texto", "x": 108, "y": 420, "l": 420, "tam": 34, "papel": "corpo", "entrelinha": 1.3, "trechos": [{"t": "Começou com seis bancas na calçada. ", "voz": "conversa", "cor": "texto_escuro"}, {"t": "Em um ano, eram quarenta.", "voz": "conversa", "peso": 700, "cor": "texto_escuro"}]},
  {"tipo": "forma", "forma": "ret", "x": 584, "y": 420, "l": 360, "a": 414, "rot": -3, "cor": "texto_claro", "contorno": {"cor": "texto_escuro", "esp": 2}, "raio": 3},
  {"tipo": "foto", "x": 612, "y": 448, "l": 304, "a": 300, "rot": -3, "arquivo": "fotos/bancas.jpg"},
  {"tipo": "tarja", "x": 764, "y": 764, "ancora": "centro", "cor": "fundo_claro", "raio": 6, "rot": -3, "pad": {"x": 16, "y": 4}, "texto": {"tam": 28, "papel": "detalhe", "trechos": [{"t": "sábado, 7h", "voz": "conversa", "cor": "texto_escuro"}]}},
  {"tipo": "texto", "x": 108, "y": 900, "l": 460, "tam": 34, "papel": "corpo", "entrelinha": 1.3, "trechos": [{"t": "Hoje a fila começa antes de a primeira banca abrir.", "voz": "conversa", "cor": "texto_escuro"}]}
 ]}
```

**Texto:** título preto, no peso Black, de 76 a 100, entrelinha de 0,95 a 1,0 e letras juntas, com **uma** palavra em marca-texto pastel e alças de seleção (`"marca_texto": "<cor>", "alcas": true` no trecho). Corpo de 32 a 38; ênfase em negrito na frase-chave e, no máximo uma vez por bloco, marca-texto correndo na oração inteira. Etiquetas contam como tarja pro `conferir A2`: três legendas numa fila de 3 é a forma, e o aviso fica.

**Foto:** sempre em grupo, nunca uma pequena sozinha: polaroides sobrepostas e giradas de 2 a 4° (`cm editorial polaroide`; sobrepostas com ângulos diferentes só no grupo que a colagem monta, com `colagem: true`, e a polaroide solta gira junto com a etiqueta dela); moldura de post tracejada (`cm editorial post`); fila de 3 do mesmo tamanho entre título e texto; colagem na banda de cima com fotos e objetos sobrepostos; pessoas recortadas em trio sangrando pela base, em profundidade. **Recorte limpo:** pessoa e objeto rentes, sem borda branca de adesivo e sem o fundo branco quadrado da foto de produto, com sombra suave (`conferir A21`; o objeto sai do `cm recorte objeto`).

**O que varia:** o card moldura no lugar do papel; o título centralizado ou à esquerda; a fila de 3 virar 2 polaroides grandes; a colagem descer pro pé do card, com o título em cima; a capa de cor, com o papel no miolo.

**Erro comum:** fundo rosa ou lima chapado atrás de parágrafo; contorno preto grosso em toda caixa; uma foto pequena solta; objetos do mesmo tamanho espalhados pelos cantos pra "decorar"; objeto que não é de nenhuma frase do card; recorte com borda branca; título no meio do card; marca-texto em três palavras do mesmo título; foto antiga da pessoa na capa sem ela pedir.

**Peça torta:** esta linguagem é das poucas que giram peças, e só porque a marca pede: escreva isso nas `observacoes` dela ("colagem editorial"). Sem o pedido, o `conferir A24` avisa a polaroide girada (no exemplo acima, sem marca, o aviso fica). Girar não é o que deixa orgânico: o orgânico vem da foto e da montagem.

**Quanto cabe:** título de 5 a 12 palavras; dois blocos de corpo de 12 a 30 palavras cada; citação de 8 a 25.
