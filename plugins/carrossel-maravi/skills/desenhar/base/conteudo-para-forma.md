# Do conteúdo pra forma

O layout de um card sai do que a copy traz e da foto que ele tem, não de um molde. Este arquivo tem uma receita por tipo de conteúdo e, antes delas, o que vale pra qualquer card com foto: a escada que decide como a foto entra no card, a foto em janela e o card partido. Use assim:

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

- **Marca com ficha de estilo:** leia Capa, Miolo, Fecho e Ritmo antes desta lista; onde ela diz, ela decide, menos no que o `conferir` barra.
- **Abre e fecha com foto,** e de foto cheia: a capa sempre que existe foto livre pra ela, o fecho quando sobrou uma (receita `fecho`). O miolo é que varia. Foto livre é a que não é o conteúdo de um item: quando cada foto do material é um item da lista (o produto, o print) e a marca tem elemento próprio, a capa é tipográfica, com o elemento dela (receita `capa`), e as fotos ficam inteiras pros itens.
- **Case cada foto com um card, começando pela capa.** Se só uma das fotos tem rosto, ela é a da capa: rosto é o que faz parar de rolar, e gasto no último card ele não trabalha. Ela só fica fora da capa se a pessoa disse com todas as letras pra não usar; recado da marca que proíbe *gerar* ou *inventar* a pessoa não proíbe a foto real que veio no material. O fecho fica então com a foto de atmosfera ou a mais ampla (o lugar, a cena de longe, a figura de costas). Com duas ou mais fotos de rosto, capa e fecho podem ter rosto, de preferência da mesma série. No miolo, cada card fica com a foto que tem a ver com o texto dele; no empate, a que tem mais área calma vai pro card com mais texto. Não repita foto, a não ser que a repetição seja o conceito.
- **Alterne foto cheia e card partido, claro e escuro.** Quando todo card tem foto, o ritmo vem daí: um card de foto cheia, que pesa como escuro, e depois um card partido (a foto numa parte, um painel liso na outra, o texto no painel), que entra como o claro da sequência. Vários cards seguidos de foto cheia com o texto por cima viram uma massa só, por melhor que cada um esteja. Dois cards partidos seguidos trocam de arranjo, e quatro seguidos o `conferir` avisa (A12). Nenhum trecho de três cards seguidos resolvido do mesmo jeito. A exceção de propósito é a série de foto em janela: o fundo liso se repete em todos os cards, e o que gira é o arranjo (seção `foto-em-janela`).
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

**A escada: três formas de pôr a foto no card.** Percorra a escada foto por foto, sem pular degrau, e pare no primeiro que serve. Quem vai direto pro último, porque ele sempre funciona, faz um carrossel de uma forma só. Marca com ficha de estilo: a ficha (`formas`, `onde a foto entra`) desempata quando dois degraus servem e dá o lado e a proporção do painel; não pula degrau:

- **(1) A foto é o conteúdo** (print de tela, capa de livro, produto, antes e depois, documento, obra): ela aparece inteira. Vai em janela (seção `foto-em-janela`: a imagem toda numa caixa com a proporção dela, sobre fundo liso, e o texto fora), ou cheia, com as peças nas bordas, quando o que há pra ler é um rótulo ou uma frase curta. Nunca cortada pra caber num lado, nunca com parágrafo por cima: quem parou no card quer ver a coisa, e o texto é a legenda dela.
- **(2) A foto é cena ou atmosfera e tem uma área calma do tamanho do bloco** (céu, parede, desfoque), **ou uma massa escura:** foto cheia, com o texto ali e o assunto livre. Massa escura conta como área calma pra texto curto e claro (até umas 20 palavras), mesmo com textura: a água funda, a roupa escura, o piso, a cena de noite com luzes. O que se protege é o ponto de interesse da foto (o rosto, o objeto, a ponta que dá sentido à imagem), não a massa: letra clara e grande se lê em cima de escuro com detalhe, e a foto continua inteira. O texto vai centrado sobre a massa escura; se falta contraste, aproxime o enquadramento dela, e película na cor da marca só depois disso e só na marca que trata a foto (regra 18). Foto escura de atmosfera na abertura e no fecho é o caso típico: não parta essa foto, porque inteira ela dá o peso que painel liso nenhum dá. Na área calma de luz média, clara demais pro texto claro e escura demais pro escuro, só falta contraste: outro enquadramento, ou um bloco chapado atrás do texto; película por igual (`trat.escurecer`) só depois, e nunca na marca que não trata a foto. Antes de dizer que a foto não tem onde pôr o texto, mexa no `enq` (zoom e ponto focal empurram o assunto e abrem espaço) e olhe a foto: a análise não lista massa escura com textura entre as áreas calmas.
- **(3) A foto é cena e não tem área calma nem massa escura do tamanho do bloco** (o assunto enche o quadro, claro ou colorido de ponta a ponta: a prateleira cheia, a fachada, a estampa, a mesa posta, o objeto de borda a borda): card partido (seção `card-partido`), com o assunto inteiro numa parte e o texto num painel liso na outra. Uma saída a mais: a foto de cena sem área calma que tem o assunto centrado e inteiro (um objeto que não aguenta corte) pode ir em janela, como a foto que é o conteúdo, porque a parte de um card partido cortaria o objeto. E um ramo, que quem decide é a foto: a de textura, sem rosto e sem assunto (terra, tecido, madeira, água, folhagem fechada), não tem o que proteger, então não parte: fica cheia, com o texto num cartão de leitura por cima (`cartao-sobre-foto`, em `repertorio.md`), no máximo um por carrossel. Foto com rosto ou com um assunto segue a escada: área calma, senão card partido.

**Depois de decidir card a card, olhe o conjunto.** Num carrossel em que todo card tem foto de cena, o esperado é mistura: uns de foto cheia, outros partidos. Saiu tudo partido? Volte às fotos e procure área calma de novo, uma a uma (a análise e a folha de conferência mostram): quase sempre alguma tem um lado vazio ou uma massa escura que ficou sem uso. Saiu tudo cheio, com o texto embaixo? O mesmo, ao contrário: alguma dessas fotos não tem área calma de verdade. Dois cards partidos vizinhos nunca têm o mesmo arranjo, e quatro partidos seguidos o `conferir` avisa (A12).

**Capa e fecho, quando têm foto, são de foto cheia,** e por isso ficam fora da escada. Se a foto da capa não tem área calma nem massa escura, e só aí, entra a legibilidade da regra 18, na ordem dela (outro enquadramento, bloco chapado e, só na marca que trata a foto, película ou degradê), com pouco texto e o bloco no terço oposto ao `rosto`. É o último recurso porque escurecer e degradê salvam o contraste, mas não tiram o texto de cima do assunto: a letra passa a ser lida e a foto deixa de ser vista. No miolo ele não entra: lá, a foto de cena sem área calma parte. E o fecho tem uma saída que a capa não tem: quando a foto que sobrou não tem área calma nem massa escura do tamanho do bloco, o fecho parte (receita `fecho`). A capa não parte, porque é a foto inteira que faz parar quem rola.

O `conferir` mede esse defeito (A10, texto sobre parte movimentada da foto). Ele olha a foto como veio, sem tratamento, então escurecer mais não cala o aviso: o que resolve é levar o bloco pra área calma ou partir o card. Da massa escura ele sabe: onde a foto é escura debaixo do texto, aguenta quase o dobro de variação antes de avisar. Só um título fica com o aviso, e com medida: até 6 palavras e `tam` de 90 pra cima, na capa ou no fecho, depois que você levou o bloco pro trecho mais calmo que a foto tem e viu na folha que ele se lê (vale também pra peça gigante que atravessa a emenda de um card partido). Aí diga o motivo à pessoa em uma linha. Parágrafo nunca se enquadra, e no miolo A10 se resolve.

**Onde o bloco cabe**, na foto cheia (degrau 2, capa e fecho):

- **Meça o bloco.** A receita dá a largura da coluna (`l`) e a escala de `regras.md` dá o tamanho da letra pela quantidade de texto. Cabem mais ou menos `l ÷ (tam × 0,47)` letras por linha em sans de largura normal; serifada larga e fonte de display ficam em 0,52 a 0,56, e fonte condensada abaixo de 0,42 (algarismo é mais largo, uns 0,65; some 12% em caixa alta). A altura é linhas × `tam` × `entrelinha`, e isso é piso: a fonte pode dar até 15% a mais. É estimativa pra escolher o lugar, e ela erra com a fonte: confira sempre no `cm medir`, que devolve a altura real e o `linhas` (veio maior que o número de `\n` + 1? Alguma linha quebrou sozinha).
- **Ache onde ele cabe.** Leve as áreas de `calma` pro card, desconte a margem e fique com a primeira de `nota` 0,5 ou mais em que o bloco cabe inteiro. Abaixo de 0,5 a área não é calma: um título curto e grande ainda aguenta uma de 0,4, texto corrido não, e a foto desce pro degrau 3. A massa escura não aparece em `calma` quando tem textura: quem acha é o seu olho, na foto, e o A10 confirma depois de medir.
- **O alinhamento segue o lado.** Área na esquerda do card: `alinhamento: "esq"` e `x` na margem. Na direita: `"dir"`, com `x + l` na margem direita. No meio, ou foto simétrica: `"centro"`. Por isso o bloco muda de lugar e de alinhamento de um card pro outro, e é isso que tira a cara de molde.
- **A cor sai da luz da área.** `lum` abaixo de 0,4: texto claro direto. Acima de 0,6: texto escuro direto. No meio, a área é calma mas não dá contraste a nenhuma das duas cores, e o que falta é só contraste: mude o enquadramento até o texto cair num trecho mais escuro ou mais claro, ou baixe os `realces`; se não basta, um bloco chapado; e só então, na marca que trata a foto, uma película por igual (`trat.escurecer` de 0,3 a 0,5, na cor que a marca usa). Foto escura em que a pessoa some pede `sombras` antes de qualquer texto (seção "Ajuste de cor da foto" de `regras.md`).
- **Letra grande em coluna estreita.** Card com foto e até 30 palavras leva corpo de 44 pra cima, numa coluna de 40% a 65% do card (num painel de card partido, a largura do painel menos as margens), com quebra à mão a cada duas a quatro palavras. O defeito a evitar é o contrário: linha larga com letra pequena, que deita o texto no pé da foto como uma legenda.
- **Quebre as linhas à mão desde a primeira versão** (`\n`), no sentido da frase (regra 9). Texto deixado pra quebrar sozinho dá sempre os mesmos dois defeitos: artigo ou preposição pendurado no fim de uma linha, e última linha de uma palavra só. O `linhas` do `cm medir` mostra se a caixa ainda quebrou alguma por conta própria.
- **Zona proibida.** A caixa do `rosto` com 6% de folga pra cada lado (é o que o E1 confere) e o objeto principal da foto: o prato, o produto, o detalhe que o texto comenta. O objeto o código não conhece; confira na prévia.

**Vale em todo exemplo deste arquivo:**

