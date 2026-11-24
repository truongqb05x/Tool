/* =========================================================
   CÔNG CỤ PDF: THÊM WATERMARK PDF - THEM-WATERMARK-PDF.JS
   Hỗ trợ xem trước trực quan thời gian thực,
   2 chế độ Chèn văn bản (Place text) & Chèn hình ảnh (Place image),
   lưới vị trí 3x3, Mosaic, độ trong suốt, góc xoay, chọn trang,
   chọn lớp hiển thị (Over / Below) và gửi API PyMuPDF.
   ========================================================= */

let currentSelectedFile = null;
let currentTotalPages = 2; // Mặc định 2 trang cho xem trước ban đầu
let currentWatermarkType = 'text'; // 'text' hoặc 'image'
let currentWatermarkText = 'ToolHub';
let currentWatermarkImageFile = null;
let currentWatermarkImageDataUrl = null;

let currentPosition = 'middle-center';
let currentIsMosaic = false;
let currentTransparency = 0.25;
let currentRotation = 45;
let currentFromPage = 1;
let currentToPage = 2;
let currentLayer = 'over';

// Typography settings cho Watermark chữ
let currentFontFamily = 'Arial';
let currentFontSize = 36;
let currentIsBold = false;
let currentIsItalic = false;
let currentIsUnderline = false;
let currentFontColor = '#888888';

let currentDownloadUrl = null;
let currentDownloadFilename = null;

document.addEventListener('DOMContentLoaded', function() {
  initTool();
});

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

/**
 * Xử lý khi người dùng chọn file PDF
 */
function handleFileSelected(file) {
  if (!file) return;

  const fileNameLower = file.name.toLowerCase();
  if (!fileNameLower.endsWith('.pdf') && file.type !== 'application/pdf') {
    alert('Vui lòng chỉ chọn 1 tệp tài liệu định dạng PDF (.pdf).');
    return;
  }

  currentSelectedFile = file;
  const sizeKb = (file.size / 1024).toFixed(1);
  const sizeMb = (file.size / (1024 * 1024)).toFixed(2);
  const displaySize = file.size >= 1024 * 1024 ? sizeMb + ' MB' : sizeKb + ' KB';

  const nameEl = document.getElementById('selectedFileName');
  const sizeEl = document.getElementById('selectedFileSize');

  if (nameEl) nameEl.textContent = file.name;
  if (sizeEl) sizeEl.textContent = 'Dung lượng: ' + displaySize;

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

  // Render thumbnail trang đầu tiên
  if (typeof renderPdfFirstPageThumbnail === 'function') {
    renderPdfFirstPageThumbnail(file, 'filePreview');
  }

  // Đọc tổng số trang bằng PDF.js
  if (typeof pdfjsLib !== 'undefined') {
    if (!pdfjsLib.GlobalWorkerOptions.workerSrc) {
      pdfjsLib.GlobalWorkerOptions.workerSrc = '/static/vendor/pdfjs/pdf.worker.min.js';
    }

    const reader = new FileReader();
    reader.onload = function(e) {
      const typedarray = new Uint8Array(e.target.result);
      pdfjsLib.getDocument({ data: typedarray }).promise.then(function(pdf) {
        currentTotalPages = pdf.numPages;
        currentToPage = currentTotalPages;
        const toPageInput = document.getElementById('inputToPage');
        if (toPageInput) {
          toPageInput.value = currentTotalPages;
          toPageInput.max = currentTotalPages;
        }
        updateWatermarkPreview();
      }).catch(function() {
        currentTotalPages = 2;
        updateWatermarkPreview();
      });
    };
    reader.readAsArrayBuffer(file);
  } else {
    updateWatermarkPreview();
  }
}

/**
 * Chuyển đổi Tab: Chèn văn bản / Chèn hình ảnh
 */
function switchWatermarkTab(type) {
  currentWatermarkType = type;

  const tabText = document.getElementById('tabBtnText');
  const tabImage = document.getElementById('tabBtnImage');
  const panelText = document.getElementById('panelTextWatermark');
  const panelImage = document.getElementById('panelImageWatermark');

  if (type === 'text') {
    if (tabText) tabText.classList.add('active');
    if (tabImage) tabImage.classList.remove('active');
    if (panelText) panelText.style.display = 'block';
    if (panelImage) panelImage.style.display = 'none';
  } else {
    if (tabText) tabText.classList.remove('active');
    if (tabImage) tabImage.classList.add('active');
    if (panelText) panelText.style.display = 'none';
    if (panelImage) panelImage.style.display = 'block';
  }

  updateWatermarkPreview();
}

