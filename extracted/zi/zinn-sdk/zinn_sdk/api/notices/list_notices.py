from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.notice_list import NoticeList
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    route: str | Unset = "/",
    org_id: UUID | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["route"] = route

    json_org_id: str | Unset = UNSET
    if not isinstance(org_id, Unset):
        json_org_id = str(org_id)
    params["org_id"] = json_org_id

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/notices",
        "params": params,
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | NoticeList | None:
    if response.status_code == 200:
        response_200 = NoticeList.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[Error | NoticeList]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    route: str | Unset = "/",
    org_id: UUID | Unset = UNSET,
) -> Response[Error | NoticeList]:
    """The notices to show at the top of this screen.

     docs/87. What the platform is currently telling **this** customer, on **this** route, in **their**
    language — already sanitised, already localised.

    ⛔ No permission key. Reading the notices aimed at you is not a privilege: gating it would mean a
    member whose role happens to lack `org.read` never learns their card needs re-adding. The audience
    is the scope — a notice reaches an organization only if it is explicitly `everyone` or that org is
    named in its audience. An untargeted notice reaches nobody, never everybody.

    Exactly one of `body_html` and `body_i18n_key` is populated (a database constraint). `body_html` is
    operator-authored and safe to render as HTML; `body_i18n_key` + `body_params` are rendered from the
    SPA's own catalogue.

    Args:
        route (str | Unset):  Default: '/'.
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | NoticeList]
    """

    kwargs = _get_kwargs(
        route=route,
        org_id=org_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    route: str | Unset = "/",
    org_id: UUID | Unset = UNSET,
) -> Error | NoticeList | None:
    """The notices to show at the top of this screen.

     docs/87. What the platform is currently telling **this** customer, on **this** route, in **their**
    language — already sanitised, already localised.

    ⛔ No permission key. Reading the notices aimed at you is not a privilege: gating it would mean a
    member whose role happens to lack `org.read` never learns their card needs re-adding. The audience
    is the scope — a notice reaches an organization only if it is explicitly `everyone` or that org is
    named in its audience. An untargeted notice reaches nobody, never everybody.

    Exactly one of `body_html` and `body_i18n_key` is populated (a database constraint). `body_html` is
    operator-authored and safe to render as HTML; `body_i18n_key` + `body_params` are rendered from the
    SPA's own catalogue.

    Args:
        route (str | Unset):  Default: '/'.
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | NoticeList
    """

    return sync_detailed(
        client=client,
        route=route,
        org_id=org_id,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    route: str | Unset = "/",
    org_id: UUID | Unset = UNSET,
) -> Response[Error | NoticeList]:
    """The notices to show at the top of this screen.

     docs/87. What the platform is currently telling **this** customer, on **this** route, in **their**
    language — already sanitised, already localised.

    ⛔ No permission key. Reading the notices aimed at you is not a privilege: gating it would mean a
    member whose role happens to lack `org.read` never learns their card needs re-adding. The audience
    is the scope — a notice reaches an organization only if it is explicitly `everyone` or that org is
    named in its audience. An untargeted notice reaches nobody, never everybody.

    Exactly one of `body_html` and `body_i18n_key` is populated (a database constraint). `body_html` is
    operator-authored and safe to render as HTML; `body_i18n_key` + `body_params` are rendered from the
    SPA's own catalogue.

    Args:
        route (str | Unset):  Default: '/'.
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | NoticeList]
    """

    kwargs = _get_kwargs(
        route=route,
        org_id=org_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    route: str | Unset = "/",
    org_id: UUID | Unset = UNSET,
) -> Error | NoticeList | None:
    """The notices to show at the top of this screen.

     docs/87. What the platform is currently telling **this** customer, on **this** route, in **their**
    language — already sanitised, already localised.

    ⛔ No permission key. Reading the notices aimed at you is not a privilege: gating it would mean a
    member whose role happens to lack `org.read` never learns their card needs re-adding. The audience
    is the scope — a notice reaches an organization only if it is explicitly `everyone` or that org is
    named in its audience. An untargeted notice reaches nobody, never everybody.

    Exactly one of `body_html` and `body_i18n_key` is populated (a database constraint). `body_html` is
    operator-authored and safe to render as HTML; `body_i18n_key` + `body_params` are rendered from the
    SPA's own catalogue.

    Args:
        route (str | Unset):  Default: '/'.
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | NoticeList
    """

    return (
        await asyncio_detailed(
            client=client,
            route=route,
            org_id=org_id,
        )
    ).parsed
