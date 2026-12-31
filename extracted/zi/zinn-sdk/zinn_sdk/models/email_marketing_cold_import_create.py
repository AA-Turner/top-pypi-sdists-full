from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.email_marketing_cold_import_create_source import EmailMarketingColdImportCreateSource
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.email_marketing_cold_lead_row import EmailMarketingColdLeadRow


T = TypeVar("T", bound="EmailMarketingColdImportCreate")


@_attrs_define
class EmailMarketingColdImportCreate:
    """
    Attributes:
        leads (list[EmailMarketingColdLeadRow]):
        attested (bool | Unset): Must be true (else 400); confirms the attestation statement shown by the overview. Not
            used with `source` `gmail_addon`, where `receiver_agreed` takes its place.
        source_name (str | Unset):
        source (EmailMarketingColdImportCreateSource | Unset): `gmail_addon` for people saved from an open Gmail
            message. New leads of such an import are in no sequence until the customer confirms that they agreed, and are
            never shared with the lead pool. A `source_name` of `Gmail` counts the same. Default:
            EmailMarketingColdImportCreateSource.VALUE_0.
        receiver_agreed (bool | Unset): Only with `source` `gmail_addon`: the customer confirms that every person in
            this import agreed to receive their emails. Left off, the leads are saved but no sequence writes to them.
            Default: False.
        share_to_pool (bool | Unset): CB-D3: share these business contacts with the shared lead pool. Off unless the
            customer ticks it; needs `pool_basis_attested` (else 400 coldPoolBasis). The pool never shows which customer
            shared a contact. Default: False.
        pool_basis_attested (bool | Unset): Must be true with `share_to_pool`; confirms the overview's
            `pool_attestation`. Default: False.
        pool_labels (list[str] | Unset): Up to five labels for the shared contacts (stored lower-case, de-duplicated).
    """

    leads: list[EmailMarketingColdLeadRow]
    attested: bool | Unset = UNSET
    source_name: str | Unset = UNSET
    source: EmailMarketingColdImportCreateSource | Unset = EmailMarketingColdImportCreateSource.VALUE_0
    receiver_agreed: bool | Unset = False
    share_to_pool: bool | Unset = False
    pool_basis_attested: bool | Unset = False
    pool_labels: list[str] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        leads = []
        for leads_item_data in self.leads:
            leads_item = leads_item_data.to_dict()
            leads.append(leads_item)

        attested = self.attested

        source_name = self.source_name

        source: str | Unset = UNSET
        if not isinstance(self.source, Unset):
            source = self.source.value

        receiver_agreed = self.receiver_agreed

        share_to_pool = self.share_to_pool

        pool_basis_attested = self.pool_basis_attested

        pool_labels: list[str] | Unset = UNSET
        if not isinstance(self.pool_labels, Unset):
            pool_labels = self.pool_labels

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "leads": leads,
            }
        )
        if attested is not UNSET:
            field_dict["attested"] = attested
        if source_name is not UNSET:
            field_dict["source_name"] = source_name
        if source is not UNSET:
            field_dict["source"] = source
        if receiver_agreed is not UNSET:
            field_dict["receiver_agreed"] = receiver_agreed
        if share_to_pool is not UNSET:
            field_dict["share_to_pool"] = share_to_pool
        if pool_basis_attested is not UNSET:
            field_dict["pool_basis_attested"] = pool_basis_attested
        if pool_labels is not UNSET:
            field_dict["pool_labels"] = pool_labels

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.email_marketing_cold_lead_row import EmailMarketingColdLeadRow  # noqa: PLC0415

        d = dict(src_dict)
        leads = []
        _leads = d.pop("leads")
        for leads_item_data in _leads:
            leads_item = EmailMarketingColdLeadRow.from_dict(leads_item_data)

            leads.append(leads_item)

        attested = d.pop("attested", UNSET)

        source_name = d.pop("source_name", UNSET)

        _source = d.pop("source", UNSET)
        source: EmailMarketingColdImportCreateSource | Unset
        if isinstance(_source, Unset):
            source = UNSET
        else:
            source = EmailMarketingColdImportCreateSource(_source)

        receiver_agreed = d.pop("receiver_agreed", UNSET)

        share_to_pool = d.pop("share_to_pool", UNSET)

        pool_basis_attested = d.pop("pool_basis_attested", UNSET)

        pool_labels = cast(list[str], d.pop("pool_labels", UNSET))

        email_marketing_cold_import_create = cls(
            leads=leads,
            attested=attested,
            source_name=source_name,
            source=source,
            receiver_agreed=receiver_agreed,
            share_to_pool=share_to_pool,
            pool_basis_attested=pool_basis_attested,
            pool_labels=pool_labels,
        )

        email_marketing_cold_import_create.additional_properties = d
        return email_marketing_cold_import_create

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
