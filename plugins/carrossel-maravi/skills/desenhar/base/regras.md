# Regras de design

Estas regras vêm do trabalho de uma designer de carrosséis. Foram tiradas de centenas de carrosséis que ela fez pra marcas com fontes, cores e assuntos bem diferentes. O que se repetiu em quase todas virou **Sempre**. O que mudava de uma marca pra outra virou campo da identidade (**Depende da marca**). O que ela evitou em quase todas virou **Evite**: é preferência forte, não proibição. A regra 22, do conceito visual e da ideia visual, tem arquivo próprio: `conceitos.md` (a ideia que não aparece na capa: `conferir A15`). Os campos de cada peça, com valores e padrões, estão em `pecas.md`.

Cada regra traz o motivo, pra você conseguir decidir num caso que ela não previu, e diz quem confere:

- `conferir E…` é **erro: o motor barra e você corrige sempre.** São oito: E1 (texto em cima do rosto), E2 (letra de corpo pequena demais), E3 (pouco contraste), E7 (margem: fora da área segura, colado na assinatura ou quase encostando na borda), E8 (quase alinhado), E9 (folga torta: a caixa não abraça o que tem dentro), E10 (peças que se sobrepõem giradas cada uma de um jeito) e E11 (a assinatura que muda de lugar ou de estilo entre os cards). Com erro, o carrossel não se mostra nem se exporta. Os cinco últimos barram porque o olho de quem passa pelo feed lê 10 px de diferença como descuido, não como escolha: bloco que quase encosta na borda, dois blocos que quase começam no mesmo x, caixa com mais folga de um lado que do outro, etiqueta torta em cima de um cartão reto, assinatura que pula de canto. Quem olha não sabe dizer o que está errado, mas sente que está torto. A mensagem dá o número que resolve.
- `conferir A…` é **aviso: decisão de design.** Você mantém quando é intencional e diz por quê em uma linha quando mostrar; corrige quando foi descuido. O aviso que mais pede atenção é o da série (A23: o título que muda de x de um card pro outro): ele só fica com um motivo claro. Os três mais novos olham a foto: A25 (a mesma foto em dois cards), A26 (foto esticada além da resolução dela) e A27 (vídeo com menos de 3 s).

Três códigos que eram erro viraram aviso, e um aviso virou erro. Quem cita o antigo acha o novo aqui: antigo E4 → A16 (famílias de fonte demais), antigo E5 → A17 (texto saindo do card sem `sangra`), antigo E6 → A18 (palavra mais larga que a caixa), antigo A3 → E7 (margem).
- `só o olho`: nenhum código pega. Abra a folha do `cm previa` e olhe. São as regras que mais pedem a sua atenção, porque nada vai te avisar.

## Sempre

1. **O texto nunca fica em cima do rosto, nem do objeto principal da foto.** O olho vai primeiro no rosto; texto ali esconde a pessoa e ainda fica ilegível. Vale igual pro prato, pro produto, pro detalhe que a foto está mostrando. A única travessia permitida é a palavra gigante da capa passando por trás da pessoa, com uma peça `recorte` por cima do texto. *Quem confere:* `conferir E1` pro rosto (a caixa do rosto com 6% de folga), nas fotos de `fotos/`: textura e elemento de `marca/` não são analisados, e se a análise de uma foto falhar o aviso A0 diz que o rosto não foi conferido. O objeto principal, só o olho.

2. **O texto se encaixa na foto, e não o contrário.** O bloco procura a área calma (céu, parede, chão, mesa vazia) e por isso muda de lugar e de alinhamento de um card pro outro. Quando a foto não tem área calma do tamanho do bloco, quem cede é o card: ele parte, com a foto numa parte e o texto num painel liso na outra. E quando a foto é o próprio conteúdo (o print, o produto), ela aparece inteira, em janela, com o texto fora. Texto sempre no mesmo canto, com a foto escurecida até aguentar, é o que dá cara de molde, e card partido em todos os cards também. São três formas de pôr a foto, e a escada que escolhe entre elas, foto por foto, está no começo de `conteudo-para-forma.md`. O último degrau tem um ramo: a foto de textura, sem rosto e sem assunto (terra, tecido, madeira), não tem o que proteger, então aceita um cartão de leitura por cima em vez de partir (`cartao-sobre-foto`, em `repertorio.md`). *Quem confere:* `conferir A10` (texto sobre parte movimentada da foto), `conferir A12` (quatro ou mais cards partidos seguidos), `conferir A8` (três cards seguidos com o bloco de texto do mesmo lado) e `conferir A7` (o caso extremo, de cards com o layout igual); o resto, só o olho.

3. **Capa é foto no card todo, quase sempre com gente, e pouco texto.** Rosto faz parar de rolar, e a foto inteira dá escala. A capa é de foto cheia sempre que existe foto livre pra ela. Com uma única foto de rosto real no material, ela é da capa (regra 13), a não ser que a pessoa tenha dito com todas as letras pra não usar: recado da marca que proíbe gerar ou inventar a pessoa não proíbe usar a foto real que veio no material. Capa só de tipografia existe pra quando não há foto livre: nenhuma veio, ou cada foto do material é o conteúdo de um item (o produto, o print) e fica inteira pra ele. Nesse segundo caso, a marca que tem elemento próprio abre com ele, grande, em volta do título (receita `capa`). A pessoa recortada sobre cor é exceção, usada bem menos: quando o fundo da melhor foto dela não serve, ou na marca `enfeitado` que trabalha com colagem (`repertorio.md`). Marca com ficha de estilo: a seção Capa da ficha diz que foto a marca põe na capa. *Quem confere:* `conferir A6` avisa a capa sem foto e sem elemento da marca.

4. **Uma palavra ou um número carrega a capa,** de 2 a 4 vezes maior que o resto. No feed a capa é vista pequena e por um segundo: uma coisa grande é lida, uma frase em tamanho médio não. Em marca contemplativa (`texto.alvo` perto de 10) a capa não grita: o título fica pequeno, a foto segura, e o destaque é o peso de uma palavra. *Quem confere:* só o olho.

5. **Um destaque manda; os outros apoiam.** Cor diferente, sublinhado, marca-texto, tarja, salto de tamanho: mais de um no mesmo card pode, desde que um mande (o maior, o que o olho pega primeiro) e os outros apoiem, menores ou mais quietos. Dois do mesmo peso brigam e o olho não sabe por onde entrar. O que manda vai na conclusão da frase, não no começo dela. Duas peças na mesma cor de acento que dizem a mesma coisa (o número gigante do item e a palavra-chave do título dele) valem como um só. *Quem confere:* `conferir A2` conta sublinhado, marca-texto, cor diferente e tarja, e avisa a partir de quatro no mesmo card, que aí já é ruído; salto de tamanho e quem manda, só o olho.

