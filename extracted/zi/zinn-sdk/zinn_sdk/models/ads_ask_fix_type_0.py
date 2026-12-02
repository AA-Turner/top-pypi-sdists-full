from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ads_ask_fix_type_0_action import AdsAskFixType0Action

T = TypeVar("T", bound="AdsAskFixType0")


@_attrs_define
class AdsAskFixType0:
    """
    Attributes:
        fact_id (str):
        action (AdsAskFixType0Action):
        connection_id (UUID):
        change_id (None | UUID): Set once proposed.
    """

    fact_id: str
    action: AdsAskFixType0Action
    connection_id: UUID
    change_id: None | UUID
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        fact_id = self.fact_id

        action = self.action.value

        connection_id = str(self.connection_id)

        change_id: None | str
        if isinstance(self.change_id, UUID):
            change_id = str(self.change_id)
        else:
            change_id = self.change_id

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "fact_id": fact_id,
                "action": action,
                "connection_id": connection_id,
                "change_id": change_id,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        fact_id = d.pop("fact_id")

        action = AdsAskFixType0Action(d.pop("action"))

        connection_id = UUID(d.pop("connection_id"))

        def _parse_change_id(data: object) -> None | UUID:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                change_id_type_0 = UUID(data)

                return change_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | UUID, data)

        change_id = _parse_change_id(d.pop("change_id"))

        ads_ask_fix_type_0 = cls(
            fact_id=fact_id,
            action=action,
            connection_id=connection_id,
            change_id=change_id,
        )

        ads_ask_fix_type_0.additional_properties = d
        return ads_ask_fix_type_0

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
