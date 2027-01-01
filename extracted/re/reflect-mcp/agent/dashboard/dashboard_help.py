# @scry.entry
# id: code.dashboard-help-tool~3b16d325
# kind: code
# status: active
# weight: 0.7
# tags:
#   - "topic:voice"
#   - "voice"
#   - "topic:dashboard-help"
#   - "dashboard-help"
#   - "voice-tools"
#   - "scope:dashboard"
#   - "dashboard"
# summary: >
#   Reads the dashboard how-to guide (docs/help/dashboard/, one .md file
#   per section, scry internal.dashboard-help-guide~4a5ef840 on the
#   intro) for the /voice Overseer's dashboard_help tool. The files are
#   joined in name order with each scry marker taken off, and every call
#   returns the whole guide. MAX_CHARS (8,000) caps the joined text; each
#   file's marker holds its own budget_chars, and
#   tests/test_dashboard_help.py enforces both. Also: dashboard_help,
#   help tool, how-to guide, guide budget, section files, 8000
#   characters, Overseer help.
# rationale: >
#   One place reads the guide, so the server tool, the page's fallback
#   route and the tests agree on its path and on what the Overseer gets.
# applies: >
#   changing what dashboard_help returns, moving the guide, adding a
#   section file, changing the guide's size budget
# seeded_questions:
#   - "What does the dashboard_help tool return?"
#   - "Where does dashboard_help read the guide from?"
#   - "dashboard_help guide path MAX_CHARS"
# depends_on: ["internal.dashboard-help-guide~4a5ef840", "design.dashboard-guide-section-files~981aeae1"]
# @scry.entry.end
"""The dashboard how-to guide, for the Overseer's dashboard_help tool.

The guide ships in the package at docs/help/dashboard/, one file per
section, found from this file the way agent/runtime/prompt.py finds
docs/wake-lifecycle.md.  A unit that changes a page edits that page's
file only.
"""
from __future__ import annotations

import re
from pathlib import Path

GUIDE_DIR = Path(__file__).resolve().parent.parent.parent / "docs" / "help" / "dashboard"
# A folder without this file is not the guide.
INTRO = "00-intro.md"
# The joined guide, without the scry markers, may not be longer than this.
MAX_CHARS = 8000

_MARKER_RE = re.compile(r"\A\s*<!-- @scry\.entry.*?@scry\.entry\.end -->\s*", re.DOTALL)

MISSING = ("The dashboard guide is missing from this install. Offer to "
           "ask reflect instead.")


def guide_text(folder: Path = GUIDE_DIR) -> str:
    """The guide as the Overseer gets it: the folder's .md files in name
    order, each without its scry marker, one blank line between them.
    MISSING when there is no intro file or a file cannot be read."""
    if not (folder / INTRO).is_file():
        return MISSING
    try:
        texts = [p.read_text(encoding="utf-8") for p in sorted(folder.glob("*.md"))]
    except OSError:
        return MISSING
    return "\n\n".join(_MARKER_RE.sub("", t, count=1).strip() for t in texts)


def answer(folder: Path = GUIDE_DIR) -> dict:
    """dashboard_help's answer: {guide}. Any argument the Overseer
    passes (an optional topic) is ignored: the whole guide is small
    enough to return every time."""
    return {"guide": guide_text(folder)}


def section_titles(text: str) -> list[str]:
    """The guide's "## " headings, in order."""
    return [m.group(1).strip() for m in re.finditer(r"^## (.+)$", text, re.MULTILINE)]
