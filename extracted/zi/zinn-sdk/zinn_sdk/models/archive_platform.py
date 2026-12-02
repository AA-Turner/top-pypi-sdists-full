from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.archive_platform_platform import ArchivePlatformPlatform
from ..models.archive_platform_state import ArchivePlatformState
from ..models.archive_platform_suggested_output import ArchivePlatformSuggestedOutput
from ..types import UNSET, Unset

T = TypeVar("T", bound="ArchivePlatform")


@_attrs_define
class ArchivePlatform:
    """What one domain's archive on one day was built on, and what a restore of it can and cannot give back. ⛔ Every string
    is a machine code the client renders through its own i18n layer — this is copy a customer reads while deciding, and
    a sentence composed in the engine reaches one of 58 locales.

        Attributes:
            domain (str):
            day (str): The snapshot day this verdict is about, `YYYY-MM-DD`.
            state (ArchivePlatformState): The same four values `ArchiveSnapshotIndex.state` carries, and the same rule —
                `pending` ("nobody has looked") and `error` ("we looked and the archive refused") lead a customer to opposite
                actions.
            platform (ArchivePlatformPlatform): ⛔ `unknown` and `static_html` are different answers and must not be
                collapsed: the first is "we could not tell", the second is "this was hand-written HTML, so there was nothing
                dynamic to lose".
            confidence (int): `0` nothing seen · `1` a signature (an asset path or a script global) · `2` the page's own
                `<meta name="generator">`. Carried so a client can say "looks like" on a `1` rather than asserting.
            was_dynamic (bool): True when the site was an application rather than a set of pages — i.e. when the customer
                must be told something beyond "here are your pages back".
            gains (list[str]): Codes for what the restore DOES recover. Stated as explicitly as the losses: a panel that
                lists only what is missing reads as "this will not work", and it is describing a feature we sell.
            losses (list[str]): Codes for what a web archive cannot contain, so cannot come back — `admin`, `database`,
                `plugins`, `checkout`, `forms`, and so on.
            suggested_output (ArchivePlatformSuggestedOutput): A recommendation the customer may override, never a forced
                choice. WordPress in, WordPress out — it is the one platform whose content we can genuinely re-home, because our
                WXR writer speaks its import format. Everything else is pages, and pages are what static is for.
            error (str | Unset): Why the last probe failed; empty when it did not.
            probed_at (datetime.datetime | None | Unset):
    """

    domain: str
    day: str
    state: ArchivePlatformState
    platform: ArchivePlatformPlatform
    confidence: int
    was_dynamic: bool
    gains: list[str]
    losses: list[str]
    suggested_output: ArchivePlatformSuggestedOutput
    error: str | Unset = UNSET
    probed_at: datetime.datetime | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        domain = self.domain

        day = self.day

        state = self.state.value

        platform = self.platform.value

        confidence = self.confidence

        was_dynamic = self.was_dynamic

        gains = self.gains

        losses = self.losses

        suggested_output = self.suggested_output.value

        error = self.error

        probed_at: None | str | Unset
        if isinstance(self.probed_at, Unset):
            probed_at = UNSET
        elif isinstance(self.probed_at, datetime.datetime):
            probed_at = self.probed_at.isoformat()
        else:
            probed_at = self.probed_at

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "domain": domain,
                "day": day,
                "state": state,
                "platform": platform,
                "confidence": confidence,
                "was_dynamic": was_dynamic,
                "gains": gains,
                "losses": losses,
                "suggested_output": suggested_output,
            }
        )
        if error is not UNSET:
            field_dict["error"] = error
        if probed_at is not UNSET:
            field_dict["probed_at"] = probed_at

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        domain = d.pop("domain")

        day = d.pop("day")

        state = ArchivePlatformState(d.pop("state"))

        platform = ArchivePlatformPlatform(d.pop("platform"))

        confidence = d.pop("confidence")

        was_dynamic = d.pop("was_dynamic")

        gains = cast(list[str], d.pop("gains"))

        losses = cast(list[str], d.pop("losses"))

        suggested_output = ArchivePlatformSuggestedOutput(d.pop("suggested_output"))

        error = d.pop("error", UNSET)

        def _parse_probed_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                probed_at_type_0 = datetime.datetime.fromisoformat(data)

                return probed_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        probed_at = _parse_probed_at(d.pop("probed_at", UNSET))

        archive_platform = cls(
            domain=domain,
            day=day,
            state=state,
            platform=platform,
            confidence=confidence,
            was_dynamic=was_dynamic,
            gains=gains,
            losses=losses,
            suggested_output=suggested_output,
            error=error,
            probed_at=probed_at,
        )

        archive_platform.additional_properties = d
        return archive_platform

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
