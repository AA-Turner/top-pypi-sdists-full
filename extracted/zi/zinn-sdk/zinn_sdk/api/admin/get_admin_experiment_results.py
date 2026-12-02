from http import HTTPStatus
from typing import Any
from urllib.parse import quote

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.experiment_results import ExperimentResults
from ...types import UNSET, Response, Unset


def _get_kwargs(
    key: str,
    *,
    days: int | Unset = 30,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["days"] = days

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/experiments/{key}/results".format(
            key=quote(str(key), safe=""),
        ),
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | ExperimentResults | None:
    if response.status_code == 200:
        response_200 = ExperimentResults.from_dict(response.json())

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

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | ExperimentResults]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    key: str,
    *,
    client: AuthenticatedClient | Client,
    days: int | Unset = 30,
) -> Response[Error | ExperimentResults]:
    """Per-arm exposure, conversion and kept-rate for one running experiment.

     ⛔⛔ This exists because PostHog's own experiment report cannot see our experiments. Their report keys
    on the `$feature/<key>` property, which their SDK stamps **only when the SDK evaluates the flag** —
    and we evaluate server-side on purpose, because the vendor's own per-organisation conditions never
    match ours. So that property is never on our events (measured: 0 occurrences in the browser client)
    and the arm rides as a plain `variant` property instead. Without this endpoint the experiment is
    live, correctly assigned, emitting both halves, and readable by nobody.

    ⛔ Counted in **distinct people, never events**. A customer who opens the cancellation flow twice is
    one person at the exposure step; counting events would inflate the denominator of whichever arm
    holds the more indecisive customers, and the report would read that as a treatment effect.

    ⛔ The metric is **kept**, which is the INVERSE of the conversion event: the arm that WORKS produces
    FEWER of them. The response carries the two event names it was computed from, so a reader never has
    to guess what the rate is over. `unassigned` is a real bucket — everyone measured before the
    experiment started, plus anyone whose assignment could not be read — and is returned rather than
    dropped. Requires staff + `analytics.view`.

    Args:
        key (str):
        days (int | Unset):  Default: 30.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ExperimentResults]
    """

    kwargs = _get_kwargs(
        key=key,
        days=days,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    key: str,
    *,
    client: AuthenticatedClient | Client,
    days: int | Unset = 30,
) -> Error | ExperimentResults | None:
    """Per-arm exposure, conversion and kept-rate for one running experiment.

     ⛔⛔ This exists because PostHog's own experiment report cannot see our experiments. Their report keys
    on the `$feature/<key>` property, which their SDK stamps **only when the SDK evaluates the flag** —
    and we evaluate server-side on purpose, because the vendor's own per-organisation conditions never
    match ours. So that property is never on our events (measured: 0 occurrences in the browser client)
    and the arm rides as a plain `variant` property instead. Without this endpoint the experiment is
    live, correctly assigned, emitting both halves, and readable by nobody.

    ⛔ Counted in **distinct people, never events**. A customer who opens the cancellation flow twice is
    one person at the exposure step; counting events would inflate the denominator of whichever arm
    holds the more indecisive customers, and the report would read that as a treatment effect.

    ⛔ The metric is **kept**, which is the INVERSE of the conversion event: the arm that WORKS produces
    FEWER of them. The response carries the two event names it was computed from, so a reader never has
    to guess what the rate is over. `unassigned` is a real bucket — everyone measured before the
    experiment started, plus anyone whose assignment could not be read — and is returned rather than
    dropped. Requires staff + `analytics.view`.

    Args:
        key (str):
        days (int | Unset):  Default: 30.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ExperimentResults
    """

    return sync_detailed(
        key=key,
        client=client,
        days=days,
    ).parsed


async def asyncio_detailed(
    key: str,
    *,
    client: AuthenticatedClient | Client,
    days: int | Unset = 30,
) -> Response[Error | ExperimentResults]:
    """Per-arm exposure, conversion and kept-rate for one running experiment.

     ⛔⛔ This exists because PostHog's own experiment report cannot see our experiments. Their report keys
    on the `$feature/<key>` property, which their SDK stamps **only when the SDK evaluates the flag** —
    and we evaluate server-side on purpose, because the vendor's own per-organisation conditions never
    match ours. So that property is never on our events (measured: 0 occurrences in the browser client)
    and the arm rides as a plain `variant` property instead. Without this endpoint the experiment is
    live, correctly assigned, emitting both halves, and readable by nobody.

    ⛔ Counted in **distinct people, never events**. A customer who opens the cancellation flow twice is
    one person at the exposure step; counting events would inflate the denominator of whichever arm
    holds the more indecisive customers, and the report would read that as a treatment effect.

    ⛔ The metric is **kept**, which is the INVERSE of the conversion event: the arm that WORKS produces
    FEWER of them. The response carries the two event names it was computed from, so a reader never has
    to guess what the rate is over. `unassigned` is a real bucket — everyone measured before the
    experiment started, plus anyone whose assignment could not be read — and is returned rather than
    dropped. Requires staff + `analytics.view`.

    Args:
        key (str):
        days (int | Unset):  Default: 30.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ExperimentResults]
    """

    kwargs = _get_kwargs(
        key=key,
        days=days,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    key: str,
    *,
    client: AuthenticatedClient | Client,
    days: int | Unset = 30,
) -> Error | ExperimentResults | None:
    """Per-arm exposure, conversion and kept-rate for one running experiment.

     ⛔⛔ This exists because PostHog's own experiment report cannot see our experiments. Their report keys
    on the `$feature/<key>` property, which their SDK stamps **only when the SDK evaluates the flag** —
    and we evaluate server-side on purpose, because the vendor's own per-organisation conditions never
    match ours. So that property is never on our events (measured: 0 occurrences in the browser client)
    and the arm rides as a plain `variant` property instead. Without this endpoint the experiment is
    live, correctly assigned, emitting both halves, and readable by nobody.

    ⛔ Counted in **distinct people, never events**. A customer who opens the cancellation flow twice is
    one person at the exposure step; counting events would inflate the denominator of whichever arm
    holds the more indecisive customers, and the report would read that as a treatment effect.

    ⛔ The metric is **kept**, which is the INVERSE of the conversion event: the arm that WORKS produces
    FEWER of them. The response carries the two event names it was computed from, so a reader never has
    to guess what the rate is over. `unassigned` is a real bucket — everyone measured before the
    experiment started, plus anyone whose assignment could not be read — and is returned rather than
    dropped. Requires staff + `analytics.view`.

    Args:
        key (str):
        days (int | Unset):  Default: 30.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ExperimentResults
    """

    return (
        await asyncio_detailed(
            key=key,
            client=client,
            days=days,
        )
    ).parsed