- Os tamanhos de cada exemplo são os da faixa de palavras dele na escala de `regras.md` ("Medidas de partida"). Seu card tem mais texto que o exemplo? Desça pra faixa seguinte. Tem menos? Suba. E confira com `cm medir`: em card sem foto, o texto ocupa de metade a dois terços da altura.
- Diga a `cor` de cada trecho. Sem ela o texto sai em `texto_escuro` e some em foto ou fundo escuro.
- Texto com `papel: "titulo"` recebe a caixa da marca sozinho (`titulo_caixa`). Escreva como veio na copy.
- O corpo vai liso, sem negrito, em todo card que já tem título, letra ou número gigante, ou tarja (regra 6).
- A ordem das peças é a camada: a primeira fica mais ao fundo.
- Ou sangra ou respeita a margem (regra 14). Texto e tarja ficam entre y 108 e y 1242, e terminam em y 1181 ou antes quando a assinatura está no pé. Painel, foto, janela e elemento ou tocam a borda do card (ou passam dela) ou começam na margem: o que para no meio do caminho o `conferir` barra (E7).
- Alinha de vez ou desencontra de vez (regra 14): dois blocos do mesmo card começam no mesmo x (ou terminam, ou se centram no mesmo eixo), ou ficam a 24 px ou mais um do outro; de 3 a 23 px o `conferir` barra (E8). Painel com texto dentro tem a mesma folga dos dois lados e em cima e embaixo (E9). E nada girado sem pedido (E10, A24).
- Deixe o `a` do texto de fora; `cm medir` grava a altura real. Use essa altura pra colar uma peça na outra.
- Na `tarja`, o `x` é a borda esquerda. Pra alinhar pela direita ou pelo centro, use `"ancora": "dir"` (o `x` vira a borda direita: 972 encosta na margem) ou `"centro"`, sem medir a largura dela. Frase de apoio em tarja tem de 55% a 65% do tamanho do título do card.
- Foto que não pode ser cortada (print, planta, produto) vai numa caixa com a mesma proporção da imagem (seção `foto-em-janela`).
- No `trat` de uma foto, escreva só o que muda. O que fica de fora vale o padrão: a foto como veio.
- Película e degradê vêm depois do enquadramento e do bloco chapado, e nunca na marca que não trata a foto (regra 18). Saem pretos se o `trat` não disser a cor. Marca que escurece com a cor dela leva `"cor": "fundo_escuro"`, e o degradê parte da borda em que o texto está (`degrade_de`). É a regra 18.
- Os exemplos usam a marca padrão (título em caixa normal, cantos retos). Só a capa e o fecho mostram a assinatura; se a marca tem uma, ela entra em todos os cards (regra 20).
- Todos os campos de card, fundo e peça, com os valores que aceitam e o padrão de cada um, estão em `pecas.md`.

## foto-em-janela

**Quando:** é o degrau 1 da escada: a foto é o conteúdo do card (o print, o produto, a capa do livro, a tela, a peça pronta) e tem que aparecer inteira. Serve pra série em que cada item é uma coisa pra ver (uma curadoria, uma lista de produtos, exemplos comentados) e pra qualquer card em que cortar a foto ou escrever em cima dela estraga o que ela mostra. `foto-em-janela` não é um `tipo`: o card continua com o `tipo` da receita do conteúdo dele (`lista`, `prova`, `tecnico`…).

**Peças:** um fundo liso, a foto inteira dentro de uma janela (uma peça `foto` numa caixa com a proporção da imagem) e o texto fora dela. Não é card partido: a janela não encosta em borda nenhuma e a foto não é cortada. Três cards da mesma série, com o mesmo fundo e o mesmo conjunto de texto, cada um num arranjo: janela de um lado e coluna de texto do outro; duas janelas em cima e texto embaixo; texto em cima e janela embaixo.

```json
{"papel": "meio", "tipo": "lista", "fundo": {"tipo": "cor", "cor": "fundo_claro"},
 "pecas": [
  {"tipo": "foto", "x": 108, "y": 267, "l": 459, "a": 816, "arquivo": "fotos/regador.jpg"},
  {"tipo": "texto", "x": 612, "y": 267, "l": 360, "tam": 68, "papel": "titulo", "entrelinha": 1.05, "trechos": [{"t": "Regador\nde bico\nfino", "voz": "grita", "cor": "acento"}]},
  {"tipo": "texto", "x": 612, "y": 498, "l": 360, "tam": 42, "papel": "corpo", "entrelinha": 1.3, "trechos": [{"t": "A água cai\nna terra,\ne não na folha.\nFolha molhada\ntodo dia mancha,\ne o bico fino\ndeixa você regar\ndevagar, até\nescorrer pelo\nfuro do vaso.", "voz": "conversa", "cor": "texto_escuro"}]}
 ]}
```

```json
{"papel": "meio", "tipo": "lista", "fundo": {"tipo": "cor", "cor": "fundo_claro"},
 "pecas": [
  {"tipo": "foto", "x": 108, "y": 160, "l": 416, "a": 555, "arquivo": "fotos/vaso-pequeno.jpg"},
  {"tipo": "foto", "x": 556, "y": 160, "l": 416, "a": 555, "arquivo": "fotos/vaso-grande.jpg"},
  {"tipo": "texto", "x": 108, "y": 780, "l": 720, "tam": 68, "papel": "titulo", "entrelinha": 1.05, "trechos": [{"t": "Vaso de barro,\nem dois tamanhos", "voz": "grita", "cor": "acento"}]},
  {"tipo": "texto", "x": 108, "y": 937, "l": 720, "tam": 42, "papel": "corpo", "entrelinha": 1.3, "trechos": [{"t": "O barro deixa a raiz respirar\ne seca mais rápido que o plástico.\nPra quem rega demais,\né o vaso que perdoa.", "voz": "conversa", "cor": "texto_escuro"}]}
 ]}
```

```json
{"papel": "meio", "tipo": "lista", "fundo": {"tipo": "cor", "cor": "fundo_claro"},
 "pecas": [
  {"tipo": "texto", "x": 108, "y": 190, "l": 720, "tam": 68, "papel": "titulo", "entrelinha": 1.05, "trechos": [{"t": "Terra já adubada", "voz": "grita", "cor": "acento"}]},
  {"tipo": "texto", "x": 108, "y": 275, "l": 720, "tam": 42, "papel": "corpo", "entrelinha": 1.3, "trechos": [{"t": "Substrato pronto,\nleve e que drena.\nTerra de quintal encharca,\ne raiz encharcada apodrece.", "voz": "conversa", "cor": "texto_escuro"}]},
  {"tipo": "foto", "x": 108, "y": 540, "l": 864, "a": 648, "arquivo": "fotos/terra.jpg"}
 ]}
```

- *Fixo:* o fundo liso é o mesmo em todos os cards do miolo: é ele que dá unidade à série, e o `conferir` não reclama do fundo repetido quando o card tem foto (o A5 só olha card sem foto). A foto é uma peça `foto` numa caixa com a proporção exata da imagem (`l ÷ a` da caixa igual ao `l ÷ a` que o `cm fotos` devolveu), então aparece inteira; sem tratamento e sem texto por cima. A janela respeita a margem da marca nos quatro lados (com margem de 108, fica entre x 108 e 972 e entre y 108 e 1242) e não encosta em borda. Os cantos seguem `cantos` da marca: retos é `raio` 0; arredondados, `raio` de 16 a 32. O conjunto de texto é fixo: as mesmas peças, nos mesmos tamanhos e pesos, em todos os cards. Quem define os tamanhos é o card mais cheio, dentro da faixa dele na escala (aqui, o primeiro, com 32 palavras: título 68 e corpo 42); o card com menos texto não cresce, porque é o conjunto igual que faz seis cards parecerem uma série. Se o card mais cheio deixa o corpo abaixo de 40 e os outros com muito branco, a janela cresce antes de o corpo encolher: ao lado de uma coluna ela vai até 48% da largura do card (518 px, com a coluna no mínimo dela), e é ela, não a letra, que ocupa o branco; o corpo só desce de 40 se nem assim o card mais cheio couber. O corpo cola no título: o respiro entre os dois é curto, em torno de um terço do tamanho do corpo (14 px pra corpo de 42).
- *Posição:* o que gira de um card pro outro é o arranjo e o lado, nunca o conjunto. Pontos de partida, pra margem de 108:

  | arranjo | janela (`x, y, l, a`) | coluna de texto |
  |---|---|---|
  | janela à esquerda, coluna à direita | 108, 267, 459, 816 (foto 9:16) | `x` 612, `l` 360 |
  | coluna à esquerda, janela à direita | 513, 267, 459, 816 (foto 9:16) | `x` 108, `l` 360 |
  | janela 4:5 de um lado, coluna do outro | 108, 388, 460, 575 (foto 4:5), ou com `x` 512 do outro lado | a mesma coluna de 360, centrada na altura da janela |
  | duas janelas em cima, texto embaixo | 108, 160 e 556, 160, com 416 × 555 cada (fotos 3:4) | `x` 108, `l` de 640 a 760, `y` a partir de 780 |
  | duas janelas 9:16 em cima, texto embaixo | 108, 108 e 556, 108, com 416 × 740 cada (fotos 9:16) | `x` 108, `l` de 640 a 760, `y` a partir de 890: cabem o título e até quatro linhas de corpo (três, com a assinatura no pé) |
  | texto em cima, janela embaixo | 108, 540, 864, 648 (foto 4:3), ou duas lado a lado | `x` 108, `l` de 640 a 760, `y` a partir de 190 |
  | texto em cima, janela 4:5 embaixo | 108, 520, 578, 722 (foto 4:5) | `x` 108, `l` de 640 a 760, `y` a partir de 190 |

  A caixa sai da proporção da foto: fixe a largura (ou a altura) que o arranjo dá e calcule a outra medida. Ao lado da janela, a coluna tem de 320 a 380 de largura (a tabela dá 360, com folga pra linha mais comprida não encostar no limite), com quebra à mão a cada duas a quatro palavras; ao lado de uma janela vertical (9:16) o corpo pode chegar a 14 linhas, e é assim mesmo: a coluna comprida acompanha a janela comprida. O bloco de texto se alinha ao topo da janela ou se centra na altura dela, como no primeiro exemplo (aí o `y` do título é o `y` da janela mais metade da diferença entre a altura dela e a do bloco, com a altura que o `cm medir` devolveu). Em cima ou embaixo das janelas, o bloco alinha pela borda esquerda delas, a uns 50 a 70 px. Nenhum card repete o arranjo do vizinho: alterne o lado da janela, intercale um card de duas janelas, e deixe a altura da janela subir e descer um pouco de um card pro outro, que é a foto de cada um mandando.
- *Marca:* `seco`: como nos exemplos, sem moldura nem sombra na janela; o título do item vai em `acento`, e é o único destaque do card. Acento claro em fundo claro, em letra grande, é identidade e não defeito: de 60 pra cima o E3 aceita contraste de 2,0. De 48 a 59 ele pede 3,0 e, abaixo de 48, 4,5: aí o título vai em `texto_escuro`. `medio`: um fio fino embaixo do título, ou o rótulo do item numa tarja pequena. `enfeitado`: a janela pode inclinar 2 ou 3 graus, ganhar a moldura da marca por cima (variação do item enfeitado, em `lista-em-serie`) ou um elemento dela mordendo um canto. Com `titulo_caixa: "alta"`, o título desce pra 60 a 62, pra palavra caber na coluna de 360 sem sair do tamanho em que o acento vale (o `estoura` do `cm medir` confirma). A assinatura em dois cantos (regra 20) combina com esta forma: fica no pé, embaixo da janela e do texto.

**Variações:**

- **Série inteira em janela:** seis cards seguidos nesta forma funcionam, desde que nenhum repita o arranjo do vizinho. Grave `tipo: "lista"` em todos e mantenha o fundo.
- **Foto que não é vertical** (print de computador, foto deitada do produto): a janela larga vai em cima ou embaixo do texto, nunca espremida ao lado dele.
- **Uma imagem só e pouca legenda:** são as receitas `prova` (o print com um comentário) e `tecnico` (a imagem com a medida embaixo), que são esta forma com um conjunto próprio.
- **Capa e fecho da série:** não são em janela. A capa é de foto cheia, e o fecho segue a receita dele (numa marca seca sem foto de sobra, só a chamada).
- **Título que morde a janela:** janela em pé estreita (`x` 163, `y` 300, `l` 420, `a` 747) sobre fundo de cor, e o título (de 90 a 110) começando sobre a foto e saindo pro fundo, num trecho calmo dela. Uma sobreposição só; em marca `seco` não morde.

**Quanto cabe:** 12 a 45 palavras por card. Ao lado de uma janela vertical (9:16), até umas 45 palavras, com o corpo em até 14 linhas; ao lado de uma janela 4:5, até umas 30. Mais que isso, o texto vai em cima ou embaixo dela, em coluna larga.

**Esquema:** [esquemas/foto-em-janela.svg](esquemas/foto-em-janela.svg)

## card-partido

**Quando:** é o degrau 3 da escada: a foto de cena sem área calma do tamanho do bloco, com o assunto enchendo o quadro. É também a outra metade do ritmo: num carrossel em que todo card tem foto, ele alterna com a foto cheia, e por isso não é a forma de todos os cards. Quatro seguidos o `conferir` avisa (A12); bem antes disso, volte à escada e procure área calma. Vale pra qualquer tipo de conteúdo. `card-partido` não é um `tipo`: o card continua com o `tipo` da receita do conteúdo dele (`lista`, `personagem-e-fato`, `historia`…), e é dela que saem as peças de texto.

