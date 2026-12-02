import datetime
from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.time_report import TimeReport
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    org_id: UUID | Unset = UNSET,
    from_: datetime.date | Unset = UNSET,
    to: datetime.date | Unset = UNSET,
    client_id: UUID | Unset = UNSET,
    user_id: UUID | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    json_org_id: str | Unset = UNSET
    if not isinstance(org_id, Unset):
        json_org_id = str(org_id)
    params["org_id"] = json_org_id

    json_from_: str | Unset = UNSET
    if not isinstance(from_, Unset):
        json_from_ = from_.isoformat()
    params["from"] = json_from_

    json_to: str | Unset = UNSET
    if not isinstance(to, Unset):
        json_to = to.isoformat()
    params["to"] = json_to

    json_client_id: str | Unset = UNSET
    if not isinstance(client_id, Unset):
        json_client_id = str(client_id)
    params["client_id"] = json_client_id

    json_user_id: str | Unset = UNSET
    if not isinstance(user_id, Unset):
        json_user_id = str(user_id)
    params["user_id"] = json_user_id

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/agency/time/report",
        "params": params,
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | TimeReport | None:
    if response.status_code == 200:
        response_200 = TimeReport.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if response.status_code == 422:
        response_422 = Error.from_dict(response.json())

        return response_422

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[Error | TimeReport]:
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
    from_: datetime.date | Unset = UNSET,
    to: datetime.date | Unset = UNSET,
    client_id: UUID | Unset = UNSET,
    user_id: UUID | Unset = UNSET,
) -> Response[Error | TimeReport]:
    """Time reporting for a period, by person, client and project.

     ⛔ **Unbilled, unpriced and non-billable are three different things and this says which.** Collapsing
    them is how an agency loses money quietly: hours with no rate card and hours marked internal both
    contribute nothing to revenue, but one is money about to be lost and the other is a decision they
    made.

    `billable_minutes` is the total minus non-billable — *not* "billed". An hour logged as billable and
    not yet invoiced is billable work, and calling it anything else is how an agency talks itself out of
    chasing it.

    Args:
        org_id (UUID | Unset):
        from_ (datetime.date | Unset):
        to (datetime.date | Unset):
        client_id (UUID | Unset):
        user_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | TimeReport]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
        from_=from_,
        to=to,
        client_id=client_id,
        user_id=user_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
    from_: datetime.date | Unset = UNSET,
    to: datetime.date | Unset = UNSET,
    client_id: UUID | Unset = UNSET,
    user_id: UUID | Unset = UNSET,
) -> Error | TimeReport | None:
    """Time reporting for a period, by person, client and project.

     ⛔ **Unbilled, unpriced and non-billable are three different things and this says which.** Collapsing
    them is how an agency loses money quietly: hours with no rate card and hours marked internal both
    contribute nothing to revenue, but one is money about to be lost and the other is a decision they
    made.

    `billable_minutes` is the total minus non-billable — *not* "billed". An hour logged as billable and
    not yet invoiced is billable work, and calling it anything else is how an agency talks itself out of
    chasing it.

    Args:
        org_id (UUID | Unset):
        from_ (datetime.date | Unset):
        to (datetime.date | Unset):
        client_id (UUID | Unset):
        user_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | TimeReport
    """

    return sync_detailed(
        client=client,
        org_id=org_id,
        from_=from_,
        to=to,
        client_id=client_id,
        user_id=user_id,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
    from_: datetime.date | Unset = UNSET,
    to: datetime.date | Unset = UNSET,
    client_id: UUID | Unset = UNSET,
    user_id: UUID | Unset = UNSET,
) -> Response[Error | TimeReport]:
    """Time reporting for a period, by person, client and project.

     ⛔ **Unbilled, unpriced and non-billable are three different things and this says which.** Collapsing
    them is how an agency loses money quietly: hours with no rate card and hours marked internal both
    contribute nothing to revenue, but one is money about to be lost and the other is a decision they
    made.

    `billable_minutes` is the total minus non-billable — *not* "billed". An hour logged as billable and
    not yet invoiced is billable work, and calling it anything else is how an agency talks itself out of
    chasing it.

    Args:
        org_id (UUID | Unset):
        from_ (datetime.date | Unset):
        to (datetime.date | Unset):
        client_id (UUID | Unset):
        user_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | TimeReport]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
        from_=from_,
        to=to,
        client_id=client_id,
        user_id=user_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
    from_: datetime.date | Unset = UNSET,
    to: datetime.date | Unset = UNSET,
    client_id: UUID | Unset = UNSET,
    user_id: UUID | Unset = UNSET,
) -> Error | TimeReport | None:
    """Time reporting for a period, by person, client and project.

     ⛔ **Unbilled, unpriced and non-billable are three different things and this says which.** Collapsing
    them is how an agency loses money quietly: hours with no rate card and hours marked internal both
    contribute nothing to revenue, but one is money about to be lost and the other is a decision they
    made.

    `billable_minutes` is the total minus non-billable — *not* "billed". An hour logged as billable and
    not yet invoiced is billable work, and calling it anything else is how an agency talks itself out of
    chasing it.

    Args:
        org_id (UUID | Unset):
        from_ (datetime.date | Unset):
        to (datetime.date | Unset):
        client_id (UUID | Unset):
        user_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | TimeReport
    """

    return (
        await asyncio_detailed(
            client=client,
            org_id=org_id,
            from_=from_,
            to=to,
            client_id=client_id,
            user_id=user_id,
        )
    ).parsed
