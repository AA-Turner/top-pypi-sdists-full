"""Where an MLflow run lands: each MLflow experiment in a Probe project of the same name (W&B's import rule), each
nested run's children in an experiment named after their parent run (an MLflow sweep or tuning job). Public: the live
bridge runs in the customer's job, which has only the public `probe-research`."""

from __future__ import annotations

import hashlib
from typing import TYPE_CHECKING

if TYPE_CHECKING:  # pragma: no cover - typing only
    from probe.sdk.client.client import Client

#: The Probe project for runs whose experiment has no name or id.
FALLBACK_PROJECT = "mlflow-runs"


class PlacementError(RuntimeError):
    """A run's Probe project cannot be used (another workspace made it meanwhile): the copy stops, a resume retries."""


class MlflowPlacement:
    """Projects per MLflow experiment and experiments per parent run in one workspace, made once each and remembered."""

    def __init__(self, client: "Client", workspace_id: str) -> None:
        self.client, self.workspace_id = client, workspace_id
        #: MLflow experiment name -> its Probe project slug.
        self.projects: dict[str, str] = {}
        #: (project slug, parent MLflow run id) -> the experiment's id.
        self.experiments: dict[tuple[str, str], str] = {}

    def get_mlflow_project(self, experiment_name: str | None, experiment_id: str) -> str:
        fallback = f"mlflow-experiment-{experiment_id}" if experiment_id else FALLBACK_PROJECT
        return self.get_project(experiment_name or fallback)

    def get_project(self, name: str) -> str:
        """The slug of the project named after an MLflow experiment, made explicitly when missing (`probe.init` refuses
        a slug that is a near miss of another). A slug another workspace holds gets a suffix of its own."""
        from probe import errors
        from probe.sdk import agent_session
        from probe.sdk.missing_text import NamedKind, TextField, say_missing_text
        from probe.sdk.client.ids import to_kebab_slug

        if name in self.projects:
            return self.projects[name]
        slug = to_kebab_slug(name) or FALLBACK_PROJECT
        found = self.client.resolve_project(slug)
        if found is not None and str(found.get("workspace_id")) != self.workspace_id:
            slug = f"{slug[:90]}-{hashlib.sha256(f'{self.workspace_id}:{name}'.encode()).hexdigest()[:8]}"
            found = self.client.resolve_project(slug)
        if found is None:
            try:
                made = self.client.create_project(slug, name, kind="general", workspace_id=self.workspace_id,
                                                  authored_by=agent_session.AUTHORSHIP_AGENT)
                say_missing_text(NamedKind.PROJECT, made, only=TextField.GROUP)
            except errors.ConflictError:  # made since the read: file into it only if it is in this workspace
                found = self.client.resolve_project(slug)
                if found is None or str(found.get("workspace_id")) != self.workspace_id:
                    raise PlacementError(f"The Probe project {slug} was just made elsewhere: resume.") from None
        self.projects[name] = slug
        return slug

    def get_parent_experiment(self, project: str, parent_run_id: str, parent_name: str | None) -> str:
        key = (project, parent_run_id)
        if key not in self.experiments:
            project_id = str(self.client.resolve_project(project)["id"])
            found = ensure_parent_experiment(self.client, project_id, parent_run_id, parent_name)
            self.experiments[key] = str(found["id"])
        return self.experiments[key]


def get_parent_experiment_slug(parent_run_id: str, parent_name: str | None) -> str:
    """`mlflow-<parent name>-<8 of its run id>`: an experiment slug is unique across the whole team (an experiment is
    a project), and two tuning jobs are often both called `hpo-sweep`; an MLflow run id is unique."""
    from probe.sdk.client.ids import to_kebab_slug

    label = (to_kebab_slug(parent_name or "") or "parent")[:40]
    return f"mlflow-{label}-{parent_run_id[:8].lower()}"


def ensure_parent_experiment(client: "Client", project_id: str, parent_run_id: str,
                             parent_name: str | None) -> dict:
    """The experiment holding one parent run's children, made when missing. Made explicitly: generated run names
    read as typos of each other, which `ensure_experiment` refuses."""
    from probe import errors

    slug = get_parent_experiment_slug(parent_run_id, parent_name)
    found = client.resolve_experiment(slug, project_id=project_id)
    if found is None:
        label = parent_name or parent_run_id[:12]
        try:
            found = client.create_experiment(slug, f"MLflow parent run {label}", project_id=project_id,
                                             question=f"What did MLflow parent run {label} find?")
        except errors.ConflictError:  # made since the read
            found = client.resolve_experiment(slug, project_id=project_id, strict=True)
    return found
