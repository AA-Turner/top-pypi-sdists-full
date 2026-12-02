from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.ads_own_share_kind_top_item_evidence import AdsOwnShareKindTopItemEvidence
    from ..models.ads_own_share_kind_top_item_value import AdsOwnShareKindTopItemValue


T = TypeVar("T", bound="AdsOwnShareKindTopItem")


@_attrs_define
class AdsOwnShareKindTopItem:
    """
    Attributes:
        value (AdsOwnShareKindTopItemValue):
        evidence (AdsOwnShareKindTopItemEvidence):
        learned_in (str):
        connection_id (UUID):
    """

    value: AdsOwnShareKindTopItemValue
    evidence: AdsOwnShareKindTopItemEvidence
    learned_in: str
    connection_id: UUID
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        value = self.value.to_dict()

        evidence = self.evidence.to_dict()

        learned_in = self.learned_in

        connection_id = str(self.connection_id)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "value": value,
                "evidence": evidence,
                "learned_in": learned_in,
                "connection_id": connection_id,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ads_own_share_kind_top_item_evidence import AdsOwnShareKindTopItemEvidence  # noqa: PLC0415
        from ..models.ads_own_share_kind_top_item_value import AdsOwnShareKindTopItemValue  # noqa: PLC0415

        d = dict(src_dict)
        value = AdsOwnShareKindTopItemValue.from_dict(d.pop("value"))

        evidence = AdsOwnShareKindTopItemEvidence.from_dict(d.pop("evidence"))

        learned_in = d.pop("learned_in")

        connection_id = UUID(d.pop("connection_id"))

        ads_own_share_kind_top_item = cls(
            value=value,
            evidence=evidence,
            learned_in=learned_in,
            connection_id=connection_id,
        )

        ads_own_share_kind_top_item.additional_properties = d
        return ads_own_share_kind_top_item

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
