"""The `probe run resume` lines the SDK and the CLI print: one rule for how they name the run, one fresh-token step
(twin: `app/accounts/auth/tokens/run_tokens.py`'s `get_fresh_token_hint`, audit 12-13 Q5, T3b)."""

from __future__ import annotations

import re
import shlex

#: A slug a printed command can carry as it is: it starts with a letter or digit (never read as a flag, `-x`) and
#: holds no `/` or space (the server's rule, `app/runs/notifications/run_token_expiry.py`). Slugs are free-form.
_PLAIN_SLUG = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,119}")

#: When and where the fresh-token command works: resume answers 409 while the job still runs, and it mints with the
#: caller's own sign-in (a run token cannot mint). Followed by the command.
FRESH_TOKEN_STEP = "once the job has stopped, get a fresh token from a signed-in shell"


def get_hint_ref(slug: str | None, run_id: str) -> str:
    """How a printed command names a run: its slug when plain, else its id."""
    return slug if slug and _PLAIN_SLUG.fullmatch(slug) else str(run_id)


def get_fresh_token_command(run: str) -> str:
    """The command that continues a run with no checkpoint and gets its job a fresh token (it mints one). The ref is
    shell-quoted: someone pastes this line into a shell."""
    return f"probe run resume {shlex.quote(run)} --checkpoint none --print"


def get_fresh_token_hint(run: str) -> str:
    """The fresh-token step and its command, in one line."""
    return f"{FRESH_TOKEN_STEP}: `{get_fresh_token_command(run)}`"
