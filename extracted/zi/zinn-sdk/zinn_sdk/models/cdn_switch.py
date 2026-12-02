from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

from ..types import UNSET, Unset

T = TypeVar("T", bound="CdnSwitch")


@_attrs_define
class CdnSwitch:
    """
    Attributes:
        to_own (bool): `true` moves the site onto your own connected Cloudflare account; `false` returns it to Zinn®'s
            pool.
        footprint_acknowledged (bool | Unset): Required to move a **Footprint-Free** site onto your own account (owner
            ruling G-3): every site on that account can be linked to every other one on it, which is the connection the line
            exists to prevent. ⭐ Not required to move back — that restores the line's default and warns nobody. ⚖️ Ruling
            AB-5 requires it for a move to `passthrough` too.
        passthrough_target (str | Unset): Present ⇒ move this site to **passthrough** (⚖️ ruling AB-5): publish this
            edge hostname as the domain's answer and remove our zone. Absent ⇒ `to_own` decides, exactly as before.

            ⛔ `to_own: true` **together with** this field is refused rather than resolved. "Move me onto my own connected
            account" and "publish this foreign edge hostname" are opposite operations, and guessing which one a
            contradictory request meant is how a site ends up somewhere nobody chose.

            ⭐ `to_own` stays **required** deliberately: making it optional would mean a client that forgot it silently moved
            the site to our pool — a destructive default reached by omission.
        passthrough_label (str | Unset): Optional free-text name for the CDN the customer runs themselves.
    """

    to_own: bool
    footprint_acknowledged: bool | Unset = UNSET
    passthrough_target: str | Unset = UNSET
    passthrough_label: str | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        to_own = self.to_own

        footprint_acknowledged = self.footprint_acknowledged

        passthrough_target = self.passthrough_target

        passthrough_label = self.passthrough_label

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "to_own": to_own,
            }
        )
        if footprint_acknowledged is not UNSET:
            field_dict["footprint_acknowledged"] = footprint_acknowledged
        if passthrough_target is not UNSET:
            field_dict["passthrough_target"] = passthrough_target
        if passthrough_label is not UNSET:
            field_dict["passthrough_label"] = passthrough_label

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        to_own = d.pop("to_own")

        footprint_acknowledged = d.pop("footprint_acknowledged", UNSET)

        passthrough_target = d.pop("passthrough_target", UNSET)

        passthrough_label = d.pop("passthrough_label", UNSET)

        cdn_switch = cls(
            to_own=to_own,
            footprint_acknowledged=footprint_acknowledged,
            passthrough_target=passthrough_target,
            passthrough_label=passthrough_label,
        )

        return cdn_switch
