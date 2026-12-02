from http import HTTPStatus
from typing import Any
from urllib.parse import quote

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.email_marketing_unsubscribe_one_click_scope import EmailMarketingUnsubscribeOneClickScope
from ...types import UNSET, Response, Unset


def _get_kwargs(
    token: str,
    *,
    scope: EmailMarketingUnsubscribeOneClickScope | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    json_scope: str | Unset = UNSET
    if not isinstance(scope, Unset):
        json_scope = scope.value

    params["scope"] = json_scope

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/public/email-marketing/u/{token}".format(
            token=quote(str(token), safe=""),
        ),
        "params": params,
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> str | None:
    if response.status_code == 200:
        response_200 = response.text
        return response_200

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[str]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    token: str,
    *,
    client: AuthenticatedClient | Client,
    scope: EmailMarketingUnsubscribeOneClickScope | Unset = UNSET,
) -> Response[str]:
    """RFC 8058 one-click unsubscribe (and the page's "stop everything" button).

     A mail provider's one-click POST (body `List-Unsubscribe=One-Click`) unsubscribes from the list and
    answers `200` with no body. With `scope=all` (the page's button) the address is suppressed for every
    list of that sender and the page confirms it.

    Args:
        token (str):
        scope (EmailMarketingUnsubscribeOneClickScope | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[str]
    """

    kwargs = _get_kwargs(
        token=token,
        scope=scope,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    token: str,
    *,
    client: AuthenticatedClient | Client,
    scope: EmailMarketingUnsubscribeOneClickScope | Unset = UNSET,
) -> str | None:
    """RFC 8058 one-click unsubscribe (and the page's "stop everything" button).

     A mail provider's one-click POST (body `List-Unsubscribe=One-Click`) unsubscribes from the list and
    answers `200` with no body. With `scope=all` (the page's button) the address is suppressed for every
    list of that sender and the page confirms it.

    Args:
        token (str):
        scope (EmailMarketingUnsubscribeOneClickScope | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        str
    """

    return sync_detailed(
        token=token,
        client=client,
        scope=scope,
    ).parsed


async def asyncio_detailed(
    token: str,
    *,
    client: AuthenticatedClient | Client,
    scope: EmailMarketingUnsubscribeOneClickScope | Unset = UNSET,
) -> Response[str]:
    """RFC 8058 one-click unsubscribe (and the page's "stop everything" button).

     A mail provider's one-click POST (body `List-Unsubscribe=One-Click`) unsubscribes from the list and
    answers `200` with no body. With `scope=all` (the page's button) the address is suppressed for every
    list of that sender and the page confirms it.

    Args:
        token (str):
        scope (EmailMarketingUnsubscribeOneClickScope | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[str]
    """

    kwargs = _get_kwargs(
        token=token,
        scope=scope,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    token: str,
    *,
    client: AuthenticatedClient | Client,
    scope: EmailMarketingUnsubscribeOneClickScope | Unset = UNSET,
) -> str | None:
    """RFC 8058 one-click unsubscribe (and the page's "stop everything" button).

     A mail provider's one-click POST (body `List-Unsubscribe=One-Click`) unsubscribes from the list and
    answers `200` with no body. With `scope=all` (the page's button) the address is suppressed for every
    list of that sender and the page confirms it.

    Args:
        token (str):
        scope (EmailMarketingUnsubscribeOneClickScope | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        str
    """

    return (
        await asyncio_detailed(
            token=token,
            client=client,
            scope=scope,
        )
    ).parsed
