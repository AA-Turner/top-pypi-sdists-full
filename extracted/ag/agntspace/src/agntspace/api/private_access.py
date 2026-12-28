"""Device-bound access checks for Vault privacy. Never trust a client flag."""
from __future__ import annotations

from urllib.parse import urlsplit

from fastapi import HTTPException, Request


def direct_owner(request: Request) -> bool:
    principal = request.scope.get("state", {}).get("access_principal")
    if getattr(principal, "via", "") != "loopback" or getattr(principal, "scope", "") != "full":
        return False
    if not request.client or request.client.host not in ("127.0.0.1", "::1"):
        return False
    if any(h.startswith(("forwarded", "x-forwarded-", "x-real-ip")) for h in request.headers):
        return False
    if request.url.hostname not in ("localhost", "127.0.0.1", "::1"):
        return False
    origin = request.headers.get("origin")
    if origin:
        try:
            url = urlsplit(origin)
            if url.scheme != request.url.scheme or url.netloc != request.headers.get("host"):
                return False
        except ValueError:
            return False
    return request.headers.get("sec-fetch-site", "none") in ("none", "same-origin")


def require_owner(request: Request) -> None:
    if not direct_owner(request):
        raise HTTPException(403, "Open AgntSpace directly on this computer to manage Vault privacy.")


def require_visible_file(request: Request, path) -> None:
    """Check paths served without VaultReader, including resolved attachments."""
    from pathlib import PureWindowsPath

    from agntspace.security.vault_privacy import PRIVATE_ROOT, reserved_private

    gate = getattr(request.app.state, "contract", None)
    if gate is None:
        # A detached router can know a physical file before it has a Vault
        # mapping. Do not serve a reserved path while its root is unknown.
        parts = PureWindowsPath(str(path)).parts
        hidden = reserved_private(str(path)) or any(p.casefold() == PRIVATE_ROOT.casefold() for p in parts)
    else:
        hidden = gate.is_strictly_private(str(path)) is True
    if hidden:
        raise HTTPException(404, "File not found")
