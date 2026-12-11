(()=> {
 const $=id=>document.getElementById(id);
 const dialog=$("libraryLocatorDialog"), list=$("libraryResults"), status=$("libraryStatus");
 let rows=[], busy=false;
 const norm=v=>String(v??"").normalize("NFD").replace(/[\u0300-\u036f]/g,"").toLowerCase();
 function link(value,repo,folder){
   try {const u=new URL(value);const prefix="/todioxx/"+repo+"/main/"+folder+"/";
     if(u.protocol!=="https:"||u.hostname!=="raw.githubusercontent.com"||!u.pathname.startsWith(prefix)||u.username||u.password)return null;
     return {raw:u.href, github:"https://github.com/todioxx/"+repo+"/blob/main/"+u.pathname.slice(("/todioxx/"+repo+"/main/").length), name:decodeURIComponent(u.pathname.split("/").pop())};
   }catch{return null;}
 }
 function render(){
   list.replaceChildren();
   const q=norm($("librarySearch").value.trim());
   const found=rows.filter(b=>norm([b.id,b.title,b.author,b.download_url,b.cover_url].join(" ")).includes(q));
   status.textContent=found.length+" de "+rows.length+" livros";
   for(const b of found){
     const card=document.createElement("article");card.className="tool-card";card.style.display="block";
     const title=document.createElement("h3");title.textContent=b.title;card.append(title);
     const info=document.createElement("p");info.textContent=b.author+" · ID: "+b.id;card.append(info);
     for(const [label,url,repo,folder] of [["PDF",b.download_url,"livros","PDFs"],["Capa",b.cover_url,"assets-site","book-covers"]]){
       const l=link(url,repo,folder), line=document.createElement("p");line.textContent=label+": "+(l?l.name:"Endereço ausente ou fora do padrão");card.append(line);
       if(!l)continue;
       const a=document.createElement("a");a.href=l.github;a.target="_blank";a.rel="noopener noreferrer";a.textContent="Abrir "+label+" no GitHub";a.className="secondary-button";card.append(a);
       const btn=document.createElement("button");btn.type="button";btn.className="secondary-button";btn.textContent="Copiar URL";btn.onclick=async()=>{try{await navigator.clipboard.writeText(l.raw);status.textContent="Endereço copiado.";}catch{status.textContent="Não foi possível copiar o endereço.";}};card.append(btn);
     }
     list.append(card);
   }
 }
 async function load(){
   if(busy)return;busy=true;rows=[];list.replaceChildren();$("libraryExport").disabled=true;status.textContent="Consultando biblioteca...";
   try{const res=await fetch("/api/library/index",{cache:"no-store"});const data=await res.json();if(!res.ok)throw Error(data.detail||"Falha na consulta.");rows=data;render();$("libraryExport").disabled=false;}
   catch(e){status.textContent=e.message;}finally{busy=false;}
 }
 $("openLibraryLocator").onclick=()=>{dialog.showModal();load();};
 $("closeLibraryLocator").onclick=()=>dialog.close();
 $("libraryRefresh").onclick=load;
 $("librarySearch").oninput=()=>{if(!busy&&rows.length)render();};
 $("libraryExport").onclick=()=>{const url=URL.createObjectURL(new Blob([JSON.stringify(rows,null,2)],{type:"application/json"}));const a=document.createElement("a");a.href=url;a.download="library-index.json";a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);};
})();