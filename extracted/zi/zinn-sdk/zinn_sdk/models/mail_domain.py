from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define

from ..models.mail_domain_ineligible_reason_type_1 import MailDomainIneligibleReasonType1
from ..models.mail_domain_ineligible_reason_type_2_type_1 import MailDomainIneligibleReasonType2Type1
from ..models.mail_domain_ineligible_reason_type_3_type_1 import MailDomainIneligibleReasonType3Type1
from ..models.mail_domain_sources_item import MailDomainSourcesItem

if TYPE_CHECKING:
    from ..models.mail_domain_service import MailDomainService


T = TypeVar("T", bound="MailDomain")


@_attrs_define
class MailDomain:
    """
    Attributes:
        fqdn (str): The hostname
        org_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        sources (list[MailDomainSourcesItem]): Why this hostname is listed: `domain` (registered with us, connected or
            transferring in), `site` (a live site's primary domain), `mail` (it has an email service and neither of the
            others).
        site_id (None | UUID): The site whose primary domain this is, if any.
        domain_id (None | UUID): The domain record, if the hostname is a domain held with us.
        mail_service (MailDomainService | None): The email service on this hostname, or `null` when none is set up.
        eligible (bool): Whether email can be set up on this hostname.
        ineligible_reason (MailDomainIneligibleReasonType1 | MailDomainIneligibleReasonType2Type1 |
            MailDomainIneligibleReasonType3Type1 | None): Why not, when `eligible` is false. `platform_address`: the
            hostname is on our own preview or staging domain, which never receives email.
    """

    fqdn: str
    org_id: UUID
    sources: list[MailDomainSourcesItem]
    site_id: None | UUID
    domain_id: None | UUID
    mail_service: MailDomainService | None
    eligible: bool
    ineligible_reason: (
        MailDomainIneligibleReasonType1
        | MailDomainIneligibleReasonType2Type1
        | MailDomainIneligibleReasonType3Type1
        | None
    )

    def to_dict(self) -> dict[str, Any]:
        from ..models.mail_domain_service import MailDomainService  # noqa: PLC0415

        fqdn = self.fqdn

        org_id = str(self.org_id)

        sources = []
        for sources_item_data in self.sources:
            sources_item = sources_item_data.value
            sources.append(sources_item)

        site_id: None | str
        if isinstance(self.site_id, UUID):
            site_id = str(self.site_id)
        else:
            site_id = self.site_id

        domain_id: None | str
        if isinstance(self.domain_id, UUID):
            domain_id = str(self.domain_id)
        else:
            domain_id = self.domain_id

        mail_service: dict[str, Any] | None
        if isinstance(self.mail_service, MailDomainService):
            mail_service = self.mail_service.to_dict()
        else:
            mail_service = self.mail_service

        eligible = self.eligible

        ineligible_reason: None | str
        if isinstance(self.ineligible_reason, MailDomainIneligibleReasonType1):
            ineligible_reason = self.ineligible_reason.value
        elif isinstance(self.ineligible_reason, MailDomainIneligibleReasonType2Type1):
            ineligible_reason = self.ineligible_reason.value
        elif isinstance(self.ineligible_reason, MailDomainIneligibleReasonType3Type1):
            ineligible_reason = self.ineligible_reason.value
        else:
            ineligible_reason = self.ineligible_reason

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "fqdn": fqdn,
                "org_id": org_id,
                "sources": sources,
                "site_id": site_id,
                "domain_id": domain_id,
                "mail_service": mail_service,
                "eligible": eligible,
                "ineligible_reason": ineligible_reason,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.mail_domain_service import MailDomainService  # noqa: PLC0415

        d = dict(src_dict)
        fqdn = d.pop("fqdn")

        org_id = UUID(d.pop("org_id"))

        sources = []
        _sources = d.pop("sources")
        for sources_item_data in _sources:
            sources_item = MailDomainSourcesItem(sources_item_data)

            sources.append(sources_item)

        def _parse_site_id(data: object) -> None | UUID:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                site_id_type_0 = UUID(data)

                return site_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | UUID, data)

        site_id = _parse_site_id(d.pop("site_id"))

        def _parse_domain_id(data: object) -> None | UUID:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                domain_id_type_0 = UUID(data)

                return domain_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | UUID, data)

        domain_id = _parse_domain_id(d.pop("domain_id"))

        def _parse_mail_service(data: object) -> MailDomainService | None:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                mail_service_type_0 = MailDomainService.from_dict(data)

                return mail_service_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(MailDomainService | None, data)

        mail_service = _parse_mail_service(d.pop("mail_service"))

        eligible = d.pop("eligible")

        def _parse_ineligible_reason(
            data: object,
        ) -> (
            MailDomainIneligibleReasonType1
            | MailDomainIneligibleReasonType2Type1
            | MailDomainIneligibleReasonType3Type1
            | None
        ):
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                ineligible_reason_type_1 = MailDomainIneligibleReasonType1(data)

                return ineligible_reason_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            try:
                if not isinstance(data, str):
                    raise TypeError()
                ineligible_reason_type_2_type_1 = MailDomainIneligibleReasonType2Type1(data)

                return ineligible_reason_type_2_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            try:
                if not isinstance(data, str):
                    raise TypeError()
                ineligible_reason_type_3_type_1 = MailDomainIneligibleReasonType3Type1(data)

                return ineligible_reason_type_3_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(
                MailDomainIneligibleReasonType1
                | MailDomainIneligibleReasonType2Type1
                | MailDomainIneligibleReasonType3Type1
                | None,
                data,
            )

        ineligible_reason = _parse_ineligible_reason(d.pop("ineligible_reason"))

        mail_domain = cls(
            fqdn=fqdn,
            org_id=org_id,
            sources=sources,
            site_id=site_id,
            domain_id=domain_id,
            mail_service=mail_service,
            eligible=eligible,
            ineligible_reason=ineligible_reason,
        )

        return mail_domain
