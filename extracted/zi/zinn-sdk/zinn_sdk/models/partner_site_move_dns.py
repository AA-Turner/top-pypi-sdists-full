from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.partner_site_move_dns_holder import PartnerSiteMoveDnsHolder
from ..models.partner_site_move_dns_ssl_mode_type_1 import PartnerSiteMoveDnsSslModeType1
from ..models.partner_site_move_dns_ssl_mode_type_2_type_1 import PartnerSiteMoveDnsSslModeType2Type1
from ..models.partner_site_move_dns_ssl_mode_type_3_type_1 import PartnerSiteMoveDnsSslModeType3Type1
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.partner_site_move_dns_current_item import PartnerSiteMoveDnsCurrentItem


T = TypeVar("T", bound="PartnerSiteMoveDns")


@_attrs_define
class PartnerSiteMoveDns:
    """Where the domain's zone is held and who changes it. Omitted, it is `unknown` and the customer-switch path applies
    (exact records shown and e-mailed, change detected).

        Attributes:
            holder (PartnerSiteMoveDnsHolder | Unset):
            auto_switch (bool | Unset): `true` when YOU hold working credentials for the zone and will repoint it — this
                decides `dns_case: partner_switch` whatever the holder.
            proxied (bool | None | Unset):
            ssl_mode (None | PartnerSiteMoveDnsSslModeType1 | PartnerSiteMoveDnsSslModeType2Type1 |
                PartnerSiteMoveDnsSslModeType3Type1 | Unset):
            has_www (bool | Unset): The site uses `www.` too; we serve it and it is in `switch.records`.
            nameservers (list[str] | Unset):
            current (list[PartnerSiteMoveDnsCurrentItem] | Unset): The web records you will change, so a rollback restores
                them exactly.
    """

    holder: PartnerSiteMoveDnsHolder | Unset = UNSET
    auto_switch: bool | Unset = UNSET
    proxied: bool | None | Unset = UNSET
    ssl_mode: (
        None
        | PartnerSiteMoveDnsSslModeType1
        | PartnerSiteMoveDnsSslModeType2Type1
        | PartnerSiteMoveDnsSslModeType3Type1
        | Unset
    ) = UNSET
    has_www: bool | Unset = UNSET
    nameservers: list[str] | Unset = UNSET
    current: list[PartnerSiteMoveDnsCurrentItem] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        holder: str | Unset = UNSET
        if not isinstance(self.holder, Unset):
            holder = self.holder.value

        auto_switch = self.auto_switch

        proxied: bool | None | Unset
        if isinstance(self.proxied, Unset):
            proxied = UNSET
        else:
            proxied = self.proxied

        ssl_mode: None | str | Unset
        if isinstance(self.ssl_mode, Unset):
            ssl_mode = UNSET
        elif isinstance(self.ssl_mode, PartnerSiteMoveDnsSslModeType1):
            ssl_mode = self.ssl_mode.value
        elif isinstance(self.ssl_mode, PartnerSiteMoveDnsSslModeType2Type1):
            ssl_mode = self.ssl_mode.value
        elif isinstance(self.ssl_mode, PartnerSiteMoveDnsSslModeType3Type1):
            ssl_mode = self.ssl_mode.value
        else:
            ssl_mode = self.ssl_mode

        has_www = self.has_www

        nameservers: list[str] | Unset = UNSET
        if not isinstance(self.nameservers, Unset):
            nameservers = self.nameservers

        current: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.current, Unset):
            current = []
            for current_item_data in self.current:
                current_item = current_item_data.to_dict()
                current.append(current_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if holder is not UNSET:
            field_dict["holder"] = holder
        if auto_switch is not UNSET:
            field_dict["auto_switch"] = auto_switch
        if proxied is not UNSET:
            field_dict["proxied"] = proxied
        if ssl_mode is not UNSET:
            field_dict["ssl_mode"] = ssl_mode
        if has_www is not UNSET:
            field_dict["has_www"] = has_www
        if nameservers is not UNSET:
            field_dict["nameservers"] = nameservers
        if current is not UNSET:
            field_dict["current"] = current

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.partner_site_move_dns_current_item import PartnerSiteMoveDnsCurrentItem  # noqa: PLC0415

        d = dict(src_dict)
        _holder = d.pop("holder", UNSET)
        holder: PartnerSiteMoveDnsHolder | Unset
        if isinstance(_holder, Unset):
            holder = UNSET
        else:
            holder = PartnerSiteMoveDnsHolder(_holder)

        auto_switch = d.pop("auto_switch", UNSET)

        def _parse_proxied(data: object) -> bool | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(bool | None | Unset, data)

        proxied = _parse_proxied(d.pop("proxied", UNSET))

        def _parse_ssl_mode(
            data: object,
        ) -> (
            None
            | PartnerSiteMoveDnsSslModeType1
            | PartnerSiteMoveDnsSslModeType2Type1
            | PartnerSiteMoveDnsSslModeType3Type1
            | Unset
        ):
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                ssl_mode_type_1 = PartnerSiteMoveDnsSslModeType1(data)

                return ssl_mode_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            try:
                if not isinstance(data, str):
                    raise TypeError()
                ssl_mode_type_2_type_1 = PartnerSiteMoveDnsSslModeType2Type1(data)

                return ssl_mode_type_2_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            try:
                if not isinstance(data, str):
                    raise TypeError()
                ssl_mode_type_3_type_1 = PartnerSiteMoveDnsSslModeType3Type1(data)

                return ssl_mode_type_3_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(
                None
                | PartnerSiteMoveDnsSslModeType1
                | PartnerSiteMoveDnsSslModeType2Type1
                | PartnerSiteMoveDnsSslModeType3Type1
                | Unset,
                data,
            )

        ssl_mode = _parse_ssl_mode(d.pop("ssl_mode", UNSET))

        has_www = d.pop("has_www", UNSET)

        nameservers = cast(list[str], d.pop("nameservers", UNSET))

        _current = d.pop("current", UNSET)
        current: list[PartnerSiteMoveDnsCurrentItem] | Unset = UNSET
        if _current is not UNSET:
            current = []
            for current_item_data in _current:
                current_item = PartnerSiteMoveDnsCurrentItem.from_dict(current_item_data)

                current.append(current_item)

        partner_site_move_dns = cls(
            holder=holder,
            auto_switch=auto_switch,
            proxied=proxied,
            ssl_mode=ssl_mode,
            has_www=has_www,
            nameservers=nameservers,
            current=current,
        )

        partner_site_move_dns.additional_properties = d
        return partner_site_move_dns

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
