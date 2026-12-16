"""Org membership + ownership commands (customer-facing).

`cmpnd org members …` is the owner's delegated membership surface: list
the org's members and remove one (with a leave's effects), list
the GitHub users who auto-joined and are awaiting approval and
admit/decline them (the pull direction), and issue/list/revoke single-use
invite links for teammates you want to add (the push direction — `invite`
prints a URL you share out-of-band; the invitee joins as a member when they
open it and sign in). These hit /api/v1/org/members/* and are authorized by
the calling key's user being the org owner — a non-owner gets a clear 403.

`cmpnd org request-ownership / ownership-requests / withdraw-ownership` are the
self-report ownership surface (narrow-github-oauth-org-scope): declare an org
(by GitHub login) you want to own, list your open claims, or drop one. These
hit /api/v1/org/ownership-requests and are self-scoped to the calling key's
user — no owner check (a platform admin grants ownership from the election
queue; the request is just recorded intent).

`cmpnd org keys list|create|revoke` is your own API-key surface:
list the keys you've minted, mint a new scoped key (the response carries the
one-time token — the server stores only its hash), and revoke one. These hit
/api/v1/org/keys and are self-scoped to the calling key's user — you only ever
see and manage your own keys, bound to your active org (the non-interactive
alternative to `cmpnd login`, which waits for a person to approve in a browser).

`cmpnd org list` and `cmpnd org switch` move between the orgs you belong to,
and `cmpnd org default <org>` makes one the org new sign-ins start in.
A key is bound to one org when it is minted, so the CLI stores one key per org
per endpoint (`cmpnd login --org <org>` or `cmpnd org keys create --org <org>`
adds one) and `switch` picks which stored key later commands use, the way the
web app switches a session's active org. `list` reads
/api/v1/auth/organizations and marks the orgs you hold a key for and the
active one. `switch` needs no network call when the org's key is already
stored. When none is stored for an org you are an approved member of, it
offers to mint one with the current key's scopes (`--mint` skips the
question), stores it and switches to it. `cmpnd org leave` removes your own
membership and drops that org's stored key.

`cmpnd org join <invite link>` joins the org an owner invited you to, the way
opening the link in a browser does, and `cmpnd org create <name>` creates an org
you own (platform admins only). A key stays bound to the org it was minted for,
so `--switch` on either mints a key for the new org with the current key's
non-admin scopes, stores it and switches to it.

Always registered (no env gate); the server is the authority.
"""

from __future__ import annotations

import socket
import sys
import urllib.parse
from argparse import ArgumentParser, _SubParsersAction
from datetime import datetime, timezone
from typing import Any

from cmpnd_ingest.endpoints import Endpoints

from .. import api_client, credentials
from . import top


