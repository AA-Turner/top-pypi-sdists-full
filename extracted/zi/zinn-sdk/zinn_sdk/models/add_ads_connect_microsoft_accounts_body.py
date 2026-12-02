from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="AddAdsConnectMicrosoftAccountsBody")


@_attrs_define
class AddAdsConnectMicrosoftAccountsBody:
    """
    Attributes:
        customer_ids (list[str]):
        org_id (UUID | Unset):
        client_org_id (None | Unset | UUID): za-52: file the picked accounts under one of this organisation's CLIENT
            organisations (an agency signs in once with its manager account). The person must manage ads there;
            `noSuchClient` when it is not in this organisation's tree, `connectedElsewhere` when a picked account is already
            connected under another organisation of the tree.
    """

    customer_ids: list[str]
    org_id: UUID | Unset = UNSET
    client_org_id: None | Unset | UUID = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        customer_ids = self.customer_ids

        org_id: str | Unset = UNSET
        if not isinstance(self.org_id, Unset):
            org_id = str(self.org_id)

        client_org_id: None | str | Unset
        if isinstance(self.client_org_id, Unset):
            client_org_id = UNSET
        elif isinstance(self.client_org_id, UUID):
            client_org_id = str(self.client_org_id)
        else:
            client_org_id = self.client_org_id

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "customer_ids": customer_ids,
            }
        )
        if org_id is not UNSET:
            field_dict["org_id"] = org_id
        if client_org_id is not UNSET:
            field_dict["client_org_id"] = client_org_id

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        customer_ids = cast(list[str], d.pop("customer_ids"))

        _org_id = d.pop("org_id", UNSET)
        org_id: UUID | Unset
        if isinstance(_org_id, Unset):
            org_id = UNSET
        else:
            org_id = UUID(_org_id)

        def _parse_client_org_id(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                client_org_id_type_0 = UUID(data)

                return client_org_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        client_org_id = _parse_client_org_id(d.pop("client_org_id", UNSET))

        add_ads_connect_microsoft_accounts_body = cls(
            customer_ids=customer_ids,
            org_id=org_id,
            client_org_id=client_org_id,
        )

        add_ads_connect_microsoft_accounts_body.additional_properties = d
        return add_ads_connect_microsoft_accounts_body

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
