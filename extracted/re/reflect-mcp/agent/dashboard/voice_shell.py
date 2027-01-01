# @scry.entry
# id: code.dashboard-voice-shell~fba2503d
# kind: code
# status: active
# weight: 0.6
# tags: ["topic:voice-shell", "voice-shell", "topic:voice", "voice",
#        "topic:dashboard", "dashboard", "topic:iframe", "iframe",
#        "bottom-dock", "session-dock", "scope:reflect-mcp"]
# summary: >
#   The voice shell: every /voice load is one document that can frame
#   dashboard pages in a full-height same-origin iframe while the call,
#   music and transcript stay in the top document. The session decides
#   what shows, not a flag. No session: the plain voice page, no frame,
#   no dock. Session live (call connected, html.voice-live): tab-bar and
#   in-page links load in #shell-frame (html.vs-framed) and the voice bar
#   becomes the floating dock with Mute and End; on /voice itself the
#   page's own bar shows Mute and End and there is no dock. Voice links in
#   a framed page return to /voice with the call running. Session ended on
#   a framed page: the page reloads on its own URL and the shell goes away
#   (music that outlives the call keeps the shell until it stops). Dock
#   layout: phone full width above the framed tab bar, 1024-1383 px 360 px
#   bottom right, 1384 px and up an always-open transcript column;
#   transcript is a full-screen modal below 1024 px.
#   Also: voice shell U2, session dock, Draft 4, dock only while live,
#   no Shell mode toggle, voice-live event, vs-framed class, framable
#   paths, dock band 133 76 0, replaceState /voice?p=, open-voice,
#   shell-dock-yield, back gesture closes transcript, stale voiceShell
#   localStorage key cleared.
# rationale: >
#   Keeps a live /voice call and its music running while the originator
#   moves between dashboard pages (design.voice-shell~6c1a97d7), without a
#   dock on screen when no call is running (originator, 2026-12-16).
# applies: >
#   changing the voice shell dock or transcript panel, debugging /voice
#   during a call, changing which paths the shell may frame, changing what
#   happens when a voice session starts or ends
# seeded_questions:
#   - "When does the voice dock show?"
#   - "What happens to the framed page when the voice session ends?"
#   - "Which paths does the voice shell refuse to frame?"
#   - "voice shell dock band 133 76 0"
#   - "voice-live vs-framed classes"
# @scry.entry.end
# @scry.bind voice-shell-u2~5cbe9abe design.voice-shell~6c1a97d7#U2 the shell on /voice with the dock
"""Voice shell: /voice as one document that frames dashboard pages.

``render_shell`` wraps the plain /voice page. With no session it looks and
behaves like the plain page: the frame is hidden and the page's own bottom
bar navigates normally. Once the call connects (voice-bar.js ``setLive``
sets ``html.voice-live``), links load inside ``#shell-frame`` instead
(``html.vs-framed``) so the call survives, and the voice bar becomes the
floating dock. Element ids stay the same, so the voice modules run
unchanged in either view.
"""
from __future__ import annotations

import html as _html

# The per-device toggle this replaced stored "1" under this key; the shell
# removes it on load.
STALE_STORAGE_KEY = "voiceShell"


# ── icons (Lucide paths, hand-inlined) ───────────────────────────────────

def _svg(paths: str, size: int = 20) -> str:
    return (f'<svg width="{size}" height="{size}" viewBox="0 0 24 24" fill="none" '
            'stroke="currentColor" stroke-width="1.8" stroke-linecap="round" '
            f'stroke-linejoin="round" aria-hidden="true">{paths}</svg>')


# Lucide chevron-up, as drawn on the dock's open-transcript button in the
# picked mock (agent/design/mocks/voice-shell/2-bottom-dock.html).
_ICON_TRANSCRIPT = _svg('<path d="m18 15-6-6-6 6"/>')
_ICON_CLOSE = _svg('<path d="M18 6 6 18"/><path d="m6 6 12 12"/>')


