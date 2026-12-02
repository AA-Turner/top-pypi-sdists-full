from enum import StrEnum


class EmailMarketingLintFindingCode(StrEnum):
    BODY_MISSING = "body_missing"
    HTML_CLIPPED = "html_clipped"
    IMAGE_ALT_MISSING = "image_alt_missing"
    IMAGE_TEXT_RATIO = "image_text_ratio"
    LINKS_MANY = "links_many"
    LINK_INSECURE = "link_insecure"
    LINK_INVALID = "link_invalid"
    LINK_IP_ADDRESS = "link_ip_address"
    LINK_SHORTENER = "link_shortener"
    LINK_TEXT_MISMATCH = "link_text_mismatch"
    POSTAL_ADDRESS_MISSING = "postal_address_missing"
    PREHEADER_MISSING = "preheader_missing"
    SUBJECT_FAKE_REPLY = "subject_fake_reply"
    SUBJECT_LONG = "subject_long"
    SUBJECT_MISSING = "subject_missing"
    SUBJECT_PUNCTUATION = "subject_punctuation"
    SUBJECT_SHOUTING = "subject_shouting"
    TAG_STRIPPED = "tag_stripped"
    TEXT_PART_GENERATED = "text_part_generated"
    TRIGGER_PHRASES = "trigger_phrases"

    def __str__(self) -> str:
        return str(self.value)
