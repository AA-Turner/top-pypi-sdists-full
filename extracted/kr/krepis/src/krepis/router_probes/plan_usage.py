"""Can the router tell whether new work may start on each subscription plan?"""
from __future__ import annotations

import logging
import sys
import time
from collections.abc import Sequence
from datetime import datetime, timezone
from pathlib import Path
from typing import cast

import requests

from krepis.router_host.settings import PLANS, PLAN_USAGE_HEADER
from krepis.safe_arguments import ArgumentParser
from krepis.safe_errors import start_logging
from krepis.strict_config import json_document

from ._common import Account, HostIO, Notice, Unmeasured, cause, live_io, log_step, run_stamp
from .funded_depth import CONFIRM_AFTER_S, offered_ids
from .settings import RouterProbeSettings

logger = logging.getLogger("krepis.router_probes.plan_usage")

CHECK_ID = "router-plan-usage"
LABEL = "Router plan usage"
CADENCE_MINUTES = 60
NOTICE = Notice(impact="no new work starts on those plans while their use is unknown",
                action="read plan_usage in the router's journal and repair the limits file or the plan's meter and its record")


def _known_plans(settings: RouterProbeSettings, key: str) -> set[str]:
    # Unlike request_with_retry, this asks the edge once, without even following a redirect.
    with requests.Session() as session:
        session.trust_env = False  # use the configured edge and credential, not a proxy or .netrc
        response = session.get(f"{settings.router_url}/v1/models", headers={"Authorization": f"Bearer {key}"},
                               timeout=30, allow_redirects=False)
    if response.status_code != 200:
        raise Unmeasured(f"the router's offer list answered HTTP {response.status_code}")
    _ = offered_ids(json_document(response.content.decode()))
    document = json_document(response.headers[PLAN_USAGE_HEADER])
    plans = cast("dict[str, object]", document) if isinstance(document, dict) else {}
    known: set[str] = set()
    for plan in PLANS:
        entry = plans.get(plan)
        if isinstance(entry, dict) and isinstance(cast("dict[str, object]", entry).get("open"), bool):
            known.add(plan)
    return known


def run(settings: RouterProbeSettings, io: HostIO, *, dry_run: bool) -> int:
    run_id = f"{settings.exec_context}/{run_stamp(datetime.now(timezone.utc))}"
    account = Account(logger, run_id, PLANS)

    def read() -> tuple[set[str], str]:
        try:
            return _known_plans(settings, io.get_secret(settings.router_credential_secret)), ""
        except Exception as exc:  # noqa: BLE001 - a failed read gives no verdict for any plan
            return set(), cause(exc)

    known, reason = read()
    if reason or len(known) != len(PLANS):
        log_step(logger, "confirm", run_id=run_id, outcome="waiting", seconds=CONFIRM_AFTER_S)
        time.sleep(CONFIRM_AFTER_S)
        known, reason = read()
    for plan in PLANS:
        if reason:
            account.unmeasured(plan, reason)
        elif plan in known:
            account.ok(plan)
        else:
            account.find(plan, "use is unknown", failing=True, condition=plan)
    return account.finish(None if dry_run else io, check_id=CHECK_ID, label=LABEL,
                          cadence_minutes=CADENCE_MINUTES, notice=NOTICE)


def main(argv: Sequence[str] | None = None) -> int:
    parser = ArgumentParser(description="Router plan-usage probe.")
    _ = parser.add_argument("--config", type=Path, required=True)
    _ = parser.add_argument("--dry-run", action="store_true", help="read the model list, but do not publish or alert")
    args = parser.parse_args(argv)
    start_logging("krepis.router_probes")
    try:
        settings = RouterProbeSettings.load(cast(Path, args.config))
        host = live_io(settings, "router_plan_usage")
    except Exception as exc:  # noqa: BLE001 - cannot make a measurement without the settings or host adapter
        account = Account(logger, "", PLANS)
        reason = cause(exc)
        for plan in PLANS:
            account.unmeasured(plan, reason)
        return account.finish()
    return run(settings, host, dry_run=bool(args.dry_run))


if __name__ == "__main__":
    sys.exit(main())
