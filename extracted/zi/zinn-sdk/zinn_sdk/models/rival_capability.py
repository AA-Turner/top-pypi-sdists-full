from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.rival_capability_ruling import RivalCapabilityRuling
from ..types import UNSET, Unset

T = TypeVar("T", bound="RivalCapability")


@_attrs_define
class RivalCapability:
    """
    Attributes:
        text (str): The new capability
        product (str): Our product it competes with.
        feature_id (str): Our feature record that already has it; empty = we lack it.
        feature_title (str):
        feature_status (str): Our record's status (shipped, catalogue, specced).
        ruling (RivalCapabilityRuling | Unset): OUR ruling on a "we lack it" item (docs/989 §3a), absent when there is
            none. built / have_it / not_applicable close the gap; planned keeps it open.
        ruling_reason (str | Unset): Why
    """

    text: str
    product: str
    feature_id: str
    feature_title: str
    feature_status: str
    ruling: RivalCapabilityRuling | Unset = UNSET
    ruling_reason: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        text = self.text

        product = self.product

        feature_id = self.feature_id

        feature_title = self.feature_title

        feature_status = self.feature_status

        ruling: str | Unset = UNSET
        if not isinstance(self.ruling, Unset):
            ruling = self.ruling.value

        ruling_reason = self.ruling_reason

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "text": text,
                "product": product,
                "feature_id": feature_id,
                "feature_title": feature_title,
                "feature_status": feature_status,
            }
        )
        if ruling is not UNSET:
            field_dict["ruling"] = ruling
        if ruling_reason is not UNSET:
            field_dict["ruling_reason"] = ruling_reason

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        text = d.pop("text")

        product = d.pop("product")

        feature_id = d.pop("feature_id")

        feature_title = d.pop("feature_title")

        feature_status = d.pop("feature_status")

        _ruling = d.pop("ruling", UNSET)
        ruling: RivalCapabilityRuling | Unset
        if isinstance(_ruling, Unset):
            ruling = UNSET
        else:
            ruling = RivalCapabilityRuling(_ruling)

        ruling_reason = d.pop("ruling_reason", UNSET)

        rival_capability = cls(
            text=text,
            product=product,
            feature_id=feature_id,
            feature_title=feature_title,
            feature_status=feature_status,
            ruling=ruling,
            ruling_reason=ruling_reason,
        )

        rival_capability.additional_properties = d
        return rival_capability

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
