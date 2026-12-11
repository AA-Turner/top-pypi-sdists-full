from http import HTTPStatus
from typing import Any
from urllib.parse import quote

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.start_syndication_o_auth_body import StartSyndicationOAuthBody
from ...models.start_syndication_o_auth_provider import StartSyndicationOAuthProvider
from ...models.syndication_o_auth_refusal import SyndicationOAuthRefusal
from ...models.syndication_o_auth_start import SyndicationOAuthStart
from ...types import UNSET, Response, Unset


def _get_kwargs(
    provider: StartSyndicationOAuthProvider,
    *,
    body: StartSyndicationOAuthBody | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/syndication/oauth/{provider}/start".format(
            provider=quote(str(provider), safe=""),
        ),
    }

    if not isinstance(body, Unset):
        _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SyndicationOAuthRefusal | SyndicationOAuthStart | None:
    if response.status_code == 200:
        response_200 = SyndicationOAuthStart.from_dict(response.json())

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

    if response.status_code == 409:
        response_409 = SyndicationOAuthRefusal.from_dict(response.json())

        return response_409

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | SyndicationOAuthRefusal | SyndicationOAuthStart]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    provider: StartSyndicationOAuthProvider,
    *,
    client: AuthenticatedClient | Client,
    body: StartSyndicationOAuthBody | Unset = UNSET,
) -> Response[Error | SyndicationOAuthRefusal | SyndicationOAuthStart]:
    """Start "Connect with Facebook / LinkedIn" for the organisation.

     Returns the provider's authorize URL (a signed, 15-minute `state` carries the organisation). After
    consent the provider returns the browser to the callback, which creates one connection per Facebook
    Page, Instagram business account or LinkedIn page the person administers (Reddit: their profile and
    each subreddit they moderate; Pinterest: each board; Google Business Profile: each location;
    YouTube: the channel; X: the account. Pinterest and Google return through the already-registered
    callbacks of our ads Pinterest app and our Google app, which hand a social state to this flow), then
    redirects to the dashboard's syndication screen with `?social=<outcome>&n=<count>`. 409
    `appNotConfigured` while our app for the provider is not set up. Requires `syndication.manage`.

    Args:
        provider (StartSyndicationOAuthProvider):
        body (StartSyndicationOAuthBody | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SyndicationOAuthRefusal | SyndicationOAuthStart]
    """

    kwargs = _get_kwargs(
        provider=provider,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    provider: StartSyndicationOAuthProvider,
    *,
    client: AuthenticatedClient | Client,
    body: StartSyndicationOAuthBody | Unset = UNSET,
) -> Error | SyndicationOAuthRefusal | SyndicationOAuthStart | None:
    """Start "Connect with Facebook / LinkedIn" for the organisation.

     Returns the provider's authorize URL (a signed, 15-minute `state` carries the organisation). After
    consent the provider returns the browser to the callback, which creates one connection per Facebook
    Page, Instagram business account or LinkedIn page the person administers (Reddit: their profile and
    each subreddit they moderate; Pinterest: each board; Google Business Profile: each location;
    YouTube: the channel; X: the account. Pinterest and Google return through the already-registered
    callbacks of our ads Pinterest app and our Google app, which hand a social state to this flow), then
    redirects to the dashboard's syndication screen with `?social=<outcome>&n=<count>`. 409
    `appNotConfigured` while our app for the provider is not set up. Requires `syndication.manage`.

    Args:
        provider (StartSyndicationOAuthProvider):
        body (StartSyndicationOAuthBody | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SyndicationOAuthRefusal | SyndicationOAuthStart
    """

    return sync_detailed(
        provider=provider,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    provider: StartSyndicationOAuthProvider,
    *,
    client: AuthenticatedClient | Client,
    body: StartSyndicationOAuthBody | Unset = UNSET,
) -> Response[Error | SyndicationOAuthRefusal | SyndicationOAuthStart]:
    """Start "Connect with Facebook / LinkedIn" for the organisation.

     Returns the provider's authorize URL (a signed, 15-minute `state` carries the organisation). After
    consent the provider returns the browser to the callback, which creates one connection per Facebook
    Page, Instagram business account or LinkedIn page the person administers (Reddit: their profile and
    each subreddit they moderate; Pinterest: each board; Google Business Profile: each location;
    YouTube: the channel; X: the account. Pinterest and Google return through the already-registered
    callbacks of our ads Pinterest app and our Google app, which hand a social state to this flow), then
    redirects to the dashboard's syndication screen with `?social=<outcome>&n=<count>`. 409
    `appNotConfigured` while our app for the provider is not set up. Requires `syndication.manage`.

    Args:
        provider (StartSyndicationOAuthProvider):
        body (StartSyndicationOAuthBody | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SyndicationOAuthRefusal | SyndicationOAuthStart]
    """

    kwargs = _get_kwargs(
        provider=provider,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    provider: StartSyndicationOAuthProvider,
    *,
    client: AuthenticatedClient | Client,
    body: StartSyndicationOAuthBody | Unset = UNSET,
) -> Error | SyndicationOAuthRefusal | SyndicationOAuthStart | None:
    """Start "Connect with Facebook / LinkedIn" for the organisation.

     Returns the provider's authorize URL (a signed, 15-minute `state` carries the organisation). After
    consent the provider returns the browser to the callback, which creates one connection per Facebook
    Page, Instagram business account or LinkedIn page the person administers (Reddit: their profile and
    each subreddit they moderate; Pinterest: each board; Google Business Profile: each location;
    YouTube: the channel; X: the account. Pinterest and Google return through the already-registered
    callbacks of our ads Pinterest app and our Google app, which hand a social state to this flow), then
    redirects to the dashboard's syndication screen with `?social=<outcome>&n=<count>`. 409
    `appNotConfigured` while our app for the provider is not set up. Requires `syndication.manage`.

    Args:
        provider (StartSyndicationOAuthProvider):
        body (StartSyndicationOAuthBody | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SyndicationOAuthRefusal | SyndicationOAuthStart
    """

    return (
        await asyncio_detailed(
            provider=provider,
            client=client,
            body=body,
        )
    ).parsed
