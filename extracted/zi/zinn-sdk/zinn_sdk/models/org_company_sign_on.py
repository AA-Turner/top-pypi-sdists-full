from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.org_company_sign_on_source import OrgCompanySignOnSource

if TYPE_CHECKING:
    from ..models.org_company_sign_on_offer_type_0 import OrgCompanySignOnOfferType0


T = TypeVar("T", bound="OrgCompanySignOn")


@_attrs_define
class OrgCompanySignOn:
    """
    Attributes:
        entitled (bool):
        source (OrgCompanySignOnSource):
        ends_at (datetime.datetime | None):
        offer (None | OrgCompanySignOnOfferType0):
    """

    entitled: bool
    source: OrgCompanySignOnSource
    ends_at: datetime.datetime | None
    offer: None | OrgCompanySignOnOfferType0
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.org_company_sign_on_offer_type_0 import OrgCompanySignOnOfferType0  # noqa: PLC0415

        entitled = self.entitled

        source = self.source.value

        ends_at: None | str
        if isinstance(self.ends_at, datetime.datetime):
            ends_at = self.ends_at.isoformat()
        else:
            ends_at = self.ends_at

        offer: dict[str, Any] | None
        if isinstance(self.offer, OrgCompanySignOnOfferType0):
            offer = self.offer.to_dict()
        else:
            offer = self.offer

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "entitled": entitled,
                "source": source,
                "ends_at": ends_at,
                "offer": offer,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.org_company_sign_on_offer_type_0 import OrgCompanySignOnOfferType0  # noqa: PLC0415

        d = dict(src_dict)
        entitled = d.pop("entitled")

        source = OrgCompanySignOnSource(d.pop("source"))

        def _parse_ends_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                ends_at_type_0 = datetime.datetime.fromisoformat(data)

                return ends_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        ends_at = _parse_ends_at(d.pop("ends_at"))

        def _parse_offer(data: object) -> None | OrgCompanySignOnOfferType0:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                offer_type_0 = OrgCompanySignOnOfferType0.from_dict(data)

                return offer_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | OrgCompanySignOnOfferType0, data)

        offer = _parse_offer(d.pop("offer"))

        org_company_sign_on = cls(
            entitled=entitled,
            source=source,
            ends_at=ends_at,
            offer=offer,
        )

        org_company_sign_on.additional_properties = d
        return org_company_sign_on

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
