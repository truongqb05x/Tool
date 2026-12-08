/* =========================================================
   CÔNG CỤ CẮT ẢNH - CAT-ANH.JS
   Khung cắt trực quan tương tác (kéo/resize 8 điểm) đồng bộ 2 chiều với
   Width, Height, Position X, Position Y (theo pixel ảnh gốc).
   ========================================================= */

currentToolSlug = 'cat-anh';

let naturalW = 0;
let naturalH = 0;
let cropState = { x: 0, y: 0, width: 0, height: 0 };
let dragInfo = null;

function clamp(val, min, max) {
  return Math.max(min, Math.min(max, val));
}

function onImageLoaded(img) {
  naturalW = img.naturalWidth || 0;
  naturalH = img.naturalHeight || 0;
  if (!naturalW || !naturalH) return;

  // Khởi tạo khung cắt mặc định căn giữa (~85% kích thước ảnh) để dễ nhận biết vùng cắt
  const initW = Math.max(1, Math.round(naturalW * 0.85));
  const initH = Math.max(1, Math.round(naturalH * 0.85));
  cropState = {
    x: Math.floor((naturalW - initW) / 2),
    y: Math.floor((naturalH - initH) / 2),
    width: initW,
    height: initH
  };

  syncInputsFromState();
  requestAnimationFrame(renderCropBox);
}

function syncInputsFromState() {
  const widthInput = document.getElementById('cropWidthInput');
  const heightInput = document.getElementById('cropHeightInput');
  const xInput = document.getElementById('cropXInput');
  const yInput = document.getElementById('cropYInput');

  if (widthInput) widthInput.value = Math.round(cropState.width);
  if (heightInput) heightInput.value = Math.round(cropState.height);
  if (xInput) xInput.value = Math.round(cropState.x);
  if (yInput) yInput.value = Math.round(cropState.y);
}

function renderCropBox() {
  const img = document.getElementById('imagePreview');
  const cropBox = document.getElementById('cropBox');
  if (!img || !cropBox || !naturalW || !naturalH) return;

  const dispW = img.clientWidth;
  const dispH = img.clientHeight;
  if (!dispW || !dispH) return;

  const scaleX = dispW / naturalW;
  const scaleY = dispH / naturalH;

  cropBox.style.left = `${cropState.x * scaleX}px`;
  cropBox.style.top = `${cropState.y * scaleY}px`;
  cropBox.style.width = `${cropState.width * scaleX}px`;
  cropBox.style.height = `${cropState.height * scaleY}px`;
}

function handleManualInputChange() {
  if (!naturalW || !naturalH) return;

  const widthInput = document.getElementById('cropWidthInput');
  const heightInput = document.getElementById('cropHeightInput');
  const xInput = document.getElementById('cropXInput');
  const yInput = document.getElementById('cropYInput');

  let x = parseInt(xInput?.value, 10);
  let y = parseInt(yInput?.value, 10);
  let w = parseInt(widthInput?.value, 10);
  let h = parseInt(heightInput?.value, 10);

  if (isNaN(x)) x = 0;
  if (isNaN(y)) y = 0;
  x = clamp(x, 0, naturalW - 1);
  y = clamp(y, 0, naturalH - 1);

  if (isNaN(w) || w < 1) w = 1;
  if (isNaN(h) || h < 1) h = 1;
  w = clamp(w, 1, naturalW - x);
  h = clamp(h, 1, naturalH - y);

  cropState = { x, y, width: w, height: h };
  renderCropBox();
}

function initCropInteraction() {
  const cropBox = document.getElementById('cropBox');
  const img = document.getElementById('imagePreview');
  if (!cropBox || !img) return;

  cropBox.addEventListener('pointerdown', function(e) {
    if (!naturalW || !naturalH || !img.clientWidth || !img.clientHeight) return;
    e.preventDefault();

    const handleEl = e.target.closest('.crop-handle');
    const mode = handleEl ? handleEl.dataset.handle : 'move';

    dragInfo = {
      mode,
      startClientX: e.clientX,
      startClientY: e.clientY,
      startState: { ...cropState }
    };
  });

  window.addEventListener('pointermove', function(e) {
    if (!dragInfo || !naturalW || !naturalH || !img.clientWidth || !img.clientHeight) return;

    const scaleX = naturalW / img.clientWidth;
    const scaleY = naturalH / img.clientHeight;
    const dx = (e.clientX - dragInfo.startClientX) * scaleX;
    const dy = (e.clientY - dragInfo.startClientY) * scaleY;
    const s = dragInfo.startState;
    const minSize = Math.min(20, naturalW, naturalH);

    if (dragInfo.mode === 'move') {
      cropState.x = Math.round(clamp(s.x + dx, 0, naturalW - s.width));
      cropState.y = Math.round(clamp(s.y + dy, 0, naturalH - s.height));
    } else {
      let left = s.x;
      let top = s.y;
      let right = s.x + s.width;
      let bottom = s.y + s.height;

      if (dragInfo.mode.includes('w')) {
        left = clamp(s.x + dx, 0, right - minSize);
      }
      if (dragInfo.mode.includes('e')) {
        right = clamp(s.x + s.width + dx, left + minSize, naturalW);
      }
      if (dragInfo.mode.includes('n')) {
        top = clamp(s.y + dy, 0, bottom - minSize);
      }
      if (dragInfo.mode.includes('s')) {
        bottom = clamp(s.y + s.height + dy, top + minSize, naturalH);
      }

      cropState = {
        x: Math.round(left),
        y: Math.round(top),
        width: Math.max(1, Math.round(right - left)),
        height: Math.max(1, Math.round(bottom - top))
      };
    }

    syncInputsFromState();
    renderCropBox();
  });

  window.addEventListener('pointerup', function() {
    dragInfo = null;
  });

  ['cropWidthInput', 'cropHeightInput', 'cropXInput', 'cropYInput'].forEach(id => {
    const el = document.getElementById(id);
    if (el) {
      el.addEventListener('input', handleManualInputChange);
      el.addEventListener('blur', syncInputsFromState);
    }
  });

  if (typeof ResizeObserver !== 'undefined') {
    const ro = new ResizeObserver(() => renderCropBox());
    ro.observe(img);
  }
  window.addEventListener('resize', renderCropBox);
}

document.addEventListener('DOMContentLoaded', initCropInteraction);

function executeToolAction() {
  if (!currentImageFile) {
    alert('Vui lòng chọn hình ảnh để cắt.');
    return;
  }

  handleManualInputChange();
  syncInputsFromState();

  const { x, y, width, height } = cropState;
  if (!width || width <= 0 || !height || height <= 0) {
    alert('Vui lòng chọn hoặc nhập kích thước vùng cắt hợp lệ.');
    return;
  }

  const formData = new FormData();
  formData.append('file', currentImageFile);
  formData.append('width', width);
  formData.append('height', height);
  formData.append('x', x);
  formData.append('y', y);

  sendImageApi('/api/cat-anh', formData, {
    successTitle: 'Đã cắt hình ảnh thành công!',
    buildMeta: function(d) {
      const w = d.cropped_width || width;
      const h = d.cropped_height || height;
      return `Kích thước sau khi cắt: <strong>${w} x ${h} px</strong> (vị trí X: ${x}, Y: ${y}).`;
    }
  });
}
