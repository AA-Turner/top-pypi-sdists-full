"""Writer-session domain claims for shared-bucket volumes.

Slice IDs feed directly into object keys, so two writer sessions sharing one
bucket under independent metadata DBs (branch forks) must never allocate the
same slice ID. The juicefs client partitions the ID space with
``--slice-domain N`` (N in the high bits of every allocated ID); this module
assigns those ``N`` uniquely with **no coordination service**: the shared
bucket itself is the ledger, via atomic create-if-absent writes (S3
conditional PUT / GCS ``ifGenerationMatch=0`` / Azure ``If-None-Match`` —
obstore's ``mode="create"`` on all three).

Layout, at a FIXED prefix in the bucket store (NOT under the volume name)::

    _uvol/domains/labels/{label}     one per user-facing branch label
    _uvol/domains/ids/{seq:07d}      one per claimed numeric domain

The prefix is deliberately independent of ``Volume.name``. A fork shares its
parent's bucket AND its parent's juicefs ``Format.Name`` (it materializes the
parent's metadata and never re-formats), so every branch in a family writes
chunks under the SAME ``{Format.Name}/chunks/`` namespace, disjointed only by
slice domain. Keying the ledger by the mutable per-branch ``Volume.name``
would put the parent and each fork in SEPARATE ledgers, so both could claim
domain 1 → identical slice IDs → identical object keys → silent cross-branch
overwrite (catastrophic for badger, which relies solely on domains). A single
per-bucket ledger makes all writers to a shared chunk namespace coordinate.
Coarser than strictly necessary — unrelated volumes in one bucket share the
1M-entry domain space — but always safe: it can only over-serialize, never
hand two live writers the same domain.

Claiming is two atomic creates: the label marker (fails fast with
:class:`DomainLabelTaken` if the label exists — "fail if non-empty"), then
one above the HIGHEST existing sequence number (racers bump and retry). The
sequence int is
the domain; the label is for humans and the GC reaper. Domains are never
reused: a retry/remount claims a fresh one (callers put the attempt in the
label), so a zombie writer keeps its own key space and can never corrupt a
successor's.
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Optional

import obstore
from flyte._logging import logger as _logger
from obstore.exceptions import AlreadyExistsError
from obstore.store import ObjectStore

from flyteplugins.union._cloud_env import AWS_CREDENTIAL_KEYS

# 20 domain bits in the slice-ID layout (see juicefs --slice-domain).
MAX_DOMAIN = (1 << 20) - 1
_SEQ_WIDTH = 7  # zero-padded; 7 digits covers MAX_DOMAIN


class DomainLabelTaken(Exception):
    """The requested branch label is already claimed in this volume."""


class DomainSpaceExhausted(Exception):
    """All ~1M writer-session domains of this volume have been claimed."""


@dataclass(frozen=True)
class DomainClaim:
    domain: int  # the integer passed to `juicefs mount --slice-domain`
    label: str
    ids_key: str
    label_key: str


# Fixed, volume-name-independent ledger prefix (see module docstring): all
# branches of a family share one per-bucket ledger so domains stay unique
# across forks. The "_uvol/" prefix cannot collide with a juicefs
# "{Format.Name}/..." data prefix.
_LEDGER_ROOT = "_uvol/domains"


def _ids_prefix() -> str:
    return f"{_LEDGER_ROOT}/ids/"


def _label_key(label: str) -> str:
    return f"{_LEDGER_ROOT}/labels/{label}"


def _validate_label(label: str) -> None:
    if not label or len(label) > 200:
        raise ValueError(f"domain label must be 1..200 chars, got {len(label)}")
    for ch in ("/", "\\", "\n"):
        if ch in label:
            raise ValueError(f"domain label may not contain {ch!r}: {label!r}")


async def claim_domain(
    store: ObjectStore,
    *,
    volume_name: str,
    label: str,
    claimed_by: Optional[str] = None,
) -> DomainClaim:
    """Atomically claim a fresh writer-session domain for ``label``.

    Raises :class:`DomainLabelTaken` if the label is already claimed (the
    caller chose an explicit branch name that exists — hard fail, per
    design), and :class:`DomainSpaceExhausted` past ~1M sessions.
    """
    _validate_label(label)
    payload = json.dumps(
        {
            "label": label,
            "claimed_by": claimed_by,
            "claimed_at": datetime.now(timezone.utc).isoformat(),
        }
    ).encode()

    label_key = _label_key(label)
    try:
        await obstore.put_async(store, label_key, payload, mode="create")
    except AlreadyExistsError:
        raise DomainLabelTaken(
            f"branch label {label!r} is already claimed in this bucket (requested by "
            f"volume {volume_name!r}); labels are one-per-writer-session — include the "
            f"retry attempt in the label, or pick a different branch name"
        ) from None

    # One above the highest existing sequence, racing via create-if-absent.
    # LIST gives a floor; 412/AlreadyExists means a racer took it — bump.
    #
    # A high-water mark, NOT a lowest-free scan, and the difference is
    # load-bearing. retire_domain writes a separate retired/ marker and never
    # deletes the ids/ one, so this prefix is append-only and max+1 is what
    # actually delivers the "domains are never reused" guarantee above: a
    # lowest-free scan would hand a retired domain's lane to a new writer, and
    # a zombie holding the old one would then share a key space with its
    # successor. Today the two happen to coincide because the prefix stays
    # dense, which is exactly why the distinction is easy to lose.
    #
    # It also means a lane can be fenced off by creating a single marker at
    # it: every later claim lands above, so everything below is skipped for
    # free. Anything that switches this to a true lowest-free scan breaks both
    # properties.
    ids_prefix = _ids_prefix()
    seq = await _highest_claimed(store) + 1
    while True:
        if seq > MAX_DOMAIN:
            raise DomainSpaceExhausted(f"volume {volume_name!r} has claimed all {MAX_DOMAIN} writer-session domains")
        ids_key = f"{ids_prefix}{seq:0{_SEQ_WIDTH}d}"
        try:
            await obstore.put_async(store, ids_key, payload, mode="create")
            return DomainClaim(domain=seq, label=label, ids_key=ids_key, label_key=label_key)
        except AlreadyExistsError:
            seq += 1


async def _highest_claimed(store: ObjectStore) -> int:
    """The highest domain ever claimed in this ledger, 0 if none."""
    ids_prefix = _ids_prefix()
    existing = await obstore.list(store, prefix=ids_prefix).collect_async()
    seq = 0
    for meta in existing:
        tail = meta["path"][len(ids_prefix) :]
        try:
            seq = max(seq, int(tail))
        except ValueError:
            continue  # foreign object under the prefix; not ours to count
    return seq


async def fence_domains(source: ObjectStore, dest: ObjectStore, *, note: Optional[str] = None) -> int:
    """Carry ``source``'s high-water mark into ``dest``'s ledger.

    A cloned volume's slices keep their IDs, and those IDs carry domains
    claimed in the source's ledger. A writer of the clone must claim a domain
    above all of them (its chunk branch starts at its domain). One marker at the
    source's highest domain is enough: claims are high-water (see
    :func:`claim_domain`), so every later claim in ``dest`` lands above it. A
    no-op when ``dest`` is already past it. Returns the fenced domain (0 if the
    source never claimed one).
    """
    high = await _highest_claimed(source)
    if high == 0 or await _highest_claimed(dest) >= high:
        return high
    payload = json.dumps({"label": None, "fence": note, "claimed_at": datetime.now(timezone.utc).isoformat()}).encode()
    try:
        await obstore.put_async(dest, f"{_ids_prefix()}{high:0{_SEQ_WIDTH}d}", payload, mode="create")
    except AlreadyExistsError:
        pass  # claimed in the meantime: fenced all the same
    return high


def _retired_key(domain: int) -> str:
    return f"{_LEDGER_ROOT}/retired/{domain:0{_SEQ_WIDTH}d}"


async def retire_domain(
    store: ObjectStore,
    *,
    volume_name: str,
    domain: int,
    reason: Optional[str] = None,
) -> None:
    """Mark a claimed domain closed: this writer session has ended and will
    never allocate in its key lanes again.

    The GC reaper treats a retired domain as immediately sweepable (dead
    objects in its lanes can be reclaimed without waiting for the zombie
    TTL). Best-effort by contract — sessions that crash before retiring are
    closed by the reaper's TTL arm instead — and idempotent: retrying a
    retire that already landed is a no-op.
    """
    payload = json.dumps(
        {
            "retired_at": datetime.now(timezone.utc).isoformat(),
            "reason": reason,
        }
    ).encode()
    try:
        await obstore.put_async(store, _retired_key(domain), payload, mode="create")
    except AlreadyExistsError:
        pass


# Rust object_store (which obstore wraps) has its own AWS credential chain, and
# it is NOT the one the AWS SDKs implement: it reads AWS_ACCESS_KEY_ID and
# friends from the environment, and otherwise goes to the EC2 instance metadata
# service. It does not read $AWS_PROFILE, ~/.aws/credentials, or SSO.
#
# In a task pod that is fine — the keys are in the environment. On a laptop
# configured the normal way it is not: the claim goes to 169.254.169.254,
# retries ten times over eight seconds, and fails with "Host is down", while the
# juicefs client itself works perfectly because the AWS *Go* SDK does read the
# profile. The result was a mount that failed on the slice-domain claim with a
# forty-line Rust backtrace and no mention of credentials.
#
# So resolve the ambient profile ourselves and hand the keys over explicitly.
# Via the `aws` CLI rather than botocore, which is not a dependency here:
# `aws configure export-credentials` covers static profiles, SSO and
# assume-role, which is the whole point — a laptop is usually on SSO.


# The expiry of a temporary credential. Deliberately NOT in the shared
# AWS_CREDENTIAL_KEYS: the caller that aligns this PROCESS's environment copies
# every key it gets straight into os.environ, and an expiry variable there is at
# best ignored and at worst read by an SDK that then rejects the credential it
# came with. A caller that wants to know when the credential dies asks for it.
_EXPIRY_KEY = "AWS_CREDENTIAL_EXPIRATION"


def _credentials_from_aws_cli(profile: Optional[str] = None, *, include_expiry: bool = False) -> dict:
    """Resolve the ambient AWS profile to concrete keys, or return ``{}``.

    Best-effort by construction: no aws CLI, an older CLI without
    ``export-credentials``, no configured profile, or a timeout all mean "we
    could not", and the caller carries on exactly as before.

    It does NOT fail quietly, though. Every way this can come back empty is
    actionable and specific — an expired SSO session, a profile that is not
    configured, an AWS CLI v1 that has no ``export-credentials`` subcommand —
    and swallowing that leaves the user with an unexplained fallback to the EC2
    metadata service several steps later. So each one is logged with the CLI's
    own stderr, which already says exactly what is wrong.
    """
    out, reason = export_aws_cli_credentials(profile, include_expiry=include_expiry)
    if reason:
        _logger.warning("[Volume] %s", reason)
    return out


def export_aws_cli_credentials(
    profile: Optional[str] = None, *, include_expiry: bool = False
) -> "tuple[dict, Optional[str]]":
    """Keys for the ambient AWS profile, and why there are none when there are none.

    The reason is the AWS CLI's own words where it has any, so a caller that
    fails on missing credentials can say exactly what to fix.
    """
    profile = profile or os.environ.get("AWS_PROFILE")
    aws = shutil.which("aws")
    if aws is None:
        return {}, (
            f"$AWS_PROFILE ({profile!r}) is set but no `aws` CLI was found to resolve it, and the "
            "object-store client cannot read profiles itself. Install the AWS CLI v2, or export "
            "AWS_ACCESS_KEY_ID / AWS_SECRET_ACCESS_KEY / AWS_SESSION_TOKEN directly."
        )
    try:
        argv = [aws, "configure", "export-credentials", "--format", "env-no-export"]
        if profile:
            argv += ["--profile", profile]
        r = subprocess.run(
            argv,
            capture_output=True,
            text=True,
            timeout=30,
            check=False,
        )
    except (OSError, subprocess.SubprocessError) as e:
        return {}, f"could not run `aws configure export-credentials`: {e}"
    if r.returncode != 0:
        return {}, (
            f"`aws configure export-credentials` failed (rc={r.returncode}) for "
            f"{f'profile {profile!r}' if profile else 'the default profile'}, so "
            f"the object-store client has no credentials: "
            f"{(r.stderr or r.stdout or '').strip()[:500] or '(no output)'}"
        )

    out = {}
    for line in r.stdout.splitlines():
        key, _, value = line.partition("=")
        key = key.strip()
        wanted = AWS_CREDENTIAL_KEYS + ((_EXPIRY_KEY,) if include_expiry else ())
        if key in wanted and value:
            out[key] = value.strip()

    if not out:
        # Exit 0 with nothing usable: an AWS CLI old enough to ignore the
        # subcommand, or a format we do not recognise.
        return {}, (
            "`aws configure export-credentials` succeeded but produced no credentials "
            f"(is this AWS CLI v1?); the object-store client has none. Output: "
            f"{(r.stdout or '').strip()[:300] or '(empty)'}"
        )
    return out, None


def store_for_bucket(bucket: str, region: Optional[str] = None, endpoint: Optional[str] = None) -> ObjectStore:
    """Object store for a volume's bucket URI, using ambient credentials
    (IRSA / workload identity / ADC) — the same environment the juicefs
    client itself runs with.

    Behind an S3-compatible endpoint (the Volume's pinned ``endpoint``, else the
    ambient ``$AWS_ENDPOINT_URL`` / ``$FLYTE_AWS_ENDPOINT``) the store is pointed
    at that host, plain ``http://`` allowed, with the access keys propeller
    injected as ``FLYTE_AWS_*`` when no ``AWS_*`` pair is set -- so the ledger
    lands in the same bucket the client writes chunks to.
    """
    from obstore.store import from_url

    if not bucket.startswith("s3://"):
        return from_url(bucket)
    kwargs: dict = {}
    if region:
        kwargs["region"] = region
    endpoint = endpoint or os.environ.get("AWS_ENDPOINT_URL") or os.environ.get("FLYTE_AWS_ENDPOINT")
    if endpoint:
        kwargs["endpoint"] = endpoint.rstrip("/")
        if endpoint.startswith("http://"):
            kwargs["client_options"] = {"allow_http": True}
    access_key = os.environ.get("AWS_ACCESS_KEY_ID") or os.environ.get("FLYTE_AWS_ACCESS_KEY_ID")
    secret_key = os.environ.get("AWS_SECRET_ACCESS_KEY") or os.environ.get("FLYTE_AWS_SECRET_ACCESS_KEY")
    token = os.environ.get("AWS_SESSION_TOKEN") or os.environ.get("FLYTE_AWS_SESSION_TOKEN")
    if not (access_key and secret_key) and os.environ.get("AWS_PROFILE"):
        # Keyed on $AWS_PROFILE deliberately, and not merely on "no keys in the
        # environment". No keys is also what an IRSA or workload-identity pod
        # looks like, and there object_store's own chain works and refreshes
        # itself — replacing it with static keys we resolved once would be a
        # downgrade on the path that matters most. $AWS_PROFILE is the signal
        # that someone expects profile-based resolution, which is exactly what
        # object_store will not do. See the note above
        # _credentials_from_aws_cli.
        resolved = _credentials_from_aws_cli()
        access_key = resolved.get("AWS_ACCESS_KEY_ID") or access_key
        secret_key = resolved.get("AWS_SECRET_ACCESS_KEY") or secret_key
        token = resolved.get("AWS_SESSION_TOKEN") or token
    if access_key and secret_key:
        kwargs["access_key_id"] = access_key
        kwargs["secret_access_key"] = secret_key
        if token:
            kwargs["session_token"] = token
    return from_url(bucket, **kwargs)
