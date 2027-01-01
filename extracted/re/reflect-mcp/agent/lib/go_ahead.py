# @scry.entry
# id: code.ask-go-ahead-gate~00d84049
# kind: code
# status: active
# weight: 0.85
# tags: ["scope:reflect-worker", "reflect-worker", "topic:voice-asks",
#        "voice-asks", "topic:questions", "questions", "topic:go-ahead",
#        "go-ahead"]
# summary: >
#   The check that stops a voice-ask fork from turning design talk into a
#   build sign-off (bug 739308a4, 2026-12-28: design objections given as
#   an addendum were recorded as "build it" on question 1240 and the build
#   started). It reads the originator's own words in the ask turn that is
#   running; `reflect question answer` refuses a go-ahead answer and
#   `reflect track send` refuses a request when those words hold no go.
#   Also: not_a_go_ahead, design_input_not_a_go, Said not recorded, build
#   sign-off, "I didn't say build a zip yet", originator words, go word,
#   GO_WORD_RE, originator_words, ask fork, addendum.
# rationale: >
#   A prompt rule alone did not stop it: the fork's prompt told it to
#   record the originator's words and the addendum said it belongs to the
#   same request, so requirements read as approval.
# applies: >
#   changing how an ask fork records an answer or sends a directive,
#   reading a "Said, not recorded" refusal, adding a go phrase
# seeded_questions:
#   - "Why was reflect question answer refused with not_a_go_ahead?"
#   - "Why did a voice ask's send fail with design_input_not_a_go?"
#   - "which words count as a go-ahead for a voice ask"
# @scry.entry.end
"""What the originator's own words in a voice ask allow a fork to do.

Only an ask fork is checked (``REFLECT_ASK_ID`` set, no track). The words
are those of the turn that is running: the ask's text, or the addendum's,
with what the Overseer wrote around the quote left out, plus the lines the
page heard them say. A turn that cannot be found, and a turn of the
inbox-reply routing pass (their typed reply), are not checked.
"""
from __future__ import annotations

import json
import os
import re
from pathlib import Path
from typing import Optional

from agent.dashboard import voice_nato

# Words that tell reflect to act. With one of these the request is an
# instruction even when it also asks a check ("does that make sense?
# if so, send it"). voice_tools reads these for the read-back rule.
GO_WORD_RE = re.compile(
    r"\b(?:send (?:it|that|this|them)|go ahead|do it|ship it|"
    r"build it|file it|dispatch (?:it|that)|go for it|make it so|"
    r"kick it off|you can send|please send|send the directive)"
    r"\b",
    re.IGNORECASE)
# What else approves a piece of work.
_MORE_GO_RE = re.compile(
    r"\b(?:(?:build|ship|do|start|run|release|launch|deploy|publish|buy|"
    r"delete|remove) (?:that|this|them|all of (?:it|them))|"
    r"approved?|i approve|accept(?:ed|ing)?|proceed|"
    r"let'?s (?:do|build|ship|send|run|go with)|"
    r"(?:release|start) it|i'?ll take|go with|i (?:prefer|pick|choose)|"
    r"(?:option|number|variation|version) (?:\d+|one|two|three|four|five))"
    r"\b|(?:^|[.!]\s+|\b(?:and|just|please) )(?:build|ship|send) the \w+",
    re.IGNORECASE)
# What asks for work without being a go to something already described.
_REQUEST_RE = re.compile(
    r"\b(?:(?:can|could|would|will) you|can we (?:have|get)|please|"
    r"file (?:a|an|the|this|that)|what (?:i|we) want is|"
    r"(?:i|we) (?:want|need) (?:the )?(?:architect|[\w-]+[ -]worker)|"
    r"(?:tell|ask|have) (?:reflect|architect|them|him|her|it|the track|"
    r"(?:the )?[\w-]+[ -]worker)|send (?:a|an|the|\S+ to)|"
    r"(?:i|we) (?:want|need) (?:you|reflect|it|them) to|put it in|"
    r"let'?s|fix (?:it|that|this)|add (?:it|that|this)|"
    r"make (?:it|that) (?:so|a|an|the))\b",
    re.IGNORECASE)
