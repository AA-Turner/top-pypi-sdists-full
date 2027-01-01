# @scry.entry
# id: code.voice-ask-register~fbeb4d70
# kind: code
# status: active
# weight: 0.7
# tags: ["scope:dashboard", "dashboard", "topic:voice", "voice", "topic:question-registry", "question-registry", "topic:ask-questions", "ask-questions", "voice-ask"]
# summary: >
#   A voice ask's reply that puts a question to the originator always carries a
#   question registry number. Before the reply is stored, code looks for a closing
#   prose question ("Should I send it?") or a lettered block the registry does not
#   hold. When it finds one, the ask's fork gets one more turn to mint it and
#   rewrite; when the reply still has one, code mints it and appends the block.
#   A read-back the originator asked for is left alone (the caller skips it).
#   A code-minted question that names a mock or draft takes the reply's
#   links, or records that the reply gave none, so it is never dropped.
#   Also: unregistered question, question without minting, voice ask fork question,
#   closing question, ask 6bf709c1, UNREGISTERED QUESTION turn, code mint.
# rationale: >
#   The prompt rule alone did not hold: ask 6bf709c1 ended with an unnumbered
#   yes/no question, which the lint of lettered blocks cannot see.
# applies: changing how a voice ask result is finished, what counts as a question to the originator
# seeded_questions:
#   - "Why did a voice ask reply get a second turn before it was delivered?"
#   - "What makes code mint a question for an ask?"
#   - "voice ask unregistered closing question"
# implements:
#   - "design.question-registry~9b310be9"
# depends_on:
#   - "code.question-lint~edab9e41"
# @scry.entry.end
"""Every question in a voice ask's reply comes from the question registry."""
from __future__ import annotations

import logging
import re
from typing import Awaitable, Callable, Optional

from agent.dashboard import voice_ask_pins as _pins
from agent.lib import question_lint as _lint
from agent.lib import questions as Q

_log = logging.getLogger(__name__)

CONTEXT_CHARS = 600
TURN_HEAD = "[UNREGISTERED QUESTION]"

# A sentence that asks the originator for a decision wherever it stands.
_ASKING = re.compile(
    r"^(?:or\s+)?(?:should\s+(?:i|we)|shall\s+(?:i|we)|do\s+you\s+(?:want|need)"
    r"|would\s+you\s+(?:like|prefer|want)|want\s+me|can\s+i|may\s+i"
    r"|which\b.*\b(?:do\s+you|should\s+i|would\s+you))\b", re.I)
_PERSON = re.compile(r"\b(?:you|your|i|me|we)\b", re.I)
_YES_NO = re.compile(
    r"^(?:should|shall|do|does|did|is|are|can|could|would|will|want|may|have"
    r"|has|am|was|were)\b", re.I)
_QUOTED = re.compile(r"\"[^\"\n]*\"|“[^”\n]*”|`[^`\n]*`")
_LABEL_MD = re.compile(r"^[\s#>*_-]*(?:\*\*[^*\n]{1,40}:\*\*\s*)?[\s*_]*")
_CITED = re.compile(r"\bquestion\s+(\d{1,6})\b", re.I)
_OPTION_LEAD = re.compile(
    r"^\s*(?:[-*+]\s+|\d+[.)]\s+)?(?:\*\*)?[`(]?[a-z]{1,4}[`)]?[).:]?"
    r"(?:\*\*)?\s*[-—:.)]?\s*")


def _entry(n: int, root) -> Optional[dict]:
    try:
        got = Q.show(n, root=root)
    except Exception:  # noqa: BLE001
        return None
    return got["question"] if got.get("found") else None


def _paragraphs(lines: list[str]) -> list[list[str]]:
    out: list[list[str]] = [[]]
    for ln in lines:
        if ln.strip():
            out[-1].append(ln)
        elif out[-1]:
            out.append([])
    return [p for p in out if p]


def _sentences(text: str) -> list[str]:
    """``text`` cut after . ? ! and never inside quotes or inline code."""
    masked = _QUOTED.sub(lambda m: "x" * len(m.group(0)), text)
    out, start = [], 0
    for m in re.finditer(r"[.?!][*_)\]]*(?=\s|$)", masked):
        out.append(text[start:m.end()].strip())
        start = m.end()
    if text[start:].strip():
        out.append(text[start:].strip())
    return out


def _plain(sentence: str) -> str:
    s = _LABEL_MD.sub("", sentence)
    return re.sub(r"[\s*_)\]]+$", "", s).strip()


