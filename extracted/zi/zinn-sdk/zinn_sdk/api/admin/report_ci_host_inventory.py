from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.ci_host_inventory_accepted import CiHostInventoryAccepted
from ...models.ci_host_inventory_input import CiHostInventoryInput
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    *,
    body: CiHostInventoryInput,
    x_zinn_timestamp: str,
    x_zinn_signature: str,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}
    headers["X-Zinn-Timestamp"] = str(x_zinn_timestamp)

    headers["X-Zinn-Signature"] = str(x_zinn_signature)

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/ci-fleet/inventory",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> CiHostInventoryAccepted | Error | None:
    if response.status_code == 202:
        response_202 = CiHostInventoryAccepted.from_dict(response.json())

        return response_202

    if response.status_code == 400:
        response_400 = Error.from_dict(response.json())

        return response_400

    if response.status_code == 503:
        response_503 = Error.from_dict(response.json())

        return response_503

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[CiHostInventoryAccepted | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: CiHostInventoryInput,
    x_zinn_timestamp: str,
    x_zinn_signature: str,
) -> Response[CiHostInventoryAccepted | Error]:
    """One CI runner box reporting what it is RUNNING (HMAC-signed).

     Written by `zinn-ci-health-report.timer` on each CI box, at most hourly, **after** the capacity
    report at `/v1/ci-fleet/report` has already been sent. Same box, same HMAC scheme, a different
    question — and a different endpoint so that the capacity door, which is the signal somebody is woken
    for, keeps its own tight body bound and cannot be delayed or masked by this one.

    ⚖️ Owner, 2026-08-28: *"in admin for each server and worker we should see exactly what versions of
    what they are running too and when last updated etc"*. A standalone host is a trusted box holding
    production credentials, so its patch level is a security property rather than housekeeping.

    ⛔ `available_known` is a fact about the RUN, not about any component. `false` means the box could
    not read its own repositories this time, and the engine then leaves every stored `available_version`
    **untouched** — because a fully current box and a box whose `apt` lists could not be read both offer
    nothing, and overwriting one with a blank would manufacture "nothing to install" out of "we did not
    ask".

    ⛔ A component the box could not read is OMITTED, never sent with an empty version. The engine never
    deletes a row on absence, so an omitted component visibly goes stale instead of silently
    disappearing. A document naming no component this platform models is refused with `400`, never
    accepted as an empty box.

    Args:
        x_zinn_timestamp (str):
        x_zinn_signature (str):
        body (CiHostInventoryInput): The same document shape the worker collector
            (`zinn_inventory.py`) produces, so one ingest serves every estate and a rule fixed in it
            is fixed for all four at once.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[CiHostInventoryAccepted | Error]
    """

    kwargs = _get_kwargs(
        body=body,
        x_zinn_timestamp=x_zinn_timestamp,
        x_zinn_signature=x_zinn_signature,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    body: CiHostInventoryInput,
    x_zinn_timestamp: str,
    x_zinn_signature: str,
) -> CiHostInventoryAccepted | Error | None:
    """One CI runner box reporting what it is RUNNING (HMAC-signed).

     Written by `zinn-ci-health-report.timer` on each CI box, at most hourly, **after** the capacity
    report at `/v1/ci-fleet/report` has already been sent. Same box, same HMAC scheme, a different
    question — and a different endpoint so that the capacity door, which is the signal somebody is woken
    for, keeps its own tight body bound and cannot be delayed or masked by this one.

    ⚖️ Owner, 2026-08-28: *"in admin for each server and worker we should see exactly what versions of
    what they are running too and when last updated etc"*. A standalone host is a trusted box holding
    production credentials, so its patch level is a security property rather than housekeeping.

    ⛔ `available_known` is a fact about the RUN, not about any component. `false` means the box could
    not read its own repositories this time, and the engine then leaves every stored `available_version`
    **untouched** — because a fully current box and a box whose `apt` lists could not be read both offer
    nothing, and overwriting one with a blank would manufacture "nothing to install" out of "we did not
    ask".

    ⛔ A component the box could not read is OMITTED, never sent with an empty version. The engine never
    deletes a row on absence, so an omitted component visibly goes stale instead of silently
    disappearing. A document naming no component this platform models is refused with `400`, never
    accepted as an empty box.

    Args:
        x_zinn_timestamp (str):
        x_zinn_signature (str):
        body (CiHostInventoryInput): The same document shape the worker collector
            (`zinn_inventory.py`) produces, so one ingest serves every estate and a rule fixed in it
            is fixed for all four at once.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        CiHostInventoryAccepted | Error
    """

    return sync_detailed(
        client=client,
        body=body,
        x_zinn_timestamp=x_zinn_timestamp,
        x_zinn_signature=x_zinn_signature,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: CiHostInventoryInput,
    x_zinn_timestamp: str,
    x_zinn_signature: str,
) -> Response[CiHostInventoryAccepted | Error]:
    """One CI runner box reporting what it is RUNNING (HMAC-signed).

     Written by `zinn-ci-health-report.timer` on each CI box, at most hourly, **after** the capacity
    report at `/v1/ci-fleet/report` has already been sent. Same box, same HMAC scheme, a different
    question — and a different endpoint so that the capacity door, which is the signal somebody is woken
    for, keeps its own tight body bound and cannot be delayed or masked by this one.

    ⚖️ Owner, 2026-08-28: *"in admin for each server and worker we should see exactly what versions of
    what they are running too and when last updated etc"*. A standalone host is a trusted box holding
    production credentials, so its patch level is a security property rather than housekeeping.

    ⛔ `available_known` is a fact about the RUN, not about any component. `false` means the box could
    not read its own repositories this time, and the engine then leaves every stored `available_version`
    **untouched** — because a fully current box and a box whose `apt` lists could not be read both offer
    nothing, and overwriting one with a blank would manufacture "nothing to install" out of "we did not
    ask".

    ⛔ A component the box could not read is OMITTED, never sent with an empty version. The engine never
    deletes a row on absence, so an omitted component visibly goes stale instead of silently
    disappearing. A document naming no component this platform models is refused with `400`, never
    accepted as an empty box.

    Args:
        x_zinn_timestamp (str):
        x_zinn_signature (str):
        body (CiHostInventoryInput): The same document shape the worker collector
            (`zinn_inventory.py`) produces, so one ingest serves every estate and a rule fixed in it
            is fixed for all four at once.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[CiHostInventoryAccepted | Error]
    """

    kwargs = _get_kwargs(
        body=body,
        x_zinn_timestamp=x_zinn_timestamp,
        x_zinn_signature=x_zinn_signature,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: CiHostInventoryInput,
    x_zinn_timestamp: str,
    x_zinn_signature: str,
) -> CiHostInventoryAccepted | Error | None:
    """One CI runner box reporting what it is RUNNING (HMAC-signed).

     Written by `zinn-ci-health-report.timer` on each CI box, at most hourly, **after** the capacity
    report at `/v1/ci-fleet/report` has already been sent. Same box, same HMAC scheme, a different
    question — and a different endpoint so that the capacity door, which is the signal somebody is woken
    for, keeps its own tight body bound and cannot be delayed or masked by this one.

    ⚖️ Owner, 2026-08-28: *"in admin for each server and worker we should see exactly what versions of
    what they are running too and when last updated etc"*. A standalone host is a trusted box holding
    production credentials, so its patch level is a security property rather than housekeeping.

    ⛔ `available_known` is a fact about the RUN, not about any component. `false` means the box could
    not read its own repositories this time, and the engine then leaves every stored `available_version`
    **untouched** — because a fully current box and a box whose `apt` lists could not be read both offer
    nothing, and overwriting one with a blank would manufacture "nothing to install" out of "we did not
    ask".

    ⛔ A component the box could not read is OMITTED, never sent with an empty version. The engine never
    deletes a row on absence, so an omitted component visibly goes stale instead of silently
    disappearing. A document naming no component this platform models is refused with `400`, never
    accepted as an empty box.

    Args:
        x_zinn_timestamp (str):
        x_zinn_signature (str):
        body (CiHostInventoryInput): The same document shape the worker collector
            (`zinn_inventory.py`) produces, so one ingest serves every estate and a rule fixed in it
            is fixed for all four at once.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        CiHostInventoryAccepted | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
            x_zinn_timestamp=x_zinn_timestamp,
            x_zinn_signature=x_zinn_signature,
        )
    ).parsed
