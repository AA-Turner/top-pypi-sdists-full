from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.public_cart import PublicCart
from ...models.public_cart_item_update import PublicCartItemUpdate
from ...types import UNSET, Response, Unset


def _get_kwargs(
    token: str,
    item_id: UUID,
    *,
    body: PublicCartItemUpdate,
    locale: str | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    params: dict[str, Any] = {}

    params["locale"] = locale

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "patch",
        "url": "/v1/public/cart/{token}/items/{item_id}".format(
            token=quote(str(token), safe=""),
            item_id=quote(str(item_id), safe=""),
        ),
        "params": params,
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | PublicCart | None:
    if response.status_code == 200:
        response_200 = PublicCart.from_dict(response.json())

        return response_200

    if response.status_code == 404:
        response_404 = Error.from_dict(response.json())

        return response_404

    if response.status_code == 422:
        response_422 = Error.from_dict(response.json())

        return response_422

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[Error | PublicCart]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    token: str,
    item_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: PublicCartItemUpdate,
    locale: str | Unset = UNSET,
) -> Response[Error | PublicCart]:
    """Change a line in an anonymous cart — a plan's data centre, a domain's term or a marketplace brief.

     ⚖️ s1014 R37 (owner, 2026-10-18): the data centre is chosen on the buy button AND on the checkout
    page. `region` is a public city slug (or a placement code), checked against the plan's OWN product
    line exactly as `addPublicCartPlan` checks it; `""` clears the choice ("choose for me"). Returns the
    updated cart. A line that is not a hosting plan, or an item id from another cart, is `404`; a city
    that line cannot use today is `422` and the stored choice is left as it was. P5-140 (g):
    `requirements` answers a `marketplace_package` line's brief BEFORE payment, validated against the
    package's questions (`422` naming the question in `details[].field`); checkout (`publicCheckout`)
    refuses while a required answer is missing.

    Args:
        token (str):
        item_id (UUID):
        locale (str | Unset):
        body (PublicCartItemUpdate): Exactly one of `region` (a hosting plan line), `years` (a
            domain line) or `requirements` (a marketplace line's brief).

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PublicCart]
    """

    kwargs = _get_kwargs(
        token=token,
        item_id=item_id,
        body=body,
        locale=locale,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    token: str,
    item_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: PublicCartItemUpdate,
    locale: str | Unset = UNSET,
) -> Error | PublicCart | None:
    """Change a line in an anonymous cart — a plan's data centre, a domain's term or a marketplace brief.

     ⚖️ s1014 R37 (owner, 2026-10-18): the data centre is chosen on the buy button AND on the checkout
    page. `region` is a public city slug (or a placement code), checked against the plan's OWN product
    line exactly as `addPublicCartPlan` checks it; `""` clears the choice ("choose for me"). Returns the
    updated cart. A line that is not a hosting plan, or an item id from another cart, is `404`; a city
    that line cannot use today is `422` and the stored choice is left as it was. P5-140 (g):
    `requirements` answers a `marketplace_package` line's brief BEFORE payment, validated against the
    package's questions (`422` naming the question in `details[].field`); checkout (`publicCheckout`)
    refuses while a required answer is missing.

    Args:
        token (str):
        item_id (UUID):
        locale (str | Unset):
        body (PublicCartItemUpdate): Exactly one of `region` (a hosting plan line), `years` (a
            domain line) or `requirements` (a marketplace line's brief).

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PublicCart
    """

    return sync_detailed(
        token=token,
        item_id=item_id,
        client=client,
        body=body,
        locale=locale,
    ).parsed


async def asyncio_detailed(
    token: str,
    item_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: PublicCartItemUpdate,
    locale: str | Unset = UNSET,
) -> Response[Error | PublicCart]:
    """Change a line in an anonymous cart — a plan's data centre, a domain's term or a marketplace brief.

     ⚖️ s1014 R37 (owner, 2026-10-18): the data centre is chosen on the buy button AND on the checkout
    page. `region` is a public city slug (or a placement code), checked against the plan's OWN product
    line exactly as `addPublicCartPlan` checks it; `""` clears the choice ("choose for me"). Returns the
    updated cart. A line that is not a hosting plan, or an item id from another cart, is `404`; a city
    that line cannot use today is `422` and the stored choice is left as it was. P5-140 (g):
    `requirements` answers a `marketplace_package` line's brief BEFORE payment, validated against the
    package's questions (`422` naming the question in `details[].field`); checkout (`publicCheckout`)
    refuses while a required answer is missing.

    Args:
        token (str):
        item_id (UUID):
        locale (str | Unset):
        body (PublicCartItemUpdate): Exactly one of `region` (a hosting plan line), `years` (a
            domain line) or `requirements` (a marketplace line's brief).

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PublicCart]
    """

    kwargs = _get_kwargs(
        token=token,
        item_id=item_id,
        body=body,
        locale=locale,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    token: str,
    item_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: PublicCartItemUpdate,
    locale: str | Unset = UNSET,
) -> Error | PublicCart | None:
    """Change a line in an anonymous cart — a plan's data centre, a domain's term or a marketplace brief.

     ⚖️ s1014 R37 (owner, 2026-10-18): the data centre is chosen on the buy button AND on the checkout
    page. `region` is a public city slug (or a placement code), checked against the plan's OWN product
    line exactly as `addPublicCartPlan` checks it; `""` clears the choice ("choose for me"). Returns the
    updated cart. A line that is not a hosting plan, or an item id from another cart, is `404`; a city
    that line cannot use today is `422` and the stored choice is left as it was. P5-140 (g):
    `requirements` answers a `marketplace_package` line's brief BEFORE payment, validated against the
    package's questions (`422` naming the question in `details[].field`); checkout (`publicCheckout`)
    refuses while a required answer is missing.

    Args:
        token (str):
        item_id (UUID):
        locale (str | Unset):
        body (PublicCartItemUpdate): Exactly one of `region` (a hosting plan line), `years` (a
            domain line) or `requirements` (a marketplace line's brief).

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PublicCart
    """

    return (
        await asyncio_detailed(
            token=token,
            item_id=item_id,
            client=client,
            body=body,
            locale=locale,
        )
    ).parsed
