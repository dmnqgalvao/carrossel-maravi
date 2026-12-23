# Linguagens de design

`repertorio.md` traz formas de montar **um card**. Este arquivo vem um degrau acima: a **linguagem** do carrossel inteiro. Ela é o sistema que faz dez cards parecerem do mesmo designer: como a letra se comporta, como a foto é tratada, onde mora o vazio, que elemento gráfico volta. A forma de cada card muda; a linguagem não.

Sem linguagem escolhida, o carrossel vira a soma de cards bem resolvidos um por um, mas sem cara. Com ela, até um card só de texto já diz de quem é.

Como usar:

- **Uma linguagem por carrossel**, escolhida junto com o conceito (`conceitos.md`). Nos três caminhos, cada caminho pode vir numa linguagem diferente: é o jeito mais rápido de os três serem diferentes de verdade. Escreva o nome dela na frase do conceito (`cm conceito "$PRJ" "… · linguagem: grade-suica"`).
- **A marca manda.** A linguagem usa só as fontes, as cores e o nível de enfeite da marca (`seco`, `medio`, `enfeitado`), e a ficha de estilo (`cm referencia estilo`) vale por cima dela. Linguagem que pede o que a marca não tem (uma serifa, uma segunda cor forte) é a linguagem errada pra essa marca: escolha outra.
- **As regras continuam.** Capa de foto cheia (regra 3), margem de 108, dois ou três tamanhos de texto, texto fora do rosto, contraste. A linguagem decide **como** o título assenta na foto e **que** elemento volta, nunca dispensa o que o `conferir` barra.
- **Quando não escolher:** no "faz igual a esse post" a linguagem é a do post, e no ajuste de um carrossel que já existe ela é a que ele já tem.
- **Pela ordem:** primeiro o conteúdo de cada card (`conteudo-para-forma.md`), depois a linguagem do carrossel (aqui), depois uma ou duas formas do repertório que conversem com ela.

Cada linguagem diz: como se reconhece, por que funciona, com que peças se monta, o que se repete e o que varia nos cards, pra que marca e conteúdo serve, e o erro que mata.

## grade-suica

**Reconhece:** fundo claro liso, uma cor forte e o preto. Texto encostado à esquerda, sem centralizar nada. Blocos de cor chapada encaixados numa grade que quase dá pra ver. Informação miúda (data, número, rótulo) arrumada em colunas pequenas, como num cartaz de exposição.

**Por que funciona:** a ordem é o enfeite. O olho percebe a grade sem ver as linhas, e tudo parece decidido, nada parece colocado.

**Monta com:** duas colunas de 412 (x 108 e x 560) ou quatro de 186 com calha de 40. Título grande, em caixa alta ou minúscula conforme a marca, com `espaco_letras` de −0,03 a −0,05 e entrelinha de 0,9. `forma` `ret` cheia na cor de acento, com largura de 1, 2 ou 4 colunas e sempre começando numa coluna. Fios (`linha`, 2 px) separando os blocos. Detalhes de 24 a 28 em colunas estreitas.

**No carrossel:** a grade, o fio e a posição do título não mudam. O bloco de cor muda de coluna e de tamanho a cada card, como uma peça que anda pelo tabuleiro.

**Serve:** marca `medio`, tom sério ou de autoridade. Conteúdo com dado, data, lista, passo a passo, programação. Em marca `seco` não entra bloco de cor: a grade se faz só com fio, alinhamento e foto em janela.

**Cuidado:** bloco que não começa numa coluna, ou título centralizado "pra variar": quebra a linguagem inteira. Foto em janela também segue a grade (largura de 2 ou 4 colunas).

## letra-estrutura

**Reconhece:** uma letra, um número ou uma palavra tão grande que vira a arquitetura do card. Ela sangra pelas bordas, e o resto da informação mora nos vãos dela: dentro da barriga do "A", entre as pernas do "M", ao lado do "2".

**Por que funciona:** escala extrema para o dedo no feed. E a letra deixa de ser lida como texto e passa a ser vista como forma.

