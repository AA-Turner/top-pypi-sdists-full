from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define

from ..models.cdn_swap_request_to_kind import CdnSwapRequestToKind
from ..models.cdn_swap_request_to_vendor import CdnSwapRequestToVendor
from ..types import UNSET, Unset

T = TypeVar("T", bound="CdnSwapRequest")


@_attrs_define
class CdnSwapRequest:
    """Where to move this site's CDN.

    ⛔ `to_kind` has no default, deliberately: a default here would be a destructive one reached by omission, which is
    the same reason `CdnSwitch.to_own` is required.

        Attributes:
            to_kind (CdnSwapRequestToKind):
            to_account_id (None | Unset | UUID): Required when `to_kind` is `own`. ⛔ Must be one of **your own** connected
                accounts: an id naming a platform pool account is refused rather than honoured, because which pool account a
                site sits on is the footprint balancer's decision.
            footprint_acknowledged (bool | Unset): Required to move a Footprint-Free site off our pool (owner ruling G-3).
            passthrough_target (str | Unset): Required when `to_kind` is `passthrough` — the edge hostname your own CDN
                serves this site from. ⛔ Refused together with `to_account_id`: those are opposite operations and guessing which
                was meant is how a site ends up somewhere nobody chose.
            passthrough_label (str | Unset):
            to_vendor (CdnSwapRequestToVendor | Unset): DAY-0891. Footprint-Free line, `to_kind: platform` only: the pool
                network to move onto, one of the `vendor`s of a `pins_vendor` row from `…/cdn/targets`. Omitted, we choose. A
                network this site cannot be placed on is refused (`refusal.cdn.networkNotOffered`); on a platform preview
                address, a network that cannot be given its certificate is refused
                (`refusal.cdn.networkCannotCarryCertificate`).
    """

    to_kind: CdnSwapRequestToKind
    to_account_id: None | Unset | UUID = UNSET
    footprint_acknowledged: bool | Unset = UNSET
    passthrough_target: str | Unset = UNSET
    passthrough_label: str | Unset = UNSET
    to_vendor: CdnSwapRequestToVendor | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        to_kind = self.to_kind.value

        to_account_id: None | str | Unset
        if isinstance(self.to_account_id, Unset):
            to_account_id = UNSET
        elif isinstance(self.to_account_id, UUID):
            to_account_id = str(self.to_account_id)
        else:
            to_account_id = self.to_account_id

        footprint_acknowledged = self.footprint_acknowledged

        passthrough_target = self.passthrough_target

        passthrough_label = self.passthrough_label

        to_vendor: str | Unset = UNSET
        if not isinstance(self.to_vendor, Unset):
            to_vendor = self.to_vendor.value

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "to_kind": to_kind,
            }
        )
        if to_account_id is not UNSET:
            field_dict["to_account_id"] = to_account_id
        if footprint_acknowledged is not UNSET:
            field_dict["footprint_acknowledged"] = footprint_acknowledged
        if passthrough_target is not UNSET:
            field_dict["passthrough_target"] = passthrough_target
        if passthrough_label is not UNSET:
            field_dict["passthrough_label"] = passthrough_label
        if to_vendor is not UNSET:
            field_dict["to_vendor"] = to_vendor

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        to_kind = CdnSwapRequestToKind(d.pop("to_kind"))

        def _parse_to_account_id(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                to_account_id_type_0 = UUID(data)

                return to_account_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        to_account_id = _parse_to_account_id(d.pop("to_account_id", UNSET))

        footprint_acknowledged = d.pop("footprint_acknowledged", UNSET)

        passthrough_target = d.pop("passthrough_target", UNSET)

        passthrough_label = d.pop("passthrough_label", UNSET)

        _to_vendor = d.pop("to_vendor", UNSET)
        to_vendor: CdnSwapRequestToVendor | Unset
        if isinstance(_to_vendor, Unset):
            to_vendor = UNSET
        else:
            to_vendor = CdnSwapRequestToVendor(_to_vendor)

        cdn_swap_request = cls(
            to_kind=to_kind,
            to_account_id=to_account_id,
            footprint_acknowledged=footprint_acknowledged,
            passthrough_target=passthrough_target,
            passthrough_label=passthrough_label,
            to_vendor=to_vendor,
        )

        return cdn_swap_request
