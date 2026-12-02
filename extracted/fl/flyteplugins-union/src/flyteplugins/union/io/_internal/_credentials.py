"""Short-lived, prefix-scoped object-store credentials for a local mount.

A mount outlives a credential. That one sentence is the whole reason this
module exists: handing the JuiceFS client static ``AWS_*`` variables works for
the first hour and then fails in the worst available way — reads start erroring
deep into a session, with a cache full of writes nobody has sealed yet.

Three pieces, in order of how little they trust each other:

:class:`CredentialVendor`
    Something that can produce credentials *again*. Not a credential — a
    source. :class:`ProfileVendor` re-reads an SSO profile (so a laptop that
    runs ``aws sso login`` mid-mount recovers), :class:`WebIdentityVendor`
    re-exchanges a Kubernetes projected token for a session scoped to one
    volume, :class:`StaticVendor` wraps whatever is already in the environment
    and admits it cannot refresh.

:func:`volume_session_policy`
    The policy that makes a session narrow: this volume's chunks and metadata,
    nothing else in the bucket. A session policy can only *subtract* from the
    role it is minted against, so this is a safety net over a broad role, never
    a way to grant anything.

:class:`LoopbackCredentialServer`
    The container-credentials endpoint the AWS SDKs already know how to poll.
    It is what turns a vendor into something a long-running child process can
    keep using: the SDK re-fetches as expiry nears, and each fetch goes back to
    the vendor. No change to JuiceFS, no restarts, no static keys anywhere.

Measured on 2026-10-16 against the real demo-account role: the web-identity
re-exchange takes ~0.08 s and the policy below is ~520 characters, against
STS's 2048-character ceiling.
"""

from __future__ import annotations

import json
import logging
import os
import secrets
import threading
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Dict, List, Optional, Protocol, Sequence

_logger = logging.getLogger(__name__)

# Refresh this far before the stated expiry. The AWS SDKs apply a window of
# their own, but we cannot rely on a particular one: a vendor that only ever
# answers with an already-expired credential is indistinguishable from a broken
# endpoint, and this is the cheaper side to be wrong on.
_REFRESH_MARGIN = timedelta(minutes=5)

# Environment variables that MUST be cleared from a child that is meant to use
# the loopback endpoint. In AWS SDK v2 the web-identity provider is consulted
# BEFORE the container endpoint, so inside a pod that has IRSA, setting
# AWS_CONTAINER_CREDENTIALS_FULL_URI does nothing at all — the pod's own role
# wins and the scoping we just carefully built is silently not applied. Static
# keys beat both. Harmless on a laptop, invisible and wrong everywhere else.
_SHADOWING_ENV = (
    "AWS_ACCESS_KEY_ID",
    "AWS_SECRET_ACCESS_KEY",
    "AWS_SESSION_TOKEN",
    "AWS_ROLE_ARN",
    "AWS_WEB_IDENTITY_TOKEN_FILE",
    "AWS_PROFILE",
)


# What a credential IS, which is not the same across clouds. AWS hands out a
# key/secret/token triple; GCS downscopes to an OAuth2 access token; Azure
# issues a user-delegation SAS. The vending request is cloud-agnostic (a
# resource and an access), so the thing that comes back has to say which shape
# it is rather than let a caller assume.
KIND_AWS_SIGV4 = "aws_sigv4"
KIND_GCP_ACCESS_TOKEN = "gcp_access_token"
KIND_AZURE_SAS = "azure_sas"