def _closing(paragraph: list[str], *, last: bool) -> list[str]:
    """The questions to the originator in one closing paragraph."""
    text = " ".join(ln.strip() for ln in paragraph)
    found = [_plain(s) for s in _sentences(text)]
    out = []
    for i, s in enumerate(found):
        if not s.endswith("?"):
            continue
        bare = _QUOTED.sub("x", s)
        if _ASKING.match(bare) or (last and (i == len(found) - 1
                                             or _PERSON.search(bare))):
            out.append(s)
    return out


def _labelled(paragraph: list[str], root) -> bool:
    """True when the paragraph is an open registry question's: it starts
    with the number, or names it beside its letters (any open question
    with no options needs the number alone)."""
    first = paragraph[0]
    m = _lint._NUM_LABEL.match(first)  # noqa: SLF001
    n = int(m.group(1)) if m else _lint._number_of(first)  # noqa: SLF001
    if n is not None:
        v = _entry(n, root)
        if v and v["state"] == "open":
            return True
    text = " ".join(paragraph)
    for m in _CITED.finditer(text):
        v = _entry(int(m.group(1)), root)
        if not v or v["state"] != "open":
            continue
        if not v["keys"] or any(f"`{k}`" in text for k in v["keys"]):
            return True
    return False


def _prose(text: str, root) -> list[dict]:
    lines = _lint._blank_fences((text or "").splitlines())  # noqa: SLF001
    # A lettered block is the lint's to judge; only what follows the last
    # one is read as prose.
    groups = _lint._groups(lines)  # noqa: SLF001
    if groups and _lint.find_blocks(text):
        lines = lines[groups[-1][1] + 1:]
    paras = _paragraphs(lines)
    if not paras:
        return []
    out: list[dict] = []
    for i in range(max(0, len(paras) - 2), len(paras)):
        qs = _closing(paras[i], last=i == len(paras) - 1)
        if not qs or _labelled(paras[i], root):
            continue
        if i and len(paras[i - 1]) == 1 and _lint._NUM_LABEL.match(  # noqa: SLF001
                paras[i - 1][0]) and _labelled(paras[i - 1], root):
            continue
        before = " ".join(ln.strip() for p in paras[max(0, i - 1):i + 1]
                          for ln in p)
        out += [{"kind": "prose", "q": q, "context": before} for q in qs]
    return out


def _from_blocks(text: str, root, *, skip_fences: bool) -> list[dict]:
    res = _lint.lint(text, root=root, skip_fences=skip_fences)
    if not res["violations"]:
        return []
    lines = (text or "").splitlines()
    groups = _lint._groups(lines)  # noqa: SLF001
    out = []
    for v in res["violations"]:
        if v["code"] == "not_open":
            continue      # an answered question shown again asks nothing
        if v["code"] == "keys_differ":
            out.append({"kind": "keys", "n": v["n"], "q": v["question"]})
            continue
        after = [g for g in groups if g[0] >= v["line"]]
        labels = []
        if after:
            for ln in lines[after[0][0]:after[0][1] + 1]:
                if _lint._option_key(ln):  # noqa: SLF001
                    labels.append(_OPTION_LEAD.sub("", ln).strip(" *`"))
        q = _lint._question_text(lines[v["line"] - 1]) or v["question"]  # noqa: SLF001
        out.append({"kind": "block", "q": q, "options": [x for x in labels if x],
                    "context": ""})
    return out


def find_unregistered(raw: str, root=None) -> list[dict]:
    """The questions in a fork's reply that the registry does not hold:
    closing prose questions, lettered blocks in the reply and lettered
    blocks in its PENDING blocks."""
    clean, pins = _pins.extract(raw or "")
    out = _from_blocks(clean, root, skip_fences=True) + _prose(clean, root)
    for p in pins:
        if p["kind"] == "PENDING" and not p["head"].lower().startswith(
                "directive to"):
            out += _from_blocks(f"{p['head']}\n{p['body']}", root,
                                skip_fences=False)
    return out


def turn_message(items: list[dict]) -> str:
    listed = "\n".join(f"- {it['q']}" for it in items)
    return (
        f"{TURN_HEAD}\nYour reply is not delivered yet. It puts to the "
        "originator a question that has no open number in the question "
        f"registry:\n{listed}\n\nEvery such question is minted, a yes or no "
        "one too. Mint it with `reflect question mint` (one sentence ending "
        "in ?, --option for each choice, --rec, --context; --supersedes N "
        "when it replaces open question N), then write your "
        "whole reply again, with the question under the number and the "
        "option letters the registry returns. A PENDING block does not "
        "register a question. If nothing depends on an answer (a passing "
        "check such as \"Or were you just noting it?\", an offer you can "
        "leave unsaid), write the reply again without the question instead "
        "of minting it. Do nothing "
        "else: send no directive and change no state. Write only the reply.")


