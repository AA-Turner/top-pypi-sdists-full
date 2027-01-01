# @scry.entry
# id: code.dashboard-channels-page-css~164df24a
# kind: code
# status: active
# weight: 0.5
# tags: ["topic:dashboard", "dashboard", "topic:channels", "channels", "css",
#        "scope:reflect-mcp"]
# summary: >
#   Styles for the Slack-style /channels page (mock K + G1). Uses the
#   dashboard theme tokens; adds a six-colour avatar palette. Phone under
#   700px shows one pane at a time. Also: channels page css, chk- classes,
#   avatar palette, composer styles, 16px inputs.
# rationale: >
#   Split out of channels_page.py to keep each file small.
# applies: >
#   restyling the channels page, fixing channels layout on phone
# seeded_questions:
#   - "Where are the /channels page styles?"
#   - "channels page css chk-"
# @scry.entry.end
"""CSS for the /channels page (see channels_page.py)."""

CHANNELS_CSS = r"""
.chk-shell{--av0:#c97d2d;--av1:#2d6fc9;--av2:#1d8f5a;--av3:#b02d8c;--av4:#c23b3b;--av5:#1f8f88;
 display:flex;flex:1;min-height:0;overflow:hidden;background:var(--bg);color:var(--ink)}
.chk-dslot{flex:1;min-height:0;display:flex}
@media(max-width:1023px){
 .chk-shell{position:fixed;left:0;right:0;top:0;bottom:max(calc(57px + env(safe-area-inset-bottom)),var(--shell-dock,0px));
  z-index:5;padding-top:env(safe-area-inset-top)}
}
/* sidebar (E+F+G1) */
.chk-side{width:220px;background:var(--card);border-right:1px solid var(--line);display:flex;
 flex-direction:column;flex-shrink:0;min-height:0}
.chk-side-hd{padding:9px 12px;border-bottom:1px solid var(--line);font-size:.85rem;font-weight:700}
.chk-search{padding:7px 10px;border-bottom:1px solid var(--line)}
.chk-search input{width:100%;font-size:max(1rem,16px);padding:5px 8px;border:1px solid var(--line);
 border-radius:var(--r-sm);background:var(--bg);color:var(--ink);outline:none;font-family:inherit}
.chk-search input:focus{border-color:var(--accent)}
.chk-list{flex:1;overflow-y:auto}
.chk-sec-hd{display:flex;align-items:center;gap:5px;width:100%;padding:5px 10px 4px;cursor:pointer;
 user-select:none;border:0;border-top:1px solid var(--line);background:none;color:inherit;font:inherit;text-align:left}
.chk-sec:first-child .chk-sec-hd{border-top:0}
.chk-sec-hd:hover{background:var(--hover)}
.chk-sec-label{font-size:.68rem;font-weight:700;text-transform:uppercase;letter-spacing:.06em;color:var(--muted);flex:1}
.chk-sec-ct{font-size:.65rem;color:var(--muted)}
.chk-chev{width:11px;height:11px;color:var(--muted);transition:transform .15s;flex-shrink:0}
.chk-sec.collapsed .chk-chev{transform:rotate(-90deg)}
.chk-sec.collapsed .chk-sec-body{display:none}
.chk-row{display:flex;align-items:center;gap:5px;padding:6px 10px 6px 18px;border-bottom:1px solid var(--line);
 text-decoration:none;color:inherit}
.chk-row:hover{background:var(--hover)}
.chk-row.on{background:var(--chip)}
.chk-name{font-size:.8rem;flex:1;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;color:var(--muted)}
.chk-row.unread .chk-name{font-weight:700;color:var(--ink)}
.chk-ct{display:none;font-size:.65rem;font-weight:700;background:var(--accent);color:var(--on-accent);
 min-width:16px;height:16px;border-radius:var(--r-pill);align-items:center;justify-content:center;padding:0 3px;flex-shrink:0}
.chk-row.unread .chk-ct{display:flex}
.chk-none{padding:8px 18px;font-size:.75rem;color:var(--muted)}
/* posts area */
.chk-main{flex:1;display:flex;flex-direction:column;overflow:hidden;min-width:0;background:var(--bg)}
.chk-hdr{padding:10px 14px;border-bottom:1px solid var(--line);background:var(--card);flex-shrink:0}
.chk-hdr-row{display:flex;align-items:baseline;gap:10px;min-width:0}
.chk-hdr h2{font-size:1rem;font-weight:700;margin:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.chk-stat{font-size:.75rem;color:var(--muted);display:flex;align-items:center;gap:4px;white-space:nowrap}
.chk-stat svg{width:14px;height:14px}
.chk-desc{font-size:.78rem;color:var(--muted);margin-top:2px}
.chk-back{display:none;align-self:center;color:var(--accent);text-decoration:none}
.chk-wrap{position:relative;flex:1;min-height:0;display:flex;flex-direction:column}
.chk-scroll{flex:1;overflow-y:auto;padding:8px 0;overflow-anchor:none;-webkit-overflow-scrolling:touch}
.chk-pill{position:absolute;top:8px;left:50%;transform:translateX(-50%);background:var(--accent);
 color:var(--on-accent);font:inherit;font-size:.75rem;font-weight:600;padding:4px 12px;border:0;border-radius:var(--r-pill);
 cursor:pointer;white-space:nowrap;box-shadow:var(--shadow-sm);z-index:2;display:none;align-items:center;gap:5px}
.chk-pill.show{display:flex}
.chk-older{text-align:center;font-size:.72rem;color:var(--muted);padding:6px 14px}
.chk-older.err{color:var(--accent);cursor:pointer;text-decoration:underline}
.chk-day{text-align:center;padding:8px 14px;font-size:.72rem;color:var(--muted);display:flex;align-items:center;gap:8px}
.chk-day::before,.chk-day::after{content:'';flex:1;height:1px;background:var(--line)}
.chk-empty{padding:40px 20px;text-align:center;color:var(--muted);font-size:.9rem}
/* A+B+C+D: grouped posts, avatars, inline time, heads-up outliers */
.chk-msg{display:flex;gap:10px;padding:5px 14px 3px}
.chk-msg:hover{background:var(--hover)}
.chk-msg.cont{padding-top:1px;padding-bottom:1px}
.chk-msg.cont .chk-av{visibility:hidden;height:0}
.chk-msg.cont .chk-head{display:none}
.chk-msg.chk-hl{background:var(--hover);box-shadow:inset 3px 0 0 var(--accent)}
.chk-av{width:32px;height:32px;border-radius:var(--r-xs);flex-shrink:0;display:flex;align-items:center;
 justify-content:center;font-size:.7rem;font-weight:700;color:var(--on-status);user-select:none;margin-top:1px}
.chk-av0{background:var(--av0)}.chk-av1{background:var(--av1)}.chk-av2{background:var(--av2)}
.chk-av3{background:var(--av3)}.chk-av4{background:var(--av4)}.chk-av5{background:var(--av5)}
.chk-av-you{background:var(--accent);color:var(--on-accent);font-size:.65rem}
.chk-content{flex:1;min-width:0}
.chk-head{display:flex;align-items:baseline;gap:6px;margin-bottom:2px;flex-wrap:wrap}
.chk-sender{font-size:.82rem;font-weight:700;color:var(--ink);text-decoration:none}
a.chk-sender:hover{text-decoration:underline}
.chk-hu{font-size:.68rem;font-weight:600;background:var(--bad);color:var(--on-status);padding:1px 5px;border-radius:var(--r-xs)}
.chk-time{font-size:.72rem;color:var(--muted);text-decoration:none}
.chk-time:hover{text-decoration:underline}
.chk-body{font-size:.85rem;line-height:1.45;white-space:pre-wrap;word-break:break-word}
.chk-msg.chk-orig{border-left:3px solid var(--accent);padding-left:11px}
.chk-orig .chk-sender{color:var(--accent)}
.chk-you{font-size:.65rem;font-weight:700;background:var(--accent);color:var(--on-accent);padding:1px 5px;border-radius:var(--r-xs)}
/* J: composer */
.chk-composer{border-top:1px solid var(--line);background:var(--card);padding:10px 14px;flex-shrink:0;margin:0}
.chk-compose-in{display:flex;align-items:flex-end;gap:8px;border:1px solid var(--line);border-radius:var(--r-md);
 background:var(--bg);padding:4px 8px 4px 10px;transition:border-color .15s}
.chk-compose-in:focus-within{border-color:var(--accent)}
#chk-input{flex:1;font:inherit;font-size:max(1rem,16px);line-height:1.45;border:0;background:transparent;color:var(--ink);
 resize:none;outline:none;min-height:24px;max-height:100px;overflow-y:auto;padding:0}
#chk-input::placeholder{color:var(--muted)}
.chk-send{width:32px;height:32px;border-radius:var(--r-sm);border:0;background:var(--accent);color:var(--on-accent);
 cursor:pointer;display:flex;align-items:center;justify-content:center;flex-shrink:0}
.chk-send:hover{opacity:.85}.chk-send:disabled{opacity:.5;cursor:default}
.chk-send svg,.chk-pill svg,.chk-back svg{width:16px;height:16px;min-width:16px;flex-shrink:0}
.chk-pill svg{width:12px;height:12px;min-width:12px}
.chk-hint{font-size:.7rem;color:var(--muted);margin-top:4px}
.chk-hint.err{color:var(--bad)}
/* phone: one pane at a time */
@media(max-width:699px){
 .chk-side{width:100%;border-right:0}
 .chk-shell.has-sel .chk-side{display:none}
 .chk-shell:not(.has-sel) .chk-main{display:none}
 .chk-shell:not(.has-sel) .chk-row.on{background:none}
 .chk-back{display:flex;min-width:28px;min-height:28px;align-items:center}
 .chk-row{min-height:44px}
 .chk-sec-hd{min-height:36px}
}
"""
