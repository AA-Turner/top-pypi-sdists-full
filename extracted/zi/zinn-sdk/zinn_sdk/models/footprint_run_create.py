from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.footprint_run_create_scope import FootprintRunCreateScope
from ..types import UNSET, Unset

T = TypeVar("T", bound="FootprintRunCreate")


@_attrs_define
class FootprintRunCreate:
    """
    Attributes:
        scope (FootprintRunCreateScope | Unset):  Default: FootprintRunCreateScope.ACCOUNT.
        group_id (None | Unset | UUID): Required when `scope` is `group`.
        domains (list[str] | Unset): The organisation's own sites to check — hosted with us or added as hosted
            elsewhere. Exactly one for `scope: site`; two or more for `scope: custom`, which compares the chosen sites with
            each other. Ignored for the other scopes. There is no upper limit.
    """

    scope: FootprintRunCreateScope | Unset = FootprintRunCreateScope.ACCOUNT
    group_id: None | Unset | UUID = UNSET
    domains: list[str] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        scope: str | Unset = UNSET
        if not isinstance(self.scope, Unset):
            scope = self.scope.value

        group_id: None | str | Unset
        if isinstance(self.group_id, Unset):
            group_id = UNSET
        elif isinstance(self.group_id, UUID):
            group_id = str(self.group_id)
        else:
            group_id = self.group_id

        domains: list[str] | Unset = UNSET
        if not isinstance(self.domains, Unset):
            domains = self.domains

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if scope is not UNSET:
            field_dict["scope"] = scope
        if group_id is not UNSET:
            field_dict["group_id"] = group_id
        if domains is not UNSET:
            field_dict["domains"] = domains

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        _scope = d.pop("scope", UNSET)
        scope: FootprintRunCreateScope | Unset
        if isinstance(_scope, Unset):
            scope = UNSET
        else:
            scope = FootprintRunCreateScope(_scope)

        def _parse_group_id(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                group_id_type_0 = UUID(data)

                return group_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        group_id = _parse_group_id(d.pop("group_id", UNSET))

        domains = cast(list[str], d.pop("domains", UNSET))

        footprint_run_create = cls(
            scope=scope,
            group_id=group_id,
            domains=domains,
        )

        footprint_run_create.additional_properties = d
        return footprint_run_create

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
