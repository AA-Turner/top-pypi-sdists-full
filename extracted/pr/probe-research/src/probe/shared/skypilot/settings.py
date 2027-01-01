"""What the Probe policy on a SkyPilot API server reads from that server's environment (set by `probe compute
connect`, T3). Every name is the server's own: none of them reaches a job unless the policy puts it there."""

from __future__ import annotations

import os
import re
from collections.abc import Mapping
from dataclasses import dataclass

from probe.foundation.tls.server_ca import CA_BUNDLE_ENV

#: The team's `runs:submit` key (never a team key, A9).
KEY_ENV = "PROBE_SKYPILOT_KEY"
#: Probe's API; unset is the hosted one.
BASE_URL_ENV = "PROBE_BASE_URL"
#: `1` when SSO stands in front of the API server: the SkyPilot user in a run's label is then a checked name.
SSO_ENV = "PROBE_SKYPILOT_SSO"
#: An enrollment token for the host-mode probe-node the policy adds to a VM task's setup (A15); unset adds none.
ENROLL_TOKEN_ENV = "PROBE_SKYPILOT_ENROLL_TOKEN"
#: This API server's tag, shared with its queue reader (T5): queue job ids are `<managed job id>@<tag>`, so two
#: servers of one team never share a job id. Unset (or not [A-Za-z0-9-]): plain ids.
SERVER_TAG_ENV = "PROBE_SKYPILOT_SERVER"
#: `0` when the probe-node the policy adds to a VM task reports no machine activity (`probe compute connect
#: --no-activity`); the line then runs it with `PROBE_NODE_ACTIVITY=0`. Unset or anything else: activity on.
MACHINE_ACTIVITY_ENV = "PROBE_SKYPILOT_MACHINE_ACTIVITY"
_FALSE = frozenset({"0", "false", "no", "off"})

DEFAULT_BASE_URL = "https://api.prbe.ai"
_TRUE = frozenset({"1", "true", "yes", "on"})
_TAG = re.compile(r"[A-Za-z0-9-]{1,40}")


@dataclass(frozen=True)
class Settings:
    key: str | None
    base_url: str
    #: True when this server's environment names Probe's API: the job and the VM reporter then get that same
    #: address, so a minted token goes where it was minted and a job image with another default (any hosted name
    #: included) never moves it. Unset: the job keeps its own.
    is_base_url_set: bool
    is_sso: bool
    enroll_token: str | None
    server_tag: str | None = None
    should_report_machine_activity: bool = True
    #: The CA of Probe's API as this server's environment carries it; jobs and the VM reporter get the same.
    ca_value: str | None = None

    @classmethod
    def from_env(cls, environ: Mapping[str, str] | None = None) -> Settings:
        env = os.environ if environ is None else environ
        base_url = (env.get(BASE_URL_ENV) or "").strip().rstrip("/")
        return cls(
            key=(env.get(KEY_ENV) or "").strip() or None,
            base_url=base_url or DEFAULT_BASE_URL,
            is_base_url_set=bool(base_url),
            is_sso=(env.get(SSO_ENV) or "").strip().lower() in _TRUE,
            enroll_token=(env.get(ENROLL_TOKEN_ENV) or "").strip() or None,
            server_tag=read_server_tag(env.get(SERVER_TAG_ENV)),
            should_report_machine_activity=(env.get(MACHINE_ACTIVITY_ENV) or "").strip().lower()
            not in _FALSE,
            ca_value=(env.get(CA_BUNDLE_ENV) or "").strip() or None,
        )


def read_server_tag(value: str | None) -> str | None:
    tag = (value or "").strip()
    return tag if _TAG.fullmatch(tag) else None


def build_queue_job_id(job_id: int | str, server_tag: str | None) -> str:
    """The id a managed job is recorded and reported under: probe-node's SkyPilot reader builds the same."""
    return f"{job_id}@{server_tag}" if server_tag else str(job_id)
