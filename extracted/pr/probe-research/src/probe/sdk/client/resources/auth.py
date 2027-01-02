"""AuthResource (client.auth, typed reads) and AuthMixin, Client's methods: sign-in, tokens, run
tokens, client installations and credential grants
(twins: app/accounts/auth, app/capture/clients/installations)."""

from __future__ import annotations
from ....generated.sdk_models import ClientInstallationsOut, ServiceTokenOut, TokenOut
from ..resource import Resource
import os
import sys
import warnings
from urllib.parse import quote

from probe.generated.api_paths import (
    CLIENT_INSTALLATIONS,
    CLIENT_INSTALLATIONS_CURRENT_CAPABILITIES,
    CLIENT_INSTALLATIONS_CURRENT_CAPTURE_BY_SOURCE,
    CLIENT_INSTALLATIONS_CURRENT_CAPTURE_CREDENTIAL,
    CLIENT_INSTALLATIONS_CURRENT_COMPANION_CREDENTIAL,
    CLIENT_INSTALLATIONS_CURRENT_MACHINE_KEY,
    CLIENT_INSTALLATIONS_CURRENT_NAME,
    CLIENT_INSTALLATIONS_RETIRE,
    CLIENT_INSTALLATION_CREDENTIALS_CURRENT,
    CLIENT_INSTALLATION_CREDENTIAL_ATTACHMENT_GRANTS,
    ME,
    PROJECT_TOKENS,
    RUN_TOKENS,
    RUN_TOKENS_END,
    RUN_TOKENS_EXTEND,
    RUN_TOKENS_REVOKE,
    SERVICE_TOKENS,
    TOKEN,
    TOKENS,
    TOKENS_CURRENT,
    TOKEN_EXTEND,
)


