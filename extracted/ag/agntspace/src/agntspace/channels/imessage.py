"""iMessage channel via AppleScript bridge (macOS only).

Sends messages via `osascript` calls to Messages.app.
Receives messages by polling a SQLite database (~/Library/Messages/chat.db)
or via a lightweight AppleScript polling loop.

Requirements:
- macOS only
- Full Disk Access for the Python process (to read chat.db)
- Messages.app signed in with Apple ID
"""

from __future__ import annotations

import asyncio
import logging
import platform
import subprocess
from collections.abc import Callable
from typing import Any

from agntspace.channels.base import Channel, ChannelMessage
from agntspace.channels.inbound_attachments import FetchRefused, Retrieved, read_confined_file

log = logging.getLogger(__name__)


class IMessageChannel(Channel):
    """iMessage channel via macOS Messages.app."""

    name = "imessage"

    def __init__(self) -> None:
        self._connected = False
        self._message_callback: Callable | None = None
        self._chat_id: str | None = None
        self._poll_task: asyncio.Task | None = None
        self._last_rowid: int = 0

    # ── lifecycle ────────────────────────────────────────────────────

    async def connect(self) -> None:
        if platform.system() != "Darwin":
            raise ConnectionError("iMessage is only available on macOS")

        # Verify we can run osascript
        try:
            result = subprocess.run(
                ["osascript", "-e", 'tell application "Messages" to get name'],
                capture_output=True, text=True, timeout=5,
            )
            if result.returncode != 0:
                raise ConnectionError(f"Cannot access Messages.app: {result.stderr.strip()}")
        except FileNotFoundError as e:
            raise ConnectionError("osascript not found — macOS required") from e

        self._connected = True
        log.info("iMessage connected via Messages.app")

        # Get latest rowid to avoid processing old messages
        self._last_rowid = await self._get_latest_rowid()

        # Start polling
        self._poll_task = asyncio.create_task(self._poll_loop())

    async def disconnect(self) -> None:
        self._connected = False
        if self._poll_task and not self._poll_task.done():
            self._poll_task.cancel()
            try:
                await self._poll_task
            except asyncio.CancelledError:
                pass
        log.info("iMessage disconnected")

    @property
    def is_connected(self) -> bool:
        return self._connected

    # ── sending ──────────────────────────────────────────────────────

    async def send_message(self, chat_id: str, text: str) -> None:
        """Send via AppleScript to Messages.app."""
        if not self._connected:
            raise ConnectionError("iMessage channel is not connected")
        if not chat_id:
            raise ValueError("iMessage destination is required")
        # Arguments keep destination and message data out of executable AppleScript.
        script = '''
            on run argv
                tell application "Messages"
                    set targetService to 1st account whose service type = iMessage
                    set targetBuddy to participant (item 1 of argv) of targetService
                    send (item 2 of argv) to targetBuddy
                end tell
            end run
        '''
        try:
            result = await asyncio.to_thread(
                subprocess.run,
                ["osascript", "-e", script, chat_id, text],
                capture_output=True, text=True, timeout=10,
            )
        except (OSError, subprocess.SubprocessError):
            # Subprocess exceptions include argv, which contains private text.
            raise RuntimeError("iMessage send process failed or timed out") from None
        if result.returncode != 0:
            raise RuntimeError(f"iMessage send failed (process exit {result.returncode})")

    async def send_notification(self, chat_id: str, text: str) -> None:
        await self.send_message(chat_id, f"🔔 {text}")

    # ── polling chat.db ──────────────────────────────────────────────

    async def _get_latest_rowid(self) -> int:
        """Get the latest message ROWID from chat.db."""
        try:
            import sqlite3
            db_path = _chat_db_path()
            conn = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)
            cur = conn.execute("SELECT MAX(ROWID) FROM message")
            row = cur.fetchone()
            conn.close()
            return row[0] or 0 if row else 0
        except Exception as e:
            log.warning("Cannot read chat.db: %s", e)
            return 0

    async def _poll_loop(self) -> None:
        """Poll ~/Library/Messages/chat.db for new incoming messages."""
        while self._connected:
            try:
                # Reading moves the rowid cursor past what was read, so read
                # nothing until a handler can take it (see
                # Channel.wait_until_dispatch_ready).
                if not self.dispatch_ready:
                    await self.wait_until_dispatch_ready()
                    continue
                new_messages = await asyncio.get_event_loop().run_in_executor(
                    None, self._read_new_messages,
                )
                for msg in new_messages:
                    await self._handle_incoming(msg)
                await asyncio.sleep(3)  # poll every 3 seconds
            except asyncio.CancelledError:
                break
            except Exception as e:
                log.warning("iMessage poll error: %s", e)
                await asyncio.sleep(10)

    def _read_new_messages(self) -> list[dict]:
        """Read new messages from chat.db (runs in thread pool)."""
        import sqlite3

        try:
            db_path = _chat_db_path()
            conn = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)
            cur = conn.execute(
                """
                SELECT m.ROWID, m.text, m.is_from_me,
                       h.id as sender,
                       datetime(m.date/1000000000 + 978307200, 'unixepoch') as ts,
                       a.filename, a.mime_type, a.transfer_name
                FROM message m
                LEFT JOIN handle h ON m.handle_id = h.ROWID
                LEFT JOIN message_attachment_join maj ON maj.message_id = m.ROWID
                LEFT JOIN attachment a ON a.ROWID = maj.attachment_id
                WHERE m.ROWID > ? AND m.is_from_me = 0
                  AND (m.text IS NOT NULL OR a.ROWID IS NOT NULL)
                  AND m.ROWID IN (
                      SELECT ROWID FROM message
                      WHERE ROWID > ? AND is_from_me = 0
                      ORDER BY ROWID ASC
                      LIMIT 20
                  )
                ORDER BY m.ROWID ASC
                """,
                (self._last_rowid, self._last_rowid),
            )
            rows = cur.fetchall()
            conn.close()

            grouped: dict[int, dict] = {}
            order: list[int] = []
            for row in rows:
                rowid = row[0]
                self._last_rowid = max(self._last_rowid, rowid)
                if rowid not in grouped:
                    grouped[rowid] = {
                        "rowid": rowid,
                        "text": row[1] or "",
                        "sender": row[3] or "unknown",
                        "timestamp": row[4],
                        "files": [],
                    }
                    order.append(rowid)
                if row[5]:
                    grouped[rowid]["files"].append({
                        "filename": row[5],
                        "mime": row[6] or "",
                        "name": row[7] or "",
                    })
            return [grouped[rowid] for rowid in order]
        except Exception as e:
            log.debug("chat.db read error: %s", e)
            return []

    def _attachment_root(self):
        from pathlib import Path
        override = getattr(self, "_attachment_root_override", None)
        if override is not None:
            return Path(override)
        return Path.home() / "Library" / "Messages" / "Attachments"

    async def _handle_incoming(self, msg: dict) -> None:
        sender = msg["sender"]
        text = msg.get("text") or ""
        retrieved: list[Retrieved] = []
        for item in msg.get("files") or []:
            try:
                data = read_confined_file(item.get("filename") or "", root=self._attachment_root())
            except FetchRefused as exc:
                retrieved.append(Retrieved(error_code=exc.code, error_detail=exc.detail))
                continue
            retrieved.append(Retrieved(
                data=data,
                media_type=str(item.get("mime") or ""),
                filename_hint=str(item.get("name") or item.get("filename") or ""),
            ))
        if retrieved:
            text, file_reply = self.store_inbound(
                chat_id=sender, text=text, retrieved=retrieved,
            )
            if file_reply is not None:
                self._chat_id = sender
                await self.send_message(sender, file_reply)
                return
        if not text:
            return
        self._chat_id = sender

        channel_msg = ChannelMessage(
            channel="imessage",
            sender=sender,
            text=text,
            metadata={"chat_id": sender, "sender_id": sender},
        )

        if self._message_callback:
            try:
                response = await self._message_callback(channel_msg)
                if response:
                    await self.send_message(sender, response)
            except Exception as e:
                log.error("iMessage handler error: %s", e)

    async def handle_webhook(self, payload: dict[str, Any]) -> str | None:
        """Not used — iMessage uses polling."""
        return None


def _chat_db_path() -> str:
    from pathlib import Path
    return str(Path.home() / "Library" / "Messages" / "chat.db")
