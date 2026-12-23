# Um conceito visual por carrossel

Esta é a regra 22 da base, e é ela que separa um carrossel desenhado de um carrossel de molde:

**Cada carrossel tem um conceito visual só dele, tirado do gancho da copy. O conceito abre na capa e volta no último card. De um carrossel pro outro, só a identidade da marca se repete.** Evite dois conceitos no mesmo carrossel, a não ser que a copy seja de fato duas partes (um antes e um depois, um problema e a virada): aí cada parte tem o seu, e os dois se encontram no fecho.

As receitas de `conteudo-para-forma.md` resolvem cada card. O conceito faz os cards pertencerem um ao outro e a esta copy. Sem ele, dois carrosséis da mesma marca ficam iguais, com o texto trocado.

## O que é um conceito, e o que não é

Um conceito é **um motivo gráfico**: um objeto, uma interface, um gesto ou uma estrutura que qualquer pessoa reconhece e que tem a ver com o que a copy promete. Ele cabe numa frase ("os recados são bilhetes colados na foto", "uma linha atravessa os cards e o marco anda"), e é essa frase que vai em `projeto.conceito`.

Não é conceito:

- a paleta, as fontes e a assinatura. Isso é identidade, e se repete em todos os carrosséis da marca;
- um adjetivo ("moderno", "limpo", "elegante"). Adjetivo não dá pra desenhar;
- um enfeite que serviria em qualquer carrossel (uma estrelinha, uma forma solta, uma textura).

## Passo a passo

1. **Leia o gancho:** a frase da capa e a promessa do carrossel. Marque os substantivos concretos, o verbo e o formato (é ranking? é recado? é conta? é uma pergunta que todo mundo faz?).
2. **Procure de onde a imagem pode vir.** São quatro fontes, nesta ordem de preferência:
   - o objeto que o gancho nomeia (a agenda, o recibo, o bilhete, o mapa). Se as fotos já mostram esse objeto, ele não se desenha: veja "Quando não forçar um conceito";
   - o lugar onde o assunto acontece (a busca, a conversa por mensagem, a planilha, a câmera, o caderno);
   - o formato da copy (ranking pede pódio, checklist pede caixinhas, antes e depois pede o card dividido em dois);
   - a metáfora ou o verbo que a copy já usa ("cultivar", "afundar", "atalho"). Só o que está na copy: não invente uma metáfora por cima dela.
3. **Liste três candidatos** e desconfie do primeiro. Se ele serve pra qualquer copy do mesmo assunto, descarte. O bom é o que só serve pra esta.
4. **Passe os candidatos pelo filtro** da próxima seção. Se nenhum passar, o conceito será de estrutura (seção "Quando não forçar").
5. **Reduza a duas ou três peças.** Um motivo é reconhecido por um traço, não pelo desenho completo. A janela são três bolinhas e um contorno. O calendário é uma grade e um dia pintado. O bilhete é um retângulo torto e um pedaço de fita.
6. **Distribua:** inteiro na capa, um eco em um ou dois cards do meio, a volta no fecho. Não em todos os cards.
7. **Grave a frase e a ideia** com `cm conceito <prj> "<frase>" --ideia "<objeto ou cena>"` (ficam em `projeto.conceito` e `projeto.ideia`, e o `cm resumo` passa a abrir com as duas) e conte pra pessoa, em uma linha, qual é o conceito e de que parte da copy ele saiu.

## A ideia visual

Antes de diagramar, responda: **que objeto ou cena mostra esse conteúdo?** Os carrosséis que mais funcionam têm uma: peças de dominó caindo pra falar de burocracia, um presente sendo rasgado pra falar de Natal. É a ideia que faz a pessoa parar no feed; o conceito é como ela se espalha pelos cards. O `cm compor` não começa sem ela.

**O método.** Saia do gancho e da promessa da copy (não do assunto em geral). Liste de 5 a 8 objetos ou cenas candidatos, por escrito. Descarte os 2 primeiros que vieram: são os óbvios, os que qualquer carrossel do assunto usaria. Dos que sobram, fique com o que dá pra mostrar com foto ou elemento e que pode voltar no fecho, resolvido.

