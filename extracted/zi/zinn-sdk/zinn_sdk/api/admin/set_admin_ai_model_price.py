from http import HTTPStatus
from typing import Any
from urllib.parse import quote

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.admin_ai_model_price import AdminAiModelPrice
from ...models.admin_ai_model_price_update import AdminAiModelPriceUpdate
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    model_id: str,
    *,
    body: AdminAiModelPriceUpdate,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "put",
        "url": "/v1/admin/ai/model-prices/{model_id}".format(
            model_id=quote(str(model_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> AdminAiModelPrice | Error | None:
    if response.status_code == 200:
        response_200 = AdminAiModelPrice.from_dict(response.json())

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

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[AdminAiModelPrice | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    model_id: str,
    *,
    client: AuthenticatedClient | Client,
    body: AdminAiModelPriceUpdate,
) -> Response[AdminAiModelPrice | Error]:
    """Set one AI model's price by hand (staff).

     Writes an **operator** row, which outranks every automated source and is never overwritten by the
    nightly refresh — a human who has read our invoice holds better evidence than a third-party
    aggregator, and an edit the next pass silently reverted would be worse than no edit at all.

    The capture date is set to today by the server and cannot be supplied: it answers *"when was this
    last checked against reality"*, and a client-chosen date could make a stale figure look fresh.
    Setting a price also clears any recorded vendor disagreement — the human has now seen the vendor's
    figure and answered it. Requires staff + `plans.edit`.

    Args:
        model_id (str):
        body (AdminAiModelPriceUpdate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminAiModelPrice | Error]
    """

    kwargs = _get_kwargs(
        model_id=model_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    model_id: str,
    *,
    client: AuthenticatedClient | Client,
    body: AdminAiModelPriceUpdate,
) -> AdminAiModelPrice | Error | None:
    """Set one AI model's price by hand (staff).

     Writes an **operator** row, which outranks every automated source and is never overwritten by the
    nightly refresh — a human who has read our invoice holds better evidence than a third-party
    aggregator, and an edit the next pass silently reverted would be worse than no edit at all.

    The capture date is set to today by the server and cannot be supplied: it answers *"when was this
    last checked against reality"*, and a client-chosen date could make a stale figure look fresh.
    Setting a price also clears any recorded vendor disagreement — the human has now seen the vendor's
    figure and answered it. Requires staff + `plans.edit`.

    Args:
        model_id (str):
        body (AdminAiModelPriceUpdate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminAiModelPrice | Error
    """

    return sync_detailed(
        model_id=model_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    model_id: str,
    *,
    client: AuthenticatedClient | Client,
    body: AdminAiModelPriceUpdate,
) -> Response[AdminAiModelPrice | Error]:
    """Set one AI model's price by hand (staff).

     Writes an **operator** row, which outranks every automated source and is never overwritten by the
    nightly refresh — a human who has read our invoice holds better evidence than a third-party
    aggregator, and an edit the next pass silently reverted would be worse than no edit at all.

    The capture date is set to today by the server and cannot be supplied: it answers *"when was this
    last checked against reality"*, and a client-chosen date could make a stale figure look fresh.
    Setting a price also clears any recorded vendor disagreement — the human has now seen the vendor's
    figure and answered it. Requires staff + `plans.edit`.

    Args:
        model_id (str):
        body (AdminAiModelPriceUpdate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminAiModelPrice | Error]
    """

    kwargs = _get_kwargs(
        model_id=model_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    model_id: str,
    *,
    client: AuthenticatedClient | Client,
    body: AdminAiModelPriceUpdate,
) -> AdminAiModelPrice | Error | None:
    """Set one AI model's price by hand (staff).

     Writes an **operator** row, which outranks every automated source and is never overwritten by the
    nightly refresh — a human who has read our invoice holds better evidence than a third-party
    aggregator, and an edit the next pass silently reverted would be worse than no edit at all.

    The capture date is set to today by the server and cannot be supplied: it answers *"when was this
    last checked against reality"*, and a client-chosen date could make a stale figure look fresh.
    Setting a price also clears any recorded vendor disagreement — the human has now seen the vendor's
    figure and answered it. Requires staff + `plans.edit`.

    Args:
        model_id (str):
        body (AdminAiModelPriceUpdate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminAiModelPrice | Error
    """

    return (
        await asyncio_detailed(
            model_id=model_id,
            client=client,
            body=body,
        )
    ).parsed
