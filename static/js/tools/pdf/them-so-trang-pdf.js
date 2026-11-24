/* =========================================================
   CÔNG CỤ PDF: THÊM SỐ TRANG PDF - THEM-SO-TRANG-PDF.JS
   Hỗ trợ xem trước trực quan lưới 3x3, lề, số đầu tiên,
   định dạng chữ, thanh công cụ typography (Font, Size, B, I, U, Color)
   và tích hợp xử lý API PyMuPDF chuẩn xác.
   ========================================================= */

let currentSelectedFile = null;
let currentTotalPages = 10; // Mặc định 10 trang cho xem trước ban đầu
let currentPosition = 'top-left'; // Khớp theo ảnh mẫu
let currentMargin = 'recommended';
let currentFormatType = 'page_only';
let currentFontFamily = 'Arial';
let currentFontSize = 11;
let currentIsBold = false;
let currentIsItalic = false;
let currentIsUnderline = false;
let currentFontColor = '#000000';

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

  // Đọc tổng số trang bằng PDF.js để cập nhật xem trước
  if (typeof pdfjsLib !== 'undefined') {
    if (!pdfjsLib.GlobalWorkerOptions.workerSrc) {
      pdfjsLib.GlobalWorkerOptions.workerSrc = '/static/vendor/pdfjs/pdf.worker.min.js';
    }

    const reader = new FileReader();
    reader.onload = function(e) {
      const typedarray = new Uint8Array(e.target.result);
      pdfjsLib.getDocument({ data: typedarray }).promise.then(function(pdf) {
        currentTotalPages = pdf.numPages;
        updateBadgePreview();
      }).catch(function() {
        currentTotalPages = 1;
        updateBadgePreview();
      });
    };
    reader.readAsArrayBuffer(file);
  } else {
    updateBadgePreview();
  }
}

/**
 * Chọn vị trí trên lưới 3x3
 */
function selectGridPosition(pos) {
  currentPosition = pos;

  const cells = document.querySelectorAll('#positionGrid .grid-pos-cell');
  cells.forEach(cell => {
    if (cell.dataset.pos === pos) {
      cell.classList.add('active');
    } else {
      cell.classList.remove('active');
    }
  });

  updateBadgePreview();
}

/**
 * Thay đổi khoảng cách lề (margin)
 */
function onMarginChange() {
  const marginSelect = document.getElementById('selectMargin');
  if (marginSelect) {
    currentMargin = marginSelect.value;
  }
  updateBadgePreview();
}

/**
 * Thay đổi định dạng chữ số trang
 */
function onFormatChange() {
  const formatSelect = document.getElementById('selectFormatType');
  if (formatSelect) {
    currentFormatType = formatSelect.value;
  }
  updateBadgePreview();
}

/**
 * Thay đổi số bắt đầu
 */
function onSettingsChange() {
  updateBadgePreview();
}

/**
 * Thay đổi font chữ hoặc kích thước chữ từ toolbar
 */
function onTypographyChange() {
  const fontSelect = document.getElementById('selectFontFamily');
  const sizeSelect = document.getElementById('selectFontSize');

  if (fontSelect) currentFontFamily = fontSelect.value;
  if (sizeSelect) currentFontSize = parseInt(sizeSelect.value, 10) || 11;

  updateBadgePreview();
}

/**
 * Bật/tắt In đậm (Bold)
 */
function toggleBold() {
  currentIsBold = !currentIsBold;
  const btn = document.getElementById('btnBold');
  if (btn) {
    btn.classList.toggle('active', currentIsBold);
  }
  updateBadgePreview();
}

/**
 * Bật/tắt In nghiêng (Italic)
 */
function toggleItalic() {
  currentIsItalic = !currentIsItalic;
  const btn = document.getElementById('btnItalic');
  if (btn) {
    btn.classList.toggle('active', currentIsItalic);
  }
  updateBadgePreview();
}

/**
 * Bật/tắt Gạch chân (Underline)
 */
function toggleUnderline() {
  currentIsUnderline = !currentIsUnderline;
  const btn = document.getElementById('btnUnderline');
  if (btn) {
    btn.classList.toggle('active', currentIsUnderline);
  }
  updateBadgePreview();
}

/**
 * Mở hộp thoại chọn màu chữ
 */
function openColorPicker() {
  const inputColor = document.getElementById('inputFontColor');
  if (inputColor) {
    inputColor.click();
  }
}

/**
 * Khi người dùng chọn xong mã màu
 */
function onColorPicked(hexColor) {
  currentFontColor = hexColor || '#000000';
  const indicator = document.getElementById('colorIndicator');
  if (indicator) {
    indicator.style.backgroundColor = currentFontColor;
  }
  updateBadgePreview();
}

/**
 * Cập nhật vị trí và kiểu hiển thị của badge xem trước trên thẻ file PDF
 */
