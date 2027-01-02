"""Labels a library's rules give its documents (a category, for instance), worked out from where a document comes from
and from the words of its address and title. No model is involved: the same rules always give the same label.

    facets:
      - name: category
        rules:                                  # the first rule that fits decides
          - {value: By-laws, sources: [nma_bye_laws]}
          - {value: Acts and rules, words: [act, rules, "*notification*"]}

A label chosen by hand (attributes.labels_by_hand) wins over the rules and stays when the document is read again.
"""
from __future__ import annotations

import re
import unicodedata
from functools import lru_cache
from typing import Any, Dict, List, Mapping, Optional, Sequence
from urllib.parse import unquote, urlsplit

BY_HAND = "labels_by_hand"


def _plain(text: str) -> str:
    """Lowercase words with single spaces around each; letters keep their vowel signs (Hindi, Kannada)."""
    out = "".join(ch if ch == "*" or unicodedata.category(ch)[0] in "LNM" else " "
                  for ch in unicodedata.normalize("NFC", text or "").lower())
    return f" {' '.join(out.split())} "


@lru_cache(maxsize=2048)
def _pattern(words: str) -> Optional["re.Pattern[str]"]:
    """Whole words in this order; * stands for any letters ("notif*" also finds "notification")."""
    plain = _plain(words).strip()
    if not plain.replace("*", "").strip():
        return None
    return re.compile(" " + re.escape(plain).replace(r"\*", "[^ ]*").replace(r"\ ", " ") + " ")


def text_of(url: str, title: str) -> str:
    """What the rules read: the title, and the address without its host (an uploaded file: its name only, the folders
    hold the library's own name). The two are never run together into one phrase."""
    parts = urlsplit(url or "")
    where = parts.path.rsplit("/", 1)[-1] if parts.scheme == "s3" else f"{parts.path} {parts.query}"
    return f"{_plain(unquote(where).replace('*', ' '))}|{_plain((title or '').replace('*', ' '))}"


def fits(rule: Any, source_id: str, text: str) -> bool:
    """Both must hold where both are given: one of the sources, and one of the words."""
    if not rule.sources and not rule.words:
        return False
    if rule.sources and source_id not in rule.sources:
        return False
    return not rule.words or any(p.search(text) for p in map(_pattern, rule.words) if p)


def rule_labels(facets: Sequence[Any], *, source_id: str, url: str, title: str,
                by_hand: Optional[Mapping[str, str]] = None) -> Dict[str, List[str]]:
    """facet name -> its label ([] when nothing fits), for every facet that has rules."""
    text = text_of(url, title)
    out: Dict[str, List[str]] = {}
    for f in facets:
        if not f.rules:
            continue
        chosen = (by_hand or {}).get(f.name)          # a label the library no longer has is not kept
        value = chosen if chosen in f.values else next((r.value for r in f.rules if fits(r, source_id, text)), "")
        out[f.name] = [value] if value else []
    return out


def with_labels(current: Mapping[str, List[str]], labels: Mapping[str, List[str]]) -> Dict[str, List[str]]:
    """The document's facets with these labels; an empty label takes the facet away."""
    out = {k: list(v) for k, v in current.items() if k not in labels}
    out.update({k: list(v) for k, v in labels.items() if v})
    return out
