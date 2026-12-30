from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.container_outside_database_expected_item import ContainerOutsideDatabaseExpectedItem
    from ..models.container_outside_database_usual_names import ContainerOutsideDatabaseUsualNames


T = TypeVar("T", bound="ContainerOutsideDatabase")


@_attrs_define
class ContainerOutsideDatabase:
    """
    Attributes:
        expected (list[ContainerOutsideDatabaseExpectedItem]):
        could_not_read (bool): The app's source could not be read just now.
        usual_names (ContainerOutsideDatabaseUsualNames): The usual variable name per provider.
        addresses (list[str]): The public addresses the app connects from. Empty means unknown.
    """

    expected: list[ContainerOutsideDatabaseExpectedItem]
    could_not_read: bool
    usual_names: ContainerOutsideDatabaseUsualNames
    addresses: list[str]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        expected = []
        for expected_item_data in self.expected:
            expected_item = expected_item_data.to_dict()
            expected.append(expected_item)

        could_not_read = self.could_not_read

        usual_names = self.usual_names.to_dict()

        addresses = self.addresses

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "expected": expected,
                "could_not_read": could_not_read,
                "usual_names": usual_names,
                "addresses": addresses,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.container_outside_database_expected_item import ContainerOutsideDatabaseExpectedItem  # noqa: PLC0415
        from ..models.container_outside_database_usual_names import ContainerOutsideDatabaseUsualNames  # noqa: PLC0415

        d = dict(src_dict)
        expected = []
        _expected = d.pop("expected")
        for expected_item_data in _expected:
            expected_item = ContainerOutsideDatabaseExpectedItem.from_dict(expected_item_data)

            expected.append(expected_item)

        could_not_read = d.pop("could_not_read")

        usual_names = ContainerOutsideDatabaseUsualNames.from_dict(d.pop("usual_names"))

        addresses = cast(list[str], d.pop("addresses"))

        container_outside_database = cls(
            expected=expected,
            could_not_read=could_not_read,
            usual_names=usual_names,
            addresses=addresses,
        )

        container_outside_database.additional_properties = d
        return container_outside_database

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
