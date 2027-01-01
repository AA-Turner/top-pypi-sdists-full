from __future__ import annotations

import os
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field, replace
from typing import Any, Union

from bitfab.browserbase_sandbox import (
    BROWSERBASE_SANDBOX_NAME,
    BROWSERBASE_SERVICE,
    WEB_DATA,
    browserbase_sandbox,
)
from bitfab.browserbase_sandbox import RECORDED as BROWSERBASE_RECORDED
from bitfab.browserbase_sandbox import install as install_browserbase_sandbox
from bitfab.datetime_sandbox import RECORDED as DATETIME_RECORDED
from bitfab.datetime_sandbox import datetime_sandbox
from bitfab.github_sandbox import GITHUB_SANDBOX_NAME, github_sandbox
from bitfab.github_sandbox import READ_WHOLE_OBJECT as GITHUB_READ_WHOLE_OBJECT
from bitfab.gmail_live import (
    READ_REAL_WRITE_FAKE,
    GmailCredentials,
    LiveGmail,
    Transport,
    answer_live_gmail_call,
    load_live_state,
    start_live,
)
from bitfab.gmail_sandbox import (
    GMAIL_SANDBOX_NAME,
    answer_gmail_call,
    as_mailboxes,
    is_gmail_call,
    mailbox_from_original_trace,
)
from bitfab.jira_sandbox import (
    JIRA_MODES,
    JIRA_SANDBOX_NAME,
    build_jira_sandbox,
    install_jira_interception,
)
from bitfab.jira_sandbox import READ_WHOLE_OBJECT as JIRA_READ_WHOLE_OBJECT
from bitfab.linear_calls import install as install_linear_interception
from bitfab.linear_sandbox import (
    LINEAR_MODES,
    LINEAR_SANDBOX_NAME,
    build_linear_sandbox,
)
from bitfab.linear_sandbox import READ_WHOLE_OBJECT as LINEAR_READ_WHOLE_OBJECT
from bitfab.mock_override import MockOverrideCtx
from bitfab.notion_sandbox import (
    NOTION_MODES,
    NOTION_SANDBOX_NAME,
    build_notion_sandbox,
    install_notion_interception,
)
from bitfab.notion_sandbox import READ_WHOLE_OBJECT as NOTION_READ_WHOLE_OBJECT
from bitfab.postgres_calls import NEON_BRANCH
from bitfab.sandbox import (
    DATETIME_SANDBOX_NAME,
    POSTGRES_SANDBOX_NAME,
    Sandbox,
    SandboxStartCtx,
    combine_sandboxes,
    is_sandbox_off,
    sandbox_off,
    serves_recording_in_seed,
    warn_of_blocks_used_as_settings,
)
from bitfab.service_calls import ACCOUNTS, REPLIES, WHOLE_OBJECTS
from bitfab.slack_calls import install as install_slack_interception
from bitfab.slack_sandbox import READ_WHOLE_OBJECT as SLACK_READ_WHOLE_OBJECT
from bitfab.slack_sandbox import (
    SLACK_SANDBOX_NAME,
    build_slack_sandbox,
    urllib_transport,
)
from bitfab.slack_sandbox import Transport as SlackTransport
from bitfab.warn_once import warn_once
from bitfab.when_no_recording import (
    EMPTY,
    FAIL,
    checked_when_no_recording,
    keep_mark,
    refuse_empty_start,
)

RECORDED = "recorded"
SandboxModeSetting = bool | str


def _stored_mode(value: Any) -> str:
    if isinstance(value, dict) and value.get("mode") == READ_REAL_WRITE_FAKE:
        return READ_REAL_WRITE_FAKE
    return RECORDED


def _refuse_other_mode(value: Any, mode: str) -> None:
    stored = _stored_mode(value)
    if stored != mode:
        raise ValueError(
            f'The sandbox store holds a Gmail mailbox from mode="{stored}", and '
            f'this run uses the Gmail sandbox in mode="{mode}". Run in '
            f'mode="{stored}", or seed the store\'s Gmail entry again.'
        )


def _load_live(ctx: SandboxStartCtx, value: Any) -> Any:
    _refuse_other_mode(value, READ_REAL_WRITE_FAKE)
    return load_live_state(ctx, value)


def _load_recorded(ctx: SandboxStartCtx, value: Any, when: str) -> Any:
    _refuse_other_mode(value, RECORDED)
    state = as_mailboxes(ctx, value)
    for box in state["mailboxes"]:
        keep_mark(box, dict(box), when)
    return state