**Peças:** a foto numa parte do card, um painel liso de cor na outra, e o texto inteiro no painel. Nenhum texto sobre a foto, nem a assinatura, e por isso nenhum tratamento nela. Dois exemplos: painel claro à esquerda, e faixa escura em cima com a foto embaixo.

```json
{"papel": "meio", "tipo": "personagem-e-fato", "fundo": {"tipo": "cor", "cor": "fundo_claro"},
 "pecas": [
  {"tipo": "foto", "x": 540, "y": 0, "l": 540, "a": 1350, "arquivo": "fotos/folhagem.jpg", "enq": {"x": 0.5, "y": 0.5, "zoom": 1}},
  {"tipo": "forma", "forma": "ret", "x": 0, "y": 0, "l": 540, "a": 1350, "cor": "fundo_claro"},
  {"tipo": "texto", "x": 108, "y": 420, "l": 378, "tam": 72, "papel": "titulo", "entrelinha": 1.05, "trechos": [{"t": "A jiboia\nnão pede\nmuito.", "voz": "grita", "cor": "texto_escuro"}]},
  {"tipo": "texto", "x": 108, "y": 680, "l": 378, "tam": 46, "papel": "corpo", "entrelinha": 1.3, "trechos": [{"t": "Ela só quer o que\ntinha na mata:\nsombra, ar úmido\ne terra que nunca\nseca de vez.", "voz": "conversa", "cor": "texto_escuro"}]}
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

- *Fixo:* três peças antes do texto, nesta ordem. O `fundo` do card na cor do painel (é por ele que o `conferir` lê a alternância de claro e escuro). A foto como peça `foto`, na caixa da parte dela, nunca como `fundo`: o `enq` enquadra dentro da caixa da peça. O painel como `forma` `ret` cheia, na cor do fundo, cobrindo a outra parte. A emenda é reta e seca: sem fio, sem sombra, sem degradê. O texto do painel segue a escala e a regra da coluna estreita: título e corpo na largura do painel menos as margens, quebrados à mão a cada duas a quatro palavras. A largura mínima do painel sai da palavra mais comprida do título: no tamanho escolhido, ela tem que caber na coluna, que é o painel menos as duas margens (108 do lado de fora e 54 do lado da emenda). A conta: letras × `tam` × 0,55 (0,6 em caixa alta) ≤ coluna. O painel lateral de partida tem de 46% a 54% do card (de 497 a 583 px, com coluna de 335 a 421). No de 540 a coluna tem 378, e cabem 9 letras por linha de título em 72 e umas 17 por linha de corpo em 46 (na fonte da marca padrão; com outra, quem diz é o `estoura` e o `linhas` do `cm medir`). Título com palavra de 10 letras ou mais pede o painel maior ou o título menor (em 68 cabem 10), nunca a palavra estourando a coluna: o A18 avisa quando estoura. E 378 é a coluna, não o painel: painel abaixo de 46% não comporta título. Num card partido, quem ocupa o card é a foto mais o bloco: o bloco não precisa encher o painel, e fica bem com um terço a dois terços da altura dele.
- *Posição:* são quatro arranjos, e estes são os pontos de partida de cada um:

  | arranjo | foto (`x, y, l, a`) | painel (`x, y, l, a`) | coluna de texto |
  |---|---|---|---|
  | painel à esquerda | 540, 0, 540, 1350 | 0, 0, 540, 1350 | `x` 108, `l` 378 |
  | painel à direita | 0, 0, 540, 1350 | 540, 0, 540, 1350 | `x` 594, `l` 378 |
  | foto em cima, faixa embaixo | 0, 0, 1080, 740 | 0, 740, 1080, 610 | `x` 108, `l` de 560 a 700, `y` a partir de 800 |
  | foto embaixo, faixa em cima | 0, 600, 1080, 750 | 0, 0, 1080, 600 | `x` 108, `l` de 560 a 700, `y` de 120 a 520 |

  Escolha o arranjo pela foto, depois pelo vizinho. Assunto em pé (uma pessoa, uma garrafa, uma porta) pede painel lateral: a parte da foto é uma caixa alta, de 540 × 1350. Assunto deitado (uma mesa, uma paisagem, um objeto largo) pede faixa: a parte da foto é uma caixa larga. Se a pessoa da foto olha pra um lado, o painel fica do lado pra onde ela olha. E dois cards partidos próximos não repetem o arranjo: troque o lado do painel, ou passe do painel lateral pra faixa. A emenda pode andar: o painel lateral parte de 46% a 54% do card e chega a 60% quando o título tem palavra comprida e a foto aguenta ficar mais estreita (a coluna de texto acompanha).

  **Enquadre a foto na parte dela.** A caixa da foto corta muito: numa foto 4:5, a caixa alta de 540 × 1350 mostra só metade da largura, e a caixa larga de 1080 × 740 mostra pouco mais da metade da altura. Ponha em `enq.x` e `enq.y` o centro do assunto (em fração da foto), pra ele cair no meio da parte, e confira na prévia que ele aparece inteiro, com folga, e que nenhum rosto encosta na emenda. Assunto mais largo que a metade da foto não cabe na caixa alta: use a faixa. `zoom` acima de 1 fecha no assunto quando ele é pequeno na foto.

  O bloco fica centrado na altura do painel lateral, ou alinhado com o assunto da foto (o título na altura do rosto ou do objeto). Na faixa, o bloco começa a uns 60 px da borda de fora e termina a pelo menos 40 px da emenda. A assinatura fica onde está nos outros cards, com o mesmo x, o mesmo y e o mesmo estilo (`conferir E11`): é o arranjo que se escolhe pra ela cair no painel ou num trecho liso da foto, e a assinatura nunca sobre o assunto da foto. Se a posição da marca cai na emenda (`inf_centro` num painel lateral) ou no assunto, troque o arranjo (o painel do outro lado, a faixa) ou o enquadramento; se falta contraste no pé da foto, escureça ali (película ou degradê, na marca que trata foto), sem mover a assinatura.
- *Peça que atravessa a emenda:* uma peça só, e gigante (a letra ou o número de 220 a 280 que carrega o card), pode ficar a cavalo na emenda: a maior parte no painel e de um quarto a um terço da altura dela por cima da foto. Ela costura as duas partes, que sem isso podem parecer dois cards colados, e numa faixa ainda devolve ao título e à frase a altura que ocuparia. Na ordem das peças vem depois da foto e do painel. Com a faixa começando em y 740 e um número de 260 com `entrelinha` 0,9, que na fonte da marca padrão mede 236 de altura, `y` 670 põe 70 px dele sobre a foto, uns 30% da peça. A altura não é a conta de `tam` × `entrelinha`: ela muda com a fonte (a mesma peça passa de 250 numa família mais alta), então faça a conta com o `a` que o `cm medir` devolve. Atravessa só num trecho da borda da foto que não tenha o assunto (nunca um rosto, nunca o objeto), e só essa peça: título e frase ficam inteiros no painel. O `conferir` pode avisar A10 nela, porque mede todo texto que encosta em foto: se na folha a peça se lê inteira, mantenha o aviso e diga o motivo à pessoa em uma linha; se não, deslize a peça ao longo da emenda até um trecho mais calmo, ou recue-a pro painel.
- *Marca:* o painel usa uma cor da paleta: `fundo_claro`, `fundo_escuro` ou, com parcimônia, `acento`. Claro ou escuro quem decide é o ritmo, não a foto: a foto cheia já é o escuro da sequência, então o painel costuma ser o claro. Dois cards partidos vizinhos podem ter o painel da mesma cor, desde que mudem de arranjo. A cor de acento pode trocar conforme o painel, pra manter o contraste (o `conferir` E3 mede): um acento nos painéis claros, o outro (`acento2`) ou o branco nos escuros. Numa série isso não quebra o conjunto, que é feito de peças, tamanhos e pesos. `seco`: painel liso e mais nada, com a palavra ou o número que carrega o card em `acento`. `medio`: uma tarja pequena pode sentar na emenda, com o rótulo do card. `enfeitado`: a emenda pode inclinar (uma `forma` da cor do painel com `rot` de 2 ou 3 graus cobrindo a divisa) e um elemento da marca pode ficar sobre ela. Com `titulo_caixa: "alta"`, o título do painel lateral desce pra 58 a 64, pra caber em 378. Se a marca tem moldura (o traço fixo da marca, em `regras.md`), ela entra por cima da foto e do painel nos cards de painel claro, e o texto recua pra dentro dela.

**Variações:**

- **Muito texto (35 palavras ou mais):** é a receita `dado-denso`, o arranjo de foto em cima e faixa embaixo com título e parágrafo.
- **Série com uma imagem diferente por item:** o conjunto de texto se repete e o arranjo gira a cada card (receita `lista-em-serie`).
- **Pessoa numa metade:** as variações "pessoa de um lado" das receitas que põem o texto sobre cor são este card: o painel lateral leva as peças da receita (as barras da lista, os passos, a pergunta e a resposta), mais estreitas.
- **Painel em `acento`:** um por carrossel, no card que vira a história ou fecha a série, com o texto na cor que tem contraste com ele.
- **Imagem que não aguenta corte nenhum** (print, planta baixa, produto fotografado inteiro): não é card partido, é o degrau 1 da escada. A imagem vai inteira numa caixa com a proporção dela, sobre cor (seção `foto-em-janela`).
- **Emenda em degradê:** com foto escura, na marca que trata a foto (regra 18), a emenda pode não ser um corte seco: a foto passa pro painel escuro num degradê (`trat.degrade` partindo da borda da emenda, na cor do painel), e o texto fica todo no trecho já liso. Na marca que não trata a foto, a emenda é seca.
- **Painel solto:** pra retrato grande em que meio card de painel seria desperdício: uma folha de 420 × 520 colada num canto de baixo (encostada na borda lateral e na base), com o parágrafo, e o título na área calma da foto, do outro lado.

**Quanto cabe:** 10 a 30 palavras num painel lateral; até 50 palavras na faixa (com mais de 35, pela receita `dado-denso`).

**Esquema:** [esquemas/card-partido.svg](esquemas/card-partido.svg)

## capa

**Quando:** é o primeiro card. A copy traz o gancho: uma frase curta que promete, provoca ou pergunta, às vezes com um aparte entre parênteses.

**Peças:** foto no card todo sempre que existe foto livre pra ela, quase sempre com gente, e pouco texto por cima. Uma palavra ou um número do gancho carrega a capa, de 2 a 4 vezes maior que o resto (regras 3 e 4). Se só uma das fotos do carrossel tem rosto, é ela que vem pra cá (regras 3 e 13), a não ser que a pessoa tenha dito com todas as letras pra não usar. Capa com foto de pessoa é a foto cheia e o título, e só: sem cupom, cartão, selo ou objeto inventado por cima, e com no máximo 2 palavras em cor de acento (quando a marca pinta a capa: regra 21).

```json
{"papel": "capa", "tipo": "capa",
 "fundo": {"tipo": "foto", "arquivo": "fotos/capa.jpg", "enq": {"x": 0.5, "y": 0.4, "zoom": 1}, "trat": {"escurecer": 0.2, "degrade": 0, "desfoque": 0}},
 "pecas": [
  {"tipo": "texto", "x": 108, "y": 150, "l": 620, "tam": 54, "papel": "corpo", "trechos": [{"t": "5 erros que estão", "voz": "conversa", "cor": "texto_claro"}]},
  {"tipo": "texto", "x": 108, "y": 216, "l": 864, "tam": 160, "papel": "titulo", "entrelinha": 0.95, "trechos": [{"t": "matando", "voz": "grita", "cor": "texto_claro"}]},
  {"tipo": "texto", "x": 372, "y": 870, "l": 600, "tam": 160, "papel": "titulo", "entrelinha": 0.95, "alinhamento": "dir", "trechos": [{"t": "a sua\njiboia", "voz": "grita", "cor": "texto_claro"}]},
  {"tipo": "texto", "x": 108, "y": 1245, "l": 400, "tam": 22, "papel": "assinatura", "caixa": "alta", "espaco_letras": 0.08, "trechos": [{"t": "@suamarca", "voz": "conversa", "cor": "texto_claro"}]}
 ]}
