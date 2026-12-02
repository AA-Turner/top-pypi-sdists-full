from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.admin_showcase_entry_screenshot_state import AdminShowcaseEntryScreenshotState
from ..models.showcase_status import ShowcaseStatus

if TYPE_CHECKING:
    from ..models.admin_showcase_entry_contact import AdminShowcaseEntryContact


T = TypeVar("T", bound="AdminShowcaseEntry")


@_attrs_define
class AdminShowcaseEntry:
    """
    Attributes:
        id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        product (str):
        site_url (str):
        site_name (str):
        description (str):
        locale (str):
        status (ShowcaseStatus): `pending` waits for staff; `approved` is public once its screenshot is `ready`;
            `removed` was declined or taken down.
        contact (AdminShowcaseEntryContact):
        ticket_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        reference (None | str):
        consent_at (datetime.datetime):
        created_at (datetime.datetime):
        reviewed_at (datetime.datetime | None):
        screenshot_state (AdminShowcaseEntryScreenshotState):
        screenshot_error (None | str): Why the last screenshot failed.
        screenshot_url (None | str): Set while the entry is public.
        public (bool): Whether the product website shows it now.
    """

    id: UUID
    product: str
    site_url: str
    site_name: str
    description: str
    locale: str
    status: ShowcaseStatus
    contact: AdminShowcaseEntryContact
    ticket_id: UUID
    reference: None | str
    consent_at: datetime.datetime
    created_at: datetime.datetime
    reviewed_at: datetime.datetime | None
    screenshot_state: AdminShowcaseEntryScreenshotState
    screenshot_error: None | str
    screenshot_url: None | str
    public: bool
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        product = self.product

        site_url = self.site_url

        site_name = self.site_name

        description = self.description

        locale = self.locale

        status = self.status.value

        contact = self.contact.to_dict()

        ticket_id = str(self.ticket_id)

        reference: None | str
        reference = self.reference

        consent_at = self.consent_at.isoformat()

        created_at = self.created_at.isoformat()

        reviewed_at: None | str
        if isinstance(self.reviewed_at, datetime.datetime):
            reviewed_at = self.reviewed_at.isoformat()
        else:
            reviewed_at = self.reviewed_at

        screenshot_state = self.screenshot_state.value

        screenshot_error: None | str
        screenshot_error = self.screenshot_error

        screenshot_url: None | str
        screenshot_url = self.screenshot_url

        public = self.public

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "product": product,
                "site_url": site_url,
                "site_name": site_name,
                "description": description,
                "locale": locale,
                "status": status,
                "contact": contact,
                "ticket_id": ticket_id,
                "reference": reference,
                "consent_at": consent_at,
                "created_at": created_at,
                "reviewed_at": reviewed_at,
                "screenshot_state": screenshot_state,
                "screenshot_error": screenshot_error,
                "screenshot_url": screenshot_url,
                "public": public,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.admin_showcase_entry_contact import AdminShowcaseEntryContact  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        product = d.pop("product")

        site_url = d.pop("site_url")

        site_name = d.pop("site_name")

        description = d.pop("description")

        locale = d.pop("locale")

        status = ShowcaseStatus(d.pop("status"))

        contact = AdminShowcaseEntryContact.from_dict(d.pop("contact"))

        ticket_id = UUID(d.pop("ticket_id"))

        def _parse_reference(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        reference = _parse_reference(d.pop("reference"))

        consent_at = datetime.datetime.fromisoformat(d.pop("consent_at"))

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        def _parse_reviewed_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                reviewed_at_type_0 = datetime.datetime.fromisoformat(data)

                return reviewed_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        reviewed_at = _parse_reviewed_at(d.pop("reviewed_at"))

        screenshot_state = AdminShowcaseEntryScreenshotState(d.pop("screenshot_state"))

        def _parse_screenshot_error(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        screenshot_error = _parse_screenshot_error(d.pop("screenshot_error"))

        def _parse_screenshot_url(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        screenshot_url = _parse_screenshot_url(d.pop("screenshot_url"))

        public = d.pop("public")

        admin_showcase_entry = cls(
            id=id,
            product=product,
            site_url=site_url,
            site_name=site_name,
            description=description,
            locale=locale,
            status=status,
            contact=contact,
            ticket_id=ticket_id,
            reference=reference,
            consent_at=consent_at,
            created_at=created_at,
            reviewed_at=reviewed_at,
            screenshot_state=screenshot_state,
            screenshot_error=screenshot_error,
            screenshot_url=screenshot_url,
            public=public,
        )

        admin_showcase_entry.additional_properties = d
        return admin_showcase_entry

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
