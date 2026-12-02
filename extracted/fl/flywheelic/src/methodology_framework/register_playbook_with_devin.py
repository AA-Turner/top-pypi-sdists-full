#!/usr/bin/env python3
"""Register a rendered playbook with Devin's API and verify the registration.

Usage:
    python scripts/register_playbook_with_devin.py \
        --playbook-id meth-router \
        --rendered-body /path/to/rendered.md \
        --scope enterprise

The --playbook-id value must match the ``playbook_id`` field in the source
body's YAML frontmatter.  It is used as the lookup slug against Devin's API.

No macro is registered by default (METH-50 — macros are retired: a macro label
is itself a Devin pickup trigger, which mis-fires pickups; vendor issue #7,
RWY-11/RWY-14). Routing is now a plain repo-name label matched by a per-repo Devin
automation rule (see ``methodology/devin-jira-pickup.md``). ``--macro`` still works
for a deliberate legacy case but logs a warning; a legacy macro on an existing
playbook is cleared on re-registration where the API permits.

Environment:
    DEVIN_PLAYBOOK_SCOPE          enterprise. Optional; enterprise is the only
                                  supported scope (METH-61 retired org scope).
    DEVIN_API_ROOT                Devin API root. Optional; defaults to
                                  https://api.devin.ai. Dedicated enterprise
                                  deployments should set this to their API
                                  host, e.g.
                                  https://api.<company>.devinenterprise.com.
    DEVIN_ENTERPRISE_API_TOKEN    Devin enterprise API key. Required.

Devin API v3 (enterprise-scoped, service-user auth):
  GET    /v3/enterprise/playbooks                     — list (cursor-paged: `first` /
                                                         `after` in; `items`,
                                                         `has_next_page`, `end_cursor`
                                                         out)
  GET    /v3/enterprise/playbooks/{id}                — read
  POST   /v3/enterprise/playbooks                     — create
  PUT    /v3/enterprise/playbooks/{id}                — update
  DELETE /v3/enterprise/playbooks/{id}                — available, not used here

The registrar reads every page of the list before it decides between update and
create, and exits 1 without writing when it cannot establish that the list is
complete (METH-202).

Enterprise playbook IDs are prefixed playbook-. This registrar never deletes
playbooks. Org-scoped registration (DEVIN_API_TOKEN + DEVIN_ORG_ID) was retired
in METH-61 — enterprise-token auth is the only supported path, and --scope org
is rejected with a retirement message.

Migrated from v1 in task #107 — same pattern as the populator's v3 migration
(#74). v1 was rejecting cog_* service-user tokens with 403 Unauthorized.

Exit codes:
    0  Registration succeeded and smoke-verify passed.
    1  Any failure (auth, API error, SHA256 mismatch, playbook not found).
"""

from __future__ import annotations

import argparse
import hashlib
import os
import re
import sys
from typing import Any

import requests

# Devin macros start with '!' and may contain letters, numbers, hyphens, and
# (for backward compatibility with historically-registered macros) underscores.
# Hyphens are required so a hyphenated playbook id (e.g. 'meth-router') can be
# used verbatim as the macro '!meth-router'. See
# https://docs.devin.ai/product-guides/creating-playbooks#macros
MACRO_PATTERN = re.compile(r"^![A-Za-z0-9_-]+$")


def derive_macro(playbook_id: str) -> str:
    """Return the macro derived from a playbook id.

    The macro is the playbook id prefixed with Devin's '!' macro sigil. Playbook
    ids are org-unique per binding, so the derived macro is org-unique for free.
    This macro is also the Jira routing label name (see
    ``methodology/devin-jira-pickup.md``).
    """
    return f"!{playbook_id}"