```

- *Fixo:* a foto é o `fundo`; são duas escalas de texto (apoio de 46 a 62, palavra-chave de 110 a 200; um número sozinho pode passar de 260); a variação em dois blocos usa três, o teto da regra 7. A palavra-chave é a que faz a pessoa parar de rolar, não a primeira da frase. O apoio é letra pequena e não aguenta parte movimentada (a exceção do A10 é só pra título de 90 pra cima): em foto sem área calma, ou ele sobe pro bloco do título no tamanho da exceção (de 90 pra cima, com o bloco inteiro em até 6 palavras), ou vai pra área calma que existir, mesmo longe do título.
- *Posição:* o título mora em cima ou embaixo, quase nunca no meio. Em foto de pessoa com espaço acima e abaixo dela, comece pela variação em dois blocos (abaixo). Leve o `rosto` pro card: rosto na parte de cima (centro antes de 45% da altura), bloco no terço de baixo (de y 780 pra baixo, terminando 64 px antes da assinatura); rosto embaixo, bloco no terço de cima (y de 140 a 450). Se o gancho tem duas partes e a `calma` tem área em cima e embaixo, parta o título em dois blocos na diagonal, contornando o rosto, como no exemplo: em cima à esquerda, embaixo à direita. A capa fica fora da escada, porque é sempre de foto cheia: se a foto não tem área calma, entra o modo de legibilidade da marca, com o título inteiro no terço oposto ao rosto.
- *Marca:* com ficha de estilo, o tamanho da palavra que carrega vem do campo `o que carrega`. Com `titulo_caixa: "alta"` a letra alarga: palavra-chave de 90 a 135 e entrelinha de 0,9 a 1,0. `seco`: sem forma nenhuma; sobre a foto o título vai numa cor só (a clara) e no mesmo peso, e o destaque é o tamanho, porque uma segunda cor ali disputa com a imagem; palavra em `acento` só em dois casos: quando a marca diz que faz isso (cor de acento na capa é escolha de marca, não padrão: vem no campo `acento na capa` da ficha, no `estilo.md`, ou nas `observacoes` dela), ou quando o conceito do carrossel é justamente aquela palavra ou letra e ela volta em `acento` nos cards seguintes. `medio`: as palavras de ligação podem ir numa tarja de cantos retos, ou a palavra-chave vai em `acento` (uma das duas coisas). `enfeitado`: tarja inclinada de 3 a 6 graus, selo curto acima do título, palavra-chave em cor; e, se a marca tem um elemento com variações, ele abre aqui (`conceitos.md`). A moldura dos cards claros (traço fixo da marca) não entra na capa de foto, a menos que a marca diga.

**Variações:**

- **Pessoa de um lado da foto:** o texto todo vira uma coluna no lado oposto (`l` de 430 a 520), alinhada pra borda de fora (`"dir"` se a coluna está à direita), e pode ocupar a altura inteira, porque o rosto não está ali.
- **Título em dois blocos, contornando a pessoa:** é a primeira opção pra foto de pessoa com espaço acima e abaixo dela (a cabeça no terço do meio, área livre no alto e no pé). A linha que carrega vai enorme no alto (de 150 a 180), de margem a margem, e pode passar atrás da cabeça, com um `recorte` logo depois dela na lista. O resto do título vai embaixo, do lado oposto (de 110 a 130), e o complemento, menor (de 60 a 72, em duas linhas), cola nele, alinhado pela mesma borda. Tudo na mesma voz, no mesmo peso e na mesma cor: aqui quem hierarquiza é só o tamanho, e são três tamanhos, o teto. Foto que já é escura leva película de no máximo 0,2, ou nenhuma: escurecer mais apaga a pessoa, que é quem faz parar de rolar. Os dois blocos de baixo ficam fora do rosto, porque o E1 só perdoa o texto que está embaixo do `recorte`.

```json
{"papel": "capa", "tipo": "capa",
 "fundo": {"tipo": "foto", "arquivo": "fotos/retrato.jpg", "enq": {"x": 0.5, "y": 0.45, "zoom": 1}},
 "pecas": [
  {"tipo": "texto", "x": 108, "y": 110, "l": 864, "tam": 170, "papel": "titulo", "entrelinha": 0.95, "trechos": [{"t": "Dez anos", "voz": "grita", "cor": "texto_claro"}]},
  {"tipo": "recorte", "x": 0, "y": 0, "l": 1080, "a": 1350, "arquivo": "fotos/retrato.jpg", "enq": {"x": 0.5, "y": 0.45, "zoom": 1}},
  {"tipo": "texto", "x": 312, "y": 880, "l": 660, "tam": 124, "papel": "titulo", "entrelinha": 0.95, "alinhamento": "dir", "trechos": [{"t": "de ateliê", "voz": "grita", "cor": "texto_claro"}]},
  {"tipo": "texto", "x": 312, "y": 1010, "l": 660, "tam": 68, "papel": "titulo", "entrelinha": 1.05, "alinhamento": "dir", "trechos": [{"t": "e o que ninguém\nme contou", "voz": "grita", "cor": "texto_claro"}]},
  {"tipo": "texto", "x": 108, "y": 1245, "l": 400, "tam": 22, "papel": "assinatura", "caixa": "alta", "espaco_letras": 0.08, "trechos": [{"t": "@suamarca", "voz": "conversa", "cor": "texto_claro"}]}
 ]}
```

- **Palavra atrás da pessoa:** a palavra-chave gigante passa por trás da cabeça ou do ombro. Depois do texto entra uma peça `recorte` com o mesmo `arquivo` e o mesmo `enq` do fundo, em `x 0, y 0, l 1080, a 1350`. Só vale quando a pessoa cobre menos de um terço das letras e a palavra continua legível. Só use em foto que a análise diz que tem `pessoa`. O motor gera o recorte sozinho na primeira vez que desenha o card, e o recorte sai igual à foto de origem (a primeira peça `foto` do card com o mesmo `arquivo`; se não há, o `fundo` de foto): mesmos ajustes de cor, mesmo `desfoque`, mesmo `escurecer` e mesmo `degrade`, cortados no contorno da pessoa. Por mais escura que a foto esteja, a pessoa casa com o fundo, e a palavra parece mesmo passar por trás dela. Se a foto não tem pessoa, o desenho para com um erro que diz a foto e o card: tire a peça `recorte` e fique com outra variação. Se a foto for trocada por outra com o mesmo nome, o recorte antigo continua lá. O arquivo dele leva o nome inteiro da foto, com a extensão: pra `fotos/capa.jpg` é `fotos/.analise/capa.jpg.recorte.png`. Apague esse arquivo e desenhe de novo. O E1 não acusa texto que está embaixo de um `recorte`.
- **Número gigante:** quando o gancho começa por número ("5 erros", "3 sinais"), o número vai sozinho de 260 a 390 e o resto do título, de 68 a 105, encosta nele.
- **Foto sem pessoa** (objeto, ambiente): título na melhor área calma; a zona proibida é o objeto.
- **Tipográfica, com o elemento da marca:** quando não há foto livre (cada foto do material é o conteúdo de um item) e a marca tem elemento próprio. O fundo é a textura da marca (um `fundo` de foto com o arquivo de `marca/elementos/`; sem textura, uma cor da paleta), o título vai empilhado no centro, em 3 a 5 linhas curtas, e as variações do elemento se espalham pelas bordas, grandes, sangrando pra fora do card de verdade: a caixa do `desenho` passa da borda e o que sobra é cortado (elemento parado a 20 ou 60 px da borda, sem tocar, parece erro). O título empilhado varia o tamanho das palavras: as pequenas de ligação ficam em 40% a 45% das grandes (cada tamanho é uma peça), e o número ou a palavra-chave pode ir na segunda cor. O aparte da copy (o parêntese, o subtítulo) vai solto, ao lado ou abaixo do título, na segunda voz e na segunda cor, sem tarja: tarja ali disputaria com o título, que é quem manda. Ao espalhar os elementos, reserve o lugar da assinatura: o canto dela fica livre, porque ela não sai do lugar por causa de enfeite (regra 20). O A6 não avisa, porque capa com o elemento da marca é capa pensada.

```json
{"papel": "capa", "tipo": "capa", "fundo": {"tipo": "foto", "arquivo": "marca/elementos/textura.png"},
 "pecas": [
  {"tipo": "desenho", "x": -90, "y": -70, "l": 400, "a": 520, "arquivo": "marca/elementos/mascote-1.png"},
  {"tipo": "desenho", "x": 800, "y": -60, "l": 330, "a": 430, "arquivo": "marca/elementos/mascote-2.png"},
  {"tipo": "desenho", "x": -80, "y": 870, "l": 280, "a": 360, "arquivo": "marca/elementos/mascote-3.png"},
  {"tipo": "desenho", "x": 770, "y": 900, "l": 400, "a": 520, "arquivo": "marca/elementos/mascote-4.png"},
  {"tipo": "texto", "x": 108, "y": 480, "l": 864, "tam": 144, "papel": "titulo", "entrelinha": 0.98, "alinhamento": "centro", "trechos": [{"t": "Um pão", "voz": "grita", "cor": "texto_escuro"}]},
  {"tipo": "texto", "x": 108, "y": 628, "l": 864, "tam": 62, "papel": "titulo", "entrelinha": 1.0, "alinhamento": "centro", "trechos": [{"t": "pra cada", "voz": "grita", "cor": "texto_escuro"}]},
  {"tipo": "texto", "x": 108, "y": 698, "l": 864, "tam": 144, "papel": "titulo", "entrelinha": 0.98, "alinhamento": "centro", "trechos": [{"t": "hora do dia", "voz": "grita", "cor": "texto_escuro"}]},
  {"tipo": "texto", "x": 108, "y": 1245, "l": 400, "tam": 22, "papel": "assinatura", "caixa": "alta", "espaco_letras": 0.08, "trechos": [{"t": "@suamarca", "voz": "conversa", "cor": "texto_escuro"}]}
 ]}
```

- **Sem foto nenhuma:** capa de tipografia em fundo de cor. Título centralizado em 3 a 6 linhas curtas (2 ou 3 palavras por linha), de 114 a 170, com o centro do bloco no meio do card e um destaque que manda. O `conferir` avisa (A6): mantenha e conte pra pessoa que uma foto ali prenderia mais.
- **Pessoa recortada sobre cor:** exceção escrita, usada bem menos que a foto cheia: só quando o fundo da melhor foto da pessoa não serve (bagunça, cor fora da paleta) ou na marca `enfeitado` que trabalha com colagem. Fundo de cor, título em escada no alto e a peça `recorte` grande saindo pela base (`pessoa-recortada-sobre-cor`, em `repertorio.md`). O A6 não avisa: o `recorte` conta como foto.
- **Escada de palavras:** gancho de 4 a 6 palavras, uma ou duas por linha, de 110 a 140, cada linha de 100 a 140 px mais à direita e uns 190 abaixo da anterior, passando ao lado do rosto: a diagonal de dois blocos levada a quatro ou cinco degraus. Nenhum degrau em cima do rosto.
- **Duas colunas com o rosto no vão:** foto simétrica com a pessoa no centro: metade do título à esquerda (`x` 108, `l` 300) e metade à direita (`x` 672, `l` 300, `"dir"`), na mesma altura, de 100 a 130.
- **Mais formas de capa em `repertorio.md`:** a palavra que sangra pela base, o título empilhado com a etiqueta que pisa nele e uma tarja por linha (pra foto sem área calma).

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
  {"tipo": "texto", "x": 108, "y": 620, "l": 440, "tam": 44, "papel": "corpo", "entrelinha": 1.3, "trechos": [{"t": "Hoje são três fornos,\nduas turmas\npor semana e fila\nde espera pra aula\nde sábado.", "voz": "conversa", "cor": "texto_claro"}]},
  {"tipo": "texto", "x": 108, "y": 930, "l": 440, "tam": 30, "papel": "detalhe", "trechos": [{"t": "O forno emprestado\nainda funciona.", "voz": "conversa", "italico": true, "cor": "texto_claro"}]}
 ]}
```

