"""Cut a subject that code built to the length a send accepts.

A module of its own, not part of inbox_protocol, on purpose: a
long-running process (the dashboard) keeps the inbox_protocol it started
with, and code it imports later must not need a name that copy lacks.
"""
from agent.lib.inbox_protocol import SUBJECT_MAX_CODEPOINTS


def fit_subject(subject: str) -> str:
    """``subject``, cut to the limit a send accepts.

    For a subject that code builds from text it already holds (a reply's,
    a follow-on message's), where nobody can be asked for a shorter one.
    A long one is cut at a word boundary and ends with "…". A word
    boundary in the first half is not taken: it would drop most of the
    subject for the sake of one long word.
    """
    if len(subject) <= SUBJECT_MAX_CODEPOINTS:
        return subject
    room = SUBJECT_MAX_CODEPOINTS - 1
    space = subject.rfind(" ", 0, room + 1)
    return subject[:space if space > room // 2 else room].rstrip() + "\u2026"
