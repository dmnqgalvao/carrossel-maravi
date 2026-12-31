# Campos de card, fundo e peça

Página de consulta pra hora de escrever o `cards.json`: todo campo que o projeto aceita, os valores, o padrão e pra que serve. O que fazer com cada um é assunto de `regras.md` e de `conteudo-para-forma.md`.

- Medidas em px do card, que tem 1080 × 1350, com a origem no canto de cima à esquerda.
- Cor é um nome da paleta da marca (`fundo_claro`, `fundo_escuro`, `texto_claro`, `texto_escuro`, `acento`, `acento2`) ou um hex `#rrggbb`. Use o nome (regra 16).
- Campo opcional que fica de fora vale o padrão. Campo obrigatório que falta, ou valor fora da lista, faz o `cm compor` recusar o arquivo e dizer qual é.
- Campo com o nome errado não dá erro: é ignorado em silêncio, e a peça sai com o padrão. Se um ajuste "não pegou", confira a grafia aqui.

## Card

| campo | valores | padrão | pra que serve |
|---|---|---|---|
| `papel` | `capa`, `meio`, `fecho` | obrigatório | o lugar do card no carrossel; o `conferir` usa (A6 na capa sem foto e sem elemento da marca, A7 no meio, e o A9 não mede o fecho) |
| `tipo` | texto livre | vazio | o nome da receita do conteúdo. Dois valores mudam o `conferir`: `lista` marca um card de série (o A7 e o A8 não o contam) e `texto-literario` dispensa o A9 |
| `fundo` | objeto (seção seguinte) | cor `fundo_claro` | o que fica atrás de todas as peças |
| `pecas` | lista de peças | lista vazia | a ordem é a camada: a primeira fica mais ao fundo |
| `id` | 1 a 40 letras sem acento, números, `-` ou `_` | o `cm compor` dá (`c1`, `c2`…) e imprime, uma linha por card: `c3 meio: p1 foto, p2 forma, p3 texto` | não escreva. É por ele que `cm card` e `cm peca` acham o card (`folha` é reservado) |

O `cards.json` que você entrega ao `cm compor` é só a lista de cards. O resto do `projeto.json` é o motor que escreve: `versao`, `nome`, `formato` (um objeto com `l` e `a`, 1080 e 1350), `marca` (vem do `cm marca aplicar`), `conceito`, `ideia` e `sem_ideia` (vêm do `cm conceito`), `caminhos` e `caminho` (os rascunhos e o escolhido, do `cm caminhos`, ou `misturado` quando o `cm compor` veio sem escolher), `revisao` (o que a revisão de diretora de arte achou e mudou: `achou`, `mudou`, `mais_fraco` e `quando`, do `cm revisar`) e `cards`.

## Fundo

| campo | valores | padrão | pra que serve |
|---|---|---|---|
| `tipo` | `cor`, `foto` ou `video` | obrigatório | cor chapada, ou uma foto (ou um vídeo) cobrindo o card inteiro |
| `cor` | cor | obrigatório no fundo de cor | num card partido, é a cor do painel; na foto em janela, o fundo liso que a série repete |
| `arquivo` | caminho dentro do projeto | obrigatório no fundo de foto | `fotos/nome.jpg`, como o `cm fotos` listou; ou a textura da marca, `marca/elementos/nome.png` (essa o `conferir` não analisa) |
| `enq` | objeto | centro, sem zoom | o enquadramento, igual ao da peça foto |
| `trat` | objeto | sem tratamento | o tratamento, igual ao da peça foto |
| `ideia` | `true` ou `false` | `false` | `true` quando a foto de fundo é a ideia visual (igual ao da peça) |

O fundo de vídeo (`tipo: "video"`) leva os campos da peça `video` (`arquivo`, `enq`, `trat`, `inicio`, `fim`, `quadro`, `som`) e cobre o card inteiro.

Trocar o `tipo` do fundo com `cm card mudar` substitui o fundo inteiro. Foto que ocupa só uma parte do card (card partido, foto em janela) não é fundo: é peça `foto`.

## Toda peça

