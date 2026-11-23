/* =========================================================
   CÔNG CỤ PDF: XÓA TRANG PDF - XOA-TRANG-PDF.JS
   Logic chuyên biệt:
   - Hiển thị thumbnail tất cả các trang của tệp PDF đã chọn
   - Nhấp trực tiếp vào trang để đánh dấu xóa / hủy xóa
   - Đồng bộ 2 chiều với ô nhập dải trang và các nút chọn nhanh
   - Hỗ trợ phóng to xem trang và gọi API Backend xử lý thực tế
   ========================================================= */

let currentSelectedFile = null;
let currentPdfDoc = null;
let totalPdfPages = 1;
let deletedPagesSet = new Set();
let currentDownloadUrl = null;
let currentDownloadName = null;

function initTool() {
  const fileInput = document.getElementById('fileInput');
  const dropZone = document.getElementById('dropZone');

  if (fileInput) {
    fileInput.addEventListener('change', function() {
      if (this.files && this.files.length) {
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
      if (e.dataTransfer.files && e.dataTransfer.files.length) {
        handleFileSelected(e.dataTransfer.files[0]);
      }
    });
  }
}

/**
 * Xử lý khi chọn tệp PDF
 */
function handleFileSelected(file) {
  if (!file) return;

  const fileNameLower = file.name.toLowerCase();
  if (!fileNameLower.endsWith('.pdf') && file.type !== 'application/pdf') {
    alert('Vui lòng chỉ chọn 1 tệp tài liệu định dạng PDF (.pdf).');
    return;
  }

  currentSelectedFile = file;
  deletedPagesSet.clear();

  const sizeKb = (file.size / 1024).toFixed(1);
  const sizeMb = (file.size / (1024 * 1024)).toFixed(2);
  const displaySize = file.size >= 1024 * 1024 ? sizeMb + ' MB' : sizeKb + ' KB';

  // Chuyển màn hình sang workspace
  const uploadPanel = document.getElementById('uploadPanel');
  const toolWorkspace = document.getElementById('toolWorkspace');
  const downloadCard = document.getElementById('downloadCard');
  const toolHero = document.getElementById('toolHero');
  const toolContainer = document.getElementById('toolContainer');
  const cardWrap = document.getElementById('fileCardWrap');

  if (toolHero) toolHero.classList.add('sr-only');
  if (toolContainer) toolContainer.classList.add('aligned-left');
  if (uploadPanel) uploadPanel.style.display = 'none';
  if (downloadCard) downloadCard.classList.remove('show');
  if (toolWorkspace) {
    toolWorkspace.classList.add('active');
    toolWorkspace.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
  }

  // Tooltip nổi tự ẩn sau 10s
  const tooltip = document.getElementById('floatingAddTooltip');
  if (tooltip) {
    tooltip.classList.remove('fade-out');
    clearTimeout(window._floatingTooltipTimer);
    window._floatingTooltipTimer = setTimeout(function() {
      tooltip.classList.add('fade-out');
    }, 10000);
  }

  // Hiển thị trạng thái đang đọc tài liệu PDF
  if (cardWrap) {
    cardWrap.innerHTML = `
      <div style="display:flex; flex-direction:column; align-items:center; justify-content:center; gap:12px; padding:60px 20px; width:100%; color:#1e5b9c;">
        <i class="fas fa-spinner fa-spin" style="font-size:2.4rem;"></i>
        <span style="font-size:0.95rem; font-weight:600; color:#333;">Đang tạo hình thu nhỏ từng trang tài liệu (${file.name} - ${displaySize})...</span>
      </div>
    `;
  }

  // Đảm bảo PDF.js worker đã cấu hình
  if (typeof pdfjsLib !== 'undefined' && !pdfjsLib.GlobalWorkerOptions.workerSrc) {
    pdfjsLib.GlobalWorkerOptions.workerSrc = '/static/vendor/pdfjs/pdf.worker.min.js';
  }

  const reader = new FileReader();
  reader.onload = function(e) {
    const typedarray = new Uint8Array(e.target.result);

    if (typeof pdfjsLib === 'undefined') {
      renderFallbackCardList(file);
      return;
    }

    pdfjsLib.getDocument({ data: typedarray }).promise.then(function(pdf) {
      currentPdfDoc = pdf;
      totalPdfPages = pdf.numPages || 1;

      // Cập nhật số trang gốc
      const totalPagesOrig = document.getElementById('totalPagesOrig');
      if (totalPagesOrig) {
        totalPagesOrig.textContent = totalPdfPages + ' trang';
      }

      const inputEl = document.getElementById('inputPagesToRemove');
      if (inputEl) {
        inputEl.value = '';
        inputEl.placeholder = `Ví dụ: 1, 3, 5-${Math.min(totalPdfPages, 8)}`;
      }

      // Xóa loading spinner và render toàn bộ trang
      if (cardWrap) cardWrap.innerHTML = '';

      for (let i = 1; i <= totalPdfPages; i++) {
        const card = createDeletePageCardElement(i);
        if (cardWrap) cardWrap.appendChild(card);
        renderPageThumbnail(pdf, i);
      }

      updateDeleteNotice();

    }).catch(function(err) {
      console.error('Lỗi khi nạp PDF bằng PDF.js:', err);
      renderFallbackCardList(file);
    });
  };

  reader.onerror = function() {
    renderFallbackCardList(file);
  };

  reader.readAsArrayBuffer(file);
}

/**
 * Tạo DOM element cho thẻ trang PDF
 */
function createDeletePageCardElement(pageNum) {
  const card = document.createElement('div');
  card.className = 'file-card delete-page-card';
  card.id = `deleteCard_${pageNum}`;
  card.dataset.pageNum = pageNum;
  card.dataset.rotation = '0';

  card.innerHTML = `
    <!-- Huy hiệu số thứ tự trang -->
    <div class="file-card-order">${pageNum}</div>

    <!-- Nút xóa nhanh góc trên phải -->
    <button type="button" class="btn-card-delete-toggle" onclick="event.stopPropagation(); togglePageDelete(${pageNum});" title="Đánh dấu xóa / giữ lại trang này">
      <i class="fas fa-trash-alt"></i>
    </button>

    <!-- Các nút hành động xem phóng to và xoay -->
    <div class="file-card-actions">
      <button type="button" class="btn-card-action" onclick="event.stopPropagation(); rotatePageCard(this, 90);" title="Xoay trang 90°">
        <i class="fas fa-redo"></i>
      </button>
      <button type="button" class="btn-card-action" onclick="event.stopPropagation(); zoomPageCard(${pageNum});" title="Xem phóng to">
        <i class="fas fa-search-plus"></i>
      </button>
    </div>

    <!-- Vùng xem trước hình thu nhỏ -->
    <div class="file-preview" id="pagePreview_${pageNum}" style="min-height:160px; display:flex; align-items:center; justify-content:center; overflow:hidden; position:relative;">
      <canvas id="pageCanvas_${pageNum}" style="max-width:100%; max-height:160px; border-radius:2px; box-shadow:0 1px 4px rgba(0,0,0,0.12); transition:transform 0.2s ease;"></canvas>

      <!-- Lớp phủ báo trang sẽ bị xóa -->
      <div class="file-delete-overlay">
        <span class="file-delete-badge">
          <i class="fas fa-trash-alt"></i> SẼ XÓA
        </span>
      </div>
    </div>

    <div class="file-name" style="margin-top:6px; font-weight:600; font-size:0.82rem; color:#333;">Trang ${pageNum}</div>
  `;

  // Bấm vào thẻ để bật/tắt đánh dấu xóa
  card.addEventListener('click', function(e) {
    if (e.target.closest('button, .file-card-actions')) return;
    togglePageDelete(pageNum);
  });

  return card;
}

/**
 * Render hình thu nhỏ trang PDF vào canvas
 */
function renderPageThumbnail(pdf, pageNum) {
  pdf.getPage(pageNum).then(function(page) {
    const canvas = document.getElementById(`pageCanvas_${pageNum}`);
    if (!canvas) return;

    const unscaledViewport = page.getViewport({ scale: 1 });
    const targetHeight = 160;
    const scale = targetHeight / unscaledViewport.height;
    const viewport = page.getViewport({ scale: scale });

    canvas.width = viewport.width;
    canvas.height = viewport.height;
    const ctx = canvas.getContext('2d');

    page.render({
      canvasContext: ctx,
      viewport: viewport
    });
  }).catch(function(e) {
    console.warn(`Không thể render trang ${pageNum}:`, e);
  });
}

/**
 * Bật/tắt đánh dấu xóa một trang cụ thể
 */
function togglePageDelete(pageNum) {
  pageNum = parseInt(pageNum, 10);
  if (isNaN(pageNum) || pageNum < 1 || pageNum > totalPdfPages) return;

  if (deletedPagesSet.has(pageNum)) {
    deletedPagesSet.delete(pageNum);
  } else {
    deletedPagesSet.add(pageNum);
  }

  // Đồng bộ sang ô text input
  const inputEl = document.getElementById('inputPagesToRemove');
  if (inputEl) {
    inputEl.value = formatPagesSetToString(deletedPagesSet);
  }

  syncCardsWithDeletedSet();
  updateDeleteNotice();
}

/**
 * Cập nhật giao diện của các thẻ trang theo deletedPagesSet
 */
function syncCardsWithDeletedSet() {
  const cards = document.querySelectorAll('.file-card.delete-page-card');
  cards.forEach(card => {
    const p = parseInt(card.dataset.pageNum, 10);
    if (deletedPagesSet.has(p)) {
      card.classList.add('marked-delete');
    } else {
      card.classList.remove('marked-delete');
    }
  });
}

/**
 * Chuyển đổi Set các trang thành chuỗi định dạng (ví dụ: "1, 3, 5-8")
 */
function formatPagesSetToString(pagesSet) {
  if (!pagesSet || pagesSet.size === 0) return '';
  const sorted = Array.from(pagesSet).sort((a, b) => a - b);
  const ranges = [];
  let start = sorted[0];
  let end = sorted[0];

  for (let i = 1; i < sorted.length; i++) {
    if (sorted[i] === end + 1) {
      end = sorted[i];
    } else {
      ranges.push(start === end ? `${start}` : `${start}-${end}`);
      start = sorted[i];
      end = sorted[i];
    }
  }
  ranges.push(start === end ? `${start}` : `${start}-${end}`);
  return ranges.join(', ');
}

/**
 * Xoay thumbnail của 1 thẻ trang
 */
function rotatePageCard(btn, deg) {
  const card = btn.closest('.file-card');
  if (!card) return;
  const currentRotation = parseInt(card.dataset.rotation || '0', 10);
  const newRotation = (currentRotation + deg) % 360;
  card.dataset.rotation = newRotation;

  const canvas = card.querySelector('canvas');
  if (canvas) {
    canvas.style.transform = `rotate(${newRotation}deg)`;
  }
}

/**
 * Phóng to xem trang tài liệu trong Lightbox Modal
 */
function zoomPageCard(pageNum) {
  if (!currentPdfDoc) return;
  pageNum = parseInt(pageNum, 10);

  let modal = document.getElementById('pdfPageZoomModal');
  if (!modal) {
    modal = document.createElement('div');
    modal.id = 'pdfPageZoomModal';
    modal.style.cssText = 'position:fixed; top:0; left:0; width:100%; height:100%; background:rgba(0,0,0,0.78); display:flex; align-items:center; justify-content:center; z-index:99999; padding:20px; box-sizing:border-box;';
    modal.onclick = function(e) {
      if (e.target === modal || e.target.closest('#zoomCloseBtn')) {
        modal.style.display = 'none';
        document.body.style.overflow = '';
      }
    };
    document.body.appendChild(modal);
  }

  modal.innerHTML = `
    <div style="background:#fff; border-radius:6px; max-width:850px; width:100%; max-height:92vh; display:flex; flex-direction:column; overflow:hidden; box-shadow:0 10px 30px rgba(0,0,0,0.3); position:relative;" onclick="event.stopPropagation()">
      <div style="display:flex; align-items:center; justify-content:space-between; padding:12px 18px; border-bottom:1px solid #e5e8ec; background:#f8fafc;">
        <strong style="color:#1e5b9c; font-size:1rem;">
          <i class="fas fa-file-pdf"></i> Xem phóng to Trang ${pageNum} / ${totalPdfPages}
        </strong>
        <button type="button" id="zoomCloseBtn" style="background:none; border:none; font-size:1.3rem; color:#666; cursor:pointer;" title="Đóng (Esc)">
          <i class="fas fa-times"></i>
        </button>
      </div>
      <div style="flex:1; overflow:auto; padding:20px; display:flex; align-items:center; justify-content:center; background:#525659;">
        <canvas id="zoomPageCanvas" style="max-width:100%; box-shadow:0 2px 10px rgba(0,0,0,0.4); border-radius:2px;"></canvas>
      </div>
      <div style="padding:10px 18px; background:#fff; border-top:1px solid #e5e8ec; display:flex; justify-content:space-between; align-items:center;">
        <span style="font-size:0.85rem; color:#666;">Nhấp vào nút bên cạnh để thay đổi trạng thái xóa của trang này.</span>
        <button type="button" class="btn btn-outline" style="font-size:0.85rem; padding:6px 14px; border-radius:4px;" onclick="togglePageDelete(${pageNum}); const m = document.getElementById('pdfPageZoomModal'); if(m) m.style.display='none'; document.body.style.overflow='';">
          <i class="fas fa-trash-alt"></i> ${deletedPagesSet.has(pageNum) ? 'Giữ lại trang này' : 'Đánh dấu xóa trang'}
        </button>
      </div>
    </div>
  `;

  modal.style.display = 'flex';
  document.body.style.overflow = 'hidden';

  currentPdfDoc.getPage(pageNum).then(function(page) {
    const canvas = document.getElementById('zoomPageCanvas');
    if (!canvas) return;
    const viewport = page.getViewport({ scale: 1.4 });
    canvas.width = viewport.width;
    canvas.height = viewport.height;
    const ctx = canvas.getContext('2d');
    page.render({
      canvasContext: ctx,
      viewport: viewport
    });
  });
}

document.addEventListener('keydown', function(e) {
  if (e.key === 'Escape') {
    const modal = document.getElementById('pdfPageZoomModal');
    if (modal && modal.style.display !== 'none') {
      modal.style.display = 'none';
      document.body.style.overflow = '';
    }
  }
});

/* =========================================================
   CÁC NÚT CHỌN NHANH TRANG CẦN XÓA
   ========================================================= */
function applyQuickTag(type) {
  const inputEl = document.getElementById('inputPagesToRemove');
  if (!inputEl) return;

  if (type === 'first') {
    inputEl.value = '1';
  } else if (type === 'last') {
    inputEl.value = String(totalPdfPages);
  } else if (type === 'even') {
    const evens = [];
    for (let i = 2; i <= totalPdfPages; i += 2) evens.push(i);
    inputEl.value = evens.length ? evens.join(', ') : '';
  } else if (type === 'odd') {
    const odds = [];
    for (let i = 1; i <= totalPdfPages; i += 2) odds.push(i);
    inputEl.value = odds.length ? odds.join(', ') : '';
  }

  updateDeleteNotice();
}

function clearPagesInput() {
  const inputEl = document.getElementById('inputPagesToRemove');
  if (inputEl) inputEl.value = '';
  deletedPagesSet.clear();
  syncCardsWithDeletedSet();
  updateDeleteNotice();
}

/* =========================================================
   CẬP NHẬT THỜI GIAN THỰC SỐ TRANG SẼ XÓA & CÒN LẠI
   ========================================================= */
function updateDeleteNotice() {
  const inputEl = document.getElementById('inputPagesToRemove');
  const removeEl = document.getElementById('totalRemoveCount');
  const remainEl = document.getElementById('totalRemainCount');
  const noticeBox = document.getElementById('deleteNoticeText');
  const btnExecute = document.getElementById('btnExecute');

  if (!inputEl) return;

  const rawVal = inputEl.value.trim();
  deletedPagesSet = parsePageRangeString(rawVal, totalPdfPages);
  syncCardsWithDeletedSet();

  const removeCount = deletedPagesSet.size;
  const remainCount = Math.max(0, totalPdfPages - removeCount);

  if (removeEl) removeEl.textContent = removeCount + ' trang';
  if (remainEl) remainEl.textContent = remainCount + ' trang';

  if (!noticeBox) return;

  if (removeCount === 0) {
    noticeBox.innerHTML = 'Nhấp vào các trang ở khung bên trái hoặc nhập số trang cần xóa vào ô trên.';
    if (btnExecute) btnExecute.disabled = false;
  } else if (removeCount >= totalPdfPages) {
    noticeBox.innerHTML = '<span style="color:#ef4444; font-weight:700;"><i class="fas fa-exclamation-triangle"></i> Không thể xóa toàn bộ các trang! Tài liệu phải giữ lại ít nhất 1 trang.</span>';
    if (btnExecute) btnExecute.disabled = true;
  } else {
    const sortedPages = Array.from(deletedPagesSet).sort((a, b) => a - b);
    const displayList = sortedPages.length <= 6 ? sortedPages.join(', ') : (sortedPages.slice(0, 5).join(', ') + '... (tổng ' + sortedPages.length + ' trang)');
    noticeBox.innerHTML = `Sẽ xóa vĩnh viễn trang: <strong>${displayList}</strong>.<br>Tài liệu kết quả dự kiến còn: <strong style="color:#10b981;">${remainCount} trang</strong>.`;
    if (btnExecute) btnExecute.disabled = false;
  }
}

function parsePageRangeString(str, maxPage) {
  const result = new Set();
  if (!str) return result;

  const parts = str.split(',');
  parts.forEach(part => {
    const trimmed = part.trim();
    if (trimmed.includes('-')) {
      const [start, end] = trimmed.split('-').map(n => parseInt(n.trim(), 10));
      if (!isNaN(start) && !isNaN(end)) {
        const fromP = Math.max(1, Math.min(start, end));
        const toP = Math.min(maxPage, Math.max(start, end));
        for (let p = fromP; p <= toP; p++) result.add(p);
      }
    } else {
      const p = parseInt(trimmed, 10);
      if (!isNaN(p) && p >= 1 && p <= maxPage) {
        result.add(p);
      }
    }
  });
  return result;
}

/**
 * Fallback khi PDF.js không nạp được
 */
function renderFallbackCardList(file) {
  const cardWrap = document.getElementById('fileCardWrap');
  if (!cardWrap) return;

  cardWrap.innerHTML = `
    <div class="file-card delete-page-card" id="deleteCard_1" data-page-num="1" onclick="togglePageDelete(1)">
      <div class="file-card-order">1</div>
      <button type="button" class="btn-card-delete-toggle" onclick="event.stopPropagation(); togglePageDelete(1);">
        <i class="fas fa-trash-alt"></i>
      </button>
      <div class="file-preview" id="pagePreview_1" style="min-height:160px; display:flex; align-items:center; justify-content:center;">
        <div style="font-size:2.8rem; color:#ef4444;"><i class="fas fa-file-pdf"></i></div>
      </div>
      <div class="file-name" style="margin-top:6px; font-weight:600;">${file.name}</div>
    </div>
  `;
}

/* =========================================================
   THỰC THI XÓA TRANG VÀ GỬI REQUEST LÊN BACKEND
   ========================================================= */
function executeToolAction() {
  if (!currentSelectedFile) {
    alert('Vui lòng chọn 1 file PDF để xử lý.');
    return;
  }

  const inputEl = document.getElementById('inputPagesToRemove');
  const rawVal = inputEl ? inputEl.value.trim() : '';
  const pagesSet = parsePageRangeString(rawVal, totalPdfPages);

  if (pagesSet.size === 0) {
    alert('Vui lòng chọn hoặc nhập ít nhất 1 trang cần xóa.');
    if (inputEl) inputEl.focus();
    return;
  }

  if (pagesSet.size >= totalPdfPages) {
    alert('Không thể xóa toàn bộ trang của tài liệu. File PDF phải giữ lại ít nhất 1 trang.');
    return;
  }

  const btn = document.getElementById('btnExecute');
  if (!btn) return;
  const originalHtml = btn.innerHTML;

  btn.disabled = true;
  btn.innerHTML = '<i class="fas fa-spinner fa-spin"></i> Đang xóa các trang đã chọn...';

  const formData = new FormData();
  formData.append('file', currentSelectedFile);
  formData.append('pages_to_remove', JSON.stringify(Array.from(pagesSet)));

  const uploadPromise = (window.UserFiles && typeof window.UserFiles.uploadAndProcess === 'function')
    ? window.UserFiles.uploadAndProcess('/pdf/api/xoa-trang-pdf', formData)
    : fetch('/pdf/api/xoa-trang-pdf', { method: 'POST', body: formData, credentials: 'same-origin' });

  uploadPromise
    .then(function(res) {
      return res.json().then(function(data) {
        return { ok: res.ok, status: res.status, data: data };
      });
    })
    .then(function(result) {
      btn.disabled = false;
      btn.innerHTML = originalHtml;

      if (result.ok && result.data.status === 'success') {
        const data = result.data.data;
        currentDownloadUrl = data.download_url;
        currentDownloadName = data.download_name;

        // Cập nhật thẻ kết quả
        const downloadSuccessTitle = document.getElementById('downloadSuccessTitle');
        const downloadMeta = document.getElementById('downloadMeta');

        if (downloadSuccessTitle) {
          downloadSuccessTitle.textContent = 'Đã xóa các trang thừa thành công!';
        }

        if (downloadMeta) {
          downloadMeta.innerHTML = `Đã loại bỏ <strong>${data.removed_count} trang</strong>. File PDF mới còn <strong>${data.remaining_pages} trang</strong> (dung lượng: <strong>${data.result_size_formatted}</strong>).`;
        }

        // Thông báo lưu trữ tài khoản
        const saveNotice = document.getElementById('saveAccountNotice');
        if (saveNotice) {
          if (data.saved_in_account) {
            saveNotice.className = 'save-account-notice saved';
            saveNotice.innerHTML = '<i class="fas fa-check-circle"></i> File đã được tự động lưu vào <a href="/">File của bạn</a> trong tài khoản.';
            saveNotice.style.display = 'flex';
          } else {
            saveNotice.className = 'save-account-notice guest';
            saveNotice.innerHTML = '<i class="fas fa-info-circle"></i> <a href="#" onclick="openModal(\'login\'); return false;">Đăng nhập</a> để tự động lưu trữ và quản lý file của bạn lâu dài.';
            saveNotice.style.display = 'flex';
          }
        }

        // Chuyển màn hình sang kết quả
        const toolWorkspace = document.getElementById('toolWorkspace');
        const downloadCard = document.getElementById('downloadCard');
        const toolContainer = document.getElementById('toolContainer');

        if (toolContainer) toolContainer.classList.add('aligned-left');
        if (toolWorkspace) toolWorkspace.classList.remove('active');
        if (downloadCard) {
          downloadCard.classList.add('show');
          downloadCard.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
        }
      } else {
        const errMsg = (result.data && result.data.message) ? result.data.message : 'Có lỗi xảy ra khi xóa trang file PDF.';
        alert(errMsg);
      }
    })
    .catch(function(err) {
      btn.disabled = false;
      btn.innerHTML = originalHtml;
      console.error('Lỗi API xóa trang PDF:', err);
      alert('Không thể kết nối đến máy chủ xử lý. Vui lòng thử lại sau.');
    });
}

function downloadResultFile() {
  if (currentDownloadUrl) {
    const a = document.createElement('a');
    a.href = currentDownloadUrl;
    a.download = currentDownloadName || 'tailieu_da_xoa_trang.pdf';
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
  } else {
    alert('Chưa có file kết quả để tải về.');
  }
}

function resetFileSelection() {
  currentSelectedFile = null;
  currentPdfDoc = null;
  totalPdfPages = 1;
  deletedPagesSet.clear();

  const fileInput = document.getElementById('fileInput');
  if (fileInput) fileInput.value = '';

  const inputPages = document.getElementById('inputPagesToRemove');
  if (inputPages) inputPages.value = '';

  const cardWrap = document.getElementById('fileCardWrap');
  if (cardWrap) cardWrap.innerHTML = '';

  const tooltip = document.getElementById('floatingAddTooltip');
  if (tooltip) {
    tooltip.classList.remove('fade-out');
    clearTimeout(window._floatingTooltipTimer);
  }

  const uploadPanel = document.getElementById('uploadPanel');
  const toolWorkspace = document.getElementById('toolWorkspace');
  const downloadCard = document.getElementById('downloadCard');
  const toolHero = document.getElementById('toolHero');
  const toolContainer = document.getElementById('toolContainer');

  if (toolHero) toolHero.classList.remove('sr-only');
  if (toolContainer) toolContainer.classList.remove('aligned-left');
  if (downloadCard) downloadCard.classList.remove('show');
  if (toolWorkspace) toolWorkspace.classList.remove('active');
  if (uploadPanel) uploadPanel.style.display = '';
}

function toggleFaqItem(header) {
  const item = header.parentElement;
  if (item) item.classList.toggle('open');
}

// Khởi chạy khi DOM sẵn sàng
if (document.readyState === 'loading') {
  document.addEventListener('DOMContentLoaded', initTool);
} else {
  initTool();
}
