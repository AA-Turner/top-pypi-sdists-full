from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define

from ..models.site_deletion_grace_free_reason import SiteDeletionGraceFreeReason
from ..models.site_deletion_state import SiteDeletionState

T = TypeVar("T", bound="SiteDeletion")


@_attrs_define
class SiteDeletion:
    """The deletion lifecycle of one site, as the customer's danger zone renders it.

    The grace period is a **row**, not a timer nobody can see: what was typed, who asked, when it fires. During it the
    site is not suspended — it serves normally, so a customer who changes their mind loses nothing by waiting.

        Attributes:
            site_id (UUID): The site this deletion state belongs to. Example: 0f8f2c66-1b0a-4c6a-9c5b-2a2f0f2c3d44.
            primary_domain (str): ⛔ What the customer must type into `deleteSite`, and what the engine compares against.
                Read it from here rather than from a `Site` object already on screen: one value on both sides is what stops the
                instruction and the check drifting apart. Example: example.com.
            state (SiteDeletionState): Where the site is in its lifecycle. A stable machine value the client turns into a
                localised sentence — never English composed by the engine.

                ⛔ `stalled` is `running` that has stopped moving — the site row is still `status: deleting`, so this is a
                statement about elapsed time, not a different row state. It appears once a teardown has been running longer than
                the same threshold `ZinnSiteDeletionWedged` alerts on (6h), and it exists because `deleting` previously meant
                *in progress* and *broken* at once and rendered the reassuring one: three sites sat at "Deleting" for up to
                fourteen days while the customer who asked was told it was in progress. Example: scheduled.
            deletable (bool): Whether a deletion could be requested right now. False on a site whose state does not allow
                it, so the form is explained rather than offered and refused.
            scheduled_for (datetime.datetime | None): When the teardown fires, or null when nothing is scheduled. Example:
                2026-08-12T09:00:00Z.
            requested_at (datetime.datetime | None): When the deletion was requested, or null when nothing is scheduled.
                Example: 2026-08-05T09:00:00Z.
            grace_days (int): How many days the countdown runs. Clamped at both ends — a floor of one day is what stops a
                misconfiguration meaning *delete now*. Example: 7.
            grace_free_reason (SiteDeletionGraceFreeReason): Why this site would skip the grace period entirely, or `""`
                when it would not.

                `never_provisioned` means the site is `failed` — provisioning never completed, so nothing was ever served and
                there is nothing to undo. `deleteSite` on such a site tears it down **immediately**, and the confirmation dialog
                must say so: *"gone on the 28th, cancel any time"* and *"gone the moment you confirm"* are different promises.
                `internal` is one of ours, with no customer behind it.

                ⛔ **The engine decides this, not the client.** A client recomputing it from `status` would put the rule in two
                places, and the copy the customer reads would be the one that is not the engine's. What makes
                `never_provisioned` safe is an invariant in the transition table — there is no `active -> failed` edge — not a
                judgement about how bad a failure looked.
            can_cancel (bool): ⛔ **Its own field, and never recomputed as `state == "scheduled"`.** Once the teardown
                starts, the request row still says scheduled while the site is already being deleted; a client doing its own
                arithmetic would offer the cancel button at the exact moment it can only fail. Also `false` while scheduled when
                the server the site ran on has been removed (a cancelled cloud server): keeping the site would leave it active
                on nothing, and the cancel is refused with `refusal.sites.deletionServerGone`.
    """

    site_id: UUID
    primary_domain: str
    state: SiteDeletionState
    deletable: bool
    scheduled_for: datetime.datetime | None
    requested_at: datetime.datetime | None
    grace_days: int
    grace_free_reason: SiteDeletionGraceFreeReason
    can_cancel: bool

    def to_dict(self) -> dict[str, Any]:
        site_id = str(self.site_id)

        primary_domain = self.primary_domain

        state = self.state.value

        deletable = self.deletable

        scheduled_for: None | str
        if isinstance(self.scheduled_for, datetime.datetime):
            scheduled_for = self.scheduled_for.isoformat()
        else:
            scheduled_for = self.scheduled_for

        requested_at: None | str
        if isinstance(self.requested_at, datetime.datetime):
            requested_at = self.requested_at.isoformat()
        else:
            requested_at = self.requested_at

        grace_days = self.grace_days

        grace_free_reason = self.grace_free_reason.value

        can_cancel = self.can_cancel

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "site_id": site_id,
                "primary_domain": primary_domain,
                "state": state,
                "deletable": deletable,
                "scheduled_for": scheduled_for,
                "requested_at": requested_at,
                "grace_days": grace_days,
                "grace_free_reason": grace_free_reason,
                "can_cancel": can_cancel,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        site_id = UUID(d.pop("site_id"))

        primary_domain = d.pop("primary_domain")

        state = SiteDeletionState(d.pop("state"))

        deletable = d.pop("deletable")

        def _parse_scheduled_for(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                scheduled_for_type_0 = datetime.datetime.fromisoformat(data)

                return scheduled_for_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        scheduled_for = _parse_scheduled_for(d.pop("scheduled_for"))

        def _parse_requested_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                requested_at_type_0 = datetime.datetime.fromisoformat(data)

                return requested_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        requested_at = _parse_requested_at(d.pop("requested_at"))

        grace_days = d.pop("grace_days")

        grace_free_reason = SiteDeletionGraceFreeReason(d.pop("grace_free_reason"))

        can_cancel = d.pop("can_cancel")

        site_deletion = cls(
            site_id=site_id,
            primary_domain=primary_domain,
            state=state,
            deletable=deletable,
            scheduled_for=scheduled_for,
            requested_at=requested_at,
            grace_days=grace_days,
            grace_free_reason=grace_free_reason,
            can_cancel=can_cancel,
        )

        return site_deletion
