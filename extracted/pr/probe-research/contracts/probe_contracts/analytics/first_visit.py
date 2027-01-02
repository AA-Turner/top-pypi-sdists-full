"""The first visit: where one browser first came from, carried from our websites to the sign-in as a cookie.
`first_visit.json` is the format, the source rules and the cases every copy runs (website, docs, dashboard, API)."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

from ..compat import StrEnum

#: The format this package ships. The marketing and docs repos keep a copy.
FIRST_VISIT_PATH = Path(__file__).with_name("first_visit.json")


class SignupSource(StrEnum):
    """How a person found Probe, in one word: `signup_source` (tracked) and `found_via` (an installing agent's word)."""

    GOOGLE = "google"
    OTHER_SEARCH = "other_search"
    CHATGPT = "chatgpt"
    CLAUDE = "claude"
    OTHER_AI = "other_ai"
    CODING_AGENT = "coding_agent"
    LINKEDIN = "linkedin"
    X_TWITTER = "x"
    REDDIT = "reddit"
    HACKER_NEWS = "hacker_news"
    YC = "yc"
    GITHUB = "github"
    PACKAGE_REGISTRY = "package_registry"
    EVENT = "event"
    ARTICLE = "article"
    TEAMMATE = "teammate"
    PROBE_TEAM = "probe_team"
    OTHER_SITE = "other_site"
    UNKNOWN = "unknown"


class FoundViaGap(StrEnum):
    """What `found_via` says when an install sends no word. The CLI sets these itself; an agent cannot."""

    #: The same command says No to product feedback.
    NOT_SHARED = "not_shared"
    #: The same command carries no answer on product feedback.
    NOT_ANSWERED = "not_answered"
    #: The install carries no `--found-via`, or one with no word.
    NOT_SAID = "not_said"


class FirstVisitError(ValueError):
    """first_visit.json breaks a rule (named in the message)."""


@dataclass(frozen=True)
class FirstVisitFormat:
    """The names, limits, patterns and source rules of a first-visit record. A pattern matches a whole field."""

    cookie: str
    mark: str
    cookie_domain: str
    #: Counted from when the browser was first seen, whatever visit the record describes.
    max_age_seconds: int
    #: A mark clicked longer ago is a kept or shared address, and could be another person's.
    mark_max_age_seconds: int
    max_encoded_length: int
    id_pattern: str
    host_pattern: str
    #: The identity provider's own page: everyone who signs in comes back from it, so it is no source.
    sign_in_host: str
    page_pattern: str
    ref_pattern: str
    utm_pattern: str
    #: The page a QR code at our stand opens, `host + page`: such a visit names its source itself.
    event_page_pattern: str
    #: Found anywhere in a User-Agent, in any case: a crawler or a script-driven browser, with no person at it.
    bot_pattern: str
    #: The hosts whose pages take a mark off the address; only a link to one of them gets one.
    marked_hosts: tuple[str, ...]
    earliest_at: int
    future_slack_seconds: int
    #: A link's `utm_source`, in lower case, and the source it names.
    utm_sources: dict[str, SignupSource]
    #: A pattern of the referrer's host and the source it names: the first that matches wins.
    referrer_sources: tuple[tuple[str, SignupSource], ...]

    @classmethod
    def load(cls, path: Path = FIRST_VISIT_PATH) -> FirstVisitFormat:
        data = json.loads(path.read_text(encoding="utf-8"))
        del data["cases"]
        if data.pop("sources") != [str(source) for source in SignupSource]:
            raise FirstVisitError(f"{path.name}: `sources` and SignupSource list different words")
        return cls(**{
            **data,
            "marked_hosts": tuple(data["marked_hosts"]),
            "utm_sources": {word: SignupSource(source) for word, source in data["utm_sources"].items()},
            "referrer_sources": tuple((pattern, SignupSource(source)) for pattern, source in data["referrer_sources"]),
        })


FIRST_VISIT = FirstVisitFormat.load()
