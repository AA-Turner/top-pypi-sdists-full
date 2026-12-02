from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.ads_account_checks_reconcile_google_type_0 import AdsAccountChecksReconcileGoogleType0
    from ..models.ads_account_checks_reconcile_states import AdsAccountChecksReconcileStates


T = TypeVar("T", bound="AdsAccountChecksReconcile")


@_attrs_define
class AdsAccountChecksReconcile:
    """za-87 — the customer's outcomes of the window against Google's latest count of them. `states` splits the difference:
    `processing` = uploaded in the last two days (Google reports hours later, so not counted yet — not a loss);
    `queued`, `refused` (by Google), `not_uploadable`; `no_ad_click` = not from an advert click, nothing to attribute.

        Attributes:
            from_ad_click (int):
            states (AdsAccountChecksReconcileStates):
            google (AdsAccountChecksReconcileGoogleType0 | None): The latest tracking check; null = none has run yet.
    """

    from_ad_click: int
    states: AdsAccountChecksReconcileStates
    google: AdsAccountChecksReconcileGoogleType0 | None
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.ads_account_checks_reconcile_google_type_0 import AdsAccountChecksReconcileGoogleType0  # noqa: PLC0415

        from_ad_click = self.from_ad_click

        states = self.states.to_dict()

        google: dict[str, Any] | None
        if isinstance(self.google, AdsAccountChecksReconcileGoogleType0):
            google = self.google.to_dict()
        else:
            google = self.google

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "from_ad_click": from_ad_click,
                "states": states,
                "google": google,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ads_account_checks_reconcile_google_type_0 import AdsAccountChecksReconcileGoogleType0  # noqa: PLC0415
        from ..models.ads_account_checks_reconcile_states import AdsAccountChecksReconcileStates  # noqa: PLC0415

        d = dict(src_dict)
        from_ad_click = d.pop("from_ad_click")

        states = AdsAccountChecksReconcileStates.from_dict(d.pop("states"))

        def _parse_google(data: object) -> AdsAccountChecksReconcileGoogleType0 | None:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                google_type_0 = AdsAccountChecksReconcileGoogleType0.from_dict(data)

                return google_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(AdsAccountChecksReconcileGoogleType0 | None, data)

        google = _parse_google(d.pop("google"))

        ads_account_checks_reconcile = cls(
            from_ad_click=from_ad_click,
            states=states,
            google=google,
        )

        ads_account_checks_reconcile.additional_properties = d
        return ads_account_checks_reconcile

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
