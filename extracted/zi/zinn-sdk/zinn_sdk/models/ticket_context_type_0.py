from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

from ..models.ticket_context_type_0_product import TicketContextType0Product
from ..models.ticket_context_type_0_request_topic import TicketContextType0RequestTopic
from ..types import UNSET, Unset

T = TypeVar("T", bound="TicketContextType0")


@_attrs_define
class TicketContextType0:
    """Where in the product the customer was when they opened the ticket, filled in by the dashboard (Zinn® Ads "Report a
    problem" / "Suggest an improvement"). Free text from the customer's own session, shown to staff as-is; it grants
    nothing and is never resolved against another tenant's data. Null when the ticket was not opened from a product
    screen.

        Attributes:
            product (TicketContextType0Product | Unset):
            route (str | Unset):
            ad_account_id (str | Unset):
            connection_id (str | Unset):
            finding_id (str | Unset):
            server_id (str | Unset): The server the ticket is about, picked on the dashboard's "Which site or server". Read
                by staff and the support AI; never a grant of access.
            server_name (str | Unset):
            domain_id (str | Unset): The domain the ticket is about, picked on the New ticket form's per-topic picker for a
                domain or aged-domain topic. Read by staff and the support AI; never a grant of access.
            domain_name (str | Unset):
            invoice_id (str | Unset): The invoice a billing ticket is about, as picked on the form.
            invoice_number (str | Unset):
            migration_id (str | Unset): The site migration a migration ticket is about, as picked.
            migration_name (str | Unset):
            container_app_id (str | Unset): The Zinn® Deploy app a ticket is about, filled by the app page's "Open a support
                ticket" button. Evidence for staff and the support AI, never a grant.
            container_app_name (str | Unset):
            ad_account_name (str | Unset): The Zinn® Ads account's name, picked on the form beside its `connection_id`.
            request_topic (TicketContextType0RequestTopic | Unset): A `feature_request` ticket's topic: an integration, a
                new feature, an add-on, a bigger size of something we already sell, or something else.
            user_agent (str | Unset): A `bug_report` ticket's browser, as the dashboard read it.
    """

    product: TicketContextType0Product | Unset = UNSET
    route: str | Unset = UNSET
    ad_account_id: str | Unset = UNSET
    connection_id: str | Unset = UNSET
    finding_id: str | Unset = UNSET
    server_id: str | Unset = UNSET
    server_name: str | Unset = UNSET
    domain_id: str | Unset = UNSET
    domain_name: str | Unset = UNSET
    invoice_id: str | Unset = UNSET
    invoice_number: str | Unset = UNSET
    migration_id: str | Unset = UNSET
    migration_name: str | Unset = UNSET
    container_app_id: str | Unset = UNSET
    container_app_name: str | Unset = UNSET
    ad_account_name: str | Unset = UNSET
    request_topic: TicketContextType0RequestTopic | Unset = UNSET
    user_agent: str | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        product: str | Unset = UNSET
        if not isinstance(self.product, Unset):
            product = self.product.value

        route = self.route

        ad_account_id = self.ad_account_id

        connection_id = self.connection_id

        finding_id = self.finding_id

        server_id = self.server_id

        server_name = self.server_name

        domain_id = self.domain_id

        domain_name = self.domain_name

        invoice_id = self.invoice_id

        invoice_number = self.invoice_number

        migration_id = self.migration_id

        migration_name = self.migration_name

        container_app_id = self.container_app_id

        container_app_name = self.container_app_name

        ad_account_name = self.ad_account_name

        request_topic: str | Unset = UNSET
        if not isinstance(self.request_topic, Unset):
            request_topic = self.request_topic.value

        user_agent = self.user_agent

        field_dict: dict[str, Any] = {}

        field_dict.update({})
        if product is not UNSET:
            field_dict["product"] = product
        if route is not UNSET:
            field_dict["route"] = route
        if ad_account_id is not UNSET:
            field_dict["ad_account_id"] = ad_account_id
        if connection_id is not UNSET:
            field_dict["connection_id"] = connection_id
        if finding_id is not UNSET:
            field_dict["finding_id"] = finding_id
        if server_id is not UNSET:
            field_dict["server_id"] = server_id
        if server_name is not UNSET:
            field_dict["server_name"] = server_name
        if domain_id is not UNSET:
            field_dict["domain_id"] = domain_id
        if domain_name is not UNSET:
            field_dict["domain_name"] = domain_name
        if invoice_id is not UNSET:
            field_dict["invoice_id"] = invoice_id
        if invoice_number is not UNSET:
            field_dict["invoice_number"] = invoice_number
        if migration_id is not UNSET:
            field_dict["migration_id"] = migration_id
        if migration_name is not UNSET:
            field_dict["migration_name"] = migration_name
        if container_app_id is not UNSET:
            field_dict["container_app_id"] = container_app_id
        if container_app_name is not UNSET:
            field_dict["container_app_name"] = container_app_name
        if ad_account_name is not UNSET:
            field_dict["ad_account_name"] = ad_account_name
        if request_topic is not UNSET:
            field_dict["request_topic"] = request_topic
        if user_agent is not UNSET:
            field_dict["user_agent"] = user_agent

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        _product = d.pop("product", UNSET)
        product: TicketContextType0Product | Unset
        if isinstance(_product, Unset):
            product = UNSET
        else:
            product = TicketContextType0Product(_product)

        route = d.pop("route", UNSET)

        ad_account_id = d.pop("ad_account_id", UNSET)

        connection_id = d.pop("connection_id", UNSET)

        finding_id = d.pop("finding_id", UNSET)

        server_id = d.pop("server_id", UNSET)

        server_name = d.pop("server_name", UNSET)

        domain_id = d.pop("domain_id", UNSET)

        domain_name = d.pop("domain_name", UNSET)

        invoice_id = d.pop("invoice_id", UNSET)

        invoice_number = d.pop("invoice_number", UNSET)

        migration_id = d.pop("migration_id", UNSET)

        migration_name = d.pop("migration_name", UNSET)

        container_app_id = d.pop("container_app_id", UNSET)

        container_app_name = d.pop("container_app_name", UNSET)

        ad_account_name = d.pop("ad_account_name", UNSET)

        _request_topic = d.pop("request_topic", UNSET)
        request_topic: TicketContextType0RequestTopic | Unset
        if isinstance(_request_topic, Unset):
            request_topic = UNSET
        else:
            request_topic = TicketContextType0RequestTopic(_request_topic)

        user_agent = d.pop("user_agent", UNSET)

        ticket_context_type_0 = cls(
            product=product,
            route=route,
            ad_account_id=ad_account_id,
            connection_id=connection_id,
            finding_id=finding_id,
            server_id=server_id,
            server_name=server_name,
            domain_id=domain_id,
            domain_name=domain_name,
            invoice_id=invoice_id,
            invoice_number=invoice_number,
            migration_id=migration_id,
            migration_name=migration_name,
            container_app_id=container_app_id,
            container_app_name=container_app_name,
            ad_account_name=ad_account_name,
            request_topic=request_topic,
            user_agent=user_agent,
        )

        return ticket_context_type_0
