from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="AdsAllowedTerm")


@_attrs_define
class AdsAllowedTerm:
    """One competitor name allowed in ONE ad group's ad text (za-237, docs/1006 §53).

    Attributes:
        id (UUID):
        ad_group_id (str): The ad group's id at the network.
        ad_group_name (str): The group's name when it was allowed.
        term (str):
        added_by (str):
        added_at (datetime.datetime | None):
    """

    id: UUID
    ad_group_id: str
    ad_group_name: str
    term: str
    added_by: str
    added_at: datetime.datetime | None
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        ad_group_id = self.ad_group_id

        ad_group_name = self.ad_group_name

        term = self.term

        added_by = self.added_by

        added_at: None | str
        if isinstance(self.added_at, datetime.datetime):
            added_at = self.added_at.isoformat()
        else:
            added_at = self.added_at

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "ad_group_id": ad_group_id,
                "ad_group_name": ad_group_name,
                "term": term,
                "added_by": added_by,
                "added_at": added_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        ad_group_id = d.pop("ad_group_id")

        ad_group_name = d.pop("ad_group_name")

        term = d.pop("term")

        added_by = d.pop("added_by")

        def _parse_added_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                added_at_type_0 = datetime.datetime.fromisoformat(data)

                return added_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        added_at = _parse_added_at(d.pop("added_at"))

        ads_allowed_term = cls(
            id=id,
            ad_group_id=ad_group_id,
            ad_group_name=ad_group_name,
            term=term,
            added_by=added_by,
            added_at=added_at,
        )

        ads_allowed_term.additional_properties = d
        return ads_allowed_term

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
