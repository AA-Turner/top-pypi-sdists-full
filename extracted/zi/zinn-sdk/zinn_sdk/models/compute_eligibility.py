from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define

from ..models.compute_eligibility_blockers_item import ComputeEligibilityBlockersItem
from ..models.compute_eligibility_standing import ComputeEligibilityStanding
from ..models.compute_eligibility_state import ComputeEligibilityState

if TYPE_CHECKING:
    from ..models.compute_limits import ComputeLimits
    from ..models.compute_usage import ComputeUsage


T = TypeVar("T", bound="ComputeEligibility")


@_attrs_define
class ComputeEligibility:
    """Whether an organisation may buy a machine on our own infrastructure, and what is missing if not.

    Attributes:
        state (ComputeEligibilityState): The ID check's own state. ⛔ Four states, not a boolean: `not_requested` and
            `rejected` differ completely — one is "tell us who you are" (only when `id_check_required`), the other is "we
            have decided, and here is why".
        blockers (list[ComputeEligibilityBlockersItem]): What stands between the account and a server, in the order it
            can act on them. Empty exactly when `may_order` is true.
        email_verified (bool): Whether an owner of the organisation has a verified email address.
        card_verified (bool): Whether a card confirmed with the issuer (a succeeded setup) is on the account, in date
            and chargeable. A PayPal agreement or a crypto balance is not a card.
        has_owner (bool): Whether the organisation has an owner membership at all. A platform or reseller-created
            organisation can have none, and the first-server steps are about an owner — so `no_owner` is its own blocker
            rather than a confusing "confirm your email".
        email_confirm_required (bool): Whether a free trial still has an email-confirm step (EMAILBOUNCE, owner plan
            2026-12-15: off by default). False: show no confirm banner.
        email_confirm_by (datetime.datetime | None): While no owner has confirmed their email, when a running free trial
            of this organisation pauses (seven days after it started); null when nothing would pause or an owner has
            confirmed. The dashboard's confirm notice turns amber with this date in the last two days.
        trial_paused_for_email (bool): Whether a free trial of this organisation is paused because no owner confirmed
            their email within seven days. Confirming resumes it at once.
        trial_paused_for_card (bool): Whether a free trial of this organisation (the hosting trial or the Cloud trial
            credit) is paused because its card failed the bank's 3-D Secure check. Nothing is deleted; a card that passes (a
            saved card or a captured charge) resumes it at once and the paused days are added back.
        id_check_required (bool): Whether an ID check stands between the account and its next server. False for almost
            every account — it is raised only by a fraud signal or by staff.
        id_document_uploaded (bool): Whether an identity document has been registered for the check.
        standing (ComputeEligibilityStanding): Which limits apply. `new` until the account is 30 days old and has paid
            for something; `custom` when staff set this account's limits.
        limits (ComputeLimits): What one account may run at once on our cloud.
        usage (ComputeUsage): What the account runs now, measured the way `ComputeLimits` bounds it.
        may_order (bool): True exactly when `blockers` is empty. Read this rather than re-deriving it.
        legal_name (str): The legal name of whoever is responsible for the machines.
        country (str): ISO-3166-1 alpha-2 country of the person or the incorporation.
        company_number (str): Company registration number, or `""` for an individual — a real answer.
        abuse_contact_email (str): A monitored address an abuse report can be forwarded to and answered from. We are the
            account holder of record, so a complaint reaches us first and has to reach the customer within hours.
        intended_use (str): What the customer says the machines are for, in their own words.
        rejection_reason (str): Shown to the customer **verbatim** when `state` is `rejected`.
        submitted_at (datetime.datetime | None):
        reviewed_at (datetime.datetime | None):
    """

    state: ComputeEligibilityState
    blockers: list[ComputeEligibilityBlockersItem]
    email_verified: bool
    card_verified: bool
    has_owner: bool
    email_confirm_required: bool
    email_confirm_by: datetime.datetime | None
    trial_paused_for_email: bool
    trial_paused_for_card: bool
    id_check_required: bool
    id_document_uploaded: bool
    standing: ComputeEligibilityStanding
    limits: ComputeLimits
    usage: ComputeUsage
    may_order: bool
    legal_name: str
    country: str
    company_number: str
    abuse_contact_email: str
    intended_use: str
    rejection_reason: str
    submitted_at: datetime.datetime | None
    reviewed_at: datetime.datetime | None

    def to_dict(self) -> dict[str, Any]:
        state = self.state.value

        blockers = []
        for blockers_item_data in self.blockers:
            blockers_item = blockers_item_data.value
            blockers.append(blockers_item)

        email_verified = self.email_verified

        card_verified = self.card_verified

        has_owner = self.has_owner

        email_confirm_required = self.email_confirm_required

        email_confirm_by: None | str
        if isinstance(self.email_confirm_by, datetime.datetime):
            email_confirm_by = self.email_confirm_by.isoformat()
        else:
            email_confirm_by = self.email_confirm_by

        trial_paused_for_email = self.trial_paused_for_email

        trial_paused_for_card = self.trial_paused_for_card

        id_check_required = self.id_check_required

        id_document_uploaded = self.id_document_uploaded

        standing = self.standing.value

        limits = self.limits.to_dict()

        usage = self.usage.to_dict()

        may_order = self.may_order

        legal_name = self.legal_name

        country = self.country

        company_number = self.company_number

        abuse_contact_email = self.abuse_contact_email

        intended_use = self.intended_use

        rejection_reason = self.rejection_reason

        submitted_at: None | str
        if isinstance(self.submitted_at, datetime.datetime):
            submitted_at = self.submitted_at.isoformat()
        else:
            submitted_at = self.submitted_at

        reviewed_at: None | str
        if isinstance(self.reviewed_at, datetime.datetime):
            reviewed_at = self.reviewed_at.isoformat()
        else:
            reviewed_at = self.reviewed_at

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "state": state,
                "blockers": blockers,
                "email_verified": email_verified,
                "card_verified": card_verified,
                "has_owner": has_owner,
                "email_confirm_required": email_confirm_required,
                "email_confirm_by": email_confirm_by,
                "trial_paused_for_email": trial_paused_for_email,
                "trial_paused_for_card": trial_paused_for_card,
                "id_check_required": id_check_required,
                "id_document_uploaded": id_document_uploaded,
                "standing": standing,
                "limits": limits,
                "usage": usage,
                "may_order": may_order,
                "legal_name": legal_name,
                "country": country,
                "company_number": company_number,
                "abuse_contact_email": abuse_contact_email,
                "intended_use": intended_use,
                "rejection_reason": rejection_reason,
                "submitted_at": submitted_at,
                "reviewed_at": reviewed_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.compute_limits import ComputeLimits  # noqa: PLC0415
        from ..models.compute_usage import ComputeUsage  # noqa: PLC0415

        d = dict(src_dict)
        state = ComputeEligibilityState(d.pop("state"))

        blockers = []
        _blockers = d.pop("blockers")
        for blockers_item_data in _blockers:
            blockers_item = ComputeEligibilityBlockersItem(blockers_item_data)

            blockers.append(blockers_item)

        email_verified = d.pop("email_verified")

        card_verified = d.pop("card_verified")

        has_owner = d.pop("has_owner")

        email_confirm_required = d.pop("email_confirm_required")

        def _parse_email_confirm_by(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                email_confirm_by_type_0 = datetime.datetime.fromisoformat(data)

                return email_confirm_by_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        email_confirm_by = _parse_email_confirm_by(d.pop("email_confirm_by"))

        trial_paused_for_email = d.pop("trial_paused_for_email")

        trial_paused_for_card = d.pop("trial_paused_for_card")

        id_check_required = d.pop("id_check_required")

        id_document_uploaded = d.pop("id_document_uploaded")

        standing = ComputeEligibilityStanding(d.pop("standing"))

        limits = ComputeLimits.from_dict(d.pop("limits"))

        usage = ComputeUsage.from_dict(d.pop("usage"))

        may_order = d.pop("may_order")

        legal_name = d.pop("legal_name")

        country = d.pop("country")

        company_number = d.pop("company_number")

        abuse_contact_email = d.pop("abuse_contact_email")

        intended_use = d.pop("intended_use")

        rejection_reason = d.pop("rejection_reason")

        def _parse_submitted_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                submitted_at_type_0 = datetime.datetime.fromisoformat(data)

                return submitted_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        submitted_at = _parse_submitted_at(d.pop("submitted_at"))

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

        compute_eligibility = cls(
            state=state,
            blockers=blockers,
            email_verified=email_verified,
            card_verified=card_verified,
            has_owner=has_owner,
            email_confirm_required=email_confirm_required,
            email_confirm_by=email_confirm_by,
            trial_paused_for_email=trial_paused_for_email,
            trial_paused_for_card=trial_paused_for_card,
            id_check_required=id_check_required,
            id_document_uploaded=id_document_uploaded,
            standing=standing,
            limits=limits,
            usage=usage,
            may_order=may_order,
            legal_name=legal_name,
            country=country,
            company_number=company_number,
            abuse_contact_email=abuse_contact_email,
            intended_use=intended_use,
            rejection_reason=rejection_reason,
            submitted_at=submitted_at,
            reviewed_at=reviewed_at,
        )

        return compute_eligibility
