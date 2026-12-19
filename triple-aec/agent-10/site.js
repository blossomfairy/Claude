(function(){
  var b=document.querySelector('.menu-btn'),n=document.querySelector('.nav');
  if(b&&n)b.addEventListener('click',function(){var o=n.classList.toggle('open');b.setAttribute('aria-expanded',o)});
  var f=document.getElementById('contact-form');
  if(f)f.addEventListener('submit',function(e){
    e.preventDefault();
    var m=document.getElementById('form-msg');
    m.hidden=false;
    m.innerHTML='Thanks. This form is not connected yet. Please email your message to <a href="mailto:info@tripleaec.com">info@tripleaec.com</a> or call +1 (306) 203-6476.';
    m.focus();
  });
  var v=window.matchMedia('(prefers-reduced-motion: reduce)');
  if(v.matches)document.querySelectorAll('video[autoplay]').forEach(function(x){x.pause()});
})();
