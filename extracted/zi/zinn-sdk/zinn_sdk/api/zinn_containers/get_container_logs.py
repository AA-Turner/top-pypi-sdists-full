from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.container_logs import ContainerLogs
from ...models.error import Error
from ...models.get_container_logs_part import GetContainerLogsPart
from ...types import UNSET, Response, Unset


def _get_kwargs(
    app_id: UUID,
    *,
    q: str | Unset = UNSET,
    errors: bool | Unset = False,
    since: str | Unset = UNSET,
    until: str | Unset = UNSET,
    release: int | Unset = UNSET,
    part: GetContainerLogsPart | Unset = UNSET,
    lines: int | Unset = 200,
    process: str | Unset = UNSET,
    previous: bool | Unset = False,
    since_seconds: int | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["q"] = q

    params["errors"] = errors

    params["since"] = since

    params["until"] = until

    params["release"] = release

    json_part: str | Unset = UNSET
    if not isinstance(part, Unset):
        json_part = part.value

    params["part"] = json_part

    params["lines"] = lines

    params["process"] = process

    params["previous"] = previous

    params["since_seconds"] = since_seconds

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/containers/{app_id}/logs".format(
            app_id=quote(str(app_id), safe=""),
        ),
        "params": params,
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> ContainerLogs | Error | None:
    if response.status_code == 200:
        response_200 = ContainerLogs.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 404:
        response_404 = Error.from_dict(response.json())

        return response_404

    if response.status_code == 422:
        response_422 = Error.from_dict(response.json())

        return response_422

    if response.status_code == 503:
        response_503 = Error.from_dict(response.json())

        return response_503

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[ContainerLogs | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    app_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    q: str | Unset = UNSET,
    errors: bool | Unset = False,
    since: str | Unset = UNSET,
    until: str | Unset = UNSET,
    release: int | Unset = UNSET,
    part: GetContainerLogsPart | Unset = UNSET,
    lines: int | Unset = 200,
    process: str | Unset = UNSET,
    previous: bool | Unset = False,
    since_seconds: int | Unset = UNSET,
) -> Response[ContainerLogs | Error]:
    """The tail of a container app's live output, per pod.

     Gated on `sites.view`. Read from the cluster on each request and never stored. Each pod's text is
    the last `lines` lines (clamped to 1..1000; a non-number reads 200), cut at 256 KiB, each line
    prefixed with its RFC 3339 timestamp. `previous=true` reads each pod's last crashed run, which is
    what a crash-looping app needs. A pod with no output yet answers an empty `text`. A cluster that
    cannot be reached answers 503: retry. `since_seconds` (clamped to 1..3600) reads only the lines
    written in that many seconds; `zinnector apps logs --follow` polls a short window and prints only
    lines newer than the last timestamp it saw. `process=<name>` reads one of the app's cron jobs or
    workers (ZDQ-04 S3) instead of its web pods; a name the app does not have answers no pods.
    `release=<number>` answers what that release printed, kept for 30 days and for the 20 newest
    releases, also after it was replaced (`source` is then `kept`): `part=failed` is the output of a
    release that failed, `last` what it printed before it was stopped, `start` its first output; without
    `part` the first of these that exists. Nothing kept answers no pods. The app's own secret values are
    hidden in kept output. `q`, `errors`, `since` and `until` search the output, live or kept, and may
    be combined: up to 1000 lines per pod are read (all of a kept file) and the last `lines` that match
    are answered; `filter` then counts what was searched and what matched. A time that cannot be read,
    or a search over 200 characters, answers 422.

    Args:
        app_id (UUID):
        q (str | Unset):
        errors (bool | Unset):  Default: False.
        since (str | Unset):
        until (str | Unset):
        release (int | Unset):
        part (GetContainerLogsPart | Unset):
        lines (int | Unset):  Default: 200.
        process (str | Unset):
        previous (bool | Unset):  Default: False.
        since_seconds (int | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ContainerLogs | Error]
    """

    kwargs = _get_kwargs(
        app_id=app_id,
        q=q,
        errors=errors,
        since=since,
        until=until,
        release=release,
        part=part,
        lines=lines,
        process=process,
        previous=previous,
        since_seconds=since_seconds,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    app_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    q: str | Unset = UNSET,
    errors: bool | Unset = False,
    since: str | Unset = UNSET,
    until: str | Unset = UNSET,
    release: int | Unset = UNSET,
    part: GetContainerLogsPart | Unset = UNSET,
    lines: int | Unset = 200,
    process: str | Unset = UNSET,
    previous: bool | Unset = False,
    since_seconds: int | Unset = UNSET,
) -> ContainerLogs | Error | None:
    """The tail of a container app's live output, per pod.

     Gated on `sites.view`. Read from the cluster on each request and never stored. Each pod's text is
    the last `lines` lines (clamped to 1..1000; a non-number reads 200), cut at 256 KiB, each line
    prefixed with its RFC 3339 timestamp. `previous=true` reads each pod's last crashed run, which is
    what a crash-looping app needs. A pod with no output yet answers an empty `text`. A cluster that
    cannot be reached answers 503: retry. `since_seconds` (clamped to 1..3600) reads only the lines
    written in that many seconds; `zinnector apps logs --follow` polls a short window and prints only
    lines newer than the last timestamp it saw. `process=<name>` reads one of the app's cron jobs or
    workers (ZDQ-04 S3) instead of its web pods; a name the app does not have answers no pods.
    `release=<number>` answers what that release printed, kept for 30 days and for the 20 newest
    releases, also after it was replaced (`source` is then `kept`): `part=failed` is the output of a
    release that failed, `last` what it printed before it was stopped, `start` its first output; without
    `part` the first of these that exists. Nothing kept answers no pods. The app's own secret values are
    hidden in kept output. `q`, `errors`, `since` and `until` search the output, live or kept, and may
    be combined: up to 1000 lines per pod are read (all of a kept file) and the last `lines` that match
    are answered; `filter` then counts what was searched and what matched. A time that cannot be read,
    or a search over 200 characters, answers 422.

    Args:
        app_id (UUID):
        q (str | Unset):
        errors (bool | Unset):  Default: False.
        since (str | Unset):
        until (str | Unset):
        release (int | Unset):
        part (GetContainerLogsPart | Unset):
        lines (int | Unset):  Default: 200.
        process (str | Unset):
        previous (bool | Unset):  Default: False.
        since_seconds (int | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ContainerLogs | Error
    """

    return sync_detailed(
        app_id=app_id,
        client=client,
        q=q,
        errors=errors,
        since=since,
        until=until,
        release=release,
        part=part,
        lines=lines,
        process=process,
        previous=previous,
        since_seconds=since_seconds,
    ).parsed


