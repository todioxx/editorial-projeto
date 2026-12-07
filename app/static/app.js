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
let pageTextElements = [];
let selectedTextBlock = null;
let inlineEditingBlock = null;
let textBoxResizeState = null;
let selectedPageDimensions = null;
const PDF_POINTS_PER_MM = 72 / 25.4;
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
      await loadProjects();
      const importMessage = data.fee_imported
        ? "TXT FEE importado · " + Number(data.structure_count || 0) + " marcações estruturais reconhecidas."
        : "TXT importado · " + data.characters.toLocaleString("pt-BR") + " caracteres.";
      toast(importMessage);
      if (data.structure_warnings?.length) {
        window.alert("Avisos da estrutura FEE:\n\n" + data.structure_warnings.join("\n"));
      }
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
    const noteSummary = data.notes
      ? data.notes.count + " notas identificadas · " + data.notes.calls + " chamadas."
      : "";
    const noteWarnings = (data.notes && data.notes.warnings) || [];
    $("#previewStatus").textContent =
      "Passe o mouse sobre um texto e clique para editá-lo diretamente na folha. Use o painel lateral para ajustar a aparência." +
      (noteSummary ? " " + noteSummary : "") +
      (noteWarnings.length ? " Atenção: " + noteWarnings.join(" ") : "");
    metadataDialog.close(); previewDialog.showModal();
    await loadVisualPageEditor();
  } catch (error) { toast(error.message); }
  finally { button.disabled = false; button.textContent = "Gerar prévia"; }
}
function pageKey() { return "p-" + Date.now().toString(36) + "-" + Math.random().toString(36).slice(2, 8); }
async function loadVisualPageEditor() {
  try {
    const result = await api("/api/projects/" + activeProjectId + "/pages");
    previewPageLayout = (result.pages || []).map(item => ({...item, key:pageKey()}));
    selectedPreviewPage = Math.min(selectedPreviewPage, previewPageLayout.length - 1);
    renderVisualPageList();
    await renderSelectedVisualPage();
  } catch (error) {
    toast(error.message);
    $("#selectedPageCanvas").innerHTML = "<p>Não foi possível carregar as páginas.</p>";
  }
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
  if (page.blank) {
    canvas.width=180; canvas.height=255;
    ctx.fillStyle="#fff"; ctx.fillRect(0,0,180,255);
    return;
  }
  await new Promise(resolve => {
    const image = new Image();
    image.onload = () => {
      canvas.width = image.naturalWidth;
      canvas.height = image.naturalHeight;
      canvas.style.width = image.naturalWidth + "px";
      canvas.style.height = image.naturalHeight + "px";
      ctx.drawImage(image, 0, 0);
      resolve();
    };
    image.onerror = () => {
      canvas.width=180; canvas.height=255;
      ctx.fillStyle="#fff"; ctx.fillRect(0,0,180,255);
      resolve();
    };
    image.src = "/api/projects/" + activeProjectId + "/pages/" + page.source +
      "/preview?scale=" + encodeURIComponent(scale) + "&t=" + Date.now();
  });
}
async function renderSelectedVisualPage() {
  const page=previewPageLayout[selectedPreviewPage]; if(!page) return;
  selectedTextBlock = null;
  inlineEditingBlock = null;
  pageTextElements = [];
  selectedPageDimensions = null;
  $("#selectedPageLabel").textContent="Página "+(selectedPreviewPage+1)+" de "+previewPageLayout.length;
  if (page.blank) {
    $("#selectedPageCanvas").innerHTML='<canvas id="selected-page-render"></canvas>';
    await renderPageCanvas(page,$("#selected-page-render"),1.05);
    renderPageProperties();
    return;
  }
  $("#selectedPageCanvas").innerHTML='<div class="page-edit-surface" id="pageEditSurface"><canvas id="selected-page-render"></canvas><div class="page-text-overlays" id="pageTextOverlays"></div></div>';
  await renderPageCanvas(page,$("#selected-page-render"),1.05);
  try {
    const result = await api("/api/projects/"+activeProjectId+"/pages/"+page.source+"/elements");
    pageTextElements = result.elements || [];
    selectedPageDimensions = {width:result.width,height:result.height};
    renderPageTextOverlays();
  } catch(error) {
    toast(error.message);
  }
  renderPageProperties();
}
function renderPageTextOverlays() {
  const surface=$("#pageEditSurface"), canvas=$("#selected-page-render"), layer=$("#pageTextOverlays");
  if(!surface||!canvas||!layer||!selectedPageDimensions) return;
  const scale=canvas.getBoundingClientRect().width/selectedPageDimensions.width;
  surface.style.width=canvas.getBoundingClientRect().width+"px";
  surface.style.height=canvas.getBoundingClientRect().height+"px";
  layer.innerHTML="";
  pageTextElements.forEach(element=>{
    const [x0,y0,x1,y1]=element.bbox;
    const left=x0*scale, top=y0*scale, width=Math.max(5,(x1-x0)*scale), height=Math.max(8,(y1-y0)*scale);
    if(inlineEditingBlock===element.block_index){
      const wrapper=document.createElement("div");
      wrapper.className="inline-text-editor";
      wrapper.style.left=left+"px"; wrapper.style.top=top+"px";
      wrapper.style.width=width+"px"; wrapper.style.minHeight=height+"px";
      const editor=document.createElement("div");
      editor.className="inline-text-input";
      editor.contentEditable="true";
      editor.setAttribute("role","textbox");
      editor.setAttribute("aria-multiline","true");
      editor.setAttribute("aria-label","Editar texto diretamente na página");
      editor.spellcheck=true;
      editor.textContent=element.text;
      editor.style.fontSize=(Number(element.font_size||11)*scale)+"px";
      editor.style.color=element.color||"#24211d";
      editor.style.textAlign=element.align||"left";
      editor.style.fontFamily=element.font==="helv"?"Arial, sans-serif":element.font==="cour"?"Courier New, monospace":"Georgia, 'Times New Roman', serif";
      editor.style.minHeight=Math.max(8,height)+"px";
      editor.style.height=Math.max(8,height)+"px";
      wrapper.appendChild(editor);
      const resizeHandles=document.createElement("div");
      resizeHandles.className="text-box-resize-handles";
      resizeHandles.innerHTML='<button type="button" class="resize-handle resize-right" data-resize-edge="right" aria-label="Alterar largura"></button><button type="button" class="resize-handle resize-bottom" data-resize-edge="bottom" aria-label="Alterar altura"></button><button type="button" class="resize-handle resize-corner" data-resize-edge="corner" aria-label="Alterar largura e altura"></button>';
      wrapper.appendChild(resizeHandles);
      const tools=document.createElement("div");
      tools.className="inline-text-tools";
      tools.innerHTML='<button type="button" data-inline-save>Salvar</button><button type="button" data-inline-cancel>Cancelar</button>';
      wrapper.appendChild(tools);
      layer.appendChild(wrapper);
      requestAnimationFrame(()=>{editor.focus(); const range=document.createRange();range.selectNodeContents(editor);range.collapse(false);const selection=window.getSelection();selection.removeAllRanges();selection.addRange(range);});
      return;
    }
    const box=document.createElement("button");
    box.type="button";
    box.className="page-text-hitbox"+(selectedTextBlock===element.block_index?" selected":"");
    box.style.left=left+"px"; box.style.top=top+"px";
    box.style.width=width+"px"; box.style.height=height+"px";
    box.dataset.textBlock=element.block_index;
    box.title="Clique para editar diretamente: "+element.text.slice(0,100);
    box.setAttribute("aria-label","Editar texto: "+element.text.slice(0,100));
    layer.appendChild(box);
  });
}
function renderPageProperties() {
  const page=previewPageLayout[selectedPreviewPage]; if(!page) return;
  const selected=pageTextElements.find(item=>item.block_index===selectedTextBlock);
  let editor='<p class="field-hint">Passe o mouse sobre o texto na folha e clique para editar diretamente. As opções de aparência ficam aqui.</p>';
  if(selected) {
    editor='<div class="element-editor"><div class="element-editor-heading">APARÊNCIA DO TEXTO</div>'+
      '<div class="element-property-grid"><label>Tamanho (pt)<input id="elementFontSize" type="number" min="5" max="48" step="0.5" value="'+Number(selected.font_size)+'"></label>'+
      '<label>Cor<input id="elementColor" type="color" value="'+escapeHtml(selected.color)+'"></label></div>'+
      '<div class="element-editor-heading">POSIÇÃO E DIMENSÕES · MM</div>'+
      '<div class="element-property-grid"><label>X<input id="elementX" type="number" step="0.5" value="'+(selected.bbox[0]/PDF_POINTS_PER_MM).toFixed(1)+'"></label>'+
      '<label>Y<input id="elementY" type="number" step="0.5" value="'+(selected.bbox[1]/PDF_POINTS_PER_MM).toFixed(1)+'"></label>'+
      '<label>Largura<input id="elementWidth" type="number" min="5" step="0.5" value="'+((selected.bbox[2]-selected.bbox[0])/PDF_POINTS_PER_MM).toFixed(1)+'"></label>'+
      '<label>Altura<input id="elementHeight" type="number" min="3" step="0.5" value="'+((selected.bbox[3]-selected.bbox[1])/PDF_POINTS_PER_MM).toFixed(1)+'"></label></div>'+
      '<label>Família tipográfica<select id="elementFont"><option value="tiro" '+(selected.font==="tiro"?"selected":"")+'>Serifada</option><option value="helv" '+(selected.font==="helv"?"selected":"")+'>Sem serifa</option><option value="cour" '+(selected.font==="cour"?"selected":"")+'>Monoespaçada</option></select></label>'+
      '<label>Alinhamento<select id="elementAlign"><option value="left" '+(selected.align==="left"?"selected":"")+'>Esquerda</option><option value="center" '+(selected.align==="center"?"selected":"")+'>Centralizado</option><option value="right" '+(selected.align==="right"?"selected":"")+'>Direita</option></select></label>'+
      '<button type="button" class="primary" id="saveTextElement">Aplicar aparência</button>'+
      '<p class="field-hint">Para mudar as palavras, clique diretamente no texto da página. A caixa aumenta automaticamente quando o texto precisa de mais espaço. Os blocos abaixo são reposicionados para evitar sobreposição.</p></div>';
  }
  $("#pageProperties").innerHTML='<div class="page-property-number">PÁGINA '+(selectedPreviewPage+1)+'</div><p>'+(page.blank?"Página manual em branco.":"Página original "+(page.source+1)+" da composição.")+'</p>'+editor+
    '<div class="page-actions-divider"></div><button type="button" class="secondary" id="propertyDuplicatePage">Duplicar página</button><button type="button" class="secondary" id="propertyInsertBlank">Inserir página em branco depois</button><button type="button" class="danger-button" id="propertyDeletePage">Excluir página</button>';
}
async function saveSelectedTextElement(textOverride = null) {
  const selected=pageTextElements.find(item=>item.block_index===selectedTextBlock);
  const page=previewPageLayout[selectedPreviewPage];
  if(!selected||!page||page.blank) return;
  const read=(selector,fallback)=>$(selector)?.value ?? fallback;
  const x=Number(read("#elementX",(selected.bbox[0]/PDF_POINTS_PER_MM).toFixed(1)));
  const y=Number(read("#elementY",(selected.bbox[1]/PDF_POINTS_PER_MM).toFixed(1)));
  const width=Number(read("#elementWidth",((selected.bbox[2]-selected.bbox[0])/PDF_POINTS_PER_MM).toFixed(1)));
  const height=Number(read("#elementHeight",((selected.bbox[3]-selected.bbox[1])/PDF_POINTS_PER_MM).toFixed(1)));
  const payload={block_index:selected.block_index,text:textOverride===null?selected.text:textOverride,
    font_size:Number(read("#elementFontSize",selected.font_size)),font:read("#elementFont",selected.font),
    color:read("#elementColor",selected.color),align:read("#elementAlign",selected.align),
    bbox:[x,y,x+width,y+height].map(value=>value*PDF_POINTS_PER_MM)};
  try {
    await api("/api/projects/"+activeProjectId+"/pages/"+page.source+"/elements",{
      method:"PUT",headers:{"Content-Type":"application/json"},body:JSON.stringify({elements:[payload]})
    });
    inlineEditingBlock=null;
    $("#previewStatus").textContent="Texto e aparência salvos diretamente na página.";
    const savedBlockIndex=selectedTextBlock;
    await renderSelectedVisualPage();
    selectedTextBlock=savedBlockIndex;
    renderPageTextOverlays();
    renderPageProperties();
    $("#downloadPdf").href="/api/projects/"+activeProjectId+"/pdf?download=1&t="+Date.now();
    toast("Texto atualizado na folha.");
  } catch(error) {
    toast(error.message);
    throw error;
  }
}
function cancelInlineTextEdit() {
  inlineEditingBlock=null;
  renderPageTextOverlays();
}
async function saveInlineTextEdit() {
  const editor=$("#pageTextOverlays .inline-text-input");
  if(!editor) return;
  const text=editor.innerText.replace(/\r/g,"").replace(/\n+$/,"");
  if(!text.trim()) { toast("O texto não pode ficar vazio. Use o painel de propriedades para aplicar um conteúdo."); return; }
  const saveButton=$("#pageTextOverlays [data-inline-save]");
  if(saveButton) { saveButton.disabled=true; saveButton.textContent="Salvando..."; }
  try { await saveSelectedTextElement(text); }
  catch(error) { if(saveButton) { saveButton.disabled=false; saveButton.textContent="Salvar"; } }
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
    '<div class="analysis-note"><strong>Estrutura editorial</strong><p>' + escapeHtml(data.notice || "Confira o mapa estrutural do livro.") + '</p></div>' +
    '<p class="field-hint">' + Number(data.section_count || 0) + ' divisões no mapa · ' + Number(data.chapters || 0) + ' capítulos · ' + Number(data.fee_sections || 0) + ' importadas pelo FEE.</p>' +
    '<div class="analysis-structure-action"><button type="button" class="primary" id="openStructureReview" data-project="' + Number(projectId || 0) + '">Abrir estrutura manual</button></div>';
  analysisDialog.showModal();
}

