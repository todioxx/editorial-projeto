(() => {
 const $=id=>document.getElementById(id), dialog=$("ebookDialog"), form=$("ebookForm"), start=$("ebookStart");
 let busy=false, urls=[];
 $("openEbookConvert").onclick=async()=>{dialog.showModal();start.disabled=true;try{const r=await fetch("/api/ebooks/status");if(!r.ok)throw Error();const data=await r.json();$("ebookEngine").textContent=data.available?"Calibre detectado.":"Calibre não encontrado. Instale em calibre-ebook.com/download e reabra a ferramenta.";start.disabled=!data.available;}catch{$("ebookEngine").textContent="Não foi possível verificar o motor de conversão.";}};
 $("ebookClose").onclick=()=>{if(!busy)dialog.close();};
 dialog.addEventListener("cancel",e=>{if(busy)e.preventDefault();});
 function clear(){urls.forEach(URL.revokeObjectURL);urls=[];$("ebookResults").replaceChildren();}
 dialog.addEventListener("close",clear);
 form.onsubmit=async e=>{
  e.preventDefault();if(busy)return;const files=Array.from($("ebookFiles").files);if(!files.length)return;
  clear();busy=true;start.disabled=true;$("ebookClose").disabled=true;
  const params=new URLSearchParams();for(const key of ["mode","size","font","points","margin"])params.set(key,form.elements[key].value);
  for(const key of ["numbering","cover","toc"])params.set(key,String(form.elements[key].checked));
  try{for(let i=0;i<files.length;i++){
   const file=files[i], row=document.createElement("p");row.textContent=file.name+" — aguardando";$("ebookResults").append(row);
   $("ebookStatus").textContent="Convertendo "+(i+1)+" de "+files.length+"…";
   try{
    if(file.size>100*1048576)throw Error("Arquivo acima de 100 MB.");
    const body=new FormData();body.append("file",file);
    const r=await fetch("/api/ebooks/convert?"+params,{method:"POST",body});
    if(!r.ok){const error=await r.json();throw Error(typeof error.detail==="string"?error.detail:"Configuração inválida.");}
    const blob=await r.blob(),url=URL.createObjectURL(blob);urls.push(url);
    const name=file.name.replace(/\.[^.]+$/,"")+".pdf";
    row.textContent=file.name+" — "+r.headers.get("X-Page-Count")+" páginas · ";
    const link=document.createElement("a");link.href=url;link.download=name;link.textContent="Baixar PDF";row.append(link);
    const preview=document.createElement("a");preview.href=url;preview.target="_blank";preview.rel="noopener";preview.textContent=" · Visualizar";row.append(preview);
    const edit=document.createElement("button");edit.type="button";edit.className="secondary-button";edit.textContent="Abrir no editor";edit.disabled=blob.size>50*1048576||Number(r.headers.get("X-Page-Count"))>500;
    edit.onclick=()=>{dialog.close();document.getElementById("openPdfPageEditor").click();const input=document.getElementById("pdfPageEditorFile"),dt=new DataTransfer();dt.items.add(new File([blob],name,{type:"application/pdf"}));input.files=dt.files;input.dispatchEvent(new Event("change",{bubbles:true}));};row.append(" ",edit);
   }catch(err){row.textContent=file.name+" — "+err.message;}
  }}finally{busy=false;start.disabled=false;$("ebookClose").disabled=false;$("ebookStatus").textContent="Fila finalizada. Confira os resultados individuais.";}
 };
})();