**Onde procurar** (passe por todas as famílias antes de escolher):

- objeto do cotidiano: dominó, cadeado, ampulheta, chave, balança, régua;
- cena: fila, mesa posta, sala de espera, mala aberta;
- artefato de tela: print, notificação, busca, chat, barra de carregamento;
- documento: bilhete, receita, etiqueta, carimbo, recibo, lista de compras;
- jogo: tabuleiro, carta, quebra-cabeça, dado;
- mapa ou rota: o caminho marcado, o ponto de chegada, o atalho;
- antes e depois físico: o mesmo objeto em dois estados (cheio e vazio, quebrado e consertado);
- corpo e gesto: a mão que segura, o dedo que aponta, o ombro que carrega.

**Exemplo inventado.** Copy de uma educadora financeira: "Por que a sua planilha de gastos nunca passa de fevereiro". Candidatos: planilha, calculadora (os dois primeiros, descartados), folha de calendário arrancada, cofrinho virado, tênis parado na linha de largada, carrinho de mercado pela metade. Fica a folha de calendário: janeiro rabiscado e fevereiro em branco na capa, uma folha caindo num card do miolo, o ano inteiro preenchido no fecho.

**Como a ideia vira peça.** Da mais à menos preferida: a foto que a pessoa mandou (o objeto ou a cena fotografados); um elemento da marca; um elemento da gaveta (`cm repertorio usar`); um desenho SVG simples feito por você (traço de uma cor, sem texto); um recorte de foto. Você não gera imagem; se uma imagem gerada vier de fora, ela nunca leva texto escrito (etiqueta, placa, tela, embalagem). Ideia que só funciona com ilustração que você não consegue fazer bem é a ideia errada pra este carrossel: volte à lista.

**Onde a ideia aparece.** Na capa, sempre (marque a peça com `"ideia": true`, ou o fundo, se a foto dele é a ideia: sem isso o `conferir A15` avisa). Em pelo menos mais um card do miolo, fazendo um trabalho. E no fecho, como eco. Não em todos os cards: repetida em todos, vira enfeite.

**Quando não há ideia.** Só em três casos: "faz igual a esse post" (a estrutura do post manda), a pessoa pediu tipográfico ou seco sem imagem, ou a marca proíbe. Grave o motivo com `cm conceito <prj> "<frase>" --sem-ideia "<motivo>"`. Nos casos de "Quando não forçar um conceito", a ideia costuma ser uma cena que as fotos já mostram (a mesma janela em horas diferentes): é ela que vai no `--ideia`.

## Três caminhos

Antes de compor o carrossel inteiro, rabisque três, e mostre. A primeira ideia que vem é a segura; a boa costuma estar na segunda ou na terceira, e só aparece se você for buscar.

- **`seguro`**: o mais claro e direto. A ideia mais legível, a forma de capa que a receita já pede.
- **`ousado`**: uma forma menos óbvia do repertório (`repertorio.md`), mais contraste, mais escala: a palavra gigante, a foto recortada, o objeto enorme.
- **`fora`** (fora da caixa): a ideia visual mais inesperada que ainda se lê no feed em um segundo.

Os três são diferentes de verdade: ideia diferente **e** forma de capa diferente, e de preferência linguagem diferente (`estilos.md`: uma por caminho, escrita na frase do conceito). Trocar só a cor, ou o mesmo objeto em outro canto, é um caminho só. O gosto dela (`cm gosto ver <marca>`) pesa: o que ela marcou como gostei puxa pelo menos um dos três; o que marcou como não gostei não volta em nenhum.

Desenhe só a capa e o card 2 de cada (o card 2 mostra como a ideia continua) e salve cada um num arquivo com a lista dos dois cards, no formato do `cards.json`:

```bash
cm caminhos salvar "$PRJ" seguro --conceito "<frase>" --ideia "<objeto ou cena>" --json seguro.json   # ousado, fora
cm caminhos folha "$PRJ"       # os três lado a lado em previa/caminhos.jpg: olhe antes de mostrar
cm caminhos escolher "$PRJ" ousado   # o que ela escolheu no chat: grava conceito e ideia, imprime o arquivo dos 2 cards
cm caminhos listar "$PRJ"      # o que existe e qual foi escolhido (--json também)
```

Os rascunhos ficam no projeto (campo `caminhos`) e não entram nos cards. Na tela, enquanto nenhum foi escolhido, ela vê os três com o botão "quero esse"; clicar escolhe. O escolhido deixa os 2 cards dele em `caminho-escolhido.json`, na pasta do projeto: é o começo do `cards.json`, e o carrossel continua com a ideia dele. Misturar ("a capa do ousado com o card 2 do seguro") é você quem faz no `cards.json`, sem `escolher`: grave o conceito e a ideia da mistura com `cm conceito` e rode o `cm compor`, que marca o caminho como `misturado` (a tela sai dos três caminhos). Salvar um caminho de novo abre uma escolha nova.

Pula os três caminhos quando ela disse "faz direto" ou "sem rascunho", no "faz igual a esse post" e no ajuste de um carrossel que já existe (aí, sem inventar ideia: `--sem-ideia "ajuste de carrossel existente"`).

## O filtro

Um candidato só fica se a resposta for sim pras quatro perguntas:

- **Dá pra montar com as peças?** `forma` (retângulo, elipse, linha), `tarja`, `texto`, tratamento de foto (`escurecer`, `desfoque`, `saturacao`), `recorte` e, pra um traço simples, `desenho` com SVG (seta, check, canto de moldura, sublinhado à mão). Se precisa de ilustração de verdade, não passa: você não gera imagem. Se precisa de texto que a copy não tem (um rótulo, um horário, um nome), também não passa: você não escreve copy.
- **Cabe no enfeite da marca?** Em `seco`, o conceito mora na foto, na tipografia e na estrutura (uma linha, uma repetição, uma posição, a cor de acento na palavra que carrega um card do miolo ou o fecho), sem objeto nenhum. Na capa sobre foto o título vai numa cor só: a palavra só leva o acento ali se a marca diz que faz isso (`observacoes` ou `estilo.md`) ou se ela é o próprio conceito e volta em acento nos cards seguintes. Em `medio`, um motivo de formas simples. Em `enfeitado`, o motivo pode inclinar, sobrepor e usar os elementos da marca (ficam em `marca/elementos/` no projeto; `cm marca mostrar` lista quais existem). Se a marca tem uma fita, um selo ou um mascote, comece por eles antes de inventar um objeto.
- **Ajuda a ler, ou só enfeita?** O motivo bom carrega conteúdo: o balão é a fala, a grade é a semana, o círculo é a posição no ranking. Tire o motivo do card: se o card não perdeu nada, era enfeite.
- **Respeita as regras?** Não cobre rosto, não disputa com o destaque que manda, não cria um quarto tamanho de texto e só usa cores da paleta.

## Doze exemplos

Os ganchos são inventados, pra mostrar o caminho do gancho ao motivo e do motivo às peças. Não reaproveite nenhum por reflexo: o conceito sai da copy que está na sua mão.

