"""Object-store access for the Volume commands that run on a laptop.

``flyte mount volume``, ``flyte create volume`` and ``flyte explore volume``
read the Volume's own bucket directly (the dataproxy only signs uploads), and
several object-store clients run inside one command: obstore for the index,
flyte.storage for uploads, the juicefs client for data. They do not agree on
where credentials and the region come from, so every command calls
:func:`ensure_access` before its first read, and wraps its work in
:func:`friendly_errors`.

:func:`ensure_access` puts what all of those clients read into this process:

* **Credentials.** Rust object_store reads keys from the environment and
  otherwise falls back to the cloud metadata service. It does not read
  ``$AWS_PROFILE`` or SSO, and off a cloud VM the fallback retries for minutes
  before failing. So a profile is resolved into keys here, and a laptop with
  no credentials at all fails in well under a second.
* **Region.** Every client defaults to us-east-1, and a bucket elsewhere then
  answers with a bare redirect. The region is discovered from the bucket.

:func:`friendly_errors` turns the failures with a known cause into one short
message, the same whichever client raised them.
"""

from __future__ import annotations

import contextlib
import dataclasses
import os
import socket
from pathlib import Path
from typing import Any, Callable, Iterator, Optional, Tuple, Union

import rich_click as click

from flyteplugins.union._cloud_env import (
    AWS_AMBIENT_CREDENTIALS,
    AWS_CONFIG_FILE_VAR,
    AWS_CREDENTIALS_FILE_VAR,
    AWS_DEFAULT_CONFIG_DIR,
    GCP_ADC_FILENAME,
    GCP_CONFIG_DIR_VAR,
    GCP_CREDENTIALS_VAR,
    GCP_DEFAULT_CONFIG_DIR,
    GCS_SCHEMES,
    METADATA_HOST,
    METADATA_PORT,
    S3_SCHEME,
    align_region,
    region_for,
)

_PROFILE_VAR = "AWS_PROFILE"

# Off a cloud VM the metadata address is refused or unroutable at once; this
# only bounds the wait on a network that silently drops it.
_METADATA_PROBE_SECONDS = 0.3

# --- locations --------------------------------------------------------------


def bucket_url(uri: str) -> str:
    """``scheme://bucket`` out of any object-store URI, for messages."""
    scheme, sep, rest = uri.partition("://")
    return f"{scheme}://{rest.split('/', 1)[0]}" if sep else uri


def volume_uri(vol: Any) -> Optional[str]:
    """Where a Volume is read from: its published index, else its bucket."""
    return getattr(getattr(vol, "index", None), "path", None) or getattr(vol, "bucket", None)


# --- the check ---------------------------------------------------------------


def ensure_access(uri: Optional[str], *, region: Optional[str] = None) -> None:
    """Prepare this process to read ``uri``, or fail now with what to do.

    Checks that credentials exist, not that they can read this bucket: that
    takes a request, and :func:`friendly_errors` explains it when it fails.
    ``region`` is an explicit choice (``--region``) and wins over discovery.
    Safe to call more than once: every step is skipped once it has been done.
    """
    if not uri:
        return
    if uri.startswith(S3_SCHEME):
        _ensure_aws_credentials(uri)
        align_region(region or region_for(uri))
    elif uri.startswith(GCS_SCHEMES):
        _ensure_gcp_credentials(uri)


def resolve_aws_profile() -> Optional[str]:
    """Resolve the AWS profile into keys in this process; return why not, if not.

    Into this process only, for this command's lifetime. Exported into a shell
    the keys would outlive their session and shadow the profile, so a later
    ``aws sso login`` would refresh something nothing reads.

    Once resolved, ``$AWS_PROFILE`` is dropped from this process: every AWS
    client prefers the keys anyway, and leaving it set makes flyte.storage try,
    and warn about, a boto3 profile provider it does not need.
    """
    if _has_ambient_aws_credentials() or not _aws_profile_configured():
        return None
    from flyteplugins.union.io._internal._domains import export_aws_cli_credentials

    creds, reason = export_aws_cli_credentials()
    if not creds:
        return reason
    os.environ.update(creds)
    os.environ.pop(_PROFILE_VAR, None)
    return None


def _has_ambient_aws_credentials() -> bool:
    return any(all(os.environ.get(var) for var in group) for group in AWS_AMBIENT_CREDENTIALS)


def _aws_profile_configured() -> bool:
    if os.environ.get(_PROFILE_VAR):
        return True
    aws_dir = Path.home() / AWS_DEFAULT_CONFIG_DIR
    config = os.environ.get(AWS_CONFIG_FILE_VAR) or str(aws_dir / "config")
    creds = os.environ.get(AWS_CREDENTIALS_FILE_VAR) or str(aws_dir / "credentials")
    return Path(config).is_file() or Path(creds).is_file()


def _gcp_credentials_configured() -> bool:
    if os.environ.get(GCP_CREDENTIALS_VAR):
        return True
    config_dir = os.environ.get(GCP_CONFIG_DIR_VAR) or str(Path.home().joinpath(*GCP_DEFAULT_CONFIG_DIR))
    return (Path(config_dir) / GCP_ADC_FILENAME).is_file()


def _metadata_service_reachable() -> bool:
    """Whether this is a cloud VM, whose metadata service hands out credentials.

    A TCP connect, not a credentials request: off a VM the answer comes back
    at once, and it is the answer the client spends minutes retrying towards.
    """
    try:
        with socket.create_connection((METADATA_HOST, METADATA_PORT), timeout=_METADATA_PROBE_SECONDS):
            return True
    except OSError:
        return False


