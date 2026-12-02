from collections import deque


class InputLedger:
    """Input sent toward a guest that the node has not yet confirmed writing.

    After a reattach, `prepare_resend` keeps exactly the bytes the node never wrote,
    so the resend loses and duplicates nothing.
    """

    def __init__(self) -> None:
        self._unacked: deque[bytes] = deque()
        self._unacked_bytes = 0
        self._acked_offset = 0
        self._sent = 0
        # Where the node's session input counter starts in `_sent`.
        self._base: int | None = None
        self._tracked = False
        self._session_input_offset: int | None = None

    @property
    def unacked_bytes(self) -> int:
        return self._unacked_bytes

    def attach(self, input_acks: bool, session_input_offset: int | None) -> None:
        """Start a node stream; call before `prepare_resend` and any new input."""
        self._tracked = input_acks
        self._session_input_offset = session_input_offset
        self._acked_offset = 0
        unsent_start = self._sent - self._unacked_bytes
        if session_input_offset is None:
            # A node that tracks acks counts from this stream, starting with the
            # unacked tail it is sent first.
            self._base = unsent_start if input_acks else None
        elif self._base is None:
            # The node counted input before this ledger, e.g. through another API pod.
            self._base = unsent_start - session_input_offset

    def missing_input(self) -> int:
        """Input the node never wrote that the ledger no longer holds; nonzero is a bug.

        Call after `attach`, before `prepare_resend`.
        """
        if self._base is None or self._session_input_offset is None:
            return 0
        start = self._sent - self._unacked_bytes
        return max(0, start - (self._base + self._session_input_offset))

    def sent(self, data: bytes) -> None:
        self._sent += len(data)
        if self._tracked:
            self._unacked.append(data)
            self._unacked_bytes += len(data)

    def acknowledge(self, offset: int) -> None:
        """Take an ack counted from the first input frame of the current stream."""
        if offset > self._acked_offset:
            self._acked_offset += self._drop_prefix(offset - self._acked_offset)

    def has_room(self, size: int, limit: int) -> bool:
        return not self._unacked or self._unacked_bytes + size <= limit

    def prepare_resend(self, max_frame: int) -> list[bytes]:
        """Drop input the node already wrote and regroup the rest into large frames.

        Thousands of tiny frames sent back to back trip HTTP/2 flood limits on the
        node path. The returned frames stay unacked: send them in order before any
        new input, without passing them to `sent`.
        """
        if self._base is not None and self._session_input_offset is not None:
            written = self._base + self._session_input_offset
            start = self._sent - self._unacked_bytes
            if written > start:
                self._drop_prefix(written - start)
        frames: deque[bytes] = deque()
        for data in self._unacked:
            if frames and len(frames[-1]) + len(data) <= max_frame:
                frames[-1] += data
            else:
                frames.append(data)
        self._unacked = frames if self._tracked else deque()
        self._unacked_bytes = sum(len(data) for data in self._unacked)
        return list(frames)

    def clear(self) -> None:
        self._unacked.clear()
        self._unacked_bytes = 0

    def _drop_prefix(self, size: int) -> int:
        dropped = 0
        while self._unacked and dropped < size:
            data = self._unacked[0]
            take = min(len(data), size - dropped)
            if take == len(data):
                self._unacked.popleft()
            else:
                self._unacked[0] = data[take:]
            dropped += take
        self._unacked_bytes -= dropped
        return dropped
