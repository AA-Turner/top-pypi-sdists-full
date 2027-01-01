"""Where an app stands in the flow (issue, branch, pull request, release, readiness, deploy) and the tools that move it on."""

from __future__ import annotations

from collections.abc import Collection
from dataclasses import dataclass, field
from enum import Enum

from action_platform.core.flow.gitflow import BRANCH_RE, KINDS, PROTECTED


class Stage(str, Enum):
    NO_BRANCH = "no_branch"
    BRANCH_STARTED = "branch_started"
    BRANCH_WITH_CHANGES = "branch_with_changes"
    PULL_REQUEST_OPEN = "pull_request_open"
    PULL_REQUEST_MERGED = "pull_request_merged"
    RELEASE_CUT = "release_cut"
    READINESS_BLOCKED = "readiness_blocked"
    FROZEN = "frozen"
    NOT_INTEGRATED = "not_integrated"
    WAITING_APPROVAL = "waiting_approval"
    DEPLOYED = "deployed"


@dataclass(frozen=True)
class Piece:
    """A piece the platform's rules require that the app does not have, with the tool that supplies it; `setup` False for the first release and deployment, which the later stages lead to."""

    id: str
    tool: str
    fix: str
    setup: bool = True


@dataclass(frozen=True)
class Facts:
    """What was read about an app. A fact that could not be read is None (or empty) and the stages that need it are skipped."""

    branch: str | None = None
    default_branch: str | None = None
    clean: bool | None = None
    ahead: int | None = None
    pull_request: int | None = None
    pull_request_state: str | None = None
    unreleased_merge: bool = False
    last_release: str | None = None
    deployed: bool | None = None
    blocked: tuple[str, ...] = ()
    frozen: tuple[str, ...] = ()
    waiting: tuple[str, ...] = ()
    session_open: bool | None = None
    missing: tuple[Piece, ...] = ()

    @property
    def on_work_branch(self) -> bool:
        return bool(
            self.branch and self.default_branch and self.branch != self.default_branch
        )

    @property
    def undeployed(self) -> bool:
        return bool(self.last_release) and self.deployed is False

    @property
    def changed(self) -> bool:
        return self.clean is False or bool(self.ahead)

    @property
    def off_flow(self) -> bool:
        if not self.on_work_branch or self.branch in PROTECTED:
            return False

        found = BRANCH_RE.match(self.branch or "")

        return found is None or found.group("kind") not in KINDS


@dataclass(frozen=True)
class Action:
    tool: str
    reason: str


@dataclass(frozen=True)
class Assessment:
    stage: Stage
    summary: str
    actions: list[Action]
    also: list[Stage] = field(default_factory=list)
    rules: list[str] = field(default_factory=list)


ACTIONS: dict[Stage, tuple[Action, ...]] = {
    Stage.NO_BRANCH: (
        Action("branches_issue", "open the issue when the work has none"),
        Action("branches_start", "start the branch from the issue's number"),
    ),
    Stage.BRANCH_STARTED: (
        Action("branches_commit", "commit the first change on the branch"),
        Action("branches_audit", "check the branch name and commits against git-flow"),
    ),
    Stage.BRANCH_WITH_CHANGES: (
        Action("branches_audit", "check the branch name and commits against git-flow"),
        Action("branches_commit", "commit what changed"),
        Action("branches_push", "push the commits made on this machine"),
        Action("pull_requests_propose", "preview the pull request before opening it"),
    ),
    Stage.PULL_REQUEST_OPEN: (
        Action("pipelines_checks", "see whether CI is green on the pull request"),
        Action("pull_requests_merge", "merge it, as a dry run first, once CI is green"),
    ),
    Stage.PULL_REQUEST_MERGED: (
        Action("releases_create", "cut the release, as a dry run first"),
        Action("branches_sync", "bring develop up to date with the merge"),
    ),
    Stage.RELEASE_CUT: (
        Action("releases_readiness", "see which scopes the release can reach"),
        Action("deployments_readiness", "see whether the release can reach a scope"),
        Action("deployments_create", "deploy it, as a dry run first"),
    ),
    Stage.READINESS_BLOCKED: (
        Action("releases_prompt", "read the brief that fixes the failed checks"),
        Action("releases_recheck", "check again once they are fixed"),
        Action("deployments_readiness", "read the failed checks and their fixes"),
    ),
    Stage.FROZEN: (
        Action("deployments_freezes", "read the freeze window and when it ends"),
        Action(
            "releases_create", "cut a hotfix release, the only kind a freeze lets pass"
        ),
    ),
    Stage.WAITING_APPROVAL: (
        Action(
            "deployments_approvals", "see who has to decide and what they were shown"
        ),
        Action("deployments_decide", "decide it when you are one of the approvers"),
    ),
    Stage.NOT_INTEGRATED: (
        Action("apps_check", "read every piece the app misses and how to supply it"),
    ),
    Stage.DEPLOYED: (
        Action("apps_diagnose", "check the health of what is deployed"),
        Action("branches_start", "start the next piece of work"),
    ),
}

