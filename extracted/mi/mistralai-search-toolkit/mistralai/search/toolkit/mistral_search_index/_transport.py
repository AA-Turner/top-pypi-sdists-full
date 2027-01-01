"""Thin async wrapper over the mistralai client's low level request path.

The only file that touches the SDK internals. When the generated client gains a typed
context.search_indexes namespace, the swap is contained here.

Data plane: ingest, delete, search.
Control plane: create, update, delete, get index.

Every request carries the call context's Mistral client headers, so a context holding an
``Authorization`` header decides who the request acts as, whatever client the transport was built with.
"""

import json
from typing import Any, Literal, TypeVar

from mistralai.client import Mistral

from mistralai.search.toolkit.context import IngestContext, RetrievalContext, resolve_mistral_http_headers
from mistralai.search.toolkit.mistral_search_index.errors import raise_for_status
from mistralai.search.toolkit.mistral_search_index.models import (
    DeleteDocumentsResponse,
    DeleteMistralSearchIndexResponse,
    IngestDocumentsResponse,
    MistralSearchIndexResponse,
    NavigationResponse,
    SearchResponse,
)
from mistralai.search.toolkit.mistral_search_index.retriever import Retriever

_BASE = "/v1/context/search-indexes"
_Operation = Literal["ingest", "delete", "search", "lifecycle", "navigation"]
_T = TypeVar("_T", bound=Any)


class MistralSearchIndexTransport:
    def __init__(
        self,
        client: Mistral,
        index_name: str,
        *,
        timeout_ms: int | None = None,
    ) -> None:
        self._client = client
        self._index_name = index_name
        self._index_uuid: str | None = None
        self._timeout_ms = timeout_ms

    @property
    def index_uuid(self) -> str | None:
        """Server-assigned index UUID, populated after a lifecycle call (create/get)."""
        return self._index_uuid

    async def _request_async(
        self,
        method: str,
        path: str,
        body: dict[str, Any] | None,
        *,
        operation: _Operation,
        response_type: type[_T],
        context: IngestContext | RetrievalContext,
    ) -> _T:
        from mistralai.client import errors as sdk_errors
        from mistralai.client._hooks import HookContext
        from mistralai.client.basesdk import SerializedRequestBody

        get_serialized_body = None
        if body is not None:
            serialized = json.dumps(body).encode("utf-8")
            get_serialized_body = lambda: SerializedRequestBody(  # noqa: E731
                media_type="application/json",
                content=serialized,
            )
        request = self._client._build_request_async(
            method=method,
            path=path,
            base_url=None,
            url_variables=None,
            request=None,
            request_body_required=body is not None,
            request_has_path_params=True,
            request_has_query_params=False,
            user_agent_header="user-agent",
            accept_header_value="application/json",
            security=self._client.sdk_configuration.security,
            timeout_ms=self._timeout_ms,
            get_serialized_body=get_serialized_body,
            http_headers=await resolve_mistral_http_headers({}, context),
        )
        hook_ctx = HookContext(
            config=self._client.sdk_configuration,
            base_url="",
            operation_id=f"managed_index_{operation}",
            oauth2_scopes=None,
            security_source=None,
            tags=["beta.context.search_indexes"],
            extensions=None,
        )
        try:
            response = await self._client.do_request_async(
                hook_ctx=hook_ctx,
                request=request,
                is_error_status_code=lambda c: c >= 400,
            )
        except sdk_errors.SDKError as exc:
            status = exc.response.status_code if hasattr(exc, "response") and exc.response is not None else 500
            raise_for_status(status, None, path, operation=operation)
        if response.status_code >= 400:
            try:
                error_body = response.json()
            except Exception:
                error_body = None
            raise_for_status(response.status_code, error_body, path, operation=operation)
        return response_type.model_validate(response.json())  # type: ignore[no-any-return]

    async def ingest_documents(
        self, documents: list[dict[str, Any]], *, context: IngestContext
    ) -> IngestDocumentsResponse:
        path = f"{_BASE}/{self._index_name}/documents"
        return await self._request_async(
            "POST",
            path,
            {"documents": documents},
            operation="ingest",
            response_type=IngestDocumentsResponse,
            context=context,
        )

    async def delete_documents(self, document_ids: list[str], *, context: IngestContext) -> DeleteDocumentsResponse:
        path = f"{_BASE}/{self._index_name}/documents"
        return await self._request_async(
            "DELETE",
            path,
            {"document_ids": document_ids},
            operation="delete",
            response_type=DeleteDocumentsResponse,
            context=context,
        )

    async def retrieve(self, retriever: Retriever, *, context: RetrievalContext) -> SearchResponse:
        path = f"{_BASE}/{self._index_name}/search"
        body = {"retriever": retriever.model_dump(mode="json", by_alias=True, exclude_none=True)}
        return await self._request_async(
            "POST", path, body, operation="search", response_type=SearchResponse, context=context
        )

    async def navigate(self, body: dict[str, Any], *, context: RetrievalContext) -> NavigationResponse:
        path = f"{_BASE}/{self._index_name}/navigate"
        return await self._request_async(
            "POST", path, body, operation="navigation", response_type=NavigationResponse, context=context
        )

    async def read(self, body: dict[str, Any], *, context: RetrievalContext) -> NavigationResponse:
        path = f"{_BASE}/{self._index_name}/read"
        return await self._request_async(
            "POST", path, body, operation="navigation", response_type=NavigationResponse, context=context
        )

    async def grep(self, body: dict[str, Any], *, context: RetrievalContext) -> NavigationResponse:
        path = f"{_BASE}/{self._index_name}/grep"
        return await self._request_async(
            "POST", path, body, operation="navigation", response_type=NavigationResponse, context=context
        )

    async def get_chunk(self, chunk_id: str, *, context: RetrievalContext) -> NavigationResponse:
        path = f"{_BASE}/{self._index_name}/chunks/{chunk_id}"
        return await self._request_async(
            "GET", path, None, operation="navigation", response_type=NavigationResponse, context=context
        )

    async def create_index(
        self,
        name: str,
        schema: dict[str, Any],
        config: dict[str, Any],
        *,
        context: IngestContext,
    ) -> MistralSearchIndexResponse:
        response = await self._request_async(
            "POST",
            _BASE,
            {"name": name, "schema": schema, "config": config},
            operation="lifecycle",
            response_type=MistralSearchIndexResponse,
            context=context,
        )
        self._index_uuid = response.id
        return response

    async def update_index(
        self, name: str, schema: dict[str, Any], *, context: IngestContext
    ) -> MistralSearchIndexResponse:
        path = f"{_BASE}/{name}"
        return await self._request_async(
            "PUT",
            path,
            {"schema": schema},
            operation="lifecycle",
            response_type=MistralSearchIndexResponse,
            context=context,
        )

    async def delete_index(self, name: str, *, context: IngestContext) -> DeleteMistralSearchIndexResponse:
        path = f"{_BASE}/{name}"
        return await self._request_async(
            "DELETE", path, None, operation="lifecycle", response_type=DeleteMistralSearchIndexResponse, context=context
        )

    async def get_index(self, name: str, *, context: IngestContext | RetrievalContext) -> MistralSearchIndexResponse:
        path = f"{_BASE}/{name}"
        response = await self._request_async(
            "GET", path, None, operation="lifecycle", response_type=MistralSearchIndexResponse, context=context
        )
        self._index_uuid = response.id
        return response
