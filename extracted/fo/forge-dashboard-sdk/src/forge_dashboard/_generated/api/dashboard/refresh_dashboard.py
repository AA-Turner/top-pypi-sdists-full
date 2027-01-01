from http import HTTPStatus
from typing import Any, cast
from urllib.parse import quote

import httpx2

from ...client import AuthenticatedClient, Client
from ...types import Response, UNSET
from ... import errors

from ...models.dashboard import Dashboard
from ...models.error import Error
from ...models.refresh_dashboard_body import RefreshDashboardBody
from ...types import UNSET, Unset
from typing import cast



def _get_kwargs(
    *,
    body: RefreshDashboardBody | Unset = UNSET,
    include_drafts: bool | Unset = False,
    include_hidden: bool | Unset = False,

) -> dict[str, Any]:
    headers: dict[str, Any] = {}


    

    params: dict[str, Any] = {}

    params["includeDrafts"] = include_drafts

    params["includeHidden"] = include_hidden


    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}


    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/api/v1/dashboard/refresh",
        "params": params,
    }

    
    if not isinstance(body, Unset):
        _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs



def _parse_response(*, client: AuthenticatedClient | Client, response: httpx2.Response) -> Dashboard | Error | None:
    if response.status_code == 200:
        response_200 = Dashboard.from_dict(response.json())



        return response_200

    if response.status_code == 400:
        response_400 = Error.from_dict(response.json())



        return response_400

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())



        return response_401

    if response.status_code == 404:
        response_404 = Error.from_dict(response.json())



        return response_404

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(*, client: AuthenticatedClient | Client, response: httpx2.Response) -> Response[Dashboard | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient,
    body: RefreshDashboardBody | Unset = UNSET,
    include_drafts: bool | Unset = False,
    include_hidden: bool | Unset = False,

) -> Response[Dashboard | Error]:
    """ Trigger an immediate refresh of the signed-in user's own dashboard

     Blocks until an immediate, out-of-band refresh of the signed-in
    user's own dashboard completes, then returns the resulting
    snapshot — for retrying right away after a forge was only
    briefly unreachable, instead of waiting for the next scheduled
    background refresh.

    A call that fetches and sends `reread: true`, as "Refresh now" does,
    also reads advisories and branch rules again instead of using the
    cached answers. On Forgejo it waits up to 20 seconds for the advisory
    reads; later answers show on the next refresh.

    The server holds a five-second cooldown, so this can't
    be used to hammer a forge's API budget. A call inside that
    window does not fetch: it answers 200 with the current snapshot
    and a `Retry-After` header carrying the seconds left. Never a
    429, because the page calls this straight after a merge, close
    or branch update to show the result, and a refusal there would
    leave the row stale. Only a call that actually fetched answers
    without the header.

    The same goes for a call made while the first refresh since the
    server started is still running: it answers at once with the
    current snapshot and `Retry-After`, instead of waiting for that
    refresh to finish.

    Args:
        include_drafts (bool | Unset):  Default: False.
        include_hidden (bool | Unset):  Default: False.
        body (RefreshDashboardBody | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Dashboard | Error]
     """


    kwargs = _get_kwargs(
        body=body,
include_drafts=include_drafts,
include_hidden=include_hidden,

    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)

def sync(
    *,
    client: AuthenticatedClient,
    body: RefreshDashboardBody | Unset = UNSET,
    include_drafts: bool | Unset = False,
    include_hidden: bool | Unset = False,

) -> Dashboard | Error | None:
    """ Trigger an immediate refresh of the signed-in user's own dashboard

     Blocks until an immediate, out-of-band refresh of the signed-in
    user's own dashboard completes, then returns the resulting
    snapshot — for retrying right away after a forge was only
    briefly unreachable, instead of waiting for the next scheduled
    background refresh.

    A call that fetches and sends `reread: true`, as "Refresh now" does,
    also reads advisories and branch rules again instead of using the
    cached answers. On Forgejo it waits up to 20 seconds for the advisory
    reads; later answers show on the next refresh.

    The server holds a five-second cooldown, so this can't
    be used to hammer a forge's API budget. A call inside that
    window does not fetch: it answers 200 with the current snapshot
    and a `Retry-After` header carrying the seconds left. Never a
    429, because the page calls this straight after a merge, close
    or branch update to show the result, and a refusal there would
    leave the row stale. Only a call that actually fetched answers
    without the header.

    The same goes for a call made while the first refresh since the
    server started is still running: it answers at once with the
    current snapshot and `Retry-After`, instead of waiting for that
    refresh to finish.

    Args:
        include_drafts (bool | Unset):  Default: False.
        include_hidden (bool | Unset):  Default: False.
        body (RefreshDashboardBody | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Dashboard | Error
     """


    return sync_detailed(
        client=client,
body=body,
include_drafts=include_drafts,
include_hidden=include_hidden,

    ).parsed

