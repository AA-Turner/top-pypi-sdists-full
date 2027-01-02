"""pick the credential an op is delivered with: the one that queued it, its stamp and fingerprints, or none here."""

from __future__ import annotations
import hashlib
import time
from collections.abc import Collection, Mapping
from probe.foundation.compat.compat import StrEnum
from typing import Any

from probe.foundation.agent_command import SIGN_IN_HINT
from probe.generated.api_paths import ME
from .... import errors
from probe.sdk.delivery.status_fields import StatusField

#: What `probe outbox drain` says once Probe refused that key: only the key itself can still send them.
OWN_KEY_REFUSED = "the job's own key needs write access to this run again, then run this command again"


def get_own_key_variables(stamp: dict | None) -> list[str]:
    """The variables of the keys the job of this ``stamp`` had for itself, so none of its stored login's: a shell with all
    of them set sends everything it queued."""
    from ....settings.settings import INGEST_TOKEN_ENV, TOKEN_ENV

    named = stamp if isinstance(stamp, dict) else {}
    if "own_keys" in named:  # `Client._list_own_keys`
        return list(named["own_keys"])
    if named.get("source") == CredentialSource.CONFIG:
        return []
    # An older client's: any ingest key beside it may be the login's.
    if _is_ingest_only(named):
        return [INGEST_TOKEN_ENV]
    return [TOKEN_ENV, INGEST_TOKEN_ENV] if named.get("ingest_fingerprint") else [TOKEN_ENV]


def get_key_variables(context: dict | None, *, is_ingest: bool) -> list[str]:
    """Which of those send one write of the job, by the write's ``context``; [] when that is the login's to send. An
    `/ingest` write goes out with the ingest key, from a queue the job's other key names (`KeptKey`), so it needs both."""
    from ....settings.settings import INGEST_TOKEN_ENV, TOKEN_ENV

    stamp = (context or {}).get("principal")
    own = get_own_key_variables(stamp)
    if is_ingest:
        own = own if INGEST_TOKEN_ENV in own else []
    elif not _is_ingest_only(stamp):
        own = [name for name in own if name == TOKEN_ENV]
    return _add_server(own, context)


def get_waiting_key_variables(context: dict | None, *, is_ingest: bool) -> list[str]:
    """Which variables send one write whose key this shell does not have: the job's own, else that of an earlier login,
    which nothing here has now."""
    from ....settings.settings import INGEST_TOKEN_ENV, TOKEN_ENV

    if own := get_key_variables(context, is_ingest=is_ingest):
        return own
    earlier = [*get_own_key_variables((context or {}).get("principal")), INGEST_TOKEN_ENV] if is_ingest else [TOKEN_ENV]
    return _add_server(earlier, context)


def _add_server(variables: list[str], context: dict | None) -> list[str]:
    """A key goes only to the server its write was queued for, and a fresh shell means Probe's own."""
    from probe.sdk.settings.settings import BASE_URL_ENV

    return [*variables, BASE_URL_ENV] if variables and get_other_server(context) else variables


def get_other_server(context: dict | None) -> str | None:
    """The server a write was queued for as a command may print it (`get_recovery_server`); None for Probe's own."""
    from probe.sdk.delivery.outbox.waiter.incomplete import get_recovery_server

    return get_recovery_server((context or {}).get("base_url"))


def _is_ingest_only(stamp: dict | None) -> bool:
    """A job that only had an ingest key queued all under it: its two fingerprints are one."""
    named = stamp if isinstance(stamp, dict) else {}
    return bool(named.get("fingerprint")) and named["fingerprint"] == named.get("ingest_fingerprint")


def render_job_key(variables: Collection[str], *, whose: str = "its", server: str | None = None) -> str:
    """The variables before a command that sends a job's writes: `PROBE_TOKEN=<its key>`, never the key itself. With
    none known, that one. ``server``: `get_other_server`, where the write is at hand."""
    from ....settings.settings import BASE_URL_ENV, INGEST_TOKEN_ENV, TOKEN_ENV

    places = {BASE_URL_ENV: server or f"<{whose} server>", TOKEN_ENV: f"<{whose} key>", INGEST_TOKEN_ENV: f"<{whose} ingest key>"}
    return " ".join(f"{name}={place}" for name, place in places.items() if name in (variables or (TOKEN_ENV,)))


