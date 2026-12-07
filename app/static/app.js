const $ = (selector) => document.querySelector(selector);
const dialog = $("#projectDialog");
const metadataDialog = $("#metadataDialog");
const previewDialog = $("#previewDialog");
const analysisDialog = $("#analysisDialog");
const structureDialog = $("#structureDialog");
let activeStructure = [];
let structureCharacterCount = 0;
let originalWorkingText = "";
let activeProjectId = null;
let activeProjectPreface = "";
let previewPageLayout = [];
let selectedPreviewPage = 0;
let previewPdfDocument = null;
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
        '<button class="secondary" data-action="analysis" data-id="' + p.id + '">Diagnóstico</button><button class="primary" data-action="edit" data-id="' + p.id + '">Abrir edição</button></div>' +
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
    $("#metadataEditionNote").value = project.edition_note || "";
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
    $("#downloadPdf").href = data.download + "?download=1";
    $("#previewStatus").textContent = "Prévia gerada. Selecione páginas para reorganizar, duplicar, inserir ou excluir.";
    metadataDialog.close(); previewDialog.showModal();
    await loadVisualPageEditor();
  } catch (error) { toast(error.message); }
  finally { button.disabled = false; button.textContent = "Gerar prévia"; }
}
function pageKey() { return "p-" + Date.now().toString(36) + "-" + Math.random().toString(36).slice(2, 8); }
async function loadVisualPageEditor() {
  if (!window.pdfjsLib) { $("#selectedPageCanvas").innerHTML = "<p>Visualizador não carregado. Verifique sua conexão.</p>"; return; }
  try {
    const result = await api("/api/projects/" + activeProjectId + "/pages");
    previewPageLayout = (result.pages || []).map(item => ({...item, key:pageKey()}));
    selectedPreviewPage = Math.min(selectedPreviewPage, previewPageLayout.length - 1);
    pdfjsLib.GlobalWorkerOptions.workerSrc = "https://cdnjs.cloudflare.com/ajax/libs/pdf.js/3.11.174/pdf.worker.min.js";
    previewPdfDocument = await pdfjsLib.getDocument({url:"/api/projects/" + activeProjectId + "/pdf?t=" + Date.now()}).promise;
    renderVisualPageList(); await renderSelectedVisualPage();
  } catch (error) { toast(error.message); $("#selectedPageCanvas").innerHTML = "<p>Não foi possível carregar as páginas.</p>"; }
}
function renderVisualPageList() {
  $("#pageCountLabel").textContent = previewPageLayout.length + (previewPageLayout.length === 1 ? " página" : " páginas");
  $("#pageThumbnailList").innerHTML = previewPageLayout.map((page,index) =>
    '<article class="page-thumb ' + (index === selectedPreviewPage ? "selected" : "") + '" draggable="true" data-drag-index="' + index + '">' +
    '<button type="button" class="page-thumb-select" data-select-page="' + index + '"><canvas id="page-thumb-canvas-' + index + '"></canvas><span class="page-thumb-number">' + (index+1) + '</span>' + (page.blank ? '<span class="blank-page-tag">EM BRANCO</span>' : '') + '</button>' +
    '<div class="page-thumb-actions"><button type="button" data-page-action="up" data-index="' + index + '" ' + (index===0?'disabled':'') + '>↑</button><button type="button" data-page-action="down" data-index="' + index + '" ' + (index===previewPageLayout.length-1?'disabled':'') + '>↓</button><button type="button" data-page-action="duplicate" data-index="' + index + '">＋</button><button type="button" class="remove-page" data-page-action="delete" data-index="' + index + '">×</button></div></article>'
  ).join("");
  previewPageLayout.forEach((page,index) => renderPageCanvas(page,$("#page-thumb-canvas-" + index),0.23));
  renderPageProperties();
}
async function renderPageCanvas(page,canvas,scale) {
  if (!canvas) return;
  const ctx=canvas.getContext("2d");
  if (page.blank) { canvas.width=180; canvas.height=255; ctx.fillStyle="#fff"; ctx.fillRect(0,0,180,255); return; }
  if (!previewPdfDocument) return;
  try {
    const pdfPage=await previewPdfDocument.getPage(page.source+1);
    const viewport=pdfPage.getViewport({scale});
    const ratio=window.devicePixelRatio||1;
    canvas.width=Math.ceil(viewport.width*ratio); canvas.height=Math.ceil(viewport.height*ratio);
    canvas.style.width=Math.ceil(viewport.width)+"px"; canvas.style.height=Math.ceil(viewport.height)+"px";
    await pdfPage.render({canvasContext:ctx,viewport:pdfPage.getViewport({scale:scale*ratio})}).promise;
  } catch(error) { ctx.fillStyle="#fff"; ctx.fillRect(0,0,canvas.width,canvas.height); }
}
async function renderSelectedVisualPage() {
  const page=previewPageLayout[selectedPreviewPage]; if(!page) return;
  $("#selectedPageLabel").textContent="Página "+(selectedPreviewPage+1)+" de "+previewPageLayout.length;
  $("#selectedPageCanvas").innerHTML='<canvas id="selected-page-render"></canvas>';
  await renderPageCanvas(page,$("#selected-page-render"),1.05); renderPageProperties();
}
function renderPageProperties() {
  const page=previewPageLayout[selectedPreviewPage]; if(!page) return;
  $("#pageProperties").innerHTML='<div class="page-property-number">PÁGINA '+(selectedPreviewPage+1)+'</div><p>'+(page.blank?"Página manual em branco.":"Página original "+(page.source+1)+" da composição.")+'</p><button type="button" class="secondary" id="propertyDuplicatePage">Duplicar página</button><button type="button" class="secondary" id="propertyInsertBlank">Inserir página em branco depois</button><button type="button" class="danger-button" id="propertyDeletePage">Excluir página</button><p class="field-hint">As ações alteram o PDF exportado. Para editar o texto, use “Editar texto do livro”.</p>';
}
async function saveVisualPageLayout() {
  if(!previewPageLayout.length) return;
  try {
    await api("/api/projects/"+activeProjectId+"/pages",{method:"PUT",headers:{"Content-Type":"application/json"},body:JSON.stringify({pages:previewPageLayout.map(({source,blank})=>({source,blank:Boolean(blank)}))})});
    $("#previewStatus").textContent="Composição salva automaticamente · "+previewPageLayout.length+" páginas";
    await loadVisualPageEditor();
    $("#downloadPdf").href="/api/projects/"+activeProjectId+"/pdf?download=1&t="+Date.now();
    toast("Composição das páginas atualizada.");
  } catch(error) { toast(error.message); }
}
async function changeVisualPage(action,index) {
  if(index<0||index>=previewPageLayout.length) return;
  const page=previewPageLayout[index];
  if(action==="up"&&index>0) { [previewPageLayout[index-1],previewPageLayout[index]]=[previewPageLayout[index],previewPageLayout[index-1]]; selectedPreviewPage=index-1; }
  else if(action==="down"&&index<previewPageLayout.length-1) { [previewPageLayout[index+1],previewPageLayout[index]]=[previewPageLayout[index],previewPageLayout[index+1]]; selectedPreviewPage=index+1; }
  else if(action==="duplicate") { previewPageLayout.splice(index+1,0,{...page,key:pageKey()}); selectedPreviewPage=index+1; }
  else if(action==="delete") {
    if(previewPageLayout.length===1) { toast("O documento precisa manter pelo menos uma página."); return; }
    if(!window.confirm("Excluir a página "+(index+1)+" da composição do PDF?")) return;
    previewPageLayout.splice(index,1); selectedPreviewPage=Math.min(index,previewPageLayout.length-1);
  } else if(action==="blank") { previewPageLayout.splice(index+1,0,{blank:true,key:pageKey()}); selectedPreviewPage=index+1; }
  renderVisualPageList(); await renderSelectedVisualPage(); await saveVisualPageLayout();
}

