from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

T = TypeVar("T", bound="StatusIncidentResolve")


@_attrs_define
class StatusIncidentResolve:
    """
    Attributes:
        body (str): What was wrong and what you did. It becomes the last line of the public record.
    """

    body: str

    def to_dict(self) -> dict[str, Any]:
        body = self.body

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "body": body,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        body = d.pop("body")

        status_incident_resolve = cls(
            body=body,
        )

        return status_incident_resolve
