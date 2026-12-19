(function(){
  var t=document.querySelector('.nav-toggle'),n=document.getElementById('nav');
  if(t&&n){t.addEventListener('click',function(){var o=n.classList.toggle('open');t.setAttribute('aria-expanded',o)})}
  var f=document.getElementById('enquiry');
  if(f){f.addEventListener('submit',function(e){e.preventDefault();var m=document.getElementById('form-msg');m.hidden=false;m.focus()})}
})();