def gmail_sandbox(
    start: Callable[[SandboxStartCtx], Any] | None = None,
    account: Callable[[Any], str | None] | None = None,
    mode: str = RECORDED,
    credentials: GmailCredentials | None = None,
    _transport: Transport | None = None,
    when_no_recording: str = FAIL,
    inside_trace_only: bool = False,
) -> Sandbox:
    """The Gmail sandbox: answers Gmail API calls during a scenario run, never sending one to Google.

    It answers calls made through Google's Python client
    (``googleapiclient``), keeping sends, drafts and label changes in the
    sandbox for the rest of the scenario run, along with trashed, deleted
    and relabeled messages and threads. Anything else the client could
    use to send to Gmail (``next_chunk()``, a media download, a request
    built by hand, a method a newer library version adds) raises instead
    of sending, and it and a Gmail method the sandbox does not answer fail
    the scenario run even when your code catches the error. It is on by default in
    ``"recorded"`` mode; pass it to change its mode or where its mailbox
    comes from, or pick its mode by name with
    ``Bitfab(sandboxes={"gmail": "read-real-write-fake"})`` or a run's
    ``sandboxes``.

    Args:
        start: ``"recorded"`` mode only. Builds the mailbox for one scenario
            run from a ``SandboxStartCtx``. Return a list of messages, or
            ``{"messages": [...], "emailAddress": ..., "drafts": [...],
            "labels": [...], "sendAs": [...]}``. ``labels`` are the account's
            own labels, each a Gmail label or a name; ``sendAs`` are Gmail
            send-as entries (``sendAsEmail``, ``displayName``, ``signature``,
            ...). Without ``sendAs``, the account's address is listed with no
            signature.
            ``clock`` (ISO 8601) is where the mailbox's time starts, in place
            of the original trace's start time.
            Each message is a Gmail API message or plain fields as
            ``gmail_message`` takes them; a plain ``account`` field puts the
            message in that account's mailbox. Each draft is
            ``{"id": ..., "message": ...}``, where the message is a Gmail API
            message (as ``drafts.get`` returns it, ``raw`` included), plain
            fields, or only the ``id`` of a message in ``messages``. For several accounts, return
            ``{"mailboxes": [{"emailAddress": ..., "messages": [...]}]}``.
            ``None`` builds it from the Gmail calls the original trace
            recorded. When that trace recorded none, because it ran before
            Gmail recording was turned on, a call that reads the mailbox
            fails the scenario run, and the error names the ways to run the trace again.
            ``start`` is one: return the messages your own functions
            read, from ``ctx.recorded_spans("read_inbox")``.
        account: With several mailboxes, names the account a call is for
            from the Google credentials it was made with, returning the
            account's address. ``None`` routes by a ``userId`` that is an
            address, then by the credential the original calls used, then
            to the only mailbox; a call it cannot place fails the item.
        mode: ``"recorded"`` (default) answers every call from a mailbox
            built from the original trace. ``"read-real-write-fake"`` reads
            the account's real mailbox as it stood when the original trace
            started (searches get a ``before:`` that time, newer messages are
            hidden, and relative dates such as ``newer_than:2d`` count back
            from it) and keeps every write in the sandbox, shown on later
            reads. Each mailbox's ``liveReads`` on the run's trace lists the
            reads that went to Gmail. A call for an account with no
            credential, or one Google refuses, fails the scenario run, even
            when your code catches the error.
        credentials: ``"read-real-write-fake"`` mode only. The OAuth refresh
            token for each mailbox, as a mapping from address to credential
            or a function taking an address and returning one (``None`` when
            it has none). A credential is a refresh token, a mapping or
            object with ``refresh_token``, ``client_id``, ``client_secret``
            and optional ``token_uri`` (a ``google.oauth2.credentials.
            Credentials`` works), and needs the ``gmail.readonly`` scope. A
            bare token takes its client from ``BITFAB_GMAIL_CLIENT_ID`` and
            ``BITFAB_GMAIL_CLIENT_SECRET``. ``None`` reads the
            ``BITFAB_GMAIL_CREDENTIALS`` environment variable, a JSON object
            mapping address to credential. Credentials and access tokens are
            never written to spans, sandbox state, or the run's trace.
        when_no_recording: ``"recorded"`` mode only. What a scenario run does with a
            trace that has no Gmail recording, such as one from before
            Gmail recording was turned on. ``"fail"`` (default) fails the scenario
            run on the first call that needs Gmail's original data, even when
            your code catches the error, and the error names the ways to
            run it. ``"empty"`` starts from an empty Gmail instead: searches
            find nothing and opening a message is not found, and the scenario run goes
            on. A trace that did record Gmail is run from its recording
            either way, and with ``start`` this has no effect.
        inside_trace_only: ``True`` answers only the calls your traced
            function makes before it returns. A call made outside it, such as
            one in a background task that runs after the response, goes to the
            real service, and what it writes there stays. ``False`` (default)
            answers every call during a scenario run.
    """
    when = checked_when_no_recording(GMAIL_SANDBOX_NAME, when_no_recording)
    if mode == READ_REAL_WRITE_FAKE:
        refuse_empty_start(GMAIL_SANDBOX_NAME, mode, when)
        if start is not None:
            raise ValueError(
                f'gmail_sandbox(start=...) builds a recorded mailbox; mode="'
                f'{READ_REAL_WRITE_FAKE}" reads the real one instead. Pass one '
                "or the other."
            )
        live = LiveGmail(credentials, _transport)
        return Sandbox(
            name=GMAIL_SANDBOX_NAME,
            match=is_gmail_call,
            handle=lambda state, call: answer_live_gmail_call(
                state, call, account, live
            ),
            start=start_live(live),
            integration="gmail",
            mode=READ_REAL_WRITE_FAKE,
            load=_load_live,
            is_write=is_gmail_write,
            accessed_object=gmail_accessed_object,
            inside_trace_only=inside_trace_only,
        )
    if mode != RECORDED:
        raise ValueError(
            f"The Gmail sandbox has no mode {mode!r}. Its modes are "
            f"{', '.join(repr(m) for m in GMAIL_MODES)}."
        )
    if credentials is not None:
        raise ValueError(
            f'gmail_sandbox(credentials=...) is for mode="{READ_REAL_WRITE_FAKE}"; '
            f'mode="{RECORDED}" never reads the real mailbox.'
        )
    return Sandbox(
        name=GMAIL_SANDBOX_NAME,
        match=is_gmail_call,
        handle=lambda state, call: answer_gmail_call(state, call, account),
        start=(
            (lambda ctx: mailbox_from_original_trace(ctx, when))
            if start is None
            else lambda ctx: as_mailboxes(ctx, start(ctx))
        ),
        integration="gmail",
        mode=RECORDED,
        load=lambda ctx, value: _load_recorded(ctx, value, when),
        is_write=is_gmail_write,
        accessed_object=gmail_accessed_object,
        inside_trace_only=inside_trace_only,
    )


GMAIL_MODES = (READ_REAL_WRITE_FAKE, RECORDED)
GMAIL_READ_VERBS = frozenset({"get", "list", "getProfile"})


GMAIL_USERS_PREFIX = "gmail.users."


def is_gmail_write(call: MockOverrideCtx) -> bool:
    return call.node.trace_function_key.rsplit(".", 1)[-1] not in GMAIL_READ_VERBS


def gmail_accessed_object(call: MockOverrideCtx) -> str | None:
    parts = call.node.trace_function_key[len(GMAIL_USERS_PREFIX) :].split(".")
    verb = parts.pop()
    if not parts:
        return "profile" if verb == "getProfile" else None
    params = call.kwargs
    object_id = params.get("id", params.get("sendAsEmail"))
    message_id = params.get("messageId")
    if isinstance(message_id, str) and isinstance(object_id, str):
        return f"messages/{message_id}/attachments/{object_id}"
    resource = "/".join(parts)
    return f"{resource}/{object_id}" if isinstance(object_id, str) else resource


def slack_sandbox(
    token: str | None = None,
    api_url: str | None = None,
    mode: str = READ_REAL_WRITE_FAKE,
    start: Callable[[SandboxStartCtx], Any] | None = None,
    _transport: SlackTransport | None = None,
    when_no_recording: str = FAIL,
    inside_trace_only: bool = False,
) -> Sandbox:
    """The Slack sandbox: answers Slack Web API calls during a scenario run, never sending a write to Slack.

    It answers calls made through ``slack_sdk``'s ``WebClient`` and
    ``AsyncWebClient`` and calls made with ``requests`` to ``slack.com/api``.
    Reads go to the real workspace as it stood when the original trace
    started: channel history and thread replies stop at that time, and search
    results after it are dropped. Messages, edits, deletions, reactions, new
    conversations and file uploads stay in the sandbox for the rest of the
    scenario run and show on later reads. A method it does not know is refused,
    and a missing or refused token fails the scenario run, even when the
    code being run catches the error.

    It is on in every scenario run, like the other built-in service sandboxes, in
    the mode the original trace recorded, else the client's, else
    ``"read-real-write-fake"``. Pass ``slack_sandbox(...)`` in ``sandboxes``
    to give it options, and ``sandboxes={"slack": False}`` on the scenario run to
    send Slack calls to Slack as in production.

    Args:
        token: ``"read-real-write-fake"`` mode only. The Slack token that
            reads the real workspace. ``None`` uses the ``BITFAB_SLACK_TOKEN``
            environment variable, and without that the token each
            call was made with. It is never written to a span, the sandbox's
            state, or the run's trace.
        api_url: ``"read-real-write-fake"`` mode only. Where reads are sent.
            ``None`` reads from the URL each call's client points
            at, which is ``https://slack.com/api/`` unless the client was
            given another.
        mode: ``"read-real-write-fake"`` (default) reads the real workspace
            as described above. ``"recorded"`` never reaches Slack and needs
            no token: it answers reads from the Slack calls the original
            trace recorded. Channel history and thread replies come from the
            messages the original run read, so a scenario run that reads them in a
            new way is still answered; any other read gets the recorded reply
            to the same call. A read the trace has nothing for fails the
            scenario run. ``"test-read-whole-object"`` answers the same way,
            and also from each thread the original run touched, read whole
            (every reply), and each channel it read history from, read for
            the 7 days before the read; a read the trace has nothing for gets
            Slack's own not-found error (``thread_not_found``,
            ``channel_not_found``) and the scenario run goes on. It needs the
            original run recorded with
            ``Bitfab(sandboxes={"slack": "test-read-whole-object"})``. Writes
            stay in the sandbox in every mode.
        start: ``"recorded"`` and ``"test-read-whole-object"`` modes only. Builds the
            workspace for one scenario run from a ``SandboxStartCtx``. Return
            ``{"recordedChannels": {channel_id: [message, ...]},
            "recordedReads": [{"method": ..., "params": {...},
            "response": {...}}]}``; either key may be left out. ``None`` uses
            ``recorded_start_state``. A sandbox store's Slack entry takes the
            same shape.
        when_no_recording: ``"recorded"`` and ``"test-read-whole-object"`` modes
            only. What a scenario run does with a trace that has no Slack
            recording, such as one from before Slack recording was turned on.
            ``"fail"`` (default) fails the scenario run on the first call that
            needs Slack's original data, even when your code catches the
            error, and the error names the ways to run it. ``"empty"`` starts
            from an empty Slack instead: lists and searches are empty and any
            other read gets Slack's not-found error, and the scenario run goes on. A
            trace that did record Slack is run from its recording either
            way, and with ``start`` this has no effect.
        inside_trace_only: ``True`` answers only the calls your traced
            function makes before it returns. A call made outside it, such as
            one in a background task that runs after the response, goes to the
            real service, and what it writes there stays. ``False`` (default)
            answers every call during a scenario run.
    """
    if mode != READ_REAL_WRITE_FAKE and (token is not None or api_url is not None):
        raise ValueError(
            f'slack_sandbox(token=..., api_url=...) are for mode="{READ_REAL_WRITE_FAKE}"; '
            f'mode="{mode}" never reads the real workspace.'
        )
    if mode == READ_REAL_WRITE_FAKE and start is not None:
        raise ValueError(
            f'slack_sandbox(start=...) builds a recorded workspace; mode="'
            f'{READ_REAL_WRITE_FAKE}" reads the real one instead. Pass one or the other.'
        )
    install_slack_interception()
    sandbox = build_slack_sandbox(
        token,
        api_url,
        _transport or urllib_transport,
        mode,
        start,
        when_no_recording,
    )
    return replace(sandbox, inside_trace_only=inside_trace_only)


