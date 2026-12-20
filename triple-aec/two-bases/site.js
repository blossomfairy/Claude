(function(){
  // Live local time + open/closed badges (shared hours Mon-Fri 8:30am-4:30pm in each office's zone)
  function parts(tz){
    var d=new Date();
    var p={};new Intl.DateTimeFormat('en-CA',{timeZone:tz,weekday:'short',hour:'numeric',minute:'2-digit',hour12:true}).formatToParts(d).forEach(function(x){p[x.type]=x.value});
    var h=+new Intl.DateTimeFormat('en-GB',{timeZone:tz,hour:'2-digit',hour12:false}).format(d)%24;
    var m=+new Intl.DateTimeFormat('en-GB',{timeZone:tz,minute:'2-digit'}).format(d);
    return {label:p.weekday+' '+p.hour+':'+p.minute+' '+(p.dayPeriod||'').replace(/\./g,'').toLowerCase(),wd:p.weekday,mins:h*60+m};
  }
  function tick(){
    document.querySelectorAll('[data-tz]').forEach(function(el){el.textContent=parts(el.dataset.tz).label});
    document.querySelectorAll('[data-tz-open]').forEach(function(el){
      var t=parts(el.dataset.tzOpen),open=['Sat','Sun'].indexOf(t.wd)<0&&t.mins>=510&&t.mins<990;
      el.textContent=open?'Open now':'Closed now';el.className='open '+(open?'yes':'no');el.hidden=false;
    });
  }
  tick();setInterval(tick,30000);
  var yr=document.getElementById('yr');if(yr)yr.textContent=new Date().getFullYear();

  // Mobile menu
  var btn=document.querySelector('.menu-btn'),nav=document.getElementById('site-nav');
  if(btn&&nav){
    btn.addEventListener('click',function(){
      var open=nav.classList.toggle('is-open');btn.setAttribute('aria-expanded',open);
    });
    document.addEventListener('keydown',function(e){if(e.key==='Escape'&&nav.classList.contains('is-open')){nav.classList.remove('is-open');btn.setAttribute('aria-expanded','false');btn.focus();}});
  }

  // Preselect service from contact.html?topic=<value>
  var sel=document.getElementById('f-service'),topic=new URLSearchParams(location.search).get('topic');
  if(sel&&topic&&sel.querySelector('option[value="'+topic.replace(/[^a-z-]/g,'')+'"]'))sel.value=topic;

  // Contact form: NOT CONNECTED YET. Replace this handler when a form backend is chosen.
  var form=document.getElementById('enquiry-form');
  if(form){
    form.addEventListener('submit',function(e){
      e.preventDefault();
      var s=document.getElementById('form-status');
      s.hidden=false;s.focus();
    });
  }
})();
