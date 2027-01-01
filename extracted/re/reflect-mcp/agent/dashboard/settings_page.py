# @scry.entry
# id: code.dashboard-settings-page~e9371e71
# kind: code
# status: active
# weight: 0.7
# tags: ["topic:dashboard", "dashboard", "topic:settings", "settings",
#        "topic:weblab", "weblab", "scope:reflect-mcp", "reflect-mcp",
#        "settings-search"]
# summary: >
#   The reflect dashboard /settings page: a search box at the top that
#   filters entries as you type (word-prefix match, like the iris Help
#   page), then entries grouped by section, each with a title, a short
#   description and its control. Entries come from a registry
#   (SettingEntry: id, section, title, description, keywords, render),
#   so new kinds of settings plug in without a rewrite. Today the only
#   entries are the weblab flags from agent/dashboard/weblab.py: each shows
#   its description, the box default and a select that sets this user's
#   treatment (including "Use default"); changes save immediately through
#   POST /settings/weblab, with a 10 s timeout and a Retry on failure.
#   Also: dashboard settings, settings page, settings search, weblab
#   settings, user weblab control, POST /settings/weblab, SettingEntry
#   registry, settings menu item.
# rationale: >
#   Users run the dashboard on their own box, so they get full control of
#   their weblabs; the Settings page is where that control lives and where
#   later settings go (originator, 2026-12-16).
# applies: >
#   adding a setting to the reflect dashboard, changing the Settings page,
#   changing how a user sets a weblab treatment, debugging settings save
# seeded_questions:
#   - "How do I add a setting to the reflect dashboard Settings page?"
#   - "Where does the dashboard Settings page save weblab treatments?"
#   - "dashboard settings search filter"
#   - "POST /settings/weblab"
# @scry.entry.end
# @scry.bind settings-help-pattern~ba586849 design.iris-help-page-mock~5f169c13 search-at-top filter pattern
"""/settings for the reflect dashboard (search + registry of entries)."""
from __future__ import annotations

import html
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable
from urllib.parse import parse_qsl

from fastapi import Request
from fastapi.responses import JSONResponse, RedirectResponse

from agent.dashboard import weblab as wl
from agent.dashboard.ui_gate import serve_ui


def _esc(s: object) -> str:
    return html.escape(str(s), quote=True)


@dataclass(frozen=True)
class SettingEntry:
    """One row on the Settings page.

    ``render(root, email)`` returns the control HTML. Search matches the
    title, description, keywords and section.
    """
    id: str
    section: str
    title: str
    description: str
    render: Callable[[Path, str | None], str]
    keywords: tuple[str, ...] = field(default_factory=tuple)

    def search_text(self) -> str:
        return " ".join((self.section, self.title, self.description, *self.keywords)).lower()


# ── weblab entries ───────────────────────────────────────────────────────

def _weblab_control(flag: wl.Flag) -> Callable[[Path, str | None], str]:
    def render(root: Path, email: str | None) -> str:
        default = wl.box_default(root, flag.key)
        mine = wl.user_overrides(root, email).get(flag.key, "")
        effective = mine or default
        opts = [("", f"Use default ({default}: {flag.label(default)})")]
        opts += [(t, f"{t}: {lbl}") for t, lbl in flag.treatments]
        options = "".join(
            f'<option value="{_esc(v)}"{" selected" if v == mine else ""}>{_esc(lbl)}</option>'
            for v, lbl in opts)
        sel_id = f"wl-{flag.key}"
        return (
            f'<p class="set-meta">Box default: <b>{_esc(default)}</b> '
            f'({_esc(flag.label(default))}). You get '
            f'<b class="set-eff">{_esc(effective)}</b>.</p>'
            f'<form class="set-form" method="post" action="/settings/weblab">'
            f'<input type="hidden" name="flag" value="{_esc(flag.key)}">'
            f'<label class="set-ctl" for="{_esc(sel_id)}">Your treatment</label>'
            f'<select id="{_esc(sel_id)}" name="treatment">{options}</select>'
            f'<noscript><button type="submit" class="set-btn">Save</button></noscript>'
            f'<div class="set-status" role="status" aria-live="polite"></div>'
            f'</form>')
    return render