def linear_sandbox(
    mode: str = LINEAR_READ_WHOLE_OBJECT,
    start: Callable[[SandboxStartCtx], Any] | None = None,
    when_no_recording: str = FAIL,
    inside_trace_only: bool = False,
) -> Sandbox:
    """The Linear sandbox: answers Linear GraphQL calls during a scenario run, never reaching Linear.

    It answers GraphQL requests to ``api.linear.app/graphql`` made with
    ``requests`` (and clients built on it, such as ``gql``'s requests
    transport) or ``httpx``, sync or async. Any other client that reaches
    ``api.linear.app`` while it is on is refused and fails the scenario run.

    With the ``linear`` integration on, the original run records each issue
    it reads whole, once per trace: every field Linear has for it, every
    list on it to the end (comments, sub-issues, relations, attachments,
    labels, history and the rest), and each user, team, state, project or
    other record those point to. It saves them, with every other Linear
    read the run made, in the sandbox store for the trace, and the scenario run
    starts from a copy of that, so a later read of a part of a recorded
    issue the original run never touched is still answered.

    Issue creates, updates, label changes, archives and deletes, and comment
    creates, edits and deletes stay in the sandbox and show on later reads.
    A mutation it does not know is refused. It is on by default; turn it off
    with ``sandboxes={"linear": False}`` on the client or the scenario run.

    Args:
        mode: ``"test-read-whole-object"`` (default) answers a read the saved
            state has nothing for, such as an issue the original run never
            read or a list with other filters, with Linear's ``Entity not
            found`` error for that field, and a write to such an object the
            same way, so the scenario run goes on without reaching Linear. Each
            read is listed in ``readsFromTrace`` on the run's trace, with
            ``found`` false for those. ``"recorded"`` fails the scenario run on
            such a read or write instead. Neither mode ever reaches Linear.
        start: Builds the workspace for one scenario run from a
            ``SandboxStartCtx``, in place of the recording. Return
            ``{"viewer": {...}, "teams": [...], "workflowStates": [...],
            "issues": [...], "comments": [...], "users": [...],
            "projects": [...], "issueLabels": [...]}``, each a list of
            objects shaped as Linear's GraphQL API returns them; a nested
            object with an ``id``, such as an issue's ``team``, links to that
            entity, and each issue counts as whole. State seeded for Linear
            in a sandbox store takes the same shape.
        when_no_recording: What a scenario run does with a trace that has no
            Linear recording, such as one from before Linear recording was turned on.
            ``"fail"`` (default) fails the scenario run on the first call that
            needs Linear's original data, even when your code catches
            the error, and the error names the ways to run it. ``"empty"``
            starts from an empty Linear instead: lists are empty and any other
            read gets ``Entity not found``, and the scenario run goes on. A trace that
            did record Linear is run from its recording either way, and
            with ``start`` this has no effect.
        inside_trace_only: ``True`` answers only the calls your traced
            function makes before it returns. A call made outside it, such as
            one in a background task that runs after the response, goes to the
            real service, and what it writes there stays. ``False`` (default)
            answers every call during a scenario run.
    """
    if mode not in LINEAR_MODES:
        raise ValueError(
            f"The Linear sandbox has no mode {mode!r}. Its modes are "
            f"{', '.join(repr(m) for m in LINEAR_MODES)}."
        )
    install_linear_interception()
    sandbox = build_linear_sandbox(start, mode, when_no_recording)
    return replace(sandbox, inside_trace_only=inside_trace_only)


def jira_sandbox(
    mode: str = JIRA_READ_WHOLE_OBJECT,
    start: Callable[[SandboxStartCtx], Any] | None = None,
    when_no_recording: str = FAIL,
    inside_trace_only: bool = False,
) -> Sandbox:
    """The Jira sandbox: answers Jira REST calls during a scenario run, never reaching Jira.

    It answers REST requests to Jira Cloud (``<site>.atlassian.net/rest/api/2`` or ``3``, or ``api.atlassian.com/ex/jira/<cloud id>/rest/api/...``) made with ``requests`` (and clients built on it, such as the ``jira`` and ``atlassian-python-api`` packages) or
    ``httpx``, sync or async. Any other request to Jira's API while it is on is
    refused and fails the scenario run.

    With ``Bitfab(sandboxes={"jira": "test-read-whole-object"})``, the original run records each issue
    it reads any part of, or changes, whole, once per trace: every field (``fields=*all``) and every comment, read with the same API version the run used. It saves
    them, with every other Jira read the run made, in the sandbox store for the
    trace, and the scenario run starts from a copy of that, so a later read of a part
    of a recorded issue the original run never touched is still answered.
    Issue edits and comments added or edited stay in the sandbox and show on later reads. It is on by default;
    turn it off with ``sandboxes={"jira": False}`` on the client or the scenario run.

    Args:
        mode: ``"test-read-whole-object"`` (default) answers a read the saved
            state has nothing for, such as an issue the original run never read or a search it never made, with Jira's 404, and a
            write to such an object the same way, so the scenario run goes on without
            reaching Jira. Each read is listed in ``readsFromTrace`` on the
            run's trace, with ``found`` false for those. ``"recorded"`` fails
            the scenario run on such a read or write instead. Neither mode ever
            reaches Jira.
        start: Builds the state for one scenario run from a
            ``SandboxStartCtx``, in place of the recording. Return ``{"issues": [...]}``, each an issue shaped as Jira returns it, with its comments in ``"comments"``.
            Each one counts as whole. State seeded for Jira in a sandbox
            store takes the same shape.
        when_no_recording: What a scenario run does with a trace that has no
            Jira recording, such as one from before Jira recording was turned on.
            ``"fail"`` (default) fails the scenario run on the first call that
            needs Jira's original data, even when your code catches the
            error, and the error names the ways to run it. ``"empty"`` starts
            from an empty Jira instead: searches find nothing and any other read
            or edit gets Jira's 404, and the scenario run goes on. A trace that did
            record Jira is run from its recording either way, and with
            ``start`` this has no effect.
        inside_trace_only: ``True`` answers only the calls your traced
            function makes before it returns. A call made outside it, such as
            one in a background task that runs after the response, goes to the
            real service, and what it writes there stays. ``False`` (default)
            answers every call during a scenario run.
    """
    if mode not in JIRA_MODES:
        raise ValueError(
            f"The Jira sandbox has no mode {mode!r}. Its modes are "
            f"{', '.join(repr(m) for m in JIRA_MODES)}."
        )
    install_jira_interception()
    sandbox = build_jira_sandbox(start, mode, when_no_recording)
    return replace(sandbox, inside_trace_only=inside_trace_only)


