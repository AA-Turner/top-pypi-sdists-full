# <!-- @scry.entry
# id: code.voice-send-guard~c3a52d0e
# kind: code
# status: active
# weight: 0.7
# tags: ["topic:voice", "voice", "topic:overseer", "overseer", "topic:ask",
#        "scope:dashboard", "dashboard", "send-guard", "not-for-reflect",
#        "introduction", "complaint"]
# summary: >
#   Keeps the /voice Overseer from sending to reflect a line the
#   originator did not mean for reflect. The page's turn log hook
#   remembers the originator's latest spoken line per call. When
#   ask_reflect or add_to_reflect_ask is called, the guard finds that
#   line (waiting up to a second for a line that matches the text being
#   sent) and classifies it: an introduction to something not yet said
#   ("I have a thought ..."), a line addressed to the Overseer about the
#   call ("I was hoping you'd give me the opportunity to test the bug"),
#   or a remark or insult about the Overseer ("you're making this a
#   terrible demo") sends nothing and tells the Overseer to answer on the
#   call. Since 2026-12-23 (ask 037008f7, call
#   conv_6101magwb5krejtb52rwy4gbt7jf) a complaint or frustration aimed
#   at the Overseer ("You haven't been marking them read ... are you
#   kidding me?"), even one that names something to change, sends nothing
#   unless the line says outright to file, send, tell or ask reflect; the
#   Overseer answers and offers to file. A real request after an
#   introduction is sent, and a line the guard cannot find lets the call
#   through (fail open). Since 2026-12-26 (ask 12fefb9a) a refusal tells
#   the originator they can override ("say"), the refused line stays held,
#   and "override", "send it anyway", or a yes to "want me to send it
#   anyway?" sends it. Every judged send is one row in
#   agent/runtime/state/voice-send-guard-log.jsonl (voice_ask_share reads
#   it). Born from originator bug 2026-12-22 (ask ce29f7b8, call
#   conv_8301mae7x7prepfsmgg7gz4npd08). Also: send guard, not for reflect,
#   introduction filed as ask, remark to the Overseer filed as ask,
#   complaint filed as ask, answer on the call, voice_send_guard,
#   override the send guard, send it anyway, held line, override_sent,
#   I have a thought, terrible demo.
# rationale: >
#   A prompt rule alone has not held the Overseer model
#   (lesson.overseer-acts-instead-of-asking-put-the-question-in-the-tool).
#   The tool layer can read what the originator really said, so it can
#   refuse the send the model should not make.
# applies: >
#   changing which lines the Overseer sends to reflect, debugging an ask
#   made from a remark or an introduction, adding a pattern for a line the
#   Overseer should answer itself
# seeded_questions:
#   - "Why did the Overseer file 'I have a thought' as an ask?"
#   - "Why did my complaint to the Overseer become an addendum?"
#   - "voice send guard introduction complaint remark"
#   - "How does the originator override a send guard refusal?"
# @scry.entry.end -->
"""The guard on what the Overseer sends to reflect.

One small map in memory: the originator's latest spoken line per call
(the provider's conversation id). It is lost on a restart, which fails
open: a send is let through when the guard has nothing to go on.
"""
from __future__ import annotations

import os
import re
import threading
import time
from typing import Optional

from agent.dashboard import voice_fold_guard as _fold_guard

WAIT_SECONDS = 1.0
# While a refused line is held, the wait for the originator's next line.
# The page posts the turn log every 3 s, so "Override." can arrive after
# the tool call it caused.
HELD_WAIT_SECONDS = 4.0
HOLD_SECONDS = 300
_POLL_SECONDS = 0.1
_OVERLAP = 0.6
_MAX_INTRO_REST_WORDS = 12
_MAX_COMPLAINT_WORDS = 14

INTRO = "intro"
TO_OVERSEER = "to_overseer"
REMARK = "remark"
COMPLAINT = "complaint"
REPEAT = "say_again"
ACK = "acknowledgement"

