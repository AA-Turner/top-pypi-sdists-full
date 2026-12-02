from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.mail_domain_auth_list import MailDomainAuthList
from ...types import Response


def _get_kwargs() -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/mail/domain-auth",
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | MailDomainAuthList | None:
    if response.status_code == 200:
        response_200 = MailDomainAuthList.from_dict(response.json())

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

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | MailDomainAuthList]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | MailDomainAuthList]:
    """The customer mail domains failing DMARC most, last seven days (staff).

     From the DMARC aggregate reports the receivers send for every domain on our relay. A domain failing
    here is almost always a sender the customer runs elsewhere. Top 50. Requires staff +
    `platform.mail_relay.manage`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MailDomainAuthList]
    """

    kwargs = _get_kwargs()

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
) -> Error | MailDomainAuthList | None:
    """The customer mail domains failing DMARC most, last seven days (staff).

     From the DMARC aggregate reports the receivers send for every domain on our relay. A domain failing
    here is almost always a sender the customer runs elsewhere. Top 50. Requires staff +
    `platform.mail_relay.manage`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MailDomainAuthList
    """

    return sync_detailed(
        client=client,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | MailDomainAuthList]:
    """The customer mail domains failing DMARC most, last seven days (staff).

     From the DMARC aggregate reports the receivers send for every domain on our relay. A domain failing
    here is almost always a sender the customer runs elsewhere. Top 50. Requires staff +
    `platform.mail_relay.manage`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MailDomainAuthList]
    """

    kwargs = _get_kwargs()

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
) -> Error | MailDomainAuthList | None:
    """The customer mail domains failing DMARC most, last seven days (staff).

     From the DMARC aggregate reports the receivers send for every domain on our relay. A domain failing
    here is almost always a sender the customer runs elsewhere. Top 50. Requires staff +
    `platform.mail_relay.manage`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MailDomainAuthList
    """

    return (
        await asyncio_detailed(
            client=client,
        )
    ).parsed
