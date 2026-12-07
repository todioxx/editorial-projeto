(() => {
  const dialog = document.querySelector("#pdfImportDialog");
  if (!dialog) return;
  const $ = (selector) => dialog.querySelector(selector);
  const openButton = document.querySelector("#openPdfImporter");
  const fileInput = $("#pdfImportFile");
  const runButton = $("#runPdfExtraction");
  const status = $("#pdfImportStatus");
  const preview = $("#pdfImportText");
  const stats = $("#pdfImportStats");
  const downloadButton = $("#downloadExtractedTxt");
  const createButton = $("#createProjectFromPdfText");
  const cleanupToggle = $("#useCleanedPdfText");
  let extracted = null;
  let currentFilename = "livro-extraido";

  function message(text, isError = false) {
    status.textContent = text;
    status.classList.toggle("error-text", isError);
  }
  function currentText() {
    return preview.value || "";
  }
  function updateStats() {
    const text = currentText();
    const words = (text.match(/\b[\p{L}\p{N}'’-]+\b/gu) || []).length;
    stats.textContent = text.length.toLocaleString("pt-BR") + " caracteres · " +
      words.toLocaleString("pt-BR") + " palavras";
  }
  function safeFilename(name) {
    return (name || "livro").replace(/\.pdf$/i, "").replace(/[^\p{L}\p{N}_-]+/gu, "-").replace(/^-+|-+$/g, "") || "livro";
  }

  openButton?.addEventListener("click", () => {
    extracted = null;
    preview.value = "";
    stats.textContent = "Nenhum texto extraído.";
    message("Selecione um PDF para começar.");
    downloadButton.disabled = true;
    createButton.disabled = true;
    dialog.showModal();
  });
  $("#closePdfImporter")?.addEventListener("click", () => dialog.close());
  fileInput?.addEventListener("change", () => {
    const file = fileInput.files?.[0];
    if (!file) return;
    currentFilename = safeFilename(file.name);
    message(file.name + " · " + (file.size / 1024 / 1024).toFixed(1).replace(".", ",") + " MB");
  });
  cleanupToggle?.addEventListener("change", () => {
    if (!extracted) return;
    preview.value = cleanupToggle.checked ? extracted.clean_text : extracted.raw_text;
    updateStats();
  });
  preview?.addEventListener("input", updateStats);

  runButton?.addEventListener("click", async () => {
    const file = fileInput.files?.[0];
    if (!file) return message("Escolha um arquivo PDF primeiro.", true);
    if (file.size > 50 * 1024 * 1024) return message("O PDF ultrapassa o limite de 50 MB.", true);
    const form = new FormData();
    form.append("file", file);
    form.append("use_ocr", $("#enablePdfOcr").checked ? "true" : "false");
    form.append("language", $("#pdfOcrLanguage").value);
    runButton.disabled = true;
    runButton.textContent = "Extraindo texto...";
    message("Analisando páginas. PDFs digitalizados podem levar alguns minutos.");
    try {
      const response = await fetch("/api/pdf-import/extract", {method:"POST", body:form});
      const data = await response.json().catch(() => ({}));
      if (!response.ok) throw new Error(data.detail || "Não foi possível extrair o texto.");
      extracted = data;
      preview.value = cleanupToggle.checked ? data.clean_text : data.raw_text;
      const ocrInfo = data.ocr_pages + " páginas processadas por OCR";
      const emptyInfo = data.empty_pages ? " · " + data.empty_pages + " páginas sem texto reconhecido" : "";
      stats.textContent = data.page_count + " páginas · " + data.words.toLocaleString("pt-BR") +
        " palavras · " + data.characters.toLocaleString("pt-BR") + " caracteres";
      let note = "Extração concluída · " + ocrInfo + emptyInfo + ".";
      if (data.ocr_setup_error && $("#enablePdfOcr").checked) note += " " + data.ocr_setup_error;
      message(note, Boolean(data.ocr_setup_error && data.ocr_pages === 0 && data.empty_pages));
      downloadButton.disabled = !preview.value.trim();
      createButton.disabled = !preview.value.trim();
      updateStats();
    } catch (error) {
      message(error.message, true);
    } finally {
      runButton.disabled = false;
      runButton.textContent = "Extrair texto";
    }
  });

  downloadButton?.addEventListener("click", () => {
    const text = currentText();
    if (!text.trim()) return;
    const blob = new Blob(["\ufeff", text], {type:"text/plain;charset=utf-8"});
    const url = URL.createObjectURL(blob);
    const anchor = document.createElement("a");
    anchor.href = url;
    anchor.download = currentFilename + "-extraido.txt";
    anchor.click();
    URL.revokeObjectURL(url);
  });

  createButton?.addEventListener("click", async () => {
    const text = currentText();
    if (!text.trim()) return message("Não há texto para importar.", true);
    const title = prompt("Título do novo projeto editorial:", currentFilename.replace(/-/g, " "));
    if (title === null || !title.trim()) return;
    createButton.disabled = true;
    message("Criando projeto e importando o texto...");
    try {
      const createdResponse = await fetch("/api/projects", {
        method:"POST", headers:{"Content-Type":"application/json"},
        body:JSON.stringify({title:title.trim(), author:""})
      });
      const created = await createdResponse.json();
      if (!createdResponse.ok) throw new Error(created.detail || "Não foi possível criar o projeto.");
      const form = new FormData();
      form.append("file", new File([text], currentFilename + ".txt", {type:"text/plain;charset=utf-8"}));
      const uploadResponse = await fetch("/api/projects/" + created.id + "/upload", {method:"POST",body:form});
      const uploaded = await uploadResponse.json();
      if (!uploadResponse.ok) throw new Error(uploaded.detail || "Projeto criado, mas não foi possível importar o TXT.");
      message("Projeto #" + created.id + " criado e texto importado com sucesso.");
      if (typeof window.loadEditorialProjects === "function") await window.loadEditorialProjects();
      createButton.disabled = false;
    } catch (error) {
      message(error.message, true);
      createButton.disabled = false;
    }
  });
})();
