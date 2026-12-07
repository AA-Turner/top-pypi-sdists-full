from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.list_site_mode_template_previews_mode import ListSiteModeTemplatePreviewsMode
from ...models.list_site_mode_template_previews_response_200 import ListSiteModeTemplatePreviewsResponse200
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    locale: str | Unset = "en",
    mode: ListSiteModeTemplatePreviewsMode | Unset = ListSiteModeTemplatePreviewsMode.COMING_SOON,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["locale"] = locale

    json_mode: str | Unset = UNSET
    if not isinstance(mode, Unset):
        json_mode = mode.value

    params["mode"] = json_mode

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/site-mode/templates/previews",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | ListSiteModeTemplatePreviewsResponse200 | None:
    if response.status_code == 200:
        response_200 = ListSiteModeTemplatePreviewsResponse200.from_dict(response.json())

        return response_200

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

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | ListSiteModeTemplatePreviewsResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    locale: str | Unset = "en",
    mode: ListSiteModeTemplatePreviewsMode | Unset = ListSiteModeTemplatePreviewsMode.COMING_SOON,
) -> Response[Error | ListSiteModeTemplatePreviewsResponse200]:
    """Every coming-soon / maintenance design, rendered, for the customer's visual picker.

     COMINGSOON r1: the same rendered set as the staff gallery, for any member who may view sites
    (`sites.view`). Used by the create-site form (no site exists yet) and the site's Coming soon and
    maintenance card. Static data; no tenant row is read. `422` for a malformed `locale` or an unknown
    `mode`.

    Args:
        locale (str | Unset):  Default: 'en'.
        mode (ListSiteModeTemplatePreviewsMode | Unset):  Default:
            ListSiteModeTemplatePreviewsMode.COMING_SOON.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ListSiteModeTemplatePreviewsResponse200]
    """

    kwargs = _get_kwargs(
        locale=locale,
        mode=mode,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    locale: str | Unset = "en",
    mode: ListSiteModeTemplatePreviewsMode | Unset = ListSiteModeTemplatePreviewsMode.COMING_SOON,
) -> Error | ListSiteModeTemplatePreviewsResponse200 | None:
    """Every coming-soon / maintenance design, rendered, for the customer's visual picker.

     COMINGSOON r1: the same rendered set as the staff gallery, for any member who may view sites
    (`sites.view`). Used by the create-site form (no site exists yet) and the site's Coming soon and
    maintenance card. Static data; no tenant row is read. `422` for a malformed `locale` or an unknown
    `mode`.

    Args:
        locale (str | Unset):  Default: 'en'.
        mode (ListSiteModeTemplatePreviewsMode | Unset):  Default:
            ListSiteModeTemplatePreviewsMode.COMING_SOON.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ListSiteModeTemplatePreviewsResponse200
    """

    return sync_detailed(
        client=client,
        locale=locale,
        mode=mode,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    locale: str | Unset = "en",
    mode: ListSiteModeTemplatePreviewsMode | Unset = ListSiteModeTemplatePreviewsMode.COMING_SOON,
) -> Response[Error | ListSiteModeTemplatePreviewsResponse200]:
    """Every coming-soon / maintenance design, rendered, for the customer's visual picker.

     COMINGSOON r1: the same rendered set as the staff gallery, for any member who may view sites
    (`sites.view`). Used by the create-site form (no site exists yet) and the site's Coming soon and
    maintenance card. Static data; no tenant row is read. `422` for a malformed `locale` or an unknown
    `mode`.

    Args:
        locale (str | Unset):  Default: 'en'.
        mode (ListSiteModeTemplatePreviewsMode | Unset):  Default:
            ListSiteModeTemplatePreviewsMode.COMING_SOON.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ListSiteModeTemplatePreviewsResponse200]
    """

    kwargs = _get_kwargs(
        locale=locale,
        mode=mode,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    locale: str | Unset = "en",
    mode: ListSiteModeTemplatePreviewsMode | Unset = ListSiteModeTemplatePreviewsMode.COMING_SOON,
) -> Error | ListSiteModeTemplatePreviewsResponse200 | None:
    """Every coming-soon / maintenance design, rendered, for the customer's visual picker.

     COMINGSOON r1: the same rendered set as the staff gallery, for any member who may view sites
    (`sites.view`). Used by the create-site form (no site exists yet) and the site's Coming soon and
    maintenance card. Static data; no tenant row is read. `422` for a malformed `locale` or an unknown
    `mode`.

    Args:
        locale (str | Unset):  Default: 'en'.
        mode (ListSiteModeTemplatePreviewsMode | Unset):  Default:
            ListSiteModeTemplatePreviewsMode.COMING_SOON.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ListSiteModeTemplatePreviewsResponse200
    """

    return (
        await asyncio_detailed(
            client=client,
            locale=locale,
            mode=mode,
        )
    ).parsed