| gancho da copy | motivo gráfico | como se monta com as peças do esquema |
|---|---|---|
| "O que eu pesquisei antes de abrir a loja" (o assunto mora numa busca) | barra de busca | Capa: uma `forma` retângulo só de `contorno`, comprida e baixa, com o gancho dentro, como se tivesse sido digitado, e uma lupa em `desenho` na ponta. Miolo: cada item é uma busca na mesma barra, menor, no alto do card. Fecho: a barra com a pergunta final da copy. |
| "Ranking: os 5 chás que mais saem no inverno" | contagem regressiva em círculos | Um card por posição, do 5º ao 1º (`tipo: "lista"`), com o número gigante dentro de uma `forma` elipse (receita `numero`). Capa: cinco círculos de contorno, vazios, em fila. No 1º lugar o círculo vira `acento`. Fecho: os cinco preenchidos. |
| "Sua semana de treino, dia por dia" | grade de calendário | Sete `forma` de contorno em fila, uma por dia. Capa: a grade vazia embaixo do título. Miolo: em cada card, o dia de que a copy fala pintado de `acento`. Fecho: a semana inteira pintada. |
| "Um recado pra quem está começando agora" | bilhete colado | Uma `tarja` em `fundo_claro` com largura fixa (`l` de 520 a 600), `pad` generoso e, em marca `enfeitado`, `rot` de 2 a 4 graus (nas outras o bilhete fica reto), por cima da foto; uma `forma` pequena no alto dela faz a fita. Capa: um bilhete com o gancho. Miolo: um recado por bilhete, mudando de canto conforme a área calma. Fecho: o último bilhete com o convite. Fita e bilhete, só na marca que pede enfeite (`enfeite` ou `observacoes`): na marca pessoal ou orgânica leem como "cara de design". |
| "A mensagem que eu mais recebo de cliente" | balões de conversa | Cada fala é uma `forma` com um `texto` por cima: a do cliente encostada na margem esquerda numa cor, a resposta encostada na direita em outra. Capa: um balão só, com o gancho, sobre a foto. Miolo: um par de balões por card (receita `pergunta-e-resposta`). Fecho: o balão da esquerda com a pergunta pro leitor. |
| "Checklist: o que conferir antes de viajar com o seu cachorro" | caixinhas que vão sendo marcadas | Uma `forma` quadrada de contorno ao lado de cada item (receita `lista-no-card`); o marcado é um `desenho` com um SVG de check por cima da caixinha. Capa: as caixinhas vazias ao lado do título. Miolo: cada card marca mais uma. Fecho: todas marcadas. |
| "Como fotografar o seu prato com o celular" | visor de câmera | Quatro cantos de moldura (um `desenho` com dois traços em L, repetido com `rot` 0, 90, 180 e 270) em volta do assunto da foto. Capa: o visor enquadra o rosto. Miolo: o visor enquadra o detalhe que cada card comenta. Fecho: o visor aberto no card todo, com o convite no meio. |
| "Quanto custa, de verdade, um bolo de festa" | conta de somar num recibo | Linhas de `texto` com o item à esquerda e o valor alinhado à direita, separadas por `forma: "linha"`; depois de um fio mais grosso, a soma em tamanho de título. Capa: o total escondido atrás de uma `forma` de cor. Miolo: uma parcela por card, sempre na mesma coluna. Fecho: o total aparece. |
| "Do zero à primeira conversa em inglês em 4 semanas" | linha que atravessa os cards | Uma `forma: "linha"` na mesma altura em todos os cards, de borda a borda, e uma `forma` elipse que anda pra direita a cada semana (receita `processo`). Capa: o marco no começo da linha. Fecho: o marco no fim e a linha inteira em `acento`. |
| "A mesma gaveta, antes e depois de 20 minutos" | a mesma foto em dois estados | Card dividido ao meio (receita `comparacao`). Capa: as duas fotos, uma em cada metade, a do antes em preto e branco (`saturacao: 0`) e a do depois em cor, separadas por um fio. Miolo: um par por card. Fecho: só a foto do depois, inteira, sem divisão. |
| "Idioma não se decora, se cultiva" (a copy usa o verbo crescer) | elemento que cresce | Uma `forma` em `acento` no pé do card, da largura inteira, que ganha altura a cada card: 10% na capa, depois 30%, 50%, 70%. O texto fica sempre na parte que ainda não foi tomada. Fecho: ela ocupa o card inteiro e vira o fundo. |
| "O segredo do pão que não murcha no dia seguinte" (a copy segura uma revelação) | desfoque como suspense | Capa: a foto do pão com `trat.desfoque` de 24 a 40 e o gancho por cima. Miolo: a mesma foto volta menos borrada a cada card (16, depois 8), como fundo. No card da revelação, ou no fecho, a foto aparece nítida, sem tratamento. |

Na hora de montar um motivo:

