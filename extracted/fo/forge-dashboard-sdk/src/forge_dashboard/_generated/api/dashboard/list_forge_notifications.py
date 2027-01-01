from http import HTTPStatus
from typing import Any, cast
from urllib.parse import quote

import httpx2

from ...client import AuthenticatedClient, Client
from ...types import Response, UNSET
from ... import errors

from ...models.error import Error
from ...models.forge_notifications import ForgeNotifications
from typing import cast



def _get_kwargs(
    
) -> dict[str, Any]:
    

    

    

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/api/v1/forge-notifications",
    }


    return _kwargs



def _parse_response(*, client: AuthenticatedClient | Client, response: httpx2.Response) -> Error | ForgeNotifications | None:
    if response.status_code == 200:
        response_200 = ForgeNotifications.from_dict(response.json())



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

    if response.status_code == 500:
        response_500 = Error.from_dict(response.json())



        return response_500

    if response.status_code == 502:
        response_502 = Error.from_dict(response.json())



        return response_502

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(*, client: AuthenticatedClient | Client, response: httpx2.Response) -> Response[Error | ForgeNotifications]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient,

) -> Response[Error | ForgeNotifications]:
    """ The unread forge notifications that need the account

     Each followed Forgejo issue or pull request with an unread notification
    that mentions the account, is assigned to it or asks for its own review
    (a request made of a team has no entry),
    newest first, one entry per item. Read or done on Forgejo, it is gone
    at the next read. A repository ignored for pull requests or for issues
    has none of that kind. GitHub notifications aren't listed.

    Merging or closing an item here, or a Forgejo delivery that says it
    was, takes it out of the kept list at once, without asking Forgejo, and
    `needsYou` is sent on the stream. An item that mentions the account
    stays, listed for the mention alone.

    `forgejo` is `off` when the linked account did not grant
    `read:notification`, and then Forgejo is not asked.

    Nothing is marked as read on Forgejo. A list is kept for a minute and a
    refusal for five, so a reload isn't another read. The list is never in
    the dashboard snapshot or the stream. The answer is sent with
    `Cache-Control: no-store`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ForgeNotifications]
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

) -> Error | ForgeNotifications | None:
    """ The unread forge notifications that need the account

     Each followed Forgejo issue or pull request with an unread notification
    that mentions the account, is assigned to it or asks for its own review
    (a request made of a team has no entry),
    newest first, one entry per item. Read or done on Forgejo, it is gone
    at the next read. A repository ignored for pull requests or for issues
    has none of that kind. GitHub notifications aren't listed.

    Merging or closing an item here, or a Forgejo delivery that says it
    was, takes it out of the kept list at once, without asking Forgejo, and
    `needsYou` is sent on the stream. An item that mentions the account
    stays, listed for the mention alone.

    `forgejo` is `off` when the linked account did not grant
    `read:notification`, and then Forgejo is not asked.

    Nothing is marked as read on Forgejo. A list is kept for a minute and a
    refusal for five, so a reload isn't another read. The list is never in
    the dashboard snapshot or the stream. The answer is sent with
    `Cache-Control: no-store`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ForgeNotifications
     """


    return sync_detailed(
        client=client,

    ).parsed

async def asyncio_detailed(
    *,
    client: AuthenticatedClient,

) -> Response[Error | ForgeNotifications]:
    """ The unread forge notifications that need the account

     Each followed Forgejo issue or pull request with an unread notification
    that mentions the account, is assigned to it or asks for its own review
    (a request made of a team has no entry),
    newest first, one entry per item. Read or done on Forgejo, it is gone
    at the next read. A repository ignored for pull requests or for issues
    has none of that kind. GitHub notifications aren't listed.

    Merging or closing an item here, or a Forgejo delivery that says it
    was, takes it out of the kept list at once, without asking Forgejo, and
    `needsYou` is sent on the stream. An item that mentions the account
    stays, listed for the mention alone.

    `forgejo` is `off` when the linked account did not grant
    `read:notification`, and then Forgejo is not asked.

    Nothing is marked as read on Forgejo. A list is kept for a minute and a
    refusal for five, so a reload isn't another read. The list is never in
    the dashboard snapshot or the stream. The answer is sent with
    `Cache-Control: no-store`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ForgeNotifications]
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

) -> Error | ForgeNotifications | None:
    """ The unread forge notifications that need the account

     Each followed Forgejo issue or pull request with an unread notification
    that mentions the account, is assigned to it or asks for its own review
    (a request made of a team has no entry),
    newest first, one entry per item. Read or done on Forgejo, it is gone
    at the next read. A repository ignored for pull requests or for issues
    has none of that kind. GitHub notifications aren't listed.

    Merging or closing an item here, or a Forgejo delivery that says it
    was, takes it out of the kept list at once, without asking Forgejo, and
    `needsYou` is sent on the stream. An item that mentions the account
    stays, listed for the mention alone.

    `forgejo` is `off` when the linked account did not grant
    `read:notification`, and then Forgejo is not asked.

    Nothing is marked as read on Forgejo. A list is kept for a minute and a
    refusal for five, so a reload isn't another read. The list is never in
    the dashboard snapshot or the stream. The answer is sent with
    `Cache-Control: no-store`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ForgeNotifications
     """


    return (await asyncio_detailed(
        client=client,

    )).parsed
