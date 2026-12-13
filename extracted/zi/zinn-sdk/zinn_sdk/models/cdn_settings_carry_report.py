from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define

from ..models.cdn_settings_carry_report_target import CdnSettingsCarryReportTarget
from ..types import UNSET, Unset

T = TypeVar("T", bound="CdnSettingsCarryReport")


@_attrs_define
class CdnSettingsCarryReport:
    """P6e-033. What the move's settings carry did, per setting: the source zone's values were read before anything moved
    (`source_read`), then written onto `target` (`destination` after the move, `source` after a move back). `applied`
    took, `cannot_move` the new network cannot hold (the setting or that value), `failed` the network refused; `skipped`
    names why nothing was written (`nothing_read`, `shared_zone`, `no_account`). Empty before the move reads the source.

        Attributes:
            source_read (bool | Unset):
            target (CdnSettingsCarryReportTarget | Unset):
            at (datetime.datetime | Unset):
            applied (list[str] | Unset):
            cannot_move (list[str] | Unset):
            failed (list[str] | Unset):
            skipped (str | Unset):
    """

    source_read: bool | Unset = UNSET
    target: CdnSettingsCarryReportTarget | Unset = UNSET
    at: datetime.datetime | Unset = UNSET
    applied: list[str] | Unset = UNSET
    cannot_move: list[str] | Unset = UNSET
    failed: list[str] | Unset = UNSET
    skipped: str | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        source_read = self.source_read

        target: str | Unset = UNSET
        if not isinstance(self.target, Unset):
            target = self.target.value

        at: str | Unset = UNSET
        if not isinstance(self.at, Unset):
            at = self.at.isoformat()

        applied: list[str] | Unset = UNSET
        if not isinstance(self.applied, Unset):
            applied = self.applied

        cannot_move: list[str] | Unset = UNSET
        if not isinstance(self.cannot_move, Unset):
            cannot_move = self.cannot_move

        failed: list[str] | Unset = UNSET
        if not isinstance(self.failed, Unset):
            failed = self.failed

        skipped = self.skipped

        field_dict: dict[str, Any] = {}

        field_dict.update({})
        if source_read is not UNSET:
            field_dict["source_read"] = source_read
        if target is not UNSET:
            field_dict["target"] = target
        if at is not UNSET:
            field_dict["at"] = at
        if applied is not UNSET:
            field_dict["applied"] = applied
        if cannot_move is not UNSET:
            field_dict["cannot_move"] = cannot_move
        if failed is not UNSET:
            field_dict["failed"] = failed
        if skipped is not UNSET:
            field_dict["skipped"] = skipped

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        source_read = d.pop("source_read", UNSET)

        _target = d.pop("target", UNSET)
        target: CdnSettingsCarryReportTarget | Unset
        if isinstance(_target, Unset):
            target = UNSET
        else:
            target = CdnSettingsCarryReportTarget(_target)

        _at = d.pop("at", UNSET)
        at: datetime.datetime | Unset
        if isinstance(_at, Unset):
            at = UNSET
        else:
            at = datetime.datetime.fromisoformat(_at)

        applied = cast(list[str], d.pop("applied", UNSET))

        cannot_move = cast(list[str], d.pop("cannot_move", UNSET))

        failed = cast(list[str], d.pop("failed", UNSET))

        skipped = d.pop("skipped", UNSET)

        cdn_settings_carry_report = cls(
            source_read=source_read,
            target=target,
            at=at,
            applied=applied,
            cannot_move=cannot_move,
            failed=failed,
            skipped=skipped,
        )

        return cdn_settings_carry_report
