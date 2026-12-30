"""read_only_seat: the mark beside the login that says its person's seat is read-only, so nothing is recorded here."""

from .read_only_seat import (
    SeatMark,
    claim_seat_question,
    clear_seat_mark,
    get_seat_path,
    load_seat_mark,
    save_seat_mark,
)

__all__ = ["SeatMark", "claim_seat_question", "clear_seat_mark", "get_seat_path", "load_seat_mark", "save_seat_mark"]
