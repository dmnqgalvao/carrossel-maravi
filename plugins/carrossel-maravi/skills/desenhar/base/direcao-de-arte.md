# Direção de arte: a revisão antes de mostrar

O `conferir` diz que nada quebrou. Esta revisão diz se está bom. Ela vem depois de compor e antes de mostrar, uma vez por entrega:

1. Rode `cm revisar "$PRJ"`, abra `previa/revisao.jpg` e leia os números. A folha mostra os cards numerados lado a lado, na ordem em que a pessoa passa, e a capa no tamanho em que ela aparece no feed (1/6).
2. Comece pelos fundamentos (`fundamentos.md`): passe card por card a grade, o alinhamento, a proximidade, o respiro, a hierarquia, o contraste, a repetição, o equilíbrio, a tipografia e a foto. Fundamento quebrado se corrige antes de qualquer outra coisa, mesmo que o `conferir` não tenha pegado.
3. Responda ao checklist abaixo, card por card e na sequência, por escrito, pra você: uma linha por pergunta. Passe também pela lista "O que reprovou em carrossel de verdade".
4. Escolha o card mais fraco e refaça ele uma vez (o ciclo `compor`, `medir`, `conferir`). Se ele já está no ponto, diga numa linha por quê.
5. Grave o que achou e o que mudou: `cm revisar "$PRJ" --achou="…" --mudou="…" --mais-fraco N`.
6. Ao mostrar, uma linha pra pessoa sobre o que a revisão mudou ("o card 4 repetia o 3; virou foto cheia").

## O checklist

- **A capa para o dedo?** Na miniatura do feed, tem uma coisa grande (uma foto forte, uma palavra, um número) que segura o olho? Se tudo é médio, nada para o dedo. Quase sempre quem para o dedo é a foto no card todo, e a capa não precisa carregar o conceito: ele mora nos cards de dentro. Número que ajuda: o título a 1/6 com 12 px ou mais, e a escala da capa de 2× pra cima.
- **Dá pra entender em 1 segundo o que é?** Tape o resto e leia só o que é grande: o assunto aparece? "Três erros na marmita" se entende; "Pensei muito antes de escrever isso" não.
- **A hierarquia está clara?** Em cada card, um ponto de entrada só, e o resto apoia. Escala abaixo de 1,5× no miolo é sinal de que tudo fala no mesmo volume.
- **O ritmo alterna entre os cards?** Olhe a folha de longe: claro e escuro, foto cheia e card partido, bloco em lugares diferentes. Dois cards seguidos com o mesmo arranjo (o número aponta) fazem o carrossel parecer molde.
- **A ideia visual está presente e não virou enfeite?** Ela abre na capa, faz um trabalho em pelo menos um card do miolo e volta resolvida no fecho. Se você tirar a ideia de um card e ele não perder nada, ali ela era enfeite.
- **Tem pelo menos um momento de surpresa?** Um card que quebra o padrão de propósito: a palavra que sangra, o objeto recortado saindo da janela, a colagem, o texto em curva abraçando o prato, uma escala exagerada. Um basta; todos cansam.
- **O último card fecha?** Ele responde à capa, devolve a pergunta ou faz o convite, e a ideia volta resolvida (o pote cheio, a folha do calendário preenchida). Se o fecho serviria pra qualquer carrossel, ele não fecha este.
- **Qual é o card mais fraco, e por quê?** Sempre tem um. Diga qual e o motivo numa frase ("o 5 repete o arranjo do 4 e tem 40% de texto"). É ele que você refaz.

## Como ler os números

- **escala** (maior letra ÷ menor, sem a assinatura): na capa, de 2× pra cima; no miolo, de 1,5× pra cima. Um tamanho só é escolha, não defeito (a frase que é o card inteiro).
- **texto** (quanto do card as caixas de texto cobrem): acima de 35% o card está falando demais, ou a letra está grande demais pra foto. Em card só de tipografia isso é esperado.
- **arranjo repetido**: dois cards vizinhos com as mesmas peças nos mesmos lugares. Na série (`tipo: "lista"`) a repetição é a forma e não conta.
- **ideia**: em que cards a peça com `"ideia": true` aparece. Na capa sempre; no miolo, em um ou dois; no fecho, de volta.
- **capa no feed**: o título dividido por 6. Abaixo de 12 px, ninguém lê rolando.

Os números apontam; quem decide é o olho. Um número fora da faixa com motivo fica, e o motivo vai numa linha.

## Acabamento de revista

Depois do checklist, passe o olho no acabamento. É o que separa um card certo de um card de revista:

- **Grade.** Todo bloco encosta numa linha da grade: a margem, uma coluna ou o centro. Um eixo por card (tudo encostado na mesma borda, ou tudo centralizado), as bordas de peças vizinhas coincidindo (a tarja começa no x do cartão, a foto termina onde o texto termina), a assinatura fixa no mesmo lugar em todos os cards e nada girado sem pedido: orgânico não é girar.
- **Título em bloco.** As linhas do título grande têm larguras parecidas e nenhuma palavra fica sozinha na última; entrelinha apertada (0,88 a 0,95) e letras juntas. Quebre a linha com `\n` até o bloco fechar.
- **Destaque que pega a oração.** O marca-texto ou o negrito vai na frase inteira que importa, não numa palavra solta; no máximo dois por card, e de cores diferentes quando são dois.
- **Mídia em grupo.** Duas a quatro mídias numa faixa que enche a largura, de tamanhos um pouco diferentes e pisando uma na outra (`faixa-de-midias`), seguram mais que uma foto pequena perdida no card.
- **Miúdos nas junções.** Se a marca tem elementos pequenos (estrela, clipe, cursor, adesivo), eles prendem os cantos dos blocos (o canto do título, o canto da foto, metade pra fora), de 60 a 120 px, de 4 a 8 por card. Nunca em cima do texto nem soltos no meio do vazio pra tapar buraco. Objeto grande, só um por card, e ele conta o assunto.
- **Ordem das faixas.** Título, mídia e texto mudam de ordem de um card pro outro (título, mídia, texto; mídia no topo, depois título e texto; título e texto numa coluna, mídia na outra; zigue-zague). Dois vizinhos na mesma ordem é o "arranjo repetido" de outro jeito.
- **Colagem editorial** (quando a marca usa a linguagem: `repertorio.md`, `colagem-editorial`):
  - card de texto está no papel claro, e a cor forte vem das fotos, do marca-texto e das etiquetas (`conferir A22`)?
  - **cada objeto tem relação com o texto do card?** Leia o card e diga, objeto por objeto, de que frase ele é. O que não é de nenhuma sai: objeto que só tapa vazio é enfeite;
  - os objetos estão nas junções (canto de foto, entre título e foto), pequenos, e não boiando no meio?
  - recortes limpos, sem borda branca nem fundo quadrado (`conferir A21`)?
  - a foto da pessoa na capa é a atual? Foto antiga dela na capa só se ela pediu;
  - traço fino, fotos em grupo, uma palavra em marca-texto no título?
- **Até o pé.** O último bloco termina perto da margem de baixo. Um vazio grande embaixo, sem motivo, é card inacabado: aumente a mídia ou a letra, ou desça o bloco.

## O que reprovou em carrossel de verdade

Lições de dezenas de carrosséis de marcas reais, aprovados e reprovados por quem encomendou; valem pra qualquer marca. Entre aspas, o motivo que a pessoa deu.

