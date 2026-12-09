from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.site_own_vps_move_type_0_reason import SiteOwnVpsMoveType0Reason

T = TypeVar("T", bound="SiteOwnVpsMoveType0")


@_attrs_define
class SiteOwnVpsMoveType0:
    """
    Attributes:
        job_id (None | UUID): The site move's id, or null while the paid move is still building the server and setting
            up our panel on it (no copy has started).
        reason (SiteOwnVpsMoveType0Reason):
        status (str): `preparing` (the server is being built, then our panel set up on it, then its secure monitoring
            login is confirmed working — `step` says which: `server`, `setup` or `secure`), the site move's own states
            (`pending`, `running`, `holding`, `succeeded`), or `failed`/`cancelled`. A failed forward move names where it
            stopped in `step`: `server` (the server could not be built), `setup` (our panel could not be set up on it) or
            `move` (the copy or its checks did not pass) — every one left the website where it was and refunds the server
            (`refunded` says when the money is back), and the offer (`sizes`) is there to try again.
        step (str):
        message (str):
        hold_until (str): ISO time the previous copy is removed; empty before the move.
        can_roll_back (bool):
        refunded (bool): Whether the server's money is back — asked of the ledger (the order refunded, or the line's
            Zinn® credit written), never of the move's state. A move that ended (the box removed) is refunded a little
            after, so the screen says the refund is on its way until this is true.
        server_kept (bool): True when the move put the site on a server the customer already had (nothing was bought).
            The screen then never says a server was refunded or that a refund is on its way, after a move back.
    """

    job_id: None | UUID
    reason: SiteOwnVpsMoveType0Reason
    status: str
    step: str
    message: str
    hold_until: str
    can_roll_back: bool
    refunded: bool
    server_kept: bool
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        job_id: None | str
        if isinstance(self.job_id, UUID):
            job_id = str(self.job_id)
        else:
            job_id = self.job_id

        reason = self.reason.value

        status = self.status

        step = self.step

        message = self.message

        hold_until = self.hold_until

        can_roll_back = self.can_roll_back

        refunded = self.refunded

        server_kept = self.server_kept

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "job_id": job_id,
                "reason": reason,
                "status": status,
                "step": step,
                "message": message,
                "hold_until": hold_until,
                "can_roll_back": can_roll_back,
                "refunded": refunded,
                "server_kept": server_kept,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)

        def _parse_job_id(data: object) -> None | UUID:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                job_id_type_0 = UUID(data)

                return job_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | UUID, data)

        job_id = _parse_job_id(d.pop("job_id"))

        reason = SiteOwnVpsMoveType0Reason(d.pop("reason"))

        status = d.pop("status")

        step = d.pop("step")

        message = d.pop("message")

        hold_until = d.pop("hold_until")

        can_roll_back = d.pop("can_roll_back")

        refunded = d.pop("refunded")

        server_kept = d.pop("server_kept")

        site_own_vps_move_type_0 = cls(
            job_id=job_id,
            reason=reason,
            status=status,
            step=step,
            message=message,
            hold_until=hold_until,
            can_roll_back=can_roll_back,
            refunded=refunded,
            server_kept=server_kept,
        )

        site_own_vps_move_type_0.additional_properties = d
        return site_own_vps_move_type_0

    @property
    def additional_keys(self) -> list[str]:
        return list(self.additional_properties.keys())

    def __getitem__(self, key: str) -> Any:
        return self.additional_properties[key]

    def __setitem__(self, key: str, value: Any) -> None:
        self.additional_properties[key] = value

    def __delitem__(self, key: str) -> None:
        del self.additional_properties[key]

    def __contains__(self, key: str) -> bool:
        return key in self.additional_properties
