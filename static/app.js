/* Gerador de Etiquetas — Lojas Nordestina (v2.0 Web UI) */
const fmtBRL = (v) => Number(v || 0).toLocaleString("pt-BR", { style: "currency", currency: "BRL" });
let produtos = [];
let fila = [];
let selectedFilaIdx = -1;

document.addEventListener("DOMContentLoaded", () => {
  if (window.lucide) lucide.createIcons();
  initThemeToggle();
  initTabs();
  carregarInit();

  const inp = document.getElementById("buscaProd");
  let timer = null;
  document.getElementById("btnBuscar").addEventListener("click", () => { clearTimeout(timer); buscarProdutos(); });
  inp.addEventListener("input", () => { clearTimeout(timer); timer = setTimeout(buscarProdutos, 220); });
  inp.addEventListener("keydown", (e) => { if (e.key === "Enter") { clearTimeout(timer); buscarProdutos(); } });
  document.getElementById("selFilial").addEventListener("change", buscarProdutos);
  document.getElementById("chkEstoque").addEventListener("change", buscarProdutos);

  document.getElementById("btnLimparFila").addEventListener("click", () => { fila = []; selectedFilaIdx = -1; renderFila(); });
  document.getElementById("btnSalvarItem").addEventListener("click", aplicarEdicaoItem);
  document.querySelectorAll("[data-desc]").forEach((b) => {
    b.addEventListener("click", () => aplicarDescontoAvaria(Number(b.dataset.desc)));
  });

  document.getElementById("btnPreview").addEventListener("click", abrirPreview);
  document.getElementById("btnAtualizarPreview").addEventListener("click", abrirPreview);
  document.getElementById("btnBaixarPdf").addEventListener("click", baixarPdf);
  document.getElementById("btnImprimir").addEventListener("click", imprimirDireto);
  document.getElementById("btnExcel").addEventListener("click", exportarExcel);
  document.getElementById("btnSyncCamp").addEventListener("click", sincronizarCampanha);
  document.getElementById("btnDesbloquearAdmin").addEventListener("click", desbloquearAdmin);
  document.getElementById("btnBloquearAdmin").addEventListener("click", () => setModoAdmin(false));
  document.getElementById("admPass").addEventListener("keydown", (e) => { if (e.key === "Enter") desbloquearAdmin(); });
  document.getElementById("btnUploadLogo").addEventListener("click", enviarLogoCampanha);
  document.getElementById("inpLogoCampanha").addEventListener("change", () => {
    if (document.getElementById("inpLogoCampanha").files.length) enviarLogoCampanha();
  });
  document.getElementById("btnSalvarServidor").addEventListener("click", salvarCampanhaServidor);
  setModoAdmin(false);
});

function initThemeToggle() {
  const meta = document.querySelector('meta[name="color-scheme"]');
  document.getElementById("btnThemeToggle")?.addEventListener("click", () => {
    const sysDark = window.matchMedia("(prefers-color-scheme: dark)").matches;
    const current = meta.content === "light dark" ? (sysDark ? "dark" : "light") : meta.content;
    const target = current === "dark" ? "light" : "dark";
    const sysScheme = sysDark ? "dark" : "light";
    try {
      if (target === sysScheme) { localStorage.removeItem("color-scheme"); meta.content = "light dark"; }
      else { localStorage.setItem("color-scheme", target); meta.content = target; }
    } catch (e) { meta.content = target; }
  });
}

function initTabs() {
  const tabs = document.querySelectorAll('[role="tab"]');
  tabs.forEach((tab) => {
    tab.addEventListener("click", () => ativarAba(tab.id));
  });
}

function ativarAba(tabId) {
  const tabs = document.querySelectorAll('[role="tab"]');
  const targetTab = document.getElementById(tabId);
  if (!targetTab) return;
  tabs.forEach((t) => t.setAttribute("aria-selected", t.id === tabId ? "true" : "false"));
  const targetPanel = targetTab.dataset.panel;
  document.querySelectorAll('[role="tabpanel"]').forEach((p) => { p.hidden = p.id !== targetPanel; });
}

function showMsg(msg, isErr = true) {
  const el = document.getElementById("statusBanner");
  el.style.display = msg ? "block" : "none";
  el.textContent = msg || "";
  el.style.borderColor = isErr ? "" : "var(--success)";
  el.style.color = isErr ? "" : "var(--success)";
  el.style.background = isErr ? "" : "var(--success-bg)";
}

