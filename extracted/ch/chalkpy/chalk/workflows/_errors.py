from __future__ import annotations


class WorkflowAlreadyStartedError(RuntimeError):
    """Raised when a workflow is started with the id of a workflow that is still running.

    A workflow id names one running workflow at a time, so a caller that chooses its own ids
    (an order id, say) can start each one at most once while it runs. The id is free again once
    that run completes, fails or is cancelled.
    """

    def __init__(self, workflow_id: str):
        super().__init__(
            f"Cannot start workflow {workflow_id!r}: a workflow with that id is still running. "
            + "Wait for it to finish, or start the new run with a different workflow_id."
        )
        self.workflow_id = workflow_id
