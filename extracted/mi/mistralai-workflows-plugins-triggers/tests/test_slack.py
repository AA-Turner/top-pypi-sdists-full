import json
from functools import partial
from typing import Any
from urllib.parse import urlencode

from _key_cases import ErrorCase, key_tests, same_key

from mistralai.workflows.plugins.triggers import MissingRoutingKey, slack


def _event_callback(event: dict[str, Any]) -> dict[str, Any]:
    body = {"type": "event_callback", "event_id": "Ev123", "team_id": "T123", "event": event}
    return {"method": "POST", "headers": {"content-type": "application/json"}, "query_params": {}, "body": body}


def _form(fields: dict[str, str]) -> dict[str, Any]:
    # Form-encoded deliveries are not JSON, so the API only sets raw_body.
    return {
        "method": "POST",
        "headers": {"content-type": "application/x-www-form-urlencoded"},
        "query_params": {},
        "body": None,
        "raw_body": urlencode(fields),
    }


def _form_interaction(payload: dict[str, Any]) -> dict[str, Any]:
    return _form({"payload": json.dumps(payload)})


_BLOCK_ACTIONS = {
    "type": "block_actions",
    "user": {"id": "U1"},
    "container": {"channel_id": "C1", "message_ts": "1.0"},
    "actions": [{"type": "button", "action_id": "approve", "value": "yes"}],
}


def _slack(payload: dict[str, Any]) -> slack.Event:
    return slack.Event.model_validate(payload)


def _message(ts: str, thread_ts: str | None = None, **fields: Any) -> dict[str, Any]:
    return {"type": "message", "channel": "C1", "ts": ts, "thread_ts": thread_ts, "text": "hi", **fields}


def _edited(message: dict[str, Any], channel: str | None = "C1") -> slack.Event:
    return _slack(
        _event_callback(
            {"type": "message", "subtype": "message_changed", "channel": channel, "ts": "9.0", "message": message}
        )
    )


def _deleted(previous_message: dict[str, Any] | None) -> slack.Event:
    event = {"type": "message", "subtype": "message_deleted", "channel": "C1", "ts": "9.0", "deleted_ts": "2.0"}
    if previous_message is not None:
        event["previous_message"] = previous_message
    return _slack(_event_callback(event))


def _reaction(channel: str | None = "C1") -> slack.Event:
    item = {"type": "message", "channel": channel, "ts": "2.0"}
    return _slack(_event_callback({"type": "reaction_added", "reaction": "+1", "item": item}))


def _block_actions(**fields: Any) -> slack.Event:
    return _slack(_form_interaction(_BLOCK_ACTIONS | fields))


_THREAD_KEY = {"slack_thread": "C1.1.0"}
_VIEW_SUBMISSION = {"type": "view_submission", "user": {"id": "U1"}, "view": {"id": "V1"}}


_THREAD_KEY_VALUES = {"channel": "C1", "thread_ts": "1.0"}
_MESSAGE_KEY = {"slack_message": "C1.2.0"}
_CHANNEL_KEY = {"slack_channel": "C1"}
_VIEW_KEY = {"slack_view": "V1"}
_REPLY = _message("2.0", thread_ts="1.0")
_TOP_LEVEL = _event_callback(_message("1.0"))
_SESSION_STOPPED = _slack(_event_callback({"type": "agent_session_stopped", "channel": "C1", "thread_ts": "1.0"}))
_VIEW_CLOSED = {"type": "view_closed", "user": {"id": "U1"}, "view": {"id": "V1"}}
_VIEW_SUBMISSION_EVENT = _slack(_form_interaction(_VIEW_SUBMISSION))

