from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.vendor_failure import VendorFailure


T = TypeVar("T", bound="EmailMarketingColdAddressCheck")


@_attrs_define
class EmailMarketingColdAddressCheck:
    """The address check of this import's leads (one GET of one import only). It runs with the org's own ZeroBounce key,
    one credit per address. The run is org-wide, so org_pending and to_check cover every pending lead of the org (not
    only this import); to_check is exactly what the next run sends to ZeroBounce (pending leads minus addresses with a
    fresh verdict).

        Attributes:
            active (bool): The org has a ZeroBounce key connected.
            pending (int): This import's leads not checked yet.
            org_pending (int): Every lead of the org not checked yet.
            to_check (int): ZeroBounce credits the next run spends.
            failure (None | VendorFailure): Why the last check stopped with leads unchecked (null when it did not): the
                customer's own key refused (credential_problem, with the ZeroBounce keys page), their ZeroBounce balance empty
                (credential_problem, code provider_billing, with the pricing page and no keys page), a reply naming both the key
                and the credits (credential_problem with BOTH the keys page and the pricing page), a ZeroBounce outage
                (provider_outage, with its status page) or our side (our_fault).
            valid (int):
            risky (int):
            invalid (int):
            catch_all (int):
            unchecked (int):
    """

    active: bool
    pending: int
    org_pending: int
    to_check: int
    failure: None | VendorFailure
    valid: int
    risky: int
    invalid: int
    catch_all: int
    unchecked: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.vendor_failure import VendorFailure  # noqa: PLC0415

        active = self.active

        pending = self.pending

        org_pending = self.org_pending

        to_check = self.to_check

        failure: dict[str, Any] | None
        if isinstance(self.failure, VendorFailure):
            failure = self.failure.to_dict()
        else:
            failure = self.failure

        valid = self.valid

        risky = self.risky

        invalid = self.invalid

        catch_all = self.catch_all

        unchecked = self.unchecked

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "active": active,
                "pending": pending,
                "org_pending": org_pending,
                "to_check": to_check,
                "failure": failure,
                "valid": valid,
                "risky": risky,
                "invalid": invalid,
                "catch_all": catch_all,
                "unchecked": unchecked,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.vendor_failure import VendorFailure  # noqa: PLC0415

        d = dict(src_dict)
        active = d.pop("active")

        pending = d.pop("pending")

        org_pending = d.pop("org_pending")

        to_check = d.pop("to_check")

        def _parse_failure(data: object) -> None | VendorFailure:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                failure_type_1 = VendorFailure.from_dict(data)

                return failure_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | VendorFailure, data)

        failure = _parse_failure(d.pop("failure"))

        valid = d.pop("valid")

        risky = d.pop("risky")

        invalid = d.pop("invalid")

        catch_all = d.pop("catch_all")

        unchecked = d.pop("unchecked")

        email_marketing_cold_address_check = cls(
            active=active,
            pending=pending,
            org_pending=org_pending,
            to_check=to_check,
            failure=failure,
            valid=valid,
            risky=risky,
            invalid=invalid,
            catch_all=catch_all,
            unchecked=unchecked,
        )

        email_marketing_cold_address_check.additional_properties = d
        return email_marketing_cold_address_check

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
