from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.account_boost_state import AccountBoostState
from ...models.error import Error
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    org_id: UUID | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    json_org_id: str | Unset = UNSET
    if not isinstance(org_id, Unset):
        json_org_id = str(org_id)
    params["org_id"] = json_org_id

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/account-boost",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> AccountBoostState | Error | None:
    if response.status_code == 200:
        response_200 = AccountBoostState.from_dict(response.json())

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

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[AccountBoostState | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> Response[AccountBoostState | Error]:
    """The account's Account Performance Boost — level, price, and which sites have it.

     The PBN boost's model for every OTHER hosting line we run on our own fleet (Q308, `docs/866` §3c):
    one level for the whole account, 1.5x, 2x or 3x every counted site's CPU and memory (capped at the
    most one server gives a site), including sites added later. Priced per site per month by the site's
    class — `standard` (WordPress, PHP, a PHP application) or `heavy` (WooCommerce, Node, Python, Ruby,
    .NET, Nextcloud, headless CMS, and every site on app, LMS, AI and developer hosting) — derived from
    measured box economics, with a monthly minimum, in the org's billing currency (`default_currency`,
    CHK-D r13; `X-Zinn-Currency` only when no org resolves), re-priced only at renewal. Static sites are
    not counted. `on_sale` is false until the owner approves the prices; the card then shows the figures
    without a buy button. The organization is `org_id` or `X-Zinn-Org`. Requires `billing.view`.

    Args:
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AccountBoostState | Error]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> AccountBoostState | Error | None:
    """The account's Account Performance Boost — level, price, and which sites have it.

     The PBN boost's model for every OTHER hosting line we run on our own fleet (Q308, `docs/866` §3c):
    one level for the whole account, 1.5x, 2x or 3x every counted site's CPU and memory (capped at the
    most one server gives a site), including sites added later. Priced per site per month by the site's
    class — `standard` (WordPress, PHP, a PHP application) or `heavy` (WooCommerce, Node, Python, Ruby,
    .NET, Nextcloud, headless CMS, and every site on app, LMS, AI and developer hosting) — derived from
    measured box economics, with a monthly minimum, in the org's billing currency (`default_currency`,
    CHK-D r13; `X-Zinn-Currency` only when no org resolves), re-priced only at renewal. Static sites are
    not counted. `on_sale` is false until the owner approves the prices; the card then shows the figures
    without a buy button. The organization is `org_id` or `X-Zinn-Org`. Requires `billing.view`.

    Args:
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AccountBoostState | Error
    """

    return sync_detailed(
        client=client,
        org_id=org_id,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> Response[AccountBoostState | Error]:
    """The account's Account Performance Boost — level, price, and which sites have it.

     The PBN boost's model for every OTHER hosting line we run on our own fleet (Q308, `docs/866` §3c):
    one level for the whole account, 1.5x, 2x or 3x every counted site's CPU and memory (capped at the
    most one server gives a site), including sites added later. Priced per site per month by the site's
    class — `standard` (WordPress, PHP, a PHP application) or `heavy` (WooCommerce, Node, Python, Ruby,
    .NET, Nextcloud, headless CMS, and every site on app, LMS, AI and developer hosting) — derived from
    measured box economics, with a monthly minimum, in the org's billing currency (`default_currency`,
    CHK-D r13; `X-Zinn-Currency` only when no org resolves), re-priced only at renewal. Static sites are
    not counted. `on_sale` is false until the owner approves the prices; the card then shows the figures
    without a buy button. The organization is `org_id` or `X-Zinn-Org`. Requires `billing.view`.

    Args:
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AccountBoostState | Error]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> AccountBoostState | Error | None:
    """The account's Account Performance Boost — level, price, and which sites have it.

     The PBN boost's model for every OTHER hosting line we run on our own fleet (Q308, `docs/866` §3c):
    one level for the whole account, 1.5x, 2x or 3x every counted site's CPU and memory (capped at the
    most one server gives a site), including sites added later. Priced per site per month by the site's
    class — `standard` (WordPress, PHP, a PHP application) or `heavy` (WooCommerce, Node, Python, Ruby,
    .NET, Nextcloud, headless CMS, and every site on app, LMS, AI and developer hosting) — derived from
    measured box economics, with a monthly minimum, in the org's billing currency (`default_currency`,
    CHK-D r13; `X-Zinn-Currency` only when no org resolves), re-priced only at renewal. Static sites are
    not counted. `on_sale` is false until the owner approves the prices; the card then shows the figures
    without a buy button. The organization is `org_id` or `X-Zinn-Org`. Requires `billing.view`.

    Args:
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AccountBoostState | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            org_id=org_id,
        )
    ).parsed