- *Fixo:* um bloco só, os três textos na mesma coluna e no mesmo alinhamento. Com as 30 palavras do exemplo, título de 68 a 72 e corpo de 44 a 46, em linhas de duas a quatro palavras, e fecho de 30; com mais de 30 palavras, título de 60 a 68 e corpo de 38 a 42. O corpo vai liso: quem grita neste card é o título (regra 6).
- *Posição:* pela escada. O exemplo é o degrau 2: a foto é larga, o `enq.x` de 0,6 fica com o pedaço em que a pessoa está à direita, e o bloco é uma coluna (`l` de 420 a 520) na área calma do outro lado, alinhada pra borda de fora e centrada na altura do tronco, sem tratamento nenhum na foto. Meça o bloco (aqui, uns 440 × 700) e procure em `calma` a primeira área em que ele cabe, longe do `rosto`; se a área calma está em cima ou embaixo da pessoa, o bloco deita nela, com `l` de até 700. Sem área desse tamanho é o degrau 3: card partido, com a pessoa inteira numa parte e o bloco no painel.
- *Marca:* `seco` e `medio` ficam como no exemplo. `enfeitado`: o nome do personagem pode virar a peça grande (de 110 a 190, na voz que grita) com a descrição colada embaixo, e a pessoa pode ganhar um `recorte` por cima de uma forma de cor. Com `titulo_caixa: "alta"`, título de 58 a 62.

**Variações:**

- **Sem área calma do tamanho do bloco:** card partido. Pessoa em pé: painel lateral, com o `enq.x` no centro dela. Pessoa sentada, ou cena larga: foto em cima e faixa embaixo.
- **Área calma só em cima ou só embaixo:** o bloco vai nela, com o título começando em y 150 (em cima) ou entre y 740 e 900 (embaixo), e a caixa do rosto livre.
- **Muito texto (35 palavras ou mais):** receita `dado-denso`.
- **Nome que sangra:** card de apresentação: o nome em dois níveis, de 260 a 320, cortado pelo topo e pela esquerda (`sangra: true`), as credenciais em corpo ao lado da segunda linha e o retrato em janela no centro (`palavra-que-sangra`, em `repertorio.md`).

**Quanto cabe:** 20 a 34 palavras sobre a foto ou num painel lateral. Abaixo de 20, a receita `frase-de-efeito` sobre foto resolve melhor.

**Esquema:** [esquemas/personagem-e-fato.svg](esquemas/personagem-e-fato.svg)

## lista-em-serie

**Quando:** a copy é uma lista de itens do mesmo peso (dicas, erros, sinais, produtos, lugares) que ocupa vários cards seguidos. É a lista que atravessa cards; a que cabe inteira num card só, no meio de cards de outros tipos, é `lista-no-card`.

**Peças:** um conjunto de texto só, igual em todos os cards da série: as mesmas peças, na mesma ordem, com os mesmos tamanhos e pesos (só a cor de acento pode trocar com o fundo: linha *Fixo*). No exemplo, o número do item, gigante, o título curto do item e uma frase de explicação. Marca com ficha de estilo: o conjunto é o do campo `série`. De um card pro outro mudam o texto e a foto; a composição se repete ou gira conforme as fotos (linha *Posição*). Quantos itens por card depende do item: se cada um tem foto própria ou pede explicação (mais de umas 12 palavras), é um item por card, como nos exemplos; se os itens são curtos e não têm foto, vão três por card, quatro no máximo (primeira variação). Grave `tipo: "lista"` nesses cards: é assim que o `conferir` sabe que é uma série (o A7 não acusa a repetição e o A8 não conta esses cards).

Dois itens da mesma série, com o mesmo conjunto: o primeiro numa foto que tem área calma (foto cheia), o segundo numa foto sem área calma (card partido).

```json
{"papel": "meio", "tipo": "lista",
 "fundo": {"tipo": "foto", "arquivo": "fotos/fruta.jpg"},
 "pecas": [
  {"tipo": "texto", "x": 108, "y": 120, "l": 378, "tam": 260, "papel": "titulo", "entrelinha": 0.9, "trechos": [{"t": "2", "voz": "grita", "cor": "acento"}]},
  {"tipo": "texto", "x": 108, "y": 372, "l": 520, "tam": 72, "papel": "titulo", "entrelinha": 1.05, "trechos": [{"t": "Troque\no suco pela\n", "voz": "grita", "cor": "texto_claro"}, {"t": "fruta inteira", "voz": "grita", "cor": "acento"}]},
  {"tipo": "texto", "x": 108, "y": 630, "l": 520, "tam": 46, "papel": "corpo", "entrelinha": 1.3, "trechos": [{"t": "A fibra fica, a fome\ndemora a voltar\ne você mastiga, o que\njá ajuda a saciar.", "voz": "conversa", "cor": "texto_claro"}]}
 ]}
```

```json
{"papel": "meio", "tipo": "lista", "fundo": {"tipo": "cor", "cor": "fundo_escuro"},
 "pecas": [
  {"tipo": "foto", "x": 0, "y": 0, "l": 540, "a": 1350, "arquivo": "fotos/cafe-da-manha.jpg", "enq": {"x": 0.5, "y": 0.5, "zoom": 1}},
  {"tipo": "forma", "forma": "ret", "x": 540, "y": 0, "l": 540, "a": 1350, "cor": "fundo_escuro"},
  {"tipo": "texto", "x": 594, "y": 290, "l": 378, "tam": 260, "papel": "titulo", "entrelinha": 0.9, "trechos": [{"t": "3", "voz": "grita", "cor": "acento"}]},
  {"tipo": "texto", "x": 594, "y": 542, "l": 378, "tam": 72, "papel": "titulo", "entrelinha": 1.05, "trechos": [{"t": "Comece\no dia com\n", "voz": "grita", "cor": "texto_claro"}, {"t": "proteína", "voz": "grita", "cor": "acento"}]},
  {"tipo": "texto", "x": 594, "y": 800, "l": 378, "tam": 46, "papel": "corpo", "entrelinha": 1.3, "trechos": [{"t": "Ovo, iogurte\nou queijo cedo\nseguram a fome\naté o almoço.", "voz": "conversa", "cor": "texto_claro"}]}
 ]}
```

- *Fixo:* o conjunto. Quem passa os cards reconhece a série por ele, e não pela posição: por isso nenhuma peça dele muda de tamanho nem de peso de um card pro outro. Os tamanhos são os do card mais cheio; se isso deixa o corpo abaixo de 40 e os outros cards com muito branco, na série em janela a janela cresce antes de o corpo encolher (até 48% da largura do card ao lado de uma coluna: seção `foto-em-janela`). A cor de acento é a única coisa que pode trocar, e só pra manter o contraste: um acento nos fundos claros, o outro (`acento2`) ou o branco nos escuros. A peça que leva o acento é sempre a mesma, então o conjunto continua inteiro. No exemplo: o número de 220 a 280 na voz que grita, o título do item de 68 a 76 e a frase de 44 a 48, pras 24 palavras do card. O número e a palavra-chave do título vão em `acento`, e são juntos o único destaque do card (regra 5); a frase vai lisa, sem negrito (regra 6). A numeração é o número gigante, ou vai dentro do título ("2. Troque o suco"), nunca num canto como "2/5". Quando o título do item já traz a letra ou o número dele ("B de…", "3 em 1"), ele pode se partir em peças: a letra gigante, a preposição pequena ao lado, a palavra em tamanho de título. Repetidas iguais em todos os cards, essas peças são o mesmo conjunto, e a copy continua como veio.
- *Posição:* depende das fotos da série.
  - **As fotos têm o mesmo enquadramento** (o mesmo tipo de foto, com o assunto no mesmo lugar: cinco pratos vistos de cima, cinco retratos na mesma parede): a composição se repete (é assim a série de produto fotografado sempre do mesmo jeito: variação do item enfeitado, abaixo). Compare a `calma` de todas as fotos e fique com a zona que aparece em mais delas. Numa foto em que o `rosto` cai ali, mude o `enq` daquela foto antes de mexer na composição; se nem assim, espelhe o bloco naquele card (mesmo y, lado oposto).
  - **Cada item tem uma imagem com composição própria** (um objeto aqui, um cenário ali, uma textura que enche o quadro): a composição gira a cada card, obedecendo à foto. Passe cada foto pela escada: se a foto é o próprio item (o produto, o print), janela (seção `foto-em-janela`); se é cena com área calma, foto cheia com o conjunto nela (primeiro exemplo); se não tem área calma, card partido no arranjo que deixa o assunto inteiro (segundo exemplo). E não repita o arranjo do card anterior. Uma série de quatro itens pode sair assim: foto cheia com o conjunto na área calma; painel à esquerda; foto em cima com a faixa embaixo e o número atravessando a emenda; foto cheia de novo, com o conjunto do outro lado. Se todas as fotos pediram card partido, confira de novo: é raro nenhuma ter área calma, e quatro partidos seguidos o `conferir` avisa (A12).

  O que acompanha a composição é só a arrumação do conjunto: empilhado (número, título, frase) num painel lateral ou numa coluna; numa faixa, o número à esquerda (`x` 108, atravessando a emenda) e o título e a frase ao lado dele (`x` 330, `l` 640). Quando a peça gigante é uma letra, a largura dela muda de card pra card (o I é estreito, o D é largo): o `x` do texto ao lado sai do `l` que o `cm medir` devolve pra letra daquele card, mais a folga, e não de um número fixo. Onde o acento não se lê no fundo do card (o E3 acusa), troque o acento, não o conjunto: `acento2` ou `texto_claro` nos escuros. Marca de um acento só, como a destes exemplos, deixa os cards da série no fundo em que ele se lê (aqui, o escuro), e o ritmo vem do arranjo, que muda a cada card.
- *Marca:* `seco`: como nos exemplos, sem tarja nem caixa. `medio`: o título do item pode ir numa `tarja` em `acento`, com o número dentro dela ("2. Troque o suco") no lugar do número gigante. `enfeitado`: a tarja pode inclinar 2 ou 3 graus e o número pode ir numa etiqueta própria; e, quando a marca tem um elemento com variações (uma personagem em várias poses, um objeto em vários estados), a série usa uma variação por item (variação do item enfeitado, abaixo). Com `titulo_caixa: "alta"`, título de 58 a 64 pra caber nas mesmas linhas.

**Variações:**

