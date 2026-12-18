"""`dreamscale data-sharing`: your organization shares its inference data on a model family, for
the family's lower price.

`status` lists each family that offers it, its prices and whether your organization shares.
`on [FAMILY]` shows the family's terms and starts sharing once you accept them (`--accept-terms`
accepts without asking); `off [FAMILY]` stops. FAMILY may be left out while only one family
offers sharing. The dashboard's Settings › Data sharing switches the same record. Turning
sharing on applies to sessions started afterward; turning it off stops rollout recording and
uploads on running sessions as well.
"""

from __future__ import annotations

import asyncio
import sys
from collections.abc import Callable
from typing import Any

from dreamscale import errors
from dreamscale.config import load_config
from dreamscale.control import ControlPlaneClient


def _error(code, problem, cause, fix):
    return errors.DreamscaleError(errors.ErrorInfo(code, problem, cause, fix))


def _call(client_factory: Callable[..., Any] | None, method: str, *args) -> dict[str, Any]:
    factory = client_factory or ControlPlaneClient
    config = load_config()
    if not config.api_key:
        raise errors.catalog("not_configured")

    async def run() -> dict[str, Any]:
        client = factory(config.control_plane_url, config.api_key)
        try:
            return await getattr(client, method)(*args)
        finally:
            await client.close()

    return asyncio.run(run())


def _line(family: dict[str, Any]) -> str:
    if family.get("sharing"):
        since = (family.get("started_at") or "")[:10]
        by = f" by {family['started_by']}" if family.get("started_by") else ""
        state = f"sharing since {since}{by}" if since else "sharing"
    else:
        state = "off"
    if family.get("custom_price"):
        price = f"${family.get('usd_per_hour')}/hr, your organization's price either way"
    else:
        price = f"${family.get('usd_per_hour')}/hr while sharing"
        if family.get("standard_usd_per_hour"):
            price += f", ${family['standard_usd_per_hour']}/hr otherwise"
    return f"{family['family']}: {state} ({price})"


def _records(family: dict[str, Any]) -> str:
    """What a session records while the family is shared, as the control plane lists it."""
    return "While sharing, each session records: " + ", ".join(
        str(item).replace("_", " ") for item in family["records"]
    ) + "."


def _pick(families: list[dict[str, Any]], family: str | None, verb: str) -> dict[str, Any]:
    if family is None:
        if len(families) == 1:
            return families[0]
        names = ", ".join(item["family"] for item in families) or "none"
        raise _error(
            "family_required",
            f"name the model family to turn data sharing {verb} for",
            f"more than one family offers it ({names})" if families
            else "no model family offers data sharing to your organization",
            f"rerun `dreamscale data-sharing {verb} FAMILY`" if families
            else "nothing to do",
        )
    for item in families:
        if item["family"].lower() == family.lower():
            return item
    raise _error(
        "data_sharing_not_offered",
        f"{family} doesn't offer data sharing to your organization",
        "data sharing is offered per model family, for models your organization can run",
        "run `dreamscale data-sharing status` to see the families that offer it",
    )


def run_status(
    *,
    client_factory: Callable[..., Any] | None = None,
    print_fn: Callable[[str], None] = print,
) -> dict[str, Any]:
    status = _call(client_factory, "data_sharing_status")
    families = status.get("families") or []
    if not families:
        print_fn("No model family offers data sharing to your organization.")
    for family in families:
        print_fn(_line(family))
        if family.get("records"):
            print_fn(f"  {_records(family)}")
    return status


def _ask(prompt: str) -> bool:
    import click

    try:
        return click.confirm(prompt, default=False, err=True)
    except click.Abort:
        return False


def run_on(
    *,
    family: str | None = None,
    accept_terms: bool = False,
    client_factory: Callable[..., Any] | None = None,
    print_fn: Callable[[str], None] = print,
    confirm_fn: Callable[[str], bool] = _ask,
    interactive: bool | None = None,
) -> dict[str, Any]:
    """Start sharing on ``family`` once its terms are accepted (shown first)."""
    status = _call(client_factory, "data_sharing_status")
    chosen = _pick(status.get("families") or [], family, "on")
    if chosen.get("sharing"):
        print_fn(_line(chosen))
        return status
    print_fn(chosen["terms"])
    if chosen.get("records"):
        print_fn("")
        print_fn(_records(chosen))
    print_fn("")
    if not accept_terms:
        if not (sys.stdin.isatty() if interactive is None else interactive):
            raise _error(
                "confirm_required",
                f"sharing {chosen['family']} data needs you to accept its terms, and there is "
                "no terminal to ask in",
                "stdin isn't a terminal (a script, a pipe or an agent)",
                f"read the terms above, then rerun `dreamscale data-sharing on "
                f"{chosen['family']} --accept-terms`",
            )
        if not confirm_fn(f"Accept these terms and share {chosen['family']} data?"):
            print_fn("Not sharing.")
            return status
    status = _call(
        client_factory, "start_data_sharing", chosen["family"], chosen["terms_version"]
    )
    now = _pick(status.get("families") or [], chosen["family"], "on")
    print_fn(f"✓ {_line(now)}. Sessions started from now on are shared.")
    return status


def run_off(
    *,
    family: str | None = None,
    client_factory: Callable[..., Any] | None = None,
    print_fn: Callable[[str], None] = print,
) -> dict[str, Any]:
    """Stop sharing on ``family``: new sessions aren't shared and active recordings stop."""
    status = _call(client_factory, "data_sharing_status")
    chosen = _pick(status.get("families") or [], family, "off")
    if not chosen.get("sharing"):
        print_fn(_line(chosen))
        return status
    status = _call(client_factory, "stop_data_sharing", chosen["family"])
    now = _pick(status.get("families") or [], chosen["family"], "off")
    print_fn(
        f"✓ {_line(now)}. New sessions aren't shared, and active rollout recordings will stop."
    )
    return status
