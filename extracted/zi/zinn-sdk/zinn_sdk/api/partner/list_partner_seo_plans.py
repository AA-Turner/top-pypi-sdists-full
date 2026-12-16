from http import HTTPStatus
from typing import Any
from urllib.parse import quote

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.partner_seo_plan_list import PartnerSeoPlanList
from ...types import UNSET, Response, Unset


def _get_kwargs(
    external_id: str,
    *,
    brand: str | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["brand"] = brand

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/partner/customers/{external_id}/seo-autopilot-plans".format(
            external_id=quote(str(external_id), safe=""),
        ),
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | PartnerSeoPlanList | None:
    if response.status_code == 200:
        response_200 = PartnerSeoPlanList.from_dict(response.json())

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

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | PartnerSeoPlanList]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    external_id: str,
    *,
    client: AuthenticatedClient | Client,
    brand: str | Unset = UNSET,
) -> Response[Error | PartnerSeoPlanList]:
    """The SEO Autopilot plans you hold for this customer, optionally for one brand website.

     Every plan (any status) you created for this customer, newest first. `brand` filters by the brand
    website's host. Requires `partner.seo_autopilot`.

    Args:
        external_id (str):
        brand (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PartnerSeoPlanList]
    """

    kwargs = _get_kwargs(
        external_id=external_id,
        brand=brand,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    external_id: str,
    *,
    client: AuthenticatedClient | Client,
    brand: str | Unset = UNSET,
) -> Error | PartnerSeoPlanList | None:
    """The SEO Autopilot plans you hold for this customer, optionally for one brand website.

     Every plan (any status) you created for this customer, newest first. `brand` filters by the brand
    website's host. Requires `partner.seo_autopilot`.

    Args:
        external_id (str):
        brand (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PartnerSeoPlanList
    """

    return sync_detailed(
        external_id=external_id,
        client=client,
        brand=brand,
    ).parsed


async def asyncio_detailed(
    external_id: str,
    *,
    client: AuthenticatedClient | Client,
    brand: str | Unset = UNSET,
) -> Response[Error | PartnerSeoPlanList]:
    """The SEO Autopilot plans you hold for this customer, optionally for one brand website.

     Every plan (any status) you created for this customer, newest first. `brand` filters by the brand
    website's host. Requires `partner.seo_autopilot`.

    Args:
        external_id (str):
        brand (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PartnerSeoPlanList]
    """

    kwargs = _get_kwargs(
        external_id=external_id,
        brand=brand,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    external_id: str,
    *,
    client: AuthenticatedClient | Client,
    brand: str | Unset = UNSET,
) -> Error | PartnerSeoPlanList | None:
    """The SEO Autopilot plans you hold for this customer, optionally for one brand website.

     Every plan (any status) you created for this customer, newest first. `brand` filters by the brand
    website's host. Requires `partner.seo_autopilot`.

    Args:
        external_id (str):
        brand (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PartnerSeoPlanList
    """

    return (
        await asyncio_detailed(
            external_id=external_id,
            client=client,
            brand=brand,
        )
    ).parsed
