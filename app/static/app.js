const $ = (selector) => document.querySelector(selector);
const dialog = $("#projectDialog");
const metadataDialog = $("#metadataDialog");
const previewDialog = $("#previewDialog");
const analysisDialog = $("#analysisDialog");
const structureDialog = $("#structureDialog");
let activeStructure = [];
let structureCharacterCount = 0;
let activeProjectId = null;
let activeProjectPreface = "";
const toast = (message) => {
  const el = $("#toast"); el.textContent = message; el.classList.add("show");
  window.clearTimeout(toast.timer);
  toast.timer = window.setTimeout(() => el.classList.remove("show"), 2800);
};
const escapeHtml = (value) => String(value ?? "").replace(/[&<>"']/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
async function api(url, options = {}) {
  const response = await fetch(url, options);
  const data = await response.json().catch(() => ({}));
  if (!response.ok) throw new Error(data.detail || "Não foi possível concluir a operação.");
  return data;
}
async function loadProjects() {
  const list = $("#projectList");
  try {
    const projects = await api("/api/projects");
    if (!projects.length) {
      list.innerHTML = '<div class="empty">Sua biblioteca está vazia. Crie o primeiro projeto editorial para começar.</div>';
      return;
    }
    list.innerHTML = projects.map(p => {
      const imported = Boolean(p.has_source);
      return '<article class="project-card" data-project="' + p.id + '">' +
        '<div class="project-card-top"><span class="project-index">PROJETO #' + p.id + '</span><span class="project-status ' + (imported ? "ready" : "pending") + '">' + (imported ? "TXT importado" : "Aguardando texto") + '</span></div>' +
        '<h3>' + escapeHtml(p.title) + '</h3><p>' + escapeHtml(p.author || "Autoria não informada") + '</p>' +
        '<div class="card-actions"><button class="secondary" data-action="import" data-id="' + p.id + '">' + (imported ? "Substituir TXT" : "Importar TXT") + '</button>' +
        '<button class="secondary" data-action="analysis" data-id="' + p.id + '">Analisar</button><button class="primary" data-action="edit" data-id="' + p.id + '">Abrir edição</button></div>' +
        '<div class="card-utility"><button data-action="duplicate" data-id="' + p.id + '">Duplicar</button><button class="danger-link" data-action="delete" data-id="' + p.id + '">Excluir projeto</button></div></article>';
    }).join("");
  } catch (error) { list.innerHTML = '<div class="empty">' + escapeHtml(error.message) + '</div>'; }
}
async function createProject(event) {
  event.preventDefault();
  try {
    await api("/api/projects", {method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({title:$("#titleInput").value.trim(),author:$("#authorInput").value.trim()})});
    dialog.close(); $("#projectForm").reset(); await loadProjects(); toast("Projeto criado.");
  } catch (error) { toast(error.message); }
}
async function importText(id) {
  const picker = document.createElement("input"); picker.type = "file"; picker.accept = ".txt,text/plain";
  picker.onchange = async () => {
    if (!picker.files.length) return;
    const form = new FormData(); form.append("file", picker.files[0]);
    try {
      const response = await fetch("/api/projects/" + id + "/upload", {method:"POST",body:form});
      const data = await response.json(); if (!response.ok) throw new Error(data.detail || "Erro na importação.");
      await loadProjects(); toast("TXT importado · " + data.characters.toLocaleString("pt-BR") + " caracteres.");
      showAnalysis(data.analysis, picker.files[0].name, data.encoding, id);
    } catch (error) { toast(error.message); }
  };
  picker.click();
}
async function openEditor(id) {
  try {
    const projects = await api("/api/projects"); const project = projects.find(item => item.id === id);
    if (!project) throw new Error("Projeto não encontrado.");
    activeProjectId = id;
    $("#metadataTitle").value = project.title || ""; $("#metadataAuthor").value = project.author || "";
    $("#metadataSubtitle").value = project.subtitle || ""; $("#metadataYear").value = project.year || "";
    activeProjectPreface = project.preface || "";
    $("#legacyPrefaceNotice").hidden = !activeProjectPreface.trim();
    $("#metadataGenre").value = project.genre || "";
    $("#metadataEditionNote").value = project.edition_note || project.edition_note_suggestion || "";
    $("#metadataAudience").value = project.audience || ""; $("#metadataOrganization").value = project.organization || "";
    $("#metadataEditionDate").value = project.edition_date || new Date().toLocaleDateString("pt-BR");
    switchEditorTab("book"); metadataDialog.showModal();
  } catch (error) { toast(error.message); }
}
function metadataPayload() {
  return {title:$("#metadataTitle").value.trim(),author:$("#metadataAuthor").value.trim(),subtitle:$("#metadataSubtitle").value.trim(),
    year:$("#metadataYear").value.trim(),preface:activeProjectPreface,genre:$("#metadataGenre").value.trim(),
    edition_note:$("#metadataEditionNote").value.trim(),audience:$("#metadataAudience").value.trim(),
    organization:$("#metadataOrganization").value.trim(),edition_date:$("#metadataEditionDate").value.trim()};
}
async function saveMetadata(showMessage = true) {
  if (!activeProjectId) return false;
  const payload = metadataPayload();
  if (!payload.title) { switchEditorTab("technical"); $("#metadataTitle").focus(); toast("Informe o título do livro."); return false; }
  try {
    await api("/api/projects/" + activeProjectId + "/metadata", {method:"PUT",headers:{"Content-Type":"application/json"},body:JSON.stringify(payload)});
    await loadProjects(); if (showMessage) toast("Informações salvas."); return true;
  } catch (error) { toast(error.message); return false; }
}
async function generatePreview(event) {
  event.preventDefault(); if (!activeProjectId) return;
  const saved = await saveMetadata(false); if (!saved) return;
  const button = $("#metadataForm button[type=submit]"); button.disabled = true; button.textContent = "Preparando prévia...";
  try {
    const data = await api("/api/projects/" + activeProjectId + "/generate", {method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(metadataPayload())});
    const url = data.download + "?t=" + Date.now();
    $("#pdfPreview").src = url; $("#downloadPdf").href = data.download + "?download=1";
    $("#previewStatus").textContent = "Prévia gerada. Confira as páginas e exporte quando estiver satisfeito.";
    metadataDialog.close(); previewDialog.showModal();
  } catch (error) { toast(error.message); }
  finally { button.disabled = false; button.textContent = "Gerar prévia"; }
}
function showAnalysis(data, filename = "Texto importado", encoding = "", projectId = activeProjectId) {
  if (!data) return;
  const samples = (data.chapter_samples || []).map(item => "<li>" + escapeHtml(item) + "</li>").join("");
  $("#analysisContent").innerHTML =
    '<p class="analysis-filename">' + escapeHtml(filename) + (encoding ? " · " + escapeHtml(encoding) : "") + '</p>' +
    '<div class="analysis-stats"><div><strong>' + Number(data.words || 0).toLocaleString("pt-BR") + '</strong><span>Palavras</span></div>' +
    '<div><strong>' + Number(data.characters || 0).toLocaleString("pt-BR") + '</strong><span>Caracteres</span></div>' +
    '<div><strong>' + Number(data.paragraphs || 0).toLocaleString("pt-BR") + '</strong><span>Parágrafos</span></div>' +
    '<div><strong>' + Number(data.chapters || 0).toLocaleString("pt-BR") + '</strong><span>Capítulos detectados</span></div></div>' +
    '<div class="analysis-note"><strong>Sobre a identificação bibliográfica</strong><p>' + escapeHtml(data.notice || "Confira manualmente título e autoria na ficha técnica.") + '</p></div>' +
    (samples ? '<div class="chapter-samples"><strong>Estruturas reconhecidas</strong><ul>' + samples + '</ul></div>' :
      '<p class="field-hint">Nenhum cabeçalho de capítulo foi reconhecido pelos padrões atuais. A estrutura pode ser conferida manualmente.</p>') +
    '<p class="field-hint">' + Number(data.section_count || 0) + ' seções identificadas · ' + Number(data.review_count || 0) + ' sugestões para revisar.</p>' +
    '<div class="analysis-structure-action"><button type="button" class="primary" id="openStructureReview" data-project="' + Number(projectId || 0) + '">Revisar estrutura completa</button></div>';
  analysisDialog.showModal();
}

const structureKinds = {chapter:"Capítulo",part:"Parte",introduction:"Introdução",preface:"Prefácio",afterword:"Posfácio",dedication:"Dedicatória",epigraph:"Epígrafe",summary:"Sumário"};
function renderStructureList() {
  const list = $("#structureList");
  if (!activeStructure.length) {
    list.innerHTML = '<div class="empty">Nenhuma seção identificada. Adicione capítulos manualmente abaixo.</div>';
    return;
  }
  list.innerHTML = activeStructure.map((item,index) => {
    const confidence = Number(item.confidence || 0);
    const label = confidence >= .8 ? "Alta confiança" : "Revisar";
    const cls = confidence >= .8 ? "high" : "review";
    const options = Object.entries(structureKinds).map(([value,name]) =>
      '<option value="' + value + '"' + (item.kind === value ? " selected" : "") + '>' + name + '</option>'
    ).join("");
    return '<article class="structure-row" data-index="' + index + '">' +
      '<div class="structure-row-head"><span>ITEM ' + (index + 1) + '</span><span class="confidence ' + cls + '">' + label + ' · ' + Math.round(confidence * 100) + '%</span><button type="button" class="danger-link" data-remove-section="' + index + '">Remover</button></div>' +
      '<div class="structure-row-fields"><label>Título<input data-field="title" maxlength="240" value="' + escapeHtml(item.title) + '"></label>' +
      '<label>Tipo<select data-field="kind">' + options + '</select></label>' +
      '<label>Posição (caracteres)<input data-field="start_offset" type="number" min="0" max="' + structureCharacterCount + '" value="' + Number(item.start_offset || 0) + '"></label></div>' +
      '<p class="field-hint">' + (item.origin === "automatic" ? "Identificado automaticamente" : "Adicionado ou ajustado manualmente") + '</p></article>';
  }).join("");
}
async function openStructureEditor(projectId) {
  if (!projectId) return;
  try {
    const data = await api("/api/projects/" + projectId + "/structure");
    activeProjectId = projectId;
    activeStructure = (data.sections || []).map(item => ({...item}));
    structureCharacterCount = Number(data.characters || 0);
    updateStructureSummary();
    renderStructureList();
    structureDialog.showModal();
  } catch (error) { toast(error.message); }
}
function updateStructureSummary() {
  $("#structureSummary").innerHTML = '<strong>' + activeStructure.length + '</strong> seções identificadas · ' +
    activeStructure.filter(item => item.kind === "chapter").length + ' capítulos · ' +
    activeStructure.filter(item => Number(item.confidence) < .8).length + ' itens para revisar';
}
function collectStructureRows() {
  return Array.from($("#structureList").querySelectorAll(".structure-row")).map(row => {
    const original = activeStructure[Number(row.dataset.index)] || {};
    return {
      title:row.querySelector('[data-field="title"]').value.trim(),
      kind:row.querySelector('[data-field="kind"]').value,
      start_offset:Number(row.querySelector('[data-field="start_offset"]').value),
      end_offset:Number(original.end_offset || 0),
      confidence:Number(original.confidence || 1),
      origin:original.origin || "manual",
      confirmed:true,
      line_number:Number(original.line_number || 0)
    };
  });
}
async function saveStructure() {
  try {
    const sections = collectStructureRows();
    if (sections.some(item => !item.title || !Number.isInteger(item.start_offset) || item.start_offset < 0 || item.start_offset >= structureCharacterCount)) {
      toast("Confira os títulos e as posições informadas.");
      return;
    }
    const result = await api("/api/projects/" + activeProjectId + "/structure", {
      method:"PUT",headers:{"Content-Type":"application/json"},body:JSON.stringify({sections})
    });
    activeStructure = result.sections || [];
    structureDialog.close();
    toast("Estrutura editorial salva. A prévia utilizará esses títulos.");
  } catch (error) { toast(error.message); }
}

async function analyzeProject(id) {
  try { showAnalysis(await api("/api/projects/" + id + "/analysis"), "Projeto #" + id, "", id); }
  catch (error) { toast(error.message); }
}
async function duplicateProject(id) {
  try { await api("/api/projects/" + id + "/duplicate", {method:"POST"}); await loadProjects(); toast("Cópia do projeto criada."); }
  catch (error) { toast(error.message); }
}
async function removeProject(id) {
  if (!window.confirm("Excluir este projeto e os arquivos associados? Esta ação não pode ser desfeita.")) return;
  try { await api("/api/projects/" + id, {method:"DELETE"}); await loadProjects(); toast("Projeto excluído."); }
  catch (error) { toast(error.message); }
}
function switchEditorTab(tab) {
  document.querySelectorAll(".editor-tab").forEach(button => {
    const selected = button.dataset.tab === tab; button.classList.toggle("active", selected);
    button.setAttribute("aria-selected", String(selected));
  });
  document.querySelectorAll(".editor-panel").forEach(panel => {
    panel.hidden = panel.id !== (tab === "technical" ? "technicalPanel" : "bookPanel");
    panel.classList.toggle("active", !panel.hidden);
  });
}
$("#newProjectBtn").addEventListener("click", () => dialog.showModal());
$("#closeDialog").addEventListener("click", () => dialog.close());
$("#cancelDialog").addEventListener("click", () => dialog.close());
$("#refreshBtn").addEventListener("click", loadProjects);
$("#closeMetadataDialog").addEventListener("click", () => metadataDialog.close());
$("#cancelMetadata").addEventListener("click", () => metadataDialog.close());
$("#closePreview").addEventListener("click", () => previewDialog.close());
$("#backToMetadata").addEventListener("click", () => { previewDialog.close(); metadataDialog.showModal(); });
$("#closeAnalysis").addEventListener("click", () => analysisDialog.close());
$("#closeAnalysisAction").addEventListener("click", () => analysisDialog.close());

$("#closeStructure").addEventListener("click", () => structureDialog.close());
$("#cancelStructure").addEventListener("click", () => structureDialog.close());
$("#saveStructure").addEventListener("click", saveStructure);
$("#analysisContent").addEventListener("click", event => {
  const button = event.target.closest("#openStructureReview");
  if (button) openStructureEditor(Number(button.dataset.project));
});
$("#structureList").addEventListener("click", event => {
  const button = event.target.closest("[data-remove-section]");
  if (!button) return;
  activeStructure.splice(Number(button.dataset.removeSection), 1);
  renderStructureList();
});
$("#addStructureSection").addEventListener("click", () => {
  const title = $("#newSectionTitle").value.trim();
  const position = Number($("#newSectionPosition").value);
  if (!title || !$("#newSectionPosition").value.trim() || !Number.isInteger(position) || position < 0 || position >= structureCharacterCount) {
    toast("Informe um título e uma posição válida dentro do TXT.");
    return;
  }
  activeStructure.push({
    title:title,kind:$("#newSectionKind").value,start_offset:position,end_offset:position,
    confidence:1,origin:"manual",confirmed:true,line_number:0
  });
  activeStructure.sort((a,b) => Number(a.start_offset) - Number(b.start_offset));
  $("#newSectionTitle").value = "";
  $("#newSectionPosition").value = "";
  renderStructureList();
  updateStructureSummary();
});
$("#reanalyzeStructure").addEventListener("click", async () => {
  if (!window.confirm("Reanalisar o TXT substituirá a estrutura atual, inclusive ajustes manuais. Continuar?")) return;
  try {
    const result = await api("/api/projects/" + activeProjectId + "/structure/analyze", {method:"POST"});
    activeStructure = result.sections || [];
    renderStructureList();
    updateStructureSummary();
    toast(result.message);
  } catch (error) { toast(error.message); }
});

$("#projectForm").addEventListener("submit", createProject);
$("#metadataForm").addEventListener("submit", generatePreview);
$("#saveMetadataBtn").addEventListener("click", () => saveMetadata(true));
$("#clearLegacyPreface").addEventListener("click", async () => {
  if (!activeProjectId || !activeProjectPreface.trim()) return;
  if (!window.confirm("Remover definitivamente o prefácio antigo deste projeto? O restante dos dados será preservado.")) return;
  try {
    const result = await api("/api/projects/" + activeProjectId + "/preface", {method:"DELETE"});
    activeProjectPreface = "";
    $("#metadataEditionNote").value = result.edition_note || "";
    $("#legacyPrefaceNotice").hidden = true;
    await loadProjects();
    toast("Prefácio antigo removido. A página 4 não exibirá mais esse texto.");
  } catch (error) { toast(error.message); }
});
document.querySelectorAll(".editor-tab").forEach(button => button.addEventListener("click", () => switchEditorTab(button.dataset.tab)));
$("#projectList").addEventListener("click", event => {
  const button = event.target.closest("button[data-action]"); if (!button) return;
  const id = Number(button.dataset.id);
  const actions = {import:() => importText(id),analysis:() => analyzeProject(id),edit:() => openEditor(id),duplicate:() => duplicateProject(id),delete:() => removeProject(id)};
  if (actions[button.dataset.action]) actions[button.dataset.action]();
});
loadProjects();