# @scry.entry
# id: code.voice-nato-keys~93de65a4
# kind: code
# status: active
# weight: 0.6
# tags: ["topic:voice", "voice", "topic:overseer", "overseer", "topic:nato", "nato", "topic:weblab", "weblab", "voice-nato-keys", "answer-keys"]
# summary: >
#   The Overseer's NATO-alphabet rule for answer keys, behind weblab
#   voice-nato-keys (C: keys spoken as today; T1: each letter of a key is
#   said as its NATO word, "oq" as "Oscar Quebec", and NATO words said back
#   are read as letters). Holds the alphabet, the one prompt section that
#   every provider path appends under T1, the weblab lookup, and a decoder
#   that turns two or more NATO words in a row in an ask's text back into
#   letters. The rule is a prompt rule, not a text-to-speech normaliser:
#   the providers speak the model's text with no server hook before it.
#   Also: NATO phonetic alphabet, military alphabet, Oscar Quebec, answer
#   key spelling, option key read aloud, two-letter keys, voice-nato-keys,
#   Alfa Juliett, Nancy for November, decode NATO answer, nato_to_letters.
# rationale: >
#   Two-letter keys such as oq, ou and nu were read as words ("oo", "new"),
#   so the originator could not tell the options apart on a call (voice
#   call 2026-12-20, ask d241b4f4). One shared prompt section keeps
#   ElevenLabs, Gemini Live and typed chat on the same rule.
# applies: changing how the Overseer reads answer keys, adding a voice provider path, editing the voice-nato-keys weblab, decoding spoken answers
# seeded_questions:
#   - "How does the Overseer read an option key aloud?"
#   - "Why does the Overseer say Oscar Quebec?"
#   - "Where is the voice-nato-keys weblab applied?"
#   - "Overseer NATO alphabet rule prompt"
# @scry.entry.end
"""NATO spelling of answer keys for the voice Overseer (weblab voice-nato-keys)."""

from __future__ import annotations

import re
from typing import Optional

FLAG = "voice-nato-keys"

# The standard NATO / ICAO spellings, in alphabet order.
WORDS = ("Alfa", "Bravo", "Charlie", "Delta", "Echo", "Foxtrot", "Golf",
         "Hotel", "India", "Juliett", "Kilo", "Lima", "Mike", "November",
         "Oscar", "Papa", "Quebec", "Romeo", "Sierra", "Tango", "Uniform",
         "Victor", "Whiskey", "X-ray", "Yankee", "Zulu")

LETTER_WORD = {chr(ord("a") + i): w for i, w in enumerate(WORDS)}

# Words a speech-to-text may write for a letter, beyond the standard ones.
# "Nancy" is the originator's own word for N (call of 2026-12-20).
_ALIASES = {"alpha": "a", "juliet": "j", "xray": "x", "x ray": "x",
            "nancy": "n"}
WORD_LETTER = {w.lower(): k for k, w in LETTER_WORD.items()}
WORD_LETTER.update(_ALIASES)

_WORD_RE = "|".join(sorted((re.escape(w) for w in WORD_LETTER),
                           key=len, reverse=True))
# No ";" here: in an ask's text it already separates keys.
_GAP = r"[\s,.-]+"
# Two or more NATO words in a row, "stop" allowed between them: never
# ordinary prose.
_RUN = re.compile(r"\b(?:%s)(?:%s(?:stop%s)?(?:%s))+\b"
                  % (_WORD_RE, _GAP, _GAP, _WORD_RE), re.IGNORECASE)
_ONE = re.compile(r"(%s)" % _WORD_RE, re.IGNORECASE)
# The word that ends one key and starts the next (originator, 2026-12-24).
_STOP = re.compile(r"\bstop\b", re.IGNORECASE)
# A whole string of NATO words and "stop", and nothing else.
_SPOKEN = re.compile(r"[\s,.;-]*(?:(?:%s|stop)\b[\s,.;-]*)+" % _WORD_RE,
                     re.IGNORECASE)

