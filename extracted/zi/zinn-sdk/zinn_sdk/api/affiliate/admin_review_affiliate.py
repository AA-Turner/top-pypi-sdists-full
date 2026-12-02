from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.affiliate_account import AffiliateAccount
from ...models.affiliate_review import AffiliateReview
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    affiliate_id: UUID,
    *,
    body: AffiliateReview,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "patch",
        "url": "/v1/admin/affiliates/{affiliate_id}".format(
            affiliate_id=quote(str(affiliate_id), safe=""),
        ),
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
    affiliate_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: AffiliateReview,
) -> Response[AffiliateAccount | Error]:
    """Approve, reject or suspend an affiliate (staff).

     Gated on `affiliate.admin`. Suspending stops the money, not the record: the referrals an affiliate
    already made keep existing so the ledger stays auditable and the suspension can be lifted without
    re-attributing anybody.

    Args:
        affiliate_id (UUID):
        body (AffiliateReview):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AffiliateAccount | Error]
    """

    kwargs = _get_kwargs(
        affiliate_id=affiliate_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    affiliate_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: AffiliateReview,
) -> AffiliateAccount | Error | None:
    """Approve, reject or suspend an affiliate (staff).

     Gated on `affiliate.admin`. Suspending stops the money, not the record: the referrals an affiliate
    already made keep existing so the ledger stays auditable and the suspension can be lifted without
    re-attributing anybody.

    Args:
        affiliate_id (UUID):
        body (AffiliateReview):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AffiliateAccount | Error
    """

    return sync_detailed(
        affiliate_id=affiliate_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    affiliate_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: AffiliateReview,
) -> Response[AffiliateAccount | Error]:
    """Approve, reject or suspend an affiliate (staff).

     Gated on `affiliate.admin`. Suspending stops the money, not the record: the referrals an affiliate
    already made keep existing so the ledger stays auditable and the suspension can be lifted without
    re-attributing anybody.

    Args:
        affiliate_id (UUID):
        body (AffiliateReview):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AffiliateAccount | Error]
    """

    kwargs = _get_kwargs(
        affiliate_id=affiliate_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    affiliate_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: AffiliateReview,
) -> AffiliateAccount | Error | None:
    """Approve, reject or suspend an affiliate (staff).

     Gated on `affiliate.admin`. Suspending stops the money, not the record: the referrals an affiliate
    already made keep existing so the ledger stays auditable and the suspension can be lifted without
    re-attributing anybody.

    Args:
        affiliate_id (UUID):
        body (AffiliateReview):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AffiliateAccount | Error
    """

    return (
        await asyncio_detailed(
            affiliate_id=affiliate_id,
            client=client,
            body=body,
        )
    ).parsed
