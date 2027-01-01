#!/usr/bin/env python3
# @scry.entry
# id: code.question-reply-lint-hook~346195bf
# kind: code
# status: active
# weight: 0.6
# tags: ["scope:runtime", "runtime", "topic:question-registry", "question-registry", "control-session", "B6", "topic:hooks", "hooks"]
# summary: >
#   Stop hook script, advisory: when a control session's final reply holds a lettered option block
#   with no registry number it sets a flag that the next UserPromptSubmit reports once. Prints
#   nothing, never blocks the turn, exits 0. Also: question-reply-lint, Stop hook, unminted question,
#   unregistered question reply.
# rationale: >
#   Nothing forces a session to mint its questions; the Stop hook is one more place the lint runs
#   (design.question-registry~9b310be9 section 9), advisory so false positives cost a line, not a turn.
# applies: >
#   making the reply lint block the turn, debugging a missing unregistered-question notice
# seeded_questions:
#   - "How is an unminted question in a reply flagged?"
#   - "question-reply-lint.py"
# implements:
#   - "design.question-registry~9b310be9"
# @scry.entry.end
"""Question registry B6: Stop hook, advisory.

Looks at the session's final reply. When it holds a lettered option block
under a line ending in `?` and the block has no registry number, it sets a
flag for the session; the next UserPromptSubmit
(question-answers-injector.py) says so once. A reply with no such block
clears the flag. It prints nothing and never blocks the turn: a Stop hook
could (the rename-session Stop hook does), this one chooses not to.

Exit code: always 0.
"""
import json
import os
import sys
from pathlib import Path


def main() -> None:
    try:
        sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
        try:
            payload = json.loads(sys.stdin.read() or "{}")
        except ValueError:
            payload = {}
        if not isinstance(payload, dict):
            payload = {}
        sid = payload.get("session_id") or os.environ.get("CLAUDE_CODE_SESSION_ID")
        from agent.lib import question_session as S  # noqa: PLC0415
        S.record_reply(sid, S.reply_text(payload))
    except BaseException as e:  # noqa: BLE001 - advisory only
        try:
            print(f"[question-reply-lint] {type(e).__name__}: {e}", file=sys.stderr)
        except Exception:  # noqa: BLE001
            pass


if __name__ == "__main__":
    main()
    sys.exit(0)