def list_job_kinds(keys: Mapping[str, Collection[str]]) -> list[list[str]]:
    """Of refused job keys (`kept_key.get_refused_key_variables`), each kind of job once: one command sends all of a kind's."""
    from ....settings.settings import TOKEN_ENV

    return [list(kind) for kind in sorted({tuple(names) for names in keys.values()}, key=lambda kind: (len(kind), TOKEN_ENV not in kind, kind))]


def make_own_key_hint(*jobs: Collection[str], server: str | None = None) -> str:
    """What sends the writes queued under a key of the job's own (`kept_key.is_own_key`): no sign-in does. ``jobs``: the
    variables of each, one command per kind."""
    commands = " and ".join(f"`{render_job_key(variables, server=server)} probe outbox drain`" for variables in jobs or [()])
    return f"with the job's own key, {commands} sends them" if len(jobs) < 2 else f"with each job's own key, {commands} send them"


def make_no_login_hint(context: dict | None, *, is_ingest: bool) -> str:
    """What sends a write of this ``context`` where no login is stored: a computer signed out, or one that only ever had a key (a pod)."""
    key = render_job_key(get_waiting_key_variables(context, is_ingest=is_ingest), server=get_other_server(context))
    return f"{SIGN_IN_HINT}, or send it with the job's own key: `{key} probe outbox drain`"


def _settings_for(context: dict | None, env: dict | None = None, *, is_ingest: bool = False):
    from ....settings.settings import (
        Settings, keep_stored_keys_home, load_context, resolve,
    )
    from ....settings.hosted import is_same_service
    from ....settings.key_home import get_saved_server

    name = (context or {}).get("name")
    pinned = (context or {}).get("base_url")
    settings = resolve(context=name, env=env)
    stored = load_context(name)
    if pinned and not is_same_service(pinned, settings.base_url):
        # Ambient resolution (env vars outrank the context file) produced a credential for a
        # DIFFERENT endpoint than this op was enqueued for. Never mix: a token issued for
        # endpoint A must not be sent to pinned host B (security review). Use only the named
        # context's stored record for the pinned endpoint; auth-block when none matches.
        stored_base = get_saved_server(stored)
        if is_same_service(stored_base, pinned) and (
            stored.get("token") or stored.get("ingest_token")
        ):
            from ....settings.workspace_limit import resolve_limit

            return Settings(
                base_url=pinned.rstrip("/"),
                token=stored.get("token"),
                ingest_token=stored.get("ingest_token"),
                hmac_secret=stored.get("hmac_secret"),
                # The pinned context's own limit: its writes are its requests.
                workspace_limit=resolve_limit(stored),
            )
        if stored and not is_same_service(stored_base, pinned):
            # A context record EXISTS and names a different endpoint: no login for this
            # context can produce a credential for the pinned one (refusing to mix them is the
            # point), so this op is undeliverable from this machine and must not park the queue.
            raise errors.UnroutableEndpointError(
                f"pinned endpoint {pinned} is not what context "
                f"{name or '<default>'} names ({stored_base}), and no stored "
                "credential matches it -- this op cannot be delivered from here"
            )
        # No record, or a record for THIS endpoint carrying no credential: the researcher is
        # logged out, signing in again recovers it, and their queued work must be parked and
        # kept, not dead-lettered. A self-hosted user mid-logout is otherwise
        # indistinguishable from a dead ephemeral test port.
        raise errors.AuthError(
            f"no stored credential for pinned endpoint {pinned} "
            f"(context {name or '<default>'}); "
            + make_no_login_hint(context, is_ingest=is_ingest)
        )
    if pinned:
        settings.base_url = pinned.rstrip("/")
    stored_base = get_saved_server(stored)
    if not is_same_service(stored_base, settings.base_url):
        # Plan D26: here the address came from the environment (PROBE_BASE_URL): only the
        # environment's own keys go there (`keep_stored_keys_home`).
        return keep_stored_keys_home(settings, stored, name, env)
    # Same endpoint, but the pinned context STORES its own credential: the stored token
    # outranks any ambient PROBE_TOKEN for a drain. Tenants can share one API URL, and a
    # detached worker inheriting another account's env must not replay this context's ops
    # under the wrong principal (codex). Env credentials still serve contexts storing none.
    if stored.get("token"):
        settings.token = stored.get("token")
    if stored.get("ingest_token"):
        settings.ingest_token = stored.get("ingest_token")
    return settings