def register(subparsers: _SubParsersAction[ArgumentParser]) -> None:
    parser = subparsers.add_parser("org", help="Manage your organization")
    sub = parser.add_subparsers(dest="action")

    members = sub.add_parser("members", help="Manage org membership (owner only)")
    msub = members.add_subparsers(dest="members_action")

    members_list = msub.add_parser("list", help="List a page of the org's members and their user ids, owners first")
    members_list.add_argument("--limit", type=int, default=50, help="Members per page, 1 to 200 (default 50)")
    members_list.add_argument("--cursor", help="The next_cursor of the previous page")
    members_list.set_defaults(func=handle_members_list)

    remove = msub.add_parser(
        "remove",
        help="Remove a member from the org, as if they had left it",
        description=(
            "Removes the member's membership, deletes their API keys for this org and moves "
            "their default org to another of theirs. It frees a seat when the org is at its "
            "member limit. You cannot remove yourself: use `cmpnd org leave`."
        ),
    )
    remove.add_argument("user_id", help="Member user id (from `org members list`)")
    remove.set_defaults(func=handle_members_remove)

    pending = msub.add_parser("pending", help="List join requests awaiting your approval")
    pending.set_defaults(func=handle_members_pending)

    approve = msub.add_parser("approve", help="Approve a pending member")
    approve.add_argument("user_id", help="Pending user id (from `org members pending`)")
    approve.set_defaults(func=handle_members_approve)

    reject = msub.add_parser("reject", help="Decline a pending member")
    reject.add_argument("user_id", help="Pending user id (from `org members pending`)")
    reject.set_defaults(func=handle_members_reject)

    invite = msub.add_parser("invite", help="Create a single-use invite link for a teammate")
    invite.add_argument("email", help="The invitee's email (shown in your invite list)")
    invite.set_defaults(func=handle_members_invite)

    invites = msub.add_parser("invites", help="List the invites you've issued")
    invites.set_defaults(func=handle_members_invites)

    revoke = msub.add_parser("revoke", help="Revoke an outstanding invite")
    revoke.add_argument("invite_id", help="Invite id (from `org members invites`)")
    revoke.set_defaults(func=handle_members_revoke)

    request = sub.add_parser("request-ownership", help="Self-report a GitHub org you want to own")
    request.add_argument("github_login", help="The org's GitHub login (e.g. acme)")
    request.set_defaults(func=handle_request_ownership)

    requests = sub.add_parser("ownership-requests", help="List your open ownership requests")
    requests.set_defaults(func=handle_ownership_requests)

    withdraw = sub.add_parser("withdraw-ownership", help="Withdraw one of your ownership requests")
    withdraw.add_argument("github_login", help="The org's GitHub login (e.g. acme)")
    withdraw.set_defaults(func=handle_withdraw_ownership)

    org_list = sub.add_parser(
        "list", help="List your organizations with their stored keys, active org and saved default"
    )
    org_list.set_defaults(func=handle_list)

    switch = sub.add_parser("switch", help="Use the stored key for another of your organizations")
    switch.add_argument("org", help="Organization slug or id (from `org list`)")
    switch.add_argument(
        "--mint",
        action="store_true",
        help="When no key is stored for the org, mint one with the current key's scopes without asking",
    )
    switch.set_defaults(func=handle_switch, _skip_resolve_config=True)

    join = sub.add_parser("join", help="Join an organization from an invite link")
    join.add_argument("invite", help="The invite link (…/auth/invite/<token>) or its token")
    join.add_argument(
        "--switch", action="store_true", help="Mint a key for the org you joined, store it and switch to it"
    )
    join.set_defaults(func=handle_join)

    create = sub.add_parser("create", help="Create an organization you own (platform admins only)")
    create.add_argument("name", help="The organization's name")
    create.add_argument("--github-org", help="Link the org to a GitHub organization login, for auto-join")
    create.add_argument("--switch", action="store_true", help="Mint a key for the new org, store it and switch to it")
    create.set_defaults(func=handle_create)

    leave = sub.add_parser("leave", help="Leave one of your organizations and drop its stored key")
    leave.add_argument("org", help="Organization slug or id (from `org list`)")
    leave.set_defaults(func=handle_leave)

    default = sub.add_parser(
        "default",
        help="Make one of your organizations the one new sign-ins start in",
        description=(
            "Makes the organization your default: a new sign-in on the web, and `cmpnd login` without "
            "--org, starts there. You must be an approved member. It changes no stored key: "
            "`cmpnd org switch` picks which one later commands use."
        ),
    )
    default.add_argument("org", help="Organization slug or id (from `org list`)")
    default.set_defaults(func=handle_default)

    keys = sub.add_parser("keys", help="Manage your organization's API keys")
    ksub = keys.add_subparsers(dest="keys_action")

    keys_list = ksub.add_parser("list", help="List the org's API keys")
    keys_list.set_defaults(func=handle_keys_list)

    keys_create = ksub.add_parser("create", help="Mint a new scoped API key")
    keys_create.add_argument("name", help="A label for the key")
    keys_create.add_argument(
        "--scope",
        dest="scopes",
        action="append",
        required=True,
        help="A scope to grant (repeat for multiple)",
    )
    keys_create.add_argument(
        "--org",
        help="Bind the key to another organization you belong to (slug or id), and store it as that org's key",
    )
    keys_create.set_defaults(func=handle_keys_create)

    keys_revoke = ksub.add_parser("revoke", help="Revoke an API key")
    keys_revoke.add_argument("key_id", help="API key id (from `org keys list`)")
    keys_revoke.set_defaults(func=handle_keys_revoke)