@dataclass(frozen=True)
class VendedCredentials:
    """One credential, with the expiry that makes it worth re-fetching.

    AWS-shaped fields with a ``kind`` discriminator rather than a union: the
    only implemented flavour today is SigV4, and a premature union would be
    three empty branches. The discriminator exists so that the day a GCP token
    arrives here, every consumer that cannot use one says so instead of
    signing a request with an empty secret.
    """

    access_key_id: str
    secret_access_key: str
    session_token: Optional[str] = None
    expires_at: Optional[datetime] = None
    kind: str = KIND_AWS_SIGV4

    def is_stale(self, *, now: Optional[datetime] = None, margin: timedelta = _REFRESH_MARGIN) -> bool:
        """True when this should be replaced. A credential with no expiry never is."""
        if self.expires_at is None:
            return False
        now = now or datetime.now(timezone.utc)
        return self.expires_at - margin <= now

    def as_container_response(self) -> Dict[str, str]:
        """The JSON shape of the ECS/container credential provider.

        Field names are the provider's, not ours: ``Token`` rather than
        ``SessionToken``, and an RFC 3339 ``Expiration``. An SDK that cannot
        parse the expiry treats the credential as non-refreshable, which is the
        failure this module exists to avoid, so the format is not negotiable.
        """
        self._require_aws("the container credential protocol")
        body = {
            "AccessKeyId": self.access_key_id,
            "SecretAccessKey": self.secret_access_key,
        }
        if self.session_token:
            body["Token"] = self.session_token
        if self.expires_at is not None:
            body["Expiration"] = self.expires_at.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        return body

    def _require_aws(self, what: str) -> None:
        if self.kind != KIND_AWS_SIGV4:
            raise CredentialVendingError(
                f"{what} needs AWS SigV4 credentials, but this credential is {self.kind!r}. "
                f"A GCP access token or an Azure SAS reaches its client a different way."
            )

    def as_env(self) -> Dict[str, str]:
        """The same credential as environment variables, for a client that has
        no refreshing provider (the Rust ``object_store`` behind the index
        upload reads the environment and then IMDS — never a profile)."""
        self._require_aws("AWS_* environment variables")
        env = {
            "AWS_ACCESS_KEY_ID": self.access_key_id,
            "AWS_SECRET_ACCESS_KEY": self.secret_access_key,
        }
        if self.session_token:
            env["AWS_SESSION_TOKEN"] = self.session_token
        return env


class CredentialVendor(Protocol):
    """A source of credentials that can be asked more than once."""

    def vend(self) -> VendedCredentials:  # pragma: no cover - protocol
        ...


class StaticVendor:
    """Whatever is already in the environment, and no ability to refresh.

    Kept explicit rather than implicit: a mount running on static keys has a
    deadline nobody is tracking, and the honest way to express that is a vendor
    whose credential has no expiry and never changes.
    """

    def __init__(self, creds: Optional[VendedCredentials] = None) -> None:
        self._creds = creds

    def vend(self) -> VendedCredentials:
        if self._creds is not None:
            return self._creds
        key = os.environ.get("AWS_ACCESS_KEY_ID")
        secret = os.environ.get("AWS_SECRET_ACCESS_KEY")
        if not key or not secret:
            raise CredentialVendingError(
                "no static credentials in the environment (AWS_ACCESS_KEY_ID / "
                "AWS_SECRET_ACCESS_KEY). Set a profile, or run where a web identity exists."
            )
        return VendedCredentials(key, secret, os.environ.get("AWS_SESSION_TOKEN"))


class ProfileVendor:
    """An ``$AWS_PROFILE``, re-resolved on every call.

    The point of re-resolving: an SSO profile's cached token expires, the user
    runs ``aws sso login``, and a vendor that read the profile once is still
    holding the dead credential. Reading it again picks the new one up without
    remounting.

    Deliberately shells out to ``aws configure export-credentials`` rather than
    reading ``~/.aws`` — it is the only resolver that handles every profile
    shape (SSO, ``credential_process``, source_profile chains) correctly, and
    it is the mechanism already used elsewhere in this package.
    """

    def __init__(self, profile: Optional[str] = None) -> None:
        self._profile = profile

    def vend(self) -> VendedCredentials:
        from flyteplugins.union.io._internal._domains import _credentials_from_aws_cli

        env = _credentials_from_aws_cli(self._profile, include_expiry=True)
        key = env.get("AWS_ACCESS_KEY_ID")
        secret = env.get("AWS_SECRET_ACCESS_KEY")
        if not key or not secret:
            raise CredentialVendingError(
                f"`aws configure export-credentials` returned no keys for profile "
                f"{self._profile or os.environ.get('AWS_PROFILE')!r}. If it is an SSO profile, "
                f"run `aws sso login` first."
            )
        expiry = env.get("AWS_CREDENTIAL_EXPIRATION")
        return VendedCredentials(
            key,
            secret,
            env.get("AWS_SESSION_TOKEN"),
            _parse_expiry(expiry) if expiry else None,
        )