**Monta com:** letra ou número de 500 a 1200 px; palavra inteira de 300 a 520, como na `palavra-que-sangra`, porque maior que isso ela não se lê. `texto` com `sangra: true`, entrelinha 0,8, `espaco_letras` negativo. O desenho da letra ocupa uns 70% do `tam` e começa abaixo do `y`: pra ela sangrar pelo topo, o `y` vai negativo (num `tam` de 1100, perto de −250); rode `cm medir` e olhe a prévia. O texto do card (corpo no tamanho da tabela de Medidas, de 40 pra cima; detalhe de 24 a 30) posto nos espaços vazios da letra, alinhado numa borda dela, não no meio do nada. Na capa com foto de gente, a pessoa recortada (`recorte`) na frente da palavra dá profundidade: essa travessia só vale na capa (regra 1).

**No carrossel:** cada card do miolo tem a sua letra ou o seu número gigante (o número do item, a inicial da palavra que manda), sempre na mesma fonte e no mesmo peso, com o texto pequeno sempre no mesmo canto. É a versão "carrossel inteiro" da forma `palavra-que-sangra` (`repertorio.md`).

**Serve:** listas numeradas, contagens, anúncios ("abriu", "volta", "novo"), marca com fonte de título forte. Pouco texto por card (até 25 palavras).

**Cuidado:** a letra gigante não pode cair em cima do rosto. Corpo pequeno espremido num vão estreito demais vira legenda: o vão tem que ter pelo menos 380 de largura.

## vazio-que-fala

**Reconhece:** um assunto pequeno (uma pessoa, um prédio, um objeto) num campo enorme de céu, parede, chão ou cor. O vazio ocupa de 60% a 80% do card. O texto é curto e pequeno, encostado numa ponta.

**Por que funciona:** o vazio é o luxo e a calma. Num feed lotado, o card quieto é o que se destaca.

**Monta com:** foto cheia escolhida ou enquadrada (`enq` com `zoom` e o ponto deslocado) pra deixar o assunto num terço do card e o resto livre. Título de 75 a 100, uma ou duas linhas, no vazio, a 108 da borda (menor só na marca de texto pequeno por identidade: `regras.md`, Medidas). Nada de painel, tarja ou sombra: o vazio já dá o contraste. No card sem foto, a mesma ideia com fundo de cor e uma peça pequena.

**No carrossel:** o assunto muda de lugar de card a card (canto de baixo, depois o de cima, depois o centro), e o texto fica sempre do lado oposto ao assunto. A distância até a borda não muda.

**Serve:** arquitetura, imóvel, moda, bem-estar, marca premium, frase de reflexão. Fotos com céu ou parede lisa.

**Cuidado:** é o oposto da regra "o texto ocupa o card", e por isso só vale quando o vazio é a foto. Card de cor com um título pequeno boiando é sobra, não linguagem (A9). Texto miúdo demais some no celular: o título não desce da faixa.

## monocromatico

**Reconhece:** o card inteiro numa família de cor só. Fundo laranja, objeto laranja, sombra laranja mais escura, título laranja mais claro ou branco. Ou tudo em vermelho, tudo em verde.

**Por que funciona:** a cor vira a marca. O olho lê a mancha antes de ler qualquer coisa, e a série no perfil vira um bloco reconhecível.

**Monta com:** fundo de cor da marca; o produto recortado (`cm recorte objeto`) por cima, grande, numa peça `desenho`, de preferência com a foto feita num fundo parecido. Texto na cor mais clara ou mais escura da mesma família, ou branco se a paleta tiver. `trat` de `saturacao` e `brilho` só pra aproximar a foto do tom, nunca película colorida em marca que não trata foto (regra 18).

**No carrossel:** a cor dominante é a mesma em todos; o objeto muda de escala e de posição. Variação permitida: um card em negativo (fundo escuro da família, objeto claro) pra marcar a virada.

**Serve:** produto, embalagem, bebida, cosmético, lançamento. Marca com uma cor forte e fotos de estúdio.

**Cuidado:** contraste. Título claro sobre tom médio da mesma cor costuma reprovar no E3: escureça o fundo ou passe o título pro branco. Duas cores fortes no mesmo card já é outra linguagem.

## revista

**Reconhece:** cara de capa e de miolo de revista. Um cabeçalho fixo no topo (o nome da série, o número, a data), a chamada grande, uma linha fina de informação. No miolo, colunas de texto com capitular, uma frase solta em destaque gigante, uma palavra deitada na vertical na borda.

**Por que funciona:** a pessoa já sabe ler revista. A linguagem empresta essa confiança e faz o carrossel parecer curado, não "post".

