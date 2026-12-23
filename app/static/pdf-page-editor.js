(() => {
  const MAX_PAGES = 2000;
  const dialog = document.querySelector("#pdfPageEditorDialog");
  if (!dialog) return;
  const $ = (selector) => dialog.querySelector(selector);
  const openButton = document.querySelector("#openPdfPageEditor");
  const fileInput = $("#pdfPageEditorFile");
  const mergeInput = $("#pdfPageMergeFiles");
  const chooseMergeButton = $("#choosePdfMergeFiles");
  const grid = $("#pdfPageThumbnailGrid");
  const status = $("#pdfPageEditorStatus");
  const selectAllButton = $("#selectAllPdfPages");
  const clearButton = $("#clearPdfPageSelection");
  const deleteButton = $("#deleteSelectedPdfPages");
  const undoButton = $("#undoPdfPageDeletion");
  const exportButton = $("#saveAndDownloadPdf");
  const addBlankButton = $("#addBlankPdfPage");
  const selectedCount = $("#pdfPageSelectionCount");
  const remainingCount = $("#pdfPageRemainingCount");
  let sessionToken = null;
  let pageCount = 0;
  let selectedPages = new Set();
  let originalFilename = "documento.pdf";
  let busy = false;
  let undoAvailable = false;
  let previewRevision = 0;
  let pendingMergeFiles = [];

  function message(text, isError = false) {
    status.textContent = text;
    status.classList.toggle("error-text", isError);
  }

  function updateSelectionSummary() {
    const count = selectedPages.size;
    selectedCount.textContent = count + (count === 1 ? " página selecionada" : " páginas selecionadas");
    remainingCount.textContent = pageCount
      ? pageCount + (pageCount === 1 ? " página na prévia" : " páginas na prévia")
      : "";
    deleteButton.disabled = busy || !sessionToken || count === 0;
    selectAllButton.disabled = busy || !sessionToken || count === pageCount;
    clearButton.disabled = busy || !sessionToken || count === 0;
    undoButton.disabled = busy || !sessionToken || !undoAvailable;
    exportButton.disabled = busy || !sessionToken || pageCount === 0;
    if (addBlankButton) addBlankButton.disabled = busy || !sessionToken || pageCount >= MAX_PAGES;
    if (mergeInput) mergeInput.disabled = busy || (!!sessionToken && pageCount >= MAX_PAGES);
    if (chooseMergeButton) chooseMergeButton.disabled = busy || (!!sessionToken && pageCount >= MAX_PAGES);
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
      tile.draggable = true;
      tile.dataset.pageIndex = String(index);
      tile.setAttribute("aria-checked", selectedPages.has(index) ? "true" : "false");
      const image = document.createElement("img");
      image.loading = "lazy";
      image.alt = "Prévia da página " + (index + 1);
      image.src = "/api/pdf-tools/" + sessionToken + "/pages/" + index + "/thumbnail?revision=" + previewRevision;
      image.draggable = false;
      image.style.cursor = "zoom-in";
      image.addEventListener("click", event => {
        event.preventDefault();
        event.stopPropagation();
        const tile = image.closest(".pdf-page-thumb");
        if (tile) openPagePreview(Number(tile.dataset.pageIndex));
      });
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
      const actions = document.createElement("span");
      actions.className = "pdf-page-actions";
      for (const [action, label] of [["rotate", "Girar 90°"], ["duplicate", "Duplicar"]]) {
        const button = document.createElement("button");
        button.type = "button"; button.dataset.pageAction = action; button.dataset.pageIndex = String(index);
        button.textContent = label; button.setAttribute("aria-label", label + " página " + (index + 1));
        actions.append(button);
      }
      footer.append(number, checkbox);
      tile.append(actions);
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
    previewRevision = 0;
    selectedPages.clear();
    originalFilename = "documento.pdf";
    fileInput.value = "";
    if (mergeInput) mergeInput.value = "";
    grid.replaceChildren();
    selectedCount.textContent = "0 páginas selecionadas";
    remainingCount.textContent = "";
    selectAllButton.disabled = true;
    clearButton.disabled = true;
    deleteButton.disabled = true;
    undoAvailable = false;
    undoButton.disabled = true;
    exportButton.disabled = true;
    if (addBlankButton) addBlankButton.disabled = true;
  }

  document.addEventListener("editorial:organize-pdf",event=>{
    const file=event.detail?.file;
    if(!file)return;
    if(file.size>50*1024*1024){alert("O PDF ultrapassa o limite de 50 MB do organizador.");return;}
    resetEditor();
    pendingMergeFiles=[file];
    message('PDF à frente selecionado: '+file.name+' · '+(file.size/1048576).toFixed(2).replace(".",",")+' MB. Escolha o PDF principal.');
    if(!dialog.open)dialog.showModal();
  });
  openButton?.addEventListener("click", () => {
    pendingMergeFiles = [];
    resetEditor();
    message("Selecione um PDF para visualizar suas páginas.");
    dialog.showModal();
  });

  $("#closePdfPageEditor")?.addEventListener("click", () => dialog.close());
  $("#cancelPdfPageEditor")?.addEventListener("click", () => dialog.close());

  dialog.addEventListener("close", async () => {
    pendingMergeFiles = [];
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
      if (pendingMergeFiles.length) {
        const queuedFiles = pendingMergeFiles.slice();
        pendingMergeFiles = [];
        await mergeSelectedFiles(queuedFiles);
      }
    } catch (error) {
      message(error.message, true);
      resetEditor();
    } finally {
      busy = false;
      updateSelectionSummary();
    }
  });

  chooseMergeButton?.addEventListener("click", () => {
    if (busy) return;
    mergeInput?.click();
  });

  async function mergeSelectedFiles(files) {
    if (!files.length) return;
    if (!sessionToken) {
      pendingMergeFiles = files.slice();
      message(files.length + (files.length === 1
        ? " PDF adicional selecionado. Agora escolha o PDF principal para iniciar a junção."
        : " PDFs adicionais selecionados. Agora escolha o PDF principal para iniciar a junção."));
      return;
    }
    if (files.some(file => file.size > 50 * 1024 * 1024)) {
      message("Cada PDF adicionado deve ter no máximo 50 MB.", true);
      return;
    }
    busy = true;
    updateSelectionSummary();
    let mergedCount = 0;
    try {
      for (const file of files) {
        message("Juntando " + file.name + " antes das páginas atuais...");
        const form = new FormData();
        form.append("file", file);
        const response = await fetch("/api/pdf-tools/" + sessionToken + "/merge", {
          method:"POST", body:form
        });
        const data = await response.json().catch(() => ({}));
        if (!response.ok) throw new Error(data.detail || "Não foi possível juntar " + file.name + ".");
        pageCount = data.page_count;
        previewRevision += 1;
        selectedPages.clear();
        undoAvailable = true;
        mergedCount += 1;
        renderPages();
      }
      message(mergedCount + (mergedCount === 1 ? " PDF foi juntado. " : " PDFs foram juntados. ") +
        "O último arquivo da seleção aparece primeiro na prévia.");
    } catch (error) {
      message(error.message + (mergedCount ? " Os arquivos já processados foram mantidos." : ""), true);
    } finally {
      busy = false;
      if (mergeInput) mergeInput.value = "";
      updateSelectionSummary();
    }
  }

  mergeInput?.addEventListener("change", async () => {
    const files = Array.from(mergeInput.files || []);
    if (!files.length) return;
    await mergeSelectedFiles(files);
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


  async function organizePages(action, details = {}) {
    if (!sessionToken || busy) return;
    busy = true;
    updateSelectionSummary();
    message("Aplicando alteração às páginas...");
    try {
      const response = await fetch("/api/pdf-tools/" + sessionToken + "/organize-pages", {
        method:"POST", headers:{"Content-Type":"application/json"},
        body:JSON.stringify({action, ...details})
      });
      const data = await response.json().catch(() => ({}));
      if (!response.ok) throw new Error(data.detail || "Não foi possível organizar as páginas.");
      pageCount = data.page_count;
      previewRevision += 1;
      selectedPages.clear();
      undoAvailable = true;
      renderPages();
      message(action === "reorder" ? "Ordem das páginas atualizada." :
        action === "rotate" ? "Página girada 90°." :
        action === "duplicate" ? "Página duplicada." : "Página em branco adicionada.");
    } catch (error) { message(error.message, true); }
    finally { busy = false; updateSelectionSummary(); }
  }

  // Full-page preview: clicking the page image opens a high-resolution view.
  let pagePreviewDialog = null;
  function openPagePreview(index) {
    if (!sessionToken) return;
    if (!pagePreviewDialog) {
      pagePreviewDialog = document.createElement("dialog");
      pagePreviewDialog.className = "pdf-page-preview-dialog";
      pagePreviewDialog.innerHTML = '<button type="button" class="pdf-page-preview-close" aria-label="Fechar visualização">×</button><img alt=""><p></p>';
      pagePreviewDialog.style.cssText = "width:min(96vw,1400px);height:min(96vh,1000px);max-width:none;max-height:none;padding:48px 18px 18px;border:1px solid #d8d2c7;border-radius:12px;background:#20211f;color:#fff;box-shadow:0 24px 80px #0008;overflow:hidden;text-align:center";
      const style = document.createElement("style");
      style.textContent = ".pdf-page-preview-dialog::backdrop{background:#10100fee}.pdf-page-preview-dialog img{width:100%;height:calc(100% - 28px);object-fit:contain}.pdf-page-preview-dialog p{margin:6px 0 0;font:12px Arial,sans-serif;color:#eee}.pdf-page-preview-close{position:absolute;right:12px;top:8px;border:0;background:transparent;color:#fff;font-size:30px;cursor:pointer}";
      document.head.append(style);
      pagePreviewDialog.querySelector("button").addEventListener("click", () => pagePreviewDialog.close());
      pagePreviewDialog.addEventListener("click", event => {
        if (event.target === pagePreviewDialog) pagePreviewDialog.close();
      });
      document.body.append(pagePreviewDialog);
    }
    const image = pagePreviewDialog.querySelector("img");
    image.alt = "Página " + (index + 1) + " em tela cheia";
    image.src = "/api/pdf-tools/" + sessionToken + "/pages/" + index + "/thumbnail?full=true&revision=" + previewRevision;
    pagePreviewDialog.querySelector("p").textContent = "Página " + (index + 1) + " · clique fora ou pressione Esc para fechar";
    pagePreviewDialog.showModal();
  }

  grid?.addEventListener("click", event => {
    const button = event.target.closest("button[data-page-action]");
    if (!button) return;
    event.preventDefault();
    organizePages(button.dataset.pageAction, {index:Number(button.dataset.pageIndex)});
  });

  let dragOrder = null;
  let draggedTile = null;
  let dragPlaceholder = null;
  let lastPointer = null;
  let dragFrame = 0;

  function updateTileIndexes() {
    Array.from(grid.children).filter(tile => tile !== dragPlaceholder).forEach((tile, index) => {
      tile.dataset.pageIndex = String(index);
      const number = tile.querySelector(".pdf-page-thumb-footer > span");
      if (number) number.textContent = "Página " + (index + 1);
      const checkbox = tile.querySelector("input[data-page-index]");
      if (checkbox) checkbox.dataset.pageIndex = String(index);
      tile.querySelectorAll("button[data-page-index]").forEach(button => button.dataset.pageIndex = String(index));
      const image = tile.querySelector("img");
      if (image) image.alt = "Prévia da página " + (index + 1);
    });
  }
  function clearDrag() {
    if (dragFrame) cancelAnimationFrame(dragFrame);
    dragFrame = 0; dragOrder = null; draggedTile = null; lastPointer = null;
    dragPlaceholder?.remove(); dragPlaceholder = null;
    grid.querySelectorAll(".dragging").forEach(tile => tile.classList.remove("dragging"));
    updateTileIndexes();
  }
  grid?.addEventListener("dragstart", event => {
    const tile = event.target.closest(".pdf-page-thumb");
    if (!tile || event.target.closest("button,input")) { event.preventDefault(); return; }
    const index = Number(tile.dataset.pageIndex);
    dragOrder = Array.from({length:pageCount}, (_, i) => i);
    draggedTile = tile;
    dragPlaceholder = tile.cloneNode(true);
    dragPlaceholder.classList.add("drag-placeholder");
    dragPlaceholder.classList.remove("dragging","selected");
    dragPlaceholder.querySelectorAll("button,input").forEach(el => el.remove());
    tile.classList.add("dragging");
    tile.after(dragPlaceholder);
    event.dataTransfer.effectAllowed = "move";
    event.dataTransfer.setData("text/plain", String(index));
  });
  grid?.addEventListener("dragover", event => {
    if (!dragOrder || !draggedTile) return;
    event.preventDefault();
    event.dataTransfer.dropEffect = "move";
    lastPointer = {x:event.clientX,y:event.clientY};
    if (dragFrame) return;
    dragFrame = requestAnimationFrame(() => {
      dragFrame = 0;
      if (!lastPointer || !dragPlaceholder) return;
      const tiles = Array.from(grid.querySelectorAll(".pdf-page-thumb:not(.dragging)"));
      const target = tiles.find(tile => {
        const r=tile.getBoundingClientRect();
        return lastPointer.y >= r.top && lastPointer.y <= r.bottom && lastPointer.x >= r.left && lastPointer.x <= r.right;
      });
      if (!target) return;
      const r=target.getBoundingClientRect();
      const after = lastPointer.y > r.top+r.height/2;
      const reference = after ? target.nextSibling : target;
      if (reference !== dragPlaceholder) grid.insertBefore(dragPlaceholder, reference);
      updateTileIndexes();
    });
  });
  grid?.addEventListener("drop", event => {
    if (!dragOrder || !draggedTile || !dragPlaceholder) return;
    event.preventDefault();
    const order = Array.from(grid.children)
      .filter(tile => tile.classList.contains("pdf-page-thumb"))
      .map(tile => Number(tile.dataset.pageIndex));
    const original = Array.from({length:pageCount}, (_,i)=>i);
    // Placeholder's current position determines where the source page moves.
    const targetIndex = Array.from(grid.children).indexOf(dragPlaceholder);
    const sourceIndex = Number(draggedTile.dataset.pageIndex);
    const finalOrder = original.slice();
    const [moved] = finalOrder.splice(sourceIndex,1);
    finalOrder.splice(Math.max(0,Math.min(targetIndex,pageCount-1)),0,moved);
    clearDrag();
    if (finalOrder.some((value,index)=>value!==index)) organizePages("reorder",{order:finalOrder});
  });
  grid?.addEventListener("dragend", clearDrag);
  addBlankButton?.addEventListener("click", () => organizePages("blank", {index:null}));
  const coverInput = document.createElement("input");
  coverInput.type = "file"; coverInput.accept = "image/jpeg,image/png,image/webp"; coverInput.multiple = true; coverInput.hidden = true;
  const coverButton = document.createElement("button");
  coverButton.type = "button"; coverButton.className = "secondary-button"; coverButton.textContent = "Adicionar páginas com imagens";
  addBlankButton?.after(coverInput, coverButton);
  coverButton.addEventListener("click", () => {
    if (!sessionToken) { message("Importe um PDF antes de adicionar imagens.", true); return; }
    if (busy || pageCount >= MAX_PAGES) return;
    coverInput.click();
  });
  coverInput.addEventListener("change", async () => {
    const files = Array.from(coverInput.files || []);
    coverInput.value = "";
    if (!files.length || !sessionToken || busy) return;
    if (pageCount + files.length > MAX_PAGES) { message("A operação ultrapassa o limite de 2.000 páginas.", true); return; }
    busy = true; coverButton.disabled = true; updateSelectionSummary();
    message("Adicionando imagens como páginas...");
    try {
      const form = new FormData();
      files.forEach(file => form.append("files", file));
      const response = await fetch("/api/pdf-tools/" + sessionToken + "/image-pages", {method:"POST", body:form});
      const data = await response.json().catch(() => ({}));
      if (!response.ok) throw Error(data.detail || "Não foi possível adicionar as imagens.");
      pageCount = data.page_count; previewRevision++; selectedPages.clear(); undoAvailable = true;
      renderPages();
      message(data.added_pages + " página(s) adicionada(s) no início. Arraste para mudar a posição.");
    } catch (error) { message(error.message, true); }
    finally { busy = false; coverButton.disabled = false; updateSelectionSummary(); }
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
    if (!sessionToken || selectedPages.size === 0) {
      message("Selecione ao menos uma página para excluir.", true);
      return;
    }
    if (selectedPages.size >= pageCount) {
      message("O PDF precisa manter pelo menos uma página.", true);
      return;
    }
    const pages = Array.from(selectedPages).sort((a,b) => a-b);
    const displayPages = pages.map(index => index + 1);
    const preview = displayPages.length > 12
      ? displayPages.slice(0, 12).join(", ") + " e mais " + (displayPages.length - 12)
      : displayPages.join(", ");
    if (!window.confirm("Excluir " + pages.length + (pages.length === 1 ? " página" : " páginas") +
      " (" + preview + ") desta prévia? Você poderá revisar e desfazer antes de baixar.")) return;

    busy = true;
    deleteButton.disabled = true;
    selectAllButton.disabled = true;
    clearButton.disabled = true;
    message("Atualizando a prévia sem gerar um arquivo para download...");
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
      const data = await response.json();
      pageCount = data.remaining_pages;
      previewRevision += 1;
      selectedPages.clear();
      undoAvailable = true;
      renderPages();
      message(data.removed_pages + (data.removed_pages === 1 ? " página excluída da prévia. " : " páginas excluídas da prévia. ") +
        "Você pode revisar, excluir outras páginas ou desfazer.");
    } catch (error) {
      message(error.message, true);
    } finally {
      busy = false;
      updateSelectionSummary();
    }
  });

  undoButton?.addEventListener("click", async () => {
    if (!sessionToken || !undoAvailable) return;
    busy = true;
    updateSelectionSummary();
    message("Desfazendo a última exclusão...");
    try {
      const response = await fetch("/api/pdf-tools/" + sessionToken + "/undo", {method:"POST"});
      const data = await response.json().catch(() => ({}));
      if (!response.ok) throw new Error(data.detail || "Não foi possível desfazer a exclusão.");
      pageCount = data.page_count;
      previewRevision += 1;
      undoAvailable = data.undo_available;
      selectedPages.clear();
      renderPages();
      message("Última exclusão desfeita. A prévia foi atualizada.");
    } catch (error) {
      message(error.message, true);
    } finally {
      busy = false;
      updateSelectionSummary();
    }
  });

  const imageStepButton=document.createElement("button");
  imageStepButton.type="button";
  imageStepButton.className="secondary-button";
  imageStepButton.textContent="Prosseguir para compressão da capa";
  exportButton?.after(imageStepButton);
  imageStepButton.addEventListener("click",()=>{
    if(!window.editorialCoverFile){message("Nenhuma imagem de capa foi carregada nesta sessão.",true);return;}
    document.dispatchEvent(new CustomEvent("editorial:compress-cover",{detail:{file:window.editorialCoverFile}}));
    dialog.close();
  });
  exportButton?.addEventListener("click", async () => {
    if (!sessionToken || pageCount < 1) {
      message("Não é possível exportar sem páginas.", true);
      return;
    }
    busy = true;
    updateSelectionSummary();
    message("Preparando o PDF final...");
    try {
      const response = await fetch("/api/pdf-tools/" + sessionToken + "/export");
      if (!response.ok) {
        const error = await response.json().catch(() => ({}));
        throw new Error(error.detail || "Não foi possível exportar o PDF.");
      }
      const blob = await response.blob();
      const finalPdfName=originalFilename+"-organizado.pdf";
      window.editorialFinalPdf=new File([blob],finalPdfName,{type:"application/pdf",lastModified:Date.now()});
      window.editorialFinalPdfMetadata=window.getEditorialBookMetadata?.()||null;
      message("PDF pronto para baixar · " + (blob.size / 1048576).toFixed(2).replace(".", ",") + " MB.");
      const url = URL.createObjectURL(blob);
      const anchor = document.createElement("a");
      anchor.href = url;
      anchor.download = finalPdfName;
      document.body.append(anchor);
      anchor.click();
      anchor.remove();
      URL.revokeObjectURL(url);
      message("PDF baixado · " + (blob.size / 1048576).toFixed(2).replace(".", ",") + " MB · " + pageCount + (pageCount === 1 ? " página." : " páginas."));
    } catch (error) {
      message(error.message, true);
    } finally {
      busy = false;
      updateSelectionSummary();
    }
  });
})();
