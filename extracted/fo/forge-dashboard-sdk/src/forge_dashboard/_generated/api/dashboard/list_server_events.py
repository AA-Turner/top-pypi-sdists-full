from http import HTTPStatus
from typing import Any, cast
from urllib.parse import quote

import httpx2

from ...client import AuthenticatedClient, Client
from ...types import Response, UNSET
from ... import errors

from ...models.error import Error
from ...models.list_server_events_initiator_item import ListServerEventsInitiatorItem
from ...models.list_server_events_min_severity import ListServerEventsMinSeverity
from ...models.server_event_kind import ServerEventKind
from ...models.server_event_page import ServerEventPage
from ...types import UNSET, Unset
from typing import cast
import datetime



def _get_kwargs(
    *,
    type_: ServerEventKind | Unset = UNSET,
    subject: list[str] | Unset = UNSET,
    repo: str | Unset = UNSET,
    number: int | Unset = UNSET,
    branch: str | Unset = UNSET,
    initiator: list[ListServerEventsInitiatorItem] | Unset = UNSET,
    min_severity: ListServerEventsMinSeverity | Unset = UNSET,
    since: datetime.datetime | Unset = UNSET,
    until: datetime.datetime | Unset = UNSET,
    limit: int | Unset = UNSET,
    before: str | Unset = UNSET,

) -> dict[str, Any]:
    

    

    params: dict[str, Any] = {}

    json_type_: str | Unset = UNSET
    if not isinstance(type_, Unset):
        json_type_ = type_.value

    params["type"] = json_type_

    json_subject: list[str] | Unset = UNSET
    if not isinstance(subject, Unset):
        json_subject = subject


    params["subject"] = json_subject

    params["repo"] = repo

    params["number"] = number

    params["branch"] = branch

    json_initiator: list[str] | Unset = UNSET
    if not isinstance(initiator, Unset):
        json_initiator = []
        for initiator_item_data in initiator:
            initiator_item = initiator_item_data.value
            json_initiator.append(initiator_item)


    params["initiator"] = json_initiator

    json_min_severity: str | Unset = UNSET
    if not isinstance(min_severity, Unset):
        json_min_severity = min_severity.value

    params["minSeverity"] = json_min_severity

    json_since: str | Unset = UNSET
    if not isinstance(since, Unset):
        json_since = since.isoformat()
    params["since"] = json_since

    json_until: str | Unset = UNSET
    if not isinstance(until, Unset):
        json_until = until.isoformat()
    params["until"] = json_until

    params["limit"] = limit

    params["before"] = before


    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}


    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/api/v1/server-events",
        "params": params,
    }


    return _kwargs



