# @scry.entry
# id: code.test-design-tokens~addb2107
# kind: code
# status: active
# weight: 0.85
# tags: ["scope:dashboard", "dashboard", "topic:design-tokens", "design-tokens",
#         "topic:css", "css", "topic:lint", "lint", "reflect-mcp"]
# summary: >
#   Lint test: asserts dashboard CSS has no hard-coded hex colors, rgb()/rgba()
#   values, or px font-sizes outside the :root design-token block. Parses the
#   CSS = "..." constant in reflect_dashboard.py, identifies root block extent,
#   checks non-root CSS. Also: test_design_tokens, css lint, hex color outside
#   root, px fontsize lint, design token regression, reflect_dashboard CSS.
# rationale: >
#   Prevents re-introduction of hard-coded values after the design-token pass
#   (2026-12-08). Without this test, any new CSS rule added without a token
#   reference silently regresses the system.
# applies: >
#   adding CSS rules to reflect_dashboard.py, reviewing design token compliance,
#   running dashboard lint tests
# seeded_questions:
#   - "How to verify no hard-coded colors in dashboard CSS?"
#   - "dashboard CSS token lint test"
#   - "test_design_tokens reflect_dashboard"
# @scry.entry.end

"""
Lint test: dashboard CSS must not use hard-coded hex colors, rgb()/rgba()
values, or px font-sizes outside the :root token block.

Failure means a new CSS rule was added without using the design-token
variables defined in :root (and the dark-mode override block).
"""

import re
import sys
from pathlib import Path

import pytest


DASHBOARD = Path(__file__).resolve().parents[2] / "dashboard" / "app.py"


def _extract_css(src: str) -> str:
    """Return the content of the CSS = \"\"\"...\"\"\" block."""
    m = re.search(r'\bCSS\s*=\s*"""(.*?)"""', src, re.DOTALL)
    if not m:
        m = re.search(r"\bCSS\s*=\s*'''(.*?)'''", src, re.DOTALL)
    assert m, "Could not find CSS = \"\"\"...\"\"\" block in reflect_dashboard.py"
    return m.group(1)


def _non_root_css(css: str) -> str:
    """
    Return the CSS text that follows the :root token definitions.

    We skip the initial :root{...} block AND the
    @media(prefers-color-scheme:dark){:root{...}} override block.
    Both must be fully closed before we start checking for hard-coded values.
    """
    root_end = 0
    brace_depth = 0
    in_root = False
    root_blocks_found = 0
    i = 0

    while i < len(css):
        if not in_root and css[i : i + 5] == ":root":
            in_root = True
        if in_root:
            if css[i] == "{":
                brace_depth += 1
            elif css[i] == "}":
                brace_depth -= 1
                if brace_depth == 0:
                    root_end = i + 1
                    root_blocks_found += 1
                    in_root = False
        i += 1

    assert root_blocks_found >= 1, (
        "No :root block found in CSS — the design-token :root block is missing."
    )
    return css[root_end:]


@pytest.fixture(scope="module")
def non_root() -> str:
    src = DASHBOARD.read_text()
    css = _extract_css(src)
    return _non_root_css(css)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _lines_near(text: str, pos: int, context: int = 1) -> str:
    """Return the line containing pos plus up to `context` lines after."""
    lines = text.splitlines()
    # find line index
    cumlen = 0
    for idx, line in enumerate(lines):
        cumlen += len(line) + 1  # +1 for newline
        if cumlen > pos:
            start = max(0, idx - 1)
            end = min(len(lines), idx + context + 1)
            return "\n".join(lines[start:end])
    return text[pos : pos + 80]


# ---------------------------------------------------------------------------
# Test: no hex color literals outside :root
# ---------------------------------------------------------------------------

def test_no_hex_colors_outside_root(non_root: str) -> None:
    """
    No #RRGGBB / #RGB / #RRGGBBAA color literals outside the :root block.
    All colors must use CSS custom properties (var(--...)).
    """
    # Match #xxx, #xxxxxx, #xxxxxxxx  (3, 6, or 8 hex digits)
    # Exclude CSS ID selectors: a '#' followed by a letter at a word boundary
    # is an ID selector (#some-id), not a color. Colors start with a hex digit.
    matches = list(re.finditer(r"#([0-9a-fA-F]{3,8})(?![0-9a-fA-F])", non_root))
    if not matches:
        return
    details = "\n".join(
        f"  pos {m.start()}: #{m.group(1)!r}  ...{_lines_near(non_root, m.start())!r}"
        for m in matches[:8]
    )
    pytest.fail(
        f"Found {len(matches)} hard-coded hex color(s) outside :root.\n"
        f"Use CSS custom properties (--color-role) instead.\n{details}"
    )


