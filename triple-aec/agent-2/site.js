(function(){
  var v=document.getElementById('film'),b=document.getElementById('filmBtn');
  if(v&&b){
    if(window.matchMedia('(prefers-reduced-motion: reduce)').matches){v.removeAttribute('autoplay');v.pause();b.textContent='Play film';}
    b.addEventListener('click',function(){if(v.paused){v.play();b.textContent='Pause film';}else{v.pause();b.textContent='Play film';}});
  }
  /* Placeholder: the enquiry form is not connected yet. Replace this handler when it is hooked up. */
  var f=document.getElementById('enquiry'),m=document.getElementById('formMsg');
  if(f&&m){
    f.addEventListener('submit',function(e){
      e.preventDefault();
      m.innerHTML='Thank you. This form is not connected yet, so your message has not been sent. Please email it to <a href="mailto:info@tripleaec.com">info@tripleaec.com</a> or call +1 (306) 203-6476.';
      m.hidden=false;m.focus&&m.setAttribute('tabindex','-1');m.focus();
    });
  }
  /* Preselect the service on contact.html?topic=... */
  var sel=document.getElementById('f-service'),t=new URLSearchParams(location.search).get('topic');
  if(sel&&t){var o=sel.querySelector('option[data-topic="'+t.replace(/[^a-z-]/g,'')+'"]');if(o)o.selected=true;}
})();
