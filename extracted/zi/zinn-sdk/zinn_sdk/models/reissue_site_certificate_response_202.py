from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

T = TypeVar("T", bound="ReissueSiteCertificateResponse202")


@_attrs_define
class ReissueSiteCertificateResponse202:
    """
    Attributes:
        started (bool): False when a re-issue for this site was already running.
    """

    started: bool

    def to_dict(self) -> dict[str, Any]:
        started = self.started

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "started": started,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        started = d.pop("started")

        reissue_site_certificate_response_202 = cls(
            started=started,
        )

        return reissue_site_certificate_response_202
