"""DeployTarget ABC — the lifecycle every deploy target answers to.

Vocabulary mirrors what a deployment scope needs over its life: provision the
target once, ship versions, move traffic, undo, inspect, tear down, and — for
every target, whoever executed the deploy — verify that a version is there. A
target that cannot do one of them raises NotImplementedError and the CLI says so.
"""

from abc import ABC, abstractmethod
from collections.abc import Hashable, Mapping
from pathlib import Path
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from action_platform.abc.network import Origin
    from action_platform.abc.observe_driver import ObserveDriver
    from action_platform.abc.target_operations import TargetOperations
    from action_platform.core.context import Check, Context, DeployResult, Diagnosis
    from action_platform.core.language_runtime import RuntimeVersion


class DeployTarget(ABC):
    """`proxy_options` names the options of `Context.proxy` its deploy applies (`protocol`, `connect_timeout`, `response_timeout`); a scope that sets one no target applies is refused."""

    name: str
    no_workload: bool = False
    proxy_options: frozenset[str] = frozenset()

    @classmethod
    def defaults(cls, manifest: dict[str, Any]) -> dict[str, Any]:
        """The fields of its `[deploy]` entry the kind's overlay sets, from the app's configuration: options for the provider and, when a pipeline publishes it, `run_by` and `workflow`. None by default."""
        return {}

    @classmethod
    def runtimes(cls, language: str) -> "list[RuntimeVersion] | None":
        """The runtimes the target runs an app in `language` on, the `[project] runtime` values it accepts; None when it runs any, as a container that brings its own does."""
        return None

    @classmethod
    def pin_runtime(cls, root: Path, runtime: str) -> list[str]:
        """Rewrite the target's files in the checkout at `root` so they run `runtime`; the paths it changed, relative to `root`."""
        return []

    @classmethod
    def origin(
        cls, options: Mapping[str, Any], env: Mapping[str, str]
    ) -> "Origin | None":
        """Where the workloads of a target with these `[deploy]` options connect from; `env` holds the organization's connections as a deploy gets them. Asks nothing over the network. None when the kind does not say. One that names what it `joins` puts the workload in `ctx.network` when a deploy carries it."""
        return None

    @classmethod
    def addresses(
        cls, options: Mapping[str, Any], env: Mapping[str, str]
    ) -> tuple[str, ...]:
        """The fixed public addresses those workloads connect from, as CIDR blocks; it may ask the provider. Empty, the default, only when they have none: a provider that cannot be asked raises DeployError, since empty opens a public database to any address."""
        return ()

    @abstractmethod
    def preflight(self, ctx: "Context") -> None:
        """Validate credentials, tooling, artifacts. Raise DeployError otherwise."""

    def create(self, ctx: "Context") -> None:
        """Provision the target itself (stack, app, registry). Idempotent."""
        raise NotImplementedError(f"{self.name} cannot create")

    def environment(self, ctx: "Context", variables: dict[str, str]) -> None:
        """Set `variables` in the deployed workload's environment for this deploy, with the mechanism the target already uses for it; called before `deploy`. Every target implements it, or declares `no_workload = True` when it ships nothing that runs; a deploy that hands variables to a target with neither is refused."""
        raise NotImplementedError(
            f"{self.name} cannot receive the workload environment"
        )

    def apply_environment(self, ctx: "Context", variables: dict[str, str]) -> None:
        """Write `variables` to the provider now, merged over what the workload already has, without deploying: what a target run by a CI job needs, since the job deploys and this target's `deploy` never runs. A target without it cannot be run by a job for an app with platform secrets."""
        raise NotImplementedError(
            f"{self.name} cannot set the workload environment outside its own deploy"
        )

    def environment_problem(self) -> str | None:
        """Why the target cannot receive the workload environment although its class has the hook; None when it can."""
        return None

    def resumes(self) -> bool:
        """Whether `deploy` follows a run an earlier attempt started, which already has its workload environment. False by default."""
        return False

    def lock_key(self, ctx: "Context") -> str | None:
        """What a deploy to `ctx.stage` changes that other apps or scopes may deploy to as well, such as a stack: two deploys with the same key never run at once. None by default."""
        return None

    def run_key(self, ctx: "Context") -> Hashable | None:
        """What identifies the CI run `deploy` starts: the targets of a deploy with the same key are published by one run. None by default, for a target that shares none."""
        return None

    @abstractmethod
    def deploy(self, ctx: "Context") -> "DeployResult":
        """Ship the current version."""

    def covers(self, ctx: "Context") -> list[str]:
        """The other scopes one deploy to `ctx.stage` also ships to, when they share its stack or app: each gets the same outcome as its own deployment record. None by default."""
        return []

    def switch_traffic(self, ctx: "Context", weight: int) -> None:
        """Move `weight` percent of traffic to the newest version (blue-green)."""
        raise NotImplementedError(f"{self.name} cannot switch traffic")

    def rollback(self, ctx: "Context", to_version: str | None = None) -> None:
        """Revert to `to_version` or the previous one."""
        raise NotImplementedError(f"{self.name} cannot rollback")

    def diagnose(self, ctx: "Context") -> "Diagnosis":
        """Health, last deploy, logs pointer."""
        raise NotImplementedError(f"{self.name} cannot diagnose")

    def live_version(self, ctx: "Context") -> str | None:
        """The version `ctx.stage` runs now as the destination itself says it, never the one the platform expects; None when the target cannot tell. By default the version of a healthy `diagnose`."""
        try:
            found = self.diagnose(ctx)
        except NotImplementedError:
            return None

        return found.version if found.ok else None

    def delete(self, ctx: "Context") -> None:
        """Tear the target down."""
        raise NotImplementedError(f"{self.name} cannot delete")

    def readiness(self, ctx: "Context") -> "list[Check]":
        """What can be verified about a deploy of `ctx.next_version` to `ctx.stage` without building or changing anything: credentials, permissions, the destination's state. Each finding is a Check; an empty list means the target has nothing to say."""
        return []

    def verify(self, version: str, stage: str | None = None) -> bool:
        """Whether `version` is really at the destination — asked after any executor reported success."""
        raise NotImplementedError(f"{self.name} cannot verify")

    def url(self, version: str, stage: str | None = None) -> str | None:
        """Where `version` can be seen at the destination, when the target knows."""
        return None

    def operations(self) -> "TargetOperations | None":
        """The steps a deployment strategy may ask of this target; None runs `recreate` only, through `deploy`."""
        return None

    def observer(self, ctx: "Context") -> "ObserveDriver | None":
        """What reads this target's logs, traces and alerts in `ctx.stage`, resolved from what its deploy knows; None when nothing does."""
        return None
