from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.email_marketing_flow_page import EmailMarketingFlowPage
from ...models.error import Error
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    org_id: UUID | Unset = UNSET,
    after: UUID | Unset = UNSET,
    limit: int | Unset = 50,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    json_org_id: str | Unset = UNSET
    if not isinstance(org_id, Unset):
        json_org_id = str(org_id)
    params["org_id"] = json_org_id

    json_after: str | Unset = UNSET
    if not isinstance(after, Unset):
        json_after = str(after)
    params["after"] = json_after

    params["limit"] = limit

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/email-marketing/flows",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> EmailMarketingFlowPage | Error | None:
    if response.status_code == 200:
        response_200 = EmailMarketingFlowPage.from_dict(response.json())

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
) -> Response[EmailMarketingFlowPage | Error]:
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
    after: UUID | Unset = UNSET,
    limit: int | Unset = 50,
) -> Response[EmailMarketingFlowPage | Error]:
    """E-mail flows (welcome, drip, a yearly date), one keyset page.

     Gated on `email_marketing.view`. A flow is a list, a trigger and a sequence of steps; it sends
    nothing itself: every 15 minutes each due step becomes an ordinary campaign run, which is checked
    like any campaign (line open, account in good standing, quota, a verified sender) and is listed
    under the flow, never among the campaigns.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        after (UUID | Unset):
        limit (int | Unset):  Default: 50.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[EmailMarketingFlowPage | Error]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
        after=after,
        limit=limit,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
    after: UUID | Unset = UNSET,
    limit: int | Unset = 50,
) -> EmailMarketingFlowPage | Error | None:
    """E-mail flows (welcome, drip, a yearly date), one keyset page.

     Gated on `email_marketing.view`. A flow is a list, a trigger and a sequence of steps; it sends
    nothing itself: every 15 minutes each due step becomes an ordinary campaign run, which is checked
    like any campaign (line open, account in good standing, quota, a verified sender) and is listed
    under the flow, never among the campaigns.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        after (UUID | Unset):
        limit (int | Unset):  Default: 50.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        EmailMarketingFlowPage | Error
    """

    return sync_detailed(
        client=client,
        org_id=org_id,
        after=after,
        limit=limit,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
    after: UUID | Unset = UNSET,
    limit: int | Unset = 50,
) -> Response[EmailMarketingFlowPage | Error]:
    """E-mail flows (welcome, drip, a yearly date), one keyset page.

     Gated on `email_marketing.view`. A flow is a list, a trigger and a sequence of steps; it sends
    nothing itself: every 15 minutes each due step becomes an ordinary campaign run, which is checked
    like any campaign (line open, account in good standing, quota, a verified sender) and is listed
    under the flow, never among the campaigns.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        after (UUID | Unset):
        limit (int | Unset):  Default: 50.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[EmailMarketingFlowPage | Error]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
        after=after,
        limit=limit,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
    after: UUID | Unset = UNSET,
    limit: int | Unset = 50,
) -> EmailMarketingFlowPage | Error | None:
    """E-mail flows (welcome, drip, a yearly date), one keyset page.

     Gated on `email_marketing.view`. A flow is a list, a trigger and a sequence of steps; it sends
    nothing itself: every 15 minutes each due step becomes an ordinary campaign run, which is checked
    like any campaign (line open, account in good standing, quota, a verified sender) and is listed
    under the flow, never among the campaigns.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        after (UUID | Unset):
        limit (int | Unset):  Default: 50.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        EmailMarketingFlowPage | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            org_id=org_id,
            after=after,
            limit=limit,
        )
    ).parsed
