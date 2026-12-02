from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.admin_ai_model_catalogue import AdminAiModelCatalogue
from ...models.error import Error
from ...types import Response


def _get_kwargs() -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/ai/model-catalogue",
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> AdminAiModelCatalogue | Error | None:
    if response.status_code == 200:
        response_200 = AdminAiModelCatalogue.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[AdminAiModelCatalogue | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[AdminAiModelCatalogue | Error]:
    """The AI model catalogue that keeps itself current (staff).

     Every provider's catalogued models with their family, release date, status (`current` or
    `retiring`), capabilities, output cap and measured price; the last run of the catalogue workflow,
    the signed release `GET /v1/ai-model-catalogue` is serving, and the schedule's next fire as Temporal
    reports it (`known: false` when Temporal could not be asked — never a computed guess). Owner
    decision 2026-10-13: when a provider releases a model it is added, and the oldest of its family
    (beyond the newest two) retires, with saved choices moved to the newest. Requires staff +
    `plans.view`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminAiModelCatalogue | Error]
    """

    kwargs = _get_kwargs()

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
) -> AdminAiModelCatalogue | Error | None:
    """The AI model catalogue that keeps itself current (staff).

     Every provider's catalogued models with their family, release date, status (`current` or
    `retiring`), capabilities, output cap and measured price; the last run of the catalogue workflow,
    the signed release `GET /v1/ai-model-catalogue` is serving, and the schedule's next fire as Temporal
    reports it (`known: false` when Temporal could not be asked — never a computed guess). Owner
    decision 2026-10-13: when a provider releases a model it is added, and the oldest of its family
    (beyond the newest two) retires, with saved choices moved to the newest. Requires staff +
    `plans.view`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminAiModelCatalogue | Error
    """

    return sync_detailed(
        client=client,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[AdminAiModelCatalogue | Error]:
    """The AI model catalogue that keeps itself current (staff).

     Every provider's catalogued models with their family, release date, status (`current` or
    `retiring`), capabilities, output cap and measured price; the last run of the catalogue workflow,
    the signed release `GET /v1/ai-model-catalogue` is serving, and the schedule's next fire as Temporal
    reports it (`known: false` when Temporal could not be asked — never a computed guess). Owner
    decision 2026-10-13: when a provider releases a model it is added, and the oldest of its family
    (beyond the newest two) retires, with saved choices moved to the newest. Requires staff +
    `plans.view`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminAiModelCatalogue | Error]
    """

    kwargs = _get_kwargs()

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
) -> AdminAiModelCatalogue | Error | None:
    """The AI model catalogue that keeps itself current (staff).

     Every provider's catalogued models with their family, release date, status (`current` or
    `retiring`), capabilities, output cap and measured price; the last run of the catalogue workflow,
    the signed release `GET /v1/ai-model-catalogue` is serving, and the schedule's next fire as Temporal
    reports it (`known: false` when Temporal could not be asked — never a computed guess). Owner
    decision 2026-10-13: when a provider releases a model it is added, and the oldest of its family
    (beyond the newest two) retires, with saved choices moved to the newest. Requires staff +
    `plans.view`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminAiModelCatalogue | Error
    """

    return (
        await asyncio_detailed(
            client=client,
        )
    ).parsed