function showAnalysis(data, filename = "Texto importado", encoding = "", projectId = activeProjectId) {
  if (!data) return;
  $("#analysisContent").innerHTML =
    '<p class="analysis-filename">' + escapeHtml(filename) + (encoding ? " · " + escapeHtml(encoding) : "") + '</p>' +
    '<div class="analysis-stats"><div><strong>' + Number(data.words || 0).toLocaleString("pt-BR") + '</strong><span>Palavras</span></div>' +
    '<div><strong>' + Number(data.characters || 0).toLocaleString("pt-BR") + '</strong><span>Caracteres</span></div>' +
    '<div><strong>' + Number(data.paragraphs || 0).toLocaleString("pt-BR") + '</strong><span>Parágrafos</span></div></div>' +
    '<div class="analysis-note"><strong>Identificação manual da estrutura</strong><p>' + escapeHtml(data.notice || "Cadastre manualmente os capítulos e as demais seções do livro.") + '</p></div>' +
    '<p class="field-hint">' + Number(data.section_count || 0) + ' seções cadastradas manualmente · ' + Number(data.chapters || 0) + ' capítulos.</p>' +
    '<div class="analysis-structure-action"><button type="button" class="primary" id="openStructureReview" data-project="' + Number(projectId || 0) + '">Abrir estrutura manual</button></div>';
  analysisDialog.showModal();
}

