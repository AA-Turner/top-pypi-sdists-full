from http import HTTPStatus
from typing import Any
from urllib.parse import quote

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.admin_footprint_issue_decision import AdminFootprintIssueDecision
from ...models.admin_footprint_issue_update import AdminFootprintIssueUpdate
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    code: str,
    *,
    body: AdminFootprintIssueUpdate,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "patch",
        "url": "/v1/admin/footprint/issues/{code}".format(
            code=quote(str(code), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> AdminFootprintIssueDecision | Error | None:
    if response.status_code == 200:
        response_200 = AdminFootprintIssueDecision.from_dict(response.json())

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
) -> Response[AdminFootprintIssueDecision | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    code: str,
    *,
    client: AuthenticatedClient | Client,
    body: AdminFootprintIssueUpdate,
) -> Response[AdminFootprintIssueDecision | Error]:
    """Say what is being done about one finding that is ours to fix (staff, audit-logged).

     Requires staff + `fleet.manage`. Sets the state and the note of one row of the fleet queue
    (`issue_queue` on `getAdminFootprintOverview`). Only a code the checker has reported as the
    platform's own can be named; anything else is `404`. An issue marked `fixed` reopens itself when a
    later check finds it again; `wontfix` does not.

    Args:
        code (str):
        body (AdminFootprintIssueUpdate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminFootprintIssueDecision | Error]
    """

    kwargs = _get_kwargs(
        code=code,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    code: str,
    *,
    client: AuthenticatedClient | Client,
    body: AdminFootprintIssueUpdate,
) -> AdminFootprintIssueDecision | Error | None:
    """Say what is being done about one finding that is ours to fix (staff, audit-logged).

     Requires staff + `fleet.manage`. Sets the state and the note of one row of the fleet queue
    (`issue_queue` on `getAdminFootprintOverview`). Only a code the checker has reported as the
    platform's own can be named; anything else is `404`. An issue marked `fixed` reopens itself when a
    later check finds it again; `wontfix` does not.

    Args:
        code (str):
        body (AdminFootprintIssueUpdate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminFootprintIssueDecision | Error
    """

    return sync_detailed(
        code=code,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    code: str,
    *,
    client: AuthenticatedClient | Client,
    body: AdminFootprintIssueUpdate,
) -> Response[AdminFootprintIssueDecision | Error]:
    """Say what is being done about one finding that is ours to fix (staff, audit-logged).

     Requires staff + `fleet.manage`. Sets the state and the note of one row of the fleet queue
    (`issue_queue` on `getAdminFootprintOverview`). Only a code the checker has reported as the
    platform's own can be named; anything else is `404`. An issue marked `fixed` reopens itself when a
    later check finds it again; `wontfix` does not.

    Args:
        code (str):
        body (AdminFootprintIssueUpdate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminFootprintIssueDecision | Error]
    """

    kwargs = _get_kwargs(
        code=code,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    code: str,
    *,
    client: AuthenticatedClient | Client,
    body: AdminFootprintIssueUpdate,
) -> AdminFootprintIssueDecision | Error | None:
    """Say what is being done about one finding that is ours to fix (staff, audit-logged).

     Requires staff + `fleet.manage`. Sets the state and the note of one row of the fleet queue
    (`issue_queue` on `getAdminFootprintOverview`). Only a code the checker has reported as the
    platform's own can be named; anything else is `404`. An issue marked `fixed` reopens itself when a
    later check finds it again; `wontfix` does not.

    Args:
        code (str):
        body (AdminFootprintIssueUpdate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminFootprintIssueDecision | Error
    """

    return (
        await asyncio_detailed(
            code=code,
            client=client,
            body=body,
        )
    ).parsed