# What the Overseer says so the originator knows a line was held and can
# be overridden: who held it, where it was going and why (question 1011,
# 2026-12-26). INTRO has none: nothing has been said yet.
SAY = {
    TO_OVERSEER: ("That sounded like it was for me, so I kept it on the call "
                  "instead of sending it to reflect. Say override if you want "
                  "reflect to have it."),
    REMARK: ("I took that as a comment, so I didn't pass it to reflect. Say "
             "override and I will."),
    COMPLAINT: ("Fair point. I didn't send that to reflect, since it sounded "
                "like it was about me. Want me to send it anyway? Just say "
                "override."),
}
_AFTER_SAY = (
    " End your reply by saying the sentence in \"say\", word for word. If "
    "the originator then says override or send it anyway, call this same "
    "tool again with the same text.")

REFUSALS = {
    INTRO: (
        "The originator has only said that something is coming; the "
        "thing itself is not said yet, so it was not sent. Say one "
        "short line such as \"Go ahead.\" and call no tool. Send it when "
        "they say it."),
    TO_OVERSEER: (
        "That line was said to you, about this call. It is not a "
        "request for reflect, so it was not sent. Answer it yourself "
        "in one or two short sentences and do what they ask on this "
        "call. If they want to try something out on this call, set it "
        "up, for example: \"Sure. Say something that belongs to an open "
        "ask and I'll ask you addendum, new ask, or no.\" Call no tool."),
    REMARK: (
        "That line was a remark about you, with nothing for reflect to "
        "do, so it was not sent. Answer it yourself in one short, "
        "plain sentence, without defending yourself, and call no tool. "
        "If they go on to say what to change, send that when they say "
        "it."),
    COMPLAINT: (
        "That line was a complaint about you, or frustration with how "
        "you behaved on this call, and the originator did not say to "
        "file, send or tell reflect, so it was not sent. Answer it "
        "yourself on the call: own the mistake in one short sentence, "
        "do what you can do yourself with your own tools (for example "
        "mark the asks read), and say plainly if you cannot. Call no "
        "tool now."),
    REPEAT: (
        "\"Say again\" asks you to repeat your last reply. Say it again "
        "word for word. It was not sent to reflect and it is not a yes or "
        "a no. Call no tool."),
    ACK: (
        "That line only acknowledges that they heard you. It is not a "
        "yes, not a request and not a confirmation, so it was not sent. "
        "Call no tool. If you are waiting for a yes or a no, ask "
        "\"Affirmative or negative?\""),
}
for _kind in SAY:
    REFUSALS[_kind] += _AFTER_SAY

# Radio procedure (q1010): "say again" asks for a repeat; "roger" and
# "received" only say the originator heard, never yes.
_SAY_AGAIN = re.compile(
    r"^(?:(?:overseer|sorry|can you|could you|please) )*say (?:that |it )?"
    r"again(?: (?:please|overseer|your last))*$")
_BARE_ACK = re.compile(
    r"^(?:(?:roger(?: that)?|received|copy that)(?: |$))+$")

_FILLER = {"okay", "ok", "so", "um", "uh", "well", "alright", "oh", "hey",
           "yeah", "and", "but", "now", "hmm", "like", "actually", "right"}
_ACTION = {
    "file", "send", "add", "make", "fix", "change", "build", "create",
    "write", "tell", "ask", "have", "route", "open", "show", "check",
    "look", "find", "update", "remove", "delete", "run", "set", "stop",
    "start", "put", "get", "give", "let", "list", "read", "move",
    "rename", "use", "try", "test", "draft", "summarize", "research",
    "investigate", "figure", "explain", "design", "ship", "release",
    "deploy", "cancel", "schedule", "remind", "save", "post", "drop",
    "turn", "go", "take", "do", "can", "could", "should", "please",
    "what", "why", "when", "where", "which", "is", "are", "does", "did",
    "will", "would", "also", "plus", "then",
}

