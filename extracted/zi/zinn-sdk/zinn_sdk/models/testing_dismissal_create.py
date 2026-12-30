from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.testing_offer_line import TestingOfferLine
from ..types import UNSET, Unset

T = TypeVar("T", bound="TestingDismissalCreate")


@_attrs_define
class TestingDismissalCreate:
    """Exactly one of site_id and app_id.

    Attributes:
        line (TestingOfferLine): The place where the offer stood.
        site_id (UUID | Unset):
        app_id (UUID | Unset):
    """

    line: TestingOfferLine
    site_id: UUID | Unset = UNSET
    app_id: UUID | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        line = self.line.value

        site_id: str | Unset = UNSET
        if not isinstance(self.site_id, Unset):
            site_id = str(self.site_id)

        app_id: str | Unset = UNSET
        if not isinstance(self.app_id, Unset):
            app_id = str(self.app_id)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "line": line,
            }
        )
        if site_id is not UNSET:
            field_dict["site_id"] = site_id
        if app_id is not UNSET:
            field_dict["app_id"] = app_id

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        line = TestingOfferLine(d.pop("line"))

        _site_id = d.pop("site_id", UNSET)
        site_id: UUID | Unset
        if isinstance(_site_id, Unset):
            site_id = UNSET
        else:
            site_id = UUID(_site_id)

        _app_id = d.pop("app_id", UNSET)
        app_id: UUID | Unset
        if isinstance(_app_id, Unset):
            app_id = UNSET
        else:
            app_id = UUID(_app_id)

        testing_dismissal_create = cls(
            line=line,
            site_id=site_id,
            app_id=app_id,
        )

        testing_dismissal_create.additional_properties = d
        return testing_dismissal_create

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
