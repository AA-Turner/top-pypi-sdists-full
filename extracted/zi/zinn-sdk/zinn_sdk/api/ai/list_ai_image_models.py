from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.ai_image_model_list import AiImageModelList
from ...models.error import Error
from ...models.list_ai_image_models_provider import ListAiImageModelsProvider
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    provider: ListAiImageModelsProvider | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    json_provider: str | Unset = UNSET
    if not isinstance(provider, Unset):
        json_provider = provider.value

    params["provider"] = json_provider

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/ai/images/models",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> AiImageModelList | Error | None:
    if response.status_code == 200:
        response_200 = AiImageModelList.from_dict(response.json())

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
) -> Response[AiImageModelList | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    provider: ListAiImageModelsProvider | Unset = UNSET,
) -> Response[AiImageModelList | Error]:
    """The image models a recipe may be pointed at.

     The catalogue, filtered to what is actually sellable. ⛔ `untested` rows are excluded: a model the
    nightly self-test has *discovered* from a provider's listing is real but unproven, and offering it
    would be selling on the strength of a vendor's web page. `legacy` rows **are** included — a customer
    who pinned one deliberately keeps working.

    ⭐ Model ids here are **rows, not constants**, refreshed nightly from each provider's own listing and
    proven by a real generation. That is not architecture for its own sake: on the day this shipped, two
    of the three models the owner named by nickname had already moved to different ids. `capabilities`
    says what each one will and will not honour, so the picker can warn **before** a choice is made
    rather than after a post goes out with the wrong-shaped picture. Requires `sites.view`.

    Args:
        provider (ListAiImageModelsProvider | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AiImageModelList | Error]
    """

    kwargs = _get_kwargs(
        provider=provider,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    provider: ListAiImageModelsProvider | Unset = UNSET,
) -> AiImageModelList | Error | None:
    """The image models a recipe may be pointed at.

     The catalogue, filtered to what is actually sellable. ⛔ `untested` rows are excluded: a model the
    nightly self-test has *discovered* from a provider's listing is real but unproven, and offering it
    would be selling on the strength of a vendor's web page. `legacy` rows **are** included — a customer
    who pinned one deliberately keeps working.

    ⭐ Model ids here are **rows, not constants**, refreshed nightly from each provider's own listing and
    proven by a real generation. That is not architecture for its own sake: on the day this shipped, two
    of the three models the owner named by nickname had already moved to different ids. `capabilities`
    says what each one will and will not honour, so the picker can warn **before** a choice is made
    rather than after a post goes out with the wrong-shaped picture. Requires `sites.view`.

    Args:
        provider (ListAiImageModelsProvider | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AiImageModelList | Error
    """

    return sync_detailed(
        client=client,
        provider=provider,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    provider: ListAiImageModelsProvider | Unset = UNSET,
) -> Response[AiImageModelList | Error]:
    """The image models a recipe may be pointed at.

     The catalogue, filtered to what is actually sellable. ⛔ `untested` rows are excluded: a model the
    nightly self-test has *discovered* from a provider's listing is real but unproven, and offering it
    would be selling on the strength of a vendor's web page. `legacy` rows **are** included — a customer
    who pinned one deliberately keeps working.

    ⭐ Model ids here are **rows, not constants**, refreshed nightly from each provider's own listing and
    proven by a real generation. That is not architecture for its own sake: on the day this shipped, two
    of the three models the owner named by nickname had already moved to different ids. `capabilities`
    says what each one will and will not honour, so the picker can warn **before** a choice is made
    rather than after a post goes out with the wrong-shaped picture. Requires `sites.view`.

    Args:
        provider (ListAiImageModelsProvider | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AiImageModelList | Error]
    """

    kwargs = _get_kwargs(
        provider=provider,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    provider: ListAiImageModelsProvider | Unset = UNSET,
) -> AiImageModelList | Error | None:
    """The image models a recipe may be pointed at.

     The catalogue, filtered to what is actually sellable. ⛔ `untested` rows are excluded: a model the
    nightly self-test has *discovered* from a provider's listing is real but unproven, and offering it
    would be selling on the strength of a vendor's web page. `legacy` rows **are** included — a customer
    who pinned one deliberately keeps working.

    ⭐ Model ids here are **rows, not constants**, refreshed nightly from each provider's own listing and
    proven by a real generation. That is not architecture for its own sake: on the day this shipped, two
    of the three models the owner named by nickname had already moved to different ids. `capabilities`
    says what each one will and will not honour, so the picker can warn **before** a choice is made
    rather than after a post goes out with the wrong-shaped picture. Requires `sites.view`.

    Args:
        provider (ListAiImageModelsProvider | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AiImageModelList | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            provider=provider,
        )
    ).parsed
