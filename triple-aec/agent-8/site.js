(function () {
  var reduce = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  var hasIO = 'IntersectionObserver' in window;
  document.documentElement.classList.add('js');

  // Slow fade-in on scroll
  var reveals = document.querySelectorAll('.reveal');
  if (!reduce && hasIO) {
    var rio = new IntersectionObserver(function (entries) {
      entries.forEach(function (e) {
        if (e.isIntersecting) { e.target.classList.add('in'); rio.unobserve(e.target); }
      });
    }, { rootMargin: '0px 0px -8% 0px' });
    reveals.forEach(function (el) { rio.observe(el); });
  } else {
    reveals.forEach(function (el) { el.classList.add('in'); });
  }

  // Videos: play only while in view; pause button; no autoplay with reduced motion
  document.querySelectorAll('video[data-inview]').forEach(function (v) {
    var btn = v.parentElement.querySelector('.vbtn');
    var userPaused = reduce;
    var inView = false;
    function label() {
      if (!btn) return;
      btn.textContent = userPaused ? 'Play' : 'Pause';
      btn.setAttribute('aria-pressed', String(userPaused));
    }
    function sync() {
      if (inView && !userPaused) { var p = v.play(); if (p && p.catch) p.catch(function () {}); }
      else v.pause();
    }
    if (btn) btn.addEventListener('click', function () { userPaused = !userPaused; label(); sync(); });
    label();
    if (hasIO) {
      new IntersectionObserver(function (entries) {
        inView = entries[0].isIntersecting; sync();
      }, { threshold: 0.25 }).observe(v);
    } else { inView = true; sync(); }
  });

  // Contact form: preselect service from ?topic=
  var sel = document.getElementById('f-service');
  var topic = (location.search.match(/[?&]topic=([\w-]+)/) || [])[1];
  var topics = { 'mechanical-engineering': 'Mechanical engineering', 'piping-engineering': 'Piping engineering', 'design-install-commission': 'Design, installation & commissioning', 'project-management': 'Project & construction management', 'maintenance': 'Maintenance', 'construction': 'Construction', 'business-consulting': 'Business consulting' };
  if (sel && topic && topics[topic]) sel.value = topics[topic];

  // Contact form: not connected yet
  var form = document.getElementById('contact-form');
  if (form) {
    form.addEventListener('submit', function (e) {
      e.preventDefault();
      var msg = document.getElementById('form-msg');
      msg.hidden = false;
      msg.focus();
    });
  }
})();
