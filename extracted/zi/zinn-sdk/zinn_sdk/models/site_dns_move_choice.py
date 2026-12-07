from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.site_dns_move_choice_refused_type_1 import SiteDnsMoveChoiceRefusedType1
from ..models.site_dns_move_choice_refused_type_2_type_1 import SiteDnsMoveChoiceRefusedType2Type1
from ..models.site_dns_move_choice_refused_type_3_type_1 import SiteDnsMoveChoiceRefusedType3Type1

if TYPE_CHECKING:
    from ..models.extra import Extra


T = TypeVar("T", bound="SiteDnsMoveChoice")


@_attrs_define
class SiteDnsMoveChoice:
    """
    Attributes:
        vendor (str):  Example: route53.
        own_source (bool): P6e-035: true when the site runs on the customer's own DNS account and this choice moves it
            onto Zinn® DNS. Records are copied, the customer sets `nameservers` at their registrar, and their own zone is
            never deleted.
        refused (None | SiteDnsMoveChoiceRefusedType1 | SiteDnsMoveChoiceRefusedType2Type1 |
            SiteDnsMoveChoiceRefusedType3Type1): Why the CDN in front of this site cannot work with this DNS provider, or
            null when it can. Shown disabled with the reason, never hidden (DAY-0900). `cdn_runs_dns`: the CDN is the
            authoritative zone itself (Cloudflare), so DNS must stay with it; `incompatible`: a named vendor pair that
            cannot work; `no_apex`: the bare domain could not resolve (no ALIAS record at that DNS, and no fixed edge
            address to point an A record at). A POST to such a provider is refused.
        cdn (str): The CDN vendor the `refused` answer was computed for; empty when the site has no CDN. Example:
            cloudflare.
        paid (bool): True: bought as the add-on `code`, never POSTed.
        code (None | str): The add-on that buys this provider for the site (paid only). Example: dns_route53_pool.
        extra (Extra | None): The add-on's priced catalogue row (paid only), so the purchase review prices from the
            catalogue.
    """

    vendor: str
    own_source: bool
    refused: (
        None | SiteDnsMoveChoiceRefusedType1 | SiteDnsMoveChoiceRefusedType2Type1 | SiteDnsMoveChoiceRefusedType3Type1
    )
    cdn: str
    paid: bool
    code: None | str
    extra: Extra | None
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.extra import Extra  # noqa: PLC0415

        vendor = self.vendor

        own_source = self.own_source

        refused: None | str
        if isinstance(self.refused, SiteDnsMoveChoiceRefusedType1):
            refused = self.refused.value
        elif isinstance(self.refused, SiteDnsMoveChoiceRefusedType2Type1):
            refused = self.refused.value
        elif isinstance(self.refused, SiteDnsMoveChoiceRefusedType3Type1):
            refused = self.refused.value
        else:
            refused = self.refused

        cdn = self.cdn

        paid = self.paid

        code: None | str
        code = self.code

        extra: dict[str, Any] | None
        if isinstance(self.extra, Extra):
            extra = self.extra.to_dict()
        else:
            extra = self.extra

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "vendor": vendor,
                "own_source": own_source,
                "refused": refused,
                "cdn": cdn,
                "paid": paid,
                "code": code,
                "extra": extra,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.extra import Extra  # noqa: PLC0415

        d = dict(src_dict)
        vendor = d.pop("vendor")

        own_source = d.pop("own_source")

        def _parse_refused(
            data: object,
        ) -> (
            None
            | SiteDnsMoveChoiceRefusedType1
            | SiteDnsMoveChoiceRefusedType2Type1
            | SiteDnsMoveChoiceRefusedType3Type1
        ):
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                refused_type_1 = SiteDnsMoveChoiceRefusedType1(data)

                return refused_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            try:
                if not isinstance(data, str):
                    raise TypeError()
                refused_type_2_type_1 = SiteDnsMoveChoiceRefusedType2Type1(data)

                return refused_type_2_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            try:
                if not isinstance(data, str):
                    raise TypeError()
                refused_type_3_type_1 = SiteDnsMoveChoiceRefusedType3Type1(data)

                return refused_type_3_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(
                None
                | SiteDnsMoveChoiceRefusedType1
                | SiteDnsMoveChoiceRefusedType2Type1
                | SiteDnsMoveChoiceRefusedType3Type1,
                data,
            )

        refused = _parse_refused(d.pop("refused"))

        cdn = d.pop("cdn")

        paid = d.pop("paid")

        def _parse_code(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        code = _parse_code(d.pop("code"))

        def _parse_extra(data: object) -> Extra | None:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                extra_type_0 = Extra.from_dict(data)

                return extra_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(Extra | None, data)

        extra = _parse_extra(d.pop("extra"))

        site_dns_move_choice = cls(
            vendor=vendor,
            own_source=own_source,
            refused=refused,
            cdn=cdn,
            paid=paid,
            code=code,
            extra=extra,
        )

        site_dns_move_choice.additional_properties = d
        return site_dns_move_choice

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