SUMMARIES: dict[Stage, str] = {
    Stage.NO_BRANCH: "No work in progress: the app sits on its default branch.",
    Stage.BRANCH_STARTED: "A work branch exists and carries no change yet.",
    Stage.BRANCH_WITH_CHANGES: "A work branch has changes that are not in a pull request.",
    Stage.PULL_REQUEST_OPEN: "A pull request is open for the branch.",
    Stage.PULL_REQUEST_MERGED: "A pull request was merged and no release has been cut since.",
    Stage.RELEASE_CUT: "A release was cut and is not deployed everywhere yet.",
    Stage.READINESS_BLOCKED: "The newest release is blocked for a scope: deploying it there would fail.",
    Stage.FROZEN: "A freeze holds the deploy of the newest release.",
    Stage.WAITING_APPROVAL: "An approval request waits for a decision before something runs.",
    Stage.NOT_INTEGRATED: "The app is not integrated: pieces the platform's rules require are missing.",
    Stage.DEPLOYED: "The newest release is deployed and nothing else is in progress.",
}


def stages_of(facts: Facts) -> list[Stage]:
    """Every stage the facts put the app in, the one to act on first first."""
    found: list[Stage] = []

    if facts.waiting:
        found.append(Stage.WAITING_APPROVAL)

    if facts.frozen and facts.undeployed:
        found.append(Stage.FROZEN)

    if facts.blocked and facts.undeployed:
        found.append(Stage.READINESS_BLOCKED)

    if facts.unreleased_merge:
        found.append(Stage.PULL_REQUEST_MERGED)

    if facts.undeployed:
        if any(p.setup for p in facts.missing):
            found.append(Stage.NOT_INTEGRATED)

        found.append(Stage.RELEASE_CUT)

    if facts.pull_request_state == "open":
        found.append(Stage.PULL_REQUEST_OPEN)

    if facts.on_work_branch and facts.pull_request_state != "open":
        found.append(
            Stage.BRANCH_WITH_CHANGES if facts.changed else Stage.BRANCH_STARTED
        )

    if facts.missing:
        found.append(Stage.NOT_INTEGRATED)

    if facts.last_release and facts.deployed:
        found.append(Stage.DEPLOYED)

    if not found:
        found.append(Stage.NO_BRANCH)

    return list(dict.fromkeys(found))


SESSION_RULE = (
    "No open agent session for this agent: open your own with "
    "agent_sessions_create before changing the app, pass its id as "
    "session_id, record milestones as they happen and close it with a summary."
)


def protected_rule(branch: str | None) -> str:
    """The rule work on a protected branch breaks, and the tool that moves it off."""
    return (
        f"Work sits on {branch}: never commit on main, master or develop; "
        "move it to a <kind>/<code> branch with branches_start."
    )


def off_flow_rule(branch: str | None) -> str:
    """The rule a branch with another name breaks, and the tool that starts a valid one."""
    return (
        f"Branch {branch} is off the flow: work branches are "
        "<kind>/<code>[-slug] from branches_start (branches_rules lists the kinds)."
    )


def rules_of(facts: Facts) -> list[str]:
    """One readable line for each platform rule the facts show a step missing for."""
    lines: list[str] = []

    if facts.session_open is False:
        lines.append(SESSION_RULE)

    if facts.branch in PROTECTED and facts.changed:
        lines.append(protected_rule(facts.branch))

    if facts.off_flow:
        lines.append(off_flow_rule(facts.branch))

    if facts.missing:
        pieces = ", ".join(f"{p.id} ({p.tool})" for p in facts.missing)
        lines.append(
            f"The app is not integrated: {pieces} missing. Never report it as "
            "integrated, migrated or ready until apps_check answers integrated: true."
        )

    if facts.undeployed:
        lines.append(
            f"Release {facts.last_release} is not deployed everywhere: a release never "
            "deploys; check releases_readiness for the scope, then deployments_create "
            "naming that scope and version, as a dry run first."
        )

    return lines


def actions_of(stage: Stage, facts: Facts) -> list[Action]:
    """The tools that serve a stage; an app not integrated adds the one that supplies each missing piece, once per tool."""
    actions = list(ACTIONS[stage])

    if stage is Stage.NOT_INTEGRATED:
        supplied = {p.tool: Action(p.tool, p.fix) for p in reversed(facts.missing)}
        actions += [a for p in facts.missing if (a := supplied.pop(p.tool, None))]

    return actions


def assess(facts: Facts, tools: Collection[str]) -> Assessment:
    """The stage of the flow the app is in, the tools that serve it, as far as the server serves them, and the rules a step is missing for."""
    found = stages_of(facts)
    stage = found[0]
    actions = [a for a in actions_of(stage, facts) if a.tool in tools]

    return Assessment(stage, SUMMARIES[stage], actions, found[1:], rules_of(facts))
