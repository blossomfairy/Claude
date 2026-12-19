// Contact form is not connected yet: show a message pointing to email.
const form = document.getElementById('contact-form');
if (form) form.addEventListener('submit', e => {
  e.preventDefault();
  const msg = document.getElementById('form-msg');
  msg.hidden = false;
  msg.focus?.();
});

// Preselect the service when arriving from a service page (contact.html?topic=...)
const topic = new URLSearchParams(location.search).get('topic');
const sel = document.getElementById('f-service');
if (topic && sel && [...sel.options].some(o => o.value === topic)) sel.value = topic;
