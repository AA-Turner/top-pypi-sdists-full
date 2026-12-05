from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.site_domain_pointing_www_type_0_state import SiteDomainPointingWwwType0State
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.site_domain_pointing_www_type_0_record import SiteDomainPointingWwwType0Record


T = TypeVar("T", bound="SiteDomainPointingWwwType0")


@_attrs_define
class SiteDomainPointingWwwType0:
    """Whether `www.<apex>` answers (P4-030 www hint). The apex alone decides "live"; this is the hint beside it. `ok`
    resolves; `missing` resolves nowhere and the customer adds `record` at their DNS provider; `adding` resolves nowhere
    and the zone is delegated to us, so the serving sweep publishes `record` itself; `unknown` has no reading yet;
    `elsewhere` resolves, but not where the apex does (straight at a box past the CDN the apex uses, or off the box the
    apex is on), so the customer replaces it with `record` (a CNAME to the apex, never a box address); `correcting` is
    `elsewhere` in a zone delegated to us where `www` answers only our own origin box, so the serving sweep replaces it
    with `record` itself (RECOVER r36). `dns_at_zinn` says whether that change is made in our DNS editor (the zone is
    delegated to us) or at the customer's DNS provider. Null when the name has no `www.` partner (a subdomain, or a
    `www.` primary).

        Attributes:
            host (str):  Example: www.example.com.
            state (SiteDomainPointingWwwType0State):
            record (SiteDomainPointingWwwType0Record):
            dns_at_zinn (bool | Unset):
    """

    host: str
    state: SiteDomainPointingWwwType0State
    record: SiteDomainPointingWwwType0Record
    dns_at_zinn: bool | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        host = self.host

        state = self.state.value

        record = self.record.to_dict()

        dns_at_zinn = self.dns_at_zinn

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "host": host,
                "state": state,
                "record": record,
            }
        )
        if dns_at_zinn is not UNSET:
            field_dict["dns_at_zinn"] = dns_at_zinn

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.site_domain_pointing_www_type_0_record import SiteDomainPointingWwwType0Record  # noqa: PLC0415

        d = dict(src_dict)
        host = d.pop("host")

        state = SiteDomainPointingWwwType0State(d.pop("state"))

        record = SiteDomainPointingWwwType0Record.from_dict(d.pop("record"))

        dns_at_zinn = d.pop("dns_at_zinn", UNSET)

        site_domain_pointing_www_type_0 = cls(
            host=host,
            state=state,
            record=record,
            dns_at_zinn=dns_at_zinn,
        )

        site_domain_pointing_www_type_0.additional_properties = d
        return site_domain_pointing_www_type_0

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
