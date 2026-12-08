/* =========================================================
   TXT TOOL COMMON UTILITIES - TXT-TOOL.JS
   Quản lý tải file, kéo thả, xem trước văn bản, gọi API backend /txt/api/<slug>
   và tải kết quả từ /txt/download/<task_id>/<filename>
   ========================================================= */

let selectedTxtFiles = [];
let currentTxtDownloadUrl = null;
let currentTxtDownloadName = 'ket-qua.txt';

function toggleFaqItem(el) {
  const parent = el.closest('.tool-faq-item');
  if (parent) parent.classList.toggle('open');
}

function updateLiveStats() {
  const txtArea = document.getElementById('txtContent');
  const statsEl = document.getElementById('txtLiveStats');
  if (!txtArea || !statsEl) return;
  const val = txtArea.value;
  const lines = val ? val.split(/\r?\n/).length : 0;
  statsEl.textContent = `${lines} dòng · ${val.length} ký tự`;
}

function showTxtWorkspace() {
  const toolHero = document.getElementById('toolHero');
  const toolContainer = document.getElementById('toolContainer');
  const uploadPanel = document.getElementById('uploadPanel');
  const downloadCard = document.getElementById('downloadCard');
  const ws = document.getElementById('toolWorkspace');

  if (toolHero) toolHero.classList.add('sr-only');
  if (toolContainer) toolContainer.classList.add('aligned-left');
  if (uploadPanel) uploadPanel.style.display = 'none';
  if (downloadCard) {
    downloadCard.classList.remove('show');
    downloadCard.style.display = 'none';
  }
  if (ws) {
    ws.classList.add('active');
    ws.style.display = 'flex';
  }
}

function renderSelectedFilePills() {
  const listEl = document.getElementById('txtFilesList');
  const badgeEl = document.getElementById('floatingFileCount');
  if (badgeEl) badgeEl.textContent = selectedTxtFiles.length;
  if (!listEl) return;

  if (!selectedTxtFiles.length) {
    listEl.innerHTML = '<span class="txt-file-pill"><i class="fas fa-file-alt"></i> Chưa có tệp nào</span>';
    return;
  }

  listEl.innerHTML = selectedTxtFiles.map(f =>
    `<span class="txt-file-pill"><i class="fas fa-file-lines"></i> ${f.name} (${(f.size / 1024).toFixed(1)} KB)</span>`
  ).join('');
}

async function handleTxtFiles(files) {
  const arr = Array.from(files || []);
  if (!arr.length) return;
  selectedTxtFiles = arr;
  renderSelectedFilePills();

  const txtArea = document.getElementById('txtContent');
  const isBinary = Boolean(window.TXT_IS_BINARY);
  if (txtArea && !isBinary) {
    try {
      const contents = await Promise.all(arr.map(f => f.text()));
      txtArea.value = contents.join('\n');
      updateLiveStats();
    } catch (e) {
      txtArea.value = '';
    }
  }
  showTxtWorkspace();
}

function resetFileSelection() {
  selectedTxtFiles = [];
  currentTxtDownloadUrl = null;
  currentTxtDownloadName = 'ket-qua.txt';

  const fileInput = document.getElementById('fileInput');
  if (fileInput) fileInput.value = '';
  const txtArea = document.getElementById('txtContent');
  if (txtArea) txtArea.value = '';
  updateLiveStats();
  renderSelectedFilePills();

  const toolHero = document.getElementById('toolHero');
  const toolContainer = document.getElementById('toolContainer');
  const uploadPanel = document.getElementById('uploadPanel');
  const downloadCard = document.getElementById('downloadCard');
  const ws = document.getElementById('toolWorkspace');

  if (toolHero) toolHero.classList.remove('sr-only');
  if (toolContainer) toolContainer.classList.remove('aligned-left');
  if (ws) {
    ws.classList.remove('active');
    ws.style.display = 'none';
  }
  if (downloadCard) {
    downloadCard.classList.remove('show');
    downloadCard.style.display = 'none';
  }
  if (uploadPanel) uploadPanel.style.display = 'block';
}

function downloadResultFile() {
  if (!currentTxtDownloadUrl) return;
  const a = document.createElement('a');
  a.href = currentTxtDownloadUrl;
  a.download = currentTxtDownloadName;
  document.body.appendChild(a);
  a.click();
  a.remove();
}

