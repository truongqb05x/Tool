/* =========================================================
   DEVELOPER TOOL UTILITIES - DEV-TOOL.JS
   Xử lý client-side cho 25 công cụ Developer (JSON, XML, HTML, CSS, JS,
   Base64, URL, Unicode, Escape, Binary, Hex, QR Code)
   ========================================================= */

function toggleFaqItem(el) {
  const parent = el.closest('.tool-faq-item');
  if (parent) parent.classList.toggle('open');
}

document.addEventListener('DOMContentLoaded', function() {
  const inputEl = document.getElementById('devInput');
  const outputEl = document.getElementById('devOutput');
  const btnRun = document.getElementById('btnRun');
  const btnCopy = document.getElementById('btnCopyResult');
  const btnDownload = document.getElementById('btnDownloadDev');
  const slug = window.DEV_TOOL_SLUG || '';

  if (!inputEl || !outputEl || !btnRun) return;

  btnRun.addEventListener('click', function() {
    const val = inputEl.value;
    if (!val.trim()) {
      alert('Vui lòng nhập dữ liệu đầu vào cần xử lý!');
      return;
    }

    try {
      let res = val;

      // A. NHÓM JSON
      if (slug === 'json-formatter') {
        res = JSON.stringify(JSON.parse(val), null, 2);
      } else if (slug === 'json-minifier') {
        res = JSON.stringify(JSON.parse(val));
      } else if (slug === 'json-validator') {
        JSON.parse(val);
        res = '✓ Cú pháp JSON hoàn toàn hợp lệ (Valid JSON)!\nTổng số ký tự: ' + val.length;
      } else if (slug === 'json-to-txt') {
        res = flattenJsonToText(JSON.parse(val));
      }
      // B. NHÓM XML & HTML
      else if (slug === 'xml-formatter') {
        res = formatXml(val);
      } else if (slug === 'xml-minifier') {
        res = val.replace(/>\s+<(?!\/?[cdata])/gi, '><').trim();
      } else if (slug === 'html-formatter') {
        res = formatHtml(val);
      } else if (slug === 'html-minifier') {
        res = val.replace(/<!--[\s\S]*?-->/g, '').replace(/>\s+</g, '><').trim();
      }
      // C. NHÓM CSS & JS
      else if (slug === 'css-formatter') {
        res = formatCss(val);
      } else if (slug === 'css-minifier') {
        res = val.replace(/\/\*[\s\S]*?\*\//g, '')
                 .replace(/\s*([{}:;,])\s*/g, '$1')
                 .replace(/;}/g, '}')
                 .trim();
      } else if (slug === 'javascript-formatter') {
        res = formatSimpleJs(val);
      } else if (slug === 'javascript-minifier') {
        res = val.replace(/\/\*[\s\S]*?\*\//g, '')
                 .replace(/\/\/[^\n\r]*/g, '')
                 .replace(/\s+/g, ' ')
                 .replace(/\s*([{};,:=+\-*/])\s*/g, '$1')
                 .trim();
      }
      // D. NHÓM MÃ HÓA & GIẢI MÃ
      else if (slug === 'base64-encode') {
        res = btoa(unescape(encodeURIComponent(val)));
      } else if (slug === 'base64-decode') {
        res = decodeURIComponent(escape(atob(val.trim())));
      } else if (slug === 'url-encode') {
        res = encodeURIComponent(val);
      } else if (slug === 'url-decode') {
        res = decodeURIComponent(val);
      } else if (slug === 'unicode-encode') {
        res = val.split('').map(function(ch) {
          const code = ch.charCodeAt(0);
          return code > 127 ? '\\u' + ('0000' + code.toString(16)).slice(-4) : ch;
        }).join('');
      } else if (slug === 'unicode-decode') {
        res = val.replace(/\\u([0-9a-fA-F]{4})/g, function(match, hex) {
          return String.fromCharCode(parseInt(hex, 16));
        });
      }
      // E. ESCAPE & UNESCAPE
      else if (slug === 'escape-text') {
        res = val.replace(/&/g, '&amp;')
                 .replace(/</g, '&lt;')
                 .replace(/>/g, '&gt;')
                 .replace(/"/g, '&quot;')
                 .replace(/'/g, '&#039;');
      } else if (slug === 'unescape-text') {
        res = val.replace(/&amp;/g, '&')
                 .replace(/&lt;/g, '<')
                 .replace(/&gt;/g, '>')
                 .replace(/&quot;/g, '"')
                 .replace(/&#039;/g, "'")
                 .replace(/&#39;/g, "'");
      }
      // F. HỆ ĐẾM & NHỊ PHÂN
      else if (slug === 'text-to-binary') {
        res = val.split('').map(function(char) {
          return char.charCodeAt(0).toString(2).padStart(8, '0');
        }).join(' ');
      } else if (slug === 'binary-to-text') {
        res = val.trim().split(/\s+/).map(function(bin) {
          return String.fromCharCode(parseInt(bin, 2));
        }).join('');
      } else if (slug === 'text-to-hex') {
        res = val.split('').map(function(char) {
          return char.charCodeAt(0).toString(16).padStart(2, '0');
        }).join(' ');
      } else if (slug === 'hex-to-text') {
        res = val.trim().replace(/\s+/g, '').match(/.{1,2}/g)?.map(function(hex) {
          return String.fromCharCode(parseInt(hex, 16));
        }).join('') || '';
      } else if (slug === 'text-to-qr-code') {
        res = 'https://api.qrserver.com/v1/create-qr-code/?size=300x300&data=' + encodeURIComponent(val);
      }

      outputEl.value = res;
    } catch (err) {
      outputEl.value = 'Lỗi trong quá trình xử lý: ' + err.message;
    }
  });

  if (btnCopy) {
    btnCopy.addEventListener('click', function() {
      if (!outputEl.value) {
        alert('Chưa có nội dung kết quả để sao chép!');
        return;
      }
      navigator.clipboard.writeText(outputEl.value).then(function() {
        const originalText = btnCopy.innerHTML;
        btnCopy.innerHTML = '<i class="fas fa-check" style="color:#059669;"></i> Đã chép!';
        setTimeout(function() {
          btnCopy.innerHTML = originalText;
        }, 2000);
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

  function flattenJsonToText(obj, prefix = '') {
    let lines = [];
    for (let key in obj) {
      if (Object.prototype.hasOwnProperty.call(obj, key)) {
        const val = obj[key];
        const fullKey = prefix ? prefix + '.' + key : key;
        if (val !== null && typeof val === 'object') {
          lines.push(flattenJsonToText(val, fullKey));
        } else {
          lines.push(fullKey + ': ' + val);
        }
      }
    }
    return lines.join('\n');
  }

  function formatXml(xml) {
    let formatted = '';
    let indent = '';
    const tab = '  ';
    xml.split(/>\s*</).forEach(function(node) {
      if (node.match(/^\/\w/)) indent = indent.substring(tab.length);
      formatted += indent + '<' + node + '>\r\n';
      if (node.match(/^<?\w[^>]*[^\/]$/)) indent += tab;
    });
    return formatted.substring(1, formatted.length - 3);
  }

  function formatHtml(html) {
    let tab = '  ';
    let result = '';
    let indent = '';
    html.split(/>\s*</).forEach(function(element) {
      if (element.match(/^\/\w/)) {
        indent = indent.substring(tab.length);
      }
      result += indent + '<' + element + '>\r\n';
      if (element.match(/^<?\w[^>]*[^\/]$/) && !element.startsWith('input') && !element.startsWith('img') && !element.startsWith('br') && !element.startsWith('hr')) {
        indent += tab;
      }
    });
    return result.substring(1, result.length - 3);
  }

  function formatCss(css) {
    return css.replace(/\s*([\{\}\:\;\,])\s*/g, '$1')
              .replace(/\{/g, ' {\n  ')
              .replace(/\;/g, ';\n  ')
              .replace(/\s*\}\s*/g, '\n}\n\n')
              .replace(/\n\s*\n/g, '\n')
              .trim();
  }

  function formatSimpleJs(js) {
    let tab = '  ';
    let level = 0;
    let lines = js.split('\n');
    return lines.map(function(line) {
      line = line.trim();
      if (line.endsWith('}') || line.startsWith('}')) level = Math.max(0, level - 1);
      let res = tab.repeat(level) + line;
      if (line.endsWith('{')) level++;
      return res;
    }).join('\n');
  }
});
