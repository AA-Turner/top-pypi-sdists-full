"""Guardrails for the Union LLM gateway.

Requires the `guardrails` extra: `pip install 'flyteplugins-union[guardrails]'`.
"""

try:
    import fastapi  # noqa: F401
except ModuleNotFoundError as e:
    raise ModuleNotFoundError(
        "flyteplugins.union.guardrails needs fastapi. Install it with: pip install 'flyteplugins-union[guardrails]'"
    ) from e

from flyteplugins.union.guardrails._app_environment import GuardrailAppEnvironment
from flyteplugins.union.guardrails._protocol import GuardrailRequest, Verdict
from flyteplugins.union.guardrails._router import guardrail_router

__all__ = ["GuardrailAppEnvironment", "GuardrailRequest", "Verdict", "guardrail_router"]
