/* revision clouds: scalloped outline drawn around [data-cloud] */
(function(){
  function draw(){
    document.querySelectorAll('[data-cloud]').forEach(function(el){
      el.classList.add('cloud');
      var old=el.querySelector('svg.c'); if(old) old.remove();
      var p=7, w=el.offsetWidth+p*2, h=el.offsetHeight+p*2, r=6, d='';
      var nx=Math.max(2,Math.round(w/(r*2))), ny=Math.max(1,Math.round(h/(r*2)));
      var sx=w/nx, sy=h/ny, x=0, y=0, i;
      d='M0 0';
      for(i=0;i<nx;i++){x+=sx;d+=' A'+sx/2+' '+sx/2+' 0 0 1 '+x+' 0';}
      for(i=0;i<ny;i++){y+=sy;d+=' A'+sy/2+' '+sy/2+' 0 0 1 '+w+' '+y;}
      for(i=0;i<nx;i++){x-=sx;d+=' A'+sx/2+' '+sx/2+' 0 0 1 '+x+' '+h;}
      for(i=0;i<ny;i++){y-=sy;d+=' A'+sy/2+' '+sy/2+' 0 0 1 0 '+y;}
      var s=document.createElementNS('http://www.w3.org/2000/svg','svg');
      s.setAttribute('class','c');s.setAttribute('aria-hidden','true');
      s.setAttribute('width',w);s.setAttribute('height',h);
      s.style.left=-p+'px';s.style.top=-p+'px';
      s.innerHTML='<path d="'+d+'" fill="none" stroke="#E8590C" stroke-width="1.5"/>';
      el.appendChild(s);
    });
  }
  window.addEventListener('load',draw);window.addEventListener('resize',draw);
  var sn=document.querySelector('.sheet-no'); if(sn&&document.body.dataset.sheet) sn.textContent=document.body.dataset.sheet;
  /* contact.html?topic=... preselects the service */
  var sel=document.getElementById('f-service'), tp=new URLSearchParams(location.search).get('topic');
  var map={mechanical:1,piping:2,install:3,'project-management':4,maintenance:5,construction:6,consulting:7};
  if(sel&&tp&&map[tp]) sel.selectedIndex=map[tp];
  var yr=document.getElementById('yr'); if(yr) yr.textContent=new Date().getFullYear();

  /* contact form: NOT CONNECTED YET. Hook up to a form service or mail handler later.
     For now it stops the submit and tells the visitor to email us. */
  var f=document.getElementById('contact-form');
  if(f){
    f.addEventListener('submit',function(e){
      e.preventDefault();
      var m=document.getElementById('form-msg');
      m.hidden=false;
      m.focus();
    });
  }
})();