/**
 * Chọn vị trí trên lưới 3x3
 */
function selectGridPosition(pos) {
  currentPosition = pos;

  const cells = document.querySelectorAll('.grid-pos-3x3 .grid-pos-cell');
  cells.forEach(cell => {
    if (cell.dataset.pos === pos) {
      cell.classList.add('active');
    } else {
      cell.classList.remove('active');
    }
  });

  updateWatermarkPreview();
}

/**
 * Bật/tắt chế độ Mosaic
 */
function onMosaicChange(isChecked) {
  currentIsMosaic = isChecked;

  const chkText = document.getElementById('checkTextMosaic');
  const chkImg = document.getElementById('checkImageMosaic');
  if (chkText) chkText.checked = isChecked;
  if (chkImg) chkImg.checked = isChecked;

  updateWatermarkPreview();
}

/**
 * Khi người dùng chọn tệp ảnh watermark
 */
function onWatermarkImageSelected(input) {
  if (input.files && input.files[0]) {
    const file = input.files[0];
    if (!file.type.startsWith('image/')) {
      alert('Vui lòng chỉ chọn tệp hình ảnh (PNG, JPG, JPEG, SVG, WebP).');
      return;
    }

    currentWatermarkImageFile = file;

    const reader = new FileReader();
    reader.onload = function(e) {
      currentWatermarkImageDataUrl = e.target.result;

      const card = document.getElementById('selectedImageCard');
      const thumb = document.getElementById('selectedImageThumb');
      const name = document.getElementById('selectedImageName');

      if (thumb) thumb.src = currentWatermarkImageDataUrl;
      if (name) name.textContent = file.name;
      if (card) card.style.display = 'flex';

      updateWatermarkPreview();
    };
    reader.readAsDataURL(file);
  }
}

/**
 * Xóa hình ảnh watermark đã chọn
 */
function removeSelectedWatermarkImage() {
  currentWatermarkImageFile = null;
  currentWatermarkImageDataUrl = null;

  const input = document.getElementById('inputWatermarkImage');
  if (input) input.value = '';

  const card = document.getElementById('selectedImageCard');
  if (card) card.style.display = 'none';

  updateWatermarkPreview();
}

/**
 * Thay đổi độ trong suốt
 */
function onTransparencyChange() {
  const sel = document.getElementById('selectTransparency');
  if (sel) {
    currentTransparency = parseFloat(sel.value) || 0.25;
  }
  updateWatermarkPreview();
}

/**
 * Thay đổi góc xoay
 */
function onRotationChange() {
  const sel = document.getElementById('selectRotation');
  if (sel) {
    currentRotation = parseInt(sel.value, 10) || 0;
  }
  updateWatermarkPreview();
}

/**
 * Thay đổi phạm vi trang
 */
function onPagesChange() {
  const fromEl = document.getElementById('inputFromPage');
  const toEl = document.getElementById('inputToPage');

  if (fromEl) currentFromPage = parseInt(fromEl.value, 10) || 1;
  if (toEl) currentToPage = parseInt(toEl.value, 10) || currentTotalPages;
}

/**
 * Chọn lớp hiển thị (Trên / Dưới nội dung)
 */
function selectLayer(layer) {
  currentLayer = layer;

  const btnOver = document.getElementById('layerBtnOver');
  const btnBelow = document.getElementById('layerBtnBelow');

  if (layer === 'over') {
    if (btnOver) btnOver.classList.add('active');
    if (btnBelow) btnBelow.classList.remove('active');
  } else {
    if (btnOver) btnOver.classList.remove('active');
    if (btnBelow) btnBelow.classList.add('active');
  }

  updateWatermarkPreview();
}

/**
 * Typography Toolbar Events
 */
function onTypographyChange() {
  const fontSel = document.getElementById('selectFontFamily');
  const sizeSel = document.getElementById('selectFontSize');

  if (fontSel) currentFontFamily = fontSel.value;
  if (sizeSel) currentFontSize = parseInt(sizeSel.value, 10) || 36;

  updateWatermarkPreview();
}

function toggleBold() {
  currentIsBold = !currentIsBold;
  const btn = document.getElementById('btnBold');
  if (btn) btn.classList.toggle('active', currentIsBold);
  updateWatermarkPreview();
}

function toggleItalic() {
  currentIsItalic = !currentIsItalic;
  const btn = document.getElementById('btnItalic');
  if (btn) btn.classList.toggle('active', currentIsItalic);
  updateWatermarkPreview();
}

