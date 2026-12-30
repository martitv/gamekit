/* The Library tab (tools/gdd_library.py): search by text and tag, and add a file or a link in seconds: drop, paste or choose one, write why */
(function(){var sec=document.getElementById('library');if(!sec)return;
var q=sec.querySelector('#lib-q'),cards=[].slice.call(sec.querySelectorAll('.lib-card')),n=sec.querySelector('.lib-n'),want={tag:'',kind:'',from:''};
function filter(){var words=q.value.toLowerCase().split(/\s+/).filter(Boolean),shown=0;cards.forEach(function(c){
var ok=words.every(function(w){return c.dataset.q.indexOf(w)>=0})&&(!want.tag||(' '+c.dataset.tags+' ').indexOf(' '+want.tag+' ')>=0)&&(!want.kind||c.dataset.kind===want.kind)&&(!want.from||c.dataset.from===want.from);
c.hidden=!ok;shown+=ok});n.textContent=shown===cards.length?cards.length+' in all':shown+' of '+cards.length;
sec.querySelectorAll('.lib-find .filter button').forEach(function(b){var k=b.dataset.tag!==undefined?'tag':b.dataset.kind!==undefined?'kind':'from';b.classList.toggle('on',want[k]===b.dataset[k])})}
function pick(k,v){want[k]=want[k]===v?'':v;filter()}
q.addEventListener('input',filter);filter();
sec.addEventListener('click',function(e){var b=e.target.closest('button');if(!b)return;
if(b.classList.contains('lib-tag')){pick('tag',b.dataset.tag);sec.querySelector('.lib-find').scrollIntoView({behavior:'smooth'});return}
if(b.closest('.lib-find')){if(b.dataset.tag!==undefined)pick('tag',b.dataset.tag);else if(b.dataset.kind!==undefined)pick('kind',b.dataset.kind);else pick('from',b.dataset.from)}});
/* adding */
var box=sec.querySelector('.lib-add'),drop=box.querySelector('.lib-drop'),input=box.querySelector('input[type=file]'),got=box.querySelector('.lib-got'),msg=box.querySelector('.vmsg'),file=null;
function field(name){return box.querySelector('[name='+name+']')}
function isLink(t){return /^https?:\/\/\S+$/i.test((t||'').trim())}
function hold(f){if(!f)return;file=f;var name=f.name&&f.name!=='image.png'?f.name:'pasted.'+((f.type.split('/')[1]||'png').replace('jpeg','jpg'));file.label=name;
got.innerHTML='';var shown;if(/^image\//.test(f.type)){shown=document.createElement('img');shown.src=URL.createObjectURL(f)}else{shown=document.createElement('span');shown.textContent=name}
got.appendChild(shown);var x=document.createElement('button');x.textContent='Remove';x.className='lib-x';got.appendChild(x);
if(!field('title').value)field('title').value=name.replace(/\.[^.]+$/,'').replace(/[-_]+/g,' ');field('why').focus()}
function link(t){field('link').value=t.trim();if(!file){got.textContent='Link: '+t.trim()}field('why').focus()}
got.addEventListener('click',function(e){if(e.target.classList.contains('lib-x')){file=null;got.textContent='';input.value=''}});
drop.addEventListener('click',function(){input.click()});drop.addEventListener('keydown',function(e){if(e.key==='Enter'||e.key===' '){e.preventDefault();input.click()}});
input.addEventListener('change',function(){hold(input.files[0])});
['dragover','drop'].forEach(function(t){sec.addEventListener(t,function(e){e.preventDefault()})});/* a drop beside the box must not open the file instead of the page */
['dragenter','dragover'].forEach(function(t){box.addEventListener(t,function(e){e.preventDefault();drop.classList.add('over')})});
box.addEventListener('dragleave',function(e){if(!box.contains(e.relatedTarget))drop.classList.remove('over')});
box.addEventListener('drop',function(e){e.preventDefault();drop.classList.remove('over');var d=e.dataTransfer;
if(d.files&&d.files.length){hold(d.files[0]);return}var t=d.getData('text/uri-list').split('\n').filter(function(l){return l&&l[0]!=='#'})[0]||d.getData('text/plain');if(isLink(t))link(t)});
document.addEventListener('paste',function(e){if(!sec.classList.contains('on'))return;var d=e.clipboardData,typing=e.target.closest&&e.target.closest('input,textarea');
var f=[].slice.call(d.files||[])[0];if(f){e.preventDefault();hold(f);return}
var t=d.getData('text/plain');if(isLink(t)&&(!typing||e.target===drop||e.target.name==='why'&&!e.target.value)){e.preventDefault();link(t)}});
function save(){var why=field('why').value.trim();if(!why){msg.className='vmsg err';msg.textContent='Say in one line why it is good';field('why').focus();return}
var url=field('link').value.trim(),meta={why:why,title:field('title').value,tags:field('tags').value,entity:field('entity').value},req;
if(file){meta.name=file.label;meta.link=url;req={headers:{'Content-Type':'application/octet-stream'},body:file,q:'?'+new URLSearchParams(meta)}}
else if(url){meta.url=url;req={headers:{'Content-Type':'application/json'},body:JSON.stringify(meta),q:''}}
else{msg.className='vmsg err';msg.textContent='Drop, paste or choose a file, or paste a link first';return}
msg.className='vmsg';msg.textContent='saving...';fetch('/api/library'+req.q,{method:'POST',headers:req.headers,body:req.body})
.then(function(r){return r.json()}).then(function(j){if(!j.ok){msg.className='vmsg err';msg.textContent=j.msg;return}
msg.textContent=j.msg;file=null;got.textContent='';box.querySelectorAll('input:not([type=file])').forEach(function(i){i.value=''})})
.catch(function(e){msg.className='vmsg err';msg.textContent='not saved: '+e})}
box.querySelector('.lib-save').addEventListener('click',save);field('why').addEventListener('keydown',function(e){if(e.key==='Enter')save()})})();