def notion_sandbox(
    mode: str = NOTION_READ_WHOLE_OBJECT,
    start: Callable[[SandboxStartCtx], Any] | None = None,
    when_no_recording: str = FAIL,
    inside_trace_only: bool = False,
) -> Sandbox:
    """The Notion sandbox: answers Notion REST calls during a scenario run, never reaching Notion.

    It answers requests to ``api.notion.com/v1`` made with ``requests`` (and clients built on it) or
    ``httpx``, sync or async. Any other request to Notion's API while it is on is
    refused and fails the scenario run.

    With ``Bitfab(sandboxes={"notion": "test-read-whole-object"})``, the original run records each page
    it reads any part of, or changes, whole, once per trace: its properties, every block on it (nested blocks included, child pages and databases left out) and its page-level comments. It saves
    them, with every other Notion read the run made, in the sandbox store for the
    trace, and the scenario run starts from a copy of that, so a later read of a part
    of a recorded page the original run never touched is still answered.
    Page property updates, appended blocks and new comments stay in the sandbox and show on later reads. It is on by default;
    turn it off with ``sandboxes={"notion": False}`` on the client or the scenario run.

    Args:
        mode: ``"test-read-whole-object"`` (default) answers a read the saved
            state has nothing for, such as a page the original run never read or a query it never made, with Notion's ``object_not_found``, and a
            write to such an object the same way, so the scenario run goes on without
            reaching Notion. Each read is listed in ``readsFromTrace`` on the
            run's trace, with ``found`` false for those. ``"recorded"`` fails
            the scenario run on such a read or write instead. Neither mode ever
            reaches Notion.
        start: Builds the state for one scenario run from a
            ``SandboxStartCtx``, in place of the recording. Return ``{"pages": [...]}``, each a page shaped as Notion returns it, with its blocks in ``"blocks"`` (each block's own in ``"children"``) and its comments in ``"comments"``.
            Each one counts as whole. State seeded for Notion in a sandbox
            store takes the same shape.
        when_no_recording: What a scenario run does with a trace that has no
            Notion recording, such as one from before Notion recording was turned on.
            ``"fail"`` (default) fails the scenario run on the first call that
            needs Notion's original data, even when your code catches
            the error, and the error names the ways to run it. ``"empty"``
            starts from an empty Notion instead: queries and searches find
            nothing and any other read or edit gets ``object_not_found``, and
            the scenario run goes on. A trace that did record Notion is run from
            its recording either way, and with ``start`` this has no effect.
        inside_trace_only: ``True`` answers only the calls your traced
            function makes before it returns. A call made outside it, such as
            one in a background task that runs after the response, goes to the
            real service, and what it writes there stays. ``False`` (default)
            answers every call during a scenario run.
    """
    if mode not in NOTION_MODES:
        raise ValueError(
            f"The Notion sandbox has no mode {mode!r}. Its modes are "
            f"{', '.join(repr(m) for m in NOTION_MODES)}."
        )
    install_notion_interception()
    sandbox = build_notion_sandbox(start, mode, when_no_recording)
    return replace(sandbox, inside_trace_only=inside_trace_only)


@dataclass(frozen=True)
class ServiceModes:
    sandbox_name: str
    default_mode: str
    modes: Mapping[str, Callable[[], Sandbox]]


SERVICE_MODES: dict[str, ServiceModes] = {
    "gmail": ServiceModes(
        sandbox_name=GMAIL_SANDBOX_NAME,
        default_mode=RECORDED,
        modes={
            READ_REAL_WRITE_FAKE: lambda: gmail_sandbox(mode=READ_REAL_WRITE_FAKE),
            RECORDED: lambda: gmail_sandbox(mode=RECORDED),
        },
    ),
    "github": ServiceModes(
        sandbox_name=GITHUB_SANDBOX_NAME,
        default_mode=READ_REAL_WRITE_FAKE,
        modes={
            READ_REAL_WRITE_FAKE: github_sandbox,
            GITHUB_READ_WHOLE_OBJECT: lambda: github_sandbox(
                mode=GITHUB_READ_WHOLE_OBJECT
            ),
        },
    ),
    "linear": ServiceModes(
        sandbox_name=LINEAR_SANDBOX_NAME,
        default_mode=LINEAR_READ_WHOLE_OBJECT,
        modes={
            LINEAR_READ_WHOLE_OBJECT: linear_sandbox,
            RECORDED: lambda: linear_sandbox(mode=RECORDED),
        },
    ),
    "jira": ServiceModes(
        sandbox_name=JIRA_SANDBOX_NAME,
        default_mode=JIRA_READ_WHOLE_OBJECT,
        modes={
            JIRA_READ_WHOLE_OBJECT: jira_sandbox,
            RECORDED: lambda: jira_sandbox(mode=RECORDED),
        },
    ),
    "notion": ServiceModes(
        sandbox_name=NOTION_SANDBOX_NAME,
        default_mode=NOTION_READ_WHOLE_OBJECT,
        modes={
            NOTION_READ_WHOLE_OBJECT: notion_sandbox,
            RECORDED: lambda: notion_sandbox(mode=RECORDED),
        },
    ),
    "slack": ServiceModes(
        sandbox_name=SLACK_SANDBOX_NAME,
        default_mode=READ_REAL_WRITE_FAKE,
        modes={
            READ_REAL_WRITE_FAKE: slack_sandbox,
            RECORDED: lambda: slack_sandbox(mode=RECORDED),
            SLACK_READ_WHOLE_OBJECT: lambda: slack_sandbox(
                mode=SLACK_READ_WHOLE_OBJECT
            ),
        },
    ),
    BROWSERBASE_SERVICE: ServiceModes(
        sandbox_name=BROWSERBASE_SANDBOX_NAME,
        default_mode=BROWSERBASE_RECORDED,
        modes={BROWSERBASE_RECORDED: browserbase_sandbox},
    ),
    DATETIME_SANDBOX_NAME: ServiceModes(
        sandbox_name=DATETIME_SANDBOX_NAME,
        default_mode=DATETIME_RECORDED,
        modes={DATETIME_RECORDED: datetime_sandbox},
    ),
}