class CredentialSource(StrEnum):
    """Where the credential that queued an op came from (#2035)."""

    #: ``PROBE_TOKEN`` / ``PROBE_INGEST_TOKEN`` in the writer's environment.
    ENV = "env"
    #: The writer's context's stored login.
    CONFIG = "config"
    #: Anything else: a token passed in code, or another context's login.
    CODE = "code"


def credential_fingerprint(token: str | None, ingest_token: str | None) -> str | None:
    """A short one-way name for the credential that queued an op, so the op can say WHICH
    credential without carrying it: 64 bits of a SHA-256 over a long random token (enough to
    tell two apart, useless for recovering it).

    The bearer token when there is one, else the ingest token, never the pair. A
    ``PROBE_TOKEN`` job's settings pick up the stored login's ingest token, so a pair
    fingerprint changed whenever that login re-logged in and the job's queued writes matched no
    drainer (#2041 review)."""
    secret = token or ingest_token
    if not secret:
        return None
    digest = hashlib.sha256(b"probe.outbox.credential/2\0")
    digest.update(("token\0" if token else "ingest\0").encode())
    digest.update(secret.encode("utf-8", "backslashreplace"))
    return digest.hexdigest()[:16]


def stamp_identity(stamp: dict | None) -> tuple[str, str] | None:
    """(customer_id, user_id) the stamp says queued the op, when recorded."""
    if isinstance(stamp, dict) and stamp.get("customer_id") and stamp.get("user_id"):
        return str(stamp["customer_id"]), str(stamp["user_id"])
    return None


#: `_identity_of` answers per token fingerprint: (answer or exception, when). An exporter
#: passes every fraction of a second; the account behind a token does not change that fast
#: (#2041 re-review: 43 `/v1/me` in 8 s).
_IDENTITY_CACHE: dict[tuple[str, str], tuple[Any, float]] = {}
_IDENTITY_TTL_SECONDS = 300.0
_IDENTITY_ERROR_TTL_SECONDS = 60.0


def _identity_of(settings, transport=None) -> tuple[str, str] | None:
    """(customer_id, user_id) ``settings.token`` belongs to, per `GET /v1/me`: one attempt,
    5 s, cached per endpoint and token for 5 minutes (a failure for one). ``transport`` is
    one already carrying that token (a drainer client's own), else one is built from
    ``settings``. Raises what the request raised."""
    from ...transport.transport import Transport

    key = (str(settings.base_url or "").rstrip("/"), credential_fingerprint(settings.token, None) or "")
    cached = _IDENTITY_CACHE.get(key)
    if cached is not None:
        answer, at = cached
        ttl = _IDENTITY_ERROR_TTL_SECONDS if isinstance(answer, BaseException) else _IDENTITY_TTL_SECONDS
        if time.monotonic() - at < ttl:
            if isinstance(answer, BaseException):
                raise answer
            return answer
    owned = transport is None
    if owned:
        from probe.foundation.durable.home_look import build_off_home
        from ....settings.settings import config_path

        # Set up from home files (device id, CA bundle): bounded inside a drain's credential lookups.
        transport = build_off_home(lambda: Transport(settings, max_retries=0), config_path().parent)
    try:
        response = transport.request("GET", ME, idempotent=True, timeout=5.0)
        who = response.json() if response.content else {}
    except Exception as exc:
        _IDENTITY_CACHE[key] = (exc, time.monotonic())
        raise
    finally:
        if owned:
            transport.close()
    answer = (
        (str(who["customer_id"]), str(who["user_id"]))
        if who.get("customer_id") and who.get("user_id")
        else None
    )
    _IDENTITY_CACHE[key] = (answer, time.monotonic())
    return answer