_INTRO_HEAD = re.compile(
    r"^(?:(?:i have|i've got|i got|i just had|i had|i've had|i was thinking"
    r"|i am thinking|i'm thinking|i've been thinking|i want to say|i wanna say"
    r"|i want to tell you|let me tell you|can i tell you|i'm going to say"
    r"|i am going to say|here's|here is|there's|there is|got) "
    r"(?:a |an |one |another |some |the |my |what |something )?"
    r"(?:thought|thoughts|idea|ideas|suggestion|request|question|questions"
    r"|thing|point|feature|bug|follow ?up|comment|concern|proposal|plan"
    r"|something|problem|issue|what i'm thinking|what i am thinking"
    r"|what i want|about))"
    r"(?P<rest>.*)$")
_BARE_INTRO = re.compile(
    r"^(?:one more thing|another thing|one more|one sec|one second|hold on"
    r"|hang on|wait|hold up|give me a (?:sec|second|moment|minute)"
    r"|just a (?:sec|second|moment|minute)|let me think|let me think about it"
    r"|i have something|i have something to say|i have something for reflect"
    r"|i have one more thing|i have another thing|i've got something"
    r"|i want to say something|i wanna say something|can i say something"
    r"|can i ask you something|i have a question for you"
    r"|i have a question for reflect|i have a question)"
    r"(?: for reflect| to reflect| for you| about that)?$")
_REST_LEAD = re.compile(
    r"^(?:for (?:reflect|you|the overseer)|about|on|regarding|that|to|here"
    r"|real quick|quick|too|also|how|on how|and)\b")

_TO_OVERSEER = re.compile(
    r"\b(?:i was hoping you(?:'d| would| could)?|i wish you|i wanted you to"
    r"|i expected you to|i'd hoped you|i had hoped you"
    r"|(?:give|gave) me (?:the|a) (?:opportunity|chance|moment|sec|second)"
    r"|(?:stop|quit) (?:sending|handing|adding|filing)"
    r"|(?:don't|do not|dont) (?:send|hand|add|file) (?:that|it|this|anything))"
    r"\b")
_HEARING = re.compile(
    r"^(?:\w+ ){0,2}(?:can you hear me|do you hear me|are you (?:still )?"
    r"(?:there|listening)|hello are you there)(?: \w+){0,2}$")
_LET_ME = re.compile(
    r"^let me (?:test|try|see|check|do|say|think|finish|talk|hear|demo)\b")
_MYSELF = re.compile(
    r"^(?:i|we) (?:want to|wanna|would like to|'d like to|can|could|will|"
    r"'ll|should|am going to|'m going to) (?:test|try|do|run|check|demo|"
    r"show)\b.*\b(?:myself|ourselves|here|now|live|on this call|on the "
    r"call|with you|together)$")

_NEG = {
    "terrible", "awful", "annoying", "useless", "stupid", "dumb", "idiot",
    "jerk", "bitch", "asshole", "sucks", "suck", "trash", "garbage",
    "horrible", "worst", "hopeless", "ridiculous", "pathetic", "shit",
    "shitty", "crap", "crappy", "fucking", "fuck", "damn", "ugh", "wtf",
    "bad", "broken", "useless", "lame", "clown", "moron", "incompetent",
}
_ADDRESSED = {"you", "your", "you're", "youre", "you've", "demo"}
_STOP = {
    "oh", "man", "no", "this", "that", "it", "it's", "is", "was", "a", "an",
    "the", "so", "too", "really", "such", "very", "just", "making", "being",
    "getting", "acting", "sounding", "looking", "going", "are", "were",
    "be", "my", "me", "i", "i'm", "god", "gosh", "dude", "dang", "all",
    "of", "to", "at", "in", "and", "but", "right", "now", "again",
}
_MAX_LEFTOVER = 2

# The originator saying outright that the line is for reflect. A line with
# one of these is a request to send, whatever else it says.
_EXPLICIT = re.compile(
    r"\b(?:file|send|tell|ask|have|get|hand|route|forward|log|open|raise"
    r"|report|check|investigate|research|look into|look up|find out|cancel"
    r"|create|make|write|draft|build|add|put|queue|schedule|remind)\b"
    r"(?: \w+){0,3} \b(?:a bug|an? ask|a directive|a request|a ticket"
    r"|a followup|a follow up|it|that|this|them|reflect|the (?:architect"
    r"|overseer|track|worker|originator)|architect|reflect worker"
    r"|reflect-worker|to reflect|with reflect|the commitment|a commitment"
    r"|an? (?:issue|task|note|reminder|fix))\b")
