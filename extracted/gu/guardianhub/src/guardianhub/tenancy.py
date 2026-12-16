"""The tenant of the running code, read the same way everywhere.

    current_tenant(request_tenant, ...)  ->  the first of:
      1. the values given, in order (the mission request's tenant, a header, a payload field)
      2. OTel baggage `tenant_id` (set by SovereignBaseClient callers and HTTP entry points)
      3. the Temporal header, X_TENANT_ID (set by WorkerHeaderInterceptor; a mission workflow sets it for its run)
      4. the Temporal namespace of this activity or workflow (one per tenant; `default` is none)
    or None. There is no default tenant: each cluster has its own tenants (testing3 on home, poc/demo/ops on
    aws-prod), so a guessed one files work under a tenant that may not exist there (15 Dec, aws-prod).

    require_tenant(...) is the same, raising TenantUnknown instead of returning None.
"""
from __future__ import annotations

from typing import Any, Optional


class TenantUnknown(LookupError):
    """No tenant was given and none could be read from baggage, the Temporal header or the namespace."""


def _text(value: Any) -> Optional[str]:
    text = str(value).strip() if value is not None else ""
    return text or None


def _baggage() -> Optional[str]:
    try:
        from opentelemetry import baggage
        return _text(baggage.get_baggage("tenant_id"))
    except Exception:
        return None


def _header() -> Optional[str]:
    try:
        from guardianhub.agents.workflows.temporal_interceptors import X_TENANT_ID  # needs temporalio
        return _text(X_TENANT_ID.get())
    except Exception:
        return None


def _namespace() -> Optional[str]:
    namespace = None
    try:
        from temporalio import activity
        namespace = activity.info().namespace
    except Exception:
        try:
            from temporalio import workflow
            namespace = workflow.info().namespace
        except Exception:
            namespace = None
    namespace = _text(namespace)
    return namespace if namespace and namespace != "default" else None


def current_tenant(*given: Any) -> Optional[str]:
    for value in given:
        if _text(value):
            return _text(value)
    for source in (_baggage, _header, _namespace):
        tenant = source()
        if tenant:
            return tenant
    return None


def require_tenant(*given: Any, what: str = "this call") -> str:
    tenant = current_tenant(*given)
    if not tenant:
        raise TenantUnknown(f"No tenant for {what}: none given, and none in baggage, the Temporal header or "
                            f"the namespace")
    return tenant
