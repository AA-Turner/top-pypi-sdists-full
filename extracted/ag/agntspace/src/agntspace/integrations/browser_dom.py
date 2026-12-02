"""DOM probes + pure hold/host predicates for the agent browser's action
verbs (bots B3, 2026-09-05).

The JavaScript here runs INSIDE the page (``page.evaluate``) and is the
engine's eyes for three questions the Python side cannot answer without it:
what is the element behind a ``ref_N`` handle, what would the form holding
it send, and is the page asking for something only the user may give. All
three return plain data; none of them clicks, types or submits — the verbs
live in ``ScreenPool`` behind the contract gates.

Two rules the probes enforce at the source, before Python ever sees a value
(defence in depth under ``browser_fields``):

* a ``password`` / ``one-time-code`` / ``cc-csc`` field's value is BLANKED
  in the form payload — the agent may know the field exists, never what is
  in it;
* the handoff probe reads counts and hosts, plus a bounded slice of page
  text for the multilingual phrase patterns — it never returns field values.
"""

from __future__ import annotations

import fnmatch
from typing import Any
from urllib.parse import urlsplit

__all__ = [
    "DESCRIBE_ELEMENT_JS", "ELEMENT_PROBE_JS", "FORM_PAYLOAD_JS", "HANDOFF_PROBE_JS", "hold_allows", "is_financial_host", "origin_of",
]

# (el) -> the element's facts. ONE describer for two readers: the act
# probe below (by ref) and the recorder's init script (by event target,
# bots B5 half 2) — so a label means the same thing when the user recorded
# a step and when the agent replays it.
DESCRIBE_ELEMENT_JS = r"""
(el) => {
  const tag = el.tagName.toLowerCase();
  const labelEl = el.id ? document.querySelector('label[for="' + el.id + '"]') : el.closest('label');
  const type = (el.type || '').toLowerCase();
  const isSubmit = tag === 'button' ? (type || 'submit') === 'submit' : (tag === 'input' && (type === 'submit' || type === 'image'));
  const row = {
    tag, type, name: el.name || '', id: el.id || '',
    autocomplete: (el.getAttribute('autocomplete') || '').toLowerCase(),
    placeholder: el.placeholder || '',
    label: labelEl ? (labelEl.innerText || '').trim().replace(/\s+/g, ' ').slice(0, 120) : '',
    text: (el.getAttribute('aria-label') || el.innerText || el.value || el.placeholder || el.title || '').trim().replace(/\s+/g, ' ').slice(0, 120),
    href: el.href ? String(el.href).slice(0, 300) : '',
    disabled: !!el.disabled,
    in_form: !!el.form,
    is_submit: isSubmit,
    editable: tag === 'textarea' || tag === 'input' || el.isContentEditable === true,
  };
  if (tag === 'select') {
    row.options = Array.from(el.options).slice(0, 50).map(o => ({ value: o.value, label: (o.label || o.text || '').slice(0, 80) }));
  }
  return row;
}
"""

# (ref) -> element facts, or null when the ref is stale (refs are re-numbered
# on every read, so a click after a navigation must re-read first).
ELEMENT_PROBE_JS = (
    "(ref) => {\n"
    "  const el = document.querySelector('[data-agnt-ref=\"' + ref + '\"]');\n"
    "  if (!el) return null;\n"
    "  return (" + DESCRIBE_ELEMENT_JS.strip() + ")(el);\n"
    "}\n"
)

