from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define

if TYPE_CHECKING:
    from ..models.word_press_advisory_attribution_item import WordPressAdvisoryAttributionItem


T = TypeVar("T", bound="WordPressAdvisory")


@_attrs_define
class WordPressAdvisory:
    """One published vulnerability affecting the installed version.

    Attributes:
        uuid (str): The feed's stable identifier for this advisory.
        source (str): Which feed made this claim — `wpvulnerability` (wpvulnerability.net, public) or `wordfence`
            (Wordfence Intelligence, used when the platform holds a key). Example: wordfence.
        attribution (list[WordPressAdvisoryAttributionItem]): ⛔ The copyright notices the record's licence requires to
            be shown with it. Wordfence Intelligence licenses its data on condition that a copy shows a link to the record
            (`link`), Defiant's copyright designation and the licence; MITRE requires the same of its CVE notice. A client
            showing the advisory MUST show these. Empty for feeds that ask for none.
        title (str): The advisory's title, or its best public reference's.
        severity (str): CVSS severity — `none`, `low`, `medium`, `high`, `critical`, or `""`. Example: critical.
        link (str): The best public reference — the Wordfence record for a `wordfence` advisory (its licence requires
            the link), usually a CVE record otherwise. May be blank.
        fixed_in (str): The lowest version known to carry the fix, or `""`. ⛔ Blank is **not** "no fix exists": an
            advisory reading "affected at or below X" does not name a fixed version, and reporting X would send a customer
            to a version still vulnerable.
    """

    uuid: str
    source: str
    attribution: list[WordPressAdvisoryAttributionItem]
    title: str
    severity: str
    link: str
    fixed_in: str

    def to_dict(self) -> dict[str, Any]:
        uuid = self.uuid

        source = self.source

        attribution = []
        for attribution_item_data in self.attribution:
            attribution_item = attribution_item_data.to_dict()
            attribution.append(attribution_item)

        title = self.title

        severity = self.severity

        link = self.link

        fixed_in = self.fixed_in

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "uuid": uuid,
                "source": source,
                "attribution": attribution,
                "title": title,
                "severity": severity,
                "link": link,
                "fixed_in": fixed_in,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.word_press_advisory_attribution_item import WordPressAdvisoryAttributionItem  # noqa: PLC0415

        d = dict(src_dict)
        uuid = d.pop("uuid")

        source = d.pop("source")

        attribution = []
        _attribution = d.pop("attribution")
        for attribution_item_data in _attribution:
            attribution_item = WordPressAdvisoryAttributionItem.from_dict(attribution_item_data)

            attribution.append(attribution_item)

        title = d.pop("title")

        severity = d.pop("severity")

        link = d.pop("link")

        fixed_in = d.pop("fixed_in")

        word_press_advisory = cls(
            uuid=uuid,
            source=source,
            attribution=attribution,
            title=title,
            severity=severity,
            link=link,
            fixed_in=fixed_in,
        )

        return word_press_advisory
