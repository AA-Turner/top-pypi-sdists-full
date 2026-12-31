from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.email_marketing_cold_lead_verification import EmailMarketingColdLeadVerification
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.email_marketing_cold_lead_attributes import EmailMarketingColdLeadAttributes


T = TypeVar("T", bound="EmailMarketingColdLead")


@_attrs_define
class EmailMarketingColdLead:
    """
    Attributes:
        id (UUID):
        email (str):
        domain (str):
        country (str): ISO 3166-1 alpha-2, or ZZ for unknown.
        created_at (datetime.datetime):
        first_name (str | Unset):
        last_name (str | Unset):
        company (str | Unset):
        title (str | Unset):
        attributes (EmailMarketingColdLeadAttributes | Unset):
        import_id (None | Unset | UUID):
        verification (EmailMarketingColdLeadVerification | Unset): The address check with the org's own ZeroBounce key.
            Empty = not checked yet; unchecked = asked, the vendor gave no verdict. An invalid lead is never sent to.
        verified_at (datetime.datetime | None | Unset):
        agreement_required (bool | Unset): The lead was saved from an email message in Gmail. No sequence writes to it
            until `agreed_at` is set.
        agreed_at (datetime.datetime | None | Unset): When the customer confirmed that this person agreed to receive
            emails.
    """

    id: UUID
    email: str
    domain: str
    country: str
    created_at: datetime.datetime
    first_name: str | Unset = UNSET
    last_name: str | Unset = UNSET
    company: str | Unset = UNSET
    title: str | Unset = UNSET
    attributes: EmailMarketingColdLeadAttributes | Unset = UNSET
    import_id: None | Unset | UUID = UNSET
    verification: EmailMarketingColdLeadVerification | Unset = UNSET
    verified_at: datetime.datetime | None | Unset = UNSET
    agreement_required: bool | Unset = UNSET
    agreed_at: datetime.datetime | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        email = self.email

        domain = self.domain

        country = self.country

        created_at = self.created_at.isoformat()

        first_name = self.first_name

        last_name = self.last_name

        company = self.company

        title = self.title

        attributes: dict[str, Any] | Unset = UNSET
        if not isinstance(self.attributes, Unset):
            attributes = self.attributes.to_dict()

        import_id: None | str | Unset
        if isinstance(self.import_id, Unset):
            import_id = UNSET
        elif isinstance(self.import_id, UUID):
            import_id = str(self.import_id)
        else:
            import_id = self.import_id

        verification: str | Unset = UNSET
        if not isinstance(self.verification, Unset):
            verification = self.verification.value

        verified_at: None | str | Unset
        if isinstance(self.verified_at, Unset):
            verified_at = UNSET
        elif isinstance(self.verified_at, datetime.datetime):
            verified_at = self.verified_at.isoformat()
        else:
            verified_at = self.verified_at

        agreement_required = self.agreement_required

        agreed_at: None | str | Unset
        if isinstance(self.agreed_at, Unset):
            agreed_at = UNSET
        elif isinstance(self.agreed_at, datetime.datetime):
            agreed_at = self.agreed_at.isoformat()
        else:
            agreed_at = self.agreed_at

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "email": email,
                "domain": domain,
                "country": country,
                "created_at": created_at,
            }
        )
        if first_name is not UNSET:
            field_dict["first_name"] = first_name
        if last_name is not UNSET:
            field_dict["last_name"] = last_name
        if company is not UNSET:
            field_dict["company"] = company
        if title is not UNSET:
            field_dict["title"] = title
        if attributes is not UNSET:
            field_dict["attributes"] = attributes
        if import_id is not UNSET:
            field_dict["import_id"] = import_id
        if verification is not UNSET:
            field_dict["verification"] = verification
        if verified_at is not UNSET:
            field_dict["verified_at"] = verified_at
        if agreement_required is not UNSET:
            field_dict["agreement_required"] = agreement_required
        if agreed_at is not UNSET:
            field_dict["agreed_at"] = agreed_at

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.email_marketing_cold_lead_attributes import EmailMarketingColdLeadAttributes  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        email = d.pop("email")

        domain = d.pop("domain")

        country = d.pop("country")

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        first_name = d.pop("first_name", UNSET)

        last_name = d.pop("last_name", UNSET)

        company = d.pop("company", UNSET)

        title = d.pop("title", UNSET)

        _attributes = d.pop("attributes", UNSET)
        attributes: EmailMarketingColdLeadAttributes | Unset
        if isinstance(_attributes, Unset):
            attributes = UNSET
        else:
            attributes = EmailMarketingColdLeadAttributes.from_dict(_attributes)

        def _parse_import_id(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                import_id_type_0 = UUID(data)

                return import_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        import_id = _parse_import_id(d.pop("import_id", UNSET))

        _verification = d.pop("verification", UNSET)
        verification: EmailMarketingColdLeadVerification | Unset
        if isinstance(_verification, Unset):
            verification = UNSET
        else:
            verification = EmailMarketingColdLeadVerification(_verification)

        def _parse_verified_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                verified_at_type_0 = datetime.datetime.fromisoformat(data)

                return verified_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        verified_at = _parse_verified_at(d.pop("verified_at", UNSET))

        agreement_required = d.pop("agreement_required", UNSET)

        def _parse_agreed_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                agreed_at_type_0 = datetime.datetime.fromisoformat(data)

                return agreed_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        agreed_at = _parse_agreed_at(d.pop("agreed_at", UNSET))

        email_marketing_cold_lead = cls(
            id=id,
            email=email,
            domain=domain,
            country=country,
            created_at=created_at,
            first_name=first_name,
            last_name=last_name,
            company=company,
            title=title,
            attributes=attributes,
            import_id=import_id,
            verification=verification,
            verified_at=verified_at,
            agreement_required=agreement_required,
            agreed_at=agreed_at,
        )

        email_marketing_cold_lead.additional_properties = d
        return email_marketing_cold_lead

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
