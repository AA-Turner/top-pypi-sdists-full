# @scry.entry
# id: code.tour-text~312e1d3a
# kind: code
# status: active
# weight: 0.6
# tags: ["topic:tour-mode", "tour-mode", "topic:redaction", "redaction", "topic:focus-plan", "focus-plan", "scope:runtime", "runtime"]
# summary: >
#   The checks a wake's focus and plan pass before /tour shows them: the
#   secret redactor and key shapes, email address, URL, phone number, an
#   amount of money, private places, private repo names and held_words
#   from tour.yaml. A text that fails one is held whole and airs empty.
#   Also the line that tells a public track's wake its text is on screen.
#   Also: tour_text, held_by, screen, writer_line, focus, plan, U10.
# rationale: >
#   Focus and plan are the model's own words about its task, which can
#   quote the originator or describe a defect.
# applies: >
#   asking why a focus or plan did not show on /tour, adding a check,
#   holding a word back from the tour, changing the writer's line
# seeded_questions:
#   - "Why did my focus not show on /tour?"
#   - "What holds a tour focus or plan back?"
#   - "tour held_words writer's line"
# depends_on:
#   - "design.tour-mode-stream~125687f0"
# @scry.entry.end
"""What a wake's focus and plan must pass to be shown on /tour.

The boundary is that only public tracks air and that the wake is told its
text is on screen (``writer_line``). These checks are the backstop: a text
that fails any of them is held whole, never cut around the match, and
airs as an empty one so that an older line is not left as current
(design.tour-mode-stream~125687f0, "Focus and plan on /tour").
"""
from __future__ import annotations

import os
import re
from pathlib import Path

from agent.lib import secret_redact
from agent.lib.tour_marks import Marks

FOCUS_CHARS = 160
PLAN_LINES = 8
PLAN_CHARS = 600

KEY_SHAPES = re.compile(
    r"-----BEGIN [A-Z ]*PRIVATE KEY-----|\bsk-[A-Za-z0-9_-]{20,}|\bgh[pousr]_[A-Za-z0-9]{30,}"
    r"|\bAKIA[0-9A-Z]{16}\b|\bAIza[0-9A-Za-z_-]{30,}|\bxox[abpr]-[A-Za-z0-9-]{20,}"
    r"|\b(sk|rk|whsec)_(live|test)_[A-Za-z0-9]{16,}|\bBearer [A-Za-z0-9._-]{30,}"
)
_EMAIL = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)*\.[A-Za-z]{2,}")
_URL = re.compile(
    r"\b[a-z][a-z0-9+.-]*://|\bwww\.[\w-]"
    r"|\b[\w-]+(?:\.[\w-]+)*\.(?:com|net|org|io|ai|co|app|dev|site|chat|observer|blog)\b(?![\w-])",
    re.I)
_PHONE = re.compile(
    r"(?<![\w.-])(?:\+\d{1,3}[\s.-]?)?(?:\(\d{3}\)\s?|\d{3}[\s.-])\d{3}[\s.-]\d{4}(?![\w-])"
    r"|(?<![\w.])\+\d[\d\s.-]{7,16}\d(?![\w-])"
    r"|(?<![\w.-])(?:\d{3}-\d{4}|\d{10,11})(?![\w-]|\.\d)")
_MONEY = re.compile(
    r"[$\u20ac\u00a3\u00a5\u20b9]\s?\d|\d\s?[\u20ac\u00a3\u00a5\u20b9]"
    r"|\b(?:USD|EUR|GBP|CAD|AUD)\s?\d"
    r"|\d\s?(?:[km]\s?)?(?:USD|EUR|GBP|CAD|AUD|dollars?|bucks|euros?|pounds?|cents?)\b", re.I)
# A path under the home folder, or an absolute one. An absolute path on a
# box starts with one of the filesystem's top folders; "/tour" and
# "/api/v1/tour/air" are pages and routes, not paths.
_PATH = re.compile(
    r"(?<![\w.~-])~[\w.-]*/"
    r"|(?<![\w.~-])/(?:bin|boot|dev|etc|home|lib|lib64|media|mnt|opt|proc|root|run|sbin|snap|srv"
    r"|sys|tmp|usr|var|workspace|Users|Volumes|Library|Applications|private)(?![\w-])")
_WORDS = re.compile(r"[\w./~-]+")


def _as_words(phrase: str, text: str) -> bool:
    """``phrase`` in ``text`` as whole words, however they are joined."""
    parts = [re.escape(p) for p in re.split(r"[\s_-]+", phrase.strip()) if p]
    if not parts:
        return False
    return bool(re.search(rf"(?<!\w){r'[\s_-]+'.join(parts)}(?!\w)", text, re.I))


def private_names(marks: Marks) -> set[str]:
    """The names of the private repos and of the built-in private places."""
    return {os.path.basename(p.rstrip("/")) for p in (*marks.private_repos, *marks.private.paths)
            if p.rstrip("/")}


def held_by(text: str, marks: Marks, secrets: Path | None = None) -> str | None:
    """The check that holds ``text`` back, or None when it may air."""
    if secret_redact.redact(text, secrets)[1]:
        return "a saved secret"
    for name, pattern in (("a key", KEY_SHAPES), ("an email address", _EMAIL), ("a URL", _URL),
                          ("a phone number", _PHONE), ("an amount of money", _MONEY),
                          ("a path", _PATH)):
        if pattern.search(text):
            return name
    if (marks.private.text_mentions_private(text) or marks.mentions_data(text)
            or any(("/" in w or w.startswith(".")) and marks.private.path_is_private(w)
                   for w in _WORDS.findall(text) if len(w) < 1000)):
        return "a private place"
    if any(_as_words(name, text) for name in private_names(marks)):
        return "a private repo's name"
    if any(_as_words(word, text) for word in marks.held_words):
        return "a held word"
    return None


def screen(kind: str, text: str, marks: Marks, secrets: Path | None = None) -> tuple[str, bool]:
    """(what airs, whether it was cut) for a ``focus`` or ``plan`` text.

    The checks read the whole text before it is cut. A held text airs as
    an empty one.
    """
    text = text.strip()
    if held_by(text, marks, secrets):
        return "", False
    if kind == "focus":
        whole = " ".join(text.split())
        short = whole[:FOCUS_CHARS]
    else:
        whole = text
        short = "\n".join(text.split("\n")[:PLAN_LINES])[:PLAN_CHARS]
    return short, short != whole


WRITER_LINE = """
## Your focus and plan are on screen

Tour mode is on and this track is public: the text of your `set_focus`
and `set_plan` calls is shown on the /tour page, which may later be
streamed. Name the change you are making, not who asked for it. No names
of people or customers, no amounts of money, and no security hole that is
not yet fixed and deployed.
"""


def writer_line(project_root: Path, track: str) -> str:
    """The wake prompt's line, only when the exporter is on and the track
    is public. A config that cannot be read publishes nothing, so no line."""
    try:
        marks = Marks.load(project_root)
    except Exception:  # noqa: BLE001 — a bad config must not stop a wake
        return ""
    if marks is None or not marks.enabled or track not in marks.public_tracks:
        return ""
    return WRITER_LINE
