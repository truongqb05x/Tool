const TOOL_DATA = [
  // TRANG TỔNG HỢP CÔNG CỤ PDF
  { name: 'Tất cả công cụ PDF', key: 'tat-ca-cong-cu-pdf', icon: 'fa-file-pdf', cat: 'Công cụ PDF', url: '/pdf' },

  // 24 CÔNG CỤ PDF ĐẦY ĐỦ
  { name: 'Nén PDF', key: 'nen-pdf', icon: 'fa-compress-alt', cat: 'Công cụ PDF', url: '/nen-pdf' },
  { name: 'Gộp PDF', key: 'gop-pdf', icon: 'fa-object-group', cat: 'Công cụ PDF', url: '/gop-pdf' },
  { name: 'Tách PDF', key: 'tach-pdf', icon: 'fa-cut', cat: 'Công cụ PDF', url: '/tach-pdf' },
  { name: 'Xoay PDF', key: 'xoay-pdf', icon: 'fa-redo', cat: 'Công cụ PDF', url: '/xoay-pdf' },
  { name: 'Xóa trang PDF', key: 'xoa-trang-pdf', icon: 'fa-trash-alt', cat: 'Công cụ PDF', url: '/xoa-trang-pdf' },
  { name: 'Sắp xếp trang PDF', key: 'sap-xep-trang-pdf', icon: 'fa-sort-amount-down', cat: 'Công cụ PDF', url: '/sap-xep-trang-pdf' },
  { name: 'Trích xuất trang PDF', key: 'trich-xuat-trang-pdf', icon: 'fa-file-export', cat: 'Công cụ PDF', url: '/trich-xuat-trang-pdf' },
  { name: 'Chuyển Word sang PDF', key: 'word-sang-pdf', icon: 'fa-file-word', cat: 'Công cụ PDF', url: '/word-sang-pdf' },
  { name: 'PDF sang ảnh', key: 'pdf-sang-anh', icon: 'fa-file-image', cat: 'Công cụ PDF', url: '/pdf-sang-anh' },
  { name: 'Ảnh sang PDF', key: 'anh-sang-pdf', icon: 'fa-images', cat: 'Công cụ PDF', url: '/anh-sang-pdf' },
  { name: 'Thêm số trang PDF', key: 'them-so-trang-pdf', icon: 'fa-list-ol', cat: 'Công cụ PDF', url: '/them-so-trang-pdf' },
  { name: 'Thêm watermark PDF', key: 'them-watermark-pdf', icon: 'fa-stamp', cat: 'Công cụ PDF', url: '/them-watermark-pdf' },
  { name: 'Bảo vệ PDF bằng mật khẩu', key: 'bao-ve-pdf', icon: 'fa-lock', cat: 'Công cụ PDF', url: '/bao-ve-pdf' },
  { name: 'Mở khóa PDF', key: 'mo-khoa-pdf', icon: 'fa-unlock-alt', cat: 'Công cụ PDF', url: '/mo-khoa-pdf' },

  // CÁC CÔNG CỤ DANH MỤC KHÁC
  { name: 'Cắt & xoay ảnh', key: 'cat-xoay-anh', icon: 'fa-crop-alt', cat: 'Chỉnh sửa ảnh', url: '/cat-anh' },
  { name: 'Ghép ảnh', key: 'ghep-anh', icon: 'fa-images', cat: 'Chỉnh sửa ảnh', url: '/cat-anh' },
  { name: 'Xóa phông nền', key: 'xoa-phong-nen', icon: 'fa-magic', cat: 'Chỉnh sửa ảnh', url: '/cat-anh' },
  { name: 'Chỉnh màu ảnh', key: 'chinh-mau-anh', icon: 'fa-adjust', cat: 'Chỉnh sửa ảnh', url: '/cat-anh' },
  { name: 'Tạo mã QR', key: 'tao-ma-qr', icon: 'fa-qrcode', cat: 'Ứng dụng App', url: '/tien-ich/tao-ma-qr' },
  { name: 'Máy tính online', key: 'may-tinh-online', icon: 'fa-calculator', cat: 'Ứng dụng App', url: '#' },
  { name: 'Đồng hồ đếm ngược', key: 'dong-ho-dem-nguoc', icon: 'fa-clock', cat: 'Ứng dụng App', url: '#' },
  { name: 'Kiểm tra chính tả', key: 'kiem-tra-chinh-ta', icon: 'fa-spell-check', cat: 'Văn bản', url: '#' },
  { name: 'Đếm ký tự', key: 'dem-ky-tu', icon: 'fa-text-width', cat: 'Văn bản', url: '#' },
  { name: 'Dịch văn bản', key: 'dich-van-ban', icon: 'fa-language', cat: 'Văn bản', url: '#' },
  { name: 'Cắt video', key: 'cat-video', icon: 'fa-cut', cat: 'Video', url: '#' },
  { name: 'Nén video', key: 'nen-video', icon: 'fa-compress', cat: 'Video', url: '#' },
  { name: 'Chuyển đổi định dạng video', key: 'chuyen-doi-video', icon: 'fa-exchange-alt', cat: 'Video', url: '#' },
  { name: 'Chuyển đổi đơn vị', key: 'chuyen-doi-don-vi', icon: 'fa-ruler', cat: 'Tiện ích khác', url: '#' },
  { name: 'Tạo mật khẩu', key: 'tao-mat-khau', icon: 'fa-key', cat: 'Tiện ích khác', url: '#' },
  { name: 'Tạo số ngẫu nhiên', key: 'tao-so-ngau-nhien', icon: 'fa-random', cat: 'Tiện ích khác', url: '#' }
];

