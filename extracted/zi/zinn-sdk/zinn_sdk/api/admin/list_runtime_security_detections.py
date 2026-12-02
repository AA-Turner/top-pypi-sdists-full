from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.list_runtime_security_detections_priority import ListRuntimeSecurityDetectionsPriority
from ...models.runtime_detection_list import RuntimeDetectionList
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    site: UUID | Unset = UNSET,
    host: str | Unset = UNSET,
    priority: ListRuntimeSecurityDetectionsPriority | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    json_site: str | Unset = UNSET
    if not isinstance(site, Unset):
        json_site = str(site)
    params["site"] = json_site

    params["host"] = host

    json_priority: str | Unset = UNSET
    if not isinstance(priority, Unset):
        json_priority = priority.value

    params["priority"] = json_priority

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/security/runtime-detections",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | RuntimeDetectionList | None:
    if response.status_code == 200:
        response_200 = RuntimeDetectionList.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if response.status_code == 422:
        response_422 = Error.from_dict(response.json())

        return response_422

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | RuntimeDetectionList]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    site: UUID | Unset = UNSET,
    host: str | Unset = UNSET,
    priority: ListRuntimeSecurityDetectionsPriority | Unset = UNSET,
) -> Response[Error | RuntimeDetectionList]:
    """Runtime (Falco) detections, joined to the site, org and host (staff).

     What actually happened on the boxes, attached to the customer it happened to. Requires staff +
    `hosting.security.manage`.

    ⛔ **A sibling of `listSecurityOverview`, not a replacement.** That endpoint returns a per-site
    *verdict* ("infected until cleaned"); this returns a stream of *instants* ("this box tripped this
    rule at 20:31"). Collapsing them would make "this site tripped a rule on Tuesday" indistinguishable
    from "this site is compromised now", which is the distinction an operator is trying to make.

    ⭐ **Why this exists at all, given Grafana has the same data** (`docs/46` §6a says *do NOT rebuild
    Grafana inside admin*): the detections are already in Grafana keyed by rule and hostname, and
    `docs/49` names the problem exactly — **nobody correlates them back to a customer.** The
    host→site→org join does not exist in the metrics. It exists here, beside the buttons that suspend a
    site or open a ticket.

    ⛔⛔ **A `site` of `null` is a REAL answer, not missing data.** A syscall detection names a host and
    often a path; it does not name a site. Host-level events — a kernel module load, an SSH brute force,
    a container escape — are unattributable *and are the most serious class*, so they are stored and
    returned rather than dropped. Clients must render them as "host-level", never hide them.

    ⛔⛔ **AND A ZERO HERE DOES NOT MEAN SAFE — READ `coverage`.** Falco is not running at all on at least
    one worker serving a live customer site (never enrolled; `journalctl -u falco` returns *No
    entries*). On such a box "no detections" and "nothing is watching" produce identical output:
    nothing. `coverage` is therefore built from the fleet's own component health, which is a denominator
    this table structurally cannot supply about itself (§2.44).

    ⭐ `coverage.available` is `false` while no host reports a `falco` component yet — an honest "we
    cannot state coverage" rather than `0 hosts uncovered`, which would be the same lie one layer up.
    `not_running` and `unknown` are reported separately and must not be summed: **`not_running` means we
    asked and Falco is off; `unknown` means we could not ask**, and `unknown` is the reassuring reading.

    Args:
        site (UUID | Unset):
        host (str | Unset):
        priority (ListRuntimeSecurityDetectionsPriority | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | RuntimeDetectionList]
    """

    kwargs = _get_kwargs(
        site=site,
        host=host,
        priority=priority,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    site: UUID | Unset = UNSET,
    host: str | Unset = UNSET,
    priority: ListRuntimeSecurityDetectionsPriority | Unset = UNSET,
) -> Error | RuntimeDetectionList | None:
    """Runtime (Falco) detections, joined to the site, org and host (staff).

     What actually happened on the boxes, attached to the customer it happened to. Requires staff +
    `hosting.security.manage`.

    ⛔ **A sibling of `listSecurityOverview`, not a replacement.** That endpoint returns a per-site
    *verdict* ("infected until cleaned"); this returns a stream of *instants* ("this box tripped this
    rule at 20:31"). Collapsing them would make "this site tripped a rule on Tuesday" indistinguishable
    from "this site is compromised now", which is the distinction an operator is trying to make.

    ⭐ **Why this exists at all, given Grafana has the same data** (`docs/46` §6a says *do NOT rebuild
    Grafana inside admin*): the detections are already in Grafana keyed by rule and hostname, and
    `docs/49` names the problem exactly — **nobody correlates them back to a customer.** The
    host→site→org join does not exist in the metrics. It exists here, beside the buttons that suspend a
    site or open a ticket.

    ⛔⛔ **A `site` of `null` is a REAL answer, not missing data.** A syscall detection names a host and
    often a path; it does not name a site. Host-level events — a kernel module load, an SSH brute force,
    a container escape — are unattributable *and are the most serious class*, so they are stored and
    returned rather than dropped. Clients must render them as "host-level", never hide them.

    ⛔⛔ **AND A ZERO HERE DOES NOT MEAN SAFE — READ `coverage`.** Falco is not running at all on at least
    one worker serving a live customer site (never enrolled; `journalctl -u falco` returns *No
    entries*). On such a box "no detections" and "nothing is watching" produce identical output:
    nothing. `coverage` is therefore built from the fleet's own component health, which is a denominator
    this table structurally cannot supply about itself (§2.44).

    ⭐ `coverage.available` is `false` while no host reports a `falco` component yet — an honest "we
    cannot state coverage" rather than `0 hosts uncovered`, which would be the same lie one layer up.
    `not_running` and `unknown` are reported separately and must not be summed: **`not_running` means we
    asked and Falco is off; `unknown` means we could not ask**, and `unknown` is the reassuring reading.

    Args:
        site (UUID | Unset):
        host (str | Unset):
        priority (ListRuntimeSecurityDetectionsPriority | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | RuntimeDetectionList
    """

    return sync_detailed(
        client=client,
        site=site,
        host=host,
        priority=priority,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    site: UUID | Unset = UNSET,
    host: str | Unset = UNSET,
    priority: ListRuntimeSecurityDetectionsPriority | Unset = UNSET,
) -> Response[Error | RuntimeDetectionList]:
    """Runtime (Falco) detections, joined to the site, org and host (staff).

     What actually happened on the boxes, attached to the customer it happened to. Requires staff +
    `hosting.security.manage`.

    ⛔ **A sibling of `listSecurityOverview`, not a replacement.** That endpoint returns a per-site
    *verdict* ("infected until cleaned"); this returns a stream of *instants* ("this box tripped this
    rule at 20:31"). Collapsing them would make "this site tripped a rule on Tuesday" indistinguishable
    from "this site is compromised now", which is the distinction an operator is trying to make.

    ⭐ **Why this exists at all, given Grafana has the same data** (`docs/46` §6a says *do NOT rebuild
    Grafana inside admin*): the detections are already in Grafana keyed by rule and hostname, and
    `docs/49` names the problem exactly — **nobody correlates them back to a customer.** The
    host→site→org join does not exist in the metrics. It exists here, beside the buttons that suspend a
    site or open a ticket.

    ⛔⛔ **A `site` of `null` is a REAL answer, not missing data.** A syscall detection names a host and
    often a path; it does not name a site. Host-level events — a kernel module load, an SSH brute force,
    a container escape — are unattributable *and are the most serious class*, so they are stored and
    returned rather than dropped. Clients must render them as "host-level", never hide them.

    ⛔⛔ **AND A ZERO HERE DOES NOT MEAN SAFE — READ `coverage`.** Falco is not running at all on at least
    one worker serving a live customer site (never enrolled; `journalctl -u falco` returns *No
    entries*). On such a box "no detections" and "nothing is watching" produce identical output:
    nothing. `coverage` is therefore built from the fleet's own component health, which is a denominator
    this table structurally cannot supply about itself (§2.44).

    ⭐ `coverage.available` is `false` while no host reports a `falco` component yet — an honest "we
    cannot state coverage" rather than `0 hosts uncovered`, which would be the same lie one layer up.
    `not_running` and `unknown` are reported separately and must not be summed: **`not_running` means we
    asked and Falco is off; `unknown` means we could not ask**, and `unknown` is the reassuring reading.

    Args:
        site (UUID | Unset):
        host (str | Unset):
        priority (ListRuntimeSecurityDetectionsPriority | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | RuntimeDetectionList]
    """

    kwargs = _get_kwargs(
        site=site,
        host=host,
        priority=priority,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    site: UUID | Unset = UNSET,
    host: str | Unset = UNSET,
    priority: ListRuntimeSecurityDetectionsPriority | Unset = UNSET,
) -> Error | RuntimeDetectionList | None:
    """Runtime (Falco) detections, joined to the site, org and host (staff).

     What actually happened on the boxes, attached to the customer it happened to. Requires staff +
    `hosting.security.manage`.

    ⛔ **A sibling of `listSecurityOverview`, not a replacement.** That endpoint returns a per-site
    *verdict* ("infected until cleaned"); this returns a stream of *instants* ("this box tripped this
    rule at 20:31"). Collapsing them would make "this site tripped a rule on Tuesday" indistinguishable
    from "this site is compromised now", which is the distinction an operator is trying to make.

    ⭐ **Why this exists at all, given Grafana has the same data** (`docs/46` §6a says *do NOT rebuild
    Grafana inside admin*): the detections are already in Grafana keyed by rule and hostname, and
    `docs/49` names the problem exactly — **nobody correlates them back to a customer.** The
    host→site→org join does not exist in the metrics. It exists here, beside the buttons that suspend a
    site or open a ticket.

    ⛔⛔ **A `site` of `null` is a REAL answer, not missing data.** A syscall detection names a host and
    often a path; it does not name a site. Host-level events — a kernel module load, an SSH brute force,
    a container escape — are unattributable *and are the most serious class*, so they are stored and
    returned rather than dropped. Clients must render them as "host-level", never hide them.

    ⛔⛔ **AND A ZERO HERE DOES NOT MEAN SAFE — READ `coverage`.** Falco is not running at all on at least
    one worker serving a live customer site (never enrolled; `journalctl -u falco` returns *No
    entries*). On such a box "no detections" and "nothing is watching" produce identical output:
    nothing. `coverage` is therefore built from the fleet's own component health, which is a denominator
    this table structurally cannot supply about itself (§2.44).

    ⭐ `coverage.available` is `false` while no host reports a `falco` component yet — an honest "we
    cannot state coverage" rather than `0 hosts uncovered`, which would be the same lie one layer up.
    `not_running` and `unknown` are reported separately and must not be summed: **`not_running` means we
    asked and Falco is off; `unknown` means we could not ask**, and `unknown` is the reassuring reading.

    Args:
        site (UUID | Unset):
        host (str | Unset):
        priority (ListRuntimeSecurityDetectionsPriority | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | RuntimeDetectionList
    """

    return (
        await asyncio_detailed(
            client=client,
            site=site,
            host=host,
            priority=priority,
        )
    ).parsed
