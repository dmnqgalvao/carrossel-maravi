# Manual do carrossel maravi

O carrossel maravi é um plugin do Claude Code que diagrama carrosséis de Instagram. Você entrega a copy pronta, as fotos e a identidade da marca. O Claude divide o texto em cards, desenha cada um, confere o resultado e devolve as imagens em 1080 × 1350, na ordem de postar.

Você não precisa saber programar nem decorar comando. Tudo é pedido em português, na conversa.

## 1. Instalar

No Claude Code, digite na caixa de mensagem, um de cada vez:

```
/plugin marketplace add dmnqgalvao/carrossel-maravi
```

```
/plugin install carrossel-maravi@carrossel-maravi
```

Depois abra uma sessão nova.

Na primeira vez que você usar, o plugin prepara o computador sozinho: cria uma pasta própria (`~/.carrossel-maravi/`), baixa um navegador invisível, que é quem desenha os cards, e um modelo que acha a pessoa nas fotos. Leva alguns minutos, acontece uma vez só e ocupa cerca de 550 MB.

Ele precisa de Python 3.9 ou mais novo. Se o computador não tiver, o Claude avisa e diz o que fazer (no Mac, é aceitar a instalação das "ferramentas de linha de comando" que o próprio sistema oferece).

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
3. Divide a copy em cards e te conta a divisão e a ideia visual do carrossel.
4. Desenha, mede e confere.
5. Mostra uma folha com todos os cards lado a lado.
6. Você pede os ajustes na conversa.
7. Quando estiver bom, você pede pra exportar.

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
| Sobre a foto | "quando escurecer a foto, usa o azul da marca, não preto" |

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

- **Foto de rosto:** se o material tem uma só, ela vai pra capa.
- **Print de tela, capa de livro, produto, antes e depois:** aparecem inteiros, numa janela, sem corte e sem texto por cima.
- **Foto de cena com espaço calmo** (céu, parede, parte escura): fica no card todo, com o texto no espaço calmo.
- **Foto de cena sem espaço:** o card é partido, com a foto de um lado e o texto num painel liso do outro.

Se quiser uma foto num card específico, diga na copy: "card 3: usar a foto da vitrine".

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

## 7. O que o plugin confere sozinho

Antes de te mostrar, ele passa o carrossel por uma lista de regras de design. Erro ele corrige. Aviso ele corrige ou te explica por que deixou.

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

## 8. Exportar

Peça "exporta" quando estiver bom. Saem as imagens em PNG, 1080 × 1350, numeradas na ordem de postar.

Onde ficam as coisas:

- **Cada carrossel** vira uma pasta `carrossel-maravi/<nome>/` dentro da pasta em que você está trabalhando. As imagens finais ficam em `exportados/`.
- **Marcas, fontes que você mandou e estilos aprendidos** ficam em `~/.carrossel-maravi/`, no seu computador.
- **A sua gaveta** (`~/.carrossel-maravi/repertorio/`) é uma pasta só sua pra guardar os templates e elementos que você comprou: catálogos de formas em texto (`.md`) e imagens ou SVGs. Peça "guarda esses templates na minha gaveta" com o arquivo ou a pasta, e o Claude olha a gaveta antes de escolher as formas de cada carrossel, e usa uma forma ou um elemento de lá quando servir. O que está nela é seu: não vai pro plugin, nem pra ninguém. Pack com subpastas se guarda uma pasta de cada vez.

Nada disso sai do seu computador. Ninguém que usa o plugin vê o trabalho de outra pessoa.

## 9. Pra sair bom de primeira

- **Mande a copy pronta.** O plugin diagrama, não escreve.
- **Pouco texto por card.** Até 30 palavras fica confortável. Passou de 50, o card pede pra ser dividido.
- **Diga o que é cada foto** quando a ligação com o texto não for óbvia.
- **Descreva o jeito da marca com as suas palavras.** "Limpo e direto" e "artesanal, de livro infantil" dão carrosséis bem diferentes.
- **Olhe a folha inteira antes de pedir ajuste.** O ritmo entre os cards é parte do desenho.
- **Aponte o card e diga como você faria.** É o ajuste mais rápido que existe.

## 10. O que ainda não faz

- **Tela de ajuste no navegador**, pra mexer nas peças com o mouse. Por enquanto os ajustes são pedidos na conversa.
- **Ida pro Canva** como design editável. Por enquanto a entrega são as imagens.
- **Vídeo dentro do card.**
- **Peça que atravessa de um card pro outro** (foto panorâmica, elemento na emenda).
- Não escreve copy, não busca foto em banco de imagens e não gera imagem.
- Foi testado no Mac. No Windows e no Linux ainda não foi rodado.

## 11. Se der problema

| o que aparece | o que fazer |
|---|---|
| "falta a fonte tal" | mande o arquivo da fonte, ou diga pra seguir com a mais parecida |
| "não achei o python" | siga a orientação que o Claude dá pro seu sistema e tente de novo |
| a primeira vez demora muito | é a instalação; só acontece uma vez |
| "deu um erro inesperado no plugin" | é defeito do plugin, não seu: conte pro Claude o que você estava pedindo e não repita o comando |
| o texto ficou em lugar estranho numa foto | diga qual card e peça pra conferir a análise daquela foto |
| avisos de margem demais | diga qual peça é de propósito ("essa palavra é pra sangrar mesmo") |

---

Feito por Domi Galvão · [domigalvao.com](https://domigalvao.com) · licença MIT
