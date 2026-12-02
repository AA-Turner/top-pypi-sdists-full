from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.admin_surveys import AdminSurveys
from ...models.error import Error
from ...types import Response


def _get_kwargs() -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/surveys",
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> AdminSurveys | Error | None:
    if response.status_code == 200:
        response_200 = AdminSurveys.from_dict(response.json())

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
) -> Response[AdminSurveys | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[AdminSurveys | Error]:
    """Every configured survey, with OUR answer count on each.

     ⚖️ Owner, 2026-08-26: *"what ones have you actually confgired"*.

    ⛔ The answer count is read from our own rows, never from the vendor's. §2.52's detector is two
    counts of the same thing that disagree and are both right — and these two genuinely do, because an
    ad-blocker eats the vendor's copy while ours arrives over our own API. The list, the results panel
    and the CSV read one producer. Requires staff + `analytics.view`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminSurveys | Error]
    """

    kwargs = _get_kwargs()

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
) -> AdminSurveys | Error | None:
    """Every configured survey, with OUR answer count on each.

     ⚖️ Owner, 2026-08-26: *"what ones have you actually confgired"*.

    ⛔ The answer count is read from our own rows, never from the vendor's. §2.52's detector is two
    counts of the same thing that disagree and are both right — and these two genuinely do, because an
    ad-blocker eats the vendor's copy while ours arrives over our own API. The list, the results panel
    and the CSV read one producer. Requires staff + `analytics.view`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminSurveys | Error
    """

    return sync_detailed(
        client=client,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[AdminSurveys | Error]:
    """Every configured survey, with OUR answer count on each.

     ⚖️ Owner, 2026-08-26: *"what ones have you actually confgired"*.

    ⛔ The answer count is read from our own rows, never from the vendor's. §2.52's detector is two
    counts of the same thing that disagree and are both right — and these two genuinely do, because an
    ad-blocker eats the vendor's copy while ours arrives over our own API. The list, the results panel
    and the CSV read one producer. Requires staff + `analytics.view`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminSurveys | Error]
    """

    kwargs = _get_kwargs()

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
) -> AdminSurveys | Error | None:
    """Every configured survey, with OUR answer count on each.

     ⚖️ Owner, 2026-08-26: *"what ones have you actually confgired"*.

    ⛔ The answer count is read from our own rows, never from the vendor's. §2.52's detector is two
    counts of the same thing that disagree and are both right — and these two genuinely do, because an
    ad-blocker eats the vendor's copy while ours arrives over our own API. The list, the results panel
    and the CSV read one producer. Requires staff + `analytics.view`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminSurveys | Error
    """

    return (
        await asyncio_detailed(
            client=client,
        )
    ).parsed