6. **O corpo vai liso; destaque dentro da frase é por peso, e só onde nada mais grita.** Quando o card já tem alguém que grita (título, letra ou número gigante, tarja), o corpo vai inteiro no mesmo peso: negrito no meio do parágrafo vira um segundo destaque disputando com o primeiro, e a designer não usa. O destaque por peso (fina e negrito na mesma linha, no mesmo tamanho e na mesma cor, com `peso` no trecho) é pro card que só tem corpo, onde ele é o destaque do card e marca de um a três trechos curtos, e pra copy que veio marcada pela pessoa (negrito, asterisco, caixa alta dela). Se o parágrafo inteiro está em negrito, nada está destacado. *Quem confere:* só o olho.

7. **Poucos níveis de texto: dois ou três tamanhos por card.** Evite o quarto, a não ser que o card seja uma colagem ou um esquema em que cada tamanho é um nível de leitura. Cada tamanho a mais é uma decisão a mais pra quem lê. Título, corpo e, se precisar, um detalhe. A assinatura não entra na conta. *Quem confere:* `conferir A1`.

8. **Uma ideia por card e pouco texto.** Não coube? Vira mais um card no mesmo molde; a fonte não diminui. Você não corta nem reescreve a copy: propõe a divisão e pergunta. O contrário também vale: sobrou card, a letra cresce até o texto ocupar o card (seção "Medidas de partida"). *Quem confere:* `conferir A4` (palavras acima do teto da marca), `conferir E2` (corpo abaixo de 30 px) e `conferir A9` (card de cor com o conteúdo em menos de 38% da altura; o fecho, que pode ser quieto de propósito, ele não mede). Duas ideias espremidas num card que ainda está dentro do teto, só o olho.

9. **Coluna de texto estreita,** de 40% a 65% da largura do card (num painel de card partido, a largura do painel menos as margens), com linha curta e quebra feita à mão (`\n`), no sentido da frase: de duas a quatro palavras por linha quando o corpo tem 44 ou mais. Linha de borda a borda cansa e parece documento, e linha larga com letra pequena deita o texto no pé da foto como uma legenda: é o defeito a evitar. Quebre onde a frase respira: não deixe artigo ou preposição pendurado no fim de uma linha, nem uma palavra sozinha na última. *Quem confere:* só o olho (`conferir A18` pega só a palavra mais larga que a caixa). No texto em curva a linha não quebra: maior que o arco, a letra encolhe até caber (`conferir A20` avisa; abaixo de 30, o E2 barra), e marca-texto ali não aparece (`conferir A19`).

10. **Evite texto em cima da parte movimentada da foto.** Ou está numa área calma; ou sai de cima da foto, pro painel de um card partido, pro lado de uma janela ou pra um cartão sobre a foto de textura; ou, só onde a foto fica cheia sem área calma do tamanho do bloco (na capa, e na foto que é o conteúdo e leva uma frase curta na borda), a foto recebe o modo de legibilidade da marca (regra 18). Nessa ordem, e o modo da marca vem pela ordem da regra 18 (sombra e bloco chapado antes de película e degradê), porque escurecer e degradê salvam o contraste mas não tiram o texto de cima do assunto. A massa escura da foto conta como área calma pra texto curto e claro (até umas 20 palavras), mesmo com textura: o que se protege é o ponto de interesse da foto (o rosto, o objeto, a ponta que dá sentido à imagem), não a massa. Fora disso, só um título aguenta ficar em cima de parte movimentada, e com medida: até 6 palavras e `tam` de 90 pra cima, na capa ou no fecho (e a peça gigante que atravessa a emenda de um card partido). Parágrafo nunca se enquadra nessa exceção. *Quem confere:* `conferir A10` mede quanto a foto varia debaixo de cada título e de cada corpo, na foto como veio (sem `trat`), aceita mais variação onde ela é escura e deixa de fora o texto que está em tarja ou sobre uma `forma` cheia; `conferir E3` mede o contraste contra a cor mediana do fundo atrás do texto, com mínimo de 4,5, de 3,0 em letra de 48 pra cima e de 2,0 em letra de 60 pra cima. Um card pode passar nos dois e continuar ruim de ler, então olhe.

11. **Imagem real em vez de ilustração genérica:** a pessoa, o produto, o print, o lugar. Use as fotos que vieram, do jeito que vieram (ajuste de cor só com motivo, na seção própria). Você não busca foto em banco nem gera imagem; se falta foto pra um card, ele vira tipografia. Vídeo que a pessoa mandou entra como foto que se mexe (peça `video`, em `pecas.md`), com as regras da foto medidas no quadro parado (rosto, parte movimentada), e o corte cabe em 60 s, o que o Instagram aceita por card de carrossel, com 3 s ou mais: vídeo mais curto passa batido e parece engasgo. A proporção do vídeo fica como veio, sem cortar o quadro importante. *Quem confere:* só o olho; no vídeo, `conferir A13` avisa o corte acima de 60 s e `conferir A27` o corte abaixo de 3 s.

12. **Foto grande ou tipografia limpa.** Evite foto pequena de enfeite num canto, a não ser numa colagem, em que as fotos pequenas e grandes se sobrepõem e o conjunto é o conteúdo (`repertorio.md`). A foto ocupa o card todo ou uma parte grande dele (a metade ou a faixa de um card partido), ou então é o próprio objeto do conteúdo (o print, o produto, a planta), também grande e inteiro, numa janela. O mosaico é a exceção em que o conjunto é o conteúdo, de preferência quatro fotos num 2 × 2 (`repertorio.md`). Foto grande pede resolução: a foto de 480 px esticada no card inteiro sai borrada, e aí ela vai numa janela do tamanho que aguenta (até 1,25 vez o tamanho dela) ou você pede o arquivo maior. *Quem confere:* `conferir A26` (a foto mostrada mais de 1,25 vez maior que a resolução dela; a mensagem dá a caixa que ela aguenta); o tamanho, só o olho.

