"""A target whose deploy is a run of the repository's own CI: the platform decides when and where, the pipeline publishes.

    [[deploy.targets]]
    name = "pypi"
    kind = "pypi"
    run_by = "github_actions"
    workflow = "publish.yml"
    package = "my-lib"

`deploy` starts `workflow` once for all the targets of the deploy that give it the same inputs, on the release tag with `version` and `registry` as inputs — the registry the kind pairs with the scope's criticality (`testpypi` for a `test` scope, `pypi` otherwise), or the target's `registry` option — follows the run to its end and asks the registry whether the version arrived. No credential of the registry reaches the platform: the pipeline holds them (trusted publishing, OIDC).

A workflow of another repository (`workflow_repository`) starts on `workflow_ref` with `workflow_inputs` and, when `version_parameter` names an input, the tag in it instead of `version` and `registry`.

A job that takes the release as a parameter (`version_parameter`, a CI server's job) is started with that parameter alone, set to the tag; its result is the deploy's, and the row links to the build — the destination is asked later, on Sync."""

from __future__ import annotations

import time
from collections.abc import Callable, Hashable
from dataclasses import replace
from datetime import datetime, timezone

from action_platform.abc.ci_runner import CIRunner, stage_tuples
from action_platform.abc.deploy_target import DeployTarget
from action_platform.core import rest
from action_platform.core.context import (
    Check,
    Context,
    DeployResult,
    Diagnosis,
    Run,
    RunRef,
    SharedRun,
)
from action_platform.core.exception import (
    ActionPlatformError,
    DeployError,
    ProviderError,
)
from action_platform.core.release.workload import (
    applies_environment,
    has_no_workload,
    missing_apply,
)
from action_platform.core.security.redact import redact, strip_console_notes
from action_platform.core.targets import EMBEDDED_EXECUTORS
from action_platform.providers.deploy.pipeline_published import (
    SETTLE_SECONDS,
    PipelinePublishedTarget,
)
from action_platform.runtime import dispatch
from action_platform.runtime.logging import logger

FINAL = ("success", "failure", "unstable", "aborted")
POLL_SECONDS = 10
REFUSALS = 3
TIMEOUT_SECONDS = 3600
TAIL_BYTES = 4096
TAIL_LINES = 20


