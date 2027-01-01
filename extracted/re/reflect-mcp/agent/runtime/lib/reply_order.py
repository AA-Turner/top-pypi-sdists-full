# @scry.entry
# id: code.reply-order~2175fef1
# kind: code
# status: active
# weight: 0.6
# tags: ["topic:dispatch", "dispatch", "topic:inbox-routing", "inbox-routing", "topic:addendum", "addendum", "scope:runtime", "runtime"]
# summary: >
#   Orders the mail of one routing pass so that a reply (in_reply_to) to a message still waiting in the
#   same pass comes after it, whatever their file names. The dispatcher then gives the reply the
#   original's instance, or holds both. Also: originals first, addendum held with original, reply
#   routed ahead, .routing-hold.
# rationale: >
#   A reply to a held message was given to an instance that came free between the two.
# applies: >
#   changing the order or the rules of the dispatcher's inbox routing pass
# seeded_questions:
#   - "Why does a reply wait with its original?"
#   - "originals first routing order"
# implements: ["design.addendum-one-send~6f605947#U1"]
# @scry.entry.end
"""Route a waiting message before the replies that wait beside it."""
from __future__ import annotations

from pathlib import Path
from typing import Iterator, Optional

from agent.runtime.sent_log import strip_md

Item = tuple[Path, dict, str]  # file, frontmatter, body


def originals_first(items: list[Item]) -> Iterator[tuple[Item, Optional[str]]]:
    """Each item, with the file name of the pending message it replies to (or None).

    A message comes after the one its ``in_reply_to`` names, by frontmatter
    id or file stem; otherwise the given order stands.
    """
    by_ref: dict[str, int] = {}
    for i, (path, frontmatter, _body) in enumerate(items):
        by_ref[path.stem] = i
        if frontmatter.get("id"):
            by_ref[str(frontmatter["id"])] = i

    def original_of(i: int) -> Optional[int]:
        ref = items[i][1].get("in_reply_to")
        j = by_ref.get(strip_md(str(ref))) if ref else None
        return None if j == i else j

    done: set[int] = set()
    for start in range(len(items)):
        chain: list[int] = []
        i: Optional[int] = start
        while i is not None and i not in done and i not in chain:
            chain.append(i)
            i = original_of(i)
        for i in reversed(chain):
            done.add(i)
            j = original_of(i)
            yield items[i], items[j][0].name if j is not None else None
