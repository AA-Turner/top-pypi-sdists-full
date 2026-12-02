from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.seo_lookup_pack_request import SeoLookupPackRequest
from ...models.seo_lookup_quota import SeoLookupQuota
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    body: SeoLookupPackRequest,
    idempotency_key: str | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}
    if not isinstance(idempotency_key, Unset):
        headers["Idempotency-Key"] = str(idempotency_key)

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/seo/quota/top-up",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | SeoLookupQuota | None:
    if response.status_code == 201:
        response_201 = SeoLookupQuota.from_dict(response.json())

        return response_201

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
) -> Response[Error | SeoLookupQuota]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: SeoLookupPackRequest,
    idempotency_key: str | Unset = UNSET,
) -> Response[Error | SeoLookupQuota]:
    """Buy extra domain lookups.

     Buys a pack of additional lookups, paid from the account credit balance. Purchased lookups do not
    expire and are spent only once the daily plan allowance is used up.

    Idempotent on the `Idempotency-Key` header: repeating a request with the same key returns the same
    purchase rather than buying a second pack.

    `422` when the pack size is not sold or the credit balance does not cover it — in which case nothing
    is charged at all.

    The pack is bought for the organisation the caller selects (`X-Zinn-Org`, `?org_id=` or body
    `org_id`), which must be one they can act in (`403` otherwise). A caller in more than one
    organisation who selects none gets `422` and nothing is bought: the credit spent is never guessed.

    Args:
        idempotency_key (str | Unset):
        body (SeoLookupPackRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SeoLookupQuota]
    """

    kwargs = _get_kwargs(
        body=body,
        idempotency_key=idempotency_key,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    body: SeoLookupPackRequest,
    idempotency_key: str | Unset = UNSET,
) -> Error | SeoLookupQuota | None:
    """Buy extra domain lookups.

     Buys a pack of additional lookups, paid from the account credit balance. Purchased lookups do not
    expire and are spent only once the daily plan allowance is used up.

    Idempotent on the `Idempotency-Key` header: repeating a request with the same key returns the same
    purchase rather than buying a second pack.

    `422` when the pack size is not sold or the credit balance does not cover it — in which case nothing
    is charged at all.

    The pack is bought for the organisation the caller selects (`X-Zinn-Org`, `?org_id=` or body
    `org_id`), which must be one they can act in (`403` otherwise). A caller in more than one
    organisation who selects none gets `422` and nothing is bought: the credit spent is never guessed.

    Args:
        idempotency_key (str | Unset):
        body (SeoLookupPackRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SeoLookupQuota
    """

    return sync_detailed(
        client=client,
        body=body,
        idempotency_key=idempotency_key,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: SeoLookupPackRequest,
    idempotency_key: str | Unset = UNSET,
) -> Response[Error | SeoLookupQuota]:
    """Buy extra domain lookups.

     Buys a pack of additional lookups, paid from the account credit balance. Purchased lookups do not
    expire and are spent only once the daily plan allowance is used up.

    Idempotent on the `Idempotency-Key` header: repeating a request with the same key returns the same
    purchase rather than buying a second pack.

    `422` when the pack size is not sold or the credit balance does not cover it — in which case nothing
    is charged at all.

    The pack is bought for the organisation the caller selects (`X-Zinn-Org`, `?org_id=` or body
    `org_id`), which must be one they can act in (`403` otherwise). A caller in more than one
    organisation who selects none gets `422` and nothing is bought: the credit spent is never guessed.

    Args:
        idempotency_key (str | Unset):
        body (SeoLookupPackRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SeoLookupQuota]
    """

    kwargs = _get_kwargs(
        body=body,
        idempotency_key=idempotency_key,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: SeoLookupPackRequest,
    idempotency_key: str | Unset = UNSET,
) -> Error | SeoLookupQuota | None:
    """Buy extra domain lookups.

     Buys a pack of additional lookups, paid from the account credit balance. Purchased lookups do not
    expire and are spent only once the daily plan allowance is used up.

    Idempotent on the `Idempotency-Key` header: repeating a request with the same key returns the same
    purchase rather than buying a second pack.

    `422` when the pack size is not sold or the credit balance does not cover it — in which case nothing
    is charged at all.

    The pack is bought for the organisation the caller selects (`X-Zinn-Org`, `?org_id=` or body
    `org_id`), which must be one they can act in (`403` otherwise). A caller in more than one
    organisation who selects none gets `422` and nothing is bought: the credit spent is never guessed.

    Args:
        idempotency_key (str | Unset):
        body (SeoLookupPackRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SeoLookupQuota
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
            idempotency_key=idempotency_key,
        )
    ).parsed