# ---------------------------------------------------------------------------
# Test: no rgb()/rgba() calls outside :root
# ---------------------------------------------------------------------------

def test_no_rgb_outside_root(non_root: str) -> None:
    """
    No rgb() or rgba() color literals outside the :root block.
    All colors must use CSS custom properties (var(--...)).
    """
    matches = list(re.finditer(r"rgba?\s*\(", non_root))
    if not matches:
        return
    details = "\n".join(
        f"  pos {m.start()}: {_lines_near(non_root, m.start())!r}"
        for m in matches[:8]
    )
    pytest.fail(
        f"Found {len(matches)} rgb()/rgba() call(s) outside :root.\n"
        f"Use CSS custom properties (--color-role) instead.\n{details}"
    )


# ---------------------------------------------------------------------------
# Test: no px font-size values outside :root
# ---------------------------------------------------------------------------

def test_no_px_fontsize_outside_root(non_root: str) -> None:
    """
    No hard-coded px font-size values outside the :root block.
    All font sizes must use CSS custom properties (var(--f-*) or var(--t-*)).

    The pattern matches:
      font-size: 14px
      font: 13px/1.5 ...
      font: 600 16px/1 ...
    But NOT:
      font-size: var(--f-sm)   <- token ref, fine
      font-size: max(var(--f-ui),1rem)   <- token ref inside max(), fine
    """
    # Match font(-size)?: NNpx on a single line (no newline crossing).
    # Using [^;\n]* prevents the false positive where font:inherit on one
    # line is matched together with a px value on the next line.
    all_matches = list(
        re.finditer(r"font(?:-size)?:[^;\n]*\d+px", non_root)
    )
    # Filter out any match that is purely inside a var(...) reference —
    # e.g. max(var(--f-ui),1rem) contains no px so there's nothing to skip,
    # but be safe: drop matches whose full text contains "var(--" before the px.
    matches = [m for m in all_matches if "var(--" not in m.group()]
    if not matches:
        return
    details = "\n".join(
        f"  pos {m.start()}: {m.group()[:80]!r}"
        for m in matches[:8]
    )
    pytest.fail(
        f"Found {len(matches)} hard-coded px font-size(s) outside :root.\n"
        f"Use CSS custom properties (--f-* / --t-*) instead.\n{details}"
    )


# ---------------------------------------------------------------------------
# Test: form controls protected from iOS auto-zoom (font-size >= 16px)
# ---------------------------------------------------------------------------

def test_form_controls_min_16px(non_root: str) -> None:
    """
    The CSS must contain a rule that applies max(var(--f-ui),...) or
    font-size:var(--f-ui) to form control elements (input, textarea, select).

    iOS Safari zooms in on tap when the focused element has font-size < 16px.
    The token --f-ui is 16px; using max(var(--f-ui),1rem) is the standard
    guard pattern. Removing or weakening this rule is a regression.
    """
    # Look for a rule that mentions a form control selector AND contains the
    # protective font-size pattern on the same CSS segment.  The CSS is
    # minified, so we find each opening { for a rule that includes input/
    # select/textarea and read up to the matching } to get the declarations.
    css = non_root
    found = False

    # Walk occurrences of input/select/textarea as a selector keyword.
    for m in re.finditer(r"\b(input|select|textarea)\b", css):
        # Find the rule block: scan backward to { start, forward to { end.
        start = m.start()
        # Look for the { that opens the rule containing this selector.
        brace_open = css.find("{", start)
        if brace_open == -1:
            continue
        # Collect the rule body up to the matching }.
        depth = 0
        body_end = brace_open
        for i in range(brace_open, min(brace_open + 1000, len(css))):
            if css[i] == "{":
                depth += 1
            elif css[i] == "}":
                depth -= 1
                if depth == 0:
                    body_end = i
                    break
        rule_body = css[brace_open:body_end]
        # Check the selector text (between last } or start of string and {).
        sel_start = css.rfind("}", 0, brace_open)
        sel_text = css[sel_start + 1 if sel_start >= 0 else 0 : brace_open]
        if not re.search(r"\b(input|select|textarea)\b", sel_text):
            continue
        # This rule targets a form control. Check it has the protective pattern.
        if "max(var(--f-ui)" in rule_body or "font-size:var(--f-ui)" in rule_body:
            found = True
            break

    if not found:
        pytest.fail(
            "No form-control CSS rule found with max(var(--f-ui),...) or "
            "font-size:var(--f-ui). Every input/select/textarea rule must "
            "protect against iOS auto-zoom by using at least max(var(--f-ui),1rem)."
        )