# TODO: add a Postgres sandbox mode for an Ardent branch, beside "neon-branch".


@dataclass(frozen=True)
class _PostgresSandbox(Sandbox):
    options: Mapping[str, Any] = field(default_factory=dict)


def _answers_nothing(_node: Any) -> bool:
    return False


def _no_answer(_state: Any, _call: MockOverrideCtx) -> None:
    return None


def postgres_sandbox(
    *,
    min_cu: float | None = None,
    max_cu: float | None = None,
    warmup_sql: str | None = None,
) -> Sandbox:
    """The Postgres sandbox: each scenario run uses its own copy of
    your database as it stood when the original trace ran.

    Pass it in ``sandboxes`` to turn it on with settings::

        client.run_scenarios(fn, sandboxes=[postgres_sandbox(min_cu=4, max_cu=4)])

    With no settings, ``sandboxes={"postgres": True}`` does the same.
    Inside the function being run, build your database client from
    :func:`bitfab.postgres_sandbox_url`.

    Args:
        min_cu: Autoscaling floor for the copy's compute, in Neon Compute
            Units (0.25 to 56). Raise it when the copy is provisioned smaller
            than the database it stands in for.
        max_cu: Autoscaling ceiling for the copy's compute. Set it equal to
            ``min_cu`` to pin the size, which keeps items comparable.
        warmup_sql: SQL that warms the copy's cache. It runs before your
            function sees the copy, so its time is not charged to the
            call. Invalid SQL fails the item.
    """
    options = {
        key: value
        for key, value in (
            ("min_cu", min_cu),
            ("max_cu", max_cu),
            ("warmup_sql", warmup_sql),
        )
        if value is not None
    }
    return _PostgresSandbox(
        name=POSTGRES_SANDBOX_NAME,
        match=_answers_nothing,
        handle=_no_answer,
        mode=NEON_BRANCH,
        options=options,
    )


def _owns_postgres_name(sandbox: Sandbox) -> bool:
    return isinstance(sandbox, _PostgresSandbox) or (
        sandbox.name == POSTGRES_SANDBOX_NAME and is_sandbox_off(sandbox)
    )


def postgres_sandbox_request(
    sandboxes: Sequence[Sandbox] | None,
    service_settings: Mapping[str, SandboxModeSetting] | None,
) -> tuple[bool, Mapping[str, Any]] | None:
    passed = [s for s in sandboxes or [] if _owns_postgres_name(s)]
    from_settings = postgres_sandbox_setting(service_settings)
    if len(passed) > 1:
        raise ValueError(
            f"sandboxes has more than one sandbox named {POSTGRES_SANDBOX_NAME}."
        )
    if not passed:
        return None if from_settings is None else (from_settings, {})
    if from_settings is not None:
        raise ValueError(
            f"The {POSTGRES_SANDBOX_NAME} sandbox is set twice in sandboxes; "
            "set it once."
        )
    sandbox = passed[0]
    if is_sandbox_off(sandbox):
        return (False, {})
    return (True, sandbox.options if isinstance(sandbox, _PostgresSandbox) else {})


def postgres_sandbox_setting(
    service_settings: Mapping[str, SandboxModeSetting] | None,
    where: str = "sandboxes",
) -> bool | None:
    if not service_settings or POSTGRES_SANDBOX_NAME not in service_settings:
        return None
    setting: Any = service_settings[POSTGRES_SANDBOX_NAME]
    if setting is True or setting == NEON_BRANCH:
        return True
    if setting is False:
        return False
    if not isinstance(setting, str):
        raise TypeError(
            f"{where}[{POSTGRES_SANDBOX_NAME!r}] must be True, False, or a "
            f"mode name, not {type(setting).__name__}."
        )
    raise ValueError(
        f"The {POSTGRES_SANDBOX_NAME} sandbox has no mode {setting!r}. Its modes "
        f"are {NEON_BRANCH!r}."
    )


def default_sandboxes() -> list[Sandbox]:
    return [
        gmail_sandbox(),
        github_sandbox(),
        linear_sandbox(),
        jira_sandbox(),
        notion_sandbox(),
        slack_sandbox(),
        browserbase_sandbox(),
    ]


def _configured(service: str, setting: Any, where: str = "sandboxes") -> Sandbox:
    found = SERVICE_MODES.get(service)
    if found is None:
        raise ValueError(
            f"{where} has no service {service!r}. Its services are "
            f"{', '.join(repr(s) for s in [*SERVICE_MODES, POSTGRES_SANDBOX_NAME])}."
        )
    if setting is False:
        return sandbox_off(found.sandbox_name)
    if setting is True:
        return found.modes[found.default_mode]()
    if not isinstance(setting, str):
        raise TypeError(
            f"{where}[{service!r}] must be True, False, or a mode name, "
            f"not {type(setting).__name__}."
        )
    build = found.modes.get(setting)
    if build is None:
        raise ValueError(
            f"The {found.sandbox_name} sandbox has no mode {setting!r}. Its modes "
            f"are {', '.join(repr(m) for m in found.modes)}."
        )
    return build()


def resolve_sandboxes(
    sandboxes: Sequence[Sandbox] | None,
    service_settings: Mapping[str, Any] | None,
) -> list[Sandbox]:
    sandboxes = [s for s in sandboxes or [] if not _owns_postgres_name(s)]
    configured = [
        _configured(service, setting)
        for service, setting in (service_settings or {}).items()
        if service != POSTGRES_SANDBOX_NAME
    ]
    passed = {sandbox.name for sandbox in sandboxes or []}
    both = sorted(passed & {sandbox.name for sandbox in configured})
    if both:
        raise ValueError(
            f"The {', '.join(both)} sandbox is set twice in sandboxes; set it once."
        )
    return combine_sandboxes([*(sandboxes or []), *configured], default_sandboxes())


STARTS_FROM_THE_TRACE: Mapping[str, Callable[..., Sandbox]] = {
    "gmail": gmail_sandbox,
    "github": github_sandbox,
    "linear": linear_sandbox,
    "jira": jira_sandbox,
    "notion": notion_sandbox,
    "slack": slack_sandbox,
}


SANDBOXES_ENV = "BITFAB_SANDBOXES"
RECORDS_NOTHING = (POSTGRES_SANDBOX_NAME, DATETIME_SANDBOX_NAME)
SANDBOX_RECORDING_CONTEXT_KEY = "__bitfabSandboxRecording"
RECORD_MODE = "mode"
RECORD_EVERY_MODE = "every-mode"
RECORD_SETTINGS = (RECORD_MODE, RECORD_EVERY_MODE)
SandboxSetting = Union[bool, str, Sandbox, Mapping[str, Any]]


@dataclass(frozen=True)
class ModeRecording:
    needs: frozenset[str]
    replays_in: tuple[str, ...]
    missing: str


@dataclass(frozen=True)
class ServiceRecording:
    widest: str
    modes: Mapping[str, ModeRecording]