class WebIdentityVendor:
    """A Kubernetes projected service-account token, exchanged for a session
    scoped to one volume.

    This is the mechanism the dataplane will run on a user's behalf, and it
    needs **no IAM change anywhere**: a pod with IRSA already has a trust
    policy letting its service account assume its role — that is what IRSA is —
    so exchanging the same token again with a session ``Policy`` only subtracts
    permissions from a path that is already allowed.

    It is deliberately NOT ``AssumeRole``: assuming a role from an already
    assumed role is *role chaining*, which AWS caps at one hour with no way to
    raise it. ``AssumeRoleWithWebIdentity`` is not chaining, so the ceiling is
    the role's own ``MaxSessionDuration``.
    """

    def __init__(
        self,
        *,
        policy: Optional[str] = None,
        role_arn: Optional[str] = None,
        token_file: Optional[str] = None,
        session_name: str = "union-volume",
        duration_seconds: int = 3600,
        region: Optional[str] = None,
    ) -> None:
        self._policy = policy
        self._role_arn = role_arn or os.environ.get("AWS_ROLE_ARN")
        self._token_file = token_file or os.environ.get("AWS_WEB_IDENTITY_TOKEN_FILE")
        self._session_name = session_name[:64]
        self._duration = duration_seconds
        self._region = region

    @property
    def available(self) -> bool:
        return bool(self._role_arn and self._token_file and os.path.exists(self._token_file))

    def vend(self) -> VendedCredentials:
        if not self.available:
            raise CredentialVendingError(
                "no web identity here: $AWS_ROLE_ARN and a readable $AWS_WEB_IDENTITY_TOKEN_FILE "
                "are what makes the scoped exchange possible, and they exist inside a pod with "
                "IRSA, not on a laptop."
            )
        # Read the token on EVERY exchange, never once at construction: the
        # kubelet rotates the projected token in place, and a vendor holding a
        # stale copy fails with InvalidIdentityToken an hour in — which reads
        # like our bug and is not.
        with open(self._token_file) as fh:  # type: ignore[arg-type]
            token = fh.read().strip()

        params = {
            "Action": "AssumeRoleWithWebIdentity",
            "Version": "2011-06-15",
            "RoleArn": self._role_arn or "",
            "RoleSessionName": self._session_name,
            "WebIdentityToken": token,
            "DurationSeconds": str(self._duration),
        }
        if self._policy:
            params["Policy"] = self._policy
        return _assume_role_with_web_identity(params, region=self._region, scoped=bool(self._policy))


class CachedVendor:
    """Vend once, reuse until nearly expired.

    The endpoint below can be polled more than once per credential — by the
    SDK's own retry, or by two clients sharing one mount — and each poll
    reaching STS would be both slow and rude.
    """

    def __init__(self, inner: CredentialVendor) -> None:
        self._inner = inner
        self._lock = threading.Lock()
        self._creds: Optional[VendedCredentials] = None
        self.vends = 0

    def vend(self) -> VendedCredentials:
        with self._lock:
            if self._creds is None or self._creds.is_stale():
                self._creds = self._inner.vend()
                self.vends += 1
            return self._creds


class CredentialVendingError(RuntimeError):
    """Credentials could not be produced, with a reason a human can act on."""


# ---------------------------------------------------------------------------
# The session policy
# ---------------------------------------------------------------------------


# The accesses a vended session can be asked for. Deliberately an enum rather
# than a free-text verb list: the caller says what it is doing, and the policy
# for it is computed here. A client that could pass its own actions (or its own
# policy) would be a client that could ask for more than its resource.
ACCESS_READ = "read"
ACCESS_READ_WRITE = "read_write"
_ACCESSES = (ACCESS_READ, ACCESS_READ_WRITE)


def session_policy(
    *,
    bucket: str,
    prefixes: Sequence[str],
    access: str = ACCESS_READ,
    compact: bool = True,
) -> str:
    """A policy limiting a session to ``prefixes`` inside ``bucket``.

    The general form. It knows nothing about volumes: a caller says which
    prefixes its resource occupies and whether it needs to write, and the verbs
    are derived here. That is the division the vending RPC wants too -- a
    request names a *resource* and an access, the server resolves it to prefixes
    and builds the policy; nothing a client sends can widen it.

    What is deliberately absent: ``s3:GetBucketLocation``. A session policy can
    only subtract, and the dataplane role we mint against does not have it -- so
    granting it here would be theatre. The client must instead be given a
    region-qualified bucket URL, which is what ``_client_bucket_uri()`` already
    produces; only a bare ``s3://bucket/...`` URL makes JuiceFS guess the
    region, and that guess is the call that would need the verb.
    """
    if access not in _ACCESSES:
        raise ValueError(f"access must be one of {_ACCESSES}, not {access!r}")
    return _s3_session_policy(bucket=bucket, prefixes=prefixes, write=access == ACCESS_READ_WRITE, compact=compact)