_EXPLICIT_VERBS = re.compile(
    r"\b(?:file (?:a|an|that|this|it|the)|send (?:a|an|that|this|it|the) "
    r"(?:to|bug|ask|directive|request)|tell (?:reflect|it|them|the "
    r"(?:architect|worker|track))|ask (?:reflect|the (?:architect|worker"
    r"|track)|architect)|have reflect|hand (?:it|that|this) (?:to|off)"
    r"|(?:log|open|raise|make|create|write) (?:a|an) (?:bug|ask|directive"
    r"|ticket|request)|cancel (?:the|that|this|it)|go ahead and (?:file"
    r"|send)|add (?:that|this|it) to (?:the|this|that) ask)\b")
_NEGATED_SEND = re.compile(
    r"\b(?:don't|do not|dont|didn't|did not|stop|quit|never|why (?:are|did"
    r"|do|didn't) you|why would you) (?:send|file|hand|add|"
    r"create|make|tell|ask)\w*\b")
# A line about how the Overseer behaved: addressed to it, with a negative.
_BEHAVIOR = re.compile(
    r"\b(?:when you (?:say|said)|you(?:'re| are| were| have| haven't| hasn't| didn't| did not"
    r"| don't| do not| never| always| keep| kept| still| just| even| only"
    r"| didn't| aren't| weren't| can't| won't| should| shouldn't| should have"
    r"| shouldn't have| missed| forgot)|you'?ve|your|why (?:are|did|do"
    r"|didn't|aren't|won't) you|that wasn't (?:for|an? )|i didn't (?:ask"
    r"|want|say|tell)|i never (?:asked|said|told)|not what i (?:said"
    r"|asked|wanted)|stop (?:doing|sending|handing|filing|adding)"
    r"|(?:don't|do not|dont) (?:send|hand|file|add)\w*)\b")
_FRUSTRATION = re.compile(
    r"(?:n't|\bnot\b|\bnever\b|\bno\b|kidding|seriously|come on|oh my god"
    r"|oh no|jesus|god damn|goddamn|too (?:often|much|many|early|fast)"
    r"|way (?:too|over)|again|still|wrong|mistake|broken|useless|stupid"
    r"|dumb|idiot|terrible|awful|annoying|ridiculous|unbelievable|enough"
    r"|forgot|missed|ignored|\bshould\b|wait for me|why (?:are|did|do|didn't|would) you)")
_ACTIONABLE = re.compile(
    r"\b(?:should|shouldn't|could|need|needs|want|wants|please|when you|"
    r"if you|fix|change|make it|can you|why|how|because|so that|instead|"
    r"next time|from now on|whenever|file|add|send|tell reflect)\b")
_EXCLAIM = re.compile(
    r"^(?:oh )?(?:man|damn|dude|ugh|jeez|geez|seriously|come on"
    r"|are you kidding|you're kidding|unbelievable|oh my god|oh no"
    r"|oh boy)$")

# A whole line that tells the guard to send what it just refused.
_OVERRIDE_ACT = (
    r"(?:override(?: (?:it|that|this|the (?:refusal|guard|block)))?"
    r"|(?:send|file) (?:(?:it|that|this) )?anyway"
    r"|(?:send|file) (?:it|that|this))")
_OVERRIDE = re.compile(
    r"^(?:(?:affirmative|affirm|negative|roger that|roger|received|yes|yeah|yep|yup|no|please|just|sure|okay|ok|i said|go ahead and"
    r"|go ahead|can you|could you) )*" + _OVERRIDE_ACT +
    r"(?: (?:(?:and )?" + _OVERRIDE_ACT + r"|please|now|anyway"
    r"|to reflect))*$")
_ASKED_ANYWAY = re.compile(r"\banyway\b[^.!?]*\?", re.I)

_lock = threading.Lock()
_lines: dict[str, dict] = {}
_agent_lines: dict[str, str] = {}
_held: dict[str, dict] = {}
_seq = 0


