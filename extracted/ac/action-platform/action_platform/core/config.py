"""Action Platform Config."""

from __future__ import annotations

import os
from collections.abc import Callable, Iterable, Mapping
from dataclasses import replace
from typing import Any

from action_platform.abc.changelog_renderer import ChangelogRenderer
from action_platform.abc.ci_runner import CIRunner
from action_platform.abc.deploy_target import DeployTarget
from action_platform.abc.network import Origin
from action_platform.abc.release_strategy import ReleaseStrategy
from action_platform.abc.source_host import SourceHost
from action_platform.core import module, wiring
from action_platform.core.checks import ChecksSpec
from action_platform.core.exception import (
    CIServerMissing,
    ConfigError,
    ProviderMissing,
    TargetOptionQuoted,
)
from action_platform.core.flow.gitflow import MERGE_METHODS
from action_platform.core.flow.protection import ProtectionSpec
from action_platform.core.release import declared, policies
from action_platform.core.release.components import parse as parse_components
from action_platform.core.scopes import ScopeSpec, parse_scopes
from action_platform.core.targets import TargetSpec, parse_targets, workflow_home
from action_platform.runtime.options import SourceTokens


class Config:
    """
    Import:
        from action_platform import Config
        from action_platform.providers import SourceGithub

    Example:
        config = Config(source_host=SourceGithub(repo="actionplatform/my-project"))

    CI runners and deploy targets come from the app's configuration through the
    `action_platform.ci_runner` / `action_platform.deploy_target` entry-point groups.

    Args:
        source_host (SourceHost): provider for tag/release/PR.
        ci (list[CIRunner]): pipelines triggered on release.
        deploy (list[DeployTarget]): deploy targets.
        project_name (str): project name.
        language (str): primary stack.
        project_type (str): `[project] type`, which picks the default scope kind.
        project_template (str): `[project]` `type/stack/template`, or "" when the manifest does not name all three.
        ci_kind (str): `[project] ci`, the pipeline the app declares; `none` means it has no CI.
        runtime (str): `[project] runtime`, the language runtime the app runs on (`python3.12`), or "".
    """

    def __init__(
        self,
        source_host: SourceHost | None = None,
        ci: list[CIRunner] | None = None,
        deploy: list[DeployTarget] | None = None,
        project_name: str = "",
        language: str = "",
        project_type: str = "",
        ci_kind: str = "",
        project_template: str = "",
        runtime: str = "",
    ) -> None:
        self.source_host = source_host
        self.ci = ci or []
        self.project_name = project_name
        self.language = language
        self.project_type = project_type
        self.project_template = project_template
        self.ci_kind = ci_kind
        self.runtime = runtime
        self.tables: dict[str, Any] = {}
        self._deploy = deploy
        self._deploy_spec: dict = {}
        self._components_spec: dict = {}
        self._release_spec: dict = {}
        self._scopes_spec: list = []
        self._gitflow_spec: dict = {}
        self._checks_spec: dict = {}

    @property
    def ci_required(self) -> bool:
        return self.ci_kind != "none"

    @property
    def components(self):
        """Release components the configuration declares (root included under "")."""
        return parse_components(self._components_spec)

    @property
    def targets(self) -> list[TargetSpec]:
        """Every deploy target the configuration declares, whoever runs it."""
        return parse_targets(self._deploy_spec)

    @property
    def checks(self) -> ChecksSpec | None:
        """`[checks]`: the workflow that checks a pull request's commit, when another repository keeps it."""
        return ChecksSpec.parse(self._checks_spec)

    @property
    def protection(self) -> ProtectionSpec:
        """`[gitflow.protection]`: whether the code host enforces git-flow, and on which branches."""
        return ProtectionSpec.parse(self._gitflow_spec)

    @property
    def merge_methods(self) -> dict[str, str]:
        """`[gitflow.merge]`: the method (merge, squash or rebase) a pull request is merged with, per branch kind or `develop`; what it does not name keeps the git-flow default."""
        spec = self._gitflow_spec if isinstance(self._gitflow_spec, dict) else {}
        table = spec.get("merge") or {}

        if not isinstance(table, dict):
            raise ConfigError("[gitflow.merge] must be a table of kind = method")

        for kind, method in table.items():
            if method not in MERGE_METHODS:
                raise ConfigError(
                    f"[gitflow.merge] {kind} must be one of {', '.join(MERGE_METHODS)}, not {method!r}"
                )

        return dict(table)

    @property
    def scopes(self) -> list[ScopeSpec]:
        """Where releases are deployed: `[[scopes]]`; none means the repository does not deploy."""
        return parse_scopes({"scopes": self._scopes_spec}, self.project_type)

    def scope(self, name: str) -> ScopeSpec:
        spec = next((s for s in self.scopes if s.name == name), None)

        if spec is None:
            raise ConfigError(
                f"no scope named {name!r} (scopes: {', '.join(s.name for s in self.scopes) or 'none'})"
            )

        return spec

    @property
    def deploy(self) -> list[DeployTarget]:
        """The targets the platform runs itself, resolved lazily: loading a configuration never needs a provider installed."""
        if self._deploy is None:
            self._deploy = _build_deploy_targets(self._deploy_spec)

        return self._deploy

    def runnable(
        self, name: str | None = None, stage: str | None = None
    ) -> list[DeployTarget]:
        """The platform's own and the dispatched targets named `name` and serving `stage`, chosen on their declarations before any is built: a target outside the selection never resolves its provider or runner."""

        def wanted(spec: TargetSpec) -> bool:
            return (name is None or spec.name == name) and (
                stage is None or spec.serves(stage)
            )

        specs = {s.name: s for s in self.targets}

        if self._deploy is None:
            own = [_build_target(s) for s in specs.values() if s.platform and wanted(s)]
        else:
            own = [
                t
                for t in self._deploy
                if (
                    wanted(specs[t.name]) if t.name in specs else name in (None, t.name)
                )
            ]

        return own + self.dispatched(wanted)

    def dispatched(
        self, keep: Callable[[TargetSpec], bool] | None = None
    ) -> list[DeployTarget]:
        """The targets a CI runs for the platform — `run_by = "github_actions"`, a CI server's job with `observe = false` and the like — each wrapped so a deploy starts the run and follows it; `keep` picks which before they are built."""
        return [
            wiring.builder("dispatched_target")(
                _dispatched_inner(spec),
                self._runner_for(spec),
                spec.job if spec.server else spec.workflow,
                str(spec.options.get("registry") or ""),
                version_parameter=spec.version_parameter
                if spec.server or spec.workflow_repository
                else "",
                gates=spec.gates,
                workflow_ref=spec.workflow_ref,
                inputs=spec.workflow_inputs,
            )
            for spec in self.targets
            if spec.dispatched and (keep is None or keep(spec))
        ]

    def _runner_for(self, spec: TargetSpec) -> CIRunner:
        """A CI server of its own comes from `ci`, connected with its own credentials; an embedded CI from the source host."""
        if spec.server:
            runner = next((r for r in self.ci if r.name == spec.run_by), None)

            if runner is None:
                raise CIServerMissing(spec.name, spec.run_by)

            return runner

        if self.source_host is None:
            raise ConfigError(
                f"{spec.name} is run by {spec.run_by}, but the configuration names no source host"
            )

        return wiring.builder("ci_runner")(
            spec.run_by,
            repo=workflow_home(spec.workflow_repository, self.source_host.repo),
            token=self.source_host.token,
            base_url=getattr(self.source_host, "api", None)
            if spec.run_by == "github_actions"
            else getattr(self.source_host, "web", None),
            username=getattr(self.source_host, "username", None),
        )

    def runs_with(self, name: str) -> list[TargetSpec]:
        """The other targets one dispatch of target `name` deploys: targets of the same CI server started on the same job that take no stage parameter share its build."""
        spec = next((t for t in self.targets if t.name == name), None)

        if spec is None or not spec.server or not spec.dispatched:
            return []

        if not spec.job or spec.stage_parameter:
            return []

        return [
            t
            for t in self.targets
            if t.name != spec.name
            and t.run_by == spec.run_by
            and t.dispatched
            and t.job == spec.job
            and not t.stage_parameter
        ]

    def provides(self, kind: str) -> bool:
        """Whether a provider for deploy target `kind` is installed."""
        return kind in _providers()

    def target(self, name: str) -> DeployTarget:
        """A provider for target `name`, whoever runs it — for verify and url."""
        spec = next((t for t in self.targets if t.name == name), None)

        if spec is None:
            raise ConfigError(f"no deploy target named {name!r}")

        return _build_target(spec)

    @property
    def release_strategy(self) -> ReleaseStrategy:
        """`[release] strategy`, semver unless the configuration or a plugin says otherwise."""
        return policies.strategy(self._release_spec.get("strategy") or "semver")

    @property
    def changelog(self) -> ChangelogRenderer:
        """`[release] changelog`, conventional unless the configuration or a plugin says otherwise."""
        return policies.renderer(self._release_spec.get("changelog") or "conventional")

    @property
    def version_files(self) -> list[declared.DeclaredVersion]:
        """`[[release.version_files]]`: the other files a release writes its version in."""
        return declared.parse(self._release_spec.get("version_files"))

    @classmethod
    def from_dict(cls, data: dict, tokens: SourceTokens | None = None) -> Config:
        """The tables of an app's configuration, as the platform keeps them.

        `tokens` are the code-host credentials the source host gets; None
        means the ones this machine's environment holds (`SourceTokens.from_env`).
        """
        project = data.get("project", {})
        tokens = SourceTokens.from_env(os.environ) if tokens is None else tokens

        config = cls(
            source_host=_build_source_host(data.get("source_host", {}), tokens),
            project_name=project.get("name", ""),
            language=project.get("language", ""),
            project_type=project.get("type", ""),
            ci_kind=project.get("ci", ""),
            project_template=_template_id(project),
            runtime=str(project.get("runtime") or ""),
        )
        config.tables = data
        config._deploy_spec = data.get("deploy", {})
        config._components_spec = data.get("components", {})
        config._release_spec = data.get("release", {})
        config._scopes_spec = data.get("scopes", [])
        config._gitflow_spec = data.get("gitflow", {})
        config._checks_spec = data.get("checks", {})

        return config


