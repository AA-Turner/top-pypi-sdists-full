"""
Company Brain module: ask the organization's knowledge and manage what it holds.

The Company Brain replaces knowledge bases. It answers for one person, the
owner of the API key: every ask, read and change runs with that person's
access. A key with no owner (the organization's default key) is refused with
403, and a key limited to a project may only ask and read inside its projects.
"""

import asyncio
import base64
import mimetypes
import time
from os import path as os_path
from typing import Any, Dict, List, Optional, Sequence, Type, TypeVar, Union
from urllib.parse import quote

from httpx import HTTPStatusError, RequestError
from pydantic import BaseModel

from xpander_sdk.consts.api_routes import APIRoute
from xpander_sdk.core.module_base import ModuleBase
from xpander_sdk.core.xpander_api_client import APIClient
from xpander_sdk.exceptions.module_exception import ModuleException
from xpander_sdk.models.configuration import Configuration
from xpander_sdk.modules.brain.models.brain import (
    AgentBrains,
    BrainAskMode,
    BrainAskResult,
    BrainContentItem,
    BrainDocument,
    BrainFact,
    BrainItem,
    BrainMe,
    BrainReadResult,
    BrainReadsAs,
    BrainScope,
    BrainSettings,
    BrainSource,
    BrainVisibility,
    Collection,
    CurrentVersionResult,
    DocumentAclEntry,
    DocumentChunk,
    DocumentIngestResult,
    DocumentVersion,
    FactStatusFilter,
    SourceConnection,
    SourceSlice,
)
from xpander_sdk.modules.brain.utils.endpoint import brain_configuration
from xpander_sdk.utils.event_loop import run_sync

M = TypeVar("M", bound=BaseModel)

#: The largest file an upload takes, as the API enforces it.
MAX_UPLOAD_BYTES = 25 * 1024 * 1024

# answers a poll retries (a gateway or controller blip), never a document's own state
_TRANSIENT_STATUSES = (502, 503, 504)

# the least time one status poll gets, even when the deadline is closer
_MIN_POLL_SECONDS = 1.0

AclInput = Sequence[Union[DocumentAclEntry, Dict[str, str]]]


def _seg(value: str) -> str:
    """One id as a URL path segment."""
    return quote(str(value), safe="")


def _acl_payload(acl: Optional[AclInput]) -> Optional[List[Dict[str, str]]]:
    if acl is None:
        return None
    out = []
    for entry in acl:
        if isinstance(entry, DocumentAclEntry):
            entry = {
                "principal_type": entry.principal_type,
                "principal_id": entry.principal_id,
            }
        out.append(
            {
                "principal_type": str(entry["principal_type"]),
                "principal_id": str(entry["principal_id"]),
            }
        )
    return out


def _content_payload(
    *,
    file_path: Optional[str],
    content: Optional[bytes],
    filename: Optional[str],
    text: Optional[str],
    url: Optional[str],
    mime_type: Optional[str],
) -> Dict[str, Any]:
    """The `kind` and body of new content: exactly one of a file, bytes, text or a URL."""
    given = [
        name
        for name, value in (
            ("file_path", file_path),
            ("content", content),
            ("text", text),
            ("url", url),
        )
        if value is not None
    ]
    if len(given) != 1:
        raise ValueError(
            "Give exactly one of file_path, content, text or url"
            + (f" (got {', '.join(given)})" if given else "")
            + "."
        )
    if text is not None:
        if not text.strip():
            raise ValueError("text is empty.")
        return {"kind": "paste", "text": text}
    if url is not None:
        return {"kind": "url", "url": url}
    if file_path is not None:
        # refuse a too-big file before reading it into memory
        if os_path.getsize(file_path) > MAX_UPLOAD_BYTES:
            raise ValueError(
                f"The file is larger than {MAX_UPLOAD_BYTES // (1024 * 1024)} MB."
            )
        with open(file_path, "rb") as f:
            # bounded: a file that grew after the size check is still refused below
            content = f.read(MAX_UPLOAD_BYTES + 1)
        filename = filename or os_path.basename(file_path)
    if not filename:
        raise ValueError("An upload from bytes needs a filename.")
    if len(content) > MAX_UPLOAD_BYTES:
        raise ValueError(
            f"The file is larger than {MAX_UPLOAD_BYTES // (1024 * 1024)} MB."
        )
    return {
        "kind": "upload",
        "filename": filename,
        "mime_type": mime_type or mimetypes.guess_type(filename)[0],
        "content_b64": base64.b64encode(content).decode("ascii"),
    }