13. **O último card volta pra foto, quando sobrou foto,** e termina em pergunta ou convite, em tom de conversa. Evite o card institucional de "siga", a não ser que a copy peça: quem chegou ao fim merece uma imagem, não um cartão de visita. Capa e fecho não disputam a mesma foto. Se só uma das fotos tem rosto, ela é da capa, onde o rosto faz o trabalho de parar quem rola, e o fecho fica com a foto de atmosfera ou com a mais ampla (o lugar, a cena de longe, a figura de costas). Com duas ou mais fotos de rosto, capa e fecho podem ter rosto. Sem foto de sobra, não repita uma do miolo (o mesmo pedaço de uma foto não aparece nítido em dois cards do mesmo carrossel; pedaços bem diferentes da mesma foto, como o panorama dividido entre cards, podem, e a mesma foto também volta como fundo desfocado ou escurecido, repetida de propósito pra dar unidade ao miolo): o fecho de marca seca é só a chamada, quieta, e o de marca enfeitada reúne os elementos dela (receita `fecho`). Marca com ficha: o campo `como termina` escolhe a saída. *Quem confere:* `conferir A25` (o mesmo pedaço da mesma foto, nítido, em dois cards ou mais; a foto da colagem não conta); o resto, só o olho.

14. **Margem de 108 px nos quatro lados** (10% da largura do card), ou o `margem` da marca, **e nada quase encostando.** Texto e tarja ficam dentro dela: começam em y 108 ou abaixo e terminam em y 1242 ou antes. Texto encostado na borda parece erro e some atrás da interface do aplicativo. Com a assinatura no pé, o bloco termina pelo menos 64 px acima dela (com a arroba em y 1245, em y 1181 ou antes): colado nela, o texto parece legenda da assinatura, e o card perde o respiro de baixo. Em card com moldura, a margem se conta da borda de dentro do traço: 72 px livres dali, e nunca menos que a margem da marca. Pra painel, foto, janela, etiqueta e elemento o princípio é um só: ou sangra ou respeita a margem. Tocar a borda do card ou passar dela é decisão; ficar a 20, 60 ou 80 px dela, sem tocar, parece erro de alinhamento, e o Instagram ainda corta as bordas na grade do perfil. Só passa da margem o que sangra de propósito: a palavra gigante cortada pela borda leva `sangra: true`, e o elemento que sangra tem a caixa passando da borda. Quando falta espaço, o bloco recua ou o card se divide (regra 8): a letra não desce abaixo da escala pra caber. *Quem confere:* `conferir E7` (texto ou tarja fora da margem em qualquer dos quatro lados; texto a menos de 64 px da assinatura do pé; painel, foto, vídeo ou elemento parado entre a borda e a margem, sem contar o que fica escondido atrás da moldura com furo) e `conferir A17` (texto saindo do card sem `sangra`). O E7 é erro: barra, e a mensagem diz o x, o y ou a largura que resolve. A peça que vai na borda de propósito (a barra fina no topo, o cabeçalho de série, a faixa que encosta) leva `sangra: true`, que vale em texto, tarja, foto, vídeo, forma e desenho, e só quando a peça encosta na borda do card ou passa dela (`sangra` numa peça no meio do card é E7). É raro, e o mesmo elemento de borda se repete igual em todos os cards. Tarja, foto e painel levemente tortos (até 10 graus) contam pela caixa deles sem a rotação; a folga que o `cm editorial` deixa em volta do desenho pra sombra caber não conta.

    **E nada quase alinhado.** Escolha a grade do carrossel antes das coordenadas (a margem, as colunas, o eixo do centro) e encoste todo bloco numa linha dela. Dois blocos do mesmo card (texto, tarja, foto, vídeo, painel, desenho grande) ou começam no mesmo x, terminam no mesmo x ou se centram no mesmo eixo, ou se desencontram de vez. De 0 a 2 px é alinhado; de 3 a 23 px de diferença parece descuido e barra; de 24 px pra cima é desencontro de propósito (a tarja que pisa no cartão, a escada de blocos). Vale também pro topo de dois blocos lado a lado do mesmo tipo; texto de tamanhos diferentes (o número grande ao lado do item) se alinha pela linha de base ou pelo centro, no olho. O texto conta pela coluna: o alinhado à esquerda pelo x, o à direita pelo fim da coluna, o centralizado pelo centro dela. O que está dentro de uma caixa se alinha com o que está na mesma caixa. Ficam de fora a peça girada mais de 10 graus, a que sangra (encostando na borda), a da colagem, o objeto pequeno de junção (até 200 px) e a sombra dura (a forma do mesmo tamanho, deslocada até 24 px, atrás de uma foto, vídeo, desenho ou painel). *Quem confere:* `conferir E8` (erro: diz qual bloco mover e pra onde; fica o que está na margem ou no centro do card, senão o maior).

    **A caixa abraça o que tem dentro.** Painel (`forma` `ret` com `cor`) com texto ou foto dentro tem a mesma folga dos dois lados, a mesma em cima e embaixo, e nunca menos de 24 px: 24 de um lado e 76 do outro, ou 40 em cima e 190 embaixo, é caixa que não foi ajustada ao conteúdo. Painel que encosta na borda do card (o do card partido) é parte do card, não caixa. *Quem confere:* `conferir E9` (erro: dá a caixa que resolve, com a folga igual nos quatro lados).

    **A série usa a mesma grade.** O título começa no mesmo x em todos os cards, e a assinatura fica no mesmo lugar, com o mesmo estilo, em todos. *Quem confere:* `conferir A23` (aviso: o título que começa a 3 a 23 px do x dos outros cards) e `conferir E11` (erro: a assinatura que muda de x, de y, de estilo, ou entra num cartão ou numa tarja num card só).

    **Nada girado sem pedido.** Peça torta (tarja, etiqueta, foto, cartão, texto) só quando a pessoa pede ou a marca tem isso (`enfeite` `enfeitado`, regra 21, ou as `observacoes`). E o grupo que gira, gira junto: peças que se sobrepõem têm o mesmo `rot`, ou ficam todas retas. *Quem confere:* `conferir E10` (erro: peças que se sobrepõem com `rot` diferentes, fora a colagem) e `conferir A24` (aviso: mais de uma peça girada no card, ou peça girada em mais de dois cards, na marca que não pede).

    **Orgânico não suspende a grade.** "Orgânico", "descolado", "mais solto" não é licença pra sair da margem, quase alinhar nem girar peça. O orgânico vem da foto (luz natural, gente de verdade, o objeto em uso) e da montagem (o corte, a ordem, o respiro), com precisão no alinhamento: é a precisão que deixa o solto parecer escolha.