DEFAULT_DEVIN_API_ROOT = "https://api.devin.ai"
DEVIN_API_ROOT = (
    os.environ.get("DEVIN_API_ROOT", DEFAULT_DEVIN_API_ROOT).strip().rstrip("/")
    or DEFAULT_DEVIN_API_ROOT
)
DEVIN_API_BASE = f"{DEVIN_API_ROOT}/v3"
DEVIN_ENTERPRISE_PLAYBOOKS_PATH = "/playbooks"
PLAYBOOK_SCOPES = {"enterprise"}
# Retired in METH-61 (single auth path per system). Named explicitly so a caller
# still passing the old value gets a retirement message rather than a generic
# "unsupported value" error.
RETIRED_PLAYBOOK_SCOPES = {"org"}
# Upper bound on list pages read before the registrar refuses to decide (METH-202).
MAX_PLAYBOOK_LIST_PAGES = 100


def _devin_api_root() -> str:
    """Return the configured Devin API root with safe defaults."""
    return (
        os.environ.get("DEVIN_API_ROOT", DEVIN_API_ROOT).strip().rstrip("/")
        or DEFAULT_DEVIN_API_ROOT
    )


def _devin_api_base() -> str:
    """Return the configured Devin API v3 base URL."""
    return f"{_devin_api_root()}/v3"


def _print_devin_api_root() -> None:
    print(f"Devin API root: {_devin_api_root()}", file=sys.stderr)


def _token_fingerprint(token: str) -> str:
    """Return a safe token fingerprint for CI diagnostics."""
    suffix = token[-6:] if len(token) > 6 else "<redacted>"
    return f"len={len(token)} suffix={suffix}"


def _normalize_token(env_name: str, raw_token: str) -> str:
    """Strip boundary whitespace and reject unsafe token values."""
    token = raw_token.strip()
    if not token:
        raise ValueError(f"{env_name} environment variable is not set.")
    if "\n" in token or "\r" in token:
        raise ValueError(
            f"{env_name} environment variable must not contain embedded newline "
            "or carriage-return characters."
        )
    return token


def _print_token_fingerprint(scope: str, token: str) -> None:
    print(f"Devin {scope} token fingerprint: {_token_fingerprint(token)}", file=sys.stderr)


def _debug_enabled() -> bool:
    value = os.environ.get("DEVIN_PLAYBOOK_DEBUG", "").strip().lower()
    return value in {"1", "true", "yes", "on"}


def _enterprise_request(
    method: str,
    path: str,
    token: str,
    data: dict[str, Any] | None = None,
    *,
    params: dict[str, str] | None = None,
) -> dict[str, Any]:
    """Make an authenticated request to the Devin enterprise playbook endpoint."""
    url = f"{_devin_api_base()}/enterprise{path}"
    display_path = f"/v3/enterprise{path}"
    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json",
    }
    try:
        resp = requests.request(method, url, headers=headers, json=data, params=params, timeout=30)
        resp.raise_for_status()
        result: dict[str, Any] = resp.json()
        return result
    except requests.HTTPError as e:
        error_body = e.response.text if e.response is not None else "<no response body>"
        status = e.response.status_code if e.response is not None else "???"
        if status in {401, 403}:
            print(
                f"ERROR: Devin enterprise API {method} {display_path} returned {status}.",
                file=sys.stderr,
            )
            print(f"Token fingerprint: {_token_fingerprint(token)}", file=sys.stderr)
            print(
                "This usually means the token is not enterprise-scoped, the service "
                "user lacks ManageAccountPlaybooks, or GitHub secret value differs "
                "from the expected key.",
                file=sys.stderr,
            )
        else:
            print(
                f"ERROR: Devin enterprise API {method} {display_path} "
                f"returned {status}: {error_body}",
                file=sys.stderr,
            )
        sys.exit(1)
    except (requests.ConnectionError, requests.Timeout) as e:
        print(
            f"ERROR: Devin enterprise API connection error for {method} {display_path}: {e}",
            file=sys.stderr,
        )
        sys.exit(1)