_NEGATION_RE = re.compile(
    r"(?:\b(?:not|never|no)|n't|\bnot a)\b[^.?!,;]{0,25}$", re.IGNORECASE)
_HEDGE_RE = re.compile(
    r"\?|\b(?:perhaps|maybe|might|probably|i think|what if|could be|"
    r"technically|if possible)\b", re.IGNORECASE)

_QUOTED_WORDS_RE = re.compile(
    r"^\s*the originator (?:says|said|asks|asked|adds|added|answers|"
    r"answered|replies|replied)\s*:\s*[\"“](.*?)[\"”]"
    r"(?=\s*$|\s+[A-Z(\[])",
    re.IGNORECASE | re.DOTALL)
ORIGINATOR_LEAD_RE = re.compile(
    r"^\s*the originator (?:says|said|asks|asked|adds|added|answers|"
    r"answered|replies|replied)\s*:\s*", re.IGNORECASE)
# An answer opens with yes. "affirmative" is yes too (radio procedure,
# q1010); "roger" is not.
YES_RE = re.compile(
    r"^[\s\"'“‘]*(?:(?:roger(?: that)?|received)\b[\s,.]*)?"
    r"(?:yes|yeah|yep|yup|affirmative|affirm)\b", re.IGNORECASE)


def originator_words(text: str) -> tuple[str, bool]:
    """(words, quoted): the originator's own words in an ask's text and
    whether the Overseer quoted them. When the text is 'The originator
    says: "..." <context>', the words are the quoted part; otherwise
    they are the whole text."""
    text = " ".join(str(text or "").split())
    m = _QUOTED_WORDS_RE.match(text)
    if m and m.group(1).strip():
        return m.group(1).strip(), True
    return ORIGINATOR_LEAD_RE.sub("", text, count=1), False


def _found(pattern: re.Pattern, words: str) -> bool:
    """A match of ``pattern`` in ``words`` that no "not" stands before."""
    return any(not _NEGATION_RE.search(words[:m.start()])
               for m in pattern.finditer(words))


def says_go(words: str) -> bool:
    """True when the words approve a piece of work: a go phrase that is
    not negated, or a short "yes" with no hedge and no question."""
    if _found(GO_WORD_RE, words) or _found(_MORE_GO_RE, words):
        return True
    if not YES_RE.search(words) or _HEDGE_RE.search(words):
        return False
    return len(words.split()) <= 8


def names_key(words: str, keys: list[str]) -> bool:
    """True when the words hold one of the option letters, typed or in
    NATO words. A single letter counts typed only in a very short line,
    because "a" is also a word."""
    low = words.lower()
    spoken = set(voice_nato.nato_keys(words))
    short = len(low.split()) <= 4
    for k in (k.lower() for k in keys if k):
        if k in spoken:
            return True
        if (len(k) > 1 or short) and re.search(
                rf"(?<![a-z']){re.escape(k)}(?![a-z'])", low):
            return True
    return False


# --------------------------------------------------------------------
# The turn that is running
# --------------------------------------------------------------------
def jobs_file(root: Path) -> Path:
    return Path(os.environ.get("REFLECT_VOICE_JOBS_FILE")
                or root / "agent" / "runtime" / "state" / "voice-jobs.json")


def current_turn(ask_id: str, root: Path) -> Optional[dict]:
    """The job record of the turn the fork of ``ask_id`` is answering:
    the earliest one still running among the ask and its addenda (a fork
    runs one at a time, in order). None when there is none."""
    try:
        jobs = json.loads(jobs_file(root).read_text())
        running = [j for j in jobs.values()
                   if ask_id in (j.get("job_id"), j.get("parent"))
                   and j.get("status") == "running"]
    except (OSError, ValueError, AttributeError):
        return None
    if not running:
        return None
    return min(running, key=lambda j: j.get("started_at") or "")


def _words_of(job: dict) -> str:
    words, quoted = originator_words(job.get("text") or "")
    if not quoted:
        words = re.split(r"\bContext[:,]", words)[0]
    said = [str(s) for s in job.get("said") or ()]
    return " ".join([words, *said]).strip()


