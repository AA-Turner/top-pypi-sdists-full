"""Durable progress for worker-owned outbound text jobs.

An acknowledgement advances one part, never the computation that produced it.
Remote acceptance followed by a process crash can repeat that one part; this is
at-least-once delivery, not a claim of end-to-end exactly-once transport.
"""
from __future__ import annotations

import hashlib
import json
import time
import uuid

from agntspace.channels.destination import ChannelDestination
from agntspace.channels.outbound import send_stateless, text_parts

_DDL = """
CREATE TABLE IF NOT EXISTS channel_text_deliveries (
    id TEXT PRIMARY KEY,
    fingerprint TEXT NOT NULL,
    next_part INTEGER NOT NULL DEFAULT 0,
    lease_owner TEXT NOT NULL DEFAULT '',
    lease_until REAL NOT NULL DEFAULT 0
)
"""


class ChannelTextDelivery:
    def __init__(self, db, *, credential_store=None, settings_service=None):
        self._db = db
        self._credentials = credential_store
        self._settings = settings_service

    async def init_schema(self) -> None:
        await self._db.execute(_DDL)
        await self._db.commit()

    async def send(self, delivery_id: str, destination: ChannelDestination, text: str) -> None:
        if not delivery_id or not text:
            raise ValueError("Delivery identity and text are required")
        parts = text_parts(destination.channel, text)
        fingerprint = hashlib.sha256(json.dumps(
            {"destination": destination.to_dict(), "parts": parts}, sort_keys=True,
        ).encode()).hexdigest()
        await self._db.execute(
            "INSERT OR IGNORE INTO channel_text_deliveries (id, fingerprint) VALUES (?, ?)",
            (delivery_id, fingerprint),
        )
        await self._db.commit()
        owner = uuid.uuid4().hex
        # A send is bounded by the HTTP client's timeout; a crashed sender's
        # lease expires so another worker can resume the same delivery.
        lease_seconds = 300  # arch:deterministic — crash-recovery lease, not routing strategy
        now = time.time()
        cursor = await self._db.execute(
            "UPDATE channel_text_deliveries SET lease_owner = ?, lease_until = ? "
            "WHERE id = ? AND fingerprint = ? AND lease_until < ?",
            (owner, now + lease_seconds, delivery_id, fingerprint, now),
        )
        await self._db.commit()
        if cursor.rowcount != 1:
            raise RuntimeError("Delivery is already active or its saved content differs")
        try:
            cursor = await self._db.execute(
                "SELECT next_part FROM channel_text_deliveries WHERE id = ?", (delivery_id,),
            )
            next_part = (await cursor.fetchone())[0]
            for index in range(next_part, len(parts)):
                # A suspended process can resume after another worker acquired
                # its expired lease. Renew by CAS before each remote effect;
                # never let the old sender continue the remaining parts.
                now = time.time()
                cursor = await self._db.execute(
                    "UPDATE channel_text_deliveries SET lease_until = ? "
                    "WHERE id = ? AND lease_owner = ? AND lease_until > ?",
                    (now + lease_seconds, delivery_id, owner, now),
                )
                await self._db.commit()
                if cursor.rowcount != 1:
                    raise RuntimeError("Delivery lease is no longer owned; retained for retry")
                context = {"thread_id": destination.thread_id} if destination.thread_id else {}
                accepted = await send_stateless(
                    destination.channel, destination.chat_id, parts[index],
                    credential_store=self._credentials, settings_service=self._settings, **context,
                )
                if not accepted:
                    raise RuntimeError(f"{destination.channel} message not accepted; retained for retry")
                now = time.time()
                cursor = await self._db.execute(
                    "UPDATE channel_text_deliveries SET next_part = ?, lease_until = ? "
                    "WHERE id = ? AND lease_owner = ? AND lease_until > ?",
                    (index + 1, now + lease_seconds, delivery_id, owner, now),
                )
                await self._db.commit()
                if cursor.rowcount != 1:
                    # This acknowledgement is uncertain to this owner. A later
                    # retry may repeat this part, but this sender must stop.
                    raise RuntimeError("Delivery lease is no longer owned; retained for retry")
        finally:
            await self._db.execute(
                "UPDATE channel_text_deliveries SET lease_owner = '', lease_until = 0 "
                "WHERE id = ? AND lease_owner = ?", (delivery_id, owner),
            )
            await self._db.commit()
