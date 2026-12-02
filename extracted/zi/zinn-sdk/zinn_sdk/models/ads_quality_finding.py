from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ads_quality_finding_angle import AdsQualityFindingAngle
from ..models.ads_quality_finding_part import AdsQualityFindingPart
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.vendor_failure import VendorFailure


T = TypeVar("T", bound="AdsQualityFinding")


@_attrs_define
class AdsQualityFinding:
    """One reason an ad may not be published (za-162..165) — `brandNotPinned`, `brandMissingHeadline`,
    `brandMissingDescription`, `competitorInText`, `freeSoftware`, `genericOnly`, ADCOPY1's `duplicateHeadlines` /
    `topicMissing` / `stitched` / `titleJunk`, za-334's `sameMeaning` (two lines make the same offer about the same
    thing, by meaning in every language the angle table reads), `angleOverused` (more than `want` lines of one part
    carry one offer `angle`), `pinnedBeyondBrand` (a pin at `position` other than headline 1), `pinnedSameAngle` (two
    pinned lines with one offer `angle`), `offerPinned` (an offer pinned while an unpinned line already makes it),
    `meaningJudgeUnavailable` (za-334 r11: the same-offer judge gave no verdict, so the ad is refused — fail closed —
    with the reason in `failure`), `unsupportedUrgency` (za-334 r22: a line claims a deadline, a weekday deadline or a
    count of what is left that none of the advertiser's own page sentences backs; refused in every ad, offer or not.
    r23: only an offer sentence on the page that makes the same claim, the same end date, weekday or count, backs it;
    the build keeps those sentences for the launch and the change gate. r24: the backing sentence must be a current
    OFFER sentence, its date today or later, re-checked against today at the gate. R25a: a past or expired offer
    sentence backs nothing, and a weekday or "today" deadline backs only while the page read still holds it),
    `mixedScript` (za-334 r24: a word mixes alphabets or hides an invisible character, such as "Last Chance" typed with
    a Cyrillic Es for the C; R25a: a lookalike of any script, Unicode UTS #39, and only when it folds to a different
    Latin word, so "10kΩ" or "Ωmega" is no disguise), or on keywords `competitorBareName` / `competitorLandsOnHome`. A
    `sameMeaning` named by the semantic judge carries `by: judge` and the later line in `drop`.

        Attributes:
            code (str):
            part (AdsQualityFindingPart):
            text (str | Unset):
            want (int | Unset):
            have (int | Unset):
            angle (AdsQualityFindingAngle | Unset): za-334 — the offer the lines repeat.
            position (str | Unset): za-334 — the pinned position (`pinnedBeyondBrand`).
            by (str | Unset): za-334 r11 — `judge` when the semantic judge named the pair.
            drop (str | Unset): za-334 r11 — the later line of a judged pair (dropped by the rewrite).
            lines (list[str] | Unset): za-334 r16 — every line a multi-line finding (`sameMeaning`, `duplicateHeadlines`,
                `pinnedSameAngle`) names, one item per ad line; `text` joins them with " / ", which a single line may itself
                contain ("Monthly / Annual Plans").
            failure (VendorFailure | Unset): One vendor failure, in the shape every AI surface renders. ⚖️ `CLAUDE.md` §57,
                owner ruling 2026-09-03: when an AI call fails, tell the customer whether the **provider** is down or whether
                **their own** account with that provider needs attention, and link that provider's own status board in a new
                tab.

                ⛔⛔ The vendor is named only when the CUSTOMER chose it — an AI provider they may hold the key for, their Stripe,
                their Xero, their own mail server. The suppliers *we* chose (hosting, compute, CDN, network) are never named:
                the customer bought hosting and never picked them, so naming one leaks our supply chain, teaches them a vendor
                to blame, and gives them nothing they can act on. The registry behind this is default-deny, so an unregistered
                vendor is silent rather than exposed.
    """

    code: str
    part: AdsQualityFindingPart
    text: str | Unset = UNSET
    want: int | Unset = UNSET
    have: int | Unset = UNSET
    angle: AdsQualityFindingAngle | Unset = UNSET
    position: str | Unset = UNSET
    by: str | Unset = UNSET
    drop: str | Unset = UNSET
    lines: list[str] | Unset = UNSET
    failure: VendorFailure | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        code = self.code

        part = self.part.value

        text = self.text

        want = self.want

        have = self.have

        angle: str | Unset = UNSET
        if not isinstance(self.angle, Unset):
            angle = self.angle.value

        position = self.position

        by = self.by

        drop = self.drop

        lines: list[str] | Unset = UNSET
        if not isinstance(self.lines, Unset):
            lines = self.lines

        failure: dict[str, Any] | Unset = UNSET
        if not isinstance(self.failure, Unset):
            failure = self.failure.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "code": code,
                "part": part,
            }
        )
        if text is not UNSET:
            field_dict["text"] = text
        if want is not UNSET:
            field_dict["want"] = want
        if have is not UNSET:
            field_dict["have"] = have
        if angle is not UNSET:
            field_dict["angle"] = angle
        if position is not UNSET:
            field_dict["position"] = position
        if by is not UNSET:
            field_dict["by"] = by
        if drop is not UNSET:
            field_dict["drop"] = drop
        if lines is not UNSET:
            field_dict["lines"] = lines
        if failure is not UNSET:
            field_dict["failure"] = failure

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.vendor_failure import VendorFailure  # noqa: PLC0415

        d = dict(src_dict)
        code = d.pop("code")

        part = AdsQualityFindingPart(d.pop("part"))

        text = d.pop("text", UNSET)

        want = d.pop("want", UNSET)

        have = d.pop("have", UNSET)

        _angle = d.pop("angle", UNSET)
        angle: AdsQualityFindingAngle | Unset
        if isinstance(_angle, Unset):
            angle = UNSET
        else:
            angle = AdsQualityFindingAngle(_angle)

        position = d.pop("position", UNSET)

        by = d.pop("by", UNSET)

        drop = d.pop("drop", UNSET)

        lines = cast(list[str], d.pop("lines", UNSET))

        _failure = d.pop("failure", UNSET)
        failure: VendorFailure | Unset
        if isinstance(_failure, Unset):
            failure = UNSET
        else:
            failure = VendorFailure.from_dict(_failure)

        ads_quality_finding = cls(
            code=code,
            part=part,
            text=text,
            want=want,
            have=have,
            angle=angle,
            position=position,
            by=by,
            drop=drop,
            lines=lines,
            failure=failure,
        )

        ads_quality_finding.additional_properties = d
        return ads_quality_finding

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