15. **Ritmo: card vizinho não se repete,** nem no fundo, nem no lugar do texto. Em carrossel explicativo, alterne foto, cor clara e cor escura (o acento também serve de fundo). Em carrossel em que todo card tem foto, alterne foto cheia com card partido, e com isso escuro com claro: a foto cheia pesa como escuro, e o painel do card partido costuma ser o claro. Evite três cards seguidos com o bloco de texto no mesmo lugar, e o pé do card não é o lugar padrão do texto: é só um dos lugares. A troca avisa que o assunto andou e faz a pessoa continuar passando; a repetição faz o carrossel parecer um molde preenchido. As exceções são de propósito: a série repete o conjunto de texto (e a composição, só quando as fotos têm o mesmo enquadramento: receita `lista-em-serie`), a série de foto em janela repete o fundo liso e gira o arranjo, e a história sobre fotos muda de fundo sozinha, porque a foto muda. Marca com ficha: o campo `o que alterna` diz o que ela alterna. *Quem confere:* `conferir A5` (dois cards vizinhos sem foto com o mesmo fundo liso; card com foto, em janela ou numa parte, ele não conta), `conferir A12` (quatro ou mais cards partidos seguidos: a escada foi pulada), `conferir A8` (três cards seguidos com o bloco do mesmo lado) e `conferir A7` (quatro ou mais cards do meio com o mesmo layout sem ser lista). Três blocos seguidos na mesma altura e foto cheia atrás de foto cheia, só o olho.

## Depende da marca

A identidade vem em `projeto.marca`. O motor aplica sozinho só três coisas: as cores pelo nome, as fontes pela voz e a caixa do título. Todo o resto desta seção é você que transforma em peças.

16. **Duas vozes e uma paleta: `fontes` e `cores`.** `fontes.grita` é a voz que grita (título, número, palavra-chave) e `fontes.conversa` é a que conversa (corpo, apartes, legendas). Os papéis não se trocam no meio do carrossel. `fontes.extra`, quando existe, só aparece dentro de tarja. Cores sempre pelo nome (`fundo_claro`, `fundo_escuro`, `texto_claro`, `texto_escuro`, `acento`, `acento2`), não um hex solto, pra o carrossel inteiro mudar junto se a marca mudar. Só o SVG de uma peça `desenho` não entende nome: ali vai o hex copiado de `marca.cores`. As cores trocam de função entre os cards: o acento que é tarja num vira fundo no outro. O acento claro pode ser a cor de um título grande sobre fundo claro: em letra de 60 pra cima isso é identidade, e o E3 aceita. *Quem confere:* `conferir A16` (mais de duas famílias no card; a `extra` dentro de tarja não conta) e `conferir E3` (contraste, com o mínimo de 2,0 de 60 pra cima: regra 10).

17. **Caixa do título: `titulo_caixa`.** `"alta"`, `"minusculas"` ou `"normal"`. O motor aplica a todo texto com `papel: "titulo"`, então escreva o texto como veio na copy. Em caixa alta a letra ocupa uns 12% a mais de largura e pede entrelinha fechada (de 0,9 a 1,0): o título desce um degrau de tamanho. Em `"minusculas"`, até o começo da frase fica minúsculo. Rótulo curto em caixa alta numa marca de minúsculas: `caixa: "alta"` numa peça de `papel: "detalhe"`. Evite corpo em caixa alta, a não ser que a marca escreva assim. *Quem confere:* só o olho.

18. **Como o texto fica legível quando a foto fica inteira: `legibilidade`.** É o modo padrão da marca, não o único recurso. A ordem, card a card, é sempre a mesma: primeiro o texto na área calma ou na massa escura da foto, que dispensa tudo; se o fundo ali é médio, texto claro com a sombra atrás (`apoio: "sombra"`); se o texto é longo ou a foto não ajuda, um bloco chapado (`suporte`: tarja ou painel na cor da marca, `fundo_escuro` no padrão); no miolo, sem área calma, o card partido (regra 10); e só depois, numa marca que trata a foto, película ou degradê. A foto é o que prende quem rola: sombra e bloco deixam ela inteira, e película e degradê apagam a foto sem tirar o texto de cima do assunto. Por isso o modo da marca entra quando a foto fica cheia e a área calma não basta: na capa sem área calma, e dando contraste a uma área calma ou a uma massa escura (degrau 2 da escada, em `conteudo-para-forma.md`), no miolo e no fecho. No miolo ele nunca é a saída pra foto sem área calma: essa foto parte (regra 10), a não ser a foto de textura, sem rosto e sem assunto, que aceita um cartão de leitura por cima (o `suporte` levado pro miolo: `cartao-sobre-foto`, em `repertorio.md`). E no card em que o modo da marca não serve (um parágrafo numa marca de `sombra`, um bloco no meio do card numa marca de `degrade`), use outro da tabela, quase sempre `suporte`. Tratamento é remédio, não acabamento: se a área já resolve, não aplique nada.

    | valor | o que você faz | cuidado |
    |---|---|---|
    | `sombra` | `apoio: "sombra"` em cada texto que está sobre a foto; a foto fica intacta | é uma mancha borrada só atrás do bloco: serve pra pouco texto, em fundo médio |
    | `suporte` | título ou frase curta numa `tarja`; parágrafo sobre uma `forma` de cor chapada | a caixa também não cobre o rosto, e conta como o destaque do card |
    | `escurecer` | `trat.escurecer` na foto inteira: de 0,15 a 0,3 na capa e de 0,4 a 0,6 no miolo. Mais texto, mais escuro | a capa fica sempre mais clara que o miolo; foto que já é escura leva no máximo 0,2, ou nada |
    | `degrade` | `trat.degrade` de 0,7 a 0,9, partindo da borda em que o texto está (`trat.degrade_de`: `baixo`, `cima`, `esq` ou `dir`) e sumindo a 55% da foto | só protege o bloco encostado naquela borda; bloco no meio do card pede outro modo |

    **Marca que não trata a foto.** Se a marca está com `legibilidade` `sombra` ou `suporte`, ou se as `observacoes` ou a ficha (`estilo.md`: `película: nenhuma`, ou "sem degradê", "sem película" no Nunca) dizem que a foto não leva tratamento, nenhum card leva `escurecer` nem `degrade`, nem a capa: a saída é sempre sombra, bloco chapado ou card partido. *Quem confere:* `conferir A14`.

    **A cor da película.** Só na marca que trata a foto. `escurecer` e `degrade` saem pretos se o `trat` não disser a cor. A marca pode escurecer a foto com a cor escura dela em vez de preto: `trat.cor` com `fundo_escuro`. O acento só serve de película quando ele próprio é escuro (luminância abaixo de 0,15, que é quando o branco se lê em cima dele com contraste de 5 pra cima): acento claro ou vivo tinge a foto em vez de escurecer. Preto acinzenta a foto e a tira da paleta; na cor da marca, a foto escurecida continua sendo dela. Como saber qual é: o campo `película` da ficha (`estilo.md`), ou as `observacoes` da marca, ou as referências (ao estudar referências, olhe a cor da película: preta, da marca, ou nenhuma). Na dúvida, numa marca que tem cor escura própria e fotos frias ou neutras, use a cor da marca; preto fica pra marca sem cor escura.

    Os ajustes de cor da foto (seção "Ajuste de cor da foto") vêm antes desses e não os substituem. *Quem confere:* `conferir E3`, `conferir A10` (que mede a foto sem o tratamento: escurecer mais não cala o aviso) e o olho.

