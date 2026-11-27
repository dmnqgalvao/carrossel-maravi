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
- **Windows:** instale o Python pelo site oficial ([python.org/downloads](https://www.python.org/downloads/)): no instalador, marque "Add python.exe to PATH" antes de clicar em "Install Now". Instale também o [Git for Windows](https://git-scm.com/downloads/win), que dá ao Claude Code o terminal (Git Bash) em que o plugin roda. Depois feche e abra o Claude Code de novo.
- **Linux:** instale o `python3` e o `python3-venv` pelo gerenciador de pacotes da sua distribuição.

## Atualizar

Quando sai uma versão nova, o Claude avisa no começo da resposta, na hora em que você usa o plugin (ele confere uma vez por dia; sem internet, não diz nada).

Se você instalou pelo GitHub (`/plugin marketplace add dmnqgalvao/carrossel-maravi`), rode no terminal, ou peça pro Claude rodar:

```
claude plugin marketplace update carrossel-maravi && claude plugin update carrossel-maravi@carrossel-maravi
```

Ou no Claude Code: `/plugin`, aba **Marketplaces**, **carrossel-maravi**, **Update marketplace**. Na mesma tela dá pra ligar a atualização automática, que vem desligada pra marketplace que não é oficial. Se você instalou pela pasta do seu computador, atualize a pasta (baixe de novo ou `git pull`). Nos dois casos, abra uma sessão nova depois.

## Como pedir

Escreva do seu jeito. A palavra mágica é **maravi**:

> faz um design maravi com essa copy e as fotos dessa pasta

Mande junto:

- **a copy**, colada na mensagem, num arquivo ou num link. Ela não é reescrita: o que você mandar é o que vai pros cards.
- **as fotos**, arrastando os arquivos, apontando uma pasta ou colando um link do Google Drive (aberto pra qualquer pessoa com o link).
- **a marca**: as cores, as duas fontes (a do título e a do texto) e o logo ou a arroba. Na primeira vez o Claude pergunta o que faltar e salva; nas seguintes, basta dizer o nome da marca. Fonte paga precisa do arquivo (`.ttf` ou `.otf`).

Se a marca já tem um estilo, dá pra ensinar: "aprende o estilo dessa marca" com um PDF baixado do Canva ou uma pasta de prints dos posts. O Claude olha tudo, escreve o estilo da marca e passa a seguir nos carrosséis novos.

Depois de ver a prévia, você ajusta do jeito que preferir: pedindo na conversa ("título maior na capa", "troca a foto do card 3", "deixa essa foto em preto e branco") ou com o mouse, na tela de ajuste que o Claude abre no seu navegador. Quando estiver bom, exporte as imagens ou mande pro Canva.

## A tela de ajuste

Depois de mostrar o carrossel, o Claude abre uma tela no seu navegador, com os cards de verdade. Se você fechou a aba, peça "abre a tela" que ele manda o endereço de novo. Nela você:

- troca a ordem dos cards arrastando, duplica, apaga (com desfazer) e cria card novo;
- clica numa peça pra mover, aumentar pelas alças ou empurrar com as setas do teclado, e vê as linhas da margem;
- clica duas vezes num texto pra escrever ali mesmo, e muda tamanho, peso, cor da marca, alinhamento e destaque;
- mexe na foto (preto e branco, contraste, brilho, realces, sombras, escurecer, degradê), enquadra arrastando e troca a foto arrastando um arquivo do computador;
- vê os avisos de design aparecendo enquanto mexe, e onde está o rosto de cada foto;
- troca o fundo de um card por outra cor da marca, ou uma cor da marca por outra no carrossel inteiro;
- desfaz e refaz o que fez.

O que você mexe na tela e o que o Claude muda pelo chat vão pro mesmo projeto: um não apaga o trabalho do outro. Se os dois mexerem na mesma coisa ao mesmo tempo, fica o do Claude e a tela avisa.

A tela não cria marca nem troca fonte ou cor da marca, não desenha forma nova e não refaz a diagramação: isso é na conversa. Ela roda só no seu computador e fica aberta enquanto o Claude mantém o comando rodando.

## As duas saídas

Na aba **exportar** da tela (ou pedindo no chat):

- **imagens e vídeos (PNG/MP4)**: os cards em 1080 x 1350, numerados na ordem de postar, na pasta `exportados/`; o card com vídeo sai como MP4 (`02.mp4`), os outros como PNG. O botão "mostrar na pasta" abre a pasta.
- **abrir no Canva**: sai um PDF que o Canva abre como design editável, com os textos como texto. A tela mostra onde ele está e como importar:
  1. No Canva, clique em Criar design → Importar arquivo e escolha este PDF (ou arraste o PDF pra página inicial do Canva).
  2. Ele vira um design editável de 1080 × 1350: confira os textos antes de mexer.

  A tela também diz quais fontes o Canva já tem e quais você precisa subir no Canva antes de importar, e o que conferir em cada card (emoji, marca-texto, sublinhado e pessoa recortada vão como imagem ou forma à parte). Na primeira vez que importar, confira: a página com 1080 × 1350; texto por texto contra a copy (acentos, nada grudado, nenhum espaço comido, nada justificado); as fontes com o nome e o peso certos; o marca-texto e o sublinhado no lugar; as fotos trocáveis; a pessoa recortada por cima do título. O card com vídeo chega no Canva como imagem (a capa do vídeo): troque pelo MP4 exportado ou suba o vídeo no Canva.

Pra usar o "abrir no Canva" pela primeira vez depois de atualizar o plugin, rode o instalador de novo (peça pro Claude: ele traz a peça que prepara as fontes do PDF).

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
- Abre uma tela no navegador pra você ajustar com o mouse (seção "A tela de ajuste").
- Põe vídeo dentro do card (na caixa ou no card todo, com texto por cima), com corte, capa e som, e exporta esse card em MP4.
- Exporta em PNG (e MP4 o card com vídeo), 1080 x 1350, na ordem de postar, ou num PDF que abre editável no Canva.

## O que ainda não faz

- **Peça que atravessa de um card pro outro** (foto panorâmica, elemento na emenda).
- Os testes automáticos rodam no Mac, no Windows e no Linux. No dia a dia, só foi usado no Mac: no Windows, se algo estranhar, conte.
- Não escreve a copy, não busca foto em banco de imagens e não gera imagem: trabalha com o texto e as fotos que você mandar.

## Onde ficam as coisas

- Cada carrossel vira uma pasta em `carrossel-maravi/<nome>/`, dentro da pasta em que você está trabalhando. As imagens finais ficam em `exportados/`.
- Marcas salvas, fontes que você mandou e referências de estilo ficam em `~/.carrossel-maravi/`, no seu computador.
- A sua gaveta, `~/.carrossel-maravi/repertorio/`, é uma pasta só sua pra guardar os templates e elementos que você comprou (catálogos de formas em `.md`, imagens e SVGs). O Claude olha a gaveta antes de escolher as formas e usa o que servir; nada dela sai do seu computador nem entra no plugin.
