from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.admin_ai_model_catalogue_refresh_request import AdminAiModelCatalogueRefreshRequest
from ...models.admin_ai_model_catalogue_refresh_started import AdminAiModelCatalogueRefreshStarted
from ...models.error import Error
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    body: AdminAiModelCatalogueRefreshRequest | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/admin/ai/model-catalogue/refresh",
    }

    if not isinstance(body, Unset):
        _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> AdminAiModelCatalogueRefreshStarted | Error | None:
    if response.status_code == 202:
        response_202 = AdminAiModelCatalogueRefreshStarted.from_dict(response.json())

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

    if response.status_code == 503:
        response_503 = Error.from_dict(response.json())

        return response_503

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[AdminAiModelCatalogueRefreshStarted | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: AdminAiModelCatalogueRefreshRequest | Unset = UNSET,
) -> Response[AdminAiModelCatalogueRefreshStarted | Error]:
    """Run the AI model catalogue workflow now (staff).

     Starts the same Temporal workflow the daily schedule starts and answers `202` with its id.
    `simulation: true` computes everything — optionally with `fixtures`, model listings injected as if a
    provider had just released them — and stores a release flagged as a simulation that is **never
    served** and moves no saved choice: how "a new model appears and the oldest retires, with no deploy"
    is proven on production without a fixture reaching a customer. Fixtures without `simulation: true`
    are refused. Audit-logged. Requires staff + `plans.edit`.

    Args:
        body (AdminAiModelCatalogueRefreshRequest | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminAiModelCatalogueRefreshStarted | Error]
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
    body: AdminAiModelCatalogueRefreshRequest | Unset = UNSET,
) -> AdminAiModelCatalogueRefreshStarted | Error | None:
    """Run the AI model catalogue workflow now (staff).

     Starts the same Temporal workflow the daily schedule starts and answers `202` with its id.
    `simulation: true` computes everything — optionally with `fixtures`, model listings injected as if a
    provider had just released them — and stores a release flagged as a simulation that is **never
    served** and moves no saved choice: how "a new model appears and the oldest retires, with no deploy"
    is proven on production without a fixture reaching a customer. Fixtures without `simulation: true`
    are refused. Audit-logged. Requires staff + `plans.edit`.

    Args:
        body (AdminAiModelCatalogueRefreshRequest | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminAiModelCatalogueRefreshStarted | Error
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: AdminAiModelCatalogueRefreshRequest | Unset = UNSET,
) -> Response[AdminAiModelCatalogueRefreshStarted | Error]:
    """Run the AI model catalogue workflow now (staff).

     Starts the same Temporal workflow the daily schedule starts and answers `202` with its id.
    `simulation: true` computes everything — optionally with `fixtures`, model listings injected as if a
    provider had just released them — and stores a release flagged as a simulation that is **never
    served** and moves no saved choice: how "a new model appears and the oldest retires, with no deploy"
    is proven on production without a fixture reaching a customer. Fixtures without `simulation: true`
    are refused. Audit-logged. Requires staff + `plans.edit`.

    Args:
        body (AdminAiModelCatalogueRefreshRequest | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminAiModelCatalogueRefreshStarted | Error]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: AdminAiModelCatalogueRefreshRequest | Unset = UNSET,
) -> AdminAiModelCatalogueRefreshStarted | Error | None:
    """Run the AI model catalogue workflow now (staff).

     Starts the same Temporal workflow the daily schedule starts and answers `202` with its id.
    `simulation: true` computes everything — optionally with `fixtures`, model listings injected as if a
    provider had just released them — and stores a release flagged as a simulation that is **never
    served** and moves no saved choice: how "a new model appears and the oldest retires, with no deploy"
    is proven on production without a fixture reaching a customer. Fixtures without `simulation: true`
    are refused. Audit-logged. Requires staff + `plans.edit`.

    Args:
        body (AdminAiModelCatalogueRefreshRequest | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminAiModelCatalogueRefreshStarted | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
