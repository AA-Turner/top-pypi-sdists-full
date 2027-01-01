# @scry.entry
# id: code.cli-spend~9304a964
# kind: code
# status: active
# weight: 0.7
# tags: ["scope:cli", "cli", "topic:spend-guard", "spend-guard",
#        "topic:paid-api", "paid-api", "reflect-spend"]
# summary: >
#   CLI handlers for the spend guard: `reflect spend check` (allow or
#   refuse one paid call; exit 0 and the call id when allowed, exit 3 and
#   the reason when refused), `reflect spend settle` (log what an allowed
#   call really cost) and `reflect spend status` (caps, what this wake
#   has spent, what is left; writes nothing). Thin wrappers over
#   agent/lib/spend_guard.py, for shell, TypeScript and any script that
#   cannot import it. Also: cmd_spend_check, cmd_spend_settle,
#   cmd_spend_status, reflect spend, spend guard from a shell script,
#   exit code 3 refused.
# rationale: >
#   Paid calls are made from TypeScript and shell scripts as well as
#   Python, and each of them has to pass the same guard and write to the
#   same log.
# applies: >
#   calling the spend guard from a shell or TypeScript script, changing
#   the output or exit codes of reflect spend
# seeded_questions:
#   - "How do I call the spend guard from a shell script?"
#   - "reflect spend check exit code"
#   - "reflect spend settle"
#   - "reflect spend status output"
# implements:
#   - "code.spend-guard~988c2931"
# @scry.entry.end
"""`reflect spend check`, `reflect spend settle` and `reflect spend status`."""
from __future__ import annotations

import json
import sys

EXIT_REFUSED = 3


def cmd_spend_check(*, provider: str, estimate: float, what: str,
                    directive: str | None = None, root: str | None = None,
                    as_json: bool = False) -> int:
    from agent.lib import spend_guard as sg
    try:
        grant = sg.authorize(provider, estimate, what=what,
                             directive=directive, root=root)
    except sg.SpendRefused as exc:
        if as_json:
            print(json.dumps({"allowed": False, "reason": exc.reason,
                              "message": exc.message, **exc.line},
                             sort_keys=True))
        print(str(exc), file=sys.stderr)
        return EXIT_REFUSED
    if as_json:
        print(json.dumps({
            "allowed": True, "call_id": grant.call_id,
            "provider": grant.provider, "unit": grant.unit,
            "estimate": grant.estimate, "cap": grant.cap,
            "cap_scope": grant.cap_scope, "cap_source": grant.cap_source,
            "spent_before": grant.spent_before,
            "balance_remaining": grant.balance_remaining}, sort_keys=True))
    else:
        # The call id alone, so a script can keep it: id=$(reflect spend check ...)
        print(grant.call_id)
    return 0


def cmd_spend_settle(*, call_id: str, actual: float, note: str | None = None,
                     root: str | None = None, as_json: bool = False) -> int:
    from agent.lib import spend_guard as sg
    try:
        line = sg.settle(call_id, actual, note=note, root=root)
    except ValueError as exc:
        print(f"reflect spend settle: {exc}", file=sys.stderr)
        return 1
    if as_json:
        print(json.dumps(line, sort_keys=True))
    else:
        print(f"settled {call_id}: {line['actual']} {line['unit']} "
              f"(estimate {line['estimate']})")
    return 0


def cmd_spend_status(*, provider: str | None = None,
                     directive: str | None = None, root: str | None = None,
                     as_json: bool = False) -> int:
    from agent.lib import spend_guard as sg
    rows = sg.status(provider, directive=directive, root=root)
    if as_json:
        print(json.dumps(rows, indent=2, sort_keys=True))
        return 0
    if not rows:
        print(f"No provider{' ' + provider if provider else ''} in "
              f"{sg.caps_path(root)}.")
        return 1
    print(f"Wake {rows[0]['wake']} (track {rows[0]['track']}). "
          f"Log: {sg.log_path(root)}")
    for r in rows:
        if not r["has_balance_api"]:
            left = "no balance API, only the cap applies"
        elif r["balance_error"]:
            left = f"balance not readable ({r['balance_error']}): calls are refused"
        else:
            left = f"{r['balance_remaining']} {r['unit']} left with the provider"
        whose = "directive" if r["cap_scope"] == "directive" else "wake"
        cap = "no cap" if r["cap"] is None else r["cap"]
        print(f"- {r['provider']}: spent {r['spent']} of {cap} "
              f"{r['unit']} (cap for this {whose}, from {r['cap_source']}); "
              f"{r['calls_this_wake']} allowed call(s) this wake; {left}")
    return 0
