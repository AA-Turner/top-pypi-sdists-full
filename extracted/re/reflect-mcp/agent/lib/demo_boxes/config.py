"""Settings for the demo boxes, in one place.

Change a value here, not at its use. ``SIGN_IN_METHOD`` is the one switch
between the emailed one-tap link and the 6-digit dashboard code.
"""
from __future__ import annotations

from pathlib import Path

from agent.lib.root import resolve_project_root

SESSION_SLUG = "reflect-overview"        # session_signups.session_slug
D1_DATABASE_ID = "9e5114b0-3cd1-4208-87ec-654bc381611c"   # reflecttech-ai-db
D1_TABLE = "session_signups"

ZONE_NAME = "reflecttech.ai"
HOST_PREFIX = "demo-"                    # host demo-<box id>.reflecttech.ai
DROPLET_PREFIX = "demo-"                 # droplet name demo-<box id>
DROPLET_SIZE = "s-2vcpu-4gb"             # the snapshot needs an 80 GB disk
BOX_ROOT = "/box"                        # the box's Reflect project
BOX_PYTHON = "3.12"
SSH_USER = "root"

# "link": one tap in the email (single use, valid for the demo window).
# "code": the 6-digit dashboard code; not built, see send.sign_in_email.
SIGN_IN_METHOD = "link"
LINK_WINDOW_HOURS = 3

MAIL_BRAND = "reflecttech"
MAIL_FROM_NAME = "Reflect"

# The secret this box copies to a demo box: an ElevenLabs key with no IP
# allowlist, because ElevenLabs refuses an allowlisted key from a droplet's
# address. ELEVENLABS_SECRET is the name the dashboard reads it by on the box.
ELEVENLABS_SOURCE_SECRET = "elevenlabs.api_key_no_allowlist"
ELEVENLABS_SECRET = "elevenlabs.api_key"

# The key that signs a box's mail token (mail_token.py), and how long a token
# works. The reflecttech.ai mailer Worker holds the same key as BOX_LOGIN_KEY.
BOX_MAIL_SECRET = "box-mail.signing_key"
BOX_MAIL_DAYS = 30

DEFAULT_WORKERS = 8
MAX_DRY_RUN_BOXES = 2


def root() -> Path:
    return resolve_project_root()


def secrets_dir() -> Path:
    return root() / "agent" / "secrets"


def state_db() -> Path:
    return root() / "agent" / "runtime" / "state.db"


def read_secret(name: str) -> str:
    """A secret's value, for use in a call. Never print it."""
    return (secrets_dir() / name).read_text().strip()