19. **Quanto texto: `texto.alvo` e `texto.teto`,** em palavras por card. Marca contemplativa trabalha com umas 9; o padrão fica entre 20 e 40; conteúdo técnico ou de venda chega perto de 80. Componha mirando o alvo. Passou do teto, proponha dividir o card em dois. *Quem confere:* `conferir A4`.

20. **Assinatura: `assinatura`.** Com `nenhuma`, não ponha nada. Com `arroba`, é uma peça `texto` com `papel: "assinatura"`, de 18 a 24 px. Com `logo`, é uma peça `desenho` com `arquivo: "marca/logo.<ext>"`: o `cm marca aplicar` copia o logo pra pasta `marca/` do projeto, e o caminho exato já vem em `marca.assinatura.arquivo`. A caixa do logo tem a proporção do arquivo e de 40 a 70 px de altura. O canto é o que `posicao` manda, igual em todos os cards. A assinatura (o texto e o logo) respeita a margem da esquerda e da direita (`conferir E7`; a saída é sangrar de propósito, com `sangra`); em cima e embaixo ela mora na faixa da margem, que é o lugar do pé e do cabeçalho da série. Marca que assina em dois cantos (a arroba num canto de baixo e a profissão ou o site no outro; vem nas `observacoes`) leva duas peças de `papel: "assinatura"`, em `inf_esq` e `inf_dir`, no mesmo tamanho:

    | `posicao` | arroba (caixa com `l` 400) | logo (caixa de 160 × 60) |
    |---|---|---|
    | `sup_esq` | x 108, y 85, `alinhamento: "esq"` | x 108, y 70 |
    | `sup_centro` | x 340, y 85, `"centro"` | x 460, y 70 |
    | `sup_dir` | x 572, y 85, `"dir"` | x 812, y 70 |
    | `inf_esq` | x 108, y 1245, `"esq"` | x 108, y 1220 |
    | `inf_centro` | x 340, y 1245, `"centro"` | x 460, y 1220 |
    | `inf_dir` | x 572, y 1245, `"dir"` | x 812, y 1220 |

    São pontos de partida pra margem de 108 e pra um logo de 160 × 60. A caixa do logo tem a proporção do arquivo, porque ele é desenhado inteiro dentro dela, sem cortar; com outro tamanho de caixa (`l` × `a`), as contas são: no centro, x = 540 − l ÷ 2; à direita, x = 972 − l; embaixo, y = 1280 − a. Com outra margem, o x das pontas acompanha. A cor da arroba é a que der contraste no fundo daquele card, medido no canto em que ela cai: sobre foto, olhe a luz da foto naquele canto e escolha ali entre `texto_claro` e `texto_escuro` (passa no E3 sem película; se nenhuma das duas passa, `apoio: "sombra"` nela); o logo tem a cor que tem, e se ele some em algum fundo, avise a pessoa que falta uma versão clara (ou escura) dele. A assinatura não sai do lugar: o mesmo x, o mesmo y, o mesmo estilo e solta no card (nunca num cartão ou numa tarja só num card) em todos os cards. Onde ela cairia em cima do rosto, do texto ou do assunto, quem se move é o bloco ou o enquadramento da foto (`enq`); onde falta contraste no pé, escureça a foto ali (película ou degradê, na marca que trata foto), nunca mude a assinatura. Evite fazer ela crescer. *Quem confere:* `conferir A11` (um texto a 12 px ou menos da assinatura, e também dois blocos de texto que se cruzam em qualquer lugar do card), `conferir E7` (texto que termina a menos de 64 px da assinatura do pé: regra 14) e `conferir E11` (a assinatura que muda de lugar ou de estilo); o resto, só o olho.