- **Três ou quatro itens por card:** pra lista comprida de itens curtos (seis itens ou mais, cada um com até umas 12 palavras e sem foto própria). Cada card leva três itens, quatro no máximo, num molde só: as peças são as do exemplo de `lista-no-card` (título e uma barra por item), no mesmo lugar em todos os cards, porque sem foto não há o que a composição seguir. Quando a lista não cabe, ela continua no card seguinte com o mesmo molde; a letra não diminui e nenhum card fica com cinco. O título se repete igual em todos, a numeração dos itens segue de um card pro outro, e o que varia é a cor do fundo ou das barras. Todos os cards com `tipo: "lista"`.
- **Fotos de origens diferentes:** antes de compor, aproxime as fotos da série com os ajustes de cor (seção "Ajuste de cor da foto" de `regras.md`), pra parecerem feitas no mesmo dia. O mesmo ajuste vale pra série inteira; não trate uma foto de cada jeito.
- **Sem foto:** fundo de cor que alterna a cada card (claro, escuro, acento) com a mesma composição: o número e o título de 76 a 96 no alto, fio fino, explicação de 44 a 48, com o bloco ocupando de metade a dois terços da altura.
- **Itens de uma palavra só:** a foto no card todo e só a palavra, de 110 a 140, na área calma. A foto explica o resto.
- **Item enfeitado, com foto de produto** (marca `enfeitado` com elementos): as fotos da série têm o mesmo enquadramento, então o layout se repete igual em todos os itens, e quem muda é a foto, o texto e a variação do elemento da marca. O fundo é a textura da marca, igual em todos os cards: um `fundo` de foto com `arquivo: "marca/elementos/…"` (o `conferir` não analisa arquivo de `marca/`). A foto, grande, aparece pelo furo da moldura: a moldura é um `desenho` do tamanho do card (o arquivo da marca que é a textura com um furo), posto por cima da foto, e a caixa da foto fica um pouco maior que o furo, sem encostar na borda do card (com `fundo` de cor, foto encostada em duas bordas contaria como card partido, e a série inteira dispararia o A12). Pra achar o furo, rode `cm furo <prj> marca/elementos/<moldura>.png`: ele devolve a caixa do furo em px do card e a largura dele em três alturas, porque furo orgânico não é retângulo; depois confira na prévia se não sobrou fresta. A caixa da foto fica escondida atrás da moldura, então quem posiciona a foto dentro do furo é o `enq`: o ponto leva o assunto pro meio do furo e o `zoom` fecha nele. A etiqueta do item vai enorme (de 130 a 150) numa `tarja` levemente girada (`rot` de −5 a 5), mordendo o alto da foto: é o destaque do card. O nome do item fica numa faixa escura sobre o pé da foto, e essa faixa é uma `forma` com o `texto` por cima, não outra tarja, porque duas tarjas do mesmo peso disputariam com a etiqueta, que é quem manda (regra 5); a largura da faixa se acerta depois do `medir`, pelo `l` que o nome ocupou. Se a faixa for torta (num card em que a etiqueta fica reta), `forma` e `texto` levam o mesmo `rot` e o mesmo centro, porque cada peça gira em volta do próprio centro: rode o `cm medir` duas vezes, a primeira pra saber a altura do texto e a segunda depois de acertar o `y` dele (o centro da forma menos metade dessa altura). A explicação vai num painel claro embaixo, que cresce com a copy: os 410 px de largura do exemplo são pra texto curto, e com 25 a 30 palavras ele vai a uns 670, com o corpo em até 6 linhas (a exceção da regra 25). A personagem (ou o elemento que carrega o conceito) entra por cima de tudo, grande: de 35% a 45% da altura do card, subindo por cima da foto, no lado oposto ao texto, e o painel do texto se estreita pra dar lugar a ela. A personagem ou sangra pela borda de verdade ou fica dentro da margem; encostar no painel pode. Quando título de 3 linhas e corpo de 6 passam a cobrir o assunto da foto, diminua o título antes de cobrir (ou suba a foto com o `enq`). Uma variação por item, na ordem que conta a história (`conceitos.md`). Neste card a foto de produto aparece atrás de moldura, etiqueta e personagem de propósito: "a foto que é o conteúdo aparece inteira, sem nada por cima" é a regra do card seco, e aqui o produto divide o card com a personagem, que é quem a pessoa reconhece. Nesse card cheio o corpo cede espaço e fica de 34 a 38, mesmo com pouco texto: é a exceção escrita em "Medidas de partida".

```json
{"papel": "meio", "tipo": "lista", "fundo": {"tipo": "foto", "arquivo": "marca/elementos/textura.png"},
 "pecas": [
  {"tipo": "foto", "x": 54, "y": 54, "l": 972, "a": 880, "arquivo": "fotos/pao-da-manha.jpg"},
  {"tipo": "desenho", "x": 0, "y": 0, "l": 1080, "a": 1350, "arquivo": "marca/elementos/moldura.png"},
  {"tipo": "tarja", "x": 108, "y": 108, "rot": -4, "cor": "acento", "pad": {"x": 30, "y": 6}, "texto": {"tam": 142, "papel": "titulo", "entrelinha": 1.0, "trechos": [{"t": "Manhã", "voz": "grita", "cor": "texto_escuro"}]}},
  {"tipo": "forma", "forma": "ret", "x": 108, "y": 784, "l": 488, "a": 123, "cor": "fundo_escuro"},
  {"tipo": "texto", "x": 132, "y": 808, "l": 440, "tam": 68, "papel": "titulo", "entrelinha": 1.1, "trechos": [{"t": "Pão na chapa", "voz": "grita", "cor": "texto_claro"}]},
  {"tipo": "forma", "forma": "ret", "x": 108, "y": 950, "l": 410, "a": 292, "cor": "fundo_claro"},
  {"tipo": "texto", "x": 132, "y": 978, "l": 362, "tam": 36, "papel": "corpo", "entrelinha": 1.3, "trechos": [{"t": "Fermentação curta,\ncasca fina e miolo\nmacio: é o pão que\naguenta manteiga\ne sai quente às sete.", "voz": "conversa", "cor": "texto_escuro"}]},
  {"tipo": "desenho", "x": 590, "y": 751, "l": 382, "a": 491, "arquivo": "marca/elementos/mascote-1.png"}
 ]}
```

- **Depois da série, quebre:** o card seguinte larga o conjunto e muda de fundo, pra marcar que a lista acabou.
- **Ficha de série:** a série sem foto de tipos ou perfis com nome próprio, tudo centrado (`ficha-de-serie`, em `repertorio.md`).
- **Número ao lado da frase:** sobre foto cheia com área calma no centro, o número (de 150 a 180) em `x` 108 e a frase (de 76 a 88, de 2 a 4 linhas) à direita dele, em `x` 300, os dois centrados na mesma altura; em `medio`, uma `elipse` só de contorno em volta do número.
- **A caixa anda:** série sem foto de frases curtas: uma `forma` só de contorno, de 520 × 560, com a frase (de 60 a 72) dentro, que troca de lado a cada card (`x` 108, `y` 300 num; `x` 452, `y` 420 no seguinte), com o fundo alternando.
- **Frase-âncora:** quando todo item começa igual ("Falta de…"), a âncora é uma peça fixa pequena (de 40 a 46) e o que muda é a palavra grande embaixo dela.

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

- **Itens com explicação** (31 a 50 palavras no card): o item inteiro vai em corpo de 40 a 42, em duas linhas por barra, o nome do item numa e a explicação na outra, sem negrito (o card já tem o título gritando: regra 6), e o título desce pra 62 a 68. Se a copy tiver uma linha de fecho, ela vem depois da última barra, no mesmo corpo.
- **Quatro ou cinco itens:** barras mais baixas, de uma linha, com o item inteiro em corpo de 44 a 48.
- **Etiquetas tortas** (só em marca `enfeitado`): pra itens de 1 a 4 palavras, cada item numa `tarja` com `rot` de 2 a 5 graus, alternando o sinal e o recuo (esquerda, direita, centro), encostando uma na outra. Cada tarja conta como um destaque, e com quatro o `conferir` avisa (A2): até três etiquetas são a lista, e mais nada no card se destaca. As etiquetas de uma lista inclinam juntas e contam como a peça inclinada do card (regra 21).
- **Com foto e pessoa de um lado:** a foto ocupa o card, a pessoa fica no lado dela e as barras, mais estreitas (`l` de 480 a 540), empilham no lado oposto.
- **Passou de cinco itens:** deixou de ser esta receita. A lista vira série: dois ou mais cards no mesmo molde, com três ou quatro itens cada e `tipo: "lista"` (receita `lista-em-serie`). A fonte não diminui.
- **Zigue-zague e grade de quatro:** três ou quatro itens em caixas que alternam de lado, ou quatro itens do mesmo peso numa grade 2 × 2 (`lista-em-zigue-zague` e `grade-de-quatro`, em `repertorio.md`).
- **Número que alterna de lado:** dois ou três itens com explicação, separados por fio: no primeiro o número (de 64 a 72) fica à esquerda e o texto à direita, no segundo o contrário; nome do item em peso forte e explicação de 40 a 42.
- **Interruptor no lugar do marcador:** checklist de 4 itens em marca `medio` ou `enfeitado`: cada linha abre com uma pílula de 84 × 44 em `acento` (`raio` 22) com uma `elipse` de 36 dentro, encostada à direita; o item de 44 a 48 em `x` 220, com passo de 120.

**Quanto cabe:** 20 a 50 palavras: título, 3 a 5 itens de 2 a 12 palavras cada e, se a copy tiver, uma linha de fecho.

**Esquema:** [esquemas/lista-no-card.svg](esquemas/lista-no-card.svg)

## comparacao

**Quando:** a copy põe dois lados frente a frente: certo e errado, mito e verdade, antes e depois, expectativa e realidade, "acham que é isso, mas é aquilo".

**Peças:** o card dividido ao meio, um lado pra cada coisa, com a mesma estrutura dos dois lados pra comparação ser imediata. Aqui as fotos são o conteúdo (degrau 1 da escada): cada uma fica cheia na sua metade, e por cima vai só uma frase curta, na borda.

```json
{"papel": "meio", "tipo": "comparacao", "fundo": {"tipo": "cor", "cor": "fundo_escuro"},
 "pecas": [
  {"tipo": "foto", "x": 0, "y": 0, "l": 1080, "a": 675, "arquivo": "fotos/planta.jpg", "trat": {"saturacao": 0, "degrade": 0.8}},
  {"tipo": "foto", "x": 0, "y": 675, "l": 1080, "a": 675, "arquivo": "fotos/planta.jpg", "trat": {"degrade": 0.8}},
  {"tipo": "texto", "x": 108, "y": 409, "l": 864, "tam": 72, "papel": "titulo", "entrelinha": 1.1, "alinhamento": "centro", "trechos": [{"t": "✕ Regar todo dia,\nno mesmo horário", "voz": "grita", "cor": "texto_claro"}]},
  {"tipo": "texto", "x": 108, "y": 1084, "l": 864, "tam": 72, "papel": "titulo", "entrelinha": 1.1, "alinhamento": "centro", "trechos": [{"t": "✓ Regar quando a terra\nsecar dois dedos", "voz": "grita", "cor": "texto_claro"}]}
 ]}
```

- *Fixo:* a divisa no meio exato (y 675); as duas frases com o mesmo tamanho (de 64 a 84: são dois blocos dividindo o card, e por isso ficam abaixo da faixa de título), o mesmo alinhamento e a mesma distância da base da sua metade (uma margem inteira: a de baixo termina em y 1242 ou antes, e a de cima fica à mesma distância da divisa). É a mesma foto nas duas metades: em cima em preto e branco (`saturacao: 0`), que é o lado "errado", e embaixo em cor, o lado "certo". Como a única diferença entre as metades é a cor, a comparação se lê antes do texto. Com duas fotos diferentes vale igual: a do lado errado vai em preto e branco. O ✕ e o ✓ do exemplo são texto, na cor do texto. Emoji também é texto: `saturacao: 0` só mexe na foto, então um ❌ continuaria vermelho em cima da metade cinza. Se a copy veio com emoji, ou você aceita a cor dele ali, ou troca pelo sinal de texto (✕ e ✓; ✔ e ✖ saem como emoji) e conta pra pessoa; confira na prévia. O degradê é o mesmo nas duas e só segura a frase.
- *Posição:* cada frase fica na base da sua metade, que é onde o degradê protege. Com a mesma foto nas duas metades, o `enq` das duas é igual, pra elas mostrarem o mesmo pedaço. Confira o `rosto` e a `calma` da foto dentro de cada metade: se o rosto cai na base, mude o `enq.y` pra ele subir; se as duas fotos têm a área calma no topo, as duas frases sobem juntas. Nunca uma em cima e outra embaixo.
- *Marca:* `seco`: sem emoji; um rótulo pequeno em caixa alta ("antes", "depois", de 26 a 30, `papel: "detalhe"`) acima de cada frase. `medio`: um sinal no começo de cada frase, como no exemplo (❌ e ✅ quando as duas metades estão em cor). `enfeitado`: cada frase numa tarja, com cores diferentes pros dois lados. Com `titulo_caixa: "alta"`, frases de 56 a 70.

**Variações:**