# (ref) -> what the form holding that element would send, or null when the
# element is not inside a form. Secret-shaped values are blanked HERE.
FORM_PAYLOAD_JS = r"""
(ref) => {
  const el = document.querySelector('[data-agnt-ref="' + ref + '"]');
  if (!el) return null;
  const form = el.tagName.toLowerCase() === 'form' ? el : el.form || el.closest('form');
  if (!form) return null;
  const secretAc = ['current-password', 'new-password', 'one-time-code', 'cc-csc'];
  let action = '';
  try { action = new URL(form.getAttribute('action') || location.href, location.href).href; } catch (e) { action = location.href; }
  const method = (form.getAttribute('method') || 'get').toUpperCase();
  const fields = [];
  const seen = new Set();
  for (const f of Array.from(form.elements)) {
    if (!f.name && !f.id) continue;
    const tag = f.tagName.toLowerCase();
    const type = (f.type || '').toLowerCase();
    if (tag === 'button' || type === 'submit' || type === 'button' || type === 'reset' || type === 'image' || type === 'fieldset') continue;
    if ((type === 'checkbox' || type === 'radio') && !f.checked) continue;
    const key = (f.name || f.id) + ':' + type;
    if (seen.has(key) && type !== 'checkbox') continue;
    seen.add(key);
    const ac = (f.getAttribute('autocomplete') || '').toLowerCase();
    const labelEl = f.id ? document.querySelector('label[for="' + f.id + '"]') : f.closest('label');
    let value = '';
    if (type === 'password' || secretAc.includes(ac)) { value = ''; }
    else if (tag === 'select') { value = Array.from(f.selectedOptions || []).map(o => o.value).join(','); }
    else if (type === 'file') { value = (f.files && f.files.length) ? String(f.files.length) + ' file(s)' : ''; }
    else { value = String(f.value || '').slice(0, 500); }
    fields.push({
      name: f.name || f.id, type: type || tag, autocomplete: ac,
      placeholder: f.placeholder || '', label: labelEl ? (labelEl.innerText || '').trim().replace(/\s+/g, ' ').slice(0, 120) : '',
      value, secret: type === 'password' || secretAc.includes(ac),
    });
    if (fields.length >= 60) break;
  }
  const submitter = form.querySelector('button[type=submit], input[type=submit], button:not([type])');
  return { method, action, enctype: form.enctype || '', fields, id: form.id || '', submit_text: submitter ? (submitter.innerText || submitter.value || '').trim().slice(0, 80) : '' };
}
"""

# ({selectors, text_chars}) -> {selector_hits, iframe_hosts, text}. The
# selector list comes from the YAML markers; the JS is only the counter.
HANDOFF_PROBE_JS = r"""
(arg) => {
  const hits = {};
  for (const sel of (arg.selectors || [])) {
    try { hits[sel] = document.querySelectorAll(sel).length; } catch (e) { hits[sel] = 0; }
  }
  const hosts = [];
  for (const f of Array.from(document.querySelectorAll('iframe[src]'))) {
    try { hosts.push(new URL(f.src, location.href).host.toLowerCase()); } catch (e) {}
    if (hosts.length >= 40) break;
  }
  const text = (document.body ? document.body.innerText : '') || '';
  return { selector_hits: hits, iframe_hosts: hosts, text: text.slice(0, Math.max(200, arg.text_chars || 4000)) };
}
"""


def origin_of(url: str) -> str:
    """``scheme://host[:port]`` lowercased, or ``""``."""
    try:
        parts = urlsplit(url or "")
    except ValueError:
        return ""
    if not parts.scheme or not parts.netloc:
        return ""
    return f"{parts.scheme.lower()}://{parts.netloc.lower()}"


def hold_allows(hold: dict[str, Any], method: str, url: str) -> bool:
    """Is a non-GET request inside the approved submit window? ``hold`` is
    ``{method, url, scope}`` from the approved form payload. Pure."""
    m = (method or "").upper()
    approved_method = str(hold.get("method") or "POST").upper()
    if m != approved_method and not (approved_method == "GET" and m == "POST"):
        # A GET form that the page's JS turns into a POST is still the same
        # submit; anything else (a PUT where a POST was approved) is not.
        return False
    approved = str(hold.get("url") or "")
    if origin_of(url) != origin_of(approved) or not origin_of(url):
        return False
    if str(hold.get("scope") or "origin") == "path":
        try:
            return urlsplit(url).path.rstrip("/") == urlsplit(approved).path.rstrip("/")
        except ValueError:
            return False
    return True


def is_financial_host(host: str, globs: list[str]) -> bool:
    host = (host or "").lower()
    return bool(host) and any(fnmatch.fnmatch(host, str(g).lower()) for g in globs or [])
