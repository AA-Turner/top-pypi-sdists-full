from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.first_run_item_kind import FirstRunItemKind
from ..models.first_run_item_source import FirstRunItemSource
from ..types import UNSET, Unset

T = TypeVar("T", bound="FirstRunItem")


@_attrs_define
class FirstRunItem:
    """
    Attributes:
        key (str): The product: a product-line code, an add-on category or a sign-up key.
        source (FirstRunItemSource):
        ref (str): The trial, subscription or add-on purchase id (the sign-up key for `signup`).
        kind (FirstRunItemKind): `site` — done when a site exists on the line; `feature` — when the product's first
            object exists (a board, monitor, tracked domain…); `site_addon` — when the purchase is attached to a site;
            `service` — when the staff-fulfilled request is with us; `ready` — nothing to set up.
        done (bool):
        next_path (str): The dashboard path of the one next step, plan and line preselected.
        ai_path (None | str): The "Build it with AI" alternative, when there is one.
        kb_slug (str): The KB guide for this product (`/help?article=<slug>`).
        product_line (str): The product-line code, empty for add-ons and sign-up products.
        plan_code (str):
        plan_name (str):
        used (int | None): Sites used on the line (`site` kind only).
        allowed (int | None): The line's site allowance; null when unlimited or not a site product.
        days_left (int | None): Days left on a free trial; null otherwise.
        app (str | Unset): s1014 APPTRIAL — the app picked at trial start (`node`, `python`, `php`, `joomla`…), empty
            when none was.
    """

    key: str
    source: FirstRunItemSource
    ref: str
    kind: FirstRunItemKind
    done: bool
    next_path: str
    ai_path: None | str
    kb_slug: str
    product_line: str
    plan_code: str
    plan_name: str
    used: int | None
    allowed: int | None
    days_left: int | None
    app: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        key = self.key

        source = self.source.value

        ref = self.ref

        kind = self.kind.value

        done = self.done

        next_path = self.next_path

        ai_path: None | str
        ai_path = self.ai_path

        kb_slug = self.kb_slug

        product_line = self.product_line

        plan_code = self.plan_code

        plan_name = self.plan_name

        used: int | None
        used = self.used

        allowed: int | None
        allowed = self.allowed

        days_left: int | None
        days_left = self.days_left

        app = self.app

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "key": key,
                "source": source,
                "ref": ref,
                "kind": kind,
                "done": done,
                "next_path": next_path,
                "ai_path": ai_path,
                "kb_slug": kb_slug,
                "product_line": product_line,
                "plan_code": plan_code,
                "plan_name": plan_name,
                "used": used,
                "allowed": allowed,
                "days_left": days_left,
            }
        )
        if app is not UNSET:
            field_dict["app"] = app

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        key = d.pop("key")

        source = FirstRunItemSource(d.pop("source"))

        ref = d.pop("ref")

        kind = FirstRunItemKind(d.pop("kind"))

        done = d.pop("done")

        next_path = d.pop("next_path")

        def _parse_ai_path(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        ai_path = _parse_ai_path(d.pop("ai_path"))

        kb_slug = d.pop("kb_slug")

        product_line = d.pop("product_line")

        plan_code = d.pop("plan_code")

        plan_name = d.pop("plan_name")

        def _parse_used(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        used = _parse_used(d.pop("used"))

        def _parse_allowed(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        allowed = _parse_allowed(d.pop("allowed"))

        def _parse_days_left(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        days_left = _parse_days_left(d.pop("days_left"))

        app = d.pop("app", UNSET)

        first_run_item = cls(
            key=key,
            source=source,
            ref=ref,
            kind=kind,
            done=done,
            next_path=next_path,
            ai_path=ai_path,
            kb_slug=kb_slug,
            product_line=product_line,
            plan_code=plan_code,
            plan_name=plan_name,
            used=used,
            allowed=allowed,
            days_left=days_left,
            app=app,
        )

        first_run_item.additional_properties = d
        return first_run_item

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
