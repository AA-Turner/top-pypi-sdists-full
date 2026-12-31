from enum import StrEnum


class LaunchReasonCode(StrEnum):
    DOMAIN_NOT_PROVEN = "domain_not_proven"
    FACTS_MISSING = "facts_missing"
    FOOTPRINT_FREE = "footprint_free"
    HARMFUL = "harmful"
    LOGIN_WALL = "login_wall"
    MAILBOX_NOT_CONFIRMED = "mailbox_not_confirmed"
    MAINTENANCE_PAGE = "maintenance_page"
    NEEDS_PERSON = "needs_person"
    NOT_A_PRODUCT = "not_a_product"
    NOT_IN_GOOD_STANDING = "not_in_good_standing"
    NOT_OPEN_YET = "not_open_yet"
    NO_DESCRIPTION = "no_description"
    NO_OWN_DOMAIN = "no_own_domain"
    NO_TITLE = "no_title"
    ONE_PRODUCT_PER_PERSON = "one_product_per_person"
    ON_TRIAL = "on_trial"
    RESELLER_OFF = "reseller_off"
    SAMPLE_TEXT = "sample_text"
    SEND_FAILED = "send_failed"
    SITE_UNREACHABLE = "site_unreachable"
    SPAM = "spam"
    STAGING = "staging"
    STARTER_PAGE = "starter_page"
    SUSPENDED = "suspended"
    TOPIC_NOT_ALLOWED = "topic_not_allowed"
    VALUE_0 = ""

    def __str__(self) -> str:
        return str(self.value)
