(function () {
  var mapEl = document.getElementById('audit-meta-map');
  var dialog = document.getElementById('audit-meta-dialog');
  var output = document.getElementById('audit-meta-content');
  if (!mapEl || !dialog || !output) return;
  var metaMap = {};
  try { metaMap = JSON.parse(mapEl.textContent || '{}'); } catch (e) { metaMap = {}; }
  document.addEventListener('click', function (event) {
    var trigger = event.target.closest ? event.target.closest('[data-meta-toggle]') : null;
    if (!trigger) return;
    var id = trigger.getAttribute('data-event-id');
    var data = metaMap[id] || {};
    output.textContent = JSON.stringify(data, null, 2);
    if (typeof dialog.showModal === 'function' && !dialog.open) dialog.showModal();
  });
  var closeBtn = dialog.querySelector('[data-meta-close]');
  if (closeBtn) closeBtn.addEventListener('click', function () { dialog.close(); });
})();
