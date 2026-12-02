from http import HTTPStatus
from typing import Any
from urllib.parse import quote

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.overage_ladder_version import OverageLadderVersion
from ...models.publish_overage_ladder_version_body import PublishOverageLadderVersionBody
from ...types import Response


def _get_kwargs(
    code: str,
    *,
    body: PublishOverageLadderVersionBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/admin/compute/overage-ladders/{code}/versions".format(
            code=quote(str(code), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | OverageLadderVersion | None:
    if response.status_code == 201:
        response_201 = OverageLadderVersion.from_dict(response.json())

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

    if response.status_code == 409:
        response_409 = Error.from_dict(response.json())

        return response_409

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
) -> Response[Error | OverageLadderVersion]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    code: str,
    *,
    client: AuthenticatedClient | Client,
    body: PublishOverageLadderVersionBody,
) -> Response[Error | OverageLadderVersion]:
    """Publish a new overage ladder version (staff).

     Publishes the thresholds, ceiling, poll interval and rates as the next version and makes it the one
    new metering periods price against. Requires staff + `billing.entitlement.manage`.

    ⛔ There is no endpoint that EDITS a version, and that is deliberate. A metering period pins the
    version it started under, so a machine halfway through a month finishes it on the rate it was quoted
    at; changing a live version would retroactively re-price traffic that has already been carried.

    `poll_interval_minutes` is the control that actually caps exposure. A threshold caps nothing on a
    fast link — a machine can burn a `$20` rung in minutes — so how often the meter looks decides how
    far past a rung it can get. It is re-read live on every sweep, so lowering it governs machines that
    are **already** accruing.

    `hard_ceiling_minor` is separate from the ladder and must be at or above the top rung. Crossing it
    stops the machine **even when every charge succeeded**: the provider bills us for the traffic in
    arrears regardless of whether the customer's card cleared, so a ladder alone extends unlimited
    credit to anybody who keeps paying.

    `extension_min_successes` and `extension_failure_lookback_hours` decide whether credit is extended
    past the top rung. Both are required together: a success count on its own promotes a customer who
    paid once and then charged back.

    `published_by` is taken from the authenticated principal and is never read from the body. **422**
    carries the validator's own message verbatim — it names the offending figure and says what is wrong
    with it ("the hard ceiling of 5000 is below the top rung of 10000, so that rung could never fire").

    Args:
        code (str):
        body (PublishOverageLadderVersionBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | OverageLadderVersion]
    """

    kwargs = _get_kwargs(
        code=code,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    code: str,
    *,
    client: AuthenticatedClient | Client,
    body: PublishOverageLadderVersionBody,
) -> Error | OverageLadderVersion | None:
    """Publish a new overage ladder version (staff).

     Publishes the thresholds, ceiling, poll interval and rates as the next version and makes it the one
    new metering periods price against. Requires staff + `billing.entitlement.manage`.

    ⛔ There is no endpoint that EDITS a version, and that is deliberate. A metering period pins the
    version it started under, so a machine halfway through a month finishes it on the rate it was quoted
    at; changing a live version would retroactively re-price traffic that has already been carried.

    `poll_interval_minutes` is the control that actually caps exposure. A threshold caps nothing on a
    fast link — a machine can burn a `$20` rung in minutes — so how often the meter looks decides how
    far past a rung it can get. It is re-read live on every sweep, so lowering it governs machines that
    are **already** accruing.

    `hard_ceiling_minor` is separate from the ladder and must be at or above the top rung. Crossing it
    stops the machine **even when every charge succeeded**: the provider bills us for the traffic in
    arrears regardless of whether the customer's card cleared, so a ladder alone extends unlimited
    credit to anybody who keeps paying.

    `extension_min_successes` and `extension_failure_lookback_hours` decide whether credit is extended
    past the top rung. Both are required together: a success count on its own promotes a customer who
    paid once and then charged back.

    `published_by` is taken from the authenticated principal and is never read from the body. **422**
    carries the validator's own message verbatim — it names the offending figure and says what is wrong
    with it ("the hard ceiling of 5000 is below the top rung of 10000, so that rung could never fire").

    Args:
        code (str):
        body (PublishOverageLadderVersionBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | OverageLadderVersion
    """

    return sync_detailed(
        code=code,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    code: str,
    *,
    client: AuthenticatedClient | Client,
    body: PublishOverageLadderVersionBody,
) -> Response[Error | OverageLadderVersion]:
    """Publish a new overage ladder version (staff).

     Publishes the thresholds, ceiling, poll interval and rates as the next version and makes it the one
    new metering periods price against. Requires staff + `billing.entitlement.manage`.

    ⛔ There is no endpoint that EDITS a version, and that is deliberate. A metering period pins the
    version it started under, so a machine halfway through a month finishes it on the rate it was quoted
    at; changing a live version would retroactively re-price traffic that has already been carried.

    `poll_interval_minutes` is the control that actually caps exposure. A threshold caps nothing on a
    fast link — a machine can burn a `$20` rung in minutes — so how often the meter looks decides how
    far past a rung it can get. It is re-read live on every sweep, so lowering it governs machines that
    are **already** accruing.

    `hard_ceiling_minor` is separate from the ladder and must be at or above the top rung. Crossing it
    stops the machine **even when every charge succeeded**: the provider bills us for the traffic in
    arrears regardless of whether the customer's card cleared, so a ladder alone extends unlimited
    credit to anybody who keeps paying.

    `extension_min_successes` and `extension_failure_lookback_hours` decide whether credit is extended
    past the top rung. Both are required together: a success count on its own promotes a customer who
    paid once and then charged back.

    `published_by` is taken from the authenticated principal and is never read from the body. **422**
    carries the validator's own message verbatim — it names the offending figure and says what is wrong
    with it ("the hard ceiling of 5000 is below the top rung of 10000, so that rung could never fire").

    Args:
        code (str):
        body (PublishOverageLadderVersionBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | OverageLadderVersion]
    """

    kwargs = _get_kwargs(
        code=code,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    code: str,
    *,
    client: AuthenticatedClient | Client,
    body: PublishOverageLadderVersionBody,
) -> Error | OverageLadderVersion | None:
    """Publish a new overage ladder version (staff).

     Publishes the thresholds, ceiling, poll interval and rates as the next version and makes it the one
    new metering periods price against. Requires staff + `billing.entitlement.manage`.

    ⛔ There is no endpoint that EDITS a version, and that is deliberate. A metering period pins the
    version it started under, so a machine halfway through a month finishes it on the rate it was quoted
    at; changing a live version would retroactively re-price traffic that has already been carried.

    `poll_interval_minutes` is the control that actually caps exposure. A threshold caps nothing on a
    fast link — a machine can burn a `$20` rung in minutes — so how often the meter looks decides how
    far past a rung it can get. It is re-read live on every sweep, so lowering it governs machines that
    are **already** accruing.

    `hard_ceiling_minor` is separate from the ladder and must be at or above the top rung. Crossing it
    stops the machine **even when every charge succeeded**: the provider bills us for the traffic in
    arrears regardless of whether the customer's card cleared, so a ladder alone extends unlimited
    credit to anybody who keeps paying.

    `extension_min_successes` and `extension_failure_lookback_hours` decide whether credit is extended
    past the top rung. Both are required together: a success count on its own promotes a customer who
    paid once and then charged back.

    `published_by` is taken from the authenticated principal and is never read from the body. **422**
    carries the validator's own message verbatim — it names the offending figure and says what is wrong
    with it ("the hard ceiling of 5000 is below the top rung of 10000, so that rung could never fire").

    Args:
        code (str):
        body (PublishOverageLadderVersionBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | OverageLadderVersion
    """

    return (
        await asyncio_detailed(
            code=code,
            client=client,
            body=body,
        )
    ).parsed
