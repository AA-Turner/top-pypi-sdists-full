from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.domain_contact import DomainContact


T = TypeVar("T", bound="DomainContactEnvelope")


@_attrs_define
class DomainContactEnvelope:
    """
    Attributes:
        contact (DomainContact | None):
        editable (bool): Whether this domain's registrar publishes a contact-update path. `false` on the Cloudflare
            route; the console renders the panel read-only rather than offering a control that answers 422.
    """

    contact: DomainContact | None
    editable: bool
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.domain_contact import DomainContact  # noqa: PLC0415

        contact: dict[str, Any] | None
        if isinstance(self.contact, DomainContact):
            contact = self.contact.to_dict()
        else:
            contact = self.contact

        editable = self.editable

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "contact": contact,
                "editable": editable,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.domain_contact import DomainContact  # noqa: PLC0415

        d = dict(src_dict)

        def _parse_contact(data: object) -> DomainContact | None:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                contact_type_0 = DomainContact.from_dict(data)

                return contact_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(DomainContact | None, data)

        contact = _parse_contact(d.pop("contact"))

        editable = d.pop("editable")

        domain_contact_envelope = cls(
            contact=contact,
            editable=editable,
        )

        domain_contact_envelope.additional_properties = d
        return domain_contact_envelope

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
