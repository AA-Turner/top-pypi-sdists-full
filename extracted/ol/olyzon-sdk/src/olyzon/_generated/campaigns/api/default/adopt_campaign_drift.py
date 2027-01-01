from http import HTTPStatus
from typing import Any, cast
from urllib.parse import quote

import httpx2

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.campaign_run import CampaignRun
from ...models.forbidden import Forbidden
from ...models.invalid_request import InvalidRequest
from ...models.new_adoption import NewAdoption
from ...models.not_found import NotFound
from ...models.run_refused import RunRefused
from ...models.server_error import ServerError
from ...models.unauthorized import Unauthorized
from ...types import UNSET, Response


def _get_kwargs(
    id: str,
    *,
    body: NewAdoption,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/campaigns/{id}/adopt".format(
            id=quote(str(id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> (
    Any
    | CampaignRun
    | Forbidden
    | InvalidRequest
    | NotFound
    | RunRefused
    | ServerError
    | Unauthorized
    | None
):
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

    if response.status_code == 409:
        response_409 = RunRefused.from_dict(response.json())

        return response_409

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
    Any
    | CampaignRun
    | Forbidden
    | InvalidRequest
    | NotFound
    | RunRefused
    | ServerError
    | Unauthorized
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
    body: NewAdoption,
) -> Response[
    Any
    | CampaignRun
    | Forbidden
    | InvalidRequest
    | NotFound
    | RunRefused
    | ServerError
    | Unauthorized
]:
    """Takes a refresh's drift into a campaign's Pulumi state:
    `pulumi refresh --yes`, the state it leaves stored as the campaign's next
    version, even when it failed part way. What it takes is what the
    platforms hold when it runs. Refused when the state changed since the
    refresh, when the refresh is over an hour old, or while another deploy or
    adoption of the campaign runs. To revert the drift instead, preview and
    deploy: a preview refreshes first. For who may preview.

    Args:
        id (str): A campaign's ID, as metagraph makes it: `cmp_` and a UUIDv7.
        body (NewAdoption): The refresh an adoption takes into the state.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | CampaignRun | Forbidden | InvalidRequest | NotFound | RunRefused | ServerError | Unauthorized]
    """

    kwargs = _get_kwargs(
        id=id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    id: str,
    *,
    client: AuthenticatedClient | Client,
    body: NewAdoption,
) -> (
    Any
    | CampaignRun
    | Forbidden
    | InvalidRequest
    | NotFound
    | RunRefused
    | ServerError
    | Unauthorized
    | None
):
    """Takes a refresh's drift into a campaign's Pulumi state:
    `pulumi refresh --yes`, the state it leaves stored as the campaign's next
    version, even when it failed part way. What it takes is what the
    platforms hold when it runs. Refused when the state changed since the
    refresh, when the refresh is over an hour old, or while another deploy or
    adoption of the campaign runs. To revert the drift instead, preview and
    deploy: a preview refreshes first. For who may preview.

    Args:
        id (str): A campaign's ID, as metagraph makes it: `cmp_` and a UUIDv7.
        body (NewAdoption): The refresh an adoption takes into the state.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | CampaignRun | Forbidden | InvalidRequest | NotFound | RunRefused | ServerError | Unauthorized
    """

    return sync_detailed(
        id=id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    id: str,
    *,
    client: AuthenticatedClient | Client,
    body: NewAdoption,
) -> Response[
    Any
    | CampaignRun
    | Forbidden
    | InvalidRequest
    | NotFound
    | RunRefused
    | ServerError
    | Unauthorized
]:
    """Takes a refresh's drift into a campaign's Pulumi state:
    `pulumi refresh --yes`, the state it leaves stored as the campaign's next
    version, even when it failed part way. What it takes is what the
    platforms hold when it runs. Refused when the state changed since the
    refresh, when the refresh is over an hour old, or while another deploy or
    adoption of the campaign runs. To revert the drift instead, preview and
    deploy: a preview refreshes first. For who may preview.

    Args:
        id (str): A campaign's ID, as metagraph makes it: `cmp_` and a UUIDv7.
        body (NewAdoption): The refresh an adoption takes into the state.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | CampaignRun | Forbidden | InvalidRequest | NotFound | RunRefused | ServerError | Unauthorized]
    """

    kwargs = _get_kwargs(
        id=id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    id: str,
    *,
    client: AuthenticatedClient | Client,
    body: NewAdoption,
) -> (
    Any
    | CampaignRun
    | Forbidden
    | InvalidRequest
    | NotFound
    | RunRefused
    | ServerError
    | Unauthorized
    | None
):
    """Takes a refresh's drift into a campaign's Pulumi state:
    `pulumi refresh --yes`, the state it leaves stored as the campaign's next
    version, even when it failed part way. What it takes is what the
    platforms hold when it runs. Refused when the state changed since the
    refresh, when the refresh is over an hour old, or while another deploy or
    adoption of the campaign runs. To revert the drift instead, preview and
    deploy: a preview refreshes first. For who may preview.

    Args:
        id (str): A campaign's ID, as metagraph makes it: `cmp_` and a UUIDv7.
        body (NewAdoption): The refresh an adoption takes into the state.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | CampaignRun | Forbidden | InvalidRequest | NotFound | RunRefused | ServerError | Unauthorized
    """

    return (
        await asyncio_detailed(
            id=id,
            client=client,
            body=body,
        )
    ).parsed
