"""Forward/backward datums whose request is built and uploaded in Rust.

``NativeData`` stands in for a request's list of datums. It holds a
``river_client._ext.request.RequestBatch``, which names where each datum's arrays are
on disk (or holds copies of those in memory) without reading them, and the
Python datums it describes, for the rare paths that need them as objects.
The client measures it, slices it into requests and serializes or uploads
it through ``river_client._ext.request``, which reads the arrays and encodes the body
on its own threads, off the GIL. The body is byte for byte the one the
Python encoder makes from the same datums.

``AsyncTrainer`` sends every backward request this way.
"""

from __future__ import annotations

import threading
from collections.abc import Sequence


# Datums encoded at once across uploads, how far each upload encodes ahead
# of what it sends, and the chunk buffers in flight.
_BUILD_THREADS = 8
_BUILD_WINDOW = 2
_UPLOAD_BUDGET_BYTES = 2 << 30
_UPLOADER_LOCK = threading.Lock()

# Requests whose body Rust could not build (a record unreadable, say), sent
# from their Python datums instead.
stats = {"python_bodies": 0}


def module():
    """``river_client._ext.request``, once the extension is checked to speak
    this client's protocol."""
    from river_client import _extension

    return _extension.load().request


class NativeData(Sequence):
    """A request's datums as a ``river_client._ext.request.RequestBatch``.

    ``python`` is the same datums as the client would otherwise send them,
    built in Python when read (a ``TrainingBatch``, or a custom loss's
    encoding of one): indexing with an integer reads from it; slices slice
    both. ``handles`` lists each datum's image handle occurrences, ``graph``
    the custom loss graph the datums were encoded for (None for a built-in
    loss).
    """

    __slots__ = ("batch", "python", "routing", "handles", "graph", "_sizes")

    def __init__(
        self, batch, python, *, routing=True, handles=None, graph=None, sizes=None
    ):
        if len(batch) != len(python):
            raise ValueError("native and Python datums differ in length")
        self.batch, self.python, self.routing = batch, python, routing
        self.handles = [()] * len(batch) if handles is None else handles
        self.graph, self._sizes = graph, sizes

    def __len__(self):
        return len(self.batch)

    def _with(self, batch, python, **changes):
        fields = {
            "routing": self.routing,
            "handles": self.handles,
            "graph": self.graph,
            **changes,
        }
        return NativeData(batch, python, **fields)

    def __getitem__(self, index):
        if isinstance(index, slice):
            start, stop, step = index.indices(len(self))
            if step != 1:
                raise ValueError("native datums slice contiguously")
            stop = max(start, stop)
            return self._with(
                self.batch.slice(start, stop),
                self.python[start:stop],
                handles=self.handles[start:stop],
                sizes=None if self._sizes is None else self._sizes[start:stop],
            )
        return self.python[index]

    def __iter__(self):
        return iter(self.python)

    def field_sizes(self) -> tuple[int, ...]:
        """Each datum's ``ForwardBackwardInput.data`` entry size."""
        if self._sizes is None:
            self._sizes = tuple(self.batch.field_sizes())
        return self._sizes

    def without_routing(self) -> NativeData:
        """The same datums without their routing handles, as
        ``_ForwardBackwardPiece.without_routing`` sends them."""
        return self._with(self.batch.without_routing(), self.python, routing=False)


def uploader(client):
    """``client``'s Rust uploader, made on first use.

    Its connections outlive one request, as the Python upload stubs do.
    """
    existing = getattr(client, "_native_uploader", None)
    if existing is not None:
        return existing
    extension = module()
    with _UPLOADER_LOCK:
        existing = getattr(client, "_native_uploader", None)
        if existing is None:
            existing = client._native_uploader = extension.Uploader(
                client._endpoint,
                client._port,
                client._use_ssl,
                gzip=client._compression == "gzip",
                threads=_BUILD_THREADS,
                window=_BUILD_WINDOW,
                budget_bytes=_UPLOAD_BUDGET_BYTES,
            )
    return existing


def connection_error(error):
    """An ``UploadError`` from the extension as ``RiverConnectionError``."""
    from river_client.types import RiverConnectionError

    message, status_code, details = error.args
    return RiverConnectionError(
        message, status_code=status_code, details=details or None
    )