const structureKinds = {part:"Parte",chapter:"Capítulo",section_1:"Subseção — nível 1",section_2:"Subseção — nível 2",section_3:"Subseção — nível 3",introduction:"Introdução",preface:"Prefácio",afterword:"Posfácio",dedication:"Dedicatória",epigraph:"Epígrafe",summary:"Sumário"};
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
      '<div class="structure-row-head"><span>ITEM ' + (index + 1) + '</span><span>' + (item.origin === "fee" ? "IMPORTADO DO FEE" : "CADASTRO MANUAL") + '</span><button type="button" class="danger-link" data-remove-section="' + index + '">Remover</button></div>' +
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
  const imported = activeStructure.filter(item => item.origin === "fee").length;
  const chapters = activeStructure.filter(item => item.kind === "chapter").length;
  $("#structureSummary").innerHTML = '<strong>' + activeStructure.length + '</strong> divisões estruturais · ' + chapters + ' capítulos · ' + imported + ' importadas pelo FEE.';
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
function updateResizeFields(element) {
  const values={
    "#elementX":(element.bbox[0]/PDF_POINTS_PER_MM).toFixed(1),
    "#elementY":(element.bbox[1]/PDF_POINTS_PER_MM).toFixed(1),
    "#elementWidth":((element.bbox[2]-element.bbox[0])/PDF_POINTS_PER_MM).toFixed(1),
    "#elementHeight":((element.bbox[3]-element.bbox[1])/PDF_POINTS_PER_MM).toFixed(1)
  };
  Object.entries(values).forEach(([selector,value])=>{if($(selector)) $(selector).value=value;});
}
$("#selectedPageCanvas").addEventListener("pointerdown", event => {
  const handle=event.target.closest("[data-resize-edge]");
  if(!handle||inlineEditingBlock===null||!selectedPageDimensions) return;
  const element=pageTextElements.find(item=>item.block_index===selectedTextBlock);
  if(!element) return;
  event.preventDefault();
  const scale=$("#selected-page-render").getBoundingClientRect().width/selectedPageDimensions.width;
  textBoxResizeState={pointerId:event.pointerId,edge:handle.dataset.resizeEdge,startX:event.clientX,startY:event.clientY,
    startBBox:[...element.bbox],scale,element};
});
window.addEventListener("pointermove", event => {
  if(!textBoxResizeState||event.pointerId!==textBoxResizeState.pointerId) return;
  const state=textBoxResizeState, dx=(event.clientX-state.startX)/state.scale, dy=(event.clientY-state.startY)/state.scale;
  const bbox=[...state.startBBox];
  if(state.edge==="right"||state.edge==="corner") bbox[2]=Math.max(bbox[0]+18,state.startBBox[2]+dx);
  if(state.edge==="bottom"||state.edge==="corner") bbox[3]=Math.max(bbox[1]+10,state.startBBox[3]+dy);
  bbox[2]=Math.min(selectedPageDimensions.width,bbox[2]);
  bbox[3]=Math.min(selectedPageDimensions.height,bbox[3]);
  state.element.bbox=bbox;
  const wrapper=$("#pageTextOverlays .inline-text-editor"), editor=$("#pageTextOverlays .inline-text-input");
  if(wrapper&&editor){
    wrapper.style.width=((bbox[2]-bbox[0])*state.scale)+"px";
    editor.style.height=Math.max(8,(bbox[3]-bbox[1])*state.scale)+"px";
    editor.style.minHeight=editor.style.height;
  }
  updateResizeFields(state.element);
});
window.addEventListener("pointerup", event => {
  if(textBoxResizeState&&event.pointerId===textBoxResizeState.pointerId){
    textBoxResizeState=null;
    const editor=$("#pageTextOverlays .inline-text-input");
    if(editor) editor.focus();
  }
});
$("#selectedPageCanvas").addEventListener("click", async event => {
  if(event.target.closest("[data-inline-save]")) { event.preventDefault(); await saveInlineTextEdit(); return; }
  if(event.target.closest("[data-inline-cancel]")) { event.preventDefault(); cancelInlineTextEdit(); return; }
  if(event.target.closest(".inline-text-input")) return;
  const hitbox=event.target.closest("[data-text-block]");
  if(!hitbox) return;
  selectedTextBlock=Number(hitbox.dataset.textBlock);
  inlineEditingBlock=selectedTextBlock;
  renderPageTextOverlays();
  renderPageProperties();
});
$("#selectedPageCanvas").addEventListener("keydown", async event => {
  if(!event.target.closest(".inline-text-input")) return;
  if(event.key==="Escape") { event.preventDefault(); cancelInlineTextEdit(); }
  if(event.key==="Enter"&&(event.ctrlKey||event.metaKey)) { event.preventDefault(); await saveInlineTextEdit(); }
});
$("#pageProperties").addEventListener("click", async event => {
  if(event.target.closest("#saveTextElement")) await saveSelectedTextElement();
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
window.loadEditorialProjects = loadProjects;
