from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.list_abuse_senders_response_200 import ListAbuseSendersResponse200
from ...types import Response


def _get_kwargs() -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/abuse-senders",
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | ListAbuseSendersResponse200 | None:
    if response.status_code == 200:
        response_200 = ListAbuseSendersResponse200.from_dict(response.json())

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
) -> Response[Error | ListAbuseSendersResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | ListAbuseSendersResponse200]:
    """Sender addresses the abuse-mail ingester recognises (staff).

     The staff-managed list mapping a provider's sending address or domain to the provider name recorded
    on reports it files. Requires staff + `abuse.view`. This list is an ENRICHMENT, never a gate: mail
    from a sender that is not in it is still ingested, recorded under its own sending domain with
    category `other`. Adding a row improves how a report is labelled; it never decides whether the
    report exists.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ListAbuseSendersResponse200]
    """

    kwargs = _get_kwargs()

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
) -> Error | ListAbuseSendersResponse200 | None:
    """Sender addresses the abuse-mail ingester recognises (staff).

     The staff-managed list mapping a provider's sending address or domain to the provider name recorded
    on reports it files. Requires staff + `abuse.view`. This list is an ENRICHMENT, never a gate: mail
    from a sender that is not in it is still ingested, recorded under its own sending domain with
    category `other`. Adding a row improves how a report is labelled; it never decides whether the
    report exists.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ListAbuseSendersResponse200
    """

    return sync_detailed(
        client=client,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | ListAbuseSendersResponse200]:
    """Sender addresses the abuse-mail ingester recognises (staff).

     The staff-managed list mapping a provider's sending address or domain to the provider name recorded
    on reports it files. Requires staff + `abuse.view`. This list is an ENRICHMENT, never a gate: mail
    from a sender that is not in it is still ingested, recorded under its own sending domain with
    category `other`. Adding a row improves how a report is labelled; it never decides whether the
    report exists.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ListAbuseSendersResponse200]
    """

    kwargs = _get_kwargs()

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
) -> Error | ListAbuseSendersResponse200 | None:
    """Sender addresses the abuse-mail ingester recognises (staff).

     The staff-managed list mapping a provider's sending address or domain to the provider name recorded
    on reports it files. Requires staff + `abuse.view`. This list is an ENRICHMENT, never a gate: mail
    from a sender that is not in it is still ingested, recorded under its own sending domain with
    category `other`. Adding a row improves how a report is labelled; it never decides whether the
    report exists.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ListAbuseSendersResponse200
    """

    return (
        await asyncio_detailed(
            client=client,
        )
    ).parsed
