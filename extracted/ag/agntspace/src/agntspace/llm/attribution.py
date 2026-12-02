"""Per-call model target attribution shared by native and runtime paths.

The context is intentionally identifiers-only: no prompts, excerpts, tokens,
credentials or provider payloads.  Callers may bind it around an inference
attempt; existing callers that do nothing retain empty legacy fields.
"""

from __future__ import annotations

import contextvars
import uuid
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass


def _clean(value: str, limit: int = 240) -> str:
    return str(value or "").strip()[:limit]


@dataclass(frozen=True)
class InferenceAttribution:
    requested_target_id: str = ""
    requested_model: str = ""
    actual_target_id: str = ""
    actual_model: str = ""
    billing_mode: str = "unknown"
    execution_location: str = "unknown"
    runtime_id: str = ""
    account_ref: str = ""
    call_id: str = ""
    parent_call_id: str = ""
    attempt_id: str = ""
    call_kind: str = "inference"

    def normalized(self) -> InferenceAttribution:
        billing = _clean(self.billing_mode, 40).lower()
        if billing not in {"api", "subscription", "free", "unknown"}:
            billing = "unknown"
        location = _clean(self.execution_location, 40).lower()
        if location not in {"cloud", "this_machine", "remote_node", "unknown"}:
            location = "unknown"
        return InferenceAttribution(
            requested_target_id=_clean(self.requested_target_id),
            requested_model=_clean(self.requested_model),
            actual_target_id=_clean(self.actual_target_id),
            actual_model=_clean(self.actual_model),
            billing_mode=billing,
            execution_location=location,
            runtime_id=_clean(self.runtime_id),
            account_ref=_clean(self.account_ref),
            call_id=_clean(self.call_id),
            parent_call_id=_clean(self.parent_call_id),
            attempt_id=_clean(self.attempt_id),
            call_kind=_clean(self.call_kind, 80) or "inference",
        )


_attribution_var: contextvars.ContextVar[InferenceAttribution | None] = contextvars.ContextVar(
    "inference_attribution", default=None
)
_requested_target_var: contextvars.ContextVar[str] = contextvars.ContextVar(
    "requested_model_target", default=""
)
_selected_target_var: contextvars.ContextVar[str] = contextvars.ContextVar(
    "selected_model_target", default=""
)


def current_inference_attribution() -> InferenceAttribution | None:
    return _attribution_var.get()


def current_inference_attribution_details() -> dict[str, str]:
    """Return the safe, identifier-only audit projection for the active call."""
    attribution = current_inference_attribution()
    if attribution is None:
        return {}
    normalized = attribution.normalized()
    return {
        "requested_target_id": normalized.requested_target_id,
        "requested_model": normalized.requested_model,
        "actual_target_id": normalized.actual_target_id,
        "actual_model": normalized.actual_model,
        "billing_mode": normalized.billing_mode,
        "execution_location": normalized.execution_location,
        "runtime_id": normalized.runtime_id,
        "account_ref": normalized.account_ref,
        "call_id": normalized.call_id,
        "parent_call_id": normalized.parent_call_id,
        "attempt_id": normalized.attempt_id,
        "call_kind": normalized.call_kind,
    }


def set_requested_target(target_id: str) -> None:
    """Bind the user's target pin to the current async turn (empty clears)."""
    _requested_target_var.set(str(target_id or "").strip())


def current_requested_target() -> str:
    return _requested_target_var.get()


def set_selected_target(target_id: str) -> None:
    """Bind the admitted execution target without rewriting user intent."""
    _selected_target_var.set(str(target_id or "").strip())


def current_selected_target() -> str:
    return _selected_target_var.get()


def native_inference_attribution(
    *,
    requested_target_id: str,
    requested_model: str,
    actual_model: str,
    local_endpoint: bool,
    billing_mode: str = "",
    call_kind: str = "inference",
) -> InferenceAttribution:
    """Create identifier-only attribution for one native provider attempt."""
    model = actual_model or requested_model
    provider = model.split("/", 1)[0] if "/" in model else "unknown"
    if billing_mode == "subscription" or requested_target_id.startswith("subscription:"):
        target_id = requested_target_id or f"subscription:{provider}:{model}"
        billing = "subscription"
        location = "cloud"
    elif local_endpoint:
        target_id = f"local:owner:{provider}:{model}"
        billing = "free"
        location = "this_machine"
    else:
        target_id = f"api:{provider}:{model}"
        billing = "api"
        location = "cloud"
    call_id = uuid.uuid4().hex
    parent = current_inference_attribution()
    parent_call_id = parent.call_id if parent is not None else ""
    if not parent_call_id:
        try:
            from agntspace.activity.decisions import current_correlation_id

            parent_call_id = current_correlation_id() or ""
        except Exception:
            parent_call_id = ""
    return InferenceAttribution(
        requested_target_id=requested_target_id or target_id,
        requested_model=requested_model,
        actual_target_id=target_id,
        actual_model=model,
        billing_mode=billing,
        execution_location=location,
        call_id=call_id,
        parent_call_id=parent_call_id,
        attempt_id=call_id,
        call_kind=call_kind,
    ).normalized()


@contextmanager
def inference_attribution_scope(
    attribution: InferenceAttribution,
) -> Iterator[InferenceAttribution]:
    normalized = attribution.normalized()
    token = _attribution_var.set(normalized)
    try:
        yield normalized
    finally:
        _attribution_var.reset(token)
