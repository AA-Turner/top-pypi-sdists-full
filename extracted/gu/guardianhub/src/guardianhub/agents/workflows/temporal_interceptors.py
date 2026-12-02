import logging
import contextvars
from typing import Any
from temporalio import client, worker
from temporalio.converter import default
from temporalio.worker import WorkflowOutboundInterceptor, StartActivityInput, StartLocalActivityInput, \
    StartChildWorkflowInput
from temporalio.workflow import ActivityHandle, ChildWorkflowHandle

# Use standard logging, not workflow.logger
logger = logging.getLogger(__name__)

X_TENANT_ID: contextvars.ContextVar[str] = contextvars.ContextVar("x_tenant_id", default="")
HEADER_KEY = "x-tenant-id"
# The mission's user (its metadata user_id), set by the mission workflow and carried to activities like the tenant:
# managed prompts read the user's persona with it (guardianhub.agents.managed_prompts)
X_USER_ID: contextvars.ContextVar[str] = contextvars.ContextVar("x_user_id", default="")
USER_HEADER_KEY = "x-user-id"


def _add_identity(headers, converter) -> None:
    tenant_id, user_id = X_TENANT_ID.get(), X_USER_ID.get()
    if tenant_id:
        headers[HEADER_KEY] = converter.to_payload(tenant_id)
    if user_id:
        headers[USER_HEADER_KEY] = converter.to_payload(user_id)

# --- 2. WORKER INTERCEPTOR (THE ROUTER) ---
class WorkerHeaderInterceptor(worker.Interceptor):
    def __init__(self, converter=default().payload_converter):
        super().__init__()
        self.converter = converter

    @staticmethod
    def intercept_activity(next: worker.ActivityInboundInterceptor) -> worker.ActivityInboundInterceptor:
        return _ActivityInboundInterceptor(next, default().payload_converter)

    @staticmethod
    def intercept_workflow(next: worker.WorkflowInboundInterceptor) -> worker.WorkflowInboundInterceptor:
        return _WorkflowInboundInterceptor(next, default().payload_converter)

    @staticmethod
    def intercept_workflow_outbound(next: worker.WorkflowOutboundInterceptor) -> worker.WorkflowOutboundInterceptor:
        return _WorkflowOutboundInterceptor(next, default().payload_converter)


# --- 3. CORE SUB-INTERCEPTORS ---



class _WorkflowOutboundInterceptor(worker.WorkflowOutboundInterceptor):
    def __init__(self, next: worker.WorkflowOutboundInterceptor, converter):
        super().__init__(next)
        self.converter = converter

    def start_activity(self, input: StartActivityInput) -> ActivityHandle:
        _add_identity(input.headers, self.converter)
        return super().start_activity(input)

    def start_local_activity(self, input: StartLocalActivityInput) -> ActivityHandle:
        _add_identity(input.headers, self.converter)
        return super().start_local_activity(input)

    async def start_child_workflow(self, input: StartChildWorkflowInput) -> ChildWorkflowHandle:
        _add_identity(input.headers, self.converter)
        return await super().start_child_workflow(input)


class _WorkflowInboundInterceptor(worker.WorkflowInboundInterceptor):
    def __init__(self, next: worker.WorkflowInboundInterceptor, converter):
        super().__init__(next)
        self.converter = converter

    def init(self, outbound: worker.WorkflowOutboundInterceptor) -> worker.WorkflowOutboundInterceptor:
        return _WorkflowOutboundInterceptor(super().init(outbound), self.converter)

    async def execute_workflow(self, input: worker.ExecuteWorkflowInput) -> Any:
        if USER_HEADER_KEY in input.headers:   # a child workflow: the parent mission's user
            X_USER_ID.set(self.converter.from_payload(input.headers[USER_HEADER_KEY], str))
        if HEADER_KEY in input.headers:
            tenant_id = self.converter.from_payload(input.headers[HEADER_KEY], str)
            token = X_TENANT_ID.set(tenant_id)
            try:
                return await super().execute_workflow(input)
            finally:
                X_TENANT_ID.reset(token)
        return await super().execute_workflow(input)


class _ActivityInboundInterceptor(worker.ActivityInboundInterceptor):
    def __init__(self, next: worker.ActivityInboundInterceptor, converter):
        super().__init__(next)
        self.converter = converter

    async def execute_activity(self, input: worker.ExecuteActivityInput) -> Any:
        user_token = (X_USER_ID.set(self.converter.from_payload(input.headers[USER_HEADER_KEY], str))
                      if USER_HEADER_KEY in input.headers else None)
        try:
            return await self._execute_with_tenant(input)
        finally:
            if user_token is not None:
                X_USER_ID.reset(user_token)

    async def _execute_with_tenant(self, input: worker.ExecuteActivityInput) -> Any:
        if HEADER_KEY in input.headers:
            tenant_id = self.converter.from_payload(input.headers[HEADER_KEY], str)
            token = X_TENANT_ID.set(tenant_id)
            try:
                return await super().execute_activity(input)
            finally:
                X_TENANT_ID.reset(token)
        return await super().execute_activity(input)