let activeSuggestionIndex = -1;
let currentSuggestions = [];

function highlightMatch(text, query) {
  if (!query) return text;
  const normText = removeDiacritics(text).toLowerCase();
  const normQuery = removeDiacritics(query).toLowerCase();
  const idx = normText.indexOf(normQuery);
  if (idx === -1) return text;
  return text.slice(0, idx) + '<mark>' + text.slice(idx, idx + query.length) + '</mark>' + text.slice(idx + query.length);
}

function detectCurrentToolCategory() {
  const rawPath = (window.location.pathname || '/').toLowerCase();
  const normalizedPath = rawPath.replace(/\/index\.html$/, '').replace(/\.html$/, '').replace(/\/+$/, '') || '/';

  // 1. Khớp trực tiếp đường dẫn hiện tại với danh sách công cụ trong TOOL_DATA
  for (let i = 0; i < TOOL_DATA.length; i++) {
    if (TOOL_DATA[i].url === normalizedPath) {
      return TOOL_DATA[i].cat;
    }
  }

  // 2. Fallback theo tiền tố nhóm công cụ (dành cho trang danh mục hoặc công cụ cùng nhóm)
  if (normalizedPath === '/pdf' || normalizedPath.startsWith('/pdf/')) return 'Công cụ PDF';
  if (normalizedPath === '/anh' || normalizedPath.startsWith('/anh/')) return 'Chỉnh sửa ảnh';
  const IMAGE_SLUGS = [
    '/nen-anh', '/cat-anh', '/chuyen-sang-jpg', '/chuyen-tu-jpg',
    '/nang-cap-anh', '/xoa-phong', '/dong-dau-anh',
    '/xoay-anh', '/html-sang-anh', '/lam-mo-mat', '/ghep-anh', '/xoa-phong-nen'
  ];
  if (IMAGE_SLUGS.indexOf(normalizedPath) !== -1) return 'Chỉnh sửa ảnh';
  if (normalizedPath === '/tien-ich' || normalizedPath.startsWith('/tien-ich/')) return 'Ứng dụng App';
  if (normalizedPath === '/van-ban' || normalizedPath.startsWith('/van-ban/') || normalizedPath === '/text' || normalizedPath.startsWith('/text/')) return 'Văn bản';
  const VAN_BAN_SLUGS = [
    '/dem-tu', '/chuyen-chu-thuong', '/loai-bo-khoang-trang-thua', '/loai-bo-dong-trong',
    '/loai-bo-dong-trung-lap', '/dao-nguoc-tung-dong', '/them-tien-to-tung-dong', '/them-hau-to-tung-dong',
    '/danh-so-dong', '/xoa-so-thu-tu-dong', '/trich-xuat-email', '/trich-xuat-so-dien-thoai',
    '/trich-xuat-url', '/trich-xuat-hashtag', '/trich-xuat-tu-khoa', '/so-sanh-van-ban',
    '/chuyen-van-ban-sang-slug', '/gop-danh-sach', '/tach-danh-sach', '/sap-xep-danh-sach',
    '/loc-dong-chua-tu-khoa', '/loc-dong-khong-chua-tu-khoa', '/tim-phan-tu-thieu', '/tim-phan-tu-chung',
    '/chuyen-danh-sach-thanh-csv', '/chuyen-csv-thanh-danh-sach', '/chuyen-danh-sach-thanh-json',
    '/chuyen-json-thanh-danh-sach', '/them-dau-ngoac-vao-tung-dong'
  ];
  if (VAN_BAN_SLUGS.indexOf(normalizedPath) !== -1) return 'Văn bản';
  if (normalizedPath === '/developer' || normalizedPath.startsWith('/developer/')) return 'Công cụ Developer';
  const DEV_SLUGS = [
    '/json-formatter', '/json-minifier', '/json-validator', '/json-to-txt',
    '/xml-formatter', '/xml-minifier', '/html-formatter', '/html-minifier',
    '/css-formatter', '/css-minifier', '/javascript-formatter', '/javascript-minifier',
    '/base64-encode', '/base64-decode', '/url-encode', '/url-decode',
    '/unicode-encode', '/unicode-decode', '/escape-text', '/unescape-text',
    '/binary-to-text', '/hex-to-text', '/text-to-binary', '/text-to-hex', '/text-to-qr-code'
  ];
  if (DEV_SLUGS.indexOf(normalizedPath) !== -1) return 'Công cụ Developer';

  return null;
}