PROMPT = """\
NATO key rule: an answer key is the letter or letters that name one \
option of a question you read out, such as "a", "k" or "oq". When you \
say a key aloud, say each of its letters as its NATO word and never \
as a sound: "a" is "Alfa", "k" is "Kilo", "oq" is "Oscar Quebec", \
"ou" is "Oscar Uniform", "nu" is "November Uniform", "gtx" is "Golf \
Tango X-ray". A key can be one letter or several, with no limit on \
how many, and any letter but y or n can be in it. Say the same for \
any short code that is spelled as letters, such as the first letters \
of an ask's ID that you must read out. The words are Alfa, Bravo, \
Charlie, Delta, Echo, Foxtrot, Golf, Hotel, India, Juliett, Kilo, \
Lima, Mike, November, Oscar, Papa, Quebec, Romeo, Sierra, Tango, \
Uniform, Victor, Whiskey, X-ray, Yankee, Zulu. NATO words said with \
nothing between them are one key, and "stop" separates keys: "Victor \
Romeo" is "vr", "Victor stop Romeo" is "v" and "r". Numbers are said as \
numbers ("question 3"), and ordinary words in prose are said as they \
are: this rule is only for keys and letter codes. Say a key once, \
right before its option ("Oscar Quebec: send it."), not as a spelled \
list after the sentence. When the originator answers with NATO words, \
or with "Nancy" for N, read them as letters: "Oscar Quebec" is the key \
"oq", "Alfa" is "a", "Golf Tango X-ray" is "gtx". When you pass an answer to ask_reflect or \
add_to_reflect_ask, write the key in letters ("oq") and keep their \
words after it in brackets, as in: The originator answers oq (Oscar \
Quebec). In text you write on the screen, keep keys as letters.
"""


def mode(root, user: Optional[str]) -> str:
    """This user's treatment of weblab voice-nato-keys: C or T1."""
    from agent.dashboard import weblab  # noqa: PLC0415
    try:
        t = weblab.treatment(root, user, FLAG)
    except Exception:  # noqa: BLE001 — a broken overrides file means off
        return "C"
    return "T1" if t == "T1" else "C"


def with_rule(prompt: str, nato: str) -> str:
    """The Overseer prompt for a call under this treatment of the weblab."""
    if nato != "T1":
        return prompt
    return prompt.rstrip() + "\n\n" + PROMPT


def spell(keys: str) -> str:
    """The NATO words for a key written in letters: "oq" -> "Oscar Quebec".
    Anything that is not a letter is left as it is."""
    return " ".join(LETTER_WORD.get(c.lower(), c) for c in keys)


def is_spoken(text: str) -> bool:
    """True when ``text`` is only NATO words and "stop", with at least
    one NATO word."""
    return bool(_SPOKEN.fullmatch(text) and _ONE.search(text))


def nato_keys(words: str) -> list[str]:
    """The keys in a run of NATO words. Words in a row are one key and
    "stop" separates keys: "Victor Romeo" -> ["vr"], "Alfa stop Sierra
    Delta" -> ["a", "sd"]."""
    keys = ("".join(WORD_LETTER[m.group(1).lower()]
                    for m in _ONE.finditer(part))
            for part in _STOP.split(words))
    return [k for k in keys if k]


def nato_to_letter(words: str) -> str:
    """NATO words (or "Nancy") back to letters, "stop" as ";": "Oscar
    Quebec" -> "oq", "Victor stop Romeo" -> "v;r"."""
    return ";".join(nato_keys(words))


def decode_text(text: str) -> str:
    """Each run of two or more NATO words in ``text`` becomes its letters
    with the words kept in brackets: "answer Oscar Quebec" -> "answer oq
    (Oscar Quebec)". A single NATO word is left alone, because "Alfa" or
    "Mike" may be a name or a word; the prompt covers a single letter."""
    def one(m: re.Match) -> str:
        return "%s (%s)" % (nato_to_letter(m.group(0)), m.group(0))
    return _RUN.sub(one, text)
