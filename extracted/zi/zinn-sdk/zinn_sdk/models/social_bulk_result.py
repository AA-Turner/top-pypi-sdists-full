from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.social_bulk_row import SocialBulkRow
    from ..models.social_person_required import SocialPersonRequired


T = TypeVar("T", bound="SocialBulkResult")


@_attrs_define
class SocialBulkResult:
    """
    Attributes:
        rows (list[SocialBulkRow]):
        total (int):
        valid (int):
        invalid (int):
        imported (int):
        person_required (SocialPersonRequired | Unset): Present when a YouTube post was saved but waits. YouTube asks
            for a person's approval of every video, so a post made by an API key, an AI agent, a feed or a webhook goes out
            only after someone signed in to the account approves it at `url`.
    """

    rows: list[SocialBulkRow]
    total: int
    valid: int
    invalid: int
    imported: int
    person_required: SocialPersonRequired | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        rows = []
        for rows_item_data in self.rows:
            rows_item = rows_item_data.to_dict()
            rows.append(rows_item)

        total = self.total

        valid = self.valid

        invalid = self.invalid

        imported = self.imported

        person_required: dict[str, Any] | Unset = UNSET
        if not isinstance(self.person_required, Unset):
            person_required = self.person_required.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "rows": rows,
                "total": total,
                "valid": valid,
                "invalid": invalid,
                "imported": imported,
            }
        )
        if person_required is not UNSET:
            field_dict["person_required"] = person_required

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.social_bulk_row import SocialBulkRow  # noqa: PLC0415
        from ..models.social_person_required import SocialPersonRequired  # noqa: PLC0415

        d = dict(src_dict)
        rows = []
        _rows = d.pop("rows")
        for rows_item_data in _rows:
            rows_item = SocialBulkRow.from_dict(rows_item_data)

            rows.append(rows_item)

        total = d.pop("total")

        valid = d.pop("valid")

        invalid = d.pop("invalid")

        imported = d.pop("imported")

        _person_required = d.pop("person_required", UNSET)
        person_required: SocialPersonRequired | Unset
        if isinstance(_person_required, Unset):
            person_required = UNSET
        else:
            person_required = SocialPersonRequired.from_dict(_person_required)

        social_bulk_result = cls(
            rows=rows,
            total=total,
            valid=valid,
            invalid=invalid,
            imported=imported,
            person_required=person_required,
        )

        social_bulk_result.additional_properties = d
        return social_bulk_result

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
