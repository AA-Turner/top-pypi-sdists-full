"""ONE stable identity for a vault — the key that namespaces per-vault state
living OUTSIDE the vault (bots B2, 2026-09-03).

``CredentialStore`` is app-dir scoped (``~/.agntspace``), so two vaults on
one machine share every secret it holds. That was tolerable while the store
held only integration tokens the user typed once; a signed-in browser
session is DIFFERENT — it is the user's live login to a site, captured on
their behalf, and vault A's agents must never inherit vault B's sessions.
So every browser-session key is namespaced by this id.

The id is a digest of the RESOLVED vault root: stable across restarts,
independent of drive letter casing on Windows (``Path.resolve()`` normalises
it), and opaque enough not to leak the path into a key name. Moving the
vault folder changes it — which is the correct answer: a moved vault is a
different place, and re-signing in is cheaper than a session following the
wrong folder. ``api/routes/wiki.py`` keeps its own ``_vault_identity`` for a
cache slot; that one keys an in-memory cache and is deliberately not
touched here (a cache key and a credential namespace have different
stability needs).
"""

from __future__ import annotations

import hashlib
from pathlib import Path

__all__ = ["vault_id"]


def vault_id(root_dir: Path | str) -> str:
    """12-hex digest of the resolved vault root. Never raises on an
    unresolvable path — falls back to the literal string, so a test vault
    that does not exist on disk still gets a deterministic id."""
    raw = str(root_dir)
    try:
        raw = str(Path(root_dir).resolve())
    except OSError:
        pass
    # Case-fold so `C:\Vault` and `c:\vault` (the same folder on Windows)
    # share one id; POSIX paths are case-sensitive, but two roots differing
    # only by case are not a real deployment.
    return hashlib.sha1(raw.casefold().encode("utf-8")).hexdigest()[:12]  # noqa: S324 — identity, not security
