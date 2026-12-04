from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.preview_public_promotions_interval import PreviewPublicPromotionsInterval
from ...models.promotion_preview import PromotionPreview
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    plan: str,
    interval: PreviewPublicPromotionsInterval | Unset = PreviewPublicPromotionsInterval.MONTHLY,
    locale: str | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["plan"] = plan

    json_interval: str | Unset = UNSET
    if not isinstance(interval, Unset):
        json_interval = interval.value

    params["interval"] = json_interval

    params["locale"] = locale

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/public/promotions/preview",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | PromotionPreview | None:
    if response.status_code == 200:
        response_200 = PromotionPreview.from_dict(response.json())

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
) -> Response[Error | PromotionPreview]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    plan: str,
    interval: PreviewPublicPromotionsInterval | Unset = PreviewPublicPromotionsInterval.MONTHLY,
    locale: str | Unset = UNSET,
) -> Response[Error | PromotionPreview]:
    """The automatic free-month offers a plan qualifies for, for the checkout.

     Live automatic offers (STORE, MOVE-IN) a package on `plan` billed `interval` would get, each with
    the conditions still to meet (`monthly`, `store_site`, `migration`), met-now first. Read only:
    nothing is reserved or granted; the renewal sweep re-checks every rule against the real package.
    Never a test-scoped row. Anonymous; cached for 60 seconds.

    Args:
        plan (str):  Example: magento_starter.
        interval (PreviewPublicPromotionsInterval | Unset):  Default:
            PreviewPublicPromotionsInterval.MONTHLY.
        locale (str | Unset):  Example: ar.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PromotionPreview]
    """

    kwargs = _get_kwargs(
        plan=plan,
        interval=interval,
        locale=locale,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    plan: str,
    interval: PreviewPublicPromotionsInterval | Unset = PreviewPublicPromotionsInterval.MONTHLY,
    locale: str | Unset = UNSET,
) -> Error | PromotionPreview | None:
    """The automatic free-month offers a plan qualifies for, for the checkout.

     Live automatic offers (STORE, MOVE-IN) a package on `plan` billed `interval` would get, each with
    the conditions still to meet (`monthly`, `store_site`, `migration`), met-now first. Read only:
    nothing is reserved or granted; the renewal sweep re-checks every rule against the real package.
    Never a test-scoped row. Anonymous; cached for 60 seconds.

    Args:
        plan (str):  Example: magento_starter.
        interval (PreviewPublicPromotionsInterval | Unset):  Default:
            PreviewPublicPromotionsInterval.MONTHLY.
        locale (str | Unset):  Example: ar.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PromotionPreview
    """

    return sync_detailed(
        client=client,
        plan=plan,
        interval=interval,
        locale=locale,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    plan: str,
    interval: PreviewPublicPromotionsInterval | Unset = PreviewPublicPromotionsInterval.MONTHLY,
    locale: str | Unset = UNSET,
) -> Response[Error | PromotionPreview]:
    """The automatic free-month offers a plan qualifies for, for the checkout.

     Live automatic offers (STORE, MOVE-IN) a package on `plan` billed `interval` would get, each with
    the conditions still to meet (`monthly`, `store_site`, `migration`), met-now first. Read only:
    nothing is reserved or granted; the renewal sweep re-checks every rule against the real package.
    Never a test-scoped row. Anonymous; cached for 60 seconds.

    Args:
        plan (str):  Example: magento_starter.
        interval (PreviewPublicPromotionsInterval | Unset):  Default:
            PreviewPublicPromotionsInterval.MONTHLY.
        locale (str | Unset):  Example: ar.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PromotionPreview]
    """

    kwargs = _get_kwargs(
        plan=plan,
        interval=interval,
        locale=locale,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    plan: str,
    interval: PreviewPublicPromotionsInterval | Unset = PreviewPublicPromotionsInterval.MONTHLY,
    locale: str | Unset = UNSET,
) -> Error | PromotionPreview | None:
    """The automatic free-month offers a plan qualifies for, for the checkout.

     Live automatic offers (STORE, MOVE-IN) a package on `plan` billed `interval` would get, each with
    the conditions still to meet (`monthly`, `store_site`, `migration`), met-now first. Read only:
    nothing is reserved or granted; the renewal sweep re-checks every rule against the real package.
    Never a test-scoped row. Anonymous; cached for 60 seconds.

    Args:
        plan (str):  Example: magento_starter.
        interval (PreviewPublicPromotionsInterval | Unset):  Default:
            PreviewPublicPromotionsInterval.MONTHLY.
        locale (str | Unset):  Example: ar.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PromotionPreview
    """

    return (
        await asyncio_detailed(
            client=client,
            plan=plan,
            interval=interval,
            locale=locale,
        )
    ).parsed
