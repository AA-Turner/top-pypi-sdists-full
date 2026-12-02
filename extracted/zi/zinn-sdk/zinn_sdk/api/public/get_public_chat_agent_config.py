from http import HTTPStatus
from typing import Any
from urllib.parse import quote

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.public_chat_agent_config import PublicChatAgentConfig
from ...types import UNSET, Response, Unset


def _get_kwargs(
    public_key: str,
    *,
    locale: str | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["locale"] = locale

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/public/chat-agents/{public_key}/config".format(
            public_key=quote(str(public_key), safe=""),
        ),
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | PublicChatAgentConfig | None:
    if response.status_code == 200:
        response_200 = PublicChatAgentConfig.from_dict(response.json())

        return response_200

    if response.status_code == 404:
        response_404 = Error.from_dict(response.json())

        return response_404

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | PublicChatAgentConfig]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    public_key: str,
    *,
    client: AuthenticatedClient | Client,
    locale: str | Unset = UNSET,
) -> Response[Error | PublicChatAgentConfig]:
    """What the widget on a customer's website needs in order to draw itself.

     Unauthenticated by necessity: a visitor on a customer's website has no account, and that is the
    product.

    Everything returned is already visible to whoever is reading that page — a name, a greeting and a
    colour. There is no secret here, no organisation id and no site id.

    ⛔ Answers **404 both** when the key is unknown and when the calling `Origin` is not one the customer
    authorised. One answer for two causes, deliberately: a distinguishable refusal would tell a stranger
    that a key is real and merely mis-embedded, which is an enumeration oracle over every customer who
    owns this product.

    ⭐ Fetched on every page view, so it is browser-cacheable (`Cache-Control: private, max-age=60,
    stale-while-revalidate=300`, `Vary: Origin`; never a shared cache) and is rate-limited in its own
    per-address bucket, apart from the visitor's messages.

    Args:
        public_key (str):
        locale (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PublicChatAgentConfig]
    """

    kwargs = _get_kwargs(
        public_key=public_key,
        locale=locale,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    public_key: str,
    *,
    client: AuthenticatedClient | Client,
    locale: str | Unset = UNSET,
) -> Error | PublicChatAgentConfig | None:
    """What the widget on a customer's website needs in order to draw itself.

     Unauthenticated by necessity: a visitor on a customer's website has no account, and that is the
    product.

    Everything returned is already visible to whoever is reading that page — a name, a greeting and a
    colour. There is no secret here, no organisation id and no site id.

    ⛔ Answers **404 both** when the key is unknown and when the calling `Origin` is not one the customer
    authorised. One answer for two causes, deliberately: a distinguishable refusal would tell a stranger
    that a key is real and merely mis-embedded, which is an enumeration oracle over every customer who
    owns this product.

    ⭐ Fetched on every page view, so it is browser-cacheable (`Cache-Control: private, max-age=60,
    stale-while-revalidate=300`, `Vary: Origin`; never a shared cache) and is rate-limited in its own
    per-address bucket, apart from the visitor's messages.

    Args:
        public_key (str):
        locale (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PublicChatAgentConfig
    """

    return sync_detailed(
        public_key=public_key,
        client=client,
        locale=locale,
    ).parsed


async def asyncio_detailed(
    public_key: str,
    *,
    client: AuthenticatedClient | Client,
    locale: str | Unset = UNSET,
) -> Response[Error | PublicChatAgentConfig]:
    """What the widget on a customer's website needs in order to draw itself.

     Unauthenticated by necessity: a visitor on a customer's website has no account, and that is the
    product.

    Everything returned is already visible to whoever is reading that page — a name, a greeting and a
    colour. There is no secret here, no organisation id and no site id.

    ⛔ Answers **404 both** when the key is unknown and when the calling `Origin` is not one the customer
    authorised. One answer for two causes, deliberately: a distinguishable refusal would tell a stranger
    that a key is real and merely mis-embedded, which is an enumeration oracle over every customer who
    owns this product.

    ⭐ Fetched on every page view, so it is browser-cacheable (`Cache-Control: private, max-age=60,
    stale-while-revalidate=300`, `Vary: Origin`; never a shared cache) and is rate-limited in its own
    per-address bucket, apart from the visitor's messages.

    Args:
        public_key (str):
        locale (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PublicChatAgentConfig]
    """

    kwargs = _get_kwargs(
        public_key=public_key,
        locale=locale,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    public_key: str,
    *,
    client: AuthenticatedClient | Client,
    locale: str | Unset = UNSET,
) -> Error | PublicChatAgentConfig | None:
    """What the widget on a customer's website needs in order to draw itself.

     Unauthenticated by necessity: a visitor on a customer's website has no account, and that is the
    product.

    Everything returned is already visible to whoever is reading that page — a name, a greeting and a
    colour. There is no secret here, no organisation id and no site id.

    ⛔ Answers **404 both** when the key is unknown and when the calling `Origin` is not one the customer
    authorised. One answer for two causes, deliberately: a distinguishable refusal would tell a stranger
    that a key is real and merely mis-embedded, which is an enumeration oracle over every customer who
    owns this product.

    ⭐ Fetched on every page view, so it is browser-cacheable (`Cache-Control: private, max-age=60,
    stale-while-revalidate=300`, `Vary: Origin`; never a shared cache) and is rate-limited in its own
    per-address bucket, apart from the visitor's messages.

    Args:
        public_key (str):
        locale (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PublicChatAgentConfig
    """

    return (
        await asyncio_detailed(
            public_key=public_key,
            client=client,
            locale=locale,
        )
    ).parsed