- **Peça inclinada com texto dentro é `tarja`:** forma e texto giram juntos, e com `l` maior que zero ela tem largura fixa e o texto quebra dentro dela. Uma `forma` e um `texto` separados giram cada um em volta do próprio centro, e o texto escorrega pra fora.
- **Vários objetos iguais no mesmo card** (balões, caixinhas, dias da grade) são `forma` com `texto` por cima, e não várias tarjas: cada tarja é um destaque, e com quatro no card o `conferir` avisa (A2).
- **O SVG de um `desenho`** é um traço simples, de uma cor só, com o hex copiado de `marca.cores` e sem texto dentro. Texto é sempre peça `texto`, pra continuar medido, conferido e editável. O motor limpa o SVG antes de desenhar (script, atributo de evento, `foreignObject` e parecidos são tirados) e desenha sem acesso à internet: o que funciona ali é o que está escrito no próprio SVG (forma, caminho, texto, degradê; os dois últimos desenham, mas pelas regras daqui texto é peça `texto` e degradê colorido fica de fora). Nada é carregado de um endereço, então imagem só entra por arquivo do projeto (peça `foto`, ou `desenho` com `arquivo`).
- **O motivo usa as cores da paleta** e fica atrás do texto na ordem das peças, a não ser que ele seja o suporte do texto.

## Abre na capa, volta no fecho

- **Na capa** o motivo aparece inteiro, junto do gancho. É ele que dá cara ao carrossel na grade do perfil. Pra dividir a capa com a foto e com a palavra-chave sem brigar, ele ou é o suporte do título (a barra, o bilhete) ou fica na periferia (os cantos do visor, a linha).
- **No miolo** vem um eco, não uma repetição. Em um ou dois cards o motivo volta menor e fazendo um trabalho: marca o item, liga dois blocos, mostra em que etapa a história está. Nos outros cards a receita do conteúdo manda sozinha.
- **No fecho** o motivo volta **resolvido**: o que estava vazio aparece preenchido, o que estava borrado fica nítido, o marco chega ao fim da linha, a pergunta da capa ganha resposta. É isso que dá a sensação de carrossel terminado. Se o motivo não tem como se resolver, ele pelo menos reaparece como na capa, com uma foto da mesma série.
- **Entre carrosséis** o conceito não se repete. Se você sabe que o carrossel anterior da marca usou bilhetes (a pessoa contou, ou o projeto está na pasta), este não usa, mesmo que a copy peça outro recado. A marca é reconhecida pela identidade, não pelo motivo.

## Quando o elemento da marca carrega o conceito

Marca `enfeitado` às vezes tem um elemento com variações: uma personagem em várias poses ou idades, um objeto em vários estados (cheio e vazio, aberto e fechado, de manhã e de noite). Aí o conceito já veio com a marca, e o elemento deixa de ser enfeite solto:

- **Na série, uma variação por item,** na ordem que conta a história (a personagem cresce, o objeto enche, o dia passa). Ela entra no mesmo lugar em todos os cards, grande (de 35% a 45% da altura do card), subindo por cima da foto, no lado oposto ao texto (receita `lista-em-serie`, variação do item enfeitado). Pequena num canto, ela vira enfeite; grande, é a personagem da história.
- **Na capa, o elemento em destaque:** uma variação grande ao lado do título, ou várias espalhadas pelas bordas, sangrando pra fora do card, em volta de um título tipográfico empilhado, sobre a textura da marca quando ela existe (receita `capa`, variação tipográfica). Pra sangrar, a caixa do `desenho` passa da borda do card e o que sobra é cortado (`sangra` é só de texto).
- **No fecho, o elemento reúne todas as variações** em fila, na ordem da série, grandes (de um terço a 40% da altura do card), com a chamada embaixo (receita `fecho`, saída 3). É a volta resolvida: quem viu uma por card vê a história inteira.

Só vale quando as variações existem em `marca/elementos/` (`cm marca mostrar` lista) e dão pra todos os itens. Você não desenha a variação que falta: com três poses e cinco itens, o elemento fica na capa e no fecho, e a série segue sem ele.

## Um exemplo inteiro

