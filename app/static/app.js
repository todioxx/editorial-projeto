const $ = (s) => document.querySelector(s);
const dialog = $("#projectDialog");
const metadataDialog = $("#metadataDialog");
let activeProjectId = null;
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
          <button class="primary" onclick="generate(${p.id})">Informações e PDF</button>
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
$("#closeMetadataDialog").addEventListener("click", () => metadataDialog.close());
$("#cancelMetadata").addEventListener("click", () => metadataDialog.close());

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
  try {
    const response = await fetch("/api/projects");
    const projects = await response.json();
    const project = projects.find(item => item.id === id);
    if (!project) { toast("Projeto não encontrado."); return; }
    activeProjectId = id;
    $("#metadataTitle").value = project.title || "";
    $("#metadataAuthor").value = project.author || "";
    $("#metadataSubtitle").value = project.subtitle || "";
    $("#metadataYear").value = project.year || "";
    $("#metadataPreface").value = project.preface || "";
    $("#metadataGenre").value = project.genre || "";
    $("#metadataEditionNote").value = project.edition_note || project.edition_note_suggestion || "";
    $("#metadataAudience").value = project.audience || "";
    $("#metadataOrganization").value = project.organization || "Projeto Editorial";
    $("#metadataEditionDate").value = project.edition_date || new Date().toLocaleDateString("pt-BR");
    switchEditorTab("book");
    metadataDialog.showModal();
  } catch {
    toast("Não foi possível carregar os dados do projeto.");
  }
}

$("#metadataForm").addEventListener("submit", async (event) => {
  event.preventDefault();
  if (!activeProjectId) return;
  const payload = {
    title: $("#metadataTitle").value.trim(),
    author: $("#metadataAuthor").value.trim(),
    subtitle: $("#metadataSubtitle").value.trim(),
    year: $("#metadataYear").value.trim(),
    preface: $("#metadataPreface").value.trim(),
    genre: $("#metadataGenre").value.trim(),
    edition_note: $("#metadataEditionNote").value.trim(),
    audience: $("#metadataAudience").value.trim(),
    organization: $("#metadataOrganization").value.trim(),
    edition_date: $("#metadataEditionDate").value.trim()
  };
  if (!payload.title || !payload.author) {
    toast("Preencha o título e o nome do autor.");
    return;
  }
  const button = $("#metadataForm button[type=submit]");
  button.disabled = true;
  button.textContent = "Gerando...";
  try {
    const response = await fetch(`/api/projects/${activeProjectId}/generate`, {
      method: "POST",
      headers: {"Content-Type":"application/json"},
      body: JSON.stringify(payload)
    });
    const data = await response.json();
    if (!response.ok) { toast(data.detail || "Não foi possível gerar o PDF."); return; }
    metadataDialog.close();
    await loadProjects();
    toast("PDF de prova gerado.");
    window.open(data.download, "_blank");
  } catch {
    toast("Falha ao gerar o PDF.");
  } finally {
    button.disabled = false;
    button.textContent = "Gerar PDF";
  }
});
loadProjects();


function switchEditorTab(tab) {
  document.querySelectorAll(".editor-tab").forEach(button => {
    const selected = button.dataset.tab === tab;
    button.classList.toggle("active", selected);
    button.setAttribute("aria-selected", String(selected));
  });
  document.querySelectorAll(".editor-panel").forEach(panel => {
    panel.hidden = panel.id !== (tab === "preface" ? "prefacePanel" : tab === "technical" ? "technicalPanel" : "bookPanel");
    panel.classList.toggle("active", !panel.hidden);
  });
}
document.querySelectorAll(".editor-tab").forEach(button => {
  button.addEventListener("click", () => switchEditorTab(button.dataset.tab));
});
