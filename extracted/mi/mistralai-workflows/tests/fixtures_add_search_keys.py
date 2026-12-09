"""Workflow and activity definitions for runtime search key ingestion tests.

Kept separate from the test module to avoid sandbox import issues.
"""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel

from mistralai.workflows import activity, workflow
from mistralai.workflows.core._registration.search_key_ingestion import ingest_search_keys_strict
from mistralai.workflows.core.config.config import MAX_SEARCH_KEYS


@activity()
async def tag_from_activity() -> str:
    await workflow.add_search_keys({"activity.key": "from-activity"})
    return "ok"


# Two attempts: the second shows a strict failure the activity's retries may still recover.
@activity(retry_policy_max_attempts=2)
async def strict_tag_from_activity() -> str:
    await ingest_search_keys_strict({"activity.key": "from-activity"})
    return "ok"


@workflow.define(name="test-add-search-keys-from-workflow")
class AddSearchKeysWorkflow:
    @workflow.entrypoint
    async def run(self) -> str:
        await workflow.add_search_keys({"customer.tier": "gold"})
        return "ok"


@workflow.define(name="test-add-search-keys-from-activity")
class AddSearchKeysFromActivityWorkflow:
    @workflow.entrypoint
    async def run(self) -> str:
        return await tag_from_activity()


@workflow.define(name="test-add-search-keys-invalid-from-workflow")
class AddInvalidSearchKeysWorkflow:
    @workflow.entrypoint
    async def run(self) -> str:
        await workflow.add_search_keys({"bad:key": "v"})
        return "ok"


@workflow.define(name="test-add-none-search-keys-from-workflow")
class AddNoneSearchKeysWorkflow:
    @workflow.entrypoint
    async def run(self) -> str:
        await workflow.add_search_keys({"unset.key": None, "set.key": "v"})
        return "ok"


@workflow.define(name="test-add-all-none-search-keys-from-workflow")
class AddAllNoneSearchKeysWorkflow:
    @workflow.entrypoint
    async def run(self) -> str:
        await workflow.add_search_keys({"unset.key": None})
        return "ok"


@workflow.define(name="test-add-all-none-search-keys-from-workflow")
class LegacyAddAllNoneSearchKeysWorkflow:
    """Records a pre-WFL-2404 history: all-None add_search_keys never dispatched."""

    @workflow.entrypoint
    async def run(self) -> str:
        return "ok"


@workflow.define(name="test-add-search-keys-strict-from-workflow")
class StrictAddSearchKeysWorkflow:
    @workflow.entrypoint
    async def run(self) -> str:
        await ingest_search_keys_strict({"customer.tier": "gold"})
        return "ok"


@workflow.define(name="test-add-search-keys-strict-from-activity")
class StrictAddSearchKeysFromActivityWorkflow:
    @workflow.entrypoint
    async def run(self) -> str:
        return await strict_tag_from_activity()


class Conversation(BaseModel):
    conversation_id: str
    customer: str


def conversation_key(conversation: Any) -> dict[str, Any]:
    return {"conversation": conversation.conversation_id}


def failing_key(conversation: Conversation) -> dict[str, Any]:
    raise ValueError("no conversation")


def invalid_key(conversation: Conversation) -> dict[str, Any]:
    return {"bad:key": conversation.conversation_id}


def customer_key(conversation: Conversation) -> dict[str, Any]:
    return {"customer": conversation.customer}


def root_conversation_key(conversation: Any) -> dict[str, Any]:
    return conversation_key(conversation.root)


def _numbered_keys(count: int) -> dict[str, Any]:
    return {f"key{i}": "v" for i in range(count)}


def below_max_keys(conversation: Conversation) -> dict[str, Any]:
    return _numbered_keys(MAX_SEARCH_KEYS - 1)


def max_keys(conversation: Conversation) -> dict[str, Any]:
    return _numbered_keys(MAX_SEARCH_KEYS)


class _TagsThenReturns:
    @workflow.entrypoint
    async def run(self, conversation: Conversation) -> str:
        await workflow.add_search_keys({"body": "ran"})
        return conversation.conversation_id


@workflow.define(name="test-search-key-builder", search_keys=["customer", conversation_key])
class ConversationKeyWorkflow(_TagsThenReturns):
    pass


@workflow.define(name="test-search-key-builder-raises", search_keys=[failing_key])
class FailingBuilderWorkflow(_TagsThenReturns):
    pass


@workflow.define(name="test-search-key-builder-invalid-key", search_keys=[invalid_key])
class InvalidKeyBuilderWorkflow(_TagsThenReturns):
    pass


@workflow.define(name="test-search-key-builders-collide", search_keys=[conversation_key, conversation_key])
class CollidingBuildersWorkflow(_TagsThenReturns):
    pass


@workflow.define(name="test-search-key-builder-shadows-path", search_keys=["customer", customer_key])
class BuilderShadowsDotPathWorkflow(_TagsThenReturns):
    pass


@workflow.define(name="test-search-key-builder-at-cap-with-path", search_keys=["customer", below_max_keys])
class AtCapWithPathBuilderWorkflow(_TagsThenReturns):
    pass


@workflow.define(name="test-search-key-builder-over-cap-with-path", search_keys=["customer", max_keys])
class OverCapWithPathBuilderWorkflow(_TagsThenReturns):
    pass


@workflow.define(name="test-search-key-builder-scalar-param", search_keys=[conversation_key])
class ScalarParamBuilderWorkflow:
    @workflow.entrypoint
    async def run(self, conversation_id: str) -> str:
        return conversation_id


@workflow.define(name="test-search-key-builder-multi-param", search_keys=[conversation_key])
class MultiParamBuilderWorkflow:
    @workflow.entrypoint
    async def run(self, conversation_id: str, customer: str) -> str:
        return conversation_id


class Thread(BaseModel):
    thread_id: str


@workflow.define(name="test-search-key-builder-union-param", search_keys=[root_conversation_key])
class UnionParamBuilderWorkflow:
    @workflow.entrypoint
    async def run(self, item: Conversation | Thread) -> str:
        return "ok"
