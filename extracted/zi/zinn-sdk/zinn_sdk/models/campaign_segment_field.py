from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.campaign_segment_field_kind import CampaignSegmentFieldKind
from ..types import UNSET, Unset

T = TypeVar("T", bound="CampaignSegmentField")


@_attrs_define
class CampaignSegmentField:
    """
    Attributes:
        key (str):
        label (str):
        kind (CampaignSegmentFieldKind):
        operators (list[str]):
        choices_source (None | str | Unset): Which list in `choices` populates this field's value picker.
        hint (str | Unset): What the field means, in the operator's terms. Where an operator's plain meaning is not its
            name this is where that is said — "did not renew in the last N days" is spelled `days_since_last_payment >= N`.
    """

    key: str
    label: str
    kind: CampaignSegmentFieldKind
    operators: list[str]
    choices_source: None | str | Unset = UNSET
    hint: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        key = self.key

        label = self.label

        kind = self.kind.value

        operators = self.operators

        choices_source: None | str | Unset
        if isinstance(self.choices_source, Unset):
            choices_source = UNSET
        else:
            choices_source = self.choices_source

        hint = self.hint

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "key": key,
                "label": label,
                "kind": kind,
                "operators": operators,
            }
        )
        if choices_source is not UNSET:
            field_dict["choices_source"] = choices_source
        if hint is not UNSET:
            field_dict["hint"] = hint

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        key = d.pop("key")

        label = d.pop("label")

        kind = CampaignSegmentFieldKind(d.pop("kind"))

        operators = cast(list[str], d.pop("operators"))

        def _parse_choices_source(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        choices_source = _parse_choices_source(d.pop("choices_source", UNSET))

        hint = d.pop("hint", UNSET)

        campaign_segment_field = cls(
            key=key,
            label=label,
            kind=kind,
            operators=operators,
            choices_source=choices_source,
            hint=hint,
        )

        campaign_segment_field.additional_properties = d
        return campaign_segment_field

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