def op_credential(op: dict) -> tuple[str | None, bool]:
    """(fingerprint, is_ingest) of the credential ``op`` must be delivered with. An `/ingest`
    request is authenticated with the ingest token, everything else with the personal token
    (`Transport._auth_headers`), so a write names whichever its route uses (#2041 re-review):
    matching the personal token for an ingest write let a drainer send it with ITS OWN ingest
    token."""
    stamp = (op.get("context") or {}).get("principal") if isinstance(op, dict) else None
    if not isinstance(stamp, dict):
        return None, False
    from probe.sdk.delivery.ops.ops import is_http_op

    ingest = is_http_op(op) and routes.is_ingest(op.get("path"))
    key = stamp.get("ingest_fingerprint") if ingest else stamp.get("fingerprint")
    return (str(key) if key else None), ingest


def _login_base_of(context: dict | None, base_url: str | None) -> str | None:
    """``base_url`` when it is the server ``context``'s stored login is for, else None: what
    `record_account`'s ``login_of`` may name."""
    from ....settings.hosted import is_same_service
    from ....settings.key_home import get_saved_server
    from ....settings.settings import load_context

    from probe.foundation.durable.home_look import HomeNotAnswering

    try:
        stored = load_context((context or {}).get("name"))
    except HomeNotAnswering:
        raise  # the home cannot say: never read as "no login" (fails closed)
    except Exception:  # noqa: BLE001
        return None
    base = get_saved_server(stored)
    return base if is_same_service(base, base_url) else None


def _stored_login_fingerprint(context: dict | None) -> str | None:
    """The fingerprint of the login stored for ``context``'s context, or None."""
    from ....settings.settings import load_context

    from probe.foundation.durable.home_look import HomeNotAnswering

    try:
        return credential_fingerprint(load_context((context or {}).get("name")).get("token"), None)
    except HomeNotAnswering:
        raise  # the home cannot say: never read as "no login" (fails closed)
    except Exception:  # noqa: BLE001 -- an unreadable config stores nothing
        return None


def _route_fingerprint(settings, ingest: bool) -> str | None:
    """The fingerprint of the key ``settings`` would send on that route."""
    if ingest:
        return credential_fingerprint(None, settings.ingest_token)
    return credential_fingerprint(settings.token, settings.ingest_token)


#: `_settings_for_op`'s ``adopted`` when its caller has not looked: it reads the adoption record itself.
_LOOK_UP = object()


def _settings_for_op(context: dict | None, **options):
    """`_find_settings_for_op`, sent with the key limit the op was queued under: one machine key serves the
    CLI and the daemon (`X-Probe-Key-Limit: daemon`), so a daemon's write never goes out at the CLI's full
    power, whoever drains it. An unstamped op keeps this process's own. `options`: `_find_settings_for_op`'s."""
    settings = _find_settings_for_op(context, **options)
    stamp = (context or {}).get("principal")
    if isinstance(stamp, dict) and stamp.get("fingerprint") and settings is not None:
        settings.key_limit = stamp.get("key_limit") or None
    return settings