21. **Quanto enfeite: `enfeite` e `cantos`.** A designer trabalha dos dois jeitos, e cada marca escolhe o seu:

    | | `seco` | `medio` | `enfeitado` |
    |---|---|---|---|
    | destaque | peso e sublinhado; e, no miolo e no fecho, a cor de acento na palavra, na letra ou no número que carrega o card, como o único destaque que grita | mais tarja ou marca-texto | mais palavra em cor no título, pílula, selo |
    | formas | um fio fino, e o que é estrutura: painel de card partido, janela de foto e a moldura da marca | tarja, caixa de contorno, fio, barra lateral | mais etiqueta, seta e sublinhado desenhados (`desenho`), forma de cor deslocada atrás de outra |
    | inclinação (`rot`) | nenhuma | nenhuma | uma peça por card, de 2 a 6 graus (até duas, com inclinações de sinais opostos, na marca que pede etiquetas e tarjas tortas); as etiquetas de uma mesma lista inclinam juntas e contam como uma |
    | emoji | só o que veio na copy | um por card, com função (❌, ✅, 👉) | pode virar adesivo na capa, até quatro |
    | elementos da marca (`marca/elementos/`) | não | um, discreto | sim, sempre que existirem: fita, clipe, textura, selo, mascote |

    `cantos: "retos"` é `raio: 0` em tudo. `"arredondados"` libera `raio` de 16 a 32 em caixas e em fotos com moldura, e pílula (`raio` maior que metade da altura) em etiquetas. Os três níveis obedecem a seção Sempre: enfeitado não é licença pra destaque sem hierarquia, nem pra texto no rosto. E no `seco` o que some é o enfeite, não a cor: no miolo e no fecho, o acento marca a única coisa que grita no card (o número do item, a palavra que fecha a frase, a chamada) e mais nada; dentro da frase, quando o card pede um destaque ali, ele continua sendo o peso (regra 6).

    **Acento na capa.** Na capa sobre foto é diferente: o título vai numa cor só, a clara, e no mesmo peso, e quem hierarquiza é o tamanho, porque uma segunda cor em cima da foto disputa com a imagem. Palavra em acento na capa só em dois casos: quando a marca diz que faz isso (campo `acento na capa` da ficha, no `estilo.md`, ou as `observacoes`), ou quando o conceito do carrossel é justamente aquela palavra ou letra e ela volta em acento nos cards seguintes.

    Inclinação é peça de conteúdo torta: tarja, etiqueta, foto, bloco de texto. Um fio ou uma divisa de fundo em diagonal, um desenho girado em quartos de volta e o painel de um card partido são estrutura e valem em qualquer nível.

    Os elementos da marca são arquivos dela (PNG ou SVG) que o `cm marca aplicar` copia pra `marca/elementos/`, dentro do projeto. Antes de compor, veja quais existem: `cm marca mostrar <nome>` traz a lista em `elementos`. Cada um entra como peça `desenho` com `arquivo: "marca/elementos/<nome do arquivo>"`. A textura que cobre o card é um `fundo` de foto com esse mesmo `arquivo: "marca/elementos/…"` (ou uma peça `foto`, pra cobrir só uma área): o `conferir` não analisa arquivo de `marca/`, então ela não gera aviso de análise. Em marca `enfeitado` que tem elementos, use os dela antes de desenhar um enfeite seu: é por eles que o carrossel é reconhecido. Elemento que tem variações (uma personagem em várias poses, um objeto em vários estados) carrega o conceito da série: uma variação por item (`conceitos.md`). Sem nada na pasta, o enfeitado se faz com formas, tarjas e `desenho` em SVG. *Quem confere:* só o olho.

    **Traço fixo da marca.** Além dos arquivos, a marca pode ter um elemento gráfico que ela desenha sempre: uma moldura de cor em volta do card, uma faixa, um canto. Ele vem no campo `traço fixo` da ficha (`estilo.md`), com a espessura medida, ou nas `observacoes` da marca, com os cards em que aparece (todos, ou só os claros), e você o desenha com `forma` nesses cards. "Cards claros" são os de fundo liso claro (tipografia, painel claro de card partido, foto em janela). Card de foto cheia, claro ou escuro, não leva a moldura (capa, miolo ou fecho), a menos que a marca diga: ali a foto vai de borda a borda, e a moldura a encolheria. A moldura é uma `forma` `ret` de 0, 0, 1080 × 1350 só com `contorno` (por exemplo `{"cor": "acento", "esp": 24}`; o traço fica pra dentro da caixa), posta depois da foto e do painel e antes do texto. É identidade, não enfeite: vale em qualquer nível, não conta como destaque, e o texto recua pra dentro dela, com 72 px livres a partir da borda de dentro do traço (regra 14).

Mais dois campos: `margem` (padrão 108) é a regra 14, e `observacoes` são recados livres da marca ("sem verde-limão", "nunca foto de comida com flash"). Leia as observações antes de compor: elas valem mais que qualquer receita daqui.

## Ajuste de cor da foto

No padrão, a foto entra como a pessoa mandou. O `trat` de uma foto (peça `foto` ou `fundo` de foto) tem cinco ajustes de cor, e cada um só entra com um motivo (a película e o degradê, que são de legibilidade, estão na regra 18):

| campo | faixa | sem ajuste | o que faz |
|---|---|---|---|
| `saturacao` | 0 a 2 | 1 | quanta cor a foto tem: 0 é preto e branco; acima de 1 a cor fica mais viva |
| `contraste` | 0 a 2 | 1 | acima de 1 afasta os tons do cinza médio (foto mais dura); abaixo, aproxima (mais lavada) |
| `brilho` | 0 a 2 | 1 | clareia (acima de 1) ou escurece (abaixo de 1) a foto inteira |
| `realces` | -1 a 1 | 0 | mexe só na metade clara: negativo acalma as áreas claras que ainda têm tom, positivo clareia mais. Branco estourado continua branco |
| `sombras` | -1 a 1 | 0 | mexe só na metade escura: positivo levanta o que está fechado, negativo fecha mais |

Os três motivos que valem:

- **Unificar uma série.** Fotos de origens diferentes (celular, estúdio, quadro de vídeo) lado a lado denunciam a colagem. Escolha a mais bonita como referência e aproxime as outras dela, em passos pequenos: `saturacao` e `contraste` entre 0,85 e 1,15, `brilho` entre 0,9 e 1,1.
- **Dar leitura.** Foto escura, em que a pessoa some: `sombras` de 0,3 a 0,6 levanta o que está fechado sem lavar o resto. Céu ou parede clara demais bem onde o texto vai: `realces` de -0,3 a -0,6 baixa um pouco o que ainda tem tom (no máximo, uns 15% no meio da metade clara). Área estourada de verdade continua branca, e ajuste nenhum salva texto em cima dela: aí entram os modos de legibilidade (regra 18). Quando dá, é melhor consertar a foto do que pôr texto claro em cima de um borrão.
- **Contraste de sentido.** O lado "errado" de uma comparação em preto e branco (`saturacao: 0`) e o "certo" em cor; a foto de antes em preto e branco e a de agora em cor. É o único caso em que o ajuste aparece, e por isso ele tem que querer dizer alguma coisa.

Estilizar não é motivo. Filtro em toda foto, cor saturada pra "dar vida" e carrossel inteiro em preto e branco por elegância tiram da foto o que ela tem de real (regra 11). Pele alaranjada e céu elétrico são o sinal de que passou do ponto. Tratamento que a ficha da marca registra (campo `tratamento`) é identidade: aplique igual em todas as fotos.

A ordem é fixa: primeiro os ajustes de cor, depois o `desfoque`, e por cima de tudo `escurecer` e `degrade`, que continuam sendo o controle de legibilidade (regra 18). Clarear ou dar contraste não protege texto nenhum: a regra 10 vale igual. Uma peça `recorte` sai igual à foto de origem dela (a primeira peça `foto` do card com o mesmo `arquivo`; se não há, o `fundo` de foto): mesmos ajustes de cor, mesmo `desfoque`, mesmo `escurecer` e mesmo `degrade`, cortados no contorno da pessoa. A pessoa recortada sempre casa com o fundo. *Quem confere:* o `conferir E3` já mede o contraste do texto contra a foto ajustada; se o ajuste ficou bom, só o olho.

## Medidas de partida

