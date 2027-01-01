from http import HTTPStatus
from typing import Any, cast
from urllib.parse import quote

import httpx2

from ...client import AuthenticatedClient, Client
from ...types import Response, UNSET
from ... import errors

from ...models.action_error import ActionError
from ...models.error import Error
from ...models.issue_close_request import IssueCloseRequest
from typing import cast



def _get_kwargs(
    *,
    body: IssueCloseRequest,

) -> dict[str, Any]:
    headers: dict[str, Any] = {}


    

    

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/api/v1/issues/close",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs



def _parse_response(*, client: AuthenticatedClient | Client, response: httpx2.Response) -> ActionError | Any | Error | None:
    if response.status_code == 204:
        response_204 = cast(Any, None)
        return response_204

    if response.status_code == 400:
        response_400 = Error.from_dict(response.json())



        return response_400

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())



        return response_401

    if response.status_code == 403:
        response_403 = ActionError.from_dict(response.json())



        return response_403

    if response.status_code == 404:
        response_404 = ActionError.from_dict(response.json())



        return response_404

    if response.status_code == 429:
        response_429 = ActionError.from_dict(response.json())



        return response_429

    if response.status_code == 502:
        response_502 = ActionError.from_dict(response.json())



        return response_502

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(*, client: AuthenticatedClient | Client, response: httpx2.Response) -> Response[ActionError | Any | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient,
    body: IssueCloseRequest,

) -> Response[ActionError | Any | Error]:
    """ Close one issue, on the signed-in user's behalf

     Closes the named issue. The Issues page's dialog offers it, on its own
    or after posting a comment with `POST /api/v1/issues/comment`. Closing an
    issue that is already closed is not refused: both forges treat it as
    done, so the call succeeds and there is no `already_closed` answer.

    Once the forge accepts, the issue leaves the dashboard and its counts
    before this answers, and the stream says so. A read of the forge that
    began earlier doesn't bring it back.

    `reason` says why the issue closed, on a forge that records one:
    `closeReasonSupported` on `GET /api/v1/issues/details` says whether
    this issue's forge does. Without it the forge is asked only to close,
    and picks its own default. A `reason` sent for a forge that records
    none is a 400 and nothing is closed.

    A refusal is an `ActionError` classified from the forge's own answer:
    `permission`, `rate_limited`, `forge_error`, or `unknown` with a
    plain-words `message`. An issue has no allowed-actions list and no
    re-read, unlike a pull request.

    Closing, reopening and commenting change the issue, so they need write
    access to issues, which reading does not: a GitHub token's Issues
    permission (or the App's) set to Read and write, or a Forgejo token's
    `write:issue` scope. Without it the forge answers 403 and this
    endpoint answers an `ActionError` with `code` `permission`, whose
    `message` names what to add.

    Args:
        body (IssueCloseRequest): Which issue to close, and why.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ActionError | Any | Error]
     """


    kwargs = _get_kwargs(
        body=body,

    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)

def sync(
    *,
    client: AuthenticatedClient,
    body: IssueCloseRequest,

) -> ActionError | Any | Error | None:
    """ Close one issue, on the signed-in user's behalf

     Closes the named issue. The Issues page's dialog offers it, on its own
    or after posting a comment with `POST /api/v1/issues/comment`. Closing an
    issue that is already closed is not refused: both forges treat it as
    done, so the call succeeds and there is no `already_closed` answer.

    Once the forge accepts, the issue leaves the dashboard and its counts
    before this answers, and the stream says so. A read of the forge that
    began earlier doesn't bring it back.

    `reason` says why the issue closed, on a forge that records one:
    `closeReasonSupported` on `GET /api/v1/issues/details` says whether
    this issue's forge does. Without it the forge is asked only to close,
    and picks its own default. A `reason` sent for a forge that records
    none is a 400 and nothing is closed.

    A refusal is an `ActionError` classified from the forge's own answer:
    `permission`, `rate_limited`, `forge_error`, or `unknown` with a
    plain-words `message`. An issue has no allowed-actions list and no
    re-read, unlike a pull request.

    Closing, reopening and commenting change the issue, so they need write
    access to issues, which reading does not: a GitHub token's Issues
    permission (or the App's) set to Read and write, or a Forgejo token's
    `write:issue` scope. Without it the forge answers 403 and this
    endpoint answers an `ActionError` with `code` `permission`, whose
    `message` names what to add.

    Args:
        body (IssueCloseRequest): Which issue to close, and why.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ActionError | Any | Error
     """


    return sync_detailed(
        client=client,
body=body,

    ).parsed