_APP_MENTION = _slack(_event_callback(_REPLY | {"type": "app_mention"}))
_BOT_MESSAGE = _slack(_event_callback(_REPLY | {"subtype": "bot_message"}))
_REACTION_REMOVED = _slack(_event_callback({"type": "reaction_removed", "item": {"channel": "C1", "ts": "2.0"}}))
_EDITED_WITHOUT_CHANNEL = _edited(_REPLY, channel=None)
_BLOCK_ACTIONS_ON_REPLY = _block_actions(container={"channel_id": "C1"}, message=_REPLY)
_BLOCK_ACTIONS_IN_THREAD = _block_actions(container={"channel_id": "C1", "thread_ts": "1.0"})
_BLOCK_ACTIONS_IN_VIEW = _block_actions(container={"type": "view", "view_id": "V1"}, view={"id": "V1"})
_BLOCK_ACTIONS_WITH_CHANNEL = _block_actions(channel={"id": "C1"}, container={"message_ts": "1.0"})
_MEMBER_JOINED = _slack(_event_callback({"type": "member_joined_channel", "channel": "C1"}))
_SLASH_COMMAND = _slack(_form({"command": "/nuage", "channel_id": "C1"}))

TestKeys = key_tests(
    [
        *same_key(
            slack.thread_key,
            _THREAD_KEY,
            _slack(_TOP_LEVEL),
            _slack(_event_callback(_REPLY)),
            _slack(_event_callback(_REPLY | {"subtype": "thread_broadcast"})),
            _APP_MENTION,
            _BOT_MESSAGE,
            _edited(_REPLY),
            _EDITED_WITHOUT_CHANNEL,
            _deleted(_REPLY),
            _SESSION_STOPPED,
            _block_actions(message=_message("1.0")),
            _BLOCK_ACTIONS_ON_REPLY,
            _BLOCK_ACTIONS_IN_THREAD,
            channel="C1",
            thread_ts="1.0",
        ),
        *same_key(
            slack.message_key,
            _MESSAGE_KEY,
            _slack(_event_callback(_REPLY)),
            _APP_MENTION,
            _BOT_MESSAGE,
            _edited(_REPLY),
            _EDITED_WITHOUT_CHANNEL,
            _deleted(None),
            _reaction(),
            _REACTION_REMOVED,
            _block_actions(container={"channel_id": "C1", "message_ts": "2.0"}),
            _BLOCK_ACTIONS_ON_REPLY,
            channel="C1",
            ts="2.0",
        ),
        *same_key(
            slack.view_key,
            _VIEW_KEY,
            _VIEW_SUBMISSION_EVENT,
            _slack(_form_interaction(_VIEW_CLOSED)),
            _BLOCK_ACTIONS_IN_VIEW,
            view_id="V1",
        ),
        *same_key(
            slack.channel_key,
            _CHANNEL_KEY,
            _slack(_TOP_LEVEL),
            _APP_MENTION,
            _BOT_MESSAGE,
            _EDITED_WITHOUT_CHANNEL,
            _deleted(None),
            _SESSION_STOPPED,
            _reaction(),
            _MEMBER_JOINED,
            _SLASH_COMMAND,
            _block_actions(),
            _BLOCK_ACTIONS_WITH_CHANNEL,
            channel="C1",
        ),
    ],
    [
        ErrorCase(partial(slack.thread_key, _deleted(None)), MissingRoutingKey, "no body.event.previous_message"),
        # Without the message, the container's ts can be a reply rather than the thread root.
        ErrorCase(partial(slack.thread_key, _block_actions()), MissingRoutingKey, "no body.message"),
        ErrorCase(partial(slack.message_key, _reaction(channel=None)), MissingRoutingKey, "no body.event.item.channel"),
        ErrorCase(partial(slack.view_key, _block_actions()), MissingRoutingKey, "no body.view.id"),
        ErrorCase(
            partial(slack.thread_key, _reaction()), TypeError, r"^thread_key\(\) does not accept ReactionAdded: "
        ),
        ErrorCase(
            partial(slack.thread_key, _VIEW_SUBMISSION_EVENT), TypeError, r"^thread_key\(\) does not accept \w+$"
        ),
    ],
)
