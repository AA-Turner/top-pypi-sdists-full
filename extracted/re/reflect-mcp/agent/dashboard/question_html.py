# <!-- @scry.entry
# id: code.question-context-html~8aed7bf5
# kind: code
# status: active
# weight: 0.55
# tags: ["topic:dashboard", "dashboard", "topic:question-registry",
#        "question-registry", "topic:markdown", "markdown", "scope:reflect-mcp"]
# summary: >
#   context_html(context, render_md): the HTML a question card draws for a
#   question's context, made by the dashboard's Markdown renderer
#   (app.render_md_enriched: Markdown links, bare https URLs as links, the
#   Files mentioned tile). Every endpoint that returns a question for a
#   card fills `context_html` through it: the Questions API and inbox
#   message cards (api/questions._block) and the Asks page's rows
#   (voice_asks_index). Remembers each result for TTL_S because the Asks
#   page asks every 2 seconds. Also: question context links not clickable,
#   context_html, render question context as Markdown, autolink.
# rationale: >
#   One place renders the context, so a card never gets plain text from
#   one endpoint and links from another.
# applies: >
#   adding an endpoint that returns questions for a card, changing how a
#   question's context is rendered
# seeded_questions:
#   - "Where is a question's context rendered to HTML?"
#   - "Why are links in a question card not clickable?"
#   - "context_html helper"
# @scry.entry.end -->
"""The rendered context of a registry question, for every question card."""
from __future__ import annotations

import time
from typing import Callable

#: A link to a file or scry ID made after the question is drawn shows up
#: after this long at the latest.
TTL_S = 60.0
_MAX = 4000
_memo: dict[tuple[Callable[[str], str], str], tuple[float, str]] = {}


def context_html(context: str, render_md: Callable[[str], str]) -> str:
    """``context`` as the card's HTML; "" for an empty one."""
    if not context:
        return ""
    key, now = (render_md, context), time.monotonic()
    hit = _memo.get(key)
    if hit and now - hit[0] < TTL_S:
        return hit[1]
    html = render_md(context)
    if len(_memo) >= _MAX:
        _memo.clear()
    _memo[key] = (now, html)
    return html
