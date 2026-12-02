from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.payment_provider_test_result_status import PaymentProviderTestResultStatus

T = TypeVar("T", bound="PaymentProviderTestResult")


@_attrs_define
class PaymentProviderTestResult:
    """What the provider said. A rejected credential is a 200 with `ok:false`.

    Attributes:
        status (PaymentProviderTestResultStatus):
        detail (str): Authored copy naming what to check. Never the vendor's own error text — a Stripe exception can
            echo a partially-redacted key (§2.4).
        ok (bool):
        stored (bool): Whether the verdict was written to the provider's row. `false` on a first-setup test, where the
            credentials have been typed but never saved, so there is no row to record it against — the provider was
            genuinely asked and genuinely answered, but nothing remembers it. The admin screen re-tests after the first save
            so a stored verdict always describes stored credentials.
    """

    status: PaymentProviderTestResultStatus
    detail: str
    ok: bool
    stored: bool
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        status = self.status.value

        detail = self.detail

        ok = self.ok

        stored = self.stored

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "status": status,
                "detail": detail,
                "ok": ok,
                "stored": stored,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        status = PaymentProviderTestResultStatus(d.pop("status"))

        detail = d.pop("detail")

        ok = d.pop("ok")

        stored = d.pop("stored")

        payment_provider_test_result = cls(
            status=status,
            detail=detail,
            ok=ok,
            stored=stored,
        )

        payment_provider_test_result.additional_properties = d
        return payment_provider_test_result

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