class AuthMixin:
    """Part of Client: its methods run with `self` the Client; compose() folds them into Client."""

    # -- identity / auth ----------------------------------------------------
    def ensure_authenticated(self, *, interactive: bool | None = None) -> bool:
        """Make sure a user token exists, minting one via the browser device flow
        when a human can approve it.

        The interactive path runs only when stdin+stderr are TTYs and
        ``PROBE_AUTO_LOGIN`` is not ``0`` (or when ``interactive=True`` forces it).
        On success the token is persisted to the same config file the wizard's
        sign-in writes, so the browser round-trip happens once per machine. Returns
        True when a token is available; False leaves the transport to raise its normal
        ``AuthError`` on first use (the crisp headless/CI behavior)."""
        if self.settings.token:
            return True
        if interactive is None:
            interactive = (
                os.environ.get("PROBE_AUTO_LOGIN", "1") != "0"
                and sys.stdin.isatty()
                and sys.stderr.isatty()
            )
        if not interactive:
            return False
        from ...settings.key_home import check_move, drop_left_keys
        from ...settings.settings import ensure_this_device_id, load_context, save_machine_sign_in
        from ...settings.device import DeviceLoginError, device_login

        check_move(self.settings.base_url, key="")
        print(
            f"no Probe token found — opening {self.settings.base_url} for browser approval…",
            file=sys.stderr,
        )

        def _show(prompt) -> None:
            print(f"  visit: {prompt.verification_uri_complete}", file=sys.stderr)
            print(f"  code:  {prompt.user_code}", file=sys.stderr)

        try:
            token = device_login(self.settings.base_url, on_prompt=_show)
        except DeviceLoginError as exc:
            warnings.warn(f"automatic device login failed: {exc}", stacklevel=2)
            return False
        drop_left_keys(self.settings, load_context())
        save_machine_sign_in(ensure_this_device_id(), token, {"base_url": self.settings.base_url},
                             is_minted_here=True)
        # Settings is shared with the transport; mutating it authenticates both.
        self.settings.token = token
        print("logged in — token saved for future runs", file=sys.stderr)
        return True

    def me(self) -> dict:
        # /v1/me (not the session-only /auth/me): resolves through the unified
        # door, so a `probe_pat` or OAuth token identifies its own tenant/role.
        return self.transport.get(ME)

    def logout(self) -> dict:
        """Release the calling token from THIS machine.

        Device-aware on a current backend: the transport sends `X-Probe-Device`,
        so the server unbinds the credential from this machine and revokes it
        only when no other live device still holds it. That is what stops
        reauthorizing one laptop from signing another one out when both were
        using the same shared PAT.

        Returns `{revoked, detached, still_used_by}` so the caller can report
        what actually happened. An older backend answers 204 with no body, which
        arrives as `{}` -- callers must treat a missing `revoked` key as "this
        server could not tell me", never as "nothing happened".
        """
        return self.transport.delete(TOKENS_CURRENT) or {}

    # -- tokens -------------------------------------------------------------
    def list_tokens(self) -> list[dict]:
        """My live (unrevoked) tokens. Secrets are never returned — only
        ``token_prefix``, which is what a human matches against."""
        return self.transport.get(TOKENS)

    def create_token(
        self,
        name: str,
        *,
        scopes: list[str] | None = None,
        open_browser: bool = True,
        on_prompt=None,
    ) -> dict:
        """Mint a named token through the browser device flow.

        NOT ``POST /v1/tokens``: that route is session-only by design, so it 403s
        for a token-authenticated CLI. The device flow reaches the same minter with
        a human approving in the browser, which is what the invariant "a leaked
        token must not be able to mint more tokens" is protecting.

        Returns ``TokenCreated``; ``["token"]`` is the plaintext secret and this is
        the only time it exists. Callers must show it once and never persist it.
        """
        from ...settings.device import device_authorize

        # A named token is for another machine or a job: it must not take this
        # machine's device slot, or minting it signs this machine out. It is THIS
        # person's key, so the request carries this CLI's own key: only the same
        # account and team may approve it (control/098), never whoever the browser
        # happens to be signed in as.
        return device_authorize(
            self.settings.base_url,
            scopes=scopes,
            token_name=name,
            bind_device=False,
            open_browser=open_browser,
            on_prompt=on_prompt,
            bearer=self.settings.token or None,
        )

    # -- team API keys (probe_svc_, read-only, the team's) --------------------
    def create_team_key(self, name: str, *, should_open_browser: bool = True, on_prompt=None) -> dict:
        """Ask for a team API key named ``name``; an owner or admin approves it in the browser.

        Starts the device flow with the ``team_key`` grant alone (the server refuses it beside
        another). The key is read-only, reads as its approver and expires in 90 days; revoke
        it in Settings → Access. Returns the exchange answer: ``["grants"][0]`` is
        ``{"grant": "team_key", "token": "probe_svc_…", "token_id"}``; the secret exists once.
        """
        from ...settings.device import device_authorize

        # A team's key, not this machine's: it must not take or release a device slot.
        return device_authorize(
            self.settings.base_url,
            scopes=["read"],
            grants=["team_key"],
            token_name=name,
            bind_device=False,
            open_browser=should_open_browser,
            on_prompt=on_prompt,
        )

    def list_team_keys(self) -> list[dict]:
        """The team's live API keys (``GET /v1/service-tokens``): names and prefixes, never secrets."""
        return self.transport.get(SERVICE_TOKENS)

    def create_project_token(self, project_id: str, *, name: str, ttl_seconds: int) -> dict:
        """``POST /v1/projects/{project_id}/tokens`` -- an SDK key: a ``probe_pat_`` that writes to this project
        only, reads what its maker reads and expires ``ttl_seconds`` from now (60 s to 365 days). Minted with this
        CLI's own key, no browser; revoking that key also revokes this one. Returns ``{id, name, token,
        project_id, expires_at, ...}``; ``["token"]`` exists this once. Not retried: a lost reply mints nothing
        anyone sees, a retry would mint a second key."""
        return self.transport.post(
            PROJECT_TOKENS.format(project_ref=quote(project_id, safe='')),
            json_body={"name": name, "ttl_seconds": int(ttl_seconds)},
        )

    def extend_token(self, token_id: str, *, ttl_seconds: int) -> dict:
        """``POST /v1/tokens/{id}/extend`` -- one of my SDK keys now expires ``ttl_seconds`` from now, even if it
        had expired: the same key, so what a job queued under it still sends. Returns the key as listed. A
        ``token_id`` that is no uuid raises ValueError before any request, without repeating it (a secret pasted
        there by mistake would otherwise land in the URL and the server's access log)."""
        from uuid import UUID

        try:
            canonical = str(UUID(token_id))
        except (AttributeError, TypeError, ValueError):
            raise ValueError("token_id is not an SDK key's id (a uuid)") from None
        return self.transport.post(TOKEN_EXTEND.format(token_id=canonical), json_body={"ttl_seconds": int(ttl_seconds)})

    def revoke_token(self, token_id: str) -> None:
        """Revoke a token by id. Your own: any writer. A teammate's: needs a
        browser session AND owner/admin, so it 403s from the CLI (by design)."""
        self.transport.delete(TOKEN.format(token_id=token_id))

    # -- per-run tokens (a remote job's credential, one run only) ------------
    def mint_run_token(self, run_id: str, *, ttl_seconds: int | None = None) -> dict:
        """``POST /v1/runs/{id}/tokens`` -- a ``probe_run_`` token that records this
        run and nothing else, for a job on another machine. It lives while the run is
        alive (30 days after its last beat, at most 365 days); ``ttl_seconds`` is sent
        only when named and a current server ignores it. Minting again never shortens
        an earlier token's. A 429, 502, 503, 504 or lost reply is sent again: a few quick times, or for
        the whole budget inside `patience` (A18: one failed mint left a Ray launch's workers recording
        nothing). Any other 5xx is not. A token minted by a lost reply is seen by nobody.
        Returns ``{token, run_id, expires_at, ttl_seconds, gen}``."""
        body = {} if ttl_seconds is None else {"ttl_seconds": int(ttl_seconds)}
        return self.transport.post(RUN_TOKENS.format(run_ref=run_id), json_body=body, idempotent=True)

    def extend_run_tokens(self, run_id: str, *, ttl_seconds: int) -> dict:
        """``POST /v1/runs/{id}/tokens/extend`` -- kept for old callers: a current server
        changes nothing (a run's tokens live while it is alive) and answers their state."""
        return self.transport.post(
            RUN_TOKENS_EXTEND.format(run_ref=run_id), json_body={"ttl_seconds": int(ttl_seconds)}
        )

    def revoke_run_tokens(self, run_id: str) -> dict:
        """``POST /v1/runs/{id}/tokens/revoke`` -- every token minted for this run
        so far stops at its next request."""
        return self.transport.post(RUN_TOKENS_REVOKE.format(run_ref=run_id), json_body={})

    def end_run_token(self, run_id: str, *, session_id: str, write_epoch: int) -> dict:
        """``POST /v1/runs/{id}/tokens/end`` (audit 12-13 T3b): the run token this client sends stops, when this
        job (its lease ``session_id`` on ``write_epoch``) was the run's last writer. ``{"result": ...}``; sent once."""
        from ...delivery.transport.deadlines import disable_retries

        with disable_retries():
            return self.transport.post(
                RUN_TOKENS_END.format(run_ref=run_id),
                json_body={"session_id": str(session_id), "write_epoch": int(write_epoch)},
            ) or {}

    def run_token_state(self, run_id: str) -> dict:
        """``GET /v1/runs/{id}/tokens`` -- when this run's tokens expire. Never a token."""
        return self.transport.get(RUN_TOKENS.format(run_ref=run_id))

    # -- client installations ----------------------------------------------
    def register_client_capabilities(
        self,
        *,
        schema_version: int = 2,
        auto_update: str,
        tracking: str,
        capture: str,
        transcript_state: str | None = None,
        transcript_off_by: str | None = None,
        transcript_off_at: str | None = None,
    ) -> dict:
        """Replace the complete allowlisted snapshot for this token's install.

        The token identifies the installation; no token or installation id is
        accepted in the body. The schema deliberately carries only coarse
        tri-states, never paths, commands, environment variables, or secrets.

        v2 replaced v1's `mcp`/`skills` pair with a single `tracking` -- they
        were always written from one boolean -- and added `capture`, which v1
        could not report at all. The server still accepts v1 from clients in the
        field and reads their capture as `unknown`. v3 adds why transcripts are
        not uploading (control/080); its fields go only with `schema_version=3`.
        """
        body = {
            "schema_version": schema_version,
            "auto_update": auto_update,
            "tracking": tracking,
            "capture": capture,
        }
        if schema_version >= 3:
            body.update(
                transcript_state=transcript_state,
                transcript_off_by=transcript_off_by,
                transcript_off_at=transcript_off_at,
            )
        return self.transport.put(CLIENT_INSTALLATIONS_CURRENT_CAPABILITIES, body)

    def name_client_installation(self, *, hostname: str) -> dict:
        """Name this token's installation after the machine it runs on.

        Sends the BARE hostname, not a label: the machine's name is a fact the
        client observes, and how it is rendered is the server's convention. Two
        callers composing their own label is how one laptop comes to appear
        under two spellings.

        The server replaces only names it generated itself, so a device someone
        named deliberately is left alone; `renamed` in the response says which
        happened. A backend that predates this route 404s, which the caller
        treats as "nothing to do".
        """
        return self.transport.put(
            CLIENT_INSTALLATIONS_CURRENT_NAME,
            {"hostname": hostname},
        )

    def create_credential_attachment_grant(self, installation_id: str) -> dict:
        """Mint a short-lived installation join grant with the linked API PAT."""
        return self.transport.post(
            CLIENT_INSTALLATION_CREDENTIAL_ATTACHMENT_GRANTS.format(installation_id=installation_id)
        )

    def attach_current_credential(self, installation_id: str, *, grant: str) -> dict:
        """Consume an API-minted join grant using this read-only MCP PAT."""
        return self.transport.put(
            CLIENT_INSTALLATION_CREDENTIALS_CURRENT.format(installation_id=installation_id),
            {"grant": grant},
        )

    def mint_companion_credential(self) -> dict:
        """The Probe daemon's key for THIS installation, minted with its own
        `api` credential (no browser). Answers one approval-exchange grant
        entry: `{"grant": "companion", "token", "token_id"}`."""
        return self.transport.post(CLIENT_INSTALLATIONS_CURRENT_COMPANION_CREDENTIAL)

    def mint_capture_credential(self, source: str) -> dict:
        """One coding agent's capture key for THIS installation, minted with its
        own `api` credential (no browser). Answers one approval-exchange grant
        entry: `{"grant": "capture", "token", "device_id", "capture_source"}`."""
        return self.transport.post(
            CLIENT_INSTALLATIONS_CURRENT_CAPTURE_CREDENTIAL, {"source": source}
        )

    def set_capture_setting(self, source: str, state: str) -> dict:
        """Turn one coding agent's transcripts `on` or `off` for THIS machine, with its own `api`
        credential and `X-Probe-Device`; no key is cancelled. 400 without a machine id, 403
        `other_machine` from a copy of the key, 404 from an older server or a key with no machine."""
        return self.transport.put(
            CLIENT_INSTALLATIONS_CURRENT_CAPTURE_BY_SOURCE.format(source=source),
            {"state": state},
        )

    def get_capture_setting(self, source: str) -> dict:
        """One coding agent's transcripts setting on THIS machine: `{state, legacy_key_owner,
        last_machine_key_upload_at, ...}` (`X-Probe-Device` names the machine). 404 from an older server."""
        return self.transport.get(CLIENT_INSTALLATIONS_CURRENT_CAPTURE_BY_SOURCE.format(source=source))

    def upgrade_machine_key(self, release: list[str] | None = None) -> dict:
        """Make this machine's sign-in key its one machine key (one-machine-key D22): `{status:
        promoted|minted|current, token_id, token, released}`. `token` only on `minted`, shown once: store it,
        then call again with it. `release` (`mcp`, `companion`) lets those old keys go once the caller is the
        machine key. 400 without a machine id, 403 `other_machine` from a copy, 409 `machine_key_pending`
        for 10 minutes after a mint answer that was never confirmed."""
        return self.transport.post(
            CLIENT_INSTALLATIONS_CURRENT_MACHINE_KEY, {"release": list(release or [])}
        )

    def list_client_installations(self, *, is_current_only: bool = False) -> dict:
        """List installs and credentials, or request only the computer identified by this transport.

        A server predating current_only still sends the complete listing.
        """
        if is_current_only:
            return self.transport.get(CLIENT_INSTALLATIONS, params={"current_only": True})
        return self.transport.get(CLIENT_INSTALLATIONS)

    def retire_client_installations(self, ids: list[str]) -> dict:
        """Retire these machines (`POST /v1/client-installations/retire`): their
        rows leave the dashboard, their capture keys and the credentials bound
        to them only are revoked. Explicit ids only; needs a token with the
        `delete` scope. 404 when none of them is live (already retired)."""
        return self.transport.post(CLIENT_INSTALLATIONS_RETIRE, {"ids": list(ids)})


class AuthResource(Resource):
    """`client.auth`: typed token and client-installation reads (`/v1/me` declares no model)."""

    __slots__ = ()

    def list_tokens(self) -> list[TokenOut]:
        """`Client.list_tokens` as `TokenOut`s."""
        return self._to_models(TokenOut, self._client.list_tokens())

    def list_team_keys(self) -> list[ServiceTokenOut]:
        """`Client.list_team_keys` as `ServiceTokenOut`s."""
        return self._to_models(ServiceTokenOut, self._client.list_team_keys())

    def list_installations(self, *, is_current_only: bool = False) -> ClientInstallationsOut:
        """`Client.list_client_installations` as a `ClientInstallationsOut`."""
        listing = (
            self._client.list_client_installations(is_current_only=is_current_only)
            if is_current_only
            else self._client.list_client_installations()
        )
        return self._to_model(ClientInstallationsOut, listing)
