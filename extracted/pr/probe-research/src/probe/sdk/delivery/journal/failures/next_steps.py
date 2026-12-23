"""What to do about one dead letter nothing re-sends (`probe outbox status --failed`), and who may run it."""

from __future__ import annotations

import os
import shlex
from collections.abc import Sequence
from pathlib import Path

from probe.sdk.delivery.journal.artifact_names.artifact_names import get_artifact_name, get_name_refusal

#: The `probe outbox` repairs the main agent's guard lets it run (`guards.DAEMON_PROFILE_ALLOWED`; a test compares
#: them). Every other one is refused to it, `--directed` or not, so the researcher types it.
AGENT_REPAIRS = frozenset({"retry", "drain", "watch"})


class Repairs:
    """The `probe outbox` lines for one letter, naming its outbox (``folder``) when that is not the current one."""

    def __init__(self, op_id: object, folder: Path | None) -> None:
        self._op_id = shlex.quote(str(op_id))
        self._root = f"--spool-dir {shlex.quote(str(folder))} " if folder is not None else ""
        self._verbs: list[str] = []

    def get_line(self, verb: str, rest: str = "") -> str:
        self._verbs.append(verb)
        return f"`probe {self._root}outbox {verb} {self._op_id}{rest}`"

    def get_adopt_line(self, fingerprint: str) -> str:
        """The line that sends what the credential ``fingerprint`` queued with the login stored here."""
        self._verbs.append("adopt")
        return f"`probe {self._root}outbox adopt --credential {shlex.quote(fingerprint)}`"

    def describe_who_acts(self) -> str:
        """Who runs the lines handed out so far."""
        agents, researchers = [], []
        for verb in dict.fromkeys(self._verbs):
            (agents if verb in AGENT_REPAIRS else researchers).append(f"`{verb}`")
        who = [f"the main agent or the researcher for {' and '.join(agents)}"] if agents else []
        if researchers:
            who.append(f"only the researcher for {' and '.join(researchers)}, in their own terminal "
                       "(the main agent gives them the line)")
        return "; ".join(who)


def get_other_outbox(path: Path | None, outboxes: Sequence[Path]) -> Path | None:
    """The outbox holding the letter at ``path``, whole (a relative `--spool-dir` works in one folder only), or None
    when a plain `probe` opens it (``outboxes[0]``). The deepest match: a `rank-*` outbox sits inside its job's."""
    folders = [Path(os.path.abspath(folder)) for folder in outboxes]
    holders = [folder for folder in folders if path is not None and folder in Path(os.path.abspath(path)).parents]
    holder = max(holders, key=lambda folder: len(folder.parts), default=None)
    return None if holder is None or holder == folders[0] else holder


def describe_next_step(op: dict, repairs: Repairs, *, is_multipart: bool, is_receipt: bool, is_past_life: bool,
                       is_resent: bool) -> str | None:
    """What a person or the main agent does with this letter; None when Probe acts (it is re-sent, or a relaunch
    holds it)."""
    from probe.sdk.delivery.ops.ops import (CREATE_DISCARDED_KEY, SHAPE_REFUSAL_KEY, TAKEOVER_HOLD_KEY,
                                            WAITS_FOR_RUN_KEY, is_unfinished_rename)

    line = repairs.get_line
    refused_shape = op.get(SHAPE_REFUSAL_KEY)
    if is_multipart and op.get(WAITS_FOR_RUN_KEY) and op.get(CREATE_DISCARDED_KEY):
        # That run never lands, so nothing sends it: neither a rename nor a resend helps.
        return f"its run's create was discarded, so it is never sent: {line('discard')} drops it"
    if get_name_refusal(get_artifact_name(op)) is not None and is_receipt:
        # A delivery receipt's write is replayed exactly as it was asked for, so `rename` leaves it.
        return f"its name is refused on every resend: add the file again with a relative --name, then {line('discard')}"
    if is_unfinished_rename(op):
        return f"a rename stopped before it requeued it: {line('rename')} finishes it"
    if get_name_refusal(get_artifact_name(op)) is not None:
        return (f"its name is refused on every resend: {line('rename', ' NAME')} gives it a relative name and sends "
                "it again" + (" (read again from its file; if that is gone, add the file again)" if is_multipart else ""))
    if is_multipart:
        if is_resent and not refused_shape:
            return None
        if get_artifact_name(op) is None:
            return f"{line('discard')} drops it"  # a hosted dataset's blob: no file of theirs
        if refused_shape:
            return f"Probe refused its {refused_shape}: fix it and add the file again, then {line('discard')} drops this one"
        # No retry reads its folder: added again it is a new upload; this letter only waits to be dropped.
        return f"add the file again to send it, then {line('discard')} drops this one"
    if refused_shape:
        return (f"Probe refused its {refused_shape} and refuses it the same way on every resend: {line('retry')} sends "
                f"it once more, {line('discard')} drops it")
    if is_past_life:
        return f"{line('retry')} sends it again and restarts its 7 days, {line('discard')} drops it"
    if is_resent or op.get(TAKEOVER_HOLD_KEY) is not None:
        return None
    return _describe_held_step(op, repairs)


