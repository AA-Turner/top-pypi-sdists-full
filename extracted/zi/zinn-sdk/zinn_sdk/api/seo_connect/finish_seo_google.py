from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.finish_seo_google_body import FinishSeoGoogleBody
from ...models.finish_seo_google_response_200 import FinishSeoGoogleResponse200
from ...types import Response


def _get_kwargs(
    *,
    body: FinishSeoGoogleBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/seo-connection/google/finish",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | FinishSeoGoogleResponse200 | None:
    if response.status_code == 200:
        response_200 = FinishSeoGoogleResponse200.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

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
) -> Response[Error | FinishSeoGoogleResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient,
    body: FinishSeoGoogleBody,
) -> Response[Error | FinishSeoGoogleResponse200]:
    """The site finishes a Google connection it started with a `finish_hash`.

     Called by the site, for the person who pressed Connect there, with the `zseo_ticket` the browser
    brought back and the secret behind `finish_hash`. The ticket lives five minutes and works once, also
    when it is refused. It must belong to this connection. Only then is the grant stored in Vault.
    Audited (`seo_google.connected`). Needs `seo.run`.

    Args:
        body (FinishSeoGoogleBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | FinishSeoGoogleResponse200]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient,
    body: FinishSeoGoogleBody,
) -> Error | FinishSeoGoogleResponse200 | None:
    """The site finishes a Google connection it started with a `finish_hash`.

     Called by the site, for the person who pressed Connect there, with the `zseo_ticket` the browser
    brought back and the secret behind `finish_hash`. The ticket lives five minutes and works once, also
    when it is refused. It must belong to this connection. Only then is the grant stored in Vault.
    Audited (`seo_google.connected`). Needs `seo.run`.

    Args:
        body (FinishSeoGoogleBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | FinishSeoGoogleResponse200
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient,
    body: FinishSeoGoogleBody,
) -> Response[Error | FinishSeoGoogleResponse200]:
    """The site finishes a Google connection it started with a `finish_hash`.

     Called by the site, for the person who pressed Connect there, with the `zseo_ticket` the browser
    brought back and the secret behind `finish_hash`. The ticket lives five minutes and works once, also
    when it is refused. It must belong to this connection. Only then is the grant stored in Vault.
    Audited (`seo_google.connected`). Needs `seo.run`.

    Args:
        body (FinishSeoGoogleBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | FinishSeoGoogleResponse200]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient,
    body: FinishSeoGoogleBody,
) -> Error | FinishSeoGoogleResponse200 | None:
    """The site finishes a Google connection it started with a `finish_hash`.

     Called by the site, for the person who pressed Connect there, with the `zseo_ticket` the browser
    brought back and the secret behind `finish_hash`. The ticket lives five minutes and works once, also
    when it is refused. It must belong to this connection. Only then is the grant stored in Vault.
    Audited (`seo_google.connected`). Needs `seo.run`.

    Args:
        body (FinishSeoGoogleBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | FinishSeoGoogleResponse200
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
