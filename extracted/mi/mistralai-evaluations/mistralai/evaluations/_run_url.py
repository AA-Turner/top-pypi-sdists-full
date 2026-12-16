"""The AI Studio link of an evaluation run, built from the console host the client resolved."""

from __future__ import annotations

import json
import urllib.parse
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from mistralai.evaluations.api_models import EvaluationRunWithRefsResponse


def build_run_url(
    console_base: str | None,
    project_slug: str | None,
    evaluation_slug: str,
    run_id: str,
    organization_id: str | None = None,
    workspace_id: str | None = None,
) -> str | None:
    """The run's console page, or None without a console host (local stacks) or a project slug."""
    if console_base is None or project_slug is None:
        return None
    url = f"{console_base}/observability/projects/{project_slug}/evaluations/{evaluation_slug}/runs/{run_id}"
    # The console's shareContext gate requires BOTH ids (else it redirects home),
    # so only append it when both are known. Compact, camelCase JSON matches the
    # console's own JSON.stringify encoding.
    if organization_id and workspace_id:
        share_context = json.dumps(
            {"organizationId": organization_id, "workspaceId": workspace_id},
            separators=(",", ":"),
        )
        url += "?shareContext=" + urllib.parse.quote(share_context, safe="")
    return url


def build_run_url_from_refs(console_base: str | None, run: EvaluationRunWithRefsResponse) -> str | None:
    """The console page of a run whose response carries its evaluation and project.

    None when they are missing: a backend that predates them on this response, or an evaluation deleted
    meanwhile.
    """
    if run.project is None or run.evaluation is None:
        return None
    return build_run_url(
        console_base,
        run.project.slug,
        run.evaluation.slug,
        run.id,
        organization_id=run.organization_id,
        workspace_id=run.workspace_id,
    )