def _find_settings_for_op(
    context: dict | None, *, ingest: bool = False, account: tuple[str, str] | None = None,
    env: dict | None = None, adopted: "tuple[str, str] | None | object" = _LOOK_UP,
):
    """The credential to deliver an op with: the one that queued it (matched by fingerprint, per
    route), or none (`CredentialNotHere`, #2035). A stored login's write may follow a re-login only
    when `GET /v1/me` names the same account; an adopted credential uses the account recorded at
    adoption; never an environment token for someone else's write. ``env``: resolve from it, not
    this process's environment (a queue's kept key, `get_kept_env`). ``adopted``: the account the
    caller's route checks found its credential adopted for (or None), so both use one answer. DESIGN.md has
    every case."""
    stamp = (context or {}).get("principal")
    if not isinstance(stamp, dict) or not stamp.get("fingerprint"):
        return _settings_for(context, env, is_ingest=ingest)
    wanted = stamp.get("ingest_fingerprint") if ingest else stamp.get("fingerprint")
    if not wanted:
        raise CredentialNotHere(
            "queued for the ingest route by a client that had no ingest token; nothing may "
            "send it with another one"
        )
    from ....settings.hosted import is_same_service
    from ....settings.key_home import get_saved_server
    from ....settings.settings import INGEST_TOKEN_ENV, keep_stored_keys_home, load_context, resolve
    from probe.foundation.durable.home_look import HomeNotAnswering

    name = (context or {}).get("name")
    pinned = ((context or {}).get("base_url") or "").rstrip("/")
    if ingest:
        adopted = None
    elif adopted is _LOOK_UP:
        adopted = adopted_account(stamp.get("fingerprint"))
    try:
        # D26 on the fast path too: a stored key `resolve` paired with an address from the environment
        # is dropped there (only the environment's own keys go to it), before any fingerprint match.
        ambient = (
            keep_stored_keys_home(resolve(context=name, env=env), load_context(name), name, env)
            if adopted is None else None
        )
    except HomeNotAnswering:
        raise  # the home cannot say: the op waits (`CredentialNotRead`), never "not here"
    except Exception:  # noqa: BLE001 -- an unreadable config, or no key left for that address: no candidate
        ambient = None
    if (
        ambient is not None
        # The same service however spelled (host case, https's :443, a hosted alias): what a recovery's
        # PROBE_BASE_URL hint is judged by (`waiter.get_recovery_server`). Sent to `pinned` itself.
        and (not pinned or is_same_service(ambient.base_url, pinned))
        and _route_fingerprint(ambient, ingest) == wanted
    ):
        if pinned:
            ambient.base_url = pinned
        return ambient
    try:
        stored = _settings_for(context, env, is_ingest=ingest)
        failure = None
    except HomeNotAnswering:
        raise
    except Exception as exc:  # noqa: BLE001 -- raised below only where it applies
        stored, failure = None, exc
    if stored is not None and _route_fingerprint(stored, ingest) == wanted:
        return stored
    if (stamp.get("source") != CredentialSource.CONFIG and adopted is None) or ingest:
        key = f"a credential from {stamp.get('source') or 'elsewhere'}"
        if ingest and "own_keys" in stamp:  # its source is that of the job's token: the ingest key may be another's
            key = "a job's own ingest key" if INGEST_TOKEN_ENV in stamp["own_keys"] else "the ingest key of an earlier login here"
        variables = render_job_key(get_waiting_key_variables(context, is_ingest=ingest), server=get_other_server(context))
        raise CredentialNotHere(
            f"queued with {key} (fingerprint {wanted}) that this process does not hold; it is delivered by the "
            f"process that queued it, or by `{variables} probe outbox drain`"
        )
    record = load_context(name)
    if adopted is not None:
        stored_base = get_saved_server(record)
        if pinned and not is_same_service(pinned, stored_base):
            # Adopted for the login stored here, which is another server's: it waits (held,
            # never dead-lettered), and that login's token is never sent to the pinned server.
            raise CredentialNotHere(
                f"adopted, but queued for {pinned} and the login stored for context "
                f"{name or '<default>'} is {stored_base}'s; it waits",
                permanent=True,
            )
    if failure is not None:
        raise failure
    if not (record.get("token") or record.get("ingest_token")):
        # Logged out since: park until a sign-in, as an unstamped op would, but never hand
        # this op to an environment token instead.
        raise errors.AuthError(
            f"no stored credential for context {name or '<default>'}: {SIGN_IN_HINT}"
        )
    # The stored login outranks the environment field by field in `_settings_for`; a field the
    # login does not store must not be filled from someone else's environment either.
    stored.token = record.get("token")
    stored.ingest_token = record.get("ingest_token")
    record_base = get_saved_server(record)
    if not is_same_service(stored.base_url, record_base):
        # D26: the stored login goes only to the server its own record names, never to one the
        # environment names (`PROBE_BASE_URL`), and never after the config changed between reads.
        # The write waits (an environment key of its own for that server sends it instead).
        raise CredentialUnconfirmed(
            f"the login stored for context {name or '<default>'} is {record_base}'s, never sent to "
            f"{stored.base_url.rstrip('/')}; it waits"
        )
    queued_as = stamp_identity(stamp) or account or recorded_account(stamp.get("fingerprint"))
    if adopted is not None:
        if queued_as not in (None, adopted):
            # One token is one account: an op recording another account was not queued by the
            # credential the user vouched for.
            raise CredentialNotHere(
                f"adopted for another account than the one its write records "
                f"(fingerprint {wanted}); it waits",
                permanent=True,
            )
        queued_as = adopted
    if queued_as is None:
        raise CredentialNotHere(
            f"queued under an earlier login of context {name or '<default>'} whose account "
            "was never recorded, so the login stored now cannot be matched to it",
            permanent=True,
        )
    try:
        now_as = _identity_of(stored)
    except (errors.AuthError, HomeNotAnswering):
        raise  # refused too: set aside with the rest of its writes; or the home cannot say: it waits
    except Exception as exc:  # noqa: BLE001 -- cannot confirm: wait, never guess
        raise CredentialUnconfirmed(
            f"could not confirm the account of context {name or '<default>'}'s login "
            f"({type(exc).__name__}); the write waits"
        ) from exc
    if now_as != queued_as:
        # An answer naming no account says nothing about whose login it is.
        raise (CredentialNotHere if now_as else CredentialUnconfirmed)(
            f"queued under another account than the one logged in to context "
            f"{name or '<default>'} now; it waits for that account's login",
            permanent=True,
        )
    return stored


