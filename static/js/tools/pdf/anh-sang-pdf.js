/* =========================================================
   CÔNG CỤ PDF: Ảnh sang PDF - anh-sang-pdf.js
   Logic: Ghép nhiều hình ảnh JPG, PNG, WEBP thành PDF
   Hỗ trợ: Kéo thả sắp xếp thứ tự + Live preview theo khổ/hướng/lề
   ========================================================= */

let selectedImages = []; // Danh sách phần tử { uid, file, naturalWidth, naturalHeight }
let imageUidCounter = 1;
let activePreviewUrls = [];
let currentPageSize = 'fit';
let currentOrientation = 'auto';
let currentMargin = 0;
let pdfDownloadUrl = null;
let pdfFileName = null;

function revokeActivePreviewUrls() {
  activePreviewUrls.forEach(url => {
    try {
      URL.revokeObjectURL(url);
    } catch (e) {}
  });
  activePreviewUrls = [];
}

function formatImageSize(bytes) {
  if (!bytes || bytes < 0) return '0 KB';
  if (bytes >= 1024 * 1024) {
    return (bytes / (1024 * 1024)).toFixed(2) + ' MB';
  }
  return (bytes / 1024).toFixed(1) + ' KB';
}

function escapeImgHtml(str) {
  if (!str) return '';
  return String(str)
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;');
}

