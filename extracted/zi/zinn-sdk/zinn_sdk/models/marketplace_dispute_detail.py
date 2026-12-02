from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.marketplace_dispute_outcome_type_1 import MarketplaceDisputeOutcomeType1
from ..models.marketplace_dispute_outcome_type_2_type_1 import MarketplaceDisputeOutcomeType2Type1
from ..models.marketplace_dispute_outcome_type_3_type_1 import MarketplaceDisputeOutcomeType3Type1
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.marketplace_dispute_detail_handover_items_item import MarketplaceDisputeDetailHandoverItemsItem
    from ..models.marketplace_dispute_detail_messages_item import MarketplaceDisputeDetailMessagesItem
    from ..models.marketplace_dispute_detail_requirements import MarketplaceDisputeDetailRequirements
    from ..models.marketplace_dispute_detail_requirements_schema_item import (
        MarketplaceDisputeDetailRequirementsSchemaItem,
    )
    from ..models.marketplace_dispute_detail_requirements_translations import (
        MarketplaceDisputeDetailRequirementsTranslations,
    )
    from ..models.user_text_translation import UserTextTranslation


T = TypeVar("T", bound="MarketplaceDisputeDetail")


@_attrs_define
class MarketplaceDisputeDetail:
    """
    Attributes:
        refund_minor (int | Unset): L66 (docs/82 §2-fx, §6) — what a refund returns: the buyer's charged amount ex-tax
            in `refund_currency`, never the USD payable.
        refund_currency (str | Unset):
        sale_id (UUID | Unset):
        listing_title (str | Unset):
        package_name (str | Unset):
        archetype (str | Unset):
        buyer_org_id (UUID | Unset):
        vendor_org_id (UUID | Unset):
        gross_minor (int | Unset):
        vendor_net_minor (int | Unset):
        currency (str | Unset):
        reason (str | Unset):
        raised_at (datetime.datetime | None | Unset):
        raised_by (str | Unset):
        previous_state (str | Unset):
        outcome (MarketplaceDisputeOutcomeType1 | MarketplaceDisputeOutcomeType2Type1 |
            MarketplaceDisputeOutcomeType3Type1 | None | Unset):
        note (str | Unset):
        resolved_at (datetime.datetime | None | Unset):
        resolved_by (str | Unset):
        state (str | Unset):
        revisions_included (int | Unset):
        revision_count (int | Unset):
        last_revision_reason (str | Unset):
        staff_locale (str | Unset): The language the staff translations below are in (docs/1067 §5a).
        requirements_schema (list[MarketplaceDisputeDetailRequirementsSchemaItem] | Unset): The brief's questions as
            asked, labelled in the staff member's language, each with its `text_class`.
        requirements (MarketplaceDisputeDetailRequirements | Unset): The buyer's answers exactly as typed (`{key: {v,
            lang}}`). Verbatim answers are never translated.
        requirements_translations (MarketplaceDisputeDetailRequirementsTranslations | Unset): Communication answers
            translated into `staff_locale`, keyed by question.
        reason_lang (str | Unset): Language the dispute reason was written in, detected; empty if unknown.
        reason_translation (None | Unset | UserTextTranslation): The dispute reason in `staff_locale`, or `null` (same
            language, unknown, or off).
        last_revision_reason_lang (str | Unset):
        last_revision_reason_translation (None | Unset | UserTextTranslation):
        delivered_at (datetime.datetime | None | Unset):
        delivery_due_at (datetime.datetime | None | Unset):
        created_at (datetime.datetime | Unset):
        handover_items (list[MarketplaceDisputeDetailHandoverItemsItem] | Unset):
        messages (list[MarketplaceDisputeDetailMessagesItem] | Unset):
    """

    refund_minor: int | Unset = UNSET
    refund_currency: str | Unset = UNSET
    sale_id: UUID | Unset = UNSET
    listing_title: str | Unset = UNSET
    package_name: str | Unset = UNSET
    archetype: str | Unset = UNSET
    buyer_org_id: UUID | Unset = UNSET
    vendor_org_id: UUID | Unset = UNSET
    gross_minor: int | Unset = UNSET
    vendor_net_minor: int | Unset = UNSET
    currency: str | Unset = UNSET
    reason: str | Unset = UNSET
    raised_at: datetime.datetime | None | Unset = UNSET
    raised_by: str | Unset = UNSET
    previous_state: str | Unset = UNSET
    outcome: (
        MarketplaceDisputeOutcomeType1
        | MarketplaceDisputeOutcomeType2Type1
        | MarketplaceDisputeOutcomeType3Type1
        | None
        | Unset
    ) = UNSET
    note: str | Unset = UNSET
    resolved_at: datetime.datetime | None | Unset = UNSET
    resolved_by: str | Unset = UNSET
    state: str | Unset = UNSET
    revisions_included: int | Unset = UNSET
    revision_count: int | Unset = UNSET
    last_revision_reason: str | Unset = UNSET
    staff_locale: str | Unset = UNSET
    requirements_schema: list[MarketplaceDisputeDetailRequirementsSchemaItem] | Unset = UNSET
    requirements: MarketplaceDisputeDetailRequirements | Unset = UNSET
    requirements_translations: MarketplaceDisputeDetailRequirementsTranslations | Unset = UNSET
    reason_lang: str | Unset = UNSET
    reason_translation: None | Unset | UserTextTranslation = UNSET
    last_revision_reason_lang: str | Unset = UNSET
    last_revision_reason_translation: None | Unset | UserTextTranslation = UNSET
    delivered_at: datetime.datetime | None | Unset = UNSET
    delivery_due_at: datetime.datetime | None | Unset = UNSET
    created_at: datetime.datetime | Unset = UNSET
    handover_items: list[MarketplaceDisputeDetailHandoverItemsItem] | Unset = UNSET
    messages: list[MarketplaceDisputeDetailMessagesItem] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.user_text_translation import UserTextTranslation  # noqa: PLC0415

        refund_minor = self.refund_minor

        refund_currency = self.refund_currency

        sale_id: str | Unset = UNSET
        if not isinstance(self.sale_id, Unset):
            sale_id = str(self.sale_id)

        listing_title = self.listing_title

        package_name = self.package_name

        archetype = self.archetype

        buyer_org_id: str | Unset = UNSET
        if not isinstance(self.buyer_org_id, Unset):
            buyer_org_id = str(self.buyer_org_id)

        vendor_org_id: str | Unset = UNSET
        if not isinstance(self.vendor_org_id, Unset):
            vendor_org_id = str(self.vendor_org_id)

        gross_minor = self.gross_minor

        vendor_net_minor = self.vendor_net_minor

        currency = self.currency

        reason = self.reason

        raised_at: None | str | Unset
        if isinstance(self.raised_at, Unset):
            raised_at = UNSET
        elif isinstance(self.raised_at, datetime.datetime):
            raised_at = self.raised_at.isoformat()
        else:
            raised_at = self.raised_at

        raised_by = self.raised_by

        previous_state = self.previous_state

        outcome: None | str | Unset
        if isinstance(self.outcome, Unset):
            outcome = UNSET
        elif isinstance(self.outcome, MarketplaceDisputeOutcomeType1):
            outcome = self.outcome.value
        elif isinstance(self.outcome, MarketplaceDisputeOutcomeType2Type1):
            outcome = self.outcome.value
        elif isinstance(self.outcome, MarketplaceDisputeOutcomeType3Type1):
            outcome = self.outcome.value
        else:
            outcome = self.outcome

        note = self.note

        resolved_at: None | str | Unset
        if isinstance(self.resolved_at, Unset):
            resolved_at = UNSET
        elif isinstance(self.resolved_at, datetime.datetime):
            resolved_at = self.resolved_at.isoformat()
        else:
            resolved_at = self.resolved_at

        resolved_by = self.resolved_by

        state = self.state

        revisions_included = self.revisions_included

        revision_count = self.revision_count

        last_revision_reason = self.last_revision_reason

        staff_locale = self.staff_locale

        requirements_schema: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.requirements_schema, Unset):
            requirements_schema = []
            for requirements_schema_item_data in self.requirements_schema:
                requirements_schema_item = requirements_schema_item_data.to_dict()
                requirements_schema.append(requirements_schema_item)

        requirements: dict[str, Any] | Unset = UNSET
        if not isinstance(self.requirements, Unset):
            requirements = self.requirements.to_dict()

        requirements_translations: dict[str, Any] | Unset = UNSET
        if not isinstance(self.requirements_translations, Unset):
            requirements_translations = self.requirements_translations.to_dict()

        reason_lang = self.reason_lang

        reason_translation: dict[str, Any] | None | Unset
        if isinstance(self.reason_translation, Unset):
            reason_translation = UNSET
        elif isinstance(self.reason_translation, UserTextTranslation):
            reason_translation = self.reason_translation.to_dict()
        else:
            reason_translation = self.reason_translation

        last_revision_reason_lang = self.last_revision_reason_lang

        last_revision_reason_translation: dict[str, Any] | None | Unset
        if isinstance(self.last_revision_reason_translation, Unset):
            last_revision_reason_translation = UNSET
        elif isinstance(self.last_revision_reason_translation, UserTextTranslation):
            last_revision_reason_translation = self.last_revision_reason_translation.to_dict()
        else:
            last_revision_reason_translation = self.last_revision_reason_translation

        delivered_at: None | str | Unset
        if isinstance(self.delivered_at, Unset):
            delivered_at = UNSET
        elif isinstance(self.delivered_at, datetime.datetime):
            delivered_at = self.delivered_at.isoformat()
        else:
            delivered_at = self.delivered_at

        delivery_due_at: None | str | Unset
        if isinstance(self.delivery_due_at, Unset):
            delivery_due_at = UNSET
        elif isinstance(self.delivery_due_at, datetime.datetime):
            delivery_due_at = self.delivery_due_at.isoformat()
        else:
            delivery_due_at = self.delivery_due_at

        created_at: str | Unset = UNSET
        if not isinstance(self.created_at, Unset):
            created_at = self.created_at.isoformat()

        handover_items: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.handover_items, Unset):
            handover_items = []
            for handover_items_item_data in self.handover_items:
                handover_items_item = handover_items_item_data.to_dict()
                handover_items.append(handover_items_item)

        messages: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.messages, Unset):
            messages = []
            for messages_item_data in self.messages:
                messages_item = messages_item_data.to_dict()
                messages.append(messages_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if refund_minor is not UNSET:
            field_dict["refund_minor"] = refund_minor
        if refund_currency is not UNSET:
            field_dict["refund_currency"] = refund_currency
        if sale_id is not UNSET:
            field_dict["sale_id"] = sale_id
        if listing_title is not UNSET:
            field_dict["listing_title"] = listing_title
        if package_name is not UNSET:
            field_dict["package_name"] = package_name
        if archetype is not UNSET:
            field_dict["archetype"] = archetype
        if buyer_org_id is not UNSET:
            field_dict["buyer_org_id"] = buyer_org_id
        if vendor_org_id is not UNSET:
            field_dict["vendor_org_id"] = vendor_org_id
        if gross_minor is not UNSET:
            field_dict["gross_minor"] = gross_minor
        if vendor_net_minor is not UNSET:
            field_dict["vendor_net_minor"] = vendor_net_minor
        if currency is not UNSET:
            field_dict["currency"] = currency
        if reason is not UNSET:
            field_dict["reason"] = reason
        if raised_at is not UNSET:
            field_dict["raised_at"] = raised_at
        if raised_by is not UNSET:
            field_dict["raised_by"] = raised_by
        if previous_state is not UNSET:
            field_dict["previous_state"] = previous_state
        if outcome is not UNSET:
            field_dict["outcome"] = outcome
        if note is not UNSET:
            field_dict["note"] = note
        if resolved_at is not UNSET:
            field_dict["resolved_at"] = resolved_at
        if resolved_by is not UNSET:
            field_dict["resolved_by"] = resolved_by
        if state is not UNSET:
            field_dict["state"] = state
        if revisions_included is not UNSET:
            field_dict["revisions_included"] = revisions_included
        if revision_count is not UNSET:
            field_dict["revision_count"] = revision_count
        if last_revision_reason is not UNSET:
            field_dict["last_revision_reason"] = last_revision_reason
        if staff_locale is not UNSET:
            field_dict["staff_locale"] = staff_locale
        if requirements_schema is not UNSET:
            field_dict["requirements_schema"] = requirements_schema
        if requirements is not UNSET:
            field_dict["requirements"] = requirements
        if requirements_translations is not UNSET:
            field_dict["requirements_translations"] = requirements_translations
        if reason_lang is not UNSET:
            field_dict["reason_lang"] = reason_lang
        if reason_translation is not UNSET:
            field_dict["reason_translation"] = reason_translation
        if last_revision_reason_lang is not UNSET:
            field_dict["last_revision_reason_lang"] = last_revision_reason_lang
        if last_revision_reason_translation is not UNSET:
            field_dict["last_revision_reason_translation"] = last_revision_reason_translation
        if delivered_at is not UNSET:
            field_dict["delivered_at"] = delivered_at
        if delivery_due_at is not UNSET:
            field_dict["delivery_due_at"] = delivery_due_at
        if created_at is not UNSET:
            field_dict["created_at"] = created_at
        if handover_items is not UNSET:
            field_dict["handover_items"] = handover_items
        if messages is not UNSET:
            field_dict["messages"] = messages

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.marketplace_dispute_detail_handover_items_item import MarketplaceDisputeDetailHandoverItemsItem  # noqa: PLC0415
        from ..models.marketplace_dispute_detail_messages_item import MarketplaceDisputeDetailMessagesItem  # noqa: PLC0415
        from ..models.marketplace_dispute_detail_requirements import MarketplaceDisputeDetailRequirements  # noqa: PLC0415
        from ..models.marketplace_dispute_detail_requirements_schema_item import (
            MarketplaceDisputeDetailRequirementsSchemaItem,  # noqa: PLC0415
        )
        from ..models.marketplace_dispute_detail_requirements_translations import (
            MarketplaceDisputeDetailRequirementsTranslations,  # noqa: PLC0415
        )
        from ..models.user_text_translation import UserTextTranslation  # noqa: PLC0415

        d = dict(src_dict)
        refund_minor = d.pop("refund_minor", UNSET)

        refund_currency = d.pop("refund_currency", UNSET)

        _sale_id = d.pop("sale_id", UNSET)
        sale_id: UUID | Unset
        if isinstance(_sale_id, Unset):
            sale_id = UNSET
        else:
            sale_id = UUID(_sale_id)

        listing_title = d.pop("listing_title", UNSET)

        package_name = d.pop("package_name", UNSET)

        archetype = d.pop("archetype", UNSET)

        _buyer_org_id = d.pop("buyer_org_id", UNSET)
        buyer_org_id: UUID | Unset
        if isinstance(_buyer_org_id, Unset):
            buyer_org_id = UNSET
        else:
            buyer_org_id = UUID(_buyer_org_id)

        _vendor_org_id = d.pop("vendor_org_id", UNSET)
        vendor_org_id: UUID | Unset
        if isinstance(_vendor_org_id, Unset):
            vendor_org_id = UNSET
        else:
            vendor_org_id = UUID(_vendor_org_id)

        gross_minor = d.pop("gross_minor", UNSET)

        vendor_net_minor = d.pop("vendor_net_minor", UNSET)

        currency = d.pop("currency", UNSET)

        reason = d.pop("reason", UNSET)

        def _parse_raised_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                raised_at_type_0 = datetime.datetime.fromisoformat(data)

                return raised_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        raised_at = _parse_raised_at(d.pop("raised_at", UNSET))

        raised_by = d.pop("raised_by", UNSET)

        previous_state = d.pop("previous_state", UNSET)

        def _parse_outcome(
            data: object,
        ) -> (
            MarketplaceDisputeOutcomeType1
            | MarketplaceDisputeOutcomeType2Type1
            | MarketplaceDisputeOutcomeType3Type1
            | None
            | Unset
        ):
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                outcome_type_1 = MarketplaceDisputeOutcomeType1(data)

                return outcome_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            try:
                if not isinstance(data, str):
                    raise TypeError()
                outcome_type_2_type_1 = MarketplaceDisputeOutcomeType2Type1(data)

                return outcome_type_2_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            try:
                if not isinstance(data, str):
                    raise TypeError()
                outcome_type_3_type_1 = MarketplaceDisputeOutcomeType3Type1(data)

                return outcome_type_3_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(
                MarketplaceDisputeOutcomeType1
                | MarketplaceDisputeOutcomeType2Type1
                | MarketplaceDisputeOutcomeType3Type1
                | None
                | Unset,
                data,
            )

        outcome = _parse_outcome(d.pop("outcome", UNSET))

        note = d.pop("note", UNSET)

        def _parse_resolved_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                resolved_at_type_0 = datetime.datetime.fromisoformat(data)

                return resolved_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        resolved_at = _parse_resolved_at(d.pop("resolved_at", UNSET))

        resolved_by = d.pop("resolved_by", UNSET)

        state = d.pop("state", UNSET)

        revisions_included = d.pop("revisions_included", UNSET)

        revision_count = d.pop("revision_count", UNSET)

        last_revision_reason = d.pop("last_revision_reason", UNSET)

        staff_locale = d.pop("staff_locale", UNSET)

        _requirements_schema = d.pop("requirements_schema", UNSET)
        requirements_schema: list[MarketplaceDisputeDetailRequirementsSchemaItem] | Unset = UNSET
        if _requirements_schema is not UNSET:
            requirements_schema = []
            for requirements_schema_item_data in _requirements_schema:
                requirements_schema_item = MarketplaceDisputeDetailRequirementsSchemaItem.from_dict(
                    requirements_schema_item_data
                )

                requirements_schema.append(requirements_schema_item)

        _requirements = d.pop("requirements", UNSET)
        requirements: MarketplaceDisputeDetailRequirements | Unset
        if isinstance(_requirements, Unset):
            requirements = UNSET
        else:
            requirements = MarketplaceDisputeDetailRequirements.from_dict(_requirements)

        _requirements_translations = d.pop("requirements_translations", UNSET)
        requirements_translations: MarketplaceDisputeDetailRequirementsTranslations | Unset
        if isinstance(_requirements_translations, Unset):
            requirements_translations = UNSET
        else:
            requirements_translations = MarketplaceDisputeDetailRequirementsTranslations.from_dict(
                _requirements_translations
            )

        reason_lang = d.pop("reason_lang", UNSET)

        def _parse_reason_translation(data: object) -> None | Unset | UserTextTranslation:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                reason_translation_type_0 = UserTextTranslation.from_dict(data)

                return reason_translation_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UserTextTranslation, data)

        reason_translation = _parse_reason_translation(d.pop("reason_translation", UNSET))

        last_revision_reason_lang = d.pop("last_revision_reason_lang", UNSET)

        def _parse_last_revision_reason_translation(data: object) -> None | Unset | UserTextTranslation:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                last_revision_reason_translation_type_0 = UserTextTranslation.from_dict(data)

                return last_revision_reason_translation_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UserTextTranslation, data)

        last_revision_reason_translation = _parse_last_revision_reason_translation(
            d.pop("last_revision_reason_translation", UNSET)
        )

        def _parse_delivered_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                delivered_at_type_0 = datetime.datetime.fromisoformat(data)

                return delivered_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        delivered_at = _parse_delivered_at(d.pop("delivered_at", UNSET))

        def _parse_delivery_due_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                delivery_due_at_type_0 = datetime.datetime.fromisoformat(data)

                return delivery_due_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        delivery_due_at = _parse_delivery_due_at(d.pop("delivery_due_at", UNSET))

        _created_at = d.pop("created_at", UNSET)
        created_at: datetime.datetime | Unset
        if isinstance(_created_at, Unset):
            created_at = UNSET
        else:
            created_at = datetime.datetime.fromisoformat(_created_at)

        _handover_items = d.pop("handover_items", UNSET)
        handover_items: list[MarketplaceDisputeDetailHandoverItemsItem] | Unset = UNSET
        if _handover_items is not UNSET:
            handover_items = []
            for handover_items_item_data in _handover_items:
                handover_items_item = MarketplaceDisputeDetailHandoverItemsItem.from_dict(handover_items_item_data)

                handover_items.append(handover_items_item)

        _messages = d.pop("messages", UNSET)
        messages: list[MarketplaceDisputeDetailMessagesItem] | Unset = UNSET
        if _messages is not UNSET:
            messages = []
            for messages_item_data in _messages:
                messages_item = MarketplaceDisputeDetailMessagesItem.from_dict(messages_item_data)

                messages.append(messages_item)

        marketplace_dispute_detail = cls(
            refund_minor=refund_minor,
            refund_currency=refund_currency,
            sale_id=sale_id,
            listing_title=listing_title,
            package_name=package_name,
            archetype=archetype,
            buyer_org_id=buyer_org_id,
            vendor_org_id=vendor_org_id,
            gross_minor=gross_minor,
            vendor_net_minor=vendor_net_minor,
            currency=currency,
            reason=reason,
            raised_at=raised_at,
            raised_by=raised_by,
            previous_state=previous_state,
            outcome=outcome,
            note=note,
            resolved_at=resolved_at,
            resolved_by=resolved_by,
            state=state,
            revisions_included=revisions_included,
            revision_count=revision_count,
            last_revision_reason=last_revision_reason,
            staff_locale=staff_locale,
            requirements_schema=requirements_schema,
            requirements=requirements,
            requirements_translations=requirements_translations,
            reason_lang=reason_lang,
            reason_translation=reason_translation,
            last_revision_reason_lang=last_revision_reason_lang,
            last_revision_reason_translation=last_revision_reason_translation,
            delivered_at=delivered_at,
            delivery_due_at=delivery_due_at,
            created_at=created_at,
            handover_items=handover_items,
            messages=messages,
        )

        marketplace_dispute_detail.additional_properties = d
        return marketplace_dispute_detail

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
