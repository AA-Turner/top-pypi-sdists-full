from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.list_admin_ads_push_tests_response_200 import ListAdminAdsPushTestsResponse200
from ...types import Response


def _get_kwargs() -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/ads/push-tests",
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | ListAdminAdsPushTestsResponse200 | None:
    if response.status_code == 200:
        response_200 = ListAdminAdsPushTestsResponse200.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | ListAdminAdsPushTestsResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | ListAdminAdsPushTestsResponse200]:
    """Every customer's budget tests, the autopilot's push tests marked (staff).

     docs/1006 §82 (za-16). The newest 200 Zinn® Ads budget tests on customer accounts (our own account
    excluded), each with its organisation, account, origin (`autopilot` push test or `customer`), state,
    review and the result at the customer's own confidence; `total` and `by_origin` count every test.
    Read only. Requires `campaigns.view`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ListAdminAdsPushTestsResponse200]
    """

    kwargs = _get_kwargs()

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
) -> Error | ListAdminAdsPushTestsResponse200 | None:
    """Every customer's budget tests, the autopilot's push tests marked (staff).

     docs/1006 §82 (za-16). The newest 200 Zinn® Ads budget tests on customer accounts (our own account
    excluded), each with its organisation, account, origin (`autopilot` push test or `customer`), state,
    review and the result at the customer's own confidence; `total` and `by_origin` count every test.
    Read only. Requires `campaigns.view`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ListAdminAdsPushTestsResponse200
    """

    return sync_detailed(
        client=client,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | ListAdminAdsPushTestsResponse200]:
    """Every customer's budget tests, the autopilot's push tests marked (staff).

     docs/1006 §82 (za-16). The newest 200 Zinn® Ads budget tests on customer accounts (our own account
    excluded), each with its organisation, account, origin (`autopilot` push test or `customer`), state,
    review and the result at the customer's own confidence; `total` and `by_origin` count every test.
    Read only. Requires `campaigns.view`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ListAdminAdsPushTestsResponse200]
    """

    kwargs = _get_kwargs()

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
) -> Error | ListAdminAdsPushTestsResponse200 | None:
    """Every customer's budget tests, the autopilot's push tests marked (staff).

     docs/1006 §82 (za-16). The newest 200 Zinn® Ads budget tests on customer accounts (our own account
    excluded), each with its organisation, account, origin (`autopilot` push test or `customer`), state,
    review and the result at the customer's own confidence; `total` and `by_origin` count every test.
    Read only. Requires `campaigns.view`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ListAdminAdsPushTestsResponse200
    """

    return (
        await asyncio_detailed(
            client=client,
        )
    ).parsed
