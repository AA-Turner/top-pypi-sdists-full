from http import HTTPStatus
from typing import Any
from urllib.parse import quote

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.admin_ai_image_model_price import AdminAiImageModelPrice
from ...models.admin_ai_image_model_price_update import AdminAiImageModelPriceUpdate
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    model_id: str,
    *,
    body: AdminAiImageModelPriceUpdate,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "put",
        "url": "/v1/admin/ai/image-model-prices/{model_id}".format(
            model_id=quote(str(model_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> AdminAiImageModelPrice | Error | None:
    if response.status_code == 200:
        response_200 = AdminAiImageModelPrice.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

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


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[AdminAiImageModelPrice | Error]:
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
    body: AdminAiImageModelPriceUpdate,
) -> Response[AdminAiImageModelPrice | Error]:
    """Set one AI image model's price by hand (staff).

     Image models are priced **per image**, in USD micros — a different unit from the per-million-token
    figures on the same screen, which is why they are a separate route and a separate array rather than
    a mode on one endpoint. A handler that had to guess which unit it was handed is how a figure lands
    four orders of magnitude out.

    Until 2026-09-09 this had no counterpart at all: `ImageModel.price_usd_micros` had no write path
    anywhere — no endpoint, no screen, no command — while the catalogue module stated in its own header
    that prices were "operator-maintained in the admin console". The console it named did not exist.

    The capture date is set to today by the server and cannot be supplied, and a price of zero is
    refused: a model that costs nothing is a model we give away, which has happened once. Requires staff
    + `plans.edit`.

    Args:
        model_id (str):
        body (AdminAiImageModelPriceUpdate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminAiImageModelPrice | Error]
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
    body: AdminAiImageModelPriceUpdate,
) -> AdminAiImageModelPrice | Error | None:
    """Set one AI image model's price by hand (staff).

     Image models are priced **per image**, in USD micros — a different unit from the per-million-token
    figures on the same screen, which is why they are a separate route and a separate array rather than
    a mode on one endpoint. A handler that had to guess which unit it was handed is how a figure lands
    four orders of magnitude out.

    Until 2026-09-09 this had no counterpart at all: `ImageModel.price_usd_micros` had no write path
    anywhere — no endpoint, no screen, no command — while the catalogue module stated in its own header
    that prices were "operator-maintained in the admin console". The console it named did not exist.

    The capture date is set to today by the server and cannot be supplied, and a price of zero is
    refused: a model that costs nothing is a model we give away, which has happened once. Requires staff
    + `plans.edit`.

    Args:
        model_id (str):
        body (AdminAiImageModelPriceUpdate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminAiImageModelPrice | Error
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
    body: AdminAiImageModelPriceUpdate,
) -> Response[AdminAiImageModelPrice | Error]:
    """Set one AI image model's price by hand (staff).

     Image models are priced **per image**, in USD micros — a different unit from the per-million-token
    figures on the same screen, which is why they are a separate route and a separate array rather than
    a mode on one endpoint. A handler that had to guess which unit it was handed is how a figure lands
    four orders of magnitude out.

    Until 2026-09-09 this had no counterpart at all: `ImageModel.price_usd_micros` had no write path
    anywhere — no endpoint, no screen, no command — while the catalogue module stated in its own header
    that prices were "operator-maintained in the admin console". The console it named did not exist.

    The capture date is set to today by the server and cannot be supplied, and a price of zero is
    refused: a model that costs nothing is a model we give away, which has happened once. Requires staff
    + `plans.edit`.

    Args:
        model_id (str):
        body (AdminAiImageModelPriceUpdate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminAiImageModelPrice | Error]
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
    body: AdminAiImageModelPriceUpdate,
) -> AdminAiImageModelPrice | Error | None:
    """Set one AI image model's price by hand (staff).

     Image models are priced **per image**, in USD micros — a different unit from the per-million-token
    figures on the same screen, which is why they are a separate route and a separate array rather than
    a mode on one endpoint. A handler that had to guess which unit it was handed is how a figure lands
    four orders of magnitude out.

    Until 2026-09-09 this had no counterpart at all: `ImageModel.price_usd_micros` had no write path
    anywhere — no endpoint, no screen, no command — while the catalogue module stated in its own header
    that prices were "operator-maintained in the admin console". The console it named did not exist.

    The capture date is set to today by the server and cannot be supplied, and a price of zero is
    refused: a model that costs nothing is a model we give away, which has happened once. Requires staff
    + `plans.edit`.

    Args:
        model_id (str):
        body (AdminAiImageModelPriceUpdate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminAiImageModelPrice | Error
    """

    return (
        await asyncio_detailed(
            model_id=model_id,
            client=client,
            body=body,
        )
    ).parsed
