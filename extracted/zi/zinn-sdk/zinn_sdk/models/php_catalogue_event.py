from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.php_catalogue_event_change import PhpCatalogueEventChange

T = TypeVar("T", bound="PhpCatalogueEvent")


@_attrs_define
class PhpCatalogueEvent:
    """One change to the PHP catalogue, and the evidence it rested on.

    Attributes:
        id (UUID):
        version (str):
        change (PhpCatalogueEventChange):
        from_status (str):
        to_status (str):
        product_line (str): Set for `promoted_default` — a default is per product line.
        reason (str):
        upstream_eol (datetime.date | None): The upstream date the decision rested on. Null means the change rested on
            something other than a date, never that the date was today.
        actor (str):  Example: agent:php-watch.
        created_at (datetime.datetime):
    """

    id: UUID
    version: str
    change: PhpCatalogueEventChange
    from_status: str
    to_status: str
    product_line: str
    reason: str
    upstream_eol: datetime.date | None
    actor: str
    created_at: datetime.datetime
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        version = self.version

        change = self.change.value

        from_status = self.from_status

        to_status = self.to_status

        product_line = self.product_line

        reason = self.reason

        upstream_eol: None | str
        if isinstance(self.upstream_eol, datetime.date):
            upstream_eol = self.upstream_eol.isoformat()
        else:
            upstream_eol = self.upstream_eol

        actor = self.actor

        created_at = self.created_at.isoformat()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "version": version,
                "change": change,
                "from_status": from_status,
                "to_status": to_status,
                "product_line": product_line,
                "reason": reason,
                "upstream_eol": upstream_eol,
                "actor": actor,
                "created_at": created_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        version = d.pop("version")

        change = PhpCatalogueEventChange(d.pop("change"))

        from_status = d.pop("from_status")

        to_status = d.pop("to_status")

        product_line = d.pop("product_line")

        reason = d.pop("reason")

        def _parse_upstream_eol(data: object) -> datetime.date | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                upstream_eol_type_0 = datetime.date.fromisoformat(data)

                return upstream_eol_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.date | None, data)

        upstream_eol = _parse_upstream_eol(d.pop("upstream_eol"))

        actor = d.pop("actor")

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        php_catalogue_event = cls(
            id=id,
            version=version,
            change=change,
            from_status=from_status,
            to_status=to_status,
            product_line=product_line,
            reason=reason,
            upstream_eol=upstream_eol,
            actor=actor,
            created_at=created_at,
        )

        php_catalogue_event.additional_properties = d
        return php_catalogue_event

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
