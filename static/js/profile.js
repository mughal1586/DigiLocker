document.addEventListener('DOMContentLoaded', function () {
  var form = document.getElementById('profile-form');
  var select = document.getElementById('id_theme_preference');
  if (form && select) {
    form.addEventListener('submit', function () {
      try { localStorage.setItem('theme', select.value); } catch (e) {}
      document.documentElement.classList.toggle('dark', select.value !== 'light');
    });
  }
});