def volume_session_policy(
    *,
    bucket: str,
    prefixes: Sequence[str],
    write: bool,
    compact: bool = True,
) -> str:
    """:func:`session_policy` for a Volume, whose prefixes are the awkward part.

    ``prefixes`` must include **both** places a volume's bytes live, and they
    are not derived from the same thing:

    * the **chunk** prefix, which is ``<Format.Name>/`` — JuiceFS stores chunks
      under the volume's format name and *ignores the bucket path in the
      volume's URI*, so a policy built from the locator's prefix authenticates
      perfectly and then 403s on the first chunk read;
    * the **metadata** prefix, where committed version indexes are written.

    ``write=False`` yields a read-only session, which is what a ``--read-only``
    mount should ever be handed.
    """
    return session_policy(
        bucket=bucket,
        prefixes=prefixes,
        access=ACCESS_READ_WRITE if write else ACCESS_READ,
        compact=compact,
    )


def _s3_session_policy(*, bucket: str, prefixes: Sequence[str], write: bool, compact: bool) -> str:
    """The S3 flavour. GCS and Azure downscope with different primitives (a
    Credential Access Boundary; a user-delegation SAS), so the policy language
    is per-cloud even though the request that asks for it is not."""
    bucket = bucket.strip().strip("/")
    if not bucket:
        raise ValueError("a session policy needs a bucket")
    if not prefixes:
        raise ValueError(
            "a session policy needs at least one prefix; scoping to the whole bucket "
            "defeats the purpose of minting a session at all"
        )

    norm = [p.strip("/") for p in prefixes if p and p.strip("/")]
    if not norm:
        raise ValueError("every prefix was empty after normalising")

    object_actions: List[str] = ["s3:GetObject"]
    if write:
        # PutObject covers both a single PUT and a multipart part upload;
        # AbortMultipartUpload and ListMultipartUploadParts are their own verbs
        # and a large chunk upload that gets interrupted needs them to clean up
        # after itself rather than leaving a billed, invisible partial upload.
        object_actions += [
            "s3:PutObject",
            "s3:DeleteObject",
            "s3:AbortMultipartUpload",
            "s3:ListMultipartUploadParts",
        ]

    statements = [
        {
            "Sid": "VolumeObjects",
            "Effect": "Allow",
            "Action": object_actions,
            "Resource": [f"arn:aws:s3:::{bucket}/{p}/*" for p in norm],
        },
        {
            "Sid": "VolumeListing",
            "Effect": "Allow",
            "Action": ["s3:ListBucket"],
            "Resource": [f"arn:aws:s3:::{bucket}"],
            # Without the condition this grants listing of the WHOLE bucket:
            # s3:ListBucket is a bucket-level action, so the prefix cannot be
            # expressed in the resource ARN. This is the single easiest way to
            # write a policy that looks scoped and is not.
            "Condition": {"StringLike": {"s3:prefix": [f"{p}/*" for p in norm] + list(norm)}},
        },
    ]
    policy = {"Version": "2012-10-17", "Statement": statements}
    text = json.dumps(policy, separators=(",", ":")) if compact else json.dumps(policy, indent=1)
    if len(text) > 2048:
        raise ValueError(
            f"session policy is {len(text)} characters, over STS's 2048 limit. "
            f"Scope to fewer prefixes ({len(norm)} given) — one volume at a time."
        )
    return text


# ---------------------------------------------------------------------------
# The loopback endpoint
# ---------------------------------------------------------------------------


