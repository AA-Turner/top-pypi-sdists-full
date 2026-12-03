import pydantic_core
from blokhus_common.models import (
    CreateProjectRequest,
    Project,
    ProjectBinding,
    ProjectBindingListResponse,
    ProjectListResponse,
    ProjectRole,
    PutProjectBindingRequest,
    UpdateProjectRequest,
)

from . import _core, models


async def create_project(
    name: str, *, config: models.ClientConfig | None = None
) -> Project:
    """Create a project in your organization; you become its `owner`. A name the
    organization already uses raises a 409 `SandboxSDKError`.

    Projects are available after the control-plane switch; until then the API
    answers 501.
    """
    body = pydantic_core.to_json(CreateProjectRequest(name=name))
    payload = await _core.client(config).create_project(body, _core.headers())
    return Project.model_validate_json(payload)


async def get_project(
    project_id: str, *, config: models.ClientConfig | None = None
) -> Project:
    payload = await _core.client(config).get_project(project_id, _core.headers())
    return Project.model_validate_json(payload)


async def list_projects(
    *, all_projects: bool = False, config: models.ClientConfig | None = None
) -> list[Project]:
    """List the projects where you have a binding; admins list every project
    with `all_projects`."""
    payload = await _core.client(config).list_projects(all_projects, _core.headers())
    return ProjectListResponse.model_validate_json(payload).projects


async def update_project(
    project_id: str, *, name: str, config: models.ClientConfig | None = None
) -> Project:
    """Rename a project; needs `owner`."""
    body = pydantic_core.to_json(UpdateProjectRequest(name=name))
    payload = await _core.client(config).update_project(
        project_id, body, _core.headers()
    )
    return Project.model_validate_json(payload)


async def delete_project(
    project_id: str, *, config: models.ClientConfig | None = None
) -> None:
    """Delete a project; needs `owner`. A project that still holds sandboxes or
    checkpoints raises a 409 `SandboxSDKError`."""
    await _core.client(config).delete_project(project_id, _core.headers())


async def list_project_bindings(
    project_id: str, *, config: models.ClientConfig | None = None
) -> list[ProjectBinding]:
    payload = await _core.client(config).list_project_bindings(
        project_id, _core.headers()
    )
    return ProjectBindingListResponse.model_validate_json(payload).bindings


async def set_project_binding(
    project_id: str,
    member: str,
    role: ProjectRole,
    *,
    config: models.ClientConfig | None = None,
) -> ProjectBinding:
    """Give `member` a role on a project, replacing its previous one; needs
    `owner`. `member` is a subject, `group:<name>` for a group, or `*`
    for every human user of the project's organization."""
    body = pydantic_core.to_json(PutProjectBindingRequest(member=member, role=role))
    payload = await _core.client(config).set_project_binding(
        project_id, body, _core.headers()
    )
    return ProjectBinding.model_validate_json(payload)


async def delete_project_binding(
    project_id: str, member: str, *, config: models.ClientConfig | None = None
) -> None:
    """Remove a member's binding; needs `owner`. Removing the last owner raises a
    409 `SandboxSDKError`."""
    await _core.client(config).delete_project_binding(
        project_id, member, _core.headers()
    )
