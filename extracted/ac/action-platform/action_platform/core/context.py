"""Context and pipeline value objects."""

from __future__ import annotations

from collections.abc import Callable, Hashable
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import TYPE_CHECKING, Any, Literal, overload

from action_platform.core.exception import ActionPlatformError
from action_platform.core.proxy import ProxySpec
from action_platform.core.repo_view import LocalView, RepoView

if TYPE_CHECKING:
    from action_platform.abc.network import Network


@dataclass
class ReleaseRef:
    id: str
    tag: str
    url: str


@dataclass
class PRRef:
    """A pull request on the host; `existing` when it was already open for the branch, `updated` when its description was replaced, `marked_ready` when a draft already open was marked ready for review, `pushed` the commits sent with the call."""

    number: int
    url: str
    existing: bool = False
    updated: bool = False
    pushed: int = 0
    marked_ready: bool = False


CheckStatus = Literal["queued", "running", "failure"]


@dataclass(frozen=True)
class CheckState:
    """A check of a pull request's head that is not green: `status` is queued, running or failure, `since` when the host says it started waiting."""

    name: str
    status: CheckStatus
    since: datetime | None = None


@dataclass
class PullRequestState:
    """What a merge is decided on: where the pull request goes, the commit it would merge, whether it is a draft, its CI on that commit (None: no check reported) and its reviews (None: none required). `check_states` names the checks that are not green when the host lists them, `conflicts` is set when the host says the branch does not merge cleanly, `blocked` when the host says a rule blocks the merge."""

    number: int
    url: str
    head: str
    base: str
    sha: str
    state: Literal["open", "merged", "closed"]
    draft: bool
    checks: Literal["success", "pending", "failure"] | None
    reviews: Literal["approved", "required", "changes_requested"] | None
    check_states: tuple[CheckState, ...] = ()
    conflicts: bool = False
    blocked: bool = False
    merge_sha: str = ""


@dataclass
class MergeRef:
    number: int
    sha: str


@dataclass
class IssueRef:
    number: int
    url: str


@dataclass
class ReleaseRow:
    """One release a source host publishes, in the platform's shape."""

    tag: str
    name: str | None
    body: str | None
    url: str | None
    author: str | None
    sha: str | None
    prerelease: bool
    draft: bool
    published_at: datetime | None
    source: str


@dataclass
class CommitRow:
    """One commit as a source host reports it, in the platform's shape."""

    sha: str
    subject: str
    author: str | None
    date: datetime | None
    message: str = ""


@dataclass
class ChangeText:
    """A pull (merge) request or an issue as a source host describes it: its number, title, body and page."""

    number: int
    title: str
    body: str
    url: str | None


@dataclass
class RepositoryRow:
    """A repository as its source host names it now: its full name, clone url and default branch."""

    full_name: str
    clone_url: str
    default_branch: str


@dataclass(frozen=True)
class RepositorySettings:
    """The settings of a repository on its source host; `homepage` and `topics` are None when the host has no such field."""

    repository: str
    visibility: str
    description: str
    homepage: str | None
    topics: tuple[str, ...] | None
    url: str


@dataclass(frozen=True)
class RepositoryEdit:
    """What to change on a repository; None leaves a setting as it is."""

    visibility: str | None = None
    description: str | None = None
    homepage: str | None = None
    topics: tuple[str, ...] | None = None


@dataclass
class TagRow:
    """One tag as a source host reports it: the commit it points at, its date and subject (the tag's own for an annotated tag)."""

    name: str
    sha: str
    date: datetime | None
    subject: str | None


@dataclass
class PullRequestRow:
    """One pull (merge) request of a source host, in the platform's shape."""

    number: int
    title: str
    url: str | None
    author: str | None
    head: str
    base: str
    state: Literal["open", "merged", "closed"]
    draft: bool
    created_at: datetime | None
    updated_at: datetime | None
    merged_at: datetime | None
    source: str
    head_sha: str | None = None


@dataclass
class PullRequestReview:
    """When a pull (merge) request's first commit was written and someone other than its author first reviewed it, and whether anyone approved it."""

    first_commit_at: datetime | None
    first_review_at: datetime | None
    approved: bool


@dataclass
class RunRef:
    id: str
    url: str | None = None


@dataclass
class RunResult:
    ok: bool
    duration: float
    output: str = ""


RUN_STATUSES = (
    "queued",
    "running",
    "success",
    "failure",
    "unstable",
    "aborted",
    "unknown",
)


@dataclass(frozen=True)
class Cause:
    """What started a run: `description` as the CI words it, `user` when a person did."""

    description: str
    user: str | None = None


@dataclass(frozen=True)
class Change:
    """A commit a run built that the previous one had not."""

    sha: str
    author: str | None = None
    message: str = ""


@dataclass
class Run:
    """One CI run (a server's build, an Actions workflow run, a GitLab pipeline) in the platform's shape. `params` are its parameters, also read as `parameters`."""

    number: int
    status: str
    url: str | None = None
    branch: str | None = None
    sha: str | None = None
    trigger: str | None = None
    started_at: datetime | None = None
    duration_ms: int | None = None
    name: str | None = None
    params: dict[str, str] = field(default_factory=dict)
    causes: list[Cause] = field(default_factory=list)
    changes: list[Change] = field(default_factory=list)

    @property
    def parameters(self) -> dict[str, str]:
        return self.params