def _template_id(project: dict) -> str:
    parts = [str(project.get(key) or "") for key in ("type", "stack", "template")]

    return "/".join(parts) if all(parts) else ""


def _build_source_host(cfg: dict, tokens: SourceTokens) -> SourceHost | None:
    kind = cfg.get("kind")

    if not kind:
        return None

    return wiring.builder("source_host")(
        kind,
        cfg.get("repo", ""),
        cfg.get("base_url"),
        token=tokens.token(kind),
        username=tokens.username(kind),
    )


def _providers() -> dict[str, type]:
    return {**wiring.builder("deploy_targets")(), **module.load_deploy_targets()}


def target_defaults(kind: str, manifest: dict[str, Any]) -> dict[str, Any]:
    """The fields the overlay of `kind` sets on its `[deploy]` entry for the project `manifest` declares; none for a kind no provider deploys."""
    provider = _providers().get(kind)

    if provider is None or not issubclass(provider, DeployTarget):
        return {}

    return dict(provider.defaults(manifest))


def _workload_kinds(
    specs: Iterable[TargetSpec], stage: str
) -> list[tuple[TargetSpec, type[DeployTarget] | None]]:
    """The targets of `stage` that ship something that runs, each with the class of its kind; None for a kind no provider deploys."""
    known = _providers()
    found: list[tuple[TargetSpec, type[DeployTarget] | None]] = []

    for spec in specs:
        kind = known.get(spec.kind)
        cls: type[DeployTarget] | None = None

        if isinstance(kind, type) and issubclass(kind, DeployTarget):
            cls = kind

        if spec.serves(stage) and not (cls and cls.no_workload):
            found.append((spec, cls))

    return found


