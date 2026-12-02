from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.reseller_nameserver_glue import ResellerNameserverGlue


T = TypeVar("T", bound="ResellerNameservers")


@_attrs_define
class ResellerNameservers:
    """A reseller's own nameserver brand — the hostnames their clients' domains are delegated to, and whether those
    hostnames actually answer.

    ⛔ `serving` is a MEASUREMENT, not a claim. It turns on only when `/v1/reseller/nameservers/verify` has looked the
    hostnames up on the public internet and found them resolving to our anycast. Until then a client zone keeps the
    platform nameservers, because delegating a live domain to a nameserver with no glue takes that domain off the
    internet.

        Attributes:
            domain (str): The reseller's own domain, or `""` when they have not claimed one.
            hostnames (list[str]): Derived from `domain` — `ns1.acme-hosting.com`, `ns2.acme-hosting.com`. Two, because
                registries reject a single-nameserver delegation.
            glue (list[ResellerNameserverGlue]): The `A` records the reseller must register at THEIR registrar. Nothing we
                hold can create them: they are a registry operation on a domain we do not sponsor.
            serving (bool):
            status (str): One sentence from the last check, for the screen and for support.
            vendor (str): Which of our anycast DNS providers serves these hostnames.
            checked_at (datetime.datetime | None | Unset): When it was last CHECKED, whatever the outcome. `null` means
                nobody has looked — a different fact from "checked and not serving".
            checked (bool | Unset): Verify responses only. `false` means our resolver could not answer and **nothing was
                changed** — not that the glue is missing. The two send a reseller to opposite actions.
            supported_vendors (list[str] | Unset): The anycast providers that can serve a nameserver brand of your own.
    """

    domain: str
    hostnames: list[str]
    glue: list[ResellerNameserverGlue]
    serving: bool
    status: str
    vendor: str
    checked_at: datetime.datetime | None | Unset = UNSET
    checked: bool | Unset = UNSET
    supported_vendors: list[str] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        domain = self.domain

        hostnames = self.hostnames

        glue = []
        for glue_item_data in self.glue:
            glue_item = glue_item_data.to_dict()
            glue.append(glue_item)

        serving = self.serving

        status = self.status

        vendor = self.vendor

        checked_at: None | str | Unset
        if isinstance(self.checked_at, Unset):
            checked_at = UNSET
        elif isinstance(self.checked_at, datetime.datetime):
            checked_at = self.checked_at.isoformat()
        else:
            checked_at = self.checked_at

        checked = self.checked

        supported_vendors: list[str] | Unset = UNSET
        if not isinstance(self.supported_vendors, Unset):
            supported_vendors = self.supported_vendors

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "domain": domain,
                "hostnames": hostnames,
                "glue": glue,
                "serving": serving,
                "status": status,
                "vendor": vendor,
            }
        )
        if checked_at is not UNSET:
            field_dict["checked_at"] = checked_at
        if checked is not UNSET:
            field_dict["checked"] = checked
        if supported_vendors is not UNSET:
            field_dict["supported_vendors"] = supported_vendors

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.reseller_nameserver_glue import ResellerNameserverGlue  # noqa: PLC0415

        d = dict(src_dict)
        domain = d.pop("domain")

        hostnames = cast(list[str], d.pop("hostnames"))

        glue = []
        _glue = d.pop("glue")
        for glue_item_data in _glue:
            glue_item = ResellerNameserverGlue.from_dict(glue_item_data)

            glue.append(glue_item)

        serving = d.pop("serving")

        status = d.pop("status")

        vendor = d.pop("vendor")

        def _parse_checked_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                checked_at_type_0 = datetime.datetime.fromisoformat(data)

                return checked_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        checked_at = _parse_checked_at(d.pop("checked_at", UNSET))

        checked = d.pop("checked", UNSET)

        supported_vendors = cast(list[str], d.pop("supported_vendors", UNSET))

        reseller_nameservers = cls(
            domain=domain,
            hostnames=hostnames,
            glue=glue,
            serving=serving,
            status=status,
            vendor=vendor,
            checked_at=checked_at,
            checked=checked,
            supported_vendors=supported_vendors,
        )

        reseller_nameservers.additional_properties = d
        return reseller_nameservers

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