async def asyncio_detailed(
    *,
    client: AuthenticatedClient,
    body: IssueCloseRequest,

) -> Response[ActionError | Any | Error]:
    """ Close one issue, on the signed-in user's behalf

     Closes the named issue. The Issues page's dialog offers it, on its own
    or after posting a comment with `POST /api/v1/issues/comment`. Closing an
    issue that is already closed is not refused: both forges treat it as
    done, so the call succeeds and there is no `already_closed` answer.

    Once the forge accepts, the issue leaves the dashboard and its counts
    before this answers, and the stream says so. A read of the forge that
    began earlier doesn't bring it back.

    `reason` says why the issue closed, on a forge that records one:
    `closeReasonSupported` on `GET /api/v1/issues/details` says whether
    this issue's forge does. Without it the forge is asked only to close,
    and picks its own default. A `reason` sent for a forge that records
    none is a 400 and nothing is closed.

    A refusal is an `ActionError` classified from the forge's own answer:
    `permission`, `rate_limited`, `forge_error`, or `unknown` with a
    plain-words `message`. An issue has no allowed-actions list and no
    re-read, unlike a pull request.

    Closing, reopening and commenting change the issue, so they need write
    access to issues, which reading does not: a GitHub token's Issues
    permission (or the App's) set to Read and write, or a Forgejo token's
    `write:issue` scope. Without it the forge answers 403 and this
    endpoint answers an `ActionError` with `code` `permission`, whose
    `message` names what to add.

    Args:
        body (IssueCloseRequest): Which issue to close, and why.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ActionError | Any | Error]
     """


    kwargs = _get_kwargs(
        body=body,

    )

    response = await client.get_async_httpx_client().request(
        **kwargs
    )

    return _build_response(client=client, response=response)

async def asyncio(
    *,
    client: AuthenticatedClient,
    body: IssueCloseRequest,

) -> ActionError | Any | Error | None:
    """ Close one issue, on the signed-in user's behalf

     Closes the named issue. The Issues page's dialog offers it, on its own
    or after posting a comment with `POST /api/v1/issues/comment`. Closing an
    issue that is already closed is not refused: both forges treat it as
    done, so the call succeeds and there is no `already_closed` answer.

    Once the forge accepts, the issue leaves the dashboard and its counts
    before this answers, and the stream says so. A read of the forge that
    began earlier doesn't bring it back.

    `reason` says why the issue closed, on a forge that records one:
    `closeReasonSupported` on `GET /api/v1/issues/details` says whether
    this issue's forge does. Without it the forge is asked only to close,
    and picks its own default. A `reason` sent for a forge that records
    none is a 400 and nothing is closed.

    A refusal is an `ActionError` classified from the forge's own answer:
    `permission`, `rate_limited`, `forge_error`, or `unknown` with a
    plain-words `message`. An issue has no allowed-actions list and no
    re-read, unlike a pull request.

    Closing, reopening and commenting change the issue, so they need write
    access to issues, which reading does not: a GitHub token's Issues
    permission (or the App's) set to Read and write, or a Forgejo token's
    `write:issue` scope. Without it the forge answers 403 and this
    endpoint answers an `ActionError` with `code` `permission`, whose
    `message` names what to add.

    Args:
        body (IssueCloseRequest): Which issue to close, and why.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ActionError | Any | Error
     """


    return (await asyncio_detailed(
        client=client,
body=body,

    )).parsed