def words(text: str) -> str:
    return " ".join(re.sub(r"[^\w' ]+", " ", str(text or "").lower()
                           .replace("’", "'")).split())


def _strip_filler(text: str) -> str:
    parts = text.split(" ")
    while parts and parts[0] in _FILLER:
        parts = parts[1:]
    return " ".join(parts)


def _imperative(rest: str) -> bool:
    parts = [p for p in rest.split(" ") if p]
    while parts and (parts[0] in _FILLER or parts[0] in
                     ("for", "reflect", "you", "the", "overseer", "about",
                      "to", "that")):
        parts = parts[1:]
    return bool(parts) and parts[0] in _ACTION


def explicit_send(text: str) -> bool:
    """Does the originator say outright to file, send or tell reflect?
    "Don't send that" and "why are you sending that" do not."""
    t = _NEGATED_SEND.sub(" ", text)
    return bool(_EXPLICIT_VERBS.search(t) or _EXPLICIT.search(t))


def _complaint(text: str) -> bool:
    """Frustration or feedback about the Overseer's own behaviour, with no
    explicit word to send it. A complaint that says what to change is
    still a complaint: it is answered, and the Overseer offers to file."""
    if explicit_send(text):
        return False
    return bool(_BEHAVIOR.search(text) and _FRUSTRATION.search(text))


def classify(line: str) -> Optional[str]:
    """What the originator's line is, when it is not for reflect: "intro",
    "to_overseer" or "remark"; None when it is, or when unsure. Lines are
    judged whole: a real request that follows an introduction in the same
    line ("I have a thought, file a bug that X") is None."""
    raw = str(line or "").strip()
    text = _strip_filler(words(raw))
    if not text:
        return None
    if _SAY_AGAIN.match(text):
        return REPEAT
    if _BARE_ACK.match(text):
        return ACK
    count = len(text.split(" "))
    lead = re.sub(r"^(?:(?:okay|ok|so|um|uh|well|alright|oh|hey|yeah|hmm)\b"
                  r"[\s,.!?-]*)+", "", raw, flags=re.I)
    sentences = [s for s in re.split(r"[.?!]+\s+", lead.strip()) if s.strip()]
    if _BARE_INTRO.match(text):
        return INTRO
    m = _INTRO_HEAD.match(text)
    if m and len(sentences) <= 1:
        rest = m.group("rest").strip()
        parts = rest.split(" ")
        if (len(parts) <= _MAX_INTRO_REST_WORDS and
                not _imperative(_REST_LEAD.sub("", rest).strip())):
            # "for reflect: file a bug ..." has its request after the lead
            return INTRO
    if _HEARING.match(text):
        return TO_OVERSEER

    if _TO_OVERSEER.search(text) or _LET_ME.match(text) or _MYSELF.match(text):
        if count <= 20 and not _ACTIONABLE.search(text):
            return TO_OVERSEER
    if count <= _MAX_COMPLAINT_WORDS and not _ACTIONABLE.search(text):
        toks = set(text.split(" "))
        if toks & _NEG and toks & _ADDRESSED:
            left = [w for w in text.split(" ") if w not in _STOP
                    and w not in _NEG and w not in _ADDRESSED
                    and w not in _FILLER]
            if len(left) <= _MAX_LEFTOVER:
                return REMARK
        if _EXCLAIM.match(text):
            return REMARK
    if _complaint(text):
        return COMPLAINT
    return None


# An order to open something on screen ("open the design about X") is a
# page action, not work for reflect (call of 2026-12-26 09:26Z: the
# Overseer sent it to reflect three times, and the duplicate guard then
# said nothing new was started).
OPEN_PAGE = "open_page"
_ORDER_LEAD = (r"^\s*(?:the originator\s+(?:says|asks)\s*:\s*)?"
               r"(?:(?:no|okay|ok|hey|so|um|uh|yeah|please|i'?m saying|i said|i meant)\b[\s,.!-]*)*")
_OPEN_ORDER = re.compile(
    _ORDER_LEAD + r"(?:(?:go\s+)?open|pull\s+up)\s+(?!(?:a|an|new|up|questions?|source)\b)\S", re.I)