# Every rule that turns the bar into the dock keys off html.vs-framed, so
# the voice page itself (no frame showing) keeps its own look.
# Light values are the dashboard's :root, dark values its
# prefers-color-scheme:dark block (agent/dashboard/app.py CSS).
# text-size-adjust:100% turns off iOS text autosizing in the shell document,
# so the dock and transcript draw at their CSS sizes, the same as plain /voice.
SHELL_CSS = """
html.vshell{-webkit-text-size-adjust:100%;text-size-adjust:100%}
html.vs-framed{--bg:#f3f6f9;--card:#fff;--ink:#0f2436;--muted:#5b7085;--line:#d6e0e8;
  --accent:#1f5fb8;--ok:#1d7a4f;--warn:#a86400;--err:#c23b3b;--chip:#e8eef5;
  --hover:rgba(31,95,184,.07);--ch-label-read-bg:rgba(31,95,184,.15);
  --dock-shadow:0 4px 18px rgba(15,36,54,.18);color-scheme:light dark}
@media(prefers-color-scheme:dark){html.vs-framed{--bg:#0b1520;--card:#121e2b;--ink:#e2edf5;
  --muted:#8ea6b9;--line:#23364a;--accent:#6aa8ff;--ok:#4fc28a;--warn:#f0b04a;--err:#f07a7a;
  --chip:#1b2a3a;--hover:rgba(106,168,255,.1);--ch-label-read-bg:rgba(106,168,255,.18);
  --dock-shadow:0 4px 18px rgba(0,0,0,.5)}}
html.vs-framed body{display:block;padding:0;overflow:hidden;background:var(--bg)}
/* the framed page brings its own bottom bar */
html.vs-framed body>nav.tabs{display:none}
/* Full bleed: iOS WebKit gives the frame the safe-area insets itself, and
   the framed page pads for them. --frame-top/--frame-bottom are set only
   where a browser gives the frame no inset (fitFrame), so each is applied once. */
#shell-frame{display:none;position:fixed;left:0;top:var(--frame-top,0px);z-index:1;
  width:100%;height:calc(100% - var(--frame-top,0px) - var(--frame-bottom,0px));
  border:0;background:var(--bg)}
html.vs-framed #shell-frame{display:block}
html.vs-framed #err-banner{position:fixed;z-index:25;left:8px;right:8px;
  top:calc(8px + env(safe-area-inset-top));border-radius:8px}
/* the dock: 8 px above the framed tab bar (56 px + 1 px border + inset);
   layout() measures the real tab bar into --dock-bottom */
html.vs-framed #voice-bar{position:fixed;z-index:20;left:8px;right:8px;
  bottom:var(--dock-bottom,calc(65px + env(safe-area-inset-bottom)));height:60px;min-height:60px;
  padding:0 8px 0 12px;gap:6px;border:1px solid var(--line);border-radius:12px;
  box-shadow:var(--dock-shadow)}
html.vs-framed.dock-yield:not(.panel-open) #voice-bar{visibility:hidden}
/* tapping the floating dock outside its buttons opens the transcript */
@media(max-width:1383px){html.vs-framed:not(.panel-open) #voice-bar{cursor:pointer}}
html.vs-framed .vb-left{align-items:flex-start}
/* the dock has no start mic (it shows only while a call is live: Mute and
   End) */
html.vs-framed #mic-btn{display:none}
#shell-tx-btn,#shell-panel-close{width:44px;height:44px;min-width:44px}
#shell-tx-btn,#shell-panel-close{display:flex;align-items:center;justify-content:center;
  border:none;border-radius:8px;background:transparent;color:var(--muted);cursor:pointer;
  flex-shrink:0}
html.vshell:not(.vs-framed) #shell-tx-btn{display:none}
/* hover tint only where the device can hover: on a phone :hover sticks
   after a tap; the ring shows for keyboard focus only */
@media(hover:hover){#shell-tx-btn:hover,#shell-panel-close:hover{color:var(--ink);background:var(--hover)}}
#shell-tx-btn:focus,#shell-panel-close:focus,#shell-panel:focus{outline:none}
#shell-tx-btn:focus-visible,#shell-panel-close:focus-visible{outline:2px solid var(--accent);outline-offset:2px}
#shell-tx-btn[aria-expanded="true"]{color:var(--accent)}
/* transcript: sheet on phone */
#shell-scrim{display:none;position:fixed;inset:0;z-index:18;background:rgba(0,0,0,.35)}
html.vs-framed.panel-open #shell-scrim{display:block}
#shell-panel{display:none;position:fixed;z-index:19;left:0;right:0;bottom:0;height:78%;
  flex-direction:column;background:var(--card);color:var(--ink);
  border-top:1px solid var(--line);border-radius:14px 14px 0 0;
  padding-bottom:calc(61px + env(safe-area-inset-bottom))}
html.vs-framed.panel-open #shell-panel{display:flex}
html.vs-framed.panel-open #voice-bar{left:0;right:0;bottom:env(safe-area-inset-bottom);
  border-radius:0;border-width:1px 0 0;box-shadow:none;z-index:21}
/* below 1024 px the transcript is a full-screen modal: edge to edge, no
   rounded corners, no visible scrim; the header clears the notch and the
   dock sits above the home bar */
@media(max-width:1023px){
  #shell-panel{top:0;height:auto;border-top:0;border-radius:0;
    padding-top:env(safe-area-inset-top)}
  html.vs-framed.panel-open #shell-scrim{display:none}
}
.sp-head{display:flex;align-items:center;gap:8px;padding:6px 6px 6px 14px;
  border-bottom:1px solid var(--line);flex-shrink:0}
.sp-title{flex:1;font-weight:600;font-size:16px}
#shell-panel #job-stack{padding:6px 12px 0;flex-shrink:0}
#shell-panel #tx-scroll{flex:1;min-height:0;overflow-y:auto}
/* 1024-1383 px: dock bottom right, transcript as an overlay panel */
@media(min-width:1024px){
  html.vs-framed #voice-bar{left:auto;right:8px;width:360px;
    bottom:calc(8px + env(safe-area-inset-bottom))}
  #shell-panel{left:auto;top:0;width:360px;height:auto;border-radius:0;
    border-top:0;border-left:1px solid var(--line)}
  html.vs-framed.panel-open #voice-bar{left:auto;right:0;width:360px;border-width:1px 0 0}
}
/* 1384 px and wider: always-open column, frame keeps 1024 px or more */
@media(min-width:1384px){
  html.vs-framed #shell-frame{width:calc(100% - 360px)}
  html.vs-framed #shell-panel{display:flex}
  html.vs-framed #voice-bar,html.vs-framed.panel-open #voice-bar{left:auto;right:0;width:360px;
    bottom:env(safe-area-inset-bottom);border-radius:0;border-width:1px 0 0;box-shadow:none}
  html.vs-framed.dock-yield:not(.panel-open) #voice-bar{visibility:visible}
  html.vs-framed.panel-open #shell-scrim,html.vshell #shell-tx-btn,#shell-panel-close{display:none}
}
"""

