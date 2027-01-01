from http import HTTPStatus
from typing import Any, cast
from urllib.parse import quote

import httpx2

from ...client import AuthenticatedClient, Client
from ...types import Response, UNSET
from ... import errors

from ...models.actions_allowance import ActionsAllowance
from ...models.error import Error
from typing import cast



def _get_kwargs(
    
) -> dict[str, Any]:
    

    

    

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/api/v1/actions-allowance",
    }


    return _kwargs



def _parse_response(*, client: AuthenticatedClient | Client, response: httpx2.Response) -> ActionsAllowance | Error | None:
    if response.status_code == 200:
        response_200 = ActionsAllowance.from_dict(response.json())



        return response_200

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


def _build_response(*, client: AuthenticatedClient | Client, response: httpx2.Response) -> Response[ActionsAllowance | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient,

) -> Response[ActionsAllowance | Error]:
    """ What is left of this month's included GitHub Actions use

     One entry per account the GitHub App is installed on, enabled and not
    hidden, for the current calendar month in UTC. GitHub reports a
    person's usage only to that person's own token, so a personal account
    has figures only when it is the linked GitHub account, and any other is
    listed as `personal_account` with none. Forgejo has no billing, so it
    never appears. `accounts` is empty with no GitHub App in use.

    `usedUsd` is the discounted amount of the month's Actions and Copilot
    sandbox compute on repositories that aren't public. Storage, self-hosted
    runners and public repositories are left out. Dependabot's free runs in
    private repositories are counted too, because the usage report can't
    tell them apart, so more may be left than shown. A repository the board
    hasn't read counts as private, which can overstate the figure. One made
    public during the month takes its earlier use out, which understates
    it. `includedUsd` comes from
    the account's plan and
    [GitHub's published amounts](https://docs.github.com/en/billing/concepts/product-billing/github-
    actions),
    and `remainingUsd` is the difference, never below zero. A figure that
    isn't known is left out, never sent as zero.

    An organization needs the App's optional organization permissions
    `organization_administration` and `organization_plan`, both read. A
    personal account needs the App's optional account permission Plan
    read, authorized by that person. An app created from Settings asks for
    it; add it by hand on an older one.
    A reading is kept for 15 minutes, and a failed or refused one for one
    minute.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ActionsAllowance | Error]
     """


    kwargs = _get_kwargs(
        
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)

def sync(
    *,
    client: AuthenticatedClient,

) -> ActionsAllowance | Error | None:
    """ What is left of this month's included GitHub Actions use

     One entry per account the GitHub App is installed on, enabled and not
    hidden, for the current calendar month in UTC. GitHub reports a
    person's usage only to that person's own token, so a personal account
    has figures only when it is the linked GitHub account, and any other is
    listed as `personal_account` with none. Forgejo has no billing, so it
    never appears. `accounts` is empty with no GitHub App in use.

    `usedUsd` is the discounted amount of the month's Actions and Copilot
    sandbox compute on repositories that aren't public. Storage, self-hosted
    runners and public repositories are left out. Dependabot's free runs in
    private repositories are counted too, because the usage report can't
    tell them apart, so more may be left than shown. A repository the board
    hasn't read counts as private, which can overstate the figure. One made
    public during the month takes its earlier use out, which understates
    it. `includedUsd` comes from
    the account's plan and
    [GitHub's published amounts](https://docs.github.com/en/billing/concepts/product-billing/github-
    actions),
    and `remainingUsd` is the difference, never below zero. A figure that
    isn't known is left out, never sent as zero.

    An organization needs the App's optional organization permissions
    `organization_administration` and `organization_plan`, both read. A
    personal account needs the App's optional account permission Plan
    read, authorized by that person. An app created from Settings asks for
    it; add it by hand on an older one.
    A reading is kept for 15 minutes, and a failed or refused one for one
    minute.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ActionsAllowance | Error
     """


    return sync_detailed(
        client=client,

    ).parsed

async def asyncio_detailed(
    *,
    client: AuthenticatedClient,

) -> Response[ActionsAllowance | Error]:
    """ What is left of this month's included GitHub Actions use

     One entry per account the GitHub App is installed on, enabled and not
    hidden, for the current calendar month in UTC. GitHub reports a
    person's usage only to that person's own token, so a personal account
    has figures only when it is the linked GitHub account, and any other is
    listed as `personal_account` with none. Forgejo has no billing, so it
    never appears. `accounts` is empty with no GitHub App in use.

    `usedUsd` is the discounted amount of the month's Actions and Copilot
    sandbox compute on repositories that aren't public. Storage, self-hosted
    runners and public repositories are left out. Dependabot's free runs in
    private repositories are counted too, because the usage report can't
    tell them apart, so more may be left than shown. A repository the board
    hasn't read counts as private, which can overstate the figure. One made
    public during the month takes its earlier use out, which understates
    it. `includedUsd` comes from
    the account's plan and
    [GitHub's published amounts](https://docs.github.com/en/billing/concepts/product-billing/github-
    actions),
    and `remainingUsd` is the difference, never below zero. A figure that
    isn't known is left out, never sent as zero.

    An organization needs the App's optional organization permissions
    `organization_administration` and `organization_plan`, both read. A
    personal account needs the App's optional account permission Plan
    read, authorized by that person. An app created from Settings asks for
    it; add it by hand on an older one.
    A reading is kept for 15 minutes, and a failed or refused one for one
    minute.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ActionsAllowance | Error]
     """


    kwargs = _get_kwargs(
        
    )

    response = await client.get_async_httpx_client().request(
        **kwargs
    )

    return _build_response(client=client, response=response)

async def asyncio(
    *,
    client: AuthenticatedClient,

) -> ActionsAllowance | Error | None:
    """ What is left of this month's included GitHub Actions use

     One entry per account the GitHub App is installed on, enabled and not
    hidden, for the current calendar month in UTC. GitHub reports a
    person's usage only to that person's own token, so a personal account
    has figures only when it is the linked GitHub account, and any other is
    listed as `personal_account` with none. Forgejo has no billing, so it
    never appears. `accounts` is empty with no GitHub App in use.

    `usedUsd` is the discounted amount of the month's Actions and Copilot
    sandbox compute on repositories that aren't public. Storage, self-hosted
    runners and public repositories are left out. Dependabot's free runs in
    private repositories are counted too, because the usage report can't
    tell them apart, so more may be left than shown. A repository the board
    hasn't read counts as private, which can overstate the figure. One made
    public during the month takes its earlier use out, which understates
    it. `includedUsd` comes from
    the account's plan and
    [GitHub's published amounts](https://docs.github.com/en/billing/concepts/product-billing/github-
    actions),
    and `remainingUsd` is the difference, never below zero. A figure that
    isn't known is left out, never sent as zero.

    An organization needs the App's optional organization permissions
    `organization_administration` and `organization_plan`, both read. A
    personal account needs the App's optional account permission Plan
    read, authorized by that person. An app created from Settings asks for
    it; add it by hand on an older one.
    A reading is kept for 15 minutes, and a failed or refused one for one
    minute.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ActionsAllowance | Error
     """


    return (await asyncio_detailed(
        client=client,

    )).parsed
