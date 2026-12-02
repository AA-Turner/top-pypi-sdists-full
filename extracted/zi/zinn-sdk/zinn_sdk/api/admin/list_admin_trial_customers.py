from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.list_admin_trial_customers_activated import ListAdminTrialCustomersActivated
from ...models.list_admin_trial_customers_include_tests import ListAdminTrialCustomersIncludeTests
from ...models.list_admin_trial_customers_response_200 import ListAdminTrialCustomersResponse200
from ...models.list_admin_trial_customers_status import ListAdminTrialCustomersStatus
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    status: ListAdminTrialCustomersStatus | Unset = UNSET,
    activated: ListAdminTrialCustomersActivated | Unset = UNSET,
    include_tests: ListAdminTrialCustomersIncludeTests | Unset = UNSET,
    cursor: str | Unset = UNSET,
    limit: int | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    json_status: str | Unset = UNSET
    if not isinstance(status, Unset):
        json_status = status.value

    params["status"] = json_status

    json_activated: str | Unset = UNSET
    if not isinstance(activated, Unset):
        json_activated = activated.value

    params["activated"] = json_activated

    json_include_tests: str | Unset = UNSET
    if not isinstance(include_tests, Unset):
        json_include_tests = include_tests.value

    params["include_tests"] = json_include_tests

    params["cursor"] = cursor

    params["limit"] = limit

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/trial-customers",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | ListAdminTrialCustomersResponse200 | None:
    if response.status_code == 200:
        response_200 = ListAdminTrialCustomersResponse200.from_dict(response.json())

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
) -> Response[Error | ListAdminTrialCustomersResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    status: ListAdminTrialCustomersStatus | Unset = UNSET,
    activated: ListAdminTrialCustomersActivated | Unset = UNSET,
    include_tests: ListAdminTrialCustomersIncludeTests | Unset = UNSET,
    cursor: str | Unset = UNSET,
    limit: int | Unset = UNSET,
) -> Response[Error | ListAdminTrialCustomersResponse200]:
    """Every free trial and how far its customer got.

     One row per trial, newest first, with the activation state (not started, signed in, site added,
    activated = a site live), what the customer has done, when they were last seen, and whether it is
    one of our own or test accounts (left out unless `include_tests=1`). Cursor-paginated. Requires
    staff + `customer.view`.

    Args:
        status (ListAdminTrialCustomersStatus | Unset):
        activated (ListAdminTrialCustomersActivated | Unset):
        include_tests (ListAdminTrialCustomersIncludeTests | Unset):
        cursor (str | Unset):
        limit (int | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ListAdminTrialCustomersResponse200]
    """

    kwargs = _get_kwargs(
        status=status,
        activated=activated,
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
    status: ListAdminTrialCustomersStatus | Unset = UNSET,
    activated: ListAdminTrialCustomersActivated | Unset = UNSET,
    include_tests: ListAdminTrialCustomersIncludeTests | Unset = UNSET,
    cursor: str | Unset = UNSET,
    limit: int | Unset = UNSET,
) -> Error | ListAdminTrialCustomersResponse200 | None:
    """Every free trial and how far its customer got.

     One row per trial, newest first, with the activation state (not started, signed in, site added,
    activated = a site live), what the customer has done, when they were last seen, and whether it is
    one of our own or test accounts (left out unless `include_tests=1`). Cursor-paginated. Requires
    staff + `customer.view`.

    Args:
        status (ListAdminTrialCustomersStatus | Unset):
        activated (ListAdminTrialCustomersActivated | Unset):
        include_tests (ListAdminTrialCustomersIncludeTests | Unset):
        cursor (str | Unset):
        limit (int | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ListAdminTrialCustomersResponse200
    """

    return sync_detailed(
        client=client,
        status=status,
        activated=activated,
        include_tests=include_tests,
        cursor=cursor,
        limit=limit,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    status: ListAdminTrialCustomersStatus | Unset = UNSET,
    activated: ListAdminTrialCustomersActivated | Unset = UNSET,
    include_tests: ListAdminTrialCustomersIncludeTests | Unset = UNSET,
    cursor: str | Unset = UNSET,
    limit: int | Unset = UNSET,
) -> Response[Error | ListAdminTrialCustomersResponse200]:
    """Every free trial and how far its customer got.

     One row per trial, newest first, with the activation state (not started, signed in, site added,
    activated = a site live), what the customer has done, when they were last seen, and whether it is
    one of our own or test accounts (left out unless `include_tests=1`). Cursor-paginated. Requires
    staff + `customer.view`.

    Args:
        status (ListAdminTrialCustomersStatus | Unset):
        activated (ListAdminTrialCustomersActivated | Unset):
        include_tests (ListAdminTrialCustomersIncludeTests | Unset):
        cursor (str | Unset):
        limit (int | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ListAdminTrialCustomersResponse200]
    """

    kwargs = _get_kwargs(
        status=status,
        activated=activated,
        include_tests=include_tests,
        cursor=cursor,
        limit=limit,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    status: ListAdminTrialCustomersStatus | Unset = UNSET,
    activated: ListAdminTrialCustomersActivated | Unset = UNSET,
    include_tests: ListAdminTrialCustomersIncludeTests | Unset = UNSET,
    cursor: str | Unset = UNSET,
    limit: int | Unset = UNSET,
) -> Error | ListAdminTrialCustomersResponse200 | None:
    """Every free trial and how far its customer got.

     One row per trial, newest first, with the activation state (not started, signed in, site added,
    activated = a site live), what the customer has done, when they were last seen, and whether it is
    one of our own or test accounts (left out unless `include_tests=1`). Cursor-paginated. Requires
    staff + `customer.view`.

    Args:
        status (ListAdminTrialCustomersStatus | Unset):
        activated (ListAdminTrialCustomersActivated | Unset):
        include_tests (ListAdminTrialCustomersIncludeTests | Unset):
        cursor (str | Unset):
        limit (int | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ListAdminTrialCustomersResponse200
    """

    return (
        await asyncio_detailed(
            client=client,
            status=status,
            activated=activated,
            include_tests=include_tests,
            cursor=cursor,
            limit=limit,
        )
    ).parsed
