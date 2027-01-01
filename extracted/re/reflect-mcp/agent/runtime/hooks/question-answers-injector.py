#!/usr/bin/env python3
# @scry.entry
# id: code.question-answers-injector-hook~d887a97e
# kind: code
# status: active
# weight: 0.6
# tags: ["scope:runtime", "runtime", "topic:question-registry", "question-registry", "control-session", "B6", "topic:hooks", "hooks"]
# summary: >
#   UserPromptSubmit hook script: prints 'Answered elsewhere since your last turn: 611 = qw (...) via voice.'
#   once, and the unregistered-question notice, from agent/lib/question_session.py. Silent
#   when there is nothing; exits 0 on every path. Registered in .claude/settings.json.
#   Also: question-answers-injector, UserPromptSubmit, answered elsewhere, control session hook.
# rationale: >
#   A control session that minted a question never heard an answer given by voice,
#   email or the dashboard, so it asked again (design.question-registry~9b310be9
#   section 8, step 4).
# applies: >
#   changing the UserPromptSubmit hook for questions, debugging a missing answered-elsewhere notice
# seeded_questions:
#   - "Why does my session not see an answer given by voice?"
#   - "question-answers-injector.py"
# implements:
#   - "design.question-registry~9b310be9"
# @scry.entry.end
"""Question registry B6: UserPromptSubmit hook.

Tells a control session about answers given to its questions somewhere
else (voice, email, the dashboard) since its last prompt, and about a
last reply that asked a question the registry does not hold. Silent when
there is nothing. The logic is in agent/lib/question_session.py; this
script reads the registry only through agent/lib/questions.py.

Exit code: always 0. A failure here must never block the originator's
prompt (same rule as orchestrator-status-injector.py).
"""
import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))  # the code
from agent.lib.roots import NoInstanceRoot, instance_root  # noqa: E402

try:
    ROOT = Path(os.environ.get("CLAUDE_PROJECT_DIR") or instance_root())
except NoInstanceRoot:
    ROOT = Path.cwd()  # no instance here: the hook finds nothing to read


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
        out = S.notice(sid)
        if out:
            sys.stdout.write(out)
            sys.stdout.flush()
    except BaseException as e:  # noqa: BLE001 - never block the prompt
        try:
            print(f"[question-answers] {type(e).__name__}: {e}", file=sys.stderr)
        except Exception:  # noqa: BLE001
            pass


if __name__ == "__main__":
    main()
    sys.exit(0)
