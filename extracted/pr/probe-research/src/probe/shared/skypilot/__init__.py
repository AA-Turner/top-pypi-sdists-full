"""Probe inside a team's own SkyPilot API server (T4, A12): the admin policy that links each launch to a run and
the plugin that maps each managed job id to it. `policy.py` and `plugin.py` import SkyPilot and are loaded by that
server by their paths; this front door never imports them, so the CLI never loads SkyPilot."""

from .settings import (
    BASE_URL_ENV,
    ENROLL_TOKEN_ENV,
    KEY_ENV,
    MACHINE_ACTIVITY_ENV,
    SERVER_TAG_ENV,
    SSO_ENV,
    Settings,
    read_server_tag,
)
from .outcome import LinkOutcome
from .skypilot import LINKED_REQUESTS, TaskChanges, TaskView, link_request, record_jobs

#: The entry names `probe compute connect` installs (T3).
POLICY_PATH = "probe.shared.skypilot.policy.ProbePolicy"
PLUGIN_CLASS = "probe.shared.skypilot.plugin.ProbePlugin"

__all__ = [
    "BASE_URL_ENV",
    "ENROLL_TOKEN_ENV",
    "KEY_ENV",
    "LINKED_REQUESTS",
    "LinkOutcome",
    "MACHINE_ACTIVITY_ENV",
    "PLUGIN_CLASS",
    "POLICY_PATH",
    "SERVER_TAG_ENV",
    "SSO_ENV",
    "Settings",
    "TaskChanges",
    "TaskView",
    "link_request",
    "read_server_tag",
    "record_jobs",
]
