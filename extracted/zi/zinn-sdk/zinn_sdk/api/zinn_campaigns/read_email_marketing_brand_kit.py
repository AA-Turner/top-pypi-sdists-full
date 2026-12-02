from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.email_marketing_brand_kit import EmailMarketingBrandKit
from ...models.error import Error
from ...models.read_email_marketing_brand_kit_body import ReadEmailMarketingBrandKitBody
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    body: ReadEmailMarketingBrandKitBody,
    org_id: UUID | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    params: dict[str, Any] = {}

    json_org_id: str | Unset = UNSET
    if not isinstance(org_id, Unset):
        json_org_id = str(org_id)
    params["org_id"] = json_org_id

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/email-marketing/brand-kit/read",
        "params": params,
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> EmailMarketingBrandKit | Error | None:
    if response.status_code == 202:
        response_202 = EmailMarketingBrandKit.from_dict(response.json())

        return response_202

    if response.status_code == 400:
        response_400 = Error.from_dict(response.json())

        return response_400

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if response.status_code == 409:
        response_409 = Error.from_dict(response.json())

        return response_409

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[EmailMarketingBrandKit | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: ReadEmailMarketingBrandKitBody,
    org_id: UUID | Unset = UNSET,
) -> Response[EmailMarketingBrandKit | Error]:
    """Read the brand kit from the organisation's website.

     Gated on `email_marketing.manage`. Starts a durable workflow (`202`) that reads the home page and at
    most two of its stylesheets on the same host (every address checked to be public, bodies capped) and
    fills the name, logo, primary and accent colours and font it finds; a value the site does not show
    keeps the kit's earlier value, and the voice is never overwritten. Free: no AI and nothing billed. A
    plain address is read as `https://`; anything that is not a web address is refused with `400`
    (`refusal.campaigns.brandUrl`). Poll `GET /v1/email-marketing/brand-kit` for the result. Audited as
    `email_marketing.brand_kit.read`.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ReadEmailMarketingBrandKitBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[EmailMarketingBrandKit | Error]
    """

    kwargs = _get_kwargs(
        body=body,
        org_id=org_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    body: ReadEmailMarketingBrandKitBody,
    org_id: UUID | Unset = UNSET,
) -> EmailMarketingBrandKit | Error | None:
    """Read the brand kit from the organisation's website.

     Gated on `email_marketing.manage`. Starts a durable workflow (`202`) that reads the home page and at
    most two of its stylesheets on the same host (every address checked to be public, bodies capped) and
    fills the name, logo, primary and accent colours and font it finds; a value the site does not show
    keeps the kit's earlier value, and the voice is never overwritten. Free: no AI and nothing billed. A
    plain address is read as `https://`; anything that is not a web address is refused with `400`
    (`refusal.campaigns.brandUrl`). Poll `GET /v1/email-marketing/brand-kit` for the result. Audited as
    `email_marketing.brand_kit.read`.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ReadEmailMarketingBrandKitBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        EmailMarketingBrandKit | Error
    """

    return sync_detailed(
        client=client,
        body=body,
        org_id=org_id,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: ReadEmailMarketingBrandKitBody,
    org_id: UUID | Unset = UNSET,
) -> Response[EmailMarketingBrandKit | Error]:
    """Read the brand kit from the organisation's website.

     Gated on `email_marketing.manage`. Starts a durable workflow (`202`) that reads the home page and at
    most two of its stylesheets on the same host (every address checked to be public, bodies capped) and
    fills the name, logo, primary and accent colours and font it finds; a value the site does not show
    keeps the kit's earlier value, and the voice is never overwritten. Free: no AI and nothing billed. A
    plain address is read as `https://`; anything that is not a web address is refused with `400`
    (`refusal.campaigns.brandUrl`). Poll `GET /v1/email-marketing/brand-kit` for the result. Audited as
    `email_marketing.brand_kit.read`.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ReadEmailMarketingBrandKitBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[EmailMarketingBrandKit | Error]
    """

    kwargs = _get_kwargs(
        body=body,
        org_id=org_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: ReadEmailMarketingBrandKitBody,
    org_id: UUID | Unset = UNSET,
) -> EmailMarketingBrandKit | Error | None:
    """Read the brand kit from the organisation's website.

     Gated on `email_marketing.manage`. Starts a durable workflow (`202`) that reads the home page and at
    most two of its stylesheets on the same host (every address checked to be public, bodies capped) and
    fills the name, logo, primary and accent colours and font it finds; a value the site does not show
    keeps the kit's earlier value, and the voice is never overwritten. Free: no AI and nothing billed. A
    plain address is read as `https://`; anything that is not a web address is refused with `400`
    (`refusal.campaigns.brandUrl`). Poll `GET /v1/email-marketing/brand-kit` for the result. Audited as
    `email_marketing.brand_kit.read`.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ReadEmailMarketingBrandKitBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        EmailMarketingBrandKit | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
            org_id=org_id,
        )
    ).parsed
