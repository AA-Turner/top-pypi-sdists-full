# @scry.entry
# id: code.plan-references-block~e3737b31
# kind: code
# status: active
# weight: 0.6
# tags: ["topic:plan", "plan", "topic:refs", "refs", "topic:references-block", "references-block", "scope:substrate", "kind:code", "code"]
# summary: >
#   Builds the References block of a plan directive: the plan header's
#   refs, then the unit's, a repeat once, each linked the way wake.md
#   Entry 0021 says (a scry id or a marked file to /scry/<id>, an unmarked
#   path to /fs/<path>, a URL as written) with the document's first
#   heading, the file name or the URL's host and path as link text; a ref
#   that does not resolve is printed as written with the reason. Also:
#   References block, plan refs, resolve_ref links, build_references,
#   directive background links, ref_unresolved printing.
# rationale: >
#   A unit's refs are background the implementor may follow (plan design
#   3.3, 5.3). Writing the links by code keeps them in one form and lets
#   the send check strip and rewrite the block.
# applies: building a plan directive, changing how a ref is linked, reading a References block
# seeded_questions:
#   - "How is the References block of a plan directive built?"
#   - "What link does a path ref get in a directive?"
#   - "plan refs references block link text"
# @scry.entry.end
"""The References block of a built plan directive (design 5.3)."""
from __future__ import annotations

from pathlib import Path
from urllib.parse import urlparse

from agent.lib import plan as P

REFS_HEAD = "## References (written by reflect plan, do not edit)"
_WHY = {"scry": "not found in the scry index",
        "path": "not found under the project root",
        "url": "malformed URL"}


def _first_heading(path: Path) -> str | None:
    """The first Markdown heading of a document, outside fences and
    outside its scry marker."""
    if path.suffix.lower() not in (".md", ".markdown"):
        return None
    try:
        text = path.read_text(encoding="utf-8", errors="ignore")
    except OSError:
        return None
    heads = P._headings(text)
    return heads[0][2].strip() or None if heads else None


def _marker_id(path: Path) -> str | None:
    try:
        return P._doc_marker_id(
            path.read_text(encoding="utf-8", errors="ignore")[:8000])
    except OSError:
        return None


def ref_link(ref: str, root: Path, dash: str) -> tuple[str, str | None]:
    """``(list item text, link target or None)`` for one ref."""
    r = P.resolve_ref(ref, root)
    if not r.ok:
        return f"{ref} ({_WHY.get(r.kind, r.reason)})", None
    if r.kind == "url":
        u = urlparse(r.url)
        return f"[{(u.netloc + u.path).rstrip('/')}]({r.url})", r.url
    file = root / r.path if r.path else None
    if r.kind == "scry":
        url = f"{dash}/scry/{r.id}" + (f"#{r.fragment}" if r.fragment
                                       else "")
    else:
        mid = _marker_id(file) if file and file.is_file() else None
        url = f"{dash}/scry/{mid}" if mid else f"{dash}/fs/{r.path}"
    text = None
    if file is not None and file.is_file():
        text = _first_heading(file) or file.name
    return f"[{text or r.id or ref}]({url})", url


def build_references(plan: P.Plan, uid: str, root: str | Path | None,
                     dash: str) -> str:
    """The block for one unit, or ``""`` when neither the header nor the
    unit has refs. Header refs first; a repeated ref, or a second ref to
    the same page, is printed once."""
    u = plan.unit(uid)
    refs = list(plan.refs) + (list(u.refs) if u else [])
    if not refs or root is None:
        return ""
    out, seen = [REFS_HEAD], set()
    for ref in refs:
        item, url = ref_link(ref, Path(root), dash)
        key = url or ref
        if ref in seen or key in seen:
            continue
        seen.update({ref, key})
        out.append(f"- {item}")
    return "\n".join(out) + "\n"
