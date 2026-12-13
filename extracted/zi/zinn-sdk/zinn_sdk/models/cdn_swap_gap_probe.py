from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define

from ..models.cdn_swap_gap_probe_state import CdnSwapGapProbeState

T = TypeVar("T", bound="CdnSwapGapProbe")


@_attrs_define
class CdnSwapGapProbe:
    """What the outside probe measured during a CDN move: public GETs of http and https, apex and www, every few seconds
    from the start of the move to past its cut-over. Only names that served when the move started are watched.

        Attributes:
            state (CdnSwapGapProbeState): `none` for a move made before the probe existed.
            samples (int):
            longest_gap_seconds (int | None): The longest time one watched name was not served; `null` when no probe ran.
            longest_gap_url (str):
            open_gap (bool): True when a name was still not served when the watch ended.
            cert_error_url (str): The https name a certificate error was first seen on, or empty.
            names (list[str]):
    """

    state: CdnSwapGapProbeState
    samples: int
    longest_gap_seconds: int | None
    longest_gap_url: str
    open_gap: bool
    cert_error_url: str
    names: list[str]

    def to_dict(self) -> dict[str, Any]:
        state = self.state.value

        samples = self.samples

        longest_gap_seconds: int | None
        longest_gap_seconds = self.longest_gap_seconds

        longest_gap_url = self.longest_gap_url

        open_gap = self.open_gap

        cert_error_url = self.cert_error_url

        names = self.names

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "state": state,
                "samples": samples,
                "longest_gap_seconds": longest_gap_seconds,
                "longest_gap_url": longest_gap_url,
                "open_gap": open_gap,
                "cert_error_url": cert_error_url,
                "names": names,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        state = CdnSwapGapProbeState(d.pop("state"))

        samples = d.pop("samples")

        def _parse_longest_gap_seconds(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        longest_gap_seconds = _parse_longest_gap_seconds(d.pop("longest_gap_seconds"))

        longest_gap_url = d.pop("longest_gap_url")

        open_gap = d.pop("open_gap")

        cert_error_url = d.pop("cert_error_url")

        names = cast(list[str], d.pop("names"))

        cdn_swap_gap_probe = cls(
            state=state,
            samples=samples,
            longest_gap_seconds=longest_gap_seconds,
            longest_gap_url=longest_gap_url,
            open_gap=open_gap,
            cert_error_url=cert_error_url,
            names=names,
        )

        return cdn_swap_gap_probe
