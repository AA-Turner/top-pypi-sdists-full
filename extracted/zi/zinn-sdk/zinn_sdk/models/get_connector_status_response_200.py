from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.get_connector_status_response_200_reason_key import GetConnectorStatusResponse200ReasonKey
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.connector_brand import ConnectorBrand


T = TypeVar("T", bound="GetConnectorStatusResponse200")


@_attrs_define
class GetConnectorStatusResponse200:
    """
    Attributes:
        connected (bool): Whether the presented token is live. False for an unknown one.
        org (str | Unset): The organisation this site belongs to. Empty when unreadable.
        refused (bool | Unset): Present and true when the account may not currently publish.
        reason (str | Unset): Why, written for the site owner, in English and in the site's face (a branded reseller's
            client reads the reseller's name). Only set alongside `refused`. A surface with a catalogue renders `reason_key`
            instead.
        reason_key (GetConnectorStatusResponse200ReasonKey | Unset): The refusal as a KEY (CLAUDE.md §2.19), so the
            plugin renders the sentence in the site's own language from its catalogue; `reason` is the English fallback.
            Only set alongside `refused`.
        brand (ConnectorBrand | Unset): Which face the Zinn® Connector plugin wears on a paired site (ANS-209 / P7-229).
            `white_label` is true only when the site's organisation is a CLIENT of a white-label reseller: the plugin then
            shows `name` (or neutral wording when it is empty) and never our name, links or adverts. The reseller itself, a
            client of an unbranded reseller and a direct customer all get `white_label: false` and the plugin's own copy.
    """

    connected: bool
    org: str | Unset = UNSET
    refused: bool | Unset = UNSET
    reason: str | Unset = UNSET
    reason_key: GetConnectorStatusResponse200ReasonKey | Unset = UNSET
    brand: ConnectorBrand | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        connected = self.connected

        org = self.org

        refused = self.refused

        reason = self.reason

        reason_key: str | Unset = UNSET
        if not isinstance(self.reason_key, Unset):
            reason_key = self.reason_key.value

        brand: dict[str, Any] | Unset = UNSET
        if not isinstance(self.brand, Unset):
            brand = self.brand.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "connected": connected,
            }
        )
        if org is not UNSET:
            field_dict["org"] = org
        if refused is not UNSET:
            field_dict["refused"] = refused
        if reason is not UNSET:
            field_dict["reason"] = reason
        if reason_key is not UNSET:
            field_dict["reason_key"] = reason_key
        if brand is not UNSET:
            field_dict["brand"] = brand

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.connector_brand import ConnectorBrand  # noqa: PLC0415

        d = dict(src_dict)
        connected = d.pop("connected")

        org = d.pop("org", UNSET)

        refused = d.pop("refused", UNSET)

        reason = d.pop("reason", UNSET)

        _reason_key = d.pop("reason_key", UNSET)
        reason_key: GetConnectorStatusResponse200ReasonKey | Unset
        if isinstance(_reason_key, Unset):
            reason_key = UNSET
        else:
            reason_key = GetConnectorStatusResponse200ReasonKey(_reason_key)

        _brand = d.pop("brand", UNSET)
        brand: ConnectorBrand | Unset
        if isinstance(_brand, Unset):
            brand = UNSET
        else:
            brand = ConnectorBrand.from_dict(_brand)

        get_connector_status_response_200 = cls(
            connected=connected,
            org=org,
            refused=refused,
            reason=reason,
            reason_key=reason_key,
            brand=brand,
        )

        get_connector_status_response_200.additional_properties = d
        return get_connector_status_response_200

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
