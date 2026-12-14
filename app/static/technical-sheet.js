(() => {
  const dialog = document.querySelector("#technicalSheetDialog");
  if (!dialog) return;
  const $ = (s) => dialog.querySelector(s);
  const fieldSets = {
    cover:[],
    presentation:[["titulo","Título do livro"],["subtitulo","Subtítulo"],["autor","Autor"],["organizacao","Organização feita por"],["credito_ilustracao","Ilustração da capa"],["editora","Editora"],["ano","Ano"]],
    technical:[
      ["titulo","Título"],["autor","Autor"],["titulo_original","Título original"],
      ["traducao","Publicação original"],["revisao","País de origem"],["capa","Gênero literário"],
      ["esta_edicao","Subgênero literário"],["genero_literario","Esta edição"],["publico","Público"],
      ["registro","Registro"],["edicao","Edição"]
    ]
  };
  let fields=fieldSets.technical;
  const values = {};
  const typography = {label_font:"Times-Roman", value_font:"Times-Roman", label_letter_spacing:2, field_styles:{}};
  const pageDefinitions = [
    {id:"cover",name:"Capa"},
    {id:"presentation",name:"Folha de apresentação"},
    {id:"technical",name:"Folha de ficha técnica"}
  ];
  const pageStates = Object.fromEntries(pageDefinitions.map(page=>[page.id,{values:{},images:[],typography:{label_font:"Times-Roman",value_font:"Times-Roman",label_letter_spacing:2,field_styles:{}},centered:page.id==="technical",guides:true,enabled:true,coverImage:""}]));
  const manualKeys = ['genero_literario', 'registro', 'edicao'];
  let manualDefaults = {};
  let defaultsReady = fetch('/api/technical-sheet/defaults')
    .then(response => response.ok ? response.json() : Promise.reject())
    .then(data => {
      if (data.defaults && typeof data.defaults === 'object') manualDefaults = data.defaults;
      Object.assign(pageStates.technical.values, manualDefaults);
    })
    .catch(() => {});

  let currentPage="technical";
  const stage = $("#sheetStage");
  let images = [];
  let active = null;
  let drag = null;
  const esc = (s) => String(s || "").replace(/[&<>"]/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c]));
  function fieldStyle(key){const defaults=currentPage==="presentation"?({titulo:22,subtitulo:10,autor:11,organizacao:9,credito_ilustracao:9,editora:10,ano:10}):{};return {...{size:defaults[key]||10,bold:false,italic:key==="subtitulo",underline:false},...(typography.field_styles?.[key]||{})};}
  function applyFieldStyle(el,key){
    const st=fieldStyle(key);
    const selected=(currentPage==="presentation"&&key==="titulo")?typography.label_font:typography.value_font;
    const baseBold=/(Bold|SemiBold)/.test(selected);
    const baseItalic=/(Italic|Oblique)/.test(selected);
    el.style.fontSize=(Number(st.size)||10)+"px";
    el.style.fontWeight=(baseBold||st.bold)?"700":"400";
    el.style.fontStyle=(baseItalic||st.italic)?"italic":"normal";
    el.style.textDecoration=st.underline?"underline":"none";
  }
  function renderFields() {
    if(currentPage==="cover"){stage.querySelector("#fieldLayer").innerHTML="";return;}
    if(currentPage==="presentation"){
      const title=esc(values.titulo||""),subtitle=esc(values.subtitulo||"Edição anotada, com prefácio e posfácio"),author=esc(values.autor||"");
      const organization=esc(values.organizacao||""),credit=esc(values.credito_ilustracao||"");
      const publisher=esc(values.editora||""),year=esc(values.ano||"");
      stage.querySelector("#fieldLayer").innerHTML =
        
        '<text class="presentation-title" data-style-key="titulo" x="210" y="168" text-anchor="middle">'+title+'</text>'+
        '<text class="presentation-subtitle" data-style-key="subtitulo" x="210" y="202" text-anchor="middle">'+subtitle+'</text>'+
        '<text class="presentation-author" data-style-key="autor" x="210" y="235" text-anchor="middle">'+author+'</text>'+
        '<text class="presentation-credit" data-style-key="organizacao" x="210" y="340" text-anchor="middle">'+organization+'</text>'+
        '<text class="presentation-credit" data-style-key="credito_ilustracao" x="210" y="362" text-anchor="middle">'+credit+'</text>'+
        '<text class="presentation-publisher" data-style-key="editora" x="210" y="465" text-anchor="middle">'+publisher+'</text>'+
        '<text class="presentation-year" data-style-key="ano" x="210" y="486" text-anchor="middle">'+year+'</text>';
      const titleFont=fontFamily(typography.label_font);
      const textFont=fontFamily(typography.value_font);
      stage.querySelectorAll(".presentation-title").forEach(el=>{el.style.fontFamily=titleFont;el.style.letterSpacing=typography.label_letter_spacing+"px";});
      stage.querySelectorAll(".presentation-subtitle,.presentation-author,.presentation-credit,.presentation-publisher,.presentation-year").forEach(el=>{el.style.fontFamily=textFont;});stage.querySelectorAll("[data-style-key]").forEach(el=>applyFieldStyle(el,el.dataset.styleKey));
      return;
    }
    const top=82,gap=42;let y=top;
    const chunks=fields.map(([key,label])=>{
      const value=values[key]||"";if(!value.trim())return "";
      const words=value.trim().split(/\\s+/);const lines=[];let line="";
      words.forEach(word=>{const next=(line+" "+word).trim();if(next.length>48&&line){lines.push(line);line=word;}else line=next;});
      if(line)lines.push(line);
      const st=fieldStyle(key),fontSize=Math.max(6,Math.min(30,Number(st.size)||10)),lineHeight=fontSize*1.25;
      const tspans=lines.map((part,i)=>'<tspan x="0" dy="'+(i===0?0:lineHeight)+'">'+esc(part)+'</tspan>').join("");
      const x=$("#toggleSheetCentered").checked?210:50,anchor=$("#toggleSheetCentered").checked?' text-anchor="middle"':"";
      const node='<g class="sheet-field" data-key="'+key+'" transform="translate('+x+" "+y+')"><text class="field-label"'+anchor+' y="0">'+esc(label.toUpperCase())+'</text><text class="field-value" data-style-key="'+key+'"'+anchor+' y="17">'+tspans+'</text></g>';
      y+=gap+Math.max(0,lines.length-1)*lineHeight;return node;
    }).join("");
    stage.querySelector("#fieldLayer").innerHTML=chunks;
    stage.querySelectorAll(".field-label").forEach(el=>{el.style.fontFamily=fontFamily(typography.label_font);el.style.fontWeight=typography.label_font==="EBGaramond-SemiBold"?"600":"400";el.style.fontStyle=typography.label_font==="EBGaramond-Italic"?"italic":"normal";el.style.letterSpacing=typography.label_letter_spacing+"px";});
    stage.querySelectorAll(".field-value").forEach(el=>{el.style.fontFamily=fontFamily(typography.value_font);applyFieldStyle(el,el.dataset.styleKey);});
  }
  function renderImages() {
    stage.querySelector("#imageLayer").innerHTML = images.map((im,i) =>
      '<g class="sheet-image '+(active===i?'active':'')+'" data-image="'+i+'" transform="translate('+im.x+' '+im.y+') rotate('+im.rotation+' '+(im.w/2)+' '+(im.h/2)+')"><image href="'+im.src+'" width="'+im.w+'" height="'+im.h+'" preserveAspectRatio="xMidYMid meet"/><rect class="image-outline" width="'+im.w+'" height="'+im.h+'"/><rect class="resize-handle" x="'+(im.w-9)+'" y="'+(im.h-9)+'" width="9" height="9"/></g>'
    ).join("");
  }
  function fontFamily(font){if(font.startsWith("EBGaramond-"))return "'EB Garamond',Georgia,serif";return ({ "Times-Roman":"Georgia,serif","Helvetica":"Arial,sans-serif","Courier":"monospace","Times-Bold":"Georgia,serif","Times-Italic":"Georgia,serif","Helvetica-Bold":"Arial,sans-serif","Helvetica-Oblique":"Arial,sans-serif","Courier-Bold":"monospace"})[font]||"Georgia,serif";}
  function render(){renderFields();renderImages();}
  function capturePage(){
    pageStates[currentPage]={values:{...values},images:images.map(item=>({...item})),coverImage:pageStates[currentPage].coverImage||"",typography:{...typography,field_styles:JSON.parse(JSON.stringify(typography.field_styles||{}))},centered:$("#toggleSheetCentered").checked,guides:$("#toggleSheetGuides").checked,enabled:pageStates[currentPage].enabled};
  }
  function restorePage(id){
    currentPage=id;fields=fieldSets[id]||fieldSets.technical;
    const state=pageStates[id];
    Object.keys(values).forEach(key=>delete values[key]);Object.assign(values,state.values||{});
    images=(state.images||[]).map(item=>({...item}));
    const cover=stage.querySelector("#coverBackground");
    cover.setAttribute("href",state.coverImage||"");
    cover.style.display=id==="cover"&&state.coverImage?"":"none";
    $("#addSheetImage").textContent=id==="cover"?"Escolher imagem de capa":"＋ Inserir imagem";
    $("#rotateSheetImage").disabled=id==="cover";$("#removeSheetImage").disabled=id==="cover";
    Object.keys(typography).forEach(key=>delete typography[key]);Object.assign(typography,{label_font:"Times-Roman",value_font:"Times-Roman",label_letter_spacing:2,field_styles:{}},state.typography||{});typography.field_styles=JSON.parse(JSON.stringify(state.typography?.field_styles||{}));
    $("#sheetLabelFont").value=typography.label_font;$("#sheetValueFont").value=typography.value_font;
    $("#sheetLetterSpacing").value=typography.label_letter_spacing;
    $("#sheetLetterSpacingValue").textContent=Number(typography.label_letter_spacing).toFixed(2).replace(/\.?0+$/,"")+" px";
    $("#toggleSheetCentered").checked=state.centered===true;$("#toggleSheetGuides").checked=state.guides!==false;
    stage.querySelector("#sheetStageTitle").textContent=({cover:"CAPA",presentation:"FOLHA DE APRESENTAÇÃO",technical:"FICHA TÉCNICA"})[id];stage.querySelector("#sheetStageTitle").style.display=(id==="cover"||id==="presentation")?"none":"";
    stage.querySelector("#sheetStageTitle").style.letterSpacing=typography.label_letter_spacing+"px";
    stage.querySelector("#sheetStageTitle").setAttribute("x",state.centered?"210":"50");
    stage.querySelector("#sheetStageTitle").setAttribute("text-anchor",state.centered?"middle":"start");
    stage.querySelector("#centerGuides").style.display=state.guides===false?"none":"";
    $("#sheetFields").innerHTML="";
    fields.forEach(([key,label])=>{
      const wrap=document.createElement("div");wrap.className="sheet-input sheet-field-editor";
      wrap.innerHTML='<span class="sheet-field-name">'+label+'</span><textarea rows="2" data-field="'+key+'" placeholder="'+label+'"></textarea><div class="field-format-controls"><label>Tamanho <input type="number" min="6" max="30" step="1" data-style-size="'+key+'"></label><label><input type="checkbox" data-style-bold="'+key+'"> Negrito</label><label><input type="checkbox" data-style-italic="'+key+'"> Itálico</label><label><input type="checkbox" data-style-underline="'+key+'"> Sublinhado</label></div>';
      $("#sheetFields").append(wrap);
      const input=wrap.querySelector("textarea");input.value=values[key]||"";
      input.addEventListener("input",e=>{values[key]=e.target.value;renderFields();});
      if (currentPage === 'technical' && manualKeys.includes(key)) {
        const actions = document.createElement('div');
        const status = document.createElement('small');
        status.setAttribute('role', 'status');
        const save = document.createElement('button');
        const clear = document.createElement('button');
        save.type = clear.type = 'button';
        save.className = clear.className = 'secondary-button';
        save.textContent = 'Salvar como padrão';
        clear.textContent = 'Limpar padrão';
        clear.disabled = !Object.hasOwn(manualDefaults, key);
        status.textContent = clear.disabled ? '' : 'Padrão salvo no banco local do programa.';
        const persist = async (next, successMessage) => {
          save.disabled = clear.disabled = true;
          try {
            const response = await fetch('/api/technical-sheet/defaults', {
              method: 'PUT', headers: {'Content-Type': 'application/json'},
              body: JSON.stringify({defaults: next})
            });
            const data = await response.json().catch(() => ({}));
            if (!response.ok) throw new Error(data.detail || 'Não foi possível salvar os padrões.');
            manualDefaults = data.defaults || next;
            clear.disabled = !Object.hasOwn(manualDefaults, key);
            status.textContent = successMessage;
          } catch (error) {
            status.textContent = error.message || 'Não foi possível salvar no banco local.';
          } finally {
            save.disabled = false;
          }
        };
        save.onclick = () => persist({...manualDefaults, [key]: input.value}, 'Padrão salvo no banco local do programa.');
        clear.onclick = () => {
          const next = {...manualDefaults};
          delete next[key];
          persist(next, 'Padrão removido do banco local. O texto atual foi mantido.');
        };
        actions.append(save, clear, status);
        wrap.append(actions);
      }
      if(!typography.field_styles)typography.field_styles={};
      const st=fieldStyle(key);
      wrap.querySelector('[data-style-size="'+key+'"]').value=st.size||10;
      wrap.querySelector('[data-style-bold="'+key+'"]').checked=!!st.bold;
      wrap.querySelector('[data-style-italic="'+key+'"]').checked=!!st.italic;
      wrap.querySelector('[data-style-underline="'+key+'"]').checked=!!st.underline;
      wrap.querySelectorAll("[data-style-size],[data-style-bold],[data-style-italic],[data-style-underline]").forEach(control=>{
        const prop=control.hasAttribute("data-style-size")?"size":control.hasAttribute("data-style-bold")?"bold":control.hasAttribute("data-style-italic")?"italic":"underline";
        control.addEventListener(prop==="size"?"input":"change",()=>{
          const current={...fieldStyle(key)};current[prop]=prop==="size"?Number(control.value):control.checked;
          typography.field_styles[key]=current;renderFields();
        });
      });
    });
    active=null;render();
    pageNav.querySelectorAll("[data-page]").forEach(button=>button.classList.toggle("active",button.dataset.page===id));
  }
  function switchPage(id){if(id===currentPage)return;capturePage();restorePage(id);}
  const pageNav=document.createElement("div");pageNav.className="sheet-page-navigation";
  pageNav.innerHTML=pageDefinitions.map(page=>'<button type="button" data-page="'+page.id+'">'+page.name+'</button>').join("");
  $("#sheetSettings").prepend(pageNav);
  const pageActivation=document.createElement("div");pageActivation.className="sheet-page-activation";
  pageActivation.innerHTML='<strong>Páginas no PDF</strong>'+pageDefinitions.map(page=>'<label><input type="checkbox" data-page-enabled="'+page.id+'" checked> '+page.name+'</label>').join("");
  $("#sheetSettings").prepend(pageActivation);
  pageNav.addEventListener("click",e=>{const button=e.target.closest("[data-page]");if(button)switchPage(button.dataset.page);});
  pageActivation.addEventListener("change",e=>{const id=e.target.dataset.pageEnabled;if(!id)return;pageStates[id].enabled=e.target.checked;});
  const fontOptions=[["Times-Roman","Serifada"],["Helvetica","Sem serifa"],["Courier","Monoespaçada"],["Times-Bold","Serifada negrito"],["Times-Italic","Serifada itálica"],["Helvetica-Bold","Sem serifa negrito"],["Helvetica-Oblique","Sem serifa itálica"],["Courier-Bold","Monoespaçada negrito"],["EBGaramond-Regular","EB Garamond Regular"],["EBGaramond-Italic","EB Garamond Italic"],["EBGaramond-SemiBold","EB Garamond SemiBold"]];
  const fontPanel=document.createElement("div");fontPanel.className="sheet-font-controls";fontPanel.innerHTML='<label>Fonte dos títulos dos campos<select id="sheetLabelFont"></select></label><label>Fonte dos textos preenchidos<select id="sheetValueFont"></select></label><label class="sheet-spacing-control">Espaçamento entre letras dos títulos <output id="sheetLetterSpacingValue">2 px</output><input id="sheetLetterSpacing" type="range" min="0" max="8" step="0.25" value="2"></label>';
  $("#sheetSettings").prepend(fontPanel);
  const templatePanel=document.createElement("section");
  templatePanel.className="sheet-template-panel";
  templatePanel.innerHTML='<h3>Meus modelos</h3><label class="sheet-template-label">Modelos salvos<select id="sheetTemplateList"><option value="">Selecione um modelo</option></select></label><label class="sheet-template-label">Nome do modelo<input id="sheetTemplateName" type="text" maxlength="80" placeholder="Ex.: Ficha clássica"></label><div class="sheet-template-actions"><button type="button" class="secondary-button template-load" id="loadSheetTemplate" disabled>Carregar modelo selecionado</button><button type="button" class="secondary-button" id="saveSheetTemplate">Salvar como novo</button><button type="button" class="secondary-button template-update" id="updateSheetTemplate" disabled>Atualizar selecionado</button><button type="button" class="secondary-button template-delete" id="deleteSheetTemplate" disabled>Excluir modelo</button></div><p class="sheet-template-hint" id="sheetTemplateStatus" role="status">Salve composições para reutilizá-las em outras fichas.</p>';
  $("#sheetSettings").prepend(templatePanel);
  const templateList=$("#sheetTemplateList");
  const templateName=$("#sheetTemplateName");
  const templateStatus=$("#sheetTemplateStatus");
  async function refreshTemplates(selectId=""){
    const response=await fetch("/api/technical-sheet/templates");
    if(!response.ok)throw new Error("Não foi possível carregar os modelos salvos.");
    const data=await response.json();
    templateList.innerHTML='<option value="">Selecione um modelo</option>';
    (data.templates||[]).forEach(item=>{const option=document.createElement("option");option.value=item.id;option.textContent=item.name;templateList.append(option);});
    templateList.value=selectId;
    const selected=Boolean(templateList.value);
    $("#loadSheetTemplate").disabled=!selected;
    $("#updateSheetTemplate").disabled=!selected;
    $("#deleteSheetTemplate").disabled=!selected;
    if(selected)templateName.value=templateList.selectedOptions[0].textContent;
  }
  async function saveTemplate(updateSelected=false){
    capturePage();
    const name=templateName.value.trim();
    if(!name){alert("Digite um nome para o modelo.");templateName.focus();return;}
    const id=updateSelected?templateList.value:"";
    if(updateSelected&&!id)return;
    const button=updateSelected?$("#updateSheetTemplate"):$("#saveSheetTemplate");
    button.disabled=true;
    try{
      const response=await fetch("/api/technical-sheet/templates",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({id:id||undefined,name,composition:{images,typography,guides:$("#toggleSheetGuides").checked,centered:$("#toggleSheetCentered").checked,pages:pageStates,currentPage}})});
      const data=await response.json().catch(()=>({}));
      if(!response.ok)throw new Error(data.detail||"Não foi possível salvar o modelo.");
      await refreshTemplates(data.id);
      templateStatus.textContent='Modelo "'+data.name+'" salvo. Os campos de texto não são armazenados.';
    }catch(error){alert(error.message);}
    finally{button.disabled=false;$("#updateSheetTemplate").disabled=!templateList.value;$("#deleteSheetTemplate").disabled=!templateList.value;}
  }
  $("#saveSheetTemplate").addEventListener("click",()=>saveTemplate(false));
  $("#updateSheetTemplate").addEventListener("click",()=>saveTemplate(true));
  $("#deleteSheetTemplate").addEventListener("click",async()=>{
    const id=templateList.value;if(!id)return;
    const name=templateList.selectedOptions[0]?.textContent||"este modelo";
    if(!confirm('Excluir o modelo "'+name+'"?'))return;
    try{
      const response=await fetch("/api/technical-sheet/templates/"+encodeURIComponent(id),{method:"DELETE"});
      const data=await response.json().catch(()=>({}));
      if(!response.ok)throw new Error(data.detail||"Não foi possível excluir o modelo.");
      await refreshTemplates();
      templateName.value="";
      templateStatus.textContent="Modelo excluído.";
    }catch(error){alert(error.message);}
  });
  templateList.addEventListener("change",()=>{
    const selected=Boolean(templateList.value);
    $("#loadSheetTemplate").disabled=!selected;
    $("#updateSheetTemplate").disabled=!selected;
    $("#deleteSheetTemplate").disabled=!selected;
    templateName.value=selected?templateList.selectedOptions[0].textContent:"";
  });
  $("#loadSheetTemplate").addEventListener("click",async()=>{
    const id=templateList.value;if(!id)return;
    try{
      const response=await fetch("/api/technical-sheet/templates/"+encodeURIComponent(id));
      const data=await response.json();
      if(!response.ok)throw new Error(data.detail||"Não foi possível abrir o modelo.");
      const composition=data.composition||{};
      if(composition.pages){Object.keys(pageStates).forEach(key=>delete pageStates[key]);Object.assign(pageStates,composition.pages);}
      images=Array.isArray(composition.images)?composition.images.map(item=>({...item})): [];
      Object.keys(typography).forEach(key=>delete typography[key]);
      Object.assign(typography,{label_font:"Times-Roman",value_font:"Times-Roman",label_letter_spacing:2},composition.typography||{});
      $("#sheetLabelFont").value=typography.label_font;
      $("#sheetValueFont").value=typography.value_font;
      $("#sheetLetterSpacing").value=typography.label_letter_spacing;
      $("#sheetLetterSpacingValue").textContent=Number(typography.label_letter_spacing).toFixed(2).replace(/\.?0+$/,"")+" px";
      $("#toggleSheetGuides").checked=composition.guides!==false;
      $("#toggleSheetCentered").checked=composition.centered===true;
      stage.querySelector("#sheetStageTitle")?.setAttribute("x",composition.centered===true?"210":"50");
      stage.querySelector("#sheetStageTitle")?.setAttribute("text-anchor",composition.centered===true?"middle":"start");stage.querySelector("#sheetStageTitle").style.display=(composition.currentPage==="presentation"||composition.currentPage==="cover")?"none":"";
      stage.querySelector("#centerGuides").style.display=$("#toggleSheetGuides").checked?"":"none";
      Object.keys(values).forEach(key=>{values[key]="";const input=$('[data-field="'+key+'"]');if(input)input.value="";});
      if(composition.pages){restorePage(composition.currentPage||"technical");}
      else {active=null;render();}
      pageActivation.querySelectorAll("[data-page-enabled]").forEach(input=>input.checked=pageStates[input.dataset.pageEnabled]?.enabled!==false);
      templateName.value=data.name||"";
      templateStatus.textContent='Modelo "'+templateName.value+'" carregado. Preencha os campos para esta ficha.';
    }catch(error){alert(error.message);}
  });
  $("#sheetLetterSpacing").addEventListener("input",e=>{typography.label_letter_spacing=Number(e.target.value);$("#sheetLetterSpacingValue").textContent=typography.label_letter_spacing.toFixed(2).replace(/\.?0+$/,"")+" px";stage.querySelector("#sheetStageTitle").style.letterSpacing=typography.label_letter_spacing+"px";renderFields();});
  fontOptions.forEach(([value,label])=>{fontPanel.querySelectorAll("select").forEach(select=>{const option=document.createElement("option");option.value=value;option.textContent=label;select.append(option);});});
  $("#sheetLabelFont").addEventListener("change",e=>{typography.label_font=e.target.value;renderFields();});
  $("#sheetValueFont").addEventListener("change",e=>{typography.value_font=e.target.value;renderFields();});
  // Os campos são montados por página em restorePage().
  document.querySelector("#openTechnicalSheet")?.addEventListener("click",async()=>{await defaultsReady;restorePage(currentPage);dialog.showModal();try{await refreshTemplates();}catch(error){templateStatus.textContent=error.message;}});
  dialog.querySelectorAll("[data-close-sheet], #closeTechnicalSheet").forEach(button=>button.addEventListener("click",()=>dialog.close()));
  $("#addSheetImage").addEventListener("click",()=>$("#sheetImageFile").click());
  $("#sheetImageFile").addEventListener("change",e=>{
    const file=e.target.files?.[0]; if(!file)return;
    if(!file.type.startsWith("image/")){alert("Escolha um arquivo de imagem.");return;}
    if(file.size>8*1024*1024){alert("A imagem deve ter até 8 MB.");return;}
    const reader=new FileReader(); reader.onload=()=>{
      if(currentPage==="cover"){pageStates.cover.coverImage=reader.result;stage.querySelector("#coverBackground").setAttribute("href",reader.result);stage.querySelector("#coverBackground").style.display="";}
      else{images.push({src:reader.result,x:235,y:450,w:125,h:105,rotation:0});active=images.length-1;renderImages();}
    }; reader.readAsDataURL(file); e.target.value="";
  });
  const centeredToggle=document.createElement("label");
  centeredToggle.className="sheet-guide-toggle";
  centeredToggle.innerHTML='<input id="toggleSheetCentered" type="checkbox"> Centralizar títulos e campos';
  $("#sheetSettings .sheet-toolbar").append(centeredToggle);
  $("#toggleSheetCentered").addEventListener("change",()=>{stage.querySelector("#sheetStageTitle")?.setAttribute("x",$("#toggleSheetCentered").checked?"210":"50");stage.querySelector("#sheetStageTitle")?.setAttribute("text-anchor",$("#toggleSheetCentered").checked?"middle":"start");renderFields();});
  $("#toggleSheetGuides").addEventListener("change",e=>stage.querySelector("#centerGuides").style.display=e.target.checked?"":"none");
  $("#removeSheetImage").addEventListener("click",()=>{if(active===null)return;images.splice(active,1);active=null;renderImages();});
  $("#rotateSheetImage").addEventListener("click",()=>{if(active===null)return;images[active].rotation=(images[active].rotation+90)%360;renderImages();});
  stage.addEventListener("pointerdown",e=>{
    const g=e.target.closest(".sheet-image"); if(!g)return;
    active=Number(g.dataset.image); const im=images[active]; const p=stage.createSVGPoint();p.x=e.clientX;p.y=e.clientY;
    const q=p.matrixTransform(stage.getScreenCTM().inverse());
    drag={index:active,resize:e.target.classList.contains("resize-handle"),x:q.x,y:q.y,ox:im.x,oy:im.y,ow:im.w,oh:im.h};
    stage.setPointerCapture(e.pointerId);renderImages();
  });
  stage.addEventListener("pointermove",e=>{
    if(!drag)return; const p=stage.createSVGPoint();p.x=e.clientX;p.y=e.clientY;const q=p.matrixTransform(stage.getScreenCTM().inverse());
    const im=images[drag.index]; const dx=q.x-drag.x,dy=q.y-drag.y;
    if(drag.resize){im.w=Math.max(1,drag.ow+dx);im.h=Math.max(1,drag.oh+dy);}
    else {im.x=drag.ox+dx;im.y=drag.oy+dy;}
    renderImages();
  });
  stage.addEventListener("pointerup",()=>drag=null);stage.addEventListener("pointercancel",()=>drag=null);
  $("#downloadSheetPdf").addEventListener("click",async()=>{
    capturePage();
    const payload={pages:pageDefinitions.filter(page=>pageStates[page.id].enabled).map(page=>{
      const state=pageStates[page.id];
      return {id:page.id,name:page.name,values:{...(state.values||{})},fields:{...(state.values||{})},images:(state.images||[]).map(item=>({...item})),typography:{...(state.typography||{}),field_styles:{...(state.typography?.field_styles||{})}},centered:state.centered===true,enabled:true,coverImage:state.coverImage||""};
    })};
    if(!payload.pages.length){alert("Ative pelo menos uma página para exportar o PDF.");return;}
    const button=$("#downloadSheetPdf");button.disabled=true;button.textContent="Gerando PDF…";
    try{
      const r=await fetch("/api/technical-sheet/export",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(payload)});
      if(!r.ok){
        const body=await r.text();
        let message="Falha ao gerar PDF (HTTP "+r.status+").";
        try{const data=JSON.parse(body);if(data.detail)message=data.detail;}catch{}
        throw new Error(message);
      }
      const blob=await r.blob();const url=URL.createObjectURL(blob);const a=document.createElement("a");a.href=url;a.download="documento-editorial-a5.pdf";a.click();URL.revokeObjectURL(url);
    }catch(err){alert(err.message);}finally{button.disabled=false;button.textContent="Exportar páginas ativas em PDF";}
  });
  const panel = document.createElement('details');
  panel.className = 'sheet-search';
  panel.innerHTML = '<summary>Buscar livro e preencher</summary>' +
    '<input type="search" maxlength="150" placeholder="Título, autor ou ISBN" aria-label="Título, autor ou ISBN">' +
    '<button type="button" class="secondary-button">Pesquisar</button>' +
    '<p role="status"></p><div class="matches"></div>';
  pageNav.after(panel);
  const query = panel.querySelector('input');
  const submit = panel.querySelector('button');
  const message = panel.querySelector('p');
  const matches = panel.querySelector('.matches');
  const labels = new Map([...fieldSets.presentation, ...fieldSets.technical]);
  for (const key of ['genero_literario', 'registro', 'edicao']) labels.delete(key);
  const bookFields = [
    ['titulo','Título'],['autor','Autor'],['editora','Editora'],['ano','Ano da edição'],
    ['titulo_original','Título original'],['traducao','Publicação original'],
    ['capa','Gênero literário'],['esta_edicao','Subgênero literário'],
    ['publico','Público-alvo'],['revisao','País de origem']
  ];
  function renderBook(row) {
    const card = document.createElement('details');
    const summary = document.createElement('summary');
    summary.textContent = [row.titulo,row.autor,row.editora,row.ano,row.source].filter(Boolean).join(' · ');
    card.append(summary);
    for (const [key,label] of bookFields) {
      const sources = row.sources?.[key] || (row[key] ? [{source:row.source,value:row[key]}] : []);
      if (!sources.length) continue;
      const group = document.createElement('div');
      const heading = document.createElement('strong');
      heading.textContent = label;
      group.append(heading);
      const seen = new Set();
      for (const item of sources) {
        const value = String(item.value || '').trim();
        if (!value || seen.has(value.toLocaleLowerCase())) continue;
        seen.add(value.toLocaleLowerCase());
        const line = document.createElement('label');
        const check = document.createElement('input');
        check.type = 'checkbox';
        check.checked = !row[key];
        check.dataset.field = key;
        check.dataset.value = value;
        line.append(check, ' ' + value + ' · ' + item.source);
        group.append(line);
      }
      card.append(group);
    }
    const lookup = document.createElement('button');
    lookup.type = 'button'; lookup.className = 'secondary-button';
    lookup.textContent = 'Buscar dados complementares';
    lookup.onclick = async () => {
      lookup.disabled = true; lookup.textContent = 'Consultando fontes…';
      try {
        const params = new URLSearchParams({title:row.titulo||'',author:row.autor||'',isbn:row.registro||''});
        const response = await fetch('/api/technical-sheet/enrich?' + params);
        if (!response.ok) throw new Error('Não foi possível consultar as fontes complementares.');
        const enriched = await response.json();
        for (const [key, items] of Object.entries(enriched.sources || {})) {
          row.sources ||= {};
          row.sources[key] = [...(row.sources[key] || []), ...items];
        }
        card.replaceWith(renderBook(row));
        message.textContent = 'Dados complementares carregados. Confira as fontes antes de aplicar.';
      } catch (error) { message.textContent = error.message; lookup.disabled=false; lookup.textContent='Buscar dados complementares'; }
    };
    card.append(lookup);
    const apply = document.createElement('button');
    apply.type = 'button'; apply.className='secondary-button';
    apply.textContent='Aplicar campos selecionados';
    apply.onclick=()=>{
      capturePage();let count=0;
      for(const check of card.querySelectorAll('input[data-field]:checked')){
        const key=check.dataset.field,value=check.dataset.value;
        for(const id of ['technical','presentation']){
          if(!(fieldSets[id]||[]).some(([field])=>field===key))continue;
          const target=pageStates[id].values;
          if(!String(target[key]||'').trim()){target[key]=value;count++;break;}
        }
      }
      restorePage(currentPage==='cover'?'technical':currentPage);
      message.textContent=count?count+' campos preenchidos. Confira as folhas.':'Nenhum campo vazio selecionado.';
      matches.replaceChildren();
    };
    card.append(apply); return card;
  }
  function renderEdition(row) {
    const merged={...row,sources:{}};
    for(const [key] of bookFields){
      const values=new Map();
      for(const candidate of row.alternatives||[row]){
        const value=String(candidate[key]||'').trim();
        if(!value)continue;
        const label=(candidate.sources?.[key]||[]).map(item=>item.source).join(', ')||candidate.source||'Fonte bibliográfica';
        if(!values.has(value))values.set(value,{source:label,value});
      }
      merged.sources[key]=[...values.values()];
    }
    return renderBook(merged);
  }
  submit.onclick = async () => {
    const q = query.value.trim();
    matches.replaceChildren();
    if (q.length < 2) { message.textContent = 'Informe pelo menos dois caracteres.'; return; }
    submit.disabled = query.disabled = true;
    message.textContent = 'Buscando edições…';
    try {
      const response = await fetch('/api/technical-sheet/search?q=' + encodeURIComponent(q));
      if (!response.ok) throw new Error();
      const {results, failed, sources} = await response.json();
      message.textContent = failed.length === sources ? 'Busca indisponível. ' + failed.join(' · ') :
        (results.length ? 'Escolha a edição e confira os dados por fonte.' : 'Nenhum resultado nas fontes consultadas. Tente o ISBN ou apenas o título.') +
        (failed.length ? ' Fontes indisponíveis: ' + failed.join(', ') : '');
      results.forEach(renderEdition);
    } catch {
      message.textContent = 'Não foi possível buscar. Confira a conexão e tente novamente.';
    } finally {
      query.disabled = submit.disabled = false;
    }
  };
  query.onkeydown = event => {
    if (event.key === 'Enter') { event.preventDefault(); submit.click(); }
  };
  query.oninput = () => { matches.replaceChildren(); message.textContent = ''; };
  restorePage(currentPage);
})();