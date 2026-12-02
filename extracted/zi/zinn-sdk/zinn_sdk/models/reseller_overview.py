from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.reseller_overview_api import ResellerOverviewApi
    from ..models.reseller_overview_clients import ResellerOverviewClients
    from ..models.reseller_overview_commerce import ResellerOverviewCommerce
    from ..models.reseller_overview_dns import ResellerOverviewDns
    from ..models.reseller_overview_languages import ResellerOverviewLanguages
    from ..models.reseller_overview_mail import ResellerOverviewMail
    from ..models.reseller_overview_notifications import ResellerOverviewNotifications
    from ..models.reseller_overview_panel import ResellerOverviewPanel
    from ..models.reseller_overview_program import ResellerOverviewProgram
    from ..models.reseller_overview_support import ResellerOverviewSupport


T = TypeVar("T", bound="ResellerOverview")


@_attrs_define
class ResellerOverview:
    """
    Attributes:
        program (ResellerOverviewProgram):
        panel (ResellerOverviewPanel):
        mail (ResellerOverviewMail):
        dns (ResellerOverviewDns):
        api (ResellerOverviewApi):
        support (ResellerOverviewSupport):
        commerce (ResellerOverviewCommerce):
        languages (ResellerOverviewLanguages):
        notifications (ResellerOverviewNotifications):
        clients (ResellerOverviewClients):
    """

    program: ResellerOverviewProgram
    panel: ResellerOverviewPanel
    mail: ResellerOverviewMail
    dns: ResellerOverviewDns
    api: ResellerOverviewApi
    support: ResellerOverviewSupport
    commerce: ResellerOverviewCommerce
    languages: ResellerOverviewLanguages
    notifications: ResellerOverviewNotifications
    clients: ResellerOverviewClients
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        program = self.program.to_dict()

        panel = self.panel.to_dict()

        mail = self.mail.to_dict()

        dns = self.dns.to_dict()

        api = self.api.to_dict()

        support = self.support.to_dict()

        commerce = self.commerce.to_dict()

        languages = self.languages.to_dict()

        notifications = self.notifications.to_dict()

        clients = self.clients.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "program": program,
                "panel": panel,
                "mail": mail,
                "dns": dns,
                "api": api,
                "support": support,
                "commerce": commerce,
                "languages": languages,
                "notifications": notifications,
                "clients": clients,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.reseller_overview_api import ResellerOverviewApi  # noqa: PLC0415
        from ..models.reseller_overview_clients import ResellerOverviewClients  # noqa: PLC0415
        from ..models.reseller_overview_commerce import ResellerOverviewCommerce  # noqa: PLC0415
        from ..models.reseller_overview_dns import ResellerOverviewDns  # noqa: PLC0415
        from ..models.reseller_overview_languages import ResellerOverviewLanguages  # noqa: PLC0415
        from ..models.reseller_overview_mail import ResellerOverviewMail  # noqa: PLC0415
        from ..models.reseller_overview_notifications import ResellerOverviewNotifications  # noqa: PLC0415
        from ..models.reseller_overview_panel import ResellerOverviewPanel  # noqa: PLC0415
        from ..models.reseller_overview_program import ResellerOverviewProgram  # noqa: PLC0415
        from ..models.reseller_overview_support import ResellerOverviewSupport  # noqa: PLC0415

        d = dict(src_dict)
        program = ResellerOverviewProgram.from_dict(d.pop("program"))

        panel = ResellerOverviewPanel.from_dict(d.pop("panel"))

        mail = ResellerOverviewMail.from_dict(d.pop("mail"))

        dns = ResellerOverviewDns.from_dict(d.pop("dns"))

        api = ResellerOverviewApi.from_dict(d.pop("api"))

        support = ResellerOverviewSupport.from_dict(d.pop("support"))

        commerce = ResellerOverviewCommerce.from_dict(d.pop("commerce"))

        languages = ResellerOverviewLanguages.from_dict(d.pop("languages"))

        notifications = ResellerOverviewNotifications.from_dict(d.pop("notifications"))

        clients = ResellerOverviewClients.from_dict(d.pop("clients"))

        reseller_overview = cls(
            program=program,
            panel=panel,
            mail=mail,
            dns=dns,
            api=api,
            support=support,
            commerce=commerce,
            languages=languages,
            notifications=notifications,
            clients=clients,
        )

        reseller_overview.additional_properties = d
        return reseller_overview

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
