from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.list_admin_free_plan_customers_include_tests import ListAdminFreePlanCustomersIncludeTests
from ...models.list_admin_free_plan_customers_response_200 import ListAdminFreePlanCustomersResponse200
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    status: str | Unset = UNSET,
    include_tests: ListAdminFreePlanCustomersIncludeTests | Unset = UNSET,
    cursor: str | Unset = UNSET,
    limit: int | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["status"] = status

    json_include_tests: str | Unset = UNSET
    if not isinstance(include_tests, Unset):
        json_include_tests = include_tests.value

    params["include_tests"] = json_include_tests

    params["cursor"] = cursor

    params["limit"] = limit

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/free-plan-customers",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | ListAdminFreePlanCustomersResponse200 | None:
    if response.status_code == 200:
        response_200 = ListAdminFreePlanCustomersResponse200.from_dict(response.json())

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
) -> Response[Error | ListAdminFreePlanCustomersResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    status: str | Unset = UNSET,
    include_tests: ListAdminFreePlanCustomersIncludeTests | Unset = UNSET,
    cursor: str | Unset = UNSET,
    limit: int | Unset = UNSET,
) -> Response[Error | ListAdminFreePlanCustomersResponse200]:
    """Everyone on a free ($0) plan — product, source, sign-up, last seen, upgraded.

     A free plan is any subscription whose agreed price is 0 that is not a staff grant (Zinn® Boards Free
    today; any $0 plan the catalogue adds appears with no change). Our own and test accounts are left
    out unless `include_tests=1`. Cursor-paginated. Requires staff + `customer.view`.

    Args:
        status (str | Unset):
        include_tests (ListAdminFreePlanCustomersIncludeTests | Unset):
        cursor (str | Unset):
        limit (int | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ListAdminFreePlanCustomersResponse200]
    """

    kwargs = _get_kwargs(
        status=status,
        include_tests=include_tests,
        cursor=cursor,
        limit=limit,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    status: str | Unset = UNSET,
    include_tests: ListAdminFreePlanCustomersIncludeTests | Unset = UNSET,
    cursor: str | Unset = UNSET,
    limit: int | Unset = UNSET,
) -> Error | ListAdminFreePlanCustomersResponse200 | None:
    """Everyone on a free ($0) plan — product, source, sign-up, last seen, upgraded.

     A free plan is any subscription whose agreed price is 0 that is not a staff grant (Zinn® Boards Free
    today; any $0 plan the catalogue adds appears with no change). Our own and test accounts are left
    out unless `include_tests=1`. Cursor-paginated. Requires staff + `customer.view`.

    Args:
        status (str | Unset):
        include_tests (ListAdminFreePlanCustomersIncludeTests | Unset):
        cursor (str | Unset):
        limit (int | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ListAdminFreePlanCustomersResponse200
    """

    return sync_detailed(
        client=client,
        status=status,
        include_tests=include_tests,
        cursor=cursor,
        limit=limit,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    status: str | Unset = UNSET,
    include_tests: ListAdminFreePlanCustomersIncludeTests | Unset = UNSET,
    cursor: str | Unset = UNSET,
    limit: int | Unset = UNSET,
) -> Response[Error | ListAdminFreePlanCustomersResponse200]:
    """Everyone on a free ($0) plan — product, source, sign-up, last seen, upgraded.

     A free plan is any subscription whose agreed price is 0 that is not a staff grant (Zinn® Boards Free
    today; any $0 plan the catalogue adds appears with no change). Our own and test accounts are left
    out unless `include_tests=1`. Cursor-paginated. Requires staff + `customer.view`.

    Args:
        status (str | Unset):
        include_tests (ListAdminFreePlanCustomersIncludeTests | Unset):
        cursor (str | Unset):
        limit (int | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ListAdminFreePlanCustomersResponse200]
    """

    kwargs = _get_kwargs(
        status=status,
        include_tests=include_tests,
        cursor=cursor,
        limit=limit,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    status: str | Unset = UNSET,
    include_tests: ListAdminFreePlanCustomersIncludeTests | Unset = UNSET,
    cursor: str | Unset = UNSET,
    limit: int | Unset = UNSET,
) -> Error | ListAdminFreePlanCustomersResponse200 | None:
    """Everyone on a free ($0) plan — product, source, sign-up, last seen, upgraded.

     A free plan is any subscription whose agreed price is 0 that is not a staff grant (Zinn® Boards Free
    today; any $0 plan the catalogue adds appears with no change). Our own and test accounts are left
    out unless `include_tests=1`. Cursor-paginated. Requires staff + `customer.view`.

    Args:
        status (str | Unset):
        include_tests (ListAdminFreePlanCustomersIncludeTests | Unset):
        cursor (str | Unset):
        limit (int | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ListAdminFreePlanCustomersResponse200
    """

    return (
        await asyncio_detailed(
            client=client,
            status=status,
            include_tests=include_tests,
            cursor=cursor,
            limit=limit,
        )
    ).parsed