function toggleUnderline() {
  currentIsUnderline = !currentIsUnderline;
  const btn = document.getElementById('btnUnderline');
  if (btn) btn.classList.toggle('active', currentIsUnderline);
  updateWatermarkPreview();
}

function openColorPicker() {
  const inp = document.getElementById('inputFontColor');
  if (inp) inp.click();
}

function onColorPicked(hex) {
  currentFontColor = hex || '#888888';
  const bar = document.getElementById('colorIndicator');
  if (bar) bar.style.backgroundColor = currentFontColor;
  updateWatermarkPreview();
}

/**
 * Cập nhật hiển thị watermark thời gian thực trên khung xem trước
 */
function updateWatermarkPreview() {
  const container = document.getElementById('watermarkPreviewContainer');
  if (!container) return;

  container.innerHTML = '';

  const inputEl = document.getElementById('inputWatermarkText');
  currentWatermarkText = inputEl ? inputEl.value.trim() : 'ToolHub';
  const displayText = currentWatermarkText || 'ToolHub';

  // Tọa độ tính toán theo vị trí 3x3
  const posMap = {
    'top-left': { top: '20%', left: '25%' },
    'top-center': { top: '20%', left: '50%' },
    'top-right': { top: '20%', left: '75%' },
    'middle-left': { top: '50%', left: '25%' },
    'middle-center': { top: '50%', left: '50%' },
    'middle-right': { top: '50%', left: '75%' },
    'bottom-left': { top: '80%', left: '25%' },
    'bottom-center': { top: '80%', left: '50%' },
    'bottom-right': { top: '80%', left: '75%' }
  };

  // Xác định danh sách tọa độ (nếu mosaic -> 9 điểm)
  let targetPositions = [];
  if (currentIsMosaic) {
    const rows = ['20%', '50%', '80%'];
    const cols = ['25%', '50%', '75%'];
    rows.forEach(r => {
      cols.forEach(c => {
        targetPositions.push({ top: r, left: c });
      });
    });
  } else {
    targetPositions.push(posMap[currentPosition] || { top: '50%', left: '50%' });
  }

  // Góc xoay CSS
  const rotDeg = -currentRotation;

  // Hiển thị lớp dưới nếu layer === 'below'
  const isBelow = (currentLayer === 'below');
  const zIndexVal = isBelow ? 5 : 10;
  const layerFilter = isBelow ? 'blur(0.5px)' : 'none';

  targetPositions.forEach(p => {
    const item = document.createElement('div');
    item.style.position = 'absolute';
    item.style.top = p.top;
    item.style.left = p.left;
    item.style.transform = `translate(-50%, -50%) rotate(${rotDeg}deg)`;
    item.style.opacity = currentTransparency;
    item.style.pointerEvents = 'none';
    item.style.zIndex = zIndexVal;
    item.style.filter = layerFilter;
    item.style.transition = 'all 0.2s ease';
    item.style.whiteSpace = 'nowrap';
    item.style.userSelect = 'none';

    if (currentWatermarkType === 'image') {
      if (currentWatermarkImageDataUrl) {
        const img = document.createElement('img');
        img.src = currentWatermarkImageDataUrl;
        img.style.width = currentIsMosaic ? '42px' : '72px';
        img.style.height = 'auto';
        img.style.objectFit = 'contain';
        item.appendChild(img);
      } else {
        item.innerHTML = '<span style="font-size:0.75rem; color:#94a3b8; font-weight:700; border:1px dashed #cbd5e1; padding:4px 8px; border-radius:4px; background:rgba(255,255,255,0.8);">[Ảnh Watermark]</span>';
      }
    } else {
      // Text Watermark
      item.textContent = displayText;
      item.style.fontFamily = currentFontFamily;
      item.style.fontSize = currentIsMosaic ? `${Math.max(10, currentFontSize * 0.4)}px` : `${Math.max(12, currentFontSize * 0.65)}px`;
      item.style.fontWeight = currentIsBold ? '700' : '600';
      item.style.fontStyle = currentIsItalic ? 'italic' : 'normal';
      item.style.textDecoration = currentIsUnderline ? 'underline' : 'none';
      item.style.color = currentFontColor;
    }

    container.appendChild(item);
  });
}

/**
 * Gửi yêu cầu chèn watermark lên API Backend
 */