class Brain(ModuleBase):
    """
    Client for the Company Brain.

    Ask the brain a question and open what it cites, manage collections and
    their documents, specific brains and what each agent reads, review the
    facts agents learned, and see the connected sources. Every method has an
    async form (`a` prefix) and a sync form.

    The brain answers as the owner of the configured API key. Use a personal
    key or a platform key with an owner; the organization's default key is
    refused (403).

    Args:
        configuration (Optional[Configuration]): SDK configuration. Defaults to
            the environment (`XPANDER_API_KEY`, `XPANDER_ORGANIZATION_ID`).
        base_url (Optional[str]): Where the brain's REST API lives, for example
            `https://api.xpander.ai/v1`. Defaults to `XPANDER_BRAIN_BASE_URL`,
            else derived from `configuration.base_url` (see
            `modules/brain/utils/endpoint.py`).

    Example:
        >>> from xpander_sdk import Brain
        >>> brain = Brain()
        >>> result = brain.ask("What is our parental leave policy?")
        >>> for passage in result.passages or []:
        ...     print(passage.citation.title, passage.text[:80])
        >>> full = brain.read(result.citations[0].id)
    """

    def __new__(
        cls,
        configuration: Optional[Configuration] = None,
        base_url: Optional[str] = None,
    ):
        # an explicit base URL is never shared with the default singleton
        if base_url is not None and configuration is None:
            configuration = Configuration()
        return super().__new__(cls, configuration)

    def __init__(
        self,
        configuration: Optional[Configuration] = None,
        base_url: Optional[str] = None,
    ):
        if base_url is not None and configuration is None:
            configuration = Configuration()
        super().__init__(configuration)
        if base_url is not None or not hasattr(self, "_base_url_override"):
            self._base_url_override = base_url

    # ---- transport ---------------------------------------------------------------------

    async def _request(
        self,
        path: str,
        *,
        method: str = "GET",
        payload: Any = None,
        query: Optional[Dict[str, Any]] = None,
        action: str,
    ) -> Any:
        try:
            config = brain_configuration(self.configuration, self._base_url_override)
            client = APIClient(configuration=config)
            return await client.make_request(
                path=path,
                method=method,
                payload=payload,
                query={k: v for k, v in (query or {}).items() if v is not None} or None,
            )
        except Exception as e:
            if isinstance(e, HTTPStatusError):
                raise ModuleException(e.response.status_code, e.response.text)
            if isinstance(e, RequestError):
                # the brain could not be reached (connect, DNS, read timeout): retryable
                raise ModuleException(
                    503, f"Failed to {action} - unreachable: {type(e).__name__} {e}"
                )
            raise ModuleException(500, f"Failed to {action} - {str(e)}")

    @staticmethod
    def _one(model: Type[M], data: Any, action: str) -> M:
        if not isinstance(data, dict):
            raise ModuleException(
                500, f"Failed to {action} - unexpected response: {str(data)[:200]}"
            )
        return model(**data)

    @staticmethod
    def _many(model: Type[M], data: Any, action: str) -> List[M]:
        if isinstance(data, dict) and isinstance(data.get("items"), list):
            data = data["items"]
        if not isinstance(data, list):
            raise ModuleException(
                500, f"Failed to {action} - unexpected response: {str(data)[:200]}"
            )
        return [model(**item) for item in data]

    # ---- ask and read ------------------------------------------------------------------

    async def aask(
        self,
        question: str,
        *,
        brain: Optional[str] = None,
        scope: Optional[Sequence[BrainScope]] = None,
        mode: BrainAskMode = "passages",
    ) -> BrainAskResult:
        """
        Ask the brain a question, as the key's owner.

        Args:
            question (str): The question in plain words (1 to 4000 characters).
            brain (Optional[str]): `"company"` for the Company Brain, or the id
                of a specific brain. None asks every brain the person has.
            scope (Optional[Sequence[str]]): `"onsite"` (documents stored in
                xpander) and/or `"external"` (connected systems, read live as
                the person). None looks in both.
            mode (str): `"passages"` (default) for ranked, cited passages, or
                `"answer"` for a written, cited answer.

        Returns:
            BrainAskResult: `status` is `ok` when answered; otherwise `message`
            says why the answer is empty (nothing is raised for that).

        Raises:
            ModuleException: The request failed (403: the key has no owner).
        """
        arguments: Dict[str, Any] = {"question": question, "mode": mode}
        if brain is not None:
            arguments["brain"] = brain
        if scope is not None:
            arguments["scope"] = list(scope)
        data = await self._request(
            APIRoute.BrainAsk,
            method="POST",
            payload={"arguments": arguments},
            action="ask the brain",
        )
        return self._one(BrainAskResult, data, "ask the brain")

    def ask(
        self,
        question: str,
        *,
        brain: Optional[str] = None,
        scope: Optional[Sequence[BrainScope]] = None,
        mode: BrainAskMode = "passages",
    ) -> BrainAskResult:
        """Synchronous `aask`."""
        return run_sync(self.aask(question, brain=brain, scope=scope, mode=mode))

    async def aread(
        self,
        citation_id: Optional[str] = None,
        *,
        source: Optional[str] = None,
        ref: Optional[str] = None,
    ) -> BrainReadResult:
        """
        Open one cited item in full: a citation id from an ask, or a source and its ref.

        Args:
            citation_id (Optional[str]): A citation id from an earlier ask.
            source (Optional[str]): The source the item lives in (with `ref`).
            ref (Optional[str]): The item's reference in that source.

        Returns:
            BrainReadResult: The item's text and citation.

        Raises:
            ValueError: Neither a citation id nor both source and ref were given.
            ModuleException: The request failed.
        """
        if not citation_id and not (source and ref):
            raise ValueError("Give citation_id, or both source and ref.")
        arguments: Dict[str, Any] = {}
        if citation_id:
            arguments["citation_id"] = citation_id
        else:
            arguments.update(source=source, ref=ref)
        data = await self._request(
            APIRoute.BrainRead,
            method="POST",
            payload={"arguments": arguments},
            action="read from the brain",
        )
        return self._one(BrainReadResult, data, "read from the brain")

    def read(
        self,
        citation_id: Optional[str] = None,
        *,
        source: Optional[str] = None,
        ref: Optional[str] = None,
    ) -> BrainReadResult:
        """Synchronous `aread`."""
        return run_sync(self.aread(citation_id, source=source, ref=ref))

    # ---- the caller and the org --------------------------------------------------------

    async def avisibility(self) -> BrainVisibility:
        """Whether the brain is visible to the key's owner."""
        data = await self._request(
            APIRoute.BrainVisibility, action="get brain visibility"
        )
        return self._one(BrainVisibility, data, "get brain visibility")

    def visibility(self) -> BrainVisibility:
        """Synchronous `avisibility`."""
        return run_sync(self.avisibility())

    async def ame(self) -> BrainMe:
        """What the key's owner may do: admin, create collections, share org wide."""
        data = await self._request(APIRoute.BrainMe, action="get brain rights")
        return self._one(BrainMe, data, "get brain rights")

    def me(self) -> BrainMe:
        """Synchronous `ame`."""
        return run_sync(self.ame())

    async def aget_settings(self) -> BrainSettings:
        """The organization's knowledge settings."""
        data = await self._request(
            APIRoute.BrainSettings, action="get knowledge settings"
        )
        return self._one(BrainSettings, data, "get knowledge settings")

    def get_settings(self) -> BrainSettings:
        """Synchronous `aget_settings`."""
        return run_sync(self.aget_settings())

    async def aupdate_settings(
        self,
        *,
        members_can_create_collections: Optional[bool] = None,
        members_can_share_org_wide: Optional[bool] = None,
        agents_can_propose_facts: Optional[bool] = None,
    ) -> BrainSettings:
        """Change the organization's knowledge settings (org admins only); None keeps a setting."""
        payload = {
            k: v
            for k, v in {
                "members_can_create_collections": members_can_create_collections,
                "members_can_share_org_wide": members_can_share_org_wide,
                "agents_can_propose_facts": agents_can_propose_facts,
            }.items()
            if v is not None
        }
        data = await self._request(
            APIRoute.BrainSettings,
            method="PUT",
            payload=payload,
            action="update knowledge settings",
        )
        return self._one(BrainSettings, data, "update knowledge settings")

    def update_settings(
        self,
        *,
        members_can_create_collections: Optional[bool] = None,
        members_can_share_org_wide: Optional[bool] = None,
        agents_can_propose_facts: Optional[bool] = None,
    ) -> BrainSettings:
        """Synchronous `aupdate_settings`."""
        return run_sync(
            self.aupdate_settings(
                members_can_create_collections=members_can_create_collections,
                members_can_share_org_wide=members_can_share_org_wide,
                agents_can_propose_facts=agents_can_propose_facts,
            )
        )

    # ---- collections -------------------------------------------------------------------

    async def alist_collections(self, *, mine: bool = False) -> List[Collection]:
        """
        The collections the key's owner may see.

        Args:
            mine (bool): Only the collections the key's owner owns.
        """
        data = await self._request(
            APIRoute.BrainCollections,
            query={"mine": "true"} if mine else None,
            action="list collections",
        )
        return self._many(Collection, data, "list collections")

    def list_collections(self, *, mine: bool = False) -> List[Collection]:
        """Synchronous `alist_collections`."""
        return run_sync(self.alist_collections(mine=mine))

    async def aget_collection(self, collection_id: str) -> Collection:
        """One collection by id (404 when the key's owner may not see it)."""
        data = await self._request(
            APIRoute.BrainCollection.format(collection_id=_seg(collection_id)),
            action="get collection",
        )
        return self._one(Collection, data, "get collection")

    def get_collection(self, collection_id: str) -> Collection:
        """Synchronous `aget_collection`."""
        return run_sync(self.aget_collection(collection_id))

    async def acreate_collection(
        self,
        name: str,
        *,
        description: str = "",
        audience: Optional[Sequence[str]] = None,
        owner_id: Optional[str] = None,
        project_id: Optional[str] = None,
        members_can_add_files: bool = False,
    ) -> Collection:
        """
        Create a collection.

        Args:
            name (str): The collection's name.
            description (str): What it holds.
            audience (Optional[Sequence[str]]): Who may read it: `org:*`,
                `user:<id>`, `group:<id>`, `agent:<id>`. Left out, a member's
                collection is theirs alone and an admin's is org wide.
            owner_id (Optional[str]): Its owner (admins only; members own theirs).
            project_id (Optional[str]): Its project; left out, the Default project.
            members_can_add_files (bool): Whether its readers may add files.
        """
        payload: Dict[str, Any] = {
            "name": name,
            "description": description,
            "members_can_add_files": members_can_add_files,
        }
        if audience is not None:
            payload["audience"] = list(audience)
        if owner_id is not None:
            payload["owner_id"] = owner_id
        if project_id is not None:
            payload["project_id"] = project_id
        data = await self._request(
            APIRoute.BrainCollections,
            method="POST",
            payload=payload,
            action="create collection",
        )
        return self._one(Collection, data, "create collection")

    def create_collection(
        self,
        name: str,
        *,
        description: str = "",
        audience: Optional[Sequence[str]] = None,
        owner_id: Optional[str] = None,
        project_id: Optional[str] = None,
        members_can_add_files: bool = False,
    ) -> Collection:
        """Synchronous `acreate_collection`."""
        return run_sync(
            self.acreate_collection(
                name,
                description=description,
                audience=audience,
                owner_id=owner_id,
                project_id=project_id,
                members_can_add_files=members_can_add_files,
            )
        )

    async def aupdate_collection(
        self,
        collection_id: str,
        *,
        name: Optional[str] = None,
        description: Optional[str] = None,
        audience: Optional[Sequence[str]] = None,
        owner_id: Optional[str] = None,
        project_id: Optional[str] = None,
        members_can_add_files: Optional[bool] = None,
    ) -> Collection:
        """Change a collection; only the fields given (not None) change."""
        payload: Dict[str, Any] = {
            k: v
            for k, v in {
                "name": name,
                "description": description,
                "owner_id": owner_id,
                "project_id": project_id,
                "members_can_add_files": members_can_add_files,
            }.items()
            if v is not None
        }
        if audience is not None:
            payload["audience"] = list(audience)
        data = await self._request(
            APIRoute.BrainCollection.format(collection_id=_seg(collection_id)),
            method="PATCH",
            payload=payload,
            action="update collection",
        )
        return self._one(Collection, data, "update collection")

    def update_collection(
        self,
        collection_id: str,
        *,
        name: Optional[str] = None,
        description: Optional[str] = None,
        audience: Optional[Sequence[str]] = None,
        owner_id: Optional[str] = None,
        project_id: Optional[str] = None,
        members_can_add_files: Optional[bool] = None,
    ) -> Collection:
        """Synchronous `aupdate_collection`."""
        return run_sync(
            self.aupdate_collection(
                collection_id,
                name=name,
                description=description,
                audience=audience,
                owner_id=owner_id,
                project_id=project_id,
                members_can_add_files=members_can_add_files,
            )
        )

    async def adelete_collection(self, collection_id: str) -> None:
        """Delete a collection and its documents (its owner or an org admin)."""
        await self._request(
            APIRoute.BrainCollection.format(collection_id=_seg(collection_id)),
            method="DELETE",
            action="delete collection",
        )

    def delete_collection(self, collection_id: str) -> None:
        """Synchronous `adelete_collection`."""
        return run_sync(self.adelete_collection(collection_id))

    # ---- documents ---------------------------------------------------------------------

    async def alist_documents(
        self, collection_id: str, *, limit: int = 100, offset: int = 0
    ) -> List[BrainDocument]:
        """The documents of a collection the key's owner may read, a page at a time (limit 1 to 500)."""
        data = await self._request(
            APIRoute.BrainCollectionDocuments.format(collection_id=_seg(collection_id)),
            query={"limit": limit, "offset": offset},
            action="list documents",
        )
        return self._many(BrainDocument, data, "list documents")

    def list_documents(
        self, collection_id: str, *, limit: int = 100, offset: int = 0
    ) -> List[BrainDocument]:
        """Synchronous `alist_documents`."""
        return run_sync(self.alist_documents(collection_id, limit=limit, offset=offset))

    async def aget_document(self, document_id: str) -> BrainDocument:
        """One document, with its own access list (404 when the key's owner may not read it)."""
        data = await self._request(
            APIRoute.BrainDocument.format(document_id=_seg(document_id)),
            action="get document",
        )
        return self._one(BrainDocument, data, "get document")

    def get_document(self, document_id: str) -> BrainDocument:
        """Synchronous `aget_document`."""
        return run_sync(self.aget_document(document_id))

    async def aupload_document(
        self,
        collection_id: str,
        *,
        file_path: Optional[str] = None,
        content: Optional[bytes] = None,
        filename: Optional[str] = None,
        text: Optional[str] = None,
        url: Optional[str] = None,
        title: Optional[str] = None,
        mime_type: Optional[str] = None,
        owner_id: Optional[str] = None,
        review_by: Optional[str] = None,
        acl: Optional[AclInput] = None,
    ) -> DocumentIngestResult:
        """
        Add a document to a collection: a file, raw bytes, pasted text or a public URL.

        Give exactly one of `file_path`, `content` (with `filename`), `text` or
        `url`. Files are sent inline (25 MB at most). Parsing and embedding run
        in the background; use `wait_until_ready` to wait for them.

        Args:
            collection_id (str): The collection to add to.
            file_path (Optional[str]): A local file to upload.
            content (Optional[bytes]): File bytes to upload (needs `filename`).
            filename (Optional[str]): The file's name (defaults to the path's).
            text (Optional[str]): Text to add as a document.
            url (Optional[str]): A public http(s) page or file to import.
            title (Optional[str]): The document's title (defaults to the
                filename or URL).
            mime_type (Optional[str]): The file's type (guessed from the name).
            owner_id (Optional[str]): The document's owner.
            review_by (Optional[str]): A review date, `YYYY-MM-DD`.
            acl (Optional[Sequence]): The document's own access list, entries
                of `{"principal_type": "user"|"group", "principal_id": ...}`
                (its collection's owner or an admin only).

        Returns:
            DocumentIngestResult: The new document and version ids, and status.

        Raises:
            ValueError: Not exactly one content was given, or the file is too big.
            ModuleException: The request failed.
        """
        payload = _content_payload(
            file_path=file_path,
            content=content,
            filename=filename,
            text=text,
            url=url,
            mime_type=mime_type,
        )
        for key, value in (
            ("title", title),
            ("owner_id", owner_id),
            ("review_by", review_by),
            ("acl", _acl_payload(acl)),
        ):
            if value is not None:
                payload[key] = value
        data = await self._request(
            APIRoute.BrainCollectionDocuments.format(collection_id=_seg(collection_id)),
            method="POST",
            payload=payload,
            action="upload document",
        )
        return self._one(DocumentIngestResult, data, "upload document")

    def upload_document(
        self,
        collection_id: str,
        *,
        file_path: Optional[str] = None,
        content: Optional[bytes] = None,
        filename: Optional[str] = None,
        text: Optional[str] = None,
        url: Optional[str] = None,
        title: Optional[str] = None,
        mime_type: Optional[str] = None,
        owner_id: Optional[str] = None,
        review_by: Optional[str] = None,
        acl: Optional[AclInput] = None,
    ) -> DocumentIngestResult:
        """Synchronous `aupload_document`."""
        return run_sync(
            self.aupload_document(
                collection_id,
                file_path=file_path,
                content=content,
                filename=filename,
                text=text,
                url=url,
                title=title,
                mime_type=mime_type,
                owner_id=owner_id,
                review_by=review_by,
                acl=acl,
            )
        )

    async def aupdate_document(
        self,
        document_id: str,
        *,
        title: Optional[str] = None,
        owner_id: Optional[str] = None,
        review_by: Optional[str] = None,
        acl: Optional[AclInput] = None,
    ) -> BrainDocument:
        """Change a document's title, owner, review date or own access list; None keeps a field."""
        payload: Dict[str, Any] = {
            k: v
            for k, v in {
                "title": title,
                "owner_id": owner_id,
                "review_by": review_by,
                "acl": _acl_payload(acl),
            }.items()
            if v is not None
        }
        data = await self._request(
            APIRoute.BrainDocument.format(document_id=_seg(document_id)),
            method="PATCH",
            payload=payload,
            action="update document",
        )
        return self._one(BrainDocument, data, "update document")

    def update_document(
        self,
        document_id: str,
        *,
        title: Optional[str] = None,
        owner_id: Optional[str] = None,
        review_by: Optional[str] = None,
        acl: Optional[AclInput] = None,
    ) -> BrainDocument:
        """Synchronous `aupdate_document`."""
        return run_sync(
            self.aupdate_document(
                document_id,
                title=title,
                owner_id=owner_id,
                review_by=review_by,
                acl=acl,
            )
        )

    async def adelete_document(self, document_id: str) -> None:
        """Delete a document and all its versions."""
        await self._request(
            APIRoute.BrainDocument.format(document_id=_seg(document_id)),
            method="DELETE",
            action="delete document",
        )

    def delete_document(self, document_id: str) -> None:
        """Synchronous `adelete_document`."""
        return run_sync(self.adelete_document(document_id))

    async def alist_versions(self, document_id: str) -> List[DocumentVersion]:
        """A document's versions, newest first; `current` marks the one that answers."""
        data = await self._request(
            APIRoute.BrainDocumentVersions.format(document_id=_seg(document_id)),
            action="list document versions",
        )
        return self._many(DocumentVersion, data, "list document versions")

    def list_versions(self, document_id: str) -> List[DocumentVersion]:
        """Synchronous `alist_versions`."""
        return run_sync(self.alist_versions(document_id))

    async def aadd_version(
        self,
        document_id: str,
        *,
        file_path: Optional[str] = None,
        content: Optional[bytes] = None,
        filename: Optional[str] = None,
        text: Optional[str] = None,
        url: Optional[str] = None,
        mime_type: Optional[str] = None,
    ) -> DocumentIngestResult:
        """
        Add a new version of a document (same content options as `upload_document`).

        The current version keeps answering until the new one is ready.
        """
        payload = _content_payload(
            file_path=file_path,
            content=content,
            filename=filename,
            text=text,
            url=url,
            mime_type=mime_type,
        )
        data = await self._request(
            APIRoute.BrainDocumentVersions.format(document_id=_seg(document_id)),
            method="POST",
            payload=payload,
            action="add document version",
        )
        return self._one(DocumentIngestResult, data, "add document version")

    def add_version(
        self,
        document_id: str,
        *,
        file_path: Optional[str] = None,
        content: Optional[bytes] = None,
        filename: Optional[str] = None,
        text: Optional[str] = None,
        url: Optional[str] = None,
        mime_type: Optional[str] = None,
    ) -> DocumentIngestResult:
        """Synchronous `aadd_version`."""
        return run_sync(
            self.aadd_version(
                document_id,
                file_path=file_path,
                content=content,
                filename=filename,
                text=text,
                url=url,
                mime_type=mime_type,
            )
        )

    async def aset_current_version(
        self, document_id: str, version_id: str
    ) -> CurrentVersionResult:
        """Roll a document to another ready version (rebuilt first when needed)."""
        data = await self._request(
            APIRoute.BrainDocumentCurrentVersion.format(
                document_id=_seg(document_id), version_id=_seg(version_id)
            ),
            method="POST",
            payload={},
            action="set current document version",
        )
        return self._one(CurrentVersionResult, data, "set current document version")

    def set_current_version(
        self, document_id: str, version_id: str
    ) -> CurrentVersionResult:
        """Synchronous `aset_current_version`."""
        return run_sync(self.aset_current_version(document_id, version_id))

    async def alist_chunks(self, document_id: str) -> List[DocumentChunk]:
        """How the parser split the document's current version."""
        data = await self._request(
            APIRoute.BrainDocumentChunks.format(document_id=_seg(document_id)),
            action="list document chunks",
        )
        return self._many(DocumentChunk, data, "list document chunks")

    def list_chunks(self, document_id: str) -> List[DocumentChunk]:
        """Synchronous `alist_chunks`."""
        return run_sync(self.alist_chunks(document_id))

    async def await_until_ready(
        self,
        document_id: Union[str, DocumentIngestResult],
        *,
        timeout: float = 600.0,
        poll_interval: float = 2.0,
    ) -> BrainDocument:
        """
        Wait until a document's newest version is ready to answer.

        Args:
            document_id: A document id, or the result of `upload_document` /
                `add_version`.
            timeout (float): Seconds to wait before giving up.
            poll_interval (float): Seconds between status checks.

        Returns:
            BrainDocument: The document, ready.

        Raises:
            ModuleException: 422 when ingestion failed (with the reason), 408
                when it is still running after `timeout`, or the request's
                own error.
        """
        if isinstance(document_id, DocumentIngestResult):
            document_id = document_id.document_id
        deadline = time.monotonic() + timeout
        while True:
            # one poll never outlives the caller's deadline (the HTTP client's own timeout is long)
            budget = max(deadline - time.monotonic(), _MIN_POLL_SECONDS)
            try:
                doc: Optional[BrainDocument] = await asyncio.wait_for(
                    self.aget_document(document_id), timeout=budget
                )
            except asyncio.TimeoutError:
                doc = None
            except ModuleException as e:
                # a gateway or network blip while polling is not the document's answer: poll again
                if e.status_code not in _TRANSIENT_STATUSES:
                    raise
                doc = None
            if doc is not None and doc.is_ready:
                return doc
            if doc is not None and doc.is_failed:
                raise ModuleException(
                    422,
                    f"Document {document_id} failed to ingest: {doc.error or 'unknown reason'}",
                )
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                state = doc.status if doc is not None else "unreachable"
                raise ModuleException(
                    408,
                    f"Document {document_id} is still {state} after {timeout:g}s.",
                )
            await asyncio.sleep(min(poll_interval, remaining))

    def wait_until_ready(
        self,
        document_id: Union[str, DocumentIngestResult],
        *,
        timeout: float = 600.0,
        poll_interval: float = 2.0,
    ) -> BrainDocument:
        """Synchronous `await_until_ready`."""
        return run_sync(
            self.await_until_ready(
                document_id, timeout=timeout, poll_interval=poll_interval
            )
        )

    # ---- brains ------------------------------------------------------------------------

    async def alist_brains(self) -> List[BrainItem]:
        """The Company Brain and every specific brain of the organization."""
        data = await self._request(APIRoute.BrainBrains, action="list brains")
        return self._many(BrainItem, data, "list brains")

    def list_brains(self) -> List[BrainItem]:
        """Synchronous `alist_brains`."""
        return run_sync(self.alist_brains())

    async def aget_brain(self, brain_id: str) -> BrainItem:
        """One brain by id."""
        data = await self._request(
            APIRoute.BrainBrain.format(brain_id=_seg(brain_id)), action="get brain"
        )
        return self._one(BrainItem, data, "get brain")

    def get_brain(self, brain_id: str) -> BrainItem:
        """Synchronous `aget_brain`."""
        return run_sync(self.aget_brain(brain_id))

    async def acreate_brain(
        self,
        name: str,
        *,
        description: str = "",
        reads_as: BrainReadsAs = "user",
        owner_id: Optional[str] = None,
        project_id: Optional[str] = None,
        collections: Optional[Sequence[str]] = None,
        sources: Optional[Sequence[Union[SourceSlice, Dict[str, Any]]]] = None,
    ) -> BrainItem:
        """
        Create a specific brain.

        Args:
            name (str): Its name (unique in the organization).
            description (str): What it knows.
            reads_as (str): `"user"` reads as the person asking, `"agent"` as
                the agent it is attached to.
            owner_id (Optional[str]): Its owner (defaults to the key's owner).
            project_id (Optional[str]): Its project; left out, the Default project.
            collections (Optional[Sequence[str]]): Collection ids it holds.
            sources (Optional[Sequence]): Source slices it holds,
                `{"source": <source id>, "scope": <optional scope>}`.
        """
        payload: Dict[str, Any] = {
            "name": name,
            "description": description,
            "reads_as": reads_as,
            "collections": list(collections or []),
            "sources": [
                s.model_dump(exclude_none=True) if isinstance(s, SourceSlice) else s
                for s in (sources or [])
            ],
        }
        if owner_id is not None:
            payload["owner_id"] = owner_id
        if project_id is not None:
            payload["project_id"] = project_id
        data = await self._request(
            APIRoute.BrainBrains, method="POST", payload=payload, action="create brain"
        )
        return self._one(BrainItem, data, "create brain")

    def create_brain(
        self,
        name: str,
        *,
        description: str = "",
        reads_as: BrainReadsAs = "user",
        owner_id: Optional[str] = None,
        project_id: Optional[str] = None,
        collections: Optional[Sequence[str]] = None,
        sources: Optional[Sequence[Union[SourceSlice, Dict[str, Any]]]] = None,
    ) -> BrainItem:
        """Synchronous `acreate_brain`."""
        return run_sync(
            self.acreate_brain(
                name,
                description=description,
                reads_as=reads_as,
                owner_id=owner_id,
                project_id=project_id,
                collections=collections,
                sources=sources,
            )
        )

    async def aupdate_brain(
        self,
        brain_id: str,
        *,
        name: Optional[str] = None,
        description: Optional[str] = None,
        reads_as: Optional[BrainReadsAs] = None,
        owner_id: Optional[str] = None,
        project_id: Optional[str] = None,
        collections: Optional[Sequence[str]] = None,
        sources: Optional[Sequence[Union[SourceSlice, Dict[str, Any]]]] = None,
    ) -> BrainItem:
        """
        Change a brain; only the fields given (not None) change.

        `collections` and `sources`, when given, replace what the brain holds.
        The Company Brain keeps its name and has no contents list.
        """
        payload: Dict[str, Any] = {
            k: v
            for k, v in {
                "name": name,
                "description": description,
                "reads_as": reads_as,
                "owner_id": owner_id,
                "project_id": project_id,
            }.items()
            if v is not None
        }
        if collections is not None:
            payload["collections"] = list(collections)
        if sources is not None:
            payload["sources"] = [
                s.model_dump(exclude_none=True) if isinstance(s, SourceSlice) else s
                for s in sources
            ]
        data = await self._request(
            APIRoute.BrainBrain.format(brain_id=_seg(brain_id)),
            method="PATCH",
            payload=payload,
            action="update brain",
        )
        return self._one(BrainItem, data, "update brain")

    def update_brain(
        self,
        brain_id: str,
        *,
        name: Optional[str] = None,
        description: Optional[str] = None,
        reads_as: Optional[BrainReadsAs] = None,
        owner_id: Optional[str] = None,
        project_id: Optional[str] = None,
        collections: Optional[Sequence[str]] = None,
        sources: Optional[Sequence[Union[SourceSlice, Dict[str, Any]]]] = None,
    ) -> BrainItem:
        """Synchronous `aupdate_brain`."""
        return run_sync(
            self.aupdate_brain(
                brain_id,
                name=name,
                description=description,
                reads_as=reads_as,
                owner_id=owner_id,
                project_id=project_id,
                collections=collections,
                sources=sources,
            )
        )

    async def adelete_brain(self, brain_id: str) -> None:
        """Delete a specific brain (the Company Brain cannot be deleted: 409)."""
        await self._request(
            APIRoute.BrainBrain.format(brain_id=_seg(brain_id)),
            method="DELETE",
            action="delete brain",
        )

    def delete_brain(self, brain_id: str) -> None:
        """Synchronous `adelete_brain`."""
        return run_sync(self.adelete_brain(brain_id))

    async def alist_brain_contents(self, brain_id: str) -> List[BrainContentItem]:
        """What a brain holds: collections and source slices."""
        data = await self._request(
            APIRoute.BrainBrainContents.format(brain_id=_seg(brain_id)),
            action="list brain contents",
        )
        return self._many(BrainContentItem, data, "list brain contents")

    def list_brain_contents(self, brain_id: str) -> List[BrainContentItem]:
        """Synchronous `alist_brain_contents`."""
        return run_sync(self.alist_brain_contents(brain_id))

    async def aadd_brain_content(
        self,
        brain_id: str,
        *,
        collection_id: Optional[str] = None,
        source_id: Optional[str] = None,
        scope: Optional[str] = None,
    ) -> BrainContentItem:
        """Add a collection, or a slice of a source (with an optional scope), to a brain."""
        if bool(collection_id) == bool(source_id):
            raise ValueError("Give exactly one of collection_id or source_id.")
        payload: Dict[str, Any] = (
            {"kind": "collection", "ref": collection_id}
            if collection_id
            else {"kind": "source_scope", "ref": source_id, "scope": scope}
        )
        data = await self._request(
            APIRoute.BrainBrainContents.format(brain_id=_seg(brain_id)),
            method="POST",
            payload=payload,
            action="add brain content",
        )
        return self._one(BrainContentItem, data, "add brain content")

    def add_brain_content(
        self,
        brain_id: str,
        *,
        collection_id: Optional[str] = None,
        source_id: Optional[str] = None,
        scope: Optional[str] = None,
    ) -> BrainContentItem:
        """Synchronous `aadd_brain_content`."""
        return run_sync(
            self.aadd_brain_content(
                brain_id, collection_id=collection_id, source_id=source_id, scope=scope
            )
        )

    async def aremove_brain_content(self, brain_id: str, content_id: str) -> None:
        """Remove one content item (by its id in `list_brain_contents`) from a brain."""
        await self._request(
            APIRoute.BrainBrainContent.format(
                brain_id=_seg(brain_id), content_id=_seg(content_id)
            ),
            method="DELETE",
            action="remove brain content",
        )

    def remove_brain_content(self, brain_id: str, content_id: str) -> None:
        """Synchronous `aremove_brain_content`."""
        return run_sync(self.aremove_brain_content(brain_id, content_id))

    # ---- what an agent reads -----------------------------------------------------------

    async def aget_agent_brains(self, agent_id: str) -> AgentBrains:
        """Whether an agent reads the Company Brain, and its attached brains and collections."""
        data = await self._request(
            APIRoute.BrainAgentBrains.format(agent_id=_seg(agent_id)),
            action="get agent brains",
        )
        return self._one(AgentBrains, data, "get agent brains")

    def get_agent_brains(self, agent_id: str) -> AgentBrains:
        """Synchronous `aget_agent_brains`."""
        return run_sync(self.aget_agent_brains(agent_id))

    async def aset_agent_brains(
        self,
        agent_id: str,
        *,
        company: Optional[bool] = None,
        brains: Optional[Sequence[str]] = None,
        collections: Optional[Sequence[str]] = None,
    ) -> AgentBrains:
        """
        Set what an agent reads (at most 50 brains and collections together).

        Lists given replace the current ones; a value left as None is read
        first and sent back unchanged. The API has no atomic attach, so two
        concurrent changes to the same agent can overwrite each other: make
        them from one place.

        Args:
            agent_id (str): The agent.
            company (Optional[bool]): Turn the Company Brain on or off. None
                keeps the current setting.
            brains (Optional[Sequence[str]]): The specific brains to attach,
                replacing the current list. None keeps the current list.
            collections (Optional[Sequence[str]]): Collections to attach
                straight to the agent, replacing the current list. None keeps
                the current list.

        Returns:
            AgentBrains: What the agent reads now.
        """
        if company is None or brains is None:
            current = await self.aget_agent_brains(agent_id)
            company = current.company if company is None else company
            brains = current.brains if brains is None else brains
        payload: Dict[str, Any] = {"company": company, "brains": list(brains)}
        if collections is not None:
            payload["collections"] = list(collections)
        data = await self._request(
            APIRoute.BrainAgentBrains.format(agent_id=_seg(agent_id)),
            method="PUT",
            payload=payload,
            action="set agent brains",
        )
        return self._one(AgentBrains, data, "set agent brains")

    def set_agent_brains(
        self,
        agent_id: str,
        *,
        company: Optional[bool] = None,
        brains: Optional[Sequence[str]] = None,
        collections: Optional[Sequence[str]] = None,
    ) -> AgentBrains:
        """Synchronous `aset_agent_brains`."""
        return run_sync(
            self.aset_agent_brains(
                agent_id, company=company, brains=brains, collections=collections
            )
        )

    # ---- learned facts -----------------------------------------------------------------

    async def alist_facts(
        self,
        *,
        status: FactStatusFilter = "proposed",
        mine: bool = False,
        limit: int = 100,
    ) -> List[BrainFact]:
        """
        Facts agents learned, newest first.

        Args:
            status (str): `proposed` (default), `approved`, `rejected` or `all`.
            mine (bool): Only the facts the key's owner reviews.
            limit (int): At most this many (1 to 200).
        """
        data = await self._request(
            APIRoute.BrainFacts,
            query={"status": status, "owner": "me" if mine else None, "limit": limit},
            action="list facts",
        )
        return self._many(BrainFact, data, "list facts")

    def list_facts(
        self,
        *,
        status: FactStatusFilter = "proposed",
        mine: bool = False,
        limit: int = 100,
    ) -> List[BrainFact]:
        """Synchronous `alist_facts`."""
        return run_sync(self.alist_facts(status=status, mine=mine, limit=limit))

    async def aget_fact(self, fact_id: str) -> BrainFact:
        """One learned fact by id."""
        data = await self._request(
            APIRoute.BrainFact.format(fact_id=_seg(fact_id)), action="get fact"
        )
        return self._one(BrainFact, data, "get fact")

    def get_fact(self, fact_id: str) -> BrainFact:
        """Synchronous `aget_fact`."""
        return run_sync(self.aget_fact(fact_id))

    async def aapprove_fact(
        self, fact_id: str, *, text: Optional[str] = None
    ) -> BrainFact:
        """Approve a proposed fact, optionally with edited text (its reviewer only)."""
        data = await self._request(
            APIRoute.BrainFactApprove.format(fact_id=_seg(fact_id)),
            method="POST",
            payload={"text": text} if text is not None else {},
            action="approve fact",
        )
        return self._one(BrainFact, data, "approve fact")

    def approve_fact(self, fact_id: str, *, text: Optional[str] = None) -> BrainFact:
        """Synchronous `aapprove_fact`."""
        return run_sync(self.aapprove_fact(fact_id, text=text))

    async def areject_fact(self, fact_id: str) -> BrainFact:
        """Reject a proposed fact (its reviewer only)."""
        data = await self._request(
            APIRoute.BrainFactReject.format(fact_id=_seg(fact_id)),
            method="POST",
            payload={},
            action="reject fact",
        )
        return self._one(BrainFact, data, "reject fact")

    def reject_fact(self, fact_id: str) -> BrainFact:
        """Synchronous `areject_fact`."""
        return run_sync(self.areject_fact(fact_id))

    async def adelete_fact(self, fact_id: str) -> None:
        """Delete a learned fact in any status (its reviewer only); agents stop using it at once."""
        await self._request(
            APIRoute.BrainFact.format(fact_id=_seg(fact_id)),
            method="DELETE",
            action="delete fact",
        )

    def delete_fact(self, fact_id: str) -> None:
        """Synchronous `adelete_fact`."""
        return run_sync(self.adelete_fact(fact_id))

    # ---- sources -----------------------------------------------------------------------

    async def alist_sources(self) -> List[BrainSource]:
        """The sources the brain reads: on-site knowledge and connected systems."""
        data = await self._request(APIRoute.BrainSources, action="list sources")
        return self._many(BrainSource, data, "list sources")

    def list_sources(self) -> List[BrainSource]:
        """Synchronous `alist_sources`."""
        return run_sync(self.alist_sources())

    async def aget_source(self, source_id: str) -> BrainSource:
        """One source by id."""
        data = await self._request(
            APIRoute.BrainSource.format(source_id=_seg(source_id)),
            action="get source",
        )
        return self._one(BrainSource, data, "get source")

    def get_source(self, source_id: str) -> BrainSource:
        """Synchronous `aget_source`."""
        return run_sync(self.aget_source(source_id))

    async def aget_source_connection(self, source_id: str) -> SourceConnection:
        """The key owner's own connection to a source, with a sign-in link when missing."""
        data = await self._request(
            APIRoute.BrainSourceConnection.format(source_id=_seg(source_id)),
            action="get source connection",
        )
        return self._one(SourceConnection, data, "get source connection")

    def get_source_connection(self, source_id: str) -> SourceConnection:
        """Synchronous `aget_source_connection`."""
        return run_sync(self.aget_source_connection(source_id))
