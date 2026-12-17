(() => {
"use strict";
const $=id=>document.getElementById(id),dialog=$("imageEditorDialog"),input=$("imageEditorFile"),format=$("imageEditorFormat"),save=$("imageEditorSave");
const controls={brightness:$("editorBrightness"),contrast:$("editorContrast"),saturation:$("editorSaturation"),vibrance:$("editorVibrance"),temperature:$("editorTemperature"),hue:$("editorHue")};
const readouts={brightness:$("editorBrightnessValue"),contrast:$("editorContrastValue"),saturation:$("editorSaturationValue"),vibrance:$("editorVibranceValue"),temperature:$("editorTemperatureValue"),hue:$("editorHueValue")};
let file=null,bitmap=null,originalUrl=null,previewUrl=null,timer=null,generation=0;
function invalidate(){generation++;clearTimeout(timer);save.disabled=true;}
function clearPreview(){if(previewUrl)URL.revokeObjectURL(previewUrl);previewUrl=null;$("imageEditorPreview").removeAttribute("src");}
function updateReadouts(){
 readouts.brightness.textContent=controls.brightness.value+"%";readouts.contrast.textContent=controls.contrast.value+"%";
 readouts.saturation.textContent=controls.saturation.value+"%";readouts.vibrance.textContent=controls.vibrance.value+"%";
 readouts.temperature.textContent=Number(controls.temperature.value)>0?"+"+controls.temperature.value:controls.temperature.value;
 readouts.hue.textContent=(Number(controls.hue.value)>0?"+":"")+controls.hue.value+"°";
}
function resetAdjustments(){
 controls.brightness.value="100";controls.contrast.value="100";controls.saturation.value="100";
 controls.vibrance.value="100";controls.temperature.value="0";controls.hue.value="0";updateReadouts();
}
function applyVibranceAndTemperature(ctx,width,height){
 const vibrance=(Number(controls.vibrance.value)-100)/100,temperature=Number(controls.temperature.value);
 if(!vibrance&&!temperature)return;
 const rowsPerChunk=Math.max(1,Math.floor(262144/width));
 for(let y=0;y<height;y+=rowsPerChunk){
  const rows=Math.min(rowsPerChunk,height-y),image=ctx.getImageData(0,y,width,rows),pixels=image.data;
  for(let i=0;i<pixels.length;i+=4){
   const r=pixels[i],g=pixels[i+1],b=pixels[i+2],average=(r+g+b)/3;
   const saturation=(Math.max(r,g,b)-Math.min(r,g,b))/255,boost=vibrance*(1-saturation)*0.7;
   pixels[i]=Math.max(0,Math.min(255,average+(r-average)*(1+boost)+temperature*0.55));
   pixels[i+1]=Math.max(0,Math.min(255,average+(g-average)*(1+boost)+temperature*0.05));
   pixels[i+2]=Math.max(0,Math.min(255,average+(b-average)*(1+boost)-temperature*0.55));
  }
  ctx.putImageData(image,0,y);
 }
}
function outputType(){return format.value==="original"?file.type:format.value;}
async function render(){
 invalidate();clearPreview();
 if(!file||!bitmap)return;
 const token=generation,type=outputType();
 $("imageEditorStatus").textContent="Atualizando prévia…";
 timer=setTimeout(async()=>{
  if(token!==generation)return;
  try{
   const canvas=document.createElement("canvas");canvas.width=bitmap.width;canvas.height=bitmap.height;
   const ctx=canvas.getContext("2d");if(!ctx)throw Error("Não foi possível preparar a imagem.");
   if(type==="image/jpeg"){ctx.fillStyle="#fff";ctx.fillRect(0,0,canvas.width,canvas.height);}
   ctx.filter="brightness("+(Number(controls.brightness.value)/100)+") contrast("+(Number(controls.contrast.value)/100)+") saturate("+(Number(controls.saturation.value)/100)+") hue-rotate("+controls.hue.value+"deg)";
   ctx.drawImage(bitmap,0,0);ctx.filter="none";
   applyVibranceAndTemperature(ctx,canvas.width,canvas.height);
   const blob=await new Promise(resolve=>canvas.toBlob(resolve,type,0.95));canvas.width=canvas.height=0;
   if(token!==generation)return;
   if(!blob||blob.type!==type)throw Error("Formato de saída não suportado pelo navegador.");
   previewUrl=URL.createObjectURL(blob);$("imageEditorPreview").src=previewUrl;
   $("imageEditorStatus").textContent="Prévia pronta · "+bitmap.width+" × "+bitmap.height+" px · "+(blob.size/1024).toFixed(1).replace(".",",")+" KB";
   save.disabled=false;
  }catch(error){if(token===generation)$("imageEditorStatus").textContent=error.message||"Não foi possível editar a imagem.";}
 },180);
}
async function loadImage(selected){
 invalidate();clearPreview();bitmap?.close();bitmap=null;file=null;
 if(originalUrl)URL.revokeObjectURL(originalUrl);originalUrl=null;
 $("imageEditorOriginalPreview").removeAttribute("src");resetAdjustments();
 if(!selected)return;
 const token=generation;
 try{
  if(!["image/jpeg","image/png","image/webp"].includes(selected.type)||selected.size>50*1048576)throw Error("Escolha JPG, PNG ou WebP de até 50 MB.");
  $("imageEditorStatus").textContent="Abrindo imagem…";
  const decoded=await createImageBitmap(selected);
  if(token!==generation){decoded.close();return;}
  if(decoded.width*decoded.height>40000000){decoded.close();throw Error("Limite de 40 megapixels.");}
  bitmap=decoded;file=selected;originalUrl=URL.createObjectURL(file);$("imageEditorOriginalPreview").src=originalUrl;
  render();
 }catch(error){if(token===generation)$("imageEditorStatus").textContent=error.message||"Não foi possível abrir a imagem.";}
}
input.addEventListener("change",()=>loadImage(input.files[0]));
Object.values(controls).forEach(control=>control.addEventListener("input",()=>{updateReadouts();if(bitmap)render();}));
format.addEventListener("change",()=>{if(bitmap)render();});
$("imageEditorReset").addEventListener("click",()=>{resetAdjustments();if(bitmap)render();});
$("openImageEditor").addEventListener("click",()=>dialog.showModal());
$("closeImageEditor").addEventListener("click",()=>dialog.close());
dialog.addEventListener("close",()=>{invalidate();clearPreview();bitmap?.close();bitmap=null;file=null;if(originalUrl)URL.revokeObjectURL(originalUrl);originalUrl=null;input.value="";$("imageEditorOriginalPreview").removeAttribute("src");$("imageEditorStatus").textContent="Selecione uma imagem.";});
save.addEventListener("click",()=>{if(!file||!previewUrl)return;const ext={"image/jpeg":"jpg","image/png":"png","image/webp":"webp"}[outputType()];const a=document.createElement("a");a.href=previewUrl;a.download=file.name.replace(/\.[^.]+$/,"")+"-editada."+ext;a.click();});
updateReadouts();
})();