#: How long a refused credential's writes are set aside before one retry; the same bound as
#: the worker's box-wide auth block (outbox_worker).
CREDENTIAL_RETRY_COOLDOWN_SECONDS = 300.0


def _stamp_fingerprint(op: dict | None) -> str | None:
    """The fingerprint of the key ``op`` is delivered with (see `op_credential`)."""
    return op_credential(op or {})[0]


def _cooling_refusals(journal: "Journal") -> dict[str, str]:
    """Refused credentials still inside their cooldown, from status.json."""
    from datetime import datetime, timezone

    status = Journal.read_status(journal.dir, include_receipts=False, keep_idle_refusals=True) or {}
    recorded = status.get(StatusField.REFUSED_FINGERPRINTS)
    cooling: dict[str, str] = {}
    if not isinstance(recorded, dict):
        return cooling
    now = datetime.now(timezone.utc)
    for refused, since in recorded.items():
        try:
            at = datetime.fromisoformat(str(since))
        except ValueError:
            continue
        if at.tzinfo is None:
            at = at.replace(tzinfo=timezone.utc)
        if (now - at).total_seconds() < CREDENTIAL_RETRY_COOLDOWN_SECONDS:
            cooling[str(refused)] = str(since)
    return cooling


def _load_cooling_scope_refusals(journal: "Journal", cooling: dict[str, str]) -> set[str]:
    """Subset of ``cooling`` whose recorded refusal in status.json was a scope/project 403."""
    if not cooling:
        return set()
    status = Journal.read_status(journal.dir, include_receipts=False, keep_idle_refusals=True) or {}
    recorded = status.get(StatusField.SCOPE_REFUSED_FINGERPRINTS)
    if not isinstance(recorded, dict):
        return set()
    return {str(fp) for fp in recorded if str(fp) in cooling}
from probe.sdk.delivery.journal.journal import Journal  # noqa: E402 -- pieces need each other; the front door loads this one first
from probe.sdk import routes  # noqa: E402 -- pieces need each other; the front door loads this one first
from probe.sdk.delivery.outbox.drain.accounts import recorded_account  # noqa: E402 -- pieces need each other; the front door loads this one first
from probe.sdk.delivery.outbox.drain.adoption import adopted_account  # noqa: E402 -- pieces need each other; the front door loads this one first
from probe.sdk.delivery.outbox.drain.report import CredentialNotHere, CredentialUnconfirmed  # noqa: E402 -- pieces need each other; the front door loads this one first
