from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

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
        application (None | str | Unset): The fleet application the site was built as (`strapi`, `joomla`, …); `null`
            for a base stack (WordPress, PHP, static, your own Node.js or Python app).
        application_name (None | str | Unset): The application's product name (`Strapi`), shown instead of the stack
            key.
        runtime (None | str | Unset): The runtime the site is served with (`php`, `node`, `python`, `dotnet`, `static`).
        server_removed (bool | Unset): True when this server was cancelled (a terminated server that is not a connected
            server). The site is in its deletion grace and no longer serves; the dashboard shows "Server removed" instead of
            its serving status. Same rule as `Site.server_removed`.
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
    application: None | str | Unset = UNSET
    application_name: None | str | Unset = UNSET
    runtime: None | str | Unset = UNSET
    server_removed: bool | Unset = UNSET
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

        application: None | str | Unset
        if isinstance(self.application, Unset):
            application = UNSET
        else:
            application = self.application

        application_name: None | str | Unset
        if isinstance(self.application_name, Unset):
            application_name = UNSET
        else:
            application_name = self.application_name

        runtime: None | str | Unset
        if isinstance(self.runtime, Unset):
            runtime = UNSET
        else:
            runtime = self.runtime

        server_removed = self.server_removed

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
        if application is not UNSET:
            field_dict["application"] = application
        if application_name is not UNSET:
            field_dict["application_name"] = application_name
        if runtime is not UNSET:
            field_dict["runtime"] = runtime
        if server_removed is not UNSET:
            field_dict["server_removed"] = server_removed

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

        def _parse_application(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        application = _parse_application(d.pop("application", UNSET))

        def _parse_application_name(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        application_name = _parse_application_name(d.pop("application_name", UNSET))

        def _parse_runtime(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        runtime = _parse_runtime(d.pop("runtime", UNSET))

        server_removed = d.pop("server_removed", UNSET)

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
            application=application,
            application_name=application_name,
            runtime=runtime,
            server_removed=server_removed,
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
