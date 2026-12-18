# Fundamentos de design

Os princípios básicos, que valem pra qualquer marca e qualquer carrossel. Eles mandam mais que as receitas e o repertório: uma receita que, num caso, quebra um fundamento está errada naquele caso. Os números são pro card de 1080 × 1350 com a margem padrão de 108 (com outra margem, as contas acompanham). Onde o `cm conferir` confere, o código vem no fim; o resto é com o seu olho.

Cada princípio tem três partes: o princípio, como ele aparece no card e o erro típico.

## Grade

**Princípio:** antes de escrever qualquer coordenada, escolha a grade do carrossel e use só ela.

**No card:** margem igual nos quatro lados (108: o conteúdo fica entre x 108 e x 972, y 108 e y 1242). Uma coluna de 864, ou duas de 412 com calha de 40 (x 108 e x 560), ou o eixo do centro (x 540). Um eixo por card: tudo encostado na mesma borda, ou tudo centralizado. Os mesmos x se repetem em todos os cards: o título que começa em 108 num card começa em 108 em todos.

**Erro típico:** cada card com a sua conta (o título em 90 num card, 80 no outro); um card com um bloco centralizado e outro encostado à esquerda; o cabeçalho em x 60 com a margem de 108. *Quem confere:* E7 (margem), A23 (o título que muda de x na série).

## Alinhamento

**Princípio:** toda borda encosta numa linha da grade; dois blocos alinham de vez ou desencontram de vez, nunca "quase".

**No card:** dois blocos começam no mesmo x, terminam no mesmo x ou se centram no mesmo eixo (diferença de 0 a 2 px), ou ficam a 24 px ou mais um do outro, de propósito (a escada de blocos, a tarja que pisa no cartão). Lado a lado, blocos do mesmo tipo (duas fotos, dois cartões, dois textos do mesmo tamanho) têm o mesmo topo; texto de tamanhos diferentes (o número grande ao lado do item) se alinha pela linha de base ou pelo centro, no olho. As bordas de peças vizinhas coincidem: a tarja começa no x do cartão, a foto termina no x em que o texto termina.

**Erro típico:** um texto em x 96, uma tarja em 110, um painel em 120: de 3 a 23 px de diferença o olho lê como descuido, não como escolha. *Quem confere:* E8.

## Proximidade

**Princípio:** o que é do mesmo assunto fica junto; o que é de assuntos diferentes fica afastado.

**No card:** título e corpo do mesmo argumento colados (de 24 a 48 px entre eles); entre dois blocos de assuntos diferentes, o dobro disso ou mais (80 a 120). A legenda encosta na foto que ela explica (8 a 16 px), não no meio do caminho. O número do item fica do lado do item.

**Erro típico:** título no alto e corpo no pé, com a foto no meio separando os dois; o mesmo espaço entre tudo, que deixa o card sem grupos; título e corpo em cantos opostos do card.

## Respiro

**Princípio:** espaço vazio é intencional, e o mesmo vazio se repete onde a função é a mesma.

**No card:** dentro de uma caixa, folga igual nos quatro lados, e nunca menos de 24 (num cartão de 640, com coluna de 532, sobram 54 de cada lado). Nada quase encostando: a peça toca a borda do card (sangra) ou fica na margem. O texto termina pelo menos 64 px acima da assinatura do pé.

**Erro típico:** cartão com 24 px de folga à esquerda e 76 à direita, ou 40 em cima e 190 embaixo; painel a 50 px da borda; texto colado na assinatura. *Quem confere:* E9 (folga torta), E7 (quase encostando, colado na assinatura).

## Hierarquia

**Princípio:** um ponto de entrada por card, e uma ordem de leitura clara depois dele.

**No card:** no máximo 3 tamanhos de letra (fora a assinatura). Título de 2 a 4 vezes o corpo: corpo de 40 a 44 pede título de 80 a 170. Um destaque manda e os outros apoiam, menores ou mais quietos. Quem manda é o maior, o mais forte ou o de cor; o resto não disputa com ele.

**Erro típico:** título de 56 com corpo de 44 (a escala não se vê); quatro tamanhos; dois destaques do mesmo peso brigando. *Quem confere:* A1 (tamanhos), A2 (destaques demais).

