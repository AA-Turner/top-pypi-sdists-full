from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="ComputeServerSite")


@_attrs_define
class ComputeServerSite:
    """One site placed on a customer's own server.

    Attributes:
        id (UUID):
        primary_domain (str):
        name (str):
        status (str):
        stack_type (str):
        product_line (str): The product line the site is built as (`mainstream`, `footprint_free`, …).
        php_version (None | str):
        created_at (datetime.datetime | None):
        can_move_back (bool): Inside the hold of its move onto this server; `rollbackSiteOwnVps` moves it back.
    """

    id: UUID
    primary_domain: str
    name: str
    status: str
    stack_type: str
    product_line: str
    php_version: None | str
    created_at: datetime.datetime | None
    can_move_back: bool
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        primary_domain = self.primary_domain

        name = self.name

        status = self.status

        stack_type = self.stack_type

        product_line = self.product_line

        php_version: None | str
        php_version = self.php_version

        created_at: None | str
        if isinstance(self.created_at, datetime.datetime):
            created_at = self.created_at.isoformat()
        else:
            created_at = self.created_at

        can_move_back = self.can_move_back

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "primary_domain": primary_domain,
                "name": name,
                "status": status,
                "stack_type": stack_type,
                "product_line": product_line,
                "php_version": php_version,
                "created_at": created_at,
                "can_move_back": can_move_back,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        primary_domain = d.pop("primary_domain")

        name = d.pop("name")

        status = d.pop("status")

        stack_type = d.pop("stack_type")

        product_line = d.pop("product_line")

        def _parse_php_version(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        php_version = _parse_php_version(d.pop("php_version"))

        def _parse_created_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                created_at_type_0 = datetime.datetime.fromisoformat(data)

                return created_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        created_at = _parse_created_at(d.pop("created_at"))

        can_move_back = d.pop("can_move_back")

        compute_server_site = cls(
            id=id,
            primary_domain=primary_domain,
            name=name,
            status=status,
            stack_type=stack_type,
            product_line=product_line,
            php_version=php_version,
            created_at=created_at,
            can_move_back=can_move_back,
        )

        compute_server_site.additional_properties = d
        return compute_server_site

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
