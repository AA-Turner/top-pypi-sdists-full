from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.code_care_state import CodeCareState
from ...models.error import Error
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    org_id: UUID | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    json_org_id: str | Unset = UNSET
    if not isinstance(org_id, Unset):
        json_org_id = str(org_id)
    params["org_id"] = json_org_id

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/code-care",
        "params": params,
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> CodeCareState | Error | None:
    if response.status_code == 200:
        response_200 = CodeCareState.from_dict(response.json())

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


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[CodeCareState | Error]:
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
) -> Response[CodeCareState | Error]:
    """The account's Code Care plan, this month's hours, and the fix rate.

     Code Care (`docs/1327`): a monthly add-on of included developer time (Basic 1 h, Standard 2.5 h, Pro
    6 h) plus a discount on extra time. `tier` is null when the account has none. `plans` are priced in
    the caller's currency (EUR exact, others converted). `allowance` is the month the account is in now:
    included, used, reserved by approved jobs and left, in minutes; `frozen` is true while a fix invoice
    is unpaid. `rate` is the pay-as-you-go rate (15-minute blocks, 30-minute minimum per job). The
    organization is `org_id` or `X-Zinn-Org`. Requires `billing.view`.

    Args:
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[CodeCareState | Error]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> CodeCareState | Error | None:
    """The account's Code Care plan, this month's hours, and the fix rate.

     Code Care (`docs/1327`): a monthly add-on of included developer time (Basic 1 h, Standard 2.5 h, Pro
    6 h) plus a discount on extra time. `tier` is null when the account has none. `plans` are priced in
    the caller's currency (EUR exact, others converted). `allowance` is the month the account is in now:
    included, used, reserved by approved jobs and left, in minutes; `frozen` is true while a fix invoice
    is unpaid. `rate` is the pay-as-you-go rate (15-minute blocks, 30-minute minimum per job). The
    organization is `org_id` or `X-Zinn-Org`. Requires `billing.view`.

    Args:
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        CodeCareState | Error
    """

    return sync_detailed(
        client=client,
        org_id=org_id,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> Response[CodeCareState | Error]:
    """The account's Code Care plan, this month's hours, and the fix rate.

     Code Care (`docs/1327`): a monthly add-on of included developer time (Basic 1 h, Standard 2.5 h, Pro
    6 h) plus a discount on extra time. `tier` is null when the account has none. `plans` are priced in
    the caller's currency (EUR exact, others converted). `allowance` is the month the account is in now:
    included, used, reserved by approved jobs and left, in minutes; `frozen` is true while a fix invoice
    is unpaid. `rate` is the pay-as-you-go rate (15-minute blocks, 30-minute minimum per job). The
    organization is `org_id` or `X-Zinn-Org`. Requires `billing.view`.

    Args:
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[CodeCareState | Error]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> CodeCareState | Error | None:
    """The account's Code Care plan, this month's hours, and the fix rate.

     Code Care (`docs/1327`): a monthly add-on of included developer time (Basic 1 h, Standard 2.5 h, Pro
    6 h) plus a discount on extra time. `tier` is null when the account has none. `plans` are priced in
    the caller's currency (EUR exact, others converted). `allowance` is the month the account is in now:
    included, used, reserved by approved jobs and left, in minutes; `frozen` is true while a fix invoice
    is unpaid. `rate` is the pay-as-you-go rate (15-minute blocks, 30-minute minimum per job). The
    organization is `org_id` or `X-Zinn-Org`. Requires `billing.view`.

    Args:
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        CodeCareState | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            org_id=org_id,
        )
    ).parsed