def registry() -> list[SettingEntry]:
    """Every entry on the Settings page, in display order."""
    out: list[SettingEntry] = []
    for f in wl.FLAGS:
        if f.box_only:
            continue
        out.append(SettingEntry(
            id=f"weblab:{f.key}", section="Weblabs", title=f.title,
            description=f.description, render=_weblab_control(f),
            keywords=(f.key, "weblab", "experiment", "treatment", "flag",
                      *f.treatment_keys, *(lbl for _, lbl in f.treatments))))
    return out


# ── page ─────────────────────────────────────────────────────────────────

SETTINGS_CSS = """
.set-wrap{max-width:720px}
.set-search{display:flex;align-items:center;gap:8px;background:var(--card);
  border:1px solid var(--line);border-radius:var(--r-lg);padding:0 12px;margin:8px 0 4px}
.set-search .i{color:var(--muted);flex-shrink:0}
.set-search input{flex:1;min-width:0;border:none;background:transparent;min-height:44px;
  font-size:max(16px,1rem);outline:none;padding:0}
.set-search:focus-within{border-color:var(--accent)}
.set-sec{font-size:.78rem;text-transform:uppercase;letter-spacing:.06em;color:var(--muted);
  margin:18px 0 6px}
.set-list{background:var(--card);border:1px solid var(--line);border-radius:var(--r-lg);overflow:hidden}
.set-item{padding:12px 14px;min-width:0}
.set-item+.set-item{border-top:1px solid var(--line)}
.set-item h3{font-size:1rem;margin:0 0 2px;overflow-wrap:anywhere}
.set-key{font-family:ui-monospace,Menlo,monospace;font-size:.78rem;color:var(--muted);font-weight:400}
.set-desc{margin:2px 0 6px;font-size:.9rem;overflow-wrap:anywhere}
.set-meta{margin:0 0 8px;font-size:.85rem;color:var(--muted)}
.set-meta b{color:var(--ink)}
.set-form{display:flex;flex-wrap:wrap;align-items:center;gap:6px 10px}
.set-ctl{font-size:.85rem;color:var(--muted);width:100%}
.set-form select{font-size:max(16px,1rem);min-height:44px;max-width:100%;flex:1 1 220px;
  border:1px solid var(--line);border-radius:var(--r-md,8px);padding:0 10px}
.set-btn{min-height:44px;font-size:max(16px,1rem);padding:0 14px}
.set-status{font-size:.85rem;color:var(--muted);min-height:1.2em;width:100%}
.set-status.bad{color:var(--bad)}
.set-status button{font:inherit;color:var(--accent);background:none;border:none;
  text-decoration:underline;cursor:pointer;min-height:44px;padding:0 4px}
.set-none{margin:16px 2px}
"""

SETTINGS_JS = r"""
(function(){
  var q=document.getElementById('set-q');
  var none=document.querySelector('.set-none');
  function words(s){return s.toLowerCase().split(/[^a-z0-9]+/).filter(Boolean)}
  function filter(){
    var terms=words(q.value),shown=0;
    document.querySelectorAll('.set-group').forEach(function(g){
      var n=0;
      g.querySelectorAll('.set-item').forEach(function(it){
        var hay=words(it.getAttribute('data-search')||'');
        var ok=terms.every(function(t){return hay.some(function(w){return w.indexOf(t)===0})});
        it.hidden=!ok;if(ok)n++;
      });
      g.hidden=n===0;shown+=n;
    });
    if(none)none.hidden=shown!==0;
  }
  if(q){
    q.addEventListener('input',filter);
    q.addEventListener('keydown',function(e){if(e.key==='Escape'&&q.value){q.value='';filter();}});
  }
  function save(form){
    var st=form.querySelector('.set-status');
    var ctl=new AbortController(),timer=setTimeout(function(){ctl.abort()},10000);
    st.className='set-status';st.textContent='Saving';
    var body=new URLSearchParams(new FormData(form));
    fetch(form.action,{method:'POST',body:body,credentials:'same-origin',signal:ctl.signal,
      headers:{'Accept':'application/json'}})
    .then(function(r){if(!r.ok)throw new Error('HTTP '+r.status);return r.json()})
    .then(function(j){
      clearTimeout(timer);st.textContent='Saved';
      var item=form.closest('.set-item'),eff=item&&item.querySelector('.set-eff');
      if(eff)eff.textContent=j.effective;
    })
    .catch(function(err){
      clearTimeout(timer);st.className='set-status bad';
      st.textContent=(err&&err.name==='AbortError'?'Saving timed out. ':'Could not save. ');
      var b=document.createElement('button');b.type='button';b.textContent='Retry';
      b.addEventListener('click',function(){save(form)});st.appendChild(b);
    });
  }
  document.querySelectorAll('.set-form').forEach(function(form){
    form.addEventListener('submit',function(e){e.preventDefault();save(form)});
    var sel=form.querySelector('select');
    if(sel)sel.addEventListener('change',function(){save(form)});
  });
})();
"""


