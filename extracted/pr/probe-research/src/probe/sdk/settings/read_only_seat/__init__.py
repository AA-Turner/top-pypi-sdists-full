"""read_only_seat: what the server says about this login's seat, kept in the mark, and read by whatever would record."""

from .read_only_seat import (
    fetch_read_only_seat,
    find_seat_memory,
    get_seat_mode,
    is_read_only_refusal,
    load_read_only_seat,
    make_seat_refusal,
    get_remembered_seat,
    check_login_seat,
    record_daemon_refusal,
    record_refusal,
    record_role,
    warn_nothing_recorded,
)
from .seat_memory import SeatMemory

__all__ = [
    "SeatMemory",
    "fetch_read_only_seat",
    "find_seat_memory",
    "get_seat_mode",
    "is_read_only_refusal",
    "load_read_only_seat",
    "make_seat_refusal",
    "get_remembered_seat",
    "check_login_seat",
    "record_daemon_refusal",
    "record_refusal",
    "record_role",
    "warn_nothing_recorded",
]
