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
    problem" / "Suggest an improvement", docs/1006). Free text from the customer's own session, shown to staff as-is; it
    grants nothing and is never resolved against another tenant's data. Null when the ticket was not opened from a
    product screen.

        Attributes:
            product (TicketContextType0Product | Unset):
            route (str | Unset):
            ad_account_id (str | Unset):
            connection_id (str | Unset):
            finding_id (str | Unset):
            server_id (str | Unset): The server the ticket is about, picked on the dashboard's "Which site or server"
                (P2-145). Read by staff and the support AI; never a grant of access.
            server_name (str | Unset):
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
            request_topic=request_topic,
            user_agent=user_agent,
        )

        return ticket_context_type_0
