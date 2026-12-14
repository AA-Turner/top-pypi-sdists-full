from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.prove_my_email_confirm_link_body import ProveMyEmailConfirmLinkBody
from ...models.prove_my_email_confirm_link_response_200 import ProveMyEmailConfirmLinkResponse200
from ...types import Response


def _get_kwargs(
    *,
    body: ProveMyEmailConfirmLinkBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/me/email/confirm-proof",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | ProveMyEmailConfirmLinkResponse200 | None:
    if response.status_code == 200:
        response_200 = ProveMyEmailConfirmLinkResponse200.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 422:
        response_422 = Error.from_dict(response.json())

        return response_422

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | ProveMyEmailConfirmLinkResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: ProveMyEmailConfirmLinkBody,
) -> Response[Error | ProveMyEmailConfirmLinkResponse200]:
    """Hand back the proof the mailed confirm link carried, so the confirm counts.

     ONBOARDFIX (a). A mailed confirm link returns to the app with `cv`, an HMAC only the engine can make
    over this person, the pay step's sign-in marker, the address it was mailed to and an expiry. The app
    strips it from the address bar before anything else loads and posts it here once signed in. A match
    records the address as verified and puts the identity provider back to verified if the pay step's
    sign-in had reset it; it is single-use (the marker it is bound to is cleared). Anything else changes
    nothing. Always answers whether the address is now verified.

    Args:
        body (ProveMyEmailConfirmLinkBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ProveMyEmailConfirmLinkResponse200]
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
    client: AuthenticatedClient | Client,
    body: ProveMyEmailConfirmLinkBody,
) -> Error | ProveMyEmailConfirmLinkResponse200 | None:
    """Hand back the proof the mailed confirm link carried, so the confirm counts.

     ONBOARDFIX (a). A mailed confirm link returns to the app with `cv`, an HMAC only the engine can make
    over this person, the pay step's sign-in marker, the address it was mailed to and an expiry. The app
    strips it from the address bar before anything else loads and posts it here once signed in. A match
    records the address as verified and puts the identity provider back to verified if the pay step's
    sign-in had reset it; it is single-use (the marker it is bound to is cleared). Anything else changes
    nothing. Always answers whether the address is now verified.

    Args:
        body (ProveMyEmailConfirmLinkBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ProveMyEmailConfirmLinkResponse200
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: ProveMyEmailConfirmLinkBody,
) -> Response[Error | ProveMyEmailConfirmLinkResponse200]:
    """Hand back the proof the mailed confirm link carried, so the confirm counts.

     ONBOARDFIX (a). A mailed confirm link returns to the app with `cv`, an HMAC only the engine can make
    over this person, the pay step's sign-in marker, the address it was mailed to and an expiry. The app
    strips it from the address bar before anything else loads and posts it here once signed in. A match
    records the address as verified and puts the identity provider back to verified if the pay step's
    sign-in had reset it; it is single-use (the marker it is bound to is cleared). Anything else changes
    nothing. Always answers whether the address is now verified.

    Args:
        body (ProveMyEmailConfirmLinkBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ProveMyEmailConfirmLinkResponse200]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: ProveMyEmailConfirmLinkBody,
) -> Error | ProveMyEmailConfirmLinkResponse200 | None:
    """Hand back the proof the mailed confirm link carried, so the confirm counts.

     ONBOARDFIX (a). A mailed confirm link returns to the app with `cv`, an HMAC only the engine can make
    over this person, the pay step's sign-in marker, the address it was mailed to and an expiry. The app
    strips it from the address bar before anything else loads and posts it here once signed in. A match
    records the address as verified and puts the identity provider back to verified if the pay step's
    sign-in had reset it; it is single-use (the marker it is bound to is cleared). Anything else changes
    nothing. Always answers whether the address is now verified.

    Args:
        body (ProveMyEmailConfirmLinkBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ProveMyEmailConfirmLinkResponse200
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
