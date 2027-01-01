# @scry.entry
# id: code.dashboard-channels-page-js~7bbd9dcd
# kind: code
# status: active
# weight: 0.6
# tags: ["topic:dashboard", "dashboard", "topic:channels", "channels",
#        "javascript", "scroll-anchoring", "composer", "scope:reflect-mcp"]
# summary: >
#   Client script for the Slack-style /channels page. Moves the single
#   page shell into the visible layout, formats times in local time and
#   inserts day dividers, keeps per-browser unread counts in localStorage,
#   loads older posts on scroll up without a scroll jump, polls for new
#   posts with a new-posts pill, and sends originator posts (Enter sends,
#   Shift+Enter new line, IME-safe, 15 s timeout, Escape cancels). Also:
#   load older on scroll, new posts pill, unread localStorage, composer js.
# rationale: >
#   Kept apart from the renderer so each file stays small.
# applies: >
#   debugging channels scroll jumps, changing unread counts, changing the
#   composer key handling, debugging the new-posts pill
# seeded_questions:
#   - "How does the channels page keep scroll position when loading older posts?"
#   - "channels composer Enter IME isComposing"
#   - "Where are channel unread counts stored?"
# @scry.entry.end
"""JavaScript for the /channels page (see channels_page.py)."""

CHANNELS_JS = r"""
(function(){
'use strict';
var cfg=window.__chk||{};var stamps=cfg.stamps||{};
function $(id){return document.getElementById(id)}
var shell=$('chk-shell');if(!shell)return;
/* one DOM: move the shell into whichever layout is visible */
var mq=window.matchMedia('(min-width:1024px)');
function place(){var t=document.querySelector(mq.matches?'.chk-dslot':'.chk-mslot');
 if(t&&shell.parentNode!==t)t.appendChild(shell)}
place();if(mq.addEventListener)mq.addEventListener('change',place);
var scroller=$('chk-scroll'),list=$('chk-posts');
var first=cfg.first|0,last=cfg.last|0,loading=false;
function mainVisible(){var m=shell.querySelector('.chk-main');return !!(m&&m.offsetParent!==null)}
function timeout(ms){var c=new AbortController();var t=setTimeout(function(){c.abort()},ms);return {c:c,t:t}}
function getJSON(url){var to=timeout(15000);
 return fetch(url,{credentials:'same-origin',headers:{'X-Reflect-XHR':'1'},signal:to.c.signal})
  .then(function(r){if(!r.ok)throw new Error('HTTP '+r.status);return r.json()})
  .finally(function(){clearTimeout(to.t)})}
/* C: local times + day dividers; a group breaks at a new day */
function dayLabel(d){var o={weekday:'long',month:'long',day:'numeric'};
 if(d.getFullYear()!==new Date().getFullYear())o.year='numeric';return d.toLocaleDateString(undefined,o)}
function decorate(){if(!list)return;
 list.querySelectorAll('.chk-day').forEach(function(x){x.remove()});
 var prev='';list.querySelectorAll('.chk-msg').forEach(function(it,i){
  var d=new Date((+it.dataset.ts||0)*1000),day=d.toDateString();
  var t=it.querySelector('.chk-time');
  if(t&&!t.dataset.f){t.textContent=d.toLocaleTimeString([],{hour:'numeric',minute:'2-digit'});
   t.title=d.toLocaleString()+' ('+d.toISOString().slice(0,19).replace('T',' ')+' UTC)';t.dataset.f='1'}
  var nd=day!==prev;
  if(nd){var dv=document.createElement('div');dv.className='chk-day';dv.textContent=dayLabel(d);list.insertBefore(dv,it)}
  it.classList.toggle('cont',it.dataset.cont==='1'&&!nd&&i>0);prev=day})}
/* E: unread counts, per browser */
var seen=null;try{seen=JSON.parse(localStorage.getItem('chk.seen'))}catch(e){}
var fresh=!seen||typeof seen!=='object';if(fresh)seen={};
function maxStamp(c){var a=stamps[c]||[];return a.length?a[a.length-1]:0}
function saveSeen(){try{localStorage.setItem('chk.seen',JSON.stringify(seen))}catch(e){}}
if(fresh){Object.keys(stamps).forEach(function(c){seen[c]=maxStamp(c)});saveSeen()}
function markRead(){if(cfg.sel&&mainVisible()){seen[cfg.sel]=maxStamp(cfg.sel);saveSeen()}}
function renderUnread(){shell.querySelectorAll('.chk-row').forEach(function(r){
 var c=r.dataset.cid,a=stamps[c]||[],s=seen[c]||0,n=0;
 for(var i=a.length-1;i>=0&&a[i]>s;i--)n++;
 r.classList.toggle('unread',n>0);r.querySelector('.chk-ct').textContent=n>99?'99+':(n?String(n):'')})}
/* F: collapsible sections, remembered */
var col={};try{col=JSON.parse(localStorage.getItem('chk.collapsed'))||{}}catch(e){}
shell.querySelectorAll('.chk-sec').forEach(function(s){var k=s.dataset.sec,b=s.querySelector('.chk-sec-hd');
 function set(v){s.classList.toggle('collapsed',v);b.setAttribute('aria-expanded',String(!v))}
 set(!!col[k]);b.addEventListener('click',function(){col[k]=!s.classList.contains('collapsed');set(col[k]);
  try{localStorage.setItem('chk.collapsed',JSON.stringify(col))}catch(e){}})});
var q=$('chk-q');if(q)q.addEventListener('input',function(){var v=q.value.toLowerCase();
 shell.querySelectorAll('.chk-row').forEach(function(r){r.style.display=(v&&r.textContent.toLowerCase().indexOf(v)<0)?'none':''})});
/* I: newest at bottom, load older on scroll up, new-posts pill */
var pill=$('chk-pill'),pillN=0;
function atBottom(){return scroller.scrollHeight-scroller.scrollTop-scroller.clientHeight<40}
function toBottom(){scroller.scrollTop=scroller.scrollHeight;hidePill()}
function hidePill(){pillN=0;if(pill)pill.classList.remove('show')}
function showPill(n){pillN+=n;$('chk-pill-n').textContent=pillN+' new post'+(pillN===1?'':'s');pill.classList.add('show')}
function insert(html,before){var tmp=document.createElement('div');tmp.innerHTML=html;var added=0;
 var empty=list.querySelector('.chk-empty');if(empty)empty.remove();
 var f=document.createDocumentFragment();
 Array.prototype.slice.call(tmp.children).forEach(function(el){
  if(el.dataset.idx&&list.querySelector('[data-idx="'+el.dataset.idx+'"]'))return;f.appendChild(el);added++});
 list.insertBefore(f,before?list.firstChild:null);decorate();return added}
function loadOlder(){var ol=$('chk-older');if(loading||first<=0||!ol)return;loading=true;
 ol.textContent='Loading older posts';ol.classList.remove('err');
 getJSON('/channels/posts?c='+encodeURIComponent(cfg.sel)+'&before='+first).then(function(j){
  var h=scroller.scrollHeight,top=scroller.scrollTop;
  first=j.first;if(first<=0)ol.remove();insert(j.html,true);
  scroller.scrollTop=top+(scroller.scrollHeight-h);
 }).catch(function(){ol.textContent="Couldn't load older posts. Tap to retry.";ol.classList.add('err')})
 .finally(function(){loading=false;if(first>0&&scroller.scrollHeight<=scroller.clientHeight)loadOlder()})}
if(scroller&&list){
 decorate();
 var hl=cfg.post&&list.querySelector('.chk-hl');
 if(hl)hl.scrollIntoView({block:'center'});else toBottom();
 scroller.addEventListener('scroll',function(){if(scroller.scrollTop<150)loadOlder();
  if(atBottom()){hidePill();markRead();renderUnread()}},{passive:true});
 var ol=$('chk-older');if(ol)ol.addEventListener('click',loadOlder);
 if(pill)pill.addEventListener('click',toBottom);
 if(first>0&&scroller.scrollHeight<=scroller.clientHeight)loadOlder();
 setInterval(function(){if(document.hidden||!cfg.sel)return;
  getJSON('/channels/posts?c='+encodeURIComponent(cfg.sel)+'&after='+last).then(function(j){
   if(j.stamps)stamps=j.stamps;
   if(j.html){var b=atBottom();var n=insert(j.html,false);last=Math.max(last,j.last);
    if(b)toBottom();else if(n)showPill(n)}
   if(atBottom())markRead();renderUnread()}).catch(function(){})},5000);
}
markRead();renderUnread();
/* J: composer */
var input=$('chk-input'),form=$('chk-form'),btn=$('chk-send'),hint=$('chk-hint');
if(!input||!form)return;var HINT=hint.textContent,ctl=null;
function grow(){input.style.height='auto';input.style.height=input.scrollHeight+'px'}
function send(){var body=input.value.trim();if(!body||ctl)return;
 var to=timeout(15000);ctl=to.c;btn.disabled=true;hint.textContent='Sending';hint.classList.remove('err');
 fetch('/channels/post',{method:'POST',credentials:'same-origin',signal:to.c.signal,
  headers:{'Content-Type':'application/json','X-Reflect-XHR':'1'},body:JSON.stringify({c:cfg.sel,body:body})})
 .then(function(r){return r.json().catch(function(){return {}}).then(function(j){
  if(!r.ok||!j.ok)throw new Error(j.error||('HTTP '+r.status));return j})})
 .then(function(j){input.value='';grow();insert(j.html,false);last=Math.max(last,j.idx);
  if(j.stamps)stamps=j.stamps;toBottom();hint.textContent=HINT})
 .catch(function(e){hint.textContent=(e.name==='AbortError'?'Send cancelled or timed out.':"Couldn't send: "+e.message)
  +' Your message is kept. Press Enter to retry.';hint.classList.add('err')})
 .finally(function(){clearTimeout(to.t);ctl=null;btn.disabled=false})}
input.addEventListener('input',grow);
input.addEventListener('keydown',function(e){
 if(e.key==='Enter'&&!e.shiftKey){if(e.isComposing||e.keyCode===229)return;e.preventDefault();send()}
 else if(e.key==='Escape'){if(ctl)ctl.abort();else input.blur()}});
form.addEventListener('submit',function(e){e.preventDefault();send()});
})();
"""
