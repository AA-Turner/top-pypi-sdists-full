from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.seo_autopilot_brand_intake_field_kind import SeoAutopilotBrandIntakeFieldKind
from ..models.seo_autopilot_brand_intake_field_section import SeoAutopilotBrandIntakeFieldSection
from ..types import UNSET, Unset

T = TypeVar("T", bound="SeoAutopilotBrandIntakeField")


@_attrs_define
class SeoAutopilotBrandIntakeField:
    """
    Attributes:
        key (str):
        section (SeoAutopilotBrandIntakeFieldSection):
        required (bool):
        answered (bool):
        asked_by (list[str]): The sites (domains) that ask for this answer.
        kind (SeoAutopilotBrandIntakeFieldKind | Unset):
        choices (list[str] | Unset):
    """

    key: str
    section: SeoAutopilotBrandIntakeFieldSection
    required: bool
    answered: bool
    asked_by: list[str]
    kind: SeoAutopilotBrandIntakeFieldKind | Unset = UNSET
    choices: list[str] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        key = self.key

        section = self.section.value

        required = self.required

        answered = self.answered

        asked_by = self.asked_by

        kind: str | Unset = UNSET
        if not isinstance(self.kind, Unset):
            kind = self.kind.value

        choices: list[str] | Unset = UNSET
        if not isinstance(self.choices, Unset):
            choices = self.choices

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "key": key,
                "section": section,
                "required": required,
                "answered": answered,
                "asked_by": asked_by,
            }
        )
        if kind is not UNSET:
            field_dict["kind"] = kind
        if choices is not UNSET:
            field_dict["choices"] = choices

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        key = d.pop("key")

        section = SeoAutopilotBrandIntakeFieldSection(d.pop("section"))

        required = d.pop("required")

        answered = d.pop("answered")

        asked_by = cast(list[str], d.pop("asked_by"))

        _kind = d.pop("kind", UNSET)
        kind: SeoAutopilotBrandIntakeFieldKind | Unset
        if isinstance(_kind, Unset):
            kind = UNSET
        else:
            kind = SeoAutopilotBrandIntakeFieldKind(_kind)

        choices = cast(list[str], d.pop("choices", UNSET))

        seo_autopilot_brand_intake_field = cls(
            key=key,
            section=section,
            required=required,
            answered=answered,
            asked_by=asked_by,
            kind=kind,
            choices=choices,
        )

        seo_autopilot_brand_intake_field.additional_properties = d
        return seo_autopilot_brand_intake_field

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