async def asyncio_detailed(
    app_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    q: str | Unset = UNSET,
    errors: bool | Unset = False,
    since: str | Unset = UNSET,
    until: str | Unset = UNSET,
    release: int | Unset = UNSET,
    part: GetContainerLogsPart | Unset = UNSET,
    lines: int | Unset = 200,
    process: str | Unset = UNSET,
    previous: bool | Unset = False,
    since_seconds: int | Unset = UNSET,
) -> Response[ContainerLogs | Error]:
    """The tail of a container app's live output, per pod.

     Gated on `sites.view`. Read from the cluster on each request and never stored. Each pod's text is
    the last `lines` lines (clamped to 1..1000; a non-number reads 200), cut at 256 KiB, each line
    prefixed with its RFC 3339 timestamp. `previous=true` reads each pod's last crashed run, which is
    what a crash-looping app needs. A pod with no output yet answers an empty `text`. A cluster that
    cannot be reached answers 503: retry. `since_seconds` (clamped to 1..3600) reads only the lines
    written in that many seconds; `zinnector apps logs --follow` polls a short window and prints only
    lines newer than the last timestamp it saw. `process=<name>` reads one of the app's cron jobs or
    workers (ZDQ-04 S3) instead of its web pods; a name the app does not have answers no pods.
    `release=<number>` answers what that release printed, kept for 30 days and for the 20 newest
    releases, also after it was replaced (`source` is then `kept`): `part=failed` is the output of a
    release that failed, `last` what it printed before it was stopped, `start` its first output; without
    `part` the first of these that exists. Nothing kept answers no pods. The app's own secret values are
    hidden in kept output. `q`, `errors`, `since` and `until` search the output, live or kept, and may
    be combined: up to 1000 lines per pod are read (all of a kept file) and the last `lines` that match
    are answered; `filter` then counts what was searched and what matched. A time that cannot be read,
    or a search over 200 characters, answers 422.

    Args:
        app_id (UUID):
        q (str | Unset):
        errors (bool | Unset):  Default: False.
        since (str | Unset):
        until (str | Unset):
        release (int | Unset):
        part (GetContainerLogsPart | Unset):
        lines (int | Unset):  Default: 200.
        process (str | Unset):
        previous (bool | Unset):  Default: False.
        since_seconds (int | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ContainerLogs | Error]
    """

    kwargs = _get_kwargs(
        app_id=app_id,
        q=q,
        errors=errors,
        since=since,
        until=until,
        release=release,
        part=part,
        lines=lines,
        process=process,
        previous=previous,
        since_seconds=since_seconds,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    app_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    q: str | Unset = UNSET,
    errors: bool | Unset = False,
    since: str | Unset = UNSET,
    until: str | Unset = UNSET,
    release: int | Unset = UNSET,
    part: GetContainerLogsPart | Unset = UNSET,
    lines: int | Unset = 200,
    process: str | Unset = UNSET,
    previous: bool | Unset = False,
    since_seconds: int | Unset = UNSET,
) -> ContainerLogs | Error | None:
    """The tail of a container app's live output, per pod.

     Gated on `sites.view`. Read from the cluster on each request and never stored. Each pod's text is
    the last `lines` lines (clamped to 1..1000; a non-number reads 200), cut at 256 KiB, each line
    prefixed with its RFC 3339 timestamp. `previous=true` reads each pod's last crashed run, which is
    what a crash-looping app needs. A pod with no output yet answers an empty `text`. A cluster that
    cannot be reached answers 503: retry. `since_seconds` (clamped to 1..3600) reads only the lines
    written in that many seconds; `zinnector apps logs --follow` polls a short window and prints only
    lines newer than the last timestamp it saw. `process=<name>` reads one of the app's cron jobs or
    workers (ZDQ-04 S3) instead of its web pods; a name the app does not have answers no pods.
    `release=<number>` answers what that release printed, kept for 30 days and for the 20 newest
    releases, also after it was replaced (`source` is then `kept`): `part=failed` is the output of a
    release that failed, `last` what it printed before it was stopped, `start` its first output; without
    `part` the first of these that exists. Nothing kept answers no pods. The app's own secret values are
    hidden in kept output. `q`, `errors`, `since` and `until` search the output, live or kept, and may
    be combined: up to 1000 lines per pod are read (all of a kept file) and the last `lines` that match
    are answered; `filter` then counts what was searched and what matched. A time that cannot be read,
    or a search over 200 characters, answers 422.

    Args:
        app_id (UUID):
        q (str | Unset):
        errors (bool | Unset):  Default: False.
        since (str | Unset):
        until (str | Unset):
        release (int | Unset):
        part (GetContainerLogsPart | Unset):
        lines (int | Unset):  Default: 200.
        process (str | Unset):
        previous (bool | Unset):  Default: False.
        since_seconds (int | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ContainerLogs | Error
    """

    return (
        await asyncio_detailed(
            app_id=app_id,
            client=client,
            q=q,
            errors=errors,
            since=since,
            until=until,
            release=release,
            part=part,
            lines=lines,
            process=process,
            previous=previous,
            since_seconds=since_seconds,
        )
    ).parsed