function initTool() {
  const fileInput = document.getElementById('fileInput');
  const dropZone = document.getElementById('dropZone');

  if (fileInput) {
    fileInput.addEventListener('change', function() {
      if (this.files && this.files.length > 0) {
        addFiles(Array.from(this.files));
        this.value = ''; // Reset input để có thể chọn lại cùng file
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
      if (e.dataTransfer.files && e.dataTransfer.files.length > 0) {
        addFiles(Array.from(e.dataTransfer.files));
      }
    });
  }

  // Đồng bộ trạng thái ẩn/hiện tùy chọn Hướng trang ban đầu (mặc định là 'fit')
  handlePageSizeChange(currentPageSize);
}

function addFiles(files) {
  const validExtensions = ['.jpg', '.jpeg', '.png', '.webp', '.bmp'];
  const newValidImages = files.filter(file => {
    const dotIdx = file.name.lastIndexOf('.');
    const ext = dotIdx !== -1 ? file.name.substring(dotIdx).toLowerCase() : '';
    return validExtensions.includes(ext);
  });

  if (newValidImages.length === 0) {
    alert('Vui lòng chọn các tệp hình ảnh hợp lệ (JPG, PNG, WEBP, BMP)!');
    return;
  }

  // Thêm vào danh sách với UID cố định để bảo toàn thứ tự khi kéo thả
  newValidImages.forEach(file => {
    selectedImages.push({
      uid: 'img_' + (imageUidCounter++),
      file: file,
      naturalWidth: 0,
      naturalHeight: 0
    });
  });

  renderThumbnails();

  // Hiện tooltip hướng dẫn nút "+" trong 8s rồi tự mờ
  const tooltip = document.getElementById('floatingAddTooltip');
  if (tooltip) {
    tooltip.classList.remove('fade-out');
    clearTimeout(window._imgFloatingTooltipTimer);
    window._imgFloatingTooltipTimer = setTimeout(function() {
      tooltip.classList.add('fade-out');
    }, 8000);
  }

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
}

/**
 * Tính toán kích thước mô phỏng tờ PDF khớp với logic backend images_to_pdf()
 */
function computePageMockMetrics(imgW, imgH, maxBoxW, maxBoxH) {
  const w = imgW > 0 ? imgW : 3;
  const h = imgH > 0 ? imgH : 4;
  const imgRatio = w / h;

  // Quy đổi lề (0, 12, 24 pt) sang tỷ lệ padding hiển thị trên tờ preview
  let padRatio = 0;
  if (currentMargin >= 24) {
    padRatio = 0.085;
  } else if (currentMargin >= 12) {
    padRatio = 0.045;
  }

  if (currentPageSize === 'fit') {
    // Khổ vừa ảnh: kích thước trang ôm sát tỷ lệ ảnh gốc (+ lề nếu có)
    let pageW = maxBoxW;
    let pageH = pageW / imgRatio;
    if (pageH > maxBoxH) {
      pageH = maxBoxH;
      pageW = pageH * imgRatio;
    }
    const padPx = Math.round(Math.min(pageW, pageH) * padRatio);
    return {
      width: Math.max(40, Math.round(pageW)),
      height: Math.max(40, Math.round(pageH)),
      padding: padPx,
      stretchToFill: true
    };
  }

  // Khổ chuẩn A4 (595x842) hoặc Letter (612x792)
  const stdW = currentPageSize === 'letter' ? 612 : 595;
  const stdH = currentPageSize === 'letter' ? 792 : 842;
  const isLandscape = currentOrientation === 'landscape' || (currentOrientation === 'auto' && w > h);
  const pageRatio = isLandscape ? (stdH / stdW) : (stdW / stdH);

  let pageW = maxBoxW;
  let pageH = pageW / pageRatio;
  if (pageH > maxBoxH) {
    pageH = maxBoxH;
    pageW = pageH * pageRatio;
  }

  const padPx = Math.round(Math.min(pageW, pageH) * padRatio);
  return {
    width: Math.max(40, Math.round(pageW)),
    height: Math.max(40, Math.round(pageH)),
    padding: padPx,
    stretchToFill: false
  };
}

function applyPreviewStyleToCard(card, item) {
  if (!card || !item) return;
  const mockEl = card.querySelector('.pdf-page-mock');
  if (!mockEl) return;

  const metrics = computePageMockMetrics(item.naturalWidth, item.naturalHeight, 156, 212);
  mockEl.style.width = metrics.width + 'px';
  mockEl.style.height = metrics.height + 'px';
  mockEl.style.padding = metrics.padding + 'px';
}

function applyAllPreviewSettings() {
  const container = document.getElementById('imageListContainer');
  if (!container) return;

  const byUid = new Map(selectedImages.map(it => [it.uid, it]));
  container.querySelectorAll('.file-card').forEach(card => {
    const item = byUid.get(card.dataset.uid);
    if (item) {
      applyPreviewStyleToCard(card, item);
    }
  });
}

function syncSelectedImagesFromDom() {
  const container = document.getElementById('imageListContainer');
  if (!container) return;

  const byUid = new Map(selectedImages.map(it => [it.uid, it]));
  const cards = Array.from(container.querySelectorAll('.file-card'));
  const reordered = [];

  cards.forEach((card, idx) => {
    const item = byUid.get(card.dataset.uid);
    if (item) {
      reordered.push(item);
      const badge = card.querySelector('.file-card-order');
      if (badge) badge.textContent = idx + 1;
    }
  });

  if (reordered.length === selectedImages.length) {
    selectedImages = reordered;
  }
}

function renderThumbnails() {
  const container = document.getElementById('imageListContainer');
  const badgeEl = document.getElementById('floatingBadge');
  const summaryCount = document.getElementById('summaryImageCount');

  if (badgeEl) badgeEl.textContent = selectedImages.length;
  if (summaryCount) summaryCount.textContent = `${selectedImages.length} ảnh`;

  if (!container) return;
  revokeActivePreviewUrls();
  container.innerHTML = '';

  if (selectedImages.length === 0) {
    resetFileSelection();
    return;
  }

  let html = '';
  selectedImages.forEach((item, index) => {
    const objectUrl = URL.createObjectURL(item.file);
    activePreviewUrls.push(objectUrl);
    const safeName = escapeImgHtml(item.file.name);
    const sizeText = formatImageSize(item.file.size);

    html += `
      <div class="file-card" id="imgCard_${item.uid}" data-uid="${item.uid}" draggable="true">
        <div class="file-card-order">${index + 1}</div>

        <button type="button" class="btn-remove-file" onclick="removeImageFromCard(this)" title="Xóa ảnh">
          <i class="fas fa-times"></i>
        </button>

        <div class="file-card-actions">
          <button type="button" class="btn-card-action" onclick="zoomImageCard(this)" title="Phóng to xem trước">
            <i class="fas fa-search-plus"></i>
          </button>
        </div>

        <div class="file-preview has-page-preview">
          <div class="pdf-page-mock">
            <img src="${objectUrl}" alt="${safeName}">
          </div>
        </div>

        <div class="file-name" title="${safeName}">${safeName}</div>
        <div class="file-meta" style="font-size:0.75rem; color:#888; margin-top:2px;">${sizeText}</div>
      </div>
    `;
  });

  container.innerHTML = html;

  // Đo kích thước ảnh thực tế sau khi nạp để tính tỷ lệ Tự động/Khổ trang chính xác
  const byUid = new Map(selectedImages.map(it => [it.uid, it]));
  container.querySelectorAll('.file-card').forEach(card => {
    const item = byUid.get(card.dataset.uid);
    const imgEl = card.querySelector('.pdf-page-mock img');
    if (item && imgEl) {
      applyPreviewStyleToCard(card, item);
      imgEl.addEventListener('load', function() {
        item.naturalWidth = imgEl.naturalWidth || 0;
        item.naturalHeight = imgEl.naturalHeight || 0;
        applyPreviewStyleToCard(card, item);
      });
    }
  });

  // Khởi tạo tính năng kéo thả sắp xếp thứ tự ảnh (Drag & Drop Reorder)
  if (window.DragReorder && typeof window.DragReorder.init === 'function') {
    window.DragReorder.init({
      container: '#imageListContainer',
      itemSelector: '.file-card',
      updateBadgeOrders: true,
      onReorder: function() {
        syncSelectedImagesFromDom();
      }
    });
  }
}

function getImageCardIndex(btn) {
  const card = btn.closest('.file-card');
  const container = document.getElementById('imageListContainer');
  if (!card || !container) return -1;
  return Array.from(container.querySelectorAll('.file-card')).indexOf(card);
}

function removeImageFromCard(btn) {
  syncSelectedImagesFromDom();
  const index = getImageCardIndex(btn);
  if (index !== -1) {
    removeImage(index);
  }
}

function zoomImageCard(btn) {
  syncSelectedImagesFromDom();
  const index = getImageCardIndex(btn);
  if (index === -1) return;
  const item = selectedImages[index];
  if (!item || !item.file) return;

  if (typeof ensurePdfZoomModal === 'function') {
    ensurePdfZoomModal();
  }
  const modal = document.getElementById('pdfZoomModal');
  const content = document.getElementById('zoomModalContent');
  if (!modal || !content) return;

  const maxW = Math.min(window.innerWidth * 0.82, 680);
  const maxH = Math.min(window.innerHeight * 0.82, 760);
  const metrics = computePageMockMetrics(item.naturalWidth, item.naturalHeight, maxW, maxH);

  const pageWrap = document.createElement('div');
  pageWrap.className = 'pdf-page-mock';
  pageWrap.style.width = metrics.width + 'px';
  pageWrap.style.height = metrics.height + 'px';
  pageWrap.style.padding = metrics.padding + 'px';

  const zoomUrl = URL.createObjectURL(item.file);
  const zoomImg = document.createElement('img');
  zoomImg.src = zoomUrl;
  zoomImg.alt = item.file.name;
  zoomImg.onload = function() {
    if (!item.naturalWidth && zoomImg.naturalWidth) {
      item.naturalWidth = zoomImg.naturalWidth;
      item.naturalHeight = zoomImg.naturalHeight;
      const updatedMetrics = computePageMockMetrics(item.naturalWidth, item.naturalHeight, maxW, maxH);
      pageWrap.style.width = updatedMetrics.width + 'px';
      pageWrap.style.height = updatedMetrics.height + 'px';
      pageWrap.style.padding = updatedMetrics.padding + 'px';
    }
    URL.revokeObjectURL(zoomUrl);
  };

  pageWrap.appendChild(zoomImg);
  content.innerHTML = '';
  content.appendChild(pageWrap);
  modal.classList.add('show');
  document.body.style.overflow = 'hidden';
}

function removeImage(index) {
  selectedImages.splice(index, 1);
  if (selectedImages.length === 0) {
    resetFileSelection();
  } else {
    renderThumbnails();
  }
}

function handlePageSizeChange(size) {
  currentPageSize = size;
  ['optSizeFit', 'optSizeA4', 'optSizeLetter'].forEach(id => {
    const el = document.getElementById(id);
    if (el) el.classList.remove('selected');
  });

  const activeId = size === 'fit' ? 'optSizeFit' : (size === 'a4' ? 'optSizeA4' : 'optSizeLetter');
  const activeEl = document.getElementById(activeId);
  if (activeEl) activeEl.classList.add('selected');

  const orientWrap = document.getElementById('orientationWrap');
  if (orientWrap) {
    orientWrap.style.display = size === 'fit' ? 'none' : 'block';
  }

  updateSummary();
  applyAllPreviewSettings();
}

function handleOrientationChange(orient) {
  currentOrientation = orient;
  ['optOrientAuto', 'optOrientPort', 'optOrientLand'].forEach(id => {
    const el = document.getElementById(id);
    if (el) el.classList.remove('selected');
  });

  const activeId = orient === 'auto' ? 'optOrientAuto' : (orient === 'portrait' ? 'optOrientPort' : 'optOrientLand');
  const activeEl = document.getElementById(activeId);
  if (activeEl) activeEl.classList.add('selected');

  updateSummary();
  applyAllPreviewSettings();
}

function handleMarginChange(margin) {
  currentMargin = margin;
  ['optMarginNone', 'optMarginSmall', 'optMarginBig'].forEach(id => {
    const el = document.getElementById(id);
    if (el) el.classList.remove('selected');
  });

  const activeId = margin === 0 ? 'optMarginNone' : (margin === 12 ? 'optMarginSmall' : 'optMarginBig');
  const activeEl = document.getElementById(activeId);
  if (activeEl) activeEl.classList.add('selected');

  updateSummary();
  applyAllPreviewSettings();
}

function updateSummary() {
  const summaryPage = document.getElementById('summaryPageSize');
  if (summaryPage) {
    let sizeText = 'Vừa kích thước ảnh';
    if (currentPageSize === 'a4') sizeText = 'Khổ A4 (' + (currentOrientation === 'landscape' ? 'Ngang' : 'Dọc') + ')';
    if (currentPageSize === 'letter') sizeText = 'Letter (' + (currentOrientation === 'landscape' ? 'Ngang' : 'Dọc') + ')';
    summaryPage.textContent = sizeText;
  }
}

async function executeToolAction() {
  syncSelectedImagesFromDom();

  if (!selectedImages || selectedImages.length === 0) {
    alert('Vui lòng chọn ít nhất một hình ảnh!');
    return;
  }

  const btn = document.getElementById('btnExecute');
  const originalBtnHtml = btn ? btn.innerHTML : '';
  if (btn) {
    btn.disabled = true;
    btn.innerHTML = '<i class="fas fa-spinner fa-spin" style="margin-right:6px;"></i> Đang tạo tệp PDF...';
  }

  try {
    const formData = new FormData();
    selectedImages.forEach(item => {
      formData.append('files', item.file);
    });
    formData.append('pageSize', currentPageSize);
    formData.append('orientation', currentOrientation);
    formData.append('margin', currentMargin);

    const response = await fetch('/api/anh-sang-pdf', {
      method: 'POST',
      body: formData
    });

    const result = await response.json();

    if (!result.success) {
      alert(result.message || 'Chuyển đổi hình ảnh sang PDF thất bại. Vui lòng thử lại!');
      if (btn) {
        btn.disabled = false;
        btn.innerHTML = originalBtnHtml;
      }
      return;
    }

    // Ghép thành công
    pdfDownloadUrl = result.download_url;
    pdfFileName = result.filename || `anh_sang_pdf_${result.task_id.substring(0,8)}.pdf`;

    if (typeof saveRecentFile === 'function') {
      saveRecentFile({
        name: pdfFileName,
        url: pdfDownloadUrl,
        tool: 'anh-sang-pdf',
        date: new Date().toISOString()
      });
    }

    const downloadSuccessTitle = document.getElementById('downloadSuccessTitle');
    const downloadMeta = document.getElementById('downloadMeta');

    if (downloadSuccessTitle) {
      downloadSuccessTitle.textContent = `Đã ghép ${result.image_count} bức ảnh thành tài liệu PDF hoàn chỉnh!`;
    }
    if (downloadMeta) {
      downloadMeta.textContent = `Tệp PDF (${result.result_size_formatted || ''}) đã được tối ưu và sẵn sàng tải về.`;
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
    console.error('Lỗi khi ghép ảnh sang PDF:', err);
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
    a.download = pdfFileName || 'anh_sang_pdf.pdf';
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
  } else {
    alert('Không tìm thấy liên kết tải về. Vui lòng thực hiện lại!');
  }
}

function resetFileSelection() {
  revokeActivePreviewUrls();
  selectedImages = [];
  pdfDownloadUrl = null;
  pdfFileName = null;

  const fileInput = document.getElementById('fileInput');
  if (fileInput) fileInput.value = '';

  const badgeEl = document.getElementById('floatingBadge');
  if (badgeEl) badgeEl.textContent = '0';

  const container = document.getElementById('imageListContainer');
  if (container) container.innerHTML = '';

  handlePageSizeChange('fit');
  handleOrientationChange('auto');
  handleMarginChange(0);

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
