"""Retry-safe delivery of canonical external-agent results to user surfaces."""

from __future__ import annotations

import uuid

from agntspace.agent.mirror.scope import is_owner_surface
from agntspace.channels.destination import destination_from_conversation

JOB_TYPE = "agent_execution_result_delivery"
OUTBOUND_CONTRACT_ACTION = "mirror_message"


class ExecutionResultDelivery:
    """Bridge the execution outbox to existing chat and channel transports.

    The provider is deliberately absent from this class: retries can only
    persist or relay an already-saved result, never execute the model again.
    """

    def __init__(
        self,
        results,  # noqa: ANN001
        memory,  # noqa: ANN001
        *,
        report_queue=None,  # noqa: ANN001
        report_job_type="",
        credential_store=None,  # noqa: ANN001
        contract=None,  # noqa: ANN001
        channel_deliverer=None,  # noqa: ANN001
    ) -> None:
        self._results = results
        self._memory = memory
        self._report_queue = report_queue
        self._report_job_type = report_job_type
        self._credential_store = credential_store
        self._contract = contract
        self._channel_deliverer = channel_deliverer

    def _channel_delivery_allowed(self, destination) -> bool:  # noqa: ANN001
        if not is_owner_surface(
            destination.channel,
            destination.chat_id,
            credential_store=self._credential_store,
        ):
            return False
        if self._contract is None:
            return False
        try:
            decision = self._contract.check(OUTBOUND_CONTRACT_ACTION)
        except Exception:
            return False
        return bool(decision.allowed and not decision.requires_confirmation)

    async def enqueue(self, outbox_id: str) -> None:
        await self._report_queue.enqueue(
            JOB_TYPE,
            {"outbox_id": outbox_id},
            deduplicate=True,
        )

    async def recover_pending(self) -> int:
        rows = await self._results.pending_outbox_ids()
        for outbox_id in rows:
            await self.enqueue(outbox_id)
        return len(rows)

    async def deliver(self, payload: dict) -> dict:
        outbox_id = str(payload.get("outbox_id") or "")
        if not outbox_id:
            raise ValueError("outbox_id is required")
        lease = await self._results.claim(outbox_id, f"result-delivery-{uuid.uuid4().hex}")
        if lease is None:
            return {"ok": True, "outbox_id": outbox_id, "already_delivered": True}

        destination = await self._results.outbox_destination(outbox_id)
        if destination is not None and destination[0] == "channel_target":
            if self._channel_deliverer is None:
                await self._results.fail(lease, "channel result delivery is unavailable")
                raise RuntimeError("channel result delivery is unavailable")
            try:
                ref = await self._results.deliver_channel_target(lease, self._channel_deliverer)
            except BaseException as exc:
                await self._results.fail(lease, str(exc))
                raise
            return {"ok": True, "outbox_id": outbox_id, "delivery_ref": ref}

        async def after_persist(conversation_id: str, text: str, message_id: str) -> None:
            await self._memory.signal_ws_push(conversation_id)
            destination = destination_from_conversation(conversation_id)
            if destination is None:
                return
            if not self._channel_delivery_allowed(destination):
                return
            if self._report_queue is None or not self._report_job_type:
                raise RuntimeError("channel result delivery is unavailable")
            await self._report_queue.enqueue(
                self._report_job_type,
                {
                    "conversation_id": conversation_id,
                    "destination": destination.to_dict(),
                    "text": text,
                    "delivery_id": message_id,
                },
                deduplicate=True,
            )

        try:
            ref = await self._results.deliver_conversation(
                self._memory,
                lease,
                after_persist=after_persist,
            )
        except BaseException as exc:
            await self._results.fail(lease, str(exc))
            raise
        return {"ok": True, "outbox_id": outbox_id, "message_id": ref}
