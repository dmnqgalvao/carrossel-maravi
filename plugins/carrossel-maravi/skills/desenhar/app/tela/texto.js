/* carrossel maravi: texto na tela (editar no lugar e o painel texto).
 *
 * Funções puras (sem servidor):
 *   Tela.texto.lerTrechos(bloco, trechosAntes) -> trechos
 *     o texto de cada span.trecho vai pro trecho de mesmo índice; texto ou <br> fora de um trecho vai pro de
 *     antes (ou pro primeiro); <br> e quebra viram "\n"; trecho que ficou vazio sai, mas sobra pelo menos um;
 *     nunca entra HTML no `t` (só o texto dos nós)
 *   Tela.texto.dividir(trechos, ini, fim) -> {trechos, de, ate}
 *     corta nos deslocamentos de caractere do texto emendado; [de, ate) são os trechos que cobrem [ini, fim)
 *   Tela.texto.juntar(trechos) -> trechos   vizinhos com o mesmo estilo viram um
 *
 * Na tela: dois cliques num texto (ou no texto de uma tarja) liga `contenteditable="plaintext-only"` no
 * `.texto` dele. Enter quebra a linha; Esc cancela; clicar fora (menos no painel) ou Cmd/Ctrl+Enter confirma
 * com {"op":"peca","campos":{"trechos","a"}} (na tarja, {"texto": {...}} inteiro). Caixa alta é só desenho: o que
 * se digita fica como foi digitado. Texto em curva: enquanto se escreve, o bloco reto aparece por cima do arco.
 *
 * Painel texto (quando a seleção é texto ou tarja): fichas dos trechos ("todo o texto" por padrão), voz,
 * tamanho, espaço entre letras e entre linhas e, só no texto solto, a curva (de −180° a 180°; valem pra peça e remedem o `a`), peso (dentro da faixa da família), cor (só da paleta, pelo nome), alinhamento (vale
 * pra peça) e destaque (sublinhado, marca-texto, negrito, sem destaque). Com texto selecionado durante a edição,
 * os botões valem pra seleção: o trecho se divide, muda, e se junta de novo com os vizinhos iguais; a edição
 * termina ali, gravando o que foi escrito junto. Na tarja, "separar caixa e texto" e "tirar o fundo" (Tela.tarja).
 */
