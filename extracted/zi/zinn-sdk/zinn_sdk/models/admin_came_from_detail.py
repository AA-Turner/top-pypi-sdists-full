from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.admin_came_from_detail_code import AdminCameFromDetailCode

if TYPE_CHECKING:
    from ..models.admin_came_from_touch import AdminCameFromTouch
    from ..models.admin_came_from_utm import AdminCameFromUtm


T = TypeVar("T", bound="AdminCameFromDetail")


@_attrs_define
class AdminCameFromDetail:
    """
    Attributes:
        code (AdminCameFromDetailCode): `touch` a recorded visit; `partner` an account a V1 partner created with no
            visit of ours; `not_recorded_yet` the app has not reported the visit yet; `no_visit` none was ever recorded
            (never guessed).
        partner (str): The partner's name when `code` is `partner`.
        via_partner (str): The partner that created this account, or empty.
        first (AdminCameFromTouch | None): The touch that introduced the account (`code` = `touch`).
        latest (AdminCameFromTouch | None): The latest visit, only when it came through another channel.
        landing (str): The landing page, readable (decoded), or empty.
        utm (AdminCameFromUtm | None):
    """

    code: AdminCameFromDetailCode
    partner: str
    via_partner: str
    first: AdminCameFromTouch | None
    latest: AdminCameFromTouch | None
    landing: str
    utm: AdminCameFromUtm | None
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.admin_came_from_touch import AdminCameFromTouch  # noqa: PLC0415
        from ..models.admin_came_from_utm import AdminCameFromUtm  # noqa: PLC0415

        code = self.code.value

        partner = self.partner

        via_partner = self.via_partner

        first: dict[str, Any] | None
        if isinstance(self.first, AdminCameFromTouch):
            first = self.first.to_dict()
        else:
            first = self.first

        latest: dict[str, Any] | None
        if isinstance(self.latest, AdminCameFromTouch):
            latest = self.latest.to_dict()
        else:
            latest = self.latest

        landing = self.landing

        utm: dict[str, Any] | None
        if isinstance(self.utm, AdminCameFromUtm):
            utm = self.utm.to_dict()
        else:
            utm = self.utm

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "code": code,
                "partner": partner,
                "via_partner": via_partner,
                "first": first,
                "latest": latest,
                "landing": landing,
                "utm": utm,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.admin_came_from_touch import AdminCameFromTouch  # noqa: PLC0415
        from ..models.admin_came_from_utm import AdminCameFromUtm  # noqa: PLC0415

        d = dict(src_dict)
        code = AdminCameFromDetailCode(d.pop("code"))

        partner = d.pop("partner")

        via_partner = d.pop("via_partner")

        def _parse_first(data: object) -> AdminCameFromTouch | None:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                first_type_0 = AdminCameFromTouch.from_dict(data)

                return first_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(AdminCameFromTouch | None, data)

        first = _parse_first(d.pop("first"))

        def _parse_latest(data: object) -> AdminCameFromTouch | None:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                latest_type_0 = AdminCameFromTouch.from_dict(data)

                return latest_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(AdminCameFromTouch | None, data)

        latest = _parse_latest(d.pop("latest"))

        landing = d.pop("landing")

        def _parse_utm(data: object) -> AdminCameFromUtm | None:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                utm_type_0 = AdminCameFromUtm.from_dict(data)

                return utm_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(AdminCameFromUtm | None, data)

        utm = _parse_utm(d.pop("utm"))

        admin_came_from_detail = cls(
            code=code,
            partner=partner,
            via_partner=via_partner,
            first=first,
            latest=latest,
            landing=landing,
            utm=utm,
        )

        admin_came_from_detail.additional_properties = d
        return admin_came_from_detail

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
