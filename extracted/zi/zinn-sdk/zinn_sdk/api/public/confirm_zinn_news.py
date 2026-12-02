from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.confirm_zinn_news_body import ConfirmZinnNewsBody
from ...models.confirm_zinn_news_response_200 import ConfirmZinnNewsResponse200
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    *,
    body: ConfirmZinnNewsBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/public/news/confirm",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> ConfirmZinnNewsResponse200 | Error | None:
    if response.status_code == 200:
        response_200 = ConfirmZinnNewsResponse200.from_dict(response.json())

        return response_200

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
) -> Response[ConfirmZinnNewsResponse200 | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: ConfirmZinnNewsBody,
) -> Response[ConfirmZinnNewsResponse200 | Error]:
    """Confirm a Zinn® news subscription with the e-mailed token (double opt-in).

     The page the e-mail's link opens POSTs the token here (a link's GET never confirms, so a mail
    scanner cannot). Only the NEWEST link confirms. `422` with refusal `refusal.news.linkExpired` (older
    than 7 days) or `refusal.news.linkInvalid`.

    Args:
        body (ConfirmZinnNewsBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ConfirmZinnNewsResponse200 | Error]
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
    body: ConfirmZinnNewsBody,
) -> ConfirmZinnNewsResponse200 | Error | None:
    """Confirm a Zinn® news subscription with the e-mailed token (double opt-in).

     The page the e-mail's link opens POSTs the token here (a link's GET never confirms, so a mail
    scanner cannot). Only the NEWEST link confirms. `422` with refusal `refusal.news.linkExpired` (older
    than 7 days) or `refusal.news.linkInvalid`.

    Args:
        body (ConfirmZinnNewsBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ConfirmZinnNewsResponse200 | Error
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: ConfirmZinnNewsBody,
) -> Response[ConfirmZinnNewsResponse200 | Error]:
    """Confirm a Zinn® news subscription with the e-mailed token (double opt-in).

     The page the e-mail's link opens POSTs the token here (a link's GET never confirms, so a mail
    scanner cannot). Only the NEWEST link confirms. `422` with refusal `refusal.news.linkExpired` (older
    than 7 days) or `refusal.news.linkInvalid`.

    Args:
        body (ConfirmZinnNewsBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ConfirmZinnNewsResponse200 | Error]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: ConfirmZinnNewsBody,
) -> ConfirmZinnNewsResponse200 | Error | None:
    """Confirm a Zinn® news subscription with the e-mailed token (double opt-in).

     The page the e-mail's link opens POSTs the token here (a link's GET never confirms, so a mail
    scanner cannot). Only the NEWEST link confirms. `422` with refusal `refusal.news.linkExpired` (older
    than 7 days) or `refusal.news.linkInvalid`.

    Args:
        body (ConfirmZinnNewsBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ConfirmZinnNewsResponse200 | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