function sortToolsAlphabetically(list) {
  return list.slice().sort(function(a, b) {
    return a.name.localeCompare(b.name, 'vi', { sensitivity: 'base' });
  });
}

function sortToolsWithContext(list) {
  const currentCat = detectCurrentToolCategory();
  if (!currentCat) {
    return sortToolsAlphabetically(list);
  }

  const sameCategory = [];
  const otherCategories = [];
  list.forEach(function(tool) {
    if (tool.cat === currentCat) {
      sameCategory.push(tool);
    } else {
      otherCategories.push(tool);
    }
  });
  return sortToolsAlphabetically(sameCategory).concat(sortToolsAlphabetically(otherCategories));
}

function buildSuggestions(query) {
  const normQuery = removeDiacritics(query).toLowerCase().trim();
  if (!normQuery) {
    return sortToolsWithContext(TOOL_DATA);
  }

  const matched = TOOL_DATA.filter(function(tool) {
    const n = removeDiacritics(tool.name).toLowerCase();
    const c = removeDiacritics(tool.cat).toLowerCase();
    return n.indexOf(normQuery) !== -1 || c.indexOf(normQuery) !== -1;
  });
  return sortToolsWithContext(matched).slice(0, 8);
}

function renderSuggestions(query, suggestionsBox) {
  if (!suggestionsBox) return;
  const trimmedQuery = (query || '').trim();
  currentSuggestions = buildSuggestions(trimmedQuery);
  activeSuggestionIndex = -1;

  if (currentSuggestions.length === 0) {
    suggestionsBox.innerHTML = '<div class="suggestion-empty"><i class="fas fa-search" style="margin-right:6px;"></i>Không tìm thấy công cụ phù hợp với "' + escapeHtml(trimmedQuery) + '"</div>';
    suggestionsBox.classList.add('show');
    return;
  }

  let html = '';
  currentSuggestions.forEach(function(tool, i) {
    html += '<div class="suggestion-item" data-index="' + i + '" data-name="' + escapeHtml(tool.name) + '" data-url="' + (tool.url || '#') + '">'
          +   '<div class="s-icon"><i class="fas ' + tool.icon + '"></i></div>'
          +   '<div class="s-body">'
          +     '<strong>' + highlightMatch(tool.name, trimmedQuery) + '</strong>'
          +     '<span>' + escapeHtml(tool.cat) + '</span>'
          +   '</div>'
          +   '<i class="fas fa-arrow-right s-arrow"></i>'
          + '</div>';
  });
  html += '<div class="suggestion-footer"><kbd>↑</kbd> <kbd>↓</kbd> để chọn · <kbd>Enter</kbd> để mở · <kbd>Esc</kbd> để đóng</div>';

  suggestionsBox.innerHTML = html;
  suggestionsBox.classList.add('show');

  suggestionsBox.querySelectorAll('.suggestion-item').forEach(function(item) {
    item.addEventListener('click', function() {
      selectSuggestion(this.getAttribute('data-name'), this.getAttribute('data-url'));
    });
  });
}

