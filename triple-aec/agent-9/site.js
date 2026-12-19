// Contact form is not connected yet: show a message pointing to email instead.
document.getElementById('jobform')?.addEventListener('submit', function (e) {
  e.preventDefault();
  var m = document.getElementById('formmsg');
  m.hidden = false;
  m.focus && m.setAttribute('tabindex', '-1'), m.focus();
});
