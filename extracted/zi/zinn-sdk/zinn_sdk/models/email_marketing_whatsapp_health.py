from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.email_marketing_whatsapp_health_state import EmailMarketingWhatsappHealthState
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.email_marketing_whatsapp_health_reasons_item import EmailMarketingWhatsappHealthReasonsItem


T = TypeVar("T", bound="EmailMarketingWhatsappHealth")


@_attrs_define
class EmailMarketingWhatsappHealth:
    """Whether Meta lets the organisation's OWN WhatsApp Business Account send (docs/1052 §3.5j), as last read
    (`checked_at`). `blocked`: Meta refuses its messages and our sends are refused with `whatsapp_cannot_send` until
    every blocking reason is fixed. `limited`: sends go out, capped. `unknown`: Meta could not be read yet (not blocked
    by us). `not_connected`: no account. Each reason says where it is fixed: `meta` = a Meta Business page (open in a
    new tab), `app` = a dashboard path.

        Attributes:
            state (EmailMarketingWhatsappHealthState):
            reasons (list[EmailMarketingWhatsappHealthReasonsItem]):
            checked_at (datetime.datetime | None):
            templates_approved (int | None | Unset):
            messaging_limit_tier (str | Unset):
            check_error (str | Unset): "unavailable" when the last read failed (the verdict shown is the one before).
    """

    state: EmailMarketingWhatsappHealthState
    reasons: list[EmailMarketingWhatsappHealthReasonsItem]
    checked_at: datetime.datetime | None
    templates_approved: int | None | Unset = UNSET
    messaging_limit_tier: str | Unset = UNSET
    check_error: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        state = self.state.value

        reasons = []
        for reasons_item_data in self.reasons:
            reasons_item = reasons_item_data.to_dict()
            reasons.append(reasons_item)

        checked_at: None | str
        if isinstance(self.checked_at, datetime.datetime):
            checked_at = self.checked_at.isoformat()
        else:
            checked_at = self.checked_at

        templates_approved: int | None | Unset
        if isinstance(self.templates_approved, Unset):
            templates_approved = UNSET
        else:
            templates_approved = self.templates_approved

        messaging_limit_tier = self.messaging_limit_tier

        check_error = self.check_error

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "state": state,
                "reasons": reasons,
                "checked_at": checked_at,
            }
        )
        if templates_approved is not UNSET:
            field_dict["templates_approved"] = templates_approved
        if messaging_limit_tier is not UNSET:
            field_dict["messaging_limit_tier"] = messaging_limit_tier
        if check_error is not UNSET:
            field_dict["check_error"] = check_error

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.email_marketing_whatsapp_health_reasons_item import EmailMarketingWhatsappHealthReasonsItem  # noqa: PLC0415

        d = dict(src_dict)
        state = EmailMarketingWhatsappHealthState(d.pop("state"))

        reasons = []
        _reasons = d.pop("reasons")
        for reasons_item_data in _reasons:
            reasons_item = EmailMarketingWhatsappHealthReasonsItem.from_dict(reasons_item_data)

            reasons.append(reasons_item)

        def _parse_checked_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                checked_at_type_0 = datetime.datetime.fromisoformat(data)

                return checked_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        checked_at = _parse_checked_at(d.pop("checked_at"))

        def _parse_templates_approved(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        templates_approved = _parse_templates_approved(d.pop("templates_approved", UNSET))

        messaging_limit_tier = d.pop("messaging_limit_tier", UNSET)

        check_error = d.pop("check_error", UNSET)

        email_marketing_whatsapp_health = cls(
            state=state,
            reasons=reasons,
            checked_at=checked_at,
            templates_approved=templates_approved,
            messaging_limit_tier=messaging_limit_tier,
            check_error=check_error,
        )

        email_marketing_whatsapp_health.additional_properties = d
        return email_marketing_whatsapp_health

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
