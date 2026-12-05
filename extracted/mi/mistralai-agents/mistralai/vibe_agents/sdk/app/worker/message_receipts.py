"""Receipts that make the message Workflow Updates (``send_message``, ``start_turn``,
``steer_turn``) idempotent.

``MessageReceiptLedger`` keeps, per command id, the Turn each admitted message joined, so a retry
gets that Turn back. A retry replays by command id alone, whatever its content (ADR 0049). The
Harness Runtime owns admission.
"""

from mistralai.vibe_agents.sdk.app.worker.continuation import MessageReceiptRecord

# ponytail: FIFO past this many message receipts, stored and carried. Retries come within
# seconds; an older retry joins its command while the Runtime keeps the id. Raise the
# bound if clients retry later, at about 100 bytes of continue-as-new input per receipt.
_MAX_RECEIPTS = 100


class MessageReceiptLedger:
    """Receipts of messages by command id, oldest first.

    The dictionary is the binding's carried publication state, so receipts survive
    Continue-As-New with it.
    """

    def __init__(self, receipts: dict[str, MessageReceiptRecord] | None = None) -> None:
        self._receipts = receipts if receipts is not None else {}

    def get(self, command_id: str) -> MessageReceiptRecord | None:
        return self._receipts.get(command_id)

    def begin(self, command_id: str) -> MessageReceiptRecord:
        """Store the receipt of a message about to be handed to the Runtime."""

        receipt = MessageReceiptRecord()
        self._put(command_id, receipt)
        return receipt

    def keep(self, command_id: str, receipt: MessageReceiptRecord) -> None:
        """Store an admitted message's receipt again if a concurrent copy dropped it.

        Concurrent copies of one start or steer share a receipt, and a copy that is refused drops
        it, while /commands needs it to see the id of a committed steer as taken.
        """

        if command_id not in self._receipts:
            self._put(command_id, receipt)

    def _put(self, command_id: str, receipt: MessageReceiptRecord) -> None:
        self._receipts[command_id] = receipt
        if len(self._receipts) > _MAX_RECEIPTS:
            del self._receipts[next(iter(self._receipts))]

    def discard_unanswered(self, command_id: str) -> None:
        """Drop the receipt of a message refused before any answer was kept for it."""

        receipt = self._receipts.get(command_id)
        # A concurrent copy that was admitted or rejected keeps the shared receipt, so /commands
        # sees the id as taken, also after Continue-As-New.
        if (
            receipt is not None
            and receipt.turn_id is None
            and not (receipt.committed or receipt.refused or receipt.rejected or receipt.context_delivered)
        ):
            del self._receipts[command_id]


__all__ = [
    "MessageReceiptLedger",
]
