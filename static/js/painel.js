"use strict";
const $ = s => document.querySelector(s);
const esc = t => String(t ?? "").replace(/[&<>"']/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
const num = (v, c = 0) => Number(v).toLocaleString("pt-BR", {minimumFractionDigits: c, maximumFractionDigits: c});
const GRAV = {3: "Alta", 2: "Média", 1: "Baixa"};
const ESFERA = {federal: "Federal", estadual: "Estadual", municipal: "Municipal", indefinida: "Não identificada"};
const INIC = {parlamentar: "Parlamentar", executivo: "Poder Executivo", indefinida: "Não identificada"};
const TIPO = {PL: "Projeto de Lei", PLP: "Projeto de Lei Complementar", PEC: "Proposta de Emenda", INDEFINIDO: "Tipo não identificado"};
let dados = null, ultimo = null;

/* ---------- Pix ---------- */
const janela = $("#janela-pix");
$("#abrir-pix").onclick = () => janela.showModal();
$("#fechar-pix").onclick = () => janela.close();
$("#copiar-pix").onclick = async () => {
  const campo = $("#pix-codigo"); campo.select();
  let certo = false;
  try { await navigator.clipboard.writeText(campo.value); certo = true; } catch { certo = document.execCommand("copy"); }
  $("#copiar-pix").textContent = certo ? "✅ Código copiado" : "Selecione e copie o código";
  setTimeout(() => $("#copiar-pix").textContent = "📋 Copiar código Pix", 2500);
};

/* ---------- Abas ---------- */
const abas = [...document.querySelectorAll("[role=tab]")];
function ativar(aba) {
  abas.forEach(a => {
    const sim = a === aba;
    a.setAttribute("aria-selected", sim); a.tabIndex = sim ? 0 : -1;
    document.getElementById(a.getAttribute("aria-controls")).hidden = !sim;
  });
}
abas.forEach((a, i) => {
  a.onclick = () => ativar(a);
  a.onkeydown = e => {
    if (e.key === "ArrowRight" || e.key === "ArrowLeft") { const o = abas[(i + 1) % 2]; ativar(o); o.focus(); }
  };
});

/* ---------- Dica ao passar o mouse ---------- */
const dica = $("#dica");
document.addEventListener("pointermove", e => {
  const alvo = e.target.closest?.("[data-dica]");
  dica.hidden = !alvo;
  if (!alvo) return;
  dica.textContent = alvo.dataset.dica;
  dica.style.left = Math.max(8, Math.min(e.clientX + 14, innerWidth - dica.offsetWidth - 8)) + "px";
  dica.style.top = Math.max(8, Math.min(e.clientY + 16, innerHeight - dica.offsetHeight - 8)) + "px";
});

/* ---------- Envio ---------- */
const campo = $("#pdf"), solta = $("#solta"), msg = $("#mensagem");
const avisar = (t, erro = false) => { msg.textContent = t; msg.className = erro ? "erro" : ""; };
function escolher(arq) { ultimo = arq; $("#nome-arquivo").innerHTML = arq ? `<strong>${esc(arq.name)}</strong>` : "<strong>Escolha o PDF</strong> ou arraste até aqui"; avisar(""); }
campo.onchange = () => { if (campo.files[0]) escolher(campo.files[0]); };
["dragenter", "dragover"].forEach(ev => solta.addEventListener(ev, e => { e.preventDefault(); solta.classList.add("sobre"); }));
["dragleave", "drop"].forEach(ev => solta.addEventListener(ev, e => { e.preventDefault(); solta.classList.remove("sobre"); }));
solta.addEventListener("drop", e => { if (e.dataTransfer.files[0]) escolher(e.dataTransfer.files[0]); });

async function analisar() {
  if (!ultimo) return avisar("Anexe um PDF antes de analisar.", true);
  if (ultimo.size > 15 * 1024 * 1024) return avisar("O PDF passa do limite de 15 MB.", true);
  const corpo = new FormData($("#formulario")); corpo.set("pdf", ultimo, ultimo.name);
  $("#analisar").disabled = true; avisar("⏳ Lendo o projeto e consultando a Constituição...");
  try {
    const r = await fetch("/api/analisar", {method: "POST", body: corpo});
    const j = await r.json().catch(() => ({erro: "O servidor não respondeu como esperado."}));
    if (!r.ok) throw new Error(j.erro);
    dados = j; avisar(""); mostrar();
    $("#veredito").scrollIntoView({behavior: matchMedia("(prefers-reduced-motion: reduce)").matches ? "auto" : "smooth"});
  } catch (e) { avisar("❌ " + (e.message || "Falha de conexão."), true); }
  finally { $("#analisar").disabled = false; }
}
$("#formulario").onsubmit = e => { e.preventDefault(); analisar(); };
document.querySelectorAll("[data-exemplo]").forEach(b => b.onclick = async () => {
  try {
    const r = await fetch(b.dataset.exemplo); if (!r.ok) throw 0;
    escolher(new File([await r.blob()], b.dataset.exemplo.split("/").pop(), {type: "application/pdf"}));
    $("[name=esfera]").value = ""; $("[name=iniciativa]").value = ""; analisar();
  } catch { avisar("Não consegui abrir o exemplo.", true); }
});

/* ---------- Componentes ---------- */
const barra = (nome, valor, max, classe, texto, d) => `<div class="barra" data-dica="${esc(d || nome + ": " + texto)}">
  <span>${esc(nome)}</span><span class="trilho"><i class="${classe}" style="width:${max ? 100 * valor / max : 0}%"></i></span><span class="valor">${esc(texto)}</span></div>`;
const legendaGrav = `<div class="legenda"><span><i class="g3"></i>Alta</span><span><i class="g2"></i>Média</span><span><i class="g1"></i>Baixa</span></div>`;
const listaCF = l => `<ul class="cf">${l.map(f => `<li><strong>${esc(f.rotulo)}</strong>: ${esc(f.texto)}</li>`).join("")}</ul>`;

function mostrar() {
  const d = dados, p = d.projeto, v = $("#veredito");
  v.hidden = false; v.className = "veredito " + d.veredito.codigo;
  v.innerHTML = `<div><h2>${d.veredito.icone} ${esc(d.veredito.titulo)}</h2><p>${esc(d.veredito.resumo)}</p>
    <p><strong>${esc(p.identificacao)}</strong> · ${TIPO[p.tipo]} · 🏛️ ${ESFERA[p.esfera]} · ✍️ ${INIC[p.iniciativa]}</p><p>${esc(p.ementa)}</p></div>
    <div class="indice" data-dica="Soma ponderada dos indícios encontrados. Não é probabilidade."><b>${d.veredito.indice}</b><span>índice de risco<br>(0 a 100)</span></div>`;
  classica(); quantica();
}

function classica() {
  const d = dados, tot = g => d.contagem.formal[g] + d.contagem.material[g];
  const maxV = Math.max(1, ...["formal", "material"].map(k => [1, 2, 3].reduce((s, g) => s + d.contagem[k][g], 0)));
  const vicios = ["formal", "material"].map(k => {
    const c = d.contagem[k], s = c[3] + c[2] + c[1];
    return `<div class="barra" data-dica="${k}: ${c[3]} alta, ${c[2]} média, ${c[1]} baixa"><span>${k === "formal" ? "📝 Formal" : "⚖️ Material"}</span>
      <span class="trilho">${[3, 2, 1].filter(g => c[g]).map(g => `<i class="g${g}" style="width:${100 * c[g] / maxV}%"></i>`).join("")}</span><span class="valor">${s}</span></div>`;
  }).join("");
  const maxC = Math.max(1, ...d.citados.map(c => c.total));
  const pend = (p => p.length ? `<p class="nota">🔎 Não identifiquei ${p.join(" nem ")} no PDF. Informe no formulário e analise de novo para um resultado mais preciso.</p>` : "")(
    [d.projeto.esfera === "indefinida" && "a esfera", d.projeto.iniciativa === "indefinida" && "a iniciativa"].filter(Boolean));
  $("#painel-classica").innerHTML = `
  <div class="numeros"><div><b>${d.artigos.length}</b><span>📑 artigos analisados</span></div><div><b>${tot(3)}</b><span>⛔ indícios graves</span></div>
    <div><b>${tot(2)}</b><span>⚠️ indícios médios</span></div><div><b>${num(d.tempos.classico, 1)} ms</b><span>⏱️ tempo clássico</span></div></div>
  <div class="duas">
    <section class="cartao"><h2>📊 Indícios por tipo de vício</h2>${legendaGrav}${vicios}
      <p class="nota">Formal: quem pode legislar e como. Material: conteúdo contrário à Constituição.</p>${pend}</section>
    <section class="cartao"><h2>📈 Risco por artigo do projeto</h2>${legendaGrav}
      ${d.artigos.slice(0, 25).map(a => barra("Art. " + a.numero, a.indice, 100, "g" + (a.gravidade || 1), a.indice, `Art. ${a.numero}: índice ${a.indice}, ${a.alertas} indício(s)`)).join("")}
      ${d.artigos.length > 25 ? '<p class="nota">Mostrando os 25 primeiros artigos.</p>' : ""}</section>
  </div>
  <section class="cartao"><h2>🚨 Indícios encontrados</h2>${d.alertas.length ? d.alertas.map(a => `<article class="alerta">
      <header><span class="selo s${a.gravidade}">${GRAV[a.gravidade]}</span><h3>Art. ${a.artigo}: ${esc(a.titulo)}</h3><span class="nota" style="margin:0">vício ${a.vicio}</span></header>
      <blockquote>${esc(a.trecho)}</blockquote><p>${esc(a.explicacao)}</p>
      ${a.precedente ? `<p>🏛️ <strong>Precedente:</strong> ${esc(a.precedente)}</p>` : ""}<p>🛠️ <strong>Ajuste sugerido:</strong> ${esc(a.sugestao)}</p>
      <details><summary>📖 Fundamento na Constituição</summary>${listaCF(a.fundamentos)}</details></article>`).join("")
      : "<p>Nenhum indício foi localizado. Isso não garante a constitucionalidade: o sistema só reconhece os vícios que suas regras descrevem.</p>"}</section>
  ${d.citados.length ? `<section class="cartao"><h2>📚 Dispositivos da Constituição mais atingidos</h2>${d.citados.map(c => barra(c.rotulo, c.total, maxC, "azul", c.total)).join("")}</section>` : ""}
  <section class="cartao"><h2>🔎 O que o RAG recuperou para cada artigo</h2>
    ${d.artigos.map(a => `<details class="artigo"><summary><span><strong>Art. ${a.numero}</strong> ${esc(a.texto.replace(/^\s*art(\.|igo)\s*\d+\s*[ºo°]?[.\-–\s]*/i, "").slice(0, 100))}${a.texto.length > 110 ? "..." : ""}</span></summary>
      <p>${esc(a.texto)}</p>${a.recuperados.length ? listaCF(a.recuperados.map(r => ({...r, rotulo: `${r.rotulo} (${num(r.pontos, 2)})`}))) : '<p class="nota">Cláusula de vigência: sem conteúdo a comparar.</p>'}</details>`).join("")}
    <p class="nota">Entre parênteses, a semelhança de 0 a 1. Semelhança indica assunto em comum, não conflito.</p></section>
  <section class="cartao parecer"><h2>🧾 Parecer preliminar</h2>
    ${d.parecer.map(s => `<h3>${esc(s.titulo)}</h3><p>${esc(s.texto)}</p>`).join("")}
    ${d.parecer_ia ? `<h3>🤖 Parecer redigido pelo Claude</h3><p>${esc(d.parecer_ia)}</p>` : ""}${d.erro_ia ? `<p class="nota">${esc(d.erro_ia)}</p>` : ""}
    <div class="linha" style="justify-content:flex-start"><button class="botao claro" type="button" id="imprimir">🖨️ Imprimir ou salvar em PDF</button></div></section>`;
  $("#imprimir").onclick = () => print();
}

/* ---------- Quântica ---------- */
function circuito() {
  const y = [34, 84, 134], fio = (n, i) => `<text x="4" y="${y[i] + 5}" font-size="14" fill="#17262e">${n}</text><line x1="118" x2="640" y1="${y[i]}" y2="${y[i]}" stroke="#52646d" stroke-width="1.5"/>`;
  const cx = (x, i, t, w = 40) => `<rect x="${x - w / 2}" y="${y[i] - 17}" width="${w}" height="34" rx="4" fill="#fff" stroke="#17495f" stroke-width="2"/><text x="${x}" y="${y[i] + 5}" text-anchor="middle" font-size="14" font-weight="600" fill="#17495f">${t}</text>`;
  const x = i => `<path d="M372 ${y[i] - 8}l16 16m0-16l-16 16" stroke="#17495f" stroke-width="3"/>`;
  return `<div class="rolagem"><svg viewBox="0 0 660 165" width="100%" style="min-width:560px;max-width:760px" role="img" aria-label="Circuito SWAP test: Hadamard no auxiliar, troca controlada dos dois registradores, Hadamard e medição">
  ${fio("auxiliar (1)", 0)}${fio("artigo (6)", 1)}${fio("CF (6)", 2)}${cx(290, 0, "H")}${cx(195, 1, "Prepara |a⟩", 104)}${cx(195, 2, "Prepara |b⟩", 104)}
  <line x1="380" x2="380" y1="${y[0]}" y2="${y[2]}" stroke="#17495f" stroke-width="2"/><circle cx="380" cy="${y[0]}" r="6" fill="#17495f"/>${x(1)}${x(2)}${cx(470, 0, "H")}${cx(570, 0, "Medir", 62)}</svg></div>`;
}
function linhaGrover(q) {
  const L = 48, R = 470, T = 14, B = 180, n = q.curva.length - 1, X = i => L + (R - L) * i / n, Y = v => B - (B - T) * v;
  const eixos = [0, .5, 1].map(v => `<line x1="${L}" x2="${R}" y1="${Y(v)}" y2="${Y(v)}" stroke="#d5dee2"/><text x="${L - 8}" y="${Y(v) + 4}" text-anchor="end" font-size="12" fill="#52646d">${v * 100}%</text>`).join("");
  return `<svg viewBox="0 0 500 226" width="100%" role="img" aria-label="Probabilidade de encontrar os dispositivos marcados por iteração de Grover">${eixos}
  <polyline points="${q.curva.map((v, i) => X(i) + "," + Y(v)).join(" ")}" fill="none" stroke="#257de0" stroke-width="2"/>
  ${q.curva.map((v, i) => `<g data-dica="Iteração ${i}: ${num(100 * v, 1)}%"><circle cx="${X(i)}" cy="${Y(v)}" r="16" fill="transparent"/><circle cx="${X(i)}" cy="${Y(v)}" r="${i === q.otimo ? 7 : 4.5}" fill="${i === q.otimo ? "#00806a" : "#257de0"}" stroke="#fff" stroke-width="2"/></g><text x="${X(i)}" y="${B + 19}" text-anchor="middle" font-size="12" fill="#52646d">${i}</text>`).join("")}
  <text x="${(L + R) / 2}" y="${B + 40}" text-anchor="middle" font-size="12" fill="#52646d">iterações de Grover</text></svg>`;
}
function quantica() {
  const Q = dados.quantico, alvo = $("#painel-quantica");
  if (!Q.artigos.length) { alvo.innerHTML = '<div class="cartao"><p>Não há artigo com conteúdo para comparar.</p></div>'; return; }
  const inicial = Math.max(0, Q.artigos.findIndex(q => dados.artigos.some(a => a.numero === q.numero && a.gravidade === 3)));
  alvo.innerHTML = `
  <div class="numeros"><div><b>${Q.qubits}</b><span>⚛️ qubits no SWAP test</span></div><div><b>${num(Q.shots)}</b><span>🎯 medições por comparação</span></div>
    <div><b>${num(100 * Q.concordancia)}%</b><span>🤝 concordância com o clássico</span></div><div><b>${num(dados.tempos.quantico, 1)} ms</b><span>⏱️ tempo do simulador</span></div></div>
  <section class="cartao seletor"><label for="qual"><strong>📑 Artigo do projeto</strong></label>
    <select id="qual">${Q.artigos.map((q, i) => `<option value="${i}" ${i === inicial ? "selected" : ""}>Art. ${q.numero}</option>`).join("")}</select><span id="q-texto"></span></section>
  <div id="q-corpo" style="display:grid;gap:20px"></div>
  <section class="cartao"><h2>🧩 Circuito SWAP test</h2>${circuito()}
    <p class="nota">A chance de medir 0 no qubit auxiliar é (1 + fidelidade) / 2. Por isso, quanto mais parecidos os textos, mais zeros aparecem.</p></section>
  <section class="cartao"><h2>💡 O que esta aba mostra</h2><p style="margin:0;max-width:90ch">A busca clássica escolhe ${Q.candidatos} dispositivos candidatos; o circuito os reordena por fidelidade e Grover amplifica os melhores.
    É uma simulação em computador comum, com fins de estudo: não há ganho de velocidade. O veredito no topo vem das regras jurídicas e vale para as duas abas.</p></section>`;
  const sel = $("#qual"); sel.onchange = () => artigoQ(+sel.value); artigoQ(inicial);
}
function artigoQ(i) {
  const q = dados.quantico.artigos[i], art = dados.artigos.find(a => a.numero === q.numero);
  $("#q-texto").textContent = art.texto.length > 160 ? art.texto.slice(0, 160) + "..." : art.texto;
  const ordemC = [...q.linhas].sort((a, b) => b.classico - a.classico).map(l => l.id);
  const max = Math.max(.01, ...q.linhas.map(l => l.fidelidade));
  $("#q-corpo").innerHTML = `<div class="duas"><section class="cartao"><h2>🎯 Fidelidade com a Constituição</h2>
    <div class="legenda"><span><i class="aqua"></i>Marcado para Grover</span><span><i class="azul"></i>Demais candidatos</span></div>
    ${q.linhas.slice(0, 10).map(l => barra(l.rotulo, l.fidelidade, max, l.marcado ? "aqua" : "azul", num(l.fidelidade, 2), `${l.rotulo}: medida ${num(l.fidelidade, 3)}, exata ${num(l.exata, 3)}`)).join("")}</section>
  <section class="cartao"><h2>🔦 Busca de Grover</h2>${linhaGrover(q)}
    <p class="nota">Ponto verde: melhor momento de medir (${q.otimo} iteração(ões)), com ${num(100 * q.curva[q.otimo], 1)}% de chance de achar um dispositivo marcado, contra ${num(100 * q.curva[0], 1)}% no sorteio.</p></section></div>
  <section class="cartao"><h2>📋 Quântico e clássico lado a lado</h2><div class="rolagem"><table><thead><tr><th>Dispositivo</th><th>Conteúdo</th><th class="n">Posição quântica</th><th class="n">Posição clássica</th><th class="n">Fidelidade</th><th class="n">Prob. após Grover</th></tr></thead>
    <tbody>${q.linhas.slice(0, 6).map((l, j) => `<tr><td><strong>${esc(l.rotulo)}</strong></td><td>${esc(l.texto.slice(0, 130))}${l.texto.length > 130 ? "..." : ""}</td><td class="n">${j + 1}ª</td><td class="n">${ordemC.indexOf(l.id) + 1}ª</td><td class="n">${num(l.fidelidade, 2)}</td><td class="n">${num(100 * l.prob_grover, 1)}%</td></tr>`).join("")}</tbody></table></div></section>`;
}
