from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.site_domain_check_code_type_1 import SiteDomainCheckCodeType1
from ..models.site_domain_check_code_type_2_type_1 import SiteDomainCheckCodeType2Type1
from ..models.site_domain_check_code_type_3_type_1 import SiteDomainCheckCodeType3Type1

T = TypeVar("T", bound="SiteDomainCheck")


@_attrs_define
class SiteDomainCheck:
    """The early verdict on a new site's domain (`checkSiteDomain`).

    Attributes:
        primary_domain (str): The domain that was checked, normalized (lower case, no trailing dot).
        ok (bool): `true` when `createSite` would not refuse this domain for the checked reason.
        code (None | SiteDomainCheckCodeType1 | SiteDomainCheckCodeType2Type1 | SiteDomainCheckCodeType3Type1): The
            refusal code `createSite` would put on `primary_domain`, or `null`.
        message (str): The refusal sentence (English; clients render from `code`), or empty.
        unregistered (None | str): The registrable domain when its registry says it is not registered yet (a warning
            only; the create is not refused), or `null` when it is registered or the registry could not tell.
    """

    primary_domain: str
    ok: bool
    code: None | SiteDomainCheckCodeType1 | SiteDomainCheckCodeType2Type1 | SiteDomainCheckCodeType3Type1
    message: str
    unregistered: None | str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        primary_domain = self.primary_domain

        ok = self.ok

        code: None | str
        if isinstance(self.code, SiteDomainCheckCodeType1):
            code = self.code.value
        elif isinstance(self.code, SiteDomainCheckCodeType2Type1):
            code = self.code.value
        elif isinstance(self.code, SiteDomainCheckCodeType3Type1):
            code = self.code.value
        else:
            code = self.code

        message = self.message

        unregistered: None | str
        unregistered = self.unregistered

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "primary_domain": primary_domain,
                "ok": ok,
                "code": code,
                "message": message,
                "unregistered": unregistered,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        primary_domain = d.pop("primary_domain")

        ok = d.pop("ok")

        def _parse_code(
            data: object,
        ) -> None | SiteDomainCheckCodeType1 | SiteDomainCheckCodeType2Type1 | SiteDomainCheckCodeType3Type1:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                code_type_1 = SiteDomainCheckCodeType1(data)

                return code_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            try:
                if not isinstance(data, str):
                    raise TypeError()
                code_type_2_type_1 = SiteDomainCheckCodeType2Type1(data)

                return code_type_2_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            try:
                if not isinstance(data, str):
                    raise TypeError()
                code_type_3_type_1 = SiteDomainCheckCodeType3Type1(data)

                return code_type_3_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(
                None | SiteDomainCheckCodeType1 | SiteDomainCheckCodeType2Type1 | SiteDomainCheckCodeType3Type1, data
            )

        code = _parse_code(d.pop("code"))

        message = d.pop("message")

        def _parse_unregistered(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        unregistered = _parse_unregistered(d.pop("unregistered"))

        site_domain_check = cls(
            primary_domain=primary_domain,
            ok=ok,
            code=code,
            message=message,
            unregistered=unregistered,
        )

        site_domain_check.additional_properties = d
        return site_domain_check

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
