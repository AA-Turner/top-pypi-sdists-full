from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ads_own_share_share_mode import AdsOwnShareShareMode

if TYPE_CHECKING:
    from ..models.ads_own_share_learned import AdsOwnShareLearned
    from ..models.ads_own_share_shared_changes import AdsOwnShareSharedChanges


T = TypeVar("T", bound="AdsOwnShare")


@_attrs_define
class AdsOwnShare:
    """
    Attributes:
        share_learning (bool):
        share_mode (AdsOwnShareShareMode):
        swept_on (datetime.date | None):
        company_id (UUID):
        learned (AdsOwnShareLearned):
        shared_changes (AdsOwnShareSharedChanges):
    """

    share_learning: bool
    share_mode: AdsOwnShareShareMode
    swept_on: datetime.date | None
    company_id: UUID
    learned: AdsOwnShareLearned
    shared_changes: AdsOwnShareSharedChanges
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        share_learning = self.share_learning

        share_mode = self.share_mode.value

        swept_on: None | str
        if isinstance(self.swept_on, datetime.date):
            swept_on = self.swept_on.isoformat()
        else:
            swept_on = self.swept_on

        company_id = str(self.company_id)

        learned = self.learned.to_dict()

        shared_changes = self.shared_changes.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "share_learning": share_learning,
                "share_mode": share_mode,
                "swept_on": swept_on,
                "company_id": company_id,
                "learned": learned,
                "shared_changes": shared_changes,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ads_own_share_learned import AdsOwnShareLearned  # noqa: PLC0415
        from ..models.ads_own_share_shared_changes import AdsOwnShareSharedChanges  # noqa: PLC0415

        d = dict(src_dict)
        share_learning = d.pop("share_learning")

        share_mode = AdsOwnShareShareMode(d.pop("share_mode"))

        def _parse_swept_on(data: object) -> datetime.date | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                swept_on_type_0 = datetime.date.fromisoformat(data)

                return swept_on_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.date | None, data)

        swept_on = _parse_swept_on(d.pop("swept_on"))

        company_id = UUID(d.pop("company_id"))

        learned = AdsOwnShareLearned.from_dict(d.pop("learned"))

        shared_changes = AdsOwnShareSharedChanges.from_dict(d.pop("shared_changes"))

        ads_own_share = cls(
            share_learning=share_learning,
            share_mode=share_mode,
            swept_on=swept_on,
            company_id=company_id,
            learned=learned,
            shared_changes=shared_changes,
        )

        ads_own_share.additional_properties = d
        return ads_own_share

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