A copy é de uma confeitaria. Capa: "Por que o seu bolo afunda no meio (e não é o fermento)". Quatro cards com uma causa cada. Fecho: uma pergunta sobre o último bolo que afundou. A marca é `seco`.

- *Gancho:* substantivos "bolo", "meio", "fermento"; verbo "afunda"; formato de lista de causas.
- *Candidatos:* o bolo afundado (o objeto); o visor do forno, com a temperatura (o lugar); o verbo "afunda" feito com a própria tipografia.
- *Filtro:* o bolo afundado pede ilustração, e as fotos que vieram são de bolos bonitos: não passa. O visor do forno pede números que a copy não traz: não passa. O verbo passa: é tipografia e posição, cabe numa marca `seco` e só serve pra esta copy.
- *Conceito:* "o texto afunda: a palavra-chave desce até ser cortada pelo pé do card; no fecho, ela volta pro alto".
- *Capa:* "Por que o seu bolo" pequeno, na área calma do alto, e "afunda" gigante, com `sangra: true`, descendo até a borda de baixo cortar um terço da palavra. O aparte fica ao lado, pequeno.
- *Miolo:* série de causas (`tipo: "lista"`), com o mesmo conjunto de texto nos quatro cards e as fotos de bolo no mesmo enquadramento. O bloco desce um degrau a cada causa: no alto no primeiro card, encostado na margem de baixo no último. É o eco, e é a posição fazendo o trabalho do conceito, não o pé do card por costume.
- *Fecho:* a pergunta sobe pro terço de cima, inteira, sobre a foto do bolo que deu certo. O que afundava voltou.

Nenhum objeto foi desenhado, e mesmo assim este carrossel não serviria pra outra copy.

## Quando não forçar um conceito

Conceito ruim é pior que nenhum: vira enfeite, briga com o texto e deixa o carrossel com cara de fantasia. Não force quando:

- **As fotos já são o conceito.** Marca contemplativa ou `seco`, com fotos de uma mesma série (mesmo lugar, mesma luz). O que amarra é a tipografia constante e o texto procurando o vazio de cada foto. Grave isso com o `cm conceito`.
- **O gancho nomeia um objeto que as fotos já mostram** (a janela, o prato, a vitrine). A foto é o motivo. Redesenhar o objeto com formas ao lado dele mesmo só repete, em cima da foto atrapalha, e pequeno num canto vira ícone de enfeite. O conceito passa a ser de estrutura ou de luz: a ordem em que as fotos aparecem, o enquadramento que fecha no objeto a cada card, a cena que começa escura ou em preto e branco e termina clara e em cor.
- **O texto é literário** (receita `texto-literario`). O conceito é o silêncio.
- **O assunto é delicado:** luto, doença, dívida, demissão. Motivo brincalhão banaliza. Fique na estrutura.
- **O gancho não tem imagem:** é uma opinião abstrata, sem objeto, lugar nem formato, e os três candidatos saíram genéricos.
- **O motivo pediria ilustração** que as peças não fazem, ou texto que a copy não tem.
- **Cada item da lista já tem uma foto forte.** A série (o mesmo conjunto de texto em todos os cards, com a foto e a composição mudando) é a amarração.

Nesses casos use um **conceito de estrutura**. Ele não tem objeto nenhum, mas também abre na capa e volta no fecho:

- a foto da capa volta desfocada e escura como fundo do miolo, e nítida no fecho;
- a luz muda com a história: a cena de antes escura ou em preto e branco (`saturacao: 0`), a de depois clara e em cor, quando a copy fala de uma mudança (é o "contraste de sentido" de `regras.md`, e não filtro);
- uma dupla de cores alterna card a card e o fecho termina na cor da capa;
- o bloco de texto desce (ou sobe) um pouco a cada card;
- a palavra-chave da capa abre cada card do miolo, no mesmo lugar e na mesma cor;
- capa e fecho usam fotos da mesma série, com os blocos em posições espelhadas.

O teste final é o da última linha de `regras.md`: este carrossel serviria pra outra copy? Se serviria, volte ao passo 1.
