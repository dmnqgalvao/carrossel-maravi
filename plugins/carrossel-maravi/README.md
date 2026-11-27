# carrossel maravi

Plugin do Claude Code que diagrama carrosséis de Instagram. Você entrega a copy pronta, as fotos e a identidade da marca; o Claude divide o texto em cards, escolhe o layout de cada um pelo que o texto traz, encaixa o texto nas fotos sem cobrir rosto, confere o resultado e devolve os cards em imagens de 1080 x 1350.

É pra quem faz conteúdo pra Instagram e não quer montar card por card: social media, designer, dona de negócio. Não precisa saber programar. A conversa é em português, no chat.

## Como instalar (local)

No Claude Code, com a pasta deste repositório no seu computador:

```
/plugin marketplace add <caminho da pasta carrossel-maravi>
/plugin install carrossel-maravi@carrossel-maravi
```

Abra uma sessão nova depois de instalar. Na primeira vez que você usar, o plugin prepara o computador sozinho: instala o que precisa numa pasta própria (`~/.carrossel-maravi/`) e baixa um navegador invisível, que é quem desenha os cards, e um modelo que acha a pessoa nas fotos. Leva alguns minutos, só acontece uma vez e ocupa cerca de 550 MB no disco.

Precisa de Python 3.9 ou mais novo. Se o seu computador não tiver:

- **Mac:** quando o Claude rodar o `python3` pela primeira vez, o Mac oferece instalar as "ferramentas de linha de comando". Aceite, espere terminar e peça pro Claude tentar de novo.
- **Windows:** instale o Python pelo site oficial (python.org, marcando "Add python.exe to PATH") ou pela Microsoft Store, e abra uma sessão nova.
- **Linux:** instale o `python3` e o `python3-venv` pelo gerenciador de pacotes da sua distribuição.

## Como pedir

Escreva do seu jeito. A palavra mágica é **maravi**:

> faz um design maravi com essa copy e as fotos dessa pasta

Mande junto:

- **a copy**, colada na mensagem, num arquivo ou num link. Ela não é reescrita: o que você mandar é o que vai pros cards.
- **as fotos**, arrastando os arquivos, apontando uma pasta ou colando um link do Google Drive (aberto pra qualquer pessoa com o link).
- **a marca**: as cores, as duas fontes (a do título e a do texto) e o logo ou a arroba. Na primeira vez o Claude pergunta o que faltar e salva; nas seguintes, basta dizer o nome da marca. Fonte paga precisa do arquivo (`.ttf` ou `.otf`).

Se a marca já tem um estilo, dá pra ensinar: "aprende o estilo dessa marca" com um PDF baixado do Canva ou uma pasta de prints dos posts. O Claude olha tudo, escreve o estilo da marca e passa a seguir nos carrosséis novos.

Depois de ver a prévia, peça os ajustes na conversa ("título maior na capa", "troca a foto do card 3", "deixa essa foto em preto e branco") e, quando estiver bom, peça pra exportar.

## O que já faz

- Divide a copy em cards sem mudar uma palavra e avisa quando um card ficou com texto demais.
- Escolhe o layout pelo tipo de conteúdo de cada card (lista, comparação, passo a passo, número, depoimento, história e outros) e dá a cada carrossel um conceito visual próprio, tirado da copy.
- Acha a pessoa, o rosto e a área calma de cada foto, confere se achou certo e põe o texto onde ele cabe. Quando a foto não tem espaço pro texto, parte o card: a foto de um lado, o texto num painel liso do outro.
- Dá ritmo ao carrossel: alterna foto cheia com card partido, claro com escuro, e muda o texto de lugar de um card pro outro.
- Escolhe o tamanho da letra pela quantidade de texto: pouco texto, letra grande, pra o texto ocupar o card em vez de boiar nele.
- Guarda a identidade de cada marca: cores, fontes, caixa do título, assinatura, logo e elementos (fita, selo, textura).
- Aprende o estilo de uma marca a partir de designs que ela já tem.
- Ajusta a cor das fotos (preto e branco, contraste, brilho, realces e sombras) e recorta a pessoa pra palavra da capa passar por trás dela.
- Confere o carrossel contra as regras de design antes de mostrar: texto em cima de rosto, texto em cima da parte movimentada da foto, letra pequena demais, pouco contraste, texto fora do card, blocos que se atropelam, texto sempre do mesmo lado, card com espaço sobrando.
- Exporta em PNG, 1080 x 1350, na ordem de postar.

## O que ainda não faz

- **Tela de ajuste no navegador**, pra mexer nas peças com o mouse. Chega numa próxima versão; por enquanto os ajustes são pedidos no chat.
- **Ida pro Canva** como design editável. Chega numa próxima versão; por enquanto a entrega são as imagens, que você pode subir no Canva.
- **Vídeo dentro do card.**
- Não escreve a copy, não busca foto em banco de imagens e não gera imagem: trabalha com o texto e as fotos que você mandar.

## Onde ficam as coisas

- Cada carrossel vira uma pasta em `carrossel-maravi/<nome>/`, dentro da pasta em que você está trabalhando. As imagens finais ficam em `exportados/`.
- Marcas salvas, fontes que você mandou e referências de estilo ficam em `~/.carrossel-maravi/`, no seu computador.
- A sua gaveta, `~/.carrossel-maravi/repertorio/`, é uma pasta só sua pra guardar os templates e elementos que você comprou (catálogos de formas em `.md`, imagens e SVGs). O Claude olha a gaveta antes de escolher as formas e usa o que servir; nada dela sai do seu computador nem entra no plugin.