# Runs in <head>, before the frame exists, so the framed page's own head
# snippet (shell_frame.SHELL_FRAME_HEAD_JS) reads the band on first paint.
# Also clears the old toggle's key, and drops ?shell= and ?p= from the
# address: a fresh load has no call, so /voice opens as the voice page.
SHELL_HEAD_JS = (
    "(function(){var w=window.innerWidth,ib=0;"
    "try{var e=document.createElement('div');e.style.cssText='position:fixed;visibility:hidden;"
    "padding-bottom:env(safe-area-inset-bottom)';document.documentElement.appendChild(e);"
    "ib=parseFloat(getComputedStyle(e).paddingBottom)||0;e.remove()}catch(e){}"
    "window.voiceShell={dockBand:w>=1384?0:(w>=1024?76:133)+ib};"
    f"try{{localStorage.removeItem('{STALE_STORAGE_KEY}')}}catch(e){{}}"
    "try{var q=new URLSearchParams(location.search);if(q.has('shell')||q.has('p')){"
    "q.delete('shell');q.delete('p');var s=q.toString();"
    "history.replaceState(history.state,'','/voice'+(s?'?'+s:'')+location.hash)}}catch(e){}"
    "})();"
)

SHELL_BODY_JS = r"""(function(){
var d=document.documentElement,f=document.getElementById('shell-frame'),
    panel=document.getElementById('shell-panel'),txBtn=document.getElementById('shell-tx-btn'),
    closeBtn=document.getElementById('shell-panel-close'),scrim=document.getElementById('shell-scrim'),
    bar=document.getElementById('voice-bar'),txs=document.getElementById('tx-scroll'),
    jobs=document.getElementById('job-stack'),vbLeft=bar.querySelector('.vb-left'),
    music=document.getElementById('music-stop-btn'),voiceTitle=document.title;
// html.voice-live: the call is connected (voice-bar.js setLive).
// html.vs-framed: a dashboard page shows in the frame; the bar is the dock.
function live(){return d.classList.contains('voice-live');}
function framed(){return d.classList.contains('vs-framed');}
function musicOn(){var s=music&&music.style.display;return !!s&&s!=='none';}
function column(){return window.innerWidth>=1384;}
// env(safe-area-inset-<side>) as resolved in doc (0 where unsupported).
function inset(doc,side){try{var e=doc.createElement('div');
  e.style.cssText='position:fixed;visibility:hidden;pointer-events:none;padding-'+side+':env(safe-area-inset-'+side+')';
  doc.documentElement.appendChild(e);
  var v=parseFloat(doc.defaultView.getComputedStyle(e).getPropertyValue('padding-'+side))||0;
  e.remove();return v;}catch(_){return 0;}}
// Each safe-area inset is applied once: the framed page pads for the insets
// the browser gives the frame (iOS WebKit gives it the full insets); the
// shell pads the frame only for an inset the frame does not get.
function fitFrame(){var fd=null;try{fd=f.contentDocument;}catch(_){}
  if(!fd||!fd.documentElement)return;
  d.style.setProperty('--frame-top',Math.max(0,inset(document,'top')-inset(fd,'top'))+'px');
  d.style.setProperty('--frame-bottom',Math.max(0,inset(document,'bottom')-inset(fd,'bottom'))+'px');}
// Distance from the screen bottom to the framed tab bar's top, or null.
function navClear(){try{var ft=f.getBoundingClientRect().top,w=f.contentWindow,
  n=f.contentDocument.querySelector('nav.tabs');
  if(!n||w.getComputedStyle(n).display==='none')return null;
  var r=n.getBoundingClientRect();if(!r.height)return null;
  return window.innerHeight-(ft+r.top);}catch(_){return null;}}
// Places the dock 8 px above the framed tab bar and publishes the band
// (dock top + 8 px) that framed bottom-fixed elements stay above.
function layout(){if(!framed())return;fitFrame();var w=window.innerWidth,ib=inset(document,'bottom'),b;
  if(w>=1384)b=0;else if(w>=1024)b=76+ib;
  else{var c=navClear(),db=Math.ceil(c===null?57+ib:c)+8;
    d.style.setProperty('--dock-bottom',db+'px');b=db+68;}
  window.voiceShell.dockBand=b;
  try{f.contentDocument.documentElement.style.setProperty('--shell-dock',b+'px');}catch(e){}}
window.addEventListener('resize',layout);
function isOpen(){return d.classList.contains('panel-open');}
// kb: opened or closed from the keyboard (Escape, or Enter/Space on a
// button: click.detail is 0). Only then does focus go to the close button
// and back to the chevron; after a tap that leaves a ring on the button.
// A pointer open focuses the panel itself (no ring) so focus leaves the
// frame and Escape reaches this document.
// Below 1024 px the open transcript also holds one history entry, so the
// back gesture closes it; Close and Escape pop that entry. fromPop: the
// entry is already gone (or is left in place).
var pushed=false;
function setOpen(o,kb,fromPop){
  if(o&&!isOpen()&&!pushed&&window.innerWidth<1024){
    try{history.pushState(history.state,'',location.href);pushed=true;}catch(_){}}
  if(!o&&pushed){pushed=false;if(!fromPop)history.back();}
  d.classList.toggle('panel-open',!!o);
  txBtn.setAttribute('aria-expanded',o?'true':'false');
  var a=document.activeElement;
  if(o){if(column())return;if(kb)closeBtn.focus();else panel.focus({preventScroll:true});}
  else if(a&&panel.contains(a)){if(kb)txBtn.focus();else a.blur();}}
txBtn.addEventListener('click',function(e){var kb=e.detail===0;setOpen(!isOpen(),kb);
  if(!kb)txBtn.blur();});
closeBtn.addEventListener('click',function(e){setOpen(false,e.detail===0);});
scrim.addEventListener('click',function(){setOpen(false,false);});
window.addEventListener('popstate',function(){if(pushed)setOpen(false,false,true);});
// A tap on the dock outside its buttons opens the transcript.
bar.addEventListener('click',function(e){
  if(!framed()||column()||isOpen()||(e.target.closest&&e.target.closest('button,a,input,select,textarea,summary')))return;
  setOpen(true,false);});
function toBottom(){try{txs.scrollTop=txs.scrollHeight;}catch(_){}}
function closeMore(){var m=document.getElementById('more-menu'),b=document.getElementById('more-btn');
  if(m&&m.classList.contains('open')){m.classList.remove('open');if(b)b.setAttribute('aria-expanded','false');}}
// Into the framed view: the transcript and job stack move into the panel.
function enterFrame(){if(framed())return;
  panel.appendChild(jobs);panel.appendChild(txs);d.classList.add('vs-framed');toBottom();}
// A dashboard page during a call: it loads in the frame; the call runs on.
function showPage(href){closeMore();enterFrame();f.src=href;layout();}
// Back to the voice page itself: the frame hides, the call runs on, and
// the page's own bar (Mute and End while live) replaces the dock.
function showVoice(){if(!framed())return;
  if(isOpen())setOpen(false,false,true);
  d.classList.remove('vs-framed','dock-yield');
  vbLeft.appendChild(jobs);document.body.insertBefore(txs,bar);toBottom();
  try{history.replaceState(history.state,'','/voice');}catch(_){}
  document.title=voiceTitle;}
// The page in the frame, as a same-origin path, or null.
function framePath(){try{var l=f.contentWindow.location;
  if(l.origin!==location.origin||l.pathname==='/voice'||l.pathname.indexOf('/voice/')===0)return null;
  return l.pathname+l.search+l.hash;}catch(_){return null;}}
// The session ended. On a framed page you stay on that page: it loads on
// its own URL and the shell goes away. Music that outlives the call keeps
// the shell (and its Stop music button) until it stops.
function maybeLeave(){if(live()||!framed()||musicOn())return;
  var p=framePath();if(p)location.replace(p);else showVoice();}
document.addEventListener('voice-live',function(e){if(!(e.detail&&e.detail.live))maybeLeave();});
if(music&&window.MutationObserver)
  new MutationObserver(maybeLeave).observe(music,{attributes:true,attributeFilter:['style']});
// Paths the shell never frames: /voice would nest the shell, /login
// belongs top-level, /relay/* has its own mic. Those navigate as usual
// (the leave guard asks first during a call).
function framable(u){var p=u.pathname;
  return p!=='/voice'&&p!=='/login'&&p.indexOf('/voice/')!==0&&p.indexOf('/login/')!==0
    &&p.indexOf('/relay/')!==0;}
// During a call (or while the framed view lasts), links in this document
// load in the frame instead of ending the call. Runs on window in the
// capture phase, so it comes before the leave guard.
window.addEventListener('click',function(e){
  if(!(live()||framed())||e.defaultPrevented||e.button||e.metaKey||e.ctrlKey||e.shiftKey||e.altKey)return;
  var a=e.target&&e.target.closest?e.target.closest('a[href]'):null;
  if(!a||(a.target&&a.target!=='_self')||a.hasAttribute('download'))return;
  var u;try{u=new URL(a.getAttribute('href'),location.href);}catch(_){return;}
  if(u.origin!==location.origin)return;
  if(u.pathname==='/voice'){e.preventDefault();e.stopImmediatePropagation();closeMore();showVoice();return;}
  if(!framable(u))return;
  e.preventDefault();e.stopImmediatePropagation();showPage(u.pathname+u.search+u.hash);},true);
window.addEventListener('message',function(e){
  if(e.origin!==location.origin||e.source!==f.contentWindow)return;
  var m=e.data||{};
  if(m.type==='open-voice')showVoice();
  else if(m.type==='shell-dock-yield')d.classList.toggle('dock-yield',!!m.open);
});
// Address bar and title follow the frame; replaceState only, because frame
// navigations already add history entries (Back and Forward move the frame).
function sync(){var p=framePath();if(!p)return;
  try{history.replaceState(history.state,'','/voice?p='+encodeURIComponent(p));
  var t=f.contentDocument&&f.contentDocument.title;if(t)document.title=t;}catch(e){}}
// A frame navigation adds its own history entry after the transcript's,
// so Close must no longer pop it. A load while the voice page shows is
// Back or Forward moving the hidden frame: during a call that shows the
// page again.
f.addEventListener('load',function(){pushed=false;d.classList.remove('dock-yield');
  if(!framed()){if(!live()||!framePath())return;enterFrame();}
  layout();sync();});
// Escape closes the top-most panel; it never ends the call in the shell.
// (The leave guard's own capture handler runs first when it is open.)
document.addEventListener('keydown',function(e){
  if(e.key==='Escape'&&isOpen()&&!column()){e.preventDefault();setOpen(false,true);}});
})();"""


