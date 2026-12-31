# Manual do carrossel maravi

O carrossel maravi é um plugin do Claude Code que diagrama carrosséis de Instagram. Você entrega a copy pronta, as fotos e a identidade da marca. O Claude divide o texto em cards, desenha cada um, confere o resultado e devolve as imagens em 1080 × 1350, na ordem de postar.

Você não precisa saber programar nem decorar comando. Tudo é pedido em português, na conversa.

## 1. Instalar

Na aba **Code** do aplicativo do Claude no computador, cole esta mensagem e envie (aceite quando ele pedir permissão pra rodar um comando):

```
Instala o plugin carrossel-maravi deste link: https://github.com/dmnqgalvao/carrossel-maravi. Faz tudo você pelo terminal (se o comando claude não existir, usa o programa da variável CLAUDE_CODE_EXECPATH) e, se faltar o Git, me ajuda a instalar.
```

Depois abra uma sessão nova.

<details><summary>Prefere pelo comando?</summary>

Um de cada vez, e o segundo só depois que o primeiro disser que deu certo:

```
/plugin marketplace add dmnqgalvao/carrossel-maravi
```

```
/plugin install carrossel-maravi@carrossel-maravi
```

</details>

Depois abra uma sessão nova.

Na primeira vez que você usar, o plugin prepara o computador sozinho: cria uma pasta própria (`~/.carrossel-maravi/`), baixa um navegador invisível, que é quem desenha os cards, e um modelo que acha a pessoa nas fotos. Leva alguns minutos, acontece uma vez só e ocupa cerca de 550 MB.

Ele precisa de Python 3.9 ou mais novo. Se o computador não tiver, o Claude avisa e diz o que fazer:

- **Mac:** é aceitar a instalação das "ferramentas de linha de comando" que o próprio sistema oferece, esperar terminar e pedir pro Claude tentar de novo.
- **Windows:** baixe o Python em [python.org/downloads](https://www.python.org/downloads/) e abra o instalador. Na primeira tela, marque **"Add python.exe to PATH"** e clique em **"Install Now"**. Instale também o [Git for Windows](https://git-scm.com/downloads/win) (pode ir clicando em "Next" até o fim): ele traz o Git Bash, o terminal que o Claude Code usa pra rodar o plugin. Depois feche e abra o Claude Code de novo.
- **Linux:** instale o `python3` e o `python3-venv` pelo gerenciador de pacotes da sua distribuição.

### Atualizar

Quando sai uma versão nova, o Claude avisa logo no começo da resposta, na hora em que você usa o plugin: "tem versão nova do carrossel maravi". Ele confere uma vez por dia, lendo só o número da versão publicada no GitHub (nada seu vai junto); sem internet, não diz nada e o carrossel segue igual.

**O plugin está sempre melhorando**, então atualize sempre que ele avisar. Cole na aba Code:

```
Atualiza o plugin carrossel maravi pra mim, pelo terminal. Usa o comando claude ou, se ele não existir, o programa no caminho da variável CLAUDE_CODE_EXECPATH (entre aspas). Roda nele, um de cada vez: plugin marketplace update carrossel-maravi; depois plugin update carrossel-maravi@carrossel-maravi. Me diz qual versão ficou.
```

Depois abra uma sessão nova: é nela que a versão nova entra.

**Atualizar sozinho:** o Claude Code só atualiza sozinho os plugins oficiais; o carrossel maravi vem com isso desligado. Pra ligar: `/plugin`, aba **Marketplaces**, **carrossel-maravi**, e ligue a atualização automática (auto-update). Aí ele atualiza sozinho pouco depois de você começar uma sessão, e a versão nova vale a partir da sessão seguinte.

## 2. O primeiro carrossel

A palavra mágica é **maravi**. Escreva do seu jeito:

> maravi: faz esse carrossel pra mim

E mande junto três coisas:

1. **A copy**, já dividida por card ou em texto corrido. Pode colar na mensagem, mandar um arquivo ou um link. O plugin não reescreve: o que você mandar é o que vai pros cards.
2. **As fotos**, arrastando os arquivos, apontando uma pasta ou colando um link do Google Drive aberto pra quem tem o link.
3. **A marca**: cores, fontes e assinatura. Na primeira vez o Claude pergunta o que faltar e salva. Nas seguintes, basta dizer o nome dela.

O que acontece depois:

1. O Claude confere a marca e as fontes.
2. Traz as fotos e analisa cada uma: onde está a pessoa, onde está o rosto, onde tem espaço calmo pro texto.
3. Divide a copy em cards e olha o que você já marcou como gostei e não gostei nessa marca.
4. Rabisca **três caminhos** (seguro, ousado e fora da caixa), cada um com uma ideia visual, e mostra só a capa e o card 2 de cada. É a única hora em que ele espera você: escolha um (veja "Três caminhos", logo abaixo).
5. Desenha o carrossel inteiro a partir do caminho escolhido, mede e confere.
6. Mostra uma folha com todos os cards lado a lado e abre a tela de ajuste no seu navegador.
7. Você ajusta: pedindo na conversa ou mexendo com o mouse na tela.
8. Quando estiver bom, você exporta as imagens ou manda pro Canva.

### Três caminhos

Antes de desenhar tudo, o Claude te mostra três rascunhos lado a lado, cada um com o rótulo, a ideia visual (o objeto ou a cena que mostra o conteúdo: um dominó, um bilhete, uma ampulheta) e o conceito:

- **seguro**: o mais claro e direto;
- **ousado**: mais contraste, mais escala, uma forma menos óbvia;
- **fora da caixa**: a ideia mais inesperada que ainda se lê no feed.

Escolha na tela, no botão **quero esse**, ou diga na conversa ("vai o ousado"). Na tela aparece "pronto: volte na conversa e diga 'segue'". Quer misturar? Peça: "a capa do ousado com o card 2 do seguro". Não quer rascunho? Diga "faz direto" ou "sem rascunho" e ele desenha o carrossel inteiro de uma vez (no "faz igual a esse post" e nos ajustes ele também não rabisca).

### Gostei / não gostei

Na tela, ao lado do card aberto (no canto de cima, à direita), tem **♥ gostei**, **✕ não gostei** e uma linha pra dizer por quê (não precisa). Clicou, fica marcado e a miniatura ganha o sinal; clicar de novo desmarca. Na conversa vale igual: "gostei do card 3, a foto grande", "não gostei da capa, ficou pesada".

Isso fica guardado só no seu computador, por marca, e o Claude olha antes de rabiscar os próximos caminhos: o que você gostou puxa, o que não gostou não volta. Pra ver tudo que marcou, peça "mostra o meu gosto da marca X".

### Título em curva, objeto recortado, colagem

Três peças pra sair do retângulo, que você pede com as suas palavras:

- **Título em curva:** "faz o título em curva", "a palavra abraçando o prato", "curva pra cima". O texto corre num arco (pra cima, como um sorriso, ou pra baixo, como um arco-íris). Na tela, a aba texto tem o deslizante **curva**; dois cliques ainda editam o texto (ele aparece reto enquanto você escreve). Vai melhor em título curto, de uma ou duas linhas. No Canva ele chega como imagem: pra mudar a palavra lá, escreva de novo e use Efeitos › Curvar.
- **Objeto recortado:** "recorta a xícara da foto 2", "tira o fundo do produto", "o livro saindo do card". O Claude recorta só o objeto (no Mac, com o mesmo recurso do "recortar objeto" do app Fotos; nos outros computadores, com um modelo pequeno que ele baixa na primeira vez) e põe ele no card como uma figura que você move, aumenta, gira e muda de camada na tela. Se ele pegou o objeto errado, diga qual ("a xícara da esquerda").
- **Colagem:** "faz uma colagem com essas fotos", "as fotos jogadas na mesa", "em pilha", "em diagonal". Fotos e recortes sobrepostos, levemente tortos, sem fita adesiva nem moldura de polaroid (só se a sua marca usar). São três jeitos (espalhada, pilha, diagonal) e "outra colagem" sorteia outro arranjo. Serve pra bastidor, coleção, "o que tem dentro", várias provas juntas; não serve quando cada foto precisa ser lida sozinha.

### A revisão antes de te mostrar

Antes de mostrar, o Claude faz uma revisão de diretora de arte: olha os cards lado a lado e a capa no tamanho do feed, se pergunta se a capa para o dedo, se o ritmo alterna, se tem um momento de surpresa e se o último card fecha, escolhe o card mais fraco e refaz. Quando te mostra, ele diz numa linha o que a revisão mudou.

## 3. A marca

Uma marca é salva uma vez e vale pra todos os carrosséis dela. O que informar:

| o quê | exemplo |
|---|---|
| Cores | "rosa #fb76b2, texto #2b2b2b, fundo claro #f7f7f7" |
| Fontes | "títulos em tal fonte em negrito, texto na mesma fonte regular" |
| Assinatura | "@suamarca pequeno, embaixo, no centro" ou o logo |
| Jeito | "limpo, sem enfeite" ou "enfeitado, artesanal" |
| Cantos | retos ou arredondados |
| Traço fixo | "moldura de cor em volta dos cards claros" |
| Sobre a foto | "quando escurecer a foto, usa o azul da marca, não preto", ou "nada de degradê nem película nas fotos" (aí o texto vai pra uma parte calma da foto ou pra um bloco de cor, e a foto fica como veio) |

**O jeito da marca muda o desenho inteiro.** Numa marca seca, o destaque é só cor e peso de letra. Numa enfeitada entram etiqueta torta, tarja, textura e ilustração.

**Fonte paga:** mande o arquivo (`.ttf` ou `.otf`) antes de pedir o carrossel. Sem o arquivo o plugin para e pede. Se você mandar seguir sem ela, ele usa a mais parecida que tiver e te diz qual entrou no lugar.

**Elementos da marca:** textura de fundo, moldura, selo, personagem, ilustração. Mande os arquivos (PNG com fundo transparente funciona melhor) e diga o que é cada um. Se a marca tem um elemento com variações, como uma personagem em várias poses, o plugin usa uma por card e reúne todas no final.

**Ensinar o estilo de uma marca que já existe:** diga "aprende o estilo dessa marca" e mande os links ou os arquivos (seção 4).

**Mudar uma marca salva:** é só pedir ("na marca tal, a assinatura agora é embaixo à esquerda"). A mudança vale pros próximos carrosséis.

## 4. Ensinar o estilo de uma marca

- Você manda o link e pronto: pasta ou arquivo do Google Drive, endereço de uma imagem, link do Canva, do Pinterest ou do Instagram. Não precisa saber a diferença entre eles.
- Drive aberto por link e imagem direta o plugin baixa sozinho.
- Instagram e Pinterest ele abre no **seu** navegador, com você já logada, e vai salvando card por card. É mais lento, e perfil inteiro é por partes: ele combina com você quais posts. Ele só olha: não curte, não segue, não comenta.
- Se o seu Claude não tem navegador (ou o navegador não consegue salvar imagem), ele pede os prints, e agora recorta sozinho o que é interface.
- Do Canva ele continua preferindo o PDF, porque só o PDF deixa medir fonte e tamanho.
- O que ele aprende vira uma ficha que você lê e corrige, com o que ele mediu, o que viu e em que post viu, e o que ficou em dúvida pra te perguntar.
- Você pode pedir "faz igual a esse post": ele segue a estrutura, card a card, com a identidade da sua marca.
- Depois de aprender, ele oferece uma amostra ao lado de um post seu, pra você ver se aprendeu. A amostra não é pra postar: usa o texto de um post que já existe.
- As referências ficam só no seu computador. De marca alheia ele aprende o jeito de montar; não copia logotipo, foto nem ilustração.

## 5. As fotos

**Como mandar.** As fotos que você manda são as do conteúdo, e todas entram no carrossel. Dá de três jeitos:

- **anexando ou arrastando os arquivos** na mensagem;
- **apontando uma pasta** do computador;
- **colando o link de uma pasta ou de um arquivo do Google Drive**, aberto pra "qualquer pessoa com o link".

Se uma foto tem que ir num card específico, diga na copy: "card 3: usar a foto da vitrine". Se sobrarem fotos pros cards que a copy pede, o Claude conta e propõe o que fazer (um mosaico, um card a mais, ou você escolhe), em vez de deixar alguma de fora calado. Print colado direto na conversa às vezes não chega como arquivo: se ele pedir, mande o arquivo ou o link.

**Vídeo também entra.** Mande o vídeo (MP4, MOV, M4V ou WEBM, até 500 MB e 90 segundos) do mesmo jeito que as fotos: arquivo, pasta ou link do Drive. Ele vai pro card como um vídeo de verdade, na caixa que o Claude escolher (ou no card todo), com o texto e os outros elementos por cima ou por baixo. Na hora de exportar, esse card sai como vídeo (MP4); os outros continuam imagem. O Instagram aceita até 60 segundos por card de carrossel: passou disso, o plugin avisa pra cortar.

**Onde cada foto vai:**

- **Foto de rosto:** se o material tem uma só, ela vai pra capa.
- **Print de tela, capa de livro, produto, antes e depois:** aparecem inteiros, numa janela, sem corte e sem texto por cima.
- **Foto de cena com espaço calmo** (céu, parede, parte escura): fica no card todo, com o texto no espaço calmo.
- **Foto de cena sem espaço:** o card é partido, com a foto de um lado e o texto num painel liso do outro.


**Ajuste de cor:** peça na conversa. "Deixa a foto do card 2 em preto e branco", "mais contraste na capa", "clareia as sombras do card 5".

**Quando a análise da foto erra:** em ilustração, objeto ou print, ela às vezes enxerga uma pessoa que não existe. O Claude confere e corrige antes de desenhar. Se você notar um texto fugindo de um rosto que não está lá, é só avisar.

## 6. Pedir ajustes

Fale como falaria com uma designer:

- "título maior na capa"
- "troca a foto do card 3 pela da vitrine"
- "o card 4 ficou com texto demais, divide em dois"
- "sobe o bloco de texto do card 2"
- "esse card eu faria com a foto no card todo"
- "tira o negrito do meio do texto"
- "o último card no mesmo fundo dos outros"
- "mostra a folha de novo"

Depois de cada ajuste o Claude mede e confere de novo.

## 7. A tela de ajuste

Depois de mostrar o carrossel, o Claude abre uma tela no seu navegador com os cards de verdade, nas cores e fontes da marca. Se você fechou a aba, peça "abre a tela" e ele manda o endereço de novo.

Do lado esquerdo, em cima, ficam os cards em miniatura; no meio, o card aberto; à direita, as abas **texto**, **foto**, **estilo**, **conferir** e **exportar**.

O que dá pra fazer:

- **Cards:** arraste uma miniatura pra trocar a ordem. Passando o mouse aparecem "duplicar" e "apagar" (apagou sem querer? clique em "desfazer" no aviso que aparece). O **+** no fim cria um card vazio ou duplica o aberto.
- **Peças:** clique numa peça pra selecionar. Arraste pra mover, puxe as alças pra aumentar (com Shift a proporção fica), ou use as setas do teclado (com Shift anda mais). A bolinha acima da peça gira (com Shift, de 15 em 15 graus). Na foto é como no Canva: puxar um **canto** aumenta ou diminui a foto inteira, sem cortar nada do que aparece; puxar um **lado** corta (ou mostra mais da foto daquele lado), sem a foto sair do lugar, até a borda da foto. As linhas tracejadas rosa são a margem e o limite acima da assinatura. Arrastando, quando a peça chega no meio do card (na horizontal ou na vertical) ela encaixa e aparece uma linha rosa confirmando; o mesmo quando encosta na margem. Segure Cmd (Ctrl no Windows) pra arrastar sem encaixar.
- **Mandar uma peça pra frente ou pra trás:** com a peça selecionada, os botões **camada** embaixo do card: **avançar** e **recuar** passam uma camada; **pra frente** e **pra trás** levam pra frente ou pra trás de tudo. No teclado, como no Canva: Cmd+] e Cmd+[ (uma camada), Cmd+Option+] e Cmd+Option+[ (tudo); no Windows, Ctrl e Alt. A pessoa recortada da foto vai junto, sempre por cima da foto dela.
- **Texto:** dois cliques no texto pra escrever ali mesmo; Enter quebra a linha, Esc cancela, clicar fora confirma. Na aba texto você muda tamanho, peso, cor (só as da marca), alinhamento e o destaque (sublinhado, marca-texto, negrito). Selecionando uma palavra, o destaque vale só pra ela. Dois deslizantes mexem no respiro do texto inteiro (também o de dentro da tarja): **espaço entre letras** afasta ou aproxima as letras (de -0,05 a 0,3; 0 é o normal da fonte) e **espaço entre linhas** afasta ou aproxima as linhas (de 0,8 a 2; o normal é 1,2). O card muda enquanto você arrasta, e Cmd+Z desfaz.
- **Frase dentro de uma caixa de cor (tarja):** na aba texto, **separar caixa e texto** vira duas peças no mesmo lugar, que você move, apaga e muda de camada uma sem a outra; **tirar o fundo** apaga a caixa e deixa só o texto. Cmd+Z volta a tarja inteira.
- **Foto:** na aba foto você mexe em saturação (zero é preto e branco), contraste, brilho, realces, sombras, escurecer e degradê. "Enquadrar" deixa arrastar a foto dentro da caixa e dar zoom. Pra trocar a foto, arraste um arquivo do computador pra cima dela. "Voltar ao original" desfaz os ajustes.
- **Vídeo:** ele toca no card aberto, mudo e em loop. Na aba foto valem os mesmos ajustes da foto (saturação, contraste…), o enquadrar e as alças, e aparecem os controles dele: **pausar/tocar**, **cortar** (o início e o fim, ou "marcar início aqui" e "marcar fim aqui" com o vídeo no ponto certo), a **capa** (o quadro parado que vai na prévia e no Canva; "usar o quadro de agora" pega o que está na tela) e o **som** (ligado, o áudio do vídeo vai junto no MP4). Pra trocar o vídeo, arraste outro arquivo pra cima dele; arrastar um vídeo pra cima de uma foto transforma a foto em vídeo.
- **Estilo:** mostra a identidade da marca, troca o fundo do card por outra cor da marca e troca uma cor da marca por outra no carrossel inteiro.
- **Conferir:** os avisos de design aparecem enquanto você mexe. Clique num aviso pra ir direto na peça. O botão "rosto", embaixo, mostra onde está o rosto em cada foto.
- **Gostei / não gostei:** ao lado do card aberto, no canto de cima (veja a seção 2). Com os três caminhos na mesa, a tela abre neles, e volta ao normal quando um for escolhido.
- **Desfazer e refazer:** as setinhas lá em cima, ou Cmd+Z e Shift+Cmd+Z (no Windows, Ctrl).

Tudo que você faz fica salvo sozinho no projeto (o "● salvo" em cima mostra). Você e o Claude mexem no mesmo carrossel: se você pede uma mudança no chat com a tela aberta, ela aparece na tela em um segundo, sem apagar o que você fez. Se os dois mexerem na mesma coisa ao mesmo tempo, fica o do Claude e a tela avisa.

O que a tela não faz (é na conversa): criar ou mudar a marca, trocar fonte, desenhar forma nova, refazer a diagramação de um card. A tela roda só no seu computador: ninguém de fora vê.

## 8. O que o plugin confere sozinho

Antes de te mostrar, ele passa o carrossel por uma lista de regras de design. Só três coisas são erro, e erro ele corrige sempre: texto em cima de rosto, letra de texto pequena demais e texto sem contraste. O resto é aviso, e aviso é decisão de design: quando foi de propósito ele deixa e te diz por quê numa linha; quando foi descuido, corrige.

- texto em cima de rosto
- texto em cima da parte movimentada da foto
- letra pequena demais ou com pouco contraste
- texto saindo do card ou palavra maior que a coluna
- margem nos quatro lados, e folga acima da assinatura
- peça quase encostando na borda: ou ela sangra pra fora de propósito, ou respeita a margem
- blocos que se atropelam
- destaque demais no mesmo card (de quatro pra cima: um manda e os outros apoiam)
- texto sempre do mesmo lado, ou o mesmo layout em vários cards seguidos
- card de pouco texto com letra pequena, boiando no vazio
- texto além do teto de palavras da marca

## 9. Exportar

Quando estiver bom, são duas saídas. Dá pra usar a aba **exportar** da tela ou pedir no chat ("exporta", "manda pro Canva").

**Imagens e vídeos (PNG/MP4):** os cards em 1080 × 1350, numerados na ordem de postar, na pasta `exportados/`. O card com vídeo sai como MP4 (com o som, se você ligou) e os outros como PNG, na mesma numeração: `01.png`, `02.mp4`, `03.png`… Exportar de novo troca os antigos. "Mostrar na pasta" abre a pasta pra você.

**Abrir no Canva:** sai um PDF que o Canva abre como design editável, com os textos como texto. A tela mostra onde o PDF ficou e como importar:

1. No Canva, clique em Criar design → Importar arquivo e escolha este PDF (ou arraste o PDF pra página inicial do Canva).
2. Ele vira um design editável de 1080 × 1350: confira os textos antes de mexer.

Ela também diz quais fontes o Canva já tem e quais você precisa subir no Canva antes de importar (se não subir, o texto chega em outra fonte), e o que conferir em cada card. No Mac com o app do Canva instalado aparece também "abrir no app do Canva".

Na primeira vez que importar, confira:

- a página tem 1080 × 1350;
- texto por texto contra a copy: acentos, nenhuma palavra grudada, nenhum espaço comido;
- se algum texto vier com as palavras espaçadas (justificado), troque o alinhamento no Canva;
- as fontes chegaram com o nome e o peso certos, inclusive uma fonte sua que você subiu no Canva;
- o marca-texto e o sublinhado estão no lugar (eles vão como formas à parte: se mudar o texto no Canva, ajuste);
- as fotos dá pra trocar, e a pessoa recortada continua por cima do título;
- emoji vira imagem ou some no Canva;
- card com vídeo chega no Canva como imagem (a capa do vídeo): troque pelo vídeo exportado (o `02.mp4` do card 2, por exemplo) ou suba o vídeo no Canva. A tela avisa qual card é.

Pra usar o "abrir no Canva" pela primeira vez depois de atualizar o plugin, peça pro Claude rodar o instalador de novo: ele traz a peça que prepara as fontes do PDF. As imagens em PNG funcionam sem isso.

Onde ficam as coisas:

- **Cada carrossel** vira uma pasta `carrossel-maravi/<nome>/` dentro da pasta em que você está trabalhando. As imagens finais ficam em `exportados/`.
- **Marcas, fontes que você mandou e estilos aprendidos** ficam em `~/.carrossel-maravi/`, no seu computador.
- **A sua gaveta** (`~/.carrossel-maravi/repertorio/`) é uma pasta só sua pra guardar os templates e elementos que você comprou: catálogos de formas em texto (`.md`) e imagens ou SVGs. Peça "guarda esses templates na minha gaveta" com o arquivo ou a pasta, e o Claude olha a gaveta antes de escolher as formas de cada carrossel, e usa uma forma ou um elemento de lá quando servir. O que está nela é seu: não vai pro plugin, nem pra ninguém. Pack com subpastas se guarda uma pasta de cada vez.

Nada disso sai do seu computador. Ninguém que usa o plugin vê o trabalho de outra pessoa.

## 10. Pra sair bom de primeira

- **Mande a copy pronta.** O plugin diagrama, não escreve.
- **Pouco texto por card.** Até 30 palavras fica confortável. Passou de 50, o card pede pra ser dividido.
- **Diga o que é cada foto** quando a ligação com o texto não for óbvia.
- **Descreva o jeito da marca com as suas palavras.** "Limpo e direto" e "artesanal, de livro infantil" dão carrosséis bem diferentes.
- **Olhe a folha inteira antes de pedir ajuste.** O ritmo entre os cards é parte do desenho.
- **Aponte o card e diga como você faria.** É o ajuste mais rápido que existe.

## 11. O que ainda não faz

- **Peça que atravessa de um card pro outro** (foto panorâmica, elemento na emenda).
- Não escreve copy, não busca foto em banco de imagens e não gera imagem.
- Os testes automáticos rodam no Mac, no Windows e no Linux. No dia a dia, só foi usado no Mac: no Windows, se algo estranhar, conte.

## 12. Se der problema

| o que aparece | o que fazer |
|---|---|
| "falta a fonte tal" | mande o arquivo da fonte, ou diga pra seguir com a mais parecida |
| "não achei o python" | siga a orientação que o Claude dá pro seu sistema e tente de novo |
| a primeira vez demora muito | é a instalação; só acontece uma vez |
| "deu um erro inesperado no plugin" | é defeito do plugin, não seu: conte pro Claude o que você estava pedindo e não repita o comando |
| o texto ficou em lugar estranho numa foto | diga qual card e peça pra conferir a análise daquela foto |
| avisos de margem demais | diga qual peça é de propósito ("essa palavra é pra sangrar mesmo") |
| a tela diz "perdeu a conexão" | a tela fechou do lado do Claude: peça "abre a tela" de novo |
| "abrir no Canva" diz que falta uma peça do plugin | peça pro Claude rodar o instalador de novo |
| uma fonte chegou trocada no Canva | suba a fonte no Canva (a tela diz qual) e importe o PDF de novo |
| o card com vídeo não exporta e fala em ffmpeg | peça pro Claude rodar o instalador de novo: ele traz a peça que monta o vídeo |

---

Feito por Domi Galvão · [domigalvao.com](https://domigalvao.com) · licença MIT
