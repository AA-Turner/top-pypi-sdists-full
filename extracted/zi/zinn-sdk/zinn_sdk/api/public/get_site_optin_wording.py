from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.site_optin_wording import SiteOptinWording
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    locale: str | Unset = UNSET,
    category: str | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["locale"] = locale

    params["category"] = category

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/public/site-optin/wording",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SiteOptinWording | None:
    if response.status_code == 200:
        response_200 = SiteOptinWording.from_dict(response.json())

        return response_200

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | SiteOptinWording]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    locale: str | Unset = UNSET,
    category: str | Unset = UNSET,
) -> Response[Error | SiteOptinWording]:
    """The exact visitor offers box wording for a locale and site category.

     **Anonymous**, for the static/AI site builder at build time. The returned `version` is snapshotted,
    so a later ingest naming it is accepted.

    Args:
        locale (str | Unset):
        category (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteOptinWording]
    """

    kwargs = _get_kwargs(
        locale=locale,
        category=category,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    locale: str | Unset = UNSET,
    category: str | Unset = UNSET,
) -> Error | SiteOptinWording | None:
    """The exact visitor offers box wording for a locale and site category.

     **Anonymous**, for the static/AI site builder at build time. The returned `version` is snapshotted,
    so a later ingest naming it is accepted.

    Args:
        locale (str | Unset):
        category (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteOptinWording
    """

    return sync_detailed(
        client=client,
        locale=locale,
        category=category,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    locale: str | Unset = UNSET,
    category: str | Unset = UNSET,
) -> Response[Error | SiteOptinWording]:
    """The exact visitor offers box wording for a locale and site category.

     **Anonymous**, for the static/AI site builder at build time. The returned `version` is snapshotted,
    so a later ingest naming it is accepted.

    Args:
        locale (str | Unset):
        category (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteOptinWording]
    """

    kwargs = _get_kwargs(
        locale=locale,
        category=category,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    locale: str | Unset = UNSET,
    category: str | Unset = UNSET,
) -> Error | SiteOptinWording | None:
    """The exact visitor offers box wording for a locale and site category.

     **Anonymous**, for the static/AI site builder at build time. The returned `version` is snapshotted,
    so a later ingest naming it is accepted.

    Args:
        locale (str | Unset):
        category (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteOptinWording
    """

    return (
        await asyncio_detailed(
            client=client,
            locale=locale,
            category=category,
        )
    ).parsed
