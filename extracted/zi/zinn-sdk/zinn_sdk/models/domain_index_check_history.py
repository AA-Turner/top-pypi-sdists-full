from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.domain_index_check_history_checks_item import DomainIndexCheckHistoryChecksItem


T = TypeVar("T", bound="DomainIndexCheckHistory")


@_attrs_define
class DomainIndexCheckHistory:
    """Recent checks for one domain, newest first. The transition between states is the point — a single current value
    cannot express "dropped out of the index on the 14th".

        Attributes:
            fqdn (str):
            checks (list[DomainIndexCheckHistoryChecksItem]):
    """

    fqdn: str
    checks: list[DomainIndexCheckHistoryChecksItem]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        fqdn = self.fqdn

        checks = []
        for checks_item_data in self.checks:
            checks_item = checks_item_data.to_dict()
            checks.append(checks_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "fqdn": fqdn,
                "checks": checks,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.domain_index_check_history_checks_item import DomainIndexCheckHistoryChecksItem  # noqa: PLC0415

        d = dict(src_dict)
        fqdn = d.pop("fqdn")

        checks = []
        _checks = d.pop("checks")
        for checks_item_data in _checks:
            checks_item = DomainIndexCheckHistoryChecksItem.from_dict(checks_item_data)

            checks.append(checks_item)

        domain_index_check_history = cls(
            fqdn=fqdn,
            checks=checks,
        )

        domain_index_check_history.additional_properties = d
        return domain_index_check_history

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