def _parse_response(*, client: AuthenticatedClient | Client, response: httpx2.Response) -> Error | ServerEventPage | None:
    if response.status_code == 200:
        response_200 = ServerEventPage.from_dict(response.json())



        return response_200

    if response.status_code == 400:
        response_400 = Error.from_dict(response.json())



        return response_400

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())



        return response_401

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(*, client: AuthenticatedClient | Client, response: httpx2.Response) -> Response[Error | ServerEventPage]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient,
    type_: ServerEventKind | Unset = UNSET,
    subject: list[str] | Unset = UNSET,
    repo: str | Unset = UNSET,
    number: int | Unset = UNSET,
    branch: str | Unset = UNSET,
    initiator: list[ListServerEventsInitiatorItem] | Unset = UNSET,
    min_severity: ListServerEventsMinSeverity | Unset = UNSET,
    since: datetime.datetime | Unset = UNSET,
    until: datetime.datetime | Unset = UNSET,
    limit: int | Unset = UNSET,
    before: str | Unset = UNSET,

) -> Response[Error | ServerEventPage]:
    """ What the server did, newest page first

     The events the server keeps about itself: requests it answered, calls it
    made to a forge, tools agents called over MCP and live dashboard streams.
    A `stream` event has `stream` as its `subject` and says `opened` as its
    `code`, then why it ended: `client_gone`, `restarting` (the server was
    shutting down), `write_failed` or `closed` (nothing more to send). Both
    carry the stream's `X-Request-Id` as `attrs.request_id`, and the second
    how long it was open as `durationMs`. An `mcp_call` event
    names the tool as its `subject` (`unknown` for a name the server
    doesn't serve), says `done`, `failed` or `refused` (no valid
    credential) as its `code`, and never holds an argument or a result. A
    private host is left out of `attrs`. A page holds the newest events that match, oldest first. Pass
    its
    `nextBefore` as `before` for the page before it. Events are kept for a
    limited time and number, so `cut` is true when the answer is not all
    of what was asked for, and `earliest` is the oldest event still kept.

    A `system` event has `server` as its `subject`, and `attrs.version` is
    the build. Its `code` is `starting`, then `draining` once the server is
    told to stop and answers `/readyz` 503 on purpose, then `stopped` or
    `failed` when the run ends, with how long it ran as `durationMs`. A
    process that is killed records no end, so two `starting` events in a row
    mean that.

    Any other event recorded in the first two minutes after the server
    starts carries `attrs.after_start` as `true`. Every open page
    reconnects then, so a burst of slow reads or refused requests in that
    window is probably the restart and not a new fault. A checks listing that
    was slow but succeeded in that window is recorded at `info`.

    A `degraded` event is a part of a dashboard answer the server went
    without, and the answer itself still succeeded. Its `subject` is
    `webhook_deliveries`, `ignored_repos`, `auto_update_branch_repos`,
    `rebase_bots_repos`, `pull_request_auto_update`, `queued_actions`,
    `auto_merge_intents`, `hidden_pull_requests`, `issue_settings`,
    `ignored_title_patterns`, `milestones` or `page_auto_update`, and its `code` is `failed`, `timeout`
    or
    `invalid` (a saved pattern that no longer compiles). The error's own
    text is left out. Each `subject` and `code` is recorded once every five
    minutes at most, and the next one says how many it left out in
    `attrs.suppressed`.

    A `webhook` event with `delivery` as its `subject` is one delivery a
    forge sent, and its `code` says what became of it: `accepted`,
    `ignored_no_dashboard`, `ignored_other_instance`, `unknown_token`,
    `lookup_failed`, `unreadable`, `refused_signature` or `failed`. `attrs`
    names the forge, the event, the delivery id, the repository of a kept
    delivery, its pull request when it has one, and the request id. The
    repository and pull request are left out when the delivery
    is for a GitHub App installation the account doesn't have. It holds no
    payload, secret or signature. `method` and `status` say how the delivery
    was answered, refused or not: it has no `request` event of its own. A
    delivery that failed before it was recorded has a `request` event
    instead.

    A `webhook` event with `hook` as its `subject` is a repository's webhook
    the server couldn't check during a refresh, or create or bring up to
    date on its own. Its `code` is `unavailable` (the forge was rate
    limited, unreachable or failing, or the linked account's token couldn't
    be renewed, so the server tries again), `refused` or `failed`. `attrs` names the forge, the
    repository, the `operation`
    (`check`, `create`, `upgrade` or `rewrite_secret`) and, when the forge
    gave one, the `errorKind`. `status` is set when the forge itself
    failed. It is also the server failing to use its own storage while
    maintaining the hooks: then `code` is `failed`, `operation` is
    `load_credentials`, `read_secret_record` or `save_secret_record`, and
    no forge or repository is named. The error's own text is left out. The
    same failure, with the same `code` and `errorKind`, is recorded once an
    hour at most.

    A `webhook` event with `refresh` as its `subject` and `held` as its
    `code` is an accepted delivery whose repository wasn't read, because a
    budget of the forge's is at the reserve kept for the person using the
    dashboard. The board lags behind that forge until `attrs.resetsAt`,
    when the held repositories are read. `attrs` also names the `forge`,
    the first `repo` held, and the budget's `limit` and `remaining`. It is
    recorded once for each budget window. With `failed` as its `code`, the
    repository was read and the read failed. `attrs` then names only the
    `forge` and `repo`, and it is recorded at most once an hour for each
    forge.

    A `forge_call` event with `token_refresh` as its `subject` is a failure
    to renew the access token of a linked forge account, at `warn`. Its
    `code` is the kind of failure (`signin_expired`, `unreachable`,
    `rate_limited`, `unauthorized` or `unknown`), and the board's health for
    that forge reports the same kind as its `errorKind`. `attrs` names the
    `forge` and the `step`:
    `refresh` (asking the forge for a new token) or `save` (storing the one
    it gave). When known it also holds `oauthError`, the forge's OAuth error
    code, `fault` for a request that got no response, and `signInDead`
    (`true`) when the refresh token was refused and the link now needs a new
    sign-in. `status` is the token endpoint's. No token, secret or reply
    text is kept. The same failure is recorded once every five minutes at
    most.

    A `forge_call` event with `update_branch` as its `subject` and `failed` as
    its `code` is a refused Update branch. Its `attrs` hold `conflict_named`,
    `true` when the forge's answer named a merge conflict, which is what
    confirms the conflict on the board, and `false` when it refused without
    naming one. The forge's own text is left out.

    A `forge_call` event with `list_checks` as its `subject` and `slow` as
    its `code` is a read of a pull request's or a default branch's job list
    that took the forge ten seconds or more, at `warn` (`info` for one
    that succeeded just after a start). `durationMs` is
    how long the read took. `attrs` names the `forge`, the `repo`, the
    `kind` (`pull_request` or `main_branch`), the `number` for a pull
    request, and the `outcome` (`listed` or `failed`). It is what to read
    when the checks dialog says it got no answer.

    An `automation` event is what was decided about an automation, by the
    server or when you armed, cancelled or queued something, short of a
    write to a forge (those are `forge_call` events). Its `subject` is
    `auto_merge`, `queued_action` or `merge_stack` and its `code` what was
    decided: `armed` or `cleared` (the auto-merge this app holds),
    `skipped`, `postponed`, `waiting`, `failed` or `refused`, or what the
    server couldn't save or do: `not_armed`, `not_cleared`, `not_queued`,
    `not_rescheduled`, `not_recorded`, `not_advanced` or `not_ended`.
    `attrs` names the forge, the repository, the pull request, a fixed
    `reason` word and, where there is one, the queued `action` or the
    merge-stack `job`. No error text is kept. A wait or failure that goes on
    is recorded once an hour, and one that comes back after clearing up at
    once.
    An `automation` event with `page_auto_update` as its `subject` is
    somebody turning a page's auto-update setting on or off: its `code` is
    `enabled` or `disabled`, `actor` who did it and `attrs.page` which page.

    A `request` event is one request the server answered, with the route
    pattern as its `subject`, never the path or query. When somebody signed
    in asked about a repository, `attrs.repo` names it, with `attrs.forge`
    and, on a pull request or issue route, `attrs.number`. An MCP call's
    arguments are never read into an event.

    An `auth` event is one step of signing in or setting the server up, with
    the step as its `subject`: `register`, `sign_in`, `sign_out`,
    `forge_sign_in_begin`, `forge_sign_in`, `sign_in_guard`, `passkey_add`,
    `setup_code`,
    `passkey_remove`, `token_create`, `token_revoke`, `connect`,
    `installations`, `app_save`, `app_remove` or `app_manifest`. Its `code`
    is `done`, `refused`, `rate_limited`, `error`, `requested`,
    `list_failed`, `client_failed` or a failed sign-in or setup's
    `SetupErrorCode`, such as `apply_failed`. `attrs` names the provider and, where the step
    answered a request, its `request_id`, which can be the caller's own
    `X-Request-Id`. A `forge_sign_in` whose callback
    was read also has `attrs.issuer`: the `iss` it carried when that is a
    plain `http(s)` address of at most 200 bytes, `none` when it carried
    none, else `other`. `actor` is the account or `anonymous`, and absent when
    no one took the step. The server puts no code, state, token or
    credential id in it, and no address but that issuer. An event for a 5xx answer has `severity`
    `error`, any other
    failure `warn`. Anything but `done` is recorded once every five minutes for
    each step, provider and code, and the next one says how many it left
    out in `attrs.suppressed`. An anonymous request with an `auth` event
    has no `request` event of its own.

    `repo` keeps the events whose `attrs.repo` is that repository: webhook
    deliveries and hook failures, forge calls, requests, automations and
    scheduled merges. It has to be the whole `owner/repo`; part of a name
    matches nothing. ASCII case is ignored, as both forges ignore it in
    names. A repository of the same name on both forges matches both, and
    `attrs.forge` tells them apart. `number` narrows that to the events
    naming one pull request or issue, so it leaves out those that name none.
    `branch` narrows it to the events naming one branch, as written.

    A `system` event with `branch_status` as its `subject` is a change to
    the rolled-up status of a repository's default branch. Its `code` is
    `changed`, and `attrs` names the `forge`, `repo` and `branch`, the
    status it was (`from`) and became (`to`), and the `source` of the read
    that moved it: `webhook`, `poll` or `refresh` (any other read). Its `code` is
    `discarded` when a read was dropped because a read that began after it had
    already been written. `attrs` then names the `source` of the dropped
    read, the `keptSource` and `keptAt` of the one that stayed, and when the
    dropped read landed as `observedAt`. A read that leaves the status alone
    records nothing, and the first read of a branch records nothing, since
    it has no earlier status. An event holds names, statuses and times, never
    a check's name or output.

    `attrs.initiator` says who caused a forge write or an automation
    decision: `user` (somebody did it in the dashboard or over MCP),
    `auto_merge`, `auto_update_branch`, `queued_action` or `merge_stack`
    (the server did it for that automation). Events with none, such as a
    refresh, a token renewal or an image fetch, carry no `attrs.initiator`.
    `initiator` keeps the events caused by any of the values it is given;
    `none` matches the events with no `attrs.initiator`. A `request` event
    never records one, so `initiator` with `type=request` is refused with a
    400 rather than answered with an empty page.

    A successful read of this route is not itself recorded.

    Args:
        type_ (ServerEventKind | Unset): What kind of thing the server did.
        subject (list[str] | Unset):
        repo (str | Unset):
        number (int | Unset):
        branch (str | Unset):
        initiator (list[ListServerEventsInitiatorItem] | Unset):
        min_severity (ListServerEventsMinSeverity | Unset):
        since (datetime.datetime | Unset):
        until (datetime.datetime | Unset):
        limit (int | Unset):
        before (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ServerEventPage]
     """


    kwargs = _get_kwargs(
        type_=type_,
subject=subject,
repo=repo,
number=number,
branch=branch,
initiator=initiator,
min_severity=min_severity,
since=since,
until=until,
limit=limit,
before=before,

    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)

