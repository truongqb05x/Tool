/* =========================================================
   TRANG BÁO LỖI & GÓP Ý - GOP-Y.JS
   Xử lý form riêng theo từng tab Loại phản hồi và gửi tới /api/feedback
   ========================================================= */

const SUBMIT_LABELS = {
  bug: 'Gửi báo lỗi',
  suggestion: 'Gửi góp ý',
  other: 'Gửi liên hệ'
};

function getActiveFeedbackType() {
  const checked = document.querySelector('input[name="feedback_type"]:checked');
  return checked ? checked.value : 'bug';
}

function getActivePanel() {
  const activeType = getActiveFeedbackType();
  return document.querySelector(`.fb-tab-panel[data-panel="${activeType}"]`);
}

function syncActiveTabPanel(feedbackType) {
  document.querySelectorAll('.fb-tab-panel').forEach(function(panel) {
    const isTarget = panel.getAttribute('data-panel') === feedbackType;
    panel.classList.toggle('active', isTarget);
    panel.querySelectorAll('input, select, textarea').forEach(function(field) {
      field.disabled = !isTarget;
    });
  });

  const submitText = document.getElementById('feedbackSubmitText');
  if (submitText) {
    submitText.textContent = SUBMIT_LABELS[feedbackType] || 'Gửi phản hồi';
  }
}

function selectFeedbackType(labelEl) {
  document.querySelectorAll('.fb-type-option').forEach(function(item) {
    item.classList.remove('selected');
  });
  let selectedType = 'bug';
  if (labelEl) {
    labelEl.classList.add('selected');
    const radio = labelEl.querySelector('input[type="radio"]');
    if (radio) {
      radio.checked = true;
      selectedType = radio.value;
    }
  }
  hideFeedbackError();
  syncActiveTabPanel(selectedType);
}

function showFeedbackError(msg) {
  const errEl = document.getElementById('feedbackError');
  const errTextEl = document.getElementById('feedbackErrorText');
  if (!errEl || !errTextEl) return;
  errTextEl.textContent = msg;
  errEl.classList.add('error');
}

function hideFeedbackError() {
  const errEl = document.getElementById('feedbackError');
  if (errEl) errEl.classList.remove('error');
}

function updateMessageCharCount(textareaEl) {
  if (!textareaEl) return;
  const group = textareaEl.closest('.fb-group');
  const countEl = group ? group.querySelector('.fb-char-count') : null;
  if (countEl) {
    countEl.textContent = textareaEl.value.length + ' / 5000';
  }
}

function resetFeedbackForm() {
  const form = document.getElementById('feedbackForm');
  const successBox = document.getElementById('feedbackSuccess');
  if (form) {
    form.reset();
    form.style.display = 'block';
  }
  if (successBox) {
    successBox.classList.remove('show');
  }
  hideFeedbackError();
  document.querySelectorAll('.fb-textarea').forEach(updateMessageCharCount);

  const defaultType = document.querySelector('.fb-type-option input[value="bug"]');
  if (defaultType && defaultType.parentElement) {
    selectFeedbackType(defaultType.parentElement);
  }
}