class DispatchedTarget(DeployTarget):
    def __init__(
        self,
        inner: DeployTarget,
        runner: CIRunner,
        job: str,
        registry: str = "",
        version_parameter: str = "",
        gates: tuple[str, ...] = (),
        workflow_ref: str = "",
        inputs: dict[str, str] | None = None,
    ) -> None:
        self.inner = inner
        self.runner = runner
        self.job = job
        self.name = inner.name
        self.fixed_registry = registry
        self.version_parameter = version_parameter
        self.gates = tuple(gates)
        self.workflow_ref = workflow_ref
        self.inputs = dict(inputs or {})
        self.server = runner.name not in EMBEDDED_EXECUTORS
        self.no_workload = has_no_workload(inner)

    def environment(self, ctx: Context, variables: dict[str, str]) -> None:
        """The provider of the target's kind writes the variables now: the job deploys, so the inner target's own deploy never does."""
        self.inner.apply_environment(ctx, variables)

    def environment_problem(self) -> str | None:
        if applies_environment(self.inner):
            return None

        return self.inner.environment_problem() or missing_apply(
            self.name, self.runner.name
        )

    def resumes(self) -> bool:
        journal = dispatch.current()

        return journal is not None and journal.known(self.name) is not None

    def preflight(self, ctx: Context) -> None:
        if not self.job:
            raise DeployError(
                f"{self.name}: run by {self.runner.name} but no workflow or job named"
            )

        if self.server and not self.version_parameter:
            raise DeployError(
                f"{self.name}: a {self.runner.name} job takes the release through a parameter; set version_parameter"
            )

        try:
            self.runner.test()
        except ProviderError as e:
            raise DeployError(f"{self.name}: {self.runner.name} refused: {e}") from e

    def registry(self, ctx: Context) -> str:
        if self.fixed_registry:
            return self.fixed_registry

        if hasattr(self.inner, "registry_for"):
            return self.inner.registry_for(ctx.criticality)

        return self.name

    def parameters(self, ctx: Context, ref: str) -> tuple[str, dict[str, str]]:
        """The ref the run starts on and its parameters: the release in `version_parameter` for a job that takes it, else the tag with `version` and `registry`; the target's fixed inputs go along."""
        if self.version_parameter:
            return self.workflow_ref, {**self.inputs, self.version_parameter: ref}

        params = {
            **self.inputs,
            "version": ctx.next_version,
            "registry": self.registry(ctx),
        }

        if ctx.skip_gates:
            params["skip_gates"] = ",".join(ctx.skip_gates)

        return self.workflow_ref or ref, params

    def run_key(self, ctx: Context) -> Hashable | None:
        """The workflow, where it runs and its inputs; None for a CI server's job, whose targets share a build by their declaration."""
        if self.server:
            return None

        on, params = self.parameters(ctx, ctx.tag or f"v{ctx.next_version}")

        return (
            self.runner.name,
            getattr(self.runner, "repo", ""),
            self.job,
            on,
            tuple(sorted(params.items())),
        )

    def is_gate(self, stage: str) -> bool:
        """Whether a job the CI reports is one of the target's gates: its name, or the part before ` / ` of a called workflow's job, is the gate's."""
        name = stage.strip().lower()
        caller = name.split(" / ", 1)[0]

        return any(g.lower() in (name, caller) for g in self.gates)

    def failed(self, run: Run) -> tuple[str | None, str]:
        """What failed in a run: `gate` when only gates failed, `package` when another job did, None when the CI names no failed job."""
        try:
            stages = stage_tuples(self.runner.stages(self.job, run.number))
        except (NotImplementedError, ProviderError):
            stages = []

        failed = [name for name, status in stages if status == "failure"]
        message = f"{self.runner.name} run ended {run.status}"

        if not failed:
            return None, message

        gates = [name for name in failed if self.is_gate(name)]

        if gates and len(gates) == len(failed):
            return (
                "gate",
                f"{message}: gate {', '.join(gates)} failed — the outside check the workflow runs, not the package",
            )

        return "package", f"{message}: {', '.join(failed)} failed"

    def log_tail(self, run: Run) -> str:
        """The last lines of a run's log, secrets masked; empty when the CI cannot tell."""
        try:
            chunk = self.runner.log_tail(self.job, run.number, None, TAIL_BYTES)
        except (NotImplementedError, ActionPlatformError):
            return ""

        lines = strip_console_notes(chunk.text).rstrip().splitlines()[-TAIL_LINES:]

        return redact("\n".join(lines))

    def deploy(self, ctx: Context) -> DeployResult:
        """Start the job on the release and follow its run; a run the journal already holds for this target is followed again instead of starting another, and one that another target of the deploy already followed answers for this one."""
        registry = self.registry(ctx)
        journal = dispatch.current()
        known = journal.known(self.name) if journal else None
        shared = ctx.shared_runs.get(self.run_key(ctx)) or SharedRun((self.name,))

        try:
            run = (
                shared.ended()
                if shared.settles(known)
                else self._run(ctx, registry, journal, known, shared)
            )
        except (ProviderError, DeployError) as e:
            return DeployResult(
                ok=False,
                target=self.name,
                version=ctx.next_version,
                url=(known or {}).get("url"),
                error=str(e),
            )

        if run.status != "success":
            failure, error = self.failed(run)
            tail = self.log_tail(run)

            return DeployResult(
                ok=False,
                target=self.name,
                version=ctx.next_version,
                url=run.url,
                error=f"{error}\n{tail}" if tail else error,
                failure=failure,
                verified=False if self.server else None,
            )

        if self.server:
            return DeployResult(
                ok=True,
                target=self.name,
                version=ctx.next_version,
                url=run.url,
                verified=True,
            )

        within = float(ctx.env.get("AP_VERIFY_TIMEOUT", SETTLE_SECONDS))
        published = self._settled(ctx.next_version, registry, within)

        return DeployResult(
            ok=True,
            target=self.name,
            version=ctx.next_version,
            url=self.inner.url(ctx.next_version, registry) or run.url,
            error=None
            if published is not False
            else f"the run succeeded but {ctx.next_version} was not at {self.name} after {within:g}s; sync asks again",
            verified=published,
        )

    def _run(
        self,
        ctx: Context,
        registry: str,
        journal: dispatch.Journal | None,
        known: dict | None,
        shared: SharedRun,
    ) -> Run:
        """The run started, or the `known` one, followed to its end; `shared` keeps how it ended for the other targets it publishes."""
        ref = ctx.tag or f"v{ctx.next_version}"
        timeout = int(ctx.env.get("AP_DISPATCH_TIMEOUT", TIMEOUT_SECONDS))

        try:
            entry = (
                dict(known)
                if known
                else self._start(ctx, ref, registry, journal, shared)
            )
            shared.number = entry.get("number")
            shared.run = self.follow(
                self._ref(entry, bool(known)),
                str(entry.get("tag") or ref),
                datetime.fromisoformat(entry["since"]),
                timeout,
                lambda found: self._located(journal, entry, found, shared),
            )
            shared.error = None
        except (ProviderError, DeployError) as e:
            shared.error = e
            raise

        return shared.run

    def _start(
        self,
        ctx: Context,
        ref: str,
        registry: str,
        journal: dispatch.Journal | None,
        shared: SharedRun,
    ) -> dict:
        """Start the run and store it in the journal for every target it publishes: the runner, the job, what `start` answered, the tag and when, its number once known."""
        on, params = self.parameters(ctx, ref)
        logger.info(
            "dispatch %s on %s (%s) version=%s registry=%s scope=%s",
            self.job,
            ref,
            self.runner.name,
            ctx.next_version,
            registry,
            ctx.stage,
        )
        started = datetime.now(timezone.utc)
        ref_ = self.runner.start(self.job, on, params)
        entry = {
            "runner": self.runner.name,
            "job": self.job,
            "ref": ref_.id,
            "url": ref_.url,
            "tag": ref,
            "since": started.isoformat(),
            "number": None,
        }

        self._store(journal, entry, shared)

        return entry

    def _ref(self, entry: dict, resumed: bool) -> RunRef:
        """The run to follow: by its number once the CI gave one, else by what `start` answered."""
        number = entry.get("number")
        ref = (
            RunRef(id=str(number), url=entry.get("url"))
            if number
            else RunRef(id=str(entry.get("ref") or ""), url=entry.get("url"))
        )

        if resumed:
            logger.info(
                "resume %s: following %s again",
                self.job,
                f"run {number}" if number else ref.id,
            )

        return ref

    def _located(
        self,
        journal: dispatch.Journal | None,
        entry: dict,
        run: Run,
        shared: SharedRun,
    ) -> None:
        shared.number = run.number

        if entry.get("number") == run.number:
            return

        entry.update(number=run.number, url=run.url or entry.get("url"))
        self._store(journal, entry, shared)

    @staticmethod
    def _store(
        journal: dispatch.Journal | None, entry: dict, shared: SharedRun
    ) -> None:
        if journal is None:
            return

        for name in shared.targets:
            journal.started(name, dict(entry))

    def follow(
        self,
        ref: RunRef,
        tag: str,
        since: datetime,
        timeout: int,
        located: Callable[[Run], None] | None = None,
    ) -> Run:
        """The run `ref` points at, polled until it ends. A dispatch that returns no run id (GitHub) is found among the job's runs started on `tag` after `since`; each stage of the run is logged as it changes, and `located` hears of the run each time it is seen. A CI that refuses the token `REFUSALS` times in a row ends it; any other failed read is asked again until `timeout`."""
        deadline = time.monotonic() + timeout
        last = None
        seen: dict[str, str] = {}
        refused = 0

        while True:
            try:
                run = self._locate(ref, tag, since)
                refused = 0
            except (ProviderError, OSError) as e:
                refused = refused + 1 if isinstance(e, rest.Unauthorized) else 0

                if refused >= REFUSALS:
                    raise ProviderError(
                        f"{self.job}: {self.runner.name} refused the token {refused} times in a row, so how its run ended is unknown: {e}"
                    ) from e

                if time.monotonic() > deadline:
                    raise ProviderError(f"{self.job}: {e}") from e

                logger.warning("run of %s: %s; asking again", self.job, e)
                dispatch.pause(POLL_SECONDS)
                continue

            if run is not None and run.status != last:
                logger.info(
                    "run %s: %s%s",
                    run.number,
                    run.status,
                    f" {run.url}" if run.url else "",
                )
                last = run.status

            if run is not None:
                if located is not None:
                    located(run)

                self._stages(run, seen)

            if run is not None and run.status in FINAL:
                return run

            if time.monotonic() > deadline:
                raise ProviderError(
                    f"{self.job} did not finish within {timeout}s"
                    if run
                    else f"no run of {self.job} appeared on {tag} within {timeout}s"
                )

            dispatch.pause(POLL_SECONDS)

    def _stages(self, run: Run, seen: dict[str, str]) -> None:
        try:
            stages = self.runner.stages(self.job, run.number)
        except (NotImplementedError, ProviderError):
            return

        for name, status in stage_tuples(stages):
            if seen.get(name) != status:
                logger.info("run %s: stage %s %s", run.number, name, status)
                seen[name] = status

    def _locate(self, ref: RunRef, tag: str, since: datetime) -> Run | None:
        try:
            return self.runner.run_of(self.job, ref)
        except NotImplementedError:
            pass

        if ref.id.isdigit():
            return self.runner.run(self.job, int(ref.id))

        for run in self.runner.runs(self.job, limit=20):
            named = (
                run.params.get(self.version_parameter) == tag
                if self.server
                else run.branch == (self.workflow_ref or tag)
            )

            if (
                named
                and run.started_at
                and run.started_at >= since.replace(microsecond=0)
            ):
                return run

        return None

    def _settled(self, version: str, stage: str, within: float) -> bool | None:
        """Whether the destination lists `version`: a pipeline-published one is asked again for `within` seconds before the answer is no."""
        if not isinstance(self.inner, PipelinePublishedTarget):
            return self._verify(version, stage)

        try:
            return self.inner.settled(version, stage, within, dispatch.pause)
        except dispatch.Cancelled:
            raise
        except ActionPlatformError as e:
            logger.warning("%s: could not verify %s: %s", self.name, version, e)
            return None

    def _verify(self, version: str, stage: str) -> bool | None:
        try:
            return self.inner.verify(version, stage)
        except NotImplementedError:
            return None
        except ActionPlatformError as e:
            logger.warning("%s: could not verify %s: %s", self.name, version, e)
            return None

    def _job_answers(self) -> None:
        """The job itself is read the way a deployments sync reads it, so a job the server does not know fails here and not only there."""
        if not self.job:
            return

        try:
            self.runner.runs(self.job, 1)
        except NotImplementedError:
            return

    def readiness(self, ctx: Context) -> list[Check]:
        checks = []

        try:
            self.runner.test()
            self._job_answers()
            checks.append(
                Check(
                    "ci.reachable",
                    True,
                    f"{self.runner.name} answers for {self.job}",
                    target=self.name,
                )
            )
        except ActionPlatformError as e:
            checks.append(
                Check(
                    "ci.reachable",
                    False,
                    str(e),
                    fix="reconnect the source host; the deploy starts the workflow with its token",
                    target=self.name,
                )
            )

        checks.extend(self._publish_checks(ctx))

        if not self.job:
            checks.append(
                Check(
                    "ci.workflow",
                    False,
                    f"{self.name} names no workflow",
                    level="static",
                    fix='set workflow = "publish.yml" on the target in Settings › Deploy, or with apps_configure',
                    target=self.name,
                )
            )

        if isinstance(self.inner, PipelinePublishedTarget):
            for check in self.inner.readiness(replace(ctx, stage=self.registry(ctx))):
                check.target = check.target or self.name
                checks.append(check)

        return checks

    def _publish_checks(self, ctx: Context) -> list[Check]:
        ref = self.workflow_ref or ctx.tag or f"v{ctx.next_version}"

        try:
            found = self.runner.publish_checks(self.job, ref)
        except ActionPlatformError as e:
            logger.warning("%s: could not check the destination: %s", self.name, e)
            return []

        for check in found:
            check.target = check.target or self.name

        return found

    def diagnose(self, ctx: Context) -> Diagnosis:
        registry = self.registry(ctx)
        published = self._verify(ctx.current_version, registry)

        return Diagnosis(
            ok=published is not False,
            target=self.name,
            status="published"
            if published
            else "not published"
            if published is False
            else "unknown",
            version=ctx.current_version,
            url=self.inner.url(ctx.current_version, registry),
        )

    def live_version(self, ctx: Context) -> str | None:
        return self.inner.live_version(ctx)

    def verify(self, version: str, stage: str | None = None) -> bool:
        return self.inner.verify(version, stage)

    def url(self, version: str, stage: str | None = None) -> str | None:
        return self.inner.url(version, stage)


class UnverifiedTarget(DeployTarget):
    """A destination of a kind no provider is installed for: the job deploys it, nothing here can ask it."""

    def __init__(self, name: str) -> None:
        self.name = name

    def preflight(self, ctx: Context) -> None:
        return None

    def environment_problem(self) -> str:
        return f"{self.name} is deployed by its job and no installed provider can set its workload environment; install the plugin of its kind"

    def environment(self, ctx: Context, variables: dict[str, str]) -> None:
        raise DeployError(self.environment_problem())

    def deploy(self, ctx: Context) -> DeployResult:
        raise DeployError(f"{self.name} is deployed by its job, not by a provider")

    def url(self, version: str, stage: str | None = None) -> str | None:
        return None
