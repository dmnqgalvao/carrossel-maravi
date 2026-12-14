# Direção de arte: a revisão antes de mostrar

O `conferir` diz que nada quebrou. Esta revisão diz se está bom. Ela vem depois de compor e antes de mostrar, uma vez por entrega:

1. Rode `cm revisar "$PRJ"`, abra `previa/revisao.jpg` e leia os números. A folha mostra os cards numerados lado a lado, na ordem em que a pessoa passa, e a capa no tamanho em que ela aparece no feed (1/6).
2. Comece pelos fundamentos (`fundamentos.md`): passe card por card a grade, o alinhamento, a proximidade, o respiro, a hierarquia, o contraste, a repetição, o equilíbrio, a tipografia e a foto. Fundamento quebrado se corrige antes de qualquer outra coisa, mesmo que o `conferir` não tenha pegado.
3. Responda ao checklist abaixo, card por card e na sequência, por escrito, pra você: uma linha por pergunta.
4. Escolha o card mais fraco e refaça ele uma vez (o ciclo `compor`, `medir`, `conferir`). Se ele já está no ponto, diga numa linha por quê.
5. Grave o que achou e o que mudou: `cm revisar "$PRJ" --achou="…" --mudou="…" --mais-fraco N`.
6. Ao mostrar, uma linha pra pessoa sobre o que a revisão mudou ("o card 4 repetia o 3; virou foto cheia").

## O checklist

- **A capa para o dedo?** Na miniatura do feed, tem uma coisa grande (uma foto forte, uma palavra, um número) que segura o olho? Se tudo é médio, nada para o dedo. Número que ajuda: o título a 1/6 com 12 px ou mais, e a escala da capa de 2× pra cima.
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

## Exemplo inventado

Carrossel de uma padaria, 6 cards, ideia "o pão inteiro que vai sendo fatiado". A revisão achou: capa a 1/6 com 22 px (lê), escala 3,1×; cards 3 e 4 com o mesmo arranjo; o fecho sem a ideia. Card mais fraco: o 4, que repetia o 3 e tinha o pão pequeno num canto. Mudou: o 4 virou a fatia recortada saltando por cima do título, e o fecho ganhou o pão todo fatiado na tábua. Pra pessoa: "na revisão, o card 4 deixou de repetir o 3 e o fecho fecha a história do pão".