- **Sem foto:** as duas metades em cores da paleta (o `fundo` numa cor e uma `forma` cobrindo a outra metade). As duas frases no mesmo tamanho, de 68 a 88, cada uma centrada na sua metade e ocupando boa parte dela; a metade do lado "certo" fica com a cor mais viva.
- **Pessoa de um lado da foto:** a divisa vira vertical (x 540). A pessoa ocupa uma metade inteira e os dois lados da comparação empilham na outra, sobre cor, separados por um fio.
- **Vários pares curtos:** duas colunas (x 108 e x 564, `l` 408 cada) com um cabeçalho em peso forte, três pares de 2 a 5 palavras e a conclusão centralizada embaixo.
- **Série de comparações sem foto:** um par por card, mesmo layout, alternando a dupla de cores a cada card (`tipo: "lista"`). Com foto, o que se repete é o conjunto, e a composição segue as fotos (receita `lista-em-serie`).
- **Peça na divisa:** nas duas metades empilhadas, uma peça a cavalo em `y` 675 (o rótulo numa tarja, ou um bloco de cor com a frase) costura as duas fotos. Só ela atravessa.
- **Metades em pé, mesmo enquadramento:** antes e depois de rosto ou de corpo: duas peças `foto` de 540 × 1350, lado a lado, com o mesmo `enq`, e os rótulos na base de cada uma. As fotos ficam grandes, que é o que vende.
- **Dois cartões com o rótulo na borda:** sem foto de fundo: dois cartões de 408 × 600 (`x` 108 e 564, `y` 420), cada um com a imagem em janela ou a frase dentro, e o rótulo numa tarja pequena centrada sobre a borda de cima do cartão; a conclusão em `y` 1080.
- **Um lado por card:** dois cards seguidos com a mesma composição e as cores trocadas (o "não" em `fundo_escuro`, o "sim" em `acento`).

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
- **Diagonal que avança, num card só:** os passos descem em escada. Cada bloco começa mais à direita e mais abaixo que o anterior, sempre com o mesmo deslocamento (no exemplo, 160 pra direita e 280 pra baixo), a mesma largura e o mesmo `alinhamento: "esq"`: os blocos andam, o eixo de leitura não muda. Um traço curto em cima de cada bloco marca o degrau. Três passos, quatro no máximo, e o último bloco ainda termina dentro da margem direita. O exemplo tem 44 palavras e por isso mora na faixa de 31 a 50: título de 68 e os passos em corpo de 42, lisos, com o nome do passo sozinho na primeira linha.

```json
{"papel": "meio", "tipo": "processo", "fundo": {"tipo": "cor", "cor": "fundo_escuro"},
 "pecas": [
  {"tipo": "texto", "x": 108, "y": 150, "l": 864, "tam": 68, "papel": "titulo", "entrelinha": 1.05, "trechos": [{"t": "Do pedido à sua mesa,\nem três passos", "voz": "grita", "cor": "texto_claro"}]},
  {"tipo": "forma", "forma": "ret", "x": 108, "y": 400, "l": 72, "a": 6, "cor": "acento"},
  {"tipo": "texto", "x": 108, "y": 426, "l": 540, "tam": 42, "papel": "corpo", "entrelinha": 1.3, "trechos": [{"t": "Você escolhe o sabor.\nA gente confirma a data\nno mesmo dia.", "voz": "conversa", "cor": "texto_claro"}]},
  {"tipo": "forma", "forma": "ret", "x": 268, "y": 680, "l": 72, "a": 6, "cor": "acento"},
  {"tipo": "texto", "x": 268, "y": 706, "l": 540, "tam": 42, "papel": "corpo", "entrelinha": 1.3, "trechos": [{"t": "A massa descansa.\nDois dias de geladeira,\nsem pressa.", "voz": "conversa", "cor": "texto_claro"}]},
  {"tipo": "forma", "forma": "ret", "x": 428, "y": 960, "l": 72, "a": 6, "cor": "acento"},
  {"tipo": "texto", "x": 428, "y": 986, "l": 540, "tam": 42, "papel": "corpo", "entrelinha": 1.3, "trechos": [{"t": "O bolo sai do forno.\nE chega na sua casa\naté as dez da manhã.", "voz": "conversa", "cor": "texto_claro"}]}
 ]}
```
- **Rotina em horas:** um momento por card, sobre a foto dele. A hora ("07:30") numa `tarja` grande (de 110 a 140) é a peça fixa da série e muda de lugar com a foto, não de tamanho; a legenda (de 44 a 48) vai na área calma.
- **Etapa com data pequena:** na linha do tempo de um card, um rótulo de data (`detalhe`, de 28 a 30) acima de cada passo, deslocado pra direita, no lugar do marco.

**Quanto cabe:** 20 a 50 palavras num card com três ou quatro passos (até 12 palavras por passo); 19 a 38 palavras quando é um passo por card.

**Esquema:** [esquemas/processo.svg](esquemas/processo.svg)

## numero

**Quando:** um número é a notícia do card: uma porcentagem, um total, um prazo, um preço. Se você tirar o número, o card perde o motivo de existir.

**Peças:** o número vira o maior elemento do card, na voz que grita, e a frase que o explica vem embaixo, em corpo.

```json
{"papel": "meio", "tipo": "numero", "fundo": {"tipo": "cor", "cor": "fundo_escuro"},
 "pecas": [
  {"tipo": "texto", "x": 108, "y": 250, "l": 864, "tam": 400, "papel": "titulo", "entrelinha": 0.9, "trechos": [{"t": "72%", "voz": "grita", "cor": "acento"}]},
  {"tipo": "texto", "x": 108, "y": 670, "l": 640, "tam": 48, "papel": "corpo", "entrelinha": 1.35, "trechos": [{"t": "dos alunos chegam dizendo\nque já tentaram de tudo.\nQuase todos tinham\ntentado sozinhos.", "voz": "conversa", "cor": "texto_claro"}]},
  {"tipo": "texto", "x": 108, "y": 1190, "l": 864, "tam": 26, "papel": "detalhe", "trechos": [{"t": "Pesquisa interna com as turmas de 2026", "voz": "conversa", "cor": "texto_claro"}]}
 ]}
```

- *Fixo:* o número de 280 a 400, com entrelinha de 0,9 e a unidade junto ("72%", "R$ 0", "3 dias"); a explicação embaixo dele, em corpo pela escala (48 no exemplo), numa coluna estreita (`l` de 560 a 660) e quebrada à mão em linhas curtas; a fonte do dado, se houver, pequena no pé (de 24 a 28), longe do bloco. Número e explicação, juntos, ocupam pelo menos metade da altura do card. O número em `acento` é o destaque do card: nada mais ganha cor.
- *Posição:* em fundo de cor, número e explicação formam um bloco só, um pouco acima do centro. Sobre foto, o número precisa da maior área de `calma` (ele é largo: "72%" em 400 ocupa uns 800 de largura) e nunca encosta no `rosto`; se a área só comporta 200 de altura, o número desce pra esse tamanho e a receita deixa de valer a pena: prefira fundo de cor.
- *Marca:* `seco`: como no exemplo, com o número em `acento` como único destaque do card. `medio`: igual. `enfeitado`: a explicação numa caixa de cor embaixo do número, ou o número dentro de uma caixa de contorno com um fio ligando à explicação. `titulo_caixa` não muda algarismo; só confira a unidade ("mil", "dias").

**Variações:**

- **Dois números que se comparam:** um em cima do outro, o mesmo tamanho (de 220 a 280), cada um com a sua linha de explicação; o que importa em `acento`, o outro na cor do texto.
- **Com foto e pessoa de um lado:** o número e a explicação empilham no lado oposto, com o número de 200 a 260 pra caber em meia largura.
- **Número dentro da frase:** quando o dado é detalhe e não notícia, ele fica no corpo, sem destaque (peso forte só se o card não tem título: regra 6). Não use esta receita.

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
  {"tipo": "texto", "x": 108, "y": 950, "l": 864, "tam": 42, "papel": "corpo", "entrelinha": 1.3, "trechos": [{"t": "Compramos de duas famílias produtoras\nda mesma serra, safra por safra.\nCada lote chega com a data da colheita\ne é torrado na semana em que\nvai pro balcão.", "voz": "conversa", "cor": "texto_claro"}]}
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
- **Frase que enche o card:** com até 6 palavras, o tamanho sobe pra 200 a 260 (160 a 210 em caixa alta), uma ou duas palavras por linha, de margem a margem.
- **Duas afirmações e um vazio:** frase que opõe duas ideias: um bloco no alto (`y` 220) e outro embaixo (`y` 820), no mesmo tamanho (de 72 a 88), com pelo menos 150 px de vazio entre eles, que faz o papel do "mas".
- **Frase partida pela foto:** as duas metades em cima e embaixo de uma faixa de foto (`frase-partida`, em `repertorio.md`).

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
  {"tipo": "texto", "x": 130, "y": 887, "l": 820, "tam": 48, "papel": "corpo", "entrelinha": 1.3, "alinhamento": "centro", "trechos": [{"t": "Pode. O que pesa é o total do dia,\nnão o relógio. Fruta à noite\nsó vira problema quando entra\nno lugar do jantar.", "voz": "conversa", "cor": "texto_claro"}]}
 ]}
```

- *Fixo:* a divisa no meio (y 675), e cada texto centrado na vertical dentro da sua metade: o `y` é o topo da metade mais (675 − a altura do texto) ÷ 2, com a altura que o `cm medir` devolveu. Nenhum dos dois fica preso num y fixo, senão a metade sobra vazia quando o texto é curto. Pergunta de 68 a 96 em até 3 linhas; resposta de 40 a 48 em 3 a 5 linhas quebradas à mão, numa coluna um pouco mais estreita que a pergunta. Resposta curta cresce dentro da escala (até 56 quando o card inteiro tem até 15 palavras) e quebra em linhas mais curtas, pra ocupar a metade dela.
- *Posição:* a receita é de fundo de cor e não depende de foto. Se a pergunta for sobre uma foto, ela ocupa a metade de cima (a foto como peça de 0 a 675) e a pergunta vai na área de `calma` dessa metade, longe do `rosto`; a resposta continua embaixo, sobre cor.
- *Marca:* `seco`: duas cores neutras da paleta (claro e escuro), como no exemplo. `medio`: a metade da resposta em `acento`. `enfeitado`: a pergunta dentro de uma caixa que imita um balão ou uma janela (uma `forma` com contorno), a resposta fora dela. Com `titulo_caixa: "alta"`, pergunta de 58 a 80.

**Variações:**

- **Série de perguntas, sem foto:** um par por card, com o mesmo layout e a dupla de cores alternando (claro e escuro, acento e claro). Grave `tipo: "lista"`.
- **Tudo no meio, com silêncio:** em marca contemplativa, pergunta (de 72) e resposta (de 44) centralizadas no meio do card, num fundo de uma cor só, com muito vazio em cima e embaixo.
- **Com foto e pessoa de um lado:** a divisa vira vertical. A pessoa fica numa metade e pergunta e resposta empilham na outra, sobre cor, com a pergunta de 60 a 76.
- **Conversa em balões:** a dúvida num balão claro à esquerda e a resposta num balão em `acento` à direita, mais baixo (`conversa-em-baloes`, em `repertorio.md`).
- **Pergunta com dois botões:** só quando a copy é uma enquete: a pergunta em cima e, embaixo, duas pílulas iguais de 440 × 80 com as respostas; a explicação vem no card seguinte.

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

- **Depoimento sem print:** peça o print antes, porque a fala redigitada numa caixa perde a credibilidade. Se ele não existe, a fala vai solta, como tipografia (a variação das aspas, logo abaixo), com o nome de quem falou, e você avisa que o print convence mais. Nunca um balão de conversa montado.
- **Dois prints:** empilhados e desencontrados (um encostado à esquerda, outro à direita), cada um com 60% da largura.
- **Com foto e pessoa de um lado:** a pessoa fica no lado dela e o print, menor (`l` de 460 a 520), vai no lado oposto, com a tarja embaixo dele.
- **Aspas como único ornamento:** depoimento sem print: as aspas de abrir, de 120 a 140, acima do bloco, as de fechar abaixo, a fala centrada entre elas (de 44 a 48) e o nome em `detalhe`.
- **Dois prints com moldura:** cada print sobre uma `forma` em `fundo_claro` 20 px maior de cada lado, os dois com `rot` de sinais opostos (−5 e 4) e um quarto de sobreposição; moldura e print com o mesmo centro, pra girarem juntos.

**Quanto cabe:** 18 a 30 palavras, fora o que está escrito no print.

**Esquema:** [esquemas/prova.svg](esquemas/prova.svg)

## historia

**Quando:** a copy conta uma história em ordem, em primeira pessoa ou sobre um caso, e cada card é um momento dela. Não são itens paralelos: se trocar a ordem, a história quebra.

**Peças:** uma foto diferente por card e duas vozes: o contexto, leve, na voz que conversa, e a frase que importa, um degrau maior, na voz que grita. Layout e fundo mudam a cada card, de propósito.

```json
{"papel": "meio", "tipo": "historia",
 "fundo": {"tipo": "foto", "arquivo": "fotos/bastidor.jpg"},
 "pecas": [
  {"tipo": "texto", "x": 108, "y": 160, "l": 560, "tam": 44, "papel": "corpo", "entrelinha": 1.3, "trechos": [{"t": "Minha avó nunca pesou\num ingrediente na vida.", "voz": "conversa", "cor": "texto_claro"}]},
  {"tipo": "texto", "x": 192, "y": 900, "l": 780, "tam": 72, "papel": "titulo", "entrelinha": 1.1, "alinhamento": "dir", "trechos": [{"t": "Levei dez anos\npra entender que\na receita era a mão.", "voz": "grita", "cor": "texto_claro"}]}
 ]}
