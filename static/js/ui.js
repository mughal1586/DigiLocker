(function () {
  var dialog = document.getElementById('confirm-dialog');
  if (!dialog) return;
  var pendingForm = null;
  var msgEl = dialog.querySelector('#confirm-dialog-message');
  function openConfirm(form, message) {
    pendingForm = form;
    if (msgEl) msgEl.textContent = message;
    dialog.showModal();
  }
  document.addEventListener('submit', function (e) {
    var form = e.target;
    if (form && form.hasAttribute && form.hasAttribute('data-confirm')) {
      e.preventDefault();
      openConfirm(form, form.getAttribute('data-confirm'));
    }
  });
  var okBtn = dialog.querySelector('[data-confirm-ok]');
  if (okBtn) okBtn.addEventListener('click', function () {
    if (pendingForm) { pendingForm.submit(); pendingForm = null; }
    dialog.close();
  });
  var cancelBtn = dialog.querySelector('[data-confirm-cancel]');
  if (cancelBtn) cancelBtn.addEventListener('click', function () { dialog.close(); });
})();

(function () {
  // Toast auto-dismiss (server-rendered Django messages in #toast-region).
  var region = document.getElementById('toast-region');
  if (region) {
    Array.prototype.forEach.call(region.children, function (el) {
      setTimeout(function () { el.remove(); }, 5000);
    });
  }
  // Loading state: disable submit buttons while a form submission is in progress.
  document.addEventListener('submit', function (e) {
    var form = e.target;
    if (!form || !form.hasAttribute || form.hasAttribute('data-confirm')) return;
    var buttons = form.querySelectorAll('button[type="submit"]');
    for (var i = 0; i < buttons.length; i++) {
      buttons[i].disabled = true;
      buttons[i].textContent = 'Submitting…';
    }
  }, true);
})();
