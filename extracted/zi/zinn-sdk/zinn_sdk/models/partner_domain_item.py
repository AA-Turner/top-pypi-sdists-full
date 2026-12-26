from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.partner_domain_item_destination import PartnerDomainItemDestination
from ..models.partner_domain_item_kind import PartnerDomainItemKind
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.registry_data import RegistryData


T = TypeVar("T", bound="PartnerDomainItem")


@_attrs_define
class PartnerDomainItem:
    """One domain to buy: a registration (the default) or a transfer-in of a name the customer already holds at another
    registrar. A registration needs `availability_token`; a transfer needs `auth_code`, is for one year, and is refused
    with the preflight's reason when `POST /v1/domains/transfer/preflight` would call it ineligible. A transfer is
    priced from the same transfer price that preflight quotes.

        Attributes:
            fqdn (str):
            kind (PartnerDomainItemKind | Unset): What the line buys. Absent means a registration. `aged_domain` buys a
                domain from the aged-domain catalogue (`fqdn` must be its name; name it in `aged_domain_id` and choose
                `destination`). Run `POST /v1/marketplace/aged-domains/{id}/check` first: a domain the supplier has not
                confirmed in the last few minutes is refused (`422`, `details[0].code` `AGED_CHECK_REQUIRED`); `AGED_SOLD` /
                `AGED_HELD` mean it is gone or held for another buyer. With `settlement: partner` it is owed on the partner's
                internal statement as an `aged_domain` line, never charged to a card. `local_presence_addon` buys the registry's
                local presence (trustee) service for a name already ordered and HELD because the registry wants an owner in its
                own country (`lines[].waiting_for_local_presence` on `getPartnerDomainOrder`): name that line in `held_line_id`.
                Its years are the held line's; paying for it releases the held registration. Default:
                PartnerDomainItemKind.DOMAIN_REGISTER.
            local_presence (bool | Unset): On a registration or transfer: also buy the registry's local presence (trustee)
                service for this domain, for the same years, so a customer outside the registry's country can own it
                (`getTldRequirements` -> `local_presence_addon` gives the price, and whether it is for companies only). Refused
                (`422`) when the customer's owner already qualifies or no service is sold. Promo codes never apply to it.
                Default: False.
            aged_domain_id (UUID | Unset): With `kind: aged_domain` only: the catalogue row (`GET /v1/marketplace/aged-
                domains`). A row whose name is not `fqdn` is refused (`422`, `aged_domain_mismatch`).
            destination (PartnerDomainItemDestination | Unset): With `kind: aged_domain` only (required). `managed` (and the
                only kind for a `.id` name, which any other kind is switched to): held for the customer in our managed account
                and renewed by us. `zinn`: the domain is transferred into the Zinn Digital® account of the customer LINKED to
                this `externalId` (it shows in their My domains), and the order carries an `aged_domain_transfer` line at our
                standard transfer price for that ending. `code`: the transfer code is sent, no fee. A TLD we hold no transfer
                price for is switched to `code`.
            held_line_id (UUID | Unset): With `kind: local_presence_addon` only: the `line_id` of this customer's held order
                line.
            period_years (int | Unset): Years to register. A transfer must be `1`. Default: 1.
            privacy (bool | Unset):  Default: True.
            auto_renew (bool | Unset):  Default: True.
            availability_token (str | Unset): The token `/v1/domains/search` issued for this exact name. Required for a
                registration, and re-verified server-side — it proves the name was free, it never sets the price. Not used for a
                transfer.
            auth_code (str | Unset): The authorisation (EPP) code from the registrar the domain is held at. Required for a
                transfer, except a `.uk` name (Nominet transfers by registrar tag, no code). Write-only: it is kept in the
                secret store, never stored with the order and never returned.
            registry_data (RegistryData | Unset): The fields one domain's registry demands, keyed by
                `TldRequirementField.key`; values are strings (`"1"` accepts a `check` field, dates are `YYYY-MM-DD`). Never
                returned.
    """

    fqdn: str
    kind: PartnerDomainItemKind | Unset = PartnerDomainItemKind.DOMAIN_REGISTER
    local_presence: bool | Unset = False
    aged_domain_id: UUID | Unset = UNSET
    destination: PartnerDomainItemDestination | Unset = UNSET
    held_line_id: UUID | Unset = UNSET
    period_years: int | Unset = 1
    privacy: bool | Unset = True
    auto_renew: bool | Unset = True
    availability_token: str | Unset = UNSET
    auth_code: str | Unset = UNSET
    registry_data: RegistryData | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        fqdn = self.fqdn

        kind: str | Unset = UNSET
        if not isinstance(self.kind, Unset):
            kind = self.kind.value

        local_presence = self.local_presence

        aged_domain_id: str | Unset = UNSET
        if not isinstance(self.aged_domain_id, Unset):
            aged_domain_id = str(self.aged_domain_id)

        destination: str | Unset = UNSET
        if not isinstance(self.destination, Unset):
            destination = self.destination.value

        held_line_id: str | Unset = UNSET
        if not isinstance(self.held_line_id, Unset):
            held_line_id = str(self.held_line_id)

        period_years = self.period_years

        privacy = self.privacy

        auto_renew = self.auto_renew

        availability_token = self.availability_token

        auth_code = self.auth_code

        registry_data: dict[str, Any] | Unset = UNSET
        if not isinstance(self.registry_data, Unset):
            registry_data = self.registry_data.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "fqdn": fqdn,
            }
        )
        if kind is not UNSET:
            field_dict["kind"] = kind
        if local_presence is not UNSET:
            field_dict["local_presence"] = local_presence
        if aged_domain_id is not UNSET:
            field_dict["aged_domain_id"] = aged_domain_id
        if destination is not UNSET:
            field_dict["destination"] = destination
        if held_line_id is not UNSET:
            field_dict["held_line_id"] = held_line_id
        if period_years is not UNSET:
            field_dict["period_years"] = period_years
        if privacy is not UNSET:
            field_dict["privacy"] = privacy
        if auto_renew is not UNSET:
            field_dict["auto_renew"] = auto_renew
        if availability_token is not UNSET:
            field_dict["availability_token"] = availability_token
        if auth_code is not UNSET:
            field_dict["auth_code"] = auth_code
        if registry_data is not UNSET:
            field_dict["registry_data"] = registry_data

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.registry_data import RegistryData  # noqa: PLC0415

        d = dict(src_dict)
        fqdn = d.pop("fqdn")

        _kind = d.pop("kind", UNSET)
        kind: PartnerDomainItemKind | Unset
        if isinstance(_kind, Unset):
            kind = UNSET
        else:
            kind = PartnerDomainItemKind(_kind)

        local_presence = d.pop("local_presence", UNSET)

        _aged_domain_id = d.pop("aged_domain_id", UNSET)
        aged_domain_id: UUID | Unset
        if isinstance(_aged_domain_id, Unset):
            aged_domain_id = UNSET
        else:
            aged_domain_id = UUID(_aged_domain_id)

        _destination = d.pop("destination", UNSET)
        destination: PartnerDomainItemDestination | Unset
        if isinstance(_destination, Unset):
            destination = UNSET
        else:
            destination = PartnerDomainItemDestination(_destination)

        _held_line_id = d.pop("held_line_id", UNSET)
        held_line_id: UUID | Unset
        if isinstance(_held_line_id, Unset):
            held_line_id = UNSET
        else:
            held_line_id = UUID(_held_line_id)

        period_years = d.pop("period_years", UNSET)

        privacy = d.pop("privacy", UNSET)

        auto_renew = d.pop("auto_renew", UNSET)

        availability_token = d.pop("availability_token", UNSET)

        auth_code = d.pop("auth_code", UNSET)

        _registry_data = d.pop("registry_data", UNSET)
        registry_data: RegistryData | Unset
        if isinstance(_registry_data, Unset):
            registry_data = UNSET
        else:
            registry_data = RegistryData.from_dict(_registry_data)

        partner_domain_item = cls(
            fqdn=fqdn,
            kind=kind,
            local_presence=local_presence,
            aged_domain_id=aged_domain_id,
            destination=destination,
            held_line_id=held_line_id,
            period_years=period_years,
            privacy=privacy,
            auto_renew=auto_renew,
            availability_token=availability_token,
            auth_code=auth_code,
            registry_data=registry_data,
        )

        partner_domain_item.additional_properties = d
        return partner_domain_item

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
