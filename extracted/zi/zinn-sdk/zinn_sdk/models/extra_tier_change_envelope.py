from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.extra_tier_change import ExtraTierChange


T = TypeVar("T", bound="ExtraTierChangeEnvelope")


@_attrs_define
class ExtraTierChangeEnvelope:
    """
    Attributes:
        tier_change (ExtraTierChange | None):
    """

    tier_change: ExtraTierChange | None
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.extra_tier_change import ExtraTierChange  # noqa: PLC0415

        tier_change: dict[str, Any] | None
        if isinstance(self.tier_change, ExtraTierChange):
            tier_change = self.tier_change.to_dict()
        else:
            tier_change = self.tier_change

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "tier_change": tier_change,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.extra_tier_change import ExtraTierChange  # noqa: PLC0415

        d = dict(src_dict)

        def _parse_tier_change(data: object) -> ExtraTierChange | None:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                tier_change_type_1 = ExtraTierChange.from_dict(data)

                return tier_change_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(ExtraTierChange | None, data)

        tier_change = _parse_tier_change(d.pop("tier_change"))

        extra_tier_change_envelope = cls(
            tier_change=tier_change,
        )

        extra_tier_change_envelope.additional_properties = d
        return extra_tier_change_envelope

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
