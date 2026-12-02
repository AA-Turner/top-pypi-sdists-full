from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.retranslate_result import RetranslateResult
from ...models.translation_failure_filter import TranslationFailureFilter
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    body: TranslationFailureFilter | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/admin/i18n/failures/retry",
    }

    if not isinstance(body, Unset):
        _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | RetranslateResult | None:
    if response.status_code == 202:
        response_202 = RetranslateResult.from_dict(response.json())

        return response_202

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

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | RetranslateResult]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: TranslationFailureFilter | Unset = UNSET,
) -> Response[Error | RetranslateResult]:
    """Re-queue failed translations (staff, audit-logged).

     Moves failed rows back into the work queue so the pipeline picks them up: `failed` becomes `stale`
    where a last-good translation still exists, and `missing` where none does. It does **not** call the
    provider itself — the consumer does the work asynchronously. Parked rows in the same filter
    (`parked: true`) are re-queued too, and every re-queued row starts with fresh failure counters and
    backoff (Q85).

    Takes the **same filters** as the list, on purpose: you retry exactly the set you just looked at.
    Retrying everything after fixing one cause would spend real budget on rows that will fail again for
    a different one.

    Returns how many rows were re-queued. Requires staff + `translations.retranslate`; audit-logged.

    Args:
        body (TranslationFailureFilter | Unset): Which failures to re-queue. Empty means all of
            them — deliberately allowed, and deliberately not the default any UI should offer first.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | RetranslateResult]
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
    body: TranslationFailureFilter | Unset = UNSET,
) -> Error | RetranslateResult | None:
    """Re-queue failed translations (staff, audit-logged).

     Moves failed rows back into the work queue so the pipeline picks them up: `failed` becomes `stale`
    where a last-good translation still exists, and `missing` where none does. It does **not** call the
    provider itself — the consumer does the work asynchronously. Parked rows in the same filter
    (`parked: true`) are re-queued too, and every re-queued row starts with fresh failure counters and
    backoff (Q85).

    Takes the **same filters** as the list, on purpose: you retry exactly the set you just looked at.
    Retrying everything after fixing one cause would spend real budget on rows that will fail again for
    a different one.

    Returns how many rows were re-queued. Requires staff + `translations.retranslate`; audit-logged.

    Args:
        body (TranslationFailureFilter | Unset): Which failures to re-queue. Empty means all of
            them — deliberately allowed, and deliberately not the default any UI should offer first.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | RetranslateResult
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: TranslationFailureFilter | Unset = UNSET,
) -> Response[Error | RetranslateResult]:
    """Re-queue failed translations (staff, audit-logged).

     Moves failed rows back into the work queue so the pipeline picks them up: `failed` becomes `stale`
    where a last-good translation still exists, and `missing` where none does. It does **not** call the
    provider itself — the consumer does the work asynchronously. Parked rows in the same filter
    (`parked: true`) are re-queued too, and every re-queued row starts with fresh failure counters and
    backoff (Q85).

    Takes the **same filters** as the list, on purpose: you retry exactly the set you just looked at.
    Retrying everything after fixing one cause would spend real budget on rows that will fail again for
    a different one.

    Returns how many rows were re-queued. Requires staff + `translations.retranslate`; audit-logged.

    Args:
        body (TranslationFailureFilter | Unset): Which failures to re-queue. Empty means all of
            them — deliberately allowed, and deliberately not the default any UI should offer first.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | RetranslateResult]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: TranslationFailureFilter | Unset = UNSET,
) -> Error | RetranslateResult | None:
    """Re-queue failed translations (staff, audit-logged).

     Moves failed rows back into the work queue so the pipeline picks them up: `failed` becomes `stale`
    where a last-good translation still exists, and `missing` where none does. It does **not** call the
    provider itself — the consumer does the work asynchronously. Parked rows in the same filter
    (`parked: true`) are re-queued too, and every re-queued row starts with fresh failure counters and
    backoff (Q85).

    Takes the **same filters** as the list, on purpose: you retry exactly the set you just looked at.
    Retrying everything after fixing one cause would spend real budget on rows that will fail again for
    a different one.

    Returns how many rows were re-queued. Requires staff + `translations.retranslate`; audit-logged.

    Args:
        body (TranslationFailureFilter | Unset): Which failures to re-queue. Empty means all of
            them — deliberately allowed, and deliberately not the default any UI should offer first.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | RetranslateResult
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
