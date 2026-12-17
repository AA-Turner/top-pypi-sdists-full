from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.promotion_item_kind import PromotionItemKind
from ..models.promotion_item_trial_state import PromotionItemTrialState
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.promotion_benefit import PromotionBenefit


T = TypeVar("T", bound="PromotionItem")


@_attrs_define
class PromotionItem:
    """
    Attributes:
        key (str):
        code (None | str): Typed at checkout, or claimed by link. An auto_apply row also applies with no code. Null for
            a standing offer (nothing to type).
        headline (str):
        body (str):
        terms (str):
        cta_label (str):
        cta_url (str):
        benefit (PromotionBenefit):
        eligible_products (list[str]):
        trial_state (PromotionItemTrialState):
        kind (PromotionItemKind | Unset): `promotion` is a staff-made promotion row. `standing` is an always-on offer
            derived from its own grant path (the cloud starter credit, the hosting-customer Pro plugin discount): never a
            coupon, `code` is null, and `cta_url` is its landing page.
        auto_apply (bool | Unset): Applied automatically at the renewal after the paid months; the code is an
            alternative, never a requirement.
        requires_line (None | str | Unset):
        requires_app (None | str | Unset):
        ends_at (datetime.datetime | None | Unset):
    """

    key: str
    code: None | str
    headline: str
    body: str
    terms: str
    cta_label: str
    cta_url: str
    benefit: PromotionBenefit
    eligible_products: list[str]
    trial_state: PromotionItemTrialState
    kind: PromotionItemKind | Unset = UNSET
    auto_apply: bool | Unset = UNSET
    requires_line: None | str | Unset = UNSET
    requires_app: None | str | Unset = UNSET
    ends_at: datetime.datetime | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        key = self.key

        code: None | str
        code = self.code

        headline = self.headline

        body = self.body

        terms = self.terms

        cta_label = self.cta_label

        cta_url = self.cta_url

        benefit = self.benefit.to_dict()

        eligible_products = self.eligible_products

        trial_state = self.trial_state.value

        kind: str | Unset = UNSET
        if not isinstance(self.kind, Unset):
            kind = self.kind.value

        auto_apply = self.auto_apply

        requires_line: None | str | Unset
        if isinstance(self.requires_line, Unset):
            requires_line = UNSET
        else:
            requires_line = self.requires_line

        requires_app: None | str | Unset
        if isinstance(self.requires_app, Unset):
            requires_app = UNSET
        else:
            requires_app = self.requires_app

        ends_at: None | str | Unset
        if isinstance(self.ends_at, Unset):
            ends_at = UNSET
        elif isinstance(self.ends_at, datetime.datetime):
            ends_at = self.ends_at.isoformat()
        else:
            ends_at = self.ends_at

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "key": key,
                "code": code,
                "headline": headline,
                "body": body,
                "terms": terms,
                "cta_label": cta_label,
                "cta_url": cta_url,
                "benefit": benefit,
                "eligible_products": eligible_products,
                "trial_state": trial_state,
            }
        )
        if kind is not UNSET:
            field_dict["kind"] = kind
        if auto_apply is not UNSET:
            field_dict["auto_apply"] = auto_apply
        if requires_line is not UNSET:
            field_dict["requires_line"] = requires_line
        if requires_app is not UNSET:
            field_dict["requires_app"] = requires_app
        if ends_at is not UNSET:
            field_dict["ends_at"] = ends_at

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.promotion_benefit import PromotionBenefit  # noqa: PLC0415

        d = dict(src_dict)
        key = d.pop("key")

        def _parse_code(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        code = _parse_code(d.pop("code"))

        headline = d.pop("headline")

        body = d.pop("body")

        terms = d.pop("terms")

        cta_label = d.pop("cta_label")

        cta_url = d.pop("cta_url")

        benefit = PromotionBenefit.from_dict(d.pop("benefit"))

        eligible_products = cast(list[str], d.pop("eligible_products"))

        trial_state = PromotionItemTrialState(d.pop("trial_state"))

        _kind = d.pop("kind", UNSET)
        kind: PromotionItemKind | Unset
        if isinstance(_kind, Unset):
            kind = UNSET
        else:
            kind = PromotionItemKind(_kind)

        auto_apply = d.pop("auto_apply", UNSET)

        def _parse_requires_line(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        requires_line = _parse_requires_line(d.pop("requires_line", UNSET))

        def _parse_requires_app(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        requires_app = _parse_requires_app(d.pop("requires_app", UNSET))

        def _parse_ends_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                ends_at_type_0 = datetime.datetime.fromisoformat(data)

                return ends_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        ends_at = _parse_ends_at(d.pop("ends_at", UNSET))

        promotion_item = cls(
            key=key,
            code=code,
            headline=headline,
            body=body,
            terms=terms,
            cta_label=cta_label,
            cta_url=cta_url,
            benefit=benefit,
            eligible_products=eligible_products,
            trial_state=trial_state,
            kind=kind,
            auto_apply=auto_apply,
            requires_line=requires_line,
            requires_app=requires_app,
            ends_at=ends_at,
        )

        promotion_item.additional_properties = d
        return promotion_item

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