const structureKinds = {chapter:"Capítulo",part:"Parte",introduction:"Introdução",preface:"Prefácio",afterword:"Posfácio",dedication:"Dedicatória",epigraph:"Epígrafe",summary:"Sumário"};
function renderStructureList() {
  const list = $("#structureList");
  if (!activeStructure.length) {
    list.innerHTML = '<div class="empty">Nenhuma seção cadastrada. Adicione capítulos e outras divisões manualmente abaixo.</div>';
    return;
  }
  list.innerHTML = activeStructure.map((item,index) => {
    
    
    
    const options = Object.entries(structureKinds).map(([value,name]) =>
      '<option value="' + value + '"' + (item.kind === value ? " selected" : "") + '>' + name + '</option>'
    ).join("");
    return '<article class="structure-row" data-index="' + index + '">' +
      '<div class="structure-row-head"><span>ITEM ' + (index + 1) + '</span><span>CADASTRO MANUAL</span><button type="button" class="danger-link" data-remove-section="' + index + '">Remover</button></div>' +
      '<div class="structure-row-fields"><label>Título<input data-field="title" maxlength="240" value="' + escapeHtml(item.title) + '"></label>' +
      '<label>Tipo<select data-field="kind">' + options + '</select></label>' +
      '<label>Posição (caracteres)<input data-field="start_offset" type="number" min="0" max="' + structureCharacterCount + '" value="' + Number(item.start_offset || 0) + '"></label></div>' +
      '<p class="field-hint">' + ("Seção cadastrada manualmente") + '</p></article>';
  }).join("");
}
async function openStructureEditor(projectId) {
  if (!projectId) return;
  try {
    const [data, content] = await Promise.all([
      api("/api/projects/" + projectId + "/structure"),
      api("/api/projects/" + projectId + "/content")
    ]);
    activeProjectId = projectId;
    originalWorkingText = content.text || "";
    $("#structureText").value = originalWorkingText;
    $("#workingTextStatus").textContent = content.is_edited ? "Cópia de trabalho editada · original preservado" : "Texto original importado · ainda sem alterações";
    $("#workingTextCount").textContent = Number(content.characters || 0).toLocaleString("pt-BR") + " caracteres";
    activeStructure = (data.sections || []).map(item => ({...item}));
    structureCharacterCount = Number(data.characters || 0);
    updateStructureSummary();
    renderStructureList();
    structureDialog.showModal();
  } catch (error) { toast(error.message); }
}
function updateStructureSummary() {
  $("#structureSummary").innerHTML = '<strong>' + activeStructure.length + '</strong> seções cadastradas manualmente · ' + activeStructure.filter(item => item.kind === "chapter").length + ' capítulos.';
}
function collectStructureRows() {
  return Array.from($("#structureList").querySelectorAll(".structure-row")).map(row => {
    const original = activeStructure[Number(row.dataset.index)] || {};
    return {
      title:row.querySelector('[data-field="title"]').value.trim(),
      kind:row.querySelector('[data-field="kind"]').value,
      start_offset:Number(row.querySelector('[data-field="start_offset"]').value),
      end_offset:Number(original.end_offset || 0),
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


async function saveWorkingText() {
  if (!activeProjectId) return;
  const text = $("#structureText").value;
  if (text === originalWorkingText) {
    toast("Nenhuma alteração no texto para salvar.");
    return;
  }
  if (!window.confirm("Salvar o texto editado? O TXT original será preservado, mas o mapa estrutural atual será limpo porque suas posições podem mudar.")) return;
  const button = $("#saveWorkingText");
  button.disabled = true;
  try {
    const result = await api("/api/projects/" + activeProjectId + "/content", {
      method:"PUT",
      headers:{"Content-Type":"application/json"},
      body:JSON.stringify({text})
    });
    originalWorkingText = text;
    activeStructure = [];
    structureCharacterCount = Number(result.characters || 0);
    renderStructureList();
    updateStructureSummary();
    $("#workingTextStatus").textContent = "Cópia de trabalho salva · TXT original preservado";
    $("#workingTextCount").textContent = structureCharacterCount.toLocaleString("pt-BR") + " caracteres";
    await loadProjects();
    toast("Texto de trabalho salvo. O original continua intacto.");
  } catch (error) {
    toast(error.message);
  } finally {
    button.disabled = false;
  }
}
function registerSelectedLine() {
  const editor = $("#structureText");
  if (editor.value !== originalWorkingText) {
    toast("Salve o texto de trabalho antes de cadastrar seções. As posições precisam corresponder ao conteúdo salvo.");
    return;
  }
  const cursor = editor.selectionStart;
  const lineStart = editor.value.lastIndexOf("\n", cursor - 1) + 1;
  const lineEndIndex = editor.value.indexOf("\n", cursor);
  const lineEnd = lineEndIndex === -1 ? editor.value.length : lineEndIndex;
  const title = editor.value.slice(lineStart, lineEnd).trim();
  if (!title) {
    toast("Selecione ou posicione o cursor em uma linha com texto.");
    return;
  }
  $("#newSectionTitle").value = title.slice(0, 240);
  $("#newSectionPosition").value = lineStart;
  $("#newSectionKind").focus();
  toast("Linha selecionada. Escolha o tipo e clique em Adicionar à estrutura.");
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
$("#insertBlankPage").addEventListener("click", () => changeVisualPage("blank", selectedPreviewPage));
$("#pageThumbnailList").addEventListener("click", async event => {
  const action=event.target.closest("[data-page-action]");
  if(action) { await changeVisualPage(action.dataset.pageAction,Number(action.dataset.index)); return; }
  const select=event.target.closest("[data-select-page]");
  if(select) { selectedPreviewPage=Number(select.dataset.selectPage); renderVisualPageList(); await renderSelectedVisualPage(); }
});
$("#pageThumbnailList").addEventListener("dragstart", event => {
  const card=event.target.closest("[data-drag-index]");
  if(!card) return;
  event.dataTransfer.setData("text/plain",card.dataset.dragIndex);
  event.dataTransfer.effectAllowed="move";
});
$("#pageThumbnailList").addEventListener("dragover", event => {
  if(event.target.closest("[data-drag-index]")) { event.preventDefault(); event.dataTransfer.dropEffect="move"; }
});
$("#pageThumbnailList").addEventListener("drop", async event => {
  const target=event.target.closest("[data-drag-index]");
  if(!target) return;
  event.preventDefault();
  const from=Number(event.dataTransfer.getData("text/plain"));
  const to=Number(target.dataset.dragIndex);
  if(!Number.isInteger(from)||from===to||from<0||to<0) return;
  const [moved]=previewPageLayout.splice(from,1);
  previewPageLayout.splice(to,0,moved);
  selectedPreviewPage=to;
  renderVisualPageList(); await renderSelectedVisualPage(); await saveVisualPageLayout();
});
$("#pageProperties").addEventListener("click", async event => {
  if(event.target.closest("#propertyDuplicatePage")) await changeVisualPage("duplicate",selectedPreviewPage);
  if(event.target.closest("#propertyInsertBlank")) await changeVisualPage("blank",selectedPreviewPage);
  if(event.target.closest("#propertyDeletePage")) await changeVisualPage("delete",selectedPreviewPage);
});
$("#editBookText").addEventListener("click", async () => { previewDialog.close(); await openStructureEditor(activeProjectId); });
$("#backToMetadata").addEventListener("click", () => { previewDialog.close(); metadataDialog.showModal(); });
$("#closeAnalysis").addEventListener("click", () => analysisDialog.close());
$("#closeAnalysisAction").addEventListener("click", () => analysisDialog.close());

$("#closeStructure").addEventListener("click", () => structureDialog.close());
$("#cancelStructure").addEventListener("click", () => structureDialog.close());
$("#saveStructure").addEventListener("click", saveStructure);
$("#saveWorkingText").addEventListener("click", saveWorkingText);
$("#registerSelectedLine").addEventListener("click", registerSelectedLine);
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
    origin:"manual",confirmed:true,line_number:0
  });
  activeStructure.sort((a,b) => Number(a.start_offset) - Number(b.start_offset));
  $("#newSectionTitle").value = "";
  $("#newSectionPosition").value = "";
  renderStructureList();
  updateStructureSummary();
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