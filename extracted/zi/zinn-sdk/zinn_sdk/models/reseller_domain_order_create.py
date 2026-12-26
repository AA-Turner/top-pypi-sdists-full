from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.reseller_domain_order_create_kind import ResellerDomainOrderCreateKind
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.reseller_domain_order_create_registrant_type_0 import ResellerDomainOrderCreateRegistrantType0


T = TypeVar("T", bound="ResellerDomainOrderCreate")


@_attrs_define
class ResellerDomainOrderCreate:
    """
    Attributes:
        kind (ResellerDomainOrderCreateKind):
        sld (str): The label before the extension, e.g. `acme`.
        tld (str): The extension without the dot, e.g. `com`.
        years (int | Unset):  Default: 1.
        auth_code (str | Unset): The losing registrar's EPP code; required for a transfer, except a .uk name (Nominet
            transfers by registrar tag, no code).
        registrant (None | ResellerDomainOrderCreateRegistrantType0 | Unset): The domain owner block for a register or
            transfer.
    """

    kind: ResellerDomainOrderCreateKind
    sld: str
    tld: str
    years: int | Unset = 1
    auth_code: str | Unset = UNSET
    registrant: None | ResellerDomainOrderCreateRegistrantType0 | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.reseller_domain_order_create_registrant_type_0 import ResellerDomainOrderCreateRegistrantType0  # noqa: PLC0415

        kind = self.kind.value

        sld = self.sld

        tld = self.tld

        years = self.years

        auth_code = self.auth_code

        registrant: dict[str, Any] | None | Unset
        if isinstance(self.registrant, Unset):
            registrant = UNSET
        elif isinstance(self.registrant, ResellerDomainOrderCreateRegistrantType0):
            registrant = self.registrant.to_dict()
        else:
            registrant = self.registrant

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "kind": kind,
                "sld": sld,
                "tld": tld,
            }
        )
        if years is not UNSET:
            field_dict["years"] = years
        if auth_code is not UNSET:
            field_dict["auth_code"] = auth_code
        if registrant is not UNSET:
            field_dict["registrant"] = registrant

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.reseller_domain_order_create_registrant_type_0 import ResellerDomainOrderCreateRegistrantType0  # noqa: PLC0415

        d = dict(src_dict)
        kind = ResellerDomainOrderCreateKind(d.pop("kind"))

        sld = d.pop("sld")

        tld = d.pop("tld")

        years = d.pop("years", UNSET)

        auth_code = d.pop("auth_code", UNSET)

        def _parse_registrant(data: object) -> None | ResellerDomainOrderCreateRegistrantType0 | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                registrant_type_0 = ResellerDomainOrderCreateRegistrantType0.from_dict(data)

                return registrant_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | ResellerDomainOrderCreateRegistrantType0 | Unset, data)

        registrant = _parse_registrant(d.pop("registrant", UNSET))

        reseller_domain_order_create = cls(
            kind=kind,
            sld=sld,
            tld=tld,
            years=years,
            auth_code=auth_code,
            registrant=registrant,
        )

        reseller_domain_order_create.additional_properties = d
        return reseller_domain_order_create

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
