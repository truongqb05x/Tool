/**
 * TOOLHUB - TOOL STATUS SYNC (TOOL-STATUS.JS)
 * Tự động đồng bộ trạng thái Bật / Tắt công cụ từ Admin vào toàn bộ giao diện người dùng:
 * - Khi công cụ bị tắt: Làm mờ/gắn nhãn [Tạm dừng], chặn click và hiển thị modal lý do tắt
 * - Khi truy cập trực tiếp URL công cụ đã tắt: Hiển thị modal thông báo bảo trì và điều hướng về trang chủ
 */

(function() {
  document.addEventListener('DOMContentLoaded', function() {
    initToolStatusSync();
  });

  async function initToolStatusSync() {
    // Không chạy trong trang admin
    if (window.location.pathname.startsWith('/admin')) return;

    try {
      const res = await fetch('/api/tools/status');
      if (!res.ok) return;
      const data = await res.json();
      if (!data.success || !data.disabled_tools) return;

      const disabledMap = data.disabled_tools; // { slug: reason, route_url: reason }
      const disabledKeys = Object.keys(disabledMap);
      if (disabledKeys.length === 0) return;

      const currentPath = window.location.pathname.replace(/\/$/, "");

      // 1. Kiểm tra nếu người dùng đang truy cập trực tiếp vào trang của công cụ đã tắt
      for (const [key, reason] of Object.entries(disabledMap)) {
        if (currentPath.endsWith('/' + key) || currentPath === key) {
          showToolMaintenanceModal('Thông Báo Tạm Dừng Tính Năng', reason, true);
          return;
        }
      }

      // 2. Cập nhật các thẻ công cụ trên giao diện (index.html, danh mục, menu sidebar)
      disabledKeys.forEach(function(key) {
        const reason = disabledMap[key];
        
        // Tìm các liên kết trỏ tới công cụ này
        const selector = `a[href$="/${key}"], a[href$="/${key}.html"], a[href="${key}"]`;
        const links = document.querySelectorAll(selector);

        links.forEach(function(link) {
          // A. Nếu là card trong trang xem tất cả (.pdf-tool-card)
          const pdfCard = link.closest('.pdf-tool-card') || (link.classList.contains('pdf-tool-card') ? link : null);
          if (pdfCard) {
            pdfCard.style.opacity = '0.65';
            pdfCard.style.filter = 'grayscale(35%)';
            pdfCard.style.cursor = 'pointer';

            const cardTitle = pdfCard.querySelector('.pdf-card-title');
            if (cardTitle && !cardTitle.querySelector('.badge-disabled-pill')) {
              const badge = document.createElement('span');
              badge.className = 'badge-disabled-pill';
              badge.style.cssText = 'background:#fee2e2; color:#dc2626; font-size:0.7rem; padding:2px 7px; border-radius:10px; margin-left:6px; font-weight:600; display:inline-flex; align-items:center; gap:4px;';
              badge.innerHTML = '<i class="fas fa-pause-circle"></i> Tạm dừng';
              cardTitle.appendChild(badge);
            }

            const cardBtn = pdfCard.querySelector('.pdf-card-btn');
            if (cardBtn) {
              cardBtn.innerHTML = '<i class="fas fa-info-circle"></i> Bảo trì';
              cardBtn.style.color = '#dc2626';
            }

            pdfCard.addEventListener('click', function(e) {
              e.preventDefault();
              e.stopPropagation();
              const toolName = (cardTitle ? cardTitle.textContent.replace('Tạm dừng', '') : 'Công cụ').trim();
              showToolMaintenanceModal(toolName, reason, false);
            });
            return;
          }

          // B. Nếu là dòng trong trang chủ (.tool-row)
          const toolRow = link.closest('.tool-row');
          if (toolRow) {
            toolRow.style.opacity = '0.65';
            const h4 = toolRow.querySelector('.tr-body h4');
            if (h4 && !h4.querySelector('.badge-disabled-pill')) {
              const badge = document.createElement('span');
              badge.className = 'badge-disabled-pill';
              badge.style.cssText = 'background:#fee2e2; color:#dc2626; font-size:0.7rem; padding:2px 7px; border-radius:10px; margin-left:6px; font-weight:600; display:inline-flex; align-items:center; gap:4px;';
              badge.innerHTML = '<i class="fas fa-pause-circle"></i> Tạm dừng';
              h4.appendChild(badge);
            }

            const trAction = toolRow.querySelector('.tr-action a');
            if (trAction) {
              trAction.style.background = '#e5e7eb';
              trAction.style.color = '#6b7280';
              trAction.style.borderColor = '#d1d5db';
              trAction.textContent = 'Bảo trì';
            }

            toolRow.addEventListener('click', function(e) {
              e.preventDefault();
              e.stopPropagation();
              const toolName = (h4 ? h4.textContent.replace('Tạm dừng', '') : 'Công cụ').trim();
              showToolMaintenanceModal(toolName, reason, false);
            });
            return;
          }

          // C. Nếu là liên kết trong menu sidebar
          const li = link.closest('li');
          if (li) {
            link.style.opacity = '0.65';
            if (!link.querySelector('.badge-disabled-sidebar')) {
              const span = document.createElement('span');
              span.className = 'badge-disabled-sidebar';
              span.style.cssText = 'color:#dc2626; font-size:0.72rem; margin-left:auto; font-weight:600;';
              span.textContent = ' (Tạm dừng)';
              link.appendChild(span);
            }
            link.addEventListener('click', function(e) {
              e.preventDefault();
              e.stopPropagation();
              const toolName = link.textContent.replace('(Tạm dừng)', '').trim();
              showToolMaintenanceModal(toolName, reason, false);
            });
          }
        });
      });

    } catch (err) {
      console.warn('[ToolStatusSync] Error checking tool status:', err);
    }
  }

  /**
   * Hiển thị Modal thông báo bảo trì/lý do tắt tính năng
   */
  function showToolMaintenanceModal(toolName, reasonText, redirectHomeOnClose) {
    let overlay = document.getElementById('toolMaintenanceModalOverlay');
    if (!overlay) {
      overlay = document.createElement('div');
      overlay.id = 'toolMaintenanceModalOverlay';
      overlay.className = 'modal-overlay';
      overlay.style.cssText = 'position:fixed; top:0; left:0; right:0; bottom:0; background:rgba(0,0,0,0.6); z-index:99999; display:flex; align-items:center; justify-content:center; padding:15px;';
      
      overlay.innerHTML = `
        <div class="modal" style="background:#fff; border-radius:8px; max-width:460px; width:100%; box-shadow:0 12px 36px rgba(0,0,0,0.3); overflow:hidden; animation:modalFadeIn 0.2s ease;">
          <div style="background:#fff3cd; border-bottom:1px solid #ffeeba; padding:14px 18px; display:flex; align-items:center; justify-content:space-between;">
            <div style="display:flex; align-items:center; gap:10px; color:#856404; font-weight:700; font-size:1rem;">
              <i class="fas fa-exclamation-triangle" style="font-size:1.2rem; color:#d97706;"></i>
              <span id="tmmTitle">Thông Báo Tạm Dừng Tính Năng</span>
            </div>
            <button type="button" id="tmmCloseBtn" style="background:none; border:none; font-size:1.3rem; color:#856404; cursor:pointer;">&times;</button>
          </div>
          <div style="padding:20px 20px 24px;">
            <div style="text-align:center; margin-bottom:16px;">
              <div style="width:64px; height:64px; border-radius:50%; background:#fef3c7; color:#d97706; display:inline-flex; align-items:center; justify-content:center; font-size:1.8rem; margin-bottom:12px;">
                <i class="fas fa-tools"></i>
              </div>
              <h4 id="tmmToolName" style="margin:0 0 8px; color:#1f2937; font-size:1.15rem; font-weight:700;">Tính năng đang tạm dừng</h4>
            </div>
            <div style="background:#f9fafb; border:1px solid #e5e7eb; border-radius:6px; padding:14px; color:#4b5563; font-size:0.92rem; line-height:1.5;" id="tmmReason">
              Tính năng này hiện đang được tạm dừng để bảo trì hoặc nâng cấp hệ thống. Vui lòng quay lại sau!
            </div>
            <div style="margin-top:20px; display:flex; justify-content:center; gap:10px;">
              <button type="button" id="tmmOkBtn" style="background:#2563eb; color:#fff; border:none; padding:10px 24px; border-radius:6px; font-weight:600; cursor:pointer; font-size:0.95rem;">
                <i class="fas fa-arrow-left" style="margin-right:6px;"></i> Quay về Trang chủ
              </button>
            </div>
          </div>
        </div>
      `;
      document.body.appendChild(overlay);
    }

    const titleEl = document.getElementById('tmmToolName');
    const reasonEl = document.getElementById('tmmReason');
    const closeBtn = document.getElementById('tmmCloseBtn');
    const okBtn = document.getElementById('tmmOkBtn');

    if (titleEl) titleEl.textContent = toolName ? `Tính năng "${toolName}" đang tạm dừng` : 'Tính năng đang tạm dừng';
    if (reasonEl) reasonEl.textContent = reasonText || 'Tính năng này hiện đang được tạm dừng để bảo trì nâng cấp, vui lòng quay lại sau!';

    overlay.style.display = 'flex';

    function closeModal() {
      overlay.style.display = 'none';
      if (redirectHomeOnClose) {
        window.location.href = '/';
      }
    }

    closeBtn.onclick = closeModal;
    okBtn.onclick = function() {
      window.location.href = '/';
    };
    overlay.onclick = function(e) {
      if (e.target === overlay) closeModal();
    };
  }

  window.showToolMaintenanceModal = showToolMaintenanceModal;
})();