| campo | valores | padrão | pra que serve |
|---|---|---|---|
| `tipo` | `texto`, `foto`, `recorte`, `forma`, `tarja`, `desenho`, `video` | obrigatório | não muda depois: pra trocar, remova a peça e adicione outra |
| `x`, `y` | número | obrigatórios | o canto de cima à esquerda da caixa (na tarja, o `x` depende da `ancora`) |
| `l` | número | obrigatório; na tarja, 0 | a largura da caixa. No texto, é a largura da coluna: a linha quebra nela |
| `a` | número | obrigatório em foto, vídeo, recorte, forma e desenho (maior que 0 e até 10000; a linha pode ter 0) | a altura da caixa. Em texto e tarja, deixe de fora: o `cm medir` grava a altura real |
| `rot` | graus, no sentido horário | 0 | gira a peça em volta do centro dela |
| `id` | como o do card | o `cm compor` dá: `p1`, `p2`… | não escreva |
| `ideia` | `true` ou `false` | `false` | `true` na peça que carrega a ideia visual (o dominó, o bilhete, a foto do objeto). Na capa, alguma peça (ou o fundo) leva: sem nenhuma, o `conferir A15` avisa |
| `colagem` | `true` ou `false` | `false` | marca as peças que o `cm colagem` pôs: rodar de novo troca só elas. Não escreva à mão |
| `sangra` | `true` ou `false` | `false` | a peça vai na borda de propósito (a barra fina no topo, o cabeçalho de série, a faixa que encosta): o E7 e o E8 deixam passar. Só vale se a peça encosta na borda do card ou passa dela: `sangra` numa peça no meio do card é E7. Vale em texto, tarja, foto, vídeo, forma e desenho. Raro, e o mesmo elemento de borda se repete igual em todos os cards |

## Texto

| campo | valores | padrão | pra que serve |
|---|---|---|---|
| `trechos` | lista com pelo menos um trecho | obrigatório | o texto, em pedaços que mudam de voz, peso ou cor |
| `tam` | número | obrigatório | o tamanho da letra, em px |
| `papel` | `titulo`, `corpo`, `detalhe`, `assinatura` | obrigatório | `titulo` recebe a caixa da marca (`titulo_caixa`); `corpo` não desce de 30 (E2); `detalhe` é legenda, fonte de dado, rótulo; `assinatura` fica fora das contas de palavras e de tamanhos. O A10 só mede `titulo` e `corpo` |
| `entrelinha` | número | 1.2 | altura da linha, em vezes o `tam` |
| `alinhamento` | `esq`, `centro`, `dir` | `esq` | pra que lado as linhas encostam dentro da largura `l` |
| `caixa` | `normal`, `alta` | `normal` | `alta` põe a peça em maiúsculas, em qualquer papel. No `titulo`, quem manda é a marca |
| `espaco_letras` | número, em fração do `tam` | 0 | positivo abre as letras (0.08 numa assinatura em caixa alta); negativo aperta (de −0,03 a −0,075 num título grande) |
| `apoio` | `null` ou `sombra` | `null` | `sombra` põe uma mancha escura e borrada atrás do bloco, só na marca com `legibilidade` `sombra` (regra 18; nas outras, `conferir A28`) |
| `sangra` | `true` ou `false` | `false` | `true` diz que o texto sai do card de propósito: o A17 e o E7 deixam passar |
| `curva` | graus, de -180 a 180 | 0 (reto) | o texto corre num arco: positivo sorri, negativo franze (logo abaixo). Só na peça `texto` |

Cada trecho:

| campo | valores | padrão | pra que serve |
|---|---|---|---|
| `t` | texto | obrigatório | o pedaço da copy. `\n` quebra a linha; o espaço entre dois trechos vai dentro de um deles |
| `voz` | `grita`, `conversa`, `extra` | obrigatório | qual fonte da marca (regra 16); `extra` só dentro de tarja |
| `peso` | número de 100 a 900, ou `null` | `null`: o peso da voz na marca | o destaque dentro da frase (regra 6) |
| `italico` | `true` ou `false` | `false` | |
| `sublinhado` | `true` ou `false` | `false` | conta como destaque (A2) |
| `cor` | cor | `texto_escuro` | diga sempre: sem ela o texto some em fundo escuro. Um trecho de cor diferente do resto da peça conta como destaque (A2) |
| `marca_texto` | cor, ou `null` | `null` | uma faixa de cor atrás do trecho; conta como destaque (A2) |
| `alcas` | `true` ou `false` | `false` | alças de seleção no marca-texto: barrinha com bolinha em cima no começo do trecho e embaixo no fim, na cor do texto, como texto selecionado. Uma por card, na palavra do título que manda (colagem editorial). No Canva vão como formas à parte |