function resolveToolUrl(url) {
  if (!url || url === '#' || url.startsWith('http')) return url;
  if (url.startsWith('/')) return url;
  return '/' + url.replace(/^\.\.\//, '').replace(/\.html$/, '');
}

function selectSuggestion(name, url) {
  const searchInput = document.getElementById('searchInput');
  const suggestionsBox = document.getElementById('searchSuggestions');
  if (searchInput) searchInput.value = name;
  if (suggestionsBox) {
    suggestionsBox.classList.remove('show');
    suggestionsBox.innerHTML = '';
  }
  if (url && url !== '#') {
    window.location.href = resolveToolUrl(url);
  }
}

function updateActiveItem(suggestionsBox) {
  if (!suggestionsBox) return;
  const items = suggestionsBox.querySelectorAll('.suggestion-item');
  items.forEach(function(it, i) {
    it.classList.toggle('active', i === activeSuggestionIndex);
  });
  if (activeSuggestionIndex >= 0 && items[activeSuggestionIndex]) {
    items[activeSuggestionIndex].scrollIntoView({ block: 'nearest' });
  }
}

function initSearch() {
  const searchInput = document.getElementById('searchInput');
  const suggestionsBox = document.getElementById('searchSuggestions');
  const searchSubmitBtn = document.getElementById('searchSubmitBtn');
  if (!searchInput) return;

  searchInput.addEventListener('input', function() {
    renderSuggestions(this.value, suggestionsBox);
  });

  searchInput.addEventListener('keydown', function(e) {
    if (!suggestionsBox) return;
    const isOpen = suggestionsBox.classList.contains('show');
    const items = suggestionsBox.querySelectorAll('.suggestion-item');

    if (e.key === 'ArrowDown') {
      if (!isOpen) { renderSuggestions(this.value, suggestionsBox); return; }
      e.preventDefault();
      activeSuggestionIndex = (activeSuggestionIndex + 1) % items.length;
      updateActiveItem(suggestionsBox);
    } else if (e.key === 'ArrowUp') {
      if (!isOpen) return;
      e.preventDefault();
      activeSuggestionIndex = (activeSuggestionIndex - 1 + items.length) % items.length;
      updateActiveItem(suggestionsBox);
    } else if (e.key === 'Enter') {
      if (isOpen && activeSuggestionIndex >= 0 && items[activeSuggestionIndex]) {
        e.preventDefault();
        selectSuggestion(items[activeSuggestionIndex].getAttribute('data-name'), items[activeSuggestionIndex].getAttribute('data-url'));
      } else if (isOpen && items.length > 0) {
        e.preventDefault();
        selectSuggestion(items[0].getAttribute('data-name'), items[0].getAttribute('data-url'));
      }
    } else if (e.key === 'Escape') {
      suggestionsBox.classList.remove('show');
      activeSuggestionIndex = -1;
    }
  });

  if (searchSubmitBtn) {
    searchSubmitBtn.addEventListener('click', function() {
      if (suggestionsBox && suggestionsBox.classList.contains('show') && currentSuggestions.length > 0) {
        const idx = activeSuggestionIndex >= 0 ? activeSuggestionIndex : 0;
        selectSuggestion(currentSuggestions[idx].name, currentSuggestions[idx].url);
      }
    });
  }

  document.addEventListener('click', function(e) {
    if (suggestionsBox && !suggestionsBox.contains(e.target) && e.target !== searchInput) {
      suggestionsBox.classList.remove('show');
      activeSuggestionIndex = -1;
    }
  });

  searchInput.addEventListener('focus', function() {
    if (suggestionsBox) renderSuggestions(this.value, suggestionsBox);
  });

  searchInput.addEventListener('click', function() {
    if (suggestionsBox && !suggestionsBox.classList.contains('show')) {
      renderSuggestions(this.value, suggestionsBox);
    }
  });

  // Tự động tìm kiếm nếu URL có tham số ?search=...
  const params = new URLSearchParams(window.location.search);
  const q = params.get('search');
  if (q) {
    searchInput.value = q;
    if (suggestionsBox) renderSuggestions(q, suggestionsBox);
  }
}
