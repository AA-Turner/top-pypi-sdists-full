from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.upload_ads_audience_members_body import UploadAdsAudienceMembersBody
from ...models.upload_ads_audience_members_response_202 import UploadAdsAudienceMembersResponse202
from ...types import Response


def _get_kwargs(
    connection_id: UUID,
    audience_id: UUID,
    *,
    body: UploadAdsAudienceMembersBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/ads/connections/{connection_id}/audiences/{audience_id}/members".format(
            connection_id=quote(str(connection_id), safe=""),
            audience_id=quote(str(audience_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | UploadAdsAudienceMembersResponse202 | None:
    if response.status_code == 202:
        response_202 = UploadAdsAudienceMembersResponse202.from_dict(response.json())

        return response_202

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
) -> Response[Error | UploadAdsAudienceMembersResponse202]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    connection_id: UUID,
    audience_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: UploadAdsAudienceMembersBody,
) -> Response[Error | UploadAdsAudienceMembersResponse202]:
    """Add, remove or replace the people on a Customer Match list (hashed on arrival).

     Gated on `ads.manage`; audit action `ads.audience_members_uploaded` (counts only). Each person is an
    e-mail and/or a phone in E.164 (`+` and country code), or `email_sha256` / `phone_sha256` you hashed
    yourself (SHA-256 hex of the normalised value); a name is used only with `country` and `postcode`.
    Plain values are normalised and hashed the moment they are parsed and never stored, logged or
    returned. `replace` makes the list exactly this upload. The same upload twice changes nothing.
    Starts the sync workflow. A deleted list is a `422` `refusal.adsconnect.audienceDeleted` (FIX-
    REFUSED).

    Args:
        connection_id (UUID):
        audience_id (UUID):
        body (UploadAdsAudienceMembersBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | UploadAdsAudienceMembersResponse202]
    """

    kwargs = _get_kwargs(
        connection_id=connection_id,
        audience_id=audience_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    connection_id: UUID,
    audience_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: UploadAdsAudienceMembersBody,
) -> Error | UploadAdsAudienceMembersResponse202 | None:
    """Add, remove or replace the people on a Customer Match list (hashed on arrival).

     Gated on `ads.manage`; audit action `ads.audience_members_uploaded` (counts only). Each person is an
    e-mail and/or a phone in E.164 (`+` and country code), or `email_sha256` / `phone_sha256` you hashed
    yourself (SHA-256 hex of the normalised value); a name is used only with `country` and `postcode`.
    Plain values are normalised and hashed the moment they are parsed and never stored, logged or
    returned. `replace` makes the list exactly this upload. The same upload twice changes nothing.
    Starts the sync workflow. A deleted list is a `422` `refusal.adsconnect.audienceDeleted` (FIX-
    REFUSED).

    Args:
        connection_id (UUID):
        audience_id (UUID):
        body (UploadAdsAudienceMembersBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | UploadAdsAudienceMembersResponse202
    """

    return sync_detailed(
        connection_id=connection_id,
        audience_id=audience_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    connection_id: UUID,
    audience_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: UploadAdsAudienceMembersBody,
) -> Response[Error | UploadAdsAudienceMembersResponse202]:
    """Add, remove or replace the people on a Customer Match list (hashed on arrival).

     Gated on `ads.manage`; audit action `ads.audience_members_uploaded` (counts only). Each person is an
    e-mail and/or a phone in E.164 (`+` and country code), or `email_sha256` / `phone_sha256` you hashed
    yourself (SHA-256 hex of the normalised value); a name is used only with `country` and `postcode`.
    Plain values are normalised and hashed the moment they are parsed and never stored, logged or
    returned. `replace` makes the list exactly this upload. The same upload twice changes nothing.
    Starts the sync workflow. A deleted list is a `422` `refusal.adsconnect.audienceDeleted` (FIX-
    REFUSED).

    Args:
        connection_id (UUID):
        audience_id (UUID):
        body (UploadAdsAudienceMembersBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | UploadAdsAudienceMembersResponse202]
    """

    kwargs = _get_kwargs(
        connection_id=connection_id,
        audience_id=audience_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    connection_id: UUID,
    audience_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: UploadAdsAudienceMembersBody,
) -> Error | UploadAdsAudienceMembersResponse202 | None:
    """Add, remove or replace the people on a Customer Match list (hashed on arrival).

     Gated on `ads.manage`; audit action `ads.audience_members_uploaded` (counts only). Each person is an
    e-mail and/or a phone in E.164 (`+` and country code), or `email_sha256` / `phone_sha256` you hashed
    yourself (SHA-256 hex of the normalised value); a name is used only with `country` and `postcode`.
    Plain values are normalised and hashed the moment they are parsed and never stored, logged or
    returned. `replace` makes the list exactly this upload. The same upload twice changes nothing.
    Starts the sync workflow. A deleted list is a `422` `refusal.adsconnect.audienceDeleted` (FIX-
    REFUSED).

    Args:
        connection_id (UUID):
        audience_id (UUID):
        body (UploadAdsAudienceMembersBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | UploadAdsAudienceMembersResponse202
    """

    return (
        await asyncio_detailed(
            connection_id=connection_id,
            audience_id=audience_id,
            client=client,
            body=body,
        )
    ).parsed