class LoopbackCredentialServer:
    """Serve a vendor over the container-credentials protocol on 127.0.0.1.

    This is the piece that makes a long mount survive its credentials. The AWS
    SDKs treat ``AWS_CONTAINER_CREDENTIALS_FULL_URI`` as a *refreshable*
    provider: they re-GET it as expiry approaches, so the child keeps working
    for as long as this answers. Proven against the released client on
    2026-10-16: with IRSA and every static key stripped, ``juicefs sync`` listed
    and downloaded from S3 using only this endpoint, and the identical command
    without it failed with "no EC2 IMDS role found".

    Bound to loopback, and to loopback specifically: the SDKs refuse a
    plain-HTTP credential URI anywhere else, which is the behaviour we want
    rather than an obstacle. The per-server bearer token keeps another process
    on the same machine from reading it.
    """

    def __init__(self, vendor: CredentialVendor, *, port: int = 0) -> None:
        self._vendor = vendor if isinstance(vendor, CachedVendor) else CachedVendor(vendor)
        self._port = port
        self._token = secrets.token_urlsafe(24)
        self._server: Optional[ThreadingHTTPServer] = None
        self._thread: Optional[threading.Thread] = None
        self.requests_served = 0
        self.requests_rejected = 0

    # -- lifecycle ---------------------------------------------------------

    def start(self) -> str:
        """Start serving; return the URL to hand a client."""
        if self._server is not None:
            raise RuntimeError("already started")

        outer = self

        class _Handler(BaseHTTPRequestHandler):
            protocol_version = "HTTP/1.1"

            def do_GET(self) -> None:
                if self.headers.get("Authorization") != outer._token:
                    outer.requests_rejected += 1
                    self._respond(403, b'{"message":"forbidden"}')
                    return
                try:
                    creds = outer._vendor.vend()
                except Exception as e:
                    # A failure here surfaces to the client as "cannot get
                    # credentials", which is unhelpfully generic, so say why on
                    # our own side too — this is the only place that knows.
                    _logger.error("[volume] credential endpoint could not vend: %s", e)
                    self._respond(500, json.dumps({"message": str(e)}).encode())
                    return
                outer.requests_served += 1
                self._respond(200, json.dumps(creds.as_container_response()).encode())

            def _respond(self, code: int, body: bytes) -> None:
                self.send_response(code)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

            def log_message(self, *args) -> None:
                # The default handler writes every request to stderr, which in a
                # CLI holding a terminal is noise over the mount's own output.
                pass

        self._server = ThreadingHTTPServer(("127.0.0.1", self._port), _Handler)
        self._server.daemon_threads = True
        self._thread = threading.Thread(target=self._server.serve_forever, name="union-volume-credentials", daemon=True)
        self._thread.start()
        _logger.info("[volume] credential endpoint on %s", self.url)
        return self.url

    def stop(self) -> None:
        if self._server is None:
            return
        self._server.shutdown()
        self._server.server_close()
        if self._thread is not None:
            self._thread.join(timeout=5)
        self._server = None
        self._thread = None

    def __enter__(self) -> "LoopbackCredentialServer":
        self.start()
        return self

    def __exit__(self, *exc) -> None:
        self.stop()

    # -- addressing --------------------------------------------------------

    @property
    def url(self) -> str:
        if self._server is None:
            raise RuntimeError("not started")
        host, port = self._server.server_address[:2]
        return f"http://{host}:{port}/credentials"

    @property
    def token(self) -> str:
        return self._token

    def child_env(self, base: Optional[Dict[str, str]] = None) -> Dict[str, str]:
        """An environment for a child that should use this endpoint and nothing else.

        Clearing :data:`_SHADOWING_ENV` is not tidiness. In AWS SDK v2 the
        web-identity provider is resolved before the container endpoint, so in
        a pod with IRSA a child that inherits ``AWS_ROLE_ARN`` ignores this
        endpoint entirely and uses the pod's unscoped role — succeeding, which
        is what makes it dangerous.
        """
        env = dict(os.environ if base is None else base)
        for key in _SHADOWING_ENV:
            env.pop(key, None)
        env["AWS_CONTAINER_CREDENTIALS_FULL_URI"] = self.url
        env["AWS_CONTAINER_AUTHORIZATION_TOKEN"] = self._token
        return env


# ---------------------------------------------------------------------------
# helpers
# ---------------------------------------------------------------------------


def _sts_endpoint(region: Optional[str]) -> str:
    """The STS endpoint to exchange against.

    Regional when we know the region, which is both faster and the AWS-
    recommended default; the global endpoint otherwise.
    """
    region = region or os.environ.get("AWS_REGION") or os.environ.get("AWS_DEFAULT_REGION")
    return f"https://sts.{region}.amazonaws.com/" if region else "https://sts.amazonaws.com/"


