from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.record_fleet_converge_result_body import RecordFleetConvergeResultBody
from ...models.record_fleet_converge_result_response_200 import RecordFleetConvergeResultResponse200
from ...models.record_fleet_converge_result_response_400 import RecordFleetConvergeResultResponse400
from ...types import Response


def _get_kwargs(
    *,
    body: RecordFleetConvergeResultBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/admin/fleet/converge-result",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | RecordFleetConvergeResultResponse200 | RecordFleetConvergeResultResponse400 | None:
    if response.status_code == 200:
        response_200 = RecordFleetConvergeResultResponse200.from_dict(response.json())

        return response_200

    if response.status_code == 400:
        response_400 = RecordFleetConvergeResultResponse400.from_dict(response.json())

        return response_400

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if response.status_code == 404:
        response_404 = Error.from_dict(response.json())

        return response_404

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | RecordFleetConvergeResultResponse200 | RecordFleetConvergeResultResponse400]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: RecordFleetConvergeResultBody,
) -> Response[Error | RecordFleetConvergeResultResponse200 | RecordFleetConvergeResultResponse400]:
    """Record what the automation just did to one box (the converge, or staff with fleet.manage).

     Stamps `last_converged_at`, `last_converge_note` and `last_converge_run_url` on one worker, so the
    admin fleet screen can answer *is the automation running against this box, and what did it do?*
    without anybody opening a workflow log.

    **Written for every box the automation REACHED, before its outcome is judged**, so a box that fails
    every time still shows a recent attempt rather than looking untouched. `ok` and `failed` are both
    recorded; only *never attempted* leaves the fields empty, and that is the state worth seeing.

    A note of exactly `ok` also resolves the OPEN converge ops alerts (`box-job:fleet-apply`, `box-
    job:worker-converge`) whose only failing box is this one, whichever converge path raised them (s1014
    CONVERGECLEAR).

    A hostname the engine does not know is a **404**, never a quiet 200 — the automation reporting about
    a box the fleet registry has never heard of is a real disagreement between the two, and swallowing
    it would re-create the divergence this pair exists to remove.

    **Auth: a GitHub Actions OIDC token from `worker-converge.yml`, or a staff member with
    `fleet.manage`** — the converge runs on the platform's own box since 2026-10-15 and reports as the
    staff verification identity; a staff write is audited (`fleet.converge_result.recorded`). This
    writes, so it is a separate grant from the read-only freshness view (`fleet.view` is refused).

    Args:
        body (RecordFleetConvergeResultBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | RecordFleetConvergeResultResponse200 | RecordFleetConvergeResultResponse400]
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
    body: RecordFleetConvergeResultBody,
) -> Error | RecordFleetConvergeResultResponse200 | RecordFleetConvergeResultResponse400 | None:
    """Record what the automation just did to one box (the converge, or staff with fleet.manage).

     Stamps `last_converged_at`, `last_converge_note` and `last_converge_run_url` on one worker, so the
    admin fleet screen can answer *is the automation running against this box, and what did it do?*
    without anybody opening a workflow log.

    **Written for every box the automation REACHED, before its outcome is judged**, so a box that fails
    every time still shows a recent attempt rather than looking untouched. `ok` and `failed` are both
    recorded; only *never attempted* leaves the fields empty, and that is the state worth seeing.

    A note of exactly `ok` also resolves the OPEN converge ops alerts (`box-job:fleet-apply`, `box-
    job:worker-converge`) whose only failing box is this one, whichever converge path raised them (s1014
    CONVERGECLEAR).

    A hostname the engine does not know is a **404**, never a quiet 200 — the automation reporting about
    a box the fleet registry has never heard of is a real disagreement between the two, and swallowing
    it would re-create the divergence this pair exists to remove.

    **Auth: a GitHub Actions OIDC token from `worker-converge.yml`, or a staff member with
    `fleet.manage`** — the converge runs on the platform's own box since 2026-10-15 and reports as the
    staff verification identity; a staff write is audited (`fleet.converge_result.recorded`). This
    writes, so it is a separate grant from the read-only freshness view (`fleet.view` is refused).

    Args:
        body (RecordFleetConvergeResultBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | RecordFleetConvergeResultResponse200 | RecordFleetConvergeResultResponse400
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: RecordFleetConvergeResultBody,
) -> Response[Error | RecordFleetConvergeResultResponse200 | RecordFleetConvergeResultResponse400]:
    """Record what the automation just did to one box (the converge, or staff with fleet.manage).

     Stamps `last_converged_at`, `last_converge_note` and `last_converge_run_url` on one worker, so the
    admin fleet screen can answer *is the automation running against this box, and what did it do?*
    without anybody opening a workflow log.

    **Written for every box the automation REACHED, before its outcome is judged**, so a box that fails
    every time still shows a recent attempt rather than looking untouched. `ok` and `failed` are both
    recorded; only *never attempted* leaves the fields empty, and that is the state worth seeing.

    A note of exactly `ok` also resolves the OPEN converge ops alerts (`box-job:fleet-apply`, `box-
    job:worker-converge`) whose only failing box is this one, whichever converge path raised them (s1014
    CONVERGECLEAR).

    A hostname the engine does not know is a **404**, never a quiet 200 — the automation reporting about
    a box the fleet registry has never heard of is a real disagreement between the two, and swallowing
    it would re-create the divergence this pair exists to remove.

    **Auth: a GitHub Actions OIDC token from `worker-converge.yml`, or a staff member with
    `fleet.manage`** — the converge runs on the platform's own box since 2026-10-15 and reports as the
    staff verification identity; a staff write is audited (`fleet.converge_result.recorded`). This
    writes, so it is a separate grant from the read-only freshness view (`fleet.view` is refused).

    Args:
        body (RecordFleetConvergeResultBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | RecordFleetConvergeResultResponse200 | RecordFleetConvergeResultResponse400]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: RecordFleetConvergeResultBody,
) -> Error | RecordFleetConvergeResultResponse200 | RecordFleetConvergeResultResponse400 | None:
    """Record what the automation just did to one box (the converge, or staff with fleet.manage).

     Stamps `last_converged_at`, `last_converge_note` and `last_converge_run_url` on one worker, so the
    admin fleet screen can answer *is the automation running against this box, and what did it do?*
    without anybody opening a workflow log.

    **Written for every box the automation REACHED, before its outcome is judged**, so a box that fails
    every time still shows a recent attempt rather than looking untouched. `ok` and `failed` are both
    recorded; only *never attempted* leaves the fields empty, and that is the state worth seeing.

    A note of exactly `ok` also resolves the OPEN converge ops alerts (`box-job:fleet-apply`, `box-
    job:worker-converge`) whose only failing box is this one, whichever converge path raised them (s1014
    CONVERGECLEAR).

    A hostname the engine does not know is a **404**, never a quiet 200 — the automation reporting about
    a box the fleet registry has never heard of is a real disagreement between the two, and swallowing
    it would re-create the divergence this pair exists to remove.

    **Auth: a GitHub Actions OIDC token from `worker-converge.yml`, or a staff member with
    `fleet.manage`** — the converge runs on the platform's own box since 2026-10-15 and reports as the
    staff verification identity; a staff write is audited (`fleet.converge_result.recorded`). This
    writes, so it is a separate grant from the read-only freshness view (`fleet.view` is refused).

    Args:
        body (RecordFleetConvergeResultBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | RecordFleetConvergeResultResponse200 | RecordFleetConvergeResultResponse400
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
