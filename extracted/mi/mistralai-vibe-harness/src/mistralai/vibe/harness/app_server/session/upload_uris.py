"""Upload references shared by Session hosts.

An ``upload://agents/<uuid>`` URI identifies a control-plane upload snapshot, without naming
its owner or storage location. An ``upload://mistral/<file_id>`` URI identifies a user-scoped
Mistral Files API v2 file (``file-`` followed by 22 base62 characters). Hosts resolve each
namespace against its own store and reject malformed ``upload://`` links. Other resource URI
schemes remain references.
"""

import re
from collections.abc import Iterable
from dataclasses import dataclass
from uuid import UUID

from .transport import SessionMessageRejectedError

UPLOAD_URI_SCHEME = "upload"
UPLOAD_URI_NAMESPACE = "agents"
MISTRAL_FILE_URI_NAMESPACE = "mistral"
_UPLOAD_URI_PREFIX = f"{UPLOAD_URI_SCHEME}://{UPLOAD_URI_NAMESPACE}/"
_MISTRAL_FILE_URI_PREFIX = f"{UPLOAD_URI_SCHEME}://{MISTRAL_FILE_URI_NAMESPACE}/"
_MISTRAL_FILE_ID_PATTERN = re.compile(r"^file-[0-9A-Za-z]{22}$")


@dataclass(frozen=True, slots=True)
class AgentsUploadRef:
    """An ``upload://agents/<uuid>`` reference resolved through the control plane."""

    upload_id: UUID


@dataclass(frozen=True, slots=True)
class MistralFileRef:
    """An ``upload://mistral/<file_id>`` reference resolved through Files API v2."""

    file_id: str


type UploadReference = AgentsUploadRef | MistralFileRef


def upload_uri(upload_id: UUID) -> str:
    return f"{_UPLOAD_URI_PREFIX}{upload_id}"


def is_valid_mistral_file_id(file_id: str) -> bool:
    """Return whether ``file_id`` matches the canonical Files API v2 shape."""
    return bool(_MISTRAL_FILE_ID_PATTERN.fullmatch(file_id))


def mistral_file_uri(file_id: str) -> str:
    """Build a canonical ``upload://mistral/<file_id>`` URI or raise ``ValueError``."""
    if not is_valid_mistral_file_id(file_id):
        raise ValueError(
            "Mistral file ids must match file-<22 base62 chars>, as the Files API returned it: "
            f"{file_id!r}"
        )
    return f"{_MISTRAL_FILE_URI_PREFIX}{file_id}"


def is_upload_uri(uri: str) -> bool:
    # Not ``urlsplit``, which raises for some malformed authorities of any scheme.
    scheme, separator, _ = uri.partition(":")
    return bool(separator) and scheme.lower() == UPLOAD_URI_SCHEME


def parse_upload_reference(uri: str) -> UploadReference | None:
    """Return a parsed upload reference, or ``None`` for a different resource scheme.

    Raise ``ValueError`` when an ``upload:`` URI is not spelled canonically as ``upload_uri`` or
    ``mistral_file_uri`` writes it, so one file has one URI: another case, a braced or hyphen-less
    UUID, an unknown authority, a query, a fragment or an extra path segment is refused.
    """
    if not is_upload_uri(uri):
        return None
    if uri.startswith(_UPLOAD_URI_PREFIX):
        try:
            upload_id = UUID(uri.removeprefix(_UPLOAD_URI_PREFIX))
        except ValueError:
            upload_id = None
        if upload_id is not None and upload_uri(upload_id) == uri:
            return AgentsUploadRef(upload_id)
        raise ValueError(
            f"upload URIs must read {_UPLOAD_URI_PREFIX}<id>, with the id lowercase and"
            f" hyphenated, as the upload returned it: {uri!r}"
        )
    if uri.startswith(_MISTRAL_FILE_URI_PREFIX):
        file_id = uri.removeprefix(_MISTRAL_FILE_URI_PREFIX)
        if is_valid_mistral_file_id(file_id):
            return MistralFileRef(file_id)
        raise ValueError(
            f"upload URIs must read {_MISTRAL_FILE_URI_PREFIX}<file_id>, with file_id matching"
            f" file-<22 base62 chars>, as the Files API returned it: {uri!r}"
        )
    raise ValueError(
        f"upload URIs must read {_UPLOAD_URI_PREFIX}<id> or {_MISTRAL_FILE_URI_PREFIX}<file_id>:"
        f" {uri!r}"
    )


def parse_upload_uri(uri: str) -> UUID | None:
    """Return an ``upload://agents/<uuid>`` upload id, or ``None`` for another namespace or scheme.

    Raise ``ValueError`` when an ``upload:`` URI is malformed.
    """
    reference = parse_upload_reference(uri)
    return reference.upload_id if isinstance(reference, AgentsUploadRef) else None


def parse_mistral_file_uri(uri: str) -> str | None:
    """Return a Files API v2 id for ``upload://mistral/<file_id>``, else ``None``.

    Returns ``None`` for another upload namespace or scheme. Raise ``ValueError`` when an
    ``upload:`` URI is malformed.
    """
    reference = parse_upload_reference(uri)
    return reference.file_id if isinstance(reference, MistralFileRef) else None


def linked_upload_references(uris: Iterable[str]) -> list[UploadReference]:
    """Collect unique upload references in order across all upload namespaces; other schemes pass.

    A malformed upload URI raises ``SessionMessageRejectedError`` coded
    ``upload_link_invalid``.
    """
    references: dict[UploadReference, None] = {}
    for uri in uris:
        try:
            reference = parse_upload_reference(uri)
        except ValueError as error:
            raise SessionMessageRejectedError(
                f"Malformed upload link: {error}", code="upload_link_invalid"
            ) from error
        if reference is not None:
            references[reference] = None
    return list(references)


def linked_upload_ids(uris: Iterable[str]) -> list[UUID]:
    """Collect unique ``upload://agents/<uuid>`` upload ids in order; valid ``upload://mistral/``
    references and other schemes pass without returning an id.

    Any malformed upload URI raises ``SessionMessageRejectedError`` coded
    ``upload_link_invalid``.
    """
    return [
        reference.upload_id
        for reference in linked_upload_references(uris)
        if isinstance(reference, AgentsUploadRef)
    ]


__all__ = [
    "MISTRAL_FILE_URI_NAMESPACE",
    "UPLOAD_URI_NAMESPACE",
    "UPLOAD_URI_SCHEME",
    "AgentsUploadRef",
    "MistralFileRef",
    "UploadReference",
    "is_upload_uri",
    "is_valid_mistral_file_id",
    "linked_upload_ids",
    "linked_upload_references",
    "mistral_file_uri",
    "parse_mistral_file_uri",
    "parse_upload_reference",
    "parse_upload_uri",
    "upload_uri",
]
