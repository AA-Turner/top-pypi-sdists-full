"""A team's own SkyPilot admin policy, then Probe's link (D1, D3 of ~/plans/skypilot-policy-chaining): theirs runs
first on the request as sent, and its rejection or error blocks the launch as SkyPilot alone would; Probe's link
then reads what theirs returned and never fails the launch. Imports SkyPilot, so only that server imports it."""

from __future__ import annotations

import dataclasses
import os
from collections.abc import Callable
from typing import Any
from urllib.parse import urlsplit

import sky
from sky import admin_policy, exceptions

from .outcome import clean_detail, get_chain_state, save_chain_state
from .skypilot import STATUS_BUDGET_SECONDS, run_within

#: Probe's link on one request, in place: `(user_request, marker)`. `marker` is the pass's own config object, so
#: a team policy that returns a new config per task still counts task positions as one pass (`request_state.py`).
Link = Callable[[Any, Any], None]
#: SkyPilot's `constants.ENV_VAR_DB_CONNECTION_URI`: set once the server's config lives in its database.
DB_URL_ENV = "SKYPILOT_DB_CONNECTION_URI"


class ChainedPolicy(admin_policy.PolicyInterface):
    """What SkyPilot runs once Probe's plugin wrapped its policy loader (D1): `team` (None: nothing set), then
    Probe's link. Named as theirs, so a rejection reads as it would without Probe."""

    def __init__(self, team: admin_policy.PolicyInterface | None, link: Link) -> None:
        self.team = team
        self.link = link

    def apply(self, user_request: sky.UserRequest) -> sky.MutatedUserRequest:
        return run_chain(self.team, user_request, self.link)

    def __str__(self) -> str:
        return f"{self.team} then Probe's link" if self.team is not None else "Probe's link"

    def __repr__(self) -> str:
        return repr(self.team) if self.team is not None else "ProbeLink"


def run_chain(
    team: admin_policy.PolicyInterface | None, user_request: sky.UserRequest, link: Link
) -> sky.MutatedUserRequest:
    """`team` on the request, then `link` on its result. Their rejection passes as it is; any other error of
    theirs rejects the launch in SkyPilot's own words (D3)."""
    marker = user_request.skypilot_config
    if team is not None:
        try:
            mutated = team.apply(user_request)
        except exceptions.UserRequestRejectedByPolicy:
            raise
        except Exception as exc:  # noqa: BLE001 -- their guardrail fails closed, as SkyPilot's own apply does
            raise exceptions.UserRequestRejectedByPolicy(
                f"User request rejected by policy {team!r}: [{type(exc).__name__}] {exc}"
            ) from None
        user_request = dataclasses.replace(
            user_request, task=mutated.task, skypilot_config=mutated.skypilot_config
        )
    link(user_request, marker)
    return sky.MutatedUserRequest(
        task=user_request.task, skypilot_config=user_request.skypilot_config
    )


def note_team_policy(location: str | None) -> None:
    """The team policy the chain runs, in the status file (D6), when the file says otherwise (every API server process
    writes it). Bounded, never raises."""
    name = describe_location(location)
    run_within(STATUS_BUDGET_SECONDS, lambda: _save_team_policy(name), what="policy status file")


def _save_team_policy(name: str) -> None:
    if get_chain_state().get("team_policy") == clean_detail(name):
        return
    # A request with no policy says "none" only once the server's own config has none either: a jobs or serve
    # controller's requests (its `validate`, `jobs.launch_cluster`) run on the job's config, which SkyPilot strips of
    # `admin_policy` (`sky/utils/controller_utils.py:609-612`). Whatever the file holds, so no write races a name.
    if not name and has_server_policy():
        return
    save_chain_state(team_policy=name)


def has_server_policy() -> bool:
    """Whether the server's own config names an `admin_policy`, read as its loader reads it (`_reload_config_as_server`:
    the config file through SkyPilot's own parser, then the database copy when the config lives there), with no
    request's overrides. A file SkyPilot reads as empty (blank, `null`, or broken YAML) runs no policy, so it names
    none. True when a source can't be read: a name a request with their policy noted stays rather than going on a
    guess."""
    try:
        from sky import skypilot_config
        from sky.utils import config_utils, yaml_utils

        if skypilot_config.get_server_config().get_nested(("admin_policy",), None):
            return True
        if not os.environ.get(DB_URL_ENV):
            return False
        stored = skypilot_config._read_config_yaml_value()
        if stored is None:
            return False
        # As the loader does: what `Config` can't take raises (unknown), what it takes (`[]` too) is the config.
        return bool(config_utils.Config(yaml_utils.safe_load(stored)).get("admin_policy"))
    except Exception:  # noqa: BLE001 -- unknown: keep the noted name
        return True


def clear_team_policy() -> None:
    """Probe's own policy is the server's `admin_policy`: no team policy runs first, so a name noted before goes. Only
    then: a server that never chained one gets no chain state from it. Bounded, never raises."""
    run_within(STATUS_BUDGET_SECONDS, _clear_team_policy, what="policy status file")


def _clear_team_policy() -> None:
    if get_chain_state().get("team_policy"):
        save_chain_state(team_policy="")


def describe_location(location: str | None) -> str:
    """A policy's name for the status file, which Probe's reader sends on: a URL keeps its scheme, host and path only
    (a token in its userinfo, query or fragment never leaves the server)."""
    location = (location or "").strip()
    if not location.startswith(("http://", "https://")):
        return location
    parts = urlsplit(location)
    return f"{parts.scheme}://{parts.hostname or ''}{parts.path}"