**Monta com:** cabeçalho de 24 a 30 (é um detalhe) em caixa alta com `espaco_letras` 0,08, no topo, a 108 da borda, repetido em todos os cards (`sangra` só se ele encosta de propósito). Título em serifa se a marca tiver (é aqui que a serifa brilha). Capitular: a primeira letra do corpo num `texto` à parte, três linhas de altura, alinhado à coluna, só no card de texto que não tem título (ela ocupa o lugar dele). Palavra vertical: `texto` com `rot` 270, encostado na margem, no mesmo tamanho do cabeçalho. Fio fino sob o cabeçalho. A conta continua de três tamanhos por card: cabeçalho, título (ou capitular) e corpo (A1).

**No carrossel:** o cabeçalho e o fio não mudam. A capa é a capa da revista (foto cheia + cabeçalho + chamada); o miolo alterna página de texto e página de imagem; o fecho é a contracapa.

**Serve:** conteúdo longo, entrevista, bastidor, curadoria, lista comentada, marca editorial ou de moda.

**Cuidado:** colunas de corpo com menos de 30 px pra caber "como na revista" barram no E2. Se o texto não cabe, vira mais um card. A palavra vertical é uma por card, no máximo.

## folha-de-dados

**Reconhece:** densidade organizada. Fios separando colunas, rótulos curtos em caixa alta, números alinhados, cara de jornal, rótulo de embalagem, cardápio ou tabela nutricional. A informação é o próprio visual.

**Por que funciona:** parece documento de verdade, e documento parece verdade. Quem gosta de dado salva.

**Monta com:** fundo claro (papel) e uma cor de texto, mais o acento num só elemento. `linha` de 2 px entre os blocos e `ret` de 4 de largura como fio vertical entre colunas. Rótulos de 24 a 28 em caixa alta, valores no corpo (30 pra cima) ou no título quando o número é o assunto. Cabeçalho de jornal no topo: o nome da série grande, com fio grosso embaixo.

**No carrossel:** a mesma estrutura de tabela em todos, com outro conteúdo dentro, como páginas do mesmo relatório. O dado que manda no card ganha o tamanho de título e o acento.

**Serve:** comparativo, preço, antes e depois em número, ficha de produto, cronograma, resultado, "o que tem dentro".

**Cuidado:** é a linguagem que mais tenta encolher a letra. Mais de três níveis de tamanho vira bagunça (A1), e mais de 40 palavras por card pede outro card. Densa não é apertada: os fios precisam de respiro de pelo menos 24 de cada lado.

## moldura-tecnica

**Reconhece:** uma imagem ou um título no meio e, nos cantos, microtexto técnico: o nome da série, a categoria, o número do item, a data ou o lugar. Fios finos, cruzes de registro (+) nos cantos, colchetes em volta de uma área. Cara de ficha técnica, de interface, de prancha de projeto.

**Por que funciona:** os cantos ancorados enquadram o card sem moldura de verdade, e o microtexto dá sensação de método, de coisa pensada.

**Monta com:** quatro textos de detalhe (24 a 26, caixa alta, `espaco_letras` 0,1, `voz` `conversa`; a mono da marca, que é `extra`, só dentro de tarja), um em cada canto da área segura (108 da borda). Com assinatura no pé, os dois de baixo terminam em y 1181 (E7) ou a moldura fica só nos dois cantos de cima. Cruz de registro e colchete em `desenho` SVG, traço de 2 px na cor do texto. O conteúdo do card no centro, no tamanho normal da receita. O que vai nos cantos vem da copy ou do próprio carrossel (o nome da série, o número do item numa lista numerada): você não inventa coordenada, e numeração de card ("3/7") só se a copy trouxer (regra 23).

**No carrossel:** os cantos são idênticos em posição e estilo em todos os cards; só o número do item anda, quando a copy é uma lista numerada. O centro muda livre.

**Serve:** tecnologia, estratégia, método, curso, arquitetura, marca `seco` que quer parecer precisa.

**Cuidado:** os cantos não são a assinatura: se a marca já tem assinatura num canto, a moldura usa os outros três e não disputa com ela (E11). Microtexto abaixo de 24 não se lê no celular.

## pb-com-uma-cor

**Reconhece:** foto em preto e branco de alto contraste e uma única cor forte: no título, numa faixa, num bloco que tapa parte da foto. Tudo o mais é preto, branco e cinza.