Card de 1080 × 1350 px. São pontos de partida: a foto, a fonte da marca e a quantidade de texto ajustam a partir daqui. Marca com ficha: a seção Medidas dela é o ponto de partida no lugar desta tabela; o piso de 30 no corpo continua.

**O texto ocupa o card.** O tamanho da letra sai de quanto texto o card tem: pouco texto, letra grande. Num card só de tipografia (fundo de cor, sem foto), o conteúdo ocupa de metade a dois terços da altura. Um bloco pequeno boiando num card vazio parece sobra, como se faltasse alguma coisa, e no feed letra miúda ninguém lê. Vazio só vale quando é intenção (o card quieto da receita `texto-literario`, o fecho só com a chamada), nunca quando é o que restou.

| palavras no card | título | corpo |
|---|---|---|
| até 15 | 90 a 140 | 44 a 56 |
| 16 a 30 | 68 a 96 | 40 a 48 |
| 31 a 50 | 55 a 68 | 36 a 42 |

Conte todas as palavras do card, menos a assinatura. Depois:

- **Confira pela medida.** Componha, rode `cm medir` e veja quanto da altura o bloco ocupa, do topo do primeiro texto ao pé do último. Ficou abaixo da metade? Suba os tamanhos dentro da faixa; se ainda sobrar, quebre as linhas mais curtas, pra o bloco ganhar altura. Só depois disso pense em enfeite. O `conferir A9` avisa quando o conteúdo de um card de cor ocupa menos de 38% da altura; entre isso e a metade, só o olho.
- **A razão continua.** Título ÷ corpo de 1,5 pra cima no miolo; na capa, a palavra que carrega tem de 2 a 4 vezes o resto.
- **Em card com foto, a letra não encolhe pra caber na foto.** O bloco ocupa a área calma, não a foto. Com até 30 palavras, o corpo fica no alto da faixa (de 44 pra cima), em coluna estreita, com duas a quatro palavras por linha. Se nesse tamanho o bloco não cabe na área calma, o card vira card partido: a letra não desce, e o texto não vai pra cima do assunto da foto.
- **Marca de texto pequeno por identidade é a exceção.** Marca contemplativa (`texto.alvo` perto de 10, com a regra escrita no `estilo.md` ou nas `observacoes`) mantém um tamanho só, perto de 40, e destaca por peso. Aí o A9 pode ficar, e você diz isso à pessoa em uma linha.

| item | valor |
|---|---|
| margem, nos quatro lados | 108 px |
| capa | 6 a 12 palavras, 2 a 4 linhas |
| título da capa | 75 a 170 px (palavra-chave pode ir a 200 ou mais) |
| título ÷ corpo | 1,5 ou mais no miolo, 3 ou mais na capa |
| palavras por card do meio | 20 a 40, teto 50 |
| largura da coluna de texto | 40 a 65% do card; num painel lateral de card partido, 378 (painel de 540); ao lado de uma janela, 320 a 380 |
| painel lateral de card partido | 46% a 54% do card (497 a 583 px): a palavra mais comprida do título tem que caber na coluna |
| cards por carrossel | 4 a 9, típico 5 a 7 |

O que a tabela não diz e você vai precisar:

| item | valor |
|---|---|
| entrelinha do título | 0,95 a 1,1 (0,9 a 1,0 em caixa alta; 0,8 a 0,9 no título curto sobre foto cheia, bloco compacto de 2 ou 3 linhas em minúsculas, com `espaco_letras` negativo) |
| entrelinha do corpo | 1,25 a 1,35 |
| letras por linha no corpo | 14 a 42; em card só de texto, perto de 28; sobre foto e em painel, perto de 18 |
| texto dentro de tarja | frase de apoio: 55% a 65% do título do card, de 36 pra cima, pra não ficar miúda ao lado dele; quando o que vai na tarja é o título do card (o item de uma série, a frase forte), vale o tamanho de título |
| detalhe (fonte de um dado, legenda, crédito) | 24 a 30 px |
| assinatura | 18 a 24 px, a uns 85 px do topo ou do pé |
| frase que é o card inteiro | 90 a 140 px |
| número que é o card inteiro | 280 a 400 px |
| número ou letra que carrega o item de uma série | 220 a 280 px |
| área útil na vertical | de y 108 a y 1242; com a assinatura no pé, o texto termina em y 1181 ou antes |

As receitas dão uma faixa pra cada texto. Escolha o par pela razão, não pela ponta da faixa: corpo no alto da faixa dele pede título no alto também.

Quando sair da faixa:

- **Fonte condensada na voz que grita.** A letra estreita pesa menos no mesmo tamanho: o título sobe até uns 20% acima da faixa, e o corpo acompanha pra manter a razão.
- **Caixa alta.** É o contrário: o título desce um degrau (regra 17), uns 15% abaixo da faixa (até 46 no card de 31 a 50 palavras), com a razão caindo até 1,25. A maiúscula ocupa a altura inteira da letra e uns 12% a mais de largura, então pesa como uma minúscula bem maior e precisa caber nas mesmas linhas.
- **Dois blocos iguais dividindo o card** (as duas frases da receita `comparacao`). Cada um fica de 64 a 84, abaixo da faixa do card, porque os dois dividem a altura.
- **Conjunto fixo de uma série.** Na série (receita `lista-em-serie`, forma `foto-em-janela`), os tamanhos são os do card mais cheio, dentro da faixa dele, e valem pra todos: o card com menos texto não cresce, porque é o conjunto igual que faz a série. Se isso deixa o corpo abaixo de 40 e os outros cards com muito branco, a janela cresce antes de o corpo encolher (seção `foto-em-janela`).
- **Card enfeitado cheio.** A escala vale pra card de tipografia e pra card de foto simples. No card de marca `enfeitado` em que a foto divide o espaço com etiqueta, faixa de nome e elemento da marca, o corpo cede e fica de 34 a 38, mesmo com pouco texto, e a etiqueta do item vai de 130 a 150.

O que não muda em caso nenhum: corpo nunca abaixo de 30 (E2). E evite o quarto tamanho no card (A1).

## Evite

23. **Numeração de card ("1/7"), "arrasta pro lado", barra de progresso.** Evite, a não ser que a copy traga: são muletas de interface; quem faz passar pro próximo card é o conteúdo. Número só quando é conteúdo ("2. Troque o suco"), e linha que avança só quando o carrossel é um processo e ela marca as etapas dele (receita `processo`). Se a copy termina a frase da capa com ">" ou "→", mantenha: é texto dela. *Quem confere:* só o olho.

