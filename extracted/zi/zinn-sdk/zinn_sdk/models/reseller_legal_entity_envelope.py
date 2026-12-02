from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.reseller_legal_entity import ResellerLegalEntity


T = TypeVar("T", bound="ResellerLegalEntityEnvelope")


@_attrs_define
class ResellerLegalEntityEnvelope:
    """
    Attributes:
        data (None | ResellerLegalEntity): `null` when no company details are held yet.
    """

    data: None | ResellerLegalEntity
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.reseller_legal_entity import ResellerLegalEntity  # noqa: PLC0415

        data: dict[str, Any] | None
        if isinstance(self.data, ResellerLegalEntity):
            data = self.data.to_dict()
        else:
            data = self.data

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "data": data,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.reseller_legal_entity import ResellerLegalEntity  # noqa: PLC0415

        d = dict(src_dict)

        def _parse_data(data: object) -> None | ResellerLegalEntity:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                data_type_0 = ResellerLegalEntity.from_dict(data)

                return data_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | ResellerLegalEntity, data)

        data = _parse_data(d.pop("data"))

        reseller_legal_entity_envelope = cls(
            data=data,
        )

        reseller_legal_entity_envelope.additional_properties = d
        return reseller_legal_entity_envelope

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