function executeToolAction() {
  if (!currentSelectedFile) {
    alert('Vui lòng chọn 1 tệp tài liệu PDF để thực hiện.');
    return;
  }

  if (currentWatermarkType === 'image' && !currentWatermarkImageFile) {
    alert('Vui lòng bấm "CHỌN HÌNH ẢNH" để tải lên ảnh logo bản quyền.');
    return;
  }

  const btn = document.getElementById('btnExecute');
  if (btn) {
    btn.disabled = true;
    btn.innerHTML = '<i class="fas fa-spinner fa-spin"></i> Đang chèn Watermark...';
  }

  const formData = new FormData();
  formData.append('file', currentSelectedFile);
  formData.append('watermark_type', currentWatermarkType);
  formData.append('watermark_text', currentWatermarkText || 'BẢN QUYỀN');
  if (currentWatermarkType === 'image' && currentWatermarkImageFile) {
    formData.append('watermark_image', currentWatermarkImageFile);
  }
  formData.append('position', currentPosition);
  formData.append('is_mosaic', currentIsMosaic ? 'true' : 'false');
  formData.append('rotation', currentRotation);
  formData.append('opacity', currentTransparency);
  formData.append('from_page', currentFromPage);
  if (currentToPage) formData.append('to_page', currentToPage);
  formData.append('layer', currentLayer);
  formData.append('color_hex', currentFontColor);
  formData.append('font_family', currentFontFamily);
  formData.append('font_size', currentFontSize);
  formData.append('is_bold', currentIsBold ? 'true' : 'false');
  formData.append('is_italic', currentIsItalic ? 'true' : 'false');
  formData.append('is_underline', currentIsUnderline ? 'true' : 'false');

  fetch('/pdf/api/them-watermark-pdf', {
    method: 'POST',
    body: formData
  })
  .then(res => res.json())
  .then(data => {
    if (btn) {
      btn.disabled = false;
      btn.innerHTML = 'Chèn Watermark ngay <i class="fas fa-arrow-right"></i>';
    }

    if (data.status === 'success' && data.data) {
      currentDownloadUrl = data.data.download_url;
      currentDownloadFilename = data.data.download_name;

      const metaEl = document.getElementById('downloadMeta');
      if (metaEl) {
        metaEl.innerHTML = `Đã hoàn tất đóng dấu bản quyền cho <strong>${data.data.total_pages} trang</strong>. Dung lượng hoàn tất: <strong>${data.data.result_size_formatted}</strong>.`;
      }

      const saveNotice = document.getElementById('saveAccountNotice');
      if (saveNotice) {
        if (data.data.saved_in_account) {
          saveNotice.style.display = 'block';
          saveNotice.innerHTML = '<i class="fas fa-check-circle" style="color:#10b981; margin-right:6px;"></i> Tệp đã được tự động lưu vào danh sách tệp tài khoản của bạn!';
        } else {
          saveNotice.style.display = 'none';
        }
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
    } else {
      alert(data.message || 'Đã có lỗi xảy ra trong quá trình chèn watermark.');
    }
  })
  .catch(err => {
    if (btn) {
      btn.disabled = false;
      btn.innerHTML = 'Chèn Watermark ngay <i class="fas fa-arrow-right"></i>';
    }
    console.error('Lỗi API watermark:', err);
    alert('Không thể kết nối đến máy chủ. Vui lòng thử lại sau.');
  });
}

/**
 * Tải file kết quả về máy tính/thiết bị
 */
function downloadResultFile() {
  if (currentDownloadUrl) {
    const a = document.createElement('a');
    a.href = currentDownloadUrl;
    if (currentDownloadFilename) a.download = currentDownloadFilename;
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
  } else {
    alert('Không tìm thấy đường dẫn tải về. Vui lòng thử lại.');
  }
}

/**
 * Đặt lại trạng thái để chọn file khác
 */
function resetFileSelection() {
  currentSelectedFile = null;
  currentDownloadUrl = null;
  currentDownloadFilename = null;

  const fileInput = document.getElementById('fileInput');
  if (fileInput) fileInput.value = '';

  const container = document.getElementById('watermarkPreviewContainer');
  if (container) container.innerHTML = '';

  const uploadPanel = document.getElementById('uploadPanel');
  const toolWorkspace = document.getElementById('toolWorkspace');
  const downloadCard = document.getElementById('downloadCard');
  const toolHero = document.getElementById('toolHero');
  const toolContainer = document.getElementById('toolContainer');

  if (toolHero) toolHero.classList.remove('sr-only');
  if (toolContainer) toolContainer.classList.remove('aligned-left');
  if (toolWorkspace) toolWorkspace.classList.remove('active');
  if (downloadCard) downloadCard.classList.remove('show');
  if (uploadPanel) {
    uploadPanel.style.display = 'block';
    uploadPanel.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
  }
}