24. **Texto justificado.** Não existe aqui: em coluna estreita ele abre buracos entre as palavras. *Quem confere:* o esquema já garante (`alinhamento` só aceita esquerda, centro e direita).

25. **Parágrafo longo e marcador de bolinha.** Evite: corpo corrido fica em até 5 linhas; passou, divide. As exceções são duas, escritas nas receitas: a coluna estreita ao lado de uma janela vertical vai até 14 linhas, porque a coluna comprida acompanha a janela comprida (seção `foto-em-janela`), e o painel do item enfeitado vai até 6 (receita `lista-em-serie`). Verso não é corpo corrido (receita `texto-literario`). Lista vira objeto: barra, caixa, etiqueta, fio (receita `lista-no-card`). Em marca `medio` ou `enfeitado`, um sinal com função (✅, →, o número) pode abrir o item. Bolinha, só se a copy veio com ela. *Quem confere:* só o olho.

26. **Fundo branco puro.** Evite, a não ser que a marca seja branca: o claro é creme ou off-white, branco puro estoura na tela e parece documento. Use `fundo_claro`; se o `fundo_claro` da marca for `#ffffff`, avise a pessoa em vez de trocar por conta própria. Branco em texto e em caixa pequena pode. *Quem confere:* só o olho.

27. **Foto de banco com gente genérica.** Rosto que ninguém conhece não cria confiança. Só entram as fotos que a pessoa mandou. *Quem confere:* só o olho.

28. **Card final institucional, com logo grande e "curta e siga".** O fecho entrega a conclusão, devolve a pergunta ou faz o convite que a copy trouxe, em tom de conversa (receita `fecho`). Quando ele é só a chamada, é a da copy, quieta, e não um cartão de visita. *Quem confere:* só o olho.

29. **Mais de duas famílias de fonte no card.** Evite, a não ser que o card precise de uma terceira voz de propósito (um print, uma colagem de recortes): são as duas vozes da marca, e a terceira (`fontes.extra`) vai dentro de tarja. *Quem confere:* `conferir A16`.

30. **Degradê colorido, 3D, brilho, sombra pesada.** Evite, a não ser que a marca peça: envelhecem o design e brigam com a foto. O único degradê que existe é o de legibilidade (`trat.degrade`, preto ou na cor escura da marca, e só na marca que trata a foto) e a única sombra é a mancha de `apoio: "sombra"`. Fundo é cor chapada ou foto. *Quem confere:* só o olho (o risco mora dentro de um `desenho`).

31. **Recorte com borda branca de adesivo.** Pessoa e objeto recortados vão rentes, sem contorno branco grosso e sem o fundo branco quadrado da foto de produto; a sombra, quando tem, é suave e assada. *Quem confere:* `conferir A21`.

32. **Card de texto em fundo saturado chapado, na marca de papel claro.** Na marca que pede papel claro (as `observacoes` dizem "fundo claro", "papel claro", "colagem editorial" ou "sem fundo saturado"), o card de texto fica no papel; a cor forte vai pro marca-texto, pras etiquetas e pras fotos. A capa e o card moldura (pastel com janela clara por cima) podem ter cor. *Quem confere:* `conferir A22` (mede a borda do card; card com foto do conteúdo não conta).

## O que só o olho pega

Depois de `cm medir` e de `cm conferir` sem erro (e com cada aviso decidido), abra a folha do `cm previa` e passe por esta lista, card por card. Corrija e gere de novo antes de mostrar.

- Tem texto em cima do objeto principal da foto (o que não é rosto)?
- O bloco está numa área calma ou numa massa escura, ou só passou no contraste em cima de uma área confusa? O ponto de interesse da foto ficou livre?
- A capa tem uma coisa grande pra ler em um segundo? Em miniatura, dá pra saber do que é o carrossel?
- Cada card tem um ponto de entrada só? Tape o destaque que manda com o dedo: o que sobrou apoia ele, ou disputa? Em card que tem título, número gigante ou tarja, o corpo está liso, sem negrito no meio?
- As quebras de linha seguem a frase? Ficou palavra sozinha na última linha, ou artigo pendurado no fim de uma?
- A coluna está estreita, ou o texto vai de margem a margem?
- O bloco muda de lugar entre os cards conforme a foto, ou está sempre no mesmo canto, ou sempre no pé? (O A8 só pega três seguidos do mesmo lado; a altura é com você.)
- Olhando a folha inteira, a sequência alterna, ou dois vizinhos se confundem? Foto cheia atrás de foto cheia, do começo ao fim, pede um card partido no meio. E card partido atrás de card partido pede a volta às fotos: alguma tem área calma (o A12 só pega quatro seguidos).
- A foto que é o conteúdo (print, produto, capa de livro) aparece inteira, sem corte e sem texto por cima?
- No card partido, o assunto da foto aparece inteiro na parte dela? Algum rosto encosta na emenda?
- Na série, o conjunto de texto é idêntico de um card pro outro (mesmas peças, tamanhos e pesos; só o acento pode trocar com o fundo)?
- Se só uma foto tem rosto, ela está na capa?
- Em card sem foto, o texto ocupa de metade a dois terços da altura? Bloco pequeno boiando num card vazio é letra pequena pra pouco texto: suba o tamanho (seção "Medidas de partida").
- Em card com foto, o vazio é de propósito (respiro em volta do bloco) ou é sobra (tudo espremido num canto e a área calma sem uso)?
- O motivo do conceito aparece na capa e volta no fecho? Ele compete com o texto?
- As fotos parecem da mesma série? Alguma ficou com cara de filtro?
- A película das fotos escurecidas está na cor que a marca usa (preta, ou a cor escura dela), ou não existe na marca que não trata a foto, e os cards de foto cheia (capa, miolo e fecho) estão sem a moldura dos cards claros?
- A assinatura está no mesmo lugar em todos os cards e não encosta em nada? O bloco respira em cima, embaixo e acima dela?
- Algum painel, foto, etiqueta ou elemento ficou quase encostando na borda, sem sangrar nem recuar pra margem?
- Cada objeto recortado do card tem a ver com o texto daquele card? Objeto que não é de nenhuma frase sai (o vazio fica como respiro).
- A pessoa na capa está na foto de hoje? Foto antiga dela na capa, só se ela pediu.
- Este carrossel parece feito pra esta copy, ou serviria pra qualquer outra? Se serviria, falta conceito (`conceitos.md`), ou a receita errada foi usada.
