"""One section of the management dashboard, shared by the CLI and the MCP tools."""

from __future__ import annotations

from action_platform.remote import schemas
from action_platform.remote.catalog import org_of, organization_for, project_of
from action_platform.remote.resources import (
    DeploymentsClient,
    IdentityClient,
    ProjectsClient,
)


class Client(DeploymentsClient, IdentityClient, ProjectsClient):
    """The clients these reads call: deployments, identity, projects."""


def read(
    remote: Client,
    section: str,
    period: int,
    project: str | None,
    page: int,
    per_page: int,
    organization: str | None,
) -> schemas.Insights:
    """One section of the dashboard for `period` days, of the organization or of one project."""
    if project is None:
        return remote.insights(
            section,
            period,
            None,
            page,
            per_page,
            organization_for(remote, organization),
        )

    row = project_of(remote, project, organization)

    return remote.insights(section, period, row.id, page, per_page, org_of(row))