- **Capa é foto forte no card todo e o título, mais nada.** O que saiu em todas as correções foram as peças a mais empilhadas sobre a foto: widget, player, etiqueta ou selo de número, cupom, tira de polaroides. A palavra ou o número grande dentro do título continua valendo (regra 4); capa diagramada em fundo chapado "não performa" em perfil de pessoa. Quem para o dedo é a foto (o rosto, o prato, a cena reconhecível); o conceito mora nos cards de dentro. **A foto fica com o fundo dela:** pessoa recortada sobre cor, fundo trocado e fundo borrado reprovaram em marcas diferentes, porque o cabelo recorta mal ("o recorte fica feio"). Se o título encosta no rosto, afaste o enquadramento ou peça uma foto mais aberta, com sobra em cima. A exceção é a da regra 3, com o contorno conferido de perto.
- **Título sobre foto cheia: compacto, centralizado, hierarquia forte.** Uma parte grande e o resto pequeno, `espaco_letras` de −0,03 a −0,075; no título curto sobre foto cheia (bloco de 2 ou 3 linhas, em minúsculas), a entrelinha desce a 0,8 a 0,9, a exceção à faixa de `regras.md`. Grande não é gigante sempre: letra enorme em todo card ("não tá delicado") e título de capa grande demais ("muito big") foram reprovados. Marca delicada pede letra pequena e fina. **Em poucos blocos, todos do mesmo jeito:** tarjas empilhadas, palavra solta ao lado de palavra junta e espaço diferente entre as linhas deram "confuso", "não tá padronizado". Quebre a frase onde ela respira, em no máximo 3 blocos (um acima e um abaixo do rosto já bastam), com a mesma letra e o mesmo espaço; cor diferente só na palavra-chave. Capa confusa se resolve juntando o texto, não apagando a cena.
- **Pedido vago: "mais elegante", "ainda tá feia".** Elegante é tirar, não acrescentar: saem a tarja, a sombra, o número gigante e o segundo efeito, e o selo fica pequeno. O aprovado foi letra branca, fina ou média, de 40 a 60 px, num tamanho só, em um bloco no centro ou em 2 ou 3 blocos curtos em volta da pessoa, com a foto inteira (exceção à regra 4, só com esse pedido ou na marca delicada). E capa reprovada duas vezes vira opções: 2 ou 3 lado a lado, com a mesma foto e a mesma copy, mudando só a diagramação. A pessoa aponta em segundos o que não sabe descrever. Foto que ela já escolheu não se troca no caminho.
- **Fotos tratadas como uma série antes de desenhar.** Foto de celular crua, acinzentada, foi "horrível". Mesma temperatura, mesmo contraste e a mesma família de cor em todos os cards, a cor estranha puxada pra paleta, sem saturar demais ("Ajuste de cor da foto", em `regras.md`). O rascunho já vai com acabamento: a pessoa julga pelo que vê.
- **Foto grande: "a foto é o que vende".** Nada de faixa larga de fundo com a foto pequena; prefira o texto sobre a foto (área calma, depois na ordem da regra 18: outro enquadramento, bloco chapado e, na marca que trata foto, película só onde vai o texto) a um bloco que encolhe a imagem. Nada cobre o assunto. Antes e depois ocupa 70% do card ou mais, com a mesma pose, ângulo e escala nas duas fotos. **E sem sombra atrás da letra** ("odeio sombreado em texto"): o branco se lê porque pousa numa parte escura da foto, não porque ganhou uma mancha (`conferir A28`).
- **Cada foto entra uma vez** ("se usou uma vez, já usou"). A exceção é a mesma foto como fundo desfocado ou escurecido, repetida de propósito pra unir o miolo (`conferir A25`). **Foto pequena não vai grande:** a de 480 px esticada no card e a pessoa recortada pixelada foram "feio"; vai numa janela do tamanho que ela aguenta, ou peça o arquivo maior (`conferir A26`). Imagem de item (capa de livro, pôster, print, embalagem) vai inteira e reta; foto de grupo encaixa pela largura, pra não cortar gente.
- **Coisa real em vez de interface inventada.** Mockup genérico de tela (site, perfil de rede social, player, ícones de videochamada) foi reprovado; o print real, ou a foto da pessoa usando a coisa, foi aprovado. Vale pro depoimento: redigitado numa caixa de texto ele "descredibiliza"; entra o print da conversa, só o balão, com nome e foto de quem falou cobertos. Sem o print, peça; nunca monte um balão falso.
- **Sem "cara de design" na marca pessoal ou orgânica.** Papel, clipe, carimbo, selo, polaroide com fitinha, letra à mão, textura de parede, foto impressa torta e peça girada foram "forçação" e "grosseiro". O orgânico vem da foto real e da montagem limpa (foto cheia, mosaico colado sem moldura, tipografia refinada). Enfeite só quando a marca pede.
- **Coesão pela repetição, variedade pelo arranjo.** O mesmo fundo ou tratamento no miolo une, e o arranjo muda de card pra card; num lote, cada carrossel tem o seu conceito. Lista de itens com foto vira mosaico, uma foto por item (2 × 2 é o ideal), cada item sobre a foto dele e o título no cruzamento.
- **Copy longa troca de forma** (painel embaixo com o título na emenda, card partido) em vez de empilhar caixas sobre a foto. Balão ou legenda de objeto fica perto do objeto, com linha curta, em posição diferente a cada card.
- **Referência é vocabulário, não página pra preencher.** Trocar texto e foto num molde que não cabe na copy foi "peba, não criou nada": escolha a forma pela estrutura da copy (quantos cards, frase curta ou título com texto, lista). Antes de mostrar, compare lado a lado com as imagens da referência (não com a descrição), e cada card leva 2 ou 3 recursos que se veem nela. O contrário também reprova: a mesma fonte com a mesma diagramação da referência é "cópia descarada". Da referência de outro perfil vem a lógica (o papel da foto, a quantidade de texto, a ordem dos cards); a fonte, as cores e a ideia que costura os cards são da marca.

## Exemplo inventado

Carrossel de uma padaria, 6 cards, ideia "o pão inteiro que vai sendo fatiado". A revisão achou: capa a 1/6 com 22 px (lê), escala 3,1×; cards 3 e 4 com o mesmo arranjo; o fecho sem a ideia. Card mais fraco: o 4, que repetia o 3 e tinha o pão pequeno num canto. Mudou: o 4 virou a fatia recortada saltando por cima do título, e o fecho ganhou o pão todo fatiado na tábua. Pra pessoa: "na revisão, o card 4 deixou de repetir o 3 e o fecho fecha a história do pão".