def render_body(root: Path, email: str | None, icon_fn: Callable[[str, int], str]) -> str:
    groups: dict[str, list[SettingEntry]] = {}
    for e in registry():
        groups.setdefault(e.section, []).append(e)
    parts = [f'<style>{SETTINGS_CSS}</style><div class="set-wrap">',
             f'<label class="set-search">{icon_fn("search", 18)}'
             f'<input type="search" id="set-q" placeholder="Search settings" '
             f'aria-label="Search settings" autocomplete="off" autocapitalize="off" '
             f'spellcheck="false"></label>']
    for section, items in groups.items():
        parts.append(f'<div class="set-group"><h2 class="set-sec">{_esc(section)}</h2>'
                     f'<div class="set-list">')
        for e in items:
            key = e.id.split(":", 1)[-1]
            parts.append(
                f'<section class="set-item" id="{_esc(e.id.replace(":", "-"))}" '
                f'data-search="{_esc(e.search_text())}">'
                f'<h3>{_esc(e.title)} <span class="set-key">{_esc(key)}</span></h3>'
                f'<p class="set-desc">{_esc(e.description)}</p>'
                f'{e.render(root, email)}</section>')
        parts.append('</div></div>')
    parts.append('<p class="empty set-none" hidden>No settings match.</p></div>')
    return "".join(parts)


def register_routes(app, *, authed, denied, page_fn, email_fn, root_fn, icon_fn) -> None:
    @app.get("/settings")
    @serve_ui("settings")
    def settings_page(req: Request):
        if not authed(req):
            return denied(req)
        email = email_fn(req)
        body = render_body(root_fn(), email, icon_fn)
        return page_fn("Settings", body, tab="settings", email=email,
                       extra_scripts=f"<script>{SETTINGS_JS}</script>")

    @app.post("/settings/weblab")
    async def settings_weblab(req: Request):
        wants_json = "application/json" in req.headers.get("accept", "")
        if not authed(req):
            if wants_json:
                return JSONResponse({"ok": False, "error": "login required"}, status_code=401)
            return denied(req)
        email = email_fn(req)
        raw = (await req.body()).decode("utf-8", "replace")
        form = dict(parse_qsl(raw, keep_blank_values=True))
        flag = wl.get_flag(form.get("flag", ""))
        if flag is None:
            return JSONResponse({"ok": False, "error": "unknown flag"}, status_code=400)
        t_raw = form.get("treatment", "").strip()
        if t_raw and t_raw.upper() not in flag.treatment_keys:
            return JSONResponse({"ok": False, "error": "unknown treatment"}, status_code=400)
        root = root_fn()
        wl.set_overrides(root, email or "", {flag.key: (t_raw.upper() or None)})
        result = {"ok": True, "flag": flag.key,
                  "override": wl.user_overrides(root, email).get(flag.key),
                  "default": wl.box_default(root, flag.key),
                  "effective": wl.treatment(root, email, flag.key)}
        if wants_json:
            return JSONResponse(result, headers={"Cache-Control": "no-store"})
        return RedirectResponse("/settings", status_code=303)

