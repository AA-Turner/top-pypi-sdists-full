from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.admin_php_fleet_handler import AdminPhpFleetHandler


T = TypeVar("T", bound="AdminPhpFleet")


@_attrs_define
class AdminPhpFleet:
    """Installed-PHP truth across the worker fleet, from the agent's `alt_php` health component. When `known` is false
    nothing fresh was reported and `handlers` is empty — render that as "cannot tell", not as "nothing installed".

        Attributes:
            known (bool): Whether any fresh host reported a readable PHP handler list.
            hosts_reporting (int): Fresh worker hosts contributing to this answer.
            handlers (list[AdminPhpFleetHandler]):
    """

    known: bool
    hosts_reporting: int
    handlers: list[AdminPhpFleetHandler]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        known = self.known

        hosts_reporting = self.hosts_reporting

        handlers = []
        for handlers_item_data in self.handlers:
            handlers_item = handlers_item_data.to_dict()
            handlers.append(handlers_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "known": known,
                "hosts_reporting": hosts_reporting,
                "handlers": handlers,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.admin_php_fleet_handler import AdminPhpFleetHandler  # noqa: PLC0415

        d = dict(src_dict)
        known = d.pop("known")

        hosts_reporting = d.pop("hosts_reporting")

        handlers = []
        _handlers = d.pop("handlers")
        for handlers_item_data in _handlers:
            handlers_item = AdminPhpFleetHandler.from_dict(handlers_item_data)

            handlers.append(handlers_item)

        admin_php_fleet = cls(
            known=known,
            hosts_reporting=hosts_reporting,
            handlers=handlers,
        )

        admin_php_fleet.additional_properties = d
        return admin_php_fleet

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