def _learn_unresolved_org(addresses: Endpoints) -> None:
    """Record the org of a stored key saved before keys were kept per org.

    Such a key has no org id, so it cannot be switched to or marked in a
    listing until ``/api/v1/auth/me`` names its org. Recording it never
    changes which key commands use and never removes a stored key. A failure leaves it as it was; the command
    goes on with the keys whose org is known.
    """
    endpoint = addresses.app
    key = credentials.unresolved_key(endpoint)
    if not key or credentials.unresolved_org(endpoint):
        return
    try:
        info = api_client.ApiClient(key, addresses).get("/api/v1/auth/me")
    except api_client.CliError as exc:
        print(f"Warning: could not look up the organization of the stored key: {exc}", file=sys.stderr)
        return
    if isinstance(info, dict):
        credentials.bind_unresolved_org(endpoint, key, info.get("organization"))


def _memberships(client: api_client.ApiClient) -> list[dict[str, Any]]:
    body = client.get("/api/v1/auth/organizations")
    rows = body.get("organizations") if isinstance(body, dict) else None
    return [r for r in rows if isinstance(r, dict)] if isinstance(rows, list) else []


def handle_list(client: api_client.ApiClient, args: Any) -> Any:
    endpoint = client._endpoint
    rows = _memberships(client)
    # The listing marks the calling key's org, which is exactly what a stored
    # key without a recorded org is missing.
    for row in rows:
        if row.get("key_org") is True:
            credentials.bind_unresolved_org(endpoint, client._api_key, row)
    _learn_unresolved_org(client.endpoints)
    stored = {k.org_id for k in credentials.stored_keys(endpoint)}
    # `active` is the org of the key commands actually use. With --api-key or
    # CMPND_API_KEY set that is the override's org (key_org), not the stored
    # pointer, which the override ignores.
    if api_client.credential_override(args):
        out = [{**row, "key_stored": row.get("id") in stored, "active": row.get("key_org") is True} for row in rows]
    else:
        active = credentials.active_org(endpoint)
        out = [{**row, "key_stored": row.get("id") in stored, "active": row.get("id") == active} for row in rows]
    return {"organizations": out, "total": len(out)}


def _no_key_stored(label: str, endpoint: str, target: str) -> api_client.CliError:
    return api_client.CliError(
        f"No key is stored for {label} on {endpoint}. Run {top.hint_login(target)} to store one."
    )


def _switch_to_stored(endpoint: str, target: str) -> bool:
    for key in credentials.stored_keys(endpoint):
        if target in (key.org_id, key.org_slug):
            credentials.switch(endpoint, key.org_id)
            print(f"Switched to {key.org_name or key.org_slug or key.org_id} ({key.org_id}) on {endpoint}")
            return True
    return False


def handle_switch(_unused_client: api_client.ApiClient | None, args: Any) -> None:
    addresses = api_client.resolve_endpoints(args)
    endpoint = addresses.app
    api_client.require_home_org(endpoint)
    target: str = args.org
    # An override wins over the stored keys, so moving the pointer would
    # change nothing that later commands do; say so instead of claiming it did.
    override = api_client.credential_override(args)
    if override:
        raise api_client.CliError(
            f"{override} is set, and it takes precedence over stored keys, so switching would not change "
            f"which key commands use. Unset {override} to use the stored key for '{target}'."
        )

    # A stored key already names its org's id and slug, so switching among
    # stored keys needs no network call.
    if _switch_to_stored(endpoint, target):
        return
    # A legacy key's org is unknown until the server names it; it may be the
    # target.
    if credentials.unresolved_key(endpoint):
        _learn_unresolved_org(addresses)
        if _switch_to_stored(endpoint, target):
            return

    # No stored key matches: say whether that is because the org is yours but
    # has no key yet, or because it is not yours.
    try:
        api_key, _ = api_client.resolve_config(args)
    except api_client.CliError:
        raise _no_key_stored(f"'{target}'", endpoint, target) from None
    client = api_client.ApiClient(api_key, addresses)
    for row in _memberships(client):
        if target in (row.get("id"), row.get("slug")):
            _mint_and_switch(client, row, target, ask=not getattr(args, "mint", False))
            return
    raise api_client.CliError(f"You are not a member of an organization '{target}' on {endpoint}.")


