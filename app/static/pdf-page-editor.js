(() => {
  const dialog = document.querySelector("#pdfPageEditorDialog");
  if (!dialog) return;
  const $ = (selector) => dialog.querySelector(selector);
  const openButton = document.querySelector("#openPdfPageEditor");
  const fileInput = $("#pdfPageEditorFile");
  const grid = $("#pdfPageThumbnailGrid");
  const status = $("#pdfPageEditorStatus");
  const selectAllButton = $("#selectAllPdfPages");
  const clearButton = $("#clearPdfPageSelection");
  const deleteButton = $("#deleteSelectedPdfPages");
  const selectedCount = $("#pdfPageSelectionCount");
  const remainingCount = $("#pdfPageRemainingCount");
  let sessionToken = null;
  let pageCount = 0;
  let selectedPages = new Set();
  let originalFilename = "documento.pdf";
  let busy = false;

  function message(text, isError = false) {
    status.textContent = text;
    status.classList.toggle("error-text", isError);
  }

  function updateSelectionSummary() {
    const count = selectedPages.size;
    selectedCount.textContent = count + (count === 1 ? " página selecionada" : " páginas selecionadas");
    remainingCount.textContent = pageCount
      ? (pageCount - count) + (pageCount - count === 1 ? " página será mantida" : " páginas serão mantidas")
      : "";
    deleteButton.disabled = busy || !sessionToken || count === 0 || count >= pageCount;
    selectAllButton.disabled = busy || !sessionToken || count === pageCount;
    clearButton.disabled = busy || !sessionToken || count === 0;
  }

  function renderPages() {
    if (!sessionToken || !pageCount) {
      grid.replaceChildren();
      updateSelectionSummary();
      return;
    }
    const fragment = document.createDocumentFragment();
    for (let index = 0; index < pageCount; index++) {
      const tile = document.createElement("label");
      tile.className = "pdf-page-thumb" + (selectedPages.has(index) ? " selected" : "");
      tile.setAttribute("aria-checked", selectedPages.has(index) ? "true" : "false");
      const image = document.createElement("img");
      image.loading = "lazy";
      image.alt = "Prévia da página " + (index + 1);
      image.src = "/api/pdf-tools/" + sessionToken + "/pages/" + index + "/thumbnail";
      image.onerror = () => {
        image.removeAttribute("src");
        image.alt = "Prévia indisponível";
        image.classList.add("thumbnail-error");
      };
      const footer = document.createElement("span");
      footer.className = "pdf-page-thumb-footer";
      const number = document.createElement("span");
      number.textContent = "Página " + (index + 1);
      const checkbox = document.createElement("input");
      checkbox.type = "checkbox";
      checkbox.checked = selectedPages.has(index);
      checkbox.dataset.pageIndex = String(index);
      checkbox.setAttribute("aria-label", "Excluir página " + (index + 1));
      footer.append(number, checkbox);
      tile.append(image, footer);
      fragment.append(tile);
    }
    grid.replaceChildren(fragment);
    updateSelectionSummary();
  }

  async function discardSession() {
    const token = sessionToken;
    sessionToken = null;
    if (!token) return;
    try {
      await fetch("/api/pdf-tools/" + token, {method:"DELETE"});
    } catch (_) {}
  }

  function resetEditor() {
    pageCount = 0;
    selectedPages.clear();
    originalFilename = "documento.pdf";
    fileInput.value = "";
    grid.replaceChildren();
    selectedCount.textContent = "0 páginas selecionadas";
    remainingCount.textContent = "";
    selectAllButton.disabled = true;
    clearButton.disabled = true;
    deleteButton.disabled = true;
  }

  openButton?.addEventListener("click", () => {
    resetEditor();
    message("Selecione um PDF para visualizar suas páginas.");
    dialog.showModal();
  });

  $("#closePdfPageEditor")?.addEventListener("click", () => dialog.close());
  $("#cancelPdfPageEditor")?.addEventListener("click", () => dialog.close());

  dialog.addEventListener("close", async () => {
    await discardSession();
    resetEditor();
    message("Selecione um PDF para visualizar suas páginas.");
  });

  fileInput?.addEventListener("change", async () => {
    const file = fileInput.files?.[0];
    if (!file) return;
    if (file.size > 50 * 1024 * 1024) {
      message("O PDF ultrapassa o limite de 50 MB.", true);
      fileInput.value = "";
      return;
    }
    busy = true;
    deleteButton.disabled = true;
    selectAllButton.disabled = true;
    clearButton.disabled = true;
    await discardSession();
    resetEditor();
    originalFilename = file.name.replace(/\.pdf$/i, "") || "documento";
    message("Carregando PDF e preparando as miniaturas...");
    const form = new FormData();
    form.append("file", file);
    try {
      const response = await fetch("/api/pdf-tools/upload", {method:"POST", body:form});
      const data = await response.json().catch(() => ({}));
      if (!response.ok) throw new Error(data.detail || "Não foi possível abrir o PDF.");
      sessionToken = data.token;
      pageCount = data.page_count;
      message(data.filename + " · " + pageCount + (pageCount === 1 ? " página encontrada." : " páginas encontradas."));
      renderPages();
    } catch (error) {
      message(error.message, true);
      resetEditor();
    } finally {
      busy = false;
      updateSelectionSummary();
    }
  });

  grid?.addEventListener("change", event => {
    const checkbox = event.target.closest("input[data-page-index]");
    if (!checkbox) return;
    const index = Number(checkbox.dataset.pageIndex);
    if (checkbox.checked) selectedPages.add(index);
    else selectedPages.delete(index);
    const tile = checkbox.closest(".pdf-page-thumb");
    tile?.classList.toggle("selected", checkbox.checked);
    tile?.setAttribute("aria-checked", checkbox.checked ? "true" : "false");
    updateSelectionSummary();
  });

  selectAllButton?.addEventListener("click", () => {
    selectedPages = new Set(Array.from({length:pageCount}, (_, index) => index));
    renderPages();
  });

  clearButton?.addEventListener("click", () => {
    selectedPages.clear();
    renderPages();
  });

  deleteButton?.addEventListener("click", async () => {
    if (!sessionToken || selectedPages.size === 0 || selectedPages.size >= pageCount) return;
    const pages = Array.from(selectedPages).sort((a,b) => a-b);
    const displayPages = pages.map(index => index + 1);
    const preview = displayPages.length > 12
      ? displayPages.slice(0, 12).join(", ") + " e mais " + (displayPages.length - 12)
      : displayPages.join(", ");
    if (!window.confirm("Excluir " + pages.length + (pages.length === 1 ? " página" : " páginas") +
      " (" + preview + ")? O arquivo original será preservado e um novo PDF será baixado.")) return;

    busy = true;
    deleteButton.disabled = true;
    selectAllButton.disabled = true;
    clearButton.disabled = true;
    message("Removendo as páginas selecionadas e preparando o novo PDF...");
    try {
      const response = await fetch("/api/pdf-tools/" + sessionToken + "/delete-pages", {
        method:"POST",
        headers:{"Content-Type":"application/json"},
        body:JSON.stringify({selected_pages:pages})
      });
      if (!response.ok) {
        const error = await response.json().catch(() => ({}));
        throw new Error(error.detail || "Não foi possível remover as páginas.");
      }
      const blob = await response.blob();
      const url = URL.createObjectURL(blob);
      const anchor = document.createElement("a");
      anchor.href = url;
      anchor.download = originalFilename + "-sem-paginas.pdf";
      document.body.append(anchor);
      anchor.click();
      anchor.remove();
      URL.revokeObjectURL(url);
      const removed = response.headers.get("X-Removed-Pages") || String(pages.length);
      const remaining = response.headers.get("X-Remaining-Pages") || String(pageCount - pages.length);
      sessionToken = null;
      resetEditor();
      message("Concluído: " + removed + (removed === "1" ? " página removida. " : " páginas removidas. ") +
        "O novo PDF contém " + remaining + (remaining === "1" ? " página." : " páginas.") + " O original foi preservado.");
    } catch (error) {
      message(error.message, true);
    } finally {
      busy = false;
      updateSelectionSummary();
    }
  });
})();