async function executeToolAction() {
  const slug = window.TXT_TOOL_SLUG || '';
  const txtArea = document.getElementById('txtContent');
  const textVal = txtArea ? txtArea.value : '';
  const isBinary = Boolean(window.TXT_IS_BINARY);

  if (!selectedTxtFiles.length && (isBinary || !textVal.trim())) {
    alert('Vui lòng chọn tệp để xử lý!');
    return;
  }

  const formData = new FormData();
  selectedTxtFiles.forEach(f => formData.append('files', f));
  if (!isBinary && textVal) {
    formData.append('text_content', textVal);
  }

  const fieldMap = {
    mergeSeparator: 'separator',
    outputFileName: 'output_name',
    splitMode: 'split_mode',
    splitValue: 'split_value',
    txtPassword: 'password',
    lineEnding: 'line_ending',
    csvDelimiter: 'delimiter',
    htmlWrapMode: 'html_mode',
    renamePrefix: 'prefix',
    renameSuffix: 'suffix',
    renameStart: 'start_index'
  };

  Object.keys(fieldMap).forEach(elId => {
    const el = document.getElementById(elId);
    if (el) formData.append(fieldMap[elId], el.value);
  });

  const btn = document.getElementById('btnExecute');
  const originalHtml = btn ? btn.innerHTML : '';
  if (btn) {
    btn.disabled = true;
    btn.innerHTML = '<i class="fas fa-spinner fa-spin" style="margin-right:6px;"></i> Đang xử lý...';
  }

  try {
    const headers = {};
    const token = localStorage.getItem('toolhub_token');
    if (token) headers['Authorization'] = `Bearer ${token}`;

    const res = await fetch(`/txt/api/${slug}`, {
      method: 'POST',
      headers,
      body: formData
    });
    const data = await res.json();
    if (!res.ok || !data.success) {
      throw new Error(data.message || 'Lỗi khi xử lý tệp.');
    }

    currentTxtDownloadUrl = data.download_url;
    currentTxtDownloadName = data.download_name || 'ket-qua.txt';

    const ws = document.getElementById('toolWorkspace');
    const downloadCard = document.getElementById('downloadCard');
    const titleEl = document.getElementById('downloadSuccessTitle');
    const metaEl = document.getElementById('downloadMeta');
    const saveNotice = document.getElementById('saveAccountNotice');

    if (ws) {
      ws.classList.remove('active');
      ws.style.display = 'none';
    }
    if (titleEl && data.message) titleEl.textContent = data.message;
    if (metaEl) {
      const sizeStr = data.data && data.data.result_size_formatted ? ` (${data.data.result_size_formatted})` : '';
      metaEl.innerHTML = `Tệp kết quả: <strong>${currentTxtDownloadName}</strong>${sizeStr} đã sẵn sàng tải xuống.`;
    }
    if (saveNotice) {
      if (data.saved_to_account) {
        saveNotice.style.display = 'block';
        saveNotice.innerHTML = '<i class="fas fa-check-circle"></i> Tệp đã được lưu vào tài khoản của bạn.';
      } else {
        saveNotice.style.display = 'none';
      }
    }
    if (downloadCard) {
      downloadCard.style.display = 'block';
      downloadCard.classList.add('show');
    }
  } catch (err) {
    alert(err.message || 'Có lỗi xảy ra khi xử lý.');
  } finally {
    if (btn) {
      btn.disabled = false;
      btn.innerHTML = originalHtml;
    }
  }
}

document.addEventListener('DOMContentLoaded', function() {
  const dropZone = document.getElementById('dropZone');
  const fileInput = document.getElementById('fileInput');
  const txtArea = document.getElementById('txtContent');

  if (txtArea) {
    txtArea.addEventListener('input', updateLiveStats);
  }
  if (fileInput) {
    fileInput.addEventListener('change', function(e) {
      handleTxtFiles(e.target.files);
    });
  }
  if (dropZone) {
    ['dragenter', 'dragover'].forEach(evtName => {
      dropZone.addEventListener(evtName, function(e) {
        e.preventDefault();
        dropZone.classList.add('dragover');
      });
    });
    ['dragleave', 'drop'].forEach(evtName => {
      dropZone.addEventListener(evtName, function(e) {
        e.preventDefault();
        dropZone.classList.remove('dragover');
      });
    });
    dropZone.addEventListener('drop', function(e) {
      if (e.dataTransfer && e.dataTransfer.files) {
        handleTxtFiles(e.dataTransfer.files);
      }
    });
  }
});