_SHOW_ORDER = re.compile(
    _ORDER_LEAD + r"show\s+me\s+(?:(?:the|that|my)\s+)?(?:[\w'-]+\s+){0,6}?"
    r"(?:design|document|doc|report|spec|mock|gallery|lesson)s?\b", re.I)
# A longer line, or one that goes on to ask for work, is for reflect.
_OPEN_MAX_WORDS = 25
# Words of a wish for how the app behaves: "open the drawer by default".
_BEHAVIOUR = re.compile(r"\b(?:by default|when|whenever|should|automatically|on load|instead)\b", re.I)
_THEN_WORK = re.compile(r"\b(?:and|then)\b[^.?!]*\b(?:fix|change|add|build|send|file|make|write|tell|check)\b", re.I)


def asks_to_open(text: str) -> bool:
    """Is ``text`` an order to open a page or a document?"""
    text = str(text or "")
    if len(text.split()) > _OPEN_MAX_WORDS or _THEN_WORK.search(text) or _BEHAVIOUR.search(text):
        return False
    return bool(_OPEN_ORDER.match(text) or _SHOW_ORDER.match(text))


def open_refusal(conv: str, text: str) -> Optional[dict]:
    """The answer to an ask that is an order to open something, or None.
    "override" sends it all the same."""
    if not asks_to_open(text) or is_override(latest(conv) or ""):
        return None
    return {"sent": False, "not_for_reflect": OPEN_PAGE, "reason": (
        "This asks to open something on screen, so nothing was sent to reflect. "
        "For a document, call find_document with the words that name it, then "
        "page_do with verb open and the best candidate's path, even when an ask "
        "on the same topic is running. For a page of the dashboard, use page_do "
        "with verb go.")}


def is_override(line: str) -> bool:
    """Is the whole line an order to send what was refused?"""
    return bool(_OVERRIDE.match(_strip_filler(words(line))))


def overlaps(line: str, text: str) -> bool:
    """Is line (the originator's words) what text (what the Overseer is
    sending) was made from? At least 60% of the line's words of three
    letters or more are in the text; a line of only shorter words counts
    by all of its words."""
    mine = {w for w in words(line).split(" ") if len(w) >= 3}
    if not mine:
        mine = {w for w in words(line).split(" ") if w}
    if not mine:
        return False
    return len(mine & set(words(text).split(" "))) / len(mine) >= _OVERLAP


def note_events(events: list) -> None:
    """Turn log hook: keep the originator's latest spoken line per call
    (not one the page injected), in the order logged, with the Overseer
    line that came before it."""
    global _seq
    with _lock:
        for e in events or []:
            if not (isinstance(e, dict) and isinstance(e.get("text"), str)
                    and e.get("conv")):
                continue
            conv = str(e["conv"])
            if e.get("kind") == "agent_response":
                _agent_lines[conv] = e["text"]
            elif e.get("kind") == "user_transcript" and not e.get("injected"):
                _seq += 1
                _lines[conv] = {"text": e["text"], "at": time.time(),
                                "seq": _seq,
                                "after": _agent_lines.get(conv, "")}


def latest(conv: str) -> Optional[str]:
    with _lock:
        rec = _lines.get(conv)
        return rec["text"] if rec else None


def holding(conv: str) -> bool:
    """True while a refused line of the call can still be sent: an
    "override" spoken now is for it (voice_ask_correct leaves it)."""
    with _lock:
        held = _held.get(conv)
        return held is not None and time.time() - held["at"] <= HOLD_SECONDS


def _held_for(conv: str, text: str) -> Optional[dict]:
    """The refused line of this call, when text is made from it."""
    with _lock:
        held = _held.get(conv)
        if held is not None and time.time() - held["at"] > HOLD_SECONDS:
            held = _held.pop(conv) and None
    if held is None or not overlaps(held["line"], text):
        return None
    return held


def _drop_hold(conv: str) -> None:
    with _lock:
        _held.pop(conv, None)


def _refusal(kind: str) -> dict:
    out = {"sent": False, "not_for_reflect": kind, "reason": REFUSALS[kind]}
    if kind in SAY:
        out["say"] = SAY[kind]
    return out


