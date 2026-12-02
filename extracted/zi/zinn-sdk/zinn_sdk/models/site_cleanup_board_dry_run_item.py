from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.site_cleanup_board_dry_run_item_kind import SiteCleanupBoardDryRunItemKind
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.site_cleanup_board_dry_run_item_held_item import SiteCleanupBoardDryRunItemHeldItem


T = TypeVar("T", bound="SiteCleanupBoardDryRunItem")


@_attrs_define
class SiteCleanupBoardDryRunItem:
    """
    Attributes:
        kind (SiteCleanupBoardDryRunItemKind):
        subject_id (UUID):
        org_id (UUID):
        org_name (str):
        label (str):
        sites (list[str]):
        purge_at (datetime.datetime):
        backups (int | Unset): Trial rows only. Stored backups of `sites`.
        held (list[SiteCleanupBoardDryRunItemHeldItem] | Unset): Trial rows only (P1-073 ruling B). Sites the deletion
            never touches, with the reason; `online_after_trial_end` and `staff_action_after_trial_end` need a decision.
    """

    kind: SiteCleanupBoardDryRunItemKind
    subject_id: UUID
    org_id: UUID
    org_name: str
    label: str
    sites: list[str]
    purge_at: datetime.datetime
    backups: int | Unset = UNSET
    held: list[SiteCleanupBoardDryRunItemHeldItem] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        kind = self.kind.value

        subject_id = str(self.subject_id)

        org_id = str(self.org_id)

        org_name = self.org_name

        label = self.label

        sites = self.sites

        purge_at = self.purge_at.isoformat()

        backups = self.backups

        held: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.held, Unset):
            held = []
            for held_item_data in self.held:
                held_item = held_item_data.to_dict()
                held.append(held_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "kind": kind,
                "subject_id": subject_id,
                "org_id": org_id,
                "org_name": org_name,
                "label": label,
                "sites": sites,
                "purge_at": purge_at,
            }
        )
        if backups is not UNSET:
            field_dict["backups"] = backups
        if held is not UNSET:
            field_dict["held"] = held

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.site_cleanup_board_dry_run_item_held_item import SiteCleanupBoardDryRunItemHeldItem  # noqa: PLC0415

        d = dict(src_dict)
        kind = SiteCleanupBoardDryRunItemKind(d.pop("kind"))

        subject_id = UUID(d.pop("subject_id"))

        org_id = UUID(d.pop("org_id"))

        org_name = d.pop("org_name")

        label = d.pop("label")

        sites = cast(list[str], d.pop("sites"))

        purge_at = datetime.datetime.fromisoformat(d.pop("purge_at"))

        backups = d.pop("backups", UNSET)

        _held = d.pop("held", UNSET)
        held: list[SiteCleanupBoardDryRunItemHeldItem] | Unset = UNSET
        if _held is not UNSET:
            held = []
            for held_item_data in _held:
                held_item = SiteCleanupBoardDryRunItemHeldItem.from_dict(held_item_data)

                held.append(held_item)

        site_cleanup_board_dry_run_item = cls(
            kind=kind,
            subject_id=subject_id,
            org_id=org_id,
            org_name=org_name,
            label=label,
            sites=sites,
            purge_at=purge_at,
            backups=backups,
            held=held,
        )

        site_cleanup_board_dry_run_item.additional_properties = d
        return site_cleanup_board_dry_run_item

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
