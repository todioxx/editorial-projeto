(()=>{const dialog=document.querySelector("#pdfPageEditorDialog");document.querySelector("#openPageTool")?.addEventListener("click",()=>{if(dialog)dialog.showModal()})})();
;(()=>{
const links=[...document.querySelectorAll(".sidebar [data-category]")];
const panels=[...document.querySelectorAll("[data-panel]")];
function render(){
 const requested=location.hash.slice(1);
 const category=panels.some(p=>p.dataset.panel===requested)?requested:"inicio";
 panels.forEach(p=>p.hidden=p.dataset.panel!==category);
 document.querySelectorAll("[data-home-only]").forEach(p=>p.hidden=category!=="inicio");
 links.forEach(a=>{const active=a.dataset.category===category;a.classList.toggle("active",active);if(active)a.setAttribute("aria-current","page");else a.removeAttribute("aria-current");});
}
window.addEventListener("hashchange",render);
render();
document.querySelectorAll(".tool-card").forEach(card=>{
 const action=card.querySelector("button, a");
 if(!action)return;
 card.classList.add("tool-card-action");
 card.addEventListener("click",event=>{if(!event.target.closest("button,a"))action.click();});
});
})();
