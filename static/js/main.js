document.addEventListener('DOMContentLoaded', function () {
  // 1. Select All Checkboxes logic
  const selectAllCheckbox = document.getElementById('selectAllScripts');
  const scriptCheckboxes = document.querySelectorAll('.script-checkbox');

  if (selectAllCheckbox) {
    selectAllCheckbox.addEventListener('change', function () {
      scriptCheckboxes.forEach(cb => {
        cb.checked = selectAllCheckbox.checked;
      });
      updateSelectedCount();
    });
  }

  if (scriptCheckboxes.length > 0) {
    scriptCheckboxes.forEach(cb => {
      cb.addEventListener('change', updateSelectedCount);
    });
  }

  function updateSelectedCount() {
    const checkedBoxes = document.querySelectorAll('.script-checkbox:checked');
    const countBadge = document.getElementById('selectedScriptsCount');
    const evalSubmitBtn = document.getElementById('btnStartBatchEvaluation');

    if (countBadge) {
      countBadge.innerText = checkedBoxes.length;
    }
    if (evalSubmitBtn) {
      evalSubmitBtn.disabled = checkedBoxes.length === 0;
    }
  }

  // Initial count update
  updateSelectedCount();

  // 2. Evaluation Form Submission Loader
  const evalForm = document.getElementById('batchEvaluationForm');
  const loadingOverlay = document.getElementById('evalLoadingOverlay');

  if (evalForm && loadingOverlay) {
    evalForm.addEventListener('submit', function () {
      const checkedBoxes = document.querySelectorAll('.script-checkbox:checked');
      if (checkedBoxes.length > 0) {
        loadingOverlay.style.display = 'flex';
      }
    });
  }

  // 3. Modal open / close handlers
  document.querySelectorAll('[data-modal-target]').forEach(trigger => {
    trigger.addEventListener('click', function () {
      const targetId = this.getAttribute('data-modal-target');
      const modal = document.getElementById(targetId);
      if (modal) {
        modal.classList.add('active');
      }
    });
  });

  document.querySelectorAll('[data-modal-close]').forEach(closeBtn => {
    closeBtn.addEventListener('click', function () {
      const modal = this.closest('.modal-overlay');
      if (modal) {
        modal.classList.remove('active');
      }
    });
  });

  // Close modal when clicking outside modal box
  document.querySelectorAll('.modal-overlay').forEach(modal => {
    modal.addEventListener('click', function (e) {
      if (e.target === this) {
        this.classList.remove('active');
      }
    });
  });
});
