from http import HTTPStatus
from typing import Any, cast
from urllib.parse import quote

import httpx2

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.campaign_run import CampaignRun
from ...models.forbidden import Forbidden
from ...models.invalid_request import InvalidRequest
from ...models.not_found import NotFound
from ...models.server_error import ServerError
from ...models.unauthorized import Unauthorized
from ...types import UNSET, Response


def _get_kwargs(
    id: str,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/campaigns/{id}/refresh".format(
            id=quote(str(id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> Any | CampaignRun | Forbidden | InvalidRequest | NotFound | ServerError | Unauthorized | None:
    if response.status_code == 200:
        response_200 = cast(Any, None)
        return response_200

    if response.status_code == 201:
        response_201 = CampaignRun.from_dict(response.json())

        return response_201

    if response.status_code == 400:
        response_400 = InvalidRequest.from_dict(response.json())

        return response_400

    if response.status_code == 401:
        response_401 = Unauthorized.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Forbidden.from_dict(response.json())

        return response_403

    if response.status_code == 404:
        response_404 = NotFound.from_dict(response.json())

        return response_404

    if response.status_code == 500:
        response_500 = ServerError.from_dict(response.json())

        return response_500

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> Response[
    Any | CampaignRun | Forbidden | InvalidRequest | NotFound | ServerError | Unauthorized
]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    id: str,
    *,
    client: AuthenticatedClient | Client,
) -> Response[
    Any | CampaignRun | Forbidden | InvalidRequest | NotFound | ServerError | Unauthorized
]:
    """Refreshes a campaign's Pulumi state in its org's sandbox:
    `pulumi refresh --preview-only --expect-no-changes` of the stack
    `campaign` on the campaign's current state, answering what moved on the
    platforms since (exit code 7) or that nothing did (0). It writes nothing. For who may preview.

    Args:
        id (str): A campaign's ID, as metagraph makes it: `cmp_` and a UUIDv7.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | CampaignRun | Forbidden | InvalidRequest | NotFound | ServerError | Unauthorized]
    """

    kwargs = _get_kwargs(
        id=id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    id: str,
    *,
    client: AuthenticatedClient | Client,
) -> Any | CampaignRun | Forbidden | InvalidRequest | NotFound | ServerError | Unauthorized | None:
    """Refreshes a campaign's Pulumi state in its org's sandbox:
    `pulumi refresh --preview-only --expect-no-changes` of the stack
    `campaign` on the campaign's current state, answering what moved on the
    platforms since (exit code 7) or that nothing did (0). It writes nothing. For who may preview.

    Args:
        id (str): A campaign's ID, as metagraph makes it: `cmp_` and a UUIDv7.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | CampaignRun | Forbidden | InvalidRequest | NotFound | ServerError | Unauthorized
    """

    return sync_detailed(
        id=id,
        client=client,
    ).parsed


async def asyncio_detailed(
    id: str,
    *,
    client: AuthenticatedClient | Client,
) -> Response[
    Any | CampaignRun | Forbidden | InvalidRequest | NotFound | ServerError | Unauthorized
]:
    """Refreshes a campaign's Pulumi state in its org's sandbox:
    `pulumi refresh --preview-only --expect-no-changes` of the stack
    `campaign` on the campaign's current state, answering what moved on the
    platforms since (exit code 7) or that nothing did (0). It writes nothing. For who may preview.

    Args:
        id (str): A campaign's ID, as metagraph makes it: `cmp_` and a UUIDv7.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | CampaignRun | Forbidden | InvalidRequest | NotFound | ServerError | Unauthorized]
    """

    kwargs = _get_kwargs(
        id=id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    id: str,
    *,
    client: AuthenticatedClient | Client,
) -> Any | CampaignRun | Forbidden | InvalidRequest | NotFound | ServerError | Unauthorized | None:
    """Refreshes a campaign's Pulumi state in its org's sandbox:
    `pulumi refresh --preview-only --expect-no-changes` of the stack
    `campaign` on the campaign's current state, answering what moved on the
    platforms since (exit code 7) or that nothing did (0). It writes nothing. For who may preview.

    Args:
        id (str): A campaign's ID, as metagraph makes it: `cmp_` and a UUIDv7.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | CampaignRun | Forbidden | InvalidRequest | NotFound | ServerError | Unauthorized
    """

    return (
        await asyncio_detailed(
            id=id,
            client=client,
        )
    ).parsed
