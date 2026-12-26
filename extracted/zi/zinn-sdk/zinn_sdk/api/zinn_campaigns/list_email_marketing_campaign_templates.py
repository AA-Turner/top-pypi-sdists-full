from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.email_marketing_campaign_templates import EmailMarketingCampaignTemplates
from ...models.error import Error
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    org_id: UUID | Unset = UNSET,
    locale: str | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    json_org_id: str | Unset = UNSET
    if not isinstance(org_id, Unset):
        json_org_id = str(org_id)
    params["org_id"] = json_org_id

    params["locale"] = locale

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/email-marketing/campaign-templates",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> EmailMarketingCampaignTemplates | Error | None:
    if response.status_code == 200:
        response_200 = EmailMarketingCampaignTemplates.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[EmailMarketingCampaignTemplates | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
    locale: str | Unset = UNSET,
) -> Response[EmailMarketingCampaignTemplates | Error]:
    """The ready-made campaign templates and the organisation's saved ones.

     Gated on `email_marketing.view`.: `gallery` is the ready-made set (welcome, newsletter, product
    launch, sale, event, announcement), every word in `locale` (one of the 58 platform languages;
    anything else is English), each with its designer layout and the HTML it compiles to in the
    organisation's brand kit (the card preview). `saved` is the organisation's own templates, newest
    first (at most 100). Picking one is done by creating a campaign with its `blocks` and `template:
    blocks`; the template itself never changes a campaign. Reads only, costs nothing.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        locale (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[EmailMarketingCampaignTemplates | Error]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
        locale=locale,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
    locale: str | Unset = UNSET,
) -> EmailMarketingCampaignTemplates | Error | None:
    """The ready-made campaign templates and the organisation's saved ones.

     Gated on `email_marketing.view`.: `gallery` is the ready-made set (welcome, newsletter, product
    launch, sale, event, announcement), every word in `locale` (one of the 58 platform languages;
    anything else is English), each with its designer layout and the HTML it compiles to in the
    organisation's brand kit (the card preview). `saved` is the organisation's own templates, newest
    first (at most 100). Picking one is done by creating a campaign with its `blocks` and `template:
    blocks`; the template itself never changes a campaign. Reads only, costs nothing.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        locale (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        EmailMarketingCampaignTemplates | Error
    """

    return sync_detailed(
        client=client,
        org_id=org_id,
        locale=locale,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
    locale: str | Unset = UNSET,
) -> Response[EmailMarketingCampaignTemplates | Error]:
    """The ready-made campaign templates and the organisation's saved ones.

     Gated on `email_marketing.view`.: `gallery` is the ready-made set (welcome, newsletter, product
    launch, sale, event, announcement), every word in `locale` (one of the 58 platform languages;
    anything else is English), each with its designer layout and the HTML it compiles to in the
    organisation's brand kit (the card preview). `saved` is the organisation's own templates, newest
    first (at most 100). Picking one is done by creating a campaign with its `blocks` and `template:
    blocks`; the template itself never changes a campaign. Reads only, costs nothing.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        locale (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[EmailMarketingCampaignTemplates | Error]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
        locale=locale,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
    locale: str | Unset = UNSET,
) -> EmailMarketingCampaignTemplates | Error | None:
    """The ready-made campaign templates and the organisation's saved ones.

     Gated on `email_marketing.view`.: `gallery` is the ready-made set (welcome, newsletter, product
    launch, sale, event, announcement), every word in `locale` (one of the 58 platform languages;
    anything else is English), each with its designer layout and the HTML it compiles to in the
    organisation's brand kit (the card preview). `saved` is the organisation's own templates, newest
    first (at most 100). Picking one is done by creating a campaign with its `blocks` and `template:
    blocks`; the template itself never changes a campaign. Reads only, costs nothing.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        locale (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        EmailMarketingCampaignTemplates | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            org_id=org_id,
            locale=locale,
        )
    ).parsed
