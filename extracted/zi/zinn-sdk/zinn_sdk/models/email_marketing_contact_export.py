from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.email_marketing_contact_export_flows_item import EmailMarketingContactExportFlowsItem
    from ..models.email_marketing_contact_profile_consents_item import EmailMarketingContactProfileConsentsItem
    from ..models.email_marketing_contact_profile_contact import EmailMarketingContactProfileContact
    from ..models.email_marketing_contact_profile_deliveries_item import EmailMarketingContactProfileDeliveriesItem
    from ..models.email_marketing_contact_profile_lists_item import EmailMarketingContactProfileListsItem
    from ..models.email_marketing_tag_ref import EmailMarketingTagRef


T = TypeVar("T", bound="EmailMarketingContactExport")


@_attrs_define
class EmailMarketingContactExport:
    """
    Attributes:
        contact (EmailMarketingContactProfileContact):
        lists (list[EmailMarketingContactProfileListsItem]):
        tags (list[EmailMarketingTagRef]):
        consents (list[EmailMarketingContactProfileConsentsItem]):
        deliveries (list[EmailMarketingContactProfileDeliveriesItem]):
        exported_at (datetime.datetime):
        flows (list[EmailMarketingContactExportFlowsItem]):
    """

    contact: EmailMarketingContactProfileContact
    lists: list[EmailMarketingContactProfileListsItem]
    tags: list[EmailMarketingTagRef]
    consents: list[EmailMarketingContactProfileConsentsItem]
    deliveries: list[EmailMarketingContactProfileDeliveriesItem]
    exported_at: datetime.datetime
    flows: list[EmailMarketingContactExportFlowsItem]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        contact = self.contact.to_dict()

        lists = []
        for lists_item_data in self.lists:
            lists_item = lists_item_data.to_dict()
            lists.append(lists_item)

        tags = []
        for tags_item_data in self.tags:
            tags_item = tags_item_data.to_dict()
            tags.append(tags_item)

        consents = []
        for consents_item_data in self.consents:
            consents_item = consents_item_data.to_dict()
            consents.append(consents_item)

        deliveries = []
        for deliveries_item_data in self.deliveries:
            deliveries_item = deliveries_item_data.to_dict()
            deliveries.append(deliveries_item)

        exported_at = self.exported_at.isoformat()

        flows = []
        for flows_item_data in self.flows:
            flows_item = flows_item_data.to_dict()
            flows.append(flows_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "contact": contact,
                "lists": lists,
                "tags": tags,
                "consents": consents,
                "deliveries": deliveries,
                "exported_at": exported_at,
                "flows": flows,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.email_marketing_contact_export_flows_item import EmailMarketingContactExportFlowsItem  # noqa: PLC0415
        from ..models.email_marketing_contact_profile_consents_item import EmailMarketingContactProfileConsentsItem  # noqa: PLC0415
        from ..models.email_marketing_contact_profile_contact import EmailMarketingContactProfileContact  # noqa: PLC0415
        from ..models.email_marketing_contact_profile_deliveries_item import EmailMarketingContactProfileDeliveriesItem  # noqa: PLC0415
        from ..models.email_marketing_contact_profile_lists_item import EmailMarketingContactProfileListsItem  # noqa: PLC0415
        from ..models.email_marketing_tag_ref import EmailMarketingTagRef  # noqa: PLC0415

        d = dict(src_dict)
        contact = EmailMarketingContactProfileContact.from_dict(d.pop("contact"))

        lists = []
        _lists = d.pop("lists")
        for lists_item_data in _lists:
            lists_item = EmailMarketingContactProfileListsItem.from_dict(lists_item_data)

            lists.append(lists_item)

        tags = []
        _tags = d.pop("tags")
        for tags_item_data in _tags:
            tags_item = EmailMarketingTagRef.from_dict(tags_item_data)

            tags.append(tags_item)

        consents = []
        _consents = d.pop("consents")
        for consents_item_data in _consents:
            consents_item = EmailMarketingContactProfileConsentsItem.from_dict(consents_item_data)

            consents.append(consents_item)

        deliveries = []
        _deliveries = d.pop("deliveries")
        for deliveries_item_data in _deliveries:
            deliveries_item = EmailMarketingContactProfileDeliveriesItem.from_dict(deliveries_item_data)

            deliveries.append(deliveries_item)

        exported_at = datetime.datetime.fromisoformat(d.pop("exported_at"))

        flows = []
        _flows = d.pop("flows")
        for flows_item_data in _flows:
            flows_item = EmailMarketingContactExportFlowsItem.from_dict(flows_item_data)

            flows.append(flows_item)

        email_marketing_contact_export = cls(
            contact=contact,
            lists=lists,
            tags=tags,
            consents=consents,
            deliveries=deliveries,
            exported_at=exported_at,
            flows=flows,
        )

        email_marketing_contact_export.additional_properties = d
        return email_marketing_contact_export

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
