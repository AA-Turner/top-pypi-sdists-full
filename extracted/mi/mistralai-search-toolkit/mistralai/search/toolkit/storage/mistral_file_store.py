from typing import BinaryIO

from mistralai.client import Mistral
from mistralai.client.models.file import File
from mistralai.client.models.filepurpose import FilePurpose
from mistralai.client.types import UNSET, OptionalNullable

from mistralai.search.toolkit.clients.mistral import build_mistral_client
from mistralai.search.toolkit.context import RetrievalContext, resolve_mistral_http_headers


class MistralFileStore:
    """Thin wrapper over the Mistral files API.

    Unlike :class:`ObjectStorage`, the Mistral file store assigns the id
    server-side: ``upload`` returns the id that must be used with
    ``download``. It is therefore not modelled as an ``ObjectStorage``.
    """

    def __init__(self, client: Mistral | None = None, headers: dict[str, str] | None = None) -> None:
        self.client = client or build_mistral_client()
        self.headers = headers if headers is not None else {}

    async def upload(
        self,
        content: bytes | BinaryIO,
        *,
        file_name: str,
        purpose: FilePurpose = "batch",
        expiry: int | None = None,
        timeout_ms: int | None = None,
        context: RetrievalContext = RetrievalContext(),
    ) -> str:
        """Upload a file and return its server-assigned id.

        When ``expiry`` (in hours) is set, the file is scheduled for automatic
        deletion by the Mistral files API; when it is ``None`` the account
        default retention applies and the caller is responsible for deletion.
        """
        headers = await resolve_mistral_http_headers(self.headers, context)
        expiry_arg: OptionalNullable[int] = UNSET if expiry is None else expiry
        uploaded_file = await self.client.files.upload_async(
            file=File(file_name=file_name, content=content),
            purpose=purpose,
            expiry=expiry_arg,
            timeout_ms=timeout_ms,
            http_headers=headers,
        )
        return uploaded_file.id

    async def download(
        self,
        file_id: str,
        *,
        context: RetrievalContext = RetrievalContext(),
    ) -> bytes:
        """Download a file's content by its id."""
        headers = await resolve_mistral_http_headers(self.headers, context)
        response = await self.client.files.download_async(
            file_id=file_id,
            http_headers=headers,
        )
        try:
            return await response.aread()
        finally:
            await response.aclose()

    async def delete(
        self,
        file_id: str,
        *,
        context: RetrievalContext = RetrievalContext(),
    ) -> None:
        """Delete a file by its id."""
        headers = await resolve_mistral_http_headers(self.headers, context)
        await self.client.files.delete_async(
            file_id=file_id,
            http_headers=headers,
        )
