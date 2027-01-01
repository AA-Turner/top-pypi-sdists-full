"""A workflow that takes its event models from `mistralai.webhook_events`, not from the plugin.

It lives in its own module so that the worker imports it inside the workflow sandbox as a user's workflow module.
"""

from mistralai.webhook_events import github
from pydantic import BaseModel

import mistralai.workflows as workflows
from mistralai.workflows.plugins.triggers import Subscriber


class NoInput(BaseModel):
    pass


@workflows.workflow.define(name="test-subscriber-direct-import")
class DirectImportSubscriber(Subscriber, events=[github.PullRequestOpened]):
    @workflows.workflow.entrypoint
    async def run(self, _: NoInput) -> str:
        event = await self.next_event(timeout=60)
        return f"{type(event).__module__}.{type(event).__name__}, {isinstance(event, github.PullRequestOpened)}"