# ---------------------------------------------------------------------------
# Test: doc-reader markup has no duplicate IDs
# ---------------------------------------------------------------------------

def test_doc_reader_no_duplicate_ids() -> None:
    """
    The page renders the doc-reader layout twice (once in .mobile-body,
    once in .d-main).  The fix removes IDs from grip/stage/col/tip elements
    and uses classes only.

    This test simulates that duplication by concatenating two copies of
    _doc_reader_html output and asserts no id= attribute appears twice.
    Regression guard: if any dr-* element regains an id=, the mobile-body
    and d-main copies will share that ID and the JS will bind to the hidden
    copy again.
    """
    import html.parser
    from collections import Counter
    import agent.dashboard.app as _app

    sample_html = _app._doc_reader_html("<p>test paragraph</p>")
    # The page embeds two copies (mobile-body + d-main)
    combined = sample_html + sample_html

    class _IdCollector(html.parser.HTMLParser):
        def __init__(self):
            super().__init__()
            self.ids: list[str] = []

        def handle_starttag(self, tag, attrs):
            for k, v in attrs:
                if k == "id" and v:
                    self.ids.append(v)

    collector = _IdCollector()
    collector.feed(combined)
    counts = Counter(collector.ids)
    dupes = {id_val: n for id_val, n in counts.items() if n > 1}
    if dupes:
        detail = ", ".join(f"{k!r}×{n}" for k, n in list(dupes.items())[:8])
        pytest.fail(
            f"Duplicate id= attributes when page renders two copies of the "
            f"doc-reader layout (mobile-body + d-main): {detail}\n"
            f"Use classes, not IDs, in _doc_reader_html."
        )


# ---------------------------------------------------------------------------
# Test: doc-reader JS uses class-based discovery (no getElementById for dr-)
# ---------------------------------------------------------------------------

def test_doc_reader_js_no_get_element_by_id() -> None:
    """
    _DOC_READER_JS must not call getElementById('dr-...') for any
    doc-reader element.  Those lookups find the hidden mobile-body copy
    instead of the visible d-main copy.  The fix uses querySelectorAll
    with class selectors instead.
    """
    import agent.dashboard.app as _app
    js = _app._DOC_READER_JS
    # None of the dr- element IDs should appear as getElementById arguments
    dr_ids = ("dr-stage", "dr-col", "dr-hl", "dr-hr", "dr-tip")
    for dr_id in dr_ids:
        assert f"getElementById('{dr_id}')" not in js, (
            f"_DOC_READER_JS still uses getElementById('{dr_id}'). "
            f"Use querySelectorAll('.dr-stage') with scoped querySelector calls instead."
        )

    # The fix must use querySelectorAll to find stages
    assert "querySelectorAll('.dr-stage')" in js, (
        "_DOC_READER_JS must use querySelectorAll('.dr-stage') to find stages."
    )


# ---------------------------------------------------------------------------
# Test: _doc_reader_html produces no dr- IDs
# ---------------------------------------------------------------------------

