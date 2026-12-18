"""`dreamscale terms accept TERMS`: accept, for your organization, the licence terms a model needs
before it runs (a session of it is refused with ``model_terms_required`` until then).

It shows the terms' title and links, then records the acceptance of their current version for
every member of your organization. The dashboard's checkbox on the model records the same.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from dreamscale.data_sharing_cmd import _call, _error


def _accepted_line(terms: dict[str, Any]) -> str:
    on = (terms.get("accepted_at") or "")[:10]
    by = f" by {terms['accepted_by']}" if terms.get("accepted_by") else ""
    since = f" on {on}" if on else ""
    return f"{terms['title']} (version {terms['version']}): accepted{since}{by}"


def _find(listed: list[dict[str, Any]], terms_id: str) -> dict[str, Any]:
    for terms in listed:
        if terms["id"] == terms_id:
            return terms
    named = ", ".join(terms["id"] for terms in listed) or "none"
    raise _error(
        "model_terms_not_needed",
        f"no model your organization can run needs the terms {terms_id}",
        f"the terms its models need: {named}",
        "run `dreamscale terms accept` with the id a refused session named",
    )


def run_accept(
    *,
    terms_id: str,
    client_factory: Callable[..., Any] | None = None,
    print_fn: Callable[[str], None] = print,
) -> dict[str, Any]:
    """Accept the current version of ``terms_id`` for your organization (shown first)."""
    status = _call(client_factory, "model_terms_status")
    terms = _find(status.get("terms") or [], terms_id)
    if terms.get("accepted"):
        print_fn(_accepted_line(terms))
        return status
    print_fn(f"{terms['title']} (version {terms['version']})")
    for link in terms.get("links") or []:
        print_fn(f"  {link['label']}: {link['url']}")
    status = _call(client_factory, "accept_model_terms", terms["id"], terms["version"])
    now = _find(status.get("terms") or [], terms_id)
    print_fn(f"✓ {_accepted_line(now)}, for your organization.")
    return status
