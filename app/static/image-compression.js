(() => {
"use strict";
const $=id=>document.getElementById(id), dialog=$("imageCompressDialog"), input=$("imageCompressFile"), slider=$("imageCompressQuality"), format=$("imageCompressFormat"), save=$("imageCompressSave");
const adjustmentControls={brightness:$("imageBrightness"),contrast:$("imageContrast"),saturation:$("imageSaturation"),vibrance:$("imageVibrance"),temperature:$("imageTemperature"),hue:$("imageHue")};
const adjustmentReadouts={brightness:$("imageBrightnessValue"),contrast:$("imageContrastValue"),saturation:$("imageSaturationValue"),vibrance:$("imageVibranceValue"),temperature:$("imageTemperatureValue"),hue:$("imageHueValue")};
let file=null, bitmap=null, result=null, timer, generation=0, previewURL=null, originalURL=null;
const size=n=>(n/1024<1024?(n/1024).toFixed(1)+" KB":(n/1048576).toFixed(2)+" MB").replace(".",",");
function invalidate(){generation++;clearTimeout(timer);result=null;save.disabled=true;}
function clearPreview(){if(previewURL)URL.revokeObjectURL(previewURL);previewURL=null;$("imageCompressedPreview").removeAttribute("src");}
function mime(){return format.value==="original"?file.type:format.value;}
function updateAdjustmentReadouts(){
 adjustmentReadouts.brightness.textContent=adjustmentControls.brightness.value+"%";
 adjustmentReadouts.contrast.textContent=adjustmentControls.contrast.value+"%";
 adjustmentReadouts.saturation.textContent=adjustmentControls.saturation.value+"%";
 adjustmentReadouts.vibrance.textContent=adjustmentControls.vibrance.value+"%";
 adjustmentReadouts.temperature.textContent=Number(adjustmentControls.temperature.value)>0?"+"+adjustmentControls.temperature.value:adjustmentControls.temperature.value;
 adjustmentReadouts.hue.textContent=Number(adjustmentControls.hue.value)>0?"+"+adjustmentControls.hue.value+"°":adjustmentControls.hue.value+"°";
}
function resetColorAdjustments(){
 adjustmentControls.brightness.value="100";adjustmentControls.contrast.value="100";
 adjustmentControls.saturation.value="100";adjustmentControls.vibrance.value="100";
 adjustmentControls.temperature.value="0";adjustmentControls.hue.value="0";
 updateAdjustmentReadouts();
}
function applyColorAdjustments(ctx,width,height){
 const vibrance=(Number(adjustmentControls.vibrance.value)-100)/100;
 const temperature=Number(adjustmentControls.temperature.value);
 if(!vibrance&&!temperature)return;
 const rowsPerChunk=Math.max(1,Math.floor(262144/width));
 for(let y=0;y<height;y+=rowsPerChunk){
  const rows=Math.min(rowsPerChunk,height-y),image=ctx.getImageData(0,y,width,rows),pixels=image.data;
  for(let i=0;i<pixels.length;i+=4){
   const r=pixels[i],g=pixels[i+1],b=pixels[i+2],average=(r+g+b)/3;
   const saturation=(Math.max(r,g,b)-Math.min(r,g,b))/255;
   const boost=vibrance*(1-saturation)*0.7;
   pixels[i]=Math.max(0,Math.min(255,average+(r-average)*(1+boost)+temperature*0.55));
   pixels[i+1]=Math.max(0,Math.min(255,average+(g-average)*(1+boost)+temperature*0.05));
   pixels[i+2]=Math.max(0,Math.min(255,average+(b-average)*(1+boost)-temperature*0.55));
  }
  ctx.putImageData(image,0,y);
 }
}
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
 ctx.filter="brightness("+(Number(adjustmentControls.brightness.value)/100)+") contrast("+(Number(adjustmentControls.contrast.value)/100)+") saturate("+(Number(adjustmentControls.saturation.value)/100)+") hue-rotate("+adjustmentControls.hue.value+"deg)";
 ctx.drawImage(bitmap,0,0);ctx.filter="none";
 applyColorAdjustments(ctx,canvas.width,canvas.height);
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
 },250);
}
async function loadImage(selected){
 invalidate();clearPreview();bitmap?.close();bitmap=null;file=null;
 if(originalURL)URL.revokeObjectURL(originalURL);originalURL=null;$("imageOriginalPreview").removeAttribute("src");
 $("imageCompressOriginal").textContent=$("imageCompressFinal").textContent="—";
 const token=generation;if(!selected)return;resetColorAdjustments();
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
Object.values(adjustmentControls).forEach(control=>control.addEventListener("input",()=>{updateAdjustmentReadouts();if(bitmap)refresh();}));
$("imageAdjustReset").addEventListener("click",()=>{resetColorAdjustments();if(bitmap)refresh();});
updateAdjustmentReadouts();
$("openImageCompress").onclick=()=>{dialog.showModal();if(bitmap)refresh();};
$("closeImageCompress").onclick=()=>dialog.close();
dialog.addEventListener("close",()=>{invalidate();clearPreview();bitmap?.close();bitmap=null;file=null;if(originalURL)URL.revokeObjectURL(originalURL);originalURL=null;$("imageOriginalPreview").removeAttribute("src");input.value="";$("imageCompressOriginal").textContent=$("imageCompressFinal").textContent=$("imageCompressDimensions").textContent="—";$("imageCompressStatus").textContent="Selecione uma imagem.";});
save.onclick=()=>{if(!result||!file)return;const ext={"image/jpeg":"jpg","image/png":"png","image/webp":"webp"}[result.type],url=URL.createObjectURL(result),a=document.createElement("a");a.href=url;a.download=file.name.replace(/\.[^.]+$/,"")+"-comprimida."+ext;a.click();setTimeout(()=>URL.revokeObjectURL(url),30000);};
})();