**Texto em curva.** O arco da primeira linha tem o comprimento da coluna (`l`) e abre `curva` graus; cada `\n` desce uma linha, num arco junto. Quando usar: palavra curta de capa que abraça um objeto redondo (o prato, o selo, a cabeça da pessoa), um carimbo, um título que imita o gesto da copy. De 1 a 4 palavras, 1 ou 2 linhas, título de 60 pra cima; parágrafo em curva não se lê. Exemplo: `{"tipo": "texto", "x": 190, "y": 140, "l": 700, "tam": 90, "papel": "titulo", "alinhamento": "centro", "curva": -100, "trechos": [{"t": "feito à mão", "voz": "grita", "cor": "texto_claro"}]}`. O `cm medir` grava a altura do arco e devolve a caixa da tinta (é por ela que o `conferir` mede rosto e contraste); texto maior que o arco não quebra: a letra encolhe até caber (A20; abaixo de 30, E2) e nenhuma letra some. Marca-texto não acompanha a curva (A19). `apoio: "sombra"` é a sombra das letras. No Canva ele vai como imagem, com aviso.

## Foto

| campo | valores | padrão | pra que serve |
|---|---|---|---|
| `arquivo` | caminho dentro do projeto | obrigatório | `fotos/nome.jpg`; textura da marca cobrindo uma área: `marca/elementos/nome.png` (ou um elemento da gaveta, `repertorio/nome.png`, que o `cm repertorio usar` copiou) |
| `enq` | objeto | `{"x": 0.5, "y": 0.5, "zoom": 1}` | que pedaço da foto aparece. A foto sempre cobre a caixa inteira e o que sobra é cortado: pra ela aparecer inteira (janela), a caixa tem a proporção da foto |
| `trat` | objeto | sem tratamento | escreva só o que muda |
| `raio` | número | 0 | arredonda os cantos da caixa |

Dentro do `enq`: `x` e `y` são o ponto da foto que fica no centro da caixa, em fração da foto (0 a 1; 0.5 é o meio). `zoom` aproxima a partir de 1, até 20; abaixo de 1 vale 1. Se o ponto pede um pedaço que a foto não tem, a janela encosta na borda da foto.

Dentro do `trat`, que vale igual na peça `foto` e no `fundo` de foto, aplicados nesta ordem (no `cm peca mudar` e no `cm card mudar`, mande só o campo que muda, como `{"trat": {"escurecer": 0.2}}`, e `null` pra devolver um ao padrão):

| campo | valores | padrão | pra que serve |
|---|---|---|---|
| `saturacao`, `contraste`, `brilho` | 0 a 2 | 1 | ajustes de cor (seção "Ajuste de cor da foto" de `regras.md`); `saturacao` 0 é preto e branco |
| `realces`, `sombras` | -1 a 1 | 0 | mexem só na metade clara ou só na metade escura |
| `desfoque` | 0 a 200 px | 0 | borra a foto |
| `escurecer` | 0 a 1 | 0 | uma película por igual sobre a foto, na cor de `cor` |
| `degrade` | 0 a 1 | 0 | a cor de `cor` partindo de uma borda da caixa da foto e sumindo a 55% da altura dela (ou da largura, se parte de um lado) |
| `degrade_de` | `baixo`, `cima`, `esq`, `dir` | `baixo` | a borda de onde o degradê parte: a do lado em que o texto está |
| `cor` | cor | `#000000` | a cor da película e do degradê. Preto no padrão; `fundo_escuro` na marca que escurece com a cor dela (regra 18) |

`escurecer` e `degrade` vêm depois do enquadramento e do bloco chapado, e ficam em 0 na marca que não trata a foto (regra 18; o `conferir A14` avisa).

## Vídeo

Um vídeo (`mp4`, `mov`, `m4v` ou `webm`, trazido com `cm fotos --trazer`, que o põe em `fotos/`) numa caixa do card. Tem os campos da foto (`arquivo`, `enq`, `trat`, `raio`) e mais o corte, o quadro parado e o som:

| campo | valores | padrão | pra que serve |
|---|---|---|---|
| `arquivo` | caminho de um vídeo dentro do projeto | obrigatório | `fotos/nome.mp4`, como o `cm fotos` listou |
| `inicio` | segundos (0 ou mais) | 0 | onde o vídeo começa no card |
| `fim` | segundos, ou `null` | `null` (até o fim do vídeo) | onde ele acaba; depois do `inicio` |
| `quadro` | segundos, ou `null` | `null` (o `inicio`) | o quadro parado que aparece na prévia, no PNG e no Canva |
| `som` | `true` ou `false` | `false` | leva o áudio do vídeo pro MP4 exportado |

O card com vídeo sai como MP4 (1080 × 1350) no `cm exportar png`; o resto do card fica igual, por cima e por baixo do vídeo, na ordem das peças. A análise (pessoa, rosto, área calma) é a do quadro do meio do vídeo. O Instagram corta o vídeo de um card de carrossel em 60 s: o corte (`fim` menos `inicio`) cabe nisso, e tem 3 s ou mais (A27). Vídeo não tem `recorte`.

## Recorte

A pessoa recortada da foto, pra ficar por cima de um texto (variação "palavra atrás da pessoa" da receita `capa`). Só `arquivo` e `enq`, iguais aos da foto de origem, e a mesma caixa (`x`, `y`, `l`, `a`). Não tem `trat`: sai com o tratamento da foto de origem, na mesma cor e com o degradê do mesmo lado. Só em foto que a análise diz que tem `pessoa`.

## Forma

| campo | valores | padrão | pra que serve |
|---|---|---|---|
| `forma` | `ret`, `elipse`, `linha` | obrigatório | retângulo, elipse inscrita na caixa, ou fio |
| `cor` | cor, ou `null` | `null`: sem preenchimento | o preenchimento. Uma `ret` cheia atrás do texto é o que o `conferir` entende como painel (A10) |
| `contorno` | `null`, ou um objeto com `cor` e `esp` | `null` | o traço, com `esp` px de espessura, desenhado pra dentro da caixa. Forma só de contorno: `cor` de fora |
| `raio` | número | 0 | arredonda os cantos da `ret` |

A `linha` é um fio horizontal de `x` a `x + l`, na altura `y`. O `a` é obrigatório mas não desenha nada: use 0. A cor e a espessura vêm do `contorno` (sem ele, 2 px na `cor` da forma, ou em `texto_escuro`). Fio vertical: uma `ret` estreita (`l` 4) ou a `linha` com `rot` 90.

## Tarja

Uma caixa de cor que abraça um texto: os dois andam e giram juntos. Conta como destaque (A2), e o texto de dentro não é medido pelo A10.

| campo | valores | padrão | pra que serve |
|---|---|---|---|
| `cor` | cor | obrigatório | a cor da caixa |
| `texto` | objeto com os campos da seção Texto (`trechos`, `tam`, `papel`…) | obrigatório | o texto de dentro; não leva `x`, `y` nem `l` |
| `pad` | objeto com `x` e `y` | `{"x": 24, "y": 12}` | a folga entre o texto e a borda da caixa |
| `ancora` | `esq`, `centro`, `dir` | `esq` | que ponto da tarja fica em `x`: a borda esquerda, o meio ou a borda direita. O `y` é sempre o topo |
| `l` | número | 0 | 0: a tarja tem a largura do texto. Maior que 0: largura fixa, e o texto quebra dentro dela |
| `raio` | número | 0 | arredonda os cantos; maior que metade da altura, vira pílula |

## Desenho

| campo | valores | padrão | pra que serve |
|---|---|---|---|
| `svg` | o texto de um SVG | um dos dois é obrigatório | um traço simples (seta, check, canto de moldura), com o hex copiado de `marca.cores` |
| `arquivo` | caminho dentro do projeto | | uma imagem pronta: `marca/logo.<ext>`, `marca/elementos/<nome>`, `repertorio/<nome>` (da gaveta, pelo `cm repertorio usar`) ou `recortes/<nome>.png` (o objeto recortado, logo abaixo); o `conferir` não analisa nenhum deles. Capa com um desenho de arquivo não leva o A6 |

O desenho aparece inteiro dentro da caixa, sem cortar nem deformar. O SVG é limpo antes de desenhar e nada carrega da internet (`conceitos.md`). A moldura da marca (o arquivo dela com um furo) é um desenho de 0, 0, 1080 × 1350 por cima da foto, e o `cm furo` diz onde o furo cai. Pra um elemento sangrar, a caixa passa da borda do card e o que sobra é cortado, ou ele leva `sangra: true` quando vai na borda de propósito. Elemento, foto ou painel parado entre a borda e a margem, sem tocar, leva o E7: ou sangra, ou recua (regra 14).