def _asked_by(ask_id: str, root) -> dict[int, dict]:
    """The open registry questions this ask posed."""
    try:
        rows = Q.list_questions("open", root=root)["questions"]
    except Exception:  # noqa: BLE001
        return {}
    return {v["n"]: v for v in rows
            if (v.get("by") or {}).get("ask_id") == ask_id}


def shown(raw: str, ask_id: str, root=None) -> list[int]:
    """The numbers of this ask's open questions that its reply names."""
    return sorted(n for n in _asked_by(ask_id, root)
                  if re.search(rf"(?<![\w.]){n}(?![\w])", raw or ""))


def _block(n: int, root) -> str:
    return Q.show(n, fmt="block", root=root)["text"].strip()


_URL = re.compile(r"https?://[^\s)\]>\"'`]+")


def _linked(item: dict, raw: str) -> dict:
    """A question naming a mock or draft needs a link. Code must not drop
    the question, so it takes the reply's links, or records that the reply
    gave none."""
    labels = item["options"]
    if not _lint.missing_link(item["q"], item["context"], labels):
        return item
    urls = list(dict.fromkeys(u.rstrip(".,;:") for u in _URL.findall(raw)))
    if urls:
        links = "Links in the reply: " + " ".join(urls[:3])
        return {**item, "context":
                f"{item['context'][-CONTEXT_CHARS:]} {links}"}
    return {**item, "no_link_needed":
            "numbered by code from a voice ask's reply, which gave no link"}


def _mint(items: list[dict], ask_id: str, root, raw: str = "") -> list[str]:
    """Code mints what the fork did not. Returns the registry blocks."""
    blocks = []
    for it in items:
        try:
            if it["kind"] == "keys":
                blocks.append(_block(it["n"], root))
                continue
            q = it["q"]
            options = it.get("options")
            if options is None:
                yes_no = _YES_NO.match(q) and " or " not in q.lower()
                options = ["Yes", "No"] if yes_no else []
            context = (f"{it.get('context') or ''} (Asked by voice ask "
                       f"{ask_id}; code numbered it because the reply did "
                       "not.)").strip()
            item = _linked({"q": q, "options": options,
                            "context": context[-CONTEXT_CHARS:]}, raw)
            (got,) = Q.mint(item,
                            root=root, actor_env={"REFLECT_ASK_ID": ask_id})
            blocks.append(_block(got["n"], root))
        except Exception as exc:  # noqa: BLE001
            _log.error("voice_ask_register: ask %s not minted: %s", ask_id, exc)
    return blocks


def _with_blocks(raw: str, blocks: list[str]) -> str:
    """``raw`` with the registry blocks after its spoken text, before its
    PENDING and RESOLVED fences."""
    if not blocks:
        return raw
    fences = [m.group(0) for m in _pins._BLOCK.finditer(raw)]  # noqa: SLF001
    spoken = _pins._BLOCK.sub("", raw).rstrip()  # noqa: SLF001
    return "\n\n".join([spoken, *dict.fromkeys(blocks), *fences])


async def register(raw: str, *, ask_id: str, root=None,
                   turn: Optional[Callable[[str], Awaitable[str]]] = None) -> str:
    """The reply to store for ``raw``. ``turn`` sends the fork one more
    message and returns its answer."""
    items = find_unregistered(raw, root)
    if not items:
        return raw
    _log.warning("voice_ask_register: ask %s has %d unregistered question(s)",
                 ask_id, len(items))
    before = set(_asked_by(ask_id, root))
    again = ""
    if turn is not None:
        try:
            again = (await turn(turn_message(items)) or "").strip()
        except Exception as exc:  # noqa: BLE001
            _log.warning("voice_ask_register: ask %s turn failed: %s",
                         ask_id, type(exc).__name__)
    new = {n for n in _asked_by(ask_id, root) if n not in before}
    spoken = _pins.extract(again)[0].strip() if again else ""
    # A rewrite is taken when it is a whole reply, not a note about one.
    if spoken and len(spoken) * 2 >= len(_pins.extract(raw)[0]):
        if not _pins._BLOCK.search(again):  # noqa: SLF001
            kept = [m.group(0) for m in _pins._BLOCK.finditer(raw)  # noqa: SLF001
                    if re.search(r"(?:PENDING:\s*directive to|RESOLVED:)",
                                 m.group(0), re.I)]
            again = "\n\n".join([again, *kept])
        raw = again
    unshown = sorted(n for n in new if n not in shown(raw, ask_id, root))
    if unshown:
        return _with_blocks(raw, [_block(n, root) for n in unshown])
    return _with_blocks(raw, _mint(find_unregistered(raw, root), ask_id, root,
                                   raw))
