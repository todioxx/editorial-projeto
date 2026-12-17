(() => {
"use strict";
const $=id=>document.getElementById(id), dialog=$("imageCompressDialog"), input=$("imageCompressFile"), slider=$("imageCompressQuality"), format=$("imageCompressFormat"), save=$("imageCompressSave");
let file=null, bitmap=null, result=null, timer, generation=0, previewURL=null, originalURL=null;
const size=n=>(n/1024<1024?(n/1024).toFixed(1)+" KB":(n/1048576).toFixed(2)+" MB").replace(".",",");
function invalidate(){generation++;clearTimeout(timer);result=null;save.disabled=true;}
function clearPreview(){if(previewURL)URL.revokeObjectURL(previewURL);previewURL=null;$("imageCompressedPreview").removeAttribute("src");}
function mime(){return format.value==="original"?file.type:format.value;}
function refresh(){
 invalidate();clearPreview();$("imageCompressPercent").textContent=slider.value+"%";
 if(!bitmap||!file)return;
 const q=Number(slider.value)/100, type=mime(), token=generation;
 $("imageCompressFinal").textContent="Calculando…";
 $("imageCompressStatus").textContent=type==="image/png"?"PNG sem perdas: a barra não altera a qualidade. Escolha WebP ou JPEG para ajustar a compressão.":"Calculando tamanho real…";
 timer=setTimeout(async()=>{
 if(token!==generation)return;
 try{
 const canvas=document.createElement("canvas");canvas.width=bitmap.width;canvas.height=bitmap.height;
 const ctx=canvas.getContext("2d");if(!ctx)throw Error("Não foi possível preparar a imagem.");
 if(type==="image/jpeg"){ctx.fillStyle="#fff";ctx.fillRect(0,0,canvas.width,canvas.height);}
 ctx.drawImage(bitmap,0,0);
 let blob=await new Promise(resolve=>canvas.toBlob(resolve,type,q));canvas.width=canvas.height=0;
 if(token!==generation)return;
 if(!blob||blob.type!==type)throw Error("Formato de saída não suportado pelo navegador.");
 if(type===file.type&&blob.size>=file.size)blob=file;
 result=blob;previewURL=URL.createObjectURL(blob);$("imageCompressedPreview").src=previewURL;
 $("imageCompressFinal").textContent=size(blob.size);
 const reduction=100*(1-blob.size/file.size);
 $("imageCompressStatus").textContent=(reduction>=0?"Redução: "+reduction.toFixed(1)+"%":"Aumento: "+(-reduction).toFixed(1)+"%")+(blob===file?" · original já otimizado.":" · tamanho real.")+(type==="image/png"?" PNG sem perdas.":"");
 save.disabled=false;
 }catch(e){if(token===generation){$("imageCompressStatus").textContent=e.message;$("imageCompressFinal").textContent="—";}}
 },150);
}
async function loadImage(selected){
 invalidate();clearPreview();bitmap?.close();bitmap=null;file=null;
 if(originalURL)URL.revokeObjectURL(originalURL);originalURL=null;$("imageOriginalPreview").removeAttribute("src");
 $("imageCompressOriginal").textContent=$("imageCompressFinal").textContent="—";
 const token=generation;if(!selected)return;
 try{
 if(!["image/jpeg","image/png","image/webp"].includes(selected.type)||selected.size>50*1048576)throw Error("Escolha JPG, PNG ou WebP de até 50 MB.");
 $("imageCompressStatus").textContent="Abrindo imagem…";
 const decoded=await createImageBitmap(selected);
 if(token!==generation){decoded.close();return;}
 if(decoded.width*decoded.height>40000000){decoded.close();throw Error("Limite de 40 megapixels.");}
 bitmap=decoded;file=selected;originalURL=URL.createObjectURL(file);$("imageOriginalPreview").src=originalURL;
 $("imageCompressOriginal").textContent=size(file.size);$("imageCompressDimensions").textContent=bitmap.width+" × "+bitmap.height+" px";
 refresh();
 }catch(e){if(token===generation)$("imageCompressStatus").textContent=e.message;}
};
input.addEventListener("change",()=>loadImage(input.files[0]));
document.addEventListener("editorial:compress-cover",event=>{
 const selected=event.detail?.file;if(!selected)return;
 format.value="image/jpeg";
 if(!dialog.open)dialog.showModal();
 loadImage(selected);
});
slider.addEventListener("input",()=>{ $("imageCompressPercent").textContent=slider.value+"%";if(bitmap)refresh();});
format.addEventListener("change",()=>{if(bitmap)refresh();});
$("openImageCompress").onclick=()=>{dialog.showModal();if(bitmap)refresh();};
$("closeImageCompress").onclick=()=>dialog.close();
dialog.addEventListener("close",()=>{invalidate();clearPreview();bitmap?.close();bitmap=null;file=null;if(originalURL)URL.revokeObjectURL(originalURL);originalURL=null;$("imageOriginalPreview").removeAttribute("src");input.value="";$("imageCompressOriginal").textContent=$("imageCompressFinal").textContent=$("imageCompressDimensions").textContent="—";$("imageCompressStatus").textContent="Selecione uma imagem.";});
save.onclick=()=>{if(!result||!file)return;const ext={"image/jpeg":"jpg","image/png":"png","image/webp":"webp"}[result.type],url=URL.createObjectURL(result),a=document.createElement("a");a.href=url;a.download=file.name.replace(/\.[^.]+$/,"")+"-comprimida."+ext;a.click();setTimeout(()=>URL.revokeObjectURL(url),30000);};
})();