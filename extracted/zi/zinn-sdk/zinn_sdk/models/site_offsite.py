from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.offsite_copy import OffsiteCopy
    from ..models.site_offsite_policy_type_0 import SiteOffsitePolicyType0


T = TypeVar("T", bound="SiteOffsite")


@_attrs_define
class SiteOffsite:
    """
    Attributes:
        site_id (UUID):
        entitled (bool):
        extra_code (str):
        retention_choices (list[int]):
        policy (None | SiteOffsitePolicyType0):
        copies (list[OffsiteCopy]):
    """

    site_id: UUID
    entitled: bool
    extra_code: str
    retention_choices: list[int]
    policy: None | SiteOffsitePolicyType0
    copies: list[OffsiteCopy]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.site_offsite_policy_type_0 import SiteOffsitePolicyType0  # noqa: PLC0415

        site_id = str(self.site_id)

        entitled = self.entitled

        extra_code = self.extra_code

        retention_choices = self.retention_choices

        policy: dict[str, Any] | None
        if isinstance(self.policy, SiteOffsitePolicyType0):
            policy = self.policy.to_dict()
        else:
            policy = self.policy

        copies = []
        for copies_item_data in self.copies:
            copies_item = copies_item_data.to_dict()
            copies.append(copies_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "site_id": site_id,
                "entitled": entitled,
                "extra_code": extra_code,
                "retention_choices": retention_choices,
                "policy": policy,
                "copies": copies,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.offsite_copy import OffsiteCopy  # noqa: PLC0415
        from ..models.site_offsite_policy_type_0 import SiteOffsitePolicyType0  # noqa: PLC0415

        d = dict(src_dict)
        site_id = UUID(d.pop("site_id"))

        entitled = d.pop("entitled")

        extra_code = d.pop("extra_code")

        retention_choices = cast(list[int], d.pop("retention_choices"))

        def _parse_policy(data: object) -> None | SiteOffsitePolicyType0:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                policy_type_0 = SiteOffsitePolicyType0.from_dict(data)

                return policy_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | SiteOffsitePolicyType0, data)

        policy = _parse_policy(d.pop("policy"))

        copies = []
        _copies = d.pop("copies")
        for copies_item_data in _copies:
            copies_item = OffsiteCopy.from_dict(copies_item_data)

            copies.append(copies_item)

        site_offsite = cls(
            site_id=site_id,
            entitled=entitled,
            extra_code=extra_code,
            retention_choices=retention_choices,
            policy=policy,
            copies=copies,
        )

        site_offsite.additional_properties = d
        return site_offsite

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
