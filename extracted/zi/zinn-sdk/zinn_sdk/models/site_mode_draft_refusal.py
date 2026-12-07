from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.site_mode_draft_refusal_failure_type_0 import SiteModeDraftRefusalFailureType0


T = TypeVar("T", bound="SiteModeDraftRefusal")


@_attrs_define
class SiteModeDraftRefusal:
    """
    Attributes:
        code (str): `trial`, `mode`, `empty`, `unavailable`, or the meter's refusal code.
        detail (str): The authored sentence the customer reads.
        failure (None | SiteModeDraftRefusalFailureType0 | Unset): The vendor-failure class when a provider failed
            (§2.57), else null.
    """

    code: str
    detail: str
    failure: None | SiteModeDraftRefusalFailureType0 | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        from ..models.site_mode_draft_refusal_failure_type_0 import SiteModeDraftRefusalFailureType0  # noqa: PLC0415

        code = self.code

        detail = self.detail

        failure: dict[str, Any] | None | Unset
        if isinstance(self.failure, Unset):
            failure = UNSET
        elif isinstance(self.failure, SiteModeDraftRefusalFailureType0):
            failure = self.failure.to_dict()
        else:
            failure = self.failure

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "code": code,
                "detail": detail,
            }
        )
        if failure is not UNSET:
            field_dict["failure"] = failure

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.site_mode_draft_refusal_failure_type_0 import SiteModeDraftRefusalFailureType0  # noqa: PLC0415

        d = dict(src_dict)
        code = d.pop("code")

        detail = d.pop("detail")

        def _parse_failure(data: object) -> None | SiteModeDraftRefusalFailureType0 | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                failure_type_0 = SiteModeDraftRefusalFailureType0.from_dict(data)

                return failure_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | SiteModeDraftRefusalFailureType0 | Unset, data)

        failure = _parse_failure(d.pop("failure", UNSET))

        site_mode_draft_refusal = cls(
            code=code,
            detail=detail,
            failure=failure,
        )

        return site_mode_draft_refusal