def _mint_and_switch(client: api_client.ApiClient, row: dict[str, Any], target: str, *, ask: bool) -> None:
    """Mint a key for a member org that has none stored, store it and switch.

    The request names no scopes, so serve grants the calling key's own
    non-admin scopes and the new key is never broader than the one in use.
    serve refuses with 400 or 403 when the calling key cannot mint, and the
    `cmpnd login --org` is then the way to get the key.
    """
    endpoint = client._endpoint
    label = str(row.get("name") or row.get("slug") or target)
    if row.get("approved") is False:
        raise api_client.CliError(
            f"Your membership in {label} is not approved yet, so no key can be minted for it. "
            "An owner of the org approves it."
        )
    if ask:
        if not sys.stdin.isatty():
            raise api_client.CliError(
                f"No key is stored for {label} on {endpoint}. Run {top.hint_org_switch(target, mint=True)} "
                f"to mint one with the current key's scopes, or {top.hint_login(target)}."
            )
        try:
            answer = input(f"No key is stored for {label}. Mint one with the current key's scopes? [Y/n] ")
        except EOFError:
            # Ctrl-D at the prompt declines.
            print(file=sys.stderr)
            answer = "n"
        if answer.strip().lower() not in ("", "y", "yes"):
            raise _no_key_stored(label, endpoint, target)

    hostname = socket.gethostname() or "unknown"
    name = f"CLI: {hostname} {datetime.now(timezone.utc).strftime('%Y-%m-%d')}"
    try:
        created = client.post("/api/v1/org/keys", json={"name": name, "org_id": row.get("id") or target})
    except api_client.CliError as exc:
        if exc.status_code in (400, 403):
            raise api_client.CliError(
                f"The current key could not mint a key for {label}: {exc}. Run {top.hint_login(target)} to store one."
            ) from exc
        raise
    token = created.get("token") if isinstance(created, dict) else None
    org_id = created.get("org_id") if isinstance(created, dict) else None
    if not isinstance(token, str) or not token or not isinstance(org_id, str) or not org_id:
        raise api_client.CliError(f"The response did not include a key for {label}. Nothing was stored.")
    name_out = created.get("org_name")
    slug_out = created.get("org_slug")
    credentials.save(
        endpoint,
        token,
        org_id=org_id,
        org_name=name_out if isinstance(name_out, str) else None,
        org_slug=slug_out if isinstance(slug_out, str) else None,
    )
    print(f"Minted a key for {name_out or slug_out or org_id} ({org_id}) and switched to it on {endpoint}")


def _say_active_moved(endpoint: str, moved_to: str | None) -> None:
    if moved_to:
        k = {k.org_id: k for k in credentials.stored_keys(endpoint)}.get(moved_to)
        name = (k.org_name or k.org_slug) if k else None
        print(f"Now using the stored key for {name or moved_to}.")
    else:
        print(
            "No other key is stored for this endpoint. "
            f"Run {top.hint_login()} or {top.hint_org_switch('<org>')} to choose one."
        )


def handle_leave(client: api_client.ApiClient, args: Any) -> None:
    endpoint = client._endpoint
    target: str = args.org
    # Record a legacy key's org first, so that if it is the org being left its
    # key is dropped with it below.
    _learn_unresolved_org(client.endpoints)
    result = client.delete(f"/api/v1/auth/organizations/{urllib.parse.quote(target, safe='')}/membership")
    left = result.get("left") if isinstance(result, dict) else None
    left = left if isinstance(left, dict) else {}
    left_id = left.get("id")
    label = left.get("name") or left.get("slug") or left_id or target
    print(f"Left {label} on {endpoint}.")
    if not isinstance(left_id, str) or not left_id:
        return
    default_org = result.get("default_org_id") if isinstance(result, dict) else None
    fallback = default_org if isinstance(default_org, str) else None
    was_active = credentials.active_org(endpoint) == left_id
    removed, moved_to = credentials.remove_org(endpoint, left_id, fallback)
    if removed:
        # A key bound to an org you no longer belong to stops working, so it
        # has nothing left to do in the store.
        print(f"Removed the stored key for {label}.")
    if was_active:
        _say_active_moved(endpoint, moved_to)

    # The legacy key used for this call may still have no recorded org (its
    # lookup above failed). If the server now refuses it, it was bound to the
    # org just left: drop it rather than keep a key every command would fail on.
    unresolved = credentials.unresolved_key(endpoint)
    if unresolved and unresolved == client._api_key:
        try:
            api_client.ApiClient(unresolved, client.endpoints).get("/api/v1/auth/me")
        except api_client.CliError as exc:
            if exc.status_code != 401:
                return
            dropped, moved = credentials.drop_unresolved(endpoint, unresolved, fallback)
            if dropped:
                print(f"Removed the stored key {credentials.masked(unresolved)}, which the server no longer accepts.")
                _say_active_moved(endpoint, moved)


