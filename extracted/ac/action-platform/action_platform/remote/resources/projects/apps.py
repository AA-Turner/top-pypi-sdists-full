"""The apps of an organization: list, add, remove, sync, read, generate."""

from __future__ import annotations

from action_platform.core.exception import ActionPlatformError
from action_platform.remote.resources.base import (
    INIT_SECONDS,
    JOB_WAIT_SECONDS,
    _as,
)
from action_platform.remote.resources.platform.jobs import JobsAPI
from action_platform.remote.schemas import (
    AppAdded,
    AppDetail,
    AppEntry,
    AppIntegration,
    AppRemoval,
    AppRow,
    AppsMoved,
    Initialized,
    JobQueued,
    ProjectRemoval,
    Removed,
)


class AppsAPI(JobsAPI):
    def apps(self, organization: str | None = None) -> list[AppRow]:
        return _as(
            list[AppRow],
            self._call("GET", "projects/-/apps", None, organization=organization),
        )

    def knows_repository(self, repository: str) -> bool:
        """Whether `repository` (owner/name) is an app in any organization the login's user belongs to, even one the token does not reach. Since 0.67.0; an older platform answers 404."""
        answer = self._call("GET", "repositories/known", None, repository=repository)
        known = answer.get("known") if isinstance(answer, dict) else None

        if not isinstance(known, bool):
            raise ActionPlatformError(f"unexpected answer: {answer!r}")

        return known

    def add_app(
        self,
        project: str,
        url: str,
        install: dict | None = None,
        organization: str | None = None,
    ) -> AppAdded:
        return _as(
            AppAdded,
            self._call(
                "POST",
                f"projects/{project}/apps",
                {"url": url, "install": install},
                organization,
            ),
        )

    def remove_app(
        self,
        project: str,
        app: str,
        repository: bool = False,
        organization: str | None = None,
    ) -> Removed:
        return _as(
            Removed,
            self._call(
                "DELETE",
                f"projects/{project}/apps/{app}",
                None,
                organization,
                repository="true" if repository else None,
            )
            or {},
        )

    def removal(
        self, project: str, app: str, organization: str | None = None
    ) -> AppRemoval:
        return _as(
            AppRemoval,
            self._call(
                "GET", f"projects/{project}/apps/{app}/removal", None, organization
            ),
        )

    def move_apps(
        self,
        apps: list[str],
        project: str,
        dry_run: bool = True,
        organization: str | None = None,
    ) -> AppsMoved:
        if len(apps) == 1:
            return _as(
                AppsMoved,
                self._call(
                    "POST",
                    f"apps/{apps[0]}/move",
                    {"project": project, "dry_run": dry_run},
                    organization,
                ),
            )

        return _as(
            AppsMoved,
            self._call(
                "POST",
                "apps/move",
                {"apps": apps, "project": project, "dry_run": dry_run},
                organization,
            ),
        )

    def delete_project(
        self,
        project: str,
        repositories: bool = False,
        organization: str | None = None,
        cloud: bool = False,
        wait: float = JOB_WAIT_SECONDS,
    ) -> Removed | JobQueued:
        """With `cloud` the platform tears every app's deploy stacks down on its worker first, and `repositories` are deleted there too: the job is followed until it ends or `wait` seconds pass."""
        answer = _as(
            Removed,
            self._call(
                "DELETE",
                f"projects/{project}",
                None,
                organization,
                repositories="true" if repositories else None,
                cloud="true" if cloud else None,
            )
            or {},
        )
        job = (answer.model_extra or {}).get("job")

        if not job:
            return answer

        return self._followed(
            JobQueued(job=job, poll=f"/api/v1/jobs/{job}", status="queued"),
            Removed,
            wait,
        )

    def project_removal(
        self, project: str, organization: str | None = None
    ) -> ProjectRemoval:
        return _as(
            ProjectRemoval,
            self._call("GET", f"projects/{project}/removal", None, organization),
        )

    def sync_app(
        self, id: str, wait: float = JOB_WAIT_SECONDS, reset: bool = False
    ) -> AppEntry | JobQueued:
        """The sync runs as a job on the platform's worker, followed until it ends or `wait` seconds pass; `reset` drops the pending edits of the clone; the configuration the platform keeps stays."""
        body = {"reset": True} if reset else {}

        return self._followed(
            self._queue(f"projects/-/apps/{id}/sync", body), AppEntry, wait
        )

    def app(self, id: str) -> AppDetail:
        return _as(AppDetail, self._call("GET", f"projects/-/apps/{id}"))

    def integration(
        self, project: str, app: str, organization: str | None = None
    ) -> AppIntegration:
        """Every piece the platform's rules require of an app and whether it is there. Since 0.110.0; an older platform answers 404."""
        return _as(
            AppIntegration,
            self._call(
                "GET",
                f"projects/{project}/apps/{app}/integration",
                None,
                organization,
            ),
        )

    def app_context_prompt(
        self, project: str, app: str, organization: str | None = None
    ) -> str:
        body = self._call(
            "GET", f"projects/{project}/apps/{app}/context-prompt", None, organization
        )

        return str((body or {}).get("markdown", ""))

    def init(
        self,
        project: str,
        body: dict,
        organization: str | None = None,
        wait: float = JOB_WAIT_SECONDS,
    ) -> Initialized | JobQueued:
        """The app is created as a job on the platform's worker, followed until it ends or `wait` seconds pass. An older platform creates it within the call and answers the app."""
        answer = self._call(
            "POST",
            f"projects/{project}/apps/init",
            body,
            organization,
            timeout=INIT_SECONDS,
            background="true",
        )

        if isinstance(answer, dict) and answer.get("job"):
            return self._followed(_as(JobQueued, answer), Initialized, wait)

        return _as(Initialized, answer)
