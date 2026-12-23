"""W&B's ways to name an existing run (`run_id=`, `resume=`, ...): refused where a new, wrong run would certainly be
created, else dropped with one warning each (D55, DESIGN.md "Attach by argument")."""

from __future__ import annotations

from enum import Enum

from .. import errors
from .arguments import warn_dropped

#: No Probe create attaches by one of these.
ATTACH_ARGUMENTS = ("run_id", "id", "resume", "resume_from", "fork_from")
#: `resume=` values that name no run: with none named, W&B opens a new one for them too.
_NAMELESS_RESUMES = frozenset({"", "none", "false", "0", "true", "1", "allow", "auto", "never"})
#: Arguments that may name the run `external_id=` continues. Never `fork_from=`: it asks for another run than that one.
_KEY_ARGUMENTS = ("run_id", "id", "resume_from")
#: `on_conflict` policies under which a used `external_id` is not continued.
_FRESH_POLICIES = ("supersede", "error")


class JoinAdvice(Enum):
    """How the refused call can join a live job's run."""

    ONLINE = "set PROBE_RUN_ID=<run> in this job's environment"
    OFFLINE = ("set PROBE_RUN_ID=<run> in this job's environment and record online: mode=\"offline\" (or "
               "PROBE_MODE=offline) cannot join a run")
    CLIENT = "set PROBE_RUN_ID=<run> in this job's environment and open it with probe.init(): client.run never joins one"


def refuse_attach_arguments(call: str, kw: dict, advice: JoinAdvice) -> None:
    """For a call about to create a run: raise `errors.CannotAttachByArgument` when ``kw`` names another run."""
    asked = _find_refused(kw)
    if not asked:
        return
    named = ", ".join(f"{name}=" for name in asked)
    # Not offline: `probe sync` refuses an offline run whose external_id is taken, so that advice would lose the run.
    relaunch = "" if advice is JoinAdvice.OFFLINE else (
        "To continue a job's own run when it is relaunched, pass the same external_id=<key> each time, with the "
        "default on_conflict. "
    )
    raise errors.CannotAttachByArgument(
        f"{call} opens a new run and cannot attach to an existing one, so it does not take {named} (nothing was "
        f"sent). To join a live job's run, {advice.value}. {relaunch}To add a metric to a finished run, use "
        "`probe log <run> <key>=<value> --derived --producer <name> --step <n>`, or "
        "`probe.Client().attach_run(\"<run>\", heartbeat=False).log_derived_series(key, {step: value}, "
        f"producer=\"<name>\")`. To open a new run, drop {named}."
    )


def drop_attach_arguments(call: str, kw: dict) -> None:
    """Drop them from ``kw`` with one warning each, under `PROBE_STRICT=1` and in the CLI too: none reaches the create,
    which would fail on it and lose the run."""
    for name in ATTACH_ARGUMENTS:
        if name in kw:
            kw.pop(name)
            warn_dropped(call, name, f"{call} takes no argument of that name")


def _find_refused(kw: dict) -> list[str]:
    asked = {name: _read_text(kw[name]) for name in ATTACH_ARGUMENTS if name in kw}
    resume = asked.pop("resume", "").lower()
    if resume == "never":  # a new run under that id is what was asked
        asked.pop("id", None)
        asked.pop("run_id", None)
    key = _read_text(kw.get("external_id"))
    continues_key = bool(key) and kw.get("on_conflict") not in _FRESH_POLICIES
    continued = _KEY_ARGUMENTS if continues_key else ()
    refused = [name for name, text in asked.items() if text and not (name in continued and _read_run_name(text) == key)]
    if resume not in _NAMELESS_RESUMES and not continues_key:
        refused.append("resume")
    return [name for name in ATTACH_ARGUMENTS if name in refused]


def _read_text(value: object) -> str:
    return "" if value is None or value is False else str(value).strip()


def _read_run_name(text: str) -> str:
    """The run a value names: `resume_from=` adds the step (`<run>?_step=200`)."""
    return text.partition("?_step=")[0]
