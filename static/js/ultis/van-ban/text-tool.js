/* =========================================================
   TEXT & LIST TOOL UTILITIES - TEXT-TOOL.JS
   Xử lý client-side cho 29 công cụ Văn bản & Danh sách
   ========================================================= */

function toggleFaqItem(el) {
  const parent = el.closest('.tool-faq-item');
  if (parent) parent.classList.toggle('open');
}

document.addEventListener('DOMContentLoaded', function() {
  const inputEl = document.getElementById('inputText');
  const inputBEl = document.getElementById('inputTextB');
  const outputEl = document.getElementById('outputText');
  const btnExec = document.getElementById('btnExecute');
  const btnCopy = document.getElementById('btnCopy');
  const btnDownload = document.getElementById('btnDownloadTxt');
  const countLabel = document.getElementById('charCountLabel');
  const outCountLabel = document.getElementById('outCountLabel');
  const slug = window.TEXT_TOOL_SLUG || '';

  if (!inputEl || !outputEl || !btnExec) return;

  function updateStats() {
    const val = inputEl.value;
    const words = val.trim() ? val.trim().split(/\s+/).length : 0;
    const lines = val ? val.split(/\r?\n/).length : 0;
    if (countLabel) countLabel.textContent = `${val.length} ký tự · ${words} từ · ${lines} dòng`;

    const outVal = outputEl.value;
    const outLines = outVal ? outVal.split(/\r?\n/).length : 0;
    if (outCountLabel) outCountLabel.textContent = `${outVal.length} ký tự · ${outLines} dòng`;
  }

  inputEl.addEventListener('input', updateStats);

  btnExec.addEventListener('click', function() {
    const text = inputEl.value;
    const textB = inputBEl ? inputBEl.value : '';
    if (!text) {
      alert('Vui lòng nhập văn bản cần xử lý!');
      return;
    }

    const lines = text.split(/\r?\n/);
    let res = text;

    if (slug === 'dem-tu') {
      const words = text.trim().split(/\s+/).filter(Boolean);
      const sentences = text.split(/[.!?]+/).filter(s => s.trim() !== '').length;
      const paragraphs = text.split(/\n\s*\n/).filter(p => p.trim() !== '').length || (text.trim() ? 1 : 0);
      res = [
        `Tổng số từ: ${words.length}`,
        `Tổng số ký tự (kể cả khoảng trắng): ${text.length}`,
        `Tổng số ký tự (không khoảng trắng): ${text.replace(/\s/g, '').length}`,
        `Tổng số dòng: ${lines.length}`,
        `Tổng số câu: ${sentences}`,
        `Tổng số đoạn văn: ${paragraphs}`
      ].join('\n');
    } else if (slug === 'chuyen-chu-thuong') {
      const mode = document.getElementById('caseMode')?.value || 'lower';
      if (mode === 'upper') res = text.toUpperCase();
      else if (mode === 'sentence') res = text.toLowerCase().replace(/(^\s*\w|[.!?]\s+\w)/g, c => c.toUpperCase());
      else if (mode === 'title') res = text.toLowerCase().replace(/(^|\s)\S/g, c => c.toUpperCase());
      else res = text.toLowerCase();
    } else if (slug === 'loai-bo-khoang-trang-thua') {
      res = lines.map(l => l.replace(/[ \t]+/g, ' ').trim()).join('\n');
    } else if (slug === 'loai-bo-dong-trong') {
      res = lines.filter(l => l.trim() !== '').join('\n');
    } else if (slug === 'loai-bo-dong-trung-lap') {
      res = Array.from(new Set(lines)).join('\n');
    } else if (slug === 'dao-nguoc-tung-dong') {
      res = lines.slice().reverse().join('\n');
    } else if (slug === 'them-tien-to-tung-dong') {
      const prefix = document.getElementById('affixInput')?.value ?? '';
      res = lines.map(l => prefix + l).join('\n');
    } else if (slug === 'them-hau-to-tung-dong') {
      const suffix = document.getElementById('affixInput')?.value ?? '';
      res = lines.map(l => l + suffix).join('\n');
    } else if (slug === 'danh-so-dong') {
      res = lines.map((l, idx) => `${idx + 1}. ${l}`).join('\n');
    } else if (slug === 'xoa-so-thu-tu-dong') {
      res = lines.map(l => l.replace(/^\s*\d+[.)\-\s]+/, '')).join('\n');
    } else if (slug === 'trich-xuat-email') {
      res = (text.match(/[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}/g) || []).join('\n');
    } else if (slug === 'trich-xuat-so-dien-thoai') {
      res = (text.match(/(?:\+84|0)(?:[\s.-]?\d){8,10}/g) || []).map(s => s.trim()).join('\n');
    } else if (slug === 'trich-xuat-url') {
      res = (text.match(/https?:\/\/[^\s"'<>]+/g) || []).join('\n');
    } else if (slug === 'trich-xuat-hashtag') {
      res = (text.match(/#[\p{L}\p{N}_]+/gu) || []).join('\n');
    } else if (slug === 'trich-xuat-tu-khoa') {
      const freq = {};
      text.toLowerCase().split(/[^\p{L}\p{N}]+/u).filter(w => w.length > 2).forEach(w => {
        freq[w] = (freq[w] || 0) + 1;
      });
      res = Object.entries(freq).sort((a, b) => b[1] - a[1]).slice(0, 30).map(([w, c]) => `${w} (${c})`).join('\n');
    } else if (slug === 'so-sanh-van-ban') {
      const linesB = textB.split(/\r?\n/);
      const maxLen = Math.max(lines.length, linesB.length);
      const diff = [];
      for (let i = 0; i < maxLen; i++) {
        const a = lines[i] ?? '';
        const b = linesB[i] ?? '';
        if (a !== b) diff.push(`Dòng ${i + 1}:\n- A: ${a}\n+ B: ${b}`);
      }
      res = diff.length ? diff.join('\n\n') : 'Hai văn bản giống nhau hoàn toàn.';
    } else if (slug === 'chuyen-van-ban-sang-slug') {
      res = text.toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g, '').replace(/[đĐ]/g, 'd').replace(/[^a-z0-9\s-]/g, '').trim().replace(/\s+/g, '-');
    } else if (slug === 'gop-danh-sach') {
      const linesB = textB ? textB.split(/\r?\n/) : [];
      res = lines.concat(linesB).join('\n');
    } else if (slug === 'tach-danh-sach') {
      const size = Math.max(1, parseInt(document.getElementById('splitSize')?.value || '5', 10));
      const chunks = [];
      for (let i = 0; i < lines.length; i += size) {
        chunks.push(`--- Phần ${chunks.length + 1} ---\n` + lines.slice(i, i + size).join('\n'));
      }
      res = chunks.join('\n\n');
    } else if (slug === 'sap-xep-danh-sach') {
      const mode = document.getElementById('sortMode')?.value || 'az';
      const copy = lines.slice();
      if (mode === 'za') copy.sort((a, b) => b.localeCompare(a, 'vi'));
      else if (mode === 'len-asc') copy.sort((a, b) => a.length - b.length);
      else if (mode === 'len-desc') copy.sort((a, b) => b.length - a.length);
      else copy.sort((a, b) => a.localeCompare(b, 'vi'));
      res = copy.join('\n');
    } else if (slug === 'loc-dong-chua-tu-khoa') {
      const kw = (document.getElementById('filterKeyword')?.value || '').toLowerCase();
      res = lines.filter(l => l.toLowerCase().includes(kw)).join('\n');
    } else if (slug === 'loc-dong-khong-chua-tu-khoa') {
      const kw = (document.getElementById('filterKeyword')?.value || '').toLowerCase();
      res = lines.filter(l => !kw || !l.toLowerCase().includes(kw)).join('\n');
    } else if (slug === 'tim-phan-tu-thieu') {
      const setB = new Set(textB.split(/\r?\n/).map(s => s.trim()).filter(Boolean));
      res = lines.filter(s => s.trim() && !setB.has(s.trim())).join('\n');
    } else if (slug === 'tim-phan-tu-chung') {
      const setB = new Set(textB.split(/\r?\n/).map(s => s.trim()).filter(Boolean));
      res = Array.from(new Set(lines.map(s => s.trim()).filter(s => s && setB.has(s)))).join('\n');
    } else if (slug === 'chuyen-danh-sach-thanh-csv') {
      res = lines.map(l => `"${l.replace(/"/g, '""')}"`).join(',');
    } else if (slug === 'chuyen-csv-thanh-danh-sach') {
      res = text.split(',').map(s => s.trim().replace(/^"|"$/g, '')).join('\n');
    } else if (slug === 'chuyen-danh-sach-thanh-json') {
      res = JSON.stringify(lines, null, 2);
    } else if (slug === 'chuyen-json-thanh-danh-sach') {
      try {
        const arr = JSON.parse(text);
        res = Array.isArray(arr) ? arr.map(String).join('\n') : String(arr);
      } catch (e) {
        alert('Chuỗi JSON đầu vào không hợp lệ!');
        return;
      }
    } else if (slug === 'them-dau-ngoac-vao-tung-dong') {
      const wt = document.getElementById('wrapType')?.value || 'double';
      const pairs = { double: ['"', '"'], single: ["'", "'"], paren: ['(', ')'], bracket: ['[', ']'], brace: ['{', '}'] };
      const [l, r] = pairs[wt] || ['"', '"'];
      res = lines.map(line => `${l}${line}${r}`).join('\n');
    }

    outputEl.value = res;
    updateStats();
  });

  if (btnCopy) {
    btnCopy.addEventListener('click', function() {
      if (!outputEl.value) {
        alert('Không có nội dung để sao chép!');
        return;
      }
      navigator.clipboard.writeText(outputEl.value).then(() => {
        const orig = btnCopy.innerHTML;
        btnCopy.innerHTML = '<i class="fas fa-check"></i> Đã sao chép!';
        setTimeout(() => { btnCopy.innerHTML = orig; }, 1500);
      });
    });
  }

  if (btnDownload) {
    btnDownload.addEventListener('click', function() {
      if (!outputEl.value) {
        alert('Chưa có kết quả để tải về!');
        return;
      }
      const blob = new Blob([outputEl.value], { type: 'text/plain;charset=utf-8' });
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = `${slug}-ket-qua.txt`;
      a.click();
      setTimeout(() => URL.revokeObjectURL(url), 1000);
    });
  }
});