(function () {
  "use strict";

  var TAM_MIN = 12;
  var TAM_MAX = 400;
  var CORES = ["fundo_claro", "fundo_escuro", "texto_claro", "texto_escuro", "acento", "acento2"];
  // os deslizantes de espaço: campo da peça de texto (ou do texto da tarja), faixa, passo e o padrão do card.js
  var ESPACOS = [
    { campo: "espaco_letras", id: "texto-letras", rotulo: "espaço entre letras", min: -0.05, max: 0.3, passo: 0.01, padrao: 0 },
    { campo: "entrelinha", id: "texto-entrelinha", rotulo: "espaço entre linhas", min: 0.8, max: 2, passo: 0.05, padrao: 1.2 },
  ];
  // a curva do texto (só da peça texto): graus do arco, positivo sorri, negativo franze, 0 reto
  var CURVA = { campo: "curva", id: "texto-curva", rotulo: "curva", min: -180, max: 180, passo: 1, padrao: 0,
                escrever: function (v) { return (v > 0 ? "+" : v < 0 ? "−" : "") + Math.abs(v) + "°"; } };
  var ALINHAMENTOS = [["esq", "esquerda"], ["centro", "centro"], ["dir", "direita"]];

  function el(id) {
    return document.getElementById(id);
  }

  function P() {
    return window.Tela.principal;
  }

  function S() {
    return P().estado;
  }

  function E() {
    return window.Tela.estado;
  }

  function copia(v) {
    return JSON.parse(JSON.stringify(v));
  }

  // ---------------------------------------------------------------- funções puras

  function limpo(t) {
    return t.replace(/ /g, " ").replace(/\r/g, "");
  }

  function lerTrechos(bloco, antes) {
    var textos = [];
    var atual = 0;
    var vistos = 0;
    function somar(s) {
      textos[atual] = (textos[atual] || "") + s;
    }
    function ler(no) {
      if (no.nodeType === 3) return somar(no.data);
      if (no.nodeType !== 1 || no.classList.contains("sombra")) return;
      if (no.tagName === "BR") return somar("\n");
      // linha que o navegador embrulhou num bloco: começa numa linha nova
      if (/^(DIV|P)$/.test(no.tagName) && textos[atual] && !/\n$/.test(textos[atual])) somar("\n");
      Array.prototype.forEach.call(no.childNodes, ler);
    }
    Array.prototype.forEach.call(bloco.childNodes, function (no) {
      if (no.nodeType === 1 && no.classList.contains("trecho")) {
        atual = vistos++;
        textos[atual] = textos[atual] || "";
      }
      ler(no);
    });
    var saida = [];
    for (var i = 0; i < Math.max(textos.length, 1); i++) {
      var t = limpo(textos[i] || "");
      if (!t) continue;
      var tr = copia(antes[Math.min(i, antes.length - 1)]);
      tr.t = t;
      saida.push(tr);
    }
    if (!saida.length) {
      var vazio = copia(antes[0]);
      vazio.t = "";
      saida.push(vazio);
    }
    return saida;
  }

  function comTexto(tr, t) {
    var c = copia(tr);
    c.t = t;
    return c;
  }

  function dividir(trechos, ini, fim) {
    var saida = [];
    var de = -1;
    var ate = -1;
    var pos = 0;
    trechos.forEach(function (tr) {
      var t = tr.t || "";
      var a = pos;
      var cortes = [0];
      if (ini > a && ini < a + t.length) cortes.push(ini - a);
      if (fim > a && fim < a + t.length && fim !== ini) cortes.push(fim - a);
      cortes.push(t.length);
      for (var k = 0; k + 1 < cortes.length; k++) {
        var pedaco = t.slice(cortes[k], cortes[k + 1]);
        if (!pedaco && t.length) continue;
        saida.push(comTexto(tr, pedaco));
        var gi = a + cortes[k];
        var gf = a + cortes[k + 1];
        if (gf > gi && gi >= ini && gf <= fim) {
          if (de < 0) de = saida.length - 1;
          ate = saida.length;
        }
      }
      pos += t.length;
    });
    if (de < 0) de = ate = 0;
    return { trechos: saida, de: de, ate: ate };
  }

  function estilo(tr) {
    var c = copia(tr);
    delete c.t;
    return c;
  }

  function juntar(trechos) {
    var saida = [];
    trechos.forEach(function (tr) {
      var ultimo = saida[saida.length - 1];
      if (ultimo && E().igual(estilo(ultimo), estilo(tr))) ultimo.t += tr.t;
      else saida.push(copia(tr));
    });
    var cheios = saida.filter(function (tr) {
      return tr.t;
    });
    return cheios.length ? cheios : saida.slice(0, 1);
  }

  // ---------------------------------------------------------------- a peça selecionada

  var ed = null; // a edição em curso: {card, id, bloco, antes}
  var ficha = null; // o trecho escolhido no painel (null: todo o texto)
  var montado = null; // "card/peca/tipo" do painel montado

  function pecaSel() {
    var id = window.Tela.palco.selecao;
    if (!S().atual || !id || id === "fundo") return null;
    var p = E().acharPeca(S().atual, window.Tela.palco.card, id);
    return p && (p.tipo === "texto" || p.tipo === "tarja") ? p : null;
  }

  function textoDa(p) {
    return p.tipo === "tarja" ? p.texto : p;
  }

  // a operação que troca campos do texto da peça (na tarja, o `texto` inteiro)
  function opDe(p, campos) {
    var c;
    if (p.tipo === "tarja") c = { texto: Object.assign(copia(p.texto), campos) };
    else c = campos;
    return { op: "peca", card: window.Tela.palco.card, peca: p.id, campos: c };
  }

  // ---------------------------------------------------------------- editar no lugar

  function deslocamento(bloco, alvo, off) {
    var n = 0;
    var achou = false;
    function andar(no) {
      if (achou) return;
      if (no === alvo && no.nodeType === 3) {
        n += off;
        achou = true;
        return;
      }
      if (no.nodeType === 3) {
        n += no.data.length;
        return;
      }
      if (no.nodeType !== 1 || no.classList.contains("sombra")) return;
      if (no.tagName === "BR") {
        n += 1;
        return;
      }
      for (var i = 0; i < no.childNodes.length; i++) {
        if (no === alvo && i === off) {
          achou = true;
          return;
        }
        andar(no.childNodes[i]);
        if (achou) return;
      }
      if (no === alvo) achou = true;
    }
    andar(bloco);
    return n;
  }

  // {ini, fim} da seleção dentro do texto em edição, ou null se não há seleção ali
  function selecaoNoBloco() {
    var s = window.getSelection();
    if (!ed || !s || !s.rangeCount || s.isCollapsed) return null;
    var r = s.getRangeAt(0);
    if (!ed.bloco.contains(r.startContainer) || !ed.bloco.contains(r.endContainer)) return null;
    var ini = deslocamento(ed.bloco, r.startContainer, r.startOffset);
    var fim = deslocamento(ed.bloco, r.endContainer, r.endOffset);
    return ini < fim ? { ini: ini, fim: fim } : null;
  }

  function editar(id, x, y) {
    if (ed) confirmar();
    var p = E().acharPeca(S().atual, window.Tela.palco.card, id);
    if (!p || (p.tipo !== "texto" && p.tipo !== "tarja")) return;
    var div = el("palco-card").querySelector('.peca[data-id="' + CSS.escape(id) + '"]');
    var bloco = div && div.querySelector(".texto");
    if (!bloco) return;
    S().gesto = true;
    div.classList.add("editando");   // texto em curva: escreve-se no bloco reto, que aparece por cima do arco
    var sombra = bloco.querySelector(".sombra");
    if (sombra) sombra.contentEditable = "false";
    bloco.contentEditable = "plaintext-only";
    bloco.spellcheck = false;
    ed = { card: window.Tela.palco.card, id: id, bloco: bloco, div: div, antes: copia(textoDa(p).trechos) };
    bloco.addEventListener("keydown", teclasDaEdicao);
    bloco.focus();
    var r = x != null && document.caretRangeFromPoint ? document.caretRangeFromPoint(x, y) : null;
    var s = window.getSelection();
    if (r && bloco.contains(r.startContainer)) {
      s.removeAllRanges();
      s.addRange(r);
    }
  }

  // sai da edição sem gravar nada (o desenho seguinte refaz o bloco)
  function sair() {
    if (!ed) return null;
    var e = ed;
    ed = null;
    e.bloco.removeEventListener("keydown", teclasDaEdicao);
    e.bloco.removeAttribute("contenteditable");
    e.div.classList.remove("editando");
    S().gesto = false;
    return e;
  }

  function cancelar() {
    if (!sair()) return;
    P().redesenharAberto();
  }

  function confirmar() {
    if (!ed) return Promise.resolve();
    var trechos = lerTrechos(ed.bloco, ed.antes);
    var e = sair();
    var p = E().acharPeca(S().atual, e.card, e.id);
    if (!p || E().igual(trechos, e.antes)) {
      P().redesenharAberto();
      return Promise.resolve();
    }
    var op = opDe(p, { trechos: trechos });
    op.card = e.card;
    return P().mudouMedindo(op);
  }

  function teclasDaEdicao(ev) {
    if (ev.key === "Escape") {
      ev.preventDefault();
      ev.stopPropagation();
      cancelar();
    } else if (ev.key === "Enter" && (ev.metaKey || ev.ctrlKey)) {
      ev.preventDefault();
      confirmar();
    }
  }

  // ---------------------------------------------------------------- o que os botões mudam

  // muda os trechos-alvo: a seleção (durante a edição), a ficha escolhida, ou todos
  function mudarTrechos(muda, chave) {
    var p = pecaSel();
    if (!p) return;
    var sel = selecaoNoBloco();
    var trechos = ed ? lerTrechos(ed.bloco, ed.antes) : copia(textoDa(p).trechos);
    var de = 0;
    var ate = trechos.length;
    if (sel) {
      var d = dividir(trechos, sel.ini, sel.fim);
      trechos = d.trechos;
      de = d.de;
      ate = d.ate;
    } else if (ficha !== null && ficha < trechos.length) {
      de = ficha;
      ate = ficha + 1;
    }
    for (var i = de; i < ate; i++) muda(trechos[i]);
    trechos = sel ? juntar(trechos) : trechos;
    if (ed) sair();
    P().mudouMedindo(opDe(p, { trechos: trechos }), chave);
  }

  // muda um campo que vale pra peça inteira (tamanho, alinhamento), gravando junto o que se escreveu
  function mudarPeca(campos, chave) {
    var p = pecaSel();
    if (!p) return;
    if (ed) {
      campos.trechos = lerTrechos(ed.bloco, ed.antes);
      sair();
    }
    P().mudouMedindo(opDe(p, campos), chave);
  }

  // os trechos que os botões mudam agora (pra mostrar o estado dos botões)
  function alvos(p) {
    var trechos = textoDa(p).trechos;
    if (ficha !== null && ficha < trechos.length) return [trechos[ficha]];
    return trechos;
  }

  function faixa(voz) {
    var f = (S().fontes || {})[voz];
    return f ? [f.peso_min, f.peso_max] : [100, 900];
  }

  function pesoDe(tr) {
    if (tr.peso != null) return tr.peso;
    var f = (S().atual.marca.fontes || {})[tr.voz];
    return f ? f.peso : 400;
  }

  // o peso do negrito: 700, ou o padrão da voz se ele já é mais forte (o grita costuma ser 800), sem passar do
  // maior peso que a família tem
  function negrito(voz) {
    var f = (S().atual.marca.fontes || {})[voz];
    var padrao = f && f.peso ? f.peso : 400;
    return Math.min(Math.max(700, padrao), faixa(voz)[1]);
  }

  function todos(lista, teste) {
    return lista.length > 0 && lista.every(teste);
  }

  // ---------------------------------------------------------------- painel

  function botao(texto, dados, acao) {
    var b = document.createElement("button");
    b.type = "button";
    b.className = "painel-botao";
    b.textContent = texto;
    Object.keys(dados || {}).forEach(function (k) {
      b.dataset[k] = dados[k];
    });
    // mousedown sem padrão: o clique não tira a seleção do texto em edição
    b.addEventListener("mousedown", function (e) {
      e.preventDefault();
    });
    b.addEventListener("click", acao);
    return b;
  }

  function amostra(nome, hex, acao) {
    var b = botao("", { cor: nome }, acao);
    b.className = "cor-amostra";
    b.title = nome.replace("_", " ");
    b.setAttribute("aria-label", b.title);
    b.style.backgroundColor = hex;
    return b;
  }

  function campo(rotulo, filho) {
    var c = document.createElement("div");
    c.className = "campo";
    var r = document.createElement("p");
    r.className = "rotulo";
    r.textContent = rotulo;
    c.appendChild(r);
    if (filho) c.appendChild(filho);
    return c;
  }

  function grupo(id, classe) {
    var g = document.createElement("div");
    g.id = id;
    g.className = classe || "botoes";
    return g;
  }

  // o valor do deslizante: no passo, dentro da faixa, sem resto de conta (0.07, não 0.07000000000000001)
  function noPasso(e, valor) {
    var v = Math.round(Number(valor) / e.passo) * e.passo;
    return Number(Math.min(e.max, Math.max(e.min, v)).toFixed(2));
  }

  function escrito(v) {
    return v.toFixed(2).replace(".", ",");
  }

  function espacoDe(t, e) {
    return t[e.campo] == null ? e.padrao : t[e.campo];
  }

  function deslizanteDeEspaco(e, p) {
    var linha = document.createElement("div");
    linha.className = "linha-tam";
    var faixaEl = document.createElement("input");
    faixaEl.type = "range";
    faixaEl.id = e.id;
    faixaEl.min = e.min;
    faixaEl.max = e.max;
    faixaEl.step = e.passo;
    faixaEl.setAttribute("aria-label", e.rotulo);
    var valor = document.createElement("output");
    valor.id = e.id + "-valor";
    valor.className = "valor";
    faixaEl.addEventListener("input", function () {
      var v = noPasso(e, faixaEl.value);
      valor.textContent = (e.escrever || escrito)(v);
      var q = pecaSel();
      if (!q || v === espacoDe(textoDa(q), e)) return;
      var campos = {};
      campos[e.campo] = v;
      mudarPeca(campos, window.Tela.palco.card + "/" + p.id + "/" + e.campo);
    });
    linha.appendChild(faixaEl);
    linha.appendChild(valor);
    return campo(e.rotulo, linha);
  }

  function coresDaMarca() {
    var cores = S().atual.marca.cores || {};
    return CORES.filter(function (n) {
      return cores[n];
    }).map(function (n) {
      return [n, cores[n]];
    });
  }

  function montar(p) {
    var painel = el("painel-texto");
    painel.textContent = "";
    if (!p) {
      var v = document.createElement("p");
      v.className = "painel-vazio";
      v.textContent = "clique num texto do card; dois cliques pra escrever nele";
      painel.appendChild(v);
      return;
    }
    painel.appendChild(campo("trechos", grupo("texto-fichas", "fichas")));

    var vozes = grupo("texto-voz");
    var tem = ["grita", "conversa"];
    if (p.tipo === "tarja" && S().atual.marca.fontes && S().atual.marca.fontes.extra) tem.push("extra");
    tem.forEach(function (voz) {
      vozes.appendChild(botao(voz, { voz: voz }, function () {
        var f = faixa(voz);
        mudarTrechos(function (tr) {
          tr.voz = voz;
          if (tr.peso != null && (tr.peso < f[0] || tr.peso > f[1])) tr.peso = null;
        });
      }));
    });
    painel.appendChild(campo("voz", vozes));

    var linha = document.createElement("div");
    linha.className = "linha-tam";
    var num = document.createElement("input");
    num.type = "number";
    num.id = "texto-tam";
    num.min = TAM_MIN;
    num.max = TAM_MAX;
    var faixaTam = document.createElement("input");
    faixaTam.type = "range";
    faixaTam.id = "texto-tam-faixa";
    faixaTam.min = TAM_MIN;
    faixaTam.max = TAM_MAX;
    function tamanho(valor, chave) {
      var t = Math.round(Number(valor));
      var q = pecaSel();
      if (!q || !(t >= TAM_MIN && t <= TAM_MAX) || t === textoDa(q).tam) return;
      mudarPeca({ tam: t }, chave);
    }
    num.addEventListener("change", function () {
      tamanho(num.value);
    });
    num.addEventListener("keydown", function (e) {
      if (e.key === "Enter") tamanho(num.value);
    });
    faixaTam.addEventListener("input", function () {
      num.value = faixaTam.value;
      tamanho(faixaTam.value, window.Tela.palco.card + "/" + p.id + "/tam");
    });
    linha.appendChild(num);
    linha.appendChild(faixaTam);
    painel.appendChild(campo("tamanho", linha));
    ESPACOS.forEach(function (e) {
      painel.appendChild(deslizanteDeEspaco(e, p));
    });
    if (p.tipo === "texto") painel.appendChild(deslizanteDeEspaco(CURVA, p));

    var peso = document.createElement("select");
    peso.id = "texto-peso";
    peso.addEventListener("change", function () {
      var v = Number(peso.value);
      mudarTrechos(function (tr) {
        tr.peso = v;
      });
    });
    painel.appendChild(campo("peso", peso));

    var cor = grupo("texto-cor", "amostras");
    coresDaMarca().forEach(function (c) {
      cor.appendChild(amostra(c[0], c[1], function () {
        mudarTrechos(function (tr) {
          tr.cor = c[0];
        });
      }));
    });
    painel.appendChild(campo("cor", cor));

    var alin = grupo("texto-alinhamento");
    ALINHAMENTOS.forEach(function (a) {
      alin.appendChild(botao(a[1], { alinhamento: a[0] }, function () {
        mudarPeca({ alinhamento: a[0] });
      }));
    });
    painel.appendChild(campo("alinhamento", alin));

    var dest = grupo("texto-destaque");
    dest.appendChild(botao("sublinhado", { destaque: "sublinhado" }, function () {
      var q = pecaSel();
      var liga = !todos(alvos(q), function (tr) {
        return tr.sublinhado;
      });
      mudarTrechos(function (tr) {
        tr.sublinhado = liga;
      });
    }));
    dest.appendChild(botao("negrito", { destaque: "negrito" }, function () {
      var q = pecaSel();
      var liga = !todos(alvos(q), function (tr) {
        return pesoDe(tr) === negrito(tr.voz);
      });
      mudarTrechos(function (tr) {
        tr.peso = liga ? negrito(tr.voz) : null;
      });
    }));
    dest.appendChild(botao("sem destaque", { destaque: "nenhum" }, function () {
      mudarTrechos(function (tr) {
        tr.sublinhado = false;
        tr.marca_texto = null;
        tr.peso = null;
      });
    }));
    var marca = grupo("texto-marca", "amostras");
    var rotulo = document.createElement("span");
    rotulo.className = "rotulo-curto";
    rotulo.textContent = "marca-texto";
    marca.appendChild(rotulo);
    coresDaMarca().forEach(function (c) {
      marca.appendChild(amostra(c[0], c[1], function () {
        mudarTrechos(function (tr) {
          tr.marca_texto = c[0];
        });
      }));
    });
    var c = campo("destaque", dest);
    c.appendChild(marca);
    painel.appendChild(c);

    if (p.tipo === "tarja") {
      // a caixa e o texto viram duas peças (Tela.tarja); o texto fica selecionado
      var sep = grupo("texto-tarja");
      sep.appendChild(botao("separar caixa e texto", { tarja: "separar" }, function () {
        window.Tela.tarja.aplicar(true);
      }));
      sep.appendChild(botao("tirar o fundo", { tarja: "tirar" }, function () {
        window.Tela.tarja.aplicar(false);
      }));
      painel.appendChild(campo("caixa da tarja", sep));
    }
  }

  function marcar(grupoEl, atributo, valor) {
    Array.prototype.forEach.call(grupoEl.querySelectorAll("[data-" + atributo + "]"), function (b) {
      b.setAttribute("aria-pressed", b.dataset[atributo] === valor ? "true" : "false");
    });
  }

  function igualEmTodos(lista, campo_) {
    var v = lista.length ? lista[0][campo_] : undefined;
    return lista.every(function (tr) {
      return tr[campo_] === v;
    }) ? v : undefined;
  }

  function atualizar() {
    var p = pecaSel();
    var chave = p ? window.Tela.palco.card + "/" + p.id + "/" + p.tipo : null;
    if (chave !== montado) {
      if (chave && chave.split("/").slice(0, 2).join("/") !== (montado || "").split("/").slice(0, 2).join("/")) ficha = null;
      montado = chave;
      montar(p);
    }
    if (!p) return;
    var t = textoDa(p);
    if (ficha !== null && ficha >= t.trechos.length) ficha = null;
    var lista = alvos(p);

    var fichas = el("texto-fichas");
    fichas.textContent = "";
    var todo = botao("todo o texto", { trecho: "todo" }, function () {
      ficha = null;
      atualizar();
    });
    todo.className = "ficha";
    todo.setAttribute("aria-pressed", ficha === null ? "true" : "false");
    fichas.appendChild(todo);
    if (t.trechos.length > 1) {
      t.trechos.forEach(function (tr, i) {
        var texto = tr.t.replace(/\s+/g, " ").trim();
        var f = botao(texto.length > 18 ? texto.slice(0, 17) + "…" : texto || "(vazio)", { trecho: String(i) }, function () {
          ficha = i;
          atualizar();
        });
        f.className = "ficha";
        f.setAttribute("aria-pressed", ficha === i ? "true" : "false");
        fichas.appendChild(f);
      });
    }

    marcar(el("texto-voz"), "voz", igualEmTodos(lista, "voz"));
    var num = el("texto-tam");
    var faixaTam = el("texto-tam-faixa");
    if (document.activeElement !== num) num.value = t.tam;
    if (document.activeElement !== faixaTam) faixaTam.value = t.tam;
    ESPACOS.concat(p.tipo === "texto" ? [CURVA] : []).forEach(function (e) {
      var faixaEl = el(e.id);
      if (document.activeElement !== faixaEl) faixaEl.value = espacoDe(t, e);
      el(e.id + "-valor").textContent = (e.escrever || escrito)(document.activeElement === faixaEl ? noPasso(e, faixaEl.value) : espacoDe(t, e));
    });

    var voz = lista[0].voz;
    var fx = faixa(voz);
    var peso = el("texto-peso");
    var atual = pesoDe(lista[0]);
    if (document.activeElement !== peso) {
      peso.textContent = "";
      for (var w = Math.ceil(fx[0] / 100) * 100; w <= fx[1]; w += 100) {
        var o = document.createElement("option");
        o.value = String(w);
        o.textContent = String(w);
        peso.appendChild(o);
      }
      peso.value = String(Math.round(atual / 100) * 100);
    }

    marcar(el("texto-cor"), "cor", igualEmTodos(lista, "cor"));
    marcar(el("texto-alinhamento"), "alinhamento", t.alinhamento || "esq");
    marcar(el("texto-marca"), "cor", igualEmTodos(lista, "marca_texto"));
    var dest = el("texto-destaque");
    dest.querySelector("[data-destaque=sublinhado]").setAttribute("aria-pressed", todos(lista, function (tr) {
      return tr.sublinhado;
    }) ? "true" : "false");
    var neg = dest.querySelector("[data-destaque=negrito]");
    neg.disabled = fx[1] <= 500;
    neg.title = neg.disabled ? "esta fonte não tem negrito" : "";
    neg.setAttribute("aria-pressed", todos(lista, function (tr) {
      return pesoDe(tr) === negrito(tr.voz);
    }) ? "true" : "false");
  }

  // ---------------------------------------------------------------- ligações

  function iniciar() {
    el("palco-moldura").addEventListener("dblclick", function (e) {
      var id = window.Tela.palco.pecaNoPonto(e.clientX, e.clientY);
      if (!id) return;
      var p = E().acharPeca(S().atual, window.Tela.palco.card, id);
      if (!p || (p.tipo !== "texto" && p.tipo !== "tarja")) return;
      e.preventDefault();
      window.Tela.palco.selecionar(id);
      editar(id, e.clientX, e.clientY);
    });
    // clicar fora do texto em edição confirma (o painel não conta: os botões dele valem pra o que se edita)
    document.addEventListener("pointerdown", function (e) {
      if (ed && !ed.bloco.contains(e.target) && !el("painel").contains(e.target)) confirmar();
    }, true);
    document.addEventListener("tela:selecao", function () {
      if (pecaSel()) P().aba("texto");
      atualizar();
    });
    document.addEventListener("tela:desenhou", function () {
      if (ed && !el("palco-card").contains(ed.bloco)) sair(); // o card foi desenhado de novo por baixo
      atualizar();
    });
  }

  window.Tela = window.Tela || {};
  window.Tela.texto = {
    lerTrechos: lerTrechos,
    dividir: dividir,
    juntar: juntar,
    editar: editar,
    confirmar: confirmar,
    cancelar: cancelar,
  };

  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", iniciar);
  else iniciar();
})();