def origins_of(
    specs: Iterable[TargetSpec], stage: str, env: Mapping[str, str]
) -> list[Origin]:
    """Where the workloads of `stage` connect from, one per target whose kind says it; one the platform does not deploy itself joins no network."""
    found = []

    for spec, cls in _workload_kinds(specs, stage):
        origin = cls.origin(spec.options, env) if cls else None

        if origin is not None:
            joins = origin.joins if spec.platform else ""
            found.append(replace(origin, target=spec.name, joins=joins))

    return found


def addresses_of(
    specs: Iterable[TargetSpec], stage: str, env: Mapping[str, str]
) -> tuple[str, ...]:
    """The fixed public addresses every workload of `stage` connects from; empty as soon as one of them has none. A provider that cannot be asked raises."""
    found: set[str] = set()

    for spec, cls in _workload_kinds(specs, stage):
        addresses = cls.addresses(spec.options, env) if cls else ()

        if not addresses:
            return ()

        found.update(addresses)

    return tuple(sorted(found))


def _build_target(spec: TargetSpec) -> DeployTarget:
    providers = _providers()

    if spec.kind not in providers:
        raise ProviderMissing(spec.kind, sorted(providers))

    try:
        target = providers[spec.kind](**spec.options)
    except (AttributeError, TypeError, ValueError) as e:
        if quoted := _quoted_tables(spec.options):
            raise TargetOptionQuoted(spec.name, quoted) from e

        raise

    if spec.name != spec.kind:
        target.name = spec.name

    return target


def _quoted_tables(options: dict[str, Any]) -> list[str]:
    """The options that hold a table written as text, braces inside the quotes."""
    return [
        name
        for name, value in options.items()
        if isinstance(value, str)
        and value.strip().startswith("{")
        and value.strip().endswith("}")
    ]


def _dispatched_inner(spec: TargetSpec) -> DeployTarget:
    """The provider a dispatched target verifies with; a kind with none is started and followed, and its run's result is the deploy's."""
    if spec.kind not in _providers():
        return wiring.builder("unverified_target")(spec.name)

    return _build_target(spec)


def _build_deploy_targets(cfg: dict) -> list[DeployTarget]:
    """The `run_by = "platform"` targets of `[deploy]`, each resolved through the built-in kinds and the `action_platform.deploy_target` entry-point group; the other keys of a target go to its provider."""
    return [_build_target(spec) for spec in parse_targets(cfg) if spec.platform]
