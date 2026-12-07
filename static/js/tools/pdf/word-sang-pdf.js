/* =========================================================
   CÔNG CỤ PDF: Chuyển Word sang PDF - word-sang-pdf.js
   Logic: Chuyển đổi tài liệu Word (.docx, .doc) sang PDF chuẩn
   ========================================================= */

let currentSelectedFile = null;
let pdfDownloadUrl = null;
let pdfFileName = null;
let previewAbortController = null;
let previewRequestId = 0;

function restoreWordMockupPreview() {
  if (typeof restoreDefaultMockup === 'function') {
    restoreDefaultMockup('filePreview');
  }
  const container = document.getElementById('filePreview');
  if (!container) return;
  container.innerHTML = `
    <div class="paper-mockup" style="position:relative; display:flex; flex-direction:column; align-items:center; justify-content:center;">
      <div style="font-size:3rem; color:#2b579a; margin-bottom:10px;"><i class="fas fa-file-word"></i></div>
      <div style="font-size:1.8rem; color:#e74c3c;"><i class="fas fa-file-pdf"></i></div>
    </div>
  `;
}

async function renderWordPdfPreview(file) {
  const container = document.getElementById('filePreview');
  if (!container || !file) return;

  if (previewAbortController) {
    previewAbortController.abort();
  }
  previewAbortController = new AbortController();
  const reqId = ++previewRequestId;

  container.innerHTML = `
    <div style="display:flex; flex-direction:column; align-items:center; justify-content:center; gap:8px; height:100%; color:#1e5b9c;">
      <i class="fas fa-spinner fa-spin" style="font-size:1.8rem;"></i>
      <span style="font-size:0.75rem; color:#888;">Đang tạo bản xem trước PDF...</span>
    </div>
  `;

  try {
    const formData = new FormData();
    formData.append('file', file);

    const response = await fetch('/api/word-sang-pdf/preview', {
      method: 'POST',
      body: formData,
      signal: previewAbortController.signal
    });

    if (!response.ok) {
      throw new Error('Preview request failed');
    }

    const pdfBlob = await response.blob();
    if (reqId !== previewRequestId || currentSelectedFile !== file) return;

    const previewName = file.name.replace(/\.(docx|doc)$/i, '') + '.pdf';
    const previewFile = new File([pdfBlob], previewName, { type: 'application/pdf' });

    if (typeof renderPdfFirstPageThumbnail === 'function') {
      renderPdfFirstPageThumbnail(previewFile, 'filePreview');
    } else {
      restoreWordMockupPreview();
    }
  } catch (err) {
    if (err && err.name === 'AbortError') return;
    console.warn('Không thể tạo bản xem trước PDF cho file Word:', err);
    if (reqId === previewRequestId) {
      restoreWordMockupPreview();
    }
  }
}

function initTool() {
  const fileInput = document.getElementById('fileInput');
  const dropZone = document.getElementById('dropZone');

  if (fileInput) {
    fileInput.addEventListener('change', function() {
      if (this.files && this.files[0]) {
        handleFileSelected(this.files[0]);
      }
    });
  }

  if (dropZone) {
    dropZone.addEventListener('dragover', function(e) {
      e.preventDefault();
      dropZone.classList.add('dragover');
    });

    dropZone.addEventListener('dragleave', function() {
      dropZone.classList.remove('dragover');
    });

    dropZone.addEventListener('drop', function(e) {
      e.preventDefault();
      dropZone.classList.remove('dragover');
      if (e.dataTransfer.files && e.dataTransfer.files[0]) {
        handleFileSelected(e.dataTransfer.files[0]);
      }
    });
  }
}

function handleFileSelected(file) {
  const lowerName = file.name.toLowerCase();
  if (!lowerName.endsWith('.docx') && !lowerName.endsWith('.doc')) {
    alert('Vui lòng chọn tệp tài liệu Word (.docx, .doc)!');
    return;
  }

  currentSelectedFile = file;
  pdfDownloadUrl = null;
  pdfFileName = null;

  const sizeKb = (file.size / 1024).toFixed(1);
  const sizeMb = (file.size / (1024 * 1024)).toFixed(2);
  const displaySize = file.size >= 1024 * 1024 ? sizeMb + ' MB' : sizeKb + ' KB';

  const nameEl = document.getElementById('selectedFileName');
  const sizeEl = document.getElementById('selectedFileSize');
  const summaryNameEl = document.getElementById('summaryFileName');

  if (nameEl) nameEl.textContent = file.name;
  if (sizeEl) sizeEl.textContent = 'Dung lượng: ' + displaySize;
  if (summaryNameEl) summaryNameEl.textContent = file.name;

  const uploadPanel = document.getElementById('uploadPanel');
  const toolWorkspace = document.getElementById('toolWorkspace');
  const downloadCard = document.getElementById('downloadCard');
  const toolHero = document.getElementById('toolHero');
  const toolContainer = document.getElementById('toolContainer');

  if (toolHero) toolHero.classList.add('sr-only');
  if (toolContainer) toolContainer.classList.add('aligned-left');
  if (uploadPanel) uploadPanel.style.display = 'none';
  if (downloadCard) downloadCard.classList.remove('show');
  if (toolWorkspace) {
    toolWorkspace.classList.add('active');
    toolWorkspace.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
  }

  renderWordPdfPreview(file);
}

