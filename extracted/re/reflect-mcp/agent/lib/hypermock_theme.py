# @scry.entry
# id: code.hypermock-theme~10283d5f
# kind: code
# status: active
# weight: 0.7
# tags: ["topic:hypermock", "hypermock", "topic:theme", "theme", "topic:mocks", "mocks", "scope:lib", "lib"]
# summary: >
#   Picks the product whose colours and fonts a hypermock is drawn in, and
#   reads them from that product repo's stylesheet. Order: a --product flag or
#   a product named in the request, then the calling track's product, then the
#   product of the page the originator has open, then the reflect dashboard
#   theme (the mock default, Phosphor Blue). A product whose repo has no
#   stylesheet with colour variables falls back to the dashboard theme and the
#   label says so. Also: hypermock theme, product detection, --product, track
#   to product, page to product, theme file, CSS variables, theme inventory,
#   which products have a theme.
# rationale: >
#   The originator asked how the tool would know which product is meant; the
#   order and the fallback are question 944's directive.
# applies: adding a product to hypermock, debugging a wrong theme guess, changing which stylesheet is read
# seeded_questions:
#   - "How does hypermock pick a theme?"
#   - "Which products have a theme file hypermock can read?"
#   - "hypermock wrong product theme"
# @scry.entry.end
"""Which product a hypermock is for, and that product's colours and fonts."""
from __future__ import annotations

import re
import sqlite3
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

DASHBOARD = "reflect"

# Stylesheets tried in order inside agent/projects/<product>/.
CANDIDATES = ("client/styles.css", "src/styles.css", "styles.css",
              "src/client/styles.css", "src/lib/tokens.css",
              "dashboard-frontend/src/styles.css", "src/index.css",
              "src/app.css", "src/globals.css", "app/assets/scss/main.scss")

# Names people use besides the folder name.
ALIASES = {
    "iris": ("askiris", "askiris.site"),
    "theterminal.chat": ("theterminal", "the terminal chat"),
    "agentbase.me": ("agentbase",),
    "barkboard.club": ("barkboard",),
    "patrickslist.blog": ("patrickslist",),
    "reflecttech.ai": ("reflecttech", "reflect tech"),
    "the-negotiator": ("negotiator",),
    "cleanbook-tanstack": ("cleanbook",),
    DASHBOARD: ("reflect dashboard",),
}
# Folder names that are ordinary words; only --product picks them.
NOT_IN_TEXT = {"autonomous", "autonomous-audio", "tbd", "scry", "content"}

# Track names whose first word is not the product's.
TRACK_PREFIXES = {
    "terminal": "theterminal.chat", "rtai": "reflecttech.ai",
    "bark": "barkboard.club", "cleanbook": "cleanbook-tanstack",
    "patrickslist": "patrickslist.blog", "unity": "unity-lab",
    "dashboard": DASHBOARD, "reflect": DASHBOARD,
}

COLOR_RE = re.compile(r"#[0-9a-fA-F]{3,8}\b|\b(?:rgba?|hsla?|oklch|oklab)\(")


class UnknownProduct(ValueError):
    pass


@dataclass
class Theme:
    product: str        # whose colours are used
    how: str            # flag | request | track | page | default
    label: str          # one line saying which theme and why
    css: str            # the :root block (and body font) the mock starts with
    source: str         # the file the colours came from, "" for built-in


def products(root: Path) -> list[str]:
    folder = Path(root) / "agent" / "projects"
    names = sorted(p.name for p in folder.iterdir() if p.is_dir()) if folder.is_dir() else []
    return names + [DASHBOARD]


def _names(root: Path) -> list[tuple[str, str]]:
    """(spoken name, product) pairs."""
    out = []
    for p in products(root):
        if p in NOT_IN_TEXT:
            continue
        spoken = {p, p.replace("-", " "), *ALIASES.get(p, ())}
        out += [(n.lower(), p) for n in spoken]
    return out


def named_in_request(root: Path, text: str) -> Optional[str]:
    """The product the request names: the earliest mention, longest first."""
    low = (text or "").lower()
    best = None
    for name, product in _names(root):
        m = re.search(r"(?<![\w.-])" + re.escape(name) + r"(?![\w-]|\.\w)", low)
        if m:
            key = (m.start(), -len(name))
            if best is None or key < best[0]:
                best = (key, product)
    return best[1] if best else None


def product_for_track(root: Path, track: Optional[str]) -> Optional[str]:
    if not track or track in ("main", "originator"):
        return None
    known = set(products(root))
    for p in sorted(known, key=len, reverse=True):
        if track == p or track.startswith(p + "-"):
            return p
    mapped = TRACK_PREFIXES.get(track.split("-")[0])
    if mapped in known:
        return mapped
    for name, p in _names(root):
        if track.startswith(name + "-"):
            return p
    return None


def _scry_path(root: Path, doc_id: str) -> str:
    try:
        from agent.lib.scry_path import resolve_project_db
        con = sqlite3.connect(f"file:{resolve_project_db(Path(root))}?mode=ro", uri=True, timeout=1)
        try:
            row = con.execute("SELECT current_path FROM scry__doc WHERE id = ?", (doc_id,)).fetchone()
        finally:
            con.close()
        return str(row[0] or "") if row else ""
    except Exception:  # noqa: BLE001 — an unreadable index names no product
        return ""


