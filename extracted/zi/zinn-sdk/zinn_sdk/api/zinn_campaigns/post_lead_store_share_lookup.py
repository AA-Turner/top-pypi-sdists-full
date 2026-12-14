from http import HTTPStatus
from typing import Any, cast

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.post_lead_store_share_lookup_body import PostLeadStoreShareLookupBody
from ...models.post_lead_store_share_lookup_project import PostLeadStoreShareLookupProject
from ...models.post_lead_store_share_lookup_response_200 import PostLeadStoreShareLookupResponse200
from ...types import UNSET, Response


def _get_kwargs(
    *,
    body: PostLeadStoreShareLookupBody,
    project: PostLeadStoreShareLookupProject,
    x_share_timestamp: str,
    x_share_signature: str,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}
    headers["X-Share-Timestamp"] = str(x_share_timestamp)

    headers["X-Share-Signature"] = str(x_share_signature)

    params: dict[str, Any] = {}

    json_project = project.value
    params["project"] = json_project

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/leadstore/share/lookup",
        "params": params,
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Any | PostLeadStoreShareLookupResponse200 | None:
    if response.status_code == 200:
        response_200 = PostLeadStoreShareLookupResponse200.from_dict(response.json())

        return response_200

    if response.status_code == 400:
        response_400 = cast(Any, None)
        return response_400

    if response.status_code == 401:
        response_401 = cast(Any, None)
        return response_401

    if response.status_code == 404:
        response_404 = cast(Any, None)
        return response_404

    if response.status_code == 413:
        response_413 = cast(Any, None)
        return response_413

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Any | PostLeadStoreShareLookupResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: PostLeadStoreShareLookupBody,
    project: PostLeadStoreShareLookupProject,
    x_share_timestamp: str,
    x_share_signature: str,
) -> Response[Any | PostLeadStoreShareLookupResponse200]:
    """A sister project asks whether leads are already known, in outreach, or the same person under another
    address.

     Read-only lead lookup. Signed like the other `/v1/leadstore/share/*` routes, but with the project's
    own LOOKUP key (Vault `zinnhub/leadstore_lookup`), never its share key: that key is the scope, so
    the share key is refused here and the lookup key opens nothing else. Up to 500 items a call, each
    one of `email`, `email_hash` (sha256 of the trimmed lower-cased address), `domain`, or `name` +
    `company`. The answer carries booleans, ids and status codes only, never a name, address, domain or
    message. Nothing is written and it is not audited. One call per batch (the share routes share the
    anonymous rate, 120 requests a minute per caller).

    Args:
        project (PostLeadStoreShareLookupProject):
        x_share_timestamp (str):
        x_share_signature (str):
        body (PostLeadStoreShareLookupBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | PostLeadStoreShareLookupResponse200]
    """

    kwargs = _get_kwargs(
        body=body,
        project=project,
        x_share_timestamp=x_share_timestamp,
        x_share_signature=x_share_signature,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    body: PostLeadStoreShareLookupBody,
    project: PostLeadStoreShareLookupProject,
    x_share_timestamp: str,
    x_share_signature: str,
) -> Any | PostLeadStoreShareLookupResponse200 | None:
    """A sister project asks whether leads are already known, in outreach, or the same person under another
    address.

     Read-only lead lookup. Signed like the other `/v1/leadstore/share/*` routes, but with the project's
    own LOOKUP key (Vault `zinnhub/leadstore_lookup`), never its share key: that key is the scope, so
    the share key is refused here and the lookup key opens nothing else. Up to 500 items a call, each
    one of `email`, `email_hash` (sha256 of the trimmed lower-cased address), `domain`, or `name` +
    `company`. The answer carries booleans, ids and status codes only, never a name, address, domain or
    message. Nothing is written and it is not audited. One call per batch (the share routes share the
    anonymous rate, 120 requests a minute per caller).

    Args:
        project (PostLeadStoreShareLookupProject):
        x_share_timestamp (str):
        x_share_signature (str):
        body (PostLeadStoreShareLookupBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | PostLeadStoreShareLookupResponse200
    """

    return sync_detailed(
        client=client,
        body=body,
        project=project,
        x_share_timestamp=x_share_timestamp,
        x_share_signature=x_share_signature,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: PostLeadStoreShareLookupBody,
    project: PostLeadStoreShareLookupProject,
    x_share_timestamp: str,
    x_share_signature: str,
) -> Response[Any | PostLeadStoreShareLookupResponse200]:
    """A sister project asks whether leads are already known, in outreach, or the same person under another
    address.

     Read-only lead lookup. Signed like the other `/v1/leadstore/share/*` routes, but with the project's
    own LOOKUP key (Vault `zinnhub/leadstore_lookup`), never its share key: that key is the scope, so
    the share key is refused here and the lookup key opens nothing else. Up to 500 items a call, each
    one of `email`, `email_hash` (sha256 of the trimmed lower-cased address), `domain`, or `name` +
    `company`. The answer carries booleans, ids and status codes only, never a name, address, domain or
    message. Nothing is written and it is not audited. One call per batch (the share routes share the
    anonymous rate, 120 requests a minute per caller).

    Args:
        project (PostLeadStoreShareLookupProject):
        x_share_timestamp (str):
        x_share_signature (str):
        body (PostLeadStoreShareLookupBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | PostLeadStoreShareLookupResponse200]
    """

    kwargs = _get_kwargs(
        body=body,
        project=project,
        x_share_timestamp=x_share_timestamp,
        x_share_signature=x_share_signature,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: PostLeadStoreShareLookupBody,
    project: PostLeadStoreShareLookupProject,
    x_share_timestamp: str,
    x_share_signature: str,
) -> Any | PostLeadStoreShareLookupResponse200 | None:
    """A sister project asks whether leads are already known, in outreach, or the same person under another
    address.

     Read-only lead lookup. Signed like the other `/v1/leadstore/share/*` routes, but with the project's
    own LOOKUP key (Vault `zinnhub/leadstore_lookup`), never its share key: that key is the scope, so
    the share key is refused here and the lookup key opens nothing else. Up to 500 items a call, each
    one of `email`, `email_hash` (sha256 of the trimmed lower-cased address), `domain`, or `name` +
    `company`. The answer carries booleans, ids and status codes only, never a name, address, domain or
    message. Nothing is written and it is not audited. One call per batch (the share routes share the
    anonymous rate, 120 requests a minute per caller).

    Args:
        project (PostLeadStoreShareLookupProject):
        x_share_timestamp (str):
        x_share_signature (str):
        body (PostLeadStoreShareLookupBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | PostLeadStoreShareLookupResponse200
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
            project=project,
            x_share_timestamp=x_share_timestamp,
            x_share_signature=x_share_signature,
        )
    ).parsed