## Contraste

**Princípio:** o que é diferente tem que parecer bem diferente: na cor, no tamanho e no peso.

**No card:** contraste de cor de pelo menos 4,5 no corpo, 3,0 de 48 px pra cima e 2,0 de 60 pra cima. Tamanho: o salto do corpo pro título é grande (o dobro ou mais), não de 10 px. Peso: fino e negrito na mesma linha, não regular e médio.

**Erro típico:** cinza claro sobre bege; título só um pouco maior que o corpo; negrito que quase não se distingue. *Quem confere:* E3 (contraste de cor); tamanho e peso, só o olho.

## Repetição e consistência

**Princípio:** o que se repete no carrossel se repete igual: é isso que faz os cards parecerem da mesma família.

**No card:** a assinatura no mesmo x, no mesmo y e no mesmo estilo em todos os cards (só a cor troca com o fundo, pro contraste). As margens, o estilo da tarja (cor, raio, folga), o tratamento das fotos e os tamanhos de título e corpo são os mesmos do primeiro ao último card. O que varia de propósito é o arranjo e o fundo (o ritmo).

**Erro típico:** a assinatura no canto esquerdo num card, no direito no outro, dentro de um cartão no terceiro; uma tarja de cantos retos e outra arredondada; peça girada sem pedido, cada uma num ângulo. *Quem confere:* E11 (assinatura), E10 e A24 (rotação).

## Equilíbrio e peso visual

**Princípio:** o card se segura: o que pesa de um lado tem resposta do outro, ou o vazio do outro lado é o respiro que destaca o bloco.

**No card:** foto grande, letra grande e cor escura pesam; vazio e letra fina pesam pouco. Com a foto à direita, o bloco de texto à esquerda equilibra. Em card sem foto, o texto ocupa de metade a dois terços da altura.

**Erro típico:** um bloco pequeno boiando num card vazio (é card inacabado, não minimalismo); tudo espremido num canto e o resto sem uso. *Quem confere:* A9 (conteúdo em pouco da altura).

## Tipografia básica

**Princípio:** o texto se lê sem esforço: linha curta, entrelinha certa, quebra no sentido da frase.

**No card:** no corpo, de 30 a 45 caracteres por linha e entrelinha de 1,25 a 1,35; no título, entrelinha apertada (0,88 a 1,05; no título curto sobre foto cheia, bloco de 2 ou 3 linhas em minúsculas, desce a 0,8 a 0,9). Quebra feita à mão, sem palavra sozinha na última linha (viúva) e sem artigo pendurado no fim de uma. No máximo 2 famílias de fonte no card. Corpo nunca abaixo de 30 px.

**Erro típico:** linha de borda a borda com 70 caracteres; viúva; três fontes no mesmo card; corpo de 26 px pra caber. *Quem confere:* E2 (corpo pequeno), A16 (famílias), A18 (palavra mais larga que a caixa); a quebra, só o olho.

## Foto

**Princípio:** a foto manda no card que ela ocupa; o corte respeita o assunto e a série parece feita no mesmo dia.

**No card:** o assunto inteiro na parte da foto (`enq` no centro dele); nenhum rosto cortado na testa nem encostado na emenda; texto só onde a foto é calma. A mesma luz, a mesma temperatura e o mesmo ajuste de cor em todas as fotos da série.

**Erro típico:** o produto cortado ao meio; o texto em cima do rosto; uma foto quente e a seguinte azulada; a mesma foto em dois cards; a foto pequena esticada até borrar. *Quem confere:* E1 (texto no rosto), A10 (texto na parte movimentada), A25 (foto repetida), A26 (foto esticada); corte e luz, só o olho.

## Orgânico não é desalinhado

"Orgânico", "descolado", "mais solto" não suspendem nenhum fundamento: a margem continua, o alinhamento continua, e nada gira sem pedido. O orgânico vem da foto (luz natural, gente de verdade, o objeto em uso) e da montagem (o corte, a ordem, o respiro), não de enfeite: papel, clipe, carimbo, polaroide com fitinha e letra à mão sem a marca pedir dão "cara de design" (`direcao-de-arte.md`, "O que reprovou em carrossel de verdade"). A precisão no alinhamento é o que faz o solto parecer escolha.
