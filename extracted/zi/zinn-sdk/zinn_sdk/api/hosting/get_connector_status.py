from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.get_connector_status_response_200 import GetConnectorStatusResponse200
from ...types import Response


def _get_kwargs() -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/connector/status",
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | GetConnectorStatusResponse200 | None:
    if response.status_code == 200:
        response_200 = GetConnectorStatusResponse200.from_dict(response.json())

        return response_200

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | GetConnectorStatusResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | GetConnectorStatusResponse200]:
    """Is this site's connector credential still live? — called by the Zinn® WordPress plugin.

     **Unauthenticated by session, authorised by the per-site bearer token** minted when the customer
    connected. The caller is PHP on a server we have never seen.

    ⛔ Unlike `/v1/connector/backup/claim`, this endpoint DOES distinguish a good token from a bad one,
    and that is not a regression of that decision — it is a different question. It says nothing about a
    site: it says whether **the token the caller already holds** is live, which is exactly what the
    legitimate holder needs and is worth nothing to anybody else. Learning one bit about somebody else's
    site would require possessing their token first.

    ⛔ A refused account and an outage are different answers with different remedies, so a refusal
    carries `refused: true` and a `reason` written for the site owner (CLAUDE.md §2.57). The plugin
    shows the reason and links to billing; it never reports a suspension as an outage or an outage as a
    suspension.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | GetConnectorStatusResponse200]
    """

    kwargs = _get_kwargs()

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
) -> Error | GetConnectorStatusResponse200 | None:
    """Is this site's connector credential still live? — called by the Zinn® WordPress plugin.

     **Unauthenticated by session, authorised by the per-site bearer token** minted when the customer
    connected. The caller is PHP on a server we have never seen.

    ⛔ Unlike `/v1/connector/backup/claim`, this endpoint DOES distinguish a good token from a bad one,
    and that is not a regression of that decision — it is a different question. It says nothing about a
    site: it says whether **the token the caller already holds** is live, which is exactly what the
    legitimate holder needs and is worth nothing to anybody else. Learning one bit about somebody else's
    site would require possessing their token first.

    ⛔ A refused account and an outage are different answers with different remedies, so a refusal
    carries `refused: true` and a `reason` written for the site owner (CLAUDE.md §2.57). The plugin
    shows the reason and links to billing; it never reports a suspension as an outage or an outage as a
    suspension.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | GetConnectorStatusResponse200
    """

    return sync_detailed(
        client=client,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | GetConnectorStatusResponse200]:
    """Is this site's connector credential still live? — called by the Zinn® WordPress plugin.

     **Unauthenticated by session, authorised by the per-site bearer token** minted when the customer
    connected. The caller is PHP on a server we have never seen.

    ⛔ Unlike `/v1/connector/backup/claim`, this endpoint DOES distinguish a good token from a bad one,
    and that is not a regression of that decision — it is a different question. It says nothing about a
    site: it says whether **the token the caller already holds** is live, which is exactly what the
    legitimate holder needs and is worth nothing to anybody else. Learning one bit about somebody else's
    site would require possessing their token first.

    ⛔ A refused account and an outage are different answers with different remedies, so a refusal
    carries `refused: true` and a `reason` written for the site owner (CLAUDE.md §2.57). The plugin
    shows the reason and links to billing; it never reports a suspension as an outage or an outage as a
    suspension.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | GetConnectorStatusResponse200]
    """

    kwargs = _get_kwargs()

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
) -> Error | GetConnectorStatusResponse200 | None:
    """Is this site's connector credential still live? — called by the Zinn® WordPress plugin.

     **Unauthenticated by session, authorised by the per-site bearer token** minted when the customer
    connected. The caller is PHP on a server we have never seen.

    ⛔ Unlike `/v1/connector/backup/claim`, this endpoint DOES distinguish a good token from a bad one,
    and that is not a regression of that decision — it is a different question. It says nothing about a
    site: it says whether **the token the caller already holds** is live, which is exactly what the
    legitimate holder needs and is worth nothing to anybody else. Learning one bit about somebody else's
    site would require possessing their token first.

    ⛔ A refused account and an outage are different answers with different remedies, so a refusal
    carries `refused: true` and a `reason` written for the site owner (CLAUDE.md §2.57). The plugin
    shows the reason and links to billing; it never reports a suspension as an outage or an outage as a
    suspension.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | GetConnectorStatusResponse200
    """

    return (
        await asyncio_detailed(
            client=client,
        )
    ).parsed
