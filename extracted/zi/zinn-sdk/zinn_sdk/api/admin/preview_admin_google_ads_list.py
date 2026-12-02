from http import HTTPStatus
from typing import Any
from urllib.parse import quote

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.preview_admin_google_ads_list_key import PreviewAdminGoogleAdsListKey
from ...models.preview_admin_google_ads_list_months import PreviewAdminGoogleAdsListMonths
from ...models.preview_admin_google_ads_list_response_200 import PreviewAdminGoogleAdsListResponse200
from ...types import UNSET, Response, Unset


def _get_kwargs(
    key: PreviewAdminGoogleAdsListKey,
    *,
    months: PreviewAdminGoogleAdsListMonths | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    json_months: int | Unset = UNSET
    if not isinstance(months, Unset):
        json_months = months.value

    params["months"] = json_months

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/google-ads/lists/{key}/preview".format(
            key=quote(str(key), safe=""),
        ),
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | PreviewAdminGoogleAdsListResponse200 | None:
    if response.status_code == 200:
        response_200 = PreviewAdminGoogleAdsListResponse200.from_dict(response.json())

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

    if response.status_code == 503:
        response_503 = Error.from_dict(response.json())

        return response_503

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | PreviewAdminGoogleAdsListResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    key: PreviewAdminGoogleAdsListKey,
    *,
    client: AuthenticatedClient | Client,
    months: PreviewAdminGoogleAdsListMonths | Unset = UNSET,
) -> Response[Error | PreviewAdminGoogleAdsListResponse200]:
    """How many people a customer list holds right now (counts only, nothing sent).

     Requires `campaigns.view`.

    Args:
        key (PreviewAdminGoogleAdsListKey):
        months (PreviewAdminGoogleAdsListMonths | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PreviewAdminGoogleAdsListResponse200]
    """

    kwargs = _get_kwargs(
        key=key,
        months=months,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    key: PreviewAdminGoogleAdsListKey,
    *,
    client: AuthenticatedClient | Client,
    months: PreviewAdminGoogleAdsListMonths | Unset = UNSET,
) -> Error | PreviewAdminGoogleAdsListResponse200 | None:
    """How many people a customer list holds right now (counts only, nothing sent).

     Requires `campaigns.view`.

    Args:
        key (PreviewAdminGoogleAdsListKey):
        months (PreviewAdminGoogleAdsListMonths | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PreviewAdminGoogleAdsListResponse200
    """

    return sync_detailed(
        key=key,
        client=client,
        months=months,
    ).parsed


async def asyncio_detailed(
    key: PreviewAdminGoogleAdsListKey,
    *,
    client: AuthenticatedClient | Client,
    months: PreviewAdminGoogleAdsListMonths | Unset = UNSET,
) -> Response[Error | PreviewAdminGoogleAdsListResponse200]:
    """How many people a customer list holds right now (counts only, nothing sent).

     Requires `campaigns.view`.

    Args:
        key (PreviewAdminGoogleAdsListKey):
        months (PreviewAdminGoogleAdsListMonths | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PreviewAdminGoogleAdsListResponse200]
    """

    kwargs = _get_kwargs(
        key=key,
        months=months,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    key: PreviewAdminGoogleAdsListKey,
    *,
    client: AuthenticatedClient | Client,
    months: PreviewAdminGoogleAdsListMonths | Unset = UNSET,
) -> Error | PreviewAdminGoogleAdsListResponse200 | None:
    """How many people a customer list holds right now (counts only, nothing sent).

     Requires `campaigns.view`.

    Args:
        key (PreviewAdminGoogleAdsListKey):
        months (PreviewAdminGoogleAdsListMonths | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PreviewAdminGoogleAdsListResponse200
    """

    return (
        await asyncio_detailed(
            key=key,
            client=client,
            months=months,
        )
    ).parsed