**Por que funciona:** o P&B une fotos de origens diferentes numa série só, e a cor sozinha vira o grito do card.

**Só quando:** a marca trata a foto assim (campo `tratamento` da ficha, ou as `observacoes`), a pessoa pediu, ou o P&B quer dizer alguma coisa (o passado, a memória). Carrossel inteiro em P&B só por elegância a seção "Ajuste de cor da foto" de `regras.md` não deixa.

**Monta com:** `trat` `saturacao` 0 e o contraste da ficha (sem ficha, de 1,1 a 1,2), igual em todas as fotos. O acento da marca numa `ret` cheia que corta a foto (sem cobrir rosto) ou na palavra que manda do miolo. Na capa sobre foto, o título fica numa cor só, a clara (regra 21, "Acento na capa"): ali a cor entra no bloco, ou não entra.

**No carrossel:** todas as fotos em P&B com o mesmo tratamento; a cor aparece uma vez por card, sempre no mesmo papel (sempre o bloco, ou sempre a palavra que manda).

**Serve:** marca que já é P&B, música, esporte, moda urbana, manifesto, retrospectiva.

**Cuidado:** não serve pra produto cuja cor é o que vende (comida, maquiagem, roupa colorida). Duas cores de acento quebram a linguagem.

## geometria-chapada

**Reconhece:** campos grandes de cor chapada e formas simples gigantes (um círculo, meio círculo, uma faixa diagonal, um quadrado) atrás ou em volta do título. A forma às vezes sangra pra fora do card.

**Por que funciona:** forma grande e simples para o dedo como uma foto pararia, e é fácil de repetir com variação.

**Monta com:** `forma` `elipse` ou `ret` cheia, grande (de 600 a 1400), sangrando por uma borda com `sangra: true`, na cor de acento sobre o fundo da marca. O título por cima, encostado na margem, com contraste conferido contra a forma e contra o fundo. Foto, quando entra, numa janela que se encaixa na forma.

**No carrossel:** a mesma forma em todos, mudando de posição e de tamanho, ou uma forma que atravessa a emenda entre dois cards (`repertorio.md`, as formas que cruzam o card).

**Serve:** marca `medio` ou `enfeitado` com cores fortes, evento, lançamento, educação, conteúdo leve. Bom quando faltam fotos.

**Cuidado:** título que fica metade sobre a forma e metade sobre o fundo perde contraste numa das metades. Mais de duas formas por card vira enfeite (o filtro de `conceitos.md`).

## janela-recortada

**Reconhece:** a foto vista através de uma forma: círculo, pílula, arco de janela. Várias fotos, cada uma na sua forma, lado a lado, como vitrais ou molduras.

**Por que funciona:** a forma dá ritmo e delicadeza, e junta fotos diferentes numa família.

**Só quando:** a marca tem janela redonda ou em arco (ficha ou `observacoes`) ou a pessoa pede. Marca de `cantos: "retos"` é `raio: 0` em tudo, e a de cantos arredondados vai de 16 a 32 (regra 21): o círculo e o arco passam disso.

**Monta com:** peça `foto` com `raio`. Círculo: caixa quadrada (`l` igual a `a`) e `raio` igual à metade. Pílula: `raio` igual à metade da largura numa caixa em pé. Arco: a pílula com a ponta de baixo passando da borda do card (`sangra: true`), pra a borda cortar a parte redonda de baixo. Duas ou três janelas com a mesma largura e o mesmo espaço entre elas.

**No carrossel:** a mesma forma de janela em todos, mudando quantas janelas aparecem (uma grande, depois três pequenas). O texto sempre na mesma faixa do card.

**Serve:** marca delicada, gastronomia, decoração, viagem, coleção de produtos, depoimentos com foto de rosto (círculo).

**Cuidado:** misturar formas (um círculo aqui, um arco ali) desmancha a família. Rosto cortado pela curva da janela: ajuste o `enq` antes.

## ritmo-de-repeticao

**Reconhece:** a mesma palavra, o mesmo objeto ou a mesma foto repetidos, mudando uma coisa de cada vez: o tamanho, a cor, o corte. Três caixas iguais em três cores, a palavra escrita cinco vezes diminuindo, o nome em cima e embaixo do card.

**Por que funciona:** repetição é ritmo, e ritmo prende. A variação dentro da repetição conta uma pequena história sem precisar de texto.

