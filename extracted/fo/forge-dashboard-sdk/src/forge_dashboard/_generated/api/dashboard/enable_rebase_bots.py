from http import HTTPStatus
from typing import Any, cast
from urllib.parse import quote

import httpx2

from ...client import AuthenticatedClient, Client
from ...types import Response, UNSET
from ... import errors

from ...models.error import Error
from ...models.webhook_ensure_request import WebhookEnsureRequest
from typing import cast



def _get_kwargs(
    *,
    body: WebhookEnsureRequest,

) -> dict[str, Any]:
    headers: dict[str, Any] = {}


    

    

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/api/v1/repos/rebase-bots/enable",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs



def _parse_response(*, client: AuthenticatedClient | Client, response: httpx2.Response) -> Any | Error | None:
    if response.status_code == 204:
        response_204 = cast(Any, None)
        return response_204

    if response.status_code == 400:
        response_400 = Error.from_dict(response.json())



        return response_400

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())



        return response_401

    if response.status_code == 500:
        response_500 = Error.from_dict(response.json())



        return response_500

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(*, client: AuthenticatedClient | Client, response: httpx2.Response) -> Response[Any | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient,
    body: WebhookEnsureRequest,

) -> Response[Any | Error]:
    """ Rebase Dependabot and Renovate pull requests for one tracked repo

     A Dependabot or Renovate pull request of this repo that the
    background refresh finds behind its base branch gets the bot's own
    rebase from then on: Dependabot's rebase comment, or Renovate's
    rebase label. It is never given a generic branch update or a pushed
    commit. Human, draft and release-please pull requests are not
    touched, and a choice made on one pull request still wins. Works
    with or without automatic branch updates on the repo. A value equal
    to the default (PUT /api/v1/repos/defaults) is not kept as the repo's
    own, except on an ignored repo or a forge where the control is locked.
    Idempotent: enabling an already-enabled repo is a no-op, not an error.

    Args:
        body (WebhookEnsureRequest): Which repo a repo-level action targets.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | Error]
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
    body: WebhookEnsureRequest,

) -> Any | Error | None:
    """ Rebase Dependabot and Renovate pull requests for one tracked repo

     A Dependabot or Renovate pull request of this repo that the
    background refresh finds behind its base branch gets the bot's own
    rebase from then on: Dependabot's rebase comment, or Renovate's
    rebase label. It is never given a generic branch update or a pushed
    commit. Human, draft and release-please pull requests are not
    touched, and a choice made on one pull request still wins. Works
    with or without automatic branch updates on the repo. A value equal
    to the default (PUT /api/v1/repos/defaults) is not kept as the repo's
    own, except on an ignored repo or a forge where the control is locked.
    Idempotent: enabling an already-enabled repo is a no-op, not an error.

    Args:
        body (WebhookEnsureRequest): Which repo a repo-level action targets.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | Error
     """


    return sync_detailed(
        client=client,
body=body,

    ).parsed

async def asyncio_detailed(
    *,
    client: AuthenticatedClient,
    body: WebhookEnsureRequest,

) -> Response[Any | Error]:
    """ Rebase Dependabot and Renovate pull requests for one tracked repo

     A Dependabot or Renovate pull request of this repo that the
    background refresh finds behind its base branch gets the bot's own
    rebase from then on: Dependabot's rebase comment, or Renovate's
    rebase label. It is never given a generic branch update or a pushed
    commit. Human, draft and release-please pull requests are not
    touched, and a choice made on one pull request still wins. Works
    with or without automatic branch updates on the repo. A value equal
    to the default (PUT /api/v1/repos/defaults) is not kept as the repo's
    own, except on an ignored repo or a forge where the control is locked.
    Idempotent: enabling an already-enabled repo is a no-op, not an error.

    Args:
        body (WebhookEnsureRequest): Which repo a repo-level action targets.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | Error]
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
    body: WebhookEnsureRequest,

) -> Any | Error | None:
    """ Rebase Dependabot and Renovate pull requests for one tracked repo

     A Dependabot or Renovate pull request of this repo that the
    background refresh finds behind its base branch gets the bot's own
    rebase from then on: Dependabot's rebase comment, or Renovate's
    rebase label. It is never given a generic branch update or a pushed
    commit. Human, draft and release-please pull requests are not
    touched, and a choice made on one pull request still wins. Works
    with or without automatic branch updates on the repo. A value equal
    to the default (PUT /api/v1/repos/defaults) is not kept as the repo's
    own, except on an ignored repo or a forge where the control is locked.
    Idempotent: enabling an already-enabled repo is a no-op, not an error.

    Args:
        body (WebhookEnsureRequest): Which repo a repo-level action targets.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | Error
     """


    return (await asyncio_detailed(
        client=client,
body=body,

    )).parsed