def product_for_page(root: Path, page: Optional[str]) -> Optional[str]:
    """The product of a dashboard page path, or None."""
    path = (page or "").split("?")[0]
    if path.startswith("/scry/"):
        path = "/fs/" + _scry_path(root, path[len("/scry/"):].strip("/"))
    known = set(products(root))
    m = re.search(r"(?:agent/projects|\.acp/projects|^/preview)/([^/]+)", path)
    if m and m.group(1) in known:
        return m.group(1)
    m = re.match(r"^/t/([^/]+)", path)
    return product_for_track(root, m.group(1)) if m else None


# ── reading a theme ──────────────────────────────────────────────────────────

def _blocks(css: str):
    css = re.sub(r"/\*.*?\*/", "", css, flags=re.S)
    for m in re.finditer(r"([^{};]*)\{([^{}]*)\}", css):
        yield m.group(1).split("}")[-1].strip(), m.group(2)


def _colors(declared: dict) -> int:
    return sum(1 for v in declared.values() if COLOR_RE.search(v))


def read_theme_css(text: str) -> str:
    """The :root variables and body font of a stylesheet, or "" when it
    holds fewer than three colour variables."""
    root_vars: dict[str, str] = {}
    font = ""
    fallback: dict[str, str] = {}
    for selector, body in _blocks(text):
        parts = [s.strip() for s in selector.split(",")]
        declared = dict((n, " ".join(v.split())) for n, v in
                        re.findall(r"(--[\w-]+)\s*:\s*([^;{}]+)", body)
                        if len(v) <= 160)  # an inline image is not a theme
        # :root, html, body, or Tailwind's @theme block
        if any(s in (":root", "html", "body") or s.split()[:1] == ["@theme"] for s in parts):
            for name, value in declared.items():
                root_vars.setdefault(name, value)
        elif not fallback and _colors(declared) >= 5:
            fallback = declared  # a library that scopes its variables to its own class
        if "body" in parts and not font:
            m = re.search(r"(?<![\w-])font(?:-family)?\s*:\s*([^;]+)", body)
            font = " ".join(m.group(1).split()) if m and "@" not in m.group(1) else ""
    if _colors(root_vars) < 3:
        root_vars = fallback
    if _colors(root_vars) < 3:
        return ""
    lines = [f"  {k}: {v};" for k, v in list(root_vars.items())[:80]]
    css = ":root {\n" + "\n".join(lines) + "\n}"
    if font:
        prop = "font" if re.match(r"^[\d.]|^(bold|italic)", font) else "font-family"
        css += f"\nbody {{ {prop}: {font}; }}"
    return css.replace("<", "")


def theme_file(root: Path, product: str) -> tuple[str, str]:
    """(path inside the product repo, css) of its theme, or ("", "")."""
    folder = Path(root) / "agent" / "projects" / product
    for rel in CANDIDATES:
        path = folder / rel
        try:
            if path.is_file():
                css = read_theme_css(path.read_text(errors="replace"))
                if css:
                    return rel, css
        except OSError:
            continue
    return "", ""


def theme_inventory(root: Path) -> list[tuple[str, Optional[str]]]:
    return [(p, theme_file(root, p)[0] or None) for p in products(root) if p != DASHBOARD]


_BUILT_IN = ("--color-bg: #000000; --color-card: #000000; --color-ink: #00aaff; "
             "--color-muted: #0081c2; --color-line: #007aa3; --color-accent: #006eff;")


def dashboard_css(root: Path) -> str:
    """The theme new dashboard mocks start on (mock-default-theme.json)."""
    body = _BUILT_IN
    try:
        import json
        name = json.loads((Path(root) / "agent/design/mocks/mock-default-theme.json").read_text())["palette"]
        text = (Path(root) / f"dashboard-ui/src/theme/palettes/{name}.css").read_text()
        blocks = [b for s, b in _blocks(text) if "data-palette" in s]
        body = " ".join(blocks[0].split()) if blocks else body
    except (OSError, ValueError, KeyError):
        pass
    return (f":root {{ {body} }}\nbody {{ font-family: ui-monospace, Menlo, Consolas, monospace; "
            "background: var(--color-bg); color: var(--color-ink); }\n"
            "h1, h2, h3 { text-shadow: 0 0 8px var(--color-line); }")


HOW = {"flag": "--product", "request": "named in the request", "track": "the caller's track",
       "page": "the open page", "default": "no product found"}


def _nice(product: str) -> str:
    if product == DASHBOARD:
        return "reflect dashboard"
    return product if "." in product else product.replace("-", " ").title()


def pick_theme(root: Path, request: str, *, product: Optional[str] = None,
               track: Optional[str] = None, page: Optional[str] = None) -> Theme:
    root = Path(root)
    if product:
        low = product.strip().lower()
        known = {n: p for n, p in _names(root)}
        known.update({p.lower(): p for p in products(root)})
        known["dashboard"] = DASHBOARD
        if low not in known:
            raise UnknownProduct(f"unknown product {product!r}; known: {', '.join(products(root))}")
        chosen, how = known[low], "flag"
    else:
        for how, found in (("request", named_in_request(root, request)),
                           ("track", product_for_track(root, track)),
                           ("page", product_for_page(root, page))):
            if found:
                chosen = found
                break
        else:
            chosen, how = DASHBOARD, "default"
    if chosen != DASHBOARD:
        rel, css = theme_file(root, chosen)
        if css:
            return Theme(chosen, how, f"Theme: {_nice(chosen)} ({HOW[how]})", css,
                         f"agent/projects/{chosen}/{rel}")
        label = (f"Theme: reflect dashboard ({_nice(chosen)}, {HOW[how]}, "
                 "has no theme file)")
    else:
        label = f"Theme: reflect dashboard ({HOW[how]})"
    return Theme(DASHBOARD, how, label, dashboard_css(root), "")
