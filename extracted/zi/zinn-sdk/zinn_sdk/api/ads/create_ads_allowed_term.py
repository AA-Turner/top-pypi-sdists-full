from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.ads_allowed_term_create import AdsAllowedTermCreate
from ...models.ads_allowed_term_envelope import AdsAllowedTermEnvelope
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    connection_id: UUID,
    *,
    body: AdsAllowedTermCreate,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/ads/connections/{connection_id}/allowed-terms".format(
            connection_id=quote(str(connection_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> AdsAllowedTermEnvelope | Error | None:
    if response.status_code == 200:
        response_200 = AdsAllowedTermEnvelope.from_dict(response.json())

        return response_200

    if response.status_code == 201:
        response_201 = AdsAllowedTermEnvelope.from_dict(response.json())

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
) -> Response[AdsAllowedTermEnvelope | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    connection_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: AdsAllowedTermCreate,
) -> Response[AdsAllowedTermEnvelope | Error]:
    """Allow a competitor's name in ONE ad group's ad text (audited).

     Gated on `ads.manage`. Audit action `ads.allowed_term_add`. `ad_group_id` is the ad group's id or
    resource name (as the ads list returns it); `term` the company name (up to 60 characters). The name
    stays refused in every other ad group. Allowing a name already allowed there changes nothing (200);
    a new or re-allowed one answers 201. Refusal codes: `allowNoAdGroup`, `allowTermEmpty`,
    `allowTermTooLong`.

    Args:
        connection_id (UUID):
        body (AdsAllowedTermCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdsAllowedTermEnvelope | Error]
    """

    kwargs = _get_kwargs(
        connection_id=connection_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    connection_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: AdsAllowedTermCreate,
) -> AdsAllowedTermEnvelope | Error | None:
    """Allow a competitor's name in ONE ad group's ad text (audited).

     Gated on `ads.manage`. Audit action `ads.allowed_term_add`. `ad_group_id` is the ad group's id or
    resource name (as the ads list returns it); `term` the company name (up to 60 characters). The name
    stays refused in every other ad group. Allowing a name already allowed there changes nothing (200);
    a new or re-allowed one answers 201. Refusal codes: `allowNoAdGroup`, `allowTermEmpty`,
    `allowTermTooLong`.

    Args:
        connection_id (UUID):
        body (AdsAllowedTermCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdsAllowedTermEnvelope | Error
    """

    return sync_detailed(
        connection_id=connection_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    connection_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: AdsAllowedTermCreate,
) -> Response[AdsAllowedTermEnvelope | Error]:
    """Allow a competitor's name in ONE ad group's ad text (audited).

     Gated on `ads.manage`. Audit action `ads.allowed_term_add`. `ad_group_id` is the ad group's id or
    resource name (as the ads list returns it); `term` the company name (up to 60 characters). The name
    stays refused in every other ad group. Allowing a name already allowed there changes nothing (200);
    a new or re-allowed one answers 201. Refusal codes: `allowNoAdGroup`, `allowTermEmpty`,
    `allowTermTooLong`.

    Args:
        connection_id (UUID):
        body (AdsAllowedTermCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdsAllowedTermEnvelope | Error]
    """

    kwargs = _get_kwargs(
        connection_id=connection_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    connection_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: AdsAllowedTermCreate,
) -> AdsAllowedTermEnvelope | Error | None:
    """Allow a competitor's name in ONE ad group's ad text (audited).

     Gated on `ads.manage`. Audit action `ads.allowed_term_add`. `ad_group_id` is the ad group's id or
    resource name (as the ads list returns it); `term` the company name (up to 60 characters). The name
    stays refused in every other ad group. Allowing a name already allowed there changes nothing (200);
    a new or re-allowed one answers 201. Refusal codes: `allowNoAdGroup`, `allowTermEmpty`,
    `allowTermTooLong`.

    Args:
        connection_id (UUID):
        body (AdsAllowedTermCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdsAllowedTermEnvelope | Error
    """

    return (
        await asyncio_detailed(
            connection_id=connection_id,
            client=client,
            body=body,
        )
    ).parsed
