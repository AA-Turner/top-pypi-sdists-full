from http import HTTPStatus
from typing import Any, cast
from urllib.parse import quote

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.get_ads_call_pool_number_response_200 import GetAdsCallPoolNumberResponse200
from ...types import UNSET, Response, Unset


def _get_kwargs(
    pool_key: str,
    *,
    gclid: str | Unset = UNSET,
    msclkid: str | Unset = UNSET,
    consent: str | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["gclid"] = gclid

    params["msclkid"] = msclkid

    params["consent"] = consent

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/public/ads/call-numbers/{pool_key}".format(
            pool_key=quote(str(pool_key), safe=""),
        ),
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Any | Error | GetAdsCallPoolNumberResponse200 | None:
    if response.status_code == 200:
        response_200 = GetAdsCallPoolNumberResponse200.from_dict(response.json())

        return response_200

    if response.status_code == 204:
        response_204 = cast(Any, None)
        return response_204

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Any | Error | GetAdsCallPoolNumberResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    pool_key: str,
    *,
    client: AuthenticatedClient | Client,
    gclid: str | Unset = UNSET,
    msclkid: str | Unset = UNSET,
    consent: str | Unset = UNSET,
) -> Response[Any | Error | GetAdsCallPoolNumberResponse200]:
    """The tracking number a site visitor from an ad is shown (dynamic number insertion).

     **Anonymous and cross-origin by design** (`Access-Control-Allow-Origin: *`): the customer's site
    snippet calls it with the visit's click id, and it answers one of the account's pool numbers (the
    one given out longest ago), remembered with that click id for the session window so a call to it is
    attributed. No click id, an unknown key or no active number → `204` (the site keeps its own number).
    No cookie is read.

    Args:
        pool_key (str):
        gclid (str | Unset):
        msclkid (str | Unset):
        consent (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | Error | GetAdsCallPoolNumberResponse200]
    """

    kwargs = _get_kwargs(
        pool_key=pool_key,
        gclid=gclid,
        msclkid=msclkid,
        consent=consent,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    pool_key: str,
    *,
    client: AuthenticatedClient | Client,
    gclid: str | Unset = UNSET,
    msclkid: str | Unset = UNSET,
    consent: str | Unset = UNSET,
) -> Any | Error | GetAdsCallPoolNumberResponse200 | None:
    """The tracking number a site visitor from an ad is shown (dynamic number insertion).

     **Anonymous and cross-origin by design** (`Access-Control-Allow-Origin: *`): the customer's site
    snippet calls it with the visit's click id, and it answers one of the account's pool numbers (the
    one given out longest ago), remembered with that click id for the session window so a call to it is
    attributed. No click id, an unknown key or no active number → `204` (the site keeps its own number).
    No cookie is read.

    Args:
        pool_key (str):
        gclid (str | Unset):
        msclkid (str | Unset):
        consent (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | Error | GetAdsCallPoolNumberResponse200
    """

    return sync_detailed(
        pool_key=pool_key,
        client=client,
        gclid=gclid,
        msclkid=msclkid,
        consent=consent,
    ).parsed


async def asyncio_detailed(
    pool_key: str,
    *,
    client: AuthenticatedClient | Client,
    gclid: str | Unset = UNSET,
    msclkid: str | Unset = UNSET,
    consent: str | Unset = UNSET,
) -> Response[Any | Error | GetAdsCallPoolNumberResponse200]:
    """The tracking number a site visitor from an ad is shown (dynamic number insertion).

     **Anonymous and cross-origin by design** (`Access-Control-Allow-Origin: *`): the customer's site
    snippet calls it with the visit's click id, and it answers one of the account's pool numbers (the
    one given out longest ago), remembered with that click id for the session window so a call to it is
    attributed. No click id, an unknown key or no active number → `204` (the site keeps its own number).
    No cookie is read.

    Args:
        pool_key (str):
        gclid (str | Unset):
        msclkid (str | Unset):
        consent (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | Error | GetAdsCallPoolNumberResponse200]
    """

    kwargs = _get_kwargs(
        pool_key=pool_key,
        gclid=gclid,
        msclkid=msclkid,
        consent=consent,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    pool_key: str,
    *,
    client: AuthenticatedClient | Client,
    gclid: str | Unset = UNSET,
    msclkid: str | Unset = UNSET,
    consent: str | Unset = UNSET,
) -> Any | Error | GetAdsCallPoolNumberResponse200 | None:
    """The tracking number a site visitor from an ad is shown (dynamic number insertion).

     **Anonymous and cross-origin by design** (`Access-Control-Allow-Origin: *`): the customer's site
    snippet calls it with the visit's click id, and it answers one of the account's pool numbers (the
    one given out longest ago), remembered with that click id for the session window so a call to it is
    attributed. No click id, an unknown key or no active number → `204` (the site keeps its own number).
    No cookie is read.

    Args:
        pool_key (str):
        gclid (str | Unset):
        msclkid (str | Unset):
        consent (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | Error | GetAdsCallPoolNumberResponse200
    """

    return (
        await asyncio_detailed(
            pool_key=pool_key,
            client=client,
            gclid=gclid,
            msclkid=msclkid,
            consent=consent,
        )
    ).parsed