def _shell_body() -> str:
    return (
        '<iframe id="shell-frame" title="Dashboard page"></iframe>\n'
        '<div id="shell-scrim"></div>\n'
        '<aside id="shell-panel" aria-label="Voice transcript" tabindex="-1">'
        '<div class="sp-head"><span class="sp-title">Voice</span>'
        '<button id="shell-panel-close" type="button" aria-label="Close transcript">'
        f'{_ICON_CLOSE}</button></div></aside>\n'
    )


_TX_BTN = (
    '<button id="shell-tx-btn" type="button" aria-label="Open transcript" '
    f'aria-expanded="false" aria-controls="shell-panel">{_ICON_TRANSCRIPT}</button>\n  '
)


def render_shell(page_html: str, nav_html: str) -> str:
    """Every /voice load: the plain page wrapped in the shell document.

    nav_html is the page's own bottom bar, shown while no dashboard page
    is framed.
    """
    out = page_html.replace('<html lang="en">', '<html lang="en" class="vshell">', 1)
    out = out.replace("</head>",
                      f"<style>{SHELL_CSS}</style>\n<script>{SHELL_HEAD_JS}</script>\n</head>", 1)
    out = out.replace("<body>\n", "<body>\n" + _shell_body(), 1)
    out = out.replace('<button id="music-stop-btn"', _TX_BTN + '<button id="music-stop-btn"', 1)
    out = out.replace("<!--BOTTOM_NAV-->", nav_html)
    return out.replace('<script type="module"',
                       f"<script>{SHELL_BODY_JS}</script>\n<script type=\"module\"", 1)
