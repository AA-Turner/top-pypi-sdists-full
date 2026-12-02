from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.get_ads_scorecard_response_200 import GetAdsScorecardResponse200
from ...types import Response


def _get_kwargs(
    connection_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/ads/connections/{connection_id}/scorecard".format(
            connection_id=quote(str(connection_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | GetAdsScorecardResponse200 | None:
    if response.status_code == 200:
        response_200 = GetAdsScorecardResponse200.from_dict(response.json())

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
) -> Response[Error | GetAdsScorecardResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    connection_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | GetAdsScorecardResponse200]:
    """Did each automatic change do what it said? The 14-day scorecard (za-214).

     Gated on `ads.view`. Every automatic change of the last 30 days, newest first (at most 500), read
    from the rows the daily scorecard stored (docs/1006 §42) — never a network call in the request. Each
    change states its expected effect when it is made (`expected`: the metric, the direction, the size
    it should move by, the harm that counts as worse, the 14-day window); 14 days on the scorecard
    measures the 14 days after against the 14 days before on its campaign — first-party outcomes where
    we have them (`basis: first_party`), else the ad network's own conversions (`basis: google`).
    Outcomes are thousandths, spend is micros of `currency`, `change_bp` is the move in the stated
    direction in basis points. `verdict`: `pending` (not due yet), `better`, `same`, `worse`, `no_data`
    (too little to say: never undone on noise), `gone` (undone before it was judged). A worse change's
    `undo_state`: `proposed` (one click on the findings list: `suggestion_id`), `undone` (automatic
    changes on for its kind), `owner_lock`, `freeze` (the campaign is learning a new bid strategy),
    `standing` (the organisation is not in good standing), `not_undoable`, `failed`, `expired`. A
    customer's change keeps its own 30-day Undo (`change_id`).

    Args:
        connection_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | GetAdsScorecardResponse200]
    """

    kwargs = _get_kwargs(
        connection_id=connection_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    connection_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | GetAdsScorecardResponse200 | None:
    """Did each automatic change do what it said? The 14-day scorecard (za-214).

     Gated on `ads.view`. Every automatic change of the last 30 days, newest first (at most 500), read
    from the rows the daily scorecard stored (docs/1006 §42) — never a network call in the request. Each
    change states its expected effect when it is made (`expected`: the metric, the direction, the size
    it should move by, the harm that counts as worse, the 14-day window); 14 days on the scorecard
    measures the 14 days after against the 14 days before on its campaign — first-party outcomes where
    we have them (`basis: first_party`), else the ad network's own conversions (`basis: google`).
    Outcomes are thousandths, spend is micros of `currency`, `change_bp` is the move in the stated
    direction in basis points. `verdict`: `pending` (not due yet), `better`, `same`, `worse`, `no_data`
    (too little to say: never undone on noise), `gone` (undone before it was judged). A worse change's
    `undo_state`: `proposed` (one click on the findings list: `suggestion_id`), `undone` (automatic
    changes on for its kind), `owner_lock`, `freeze` (the campaign is learning a new bid strategy),
    `standing` (the organisation is not in good standing), `not_undoable`, `failed`, `expired`. A
    customer's change keeps its own 30-day Undo (`change_id`).

    Args:
        connection_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | GetAdsScorecardResponse200
    """

    return sync_detailed(
        connection_id=connection_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    connection_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | GetAdsScorecardResponse200]:
    """Did each automatic change do what it said? The 14-day scorecard (za-214).

     Gated on `ads.view`. Every automatic change of the last 30 days, newest first (at most 500), read
    from the rows the daily scorecard stored (docs/1006 §42) — never a network call in the request. Each
    change states its expected effect when it is made (`expected`: the metric, the direction, the size
    it should move by, the harm that counts as worse, the 14-day window); 14 days on the scorecard
    measures the 14 days after against the 14 days before on its campaign — first-party outcomes where
    we have them (`basis: first_party`), else the ad network's own conversions (`basis: google`).
    Outcomes are thousandths, spend is micros of `currency`, `change_bp` is the move in the stated
    direction in basis points. `verdict`: `pending` (not due yet), `better`, `same`, `worse`, `no_data`
    (too little to say: never undone on noise), `gone` (undone before it was judged). A worse change's
    `undo_state`: `proposed` (one click on the findings list: `suggestion_id`), `undone` (automatic
    changes on for its kind), `owner_lock`, `freeze` (the campaign is learning a new bid strategy),
    `standing` (the organisation is not in good standing), `not_undoable`, `failed`, `expired`. A
    customer's change keeps its own 30-day Undo (`change_id`).

    Args:
        connection_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | GetAdsScorecardResponse200]
    """

    kwargs = _get_kwargs(
        connection_id=connection_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    connection_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | GetAdsScorecardResponse200 | None:
    """Did each automatic change do what it said? The 14-day scorecard (za-214).

     Gated on `ads.view`. Every automatic change of the last 30 days, newest first (at most 500), read
    from the rows the daily scorecard stored (docs/1006 §42) — never a network call in the request. Each
    change states its expected effect when it is made (`expected`: the metric, the direction, the size
    it should move by, the harm that counts as worse, the 14-day window); 14 days on the scorecard
    measures the 14 days after against the 14 days before on its campaign — first-party outcomes where
    we have them (`basis: first_party`), else the ad network's own conversions (`basis: google`).
    Outcomes are thousandths, spend is micros of `currency`, `change_bp` is the move in the stated
    direction in basis points. `verdict`: `pending` (not due yet), `better`, `same`, `worse`, `no_data`
    (too little to say: never undone on noise), `gone` (undone before it was judged). A worse change's
    `undo_state`: `proposed` (one click on the findings list: `suggestion_id`), `undone` (automatic
    changes on for its kind), `owner_lock`, `freeze` (the campaign is learning a new bid strategy),
    `standing` (the organisation is not in good standing), `not_undoable`, `failed`, `expired`. A
    customer's change keeps its own 30-day Undo (`change_id`).

    Args:
        connection_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | GetAdsScorecardResponse200
    """

    return (
        await asyncio_detailed(
            connection_id=connection_id,
            client=client,
        )
    ).parsed
