/* Triple AEC: selector tabs (Home) + enquiry form (Contact) */
(function(){
  document.documentElement.classList.add('js');

  /* "What do you need?" selector: ARIA tabs */
  var list=document.querySelector('.tabs');
  if(list){
    list.hidden=false;
    var tabs=[].slice.call(list.querySelectorAll('[role=tab]'));
    var show=function(t,focus){
      tabs.forEach(function(b){
        var on=b===t; b.setAttribute('aria-selected',on); b.tabIndex=on?0:-1;
        var p=document.getElementById(b.getAttribute('aria-controls'));
        p.hidden=!on; p.setAttribute('role','tabpanel'); p.setAttribute('aria-labelledby',b.id);
      });
      if(focus) t.focus();
    };
    tabs.forEach(function(t,i){
      t.addEventListener('click',function(){show(t)});
      t.addEventListener('keydown',function(e){
        var k=e.key,n=null;
        if(k==='ArrowDown'||k==='ArrowRight') n=tabs[(i+1)%tabs.length];
        if(k==='ArrowUp'||k==='ArrowLeft') n=tabs[(i-1+tabs.length)%tabs.length];
        if(k==='Home') n=tabs[0]; if(k==='End') n=tabs[tabs.length-1];
        if(n){e.preventDefault();show(n,true);}
      });
    });
    show(tabs[0]);
  }

  /* Contact form: preselect service from ?topic=<id> */
  var form=document.getElementById('enquiry');
  if(form){
    var sel=form.querySelector('#f-service');
    var topic=new URLSearchParams(location.search).get('topic');
    if(topic && sel.querySelector('option[value="'+CSS.escape(topic)+'"]')) sel.value=topic;
    /* NOT CONNECTED YET: replace this handler with the real form endpoint when available */
    form.addEventListener('submit',function(e){
      e.preventDefault();
      var msg=document.getElementById('form-msg');
      msg.hidden=false; msg.focus();
    });
  }
})();
