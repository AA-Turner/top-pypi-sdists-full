from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ads_brief_plan_network import AdsBriefPlanNetwork
from ..models.ads_brief_plan_status import AdsBriefPlanStatus
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.ads_brief_plan_preview import AdsBriefPlanPreview


T = TypeVar("T", bound="AdsBriefPlan")


@_attrs_define
class AdsBriefPlan:
    """
    Attributes:
        id (UUID):
        network (AdsBriefPlanNetwork):
        connection_id (UUID):
        share_pct (int):
        status (AdsBriefPlanStatus): `paused`: was queued; Unlaunch paused or cancelled everything it launched (za-317).
        preview (AdsBriefPlanPreview): `campaigns` (name, countries, language, daily_budget_micros, keywords,
            keyword_count, ad_groups, and `headlines`/`descriptions` or, on X, `tweets`), `daily_budget_micros`,
            `campaign_count`, `requests`, and `skipped` (ADBRAND: each campaign the plan cannot launch: `name`, `skipped` =
            noBudget | adIncomplete | adBelowGood | offerMissing (za-328), `guards` [{code, part}] and `reasons` [{code,
            have, want}], so an empty plan says why).
        change_ids (list[UUID]):
        launched_at (datetime.datetime | None | Unset):
    """

    id: UUID
    network: AdsBriefPlanNetwork
    connection_id: UUID
    share_pct: int
    status: AdsBriefPlanStatus
    preview: AdsBriefPlanPreview
    change_ids: list[UUID]
    launched_at: datetime.datetime | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        network = self.network.value

        connection_id = str(self.connection_id)

        share_pct = self.share_pct

        status = self.status.value

        preview = self.preview.to_dict()

        change_ids = []
        for change_ids_item_data in self.change_ids:
            change_ids_item = str(change_ids_item_data)
            change_ids.append(change_ids_item)

        launched_at: None | str | Unset
        if isinstance(self.launched_at, Unset):
            launched_at = UNSET
        elif isinstance(self.launched_at, datetime.datetime):
            launched_at = self.launched_at.isoformat()
        else:
            launched_at = self.launched_at

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "network": network,
                "connection_id": connection_id,
                "share_pct": share_pct,
                "status": status,
                "preview": preview,
                "change_ids": change_ids,
            }
        )
        if launched_at is not UNSET:
            field_dict["launched_at"] = launched_at

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ads_brief_plan_preview import AdsBriefPlanPreview  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        network = AdsBriefPlanNetwork(d.pop("network"))

        connection_id = UUID(d.pop("connection_id"))

        share_pct = d.pop("share_pct")

        status = AdsBriefPlanStatus(d.pop("status"))

        preview = AdsBriefPlanPreview.from_dict(d.pop("preview"))

        change_ids = []
        _change_ids = d.pop("change_ids")
        for change_ids_item_data in _change_ids:
            change_ids_item = UUID(change_ids_item_data)

            change_ids.append(change_ids_item)

        def _parse_launched_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                launched_at_type_0 = datetime.datetime.fromisoformat(data)

                return launched_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        launched_at = _parse_launched_at(d.pop("launched_at", UNSET))

        ads_brief_plan = cls(
            id=id,
            network=network,
            connection_id=connection_id,
            share_pct=share_pct,
            status=status,
            preview=preview,
            change_ids=change_ids,
            launched_at=launched_at,
        )

        ads_brief_plan.additional_properties = d
        return ads_brief_plan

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