async def asyncio_detailed(
    *,
    client: AuthenticatedClient,
    body: RefreshDashboardBody | Unset = UNSET,
    include_drafts: bool | Unset = False,
    include_hidden: bool | Unset = False,

) -> Response[Dashboard | Error]:
    """ Trigger an immediate refresh of the signed-in user's own dashboard

     Blocks until an immediate, out-of-band refresh of the signed-in
    user's own dashboard completes, then returns the resulting
    snapshot — for retrying right away after a forge was only
    briefly unreachable, instead of waiting for the next scheduled
    background refresh.

    A call that fetches and sends `reread: true`, as "Refresh now" does,
    also reads advisories and branch rules again instead of using the
    cached answers. On Forgejo it waits up to 20 seconds for the advisory
    reads; later answers show on the next refresh.

    The server holds a five-second cooldown, so this can't
    be used to hammer a forge's API budget. A call inside that
    window does not fetch: it answers 200 with the current snapshot
    and a `Retry-After` header carrying the seconds left. Never a
    429, because the page calls this straight after a merge, close
    or branch update to show the result, and a refusal there would
    leave the row stale. Only a call that actually fetched answers
    without the header.

    The same goes for a call made while the first refresh since the
    server started is still running: it answers at once with the
    current snapshot and `Retry-After`, instead of waiting for that
    refresh to finish.

    Args:
        include_drafts (bool | Unset):  Default: False.
        include_hidden (bool | Unset):  Default: False.
        body (RefreshDashboardBody | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Dashboard | Error]
     """


    kwargs = _get_kwargs(
        body=body,
include_drafts=include_drafts,
include_hidden=include_hidden,

    )

    response = await client.get_async_httpx_client().request(
        **kwargs
    )

    return _build_response(client=client, response=response)

async def asyncio(
    *,
    client: AuthenticatedClient,
    body: RefreshDashboardBody | Unset = UNSET,
    include_drafts: bool | Unset = False,
    include_hidden: bool | Unset = False,

) -> Dashboard | Error | None:
    """ Trigger an immediate refresh of the signed-in user's own dashboard

     Blocks until an immediate, out-of-band refresh of the signed-in
    user's own dashboard completes, then returns the resulting
    snapshot — for retrying right away after a forge was only
    briefly unreachable, instead of waiting for the next scheduled
    background refresh.

    A call that fetches and sends `reread: true`, as "Refresh now" does,
    also reads advisories and branch rules again instead of using the
    cached answers. On Forgejo it waits up to 20 seconds for the advisory
    reads; later answers show on the next refresh.

    The server holds a five-second cooldown, so this can't
    be used to hammer a forge's API budget. A call inside that
    window does not fetch: it answers 200 with the current snapshot
    and a `Retry-After` header carrying the seconds left. Never a
    429, because the page calls this straight after a merge, close
    or branch update to show the result, and a refusal there would
    leave the row stale. Only a call that actually fetched answers
    without the header.

    The same goes for a call made while the first refresh since the
    server started is still running: it answers at once with the
    current snapshot and `Retry-After`, instead of waiting for that
    refresh to finish.

    Args:
        include_drafts (bool | Unset):  Default: False.
        include_hidden (bool | Unset):  Default: False.
        body (RefreshDashboardBody | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Dashboard | Error
     """


    return (await asyncio_detailed(
        client=client,
body=body,
include_drafts=include_drafts,
include_hidden=include_hidden,

    )).parsed
