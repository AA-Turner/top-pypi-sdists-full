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


# --- 1. CLIENT INTERCEPTOR ---
class ClientHeaderInterceptor(client.Interceptor):
    def __init__(self, converter=default().payload_converter):
        super().__init__()
        self.converter = converter

    @staticmethod
    def intercept_client(next: client.OutboundInterceptor) -> client.OutboundInterceptor:
        return _ClientOutboundInterceptor(next, default().payload_converter)

class _ClientOutboundInterceptor(client.OutboundInterceptor):
    def __init__(self, next: client.OutboundInterceptor, converter):
        super().__init__(next)
        self.converter = converter

    async def start_workflow(self, input: client.StartWorkflowInput) -> client.WorkflowHandle:
        tenant_id = input.rpc_metadata.get("x-tenant-id")
        if tenant_id:
            input.headers[HEADER_KEY] = self.converter.to_payload(tenant_id)
        return await super().start_workflow(input)
