"""SettingKey: the seven settings `settings.json` holds; RetiredSettingKey: the ones older Probes wrote there;
SetBy: who chose a value. One vocabulary for the CLI and the Probe service (settings are a file the service makes
true)."""

from __future__ import annotations

from ..compat import StrEnum


class SettingKey(StrEnum):
    """A setting in `settings.json`. Who records holds one value per coding agent."""

    SESSION_DEFAULT = "session_default"
    AUTO_UPDATE = "auto_update"
    RECORDER = "recorder"
    WORKSPACE = "workspace"
    #: The install profile, `full` or `runs` (Runs only, agent-prompt install D28). No keeper applies it:
    #: `probe install --profile` publishes and applies it itself; a machine that never chose is `full`.
    PROFILE = "profile"
    #: Who sets a chat's switch: `auto` (the main agent, by the work, until the researcher types `/probe`) or
    #: `manual` (the researcher). Probe auto mode, 2026-11-07.
    SESSION_CONTROL = "session_control"
    #: Share product feedback with the Probe team (agents' notes, crash reports): `on` or `off`. A computer that never
    #: chose has no record and reads as on (agent-feedback-setting D3).
    AGENT_FEEDBACK = "agent_feedback"


class RetiredSettingKey(StrEnum):
    """A setting an older Probe still obeys: deleted from `settings.json` where found, never written."""

    #: Chats on or off per coding agent, until chats stream wherever the plugin is installed (2027-01-01).
    TRANSCRIPTS = "transcripts"


class SetBy(StrEnum):
    """Who chose a setting's value: a person at a terminal, a coding agent, an old desktop app (`app`, still
    readable on stored rows), or an older Probe copy that wrote the live value directly (adopted by the service)."""

    PERSON = "person"
    AGENT = "agent"
    APP = "app"
    LEGACY = "legacy"