def _describe_held_step(op: dict, repairs: Repairs) -> str:
    """The step for a write kept in ``failed/`` that no backoff re-sends (`auto_retries._get_scheduled_at` says why).
    Only a write no resend can land is offered a discard alone: any other may be the only copy."""
    from probe.sdk.delivery.journal.failures.auto_retries import _is_retired_by_takeover, _is_superseded_by_its_close
    from probe.sdk.delivery.journal.failures.discards import is_final_letter
    from probe.sdk.delivery.ops.dataset_refs import get_registered_dataset
    from probe.sdk.delivery.offline.offline import LOCAL_PREFIX
    from probe.sdk.delivery.outbox.drain.credentials import op_credential
    from probe.sdk.delivery.ops.ops import (CREATE_DISCARDED_KEY, KEY_EXPIRED_KEY, NOTE_REFUSAL_KEY, PAGE_REFUSAL_KEY,
                                            REFUSED_STATUS_KEY, RUN_TOKEN_ENDED_KEY, SETTING_REFUSAL_KEY,
                                            WAITS_FOR_RUN_KEY)

    line = repairs.get_line
    last_error = str(op.get("last_error") or "")
    if is_final_letter(op, last_error) or _is_retired_by_takeover(last_error):
        return f"its run was deleted or a newer attempt owns it, so no resend lands: {line('discard')} drops it"
    if op.get(RUN_TOKEN_ENDED_KEY):
        # Back in line, the login of the token's own account adopts it: at the rescuer's next look (`RESCUE_EVERY_SECONDS`,
        # `RESCUE_IDLE_SECONDS` after one with nothing to send), or by `adopt`.
        retry, fingerprint = line("retry"), op_credential(op)[0]
        at_once = f", or {repairs.get_adopt_line(fingerprint)} after it sends it at once" if fingerprint else ""
        return (f"its run's token ended, but the account that made the token can still send it: once the job that held "
                f"the token is gone, {retry} from a shell signed in as that account. It is not sent right away: a later "
                "`probe` command sends it, usually within 10 minutes (up to 6 hours if Probe's last look found nothing "
                f"to send){at_once}. If you can't sign in as that account, record it again as its error says; once its "
                f"data is in Probe, {line('discard')} drops this one")
    if op.get(KEY_EXPIRED_KEY):
        return f"it may already be in Probe: check it is not there, then {line('retry')} sends it; {line('discard')} drops it"
    if op.get(REFUSED_STATUS_KEY) and get_registered_dataset(op) is not None:
        return (f"check for a newer version of this dataset first, since a resend makes this one `@latest`: then "
                f"{line('retry')} sends it; {line('discard')} drops it")
    if op.get(NOTE_REFUSAL_KEY):
        return f"check it was not already done by hand, then {line('retry')} sends it; {line('discard')} drops it"
    if op.get(CREATE_DISCARDED_KEY):
        if str(op.get(WAITS_FOR_RUN_KEY) or "").startswith(LOCAL_PREFIX):
            # A create that landed unanswered before its discard: each send asks Probe for that run by its key.
            return (f"its run's create was discarded: {line('retry')} sends it only if Probe made that same run anyway, "
                    "and sets it aside again if not. Then make this change again on a run that exists now, and "
                    f"{line('discard')} drops this one")
        return (f"what it waits for was discarded, so no resend lands: make this change again on the item that exists "
                f"now, then {line('discard')} drops this one")
    if op.get(SETTING_REFUSAL_KEY):
        return f"once an admin turns that setting on, {line('retry')} sends it; {line('discard')} drops it"
    if op.get(PAGE_REFUSAL_KEY):
        return f"fix the page and push it again, then {line('discard')}; or {line('retry')} sends this one as it is"
    if _is_superseded_by_its_close(op):
        body = op.get("body")
        if isinstance(body, dict) and "spans" in body:  # the server keeps an end it already has
            return f"{line('retry')} sends its spans, and an end Probe already has is kept; {line('discard')} drops them"
        return (f"check the run's status in Probe first, since a resend sets it to {body['status']!r}: then "
                f"{line('retry')} sends it; {line('discard')} drops it")
    return f"{line('retry')} sends it again; {line('discard')} drops it"