def sync(
    *,
    client: AuthenticatedClient,
    type_: ServerEventKind | Unset = UNSET,
    subject: list[str] | Unset = UNSET,
    repo: str | Unset = UNSET,
    number: int | Unset = UNSET,
    branch: str | Unset = UNSET,
    initiator: list[ListServerEventsInitiatorItem] | Unset = UNSET,
    min_severity: ListServerEventsMinSeverity | Unset = UNSET,
    since: datetime.datetime | Unset = UNSET,
    until: datetime.datetime | Unset = UNSET,
    limit: int | Unset = UNSET,
    before: str | Unset = UNSET,

) -> Error | ServerEventPage | None:
    """ What the server did, newest page first

     The events the server keeps about itself: requests it answered, calls it
    made to a forge, tools agents called over MCP and live dashboard streams.
    A `stream` event has `stream` as its `subject` and says `opened` as its
    `code`, then why it ended: `client_gone`, `restarting` (the server was
    shutting down), `write_failed` or `closed` (nothing more to send). Both
    carry the stream's `X-Request-Id` as `attrs.request_id`, and the second
    how long it was open as `durationMs`. An `mcp_call` event
    names the tool as its `subject` (`unknown` for a name the server
    doesn't serve), says `done`, `failed` or `refused` (no valid
    credential) as its `code`, and never holds an argument or a result. A
    private host is left out of `attrs`. A page holds the newest events that match, oldest first. Pass
    its
    `nextBefore` as `before` for the page before it. Events are kept for a
    limited time and number, so `cut` is true when the answer is not all
    of what was asked for, and `earliest` is the oldest event still kept.

    A `system` event has `server` as its `subject`, and `attrs.version` is
    the build. Its `code` is `starting`, then `draining` once the server is
    told to stop and answers `/readyz` 503 on purpose, then `stopped` or
    `failed` when the run ends, with how long it ran as `durationMs`. A
    process that is killed records no end, so two `starting` events in a row
    mean that.

    Any other event recorded in the first two minutes after the server
    starts carries `attrs.after_start` as `true`. Every open page
    reconnects then, so a burst of slow reads or refused requests in that
    window is probably the restart and not a new fault. A checks listing that
    was slow but succeeded in that window is recorded at `info`.

    A `degraded` event is a part of a dashboard answer the server went
    without, and the answer itself still succeeded. Its `subject` is
    `webhook_deliveries`, `ignored_repos`, `auto_update_branch_repos`,
    `rebase_bots_repos`, `pull_request_auto_update`, `queued_actions`,
    `auto_merge_intents`, `hidden_pull_requests`, `issue_settings`,
    `ignored_title_patterns`, `milestones` or `page_auto_update`, and its `code` is `failed`, `timeout`
    or
    `invalid` (a saved pattern that no longer compiles). The error's own
    text is left out. Each `subject` and `code` is recorded once every five
    minutes at most, and the next one says how many it left out in
    `attrs.suppressed`.

    A `webhook` event with `delivery` as its `subject` is one delivery a
    forge sent, and its `code` says what became of it: `accepted`,
    `ignored_no_dashboard`, `ignored_other_instance`, `unknown_token`,
    `lookup_failed`, `unreadable`, `refused_signature` or `failed`. `attrs`
    names the forge, the event, the delivery id, the repository of a kept
    delivery, its pull request when it has one, and the request id. The
    repository and pull request are left out when the delivery
    is for a GitHub App installation the account doesn't have. It holds no
    payload, secret or signature. `method` and `status` say how the delivery
    was answered, refused or not: it has no `request` event of its own. A
    delivery that failed before it was recorded has a `request` event
    instead.

    A `webhook` event with `hook` as its `subject` is a repository's webhook
    the server couldn't check during a refresh, or create or bring up to
    date on its own. Its `code` is `unavailable` (the forge was rate
    limited, unreachable or failing, or the linked account's token couldn't
    be renewed, so the server tries again), `refused` or `failed`. `attrs` names the forge, the
    repository, the `operation`
    (`check`, `create`, `upgrade` or `rewrite_secret`) and, when the forge
    gave one, the `errorKind`. `status` is set when the forge itself
    failed. It is also the server failing to use its own storage while
    maintaining the hooks: then `code` is `failed`, `operation` is
    `load_credentials`, `read_secret_record` or `save_secret_record`, and
    no forge or repository is named. The error's own text is left out. The
    same failure, with the same `code` and `errorKind`, is recorded once an
    hour at most.

    A `webhook` event with `refresh` as its `subject` and `held` as its
    `code` is an accepted delivery whose repository wasn't read, because a
    budget of the forge's is at the reserve kept for the person using the
    dashboard. The board lags behind that forge until `attrs.resetsAt`,
    when the held repositories are read. `attrs` also names the `forge`,
    the first `repo` held, and the budget's `limit` and `remaining`. It is
    recorded once for each budget window. With `failed` as its `code`, the
    repository was read and the read failed. `attrs` then names only the
    `forge` and `repo`, and it is recorded at most once an hour for each
    forge.

    A `forge_call` event with `token_refresh` as its `subject` is a failure
    to renew the access token of a linked forge account, at `warn`. Its
    `code` is the kind of failure (`signin_expired`, `unreachable`,
    `rate_limited`, `unauthorized` or `unknown`), and the board's health for
    that forge reports the same kind as its `errorKind`. `attrs` names the
    `forge` and the `step`:
    `refresh` (asking the forge for a new token) or `save` (storing the one
    it gave). When known it also holds `oauthError`, the forge's OAuth error
    code, `fault` for a request that got no response, and `signInDead`
    (`true`) when the refresh token was refused and the link now needs a new
    sign-in. `status` is the token endpoint's. No token, secret or reply
    text is kept. The same failure is recorded once every five minutes at
    most.

    A `forge_call` event with `update_branch` as its `subject` and `failed` as
    its `code` is a refused Update branch. Its `attrs` hold `conflict_named`,
    `true` when the forge's answer named a merge conflict, which is what
    confirms the conflict on the board, and `false` when it refused without
    naming one. The forge's own text is left out.

    A `forge_call` event with `list_checks` as its `subject` and `slow` as
    its `code` is a read of a pull request's or a default branch's job list
    that took the forge ten seconds or more, at `warn` (`info` for one
    that succeeded just after a start). `durationMs` is
    how long the read took. `attrs` names the `forge`, the `repo`, the
    `kind` (`pull_request` or `main_branch`), the `number` for a pull
    request, and the `outcome` (`listed` or `failed`). It is what to read
    when the checks dialog says it got no answer.

    An `automation` event is what was decided about an automation, by the
    server or when you armed, cancelled or queued something, short of a
    write to a forge (those are `forge_call` events). Its `subject` is
    `auto_merge`, `queued_action` or `merge_stack` and its `code` what was
    decided: `armed` or `cleared` (the auto-merge this app holds),
    `skipped`, `postponed`, `waiting`, `failed` or `refused`, or what the
    server couldn't save or do: `not_armed`, `not_cleared`, `not_queued`,
    `not_rescheduled`, `not_recorded`, `not_advanced` or `not_ended`.
    `attrs` names the forge, the repository, the pull request, a fixed
    `reason` word and, where there is one, the queued `action` or the
    merge-stack `job`. No error text is kept. A wait or failure that goes on
    is recorded once an hour, and one that comes back after clearing up at
    once.
    An `automation` event with `page_auto_update` as its `subject` is
    somebody turning a page's auto-update setting on or off: its `code` is
    `enabled` or `disabled`, `actor` who did it and `attrs.page` which page.

    A `request` event is one request the server answered, with the route
    pattern as its `subject`, never the path or query. When somebody signed
    in asked about a repository, `attrs.repo` names it, with `attrs.forge`
    and, on a pull request or issue route, `attrs.number`. An MCP call's
    arguments are never read into an event.

    An `auth` event is one step of signing in or setting the server up, with
    the step as its `subject`: `register`, `sign_in`, `sign_out`,
    `forge_sign_in_begin`, `forge_sign_in`, `sign_in_guard`, `passkey_add`,
    `setup_code`,
    `passkey_remove`, `token_create`, `token_revoke`, `connect`,
    `installations`, `app_save`, `app_remove` or `app_manifest`. Its `code`
    is `done`, `refused`, `rate_limited`, `error`, `requested`,
    `list_failed`, `client_failed` or a failed sign-in or setup's
    `SetupErrorCode`, such as `apply_failed`. `attrs` names the provider and, where the step
    answered a request, its `request_id`, which can be the caller's own
    `X-Request-Id`. A `forge_sign_in` whose callback
    was read also has `attrs.issuer`: the `iss` it carried when that is a
    plain `http(s)` address of at most 200 bytes, `none` when it carried
    none, else `other`. `actor` is the account or `anonymous`, and absent when
    no one took the step. The server puts no code, state, token or
    credential id in it, and no address but that issuer. An event for a 5xx answer has `severity`
    `error`, any other
    failure `warn`. Anything but `done` is recorded once every five minutes for
    each step, provider and code, and the next one says how many it left
    out in `attrs.suppressed`. An anonymous request with an `auth` event
    has no `request` event of its own.

    `repo` keeps the events whose `attrs.repo` is that repository: webhook
    deliveries and hook failures, forge calls, requests, automations and
    scheduled merges. It has to be the whole `owner/repo`; part of a name
    matches nothing. ASCII case is ignored, as both forges ignore it in
    names. A repository of the same name on both forges matches both, and
    `attrs.forge` tells them apart. `number` narrows that to the events
    naming one pull request or issue, so it leaves out those that name none.
    `branch` narrows it to the events naming one branch, as written.

    A `system` event with `branch_status` as its `subject` is a change to
    the rolled-up status of a repository's default branch. Its `code` is
    `changed`, and `attrs` names the `forge`, `repo` and `branch`, the
    status it was (`from`) and became (`to`), and the `source` of the read
    that moved it: `webhook`, `poll` or `refresh` (any other read). Its `code` is
    `discarded` when a read was dropped because a read that began after it had
    already been written. `attrs` then names the `source` of the dropped
    read, the `keptSource` and `keptAt` of the one that stayed, and when the
    dropped read landed as `observedAt`. A read that leaves the status alone
    records nothing, and the first read of a branch records nothing, since
    it has no earlier status. An event holds names, statuses and times, never
    a check's name or output.

    `attrs.initiator` says who caused a forge write or an automation
    decision: `user` (somebody did it in the dashboard or over MCP),
    `auto_merge`, `auto_update_branch`, `queued_action` or `merge_stack`
    (the server did it for that automation). Events with none, such as a
    refresh, a token renewal or an image fetch, carry no `attrs.initiator`.
    `initiator` keeps the events caused by any of the values it is given;
    `none` matches the events with no `attrs.initiator`. A `request` event
    never records one, so `initiator` with `type=request` is refused with a
    400 rather than answered with an empty page.

    A successful read of this route is not itself recorded.

    Args:
        type_ (ServerEventKind | Unset): What kind of thing the server did.
        subject (list[str] | Unset):
        repo (str | Unset):
        number (int | Unset):
        branch (str | Unset):
        initiator (list[ListServerEventsInitiatorItem] | Unset):
        min_severity (ListServerEventsMinSeverity | Unset):
        since (datetime.datetime | Unset):
        until (datetime.datetime | Unset):
        limit (int | Unset):
        before (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ServerEventPage
     """


    return sync_detailed(
        client=client,
type_=type_,
subject=subject,
repo=repo,
number=number,
branch=branch,
initiator=initiator,
min_severity=min_severity,
since=since,
until=until,
limit=limit,
before=before,

    ).parsed

