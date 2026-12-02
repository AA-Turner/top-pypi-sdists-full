from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.report_trial_guest_body import ReportTrialGuestBody
from ...models.report_trial_guest_response_200 import ReportTrialGuestResponse200
from ...types import Response


def _get_kwargs(
    *,
    body: ReportTrialGuestBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/compute/guest-reports",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | ReportTrialGuestResponse200 | None:
    if response.status_code == 200:
        response_200 = ReportTrialGuestResponse200.from_dict(response.json())

        return response_200

    if response.status_code == 400:
        response_400 = Error.from_dict(response.json())

        return response_400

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


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | ReportTrialGuestResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: ReportTrialGuestBody,
) -> Response[Error | ReportTrialGuestResponse200]:
    """A trial-credit machine's own load report (machine-to-engine).

     TRIALFIX bug 4 (docs/1124 §mining watch). Called every 5 minutes by a timer installed at build on a
    server paid for by the trial credit alone, never by a person. The `Authorization: Bearer <token>`
    header carries the per-machine token minted at build (stored as a SHA-256 digest only); there is no
    session. One row per machine per 5-minute bucket (a repeat in the same bucket replaces it); `401`
    for an unknown token. The engine suspends only when sustained full CPU AND mining-pool connections
    are seen together; either alone, or a reporter gone silent, only alerts staff. Throttled `guest-
    report` 60/min. DAY-0466: the same timer is installed on every machine built on a supplier that
    publishes no CPU, memory or disk series from outside the guest; its readings answer `GET
    /v1/compute/servers/{serverId}/metrics` for that machine. The mining-pool count is reported only by
    a trial-credit machine.

    Args:
        body (ReportTrialGuestBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ReportTrialGuestResponse200]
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
    body: ReportTrialGuestBody,
) -> Error | ReportTrialGuestResponse200 | None:
    """A trial-credit machine's own load report (machine-to-engine).

     TRIALFIX bug 4 (docs/1124 §mining watch). Called every 5 minutes by a timer installed at build on a
    server paid for by the trial credit alone, never by a person. The `Authorization: Bearer <token>`
    header carries the per-machine token minted at build (stored as a SHA-256 digest only); there is no
    session. One row per machine per 5-minute bucket (a repeat in the same bucket replaces it); `401`
    for an unknown token. The engine suspends only when sustained full CPU AND mining-pool connections
    are seen together; either alone, or a reporter gone silent, only alerts staff. Throttled `guest-
    report` 60/min. DAY-0466: the same timer is installed on every machine built on a supplier that
    publishes no CPU, memory or disk series from outside the guest; its readings answer `GET
    /v1/compute/servers/{serverId}/metrics` for that machine. The mining-pool count is reported only by
    a trial-credit machine.

    Args:
        body (ReportTrialGuestBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ReportTrialGuestResponse200
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: ReportTrialGuestBody,
) -> Response[Error | ReportTrialGuestResponse200]:
    """A trial-credit machine's own load report (machine-to-engine).

     TRIALFIX bug 4 (docs/1124 §mining watch). Called every 5 minutes by a timer installed at build on a
    server paid for by the trial credit alone, never by a person. The `Authorization: Bearer <token>`
    header carries the per-machine token minted at build (stored as a SHA-256 digest only); there is no
    session. One row per machine per 5-minute bucket (a repeat in the same bucket replaces it); `401`
    for an unknown token. The engine suspends only when sustained full CPU AND mining-pool connections
    are seen together; either alone, or a reporter gone silent, only alerts staff. Throttled `guest-
    report` 60/min. DAY-0466: the same timer is installed on every machine built on a supplier that
    publishes no CPU, memory or disk series from outside the guest; its readings answer `GET
    /v1/compute/servers/{serverId}/metrics` for that machine. The mining-pool count is reported only by
    a trial-credit machine.

    Args:
        body (ReportTrialGuestBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ReportTrialGuestResponse200]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: ReportTrialGuestBody,
) -> Error | ReportTrialGuestResponse200 | None:
    """A trial-credit machine's own load report (machine-to-engine).

     TRIALFIX bug 4 (docs/1124 §mining watch). Called every 5 minutes by a timer installed at build on a
    server paid for by the trial credit alone, never by a person. The `Authorization: Bearer <token>`
    header carries the per-machine token minted at build (stored as a SHA-256 digest only); there is no
    session. One row per machine per 5-minute bucket (a repeat in the same bucket replaces it); `401`
    for an unknown token. The engine suspends only when sustained full CPU AND mining-pool connections
    are seen together; either alone, or a reporter gone silent, only alerts staff. Throttled `guest-
    report` 60/min. DAY-0466: the same timer is installed on every machine built on a supplier that
    publishes no CPU, memory or disk series from outside the guest; its readings answer `GET
    /v1/compute/servers/{serverId}/metrics` for that machine. The mining-pool count is reported only by
    a trial-credit machine.

    Args:
        body (ReportTrialGuestBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ReportTrialGuestResponse200
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