def _assume_role_with_web_identity(params: Dict[str, str], *, region: Optional[str], scoped: bool) -> VendedCredentials:
    """Call STS over plain HTTP, with no SDK and no signing.

    ``AssumeRoleWithWebIdentity`` is the one STS action that takes no AWS
    credentials — the JWT *is* the credential, which is what lets a pod
    bootstrap from a projected token in the first place. So this needs no
    SigV4, and therefore no boto3: making the scoped exchange depend on an
    optional SDK would mean the security feature is the one that silently does
    not happen on a slim image.
    """
    import urllib.error
    import urllib.parse
    import urllib.request
    import xml.etree.ElementTree as ET

    body = urllib.parse.urlencode(params).encode()
    req = urllib.request.Request(
        _sts_endpoint(region),
        data=body,
        headers={"Content-Type": "application/x-www-form-urlencoded", "Accept": "application/xml"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            payload = resp.read()
    except urllib.error.HTTPError as e:
        detail = e.read().decode(errors="replace")[:600]
        raise CredentialVendingError(_explain_sts_failure(detail, scoped)) from e
    except OSError as e:
        raise CredentialVendingError(f"could not reach STS at {_sts_endpoint(region)}: {e}") from e

    # The query API answers in XML with a namespace; strip it rather than
    # hard-code the version, which has changed before.
    def _text(tag: str) -> Optional[str]:
        for el in ET.fromstring(payload).iter():
            if el.tag.rsplit("}", 1)[-1] == tag and el.text:
                return el.text.strip()
        return None

    key, secret, session = _text("AccessKeyId"), _text("SecretAccessKey"), _text("SessionToken")
    if not key or not secret or not session:
        raise CredentialVendingError(f"STS answered without credentials: {payload.decode(errors='replace')[:400]}")
    expiry = _text("Expiration")
    return VendedCredentials(key, secret, session, _parse_expiry(expiry) if expiry else None)


def _parse_expiry(value: str) -> Optional[datetime]:
    """Parse the expiry the AWS CLI prints, tolerating its trailing Z."""
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        _logger.debug("[volume] could not parse credential expiry %r", value)
        return None


def _explain_sts_failure(detail: str, had_policy: bool) -> str:
    """Turn an STS error into something that names the likely cause.

    The two failures worth naming are the ones that look like a bug in our code
    and are not: a projected token that has aged out, and a policy that asks
    for more than the role itself has.
    """
    text = str(detail)
    hint = ""
    if "ExpiredTokenException" in text or "InvalidIdentityToken" in text:
        hint = (
            " — the projected service-account token has expired or is not accepted. It is "
            "refreshed by the kubelet on the running pod, so this usually means the token file "
            "was read once and cached; read it again on each exchange."
        )
    elif "PackedPolicyTooLarge" in text:
        hint = " — the session policy is too large for STS (2048 characters). Scope to fewer prefixes."
    elif had_policy and "AccessDenied" in text:
        hint = (
            " — a session policy can only subtract permissions. If the role itself lacks the "
            "action, granting it here changes nothing."
        )
    return f"the scoped credential exchange failed: {text}{hint}"


def vendor_for_environment(
    *,
    policy: Optional[str] = None,
    session_name: str = "union-volume",
    duration_seconds: int = 3600,
    region: Optional[str] = None,
) -> CredentialVendor:
    """Pick the best vendor this machine can support, preferring refreshable ones.

    Order, and the reason for it:

    1. **A web identity** — the only source that can be *scoped*, so it wins
       wherever it exists (inside a pod). It is also the only one that gets an
       expiry we can act on without asking anybody.
    2. **A profile** — refreshable in the sense that matters on a laptop: an
       SSO login mid-mount is picked up on the next vend.
    3. **Static keys** — works, cannot refresh, and says so.
    """
    web = WebIdentityVendor(policy=policy, session_name=session_name, duration_seconds=duration_seconds, region=region)
    if web.available:
        return web
    if os.environ.get("AWS_PROFILE"):
        return ProfileVendor()
    return StaticVendor()


def apply_credential_env(env: Dict[str, str], credential_env: Dict[str, str]) -> Dict[str, str]:
    """Point ``env`` at a credential endpoint and remove everything that would
    shadow it.

    Mutates and returns ``env``. The removal is the important half: see
    :data:`_SHADOWING_ENV`.
    """
    for key in _SHADOWING_ENV:
        env.pop(key, None)
    env.update(credential_env)
    return env


def serve_credentials(vendor: Optional[CredentialVendor] = None, **kwargs) -> LoopbackCredentialServer:
    """Start a loopback endpoint for ``vendor`` (or the best available one)."""
    server = LoopbackCredentialServer(vendor or vendor_for_environment(**kwargs))
    server.start()
    return server


__all__ = [
    "ACCESS_READ",
    "ACCESS_READ_WRITE",
    "KIND_AWS_SIGV4",
    "KIND_AZURE_SAS",
    "KIND_GCP_ACCESS_TOKEN",
    "CachedVendor",
    "CredentialVendingError",
    "CredentialVendor",
    "LoopbackCredentialServer",
    "ProfileVendor",
    "StaticVendor",
    "VendedCredentials",
    "WebIdentityVendor",
    "apply_credential_env",
    "serve_credentials",
    "session_policy",
    "vendor_for_environment",
    "volume_session_policy",
]
