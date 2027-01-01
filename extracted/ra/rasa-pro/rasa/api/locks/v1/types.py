"""Mantle-owned types for the lock store public surface."""

from __future__ import annotations

import json
import time
from collections import deque
from typing import Any, Deque, Dict, Mapping, Optional, Text, Union

from pydantic import BaseModel, ConfigDict, Field

NO_TICKET_ISSUED = -1


class LockStoreSettings(BaseModel):
    """Connection settings for a Mantle lock store.

    Custom stores and builtins read connection keys from ``params``.
    """

    model_config = ConfigDict(frozen=True, extra="forbid")

    params: Mapping[str, Any] = Field(default_factory=dict)


class Ticket:
    def __init__(self, number: int, expires: float) -> None:
        self.number = number
        self.expires = expires

    def has_expired(self) -> bool:
        return time.time() > self.expires

    def as_dict(self) -> Dict[Text, Any]:
        return dict(number=self.number, expires=self.expires)

    def dumps(self) -> Text:
        """Return json dump of `Ticket` as dictionary."""
        return json.dumps(self.as_dict())

    @classmethod
    def from_dict(cls, data: Dict[Text, Union[int, float]]) -> Ticket:
        """Create a `Ticket` from a dictionary."""
        return cls(number=data["number"], expires=data["expires"])

    def __repr__(self) -> str:
        return f"Ticket(number: {self.number}, expires: {self.expires})"


class TicketLock:
    """Locking mechanism that issues tickets managing access to conversation IDs."""

    def __init__(
        self, conversation_id: Text, tickets: Optional[Deque[Ticket]] = None
    ) -> None:
        self.conversation_id = conversation_id
        self.tickets = tickets or deque()

    @classmethod
    def from_dict(cls, data: Dict[Text, Any]) -> TicketLock:
        """Create a `TicketLock` from a dictionary."""
        tickets = [Ticket.from_dict(json.loads(d)) for d in data.get("tickets", [])]
        return cls(data.get("conversation_id"), deque(tickets))

    def dumps(self) -> Text:
        """Return json dump of `TicketLock`."""
        tickets = [ticket.dumps() for ticket in self.tickets]
        return json.dumps(dict(conversation_id=self.conversation_id, tickets=tickets))

    def is_locked(self, ticket_number: int) -> bool:
        """Return whether `ticket_number` must wait for an earlier ticket."""
        return self.now_serving != ticket_number

    def issue_ticket(self, lifetime: float) -> int:
        """Issue a new ticket and return its number."""
        self.remove_expired_tickets()
        number = self.last_issued + 1
        self.tickets.append(Ticket(number, time.time() + lifetime))
        return number

    def remove_expired_tickets(self) -> None:
        """Remove expired tickets."""
        for ticket in list(self.tickets):
            if ticket.has_expired():
                self.tickets.remove(ticket)

    @property
    def last_issued(self) -> int:
        """Return the number of the ticket that was last added."""
        ticket_number = self._ticket_number_for(-1)
        return ticket_number if ticket_number is not None else NO_TICKET_ISSUED

    @property
    def now_serving(self) -> Optional[int]:
        """Return the ticket number being served next."""
        return self._ticket_number_for(0) or 0

    def _ticket_number_for(self, ticket_index: int) -> Optional[int]:
        self.remove_expired_tickets()
        try:
            return self.tickets[ticket_index].number
        except IndexError:
            return None

    def _ticket_for_ticket_number(self, ticket_number: int) -> Optional[Ticket]:
        self.remove_expired_tickets()
        return next(
            (ticket for ticket in self.tickets if ticket.number == ticket_number),
            None,
        )

    def is_someone_waiting(self) -> bool:
        """Return whether someone is waiting for the lock."""
        return bool(self.tickets)

    def remove_ticket_for(self, ticket_number: int) -> None:
        """Remove the ticket with `ticket_number`."""
        ticket = self._ticket_for_ticket_number(ticket_number)
        if ticket:
            self.tickets.remove(ticket)


__all__ = ["LockStoreSettings", "Ticket", "TicketLock"]
