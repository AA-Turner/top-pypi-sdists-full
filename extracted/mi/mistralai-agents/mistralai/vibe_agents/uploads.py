"""Files uploaded to a remote Session: their URIs, and the upload contract both sides share.

An upload URI names a file the control plane stores for a Session, for example
``upload://agents/0199c5e1-8a3b-7d42-9f20-3c5e7a2b1d84``. The authority is the namespace of
the resolver, not a tenant, and the path is the opaque upload id: nothing in the URI says
where the bytes are stored.

The control plane and its clients also share the size and name limits of one upload. This
module re-exports them from Harness: the limits from ``file_metadata``, the URI helpers from
``upload_uris``. ``UploadName`` holds a declared name to those limits.
Clients infer declared media types with Harness ``guess_mime_type``, which is Python's
``mimetypes`` plus a few code extensions such as ``.ts`` mapped to source types, or supply
one explicitly.
"""

from typing import Annotated

from pydantic import AfterValidator, StringConstraints

from mistralai.vibe.harness.app_server.session.file_metadata import MAX_UPLOAD_BYTES, MAX_UPLOAD_NAME_LENGTH
from mistralai.vibe.harness.app_server.session.upload_uris import (
    UPLOAD_URI_NAMESPACE,
    UPLOAD_URI_SCHEME,
    is_upload_uri,
    parse_upload_uri,
    upload_uri,
)


def _without_nul(value: str) -> str:
    if "\x00" in value:
        raise ValueError("must not contain NUL characters")
    return value


# The control plane stores the name in a PostgreSQL text column, which cannot hold NUL.
UploadName = Annotated[
    str, StringConstraints(min_length=1, max_length=MAX_UPLOAD_NAME_LENGTH), AfterValidator(_without_nul)
]
"""The name an upload declares: 1 to ``MAX_UPLOAD_NAME_LENGTH`` characters, without NUL."""

__all__ = [
    "MAX_UPLOAD_BYTES",
    "MAX_UPLOAD_NAME_LENGTH",
    "UPLOAD_URI_NAMESPACE",
    "UPLOAD_URI_SCHEME",
    "UploadName",
    "is_upload_uri",
    "parse_upload_uri",
    "upload_uri",
]
