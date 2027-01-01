# @scry.entry
# id: code.wake-transcript-attempts~73566b6f
# kind: code
# status: active
# weight: 0.8
# tags:
#   - "topic:wake-transcript"
#   - "wake-transcript"
#   - "transcript"
#   - "topic:wake-lifecycle"
#   - "wake-lifecycle"
#   - "topic:preserved-record"
#   - "preserved-record"
#   - "scope:runtime"
#   - "runtime"
# summary: >
#   Opens a wake's transcript.jsonl for one attempt of the session and
#   keeps the transcript of each earlier attempt. _run_wake in
#   agent/runtime/wake.py starts the session again after a
#   cache_control error (two places) and after an output-limit stall;
#   each attempt calls open_for_attempt(path, attempt). The first
#   attempt opens the file as before. A later attempt first gives the
#   file the earlier attempt wrote a second name in the same wake
#   directory, transcript.attempt-<N>.jsonl (N is the number of the
#   attempt that wrote it), with a hard link, then puts a new empty
#   file at transcript.jsonl with an atomic replace. transcript.jsonl
#   holds the last attempt, so no reader changes. An attempt file that
#   exists is never replaced. When keeping fails the wake prints one
#   line to stderr and opens transcript.jsonl with mode "w" as it did
#   before. Also: transcript.attempt-1.jsonl, transcript overwritten on
#   retry, open("w") in a loop, session restart, cache_control retry,
#   output-limit retry, earlier attempt kept, keep_earlier_attempt,
#   attempt_path, os.link, os.replace, Entry 0018.
# rationale: >
#   Before this module (2026-12-17) each attempt opened transcript.jsonl
#   with mode "w", so a wake that started its session again erased the
#   transcript of the attempt before. The output-limit case is the one
#   where the earlier attempt ran longest and cost most. Architect
#   request a89e2a74, 2026-12-17.
# applies: >
#   changing how a wake opens its transcript, adding another place
#   where _run_wake starts the session again, reading what a wake did
#   in an attempt before its last, writing a reader of a wake directory
# seeded_questions:
#   - "Where is the transcript of a wake's first attempt after a retry?"
#   - "What is transcript.attempt-1.jsonl in a wake directory?"
#   - "Does transcript.jsonl hold every attempt of a wake?"
#   - "What happens when a wake cannot keep an earlier attempt's transcript?"
#   - "transcript.attempt-N.jsonl"
#   - "wake transcript kept across session restart"
# @scry.entry.end
"""Open a wake's transcript for one attempt and keep the earlier ones.

A wake directory holds ``transcript.jsonl``.  ``_run_wake`` may run the
session more than once in one wake (a cache_control error, an
output-limit stall), and each run is an *attempt*, numbered from 1.

``transcript.jsonl`` always holds the last attempt: the readers of the
file were written for one session's messages.  The transcript of
attempt N, once attempt N+1 starts, is ``transcript.attempt-N.jsonl``
in the same directory.  A wake with one attempt has no attempt file.

How the earlier file is kept: a hard link gives it its attempt name,
then a new empty file is moved onto ``transcript.jsonl`` with
``os.replace``.  The kept file is the file the earlier attempt wrote,
not a copy; a link refuses to take a name that exists; and there is no
moment when ``transcript.jsonl`` is missing, so a reader that opens it
between attempts finds the earlier attempt or the empty new file.
"""
from __future__ import annotations

import os
import sys
from pathlib import Path
from typing import IO


def attempt_path(transcript_path: Path, attempt: int) -> Path:
    """The name under which attempt ``attempt``'s transcript is kept:
    ``transcript.attempt-<attempt>.jsonl`` beside ``transcript.jsonl``."""
    return transcript_path.with_name(
        f"{transcript_path.stem}.attempt-{attempt}{transcript_path.suffix}"
    )


def keep_earlier_attempt(transcript_path: Path, earlier_attempt: int) -> Path:
    """Keep the transcript attempt ``earlier_attempt`` wrote, and leave
    a new empty file at ``transcript_path``.  Returns the kept file's
    path.  Raises ``OSError`` when either step fails.  After a raise
    one of three things is true, and ``open_for_attempt`` tells them
    apart by looking: ``transcript_path`` still holds what the earlier
    attempt wrote and is its only name (not kept); or the attempt file
    holds it and ``transcript_path`` is gone (kept, the new empty file
    was not made); or both names are still there for the one file
    (neither could be taken away).
    """
    kept = attempt_path(transcript_path, earlier_attempt)
    # FileExistsError when the attempt name is taken: nothing is replaced.
    os.link(transcript_path, kept)
    fresh = transcript_path.with_name(transcript_path.name + ".new")
    try:
        with fresh.open("x"):
            pass
        os.replace(fresh, transcript_path)
    except OSError:
        # The file now has two names.  The caller goes on to open
        # transcript_path with mode "w", which would empty the file
        # under both names and leave the next attempt's lines in a
        # file named for this one.  So one of the two names goes.
        try:
            fresh.unlink()
        except OSError:
            pass
        try:
            # Back to where the wake was before this module: one name,
            # and open("w") empties it.  The earlier attempt is lost.
            kept.unlink()
        except OSError:
            # The attempt name cannot be taken away.  Take the other
            # name away: the attempt file then holds the earlier
            # attempt and open("w") makes a new transcript_path.  When
            # this fails too, open_for_attempt says so on stderr.
            transcript_path.unlink()
        raise
    return kept


def open_for_attempt(transcript_path: Path, attempt: int) -> IO[str]:
    """Open ``transcript_path`` for writing attempt ``attempt`` (1 for
    a wake's first session).  Before an attempt after the first, the
    earlier attempt's transcript is kept under its attempt name.  A
    failure at either step of the keep is printed to stderr and does
    not stop the wake: the file is then opened with mode "w".  The
    line says "not kept" when the earlier attempt is lost and "kept
    as" when the attempt file holds it and only the new empty file
    could not be put in place.
    """
    if attempt > 1 and transcript_path.exists():
        try:
            keep_earlier_attempt(transcript_path, attempt - 1)
        except OSError as exc:
            kept = attempt_path(transcript_path, attempt - 1)
            if kept.exists() and not transcript_path.exists():
                # The link was made, the new empty file was not, and
                # the transcript name was the one taken away.
                print(
                    f"⚠️  transcript of attempt {attempt - 1} kept as "
                    f"{kept.name}, but a new empty "
                    f"{transcript_path.name} could not be put in its "
                    f"place ({type(exc).__name__}: {exc}); "
                    f"{transcript_path.name} is made new",
                    file=sys.stderr,
                    flush=True,
                )
            else:
                print(
                    f"⚠️  transcript of attempt {attempt - 1} not kept "
                    f"({type(exc).__name__}: {exc}); "
                    f"{transcript_path.name} is opened over it",
                    file=sys.stderr,
                    flush=True,
                )
            if _same_file(kept, transcript_path):
                # Neither name could be taken away after the link.
                print(
                    f"⚠️  {kept.name} is a second name for "
                    f"{transcript_path.name} and will hold attempt "
                    f"{attempt}, not attempt {attempt - 1}",
                    file=sys.stderr,
                    flush=True,
                )
    return transcript_path.open("w")


def _same_file(a: Path, b: Path) -> bool:
    try:
        return os.path.samefile(a, b)
    except OSError:
        return False