async function handleFeedbackSubmit(event) {
  event.preventDefault();
  hideFeedbackError();

  const feedbackType = getActiveFeedbackType();
  const activePanel = getActivePanel();
  const emailEl = document.getElementById('contactEmail');
  const submitBtn = document.getElementById('feedbackSubmitBtn');

  const toolEl = activePanel ? activePanel.querySelector('[name="tool_name"]') : null;
  const extraEl = activePanel ? activePanel.querySelector('[name="extra_info"]') : null;
  const subjectEl = activePanel ? activePanel.querySelector('[name="subject"]') : null;
  const messageEl = activePanel ? activePanel.querySelector('[name="message"]') : null;

  const toolName = toolEl ? toolEl.value.trim() : '';
  const extraInfo = extraEl ? extraEl.value.trim() : '';
  const subject = subjectEl ? subjectEl.value.trim() : '';
  const message = messageEl ? messageEl.value.trim() : '';
  const contactEmail = emailEl ? emailEl.value.trim() : '';

  if (subject.length < 3) {
    showFeedbackError('Vui lòng nhập tiêu đề tối thiểu 3 ký tự.');
    if (subjectEl) subjectEl.focus();
    return;
  }
  if (message.length < 10) {
    showFeedbackError('Vui lòng mô tả chi tiết tối thiểu 10 ký tự.');
    if (messageEl) messageEl.focus();
    return;
  }

  const originalHtml = submitBtn ? submitBtn.innerHTML : '';
  if (submitBtn) {
    submitBtn.disabled = true;
    submitBtn.innerHTML = '<i class="fas fa-spinner fa-spin"></i> Đang gửi...';
  }

  let currentUserId = null;
  try {
    const rawUser = localStorage.getItem('toolhub_current_user') || sessionStorage.getItem('toolhub_current_user');
    if (rawUser) {
      const parsed = JSON.parse(rawUser);
      if (parsed && parsed.id) currentUserId = parsed.id;
    }
  } catch (e) {}

  try {
    const response = await fetch('/api/feedback', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      credentials: 'same-origin',
      body: JSON.stringify({
        feedback_type: feedbackType,
        tool_name: toolName,
        extra_info: extraInfo,
        subject: subject,
        message: message,
        contact_email: contactEmail,
        page_url: document.referrer || window.location.href,
        user_id: currentUserId
      })
    });

    const data = await response.json();
    if (!response.ok || data.status !== 'success') {
      showFeedbackError((data && data.message) ? data.message : 'Không thể gửi phản hồi. Vui lòng thử lại.');
      return;
    }

    const form = document.getElementById('feedbackForm');
    const successBox = document.getElementById('feedbackSuccess');
    const refIdEl = document.getElementById('feedbackRefId');

    if (refIdEl && data.data && data.data.id) {
      refIdEl.textContent = '#' + data.data.id;
    }
    if (form) form.style.display = 'none';
    if (successBox) successBox.classList.add('show');
  } catch (err) {
    console.error('Lỗi gửi phản hồi:', err);
    showFeedbackError('Lỗi kết nối máy chủ. Vui lòng kiểm tra mạng và thử lại.');
  } finally {
    if (submitBtn) {
      submitBtn.disabled = false;
      submitBtn.innerHTML = originalHtml;
    }
  }
}

document.addEventListener('DOMContentLoaded', function() {
  document.querySelectorAll('.fb-textarea').forEach(function(textareaEl) {
    textareaEl.addEventListener('input', function() {
      updateMessageCharCount(this);
    });
  });

  // Tự động điền email nếu người dùng đã đăng nhập
  try {
    const rawUser = localStorage.getItem('toolhub_current_user') || sessionStorage.getItem('toolhub_current_user');
    const emailEl = document.getElementById('contactEmail');
    if (rawUser && emailEl && !emailEl.value) {
      const parsed = JSON.parse(rawUser);
      if (parsed && parsed.email) {
        emailEl.value = parsed.email;
      }
    }
  } catch (e) {}

  // Pre-fill tab & công cụ từ query (?type=...&tool=...) nếu có
  try {
    const params = new URLSearchParams(window.location.search);
    const typeParam = params.get('type');
    if (typeParam && SUBMIT_LABELS[typeParam]) {
      const radio = document.querySelector(`.fb-type-option input[value="${typeParam}"]`);
      if (radio && radio.parentElement) {
        selectFeedbackType(radio.parentElement);
      }
    } else {
      syncActiveTabPanel(getActiveFeedbackType());
    }

    const toolParam = params.get('tool');
    const bugToolEl = document.getElementById('bugToolName');
    if (toolParam && bugToolEl) {
      for (let i = 0; i < bugToolEl.options.length; i++) {
        if (bugToolEl.options[i].value === toolParam) {
          bugToolEl.selectedIndex = i;
          break;
        }
      }
    }
  } catch (e) {}
});
