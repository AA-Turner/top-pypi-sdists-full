from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.release_train_overview import ReleaseTrainOverview
from ...types import Response


def _get_kwargs() -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/fleet/release-trains",
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | ReleaseTrainOverview | None:
    if response.status_code == 200:
        response_200 = ReleaseTrainOverview.from_dict(response.json())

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
) -> Response[Error | ReleaseTrainOverview]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | ReleaseTrainOverview]:
    """The release train — what is out, what each box runs, and every recent run (staff).

     ⚖️ Owner, 2026-10-22: server software that restarts sites (LiteSpeed first) is updated **as soon as
    it is released**, by a train: ONE canary box (`zinn-worker-ash-1`, test and suspended sites only —
    never `zinn-worker-main-1` or `zinn-worker-pbn-1`), a one-hour soak with health checks, then ALL the
    rest in parallel. A failure stops the train, pages and blocks the next train until a person clears
    it. The owner gets exactly two e-mails per run (`[V2 train] train STARTED …` and `… FINISHED …`/`…
    STOPPED …`) and the public status page shows the run as maintenance; customers are not e-mailed.

    `readings` is the release watch's latest reading per component (`blind: true` = the watch could not
    look, never "nothing due"). `blocked_by` names the run that refuses a new train ("" = none).
    Requires staff + `fleet.view`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ReleaseTrainOverview]
    """

    kwargs = _get_kwargs()

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
) -> Error | ReleaseTrainOverview | None:
    """The release train — what is out, what each box runs, and every recent run (staff).

     ⚖️ Owner, 2026-10-22: server software that restarts sites (LiteSpeed first) is updated **as soon as
    it is released**, by a train: ONE canary box (`zinn-worker-ash-1`, test and suspended sites only —
    never `zinn-worker-main-1` or `zinn-worker-pbn-1`), a one-hour soak with health checks, then ALL the
    rest in parallel. A failure stops the train, pages and blocks the next train until a person clears
    it. The owner gets exactly two e-mails per run (`[V2 train] train STARTED …` and `… FINISHED …`/`…
    STOPPED …`) and the public status page shows the run as maintenance; customers are not e-mailed.

    `readings` is the release watch's latest reading per component (`blind: true` = the watch could not
    look, never "nothing due"). `blocked_by` names the run that refuses a new train ("" = none).
    Requires staff + `fleet.view`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ReleaseTrainOverview
    """

    return sync_detailed(
        client=client,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | ReleaseTrainOverview]:
    """The release train — what is out, what each box runs, and every recent run (staff).

     ⚖️ Owner, 2026-10-22: server software that restarts sites (LiteSpeed first) is updated **as soon as
    it is released**, by a train: ONE canary box (`zinn-worker-ash-1`, test and suspended sites only —
    never `zinn-worker-main-1` or `zinn-worker-pbn-1`), a one-hour soak with health checks, then ALL the
    rest in parallel. A failure stops the train, pages and blocks the next train until a person clears
    it. The owner gets exactly two e-mails per run (`[V2 train] train STARTED …` and `… FINISHED …`/`…
    STOPPED …`) and the public status page shows the run as maintenance; customers are not e-mailed.

    `readings` is the release watch's latest reading per component (`blind: true` = the watch could not
    look, never "nothing due"). `blocked_by` names the run that refuses a new train ("" = none).
    Requires staff + `fleet.view`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ReleaseTrainOverview]
    """

    kwargs = _get_kwargs()

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
) -> Error | ReleaseTrainOverview | None:
    """The release train — what is out, what each box runs, and every recent run (staff).

     ⚖️ Owner, 2026-10-22: server software that restarts sites (LiteSpeed first) is updated **as soon as
    it is released**, by a train: ONE canary box (`zinn-worker-ash-1`, test and suspended sites only —
    never `zinn-worker-main-1` or `zinn-worker-pbn-1`), a one-hour soak with health checks, then ALL the
    rest in parallel. A failure stops the train, pages and blocks the next train until a person clears
    it. The owner gets exactly two e-mails per run (`[V2 train] train STARTED …` and `… FINISHED …`/`…
    STOPPED …`) and the public status page shows the run as maintenance; customers are not e-mailed.

    `readings` is the release watch's latest reading per component (`blind: true` = the watch could not
    look, never "nothing due"). `blocked_by` names the run that refuses a new train ("" = none).
    Requires staff + `fleet.view`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ReleaseTrainOverview
    """

    return (
        await asyncio_detailed(
            client=client,
        )
    ).parsed
