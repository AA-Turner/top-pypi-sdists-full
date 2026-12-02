from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.affiliate_account import AffiliateAccount
from ...models.affiliate_update import AffiliateUpdate
from ...models.error import Error
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    body: AffiliateUpdate,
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
        "method": "patch",
        "url": "/v1/affiliate",
        "params": params,
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> AffiliateAccount | Error | None:
    if response.status_code == 200:
        response_200 = AffiliateAccount.from_dict(response.json())

        return response_200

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

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[AffiliateAccount | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: AffiliateUpdate,
    org_id: UUID | Unset = UNSET,
) -> Response[AffiliateAccount | Error]:
    """Change your commission line or how you are paid.

     Gated on `affiliate.manage`. **A change applies to new signups only.** Customers you have already
    referred keep the terms that were live when they converted — those terms are stored on the referral
    itself, so nothing here can reprice them.

    Args:
        org_id (UUID | Unset):
        body (AffiliateUpdate): Send `commission_plan`, `payout_destination`, or both.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AffiliateAccount | Error]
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
    body: AffiliateUpdate,
    org_id: UUID | Unset = UNSET,
) -> AffiliateAccount | Error | None:
    """Change your commission line or how you are paid.

     Gated on `affiliate.manage`. **A change applies to new signups only.** Customers you have already
    referred keep the terms that were live when they converted — those terms are stored on the referral
    itself, so nothing here can reprice them.

    Args:
        org_id (UUID | Unset):
        body (AffiliateUpdate): Send `commission_plan`, `payout_destination`, or both.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AffiliateAccount | Error
    """

    return sync_detailed(
        client=client,
        body=body,
        org_id=org_id,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: AffiliateUpdate,
    org_id: UUID | Unset = UNSET,
) -> Response[AffiliateAccount | Error]:
    """Change your commission line or how you are paid.

     Gated on `affiliate.manage`. **A change applies to new signups only.** Customers you have already
    referred keep the terms that were live when they converted — those terms are stored on the referral
    itself, so nothing here can reprice them.

    Args:
        org_id (UUID | Unset):
        body (AffiliateUpdate): Send `commission_plan`, `payout_destination`, or both.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AffiliateAccount | Error]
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
    body: AffiliateUpdate,
    org_id: UUID | Unset = UNSET,
) -> AffiliateAccount | Error | None:
    """Change your commission line or how you are paid.

     Gated on `affiliate.manage`. **A change applies to new signups only.** Customers you have already
    referred keep the terms that were live when they converted — those terms are stored on the referral
    itself, so nothing here can reprice them.

    Args:
        org_id (UUID | Unset):
        body (AffiliateUpdate): Send `commission_plan`, `payout_destination`, or both.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AffiliateAccount | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
            org_id=org_id,
        )
    ).parsed
