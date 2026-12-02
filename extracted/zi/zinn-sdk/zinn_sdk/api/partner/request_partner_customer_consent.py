from http import HTTPStatus
from typing import Any
from urllib.parse import quote

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.partner_consent_sent import PartnerConsentSent
from ...types import Response


def _get_kwargs(
    external_id: str,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/partner/customers/{external_id}/consent-request".format(
            external_id=quote(str(external_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | PartnerConsentSent | None:
    if response.status_code == 202:
        response_202 = PartnerConsentSent.from_dict(response.json())

        return response_202

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if response.status_code == 404:
        response_404 = Error.from_dict(response.json())

        return response_404

    if response.status_code == 422:
        response_422 = Error.from_dict(response.json())

        return response_422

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
) -> Response[Error | PartnerConsentSent]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    external_id: str,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | PartnerConsentSent]:
    """Ask a customer who already has an account again for their consent.

     E-mails the owners of the organization that address owns a single-use link to accept or decline your
    access; the first request is sent automatically when linking answers `409`. Asking again retires the
    previous link. At most one request every 15 minutes and five a day per customer (`429` with `Retry-
    After`). A customer who declined cannot be asked again (`422`). `503` means the e-mail could not be
    sent and no link is live. Requires `partner.domains`.

    Args:
        external_id (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PartnerConsentSent]
    """

    kwargs = _get_kwargs(
        external_id=external_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    external_id: str,
    *,
    client: AuthenticatedClient | Client,
) -> Error | PartnerConsentSent | None:
    """Ask a customer who already has an account again for their consent.

     E-mails the owners of the organization that address owns a single-use link to accept or decline your
    access; the first request is sent automatically when linking answers `409`. Asking again retires the
    previous link. At most one request every 15 minutes and five a day per customer (`429` with `Retry-
    After`). A customer who declined cannot be asked again (`422`). `503` means the e-mail could not be
    sent and no link is live. Requires `partner.domains`.

    Args:
        external_id (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PartnerConsentSent
    """

    return sync_detailed(
        external_id=external_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    external_id: str,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | PartnerConsentSent]:
    """Ask a customer who already has an account again for their consent.

     E-mails the owners of the organization that address owns a single-use link to accept or decline your
    access; the first request is sent automatically when linking answers `409`. Asking again retires the
    previous link. At most one request every 15 minutes and five a day per customer (`429` with `Retry-
    After`). A customer who declined cannot be asked again (`422`). `503` means the e-mail could not be
    sent and no link is live. Requires `partner.domains`.

    Args:
        external_id (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PartnerConsentSent]
    """

    kwargs = _get_kwargs(
        external_id=external_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    external_id: str,
    *,
    client: AuthenticatedClient | Client,
) -> Error | PartnerConsentSent | None:
    """Ask a customer who already has an account again for their consent.

     E-mails the owners of the organization that address owns a single-use link to accept or decline your
    access; the first request is sent automatically when linking answers `409`. Asking again retires the
    previous link. At most one request every 15 minutes and five a day per customer (`429` with `Retry-
    After`). A customer who declined cannot be asked again (`422`). `503` means the e-mail could not be
    sent and no link is live. Requires `partner.domains`.

    Args:
        external_id (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PartnerConsentSent
    """

    return (
        await asyncio_detailed(
            external_id=external_id,
            client=client,
        )
    ).parsed