async def asyncio_detailed(
    *,
    client: AuthenticatedClient,
    type_: ServerEventKind | Unset = UNSET,
    subject: list[str] | Unset = UNSET,
    repo: str | Unset = UNSET,
    number: int | Unset = UNSET,
    branch: str | Unset = UNSET,
    initiator: list[ListServerEventsInitiatorItem] | Unset = UNSET,
    min_severity: ListServerEventsMinSeverity | Unset = UNSET,
    since: datetime.datetime | Unset = UNSET,
    until: datetime.datetime | Unset = UNSET,
    limit: int | Unset = UNSET,
    before: str | Unset = UNSET,

) -> Response[Error | ServerEventPage]:
    """ What the server did, newest page first

     The events the server keeps about itself: requests it answered, calls it
    made to a forge, tools agents called over MCP and live dashboard streams.
    A `stream` event has `stream` as its `subject` and says `opened` as its
    `code`, then why it ended: `client_gone`, `restarting` (the server was
    shutting down), `write_failed` or `closed` (nothing more to send). Both
    carry the stream's `X-Request-Id` as `attrs.request_id`, and the second
    how long it was open as `durationMs`. An `mcp_call` event
    names the tool as its `subject` (`unknown` for a name the server
    doesn't serve), says `done`, `failed` or `refused` (no valid
    credential) as its `code`, and never holds an argument or a result. A
    private host is left out of `attrs`. A page holds the newest events that match, oldest first. Pass
    its
    `nextBefore` as `before` for the page before it. Events are kept for a
    limited time and number, so `cut` is true when the answer is not all
    of what was asked for, and `earliest` is the oldest event still kept.

    A `system` event has `server` as its `subject`, and `attrs.version` is
    the build. Its `code` is `starting`, then `draining` once the server is
    told to stop and answers `/readyz` 503 on purpose, then `stopped` or
    `failed` when the run ends, with how long it ran as `durationMs`. A
    process that is killed records no end, so two `starting` events in a row
    mean that.

    Any other event recorded in the first two minutes after the server
    starts carries `attrs.after_start` as `true`. Every open page
    reconnects then, so a burst of slow reads or refused requests in that
    window is probably the restart and not a new fault. A checks listing that
    was slow but succeeded in that window is recorded at `info`.

    A `degraded` event is a part of a dashboard answer the server went
    without, and the answer itself still succeeded. Its `subject` is
    `webhook_deliveries`, `ignored_repos`, `auto_update_branch_repos`,
    `rebase_bots_repos`, `pull_request_auto_update`, `queued_actions`,
    `auto_merge_intents`, `hidden_pull_requests`, `issue_settings`,
    `ignored_title_patterns`, `milestones` or `page_auto_update`, and its `code` is `failed`, `timeout`
    or
    `invalid` (a saved pattern that no longer compiles). The error's own
    text is left out. Each `subject` and `code` is recorded once every five
    minutes at most, and the next one says how many it left out in
    `attrs.suppressed`.

    A `webhook` event with `delivery` as its `subject` is one delivery a
    forge sent, and its `code` says what became of it: `accepted`,
    `ignored_no_dashboard`, `ignored_other_instance`, `unknown_token`,
    `lookup_failed`, `unreadable`, `refused_signature` or `failed`. `attrs`
    names the forge, the event, the delivery id, the repository of a kept
    delivery, its pull request when it has one, and the request id. The
    repository and pull request are left out when the delivery
    is for a GitHub App installation the account doesn't have. It holds no
    payload, secret or signature. `method` and `status` say how the delivery
    was answered, refused or not: it has no `request` event of its own. A
    delivery that failed before it was recorded has a `request` event
    instead.

    A `webhook` event with `hook` as its `subject` is a repository's webhook
    the server couldn't check during a refresh, or create or bring up to
    date on its own. Its `code` is `unavailable` (the forge was rate
    limited, unreachable or failing, or the linked account's token couldn't
    be renewed, so the server tries again), `refused` or `failed`. `attrs` names the forge, the
    repository, the `operation`
    (`check`, `create`, `upgrade` or `rewrite_secret`) and, when the forge
    gave one, the `errorKind`. `status` is set when the forge itself
    failed. It is also the server failing to use its own storage while
    maintaining the hooks: then `code` is `failed`, `operation` is
    `load_credentials`, `read_secret_record` or `save_secret_record`, and
    no forge or repository is named. The error's own text is left out. The
    same failure, with the same `code` and `errorKind`, is recorded once an
    hour at most.

    A `webhook` event with `refresh` as its `subject` and `held` as its
    `code` is an accepted delivery whose repository wasn't read, because a
    budget of the forge's is at the reserve kept for the person using the
    dashboard. The board lags behind that forge until `attrs.resetsAt`,
    when the held repositories are read. `attrs` also names the `forge`,
    the first `repo` held, and the budget's `limit` and `remaining`. It is
    recorded once for each budget window. With `failed` as its `code`, the
    repository was read and the read failed. `attrs` then names only the
    `forge` and `repo`, and it is recorded at most once an hour for each
    forge.

    A `forge_call` event with `token_refresh` as its `subject` is a failure
    to renew the access token of a linked forge account, at `warn`. Its
    `code` is the kind of failure (`signin_expired`, `unreachable`,
    `rate_limited`, `unauthorized` or `unknown`), and the board's health for
    that forge reports the same kind as its `errorKind`. `attrs` names the
    `forge` and the `step`:
    `refresh` (asking the forge for a new token) or `save` (storing the one
    it gave). When known it also holds `oauthError`, the forge's OAuth error
    code, `fault` for a request that got no response, and `signInDead`
    (`true`) when the refresh token was refused and the link now needs a new
    sign-in. `status` is the token endpoint's. No token, secret or reply
    text is kept. The same failure is recorded once every five minutes at
    most.

    A `forge_call` event with `update_branch` as its `subject` and `failed` as
    its `code` is a refused Update branch. Its `attrs` hold `conflict_named`,
    `true` when the forge's answer named a merge conflict, which is what
    confirms the conflict on the board, and `false` when it refused without
    naming one. The forge's own text is left out.

    A `forge_call` event with `list_checks` as its `subject` and `slow` as
    its `code` is a read of a pull request's or a default branch's job list
    that took the forge ten seconds or more, at `warn` (`info` for one
    that succeeded just after a start). `durationMs` is
    how long the read took. `attrs` names the `forge`, the `repo`, the
    `kind` (`pull_request` or `main_branch`), the `number` for a pull
    request, and the `outcome` (`listed` or `failed`). It is what to read
    when the checks dialog says it got no answer.

    An `automation` event is what was decided about an automation, by the
    server or when you armed, cancelled or queued something, short of a
    write to a forge (those are `forge_call` events). Its `subject` is
    `auto_merge`, `queued_action` or `merge_stack` and its `code` what was
    decided: `armed` or `cleared` (the auto-merge this app holds),
    `skipped`, `postponed`, `waiting`, `failed` or `refused`, or what the
    server couldn't save or do: `not_armed`, `not_cleared`, `not_queued`,
    `not_rescheduled`, `not_recorded`, `not_advanced` or `not_ended`.
    `attrs` names the forge, the repository, the pull request, a fixed
    `reason` word and, where there is one, the queued `action` or the
    merge-stack `job`. No error text is kept. A wait or failure that goes on
    is recorded once an hour, and one that comes back after clearing up at
    once.
    An `automation` event with `page_auto_update` as its `subject` is
    somebody turning a page's auto-update setting on or off: its `code` is
    `enabled` or `disabled`, `actor` who did it and `attrs.page` which page.

    A `request` event is one request the server answered, with the route
    pattern as its `subject`, never the path or query. When somebody signed
    in asked about a repository, `attrs.repo` names it, with `attrs.forge`
    and, on a pull request or issue route, `attrs.number`. An MCP call's
    arguments are never read into an event.

    An `auth` event is one step of signing in or setting the server up, with
    the step as its `subject`: `register`, `sign_in`, `sign_out`,
    `forge_sign_in_begin`, `forge_sign_in`, `sign_in_guard`, `passkey_add`,
    `setup_code`,
    `passkey_remove`, `token_create`, `token_revoke`, `connect`,
    `installations`, `app_save`, `app_remove` or `app_manifest`. Its `code`
    is `done`, `refused`, `rate_limited`, `error`, `requested`,
    `list_failed`, `client_failed` or a failed sign-in or setup's
    `SetupErrorCode`, such as `apply_failed`. `attrs` names the provider and, where the step
    answered a request, its `request_id`, which can be the caller's own
    `X-Request-Id`. A `forge_sign_in` whose callback
    was read also has `attrs.issuer`: the `iss` it carried when that is a
    plain `http(s)` address of at most 200 bytes, `none` when it carried
    none, else `other`. `actor` is the account or `anonymous`, and absent when
    no one took the step. The server puts no code, state, token or
    credential id in it, and no address but that issuer. An event for a 5xx answer has `severity`
    `error`, any other
    failure `warn`. Anything but `done` is recorded once every five minutes for
    each step, provider and code, and the next one says how many it left
    out in `attrs.suppressed`. An anonymous request with an `auth` event
    has no `request` event of its own.

    `repo` keeps the events whose `attrs.repo` is that repository: webhook
    deliveries and hook failures, forge calls, requests, automations and
    scheduled merges. It has to be the whole `owner/repo`; part of a name
    matches nothing. ASCII case is ignored, as both forges ignore it in
    names. A repository of the same name on both forges matches both, and
    `attrs.forge` tells them apart. `number` narrows that to the events
    naming one pull request or issue, so it leaves out those that name none.
    `branch` narrows it to the events naming one branch, as written.

    A `system` event with `branch_status` as its `subject` is a change to
    the rolled-up status of a repository's default branch. Its `code` is
    `changed`, and `attrs` names the `forge`, `repo` and `branch`, the
    status it was (`from`) and became (`to`), and the `source` of the read
    that moved it: `webhook`, `poll` or `refresh` (any other read). Its `code` is
    `discarded` when a read was dropped because a read that began after it had
    already been written. `attrs` then names the `source` of the dropped
    read, the `keptSource` and `keptAt` of the one that stayed, and when the
    dropped read landed as `observedAt`. A read that leaves the status alone
    records nothing, and the first read of a branch records nothing, since
    it has no earlier status. An event holds names, statuses and times, never
    a check's name or output.

    `attrs.initiator` says who caused a forge write or an automation
    decision: `user` (somebody did it in the dashboard or over MCP),
    `auto_merge`, `auto_update_branch`, `queued_action` or `merge_stack`
    (the server did it for that automation). Events with none, such as a
    refresh, a token renewal or an image fetch, carry no `attrs.initiator`.
    `initiator` keeps the events caused by any of the values it is given;
    `none` matches the events with no `attrs.initiator`. A `request` event
    never records one, so `initiator` with `type=request` is refused with a
    400 rather than answered with an empty page.

    A successful read of this route is not itself recorded.

    Args:
        type_ (ServerEventKind | Unset): What kind of thing the server did.
        subject (list[str] | Unset):
        repo (str | Unset):
        number (int | Unset):
        branch (str | Unset):
        initiator (list[ListServerEventsInitiatorItem] | Unset):
        min_severity (ListServerEventsMinSeverity | Unset):
        since (datetime.datetime | Unset):
        until (datetime.datetime | Unset):
        limit (int | Unset):
        before (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ServerEventPage]
     """


    kwargs = _get_kwargs(
        type_=type_,
subject=subject,
repo=repo,
number=number,
branch=branch,
initiator=initiator,
min_severity=min_severity,
since=since,
until=until,
limit=limit,
before=before,

    )

    response = await client.get_async_httpx_client().request(
        **kwargs
    )

    return _build_response(client=client, response=response)

