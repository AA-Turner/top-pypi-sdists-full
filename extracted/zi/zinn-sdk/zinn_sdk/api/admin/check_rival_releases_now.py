from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.check_rival_releases_now_response_202 import CheckRivalReleasesNowResponse202
from ...models.error import Error
from ...types import Response


def _get_kwargs() -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/admin/rival-releases/check",
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> CheckRivalReleasesNowResponse202 | Error | None:
    if response.status_code == 202:
        response_202 = CheckRivalReleasesNowResponse202.from_dict(response.json())

        return response_202

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if response.status_code == 503:
        response_503 = Error.from_dict(response.json())

        return response_503

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[CheckRivalReleasesNowResponse202 | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[CheckRivalReleasesNowResponse202 | Error]:
    """Run the rival release watch now instead of waiting for 05:50 UTC (staff).

     Starts one pass (check every active rival, analyse what is new, e-mail the day's digest if it has
    not gone yet). Requires staff + `wpplugins.publish`. Audit-logged as `rival.check`.
    `already_running` is true when a "now" pass was still running.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[CheckRivalReleasesNowResponse202 | Error]
    """

    kwargs = _get_kwargs()

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
) -> CheckRivalReleasesNowResponse202 | Error | None:
    """Run the rival release watch now instead of waiting for 05:50 UTC (staff).

     Starts one pass (check every active rival, analyse what is new, e-mail the day's digest if it has
    not gone yet). Requires staff + `wpplugins.publish`. Audit-logged as `rival.check`.
    `already_running` is true when a "now" pass was still running.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        CheckRivalReleasesNowResponse202 | Error
    """

    return sync_detailed(
        client=client,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[CheckRivalReleasesNowResponse202 | Error]:
    """Run the rival release watch now instead of waiting for 05:50 UTC (staff).

     Starts one pass (check every active rival, analyse what is new, e-mail the day's digest if it has
    not gone yet). Requires staff + `wpplugins.publish`. Audit-logged as `rival.check`.
    `already_running` is true when a "now" pass was still running.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[CheckRivalReleasesNowResponse202 | Error]
    """

    kwargs = _get_kwargs()

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
) -> CheckRivalReleasesNowResponse202 | Error | None:
    """Run the rival release watch now instead of waiting for 05:50 UTC (staff).

     Starts one pass (check every active rival, analyse what is new, e-mail the day's digest if it has
    not gone yet). Requires staff + `wpplugins.publish`. Audit-logged as `rival.check`.
    `already_running` is true when a "now" pass was still running.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        CheckRivalReleasesNowResponse202 | Error
    """

    return (
        await asyncio_detailed(
            client=client,
        )
    ).parsed