def _checked_turn(ask_id: str, root: Path) -> Optional[dict]:
    job = current_turn(ask_id, root) if ask_id else None
    if job is None or job.get("answer_questions"):
        return None
    return job


# --------------------------------------------------------------------
# The two refusals
# --------------------------------------------------------------------
_WORK_RE = re.compile(
    r"\b(?:build|send|ship|deploy|launch|release|publish|buy|pay|spend|"
    r"delete|remove|migrate|enable|turn (?:it )?on|go ahead|proceed|"
    r"resume|accept|start|design|mock|draft|file|run)\b", re.IGNORECASE)
# A question that asks whether, or which, somebody should do the work.
_ASKS_WORK_RE = re.compile(
    r"^\s*(?:should|shall|may|do you accept)\b.*\b(?:build|send|ship|"
    r"deploy|launch|release|publish|buy|pay|delete|remove|migrate|accept|"
    r"start|run)\b|\bshould (?:i|we|the [\w-]+|[\w-]+-worker|architect|"
    r"reflect) (?:now )?(?:build|send|ship|launch|deploy)\b|\bgo ahead\b",
    re.IGNORECASE)
_HOLD_RE = re.compile(
    r"^\s*(?:do not|don't|not now|not yet|hold|no\b|keep|leave|skip|drop|"
    r"cancel|wait|neither|none)", re.IGNORECASE)

ANSWER_REFUSAL = (
    "Said, not recorded: in this turn the originator's own words hold no "
    "go-ahead, ask for no work and name no option letters. Design comments, objections and new "
    "requirements are design input, not a sign-off to build. Nothing was "
    "recorded and nothing was sent. Pass their words to the track as design "
    "input (`reflect track send <track> \"<their words>\" --kind report "
    "--subject \"Design input, not a go-ahead: <what>\" --summary \"...\"`), "
    "then tell them the question is still open and give them its letters.")

SEND_REFUSAL = (
    "design input is not a go-ahead: in this turn the originator's own "
    "words ask for no work and approve none, so a request (which starts "
    "work) is not sent. Send their words as design input with --kind "
    "report, add them to a directive the track already has with "
    "--addendum, or save a draft (`reflect draft save`) and ask them.")


def answer_refusal(actor: dict, doc: dict, keys: list[str],
                   text: Optional[str], root: Path) -> Optional[str]:
    """Why an ask fork may not record this answer, or None. An answer
    that would start work needs the originator's go or the option's
    letters in the turn being answered."""
    if actor.get("kind") != "ask" or doc.get("need_type"):
        return None
    job = _checked_turn(actor.get("ask_id", ""), root)
    if job is None:
        return None
    labels = {o["key"]: o["label"] for o in doc.get("options") or ()}
    chosen = [labels.get(k, "") for k in keys] or [text or ""]
    if all(_HOLD_RE.search(c) for c in chosen):
        return None
    # A pick between designs or behaviours starts nothing by itself, and
    # design input may be recorded against it.
    if not (_ASKS_WORK_RE.search(doc.get("q") or "")
            or _WORK_RE.search(" ".join(labels.values()))):
        return None
    words = _words_of(job)
    # Letters are unmistakable, so an earlier turn of the ask counts too.
    if (says_go(words) or _found(_REQUEST_RE, words)
            or names_key(words, list(keys or labels))):
        return None
    return ANSWER_REFUSAL


def design_input(job: dict) -> bool:
    """True when a turn is design talk: it follows a rundown or a design,
    or it is hedged, and the originator's words neither approve nor ask
    for work."""
    words = _words_of(job)
    if says_go(words) or _found(_REQUEST_RE, words):
        return False
    _, _, context = (job.get("text") or "").partition("Context")
    design = re.search(r"\b(?:rundown|opinion|design|proposal|proposed|mock|"
                       r"variation|brainstorm)", context, re.IGNORECASE)
    hedged = re.search(r"\b(?:perhaps|maybe|might|what if|could be|"
                       r"technically)\b", words, re.IGNORECASE)
    return bool(design or hedged)


def send_refusal(ask_id: str, root: Path) -> Optional[str]:
    """Why an ask fork may not send a request now, or None."""
    job = _checked_turn(ask_id, root)
    return SEND_REFUSAL if job and design_input(job) else None
