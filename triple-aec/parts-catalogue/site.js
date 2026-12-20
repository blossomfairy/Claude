(function(){
  var t=document.querySelector('.nav-toggle'),n=document.getElementById('nav');
  if(t&&n){t.addEventListener('click',function(){var o=n.classList.toggle('open');t.setAttribute('aria-expanded',o)})}
  var sel=document.getElementById('f-service'),tp=new URLSearchParams(location.search).get('topic');
  if(sel&&tp){for(var i=0;i<sel.options.length;i++){var s=sel.options[i].text.toLowerCase().replace(/&/g,'').replace(/[^a-z0-9]+/g,'-').replace(/^-|-$/g,'');if(s===tp){sel.selectedIndex=i;break}}}
  var f=document.getElementById('enquiry');
  if(f){f.addEventListener('submit',function(e){e.preventDefault();var m=document.getElementById('form-msg');m.hidden=false;m.focus()})}
})();