**Objeto recortado.** `cm recorte objeto "$PRJ" <foto> [--ponto x,y | --caixa x,y,l,a]` (frações da foto) tira o produto, a xícara, o livro ou a planta da foto num PNG transparente, aparado em volta dele, e imprime o caminho (`recortes/<foto>-<chave>.png`) e o tamanho: ele entra como `desenho`, com a caixa na proporção que o comando deu. Com `--ponto`, o objeto que tem o ponto; com `--caixa`, só o que está dentro dela; sem dica, o principal. Quando usar: o objeto que "salta" do card (maior que a janela dele, passando por cima de um título ou da emenda), o produto sobre a cor da marca, as peças de uma colagem. No Mac, o primeiro recorte compila um programa pequeno (leva um minuto); nos outros sistemas, baixa um modelo de 4,6 MB. Exemplo: `{"tipo": "desenho", "x": 560, "y": 520, "l": 420, "a": 470, "arquivo": "recortes/mesa-f382d1988e.png", "rot": 4}`. Pessoa continua sendo a peça `recorte`.

**Colagem.** Não é um tipo: são peças `foto` (a foto inteira, na proporção dela) e `desenho` (o objeto recortado) com `rot` e camadas. Quem monta é o `cm colagem "$PRJ" <card> --fotos a.jpg b.jpg recortes/x.png [--area x,y,l,a] [--variacao 1|2|3] [--semente N] [--so-mostrar]` (área em px do card), que imprime as peças e grava no card, atrás do texto. Quando usar e o exemplo: `repertorio.md`, forma `colagem`.

## Peças prontas da colagem editorial

`cm editorial <peça> --json '{…}' [--prj "$PRJ" --card <card>]` monta, com as peças que já existem (desenho SVG, foto, forma, texto, tarja), os acabamentos da linguagem `colagem-editorial` (`repertorio.md`) e imprime a lista de peças. Com `--prj`, as cores valem pelo nome da paleta; com `--card` também, grava as peças no card, por cima das outras (rode `cm medir` depois). Sem `--card`, copie a lista pro `cards.json`. A sombra é um filtro dentro do desenho: vai assada na tela, no PNG e no Canva (como imagem). Cor aceita nome da paleta, `#rrggbb` ou um dos pastéis prontos: `rosa`, `lima`, `lilas`, `azul`.

| peça | campos (`x`, `y`, `l`, `a` em px do card) | o que sai |
|---|---|---|
| `janela` | caixa; `faixa` (cor da barra, `rosa`), `fundo` (`#fcfcfc`), `tinta` (`texto_escuro`), `altura_faixa` (54), `rot` | um desenho: papel claro, barra colorida com fio embaixo, botões × − + desenhados, traço fino e sombra. O conteúdo vai por cima, de `y + altura_faixa + 24` pra baixo |
| `polaroide` | caixa **da foto**; `arquivo`, `enq`, `rot` (-3), `borda` (16), `base` (64) | o cartão branco com sombra e a foto, girados juntos em volta do mesmo centro. Só na marca que pede enfeite (`enfeite` ou `observacoes`): na marca pessoal ou orgânica, polaroide lê como "cara de design" |
| `post` | caixa **da moldura**; `arquivo`, `enq`, `rot` (0), `perfil` (cor da bolinha, `lima`), `tinta` | cartão branco tracejado com bolinha de perfil e três pontos no topo, sombra, e a foto dentro (cantos de 8) |
| `teclas` | `x`, `y`, `texto` (até 10 caracteres), `tam` (lado da tecla, 146), `gap` (12), `cor` (`acento2`), `rots` (`[-4, 3, -2, 4, -3]`), `voz` (`grita`) | por caractere, uma tecla (base escura + tampa colorida, sombra) e a letra centrada, cada par girado igual; o espaço pula uma tecla |
| `citacao` | caixa; `texto`, `avatar` (foto), `enq`, `nome`, `fundo` (`rosa`), `etiqueta` (cor da etiqueta, `lima`), `voz`, `voz_etiqueta` (`conversa`; `extra` pra mono), `tam` (34), `avatar_tam` (104) | caixa tracejada pastel, avatar redondo com traço pisando metade pra fora da borda de cima, a fala centralizada e a etiqueta do nome presa na borda de baixo |