async def asyncio(
    *,
    client: AuthenticatedClient,
    type_: ServerEventKind | Unset = UNSET,
    subject: list[str] | Unset = UNSET,
    repo: str | Unset = UNSET,
    number: int | Unset = UNSET,
    branch: str | Unset = UNSET,
    initiator: list[ListServerEventsInitiatorItem] | Unset = UNSET,
    min_severity: ListServerEventsMinSeverity | Unset = UNSET,
    since: datetime.datetime | Unset = UNSET,
    until: datetime.datetime | Unset = UNSET,
    limit: int | Unset = UNSET,
    before: str | Unset = UNSET,

) -> Error | ServerEventPage | None:
    """ What the server did, newest page first

     The events the server keeps about itself: requests it answered, calls it
    made to a forge, tools agents called over MCP and live dashboard streams.
    A `stream` event has `stream` as its `subject` and says `opened` as its
    `code`, then why it ended: `client_gone`, `restarting` (the server was
    shutting down), `write_failed` or `closed` (nothing more to send). Both
    carry the stream's `X-Request-Id` as `attrs.request_id`, and the second
    how long it was open as `durationMs`. An `mcp_call` event
    names the tool as its `subject` (`unknown` for a name the server
    doesn't serve), says `done`, `failed` or `refused` (no valid
    credential) as its `code`, and never holds an argument or a result. A
    private host is left out of `attrs`. A page holds the newest events that match, oldest first. Pass
    its
    `nextBefore` as `before` for the page before it. Events are kept for a
    limited time and number, so `cut` is true when the answer is not all
    of what was asked for, and `earliest` is the oldest event still kept.

    A `system` event has `server` as its `subject`, and `attrs.version` is
    the build. Its `code` is `starting`, then `draining` once the server is
    told to stop and answers `/readyz` 503 on purpose, then `stopped` or
    `failed` when the run ends, with how long it ran as `durationMs`. A
    process that is killed records no end, so two `starting` events in a row
    mean that.

    Any other event recorded in the first two minutes after the server
    starts carries `attrs.after_start` as `true`. Every open page
    reconnects then, so a burst of slow reads or refused requests in that
    window is probably the restart and not a new fault. A checks listing that
    was slow but succeeded in that window is recorded at `info`.

    A `degraded` event is a part of a dashboard answer the server went
    without, and the answer itself still succeeded. Its `subject` is
    `webhook_deliveries`, `ignored_repos`, `auto_update_branch_repos`,
    `rebase_bots_repos`, `pull_request_auto_update`, `queued_actions`,
    `auto_merge_intents`, `hidden_pull_requests`, `issue_settings`,
    `ignored_title_patterns`, `milestones` or `page_auto_update`, and its `code` is `failed`, `timeout`
    or
    `invalid` (a saved pattern that no longer compiles). The error's own
    text is left out. Each `subject` and `code` is recorded once every five
    minutes at most, and the next one says how many it left out in
    `attrs.suppressed`.

    A `webhook` event with `delivery` as its `subject` is one delivery a
    forge sent, and its `code` says what became of it: `accepted`,
    `ignored_no_dashboard`, `ignored_other_instance`, `unknown_token`,
    `lookup_failed`, `unreadable`, `refused_signature` or `failed`. `attrs`
    names the forge, the event, the delivery id, the repository of a kept
    delivery, its pull request when it has one, and the request id. The
    repository and pull request are left out when the delivery
    is for a GitHub App installation the account doesn't have. It holds no
    payload, secret or signature. `method` and `status` say how the delivery
    was answered, refused or not: it has no `request` event of its own. A
    delivery that failed before it was recorded has a `request` event
    instead.

    A `webhook` event with `hook` as its `subject` is a repository's webhook
    the server couldn't check during a refresh, or create or bring up to
    date on its own. Its `code` is `unavailable` (the forge was rate
    limited, unreachable or failing, or the linked account's token couldn't
    be renewed, so the server tries again), `refused` or `failed`. `attrs` names the forge, the
    repository, the `operation`
    (`check`, `create`, `upgrade` or `rewrite_secret`) and, when the forge
    gave one, the `errorKind`. `status` is set when the forge itself
    failed. It is also the server failing to use its own storage while
    maintaining the hooks: then `code` is `failed`, `operation` is
    `load_credentials`, `read_secret_record` or `save_secret_record`, and
    no forge or repository is named. The error's own text is left out. The
    same failure, with the same `code` and `errorKind`, is recorded once an
    hour at most.

    A `webhook` event with `refresh` as its `subject` and `held` as its
    `code` is an accepted delivery whose repository wasn't read, because a
    budget of the forge's is at the reserve kept for the person using the
    dashboard. The board lags behind that forge until `attrs.resetsAt`,
    when the held repositories are read. `attrs` also names the `forge`,
    the first `repo` held, and the budget's `limit` and `remaining`. It is
    recorded once for each budget window. With `failed` as its `code`, the
    repository was read and the read failed. `attrs` then names only the
    `forge` and `repo`, and it is recorded at most once an hour for each
    forge.

    A `forge_call` event with `token_refresh` as its `subject` is a failure
    to renew the access token of a linked forge account, at `warn`. Its
    `code` is the kind of failure (`signin_expired`, `unreachable`,
    `rate_limited`, `unauthorized` or `unknown`), and the board's health for
    that forge reports the same kind as its `errorKind`. `attrs` names the
    `forge` and the `step`:
    `refresh` (asking the forge for a new token) or `save` (storing the one
    it gave). When known it also holds `oauthError`, the forge's OAuth error
    code, `fault` for a request that got no response, and `signInDead`
    (`true`) when the refresh token was refused and the link now needs a new
    sign-in. `status` is the token endpoint's. No token, secret or reply
    text is kept. The same failure is recorded once every five minutes at
    most.

    A `forge_call` event with `update_branch` as its `subject` and `failed` as
    its `code` is a refused Update branch. Its `attrs` hold `conflict_named`,
    `true` when the forge's answer named a merge conflict, which is what
    confirms the conflict on the board, and `false` when it refused without
    naming one. The forge's own text is left out.

    A `forge_call` event with `list_checks` as its `subject` and `slow` as
    its `code` is a read of a pull request's or a default branch's job list
    that took the forge ten seconds or more, at `warn` (`info` for one
    that succeeded just after a start). `durationMs` is
    how long the read took. `attrs` names the `forge`, the `repo`, the
    `kind` (`pull_request` or `main_branch`), the `number` for a pull
    request, and the `outcome` (`listed` or `failed`). It is what to read
    when the checks dialog says it got no answer.

    An `automation` event is what was decided about an automation, by the
    server or when you armed, cancelled or queued something, short of a
    write to a forge (those are `forge_call` events). Its `subject` is
    `auto_merge`, `queued_action` or `merge_stack` and its `code` what was
    decided: `armed` or `cleared` (the auto-merge this app holds),
    `skipped`, `postponed`, `waiting`, `failed` or `refused`, or what the
    server couldn't save or do: `not_armed`, `not_cleared`, `not_queued`,
    `not_rescheduled`, `not_recorded`, `not_advanced` or `not_ended`.
    `attrs` names the forge, the repository, the pull request, a fixed
    `reason` word and, where there is one, the queued `action` or the
    merge-stack `job`. No error text is kept. A wait or failure that goes on
    is recorded once an hour, and one that comes back after clearing up at
    once.
    An `automation` event with `page_auto_update` as its `subject` is
    somebody turning a page's auto-update setting on or off: its `code` is
    `enabled` or `disabled`, `actor` who did it and `attrs.page` which page.

    A `request` event is one request the server answered, with the route
    pattern as its `subject`, never the path or query. When somebody signed
    in asked about a repository, `attrs.repo` names it, with `attrs.forge`
    and, on a pull request or issue route, `attrs.number`. An MCP call's
    arguments are never read into an event.

    An `auth` event is one step of signing in or setting the server up, with
    the step as its `subject`: `register`, `sign_in`, `sign_out`,
    `forge_sign_in_begin`, `forge_sign_in`, `sign_in_guard`, `passkey_add`,
    `setup_code`,
    `passkey_remove`, `token_create`, `token_revoke`, `connect`,
    `installations`, `app_save`, `app_remove` or `app_manifest`. Its `code`
    is `done`, `refused`, `rate_limited`, `error`, `requested`,
    `list_failed`, `client_failed` or a failed sign-in or setup's
    `SetupErrorCode`, such as `apply_failed`. `attrs` names the provider and, where the step
    answered a request, its `request_id`, which can be the caller's own
    `X-Request-Id`. A `forge_sign_in` whose callback
    was read also has `attrs.issuer`: the `iss` it carried when that is a
    plain `http(s)` address of at most 200 bytes, `none` when it carried
    none, else `other`. `actor` is the account or `anonymous`, and absent when
    no one took the step. The server puts no code, state, token or
    credential id in it, and no address but that issuer. An event for a 5xx answer has `severity`
    `error`, any other
    failure `warn`. Anything but `done` is recorded once every five minutes for
    each step, provider and code, and the next one says how many it left
    out in `attrs.suppressed`. An anonymous request with an `auth` event
    has no `request` event of its own.

    `repo` keeps the events whose `attrs.repo` is that repository: webhook
    deliveries and hook failures, forge calls, requests, automations and
    scheduled merges. It has to be the whole `owner/repo`; part of a name
    matches nothing. ASCII case is ignored, as both forges ignore it in
    names. A repository of the same name on both forges matches both, and
    `attrs.forge` tells them apart. `number` narrows that to the events
    naming one pull request or issue, so it leaves out those that name none.
    `branch` narrows it to the events naming one branch, as written.

    A `system` event with `branch_status` as its `subject` is a change to
    the rolled-up status of a repository's default branch. Its `code` is
    `changed`, and `attrs` names the `forge`, `repo` and `branch`, the
    status it was (`from`) and became (`to`), and the `source` of the read
    that moved it: `webhook`, `poll` or `refresh` (any other read). Its `code` is
    `discarded` when a read was dropped because a read that began after it had
    already been written. `attrs` then names the `source` of the dropped
    read, the `keptSource` and `keptAt` of the one that stayed, and when the
    dropped read landed as `observedAt`. A read that leaves the status alone
    records nothing, and the first read of a branch records nothing, since
    it has no earlier status. An event holds names, statuses and times, never
    a check's name or output.

    `attrs.initiator` says who caused a forge write or an automation
    decision: `user` (somebody did it in the dashboard or over MCP),
    `auto_merge`, `auto_update_branch`, `queued_action` or `merge_stack`
    (the server did it for that automation). Events with none, such as a
    refresh, a token renewal or an image fetch, carry no `attrs.initiator`.
    `initiator` keeps the events caused by any of the values it is given;
    `none` matches the events with no `attrs.initiator`. A `request` event
    never records one, so `initiator` with `type=request` is refused with a
    400 rather than answered with an empty page.

    A successful read of this route is not itself recorded.

    Args:
        type_ (ServerEventKind | Unset): What kind of thing the server did.
        subject (list[str] | Unset):
        repo (str | Unset):
        number (int | Unset):
        branch (str | Unset):
        initiator (list[ListServerEventsInitiatorItem] | Unset):
        min_severity (ListServerEventsMinSeverity | Unset):
        since (datetime.datetime | Unset):
        until (datetime.datetime | Unset):
        limit (int | Unset):
        before (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ServerEventPage
     """


    return (await asyncio_detailed(
        client=client,
type_=type_,
subject=subject,
repo=repo,
number=number,
branch=branch,
initiator=initiator,
min_severity=min_severity,
since=since,
until=until,
limit=limit,
before=before,

    )).parsed
