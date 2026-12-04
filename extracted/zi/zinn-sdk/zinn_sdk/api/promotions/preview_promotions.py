from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.preview_promotions_interval import PreviewPromotionsInterval
from ...models.promotion_preview import PromotionPreview
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    plan: str,
    interval: PreviewPromotionsInterval | Unset = PreviewPromotionsInterval.MONTHLY,
    locale: str | Unset = UNSET,
    org_id: UUID | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["plan"] = plan

    json_interval: str | Unset = UNSET
    if not isinstance(interval, Unset):
        json_interval = interval.value

    params["interval"] = json_interval

    params["locale"] = locale

    json_org_id: str | Unset = UNSET
    if not isinstance(org_id, Unset):
        json_org_id = str(org_id)
    params["org_id"] = json_org_id

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/promotions/preview",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | PromotionPreview | None:
    if response.status_code == 200:
        response_200 = PromotionPreview.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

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
    interval: PreviewPromotionsInterval | Unset = PreviewPromotionsInterval.MONTHLY,
    locale: str | Unset = UNSET,
    org_id: UUID | Unset = UNSET,
) -> Response[Error | PromotionPreview]:
    """The automatic free-month offers a plan qualifies for, for the signed-in checkout.

     As `previewPublicPromotions`, for the signed-in organisation, which also sees an offer staff scoped
    to it (`test_org_ids`) for a walk before it goes live for everyone.

    Args:
        plan (str):  Example: magento_starter.
        interval (PreviewPromotionsInterval | Unset):  Default: PreviewPromotionsInterval.MONTHLY.
        locale (str | Unset):  Example: ar.
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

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
        org_id=org_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    plan: str,
    interval: PreviewPromotionsInterval | Unset = PreviewPromotionsInterval.MONTHLY,
    locale: str | Unset = UNSET,
    org_id: UUID | Unset = UNSET,
) -> Error | PromotionPreview | None:
    """The automatic free-month offers a plan qualifies for, for the signed-in checkout.

     As `previewPublicPromotions`, for the signed-in organisation, which also sees an offer staff scoped
    to it (`test_org_ids`) for a walk before it goes live for everyone.

    Args:
        plan (str):  Example: magento_starter.
        interval (PreviewPromotionsInterval | Unset):  Default: PreviewPromotionsInterval.MONTHLY.
        locale (str | Unset):  Example: ar.
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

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
        org_id=org_id,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    plan: str,
    interval: PreviewPromotionsInterval | Unset = PreviewPromotionsInterval.MONTHLY,
    locale: str | Unset = UNSET,
    org_id: UUID | Unset = UNSET,
) -> Response[Error | PromotionPreview]:
    """The automatic free-month offers a plan qualifies for, for the signed-in checkout.

     As `previewPublicPromotions`, for the signed-in organisation, which also sees an offer staff scoped
    to it (`test_org_ids`) for a walk before it goes live for everyone.

    Args:
        plan (str):  Example: magento_starter.
        interval (PreviewPromotionsInterval | Unset):  Default: PreviewPromotionsInterval.MONTHLY.
        locale (str | Unset):  Example: ar.
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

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
        org_id=org_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    plan: str,
    interval: PreviewPromotionsInterval | Unset = PreviewPromotionsInterval.MONTHLY,
    locale: str | Unset = UNSET,
    org_id: UUID | Unset = UNSET,
) -> Error | PromotionPreview | None:
    """The automatic free-month offers a plan qualifies for, for the signed-in checkout.

     As `previewPublicPromotions`, for the signed-in organisation, which also sees an offer staff scoped
    to it (`test_org_ids`) for a walk before it goes live for everyone.

    Args:
        plan (str):  Example: magento_starter.
        interval (PreviewPromotionsInterval | Unset):  Default: PreviewPromotionsInterval.MONTHLY.
        locale (str | Unset):  Example: ar.
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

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
            org_id=org_id,
        )
    ).parsed
