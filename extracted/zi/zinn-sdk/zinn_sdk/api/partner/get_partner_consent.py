from http import HTTPStatus
from typing import Any
from urllib.parse import quote

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.partner_consent import PartnerConsent
from ...types import Response


def _get_kwargs(
    token: str,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/partner-consents/{token}".format(
            token=quote(str(token), safe=""),
        ),
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | PartnerConsent | None:
    if response.status_code == 200:
        response_200 = PartnerConsent.from_dict(response.json())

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

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | PartnerConsent]:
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
) -> Response[Error | PartnerConsent]:
    """Read a partner's request to act for your organization.

     For the signed-in person who followed the link in the consent e-mail. The token names the request
    and authorises nothing by itself: only a direct member of the organization it asks about, who
    already holds `org.update` and every permission the partner would receive there, may read or answer
    it — anyone else, including a member of a parent organization or an impersonated session, is a
    `403`. An unknown, expired, superseded or answered link is a `404`.

    Args:
        token (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PartnerConsent]
    """

    kwargs = _get_kwargs(
        token=token,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    token: str,
    *,
    client: AuthenticatedClient | Client,
) -> Error | PartnerConsent | None:
    """Read a partner's request to act for your organization.

     For the signed-in person who followed the link in the consent e-mail. The token names the request
    and authorises nothing by itself: only a direct member of the organization it asks about, who
    already holds `org.update` and every permission the partner would receive there, may read or answer
    it — anyone else, including a member of a parent organization or an impersonated session, is a
    `403`. An unknown, expired, superseded or answered link is a `404`.

    Args:
        token (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PartnerConsent
    """

    return sync_detailed(
        token=token,
        client=client,
    ).parsed


async def asyncio_detailed(
    token: str,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | PartnerConsent]:
    """Read a partner's request to act for your organization.

     For the signed-in person who followed the link in the consent e-mail. The token names the request
    and authorises nothing by itself: only a direct member of the organization it asks about, who
    already holds `org.update` and every permission the partner would receive there, may read or answer
    it — anyone else, including a member of a parent organization or an impersonated session, is a
    `403`. An unknown, expired, superseded or answered link is a `404`.

    Args:
        token (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PartnerConsent]
    """

    kwargs = _get_kwargs(
        token=token,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    token: str,
    *,
    client: AuthenticatedClient | Client,
) -> Error | PartnerConsent | None:
    """Read a partner's request to act for your organization.

     For the signed-in person who followed the link in the consent e-mail. The token names the request
    and authorises nothing by itself: only a direct member of the organization it asks about, who
    already holds `org.update` and every permission the partner would receive there, may read or answer
    it — anyone else, including a member of a parent organization or an impersonated session, is a
    `403`. An unknown, expired, superseded or answered link is a `404`.

    Args:
        token (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PartnerConsent
    """

    return (
        await asyncio_detailed(
            token=token,
            client=client,
        )
    ).parsed
