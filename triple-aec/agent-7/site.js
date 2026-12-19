// Contact form is not connected yet: show a message pointing to email.
const form = document.getElementById('contact-form');
if (form) form.addEventListener('submit', e => {
  e.preventDefault();
  const msg = document.getElementById('form-msg');
  msg.hidden = false;
  msg.focus?.();
});
