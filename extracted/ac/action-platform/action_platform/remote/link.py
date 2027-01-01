"""A checkout linked to the hosted platform the CLI is logged in to: its git remote is an app there. A linked checkout's deploys, rollbacks, releases and tear-downs run on the platform, which applies its permissions, freezes and approval policies; nothing of them runs on this machine."""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from action_platform.core.exception import ActionPlatformError
from action_platform.core.flow.local.repository import Repository
from action_platform.core.release.tags import normalize_tag
from action_platform.core.repository_identity import repository_key
from action_platform.remote.catalog import find_app
from action_platform.remote.client import Remote, RemoteError
from action_platform.remote.credentials import load
from action_platform.remote.schemas import (
    AppRow,
    DeploymentRow,
    DeployResult,
    Diagnosis,
    JobQueued,
    ReadinessRow,
    ReleasePreview,
    Scopes,
    ScopeTornDown,
)

SHIPPED = ("verified", "success")


def _when(row: DeploymentRow) -> str:
    return row.finished_at or row.started_at or row.synced_at or ""


def previous_release(rows: list[DeploymentRow], target: str, stage: str) -> str:
    """The tag of the newest release `target` ran successfully in `stage` before the one it runs now."""
    shipped = sorted(
        (
            r
            for r in rows
            if r.target == target and r.stage == stage and r.status in SHIPPED
        ),
        key=_when,
        reverse=True,
    )

    if not shipped:
        raise ActionPlatformError(
            f"no successful deployment of {target} in {stage} is recorded: nothing to roll back from"
        )

    earlier = next((r for r in shipped if r.version != shipped[0].version), None)

    if earlier is None:
        raise ActionPlatformError(
            f"{target} in {stage} runs {shipped[0].version} and no earlier successful release is recorded: pass `version`"
        )

    return normalize_tag(earlier.version)


@dataclass(frozen=True)
class Link:
    remote: Remote
    app: AppRow
    branch: str

    @property
    def server(self) -> str:
        return self.remote.server

    def deploy(
        self,
        stage: str | None,
        dry_run: bool,
        version: str | None,
        target: str | None = None,
        reason: str | None = None,
        skip_gates: tuple[str, ...] = (),
    ) -> list[DeployResult] | JobQueued:
        with self._handed("deploy"):
            return self.remote.deploy(
                self.app.id,
                stage,
                dry_run,
                version,
                target=target,
                reason=reason,
                skip_gates=skip_gates,
            )

    def rollback(
        self,
        version: str | None,
        target: str | None,
        stage: str | None,
        dry_run: bool = False,
        reason: str | None = None,
    ) -> list[DeployResult] | JobQueued:
        """A deploy of an earlier release; without `version`, the one `target` ran in `stage` before the current one."""
        with self._handed("rollback"):
            tag = normalize_tag(version) if version else self._previous(target, stage)

            return self.remote.deploy(
                self.app.id, stage, dry_run, tag, target=target, reason=reason
            )

    def release(
        self, level: str, dry_run: bool, component: str | None = None
    ) -> ReleasePreview | JobQueued:
        with self._handed("release"):
            return self.remote.release(
                self.app.id, level, dry_run, self.branch, component
            )

    def destroy(
        self, target: str | None, stage: str | None
    ) -> ScopeTornDown | JobQueued:
        """What `stage` runs torn down by the platform (since 0.68.0): every deploy target serving it, or `target`."""
        self.names_scope(stage)

        with self._handed("destroy"):
            project, app = self._ref()

            return self.remote.destroy_scope(project, app, stage, target)

    def diagnose(self, stage: str | None) -> list[Diagnosis]:
        """Health, status and URL of what the app runs, as the platform sees it."""
        with self._handed("diagnose"):
            return self.remote.diagnose(self.app.id, stage)

    def readiness(self, version: str, stage: str | None) -> list[ReadinessRow]:
        """The readiness the platform recorded for release `version`: one row per scope, or the row of `stage`."""
        with self._handed("readiness"):
            project, app = self._ref()
            rows = self.remote.readiness(project, app, normalize_tag(version))

        return [row for row in rows if stage is None or row.stage == stage]

    def scopes(self) -> Scopes:
        """The app's scopes, as the platform keeps them."""
        with self._handed("listing of the scopes"):
            return self.remote.scopes(*self._ref())

    def configuration(self) -> dict[str, Any]:
        """The app's configuration, as the platform keeps it, by table."""
        with self._handed("reading of the configuration"):
            return self.remote.configuration(self.app.id).tables

    def configure(self, tables: dict[str, Any]) -> None:
        """Replace each table named in `tables` in what the platform keeps; the others stay."""
        with self._handed("change of the configuration"):
            self.remote.configure(self.app.id, tables)

    def add_service(self, name: str, provider: str | None) -> None:
        """A service the platform runs, recorded and enabled on the app."""
        with self._handed("service"):
            self.remote.add_service(self.app.id, name, provider)

    def names_scope(self, stage: str | None) -> None:
        """A tear-down on the platform names its scope: there is no default there."""
        if not stage:
            raise ActionPlatformError(
                f"{self.app.name} is an app on {self.server}: name the scope to "
                "tear down (--scope); nothing ran on this machine"
            )

    def _previous(self, target: str | None, stage: str | None) -> str:
        if not target or not stage:
            raise ActionPlatformError(
                f"{self.app.name} is an app on {self.server}: name the version to "
                "return to, or the target and the scope to return to the previous one"
            )

        project, app = self._ref()

        return previous_release(
            self.remote.deployments(project, app).deployments, target, stage
        )

    def _ref(self) -> tuple[str, str]:
        """The ids of the app's project and of the app in it."""
        for project in self.remote.projects():
            for ref in project.apps:
                if ref.registry_id == self.app.id:
                    return project.id, ref.id

        raise ActionPlatformError(f"{self.app.name} has no project on {self.server}")

    @contextmanager
    def _handed(self, action: str) -> Iterator[None]:
        try:
            yield
        except RemoteError as e:
            if e.status >= 500:
                raise ActionPlatformError(
                    f"{self.server} failed the {action} ({e.status}: {e.detail}); nothing ran on this machine"
                ) from e

            code = f" ({e.code})" if e.code and e.code != e.detail else ""

            raise ActionPlatformError(
                f"{self.server} refused the {action}{code}: {e.detail}"
            ) from e