def test_doc_reader_html_no_dr_ids() -> None:
    """
    _doc_reader_html must not emit id='dr-stage', id='dr-col', id='dr-hl',
    id='dr-hr', or id='dr-tip'.  These IDs are what caused the original
    duplicate-ID bug when the page rendered two copies of the layout.
    """
    import agent.dashboard.app as _app
    html_out = _app._doc_reader_html("<p>test</p>")
    dr_ids = ("dr-stage", "dr-col", "dr-hl", "dr-hr", "dr-tip")
    for dr_id in dr_ids:
        assert f'id="{dr_id}"' not in html_out, (
            f"_doc_reader_html emits id=\"{dr_id}\".  Remove the id= attribute; "
            f"use class=\"{dr_id}\" instead so duplicate-ID is impossible."
        )
        assert f"id='{dr_id}'" not in html_out, (
            f"_doc_reader_html emits id='{dr_id}'.  Use class only."
        )


# ---------------------------------------------------------------------------
# Playwright: doc-reader grips positioned inside the VISIBLE stage at 1600px
# ---------------------------------------------------------------------------

@pytest.mark.browser
def test_doc_reader_grips_desktop_1600() -> None:
    """
    Playwright: at 1600px both doc-reader grips are positioned inside the
    visible stage — not stuck at left=NaN or out-of-bounds because the JS
    bound to a hidden zero-width copy.

    Simulates the actual page structure: two copies of the doc-reader layout
    (the first hidden via display:none like .mobile-body on desktop, the
    second visible like .d-main).  The fix uses querySelectorAll('.dr-stage')
    and skips hidden stages (clientWidth == 0), so the visible stage gets
    correct grip positions.
    """
    sync_api = pytest.importorskip("playwright.sync_api")
    import agent.dashboard.app as _app

    stage_html = _app._doc_reader_html("<p>test content</p>")
    # Simulate the dual-layout page: hidden mobile copy + visible desktop copy.
    # The CSS keeps mobile-body hidden; d-main fills the viewport width.
    page_html = (
        "<!doctype html><html><head><meta charset='utf-8'><style>"
        ".mobile-body{display:none}"
        ".d-main{width:100%}"
        ".dr-stage{position:relative;width:100%}"
        ".dr-col{padding-left:var(--dr-l,0px);padding-right:var(--dr-r,0px)}"
        ".dr-edge{position:absolute;top:0;bottom:0;width:14px;margin-left:-7px}"
        ".dr-tip{position:fixed;display:none}"
        "body{margin:0}"
        "</style></head><body>"
        f"<div class='mobile-body'>{stage_html}</div>"
        f"<div class='d-main'>{stage_html}</div>"
        f"{_app._DOC_READER_JS}"
        "</body></html>"
    )
    try:
        with sync_api.sync_playwright() as pw:
            browser = pw.chromium.launch()
            page = browser.new_page(viewport={"width": 1600, "height": 900})
            page.set_content(page_html)
            result = page.evaluate("""() => {
                var stages = Array.from(document.querySelectorAll('.dr-stage'));
                var visible = stages.find(function(s){return s.clientWidth > 0;});
                if (!visible) return {ok: false,
                    error: 'no visible dr-stage at 1600px'};
                var stageW = visible.clientWidth;
                var hl = visible.querySelector('.dr-hl');
                var hr = visible.querySelector('.dr-hr');
                if (!hl) return {ok: false,
                    error: '.dr-hl missing from visible stage'};
                if (!hr) return {ok: false,
                    error: '.dr-hr missing from visible stage'};
                var hlLeft = parseFloat(hl.style.left);
                var hrLeft = parseFloat(hr.style.left);
                if (isNaN(hlLeft)) return {ok: false,
                    error: '.dr-hl style.left not set (JS may have bound to hidden stage)'};
                if (isNaN(hrLeft)) return {ok: false,
                    error: '.dr-hr style.left not set (JS may have bound to hidden stage)'};
                if (hlLeft < 0 || hlLeft >= stageW)
                    return {ok: false,
                        error: 'hl at '+hlLeft+'px outside [0, '+stageW+'px)'};
                if (hrLeft < 0 || hrLeft >= stageW)
                    return {ok: false,
                        error: 'hr at '+hrLeft+'px outside [0, '+stageW+'px)'};
                return {ok: true, stageW: stageW, hlLeft: hlLeft, hrLeft: hrLeft};
            }""")
            assert result["ok"], (
                "Doc reader grips not correctly positioned at 1600px: "
                + result.get("error", "")
            )
            browser.close()
    except sync_api.Error as e:
        pytest.skip(f"playwright browser unavailable: {e}")
