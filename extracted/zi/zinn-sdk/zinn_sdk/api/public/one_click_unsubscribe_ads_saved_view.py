from http import HTTPStatus
from typing import Any, cast
from urllib.parse import quote

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.one_click_unsubscribe_ads_saved_view_body import OneClickUnsubscribeAdsSavedViewBody
from ...types import UNSET, Response, Unset


def _get_kwargs(
    token: str,
    *,
    body: OneClickUnsubscribeAdsSavedViewBody | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/public/ads/views/u/{token}".format(
            token=quote(str(token), safe=""),
        ),
    }

    if not isinstance(body, Unset):
        _kwargs["data"] = body.to_dict()
    headers["Content-Type"] = "application/x-www-form-urlencoded"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Any | Error | None:
    if response.status_code == 200:
        response_200 = cast(Any, None)
        return response_200

    if response.status_code == 303:
        response_303 = cast(Any, None)
        return response_303

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[Any | Error]:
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
    body: OneClickUnsubscribeAdsSavedViewBody | Unset = UNSET,
) -> Response[Any | Error]:
    """RFC 8058 one-click unsubscribe from one saved-view e-mail (the List-Unsubscribe URL on each copy,
    za-286).

     RFC 8058 one-click (`List-Unsubscribe=One-Click` from a mail client) answers `200` with no body; the
    confirm page's button (`confirm=1`) answers `303` to the site's unsubscribed page in the visitor's
    language. The same whatever the token (no oracle). Takes that one recipient off that one saved view;
    when they were the last, the view's e-mail is turned off. Nothing else they receive changes. Its own
    token budget (`public_ads_view_unsubscribe`, 600 per hour per address: one-click POSTs come from a
    mail provider's few shared servers), separate from the newsletter's.

    Args:
        token (str):
        body (OneClickUnsubscribeAdsSavedViewBody | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | Error]
    """

    kwargs = _get_kwargs(
        token=token,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    token: str,
    *,
    client: AuthenticatedClient | Client,
    body: OneClickUnsubscribeAdsSavedViewBody | Unset = UNSET,
) -> Any | Error | None:
    """RFC 8058 one-click unsubscribe from one saved-view e-mail (the List-Unsubscribe URL on each copy,
    za-286).

     RFC 8058 one-click (`List-Unsubscribe=One-Click` from a mail client) answers `200` with no body; the
    confirm page's button (`confirm=1`) answers `303` to the site's unsubscribed page in the visitor's
    language. The same whatever the token (no oracle). Takes that one recipient off that one saved view;
    when they were the last, the view's e-mail is turned off. Nothing else they receive changes. Its own
    token budget (`public_ads_view_unsubscribe`, 600 per hour per address: one-click POSTs come from a
    mail provider's few shared servers), separate from the newsletter's.

    Args:
        token (str):
        body (OneClickUnsubscribeAdsSavedViewBody | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | Error
    """

    return sync_detailed(
        token=token,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    token: str,
    *,
    client: AuthenticatedClient | Client,
    body: OneClickUnsubscribeAdsSavedViewBody | Unset = UNSET,
) -> Response[Any | Error]:
    """RFC 8058 one-click unsubscribe from one saved-view e-mail (the List-Unsubscribe URL on each copy,
    za-286).

     RFC 8058 one-click (`List-Unsubscribe=One-Click` from a mail client) answers `200` with no body; the
    confirm page's button (`confirm=1`) answers `303` to the site's unsubscribed page in the visitor's
    language. The same whatever the token (no oracle). Takes that one recipient off that one saved view;
    when they were the last, the view's e-mail is turned off. Nothing else they receive changes. Its own
    token budget (`public_ads_view_unsubscribe`, 600 per hour per address: one-click POSTs come from a
    mail provider's few shared servers), separate from the newsletter's.

    Args:
        token (str):
        body (OneClickUnsubscribeAdsSavedViewBody | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | Error]
    """

    kwargs = _get_kwargs(
        token=token,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    token: str,
    *,
    client: AuthenticatedClient | Client,
    body: OneClickUnsubscribeAdsSavedViewBody | Unset = UNSET,
) -> Any | Error | None:
    """RFC 8058 one-click unsubscribe from one saved-view e-mail (the List-Unsubscribe URL on each copy,
    za-286).

     RFC 8058 one-click (`List-Unsubscribe=One-Click` from a mail client) answers `200` with no body; the
    confirm page's button (`confirm=1`) answers `303` to the site's unsubscribed page in the visitor's
    language. The same whatever the token (no oracle). Takes that one recipient off that one saved view;
    when they were the last, the view's e-mail is turned off. Nothing else they receive changes. Its own
    token budget (`public_ads_view_unsubscribe`, 600 per hour per address: one-click POSTs come from a
    mail provider's few shared servers), separate from the newsletter's.

    Args:
        token (str):
        body (OneClickUnsubscribeAdsSavedViewBody | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | Error
    """

    return (
        await asyncio_detailed(
            token=token,
            client=client,
            body=body,
        )
    ).parsed