SERVICE_RECORDINGS: dict[str, ServiceRecording] = {
    "gmail": ServiceRecording(
        widest=RECORDED,
        modes={
            RECORDED: ModeRecording(
                frozenset({REPLIES}),
                (RECORDED, READ_REAL_WRITE_FAKE),
                "Gmail replies",
            ),
            READ_REAL_WRITE_FAKE: ModeRecording(
                frozenset({ACCOUNTS}), (READ_REAL_WRITE_FAKE,), "Gmail account list"
            ),
        },
    ),
    "slack": ServiceRecording(
        widest=SLACK_READ_WHOLE_OBJECT,
        modes={
            SLACK_READ_WHOLE_OBJECT: ModeRecording(
                frozenset({REPLIES, WHOLE_OBJECTS}),
                (SLACK_READ_WHOLE_OBJECT, RECORDED, READ_REAL_WRITE_FAKE),
                "whole Slack threads",
            ),
            RECORDED: ModeRecording(
                frozenset({REPLIES}),
                (RECORDED, READ_REAL_WRITE_FAKE),
                "Slack replies",
            ),
            READ_REAL_WRITE_FAKE: ModeRecording(
                frozenset(), (READ_REAL_WRITE_FAKE,), "start time"
            ),
        },
    ),
    "linear": ServiceRecording(
        widest=LINEAR_READ_WHOLE_OBJECT,
        modes={
            LINEAR_READ_WHOLE_OBJECT: ModeRecording(
                frozenset({REPLIES, WHOLE_OBJECTS}),
                (LINEAR_READ_WHOLE_OBJECT, RECORDED),
                "whole Linear issues",
            ),
            RECORDED: ModeRecording(
                frozenset({REPLIES}), (RECORDED,), "Linear replies"
            ),
        },
    ),
    "jira": ServiceRecording(
        widest=JIRA_READ_WHOLE_OBJECT,
        modes={
            JIRA_READ_WHOLE_OBJECT: ModeRecording(
                frozenset({REPLIES, WHOLE_OBJECTS}),
                (JIRA_READ_WHOLE_OBJECT, RECORDED),
                "whole Jira issues",
            ),
            RECORDED: ModeRecording(frozenset({REPLIES}), (RECORDED,), "Jira replies"),
        },
    ),
    "notion": ServiceRecording(
        widest=NOTION_READ_WHOLE_OBJECT,
        modes={
            NOTION_READ_WHOLE_OBJECT: ModeRecording(
                frozenset({REPLIES, WHOLE_OBJECTS}),
                (NOTION_READ_WHOLE_OBJECT, RECORDED),
                "whole Notion pages",
            ),
            RECORDED: ModeRecording(
                frozenset({REPLIES}), (RECORDED,), "Notion replies"
            ),
        },
    ),
    "github": ServiceRecording(
        widest=GITHUB_READ_WHOLE_OBJECT,
        modes={
            GITHUB_READ_WHOLE_OBJECT: ModeRecording(
                frozenset({WHOLE_OBJECTS}),
                (GITHUB_READ_WHOLE_OBJECT, READ_REAL_WRITE_FAKE),
                "whole pull requests",
            ),
            READ_REAL_WRITE_FAKE: ModeRecording(
                frozenset(), (READ_REAL_WRITE_FAKE,), "GitHub snapshot"
            ),
        },
    ),
    BROWSERBASE_SERVICE: ServiceRecording(
        widest=BROWSERBASE_RECORDED,
        modes={
            BROWSERBASE_RECORDED: ModeRecording(
                frozenset({WEB_DATA}), (BROWSERBASE_RECORDED,), WEB_DATA
            ),
        },
    ),
}


@dataclass(frozen=True)
class SandboxRecording:
    mode: str
    record: str

    def recorded(self, service: str) -> ModeRecording:
        found = SERVICE_RECORDINGS[service]
        return found.modes[
            found.widest if self.record == RECORD_EVERY_MODE else self.mode
        ]

    def needs(self, service: str) -> frozenset[str]:
        return self.recorded(service).needs

    def note(self, service: str) -> dict[str, Any]:
        return {
            "modes": list(self.recorded(service).replays_in),
            "record": self.record,
        }


@dataclass(frozen=True)
class ClientSandboxes:
    replay: dict[str, Any]
    recording: dict[str, SandboxRecording]

    def recording_needs(self) -> dict[str, frozenset[str]]:
        return {
            service: recording.needs(service)
            for service, recording in self.recording.items()
        }

    def note(self) -> dict[str, Any]:
        return {
            service: recording.note(service)
            for service, recording in self.recording.items()
        }


def _services() -> str:
    return ", ".join(repr(s) for s in [*SERVICE_MODES, POSTGRES_SANDBOX_NAME])


def _sandbox_name_of(service: str) -> str:
    found = SERVICE_MODES.get(service)
    return found.sandbox_name if found is not None else POSTGRES_SANDBOX_NAME


def _checked_mode(where: str, service: str, mode: Any) -> str:
    if service == POSTGRES_SANDBOX_NAME:
        modes: Sequence[str] = (NEON_BRANCH,)
        default = NEON_BRANCH
    else:
        modes = tuple(SERVICE_MODES[service].modes)
        default = SERVICE_MODES[service].default_mode
    if mode is True:
        return default
    if not isinstance(mode, str):
        raise TypeError(
            f"{where}[{service!r}] must be True, False, a mode name, a Sandbox, "
            f'or {{"mode": ..., "record": "{RECORD_EVERY_MODE}"}}, not '
            f"{type(mode).__name__}."
        )
    if mode not in modes:
        raise ValueError(
            f"The {_sandbox_name_of(service)} sandbox has no mode {mode!r}. Its "
            f"modes are {', '.join(repr(m) for m in modes)}."
        )
    return mode


def _with_trace_limit(sandbox: Sandbox, inside_trace_only: bool) -> Sandbox:
    return replace(sandbox, inside_trace_only=inside_trace_only)


def _checked_inside_trace_only(
    where: str, service: str, setting: Mapping[str, Any]
) -> bool:
    value = setting.get("inside_trace_only", False)
    if not isinstance(value, bool):
        raise TypeError(
            f"{where}[{service!r}] inside_trace_only must be True or False, not "
            f"{type(value).__name__}."
        )
    if value and service == POSTGRES_SANDBOX_NAME:
        raise ValueError(
            f"{where}[{service!r}] takes no inside_trace_only: a query goes to the "
            "database your code connected to, so connect to your real database for "
            "the ones that should reach it."
        )
    return value


def _parsed_setting(
    where: str, service: str, setting: Any
) -> tuple[Any, SandboxRecording | None]:
    if service not in SERVICE_MODES and service != POSTGRES_SANDBOX_NAME:
        raise ValueError(
            f"{where} has no service {service!r}. Its services are {_services()}."
        )
    if setting is False:
        return False, None
    if isinstance(setting, Sandbox):
        if setting.name != _sandbox_name_of(service):
            raise ValueError(
                f"{where}[{service!r}] is the {setting.name} sandbox; pass the "
                f"{_sandbox_name_of(service)} sandbox for {service!r}."
            )
        if is_sandbox_off(setting) or setting.mode is None:
            return setting, None
        return setting, SandboxRecording(setting.mode, RECORD_MODE)
    if isinstance(setting, Mapping):
        unknown = sorted(
            set(setting) - {"mode", "record", "when_no_recording", "inside_trace_only"}
        )
        if unknown or "mode" not in setting:
            raise ValueError(
                f'{where}[{service!r}] takes {{"mode": ..., "record": ..., '
                f'"when_no_recording": ..., "inside_trace_only": ...}}; got '
                f"{dict(setting)!r}."
            )
        record = setting.get("record", RECORD_MODE)
        if record not in RECORD_SETTINGS:
            raise ValueError(
                f"{where}[{service!r}] record must be "
                f"{' or '.join(repr(r) for r in RECORD_SETTINGS)}; got {record!r}."
            )
        mode = _checked_mode(where, service, setting["mode"])
        inside_trace_only = _checked_inside_trace_only(where, service, setting)
        when = setting.get("when_no_recording", FAIL)
        name = _sandbox_name_of(service)
        if checked_when_no_recording(name, when) == EMPTY:
            build = STARTS_FROM_THE_TRACE.get(service)
            if build is None:
                refuse_empty_start(name, mode, when)
            else:
                return (
                    _with_trace_limit(
                        build(mode=mode, when_no_recording=when), inside_trace_only
                    ),
                    SandboxRecording(mode, record),
                )
        if inside_trace_only:
            return (
                _with_trace_limit(SERVICE_MODES[service].modes[mode](), True),
                SandboxRecording(mode, record),
            )
        return mode, SandboxRecording(mode, record)
    mode = _checked_mode(where, service, setting)
    return mode, SandboxRecording(mode, RECORD_MODE)


