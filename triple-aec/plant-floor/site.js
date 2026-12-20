/* Contact form: NOT CONNECTED YET. Replace this handler when the form is hooked up
   to a real endpoint (e.g. a form service or server script). */
(function () {
  var form = document.getElementById('quote-form');
  if (!form) return;
  form.addEventListener('submit', function (e) {
    e.preventDefault();
    var msg = document.getElementById('form-msg');
    msg.hidden = false;
    msg.focus();
  });
})();
