from __future__ import annotations

import inspect
from typing import Awaitable, Callable, Union

from fastapi import APIRouter

from flyteplugins.union.guardrails._protocol import GuardrailRequest, Verdict

GuardrailCheck = Callable[[GuardrailRequest], Union[Verdict, Awaitable[Verdict]]]


async def _run(check: GuardrailCheck | None, request: GuardrailRequest) -> Verdict:
    if check is None:
        return Verdict.allow()
    verdict = check(request)
    if inspect.isawaitable(verdict):
        verdict = await verdict
    if not isinstance(verdict, Verdict):
        raise TypeError(f"guardrail check must return a Verdict, got {type(verdict).__name__}")
    if request.stage == "post" and verdict.decision == "cache_hit":
        # The gateway treats this as a malformed verdict, so surface the bug here instead.
        raise ValueError("Verdict.cached() is only valid on the pre stage")
    return verdict


def guardrail_router(pre: GuardrailCheck | None = None, post: GuardrailCheck | None = None) -> APIRouter:
    """Build the FastAPI routes the LLM gateway calls.

    Mount the result on an existing FastAPI app with `app.include_router(guardrail_router(...))`.
    `GuardrailAppEnvironment` does this for you. A stage with no check answers `pass`.

    Args:
        pre: Called with each request before the model. May return `allow`, `block` or `cached`.
        post: Called with each answer after the model. May return `allow` or `block`.
    """
    router = APIRouter(prefix="/guardrail", tags=["guardrail"])

    @router.post("/pre", response_model=Verdict, response_model_exclude_none=True)
    async def pre_stage(request: GuardrailRequest) -> Verdict:
        return await _run(pre, request)

    @router.post("/post", response_model=Verdict, response_model_exclude_none=True)
    async def post_stage(request: GuardrailRequest) -> Verdict:
        return await _run(post, request)

    @router.get("/health")
    async def health() -> dict[str, str]:
        return {"status": "ok"}

    return router
