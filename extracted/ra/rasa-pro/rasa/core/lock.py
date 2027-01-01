"""Compatibility imports for lock types now owned by ``rasa.api.locks.v1``."""

from rasa.api.locks.v1.types import NO_TICKET_ISSUED, Ticket, TicketLock

__all__ = ["NO_TICKET_ISSUED", "Ticket", "TicketLock"]
