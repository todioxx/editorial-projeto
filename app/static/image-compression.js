(() => {
"use strict";
const $=id=>document.getElementById(id), dialog=$("imageCompressDialog"), input=$("imageCompressFile"), slider=$("imageCompressQuality"), format=$("imageCompressFormat"), save=$("imageCompressSave");
let file=null, bitmap=null, result=null, timer, generation=0, previewURL=null, originalURL=null;
const useInUpload=document.createElement("button");
useInUpload.type="button";useInUpload.className="secondary-button";useInUpload.textContent="Usar capa comprimida no upload final";useInUpload.disabled=true;
save.parentElement?.append(useInUpload);
let publishDialog=null;
const size=n=>(n/1024<1024?(n/1024).toFixed(1)+" KB":(n/1048576).toFixed(2)+" MB").replace(".",",");
const yearOnly=value=>String(value||"").match(/(?:^|\\D)((?:18|19|20|21)\\d{2})(?=\\D|$)/)?.[1]||"";
function invalidate(){generation++;clearTimeout(timer);result=null;save.disabled=true;useInUpload.disabled=true;}
function clearPreview(){if(previewURL)URL.revokeObjectURL(previewURL);previewURL=null;$("imageCompressedPreview").removeAttribute("src");}
function mime(){return format.value==="original"?file.type:format.value;}
function refresh(){
 invalidate();clearPreview();useInUpload.disabled=true;$("imageCompressPercent").textContent=slider.value+"%";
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
 save.disabled=false;useInUpload.disabled=blob.size>2.5*1024*1024;
 if(blob.size>2.5*1024*1024)$("imageCompressStatus").textContent+=" · acima do limite de 2,5 MB do site; reduza a qualidade.";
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
// Final handoff to the catalog upload form.
function ensurePublishDialog(){
 if(publishDialog)return publishDialog;
 publishDialog=document.createElement("dialog");publishDialog.id="editorialPublishDialog";publishDialog.className="pdf-page-editor-dialog";publishDialog.style.cssText="width:min(720px,94vw);max-height:90vh;overflow:auto";
 publishDialog.innerHTML='<div class="pdf-import-head"><div><span class="eyebrow">FINALIZAR LIVRO</span><h2>Preparar upload no site</h2><p>A capa comprimida e os dados da ficha seguem para o formulário administrativo.</p></div><button type="button" class="secondary-button" data-publish-close>Fechar</button></div><label class="pdf-page-file-label">Endereço do formulário administrativo do site<input id="publishSiteUrl" type="url" required></label><div class="pdf-page-toolbar"><label>Título<input id="publishTitle" maxlength="300" required></label><label>Autor<input id="publishAuthor" maxlength="300" required></label><label>Gênero<input id="publishGenre" maxlength="120"></label><label>Ano<input id="publishYear" maxlength="20"></label></div><label class="pdf-page-file-label">Descrição para o catálogo<textarea id="publishDescription" rows="4" maxlength="5000" placeholder="Insira ou revise a sinopse que aparecerá no site."></textarea></label><label class="pdf-page-file-label">PDF final do livro (até 120 MiB)<input id="publishPdf" type="file" accept="application/pdf,.pdf" required></label><p id="publishAssetsStatus" class="pdf-import-status" role="status" aria-live="polite">A capa comprimida ficará pronta para envio junto com o PDF.</p><div class="pdf-import-actions"><button type="button" class="secondary-button" data-publish-close>Voltar</button><button type="button" class="primary-button" id="publishToSite">Abrir formulário e preencher dados</button></div><p class="pdf-import-note">O PDF será enviado ao Coritan e a capa seguirá o armazenamento de capas atual do site. O cadastro só é salvo quando você revisar e clicar em “Salvar livro”.</p>';
 document.body.append(publishDialog);
 publishDialog.querySelectorAll("[data-publish-close]").forEach(button=>button.addEventListener("click",()=>publishDialog.close()));
 const siteInput=$("publishSiteUrl");siteInput.value=localStorage.getItem("editorial.site-admin-url")||"http://localhost:3000/books.html";
 $("publishToSite").addEventListener("click",handoffToSite);return publishDialog;
}
function openPublishDialog(){
 const modal=ensurePublishDialog(),metadata=window.getEditorialBookMetadata?.()||{};
 $("publishTitle").value=metadata.title||"";$("publishAuthor").value=metadata.author||"";$("publishGenre").value=metadata.genre||"";$("publishYear").value=yearOnly(metadata.year);
 $("publishDescription").value="";const pdfInput=$("publishPdf");pdfInput.value="";
 const prepared=window.editorialFinalPdf instanceof File?window.editorialFinalPdf:null,preparedMetadata=window.editorialFinalPdfMetadata||{};
 const matches=prepared&&metadata.title&&metadata.author&&String(preparedMetadata.title||"").trim().toLocaleLowerCase("pt-BR")===String(metadata.title).trim().toLocaleLowerCase("pt-BR")&&String(preparedMetadata.author||"").trim().toLocaleLowerCase("pt-BR")===String(metadata.author).trim().toLocaleLowerCase("pt-BR");
 if(matches){const transfer=new DataTransfer();transfer.items.add(prepared);pdfInput.files=transfer.files;}
 $("publishAssetsStatus").textContent="Capa comprimida pronta ("+window.editorialCompressedCover.type+"): "+window.editorialCompressedCover.size.toLocaleString("pt-BR")+" bytes."+(matches?" PDF final carregado do organizador: "+prepared.name:prepared?" PDF preparado para outro livro; selecione o PDF correto.":" Selecione o PDF final do livro.");
 if(!modal.open)modal.showModal();
}
function handoffToSite(){
 const siteInput=$("publishSiteUrl"),title=$("publishTitle").value.trim(),author=$("publishAuthor").value.trim(),pdf=$("publishPdf").files[0],status=$("publishAssetsStatus");
 if(!siteInput.reportValidity()||!title||!author){status.textContent="Preencha o endereço, o título e o autor.";return;}
 if(!pdf){status.textContent="Selecione o PDF final do livro.";return;}
 if(pdf.size>120*1048576){status.textContent="O PDF ultrapassa 120 MiB, limite configurado para o Coritan.";return;}
 if(pdf.size<5){status.textContent="O PDF está vazio ou é inválido.";return;}
 let target;try{target=new URL(siteInput.value);}catch{status.textContent="Endereço do formulário inválido.";return;}
 const localTarget=["http://localhost:3000","http://127.0.0.1:3000"].includes(target.origin);
 const hostedTarget=target.protocol==="https:"&&(target.hostname==="site-vercel-vert.vercel.app"||/^site-vercel-[a-z0-9-]+-todiox0811-5116\.vercel\.app$/.test(target.hostname));
 if((!localTarget&&!hostedTarget)||!target.pathname.endsWith("/books.html")){status.textContent="Use a página books.html do projeto site-vercel, local na porta 3000 ou em uma URL HTTPS do projeto.";return;}
 if(window.editorialCompressedCover.size>2.5*1048576){status.textContent="A capa ultrapassa 2,5 MB. Volte à compressão e reduza a qualidade.";return;}
 localStorage.setItem("editorial.site-admin-url",target.href.split("?")[0]);
 const nonce=crypto.randomUUID().replaceAll("-","");target.hash="editorialUpload="+nonce;
 const publishButton=$("publishToSite");publishButton.disabled=true;status.textContent="Abrindo o site e aguardando a confirmação do formulário…";
 let popup=null;
 const payload={type:"editorial:book-upload",nonce,book:{title,author,genre:$("publishGenre").value.trim(),year:$("publishYear").value.trim(),description:$("publishDescription").value.trim()},coverFile:window.editorialCompressedCover,pdfFile:pdf};
 let completed=false;const cleanup=()=>{clearTimeout(timeout);window.removeEventListener("message",receive);publishButton.disabled=false;};
 const timeout=setTimeout(()=>{if(completed)return;cleanup();status.textContent="O formulário não confirmou a integração. Confira o endereço da prévia dev do site e se você está conectado como administrador.";},45000);
 function receive(event){
  if(event.source!==popup||event.origin!==target.origin||!event.data||event.data.nonce!==nonce)return;
  if(event.data.type==="cartellibro:editorial-ready"){popup.postMessage(payload,target.origin);return;}
  if(event.data.type==="cartellibro:editorial-error"){completed=true;cleanup();status.textContent="O site recusou os arquivos recebidos. Confira o tipo e o tamanho do PDF e da capa.";return;}
  if(event.data.type==="cartellibro:editorial-received"){completed=true;cleanup();status.textContent="Dados e arquivos preenchidos no site. Confira o cadastro e clique em “Salvar livro” para enviar o PDF ao Coritan e a capa ao armazenamento do site.";}
 }
 window.addEventListener("message",receive);
 popup=window.open(target.href,"cartellibro-editorial-upload");
 if(!popup){cleanup();status.textContent="O navegador bloqueou a janela. Permita pop-ups para este programa e tente novamente.";}
}
useInUpload.addEventListener("click",()=>{
 if(!result||!file)return;
 const ext={"image/jpeg":"jpg","image/png":"png","image/webp":"webp"}[result.type]||"jpg";
 window.editorialCompressedCover=new File([result],file.name.replace(/\.[^.]+$/,"")+"-capa-comprimida."+ext,{type:result.type,lastModified:Date.now()});
 dialog.close();openPublishDialog();
});
})();
