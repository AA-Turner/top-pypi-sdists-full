"""Multi-account M365 mail import orchestrator.

Loops every connected Microsoft 365 account (the implicit ``default`` plus any
named accounts registered via the device flow) and runs a per-account
``M365MailImporter`` against it. The importer + Graph client are
account-agnostic — they take an oauth object exposing ``ensure_access_token()``
— so each account is driven through ``M365GraphOAuth.account_view(slug)`` with
no change to those classes.

One Azure app backs every account (``tenant=common`` → each account can be any
personal or work Microsoft account). Per-account idempotency state lives in
``m365-state-<slug>.json`` (the ``default`` account keeps the legacy
``m365-state.json`` so its dedup history carries over from single-account use).

Fail-soft per account: one account that errors (bad token, network) is recorded
in its result + the loop continues; ``run_all`` always returns a summary dict.
"""

from __future__ import annotations

import logging
from pathlib import Path
from typing import TYPE_CHECKING

from .m365_graph_client import M365GraphClient
from .m365_graph_oauth import DEFAULT_ACCOUNT_SLUG, M365GraphOAuth
from .m365_mail_importer import DEFAULT_CATEGORY, M365MailImporter
from .m365_mail_writer import DEFAULT_INBOX_PREFIX

if TYPE_CHECKING:  # pragma: no cover
    from agntspace.activity.decisions import DecisionLogger
    from agntspace.activity.logger import ActivityLogger

log = logging.getLogger(__name__)


def state_filename_for(slug: str) -> str:
    """Per-account state filename. The ``default`` account keeps the legacy
    single-account filename so its dedup history carries over."""
    if not slug or slug == DEFAULT_ACCOUNT_SLUG:
        return "m365-state.json"
    return f"m365-state-{slug}.json"


async def import_all_accounts(
    oauth: M365GraphOAuth,
    *,
    writer,
    state_dir: Path,
    category: str = DEFAULT_CATEGORY,
    inbox_prefix: str = DEFAULT_INBOX_PREFIX,
    activity_logger: ActivityLogger | None = None,
    decisions: DecisionLogger | None = None,
    slugs: list[str] | None = None,
) -> dict:
    """Import ``category``-tagged mail from every connected account (or the
    explicit ``slugs`` subset). Returns::

        {
          "category": str,
          "accounts": [{"slug": str, "summary": {...}} | {"slug","error"}],
          "totals": {"imported": int, "skipped": int, "errors": int},
          "account_count": int,
          "connected_count": int,
        }
    """
    state_dir = Path(state_dir)
    target = list(slugs) if slugs is not None else oauth.connected_account_slugs()
    results: list[dict] = []
    totals = {"imported": 0, "skipped": 0, "errors": 0}

    if not target:
        return {
            "category": category,
            "accounts": [],
            "totals": totals,
            "account_count": 0,
            "connected_count": 0,
            "note": "no connected accounts",
        }

    for slug in target:
        try:
            view = oauth.account_view(slug)
            if not view.is_connected():
                results.append({"slug": slug, "error": "not connected"})
                totals["errors"] += 1
                continue
            client = M365GraphClient(view)
            state_path = state_dir / state_filename_for(slug)
            importer = M365MailImporter(
                client=client,
                oauth=view,
                writer=writer,
                state_path=state_path,
                category=category,
                inbox_prefix=inbox_prefix,
                activity_logger=activity_logger,
                decisions=decisions,
            )
            summary = (await importer.run()).to_dict()
            results.append({"slug": slug, "summary": summary})
            totals["imported"] += int(summary.get("emails_imported", 0) or 0)
            totals["skipped"] += int(summary.get("emails_skipped", 0) or 0)
            totals["errors"] += int(summary.get("errors_count", 0) or 0)
        except Exception as exc:  # noqa: BLE001 — one bad account can't abort the rest
            log.warning("m365 multi-import: account %s failed: %s", slug, exc)
            results.append({"slug": slug, "error": str(exc)})
            totals["errors"] += 1

    return {
        "category": category,
        "accounts": results,
        "totals": totals,
        "account_count": len(results),
        "connected_count": sum(1 for r in results if "summary" in r),
    }
