const $ = (s) => document.querySelector(s);
const dialog = $("#projectDialog");
const toast = (message) => {
  const el = $("#toast"); el.textContent = message; el.classList.add("show");
  setTimeout(() => el.classList.remove("show"), 2600);
};

async function loadProjects() {
  const list = $("#projectList");
  try {
    const response = await fetch("/api/projects");
    const projects = await response.json();
    if (!projects.length) {
      list.innerHTML = '<div class="empty">Sua biblioteca está vazia. Crie o primeiro projeto editorial para começar.</div>';
      return;
    }
    list.innerHTML = projects.map(p => `
      <article class="project-card">
        <h3>${escapeHtml(p.title)}</h3>
        <p>${escapeHtml(p.author || "Autor não informado")} · Projeto #${p.id}</p>
        <div class="card-actions">
          <button class="secondary" onclick="importText(${p.id})">Importar TXT</button>
          <button class="primary" onclick="generate(${p.id})">Gerar PDF</button>
        </div>
      </article>`).join("");
  } catch {
    list.innerHTML = '<div class="empty">Não foi possível conectar ao servidor local.</div>';
  }
}
function escapeHtml(value) {
  return String(value).replace(/[&<>"']/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
}
$("#newProjectBtn").addEventListener("click", () => dialog.showModal());
$("#closeDialog").addEventListener("click", () => dialog.close());
$("#cancelDialog").addEventListener("click", () => dialog.close());
$("#refreshBtn").addEventListener("click", loadProjects);

$("#projectForm").addEventListener("submit", async (event) => {
  event.preventDefault();
  const payload = {title: $("#titleInput").value.trim(), author: $("#authorInput").value.trim()};
  const response = await fetch("/api/projects", {
    method: "POST", headers: {"Content-Type":"application/json"}, body: JSON.stringify(payload)
  });
  if (!response.ok) { toast("Não foi possível criar o projeto."); return; }
  dialog.close(); $("#projectForm").reset(); await loadProjects(); toast("Projeto criado.");
});

async function importText(id) {
  const picker = document.createElement("input");
  picker.type = "file"; picker.accept = ".txt,text/plain";
  picker.onchange = async () => {
    if (!picker.files.length) return;
    const form = new FormData(); form.append("file", picker.files[0]);
    const response = await fetch(`/api/projects/${id}/upload`, {method:"POST", body:form});
    const data = await response.json();
    toast(response.ok ? `Texto importado: ${data.characters} caracteres.` : (data.detail || "Erro na importação."));
  };
  picker.click();
}
async function generate(id) {
  const response = await fetch(`/api/projects/${id}/generate`, {method:"POST"});
  const data = await response.json();
  if (!response.ok) { toast(data.detail || "Não foi possível gerar o PDF."); return; }
  toast("PDF de prova gerado.");
  window.open(data.download, "_blank");
}
loadProjects();
