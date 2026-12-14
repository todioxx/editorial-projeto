(() => {
const $=id=>document.getElementById(id), dialog=$("compressDialog"), slider=$("compressQuality"), input=$("compressFile");
let file=null, result=null, timer, generation=0, controller;
const mb=n=>(n/1048576).toLocaleString("pt-BR",{minimumFractionDigits:2,maximumFractionDigits:2})+" MB";
function invalidate(){generation++;clearTimeout(timer);controller?.abort();result=null;$("compressSave").disabled=true;if($("compressToOrganizer")) $("compressToOrganizer").disabled=true;}
function refresh(){
 invalidate();const q=Number(slider.value);$("compressPercent").textContent=q+"%";
 if(!file)return;
 $("compressOriginal").textContent=mb(file.size);
 $("compressFinal").textContent="~ "+mb(file.size*(0.12+0.88*Math.pow(q/100,2.5)));
 $("compressStatus").textContent="Estimativa inicial; aguardando cálculo real…";
 const token=generation;timer=setTimeout(()=>calculate(token,q),650);
}
async function calculate(token,q){
 if(token!==generation||!file)return;
 controller=new AbortController();const form=new FormData();form.append("file",file);
 $("compressStatus").textContent="Calculando compressão real…";
 try{
 const response=await fetch("/api/pdf/compress?quality="+q,{method:"POST",body:form,signal:controller.signal});
 if(!response.ok){const error=await response.json();throw Error(error.detail||"Falha na compressão.");}
 const blob=await response.blob();if(token!==generation)return;
 result=blob;$("compressFinal").textContent=mb(blob.size);
 $("compressStatus").textContent="Tamanho real · redução de "+(100*(1-blob.size/file.size)).toFixed(1)+"%.";
 $("compressSave").disabled=false; if($("compressToOrganizer")) $("compressToOrganizer").disabled=false;
 }catch(e){if(token===generation&&e.name!=="AbortError"){$("compressStatus").textContent=e.message;$("compressFinal").textContent="—";}}
}
document.addEventListener('editorial:compress-pdf',event=>{
 const data=event.detail;
 if(!data?.blob)return;
 input.value="";
 file=new File([data.blob],data.name||"documento-editorial.pdf",{type:"application/pdf"});
 if(!dialog.open)dialog.showModal();
 refresh();
});
$("compressToOrganizer").onclick=()=>{
 if(!result||!file)return;
 const next=new File([result],file.name.replace(/\.pdf$/i,"")+"-comprimido.pdf",{type:"application/pdf"});
 dialog.close();
 document.dispatchEvent(new CustomEvent("editorial:organize-pdf",{detail:{file:next}}));
};
$("openCompress").onclick=()=>dialog.showModal();
$("closeCompress").onclick=()=>dialog.close();
dialog.addEventListener("close",invalidate);
input.onchange=()=>{file=input.files[0]||null;if(file&&file.size>100*1048576){file=null;input.value="";}refresh();if(!file){$("compressOriginal").textContent="—";$("compressFinal").textContent="—";$("compressStatus").textContent="Selecione um PDF de até 100 MB."; }};
slider.oninput=refresh;
$("compressSave").onclick=()=>{if(!result||!file)return;const url=URL.createObjectURL(result),a=document.createElement("a");a.href=url;a.download=file.name.replace(/\.pdf$/i,"")+"-comprimido.pdf";a.click();setTimeout(()=>URL.revokeObjectURL(url),30000);};
$("openCompress").addEventListener("click",()=>{if(file)refresh();});
})();