def _skip_from_env(part: str, reason: str) -> None:
    warn_once(
        f"bad-sandboxes-env:{part}",
        f"{SANDBOXES_ENV} entry {part!r} is skipped: {reason}",
    )


def _sandboxes_from_env(
    in_code: Mapping[str, Any], turned_off: Sequence[str]
) -> dict[str, tuple[Any, SandboxRecording | None]]:
    raw = os.environ.get(SANDBOXES_ENV, "")
    found: dict[str, tuple[Any, SandboxRecording | None]] = {}
    for part in (p.strip() for p in raw.split(",")):
        if not part:
            continue
        service, separator, value = (piece.strip() for piece in part.partition("="))
        service = service.lower()
        if not separator or not service or not value:
            _skip_from_env(
                part,
                "it takes service=mode pairs separated by commas, such as "
                "gmail=recorded,slack=read-real-write-fake.",
            )
            continue
        if service in in_code:
            continue
        lowered = value.lower()
        setting = True if lowered == "true" else False if lowered == "false" else value
        try:
            parsed = _parsed_setting(SANDBOXES_ENV, service, setting)
        except (TypeError, ValueError) as error:
            _skip_from_env(part, str(error))
            continue
        if parsed[1] is not None and service in turned_off:
            _skip_from_env(
                part,
                f"Bitfab(integrations={{{service!r}: False}}) turns {service} "
                "recording off.",
            )
            continue
        found[service] = parsed
    return found


def resolve_client_sandboxes(
    sandboxes: Mapping[str, SandboxSetting] | None,
    turned_off: Sequence[str] = (),
) -> ClientSandboxes:
    if sandboxes is not None and not isinstance(sandboxes, Mapping):
        raise TypeError(
            "Bitfab(sandboxes=...) takes a dict keyed by service, such as "
            '{"gmail": "recorded"}.'
        )
    in_code = dict(sandboxes or {})
    parsed: dict[str, tuple[Any, SandboxRecording | None]] = {}
    for service, setting in in_code.items():
        value, recorded = _parsed_setting("Bitfab(sandboxes=...)", service, setting)
        if (
            recorded is not None
            and service in turned_off
            and service != POSTGRES_SANDBOX_NAME
        ):
            raise ValueError(
                f"Bitfab(integrations={{{service!r}: False}}) turns {service} "
                f"recording off, and Bitfab(sandboxes=...) sets a {service} "
                f"mode, which records what that mode needs. Drop one of them."
            )
        parsed[service] = (value, recorded)
    warn_of_blocks_used_as_settings(value for value, _recorded in parsed.values())
    parsed.update(_sandboxes_from_env(in_code, turned_off))
    if parsed.get(BROWSERBASE_SERVICE, (False, None))[0] is not False:
        install_browserbase_sandbox()
    return ClientSandboxes(
        {service: value for service, (value, _recorded) in parsed.items()},
        {
            service: recorded
            for service, (_value, recorded) in parsed.items()
            if recorded is not None and service not in RECORDS_NOTHING
        },
    )


def _owns_name(sandbox: Sandbox, service: str) -> bool:
    if service == POSTGRES_SANDBOX_NAME:
        return _owns_postgres_name(sandbox)
    return sandbox.name == _sandbox_name_of(service)


def _check_deprecated_sandbox_modes(
    sandboxes: Sequence[Sandbox] | Mapping[str, SandboxSetting] | None,
    sandbox_modes: Mapping[str, Any] | None,
) -> None:
    # Errors about a value passed through the deprecated alias name the alias,
    # so they are raised here, before its dict merges with sandboxes.
    for service, setting in (sandbox_modes or {}).items():
        if service == POSTGRES_SANDBOX_NAME:
            postgres_sandbox_setting({service: setting}, "sandbox_modes")
        else:
            _configured(service, setting, "sandbox_modes")
    if sandboxes is None or isinstance(sandboxes, Mapping):
        return
    both = sorted(
        service
        for service in sandbox_modes or {}
        if any(_owns_name(sandbox, service) for sandbox in sandboxes)
    )
    if both:
        raise ValueError(
            f"{', '.join(both)} is set in both sandboxes and sandbox_modes; "
            "set it in sandboxes only."
        )


def replay_sandbox_settings(
    client_sandboxes: Mapping[str, Any] | None,
    sandboxes: Sequence[Sandbox] | Mapping[str, SandboxSetting] | None,
    sandbox_modes: Mapping[str, Any] | None,
) -> tuple[list[Sandbox], dict[str, Any]]:
    if sandbox_modes is not None:
        warn_once(
            "deprecated-sandbox-modes",
            "run_scenarios(sandbox_modes=...) is deprecated; pass the same dict as "
            "run_scenarios(sandboxes=...) instead.",
        )
    _check_deprecated_sandbox_modes(sandboxes, sandbox_modes)
    listed: list[Sandbox] = []
    modes: dict[str, Any] = {}
    if isinstance(sandboxes, Mapping):
        both = sorted(set(sandboxes) & set(sandbox_modes or {}))
        if both:
            raise ValueError(
                f"{', '.join(both)} is set in both sandboxes and sandbox_modes; "
                "set it in sandboxes only."
            )
        for service, setting in sandboxes.items():
            value, _recorded = _parsed_setting("sandboxes", service, setting)
            if isinstance(value, Sandbox):
                listed.append(value)
            else:
                modes[service] = value
    else:
        listed = list(sandboxes or [])
    warn_of_blocks_used_as_settings(listed)
    modes.update(sandbox_modes or {})
    for service, value in (client_sandboxes or {}).items():
        if value is False and service != POSTGRES_SANDBOX_NAME:
            continue
        if service in modes or any(_owns_name(s, service) for s in listed):
            continue
        if isinstance(value, Sandbox):
            listed.append(value)
        else:
            modes[service] = value
    return listed, modes


def seed_sandboxes(
    sandboxes: Sequence[Sandbox] | Mapping[str, SandboxSetting] | None,
    client_sandboxes: Mapping[str, Any],
) -> list[Sandbox]:
    from_client = {
        service: value
        for service, value in client_sandboxes.items()
        if service != BROWSERBASE_SERVICE
        or (isinstance(value, Sandbox) and serves_recording_in_seed(value))
    }
    listed, settings = replay_sandbox_settings(from_client, sandboxes, None)
    passed = [sandbox for sandbox in listed if not is_sandbox_off(sandbox)]
    turned_on = {
        service: value for service, value in settings.items() if value is not False
    }
    if POSTGRES_SANDBOX_NAME in turned_on or any(
        _owns_postgres_name(sandbox) for sandbox in passed
    ):
        raise ValueError(
            "A seed cannot run the postgres sandbox: it answers queries against "
            "the database branch a scenario run leases, and seeding leases none. Turn "
            'it off for this seed with sandboxes={"postgres": False}, and the '
            "function's queries go to the database it connects to."
        )
    configured = [
        _configured(service, setting) for service, setting in turned_on.items()
    ]
    return combine_sandboxes([*passed, *configured], [])


