"""Upload references shared by Session hosts.

An ``upload://agents/<uuid>`` URI identifies an uploaded snapshot, without naming
its owner or storage location. Hosts resolve it in their own upload store and
reject links they cannot resolve. Other resource URI schemes remain references.
"""

from collections.abc import Iterable
from uuid import UUID

from .transport import SessionMessageRejectedError

UPLOAD_URI_SCHEME = "upload"
UPLOAD_URI_NAMESPACE = "agents"
_UPLOAD_URI_PREFIX = f"{UPLOAD_URI_SCHEME}://{UPLOAD_URI_NAMESPACE}/"


def upload_uri(upload_id: UUID) -> str:
    return f"{_UPLOAD_URI_PREFIX}{upload_id}"


def is_upload_uri(uri: str) -> bool:
    # Not ``urlsplit``, which raises for some malformed authorities of any scheme.
    scheme, separator, _ = uri.partition(":")
    return bool(separator) and scheme.lower() == UPLOAD_URI_SCHEME


def parse_upload_uri(uri: str) -> UUID | None:
    """Return an upload id, or ``None`` for a different resource scheme.

    Raise ``ValueError`` when an upload URI is not spelled as ``upload_uri`` writes it, so one
    upload has one URI: another case, a braced or hyphen-less id, a query or a fragment is refused.
    """
    if not is_upload_uri(uri):
        return None
    try:
        upload_id = UUID(uri.removeprefix(_UPLOAD_URI_PREFIX))
    except ValueError:
        upload_id = None
    if upload_id is None or upload_uri(upload_id) != uri:
        raise ValueError(
            f"upload URIs must read {_UPLOAD_URI_PREFIX}<id>, with the id lowercase and"
            f" hyphenated, as the upload returned it: {uri!r}"
        )
    return upload_id


def linked_upload_ids(uris: Iterable[str]) -> list[UUID]:
    """Collect unique upload ids in order; other schemes pass as references.

    A malformed upload URI raises ``SessionMessageRejectedError`` coded
    ``upload_link_invalid``.
    """
    upload_ids: dict[UUID, None] = {}
    for uri in uris:
        try:
            upload_id = parse_upload_uri(uri)
        except ValueError as error:
            raise SessionMessageRejectedError(
                f"Malformed upload link: {error}", code="upload_link_invalid"
            ) from error
        if upload_id is not None:
            upload_ids[upload_id] = None
    return list(upload_ids)


__all__ = [
    "UPLOAD_URI_NAMESPACE",
    "UPLOAD_URI_SCHEME",
    "is_upload_uri",
    "linked_upload_ids",
    "parse_upload_uri",
    "upload_uri",
]
