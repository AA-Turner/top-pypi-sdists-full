from mistralai.workflows.core.activity import activity
from mistralai.workflows.core.workflow import workflow


@activity(name="workflow_runner_test_greet")
async def greet(name: str) -> str:
    return f"hello {name}"


@workflow.define(name="workflow_runner_test")
class GreetWorkflow:
    @workflow.entrypoint
    async def run(self, name: str) -> str:
        return await greet(name)
