from enum import StrEnum


class AgencyBoardAiRunRequestFunction(StrEnum):
    DRAFT_CARD = "draft_card"
    FIND_DUPLICATES = "find_duplicates"
    RELEASE_NOTES = "release_notes"
    SPLIT_EPIC = "split_epic"
    SUMMARISE_BOARD = "summarise_board"
    SUMMARISE_CARD = "summarise_card"
    TRIAGE_CARD = "triage_card"
    WHATS_BLOCKED = "whats_blocked"

    def __str__(self) -> str:
        return str(self.value)