**Monta com:** a mesma peça copiada com a mesma largura e a mesma distância entre as cópias. A palavra repetida no mesmo tamanho, mudando de cor entre o acento e a cor de texto (nunca até a cor do fundo: a última cópia some e o E3 barra), ou em no máximo três tamanhos, que é o teto do card (A1). A mesma foto em duas ou três janelas com cortes diferentes (`enq` diferente).

**No carrossel:** a repetição acontece também entre os cards: o mesmo título-rótulo em todos, ou a mesma foto que aproxima card a card (de longe, de perto, o detalhe).

**Serve:** linha de produto em várias cores, variações de um mesmo serviço, antes, durante e depois, ênfase de uma palavra ("de novo", "todo dia").

**Cuidado:** repetição que não muda nada é cópia, não ritmo. E a repetição conta como um elemento: o resto do card fica quieto.

## luz-de-vitrine

**Reconhece:** fundo escuro ou de cor profunda, um feixe de luz, um objeto pequeno no centro, em pedestal (pedra, madeira, tecido). Nome ou frase curta em serifa fina, pequena, centralizada, com letras abertas.

**Por que funciona:** é a gramática da joalheria e do perfume. Pouco elemento, muita luz, muito silêncio: o objeto parece caro.

**Monta com:** foto cheia escura com o objeto no centro (a foto é quem faz a linguagem: sem ela, não force). Título centralizado no eixo x 540, de 75 a 110 numa voz fina, em uma ou duas linhas, `espaco_letras` de 0,04 a 0,12, na cor clara da marca; corpo, quando houver, de 40 pra cima. Nenhum painel, nenhuma forma, nenhum ícone.

**No carrossel:** o mesmo escuro e a mesma posição de texto em todos; o objeto muda. Um card de detalhe (o objeto bem de perto) quebra o ritmo no meio.

**Serve:** joia, relógio, perfume, vinho, cosmético premium, peça artesanal.

**Cuidado:** foto clara não vira vitrine com película: é outra linguagem. Peso grosso e muita palavra destroem o silêncio: até 15 palavras por card.

## Recursos de composição que valem em qualquer linguagem

- **Escala extrema:** o maior elemento do card com dez vezes o tamanho do menor. Na capa, a palavra que manda gigante e o resto miúdo funciona mais que tudo médio.
- **Texto vertical na borda:** uma palavra curta (o nome da série, a categoria) com `rot` 270, encostada na margem esquerda, ou 90 na direita, de 26 a 40. Uma por card, e na mesma borda em todos.
- **Quatro cantos ancorados:** quando o centro é imagem, informação pequena nos cantos da área segura segura o card sem moldura (base da `moldura-tecnica`).
- **Eixo central simétrico:** tudo no x 540, título, foto e assinatura. Lê como luxo e cerimônia; não misture com bloco encostado à esquerda no mesmo card.
- **Corte que sai do card:** a foto, a forma ou a letra que passa da borda faz o card parecer pedaço de algo maior e convida o arrasto. Sempre de propósito (`sangra`), nunca quase encostando (E7).
- **Pessoa na frente da palavra:** na capa, a palavra gigante atrás e a pessoa recortada por cima, em qualquer linguagem que tenha foto de gente. Só na capa (regra 1).

## Como escolher

| a marca e o conteúdo pedem | comece por |
|---|---|
| autoridade, dado, método | `grade-suica`, `folha-de-dados`, `moldura-tecnica` |
| lista numerada, anúncio, pouco texto | `letra-estrutura`, `geometria-chapada` |
| premium, calma, arquitetura, moda | `vazio-que-fala`, `luz-de-vitrine` |
| produto com cor forte | `monocromatico`, `ritmo-de-repeticao` |
| conteúdo longo, curadoria, bastidor | `revista` |
| marca que trata a foto em P&B | `pb-com-uma-cor` |
| fotos de origens diferentes lado a lado | `janela-recortada` (com as fotos aproximadas: `regras.md`, unificar uma série) |
| marca leve, delicada, coleção | `janela-recortada`, `geometria-chapada` |

Duas marcas do mesmo nicho podem e devem cair em linguagens diferentes. E a mesma marca troca de linguagem entre um carrossel e outro: o que se repete de um post pro outro é a identidade (fontes, cores, assinatura), não a linguagem.
