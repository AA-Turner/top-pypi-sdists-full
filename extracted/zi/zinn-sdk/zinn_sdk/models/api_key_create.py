from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="ApiKeyCreate")


@_attrs_define
class ApiKeyCreate:
    """
    Attributes:
        name (str):  Example: CI deploy key.
        scopes (list[str] | Unset): RBAC permission keys to grant. Each must be a permission the caller holds in the
            target org (a key can never out-scope its creator); an unheld scope is a `403`, an unknown one a `422`. Defaults
            to an empty list — an inert key you can widen later by replacing it. Scopes apply to the key's org and every
            sub-account under it, EXCEPT the exact-org scopes, which reach the key's own org only: `ads.outcomes.write`
            (send and retract conversion outcomes — `sendAdsOutcomes`, `retractAdsOutcomes` — and nothing else; a caller
            holding `ads.manage` in the org may grant it). Example: ['sites.view', 'sites.create'].
        sandbox (bool | Unset): Mint a sandbox (test-mode) key. Defaults to false. Default: False.
        org_id (None | Unset | UUID): The organization the key belongs to. Defaults to the caller's org; the caller must
            hold `apikeys.manage` in the target org.
    """

    name: str
    scopes: list[str] | Unset = UNSET
    sandbox: bool | Unset = False
    org_id: None | Unset | UUID = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        name = self.name

        scopes: list[str] | Unset = UNSET
        if not isinstance(self.scopes, Unset):
            scopes = self.scopes

        sandbox = self.sandbox

        org_id: None | str | Unset
        if isinstance(self.org_id, Unset):
            org_id = UNSET
        elif isinstance(self.org_id, UUID):
            org_id = str(self.org_id)
        else:
            org_id = self.org_id

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "name": name,
            }
        )
        if scopes is not UNSET:
            field_dict["scopes"] = scopes
        if sandbox is not UNSET:
            field_dict["sandbox"] = sandbox
        if org_id is not UNSET:
            field_dict["org_id"] = org_id

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        name = d.pop("name")

        scopes = cast(list[str], d.pop("scopes", UNSET))

        sandbox = d.pop("sandbox", UNSET)

        def _parse_org_id(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                org_id_type_0 = UUID(data)

                return org_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        org_id = _parse_org_id(d.pop("org_id", UNSET))

        api_key_create = cls(
            name=name,
            scopes=scopes,
            sandbox=sandbox,
            org_id=org_id,
        )

        api_key_create.additional_properties = d
        return api_key_create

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
