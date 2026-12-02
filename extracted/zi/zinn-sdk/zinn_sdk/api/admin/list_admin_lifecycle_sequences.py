from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.admin_lifecycle_sequence_list import AdminLifecycleSequenceList
from ...models.error import Error
from ...types import Response


def _get_kwargs() -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/lifecycle/sequences",
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> AdminLifecycleSequenceList | Error | None:
    if response.status_code == 200:
        response_200 = AdminLifecycleSequenceList.from_dict(response.json())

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
) -> Response[AdminLifecycleSequenceList | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[AdminLifecycleSequenceList | Error]:
    """Every lifecycle e-mail sequence — its switch, cadence and per-step totals.

     The always-on lifecycle sequences (docs/20 §5): the trial nurture for sign-ups with no trial and no
    purchase, the cross-sell, and the trial and free-plan journeys (§5.6: a trial with no site yet, a
    trial with a live site, the day before a trial ends, win-back after an unpaid end, free-product
    onboarding). Each sequence carries its admin switch (default OFF), the deploy kill switch, the
    frequency cap between different sequences, every step with its delay and on/off, per step the counts
    sent / delivered / opened / clicked / trial started / purchased / adopted / unsubscribed / bounced,
    and per product the same story. Every step and every catalogue product is present even at zero. Test
    sends never count. Requires staff + `campaigns.view`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminLifecycleSequenceList | Error]
    """

    kwargs = _get_kwargs()

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
) -> AdminLifecycleSequenceList | Error | None:
    """Every lifecycle e-mail sequence — its switch, cadence and per-step totals.

     The always-on lifecycle sequences (docs/20 §5): the trial nurture for sign-ups with no trial and no
    purchase, the cross-sell, and the trial and free-plan journeys (§5.6: a trial with no site yet, a
    trial with a live site, the day before a trial ends, win-back after an unpaid end, free-product
    onboarding). Each sequence carries its admin switch (default OFF), the deploy kill switch, the
    frequency cap between different sequences, every step with its delay and on/off, per step the counts
    sent / delivered / opened / clicked / trial started / purchased / adopted / unsubscribed / bounced,
    and per product the same story. Every step and every catalogue product is present even at zero. Test
    sends never count. Requires staff + `campaigns.view`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminLifecycleSequenceList | Error
    """

    return sync_detailed(
        client=client,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[AdminLifecycleSequenceList | Error]:
    """Every lifecycle e-mail sequence — its switch, cadence and per-step totals.

     The always-on lifecycle sequences (docs/20 §5): the trial nurture for sign-ups with no trial and no
    purchase, the cross-sell, and the trial and free-plan journeys (§5.6: a trial with no site yet, a
    trial with a live site, the day before a trial ends, win-back after an unpaid end, free-product
    onboarding). Each sequence carries its admin switch (default OFF), the deploy kill switch, the
    frequency cap between different sequences, every step with its delay and on/off, per step the counts
    sent / delivered / opened / clicked / trial started / purchased / adopted / unsubscribed / bounced,
    and per product the same story. Every step and every catalogue product is present even at zero. Test
    sends never count. Requires staff + `campaigns.view`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminLifecycleSequenceList | Error]
    """

    kwargs = _get_kwargs()

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
) -> AdminLifecycleSequenceList | Error | None:
    """Every lifecycle e-mail sequence — its switch, cadence and per-step totals.

     The always-on lifecycle sequences (docs/20 §5): the trial nurture for sign-ups with no trial and no
    purchase, the cross-sell, and the trial and free-plan journeys (§5.6: a trial with no site yet, a
    trial with a live site, the day before a trial ends, win-back after an unpaid end, free-product
    onboarding). Each sequence carries its admin switch (default OFF), the deploy kill switch, the
    frequency cap between different sequences, every step with its delay and on/off, per step the counts
    sent / delivered / opened / clicked / trial started / purchased / adopted / unsubscribed / bounced,
    and per product the same story. Every step and every catalogue product is present even at zero. Test
    sends never count. Requires staff + `campaigns.view`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminLifecycleSequenceList | Error
    """

    return (
        await asyncio_detailed(
            client=client,
        )
    ).parsed
