from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, BinaryIO, Generator, TextIO, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.run_refused_error import RunRefusedError
from ..types import UNSET, Unset

T = TypeVar("T", bound="RunRefused")


@_attrs_define
class RunRefused:
    """A deploy or an adoption refused, `error` saying why:
    - `preview_failed`: the preview did not succeed;
    - `preview_expired`: the preview is over an hour old (ad platforms change
    on their own): preview again;
    - `refresh_failed`: the refresh did not succeed;
    - `refresh_expired`: the refresh is over an hour old: refresh again;
    - `state_moved`: a deploy or an adoption changed the state since the
    preview or the refresh: run it again;
    - `run_in_progress`: another deploy or adoption of the campaign is running;
    - `state_unknown`: an earlier deploy's state never came back, so what the
    campaign's resources are is unknown until someone settles it.

        Attributes:
            error (RunRefusedError):
            error_description (str):
    """

    error: RunRefusedError
    error_description: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        error = self.error.value

        error_description = self.error_description

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "error": error,
                "error_description": error_description,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        error = RunRefusedError(d.pop("error"))

        error_description = d.pop("error_description")

        run_refused = cls(
            error=error,
            error_description=error_description,
        )

        run_refused.additional_properties = d
        return run_refused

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