async function carregarInit() {
  try {
    const res = await fetch("/api/init");
    const d = await res.json();
    const sel = document.getElementById("selFilial");
    sel.innerHTML = (d.filiais || []).map((f) => `<option value="${f.id}">${f.nome}</option>`).join("");
    const badge = document.getElementById("lblStatusDb");
    badge.textContent = d.db_ok ? "iCompany Online" : "Offline";
    badge.className = `badge ${d.db_ok ? "badge-success" : "badge-danger"}`;
    preencherCampanha(d.campanha || {});
    buscarProdutos();
  } catch (e) { showMsg(e.message); }
}

let campLogoPath = null;

function preencherCampanha(c) {
  document.getElementById("campNome").value = c.nome || "";
  document.getElementById("campParcelas").value = Array.isArray(c.parcelas) ? c.parcelas.join(",") : (c.parcelas || "10,8,6");
  if (c.cor_borda) document.getElementById("campCorBorda").value = c.cor_borda;
  if (c.cor_badge_x) document.getElementById("campCorBadge").value = c.cor_badge_x;
  if (c.cor_preco) document.getElementById("campCorPreco").value = c.cor_preco;
  if (c.logo_grande) campLogoPath = c.logo_grande;
}

function getCampanhaPayload() {
  const parcelas = document.getElementById("campParcelas").value.split(",").map((x) => parseInt(x.trim(), 10)).filter((x) => x > 0);
  return {
    nome: document.getElementById("campNome").value.trim() || "CAMPANHA",
    parcelas: parcelas.length ? parcelas : [10, 8, 6],
    cor_borda: document.getElementById("campCorBorda").value,
    cor_badge_x: document.getElementById("campCorBadge").value,
    cor_preco: document.getElementById("campCorPreco").value,
    logo_grande: campLogoPath,
    logo_pequena: campLogoPath,
  };
}

async function buscarProdutos() {
  showMsg("");
  const filial = document.getElementById("selFilial").value || "00-T";
  const q = document.getElementById("buscaProd").value || "";
  const est = document.getElementById("chkEstoque").checked ? "1" : "0";
  try {
    const res = await fetch(`/api/produtos?filial=${encodeURIComponent(filial)}&q=${encodeURIComponent(q)}&estoque=${est}`);
    const d = await res.json();
    if (!d.ok) throw new Error(d.error);
    produtos = d.produtos || [];
    document.getElementById("lblQtdProd").textContent = `${produtos.length} produto(s)`;
    document.getElementById("tbodyProd").innerHTML = produtos.map((p, idx) => `
      <tr style="cursor:pointer;" ondblclick="addFila(${idx})">
        <td class="tabular"><strong>${p.codigo}</strong></td>
        <td>${p.descricao}</td>
        <td class="num">${p.est_loja}</td>
        <td class="num">${p.est_dep}</td>
        <td class="num"><strong>${p.est_total}</strong></td>
        <td class="num">${fmtBRL(p.preco_vista)}</td>
        <td class="num">${fmtBRL(p.preco_promo)}</td>
        <td><button type="button" class="btn btn-secondary" style="padding:3px 8px;font-size:11px;" onclick="addFila(${idx})">+ Fila</button></td>
      </tr>`).join("");
  } catch (e) { showMsg(e.message); }
}

window.addFila = function (idx) {
  const p = produtos[idx];
  if (!p) return;
  const precoPor = p.preco_promo > 0 ? p.preco_promo : p.preco_vista;
  fila.push({
    codigo: p.codigo,
    descricao: p.descricao,
    preco_vista: p.preco_vista,
    preco_promo: precoPor,
    preco_de: p.preco_vista,
    preco_por: precoPor,
    quantidade: 1,
  });
  selectedFilaIdx = fila.length - 1;
  renderFila();
  carregarEditor();
};

window.selFila = function (idx) {
  selectedFilaIdx = idx;
  renderFila();
  carregarEditor();
};

window.remFila = function (idx) {
  fila.splice(idx, 1);
  if (selectedFilaIdx >= fila.length) selectedFilaIdx = fila.length - 1;
  renderFila();
  carregarEditor();
};

function renderFila() {
  document.getElementById("tbodyFila").innerHTML = fila.map((it, idx) => `
    <tr style="cursor:pointer;${idx === selectedFilaIdx ? "background:var(--primary-soft);" : ""}" onclick="selFila(${idx})">
      <td class="tabular"><strong>${it.codigo}</strong></td>
      <td>${it.descricao}</td>
      <td class="num">${fmtBRL(it.preco_de)}</td>
      <td class="num"><strong>${fmtBRL(it.preco_por)}</strong></td>
      <td class="num">${it.quantidade}</td>
      <td><button type="button" class="btn btn-secondary" style="padding:2px 7px;font-size:11px;" onclick="event.stopPropagation();remFila(${idx})">Remover</button></td>
    </tr>`).join("");
}

