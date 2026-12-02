from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.site_build_envelope import SiteBuildEnvelope
from ...models.site_build_rebuild import SiteBuildRebuild
from ...types import UNSET, Response, Unset


def _get_kwargs(
    site_build_id: UUID,
    *,
    body: SiteBuildRebuild | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/ai/site-builds/{site_build_id}/rebuild".format(
            site_build_id=quote(str(site_build_id), safe=""),
        ),
    }

    if not isinstance(body, Unset):
        _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SiteBuildEnvelope | None:
    if response.status_code == 201:
        response_201 = SiteBuildEnvelope.from_dict(response.json())

        return response_201

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if response.status_code == 404:
        response_404 = Error.from_dict(response.json())

        return response_404

    if response.status_code == 422:
        response_422 = Error.from_dict(response.json())

        return response_422

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | SiteBuildEnvelope]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    site_build_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: SiteBuildRebuild | Unset = UNSET,
) -> Response[Error | SiteBuildEnvelope]:
    """Build the site again from its brief, optionally tweaked.

     Runs the builder again on this draft's stored brief. Send `brief` to change it first; omit it to
    rebuild from exactly what was asked for before. Like `createSiteBuild`, the new draft is returned in
    `generating` and settles through the same workflow.

    **A rebuild creates a NEW draft and never edits this one.** The original keeps its files, its cost
    and — if it was published — its live URL, because the customer paid for it and may be about to
    decide they preferred it. The new draft records `rebuilt_from` so a screen can show the lineage.

    It costs exactly what a first build costs and is metered identically; there is no discount for
    reusing the brief, because the model does the same work.

    Requires `sites.create` — the same authority as building the first one, and a stronger one than
    reading a draft, because this spends money.

    Args:
        site_build_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SiteBuildRebuild | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteBuildEnvelope]
    """

    kwargs = _get_kwargs(
        site_build_id=site_build_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    site_build_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: SiteBuildRebuild | Unset = UNSET,
) -> Error | SiteBuildEnvelope | None:
    """Build the site again from its brief, optionally tweaked.

     Runs the builder again on this draft's stored brief. Send `brief` to change it first; omit it to
    rebuild from exactly what was asked for before. Like `createSiteBuild`, the new draft is returned in
    `generating` and settles through the same workflow.

    **A rebuild creates a NEW draft and never edits this one.** The original keeps its files, its cost
    and — if it was published — its live URL, because the customer paid for it and may be about to
    decide they preferred it. The new draft records `rebuilt_from` so a screen can show the lineage.

    It costs exactly what a first build costs and is metered identically; there is no discount for
    reusing the brief, because the model does the same work.

    Requires `sites.create` — the same authority as building the first one, and a stronger one than
    reading a draft, because this spends money.

    Args:
        site_build_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SiteBuildRebuild | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteBuildEnvelope
    """

    return sync_detailed(
        site_build_id=site_build_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    site_build_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: SiteBuildRebuild | Unset = UNSET,
) -> Response[Error | SiteBuildEnvelope]:
    """Build the site again from its brief, optionally tweaked.

     Runs the builder again on this draft's stored brief. Send `brief` to change it first; omit it to
    rebuild from exactly what was asked for before. Like `createSiteBuild`, the new draft is returned in
    `generating` and settles through the same workflow.

    **A rebuild creates a NEW draft and never edits this one.** The original keeps its files, its cost
    and — if it was published — its live URL, because the customer paid for it and may be about to
    decide they preferred it. The new draft records `rebuilt_from` so a screen can show the lineage.

    It costs exactly what a first build costs and is metered identically; there is no discount for
    reusing the brief, because the model does the same work.

    Requires `sites.create` — the same authority as building the first one, and a stronger one than
    reading a draft, because this spends money.

    Args:
        site_build_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SiteBuildRebuild | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteBuildEnvelope]
    """

    kwargs = _get_kwargs(
        site_build_id=site_build_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    site_build_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: SiteBuildRebuild | Unset = UNSET,
) -> Error | SiteBuildEnvelope | None:
    """Build the site again from its brief, optionally tweaked.

     Runs the builder again on this draft's stored brief. Send `brief` to change it first; omit it to
    rebuild from exactly what was asked for before. Like `createSiteBuild`, the new draft is returned in
    `generating` and settles through the same workflow.

    **A rebuild creates a NEW draft and never edits this one.** The original keeps its files, its cost
    and — if it was published — its live URL, because the customer paid for it and may be about to
    decide they preferred it. The new draft records `rebuilt_from` so a screen can show the lineage.

    It costs exactly what a first build costs and is metered identically; there is no discount for
    reusing the brief, because the model does the same work.

    Requires `sites.create` — the same authority as building the first one, and a stronger one than
    reading a draft, because this spends money.

    Args:
        site_build_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SiteBuildRebuild | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteBuildEnvelope
    """

    return (
        await asyncio_detailed(
            site_build_id=site_build_id,
            client=client,
            body=body,
        )
    ).parsed