```

- *Fixo:* as duas vozes e a proporção entre elas (contexto de 42 a 46, frase forte de 70 a 80; qualquer par dessas faixas dá razão de 1,5 a 1,9). No exemplo os dois blocos estão em áreas calmas e a foto fica intacta, sem nada atrás da letra; se a luz dessas áreas é média, siga a ordem da regra 18.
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
- **Anotações em volta:** de três a cinco legendas curtas (`detalhe` de 28 a 30) nas áreas calmas em volta do assunto, cada uma com um fio até o detalhe (`linha` com `rot`, ou `desenho`) terminando num ponto (`elipse` de 12). Sem tarja nas legendas, e nenhum fio cruza o rosto.
- **Uma foto, três enquadramentos:** a mesma foto em três janelas, da cena ao detalhe (`tres-enquadramentos`, em `repertorio.md`).

**Quanto cabe:** 5 a 17 palavras; até 30 palavras com anotações.

**Esquema:** [esquemas/tecnico.svg](esquemas/tecnico.svg)

## fecho

**Quando:** é o último card. A copy fecha a ideia e, quase sempre, termina numa pergunta ou num convite.

**Peças:** o fecho tem três saídas, e quem escolhe é a foto que sobrou e o enfeite da marca:

- **(1) Sobrou uma foto de atmosfera:** foto cheia, com um bloco centrado: o título do fecho e, logo abaixo, a chamada pra ação numa `tarja` na cor de acento, que é o único destaque do card (primeiro exemplo). É a saída padrão: quem chegou ao fim merece uma imagem (regra 13). Qual foto: se só uma das fotos do carrossel tem rosto, ela ficou na capa, e o fecho usa a de atmosfera ou a mais ampla (o lugar, a cena de longe, a figura de costas); com duas ou mais, o rosto volta aqui, em outra foto da mesma série.
- **(2) Não sobrou foto e a marca é seca:** só a chamada, centrada no meio do card, na cor de acento, com ar em volta (segundo exemplo). O fundo é o mesmo fundo do miolo quando o miolo inteiro tem um fundo só (o claro da série em janela, por exemplo): fecho que troca de fundo sozinho parece card de outro carrossel. O fundo escuro é pro carrossel que alterna claro e escuro, onde ele entra como mais uma troca. É quieto de propósito, e por isso o A9 do `conferir` não mede o fecho. Não repita aqui uma foto do miolo só pra ter imagem.
- **(3) A marca é enfeitada e tem elementos:** sobre a textura dela, o elemento da marca fecha o conceito (as variações que apareceram uma a uma na série voltam todas juntas, em fila: `conceitos.md`) e a chamada vem embaixo, num bloco só (terceiro exemplo).

```json
{"papel": "fecho", "tipo": "fecho",
 "fundo": {"tipo": "foto", "arquivo": "fotos/fecho.jpg", "trat": {"escurecer": 0.4, "cor": "fundo_escuro"}},
 "pecas": [
  {"tipo": "texto", "x": 108, "y": 500, "l": 864, "tam": 92, "papel": "titulo", "entrelinha": 1.0, "alinhamento": "centro", "trechos": [{"t": "Qual desses\nvocê já cometeu?", "voz": "grita", "cor": "texto_claro"}]},
  {"tipo": "tarja", "x": 540, "y": 724, "ancora": "centro", "cor": "acento", "pad": {"x": 32, "y": 16}, "texto": {"tam": 54, "papel": "corpo", "trechos": [{"t": "Me conta aqui embaixo", "voz": "conversa", "cor": "texto_escuro"}]}},
  {"tipo": "texto", "x": 108, "y": 1245, "l": 400, "tam": 22, "papel": "assinatura", "caixa": "alta", "espaco_letras": 0.08, "trechos": [{"t": "@suamarca", "voz": "conversa", "cor": "texto_claro"}]}
 ]}
```

```json
{"papel": "fecho", "tipo": "fecho", "fundo": {"tipo": "cor", "cor": "fundo_claro"},
 "pecas": [
  {"tipo": "texto", "x": 108, "y": 596, "l": 864, "tam": 72, "papel": "titulo", "entrelinha": 1.1, "alinhamento": "centro", "trechos": [{"t": "Salva pra consultar\nna próxima rega", "voz": "grita", "cor": "acento"}]},
  {"tipo": "texto", "x": 108, "y": 1245, "l": 400, "tam": 22, "papel": "assinatura", "caixa": "alta", "espaco_letras": 0.08, "trechos": [{"t": "@suamarca", "voz": "conversa", "cor": "texto_escuro"}]}
 ]}
```

```json
{"papel": "fecho", "tipo": "fecho", "fundo": {"tipo": "foto", "arquivo": "marca/elementos/textura.png"},
 "pecas": [
  {"tipo": "desenho", "x": -60, "y": 250, "l": 346, "a": 450, "arquivo": "marca/elementos/mascote-1.png"},
  {"tipo": "desenho", "x": 225, "y": 250, "l": 346, "a": 450, "arquivo": "marca/elementos/mascote-2.png"},
  {"tipo": "desenho", "x": 510, "y": 250, "l": 346, "a": 450, "arquivo": "marca/elementos/mascote-3.png"},
  {"tipo": "desenho", "x": 795, "y": 250, "l": 346, "a": 450, "arquivo": "marca/elementos/mascote-4.png"},
  {"tipo": "texto", "x": 108, "y": 770, "l": 864, "tam": 90, "papel": "titulo", "entrelinha": 1.1, "alinhamento": "centro", "trechos": [{"t": "Qual deles é\no pão da sua casa?\n", "voz": "grita", "cor": "texto_escuro"}, {"t": "Conta pra gente.", "voz": "grita", "cor": "acento"}]}
 ]}
```

- *Fixo:* uma ação só por fecho, e só a que a copy trouxe: não invente "siga" nem "salve". Na saída 1 são dois degraus: o título do fecho, pela escala (de 90 pra cima com até 15 palavras no card, de 68 a 96 com mais), em 2 ou 3 linhas, e a chamada na tarja, com 55% a 65% do tamanho dele, nunca maior que ele. Quando o motivo do conceito volta aqui gigante e em `acento` (a palavra ou a letra da capa), o destaque do card é ele, e a chamada vai lisa, sem tarja: tarja e motivo em acento brigariam pelo mesmo lugar (regra 5: um manda). Se no lugar da chamada curta a copy traz uma frase de conversa mais longa, ela vai solta e lisa, em corpo de 40 a 48, logo abaixo do título. Na saída 2, a chamada sozinha tem o tamanho de título do miolo (de 68 a 76), em duas linhas: não cresce pra encher o card, porque ali o vazio é o recado. Na saída 3, as variações ficam em fila, na ordem da série, alinhadas pelo pé e grandes: de um terço a 40% da altura do card (podem se sobrepor um pouco; a fila ou sangra pelas duas bordas de verdade ou cabe inteira dentro da margem). A chamada é um bloco só, de duas ou três linhas, sem picar em tarjas: uma frase picada em três etiquetas vira três destaques e perde o tom de conversa. Ela vai na voz de título, no tamanho da escala, com um trecho na segunda cor (a ação, ou a palavra que fecha), que é o único destaque do card.
- *Posição:* o fecho fica fora da escada, como a capa: quando tem foto, ela é cheia, com a única exceção do fim deste parágrafo. Em foto de atmosfera, o bloco vai centrado na maior área de `calma`, ou sobre a massa escura da foto, longe da figura, e o contraste que faltar vem do enquadramento ou de um bloco chapado (ou da película na cor da marca, na marca que trata a foto: regra 18). Com rosto: rosto em cima, bloco embaixo; rosto embaixo, bloco em cima, virado pro lado livre. Se a capa pôs o título embaixo, tente fechar com o bloco em cima, e o inverso: os dois cards se respondem. Card partido no fecho só quando a foto que sobrou não tem área calma nem massa escura do tamanho do bloco. Nas saídas 2 e 3 o conteúdo fica no meio do card, centrado.
- *Marca:* com ficha de estilo, o campo `como termina` escolhe a saída. `seco`: saída 1 ou 2; na 1, a tarja da chamada é reta e é a única forma do card; na 2, o fundo é o fundo do miolo quando ele é um só (quase sempre o claro, com a chamada em `acento`: de 60 pra cima o E3 aceita o acento claro), e o escuro fica pro carrossel que alterna claro e escuro. `medio`: saída 1, e sem foto o mesmo bloco sobre o fundo da capa. `enfeitado`: saída 3 quando a marca tem elementos; sem eles, a saída 1 com a tarja inclinada. A moldura dos cards claros não entra no fecho de foto, a menos que a marca diga. Com `titulo_caixa: "alta"`, título de 58 a 82. Em qualquer nível, é aqui que o conceito do carrossel volta (ver `conceitos.md`).

**Variações:**

- **Pessoa de um lado da foto:** título e chamada viram coluna no lado oposto (`l` de 430 a 520), como na capa, com a tarja na mesma `ancora` do alinhamento.
- **Fecho quieto em fundo escuro:** a mesma saída 2, pro carrossel que alterna claro e escuro no miolo (ou que tem o miolo inteiro no escuro). A chamada continua em `acento` e a assinatura vai em claro.

```json
{"papel": "fecho", "tipo": "fecho", "fundo": {"tipo": "cor", "cor": "fundo_escuro"},
 "pecas": [
  {"tipo": "texto", "x": 108, "y": 596, "l": 864, "tam": 72, "papel": "titulo", "entrelinha": 1.1, "alinhamento": "centro", "trechos": [{"t": "Salva pra consultar\nna próxima rega", "voz": "grita", "cor": "acento"}]},
  {"tipo": "texto", "x": 108, "y": 1245, "l": 400, "tam": 22, "papel": "assinatura", "caixa": "alta", "espaco_letras": 0.08, "trechos": [{"t": "@suamarca", "voz": "conversa", "cor": "texto_claro"}]}
 ]}
```

- **Só a pergunta:** quando o fecho é uma pergunta curta e nada mais, ela vai sozinha, de 110 a 140, sublinhada, na área calma.
- **O último card ainda é conteúdo:** se a copy termina com o último item da lista e a chamada na última linha, mantenha o layout do miolo e ponha a chamada no fim, destacada (em `acento` ou numa tarja). Não crie um card a mais só pra chamada.
- **O que não pode:** fechar num card institucional, com logo grande e "curta e siga" (regra 28). Mesmo quieta, a chamada é a que a copy trouxe, em tom de conversa.
- **Faixa de chamada:** em fecho de foto cheia, a chamada numa faixa que sangra pelo pé (`forma` em `fundo_escuro`, `x` 0, `y` 1110, `l` 1080, `a` 240), com o texto (de 36 a 40) centrado na parte de cima dela, dentro da margem; a assinatura sobe pra borda de cima nesse card.
- **Palavra de comentário como botão:** quando a chamada pede pra comentar uma palavra, só ela vai na tarja, e o resto da frase fica solto em volta.
- **Uma tarja por linha:** a chamada em 2 a 4 tarjas em degrau, sobre a foto sem área calma (`tarja-por-linha`, em `repertorio.md`).

**Quanto cabe:** 6 a 40 palavras; quando é só a chamada, de 4 a 12.

**Esquema:** [esquemas/fecho.svg](esquemas/fecho.svg)
