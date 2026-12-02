from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.ads_saved_view_input import AdsSavedViewInput
from ...models.create_ads_saved_view_response_201 import CreateAdsSavedViewResponse201
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    *,
    body: AdsSavedViewInput,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/ads/analytics/views",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> CreateAdsSavedViewResponse201 | Error | None:
    if response.status_code == 201:
        response_201 = CreateAdsSavedViewResponse201.from_dict(response.json())

        return response_201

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

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[CreateAdsSavedViewResponse201 | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: AdsSavedViewInput,
) -> Response[CreateAdsSavedViewResponse201 | Error]:
    """Save the current analytics view under a name (za-286).

     Gated on `ads.view`; scheduling its e-mail (`mail_cadence`, `mail_recipients`) needs `ads.manage`
    (`422 viewMailManage`). Audit action `ads.saved_view.save`. `params` is validated by the analytics
    filters themselves, so a view never stores a filter the page would refuse (`422 savedView` naming
    the field). A name already used in the organisation answers `422 viewNameTaken`. Recipients are user
    ids of MEMBERS of the organisation (`GET /v1/ads/analytics/views/recipients`), at most 20, else `422
    viewRecipients`.

    Args:
        body (AdsSavedViewInput):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[CreateAdsSavedViewResponse201 | Error]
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
    body: AdsSavedViewInput,
) -> CreateAdsSavedViewResponse201 | Error | None:
    """Save the current analytics view under a name (za-286).

     Gated on `ads.view`; scheduling its e-mail (`mail_cadence`, `mail_recipients`) needs `ads.manage`
    (`422 viewMailManage`). Audit action `ads.saved_view.save`. `params` is validated by the analytics
    filters themselves, so a view never stores a filter the page would refuse (`422 savedView` naming
    the field). A name already used in the organisation answers `422 viewNameTaken`. Recipients are user
    ids of MEMBERS of the organisation (`GET /v1/ads/analytics/views/recipients`), at most 20, else `422
    viewRecipients`.

    Args:
        body (AdsSavedViewInput):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        CreateAdsSavedViewResponse201 | Error
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: AdsSavedViewInput,
) -> Response[CreateAdsSavedViewResponse201 | Error]:
    """Save the current analytics view under a name (za-286).

     Gated on `ads.view`; scheduling its e-mail (`mail_cadence`, `mail_recipients`) needs `ads.manage`
    (`422 viewMailManage`). Audit action `ads.saved_view.save`. `params` is validated by the analytics
    filters themselves, so a view never stores a filter the page would refuse (`422 savedView` naming
    the field). A name already used in the organisation answers `422 viewNameTaken`. Recipients are user
    ids of MEMBERS of the organisation (`GET /v1/ads/analytics/views/recipients`), at most 20, else `422
    viewRecipients`.

    Args:
        body (AdsSavedViewInput):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[CreateAdsSavedViewResponse201 | Error]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: AdsSavedViewInput,
) -> CreateAdsSavedViewResponse201 | Error | None:
    """Save the current analytics view under a name (za-286).

     Gated on `ads.view`; scheduling its e-mail (`mail_cadence`, `mail_recipients`) needs `ads.manage`
    (`422 viewMailManage`). Audit action `ads.saved_view.save`. `params` is validated by the analytics
    filters themselves, so a view never stores a filter the page would refuse (`422 savedView` naming
    the field). A name already used in the organisation answers `422 viewNameTaken`. Recipients are user
    ids of MEMBERS of the organisation (`GET /v1/ads/analytics/views/recipients`), at most 20, else `422
    viewRecipients`.

    Args:
        body (AdsSavedViewInput):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        CreateAdsSavedViewResponse201 | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
