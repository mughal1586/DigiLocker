(function () {
  var root = document.documentElement;
  var isAuthenticated = root.dataset.authenticated === 'true';
  var serverTheme = root.dataset.serverTheme || 'dark';
  var themeUrl = root.dataset.themeUrl || '';
  var stored = null;
  try { stored = localStorage.getItem('theme'); } catch (e) { stored = null; }
  // Signed-in users follow the saved account preference; visitors keep their local choice. Dark is the default.
  var initialTheme = isAuthenticated ? (serverTheme || stored || 'dark') : (stored || serverTheme || 'dark');
  try { localStorage.setItem('theme', initialTheme === 'light' ? 'light' : 'dark'); } catch (e) {}

  function getCsrfToken() {
    var meta = document.querySelector('meta[name="csrf-token"]');
    if (meta && meta.content) return meta.content;
    var input = document.querySelector('[name=csrfmiddlewaretoken]');
    return (input && input.value) || '';
  }

  function paintTheme(theme) {
    var dark = theme !== 'light';
    root.classList.toggle('dark', dark);
    document.querySelectorAll('[data-theme-icon]').forEach(function (icon) {
      icon.innerHTML = dark
        ? '<path d="M21 12.79A9 9 0 1111.21 3 7 7 0 0021 12.79z"/>'
        : '<circle cx="12" cy="12" r="4"/><path d="M12 2v2.5M12 19.5V22M4.22 4.22l1.77 1.77M17.01 17.01l1.77 1.77M2 12h2.5M19.5 12H22M4.22 19.78l1.77-1.77M17.01 6.99l1.77-1.77"/>';
    });
    document.querySelectorAll('[data-theme-toggle]').forEach(function (btn) {
      btn.setAttribute('aria-pressed', dark ? 'true' : 'false');
      btn.setAttribute('title', dark ? 'Switch to light mode' : 'Switch to dark mode');
    });
  }

  function applyTheme(theme, persist) {
    paintTheme(theme);
    if (!persist) return;
    var dark = theme === 'dark';
    try { localStorage.setItem('theme', dark ? 'dark' : 'light'); } catch (e) {}
    if (isAuthenticated && themeUrl) {
      var token = getCsrfToken();
      fetch(themeUrl, {
        method: 'POST',
        headers: { 'X-CSRFToken': token, 'Content-Type': 'application/x-www-form-urlencoded' },
        body: 'theme=' + encodeURIComponent(dark ? 'dark' : 'light'),
        keepalive: true
      }).catch(function () {});
    }
  }

  // Apply the theme class before first paint (this script is loaded in <head>).
  paintTheme(initialTheme);

  function bindUi() {
    document.querySelectorAll('[data-theme-toggle]').forEach(function (btn) {
      btn.addEventListener('click', function () {
        var next = root.classList.contains('dark') ? 'light' : 'dark';
        applyTheme(next, true);
      });
    });

    var menu = document.getElementById('mobileMenu');
    var menuBtn = document.getElementById('menuBtn');
    function openMenu() {
      if (menu) { menu.classList.remove('hidden'); menu.setAttribute('aria-hidden', 'false'); document.body.style.overflow = 'hidden'; }
    }
    function closeMenu() {
      if (menu) { menu.classList.add('hidden'); menu.setAttribute('aria-hidden', 'true'); document.body.style.overflow = ''; }
    }
    if (menuBtn) menuBtn.addEventListener('click', openMenu);
    document.addEventListener('keydown', function (e) {
      if (e.key === 'Escape' && menu && !menu.classList.contains('hidden')) closeMenu();
    });
    document.querySelectorAll('[data-menu-close]').forEach(function (el) { el.addEventListener('click', closeMenu); });
    window.addEventListener('resize', function () { if (window.innerWidth >= 1024) closeMenu(); });
  }

  // The toggles live in <body>, which has not been parsed yet when this head script runs.
  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', bindUi);
  } else {
    bindUi();
  }
})();
