from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.plain_variable_upsert import PlainVariableUpsert
    from ..models.secret_variable_upsert import SecretVariableUpsert


T = TypeVar("T", bound="UpdateWorkspaceVariablesRequest")


@_attrs_define
class UpdateWorkspaceVariablesRequest:
    """
    Attributes:
        profile (None | str): Profile whose scope to change: letters, digits, `_` and `-`, starting with a letter or
            digit, up to 64 characters; `null` targets the workspace-wide scope
        deletes (list[str] | Unset): Variable names to remove
        upserts (list[PlainVariableUpsert | SecretVariableUpsert] | Unset): Variables to create or update
    """

    profile: None | str
    deletes: list[str] | Unset = UNSET
    upserts: list[PlainVariableUpsert | SecretVariableUpsert] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.plain_variable_upsert import PlainVariableUpsert  # noqa: PLC0415

        profile: None | str
        profile = self.profile

        deletes: list[str] | Unset = UNSET
        if not isinstance(self.deletes, Unset):
            deletes = self.deletes

        upserts: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.upserts, Unset):
            upserts = []
            for upserts_item_data in self.upserts:
                upserts_item: dict[str, Any]
                if isinstance(upserts_item_data, PlainVariableUpsert):
                    upserts_item = upserts_item_data.to_dict()
                else:
                    upserts_item = upserts_item_data.to_dict()

                upserts.append(upserts_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "profile": profile,
            }
        )
        if deletes is not UNSET:
            field_dict["deletes"] = deletes
        if upserts is not UNSET:
            field_dict["upserts"] = upserts

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.plain_variable_upsert import PlainVariableUpsert  # noqa: PLC0415
        from ..models.secret_variable_upsert import (
            SecretVariableUpsert,  # noqa: PLC0415
        )

        d = dict(src_dict)

        def _parse_profile(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        profile = _parse_profile(d.pop("profile"))

        deletes = cast(list[str], d.pop("deletes", UNSET))

        _upserts = d.pop("upserts", UNSET)
        upserts: list[PlainVariableUpsert | SecretVariableUpsert] | Unset = UNSET
        if _upserts is not UNSET:
            upserts = []
            for upserts_item_data in _upserts:

                def _parse_upserts_item(
                    data: object,
                ) -> PlainVariableUpsert | SecretVariableUpsert:
                    try:
                        if not isinstance(data, dict):
                            raise TypeError()
                        upserts_item_type_0 = PlainVariableUpsert.from_dict(data)

                        return upserts_item_type_0
                    except (TypeError, ValueError, AttributeError, KeyError):
                        pass
                    if not isinstance(data, dict):
                        raise TypeError()
                    upserts_item_type_1 = SecretVariableUpsert.from_dict(data)

                    return upserts_item_type_1

                upserts_item = _parse_upserts_item(upserts_item_data)

                upserts.append(upserts_item)

        update_workspace_variables_request = cls(
            profile=profile,
            deletes=deletes,
            upserts=upserts,
        )

        update_workspace_variables_request.additional_properties = d
        return update_workspace_variables_request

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
