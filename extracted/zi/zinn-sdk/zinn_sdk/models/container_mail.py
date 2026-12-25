from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.container_mail_reason import ContainerMailReason

if TYPE_CHECKING:
    from ..models.container_mail_mailboxes_item import ContainerMailMailboxesItem
    from ..models.container_mail_service_type_1 import ContainerMailServiceType1
    from ..models.container_mail_upgrade_to_type_1 import ContainerMailUpgradeToType1


T = TypeVar("T", bound="ContainerMail")


@_attrs_define
class ContainerMail:
    """The free mailbox on a paid Zinn® Deploy app's own domain.

    Attributes:
        included (bool):
        reason (ContainerMailReason): Why there is no mailbox yet (`""` when mail can be set up).
        mailboxes_included (int):
        mailbox_gb (int):
        upgrade_to (ContainerMailUpgradeToType1 | None):
        domains (list[str]):
        service (ContainerMailServiceType1 | None):
        mailboxes (list[ContainerMailMailboxesItem]):
    """

    included: bool
    reason: ContainerMailReason
    mailboxes_included: int
    mailbox_gb: int
    upgrade_to: ContainerMailUpgradeToType1 | None
    domains: list[str]
    service: ContainerMailServiceType1 | None
    mailboxes: list[ContainerMailMailboxesItem]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.container_mail_service_type_1 import ContainerMailServiceType1  # noqa: PLC0415
        from ..models.container_mail_upgrade_to_type_1 import ContainerMailUpgradeToType1  # noqa: PLC0415

        included = self.included

        reason = self.reason.value

        mailboxes_included = self.mailboxes_included

        mailbox_gb = self.mailbox_gb

        upgrade_to: dict[str, Any] | None
        if isinstance(self.upgrade_to, ContainerMailUpgradeToType1):
            upgrade_to = self.upgrade_to.to_dict()
        else:
            upgrade_to = self.upgrade_to

        domains = self.domains

        service: dict[str, Any] | None
        if isinstance(self.service, ContainerMailServiceType1):
            service = self.service.to_dict()
        else:
            service = self.service

        mailboxes = []
        for mailboxes_item_data in self.mailboxes:
            mailboxes_item = mailboxes_item_data.to_dict()
            mailboxes.append(mailboxes_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "included": included,
                "reason": reason,
                "mailboxes_included": mailboxes_included,
                "mailbox_gb": mailbox_gb,
                "upgrade_to": upgrade_to,
                "domains": domains,
                "service": service,
                "mailboxes": mailboxes,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.container_mail_mailboxes_item import ContainerMailMailboxesItem  # noqa: PLC0415
        from ..models.container_mail_service_type_1 import ContainerMailServiceType1  # noqa: PLC0415
        from ..models.container_mail_upgrade_to_type_1 import ContainerMailUpgradeToType1  # noqa: PLC0415

        d = dict(src_dict)
        included = d.pop("included")

        reason = ContainerMailReason(d.pop("reason"))

        mailboxes_included = d.pop("mailboxes_included")

        mailbox_gb = d.pop("mailbox_gb")

        def _parse_upgrade_to(data: object) -> ContainerMailUpgradeToType1 | None:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                upgrade_to_type_1 = ContainerMailUpgradeToType1.from_dict(data)

                return upgrade_to_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(ContainerMailUpgradeToType1 | None, data)

        upgrade_to = _parse_upgrade_to(d.pop("upgrade_to"))

        domains = cast(list[str], d.pop("domains"))

        def _parse_service(data: object) -> ContainerMailServiceType1 | None:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                service_type_1 = ContainerMailServiceType1.from_dict(data)

                return service_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(ContainerMailServiceType1 | None, data)

        service = _parse_service(d.pop("service"))

        mailboxes = []
        _mailboxes = d.pop("mailboxes")
        for mailboxes_item_data in _mailboxes:
            mailboxes_item = ContainerMailMailboxesItem.from_dict(mailboxes_item_data)

            mailboxes.append(mailboxes_item)

        container_mail = cls(
            included=included,
            reason=reason,
            mailboxes_included=mailboxes_included,
            mailbox_gb=mailbox_gb,
            upgrade_to=upgrade_to,
            domains=domains,
            service=service,
            mailboxes=mailboxes,
        )

        container_mail.additional_properties = d
        return container_mail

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
