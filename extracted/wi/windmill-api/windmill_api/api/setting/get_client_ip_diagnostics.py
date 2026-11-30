from http import HTTPStatus
from typing import Any, Dict, Optional, Union

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.get_client_ip_diagnostics_response_200 import GetClientIpDiagnosticsResponse200
from ...types import Response


def _get_kwargs() -> Dict[str, Any]:
    pass

    return {
        "method": "get",
        "url": "/settings/client_ip_diagnostics",
    }


def _parse_response(
    *, client: Union[AuthenticatedClient, Client], response: httpx.Response
) -> Optional[GetClientIpDiagnosticsResponse200]:
    if response.status_code == HTTPStatus.OK:
        response_200 = GetClientIpDiagnosticsResponse200.from_dict(response.json())

        return response_200
    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: Union[AuthenticatedClient, Client], response: httpx.Response
) -> Response[GetClientIpDiagnosticsResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: Union[AuthenticatedClient, Client],
) -> Response[GetClientIpDiagnosticsResponse200]:
    """what the server believes about the caller's client IP and the proxies it has seen

     Superadmin only. How the server resolves the client address of this very request, which
    proxies it trusts for token IP allowlists (enforced) and, when it differs by Cloudflare, for
    audit entries and login rate limits (attributed), and the peers whose forwarding headers
    were not believed, as seen by the server process answering.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[GetClientIpDiagnosticsResponse200]
    """

    kwargs = _get_kwargs()

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: Union[AuthenticatedClient, Client],
) -> Optional[GetClientIpDiagnosticsResponse200]:
    """what the server believes about the caller's client IP and the proxies it has seen

     Superadmin only. How the server resolves the client address of this very request, which
    proxies it trusts for token IP allowlists (enforced) and, when it differs by Cloudflare, for
    audit entries and login rate limits (attributed), and the peers whose forwarding headers
    were not believed, as seen by the server process answering.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        GetClientIpDiagnosticsResponse200
    """

    return sync_detailed(
        client=client,
    ).parsed


async def asyncio_detailed(
    *,
    client: Union[AuthenticatedClient, Client],
) -> Response[GetClientIpDiagnosticsResponse200]:
    """what the server believes about the caller's client IP and the proxies it has seen

     Superadmin only. How the server resolves the client address of this very request, which
    proxies it trusts for token IP allowlists (enforced) and, when it differs by Cloudflare, for
    audit entries and login rate limits (attributed), and the peers whose forwarding headers
    were not believed, as seen by the server process answering.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[GetClientIpDiagnosticsResponse200]
    """

    kwargs = _get_kwargs()

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: Union[AuthenticatedClient, Client],
) -> Optional[GetClientIpDiagnosticsResponse200]:
    """what the server believes about the caller's client IP and the proxies it has seen

     Superadmin only. How the server resolves the client address of this very request, which
    proxies it trusts for token IP allowlists (enforced) and, when it differs by Cloudflare, for
    audit entries and login rate limits (attributed), and the peers whose forwarding headers
    were not believed, as seen by the server process answering.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        GetClientIpDiagnosticsResponse200
    """

    return (
        await asyncio_detailed(
            client=client,
        )
    ).parsed