def checkout_key(root: Path) -> str:
    """owner/name of the git remote of the checkout `root` is in, or an empty string when it is in none."""
    top = next((p for p in (root, *root.parents) if (p / ".git").exists()), None)

    return repository_key(Repository(top).remote_url()) if top else ""


def checkout_app(remote: Remote, root: Path) -> str:
    """The app on `remote` of the checkout at `root`: the id of the app its git remote is."""
    key = checkout_key(root)
    match = next(
        (a for a in remote.apps() if key and repository_key(a.url) == key), None
    )

    if match is None:
        raise ActionPlatformError(
            f"{root} is no checkout of an app on {remote.server}: pass the app's id or name"
        )

    return match.id


def linked(root: Path) -> Link | None:
    """The link of the checkout at `root`, or None when the CLI is not logged in or its git remote is no app in any organization the login's user belongs to. Logged in, a platform that cannot say which apps it has refuses: the checkout may be one of them. An app of the user's organizations that the token does not reach refuses too (since 0.67.0): running it here would skip the platform's permissions, freezes and approvals."""
    creds = load()

    if creds is None:
        return None

    top = next((p for p in (root, *root.parents) if (p / ".git").exists()), None)

    if top is None:
        return None

    repo = Repository(top)
    key = repository_key(repo.remote_url())

    if not key:
        return None

    remote = Remote(creds.server, creds.token)

    try:
        apps = remote.apps()
    except ActionPlatformError as e:
        raise ActionPlatformError(
            f"logged in to {remote.server}, which cannot say whether this checkout is "
            f"an app there ({e}): deploy, rollback, release and destroy go through "
            "it, so nothing ran on this machine"
        ) from e

    match = next((a for a in apps if repository_key(a.url) == key), None)

    if match is not None:
        return Link(remote, match, repo.branch)

    _unreached(remote, key)

    return None


def _unreached(remote: Remote, key: str) -> None:
    """Refuse when `key` is an app of the user's organizations the token does not reach, or when the platform cannot say."""
    try:
        known = remote.knows_repository(key)
    except ActionPlatformError as e:
        raise ActionPlatformError(
            f"logged in to {remote.server}, which cannot say whether {key} is an app "
            f"in one of your organizations there ({e}): deploy, rollback, release and "
            "destroy go through it, so nothing ran on this machine"
        ) from e

    if known:
        raise ActionPlatformError(
            f"{key} is an app in one of your organizations on {remote.server}, but "
            "the token this login holds does not reach it: log in again with a token "
            f"that does (`action-platform login {remote.server}`) to run it there; "
            "nothing ran on this machine"
        )


def app_link(ref: str) -> Link:
    """The app `ref` (its id or name) on the platform the CLI is logged in to, whatever the working directory."""
    creds = load()

    if creds is None:
        raise ActionPlatformError(
            f"not logged in: `action-platform login <server>` to reach app {ref!r}"
        )

    remote = Remote(creds.server, creds.token)

    try:
        apps = remote.apps()
        _, found = find_app(
            remote,
            ref,
            names=True,
            shows=f"`action-platform app list` on {remote.server}",
        )
    except RemoteError as e:
        raise ActionPlatformError(
            f"{remote.server} cannot list its apps ({e}): nothing ran on this machine"
        ) from e

    match = next((a for a in apps if a.id == found.registry_id), None)

    if match is None:
        raise ActionPlatformError(
            f"no app {ref!r} on {remote.server}: pass its id or name as the platform lists it"
        )

    return Link(remote, match, match.branch or "")


def required(root: Path, app: str | None = None) -> Link:
    """The app named by `app` when given, else the one the checkout at `root` is linked to; refused when it is linked to none, since the platform keeps the configuration."""
    link = app_link(app) if app else linked(root)

    if link is None:
        raise ActionPlatformError(
            f"{root} is no app on a platform, which keeps the configuration of every app: "
            "log in (`action-platform login <server>`) and add this repository as an app "
            "(the web app, or the apps_add tool), or pass the app's id or name"
        )

    return link
