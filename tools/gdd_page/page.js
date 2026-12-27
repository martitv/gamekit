function show(){var id=(location.hash||'#now').slice(1);var s=document.getElementById(id);if(!s||s.tagName!=='SECTION')s=document.getElementById(id='now');
document.querySelectorAll('section.on').forEach(function(x){x.classList.remove('on')});s.classList.add('on');var tab=s.dataset.tab,has=false;
document.querySelectorAll('header a[data-tab]').forEach(function(a){a.classList.toggle('on',a.dataset.tab===tab)});
document.querySelectorAll('aside nav').forEach(function(n){var on=n.dataset.tab===tab;n.classList.toggle('on',on);has=has||on});
document.querySelector('.wrap').classList.toggle('full',!has);
document.querySelectorAll('aside a').forEach(function(a){a.classList.toggle('on',a.getAttribute('href')==='#'+id)});scrollTo(0,0)}
addEventListener('hashchange',show);show();
var box=document.getElementById('zoom'),pic=document.getElementById('pic');box.onclick=function(){box.style.display='none'};
function zoom(i){box.firstChild.src=i.src;box.style.display='flex'}
addEventListener('keydown',function(e){if(e.key==='Escape')box.style.display='none'});
document.getElementById('find').addEventListener('change',function(e){var v=e.target.value.toLowerCase(),o=[].slice.call(document.querySelectorAll('#finds option'));
var hit=o.find(function(x){return x.value.toLowerCase()===v})||o.find(function(x){return v&&x.value.toLowerCase().indexOf(v)>=0});if(hit){location.hash=hit.dataset.to;e.target.value='';e.target.blur()}});
document.addEventListener('mouseover',function(e){var a=e.target.closest('[data-pic]');if(!a){pic.style.display='none';return}
pic.firstChild.src=a.dataset.pic;var r=a.getBoundingClientRect();pic.style.display='block';pic.style.left=Math.min(r.left,innerWidth-400)+'px';
pic.style.top=r.bottom+340<innerHeight?r.bottom+8+'px':'auto';pic.style.bottom=r.bottom+340<innerHeight?'auto':innerHeight-r.top+8+'px'});
/* it is watching you */
addEventListener('mousemove',function(e){var i=document.querySelector('section.on .crest i');if(!i)return;var r=i.parentNode.getBoundingClientRect();
var x=e.clientX-r.left-r.width/2,y=e.clientY-r.top-r.height/2,d=Math.max(1,Math.hypot(x,y)),k=Math.min(1,d/300);i.style.transform='translate('+x/d*k*13+'px,'+y/d*k*5+'px)'});
document.querySelectorAll('audio,video').forEach(function(m){m.volume=0.1});
if(location.protocol.indexOf('http')===0){var ver=null;new EventSource('/api/live').onmessage=function(e){document.body.classList.add('live');
if(ver!==null&&e.data!==ver){sessionStorage.setItem('gddScroll',scrollY);location.reload();return}ver=e.data};
var sy=sessionStorage.getItem('gddScroll');if(sy!==null){sessionStorage.removeItem('gddScroll');setTimeout(function(){scrollTo(0,+sy)},50)}}
document.addEventListener('click',function(ev){var b=ev.target.closest('button');if(!b)return;
if(b.classList.contains('copy')){var t=b.textContent;navigator.clipboard.writeText(t.replace(/^gk /,'uv run tools/gk.py ')).then(function(){b.textContent='Copied';setTimeout(function(){b.textContent=t},1200)});return}
if(b.dataset.to){document.getElementById(b.dataset.to).scrollIntoView({behavior:'smooth'});return}
if(b.classList.contains('all')){var t=b.closest('h2').nextElementSibling.querySelectorAll('.topic'),open=b.textContent==='Open all';t.forEach(function(d){d.open=open});b.textContent=open?'Close all':'Open all';return}
var v=b.closest('.vote');if(!v)return;var msg=v.querySelector('.vmsg');
msg.className='vmsg';msg.textContent='saving...';fetch('/api/vote',{method:'POST',headers:{'Content-Type':'application/json'},
body:JSON.stringify({ledger:v.dataset.ledger,id:v.dataset.id,state:b.dataset.s,reason:v.querySelector('input').value})})
.then(function(r){return r.json()}).then(function(j){if(!j.ok){msg.className='vmsg err';msg.textContent=j.msg;return}
v.querySelectorAll('button').forEach(function(x){x.classList.toggle('on',x===b)});msg.textContent='saved: '+b.textContent})
.catch(function(e){msg.className='vmsg err';msg.textContent='not saved: '+e})});