BLOCKED = "blocked"


@dataclass
class DeployResult:
    """`domains` holds one entry per hostname of `Context.hostnames` the target bound or tried to: `hostname`, `state` (pending, active or failed), `target` (the host or IP its record points at, once active or already while pending when the certificate needs it), `detail` and `validation` (records the domain's DNS provider writes, each `name`, `type` and `value`)."""

    ok: bool
    target: str
    version: str
    url: str | None = None
    error: str | None = None
    stage: str | None = None
    verified: bool | None = None
    failure: str | None = None
    domains: list[dict[str, Any]] = field(default_factory=list)


CHECK_LEVELS = ("static", "target", "plan", "proof")
CHECK_SEVERITIES = ("error", "warning")


@dataclass
class Check:
    """One answer to "can this release reach this stage?": what was looked at, whether it holds, and what to do when it does not."""

    id: str
    ok: bool
    detail: str = ""
    level: str = "target"
    severity: str = "error"
    fix: str | None = None
    target: str | None = None

    @property
    def blocking(self) -> bool:
        return not self.ok and self.severity == "error"


@dataclass
class Diagnosis:
    ok: bool
    target: str
    status: str = ""
    version: str | None = None
    url: str | None = None
    details: dict[str, str] = field(default_factory=dict)


class Deferred:
    """A repository root made on first use, for a context whose files are read through `files` until something asks for the directory."""

    def __init__(self, make: Callable[[], Path]) -> None:
        self.make = make


class Root:
    """The `repo_root` of a context: a path, or a `Deferred` one made the first time it is read."""

    def __set_name__(self, owner: type, name: str) -> None:
        self.slot = f"_{name}"

    @overload
    def __get__(self, obj: None, owner: Any = None) -> Root: ...

    @overload
    def __get__(self, obj: object, owner: Any = None) -> Path: ...

    def __get__(self, obj: object | None, owner: Any = None) -> Root | Path:
        if obj is None:
            raise AttributeError(self.slot)

        value = obj.__dict__[self.slot]

        if isinstance(value, Deferred):
            value = obj.__dict__[self.slot] = Path(value.make())

        return value

    def __set__(self, obj: object, value: Path | Deferred) -> None:
        obj.__dict__[self.slot] = value


@dataclass(frozen=True)
class ScopedSigner:
    """Signs the platform's token for `audience` about the scope a deploy runs in; called with the audience alone, about no scope in particular."""

    sign: Callable[[str, str | None], str]

    def __call__(self, audience: str) -> str:
        return self.sign(audience, None)


@dataclass
class SharedRun:
    """The one CI run of a deploy that `targets` are published by: the first of them starts and follows it, the others take how it ended."""

    targets: tuple[str, ...]
    number: int | None = None
    run: Run | None = None
    error: ActionPlatformError | None = None

    def settles(self, known: dict[str, Any] | None) -> bool:
        """Whether it ended and is the run a target follows: `known` is the one the journal holds for that target, None when it has none of its own."""
        if self.run is None and self.error is None:
            return False

        return known is None or known.get("number") == self.number

    def ended(self) -> Run:
        """The finished run, or what stopped it from being started or followed."""
        if self.error is not None:
            raise self.error

        assert self.run is not None

        return self.run


@dataclass
class Context:
    """What a deploy target is handed. `files` reads the repository at the release; `repo_root` is the same tree on disk, which on the platform is only made when read. `configuration` is the app's configuration as the platform keeps it, by table; empty when it has none. `proxy` is what the scope sets for the proxy in front of the app, None when the scope is not known: a target that lists an option in `proxy_options` applies it on every deploy."""

    repo_root: Root = Root()
    remote_url: str = ""
    branch: str = ""
    current_version: str = "0.0.0"
    next_version: str = "0.0.0"
    changelog: str = ""
    artifacts: list[Path] = field(default_factory=list)
    env: dict[str, str] = field(default_factory=dict)
    dry_run: bool = False
    stage: str = ""
    criticality: str = ""
    tag: str = ""
    identity: Callable[[str], str] | None = None
    observed: bool = False
    files: RepoView | None = None
    configuration: dict[str, Any] = field(default_factory=dict)
    steps: list[str] = field(default_factory=list)
    pull_request: str = ""
    warnings: list[str] = field(default_factory=list)
    skip_gates: tuple[str, ...] = ()
    hostnames: tuple[str, ...] = ()
    proxy: ProxySpec | None = None
    network: Network | None = None
    bind_only: bool = False
    shared_runs: dict[Hashable, SharedRun] = field(default_factory=dict)

    def __post_init__(self) -> None:
        root = self.__dict__.get("_repo_root")

        if self.files is None and isinstance(root, Path):
            self.files = LocalView(root)

    def identity_token(self, audience: str) -> str | None:
        """A short-lived OIDC token the platform signs for this deploy, for `audience` (`sts.amazonaws.com`…); None when nothing can issue one — a plain machine without a login."""
        if isinstance(self.identity, ScopedSigner):
            return self.identity.sign(audience, self.stage or None)

        return self.identity(audience) if self.identity else None
