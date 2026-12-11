(() => {
  "use strict";

  const state = {
    workspace: "share",
    currentPath: "",
    query: "",
    sortBy: "name",
    order: "asc",
    viewMode: localStorage.getItem("xeonlive_view") || "list",
    entries: [],
    selectedItems: [], // [{ file: File, customName: string, conflictNote: string }]
    activeUploadXhr: null,
  };

  const els = {
    mobileNavBtns: document.querySelectorAll(".bottom-nav-btn[data-mobile-action]"),
    summaryBadge: document.getElementById("summaryBadge"),
    refreshBtn: document.getElementById("refreshBtn"),
    breadcrumbNav: document.getElementById("breadcrumbNav"),
    searchInput: document.getElementById("searchInput"),
    sortSelect: document.getElementById("sortSelect"),
    viewButtons: document.querySelectorAll(".view-btn[data-view]"),
    loadingState: document.getElementById("loadingState"),
    errorState: document.getElementById("errorState"),
    errorMessage: document.getElementById("errorMessage"),
    retryBtn: document.getElementById("retryBtn"),
    emptyState: document.getElementById("emptyState"),
    emptyTitle: document.getElementById("emptyTitle"),
    emptyMessage: document.getElementById("emptyMessage"),
    emptyActions: document.getElementById("emptyActions"),
    fileContainer: document.getElementById("fileContainer"),
    openUploadBtn: document.getElementById("openUploadBtn"),
    openNetworkBtn: document.getElementById("openNetworkBtn"),
    uploadModal: document.getElementById("uploadModal"),
    uploadDropzone: document.getElementById("uploadDropzone"),
    uploadFileInput: document.getElementById("uploadFileInput"),
    pickFilesBtn: document.getElementById("pickFilesBtn"),
    selectedFilesBox: document.getElementById("selectedFilesBox"),
    selectedFilesCount: document.getElementById("selectedFilesCount"),
    selectedFilesList: document.getElementById("selectedFilesList"),
    clearFilesBtn: document.getElementById("clearFilesBtn"),
    uploadProgressBox: document.getElementById("uploadProgressBox"),
    uploadProgressLabel: document.getElementById("uploadProgressLabel"),
    uploadProgressPercent: document.getElementById("uploadProgressPercent"),
    uploadProgressFill: document.getElementById("uploadProgressFill"),
    uploadFeedback: document.getElementById("uploadFeedback"),
    conflictActionsBox: document.getElementById("conflictActionsBox"),
    autoRenameUploadBtn: document.getElementById("autoRenameUploadBtn"),
    startUploadBtn: document.getElementById("startUploadBtn"),
    networkModal: document.getElementById("networkModal"),
    previewModal: document.getElementById("previewModal"),
    previewTitle: document.getElementById("previewTitle"),
    previewMeta: document.getElementById("previewMeta"),
    previewStage: document.getElementById("previewStage"),
    previewOpenTabLink: document.getElementById("previewOpenTabLink"),
    previewDownloadLink: document.getElementById("previewDownloadLink"),
    toastRegion: document.getElementById("toastRegion"),
  };

  function encodePathSegments(relPath) {
    return relPath
      .split("/")
      .map((segment) => encodeURIComponent(segment))
      .join("/");
  }

  function formatBytes(bytes) {
    if (bytes < 1024) return `${bytes} B`;
    const units = ["KB", "MB", "GB", "TB"];
    let size = bytes;
    for (const unit of units) {
      size /= 1024;
      if (size < 1024 || unit === units[units.length - 1]) {
        return `${size.toFixed(1)} ${unit}`;
      }
    }
    return `${bytes} B`;
  }

  function showToast(message, isError = false) {
    const toast = document.createElement("div");
    toast.className = isError ? "toast is-error" : "toast";
    toast.textContent = message;
    els.toastRegion.appendChild(toast);
    window.setTimeout(() => {
      toast.remove();
    }, 3400);
  }

  function setViewMode(mode) {
    state.viewMode = mode === "grid" ? "grid" : "list";
    localStorage.setItem("xeonlive_view", state.viewMode);
    els.fileContainer.dataset.view = state.viewMode;
    els.viewButtons.forEach((btn) => {
      const isActive = btn.dataset.view === state.viewMode;
      btn.classList.toggle("is-active", isActive);
      btn.setAttribute("aria-pressed", String(isActive));
    });
    renderEntries();
  }

  function showBrowserState(mode) {
    els.loadingState.classList.toggle("is-hidden", mode !== "loading");
    els.errorState.classList.toggle("is-hidden", mode !== "error");
    els.emptyState.classList.toggle("is-hidden", mode !== "empty");
    els.fileContainer.classList.toggle("is-hidden", mode !== "ready");
  }

  async function loadDirectory() {
    showBrowserState("loading");
    els.summaryBadge.textContent = "Memuat...";

    const params = new URLSearchParams({
      workspace: "share",
      path: state.currentPath,
      q: state.query,
      sort: state.sortBy,
      order: state.order,
    });

    try {
      const response = await fetch(`/api/files?${params.toString()}`);
      const payload = await response.json();
      if (!response.ok) {
        throw new Error(payload.error || "Gagal membaca direktori.");
      }

      state.entries = payload.entries || [];
      renderBreadcrumbs(payload.breadcrumbs || [{ name: "Root", path: "" }]);
      renderSummary(payload.summary);

      if (state.entries.length === 0) {
        renderEmptyState();
        showBrowserState("empty");
      } else {
        renderEntries();
        showBrowserState("ready");
      }
    } catch (error) {
      els.errorMessage.textContent = error.message || "Tidak dapat terhubung ke server.";
      els.summaryBadge.textContent = "Gagal memuat";
      showBrowserState("error");
    }
  }

  function renderSummary(summary) {
    if (!summary) {
      els.summaryBadge.textContent = "0 item";
      return;
    }
    const parts = [];
    if (summary.folders > 0) parts.push(`${summary.folders} folder`);
    parts.push(`${summary.files} file`);
    if (summary.files > 0 && summary.formatted_total_size) {
      parts.push(summary.formatted_total_size);
    }
    els.summaryBadge.textContent = parts.join(" | ");
  }

  function renderBreadcrumbs(crumbs) {
    els.breadcrumbNav.innerHTML = "";
    crumbs.forEach((crumb, index) => {
      if (index > 0) {
        const sep = document.createElement("span");
        sep.className = "crumb-sep";
        sep.textContent = "/";
        sep.setAttribute("aria-hidden", "true");
        els.breadcrumbNav.appendChild(sep);
      }

      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "crumb-btn";
      btn.textContent = crumb.name;
      const isCurrent = index === crumbs.length - 1;
      if (isCurrent) {
        btn.classList.add("is-current");
        btn.setAttribute("aria-current", "location");
      } else {
        btn.addEventListener("click", () => {
          state.currentPath = crumb.path;
          loadDirectory();
        });
      }
      els.breadcrumbNav.appendChild(btn);
    });
  }

  function renderEmptyState() {
    els.emptyActions.innerHTML = "";
    if (state.query.trim()) {
      els.emptyTitle.textContent = "Tidak ada file yang cocok";
      els.emptyMessage.textContent = `Pencarian "${state.query}" tidak menemukan hasil di folder ini.`;
      const resetBtn = document.createElement("button");
      resetBtn.type = "button";
      resetBtn.className = "btn btn-secondary";
      resetBtn.textContent = "Hapus Pencarian";
      resetBtn.addEventListener("click", () => {
        state.query = "";
        els.searchInput.value = "";
        loadDirectory();
      });
      els.emptyActions.appendChild(resetBtn);
      return;
    }

    els.emptyTitle.textContent = "Folder ini masih kosong";
    els.emptyMessage.textContent = "Tambahkan file ke folder share di PC, lalu klik Segarkan.";
  }

  function badgeLabelForEntry(entry) {
    if (entry.is_dir) return "DIR";
    if (entry.extension) return entry.extension.slice(0, 4).toUpperCase();
    return entry.media_kind.slice(0, 4).toUpperCase();
  }

  function previewUrl(entry) {
    return `/api/preview/share/${encodePathSegments(entry.relative_path)}`;
  }

  function downloadUrl(entry) {
    return `/api/download/share/${encodePathSegments(entry.relative_path)}`;
  }

  function renderEntries() {
    els.fileContainer.innerHTML = "";
    const fragment = document.createDocumentFragment();

    state.entries.forEach((entry) => {
      if (state.viewMode === "grid") {
        fragment.appendChild(buildGridCard(entry));
      } else {
        fragment.appendChild(buildListRow(entry));
      }
    });

    els.fileContainer.appendChild(fragment);
  }

  function buildListRow(entry) {
    const row = document.createElement("div");
    row.className = "file-row";

    const mainBtn = document.createElement("button");
    mainBtn.type = "button";
    mainBtn.className = "file-main";
    mainBtn.addEventListener("click", () => handlePrimaryAction(entry));

    const badge = document.createElement("span");
    badge.className = `file-badge is-${entry.media_kind}`;
    if (!entry.is_dir && entry.media_kind === "image" && entry.previewable) {
      const thumb = document.createElement("img");
      thumb.src = previewUrl(entry);
      thumb.alt = "";
      thumb.loading = "lazy";
      badge.appendChild(thumb);
    } else {
      badge.textContent = badgeLabelForEntry(entry);
    }

    const info = document.createElement("span");
    info.className = "file-info";

    const nameEl = document.createElement("span");
    nameEl.className = "file-name";
    nameEl.textContent = entry.name;

    const subEl = document.createElement("span");
    subEl.className = "file-submeta";
    const kindText = entry.is_dir ? "Folder" : entry.media_kind.toUpperCase();
    subEl.innerHTML = entry.is_dir
      ? `${kindText}<span class="mobile-only-meta"> | ${entry.modified_label}</span>`
      : `${kindText}<span class="mobile-only-meta"> | ${entry.formatted_size} | ${entry.modified_label}</span>`;

    info.append(nameEl, subEl);
    mainBtn.append(badge, info);

    const desktopMeta = document.createElement("div");
    desktopMeta.className = "file-desktop-meta";
    const sizeSpan = document.createElement("span");
    sizeSpan.textContent = entry.formatted_size;
    const dateSpan = document.createElement("span");
    dateSpan.textContent = entry.modified_label;
    desktopMeta.append(sizeSpan, dateSpan);

    const actions = document.createElement("div");
    actions.className = "file-actions";

    if (entry.is_dir) {
      const openBtn = document.createElement("button");
      openBtn.type = "button";
      openBtn.className = "btn btn-secondary btn-sm";
      openBtn.textContent = "Buka";
      openBtn.addEventListener("click", () => openFolder(entry.relative_path));
      actions.appendChild(openBtn);
    } else {
      if (entry.previewable) {
        const viewBtn = document.createElement("button");
        viewBtn.type = "button";
        viewBtn.className = "btn btn-secondary btn-sm";
        viewBtn.textContent = "Lihat";
        viewBtn.addEventListener("click", () => openPreviewModal(entry));
        actions.appendChild(viewBtn);
      }
      const dlLink = document.createElement("a");
      dlLink.className = "btn btn-primary btn-sm";
      dlLink.href = downloadUrl(entry);
      dlLink.download = entry.name;
      dlLink.textContent = "Unduh";
      actions.appendChild(dlLink);
    }

    row.append(mainBtn, desktopMeta, actions);
    return row;
  }

  function buildGridCard(entry) {
    const card = document.createElement("article");
    card.className = "file-card";

    const previewBtn = document.createElement("button");
    previewBtn.type = "button";
    previewBtn.className = "card-preview-btn";
    previewBtn.setAttribute("aria-label", entry.is_dir ? `Buka folder ${entry.name}` : `Lihat ${entry.name}`);
    previewBtn.addEventListener("click", () => handlePrimaryAction(entry));

    if (!entry.is_dir && entry.media_kind === "image" && entry.previewable) {
      const img = document.createElement("img");
      img.src = previewUrl(entry);
      img.alt = entry.name;
      img.loading = "lazy";
      previewBtn.appendChild(img);
    } else {
      previewBtn.textContent = badgeLabelForEntry(entry);
    }

    const body = document.createElement("div");
    body.className = "card-body";

    const title = document.createElement("h3");
    title.className = "card-title";
    title.textContent = entry.name;
    title.title = entry.name;

    const meta = document.createElement("p");
    meta.className = "card-meta";
    meta.textContent = entry.is_dir
      ? `Folder | ${entry.modified_label}`
      : `${entry.formatted_size} | ${entry.modified_label}`;

    const actions = document.createElement("div");
    actions.className = "card-actions";

    if (entry.is_dir) {
      const openBtn = document.createElement("button");
      openBtn.type = "button";
      openBtn.className = "btn btn-secondary";
      openBtn.textContent = "Buka Folder";
      openBtn.addEventListener("click", () => openFolder(entry.relative_path));
      actions.appendChild(openBtn);
    } else {
      if (entry.previewable) {
        const viewBtn = document.createElement("button");
        viewBtn.type = "button";
        viewBtn.className = "btn btn-secondary";
        viewBtn.textContent = "Lihat";
        viewBtn.addEventListener("click", () => openPreviewModal(entry));
        actions.appendChild(viewBtn);
      }
      const dlLink = document.createElement("a");
      dlLink.className = "btn btn-primary";
      dlLink.href = downloadUrl(entry);
      dlLink.download = entry.name;
      dlLink.textContent = "Unduh";
      actions.appendChild(dlLink);
    }

    body.append(title, meta, actions);
    card.append(previewBtn, body);
    return card;
  }

  function handlePrimaryAction(entry) {
    if (entry.is_dir) {
      openFolder(entry.relative_path);
      return;
    }
    if (entry.previewable) {
      openPreviewModal(entry);
      return;
    }
    window.location.href = downloadUrl(entry);
  }

  function openFolder(relativePath) {
    state.currentPath = relativePath;
    state.query = "";
    els.searchInput.value = "";
    loadDirectory();
  }

  /* Modal helpers */
  function openModal(modalEl) {
    modalEl.classList.remove("is-hidden");
    document.body.style.overflow = "hidden";
  }

  function closeModal(modalEl) {
    if (modalEl === els.uploadModal && state.activeUploadXhr) {
      state.activeUploadXhr.abort();
      state.activeUploadXhr = null;
    }
    if (modalEl === els.previewModal) {
      els.previewStage.innerHTML = "";
    }
    modalEl.classList.add("is-hidden");
    const anyOpen = document.querySelector(".modal-backdrop:not(.is-hidden)");
    if (!anyOpen) {
      document.body.style.overflow = "";
    }
  }

  /* Preview */
  async function openPreviewModal(entry) {
    const src = previewUrl(entry);
    const dl = downloadUrl(entry);
    els.previewTitle.textContent = entry.name;
    els.previewMeta.textContent = `${entry.formatted_size} | ${entry.modified_label}`;
    els.previewOpenTabLink.href = src;
    els.previewDownloadLink.href = dl;
    els.previewDownloadLink.download = entry.name;
    els.previewStage.innerHTML = "";

    if (entry.media_kind === "video") {
      const video = document.createElement("video");
      video.controls = true;
      video.playsInline = true;
      video.preload = "metadata";
      video.src = src;
      els.previewStage.appendChild(video);
    } else if (entry.media_kind === "image") {
      const img = document.createElement("img");
      img.src = src;
      img.alt = entry.name;
      els.previewStage.appendChild(img);
    } else if (entry.media_kind === "audio") {
      const audio = document.createElement("audio");
      audio.controls = true;
      audio.src = src;
      els.previewStage.appendChild(audio);
    } else if (entry.extension === "pdf") {
      const frame = document.createElement("iframe");
      frame.src = src;
      frame.title = entry.name;
      els.previewStage.appendChild(frame);
    } else {
      const pre = document.createElement("pre");
      pre.className = "preview-text";
      pre.textContent = "Memuat isi file teks...";
      els.previewStage.appendChild(pre);
      try {
        const res = await fetch(src);
        const text = await res.text();
        pre.textContent = text.slice(0, 120000);
      } catch (_err) {
        pre.textContent = "Gagal memuat isi file teks.";
      }
    }

    openModal(els.previewModal);
  }

  /* Upload */
  function openUploadModal() {
    resetUploadFeedback();
    openModal(els.uploadModal);
  }

  function resetUploadFeedback() {
    els.uploadFeedback.textContent = "";
    els.uploadFeedback.className = "form-feedback is-hidden";
    els.conflictActionsBox.classList.add("is-hidden");
    els.uploadProgressBox.classList.add("is-hidden");
    els.uploadProgressFill.style.width = "0%";
    els.uploadProgressPercent.textContent = "0%";
  }

  function addSelectedFiles(fileList) {
    const incoming = Array.from(fileList || []);
    if (incoming.length === 0) return;
    incoming.forEach((file) => {
      state.selectedItems.push({
        file,
        customName: file.name,
        conflictNote: "",
      });
    });
    resetUploadFeedback();
    renderSelectedFiles();
  }

  function renderSelectedFiles() {
    const items = state.selectedItems;
    els.selectedFilesList.innerHTML = "";
    if (items.length === 0) {
      els.selectedFilesBox.classList.add("is-hidden");
      els.startUploadBtn.disabled = true;
      return;
    }

    const totalSize = items.reduce((sum, item) => sum + item.file.size, 0);
    els.selectedFilesCount.textContent = `${items.length} file dipilih (${formatBytes(totalSize)})`;

    items.forEach((item, index) => {
      const li = document.createElement("li");
      if (item.conflictNote) {
        li.classList.add("has-conflict");
      }

      const row = document.createElement("div");
      row.className = "selected-item-row";

      const nameInput = document.createElement("input");
      nameInput.type = "text";
      nameInput.className = "rename-input";
      nameInput.value = item.customName;
      nameInput.setAttribute("aria-label", `Nama file untuk ${item.file.name}`);
      nameInput.addEventListener("input", () => {
        item.customName = nameInput.value;
        if (item.conflictNote) {
          item.conflictNote = "";
          li.classList.remove("has-conflict");
          const noteEl = li.querySelector(".conflict-note");
          if (noteEl) noteEl.remove();
        }
      });

      const removeBtn = document.createElement("button");
      removeBtn.type = "button";
      removeBtn.className = "remove-file-btn";
      removeBtn.setAttribute("aria-label", `Hapus ${item.customName} dari daftar`);
      removeBtn.innerHTML = "&times;";
      removeBtn.addEventListener("click", () => {
        state.selectedItems.splice(index, 1);
        resetUploadFeedback();
        renderSelectedFiles();
      });

      row.append(nameInput, removeBtn);

      const meta = document.createElement("div");
      meta.className = "selected-item-meta";

      const sizeSpan = document.createElement("span");
      sizeSpan.textContent = formatBytes(item.file.size);
      meta.appendChild(sizeSpan);

      if (item.conflictNote) {
        const noteSpan = document.createElement("span");
        noteSpan.className = "conflict-note";
        noteSpan.textContent = item.conflictNote;
        meta.appendChild(noteSpan);
      }

      li.append(row, meta);
      els.selectedFilesList.appendChild(li);
    });

    els.selectedFilesBox.classList.remove("is-hidden");
    els.startUploadBtn.disabled = false;
  }

  function startUpload(conflictAction = "reject") {
    if (state.selectedItems.length === 0 || state.activeUploadXhr) return;

    const hasEmptyName = state.selectedItems.some((item) => !item.customName.trim());
    if (hasEmptyName) {
      els.uploadFeedback.textContent = "Nama file tidak boleh kosong.";
      els.uploadFeedback.className = "form-feedback is-error";
      return;
    }

    resetUploadFeedback();
    state.selectedItems.forEach((item) => {
      item.conflictNote = "";
    });

    const formData = new FormData();
    formData.append("workspace", "upload");
    formData.append("conflict_action", conflictAction);
    state.selectedItems.forEach((item) => {
      formData.append("files", item.file, item.file.name);
      formData.append("custom_names", item.customName.trim());
    });

    const xhr = new XMLHttpRequest();
    state.activeUploadXhr = xhr;
    els.startUploadBtn.disabled = true;
    els.autoRenameUploadBtn.disabled = true;
    els.uploadProgressBox.classList.remove("is-hidden");
    els.uploadProgressLabel.textContent = `Mengunggah ${state.selectedItems.length} file...`;

    xhr.upload.addEventListener("progress", (event) => {
      if (!event.lengthComputable) return;
      const percent = Math.round((event.loaded / event.total) * 100);
      els.uploadProgressFill.style.width = `${percent}%`;
      els.uploadProgressPercent.textContent = `${percent}%`;
    });

    xhr.addEventListener("load", () => {
      state.activeUploadXhr = null;
      els.autoRenameUploadBtn.disabled = false;

      let payload = {};
      try {
        payload = JSON.parse(xhr.responseText || "{}");
      } catch (_err) {
        payload = {};
      }

      if (xhr.status >= 200 && xhr.status < 300) {
        els.uploadProgressFill.style.width = "100%";
        els.uploadProgressPercent.textContent = "100%";
        const savedNames = (payload.uploaded || []).map((f) => f.name).join(", ");
        els.uploadFeedback.textContent = savedNames
          ? `${payload.message} (${savedNames})`
          : (payload.message || "Upload berhasil.");
        els.uploadFeedback.className = "form-feedback is-success";
        state.selectedItems = [];
        els.uploadFileInput.value = "";
        renderSelectedFiles();
        showToast(payload.message || "File berhasil diunggah.");
        return;
      }

      if (xhr.status === 409 && Array.isArray(payload.conflicts)) {
        payload.conflicts.forEach((conflict) => {
          const target = state.selectedItems[conflict.index];
          if (target) {
            target.conflictNote =
              conflict.reason === "duplicate_in_batch"
                ? "Nama duplikat di daftar kirim"
                : `Sudah ada (saran: ${conflict.suggested_name})`;
          }
        });
        renderSelectedFiles();
        els.uploadFeedback.textContent = payload.error || "File dengan nama tersebut sudah ada.";
        els.uploadFeedback.className = "form-feedback is-error";
        els.conflictActionsBox.classList.remove("is-hidden");
        els.startUploadBtn.disabled = false;
        return;
      }

      els.uploadFeedback.textContent = payload.error || "Upload gagal diproses server.";
      els.uploadFeedback.className = "form-feedback is-error";
      els.startUploadBtn.disabled = false;
    });

    xhr.addEventListener("error", () => {
      state.activeUploadXhr = null;
      els.autoRenameUploadBtn.disabled = false;
      els.uploadFeedback.textContent = "Koneksi terputus saat mengunggah file.";
      els.uploadFeedback.className = "form-feedback is-error";
      els.startUploadBtn.disabled = false;
    });

    xhr.addEventListener("abort", () => {
      state.activeUploadXhr = null;
      els.autoRenameUploadBtn.disabled = false;
      els.uploadFeedback.textContent = "Pengiriman dibatalkan.";
      els.uploadFeedback.className = "form-feedback is-error";
      els.startUploadBtn.disabled = state.selectedItems.length === 0;
    });

    xhr.open("POST", "/api/upload");
    xhr.send(formData);
  }

  /* Copy LAN URL with HTTP non-secure fallback */
  async function copyToClipboard(text) {
    if (navigator.clipboard && window.isSecureContext) {
      await navigator.clipboard.writeText(text);
      return;
    }
    const helper = document.createElement("textarea");
    helper.value = text;
    helper.style.position = "fixed";
    helper.style.opacity = "0";
    document.body.appendChild(helper);
    helper.focus();
    helper.select();
    document.execCommand("copy");
    helper.remove();
  }

  /* Event listeners */
  function bindEvents() {
    els.mobileNavBtns.forEach((btn) => {
      btn.addEventListener("click", () => {
        const action = btn.dataset.mobileAction;
        if (action === "share") {
          state.currentPath = "";
          loadDirectory();
        }
        if (action === "upload-modal") openUploadModal();
        if (action === "network") openModal(els.networkModal);
      });
    });

    els.openUploadBtn.addEventListener("click", openUploadModal);
    els.openNetworkBtn.addEventListener("click", () => openModal(els.networkModal));
    els.refreshBtn.addEventListener("click", loadDirectory);
    els.retryBtn.addEventListener("click", loadDirectory);

    let searchTimer = null;
    els.searchInput.addEventListener("input", () => {
      window.clearTimeout(searchTimer);
      searchTimer = window.setTimeout(() => {
        state.query = els.searchInput.value;
        loadDirectory();
      }, 220);
    });

    els.sortSelect.addEventListener("change", () => {
      const [sortBy, order] = els.sortSelect.value.split(":");
      state.sortBy = sortBy || "name";
      state.order = order || "asc";
      loadDirectory();
    });

    els.viewButtons.forEach((btn) => {
      btn.addEventListener("click", () => setViewMode(btn.dataset.view));
    });

    els.pickFilesBtn.addEventListener("click", (event) => {
      event.stopPropagation();
      els.uploadFileInput.click();
    });

    els.uploadDropzone.addEventListener("click", () => els.uploadFileInput.click());
    els.uploadDropzone.addEventListener("keydown", (event) => {
      if (event.key === "Enter" || event.key === " ") {
        event.preventDefault();
        els.uploadFileInput.click();
      }
    });

    els.uploadDropzone.addEventListener("dragover", (event) => {
      event.preventDefault();
      els.uploadDropzone.classList.add("is-dragover");
    });

    els.uploadDropzone.addEventListener("dragleave", () => {
      els.uploadDropzone.classList.remove("is-dragover");
    });

    els.uploadDropzone.addEventListener("drop", (event) => {
      event.preventDefault();
      els.uploadDropzone.classList.remove("is-dragover");
      addSelectedFiles(event.dataTransfer.files);
    });

    els.uploadFileInput.addEventListener("change", () => {
      addSelectedFiles(els.uploadFileInput.files);
      els.uploadFileInput.value = "";
    });

    els.clearFilesBtn.addEventListener("click", () => {
      state.selectedItems = [];
      renderSelectedFiles();
      resetUploadFeedback();
    });

    els.startUploadBtn.addEventListener("click", () => startUpload("reject"));
    els.autoRenameUploadBtn.addEventListener("click", () => startUpload("rename"));

    document.querySelectorAll("[data-close-modal]").forEach((btn) => {
      btn.addEventListener("click", () => {
        const modal = document.getElementById(btn.dataset.closeModal);
        if (modal) closeModal(modal);
      });
    });

    document.querySelectorAll(".modal-backdrop").forEach((backdrop) => {
      backdrop.addEventListener("click", (event) => {
        if (event.target === backdrop) {
          closeModal(backdrop);
        }
      });
    });

    document.addEventListener("keydown", (event) => {
      if (event.key !== "Escape") return;
      const openModals = document.querySelectorAll(".modal-backdrop:not(.is-hidden)");
      if (openModals.length > 0) {
        closeModal(openModals[openModals.length - 1]);
      }
    });

    document.querySelectorAll(".copy-url-btn").forEach((btn) => {
      btn.addEventListener("click", async () => {
        const url = btn.dataset.copyUrl;
        try {
          await copyToClipboard(url);
          showToast(`Alamat ${url} berhasil disalin.`);
        } catch (_err) {
          showToast("Gagal menyalin alamat. Salin secara manual.", true);
        }
      });
    });
  }

  function init() {
    bindEvents();
    setViewMode(state.viewMode);
    loadDirectory();
  }

  init();
})();
