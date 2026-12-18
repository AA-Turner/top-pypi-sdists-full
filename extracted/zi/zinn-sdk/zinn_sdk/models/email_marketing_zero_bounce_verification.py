from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.email_marketing_zero_bounce_verification_mode import EmailMarketingZeroBounceVerificationMode

if TYPE_CHECKING:
    from ..models.email_marketing_zero_bounce_verification_skipped_by_verdict import (
        EmailMarketingZeroBounceVerificationSkippedByVerdict,
    )


T = TypeVar("T", bound="EmailMarketingZeroBounceVerification")


@_attrs_define
class EmailMarketingZeroBounceVerification:
    """
    Attributes:
        mode (EmailMarketingZeroBounceVerificationMode):
        checked (int): Addresses sent to ZeroBounce for this campaign (one credit each, except `unknown`).
        reused (int): Addresses whose verdict from the last 90 days was reused: no credit spent.
        skipped (int): Recipients not sent to because of their verdict.
        skipped_by_verdict (EmailMarketingZeroBounceVerificationSkippedByVerdict): Skipped recipients per ZeroBounce
            status (invalid, spamtrap, abuse, do_not_mail, catch-all, unknown).
    """

    mode: EmailMarketingZeroBounceVerificationMode
    checked: int
    reused: int
    skipped: int
    skipped_by_verdict: EmailMarketingZeroBounceVerificationSkippedByVerdict
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        mode = self.mode.value

        checked = self.checked

        reused = self.reused

        skipped = self.skipped

        skipped_by_verdict = self.skipped_by_verdict.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "mode": mode,
                "checked": checked,
                "reused": reused,
                "skipped": skipped,
                "skipped_by_verdict": skipped_by_verdict,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.email_marketing_zero_bounce_verification_skipped_by_verdict import (
            EmailMarketingZeroBounceVerificationSkippedByVerdict,  # noqa: PLC0415
        )

        d = dict(src_dict)
        mode = EmailMarketingZeroBounceVerificationMode(d.pop("mode"))

        checked = d.pop("checked")

        reused = d.pop("reused")

        skipped = d.pop("skipped")

        skipped_by_verdict = EmailMarketingZeroBounceVerificationSkippedByVerdict.from_dict(d.pop("skipped_by_verdict"))

        email_marketing_zero_bounce_verification = cls(
            mode=mode,
            checked=checked,
            reused=reused,
            skipped=skipped,
            skipped_by_verdict=skipped_by_verdict,
        )

        email_marketing_zero_bounce_verification.additional_properties = d
        return email_marketing_zero_bounce_verification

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
