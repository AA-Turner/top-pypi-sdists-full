from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.adoption_definitions import AdoptionDefinitions
    from ..models.adoption_org_row import AdoptionOrgRow


T = TypeVar("T", bound="AdoptionOrgs")


@_attrs_define
class AdoptionOrgs:
    """
    Attributes:
        key (str):
        name (str):
        instrumented (bool):
        not_instrumented_because (str):
        generated_at (datetime.datetime):
        definitions (AdoptionDefinitions): The rules the numbers were produced by, served WITH the numbers. A percentage
            whose definition lives in a wiki is one that gets quoted without it, and "active" is exactly the word two
            readers will assume differently.
        total (int): Matching organisations before paging, so the screen can say what it truncated rather than showing a
            page that reads as the whole set.
        limit (int):
        offset (int):
        orgs (list[AdoptionOrgRow]):
    """

    key: str
    name: str
    instrumented: bool
    not_instrumented_because: str
    generated_at: datetime.datetime
    definitions: AdoptionDefinitions
    total: int
    limit: int
    offset: int
    orgs: list[AdoptionOrgRow]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        key = self.key

        name = self.name

        instrumented = self.instrumented

        not_instrumented_because = self.not_instrumented_because

        generated_at = self.generated_at.isoformat()

        definitions = self.definitions.to_dict()

        total = self.total

        limit = self.limit

        offset = self.offset

        orgs = []
        for orgs_item_data in self.orgs:
            orgs_item = orgs_item_data.to_dict()
            orgs.append(orgs_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "key": key,
                "name": name,
                "instrumented": instrumented,
                "not_instrumented_because": not_instrumented_because,
                "generated_at": generated_at,
                "definitions": definitions,
                "total": total,
                "limit": limit,
                "offset": offset,
                "orgs": orgs,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.adoption_definitions import AdoptionDefinitions  # noqa: PLC0415
        from ..models.adoption_org_row import AdoptionOrgRow  # noqa: PLC0415

        d = dict(src_dict)
        key = d.pop("key")

        name = d.pop("name")

        instrumented = d.pop("instrumented")

        not_instrumented_because = d.pop("not_instrumented_because")

        generated_at = datetime.datetime.fromisoformat(d.pop("generated_at"))

        definitions = AdoptionDefinitions.from_dict(d.pop("definitions"))

        total = d.pop("total")

        limit = d.pop("limit")

        offset = d.pop("offset")

        orgs = []
        _orgs = d.pop("orgs")
        for orgs_item_data in _orgs:
            orgs_item = AdoptionOrgRow.from_dict(orgs_item_data)

            orgs.append(orgs_item)

        adoption_orgs = cls(
            key=key,
            name=name,
            instrumented=instrumented,
            not_instrumented_because=not_instrumented_because,
            generated_at=generated_at,
            definitions=definitions,
            total=total,
            limit=limit,
            offset=offset,
            orgs=orgs,
        )

        adoption_orgs.additional_properties = d
        return adoption_orgs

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
