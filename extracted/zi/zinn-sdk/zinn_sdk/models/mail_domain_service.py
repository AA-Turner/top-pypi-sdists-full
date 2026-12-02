from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define

from ..models.mail_provider import MailProvider
from ..models.mail_service_status import MailServiceStatus
from ..types import UNSET, Unset

T = TypeVar("T", bound="MailDomainService")


@_attrs_define
class MailDomainService:
    """
    Attributes:
        id (UUID):
        status (MailServiceStatus): A mail service's lifecycle state.
        provider (MailProvider): Which provider serves a domain's mail. `custom` is **the reseller's own provider**
            (W40-MAIL, owner ruling 2026-09-06): a white-label reseller sells mail they buy elsewhere, declares its MX / SPF
            / DKIM / autodiscover / client hostnames in `MailProviderConfig`, and we publish exactly that. Nothing is
            defaulted for it.
        shown_status (str | Unset): The status a customer is shown; see `MailService.shown_status` (P4-066).
    """

    id: UUID
    status: MailServiceStatus
    provider: MailProvider
    shown_status: str | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        status = self.status.value

        provider = self.provider.value

        shown_status = self.shown_status

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "id": id,
                "status": status,
                "provider": provider,
            }
        )
        if shown_status is not UNSET:
            field_dict["shown_status"] = shown_status

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        status = MailServiceStatus(d.pop("status"))

        provider = MailProvider(d.pop("provider"))

        shown_status = d.pop("shown_status", UNSET)

        mail_domain_service = cls(
            id=id,
            status=status,
            provider=provider,
            shown_status=shown_status,
        )

        return mail_domain_service