def _service_of(sandbox: Sandbox) -> str | None:
    return next(
        (s for s, found in SERVICE_MODES.items() if found.sandbox_name == sandbox.name),
        None,
    )


def sandbox_recording_of(contexts: Any) -> dict[str, Any] | None:
    if not isinstance(contexts, list):
        return None
    for context in contexts:
        if isinstance(context, dict) and isinstance(
            context.get(SANDBOX_RECORDING_CONTEXT_KEY), dict
        ):
            return dict(context[SANDBOX_RECORDING_CONTEXT_KEY])
    return None


def recorded_modes_of(
    sandbox_recording: Mapping[str, Any] | None, sandbox: Sandbox
) -> tuple[str, ...] | None:
    service = _service_of(sandbox)
    entry = (sandbox_recording or {}).get(service) if service else None
    if not isinstance(entry, Mapping) or not isinstance(entry.get("modes"), list):
        return None
    return tuple(mode for mode in entry["modes"] if isinstance(mode, str))


def refuse_unrecorded_modes(
    sandbox_recording: Mapping[str, Any] | None, sandboxes: Sequence[Sandbox] | None
) -> None:
    if not sandbox_recording:
        return
    for sandbox in sandboxes or []:
        service = _service_of(sandbox)
        recorded_modes = recorded_modes_of(sandbox_recording, sandbox)
        if (
            service is None
            or recorded_modes is None
            or is_sandbox_off(sandbox)
            or sandbox.mode is None
        ):
            continue
        if sandbox.mode in recorded_modes:
            continue
        found = SERVICE_RECORDINGS[service].modes.get(sandbox.mode)
        missing = found.missing if found else f"{sandbox.name} recording"
        replay_in = (
            f"Run {sandbox.name} in {recorded_modes[0]}, or record"
            if recorded_modes
            else "Record"
        )
        raise ValueError(
            f"This trace recorded {sandbox.name} for "
            f"{' and '.join(recorded_modes)} only, so it has no {missing} to "
            f"run in {sandbox.mode} mode. {replay_in} with "
            f'sandboxes={{"{service}": {{"mode": "{sandbox.mode}", '
            f'"record": "{RECORD_EVERY_MODE}"}}}}.'
        )


def sandboxes_named_by_replay(
    sandboxes: Sequence[Sandbox] | Mapping[str, SandboxSetting] | None,
    sandbox_modes: Mapping[str, Any] | None,
) -> frozenset[str]:
    services = [*(sandbox_modes or {})]
    if isinstance(sandboxes, Mapping):
        services.extend(sandboxes)
        listed: list[str] = []
    else:
        listed = [sandbox.name for sandbox in sandboxes or []]
    return frozenset([*listed, *(_sandbox_name_of(service) for service in services)])


@dataclass(frozen=True)
class ScenarioSandboxes:
    sandboxes: list[Sandbox]
    names: frozenset[str]


def sandboxes_for_scenario(
    sandboxes: Sequence[Sandbox] | None,
    scenario_modes: Mapping[str, Any] | None,
    named_by_replay: frozenset[str],
    scenario_id: str | None,
) -> ScenarioSandboxes:
    chosen = {
        name: mode
        for name, mode in (scenario_modes or {}).items()
        if name not in named_by_replay
    }
    by_name = {sandbox.name: sandbox for sandbox in sandboxes or []}
    for name, mode in chosen.items():
        if name == POSTGRES_SANDBOX_NAME:
            postgres_sandbox_setting({name: mode}, "sandbox_modes")
            continue
        by_name[name] = _scenario_sandbox(name, mode, by_name.get(name), scenario_id)
    return ScenarioSandboxes(list(by_name.values()), frozenset(chosen))


def _scenario_sandbox(
    name: str, setting: Any, current: Sandbox | None, scenario_id: str | None
) -> Sandbox:
    found = next(
        (found for found in SERVICE_MODES.values() if found.sandbox_name == name), None
    )
    if found is None:
        raise ValueError(
            f"Scenario {scenario_id} runs with the {name} sandbox, which this "
            "run does not have. Pass that sandbox in sandboxes, on the run "
            "or its scenario registry entry, or take it off the scenario with "
            f"update_scenario({scenario_id!r}, sandbox_modes={{{name!r}: None}})."
        )
    mode = found.default_mode if setting is True else setting
    build = found.modes.get(mode)
    if build is None:
        raise ValueError(
            f"Scenario {scenario_id} runs the {name} sandbox in {mode!r} mode, "
            "which this version of the SDK does not have. Its modes are "
            f"{', '.join(repr(m) for m in found.modes)}."
        )
    if current is None:
        return build()
    if current.mode == mode and not is_sandbox_off(current):
        return current
    return _with_trace_limit(build(), current.inside_trace_only)


def sandbox_chooser(
    sandbox: Sandbox,
    *,
    named_by_replay: frozenset[str],
    named_by_scenario: frozenset[str],
    sandbox_recording: Mapping[str, Any] | None,
    client_sandboxes: Mapping[str, Any] | None,
) -> str:
    if sandbox.name in named_by_replay:
        return "run"
    if sandbox.name in named_by_scenario:
        return "scenario"
    if recorded_modes_of(sandbox_recording, sandbox):
        return "trace"
    named_by_client = {
        _sandbox_name_of(service)
        for service, setting in (client_sandboxes or {}).items()
        if setting is not False
    }
    if sandbox.name in named_by_client:
        return "client"
    return "run" if sandbox.name == POSTGRES_SANDBOX_NAME else "default"


def sandboxes_for_trace(
    sandboxes: Sequence[Sandbox] | None,
    sandbox_recording: Mapping[str, Any] | None,
    named_by_replay: frozenset[str],
) -> list[Sandbox]:
    return [
        _recorded_sandbox(sandbox, sandbox_recording, named_by_replay)
        for sandbox in sandboxes or []
    ]


def _recorded_sandbox(
    sandbox: Sandbox,
    sandbox_recording: Mapping[str, Any] | None,
    named_by_replay: frozenset[str],
) -> Sandbox:
    service = _service_of(sandbox)
    if service is None or sandbox.name in named_by_replay or not sandbox_recording:
        return sandbox
    entry = sandbox_recording.get(service)
    modes = entry.get("modes") if isinstance(entry, Mapping) else None
    if isinstance(entry, Mapping) and entry.get("record") == RECORD_EVERY_MODE:
        choices = ", ".join(
            f'"{mode}"' for mode in modes or [] if isinstance(mode, str)
        )
        raise ValueError(
            f"This trace recorded {sandbox.name} for every mode, so the scenario run "
            f'must choose one: pass sandboxes={{"{service}": <mode>}} with one '
            f"of {choices}."
        )
    recorded = modes[0] if isinstance(modes, list) and modes else None
    if not isinstance(recorded, str) or sandbox.mode == recorded:
        return sandbox
    build = SERVICE_MODES[service].modes.get(recorded)
    if build is None:
        return sandbox
    return _with_trace_limit(build(), sandbox.inside_trace_only)