def _ensure_aws_credentials(uri: str) -> None:
    if _has_ambient_aws_credentials():
        return
    profile = os.environ.get(_PROFILE_VAR)  # read first: a successful resolve drops it
    reason = resolve_aws_profile()
    if _has_ambient_aws_credentials() or _metadata_service_reachable():
        return
    login = f"aws sso login --profile {profile or '<profile>'}"
    raise click.ClickException(
        _message(
            f"No AWS credentials found for {bucket_url(uri)}.",
            reason,
            f"Log in, then run the command again:\n  {login}\n"
            f"Or select a profile with {_PROFILE_VAR}, or export AWS_ACCESS_KEY_ID / AWS_SECRET_ACCESS_KEY.",
        )
    )


def _ensure_gcp_credentials(uri: str) -> None:
    if _gcp_credentials_configured() or _metadata_service_reachable():
        return
    raise click.ClickException(
        _message(
            f"No Google Cloud credentials found for {bucket_url(uri)}.",
            "Log in, then run the command again:\n  gcloud auth application-default login\n"
            f"Or point {GCP_CREDENTIALS_VAR} at a service-account key.",
        )
    )


# --- explaining failures -------------------------------------------------------


def _expired_token_hint(text: str) -> str:
    from flyteplugins.union.io._internal._juicefs._backend import _expired_token_hint as hint

    return hint(text)


@dataclasses.dataclass(frozen=True)
class _KnownFailure:
    """An object-store failure recognised by substrings of its error text.

    The substrings are the codes S3 and GCS return, so a failure reads the same
    whether obstore or fsspec/botocore raised it. ``hint`` adds advice that
    depends on the error itself.
    """

    needles: Tuple[str, ...]
    explanation: str
    hint: Optional[Callable[[str], str]] = None


# Checked in order; the first match wins.
_KNOWN_FAILURES = (
    _KnownFailure(
        (METADATA_HOST,),
        "No credentials for {where}: the object-store client found none in the environment and fell "
        "back to a cloud metadata service, which only exists on a cloud VM.\n\n"
        "Log in (for example `aws sso login --profile <profile>` or "
        "`gcloud auth application-default login`) and run the command again.",
    ),
    _KnownFailure(
        ("expiredtoken", "token has expired", "token is expired"),
        "Your credentials for {where} have expired. Log in again (for example `aws sso login`) and run "
        "the command again.",
        hint=_expired_token_hint,
    ),
    _KnownFailure(
        ("invalidaccesskeyid", "signaturedoesnotmatch"),
        "The credentials in your environment are not valid for {where}. Check AWS_PROFILE / AWS_ACCESS_KEY_ID.",
    ),
    _KnownFailure(
        ("redirect without location", "permanentredirect", "authorizationheadermalformed"),
        "{where} is in a different region than the client used. Pass --region, or set AWS_REGION.",
    ),
    _KnownFailure(
        ("accessdenied", "forbidden", " 403", "permissionerror"),
        "Access denied reading {where}. Your credentials work, but they do not grant read access to "
        "this bucket. Use a profile or role that does.",
    ),
    _KnownFailure(
        ("nosuchkey", "nosuchbucket", "filenotfounderror", " 404"),
        "Not found: {what} does not exist, or your credentials cannot see it.",
    ),
)

_UNDERLYING_ERROR_CHARS = 200


def describe(err: BaseException, uri: Optional[str] = None) -> Optional[str]:
    """A short explanation of an object-store failure, or ``None`` if its cause is unknown."""
    text = _error_text(err)
    lowered = text.lower()
    for failure in _KNOWN_FAILURES:
        if any(needle in lowered for needle in failure.needles):
            message = failure.explanation.format(
                where=bucket_url(uri) if uri else "the bucket", what=uri or "the object"
            )
            return message + (failure.hint(text) if failure.hint else "")
    return None


@contextlib.contextmanager
def friendly_errors(
    uri: Union[str, None, Callable[[], Optional[str]]] = None,
    *,
    note: Union[str, None, Callable[[], Optional[str]]] = None,
) -> Iterator[None]:
    """Re-raise object-store failures with a known cause as one readable message.

    Anything unrecognised propagates untouched, traceback and all, so a real
    bug is never disguised as a credentials problem.

    ``uri`` and ``note`` may each be a callable, read only once a failure
    needs explaining. That is what lets a caller name a bucket it does not
    know yet when it enters the block -- a discovered bucket is resolved
    inside it, and passing the pre-resolution value meant the message said
    "the bucket" precisely when the user had not typed one and most needed to
    see which. ``note`` is appended to a recognised message, for context only
    this caller has.
    """
    try:
        yield
    except (click.ClickException, click.Abort, KeyboardInterrupt):
        raise
    except Exception as e:
        message = describe(e, uri() if callable(uri) else uri)
        if message is None:
            raise
        extra = note() if callable(note) else note
        if extra:
            message += extra
        raise click.ClickException(_message(message, f"Underlying error: {_first_line(e)}")) from None


def _error_text(err: BaseException) -> str:
    """The error and everything it was raised from, as one string to match on."""
    parts, seen = [], set()
    e: Optional[BaseException] = err
    while e is not None and id(e) not in seen:
        seen.add(id(e))
        parts.append(f"{type(e).__name__}: {e}")
        e = e.__cause__ or e.__context__
    return "\n".join(parts)


def _first_line(err: BaseException) -> str:
    lines = str(err).strip().splitlines()
    return f"{type(err).__name__}: {lines[0][:_UNDERLYING_ERROR_CHARS]}" if lines else type(err).__name__


def _message(*paragraphs: Optional[str]) -> str:
    return "\n\n".join(p for p in paragraphs if p)