def handle_default(client: api_client.ApiClient, args: Any) -> Any:
    """Make ``args.org`` the caller's default org, and answer it as ``{"default": {id, name, slug}}``.

    ``args.org`` is a slug or an id, as for ``org switch`` and ``org leave``. The route takes the org's
    id alone, so a slug resolves against the caller's memberships first. One that matches none goes to
    the route as given, which answers that the caller is not a member.
    """
    target: str = args.org
    org_id = next(
        (
            str(row["id"])
            for row in _memberships(client)
            if target in (row.get("id"), row.get("slug")) and row.get("id")
        ),
        target,
    )
    return client.post(f"/api/v1/auth/organizations/{urllib.parse.quote(org_id, safe='')}/default")


def _invite_token(invite: str) -> str:
    """The token of an invite link, or ``invite`` itself when it is a bare token."""
    path = urllib.parse.urlsplit(invite.strip()).path
    marker = "/auth/invite/"
    if marker in path:
        return path.split(marker, 1)[1].split("/", 1)[0]
    return invite.strip()


def _work_in(client: api_client.ApiClient, organization: dict[str, Any], switch: bool) -> None:
    """Mint and switch to a key for ``organization`` when asked, else say how."""
    org_id = organization.get("id")
    if not isinstance(org_id, str) or not org_id:
        return
    label = str(organization.get("name") or organization.get("slug") or org_id)
    if switch:
        _mint_and_switch(client, {**organization, "approved": True}, org_id, ask=False)
        return
    print(
        f"Your current key stays bound to its own organization. Run {top.hint_org_switch(org_id, mint=True)} "
        f"to work in {label}.",
        file=sys.stderr,
    )


def handle_join(client: api_client.ApiClient, args: Any) -> Any:
    token = _invite_token(args.invite)
    if not token:
        raise api_client.CliError("The invite link names no token. Copy the whole link the owner sent.")
    joined = client.post("/api/v1/auth/invites/redeem", json={"token": token})
    organization = joined.get("organization") if isinstance(joined, dict) else None
    if isinstance(organization, dict):
        _work_in(client, organization, getattr(args, "switch", False))
    return joined


def handle_create(client: api_client.ApiClient, args: Any) -> Any:
    body: dict[str, Any] = {"name": args.name}
    if getattr(args, "github_org", None):
        body["github_org"] = args.github_org
    created = client.post("/api/v1/auth/organizations", json=body)
    if isinstance(created, dict):
        _work_in(client, created, getattr(args, "switch", False))
    return created


def handle_members_pending(client: api_client.ApiClient, _args: Any) -> Any:
    return client.get("/api/v1/org/members/pending")


def handle_members_list(client: api_client.ApiClient, args: Any) -> Any:
    params = {"limit": str(args.limit)}
    if args.cursor:
        params["cursor"] = args.cursor
    return client.get("/api/v1/org/members", params=params)


def handle_members_remove(client: api_client.ApiClient, args: Any) -> Any:
    # 204 No Content → delete() returns None; synthesize a confirmation.
    client.delete(f"/api/v1/org/members/{urllib.parse.quote(args.user_id, safe='')}")
    return {"removed": args.user_id}


def handle_members_approve(client: api_client.ApiClient, args: Any) -> Any:
    # 204 No Content → post() returns None; synthesize a confirmation so the
    # CLI prints something actionable instead of a bare `null`.
    client.post(f"/api/v1/org/members/{args.user_id}/approve")
    return {"approved": args.user_id}


def handle_members_reject(client: api_client.ApiClient, args: Any) -> Any:
    client.post(f"/api/v1/org/members/{args.user_id}/reject")
    return {"rejected": args.user_id}


def handle_members_invite(client: api_client.ApiClient, args: Any) -> Any:
    # The response carries the single-use invite_url — the server stores only
    # its hash, so this is the one time the link is shown. Print it as-is for
    # the owner to copy and share (no mailer yet).
    return client.post("/api/v1/org/members/invites", json={"email": args.email})


