# @scry.entry
# id: code.demo-box-mail-token~73fb666b
# kind: code
# status: active
# weight: 0.6
# tags: ["topic:demo-boxes", "demo-boxes", "topic:login-code", "login-code", "topic:security", "security"]
# summary: >
#   Mints the token a demo box sends its email login codes with: signed, tied
#   to the box's owner, good for 30 days, and accepted by the reflecttech.ai
#   mailer Worker for a login code only. It is written to the box as its
#   mailer bearer, so published dashboards use it with no code change. Also:
#   bx1 token, box mail relay, box-mail.signing_key, email-code sign-in on a
#   box, bin/demo-boxes mail.
# rationale: >
#   A box whose users may be root must not hold a key that can send any mail.
# applies: giving a box email sign-in, rotating the box mail signing key, debugging a box that cannot send a login code
# seeded_questions:
#   - "How does a demo box mail its login codes?"
#   - "demo box mailer bearer token"
# @scry.entry.end
"""The token a demo box sends its login codes with.

A box signs people in with the dashboard's 6-digit code, and the code has to
be mailed. The box does not get the Mandrill key or the mailer bearer: either
can send any mail to anyone. It gets a token of its own that the
reflecttech.ai mailer Worker accepts for one thing, sending a login code to
the addresses the token names. The Worker writes the message and stops at 30
a day for each box (reflecttech.ai repo, mailer/src/box-login.ts).

The token is ``bx1.<base64url JSON>.<base64url HMAC-SHA256>``, signed with a
key only this machine and the Worker hold. It goes into the box's
``agent/secrets/mailer.bearer``, where every published dashboard already
reads it.
"""
from __future__ import annotations

import base64
import hashlib
import hmac
import json
import time

from . import config

PREFIX = "bx1"


def _b64(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode()


def signing_key() -> str:
    """The key the Worker checks tokens with, or "" when this machine has none."""
    try:
        return config.read_secret(config.BOX_MAIL_SECRET)
    except OSError:
        return ""


def mint(host: str, emails: "list[str]", *, key: str, days: int = config.BOX_MAIL_DAYS,
         now: "float | None" = None) -> str:
    """A token for the box at ``host`` that can send codes to ``emails``."""
    if not key:
        raise ValueError("the box mail signing key is empty")
    to = sorted({e.strip().lower() for e in emails if e.strip()})
    if not to:
        raise ValueError("a box mail token needs at least one address")
    exp = int(time.time() if now is None else now) + days * 86400
    payload = _b64(json.dumps({"box": host, "to": to, "exp": exp},
                              separators=(",", ":")).encode())
    sig = _b64(hmac.new(key.encode(), payload.encode(), hashlib.sha256).digest())
    return f"{PREFIX}.{payload}.{sig}"