function carregarEditor() {
  const it = fila[selectedFilaIdx];
  if (!it) {
    document.getElementById("lblItemSel").textContent = "Selecione um item da fila para editar";
    return;
  }
  document.getElementById("lblItemSel").textContent = `Editando: ${it.codigo} — ${it.descricao}`;
  document.getElementById("edDe").value = Number(it.preco_de || 0).toFixed(2);
  document.getElementById("edPor").value = Number(it.preco_por || 0).toFixed(2);
  document.getElementById("edQtd").value = it.quantidade || 1;
}

function aplicarEdicaoItem() {
  const it = fila[selectedFilaIdx];
  if (!it) return showMsg("Selecione um item na fila primeiro.");
  it.preco_de = parseFloat(document.getElementById("edDe").value) || 0;
  it.preco_por = parseFloat(document.getElementById("edPor").value) || 0;
  it.preco_promo = it.preco_por;
  it.quantidade = Math.max(1, parseInt(document.getElementById("edQtd").value, 10) || 1);
  renderFila();
}

function aplicarDescontoAvaria(pct) {
  const base = parseFloat(document.getElementById("edDe").value) || 0;
  if (base <= 0) return;
  document.getElementById("edPor").value = (base * (1 - pct / 100)).toFixed(2);
  aplicarEdicaoItem();
}

function payloadAcao() {
  return { itens: fila, modelo: document.getElementById("selModeloGlobal").value, campanha: getCampanhaPayload() };
}

async function abrirPreview() {
  showMsg("");
  if (!fila.length) return showMsg("Adicione ao menos 1 item na fila.");
  lnShowExportOverlay("Gerando pré-visualização PDF...", "Montando etiquetas na página.");
  try {
    const res = await fetch("/api/pdf/preview", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(payloadAcao()) });
    if (!res.ok) throw new Error((await res.json()).error || "Erro ao gerar preview");
    const blob = await res.blob();
    const url = URL.createObjectURL(blob);
    document.getElementById("iframePreview").src = url;
    ativarAba("tab-preview");
  } catch (e) { showMsg(e.message); }
  finally { lnHideExportOverlay(); }
}

async function baixarPdf() {
  showMsg("");
  if (!fila.length) return showMsg("Adicione ao menos 1 item na fila.");
  lnShowExportOverlay("Gerando PDF das etiquetas...", "Aguarde enquanto preparamos o arquivo.");
  try {
    const res = await fetch("/api/pdf/download", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(payloadAcao()) });
    if (!res.ok) throw new Error((await res.json()).error || "Erro ao baixar PDF");
    await lnDownloadResponse(res, "Etiquetas_Lojas_Nordestina.pdf");
  } catch (e) { showMsg(e.message); }
  finally { lnHideExportOverlay(); }
}

async function imprimirDireto() {
  showMsg("");
  if (!fila.length) return showMsg("Adicione ao menos 1 item na fila.");
  lnShowExportOverlay("Preparando impressão...", "Gerando PDF para envio à impressora.");
  try {
    const res = await fetch("/api/pdf/imprimir", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(payloadAcao()) });
    const d = await res.json();
    if (!d.ok) throw new Error(d.error);
    showMsg(d.message, false);
  } catch (e) { showMsg(e.message); }
  finally { lnHideExportOverlay(); }
}

async function exportarExcel() {
  showMsg("");
  if (!fila.length) return showMsg("Adicione ao menos 1 item na fila.");
  lnShowExportOverlay("Gerando Excel...", "Aguarde enquanto preparamos a planilha.");
  try {
    const res = await fetch("/api/excel", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(payloadAcao()) });
    if (!res.ok) throw new Error((await res.json()).error || "Erro ao exportar Excel");
    await lnDownloadResponse(res, "Etiquetas_Lojas_Nordestina.xlsx");
  } catch (e) { showMsg(e.message); }
  finally { lnHideExportOverlay(); }
}

async function sincronizarCampanha() {
  try {
    const res = await fetch("/api/campanha/sincronizar", { method: "POST" });
    const d = await res.json();
    if (!d.ok) throw new Error(d.error);
    preencherCampanha(d.campanha);
    showMsg("Campanha sincronizada do servidor!", false);
  } catch (e) { showMsg(e.message); }
}

let adminCreds = null;