Exemplo: `cm editorial polaroide --prj "$PRJ" --card 3 --json '{"x": 600, "y": 520, "l": 300, "a": 390, "arquivo": "fotos/show.jpg", "rot": -4}'`. Os três layouts mais usados (fila de 3 em moldura de post, colagem no topo com citação, card moldura de citação) estão prontos em `base/exemplos/colagem-editorial.cards.json`: troque fotos, recortes e textos, e confira as alturas com o `cm medir`.

**Letra-adesivo da capa (receita, fora do motor).** O texto do motor não tem contorno, então o título-adesivo não é peça: monte em HTML e leve pelo caminho HTML → PDF → Canva (os textos continuam editáveis). São cinco camadas do mesmo texto, uma em cima da outra, na mesma posição: (1) a sombra, em `INK`, deslocada `0,035 × tam` pra direita e `0,06 × tam` pra baixo, com `-webkit-text-stroke: 0,30 × tam INK`; (2) a linha escura de fora, igual sem deslocar; (3) a borda creme, `-webkit-text-stroke: 0,24 × tam #fbf6ea`; (4) a linha escura fina, `-webkit-text-stroke: max(3, 0,06 × tam) INK`; (5) o texto vivo, na cor de acento, sem contorno. Todas com `paint-order: stroke fill` e `-webkit-text-stroke-linejoin: round`; abaixo de 100 px de letra, use 0,20 e 0,15 no lugar de 0,30 e 0,24. No Canva, as camadas 1 a 4 vão como uma imagem atrás e só a 5 fica como texto editável.

## O que o `cm medir` devolve

Um objeto por texto e por tarja, com dez campos:

| campo | o que é |
|---|---|
| `card`, `peca` | os ids, pra achar a peça |
| `x`, `y`, `l`, `a` | a caixa que a peça ocupa de verdade no card. No texto, o `l` é a largura da linha mais comprida, não a da coluna. Em peça com `rot`, é a caixa reta que contém a peça girada: mais larga e mais alta que ela |
| `linhas` | quantas linhas saíram: mais que as suas quebras, a caixa quebrou alguma sozinha |
| `estoura` | `true` quando uma palavra é mais larga que a caixa (A18) |
| `largura`, `altura` | a peça sem a rotação: a largura da coluna (ou da tarja) e a altura real, que é a que o `medir` grava no `a` da peça |

O `y` da peça de baixo é o `y` mais o `a` da de cima, mais a folga que você quiser. Pra centrar uma peça girada em outra (o texto sobre a faixa torta), use a `altura`, não o `a`. A altura não é `tam` × `entrelinha` exato: essa conta é o piso, e a fonte pode dar até 15% a mais. E `linhas` maior que o número de `\n` + 1 quer dizer que alguma linha quebrou sozinha.

## Comandos que mexem na marca, nas fontes e na moldura

- `cm fonte listar`: as famílias do plugin e as que a pessoa adicionou, uma por linha, com os pesos que existem e se tem itálico (`Nome · 400, 700 · itálico · vem com o plugin`), e no fim quantas há instaladas no computador. `--todas` mostra essas também, `--busca <trecho>` filtra pelo nome nas três origens e `--json` traz tudo. É o nome dessa lista que vai em `fontes` da marca.
- `cm marca mudar <marca> --json '{…}'`: muda só os campos que vierem numa marca salva (os objetos se mesclam, `null` devolve ao padrão, e `{"observacoes": "+ texto"}` acrescenta uma observação). Vale pra todos os projetos da marca dali em diante; o projeto que já existe pega com `cm marca aplicar` de novo.
- `cm marca elementos <marca> --trazer <arquivo ou pasta>`: copia imagens e SVGs pra `elementos/` da marca (o de mesmo nome é trocado; atalho e arquivo que não é imagem ficam de fora). Sem `--trazer`, lista. No projeto eles aparecem em `marca/elementos/` depois do `cm marca aplicar`.
- `cm furo <prj> <arquivo>`: a caixa do furo transparente de um PNG de moldura do projeto (`x`, `y`, `l`, `a` em px do card, com o arquivo num desenho de 0, 0, 1080 × 1350) e a largura do furo a um quarto, no meio e a três quartos da altura dele, porque furo orgânico não é retângulo. A foto vai atrás, numa caixa um pouco maior. Arquivo sem parte transparente é erro; `--json` devolve os mesmos números.
