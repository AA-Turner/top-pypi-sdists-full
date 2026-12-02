from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.get_platform_status_response_200 import GetPlatformStatusResponse200
from ...types import Response


def _get_kwargs() -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/platform/status",
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | GetPlatformStatusResponse200 | None:
    if response.status_code == 200:
        response_200 = GetPlatformStatusResponse200.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | GetPlatformStatusResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | GetPlatformStatusResponse200]:
    """Is anything wrong with the platform right now (staff).

     Everything firing right now, worst first, in the same plain English the alert e-mails carry - what
    happened, what it means, what to upgrade to, and how to check it. Requires staff +
    `platform.observability.read`.

    Read from **Alertmanager**, not Prometheus, and that is not interchangeable: PromQL sees an alert's
    labels, and every sentence a person reads is an annotation. A screen built on `ALERTS{}` could print
    `ZinnNodeCpuStealHigh` and nothing else.

    **Read-only on purpose.** There is no silence or acknowledge action here: muting an alert is a
    different authority from looking at one, and must not arrive as a side effect of a visibility
    feature.

    Two alerts never appear in the list. `Watchdog` always fires by design - it is the dead-man's switch
    that proves alerting is alive - so it becomes `pipeline_proven` instead, and its ABSENCE is what
    matters. `InfoInhibitor` is the mechanism the inhibit rules use, not an alert about anything.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | GetPlatformStatusResponse200]
    """

    kwargs = _get_kwargs()

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
) -> Error | GetPlatformStatusResponse200 | None:
    """Is anything wrong with the platform right now (staff).

     Everything firing right now, worst first, in the same plain English the alert e-mails carry - what
    happened, what it means, what to upgrade to, and how to check it. Requires staff +
    `platform.observability.read`.

    Read from **Alertmanager**, not Prometheus, and that is not interchangeable: PromQL sees an alert's
    labels, and every sentence a person reads is an annotation. A screen built on `ALERTS{}` could print
    `ZinnNodeCpuStealHigh` and nothing else.

    **Read-only on purpose.** There is no silence or acknowledge action here: muting an alert is a
    different authority from looking at one, and must not arrive as a side effect of a visibility
    feature.

    Two alerts never appear in the list. `Watchdog` always fires by design - it is the dead-man's switch
    that proves alerting is alive - so it becomes `pipeline_proven` instead, and its ABSENCE is what
    matters. `InfoInhibitor` is the mechanism the inhibit rules use, not an alert about anything.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | GetPlatformStatusResponse200
    """

    return sync_detailed(
        client=client,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | GetPlatformStatusResponse200]:
    """Is anything wrong with the platform right now (staff).

     Everything firing right now, worst first, in the same plain English the alert e-mails carry - what
    happened, what it means, what to upgrade to, and how to check it. Requires staff +
    `platform.observability.read`.

    Read from **Alertmanager**, not Prometheus, and that is not interchangeable: PromQL sees an alert's
    labels, and every sentence a person reads is an annotation. A screen built on `ALERTS{}` could print
    `ZinnNodeCpuStealHigh` and nothing else.

    **Read-only on purpose.** There is no silence or acknowledge action here: muting an alert is a
    different authority from looking at one, and must not arrive as a side effect of a visibility
    feature.

    Two alerts never appear in the list. `Watchdog` always fires by design - it is the dead-man's switch
    that proves alerting is alive - so it becomes `pipeline_proven` instead, and its ABSENCE is what
    matters. `InfoInhibitor` is the mechanism the inhibit rules use, not an alert about anything.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | GetPlatformStatusResponse200]
    """

    kwargs = _get_kwargs()

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
) -> Error | GetPlatformStatusResponse200 | None:
    """Is anything wrong with the platform right now (staff).

     Everything firing right now, worst first, in the same plain English the alert e-mails carry - what
    happened, what it means, what to upgrade to, and how to check it. Requires staff +
    `platform.observability.read`.

    Read from **Alertmanager**, not Prometheus, and that is not interchangeable: PromQL sees an alert's
    labels, and every sentence a person reads is an annotation. A screen built on `ALERTS{}` could print
    `ZinnNodeCpuStealHigh` and nothing else.

    **Read-only on purpose.** There is no silence or acknowledge action here: muting an alert is a
    different authority from looking at one, and must not arrive as a side effect of a visibility
    feature.

    Two alerts never appear in the list. `Watchdog` always fires by design - it is the dead-man's switch
    that proves alerting is alive - so it becomes `pipeline_proven` instead, and its ABSENCE is what
    matters. `InfoInhibitor` is the mechanism the inhibit rules use, not an alert about anything.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | GetPlatformStatusResponse200
    """

    return (
        await asyncio_detailed(
            client=client,
        )
    ).parsed
