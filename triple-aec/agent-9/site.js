// Contact form is not connected yet: show a message pointing to email instead.
document.getElementById('jobform')?.addEventListener('submit', function (e) {
  e.preventDefault();
  var m = document.getElementById('formmsg');
  m.hidden = false;
  m.focus && m.setAttribute('tabindex', '-1'), m.focus();
});

// Preselect the service when arriving from a service page (contact.html?topic=piping).
(function () {
  var t = new URLSearchParams(location.search).get('topic');
  var o = t && document.querySelector('select[name="service"] option[data-topic="' + t.replace(/[^a-z-]/g, '') + '"]');
  if (o) o.selected = true;
})();
