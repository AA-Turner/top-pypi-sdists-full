from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="SyndicationConnectField")


@_attrs_define
class SyndicationConnectField:
    """
    Attributes:
        name (str):  Example: app_password.
        label_code (str): ⛔ A code, never a sentence — the dashboard owns the words, in 58 locales.
        secret (bool): A secret value goes to Vault and is never returned by this API.
        is_required (bool): ⛔ `is_required`, not `required` — `Field.required` is DRF's own attribute.
        choices (list[str] | Unset): A closed set of values, rendered as a picker (Mastodon `visibility`: public,
            unlisted, private, direct). Empty means free text. A value outside the set is a 422 `INVALID_CHOICE` on connect
            and on edit.
    """

    name: str
    label_code: str
    secret: bool
    is_required: bool
    choices: list[str] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        name = self.name

        label_code = self.label_code

        secret = self.secret

        is_required = self.is_required

        choices: list[str] | Unset = UNSET
        if not isinstance(self.choices, Unset):
            choices = self.choices

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "name": name,
                "label_code": label_code,
                "secret": secret,
                "is_required": is_required,
            }
        )
        if choices is not UNSET:
            field_dict["choices"] = choices

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        name = d.pop("name")

        label_code = d.pop("label_code")

        secret = d.pop("secret")

        is_required = d.pop("is_required")

        choices = cast(list[str], d.pop("choices", UNSET))

        syndication_connect_field = cls(
            name=name,
            label_code=label_code,
            secret=secret,
            is_required=is_required,
            choices=choices,
        )

        syndication_connect_field.additional_properties = d
        return syndication_connect_field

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
