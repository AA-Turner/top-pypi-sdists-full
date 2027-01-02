"""Why a message from staff was refused: the `code` of the answer, a 422 where nothing else is said (`/v1/staff/client-messages`, `/v1/staff/client-notices`)."""

from __future__ import annotations

from ..compat import StrEnum


class TextRefusal(StrEnum):
    """Why a staff sentence was refused (422 `code`)."""

    EMPTY = "empty"
    TOO_LONG = "too_long"
    NOT_PLAIN_TEXT = "not_plain_text"
    LINK_NOT_ALLOWED = "link_not_allowed"


class NoticeRefusal(StrEnum):
    """The `code` of a refused notice write."""

    NOT_A_NOTICE_CODE = "not_a_notice_code"
    BLOCKING_NOTICE = "blocking_notice"
    NO_AUDIENCE = "no_audience"
    BAD_VERSION = "bad_version"
    EMPTY_VERSION_RANGE = "empty_version_range"
    VERSION_RANGE_WITH_SURFACE = "version_range_with_surface"
    BAD_TEAM = "bad_team"
    UNKNOWN_TEAM = "unknown_team"
    EMPTY_WINDOW = "empty_window"
    BAD_MESSAGE_ID = "bad_message_id"
    #: 409: a create with the id of a message that says something else.
    MESSAGE_ID_TAKEN = "message_id_taken"
    #: An `until_read` message names people, teams or nobody (everyone), and no app, page, version or docs link.
    ONLY_FOR_SHOWN = "only_for_shown"
    ONLY_FOR_UNTIL_READ = "only_for_until_read"
    PEOPLE_AND_TEAMS = "people_and_teams"
    BAD_PEOPLE = "bad_people"
    UNKNOWN_PERSON = "unknown_person"
    #: A message is saved back as the kind it was posted as.
    DELIVERY_CHANGED = "delivery_changed"
    #: It is not the message that was read (`SeenNotice`): somebody saved, ended or replaced it since.
    CHANGED_SINCE_READ = "changed_since_read"
    #: It has ended and stays so: only its words may change.
    ONLY_WORDS_ONCE_ENDED = "only_words_once_ended"
    #: It goes to everyone, and the number of people was not typed, or is not today's.
    EVERYONE_NOT_CONFIRMED = "everyone_not_confirmed"