function setModoAdmin(ativo) {
  if (!ativo) adminCreds = null;
  ["campNome", "campParcelas", "campCorBorda", "campCorBadge", "campCorPreco", "inpLogoCampanha", "btnUploadLogo"].forEach((id) => {
    document.getElementById(id).disabled = !ativo;
  });
  document.getElementById("boxAdminAuth").hidden = ativo;
  document.getElementById("boxSalvarServidor").hidden = !ativo;
  const b = document.getElementById("badgeModoCamp");
  b.textContent = ativo ? `Modo Admin (${adminCreds?.usuario || ""})` : "Modo Filial (Somente Leitura)";
  b.className = `badge ${ativo ? "badge-success" : "badge-info"}`;
}

async function enviarLogoCampanha() {
  const arq = document.getElementById("inpLogoCampanha").files[0];
  if (!arq) return showMsg("Selecione uma imagem de logo primeiro.");
  const fd = new FormData();
  fd.append("logo", arq);
  try {
    const res = await fetch("/api/campanha/logo", { method: "POST", body: fd });
    const d = await res.json();
    if (!d.ok) throw new Error(d.error || "Erro ao processar logo");
    campLogoPath = d.logo_path;
    document.getElementById("campCorBorda").value = d.cor_borda;
    document.getElementById("campCorBadge").value = d.cor_badge_x;
    document.getElementById("campCorPreco").value = d.cor_preco;
    showMsg("Logo aplicada e cores extraídas automaticamente!", false);
  } catch (e) { showMsg(e.message); }
}

async function desbloquearAdmin() {
  showMsg("");
  const usuario = document.getElementById("admUser").value.trim();
  const senha = document.getElementById("admPass").value;
  try {
    const res = await fetch("/api/admin/login", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ usuario, senha }),
    });
    const d = await res.json();
    if (!d.ok) throw new Error(d.error || "Acesso negado");
    adminCreds = { usuario, senha };
    setModoAdmin(true);
    showMsg("Modo Admin desbloqueado!", false);
  } catch (e) { showMsg(e.message); }
}

async function salvarCampanhaServidor() {
  if (!adminCreds) return showMsg("Desbloqueie o Modo Admin primeiro.");
  try {
    const res = await fetch("/api/campanha/salvar", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        usuario: adminCreds.usuario,
        senha: adminCreds.senha,
        campanha: getCampanhaPayload(),
      }),
    });
    const d = await res.json();
    if (!d.ok) throw new Error(d.error);
    showMsg(d.message, false);
  } catch (e) { showMsg(e.message); }
}


/* === Helper Global de Animação de Exportação === */
function lnEnsureExportOverlay() {
  let el = document.getElementById("lnExportOverlay");
  if (!el) {
    el = document.createElement("div");
    el.id = "lnExportOverlay";
    el.className = "ln-export-overlay";
    el.setAttribute("role", "status");
    el.setAttribute("aria-live", "polite");
    el.innerHTML = `
      <div class="ln-export-card">
        <div class="ln-export-ring" aria-hidden="true"></div>
        <p class="ln-export-title" id="lnExportTitle">Gerando arquivo...</p>
        <p class="ln-export-sub" id="lnExportSub">Aguarde, isso pode levar alguns segundos.</p>
        <div class="ln-export-bar" aria-hidden="true"></div>
      </div>`;
    document.body.appendChild(el);
  }
  return el;
}
function lnShowExportOverlay(title, sub) {
  const el = lnEnsureExportOverlay();
  const t = el.querySelector("#lnExportTitle");
  const s = el.querySelector("#lnExportSub");
  if (t) t.textContent = title || "Gerando arquivo...";
  if (s) s.textContent = sub || "Aguarde, isso pode levar alguns segundos.";
  el.classList.add("is-visible");
}
function lnHideExportOverlay() {
  const el = document.getElementById("lnExportOverlay");
  if (el) el.classList.remove("is-visible");
}
function lnExtractFilename(res, fallback) {
  const disp = res.headers.get("Content-Disposition") || "";
  const mUtf = disp.match(/filename\*=UTF-8''([^;]+)/i);
  if (mUtf) return decodeURIComponent(mUtf[1]);
  const mPlain = disp.match(/filename="?([^";]+)"?/i);
  if (mPlain) return mPlain[1];
  return fallback;
}
async function lnDownloadResponse(res, fallbackName) {
  const filename = lnExtractFilename(res, fallbackName);
  const blob = await res.blob();
  const blobUrl = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = blobUrl;
  a.download = filename;
  document.body.appendChild(a);
  a.click();
  a.remove();
  setTimeout(() => URL.revokeObjectURL(blobUrl), 2000);
}