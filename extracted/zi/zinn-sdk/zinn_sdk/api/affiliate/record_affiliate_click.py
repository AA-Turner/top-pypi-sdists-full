from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.record_affiliate_click_body import RecordAffiliateClickBody
from ...types import Response


def _get_kwargs(
    *,
    body: RecordAffiliateClickBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/affiliate/clicks",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Any | None:
    if response.status_code == 202:
        return None

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[Any]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: RecordAffiliateClickBody,
) -> Response[Any]:
    """Record one visit through an affiliate link (public beacon).

     Public: a visitor is not signed in, so this carries no authentication and has its own throttle
    bucket per client address (`affiliate_click`, 60/min). It ALWAYS answers `202` with no body, so it
    can never be used to test which referral codes exist. Privacy: only the affiliate, the landing path,
    the referrer, the time and a daily-rotating keyed hash of the address are kept; never the raw IP.
    Bots, repeats within 30 minutes and more than 10 visits per address per day are not counted. Rows
    are deleted after 400 days (AF-1-04).

    Args:
        body (RecordAffiliateClickBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: RecordAffiliateClickBody,
) -> Response[Any]:
    """Record one visit through an affiliate link (public beacon).

     Public: a visitor is not signed in, so this carries no authentication and has its own throttle
    bucket per client address (`affiliate_click`, 60/min). It ALWAYS answers `202` with no body, so it
    can never be used to test which referral codes exist. Privacy: only the affiliate, the landing path,
    the referrer, the time and a daily-rotating keyed hash of the address are kept; never the raw IP.
    Bots, repeats within 30 minutes and more than 10 visits per address per day are not counted. Rows
    are deleted after 400 days (AF-1-04).

    Args:
        body (RecordAffiliateClickBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)
