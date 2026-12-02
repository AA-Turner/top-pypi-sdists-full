from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.public_news_subscribe import PublicNewsSubscribe
from ...models.subscribe_zinn_news_response_202 import SubscribeZinnNewsResponse202
from ...types import Response


def _get_kwargs(
    *,
    body: PublicNewsSubscribe,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/public/news/subscribe",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SubscribeZinnNewsResponse202 | None:
    if response.status_code == 202:
        response_202 = SubscribeZinnNewsResponse202.from_dict(response.json())

        return response_202

    if response.status_code == 422:
        response_422 = Error.from_dict(response.json())

        return response_422

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | SubscribeZinnNewsResponse202]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: PublicNewsSubscribe,
) -> Response[Error | SubscribeZinnNewsResponse202]:
    """Ask for Zinn® news by e-mail (double opt-in; sends one confirmation e-mail).

     s1014 DOUBLEOPTIN, docs/1052 §7j. Records the consent request (time, IP, user agent, page, the
    wording version shown, language) and e-mails ONE confirmation link that works for 7 days. ⛔ No
    oracle: `202` with the same body for a new, pending, confirmed, throttled or suppressed address.
    Human check (`newsletter` surface), a per-client budget, a honeypot (`website_confirm`) and a per-
    address resend limit. `422` for an unknown source or wording.

    Args:
        body (PublicNewsSubscribe):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SubscribeZinnNewsResponse202]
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
    client: AuthenticatedClient | Client,
    body: PublicNewsSubscribe,
) -> Error | SubscribeZinnNewsResponse202 | None:
    """Ask for Zinn® news by e-mail (double opt-in; sends one confirmation e-mail).

     s1014 DOUBLEOPTIN, docs/1052 §7j. Records the consent request (time, IP, user agent, page, the
    wording version shown, language) and e-mails ONE confirmation link that works for 7 days. ⛔ No
    oracle: `202` with the same body for a new, pending, confirmed, throttled or suppressed address.
    Human check (`newsletter` surface), a per-client budget, a honeypot (`website_confirm`) and a per-
    address resend limit. `422` for an unknown source or wording.

    Args:
        body (PublicNewsSubscribe):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SubscribeZinnNewsResponse202
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: PublicNewsSubscribe,
) -> Response[Error | SubscribeZinnNewsResponse202]:
    """Ask for Zinn® news by e-mail (double opt-in; sends one confirmation e-mail).

     s1014 DOUBLEOPTIN, docs/1052 §7j. Records the consent request (time, IP, user agent, page, the
    wording version shown, language) and e-mails ONE confirmation link that works for 7 days. ⛔ No
    oracle: `202` with the same body for a new, pending, confirmed, throttled or suppressed address.
    Human check (`newsletter` surface), a per-client budget, a honeypot (`website_confirm`) and a per-
    address resend limit. `422` for an unknown source or wording.

    Args:
        body (PublicNewsSubscribe):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SubscribeZinnNewsResponse202]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: PublicNewsSubscribe,
) -> Error | SubscribeZinnNewsResponse202 | None:
    """Ask for Zinn® news by e-mail (double opt-in; sends one confirmation e-mail).

     s1014 DOUBLEOPTIN, docs/1052 §7j. Records the consent request (time, IP, user agent, page, the
    wording version shown, language) and e-mails ONE confirmation link that works for 7 days. ⛔ No
    oracle: `202` with the same body for a new, pending, confirmed, throttled or suppressed address.
    Human check (`newsletter` surface), a per-client budget, a honeypot (`website_confirm`) and a per-
    address resend limit. `422` for an unknown source or wording.

    Args:
        body (PublicNewsSubscribe):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SubscribeZinnNewsResponse202
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