function updateBadgePreview() {
  let badge = document.getElementById('pageNumberPreviewBadge');
  const preview = document.getElementById('filePreview');

  if (!badge && preview) {
    badge = document.createElement('div');
    badge.id = 'pageNumberPreviewBadge';
    preview.appendChild(badge);
  }

  if (!badge) return;

  const startInput = document.getElementById('inputStartNumber');
  const startNum = startInput ? parseInt(startInput.value, 10) || 1 : 1;
  const total = currentTotalPages || 10;

  // Tính toán văn bản mẫu
  let sampleText = `${startNum}`;
  if (currentFormatType === 'page_only') {
    sampleText = `${startNum}`;
  } else if (currentFormatType === 'page_total') {
    sampleText = `${startNum} / ${total}`;
  } else if (currentFormatType === 'text_page_total') {
    sampleText = `Trang ${startNum} / ${total}`;
  } else if (currentFormatType === 'text_page_only') {
    sampleText = `Trang ${startNum}`;
  }

  badge.textContent = sampleText;

  // Typography styling
  badge.style.fontFamily = currentFontFamily;
  badge.style.fontSize = `${Math.max(10, currentFontSize)}px`;
  badge.style.fontWeight = currentIsBold ? '700' : '500';
  badge.style.fontStyle = currentIsItalic ? 'italic' : 'normal';
  badge.style.textDecoration = currentIsUnderline ? 'underline' : 'none';
  badge.style.color = currentFontColor;
  badge.style.background = 'rgba(255, 255, 255, 0.9)';
  badge.style.padding = '2px 6px';
  badge.style.borderRadius = '3px';
  badge.style.boxShadow = '0 1px 3px rgba(0,0,0,0.2)';
  badge.style.border = '1px solid rgba(0,0,0,0.1)';

  // Khoảng cách lề trên khung xem trước
  let offset = 12; // Khuyến nghị / mặc định
  if (currentMargin === 'small') offset = 6;
  if (currentMargin === 'large') offset = 20;

  // Reset các thuộc tính tọa độ
  badge.style.top = '';
  badge.style.bottom = '';
  badge.style.left = '';
  badge.style.right = '';
  badge.style.transform = '';

  const pos = currentPosition;
  if (pos === 'top-left') {
    badge.style.top = `${offset}px`;
    badge.style.left = `${offset}px`;
  } else if (pos === 'top-center') {
    badge.style.top = `${offset}px`;
    badge.style.left = '50%';
    badge.style.transform = 'translateX(-50%)';
  } else if (pos === 'top-right') {
    badge.style.top = `${offset}px`;
    badge.style.right = `${offset}px`;
  } else if (pos === 'middle-left') {
    badge.style.top = '50%';
    badge.style.left = `${offset}px`;
    badge.style.transform = 'translateY(-50%)';
  } else if (pos === 'middle-center') {
    badge.style.top = '50%';
    badge.style.left = '50%';
    badge.style.transform = 'translate(-50%, -50%)';
  } else if (pos === 'middle-right') {
    badge.style.top = '50%';
    badge.style.right = `${offset}px`;
    badge.style.transform = 'translateY(-50%)';
  } else if (pos === 'bottom-left') {
    badge.style.bottom = `${offset}px`;
    badge.style.left = `${offset}px`;
  } else if (pos === 'bottom-right') {
    badge.style.bottom = `${offset}px`;
    badge.style.right = `${offset}px`;
  } else { // bottom-center
    badge.style.bottom = `${offset}px`;
    badge.style.left = '50%';
    badge.style.transform = 'translateX(-50%)';
  }
}

/**
 * Gửi yêu cầu chèn số trang lên API Backend
 */
function executeToolAction() {
  if (!currentSelectedFile) {
    alert('Vui lòng chọn 1 tệp tài liệu PDF để thực hiện.');
    return;
  }

  const fromPageInput = document.getElementById('inputFromPage');
  const startNumInput = document.getElementById('inputStartNumber');

  const fromPage = fromPageInput ? parseInt(fromPageInput.value, 10) || 1 : 1;
  const startNumber = startNumInput ? parseInt(startNumInput.value, 10) || 1 : 1;

  const btn = document.getElementById('btnExecute');
  if (btn) {
    btn.disabled = true;
    btn.innerHTML = '<i class="fas fa-spinner fa-spin"></i> Đang chèn số trang...';
  }

  const formData = new FormData();
  formData.append('file', currentSelectedFile);
  formData.append('position', currentPosition);
  formData.append('margin_level', currentMargin);
  formData.append('format_type', currentFormatType);
  formData.append('from_page', fromPage);
  formData.append('start_number', startNumber);
  formData.append('font_family', currentFontFamily);
  formData.append('font_size', currentFontSize);
  formData.append('is_bold', currentIsBold ? 'true' : 'false');
  formData.append('is_italic', currentIsItalic ? 'true' : 'false');
  formData.append('is_underline', currentIsUnderline ? 'true' : 'false');
  formData.append('font_color', currentFontColor);

  fetch('/pdf/api/them-so-trang-pdf', {
    method: 'POST',
    body: formData
  })
  .then(res => res.json())
  .then(data => {
    if (btn) {
      btn.disabled = false;
      btn.innerHTML = 'Đánh số trang ngay <i class="fas fa-arrow-right"></i>';
    }

    if (data.status === 'success' && data.data) {
      currentDownloadUrl = data.data.download_url;
      currentDownloadFilename = data.data.download_name;

      const metaEl = document.getElementById('downloadMeta');
      if (metaEl) {
        metaEl.innerHTML = `Đã hoàn tất đánh số cho <strong>${data.data.total_pages} trang</strong>. Dung lượng: <strong>${data.data.result_size_formatted}</strong>.`;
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
      alert(data.message || 'Đã có lỗi xảy ra trong quá trình đánh số trang.');
    }
  })
  .catch(err => {
    if (btn) {
      btn.disabled = false;
      btn.innerHTML = 'Đánh số trang ngay <i class="fas fa-arrow-right"></i>';
    }
    console.error('Lỗi API đánh số trang:', err);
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

  const badge = document.getElementById('pageNumberPreviewBadge');
  if (badge) badge.remove();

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
