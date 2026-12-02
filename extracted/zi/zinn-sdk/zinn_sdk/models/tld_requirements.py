from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.tld_requirements_entity import TldRequirementsEntity
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.tld_local_presence_addon import TldLocalPresenceAddon
    from ..models.tld_requirement_field import TldRequirementField


T = TypeVar("T", bound="TldRequirements")


@_attrs_define
class TldRequirements:
    """
    Attributes:
        tld (str):
        known (bool): False when the registry's requirements could not be read — checkout then refuses the extension
            rather than selling it on a guess.
        orderable (bool): False for an extension sold only by hand.
        manual_reason (str): Why an extension cannot be ordered online (`documents_required`, `registry_token_required`,
            `professional_licence_required`, `registry_closed_to_new_registrations`, `local_presence_required`, …), or
            empty.
        countries (list[str]): Registrant countries the registry accepts (ISO 3166-1 alpha-2); empty means any.
        entity (TldRequirementsEntity):
        state_required (bool):
        full_name_required (bool): Full first and last name
        local_presence_service (bool): A free local-presence service is used for a registrant outside `countries`.
        fields (list[TldRequirementField]):
        source_url (str): The registrar's documentation the rule was read from.
        source_updated (str): When that documentation was last updated.
        owner_local (list[str] | Unset): Countries the registry demands the OWNER have an address in (ISO 3166-1
            alpha-2), enforced on a register and on a transfer that replaces the holder; empty when there is no such demand.
        local_presence_addon (None | TldLocalPresenceAddon | Unset): LOCALPRES1114 (docs/1343). The paid local-presence
            (trustee) add-on, when the registrar sells one for this extension and a priced row exists: buy it as a cart line
            of kind `local_presence_addon` beside the domain (same term) when checkout refuses the owner with
            `country_not_eligible`. Priced per year; never discounted by a promo code. Null when no trustee is sold.
    """

    tld: str
    known: bool
    orderable: bool
    manual_reason: str
    countries: list[str]
    entity: TldRequirementsEntity
    state_required: bool
    full_name_required: bool
    local_presence_service: bool
    fields: list[TldRequirementField]
    source_url: str
    source_updated: str
    owner_local: list[str] | Unset = UNSET
    local_presence_addon: None | TldLocalPresenceAddon | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.tld_local_presence_addon import TldLocalPresenceAddon  # noqa: PLC0415

        tld = self.tld

        known = self.known

        orderable = self.orderable

        manual_reason = self.manual_reason

        countries = self.countries

        entity = self.entity.value

        state_required = self.state_required

        full_name_required = self.full_name_required

        local_presence_service = self.local_presence_service

        fields = []
        for fields_item_data in self.fields:
            fields_item = fields_item_data.to_dict()
            fields.append(fields_item)

        source_url = self.source_url

        source_updated = self.source_updated

        owner_local: list[str] | Unset = UNSET
        if not isinstance(self.owner_local, Unset):
            owner_local = self.owner_local

        local_presence_addon: dict[str, Any] | None | Unset
        if isinstance(self.local_presence_addon, Unset):
            local_presence_addon = UNSET
        elif isinstance(self.local_presence_addon, TldLocalPresenceAddon):
            local_presence_addon = self.local_presence_addon.to_dict()
        else:
            local_presence_addon = self.local_presence_addon

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "tld": tld,
                "known": known,
                "orderable": orderable,
                "manual_reason": manual_reason,
                "countries": countries,
                "entity": entity,
                "state_required": state_required,
                "full_name_required": full_name_required,
                "local_presence_service": local_presence_service,
                "fields": fields,
                "source_url": source_url,
                "source_updated": source_updated,
            }
        )
        if owner_local is not UNSET:
            field_dict["owner_local"] = owner_local
        if local_presence_addon is not UNSET:
            field_dict["local_presence_addon"] = local_presence_addon

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.tld_local_presence_addon import TldLocalPresenceAddon  # noqa: PLC0415
        from ..models.tld_requirement_field import TldRequirementField  # noqa: PLC0415

        d = dict(src_dict)
        tld = d.pop("tld")

        known = d.pop("known")

        orderable = d.pop("orderable")

        manual_reason = d.pop("manual_reason")

        countries = cast(list[str], d.pop("countries"))

        entity = TldRequirementsEntity(d.pop("entity"))

        state_required = d.pop("state_required")

        full_name_required = d.pop("full_name_required")

        local_presence_service = d.pop("local_presence_service")

        fields = []
        _fields = d.pop("fields")
        for fields_item_data in _fields:
            fields_item = TldRequirementField.from_dict(fields_item_data)

            fields.append(fields_item)

        source_url = d.pop("source_url")

        source_updated = d.pop("source_updated")

        owner_local = cast(list[str], d.pop("owner_local", UNSET))

        def _parse_local_presence_addon(data: object) -> None | TldLocalPresenceAddon | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                local_presence_addon_type_0 = TldLocalPresenceAddon.from_dict(data)

                return local_presence_addon_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | TldLocalPresenceAddon | Unset, data)

        local_presence_addon = _parse_local_presence_addon(d.pop("local_presence_addon", UNSET))

        tld_requirements = cls(
            tld=tld,
            known=known,
            orderable=orderable,
            manual_reason=manual_reason,
            countries=countries,
            entity=entity,
            state_required=state_required,
            full_name_required=full_name_required,
            local_presence_service=local_presence_service,
            fields=fields,
            source_url=source_url,
            source_updated=source_updated,
            owner_local=owner_local,
            local_presence_addon=local_presence_addon,
        )

        tld_requirements.additional_properties = d
        return tld_requirements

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
