from http import HTTPStatus
from typing import Any
from urllib.parse import quote

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.list_overage_ladder_versions_response_200 import ListOverageLadderVersionsResponse200
from ...types import Response


def _get_kwargs(
    code: str,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/compute/overage-ladders/{code}/versions".format(
            code=quote(str(code), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | ListOverageLadderVersionsResponse200 | None:
    if response.status_code == 200:
        response_200 = ListOverageLadderVersionsResponse200.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if response.status_code == 404:
        response_404 = Error.from_dict(response.json())

        return response_404

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | ListOverageLadderVersionsResponse200]:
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
) -> Response[Error | ListOverageLadderVersionsResponse200]:
    """Who changed this overage ladder, when, and why (staff).

     The full version history, newest first. Requires staff + `billing.entitlement.manage`.

    This is an **audit trail, not a debug view**: a ladder decides at what point a paying customer's
    machine is charged and, past the hard ceiling, stopped. `published_by` and `publish_reason` are the
    answer to a support escalation. Versions are immutable, so a machine that started a month under one
    rate finishes it under that rate and nothing here can be rewritten after the fact.

    A version whose `published_by` is `system:fx-derivation` was **derived**, not chosen: the engine
    converts the GBP ladder into every currency it sells in on the hourly FX refresh, because a ladder
    resolves by currency row and a currency with no row is metered and charged nothing. A derived
    version is a **default**, so publishing a version here takes that currency off derivation
    permanently — later refreshes leave an operator-published ladder alone.

    Args:
        code (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ListOverageLadderVersionsResponse200]
    """

    kwargs = _get_kwargs(
        code=code,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    code: str,
    *,
    client: AuthenticatedClient | Client,
) -> Error | ListOverageLadderVersionsResponse200 | None:
    """Who changed this overage ladder, when, and why (staff).

     The full version history, newest first. Requires staff + `billing.entitlement.manage`.

    This is an **audit trail, not a debug view**: a ladder decides at what point a paying customer's
    machine is charged and, past the hard ceiling, stopped. `published_by` and `publish_reason` are the
    answer to a support escalation. Versions are immutable, so a machine that started a month under one
    rate finishes it under that rate and nothing here can be rewritten after the fact.

    A version whose `published_by` is `system:fx-derivation` was **derived**, not chosen: the engine
    converts the GBP ladder into every currency it sells in on the hourly FX refresh, because a ladder
    resolves by currency row and a currency with no row is metered and charged nothing. A derived
    version is a **default**, so publishing a version here takes that currency off derivation
    permanently — later refreshes leave an operator-published ladder alone.

    Args:
        code (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ListOverageLadderVersionsResponse200
    """

    return sync_detailed(
        code=code,
        client=client,
    ).parsed


async def asyncio_detailed(
    code: str,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | ListOverageLadderVersionsResponse200]:
    """Who changed this overage ladder, when, and why (staff).

     The full version history, newest first. Requires staff + `billing.entitlement.manage`.

    This is an **audit trail, not a debug view**: a ladder decides at what point a paying customer's
    machine is charged and, past the hard ceiling, stopped. `published_by` and `publish_reason` are the
    answer to a support escalation. Versions are immutable, so a machine that started a month under one
    rate finishes it under that rate and nothing here can be rewritten after the fact.

    A version whose `published_by` is `system:fx-derivation` was **derived**, not chosen: the engine
    converts the GBP ladder into every currency it sells in on the hourly FX refresh, because a ladder
    resolves by currency row and a currency with no row is metered and charged nothing. A derived
    version is a **default**, so publishing a version here takes that currency off derivation
    permanently — later refreshes leave an operator-published ladder alone.

    Args:
        code (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ListOverageLadderVersionsResponse200]
    """

    kwargs = _get_kwargs(
        code=code,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    code: str,
    *,
    client: AuthenticatedClient | Client,
) -> Error | ListOverageLadderVersionsResponse200 | None:
    """Who changed this overage ladder, when, and why (staff).

     The full version history, newest first. Requires staff + `billing.entitlement.manage`.

    This is an **audit trail, not a debug view**: a ladder decides at what point a paying customer's
    machine is charged and, past the hard ceiling, stopped. `published_by` and `publish_reason` are the
    answer to a support escalation. Versions are immutable, so a machine that started a month under one
    rate finishes it under that rate and nothing here can be rewritten after the fact.

    A version whose `published_by` is `system:fx-derivation` was **derived**, not chosen: the engine
    converts the GBP ladder into every currency it sells in on the hourly FX refresh, because a ladder
    resolves by currency row and a currency with no row is metered and charged nothing. A derived
    version is a **default**, so publishing a version here takes that currency off derivation
    permanently — later refreshes leave an operator-published ladder alone.

    Args:
        code (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ListOverageLadderVersionsResponse200
    """

    return (
        await asyncio_detailed(
            code=code,
            client=client,
        )
    ).parsed
