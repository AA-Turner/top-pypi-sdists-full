from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ai_move_progress_phase import AiMoveProgressPhase

T = TypeVar("T", bound="AiMoveProgress")


@_attrs_define
class AiMoveProgress:
    """Where the move has got (owner row 1105#11). `step` of `steps` on the customer's path (a waiting stage sits on the
    step it waits in); `phase` of the copy; files, databases, mailboxes and bytes done of total; the copy rate and an
    estimate of the time left (only while files are being copied); `stalled` once files are still to copy and nothing
    has moved for 5 minutes; `retrying` while our own check is being re-run.

        Attributes:
            step (int | None):
            steps (int):
            phase (AiMoveProgressPhase):
            files_done (int):
            files_total (int):
            databases_done (int):
            databases_total (int):
            mailboxes_done (int):
            mailboxes_total (int):
            bytes_done (int):
            bytes_total (int):
            bytes_per_second (int | None):
            eta_seconds (int | None):
            last_activity_at (datetime.datetime | None):
            stalled (bool):
            retrying (bool):
    """

    step: int | None
    steps: int
    phase: AiMoveProgressPhase
    files_done: int
    files_total: int
    databases_done: int
    databases_total: int
    mailboxes_done: int
    mailboxes_total: int
    bytes_done: int
    bytes_total: int
    bytes_per_second: int | None
    eta_seconds: int | None
    last_activity_at: datetime.datetime | None
    stalled: bool
    retrying: bool
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        step: int | None
        step = self.step

        steps = self.steps

        phase = self.phase.value

        files_done = self.files_done

        files_total = self.files_total

        databases_done = self.databases_done

        databases_total = self.databases_total

        mailboxes_done = self.mailboxes_done

        mailboxes_total = self.mailboxes_total

        bytes_done = self.bytes_done

        bytes_total = self.bytes_total

        bytes_per_second: int | None
        bytes_per_second = self.bytes_per_second

        eta_seconds: int | None
        eta_seconds = self.eta_seconds

        last_activity_at: None | str
        if isinstance(self.last_activity_at, datetime.datetime):
            last_activity_at = self.last_activity_at.isoformat()
        else:
            last_activity_at = self.last_activity_at

        stalled = self.stalled

        retrying = self.retrying

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "step": step,
                "steps": steps,
                "phase": phase,
                "files_done": files_done,
                "files_total": files_total,
                "databases_done": databases_done,
                "databases_total": databases_total,
                "mailboxes_done": mailboxes_done,
                "mailboxes_total": mailboxes_total,
                "bytes_done": bytes_done,
                "bytes_total": bytes_total,
                "bytes_per_second": bytes_per_second,
                "eta_seconds": eta_seconds,
                "last_activity_at": last_activity_at,
                "stalled": stalled,
                "retrying": retrying,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)

        def _parse_step(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        step = _parse_step(d.pop("step"))

        steps = d.pop("steps")

        phase = AiMoveProgressPhase(d.pop("phase"))

        files_done = d.pop("files_done")

        files_total = d.pop("files_total")

        databases_done = d.pop("databases_done")

        databases_total = d.pop("databases_total")

        mailboxes_done = d.pop("mailboxes_done")

        mailboxes_total = d.pop("mailboxes_total")

        bytes_done = d.pop("bytes_done")

        bytes_total = d.pop("bytes_total")

        def _parse_bytes_per_second(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        bytes_per_second = _parse_bytes_per_second(d.pop("bytes_per_second"))

        def _parse_eta_seconds(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        eta_seconds = _parse_eta_seconds(d.pop("eta_seconds"))

        def _parse_last_activity_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                last_activity_at_type_0 = datetime.datetime.fromisoformat(data)

                return last_activity_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        last_activity_at = _parse_last_activity_at(d.pop("last_activity_at"))

        stalled = d.pop("stalled")

        retrying = d.pop("retrying")

        ai_move_progress = cls(
            step=step,
            steps=steps,
            phase=phase,
            files_done=files_done,
            files_total=files_total,
            databases_done=databases_done,
            databases_total=databases_total,
            mailboxes_done=mailboxes_done,
            mailboxes_total=mailboxes_total,
            bytes_done=bytes_done,
            bytes_total=bytes_total,
            bytes_per_second=bytes_per_second,
            eta_seconds=eta_seconds,
            last_activity_at=last_activity_at,
            stalled=stalled,
            retrying=retrying,
        )

        ai_move_progress.additional_properties = d
        return ai_move_progress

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