def handle_members_invites(client: api_client.ApiClient, _args: Any) -> Any:
    return client.get("/api/v1/org/members/invites")


def handle_members_revoke(client: api_client.ApiClient, args: Any) -> Any:
    # 204 No Content → delete() returns None; synthesize a confirmation.
    client.delete(f"/api/v1/org/members/invites/{args.invite_id}")
    return {"revoked": args.invite_id}


def handle_request_ownership(client: api_client.ApiClient, args: Any) -> Any:
    # 204 No Content → post() returns None; synthesize a confirmation.
    client.post("/api/v1/org/ownership-requests", json={"github_login": args.github_login})
    return {"requested": args.github_login}


def handle_ownership_requests(client: api_client.ApiClient, _args: Any) -> Any:
    return client.get("/api/v1/org/ownership-requests")


def handle_withdraw_ownership(client: api_client.ApiClient, args: Any) -> Any:
    client.post(f"/api/v1/org/ownership-requests/{args.github_login}/withdraw")
    return {"withdrawn": args.github_login}


def handle_keys_list(client: api_client.ApiClient, _args: Any) -> Any:
    return client.get("/api/v1/org/keys")


def handle_keys_create(client: api_client.ApiClient, args: Any) -> Any:
    # The response carries the one-time key token — the server stores only its
    # hash, so this is the single moment it's shown. Pass it straight through.
    body: dict[str, Any] = {"name": args.name, "scopes": args.scopes}
    target = getattr(args, "org", None)
    if not target:
        return client.post("/api/v1/org/keys", json=body)
    body["org_id"] = target
    endpoint = client._endpoint
    # Saving replaces the key stored for the org, which stays active on the
    # server, so the command names it. Read the stored keys before the key is
    # created: reading can rewrite a legacy credentials file, and a failure
    # must stop the command while nothing exists on the server yet.
    try:
        stored = credentials.stored_keys(endpoint, strict=True)
    except credentials.CredentialsUnreadable as exc:
        raise api_client.CliError(f"No key was created. {exc}") from exc
    except OSError as exc:
        raise api_client.CliError(
            f"No key was created, because the stored credentials could not be read ({exc})."
        ) from exc
    created = client.post("/api/v1/org/keys", json=body)
    # A key for another org is exactly what the per-org store holds, so keep it
    # as that org's key. The active org does not change: `org switch` does that.
    token = created.get("token") if isinstance(created, dict) else None
    org_id = created.get("org_id") if isinstance(created, dict) else None
    if not (isinstance(token, str) and token and isinstance(org_id, str) and org_id):
        return created
    name = created.get("org_name")
    slug = created.get("org_slug")
    label = name or slug or org_id
    try:
        credentials.save(
            endpoint,
            token,
            org_id=org_id,
            org_name=name if isinstance(name, str) else None,
            org_slug=slug if isinstance(slug, str) else None,
            activate=False,
        )
    except OSError as exc:
        # The server shows the key once and keeps only its hash. The output
        # below still has it, so say it was not stored and how to revoke it.
        print(
            f"Warning: the key for {label} was created but could not be stored ({exc}). "
            "It is shown below once. Pass it as CMPND_API_KEY or --api-key, or revoke it with "
            f"`{top.hint_org_keys('revoke', str(created.get('id', 'KEY_ID')))}`.",
            file=sys.stderr,
        )
        return created
    print(
        f"Stored the key for {label} on {endpoint}. Run {top.hint_org_switch(str(slug or org_id))} to use it.",
        file=sys.stderr,
    )
    # The org's id comes from the server, so a stored key matches whether the
    # user named the org by slug or by id.
    previous = next((k for k in stored if k.org_id == org_id and k.api_key != token), None)
    if previous is not None:
        replaced = credentials.masked(previous.api_key)
        created["replaced_stored_key"] = replaced
        print(
            f"This key replaces the stored key {replaced} for {label}. That key still works. "
            f"Find its id with `{top.hint_org_keys('list')}` and revoke it with "
            f"`{top.hint_org_keys('revoke', 'KEY_ID')}`.",
            file=sys.stderr,
        )
    return created


def handle_keys_revoke(client: api_client.ApiClient, args: Any) -> Any:
    # 204 No Content → delete() returns None; synthesize a confirmation.
    client.delete(f"/api/v1/org/keys/{args.key_id}")
    return {"revoked": args.key_id}
