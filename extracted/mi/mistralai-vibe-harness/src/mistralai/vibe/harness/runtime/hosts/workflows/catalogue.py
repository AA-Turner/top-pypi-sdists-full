"""Model catalogue activity for Workflow hosts.

`completion_catalogue()` is registered as the `harness_completion_catalogue` activity.
A Workflow cannot do network I/O, so the Session asks the provider's catalogue here
when it opens, restores, refreshes or switches model, and saves the snapshot in its
state. A restored Session keeps the saved facts and takes only the image limit from
the new answer. The lookup never fails: a slow or broken catalogue returns an empty
snapshot and a warning.
"""

from datetime import timedelta

import mistralai.workflows as workflows
from pydantic import Field

from ...completion.config import CompletionConfig
from ...completion.profile import CompletionWarning, WarningCode
from ...completion.route_catalogue import lookup_completion_catalogue
from ...completion.state import CompletionCatalogueSnapshot
from ...model import RuntimeModel
from .completion_credentials import completion_credentials
from .local_first import LOCAL_ATTEMPT_TIMEOUT, run_locally_first

CATALOGUE_ACTIVITY_NAME = "harness_completion_catalogue"
LOCAL_CATALOGUE_ACTIVITY_NAME = "harness_completion_catalogue_locally"
# The lookup itself stops after a few seconds; this only bounds a stuck worker.
_CATALOGUE_TIMEOUT = timedelta(seconds=30)


class WorkflowCatalogueWarning(RuntimeModel):
    """One catalogue warning, carried back to the Workflow to show once."""

    code: WarningCode
    subject: str
    message: str

    def warning(self) -> CompletionWarning:
        """The profile warning this carries."""
        return CompletionWarning(self.code, self.subject, self.message)


class WorkflowCatalogueActivityRequest(RuntimeModel):
    """The completion route whose model the catalogue is asked about."""

    provider: CompletionConfig
    http_headers: dict[str, str] | None = None


class WorkflowCatalogueActivityResult(RuntimeModel):
    """The snapshot to save (`None` when the route has no catalogue) and its warnings."""

    snapshot: CompletionCatalogueSnapshot | None = None
    warnings: list[WorkflowCatalogueWarning] = Field(default_factory=list)


@workflows.activity(
    name=CATALOGUE_ACTIVITY_NAME,
    retry_policy_max_attempts=1,
    start_to_close_timeout=_CATALOGUE_TIMEOUT,
)
async def completion_catalogue(
    activity_request: WorkflowCatalogueActivityRequest,
) -> WorkflowCatalogueActivityResult:
    """Ask the route's catalogue once; a failure gives an empty snapshot and a warning."""

    credentials = completion_credentials(activity_request.provider, activity_request.http_headers)
    result = await lookup_completion_catalogue(
        activity_request.provider, http_headers=await credentials.request_headers() or None
    )
    return WorkflowCatalogueActivityResult(
        snapshot=result.snapshot,
        warnings=[
            WorkflowCatalogueWarning(
                code=warning.code, subject=warning.subject, message=warning.message
            )
            for warning in result.warnings
        ],
    )


@workflows.activity(
    name=LOCAL_CATALOGUE_ACTIVITY_NAME,
    retry_policy_max_attempts=1,
    start_to_close_timeout=LOCAL_ATTEMPT_TIMEOUT,
)
async def completion_catalogue_locally(
    activity_request: WorkflowCatalogueActivityRequest,
) -> WorkflowCatalogueActivityResult:
    """`completion_catalogue` in one short attempt, run as a local activity."""

    return await completion_catalogue(activity_request)


async def read_completion_catalogue(
    activity_request: WorkflowCatalogueActivityRequest,
) -> WorkflowCatalogueActivityResult:
    """`completion_catalogue`, first as a short local activity (`run_locally_first`).

    A host passes it as its catalogue lookup when its worker registers both activities:
    Temporal fails the Workflow task, not the attempt, on an unregistered local activity.
    """

    return await run_locally_first(
        completion_catalogue_locally, completion_catalogue, activity_request
    )


__all__ = [
    "CATALOGUE_ACTIVITY_NAME",
    "WorkflowCatalogueActivityRequest",
    "WorkflowCatalogueActivityResult",
    "WorkflowCatalogueWarning",
    "completion_catalogue",
    "read_completion_catalogue",
]
