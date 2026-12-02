from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.affiliate_commission import AffiliateCommission
from ...models.affiliate_commission_settle import AffiliateCommissionSettle
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    commission_id: UUID,
    *,
    body: AffiliateCommissionSettle,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/admin/affiliate/commissions/{commission_id}/settle".format(
            commission_id=quote(str(commission_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> AffiliateCommission | Error | None:
    if response.status_code == 200:
        response_200 = AffiliateCommission.from_dict(response.json())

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

    if response.status_code == 409:
        response_409 = Error.from_dict(response.json())

        return response_409

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[AffiliateCommission | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    commission_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: AffiliateCommissionSettle,
) -> Response[AffiliateCommission | Error]:
    """Clear, pay or reverse one commission entry (staff).

     Gated on `affiliate.admin`. The transitions are enumerated rather than "set whatever was asked for":
    `approve` requires a pending entry whose holdback has elapsed, `pay` requires an approved one — and
    refuses if the affiliate takes cash and has not completed identity verification. A **paid** entry is
    never reversed in place, because that would make the ledger disagree with money that has already
    left.

    Args:
        commission_id (UUID):
        body (AffiliateCommissionSettle):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AffiliateCommission | Error]
    """

    kwargs = _get_kwargs(
        commission_id=commission_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    commission_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: AffiliateCommissionSettle,
) -> AffiliateCommission | Error | None:
    """Clear, pay or reverse one commission entry (staff).

     Gated on `affiliate.admin`. The transitions are enumerated rather than "set whatever was asked for":
    `approve` requires a pending entry whose holdback has elapsed, `pay` requires an approved one — and
    refuses if the affiliate takes cash and has not completed identity verification. A **paid** entry is
    never reversed in place, because that would make the ledger disagree with money that has already
    left.

    Args:
        commission_id (UUID):
        body (AffiliateCommissionSettle):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AffiliateCommission | Error
    """

    return sync_detailed(
        commission_id=commission_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    commission_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: AffiliateCommissionSettle,
) -> Response[AffiliateCommission | Error]:
    """Clear, pay or reverse one commission entry (staff).

     Gated on `affiliate.admin`. The transitions are enumerated rather than "set whatever was asked for":
    `approve` requires a pending entry whose holdback has elapsed, `pay` requires an approved one — and
    refuses if the affiliate takes cash and has not completed identity verification. A **paid** entry is
    never reversed in place, because that would make the ledger disagree with money that has already
    left.

    Args:
        commission_id (UUID):
        body (AffiliateCommissionSettle):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AffiliateCommission | Error]
    """

    kwargs = _get_kwargs(
        commission_id=commission_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    commission_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: AffiliateCommissionSettle,
) -> AffiliateCommission | Error | None:
    """Clear, pay or reverse one commission entry (staff).

     Gated on `affiliate.admin`. The transitions are enumerated rather than "set whatever was asked for":
    `approve` requires a pending entry whose holdback has elapsed, `pay` requires an approved one — and
    refuses if the affiliate takes cash and has not completed identity verification. A **paid** entry is
    never reversed in place, because that would make the ledger disagree with money that has already
    left.

    Args:
        commission_id (UUID):
        body (AffiliateCommissionSettle):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AffiliateCommission | Error
    """

    return (
        await asyncio_detailed(
            commission_id=commission_id,
            client=client,
            body=body,
        )
    ).parsed
