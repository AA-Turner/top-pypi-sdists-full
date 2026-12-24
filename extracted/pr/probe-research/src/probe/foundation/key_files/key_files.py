"""Which file names hold keys, by kind. Each caller picks the kinds it acts on; none keeps names of its own."""

from __future__ import annotations

import re
from enum import Enum


class KeyFileKind(str, Enum):
    """Why a name reads as a key file's. The value is the rule shown to people."""

    #: A tool's own key file (`.netrc`, `id_rsa`, `*.pem`): the only kind the daemon never reads.
    KEY_FILE = "key-file"
    #: `secret` or `credential` as a word of the name (`prod-secrets.json`).
    KEY_WORD = "key-word"
    #: A bare token, cookie jar or cluster login: no content rule can see one.
    OPAQUE_NAME = "opaque-key-file"


#: A project commits these on purpose; the rest of KEY_FILE is held even when git tracks it.
_COMMITTED_NAMES = frozenset({".boto", ".htpasswd", ".mcp.json", ".s3cfg", "kaggle.json"})
_COMMITTED_SUFFIXES = (".kdbx", ".keychain", ".keychain-db", ".tfstate")
_KEY_FILE_NAMES = _COMMITTED_NAMES | {
    ".dockercfg", ".git-credentials", ".netrc", ".npmrc", ".pgpass", ".pypirc", "_netrc", "credentials",
    "credentials.json", "netrc", "pgpass.conf", "secrets.json", "service-account.json",
}
_KEY_FILE_SUFFIXES = (".env", ".jks", ".key", ".keystore", ".ovpn", ".p12", ".pem", ".pfx", *_COMMITTED_SUFFIXES)
_SSH_KEY_NAMES = ("id_dsa", "id_ecdsa", "id_ed25519", "id_rsa")
#: `.env`, `.env.local`, `.envprod`; never `.envoy.yaml`.
_ENV_FILE = re.compile(r"\.env(?!oy).*")
#: A person's own SSH key name (`id_work`, `id_work.bak`), never a table (`id_map.csv`).
_NAMED_SSH_KEY = re.compile(r"id_[^.]+(\.(bak|backup|old|orig))?")
_TERRAFORM_BACKUP = re.compile(r".*\.tfstate\..+")
_OPAQUE_NAMES = frozenset({"cookie-jar.txt", "cookiejar", "cookies.txt", "kubeconfig", "token"})
_OPAQUE_SUFFIXES = (".kubeconfig", ".token")
#: A committed template (`.env.example`) and a public key: content decides.
_HARMLESS_SUFFIXES = (".dist", ".example", ".pub", ".sample", ".template", ".tmpl")

_CAMEL_WORD = re.compile(r"(?<=[a-z0-9])(?=[A-Z])")
#: Some also run on (`mysecrets.json`); `secretary.md` is no secret.
_KEY_WORD = re.compile(r"secrets|credentials|secret_key|(?<![a-z])(secret|credential)(?![a-z])")
_KEY_NAME_PARTS = ("token", "secret", "credential")

_OPAQUE_VALUE = re.compile(rb"[A-Za-z0-9_.~+/=:-]{16,4096}")
_NUMBER = re.compile(rb"[-+]?[0-9.]+(e[-+]?[0-9]+)?", re.IGNORECASE)
#: A whole number too long for a count (16 digits, as in `credential_scan`): it can be a key. A decimal of any length
#: is a measurement.
_LONG_WHOLE_NUMBER = re.compile(rb"[0-9]{16,}")
_CHARACTER_CLASSES = (re.compile(rb"[a-z]"), re.compile(rb"[A-Z]"), re.compile(rb"[0-9]"))
#: How much of a file `is_opaque_value` needs: the longest value and its line end.
OPAQUE_HEAD_BYTES = 4096 + 3


def get_key_file_kind(name: str, *, is_tracked: bool = False) -> KeyFileKind | None:
    """The kind of key file `name` (no folder) reads as, in any case, else None: its content decides. `is_tracked`:
    git tracks it, so only a name no project commits on purpose counts."""
    lowered = name.casefold()
    if lowered.endswith(_HARMLESS_SUFFIXES):
        return None
    if _is_key_file(lowered):
        return None if is_tracked and _is_committed(lowered) else KeyFileKind.KEY_FILE
    if is_tracked:
        return None
    if lowered in _OPAQUE_NAMES or lowered.endswith(_OPAQUE_SUFFIXES):
        return KeyFileKind.OPAQUE_NAME
    words = _split_words(name)
    return KeyFileKind.KEY_WORD if _KEY_WORD.search(words) or any(key in lowered for key in _SSH_KEY_NAMES) else None


#: `_NAMED_SSH_KEY` as globs, which cannot say "no dot from here on": one glob a length, past the last any name
#: (each costs git time on every file of every commit).
_LONGEST_SSH_NAME = 16


def get_key_file_globs() -> tuple[str, ...]:
    """Globs that match every KEY_FILE name, for git, which picks files by pattern (match them ignoring case). A few
    harmless names match too (`.env.example`, `id_run_to_cluster_map.csv`): a glob list cannot take one back."""
    return (*sorted(_KEY_FILE_NAMES), *(f"{name}*" for name in _SSH_KEY_NAMES),
            *(f"*{end}" for end in _KEY_FILE_SUFFIXES),
            ".env", ".env[!o]*", ".envo", ".envo[!y]*", "*.tfstate.?*",
            *(f"id_*.{end}" for end in ("bak", "backup", "old", "orig")),
            *("id_" + "[!.]" * length for length in range(1, _LONGEST_SSH_NAME + 1)),
            "id_" + "[!.]" * _LONGEST_SSH_NAME + "*")


def has_key_part(name: str) -> bool:
    """Is `token`, `secret` or `credential` anywhere in `name` (`authtoken.txt`, `tokenizer.json`)? Too loose to hold a
    file: only its content can tell (`is_opaque_value`)."""
    lowered = name.casefold()
    return any(part in lowered for part in _KEY_NAME_PARTS)


def is_opaque_value(head: bytes) -> bool:
    """Is a whole file (`head`: its first OPAQUE_HEAD_BYTES) one random-looking value, as a bare token's is?"""
    value = head.strip()
    if len(head) >= OPAQUE_HEAD_BYTES or _OPAQUE_VALUE.fullmatch(value) is None:
        return False
    if _NUMBER.fullmatch(value) is not None:
        return _LONG_WHOLE_NUMBER.fullmatch(value) is not None
    return sum(1 for kind in _CHARACTER_CLASSES if kind.search(value)) >= 2


def _is_key_file(lowered: str) -> bool:
    return (lowered in _KEY_FILE_NAMES or lowered.startswith(_SSH_KEY_NAMES) or lowered.endswith(_KEY_FILE_SUFFIXES)
            or any(rule.fullmatch(lowered) for rule in (_ENV_FILE, _NAMED_SSH_KEY, _TERRAFORM_BACKUP)))


def _is_committed(lowered: str) -> bool:
    """A KEY_FILE name projects commit on purpose: a tool's shared config, an `id_map` file."""
    return (lowered in _COMMITTED_NAMES or lowered.endswith(_COMMITTED_SUFFIXES)
            or _TERRAFORM_BACKUP.fullmatch(lowered) is not None
            or _NAMED_SSH_KEY.fullmatch(lowered) is not None and not lowered.startswith(_SSH_KEY_NAMES))


def _split_words(name: str) -> str:
    return _CAMEL_WORD.sub("_", name).casefold()
