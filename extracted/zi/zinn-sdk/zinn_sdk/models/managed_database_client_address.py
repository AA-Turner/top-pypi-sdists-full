from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define

from ..models.managed_database_client_address_family_type_1 import ManagedDatabaseClientAddressFamilyType1
from ..models.managed_database_client_address_family_type_2_type_1 import ManagedDatabaseClientAddressFamilyType2Type1
from ..models.managed_database_client_address_family_type_3_type_1 import ManagedDatabaseClientAddressFamilyType3Type1

T = TypeVar("T", bound="ManagedDatabaseClientAddress")


@_attrs_define
class ManagedDatabaseClientAddress:
    """
    Attributes:
        address (None | str): The caller's public IP address, or null when it cannot be resolved.
        family (ManagedDatabaseClientAddressFamilyType1 | ManagedDatabaseClientAddressFamilyType2Type1 |
            ManagedDatabaseClientAddressFamilyType3Type1 | None):
    """

    address: None | str
    family: (
        ManagedDatabaseClientAddressFamilyType1
        | ManagedDatabaseClientAddressFamilyType2Type1
        | ManagedDatabaseClientAddressFamilyType3Type1
        | None
    )

    def to_dict(self) -> dict[str, Any]:
        address: None | str
        address = self.address

        family: None | str
        if isinstance(self.family, ManagedDatabaseClientAddressFamilyType1):
            family = self.family.value
        elif isinstance(self.family, ManagedDatabaseClientAddressFamilyType2Type1):
            family = self.family.value
        elif isinstance(self.family, ManagedDatabaseClientAddressFamilyType3Type1):
            family = self.family.value
        else:
            family = self.family

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "address": address,
                "family": family,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)

        def _parse_address(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        address = _parse_address(d.pop("address"))

        def _parse_family(
            data: object,
        ) -> (
            ManagedDatabaseClientAddressFamilyType1
            | ManagedDatabaseClientAddressFamilyType2Type1
            | ManagedDatabaseClientAddressFamilyType3Type1
            | None
        ):
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                family_type_1 = ManagedDatabaseClientAddressFamilyType1(data)

                return family_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            try:
                if not isinstance(data, str):
                    raise TypeError()
                family_type_2_type_1 = ManagedDatabaseClientAddressFamilyType2Type1(data)

                return family_type_2_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            try:
                if not isinstance(data, str):
                    raise TypeError()
                family_type_3_type_1 = ManagedDatabaseClientAddressFamilyType3Type1(data)

                return family_type_3_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(
                ManagedDatabaseClientAddressFamilyType1
                | ManagedDatabaseClientAddressFamilyType2Type1
                | ManagedDatabaseClientAddressFamilyType3Type1
                | None,
                data,
            )

        family = _parse_family(d.pop("family"))

        managed_database_client_address = cls(
            address=address,
            family=family,
        )

        return managed_database_client_address