async function executeToolAction() {
  if (!currentSelectedFile) {
    alert('Vui lòng chọn một tệp Word trước!');
    return;
  }

  const btn = document.getElementById('btnExecute');
  const originalBtnHtml = btn ? btn.innerHTML : '';
  if (btn) {
    btn.disabled = true;
    btn.innerHTML = '<i class="fas fa-spinner fa-spin" style="margin-right:6px;"></i> Đang chuyển đổi sang PDF...';
  }

  try {
    const formData = new FormData();
    formData.append('file', currentSelectedFile);

    const response = await fetch('/api/word-sang-pdf', {
      method: 'POST',
      body: formData
    });

    const result = await response.json();

    if (!result.success) {
      alert(result.message || 'Chuyển đổi Word sang PDF thất bại. Vui lòng thử lại!');
      if (btn) {
        btn.disabled = false;
        btn.innerHTML = originalBtnHtml;
      }
      return;
    }

    // Chuyển đổi thành công
    pdfDownloadUrl = result.download_url;
    pdfFileName = result.filename || `${currentSelectedFile.name.replace(/\.(docx|doc)$/i, '')}.pdf`;

    if (typeof saveRecentFile === 'function') {
      saveRecentFile({
        name: pdfFileName,
        url: pdfDownloadUrl,
        tool: 'word-sang-pdf',
        date: new Date().toISOString()
      });
    }

    const downloadSuccessTitle = document.getElementById('downloadSuccessTitle');
    const downloadMeta = document.getElementById('downloadMeta');

    if (downloadSuccessTitle) {
      downloadSuccessTitle.textContent = `Tài liệu "${pdfFileName}" đã sẵn sàng lưu về!`;
    }
    if (downloadMeta) {
      downloadMeta.textContent = `Tệp PDF chuẩn (${result.result_size_formatted || ''}) đã được khóa cố định bố cục hoàn tất.`;
    }

    const toolWorkspace = document.getElementById('toolWorkspace');
    const downloadCard = document.getElementById('downloadCard');
    const toolContainer = document.getElementById('toolContainer');

    if (toolContainer) toolContainer.classList.add('aligned-left');
    if (toolWorkspace) toolWorkspace.classList.remove('active');
    if (downloadCard) {
      downloadCard.classList.add('show');
      downloadCard.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
    }

  } catch (err) {
    console.error('Lỗi khi chuyển đổi Word sang PDF:', err);
    alert('Có lỗi mạng khi kết nối máy chủ. Vui lòng thử lại!');
  } finally {
    if (btn) {
      btn.disabled = false;
      btn.innerHTML = originalBtnHtml;
    }
  }
}

function downloadResultFile() {
  if (pdfDownloadUrl) {
    const a = document.createElement('a');
    a.href = pdfDownloadUrl;
    a.download = pdfFileName || 'tai_lieu.pdf';
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
  } else {
    alert('Không tìm thấy liên kết tải về. Vui lòng chuyển đổi lại!');
  }
}

function resetFileSelection() {
  if (previewAbortController) {
    previewAbortController.abort();
    previewAbortController = null;
  }
  previewRequestId++;
  currentSelectedFile = null;
  pdfDownloadUrl = null;
  pdfFileName = null;
  restoreWordMockupPreview();

  const fileInput = document.getElementById('fileInput');
  if (fileInput) fileInput.value = '';

  const uploadPanel = document.getElementById('uploadPanel');
  const toolWorkspace = document.getElementById('toolWorkspace');
  const downloadCard = document.getElementById('downloadCard');
  const toolHero = document.getElementById('toolHero');
  const toolContainer = document.getElementById('toolContainer');

  if (toolHero) toolHero.classList.remove('sr-only');
  if (toolContainer) toolContainer.classList.remove('aligned-left');
  if (downloadCard) downloadCard.classList.remove('show');
  if (toolWorkspace) toolWorkspace.classList.remove('active');
  if (uploadPanel) uploadPanel.style.display = 'block';
}

function toggleFaqItem(element) {
  const faqItem = element.closest('.tool-faq-item');
  if (faqItem) {
    faqItem.classList.toggle('open');
  }
}

document.addEventListener('DOMContentLoaded', initTool);
