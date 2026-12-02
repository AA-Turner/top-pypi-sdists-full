from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.cdn_credit import CdnCredit
from ...models.cdn_credit_update import CdnCreditUpdate
from ...models.error import Error
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    body: CdnCreditUpdate,
    x_zinn_org: UUID | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}
    if not isinstance(x_zinn_org, Unset):
        headers["X-Zinn-Org"] = str(x_zinn_org)

    _kwargs: dict[str, Any] = {
        "method": "patch",
        "url": "/v1/cdn/credit",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> CdnCredit | Error | None:
    if response.status_code == 200:
        response_200 = CdnCredit.from_dict(response.json())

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

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[CdnCredit | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: CdnCreditUpdate,
    x_zinn_org: UUID | Unset = UNSET,
) -> Response[CdnCredit | Error]:
    """Set the spend cap, or turn auto-top-up on or off.

     The spend cap is the customer's and it is enforced, not advisory: reaching it pauses metered
    serving. It has a platform minimum, below which a cap would pause an account before it could do
    anything useful.

    Auto-top-up refills the **balance** so serving continues below the ceiling. It never raises the
    ceiling — a top-up that moved the cap would make the cap unreachable and turn a spending limit into
    a delay.

    Raising the cap above current spend resumes an account paused by that cap. It does **not** resume
    one paused by staff, or one paused because the account is not in good standing; those need the thing
    that actually caused them. Reading the balance is `billing.view`; changing a ceiling is a money
    change and requires `billing.payment.manage`.

    Args:
        x_zinn_org (UUID | Unset):
        body (CdnCreditUpdate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[CdnCredit | Error]
    """

    kwargs = _get_kwargs(
        body=body,
        x_zinn_org=x_zinn_org,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    body: CdnCreditUpdate,
    x_zinn_org: UUID | Unset = UNSET,
) -> CdnCredit | Error | None:
    """Set the spend cap, or turn auto-top-up on or off.

     The spend cap is the customer's and it is enforced, not advisory: reaching it pauses metered
    serving. It has a platform minimum, below which a cap would pause an account before it could do
    anything useful.

    Auto-top-up refills the **balance** so serving continues below the ceiling. It never raises the
    ceiling — a top-up that moved the cap would make the cap unreachable and turn a spending limit into
    a delay.

    Raising the cap above current spend resumes an account paused by that cap. It does **not** resume
    one paused by staff, or one paused because the account is not in good standing; those need the thing
    that actually caused them. Reading the balance is `billing.view`; changing a ceiling is a money
    change and requires `billing.payment.manage`.

    Args:
        x_zinn_org (UUID | Unset):
        body (CdnCreditUpdate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        CdnCredit | Error
    """

    return sync_detailed(
        client=client,
        body=body,
        x_zinn_org=x_zinn_org,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: CdnCreditUpdate,
    x_zinn_org: UUID | Unset = UNSET,
) -> Response[CdnCredit | Error]:
    """Set the spend cap, or turn auto-top-up on or off.

     The spend cap is the customer's and it is enforced, not advisory: reaching it pauses metered
    serving. It has a platform minimum, below which a cap would pause an account before it could do
    anything useful.

    Auto-top-up refills the **balance** so serving continues below the ceiling. It never raises the
    ceiling — a top-up that moved the cap would make the cap unreachable and turn a spending limit into
    a delay.

    Raising the cap above current spend resumes an account paused by that cap. It does **not** resume
    one paused by staff, or one paused because the account is not in good standing; those need the thing
    that actually caused them. Reading the balance is `billing.view`; changing a ceiling is a money
    change and requires `billing.payment.manage`.

    Args:
        x_zinn_org (UUID | Unset):
        body (CdnCreditUpdate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[CdnCredit | Error]
    """

    kwargs = _get_kwargs(
        body=body,
        x_zinn_org=x_zinn_org,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: CdnCreditUpdate,
    x_zinn_org: UUID | Unset = UNSET,
) -> CdnCredit | Error | None:
    """Set the spend cap, or turn auto-top-up on or off.

     The spend cap is the customer's and it is enforced, not advisory: reaching it pauses metered
    serving. It has a platform minimum, below which a cap would pause an account before it could do
    anything useful.

    Auto-top-up refills the **balance** so serving continues below the ceiling. It never raises the
    ceiling — a top-up that moved the cap would make the cap unreachable and turn a spending limit into
    a delay.

    Raising the cap above current spend resumes an account paused by that cap. It does **not** resume
    one paused by staff, or one paused because the account is not in good standing; those need the thing
    that actually caused them. Reading the balance is `billing.view`; changing a ceiling is a money
    change and requires `billing.payment.manage`.

    Args:
        x_zinn_org (UUID | Unset):
        body (CdnCreditUpdate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        CdnCredit | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
            x_zinn_org=x_zinn_org,
        )
    ).parsed
