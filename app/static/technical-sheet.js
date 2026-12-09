(() => {
  const dialog = document.querySelector("#technicalSheetDialog");
  if (!dialog) return;
  const $ = (s) => dialog.querySelector(s);
  const fields = [
    ["titulo","Título"],["autor","Autor"],["titulo_original","Título original"],
    ["traducao","Tradução"],["revisao","Revisão"],["capa","Capa"],
    ["esta_edicao","Esta edição"],["genero_literario","Gênero literário"],["publico","Público"],
    ["registro","Registro"],["edicao","Edição"]
  ];
  const values = {};
  const typography = {label_font:"Times-Roman", value_font:"Times-Roman", label_letter_spacing:2};
  const stage = $("#sheetStage");
  let images = [];
  let active = null;
  let drag = null;
  const esc = (s) => String(s || "").replace(/[&<>"]/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c]));
  function renderFields() {
    const top = 82, gap = 42;
    let y = top;
    const chunks = fields.map(([key,label]) => {
      const value = values[key] || "";
      if (!value.trim()) return "";
      const words = value.trim().split(/\s+/);
      const lines = []; let line = "";
      words.forEach(word => { const next = (line + " " + word).trim(); if (next.length > 48 && line) { lines.push(line); line = word; } else line = next; });
      if (line) lines.push(line);
      const tspans = lines.map((part,i) => '<tspan x="0" dy="'+(i===0?0:13)+'">'+esc(part)+'</tspan>').join("");
      const node = '<g class="sheet-field" data-key="'+key+'" transform="translate(50 '+y+')"><text class="field-label" y="0">'+esc(label.toUpperCase())+'</text><text class="field-value" y="17">'+tspans+'</text></g>';
      y += gap + Math.max(0, lines.length-1)*13;
      return node;
    }).join("");
    stage.querySelector("#fieldLayer").innerHTML = chunks;
    stage.querySelectorAll(".field-label").forEach(el=>{el.style.fontFamily=fontFamily(typography.label_font);el.style.fontWeight=typography.label_font==="EBGaramond-SemiBold"?"600":"400";el.style.fontStyle=typography.label_font==="EBGaramond-Italic"?"italic":"normal";el.style.letterSpacing=typography.label_letter_spacing+"px";});
    stage.querySelectorAll(".field-value").forEach(el=>{el.style.fontFamily=fontFamily(typography.value_font);el.style.fontWeight=typography.value_font==="EBGaramond-SemiBold"?"600":"400";el.style.fontStyle=typography.value_font==="EBGaramond-Italic"?"italic":"normal";});
  }
  function renderImages() {
    stage.querySelector("#imageLayer").innerHTML = images.map((im,i) =>
      '<g class="sheet-image '+(active===i?'active':'')+'" data-image="'+i+'" transform="translate('+im.x+' '+im.y+') rotate('+im.rotation+' '+(im.w/2)+' '+(im.h/2)+')"><image href="'+im.src+'" width="'+im.w+'" height="'+im.h+'" preserveAspectRatio="xMidYMid meet"/><rect class="image-outline" width="'+im.w+'" height="'+im.h+'"/><rect class="resize-handle" x="'+(im.w-9)+'" y="'+(im.h-9)+'" width="9" height="9"/></g>'
    ).join("");
  }
  function fontFamily(font){if(font.startsWith("EBGaramond-"))return "'EB Garamond',Georgia,serif";return ({ "Times-Roman":"Georgia,serif","Helvetica":"Arial,sans-serif","Courier":"monospace","Times-Bold":"Georgia,serif","Times-Italic":"Georgia,serif","Helvetica-Bold":"Arial,sans-serif","Helvetica-Oblique":"Arial,sans-serif","Courier-Bold":"monospace"})[font]||"Georgia,serif";}
  function render(){renderFields();renderImages();}
  const fontOptions=[["Times-Roman","Serifada"],["Helvetica","Sem serifa"],["Courier","Monoespaçada"],["Times-Bold","Serifada negrito"],["Times-Italic","Serifada itálica"],["Helvetica-Bold","Sem serifa negrito"],["Helvetica-Oblique","Sem serifa itálica"],["Courier-Bold","Monoespaçada negrito"],["EBGaramond-Regular","EB Garamond Regular"],["EBGaramond-Italic","EB Garamond Italic"],["EBGaramond-SemiBold","EB Garamond SemiBold"]];
  const fontPanel=document.createElement("div");fontPanel.className="sheet-font-controls";fontPanel.innerHTML='<label>Fonte dos títulos dos campos<select id="sheetLabelFont"></select></label><label>Fonte dos textos preenchidos<select id="sheetValueFont"></select></label><label class="sheet-spacing-control">Espaçamento entre letras dos títulos <output id="sheetLetterSpacingValue">2 px</output><input id="sheetLetterSpacing" type="range" min="0" max="8" step="0.25" value="2"></label>';
  $("#sheetSettings").prepend(fontPanel);
  $("#sheetLetterSpacing").addEventListener("input",e=>{typography.label_letter_spacing=Number(e.target.value);$("#sheetLetterSpacingValue").textContent=typography.label_letter_spacing.toFixed(2).replace(/\.?0+$/,"")+" px";renderFields();});
  fontOptions.forEach(([value,label])=>{fontPanel.querySelectorAll("select").forEach(select=>{const option=document.createElement("option");option.value=value;option.textContent=label;select.append(option);});});
  $("#sheetLabelFont").addEventListener("change",e=>{typography.label_font=e.target.value;renderFields();});
  $("#sheetValueFont").addEventListener("change",e=>{typography.value_font=e.target.value;renderFields();});
  fields.forEach(([key,label]) => {
    const wrap=document.createElement("label"); wrap.className="sheet-input";
    wrap.innerHTML='<span>'+label+'</span><textarea rows="2" data-field="'+key+'" placeholder="'+label+'"></textarea>';
    $("#sheetFields").append(wrap);
    wrap.querySelector("textarea").addEventListener("input",e=>{values[key]=e.target.value;renderFields();});
  });
  document.querySelector("#openTechnicalSheet")?.addEventListener("click",()=>{render();dialog.showModal();});
  dialog.querySelectorAll("[data-close-sheet], #closeTechnicalSheet").forEach(button=>button.addEventListener("click",()=>dialog.close()));
  $("#addSheetImage").addEventListener("click",()=>$("#sheetImageFile").click());
  $("#sheetImageFile").addEventListener("change",e=>{
    const file=e.target.files?.[0]; if(!file)return;
    if(!file.type.startsWith("image/")){alert("Escolha um arquivo de imagem.");return;}
    if(file.size>8*1024*1024){alert("A imagem deve ter até 8 MB.");return;}
    const reader=new FileReader(); reader.onload=()=>{images.push({src:reader.result,x:235,y:450,w:125,h:105,rotation:0});active=images.length-1;renderImages();}; reader.readAsDataURL(file); e.target.value="";
  });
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
    if(drag.resize){im.w=Math.max(24,Math.min(370,drag.ow+dx));im.h=Math.max(24,Math.min(540,drag.oh+dy));}
    else {im.x=Math.max(0,Math.min(420-im.w,drag.ox+dx));im.y=Math.max(0,Math.min(594-im.h,drag.oy+dy));}
    renderImages();
  });
  stage.addEventListener("pointerup",()=>drag=null);stage.addEventListener("pointercancel",()=>drag=null);
  $("#downloadSheetPdf").addEventListener("click",async()=>{
    const payload={fields:values,typography,images:images.map(({src,x,y,w,h,rotation})=>({src,x,y,w,h,rotation}))};
    const button=$("#downloadSheetPdf");button.disabled=true;button.textContent="Gerando PDF…";
    try{
      const r=await fetch("/api/technical-sheet/export",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(payload)});
      if(!r.ok){
        const body=await r.text();
        let message="Falha ao gerar PDF (HTTP "+r.status+").";
        try{const data=JSON.parse(body);if(data.detail)message=data.detail;}catch{}
        throw new Error(message);
      }
      const blob=await r.blob();const url=URL.createObjectURL(blob);const a=document.createElement("a");a.href=url;a.download="ficha-tecnica-a5.pdf";a.click();URL.revokeObjectURL(url);
    }catch(err){alert(err.message);}finally{button.disabled=false;button.textContent="Exportar ficha técnica em PDF";}
  });
  render();
})();