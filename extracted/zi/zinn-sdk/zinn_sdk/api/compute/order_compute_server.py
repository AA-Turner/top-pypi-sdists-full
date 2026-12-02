from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.compute_server import ComputeServer
from ...models.error import Error
from ...models.order_compute_server_request import OrderComputeServerRequest
from ...types import Response


def _get_kwargs(
    *,
    body: OrderComputeServerRequest,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/compute/servers",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> ComputeServer | Error | None:
    if response.status_code == 202:
        response_202 = ComputeServer.from_dict(response.json())

        return response_202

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

    if response.status_code == 503:
        response_503 = Error.from_dict(response.json())

        return response_503

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[ComputeServer | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: OrderComputeServerRequest,
) -> Response[ComputeServer | Error]:
    """Order a server.

     Buys a machine. `202` and the pending server: the purchase is durable and runs off the request path
    as a Temporal workflow (§2.9), so the client polls the returned server until `status` leaves
    `provisioning`.

    ⛔ **The row is written first and the workflow started second.** The reverse would mean a workflow
    whose row does not exist yet, and its first activity would fail on a race it can never win. The
    row's id is also the workflow id and the machine's name at the provider, which is what makes the
    whole path idempotent. If the workflow service cannot be reached the order is refused `503` with
    nothing charged — an acceptance is never fabricated, because the customer would watch a spinner for
    a server that was never ordered and then order it again.

    Send either `spec` or `plan_code`; neither is `422`, not a `500`. `org_id` is required only of a
    caller who belongs to more than one organisation, and naming one they cannot create in is `403`. A
    size, zone or disk/bandwidth pair the provider does not offer, or a name already taken, is `422` in
    our wording. Requires `sites.view` **and** `billing.entitlement.manage` — ⛔ **not** `sites.create`,
    which is what this was until #1682. Ordering a machine charges Zinn®'s reseller balance immediately
    and bills nobody, so it is deliberately a STAFF key; `sites.create` is held by the customer `dev`
    role.

    Args:
        body (OrderComputeServerRequest): ⛔ Shape only. Everything that decides whether the
            provider would accept the order — the provider, the zone, the size, the disk/bandwidth
            pair — is validated in the engine, because those rules must hold for a workflow activity
            and a management command too, and the sentence a customer reads must be the same whichever
            door they came through.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ComputeServer | Error]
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
    body: OrderComputeServerRequest,
) -> ComputeServer | Error | None:
    """Order a server.

     Buys a machine. `202` and the pending server: the purchase is durable and runs off the request path
    as a Temporal workflow (§2.9), so the client polls the returned server until `status` leaves
    `provisioning`.

    ⛔ **The row is written first and the workflow started second.** The reverse would mean a workflow
    whose row does not exist yet, and its first activity would fail on a race it can never win. The
    row's id is also the workflow id and the machine's name at the provider, which is what makes the
    whole path idempotent. If the workflow service cannot be reached the order is refused `503` with
    nothing charged — an acceptance is never fabricated, because the customer would watch a spinner for
    a server that was never ordered and then order it again.

    Send either `spec` or `plan_code`; neither is `422`, not a `500`. `org_id` is required only of a
    caller who belongs to more than one organisation, and naming one they cannot create in is `403`. A
    size, zone or disk/bandwidth pair the provider does not offer, or a name already taken, is `422` in
    our wording. Requires `sites.view` **and** `billing.entitlement.manage` — ⛔ **not** `sites.create`,
    which is what this was until #1682. Ordering a machine charges Zinn®'s reseller balance immediately
    and bills nobody, so it is deliberately a STAFF key; `sites.create` is held by the customer `dev`
    role.

    Args:
        body (OrderComputeServerRequest): ⛔ Shape only. Everything that decides whether the
            provider would accept the order — the provider, the zone, the size, the disk/bandwidth
            pair — is validated in the engine, because those rules must hold for a workflow activity
            and a management command too, and the sentence a customer reads must be the same whichever
            door they came through.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ComputeServer | Error
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: OrderComputeServerRequest,
) -> Response[ComputeServer | Error]:
    """Order a server.

     Buys a machine. `202` and the pending server: the purchase is durable and runs off the request path
    as a Temporal workflow (§2.9), so the client polls the returned server until `status` leaves
    `provisioning`.

    ⛔ **The row is written first and the workflow started second.** The reverse would mean a workflow
    whose row does not exist yet, and its first activity would fail on a race it can never win. The
    row's id is also the workflow id and the machine's name at the provider, which is what makes the
    whole path idempotent. If the workflow service cannot be reached the order is refused `503` with
    nothing charged — an acceptance is never fabricated, because the customer would watch a spinner for
    a server that was never ordered and then order it again.

    Send either `spec` or `plan_code`; neither is `422`, not a `500`. `org_id` is required only of a
    caller who belongs to more than one organisation, and naming one they cannot create in is `403`. A
    size, zone or disk/bandwidth pair the provider does not offer, or a name already taken, is `422` in
    our wording. Requires `sites.view` **and** `billing.entitlement.manage` — ⛔ **not** `sites.create`,
    which is what this was until #1682. Ordering a machine charges Zinn®'s reseller balance immediately
    and bills nobody, so it is deliberately a STAFF key; `sites.create` is held by the customer `dev`
    role.

    Args:
        body (OrderComputeServerRequest): ⛔ Shape only. Everything that decides whether the
            provider would accept the order — the provider, the zone, the size, the disk/bandwidth
            pair — is validated in the engine, because those rules must hold for a workflow activity
            and a management command too, and the sentence a customer reads must be the same whichever
            door they came through.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ComputeServer | Error]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: OrderComputeServerRequest,
) -> ComputeServer | Error | None:
    """Order a server.

     Buys a machine. `202` and the pending server: the purchase is durable and runs off the request path
    as a Temporal workflow (§2.9), so the client polls the returned server until `status` leaves
    `provisioning`.

    ⛔ **The row is written first and the workflow started second.** The reverse would mean a workflow
    whose row does not exist yet, and its first activity would fail on a race it can never win. The
    row's id is also the workflow id and the machine's name at the provider, which is what makes the
    whole path idempotent. If the workflow service cannot be reached the order is refused `503` with
    nothing charged — an acceptance is never fabricated, because the customer would watch a spinner for
    a server that was never ordered and then order it again.

    Send either `spec` or `plan_code`; neither is `422`, not a `500`. `org_id` is required only of a
    caller who belongs to more than one organisation, and naming one they cannot create in is `403`. A
    size, zone or disk/bandwidth pair the provider does not offer, or a name already taken, is `422` in
    our wording. Requires `sites.view` **and** `billing.entitlement.manage` — ⛔ **not** `sites.create`,
    which is what this was until #1682. Ordering a machine charges Zinn®'s reseller balance immediately
    and bills nobody, so it is deliberately a STAFF key; `sites.create` is held by the customer `dev`
    role.

    Args:
        body (OrderComputeServerRequest): ⛔ Shape only. Everything that decides whether the
            provider would accept the order — the provider, the zone, the size, the disk/bandwidth
            pair — is validated in the engine, because those rules must hold for a workflow activity
            and a management command too, and the sentence a customer reads must be the same whichever
            door they came through.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ComputeServer | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