def _pass_override(conv: str, line: str) -> None:
    _drop_hold(conv)
    _record(conv, line, None, override=True)


def _answer_to_refusal(rec: dict, text: str) -> str:
    """What the line spoken after a refusal does for the held text:
    "override" sends it, "judge" looks at the new line as any other,
    "hold" keeps it held."""
    line = rec["text"]
    if is_override(line):
        return "override"
    if _fold_guard.is_bare_yes(line):
        asked = _ASKED_ANYWAY.search(rec.get("after") or "")
        return "override" if asked else "hold"
    if explicit_send(words(line)):
        return "judge"
    said = _fold_guard.classify(line)
    # a short line ("What?", "Like that?") shares words with almost any
    # text, so it is not enough to send what was refused
    if (said != "decline" and len(words(line).split(" ")) >= 4
            and overlaps(line, text)):
        return "judge"
    return "hold"


def check(conv: str, text: str, wait: Optional[float] = None,
          override: bool = False) -> Optional[dict]:
    """The refusal for an ask_reflect or add_to_reflect_ask call whose
    text was made from a line that is not for reflect, or None to go
    ahead. The line must be the one the text was made from; when the
    latest line does not match the text, the log may be a moment behind,
    so it is looked at again for up to ``wait`` seconds. No matching line
    is a go-ahead.

    A refused line stays held: the same text is refused again until the
    originator says to override it, says yes to "send it anyway?", or
    says something that is itself a request. ``override=True`` skips the
    judgement for a caller that already knows the originator overrode."""
    if not conv:
        return None
    if override:
        _pass_override(conv, latest(conv) or text)
        return None
    held = _held_for(conv, text)
    if wait is None:
        wait = HELD_WAIT_SECONDS if held else WAIT_SECONDS
    deadline = time.monotonic() + max(0.0, wait)
    while True:
        with _lock:
            rec = _lines.get(conv)
        over = time.monotonic() >= deadline
        if held is not None:
            answer = "hold"
            if rec is not None and rec["seq"] > held["seq"]:
                answer = _answer_to_refusal(rec, text)
            if answer == "override":
                _pass_override(conv, rec["text"])
                return None
            if answer == "judge":
                return _judge(conv, rec, text)
            if over:
                _record(conv, held["line"], held["kind"])
                return _refusal(held["kind"])
        elif rec is not None and overlaps(rec["text"], text):
            return _judge(conv, rec, text)
        elif over:
            return None
        time.sleep(_POLL_SECONDS)


def _judge(conv: str, rec: dict, text: str) -> Optional[dict]:
    line = rec["text"]
    kind = classify(line)
    _record(conv, line, kind)
    if kind is None:
        _drop_hold(conv)
        return None
    if kind in SAY:
        with _lock:
            _held[conv] = {"line": line, "seq": rec["seq"], "kind": kind,
                           "at": time.time()}
    return _refusal(kind)


def log_path():
    from pathlib import Path  # noqa: PLC0415
    env = os.environ.get("REFLECT_SEND_GUARD_LOG_FILE")
    if env:
        return Path(env)
    from agent.lib.root import resolve_project_root  # noqa: PLC0415
    return (resolve_project_root() / "agent" / "runtime" / "state"
            / "voice-send-guard-log.jsonl")


def _record(conv: str, line: str, kind: Optional[str],
            override: bool = False) -> None:
    """One row per judged send: "sent" or the kind that was refused. The
    share of an originator's lines that became asks is read from these
    rows and the turn log by voice_ask_share. Never raises."""
    try:
        import json  # noqa: PLC0415
        p = log_path()
        p.parent.mkdir(parents=True, exist_ok=True)
        with p.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps({
                "at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                "conv": conv, "outcome": kind or "sent",
                "line": str(line)[:160],
                **({"override_sent": True} if override else {})}) + "\n")
    except Exception:  # noqa: BLE001
        pass


def reset() -> None:
    """For tests."""
    with _lock:
        _lines.clear()
        _agent_lines.clear()
        _held.clear()
