from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.marketplace_order_archetype import MarketplaceOrderArchetype
from ..models.marketplace_order_turn import MarketplaceOrderTurn
from ..models.marketplace_order_waiting_on import MarketplaceOrderWaitingOn
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.marketplace_handover_item import MarketplaceHandoverItem
    from ..models.marketplace_link_guarantee import MarketplaceLinkGuarantee
    from ..models.marketplace_order_workspace_guarantee_type_0 import MarketplaceOrderWorkspaceGuaranteeType0
    from ..models.marketplace_order_workspace_requirements import MarketplaceOrderWorkspaceRequirements
    from ..models.marketplace_order_workspace_requirements_schema_item import (
        MarketplaceOrderWorkspaceRequirementsSchemaItem,
    )
    from ..models.marketplace_order_workspace_requirements_translations import (
        MarketplaceOrderWorkspaceRequirementsTranslations,
    )


T = TypeVar("T", bound="MarketplaceOrderWorkspace")


@_attrs_define
class MarketplaceOrderWorkspace:
    """
    Attributes:
        sale_id (UUID):
        state (str):
        archetype (MarketplaceOrderArchetype): How this order behaves. Adding a CATEGORY is configuration; adding an
            ARCHETYPE is a build. Every order-side decision — whether a delivery clock exists, whether auto-accept applies,
            whether there is a handover checklist, how tight the contact policy is — is read from this rather than from the
            listing type's key.

            The four are a taxonomy of what can go WRONG, not of what is sold, which is why `placement` is separate from
            `digital` even though both deliver a URL: a placement can be silently removed a month later and a delivered file
            cannot.
        turn (MarketplaceOrderTurn): Whose move it is. `staff` is a real answer, not a fallback: a disputed order is
            genuinely waiting on us, and telling a buyer "waiting for the seller" while a moderator holds it is the kind of
            small lie that turns a dispute into a chargeback.
        waiting_on (MarketplaceOrderWaitingOn): What the order is waiting FOR — the half that makes `turn` actionable.
        is_buyer (bool):
        listed_gross_minor (int | Unset): the listed USD price. To a buyer `gross_minor`/`currency` are what they were
            charged (EUR/GBP when converted); to the seller, the listed USD the payable is on.
        listed_currency (str | Unset):
        listing_title (str | Unset):
        package_name (str | Unset):
        is_yours (bool | Unset): Whether the caller is the party being waited on.
        deadline (datetime.datetime | None | Unset): The clock that is actually running, or null when none is.
        paused (bool | Unset): A clock EXISTS but is stopped — the revision pause. Distinct from a null deadline, which
            also covers an order that never had a clock at all.
        overdue (bool | Unset): Never true while `delivery_due_at` is null: null means the clock has not started, which
            is exactly the state of an order whose buyer has not written their brief yet.
        handover_confirmed (int | Unset):
        handover_required (int | Unset):
        outstanding (list[str] | Unset): Question keys the buyer still owes.
        revisions_used (int | Unset):
        revisions_included (int | Unset):
        guarantee (MarketplaceOrderWorkspaceGuaranteeType0 | None | Unset): The free replacement guarantee frozen on
            this link sale ([A282]), in the reader's language; null when not a link sale.
        link_guarantee (MarketplaceLinkGuarantee | None | Unset): The watched page of a guaranteed link sale ([A283]);
            null before delivery or when not watched.
        delivery_due_at (datetime.datetime | None | Unset):
        delivery_reminded_at (datetime.datetime | None | Unset): When the delivery chase last e-mailed the SELLER about
            this order (due within a day, then overdue). Null until a reminder is sent.
        brief_reminded_at (datetime.datetime | None | Unset): When the BUYER was reminded that the seller is waiting for
            their brief. Null until a reminder is sent.
        currency (str | Unset):
        gross_minor (int | Unset): Integer minor units. Money is never a float.
        commission_minor (int | None | Unset): The platform's commission, as its own figure. Present for the SELLER and
            null for the buyer — to a buyer the price is the price. The platform is merchant of record on every marketplace
            sale, so this is a margin on our own turnover rather than a deduction from someone else's.
        vendor_net_minor (int | None | Unset): What we owe the seller — a trade payable, not money held on trust.
        requirements_schema (list[MarketplaceOrderWorkspaceRequirementsSchemaItem] | Unset): The questions AS ASKED,
            frozen at purchase. A seller who rewrites their questions tomorrow cannot change what this buyer was asked.
            Every question carries `text_class` (ADR 0039): `verbatim` answers (anchor texts, URLs, keywords, domains) are
            shown byte-identical and never translated; `communication` answers may be translated for the reader with the
            original shown; `structured` answers are values with localised labels.
        requirements (MarketplaceOrderWorkspaceRequirements | Unset): The buyer's answers, in the same `{key: {v: …}}`
            envelope. `v` is exactly what the buyer typed; text answers also carry `lang`, the BCP-47 language detected from
            the brief (absent when unknown or when reader translation is off).
        requirements_translations (MarketplaceOrderWorkspaceRequirementsTranslations | Unset): Class B (`communication`)
            answers translated into the reader's language (`?locale=`, else the account locale), keyed by question. Never
            contains a `verbatim` question. Empty when the reader shares the brief's language, when reader translation is
            switched off, or when a translation would have altered an anchor or URL quoted inside the answer.
        requirements_submitted_at (datetime.datetime | None | Unset):
        handover_items (list[MarketplaceHandoverItem] | Unset):
        last_revision_reason (str | Unset):
    """

    sale_id: UUID
    state: str
    archetype: MarketplaceOrderArchetype
    turn: MarketplaceOrderTurn
    waiting_on: MarketplaceOrderWaitingOn
    is_buyer: bool
    listed_gross_minor: int | Unset = UNSET
    listed_currency: str | Unset = UNSET
    listing_title: str | Unset = UNSET
    package_name: str | Unset = UNSET
    is_yours: bool | Unset = UNSET
    deadline: datetime.datetime | None | Unset = UNSET
    paused: bool | Unset = UNSET
    overdue: bool | Unset = UNSET
    handover_confirmed: int | Unset = UNSET
    handover_required: int | Unset = UNSET
    outstanding: list[str] | Unset = UNSET
    revisions_used: int | Unset = UNSET
    revisions_included: int | Unset = UNSET
    guarantee: MarketplaceOrderWorkspaceGuaranteeType0 | None | Unset = UNSET
    link_guarantee: MarketplaceLinkGuarantee | None | Unset = UNSET
    delivery_due_at: datetime.datetime | None | Unset = UNSET
    delivery_reminded_at: datetime.datetime | None | Unset = UNSET
    brief_reminded_at: datetime.datetime | None | Unset = UNSET
    currency: str | Unset = UNSET
    gross_minor: int | Unset = UNSET
    commission_minor: int | None | Unset = UNSET
    vendor_net_minor: int | None | Unset = UNSET
    requirements_schema: list[MarketplaceOrderWorkspaceRequirementsSchemaItem] | Unset = UNSET
    requirements: MarketplaceOrderWorkspaceRequirements | Unset = UNSET
    requirements_translations: MarketplaceOrderWorkspaceRequirementsTranslations | Unset = UNSET
    requirements_submitted_at: datetime.datetime | None | Unset = UNSET
    handover_items: list[MarketplaceHandoverItem] | Unset = UNSET
    last_revision_reason: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.marketplace_link_guarantee import MarketplaceLinkGuarantee  # noqa: PLC0415
        from ..models.marketplace_order_workspace_guarantee_type_0 import MarketplaceOrderWorkspaceGuaranteeType0  # noqa: PLC0415

        sale_id = str(self.sale_id)

        state = self.state

        archetype = self.archetype.value

        turn = self.turn.value

        waiting_on = self.waiting_on.value

        is_buyer = self.is_buyer

        listed_gross_minor = self.listed_gross_minor

        listed_currency = self.listed_currency

        listing_title = self.listing_title

        package_name = self.package_name

        is_yours = self.is_yours

        deadline: None | str | Unset
        if isinstance(self.deadline, Unset):
            deadline = UNSET
        elif isinstance(self.deadline, datetime.datetime):
            deadline = self.deadline.isoformat()
        else:
            deadline = self.deadline

        paused = self.paused

        overdue = self.overdue

        handover_confirmed = self.handover_confirmed

        handover_required = self.handover_required

        outstanding: list[str] | Unset = UNSET
        if not isinstance(self.outstanding, Unset):
            outstanding = self.outstanding

        revisions_used = self.revisions_used

        revisions_included = self.revisions_included

        guarantee: dict[str, Any] | None | Unset
        if isinstance(self.guarantee, Unset):
            guarantee = UNSET
        elif isinstance(self.guarantee, MarketplaceOrderWorkspaceGuaranteeType0):
            guarantee = self.guarantee.to_dict()
        else:
            guarantee = self.guarantee

        link_guarantee: dict[str, Any] | None | Unset
        if isinstance(self.link_guarantee, Unset):
            link_guarantee = UNSET
        elif isinstance(self.link_guarantee, MarketplaceLinkGuarantee):
            link_guarantee = self.link_guarantee.to_dict()
        else:
            link_guarantee = self.link_guarantee

        delivery_due_at: None | str | Unset
        if isinstance(self.delivery_due_at, Unset):
            delivery_due_at = UNSET
        elif isinstance(self.delivery_due_at, datetime.datetime):
            delivery_due_at = self.delivery_due_at.isoformat()
        else:
            delivery_due_at = self.delivery_due_at

        delivery_reminded_at: None | str | Unset
        if isinstance(self.delivery_reminded_at, Unset):
            delivery_reminded_at = UNSET
        elif isinstance(self.delivery_reminded_at, datetime.datetime):
            delivery_reminded_at = self.delivery_reminded_at.isoformat()
        else:
            delivery_reminded_at = self.delivery_reminded_at

        brief_reminded_at: None | str | Unset
        if isinstance(self.brief_reminded_at, Unset):
            brief_reminded_at = UNSET
        elif isinstance(self.brief_reminded_at, datetime.datetime):
            brief_reminded_at = self.brief_reminded_at.isoformat()
        else:
            brief_reminded_at = self.brief_reminded_at

        currency = self.currency

        gross_minor = self.gross_minor

        commission_minor: int | None | Unset
        if isinstance(self.commission_minor, Unset):
            commission_minor = UNSET
        else:
            commission_minor = self.commission_minor

        vendor_net_minor: int | None | Unset
        if isinstance(self.vendor_net_minor, Unset):
            vendor_net_minor = UNSET
        else:
            vendor_net_minor = self.vendor_net_minor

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

        requirements_submitted_at: None | str | Unset
        if isinstance(self.requirements_submitted_at, Unset):
            requirements_submitted_at = UNSET
        elif isinstance(self.requirements_submitted_at, datetime.datetime):
            requirements_submitted_at = self.requirements_submitted_at.isoformat()
        else:
            requirements_submitted_at = self.requirements_submitted_at

        handover_items: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.handover_items, Unset):
            handover_items = []
            for handover_items_item_data in self.handover_items:
                handover_items_item = handover_items_item_data.to_dict()
                handover_items.append(handover_items_item)

        last_revision_reason = self.last_revision_reason

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "sale_id": sale_id,
                "state": state,
                "archetype": archetype,
                "turn": turn,
                "waiting_on": waiting_on,
                "is_buyer": is_buyer,
            }
        )
        if listed_gross_minor is not UNSET:
            field_dict["listed_gross_minor"] = listed_gross_minor
        if listed_currency is not UNSET:
            field_dict["listed_currency"] = listed_currency
        if listing_title is not UNSET:
            field_dict["listing_title"] = listing_title
        if package_name is not UNSET:
            field_dict["package_name"] = package_name
        if is_yours is not UNSET:
            field_dict["is_yours"] = is_yours
        if deadline is not UNSET:
            field_dict["deadline"] = deadline
        if paused is not UNSET:
            field_dict["paused"] = paused
        if overdue is not UNSET:
            field_dict["overdue"] = overdue
        if handover_confirmed is not UNSET:
            field_dict["handover_confirmed"] = handover_confirmed
        if handover_required is not UNSET:
            field_dict["handover_required"] = handover_required
        if outstanding is not UNSET:
            field_dict["outstanding"] = outstanding
        if revisions_used is not UNSET:
            field_dict["revisions_used"] = revisions_used
        if revisions_included is not UNSET:
            field_dict["revisions_included"] = revisions_included
        if guarantee is not UNSET:
            field_dict["guarantee"] = guarantee
        if link_guarantee is not UNSET:
            field_dict["link_guarantee"] = link_guarantee
        if delivery_due_at is not UNSET:
            field_dict["delivery_due_at"] = delivery_due_at
        if delivery_reminded_at is not UNSET:
            field_dict["delivery_reminded_at"] = delivery_reminded_at
        if brief_reminded_at is not UNSET:
            field_dict["brief_reminded_at"] = brief_reminded_at
        if currency is not UNSET:
            field_dict["currency"] = currency
        if gross_minor is not UNSET:
            field_dict["gross_minor"] = gross_minor
        if commission_minor is not UNSET:
            field_dict["commission_minor"] = commission_minor
        if vendor_net_minor is not UNSET:
            field_dict["vendor_net_minor"] = vendor_net_minor
        if requirements_schema is not UNSET:
            field_dict["requirements_schema"] = requirements_schema
        if requirements is not UNSET:
            field_dict["requirements"] = requirements
        if requirements_translations is not UNSET:
            field_dict["requirements_translations"] = requirements_translations
        if requirements_submitted_at is not UNSET:
            field_dict["requirements_submitted_at"] = requirements_submitted_at
        if handover_items is not UNSET:
            field_dict["handover_items"] = handover_items
        if last_revision_reason is not UNSET:
            field_dict["last_revision_reason"] = last_revision_reason

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.marketplace_handover_item import MarketplaceHandoverItem  # noqa: PLC0415
        from ..models.marketplace_link_guarantee import MarketplaceLinkGuarantee  # noqa: PLC0415
        from ..models.marketplace_order_workspace_guarantee_type_0 import MarketplaceOrderWorkspaceGuaranteeType0  # noqa: PLC0415
        from ..models.marketplace_order_workspace_requirements import MarketplaceOrderWorkspaceRequirements  # noqa: PLC0415
        from ..models.marketplace_order_workspace_requirements_schema_item import (
            MarketplaceOrderWorkspaceRequirementsSchemaItem,  # noqa: PLC0415
        )
        from ..models.marketplace_order_workspace_requirements_translations import (
            MarketplaceOrderWorkspaceRequirementsTranslations,  # noqa: PLC0415
        )

        d = dict(src_dict)
        sale_id = UUID(d.pop("sale_id"))

        state = d.pop("state")

        archetype = MarketplaceOrderArchetype(d.pop("archetype"))

        turn = MarketplaceOrderTurn(d.pop("turn"))

        waiting_on = MarketplaceOrderWaitingOn(d.pop("waiting_on"))

        is_buyer = d.pop("is_buyer")

        listed_gross_minor = d.pop("listed_gross_minor", UNSET)

        listed_currency = d.pop("listed_currency", UNSET)

        listing_title = d.pop("listing_title", UNSET)

        package_name = d.pop("package_name", UNSET)

        is_yours = d.pop("is_yours", UNSET)

        def _parse_deadline(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                deadline_type_0 = datetime.datetime.fromisoformat(data)

                return deadline_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        deadline = _parse_deadline(d.pop("deadline", UNSET))

        paused = d.pop("paused", UNSET)

        overdue = d.pop("overdue", UNSET)

        handover_confirmed = d.pop("handover_confirmed", UNSET)

        handover_required = d.pop("handover_required", UNSET)

        outstanding = cast(list[str], d.pop("outstanding", UNSET))

        revisions_used = d.pop("revisions_used", UNSET)

        revisions_included = d.pop("revisions_included", UNSET)

        def _parse_guarantee(data: object) -> MarketplaceOrderWorkspaceGuaranteeType0 | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                guarantee_type_0 = MarketplaceOrderWorkspaceGuaranteeType0.from_dict(data)

                return guarantee_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(MarketplaceOrderWorkspaceGuaranteeType0 | None | Unset, data)

        guarantee = _parse_guarantee(d.pop("guarantee", UNSET))

        def _parse_link_guarantee(data: object) -> MarketplaceLinkGuarantee | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                link_guarantee_type_0 = MarketplaceLinkGuarantee.from_dict(data)

                return link_guarantee_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(MarketplaceLinkGuarantee | None | Unset, data)

        link_guarantee = _parse_link_guarantee(d.pop("link_guarantee", UNSET))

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

        def _parse_delivery_reminded_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                delivery_reminded_at_type_0 = datetime.datetime.fromisoformat(data)

                return delivery_reminded_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        delivery_reminded_at = _parse_delivery_reminded_at(d.pop("delivery_reminded_at", UNSET))

        def _parse_brief_reminded_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                brief_reminded_at_type_0 = datetime.datetime.fromisoformat(data)

                return brief_reminded_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        brief_reminded_at = _parse_brief_reminded_at(d.pop("brief_reminded_at", UNSET))

        currency = d.pop("currency", UNSET)

        gross_minor = d.pop("gross_minor", UNSET)

        def _parse_commission_minor(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        commission_minor = _parse_commission_minor(d.pop("commission_minor", UNSET))

        def _parse_vendor_net_minor(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        vendor_net_minor = _parse_vendor_net_minor(d.pop("vendor_net_minor", UNSET))

        _requirements_schema = d.pop("requirements_schema", UNSET)
        requirements_schema: list[MarketplaceOrderWorkspaceRequirementsSchemaItem] | Unset = UNSET
        if _requirements_schema is not UNSET:
            requirements_schema = []
            for requirements_schema_item_data in _requirements_schema:
                requirements_schema_item = MarketplaceOrderWorkspaceRequirementsSchemaItem.from_dict(
                    requirements_schema_item_data
                )

                requirements_schema.append(requirements_schema_item)

        _requirements = d.pop("requirements", UNSET)
        requirements: MarketplaceOrderWorkspaceRequirements | Unset
        if isinstance(_requirements, Unset):
            requirements = UNSET
        else:
            requirements = MarketplaceOrderWorkspaceRequirements.from_dict(_requirements)

        _requirements_translations = d.pop("requirements_translations", UNSET)
        requirements_translations: MarketplaceOrderWorkspaceRequirementsTranslations | Unset
        if isinstance(_requirements_translations, Unset):
            requirements_translations = UNSET
        else:
            requirements_translations = MarketplaceOrderWorkspaceRequirementsTranslations.from_dict(
                _requirements_translations
            )

        def _parse_requirements_submitted_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                requirements_submitted_at_type_0 = datetime.datetime.fromisoformat(data)

                return requirements_submitted_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        requirements_submitted_at = _parse_requirements_submitted_at(d.pop("requirements_submitted_at", UNSET))

        _handover_items = d.pop("handover_items", UNSET)
        handover_items: list[MarketplaceHandoverItem] | Unset = UNSET
        if _handover_items is not UNSET:
            handover_items = []
            for handover_items_item_data in _handover_items:
                handover_items_item = MarketplaceHandoverItem.from_dict(handover_items_item_data)

                handover_items.append(handover_items_item)

        last_revision_reason = d.pop("last_revision_reason", UNSET)

        marketplace_order_workspace = cls(
            sale_id=sale_id,
            state=state,
            archetype=archetype,
            turn=turn,
            waiting_on=waiting_on,
            is_buyer=is_buyer,
            listed_gross_minor=listed_gross_minor,
            listed_currency=listed_currency,
            listing_title=listing_title,
            package_name=package_name,
            is_yours=is_yours,
            deadline=deadline,
            paused=paused,
            overdue=overdue,
            handover_confirmed=handover_confirmed,
            handover_required=handover_required,
            outstanding=outstanding,
            revisions_used=revisions_used,
            revisions_included=revisions_included,
            guarantee=guarantee,
            link_guarantee=link_guarantee,
            delivery_due_at=delivery_due_at,
            delivery_reminded_at=delivery_reminded_at,
            brief_reminded_at=brief_reminded_at,
            currency=currency,
            gross_minor=gross_minor,
            commission_minor=commission_minor,
            vendor_net_minor=vendor_net_minor,
            requirements_schema=requirements_schema,
            requirements=requirements,
            requirements_translations=requirements_translations,
            requirements_submitted_at=requirements_submitted_at,
            handover_items=handover_items,
            last_revision_reason=last_revision_reason,
        )

        marketplace_order_workspace.additional_properties = d
        return marketplace_order_workspace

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