def sha256hex(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _response_playbooks(resp: Any) -> list[dict[str, Any]]:
    """Normalize known Devin list response wrappers into playbook dictionaries."""
    raw_items: Any = resp
    if isinstance(resp, dict):
        raw_items = resp.get("items", resp.get("playbooks", resp.get("data", [])))
    if not isinstance(raw_items, list):
        return []

    items: list[dict[str, Any]] = []
    for item in raw_items:
        if isinstance(item, dict):
            items.append({str(k): v for k, v in item.items()})
    return items


def _exit_incomplete_list(pages: int, reason: str) -> None:
    print(
        f"ERROR: Devin playbook list is incomplete after {pages} page(s): {reason}. "
        "Refusing to register — a truncated list creates a duplicate playbook.",
        file=sys.stderr,
    )
    sys.exit(1)


def list_enterprise_playbooks(token: str) -> list[dict[str, Any]]:
    """List all playbooks visible to the enterprise token, following every page.

    The first request sends no query parameters (API-default page size). While a
    mapping response reports ``has_next_page`` true, the next page is requested
    with ``after`` set to its ``end_cursor``. A bare list, or a mapping without
    ``has_next_page``, is one complete page. Exits 1 when completeness cannot be
    established: no cursor, a cursor that did not advance, or the page limit.
    """
    playbooks: list[dict[str, Any]] = []
    cursor: str | None = None
    pages = 0
    while True:
        params = {"after": cursor} if cursor is not None else None
        if params is None:
            resp: Any = _enterprise_request("GET", DEVIN_ENTERPRISE_PLAYBOOKS_PATH, token)
        else:
            resp = _enterprise_request(
                "GET", DEVIN_ENTERPRISE_PLAYBOOKS_PATH, token, params=params
            )
        pages += 1
        playbooks.extend(_response_playbooks(resp))
        if not isinstance(resp, dict) or resp.get("has_next_page") is not True:
            break
        next_cursor = resp.get("end_cursor")
        if next_cursor is None or next_cursor == "":
            _exit_incomplete_list(pages, "no end_cursor")
        next_cursor = str(next_cursor)
        if next_cursor == cursor:
            _exit_incomplete_list(pages, "cursor did not advance")
        if pages >= MAX_PLAYBOOK_LIST_PAGES:
            _exit_incomplete_list(pages, f"page limit {MAX_PLAYBOOK_LIST_PAGES} reached")
        cursor = next_cursor
    print(f"Listed {len(playbooks)} playbook(s) across {pages} page(s).", file=sys.stderr)
    return playbooks


def is_enterprise_playbook_item(playbook: dict[str, Any]) -> bool:
    """Return whether a visible playbook item is enterprise-scoped."""
    access = playbook.get("access_type")
    if access is None:
        access = playbook.get("access")
    if access is not None:
        return str(access).strip().lower() == "enterprise"
    return playbook.get("org_id") in (None, "")


def filter_enterprise_playbooks(
    playbooks: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    """Keep only playbook items that are scoped at the enterprise/account level."""
    return [playbook for playbook in playbooks if is_enterprise_playbook_item(playbook)]


def find_playbook_by_name(playbooks: list[dict[str, Any]], name: str) -> dict[str, Any] | None:
    """Find a playbook by its display name (exact match)."""
    for p in playbooks:
        pname = p.get("name") or p.get("title") or ""
        if pname == name:
            return p
    return None


def _playbook_name(playbook: dict[str, Any]) -> str:
    """Return Devin's display name field for either org or enterprise responses."""
    name = playbook.get("name") or playbook.get("title") or ""
    return str(name)


def _matching_playbooks(playbooks: list[dict[str, Any]], name: str) -> list[dict[str, Any]]:
    return [p for p in playbooks if _playbook_name(p) == name]


def _print_duplicate_title_error(name: str, matches: list[dict[str, Any]]) -> None:
    ids = [p.get("id") or p.get("playbook_id") for p in matches]
    match_lines = "".join(
        f"  {_playbook_id(p) or '?'}  updated_at={p.get('updated_at') or '?'}\n" for p in matches
    )
    print(
        f"ERROR: Multiple playbooks found with name '{name}': "
        f"{', '.join(str(i) for i in ids)}.\n"
        f"{match_lines}"
        f"Operator action required: delete duplicates in Devin's webapp, "
        f"leaving exactly one '{name}' playbook. Then re-run.",
        file=sys.stderr,
    )


def _build_enterprise_payload(
    title: str, content: str, macro: str | None = None, *, clear_macro: bool = False
) -> dict[str, Any]:
    """Build the JSON payload for enterprise CREATE or UPDATE requests.

    Mirrors :func:`_build_payload`: 'macro' is included only when a value is
    provided (macros are no longer set by default — METH-50), or as an explicit
    ``None`` when ``clear_macro`` asks the API to drop a previously-registered
    macro (best-effort; the API honoring an explicit null is unverified)."""
    payload: dict[str, Any] = {"title": title, "body": content}
    if macro is not None:
        payload["macro"] = macro
    elif clear_macro:
        payload["macro"] = None
    return payload


def create_enterprise_playbook(
    token: str,
    title: str,
    content: str,
    macro: str | None = None,
) -> dict[str, Any]:
    """Create a new enterprise playbook.

    Enterprise playbook creation intentionally omits org-only fields such as
    playbook_id; the account-level API stores playbooks by title/body/macro.
    """
    payload = _build_enterprise_payload(title, content, macro)
    return _enterprise_request("POST", DEVIN_ENTERPRISE_PLAYBOOKS_PATH, token, payload)


def get_enterprise_playbook(token: str, playbook_id: str) -> dict[str, Any]:
    """Read back an enterprise playbook by ID."""
    return _enterprise_request(
        "GET",
        f"{DEVIN_ENTERPRISE_PLAYBOOKS_PATH}/{playbook_id}",
        token,
    )


def update_enterprise_playbook(
    token: str,
    playbook_id: str,
    title: str,
    content: str,
    macro: str | None = None,
    *,
    clear_macro: bool = False,
) -> dict[str, Any]:
    """Update an enterprise playbook by ID.

    ``clear_macro`` requests dropping a previously-registered macro (best-effort
    explicit null; see :func:`_build_enterprise_payload`)."""
    payload = _build_enterprise_payload(title, content, macro, clear_macro=clear_macro)
    return _enterprise_request(
        "PUT",
        f"{DEVIN_ENTERPRISE_PLAYBOOKS_PATH}/{playbook_id}",
        token,
        payload,
    )


def _scope_from_environ() -> str:
    return os.environ.get("DEVIN_PLAYBOOK_SCOPE", "enterprise")


def _resolve_scope(cli_scope: str | None) -> str:
    raw_scope = cli_scope if cli_scope is not None else _scope_from_environ()
    scope = raw_scope.strip().lower()
    if not scope:
        scope = "enterprise"
    if scope in RETIRED_PLAYBOOK_SCOPES:
        raise ValueError(
            f"Playbook scope {raw_scope!r} was retired (METH-61): org-scoped registration "
            "and its DEVIN_API_TOKEN are gone. Register with --scope enterprise and "
            "DEVIN_ENTERPRISE_API_TOKEN."
        )
    if scope not in PLAYBOOK_SCOPES:
        raise ValueError(f"DEVIN_PLAYBOOK_SCOPE/--scope must be 'enterprise'. Got: {raw_scope!r}")
    return scope


def _print_discovered_playbooks(playbooks: list[dict[str, Any]]) -> None:
    names = [_playbook_name(p) or "?" for p in playbooks]
    print(f"Found {len(playbooks)} playbook(s); available names: {names}", file=sys.stderr)


def _print_enterprise_discovered_playbooks(
    visible_playbooks: list[dict[str, Any]],
    enterprise_playbooks: list[dict[str, Any]],
) -> None:
    names = [_playbook_name(p) or "?" for p in enterprise_playbooks]
    print(
        f"Found {len(visible_playbooks)} playbook(s) visible to enterprise principal; "
        f"{len(enterprise_playbooks)} enterprise-scoped after filtering.",
        file=sys.stderr,
    )
    print(f"Available enterprise playbook names: {names}", file=sys.stderr)


def _debug_print_matching_scope_metadata(playbooks: list[dict[str, Any]], name: str) -> None:
    if not _debug_enabled():
        return

    candidates = _matching_playbooks(playbooks, name)
    if not candidates:
        return

    print(
        f"DEBUG: Visible matching-title candidate scope metadata for '{name}':",
        file=sys.stderr,
    )
    for playbook in candidates:
        print(
            "DEBUG: "
            f"id={_playbook_id(playbook) or '?'}; "
            f"name={_playbook_name(playbook)!r}; "
            f"access_type={playbook.get('access_type')!r}; "
            f"access={playbook.get('access')!r}; "
            f"org_id={playbook.get('org_id')!r}; "
            f"account_id={playbook.get('account_id')!r}",
            file=sys.stderr,
        )


def _playbook_macro(playbook: dict[str, Any]) -> str | None:
    macro = playbook.get("macro")
    return macro if isinstance(macro, str) else None


def find_macro_conflict(
    playbooks: list[dict[str, Any]], macro: str, target_id: str
) -> dict[str, Any] | None:
    """Return a DIFFERENT playbook already carrying ``macro``, or None.

    Macros must be unique within the org. The playbook being registered
    (identified by ``target_id``, empty for a create) is excluded so that
    re-registering the same playbook is not treated as a self-conflict.

    A missing or empty macro never conflicts — on either side of the comparison.
    With macros retired (METH-50) most playbooks carry no macro, so matching
    ``None`` against ``None`` would report every macro-less playbook as a
    conflict.
    """
    if not macro:
        return None
    for p in playbooks:
        existing = _playbook_macro(p)
        if not existing:
            continue
        if existing == macro and _playbook_id(p) != target_id:
            return p
    return None


def _print_macro_conflict_error(
    macro: str, registering_name: str, conflict: dict[str, Any]
) -> None:
    print(
        f"ERROR: macro {macro!r} is already used by a different playbook "
        f"(id={_playbook_id(conflict) or '?'!r}, name={_playbook_name(conflict)!r}). "
        f"Macros must be unique within the org, so playbook {registering_name!r} "
        f"cannot be registered with the same macro. "
        f"Rename one of the two playbooks (macro derives from the playbook id) "
        f"or remove the conflicting macro in Devin's webapp, then re-run.",
        file=sys.stderr,
    )


def _playbook_id(playbook: dict[str, Any]) -> str:
    playbook_id = playbook.get("playbook_id") or playbook.get("id") or ""
    return str(playbook_id)


def _playbook_body(playbook: dict[str, Any]) -> str | None:
    body = playbook.get("body")
    if body is None:
        body = playbook.get("content")
    return body if isinstance(body, str) else None


def _verify_enterprise_readback(token: str, playbook_id: str, rendered_sha: str) -> int:
    print("Smoke-verifying enterprise registration...", file=sys.stderr)
    readback = get_enterprise_playbook(token, playbook_id)
    readback_content = _playbook_body(readback)
    if readback_content is None:
        print(
            "Smoke-verify PASSED: enterprise get endpoint returned the playbook, "
            "but no body/content field was available for SHA256 readback.",
            file=sys.stderr,
        )
        return 0

    readback_sha = sha256hex(readback_content)
    if readback_sha != rendered_sha:
        print(
            f"ERROR: Enterprise smoke-verify FAILED. "
            f"Rendered SHA256: {rendered_sha}, "
            f"Read-back SHA256: {readback_sha}",
            file=sys.stderr,
        )
        return 1

    print(f"Smoke-verify PASSED. SHA256 match: {rendered_sha}", file=sys.stderr)
    return 0


def _run_auth_smoke(scope: str, token: str) -> int:
    """Verify token authorization with a read-only playbook list request."""
    print(f"Devin playbook scope: {scope}", file=sys.stderr)
    _print_devin_api_root()
    _print_token_fingerprint(scope, token)
    playbooks = list_enterprise_playbooks(token)
    enterprise_playbooks = filter_enterprise_playbooks(playbooks)
    _print_enterprise_discovered_playbooks(playbooks, enterprise_playbooks)
    print(
        f"Devin enterprise auth smoke PASSED; listed {len(playbooks)} visible playbook(s).",
        file=sys.stderr,
    )
    return 0


def _register_enterprise_playbook(
    token: str,
    name: str,
    rendered_content: str,
    rendered_sha: str,
    macro: str | None,
    dry_run: bool,
) -> int:
    if macro is not None:
        print(f"Playbook macro / Jira routing label: {macro}", file=sys.stderr)
    print("Listing enterprise playbooks...", file=sys.stderr)
    playbooks = list_enterprise_playbooks(token)
    enterprise_playbooks = filter_enterprise_playbooks(playbooks)
    _print_enterprise_discovered_playbooks(playbooks, enterprise_playbooks)
    _debug_print_matching_scope_metadata(playbooks, name)

    matches = _matching_playbooks(enterprise_playbooks, name)
    if len(matches) >= 2:
        _print_duplicate_title_error(name, matches)
        return 1
    target = matches[0] if matches else None

    if macro is not None:
        conflict = find_macro_conflict(
            enterprise_playbooks, macro, _playbook_id(target) if target else ""
        )
        if conflict is not None:
            _print_macro_conflict_error(macro, name, conflict)
            return 1

    if target is None:
        print(
            f"No existing enterprise playbook with name '{name}'. Creating new playbook...",
            file=sys.stderr,
        )
        if dry_run:
            print("DRY RUN - would create new enterprise playbook.", file=sys.stderr)
            return 0
        created = create_enterprise_playbook(token, name, rendered_content, macro)
        created_id = _playbook_id(created)
        if not created_id:
            print(
                "ERROR: Could not determine enterprise playbook ID from create response.",
                file=sys.stderr,
            )
            return 1
        print(f"Created enterprise playbook: id={created_id}, title={name}", file=sys.stderr)
        return _verify_enterprise_readback(token, created_id, rendered_sha)

    playbook_id = _playbook_id(target)
    playbook_title: str = target.get("title") or target.get("name") or name
    if not playbook_id:
        print(
            "ERROR: Could not determine enterprise playbook ID from API response.",
            file=sys.stderr,
        )
        return 1
    print(
        f"Found enterprise playbook: id={playbook_id or '?'}; title={playbook_title}; "
        f"matched '{name}'.",
        file=sys.stderr,
    )

    if dry_run:
        print("DRY RUN - skipping enterprise update check.", file=sys.stderr)
        return 0

    existing = target
    existing_content = _playbook_body(existing)
    if existing_content is None:
        existing = get_enterprise_playbook(token, playbook_id)
        existing_content = _playbook_body(existing)

    existing_sha = sha256hex(existing_content) if existing_content is not None else ""
    existing_macro = _playbook_macro(existing)
    body_matches = existing_sha == rendered_sha
    macro_matches = existing_macro == macro
    if body_matches and macro_matches:
        print(
            "Enterprise playbook already matches rendered output (SHA256 identical) "
            "and macro is in sync. Skipping registration.",
            file=sys.stderr,
        )
        return 0

    reasons: list[str] = []
    if not body_matches:
        existing_sha_text = existing_sha if existing_content is not None else "<unavailable>"
        reasons.append(f"content differs (existing SHA256: {existing_sha_text})")
    if not macro_matches:
        reasons.append(f"macro differs (existing: {existing_macro!r}, target: {macro!r})")
    print(f"Update needed: {'; '.join(reasons)}. Updating enterprise playbook...", file=sys.stderr)

    # Retire a legacy macro when this re-registration carries none (METH-50):
    # ask the API to clear it explicitly rather than silently leaving it live.
    clear_macro = macro is None and bool(existing_macro)
    if clear_macro:
        print(
            f"Clearing legacy macro {existing_macro!r} on re-registration "
            "(macros retired — METH-50). Sending explicit null (best-effort).",
            file=sys.stderr,
        )

    update_enterprise_playbook(
        token,
        playbook_id,
        playbook_title,
        rendered_content,
        macro,
        clear_macro=clear_macro,
    )
    print("Enterprise playbook updated successfully.", file=sys.stderr)
    return _verify_enterprise_readback(token, playbook_id, rendered_sha)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--scope",
        default=None,
        help=(
            "Devin playbook store to register into. 'enterprise' is the only supported "
            "value; defaults to DEVIN_PLAYBOOK_SCOPE or 'enterprise' when unset. "
            "'org' is rejected with a retirement message (METH-61)."
        ),
    )
    parser.add_argument(
        "--playbook-id",
        required=True,
        help="Playbook slug (from source body frontmatter playbook_id:).",
    )
    parser.add_argument(
        "--playbook-name",
        default=None,
        help="Display name / title (used only when creating a new playbook).",
    )
    parser.add_argument(
        "--rendered-body",
        default=None,
        help="Path to the rendered playbook markdown file. Required unless --auth-smoke is set.",
    )
    parser.add_argument(
        "--macro",
        default=None,
        help=(
            "DEPRECATED (METH-50) — legacy macro trigger name (e.g. '!meth-router'). "
            "Macros are retired as the routing mechanism: routing is now a plain "
            "repo-name Jira label matched by a per-repo Devin automation rule, and a "
            "macro label is itself a pickup trigger (vendor issue #7). Unset by "
            "default (no macro registered); pass only for a deliberate legacy macro "
            "(logs a warning). A legacy macro on the existing playbook is cleared on "
            "re-registration when this flag is unset."
        ),
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="List playbooks and show what would be updated, but don't write.",
    )
    parser.add_argument(
        "--auth-smoke",
        action="store_true",
        help="Run a read-only auth check against the selected Devin playbook store.",
    )
    args = parser.parse_args()

    # Macros are retired as the routing mechanism (METH-50): routing is now a
    # plain repo-name Jira label matched by a per-repo Devin automation rule, so
    # registration no longer sets a macro by default. A macro label is itself a
    # pickup trigger (any human applying a `!`-label fires a session — vendor
    # issue #7 / RWY-11/RWY-14, 2026-07-21), so an explicit --macro is still
    # honored for the rare deliberate case but warns loudly.
    macro = args.macro
    if macro is not None:
        if not MACRO_PATTERN.match(macro):
            print(
                f"ERROR: macro value must start with '!' followed by letters, digits, "
                f"hyphens, or underscores. Got: {macro!r}",
                file=sys.stderr,
            )
            return 1
        print(
            f"WARNING: --macro {macro!r} was supplied explicitly. Macros are retired "
            f"as the routing mechanism (METH-50): a macro label is itself a Devin "
            f"pickup trigger, which mis-fires pickups (vendor issue #7, RWY-11/RWY-14). "
            f"Routing is now a plain repo-name label matched by a per-repo automation "
            f"rule; only pass --macro if you deliberately need a legacy macro.",
            file=sys.stderr,
        )

    try:
        _resolve_scope(args.scope)
    except ValueError as e:
        print(f"ERROR: {e}", file=sys.stderr)
        return 1

    try:
        enterprise_token = _normalize_token(
            "DEVIN_ENTERPRISE_API_TOKEN",
            os.environ.get("DEVIN_ENTERPRISE_API_TOKEN", ""),
        )
    except ValueError as e:
        print(f"ERROR: {e}", file=sys.stderr)
        return 1

    if args.auth_smoke:
        return _run_auth_smoke("enterprise", enterprise_token)

    print("Devin playbook scope: enterprise", file=sys.stderr)
    _print_devin_api_root()
    _print_token_fingerprint("enterprise", enterprise_token)
    if args.rendered_body is None:
        print(
            "ERROR: --rendered-body is required unless --auth-smoke is set.",
            file=sys.stderr,
        )
        return 1

    rendered_path = args.rendered_body
    try:
        rendered_content = open(rendered_path, encoding="utf-8").read()
    except FileNotFoundError:
        print(f"ERROR: Rendered body file not found: {rendered_path}", file=sys.stderr)
        return 1

    rendered_sha = sha256hex(rendered_content)
    print(f"Rendered body SHA256: {rendered_sha}", file=sys.stderr)
    print(f"Rendered body length: {len(rendered_content)} chars", file=sys.stderr)

    enterprise_slug = args.playbook_id
    enterprise_name = args.playbook_name or enterprise_slug
    return _register_enterprise_playbook(
        token=enterprise_token,
        name=enterprise_name,
        rendered_content=rendered_content,
        rendered_sha=rendered_sha,
        macro=macro,
        dry_run=args.dry_run,
    )


if __name__ == "__main__":
    sys.exit(main())
