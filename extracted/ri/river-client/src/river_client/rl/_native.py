"""Describe a ``TrainingBatch`` to Rust, which builds its request.

``native_data`` walks each datum's spans, as ``TrainingBatch`` builds it,
without reading any array: it records how many tokens each span has, how
many of a generated span's tokens train, the advantage and its normalizer,
and where each array's bytes are. A written array is a place in its storage
version 8 file, which Rust opens only while it encodes a datum reading it
(a described batch waiting to be sent holds no descriptor; records never
change once written, and a file a commit removed meanwhile fails the Rust
build, so Python builds that request through its holders); an array still in
memory is copied. ``river_client._ext.request`` reads and encodes the rest
off the GIL, for built-in losses and for custom losses whose inputs are the default RL columns.

A datum whose arrays Python code must compute (a custom loss's
``custom_loss_inputs`` adapter, a proximal-policy correction, image chunks,
policy ages) is built and encoded here, as the client would encode it, and
handed to Rust as its payload; Rust still assembles and uploads the request.
A datum ``Trajectory._data`` would refuse is built the same way, so the
refusal is Python's, as it always was.
"""

from __future__ import annotations

import functools
import os
import tempfile

import numpy as np

from river_client import _native_request
from river_client.client import _image_handles, _nested_to_bytes, _wire_datum
from river_client.losses import CustomLoss, _input_columns

from .custom_loss import _INPUTS, _custom_datum
from .blobs import File
from .store import segment_file
from .trajectory import _Spilled, datum_routing


class _Unsupported(Exception):
    """This datum builds in Python."""


class _Files:
    """The files a batch's arrays are in, as Rust takes them: a record
    file's path, which Rust opens only while it encodes a datum reading it,
    so a described batch waiting to be sent holds no descriptor; or the
    descriptor of a spool of Python-built payloads, which has no name."""

    def __init__(self):
        self.files = []  # paths (str) and owned descriptors (int)
        self.index = {}  # path -> index in files
        self.records = {}  # id(holder) -> (file index, record offset)
        self.holders = []  # keeps holders alive while their ids are keys

    def _path(self, path):
        index = self.index.get(path)
        if index is None:
            index = self.index[path] = len(self.files)
            self.files.append(path)
        return index

    def record(self, holder):
        """(file index, file offset of the record) for ``holder``: a storage
        version 8 file, whose array offsets are absolute."""
        cached = self.records.get(id(holder))
        if cached is not None:
            return cached
        if not isinstance(holder, File):
            raise _Unsupported
        index = self._path(
            os.fspath(holder.files.directory / segment_file(holder.name))
        )
        self.holders.append(holder)
        self.records[id(holder)] = cached = (index, 0)
        return cached

    def descriptor(self, descriptor):
        """Take ``descriptor`` (a spool of Python-built payloads)."""
        self.files.append(descriptor)
        return len(self.files) - 1

    def close(self):
        """Close the descriptors not handed to Rust."""
        for file in self.files:
            if isinstance(file, int):
                os.close(file)
        self.files = []


def _source(value, dtype, shape, files):
    """``value``'s bytes: a (file, offset, length) place or a copy."""
    if isinstance(value, _Spilled):
        if value.dtype != dtype or value.shape != shape:
            raise _Unsupported
        index, offset = files.record(value.holder)
        return (index, offset + value.offset, value.nbytes)
    array = np.asarray(value)
    if array.dtype != dtype or array.shape != shape:
        raise _Unsupported
    return np.ascontiguousarray(array).tobytes()


def _custom_columns(item, custom):
    """The declared inputs of a custom loss whose datums use the default RL
    columns, in name order; raises _Unsupported for an input adapter."""
    converter = item.custom
    if (
        custom is None
        or getattr(converter, "func", None) is not _custom_datum
        or converter.keywords
        or len(converter.args) != 2
        or converter.args[1] is not None
        or set(converter.args[0].inputs) != set(custom[0])
        or not item.build.include_loss_mask
    ):
        raise _Unsupported
    return custom


def _datum(item, files, custom=None):
    """The ``RequestBatch`` tuple for one ``TrainingBatch`` item.

    ``custom`` is (input names in order, graph) for a custom loss.
    """
    build = item.build
    loss = build.loss
    requirements = build.requirements
    if item.proximal is not None or (
        requirements is not None and requirements.policy_age
    ):
        raise _Unsupported
    if item.custom is not None or custom is not None:
        custom = _custom_columns(item, custom)
    elif loss is not None and loss.is_custom:
        raise _Unsupported
    width = None if requirements is None else requirements.top_logprobs
    if loss is None and width is not None:
        # The datum would keep its sampling metadata as a nested dict.
        raise _Unsupported
    source = item.source
    current_step, max_staleness = build.current_step, build.max_staleness
    try:
        source._check_data(item.advantage, current_step, max_staleness)
    except ValueError:
        raise _Unsupported from None
    selected = [indices for run, indices in source._runs() if run == item.run]
    if not selected:
        raise _Unsupported
    (indices,) = selected
    all_spans = source._spans
    mask_end = source.loss_mask_end
    generated_before = sum(
        len(span)
        for span in all_spans
        if span.kind == "generated" and span.run < item.run
    )
    recovered = indices[-1] < source._routing_recovery_start
    # A committing save may spill arrays concurrently: read each span's
    # fields once, as ``_read_spans`` does.
    snapshots = [dict(all_spans[index].__dict__) for index in indices]
    spans, with_masses, offset = [], set(), 0
    for values in snapshots:
        tokens, length = [], 0
        for chunk in values["_chunks"]:
            if chunk["type"] != "text":
                raise _Unsupported
            ids = chunk["tokens"]
            count = len(ids)
            tokens.append(_source(ids, np.dtype(np.int32), (count,), files))
            length += count
        generated = None
        if values["kind"] == "generated":
            if offset == 0:
                raise _Unsupported
            age = 0 if current_step is None else current_step - values["policy_step"]
            if age < 0:
                raise _Unsupported
            keep = 0
            if max_staleness is None or age <= max_staleness:
                keep = length
                if mask_end is not None:
                    keep = max(0, min(keep, mask_end - generated_before))
            generated_before += length
            masses = values["sampling_log_masses"]
            with_masses.add(masses is not None)
            topk_ids = topk_logprobs = None
            if width is not None:
                ids = values["sampler_topk_ids"]
                if ids is None or ids.shape[1] != width:
                    raise _Unsupported
            if width is not None and custom is None:
                # A custom loss's datums drop the sampling metadata.
                topk_ids = _source(ids, np.dtype(np.int32), (length, width), files)
                topk_logprobs = _source(
                    values["sampler_topk_logprobs"],
                    np.dtype(np.float32),
                    (length, width),
                    files,
                )
            generated = (
                keep,
                _source(values["logprobs"], np.dtype(np.float32), (length,), files),
                None
                if masses is None
                else _source(masses, np.dtype(np.float32), (length,), files),
                topk_ids,
                topk_logprobs,
            )
        spans.append((length, tokens, generated))
        offset += length
    if len(with_masses) > 1 or (custom is not None and True in with_masses):
        # Custom loss datums cannot carry sampling log masses.
        raise _Unsupported
    try:
        handle, dropped = datum_routing(
            [
                (
                    values["routing_handle"],
                    values["routing_num_tokens"],
                    values.get("routing_start"),
                )
                for values in snapshots
                if values["kind"] == "generated"
            ],
            offset - 1,
        )
    except ValueError:
        raise _Unsupported from None
    if (recovered or dropped) and not item.drop_recovery:
        # The datum carries ``_rl_recovered_routing``.
        raise _Unsupported
    if item.drop_routing:
        handle = None
    return (
        float(item.advantage),
        float(item.denominator),
        handle,
        True in with_masses,
        bool(build.include_loss_mask),
        None if custom is not None else width,
        spans,
        custom,
    )


def _encoded(datum):
    """A datum built in Python, encoded as the client would send it, with
    and without its routing capture."""
    wire = _wire_datum(datum)
    stripped = {k: v for k, v in wire.items() if not k.startswith("expert_routing_")}
    return (
        "encoded",
        _nested_to_bytes(wire),
        None if len(stripped) == len(wire) else _nested_to_bytes(stripped),
    )


def client_datum(datum, index, custom):
    """``datum`` as the client sends it: for a custom loss (``custom`` is
    (input schemas, graph)), encoded as ``encode_custom_loss_batch`` does."""
    if custom is None:
        return datum
    from river_client._loss_capture import GRAPH_KEY, _encode_custom_datum

    schemas, graph = custom
    names = [schema["name"] for schema in schemas]
    encoded = _encode_custom_datum(index, datum, names, schemas)
    encoded[GRAPH_KEY] = np.frombuffer(graph, dtype=np.uint8).copy()
    return encoded


def _client_datum_at(custom, index, datum):
    return client_datum(datum, index, custom)


def encode_datums(batch, indices, custom, spool):
    """Build ``batch``'s datums (``indices`` their places in the request),
    encode each as the client would send it, with and without its routing
    capture (``_encoded``), and append the payloads to ``spool``, a binary
    file, one datum at a time. Returns per datum ``(offset, length, offset
    without routing, length without routing, image handles)``; the second
    pair is None when the datum has no routing capture."""
    entries = []
    for index, datum in zip(indices, batch, strict=True):
        datum = client_datum(datum, index, custom)
        _, payload, stripped = _encoded(datum)
        offset = spool.tell()
        spool.write(payload)
        stripped_place = (None, None)
        if stripped is not None:
            stripped_place = (spool.tell(), len(stripped))
            spool.write(stripped)
        entries.append((offset, len(payload), *stripped_place, _image_handles(datum)))
        del datum, payload, stripped
    spool.flush()
    return entries


def native_data(batch, loss=None, spool_dir=None):
    """``batch`` (a ``TrainingBatch``) as ``NativeData`` for a request with
    ``loss`` (a built-in loss name, or a ``CustomLoss`` prepared on the
    model).

    Datums Python must build are built here, one at a time, into an unnamed
    temporary file in ``spool_dir`` (the system's temporary directory by
    default) that Rust reads like span records: a batch of them never sits
    in memory whole, and nothing is left behind if the process dies.
    """
    extension = _native_request.module()
    columns = graph = encoding = None
    python = batch
    if isinstance(loss, CustomLoss):
        from river_client._loss_capture import _Mapped

        if loss._graph is None:
            raise ValueError(
                "call loss = model.prepare_loss(loss) on this model before submitting"
            )
        graph = loss._graph
        schemas = _input_columns(loss.inputs)
        names = [column["name"] for column in schemas]
        encoding = (schemas, graph)
        # The Python datums the client would otherwise send, built on read
        # as ``encode_custom_loss_batch`` builds them.
        python = _Mapped(batch, functools.partial(_client_datum_at, encoding))
        if all(_INPUTS.get(name) == loss.inputs[name] for name in names):
            columns = (names, graph)
    elif loss is not None and not isinstance(loss, str):
        raise TypeError(f"no request for loss {loss!r}")
    files = _Files()
    try:
        datums, python_built = [], []
        for index, item in enumerate(batch._items):
            try:
                datums.append(_datum(item, files, columns))
            except _Unsupported:
                datums.append(None)
                python_built.append(index)
        handles = [()] * len(datums)
        if python_built:
            with tempfile.TemporaryFile(dir=spool_dir) as spool:
                entries = encode_datums(
                    (batch[index] for index in python_built),
                    python_built,
                    encoding,
                    spool,
                )
                file = files.descriptor(os.dup(spool.fileno()))
            for index, entry in zip(python_built, entries, strict=True):
                offset, length, stripped, stripped_length, datum_handles = entry
                datums[index] = (
                    "encoded",
                    (file, offset, length),
                    None if stripped is None else (file, stripped, stripped_length),
                )
                handles[index] = datum_handles
        handed, files.files = files.files, []
    except BaseException:
        files.close()
        raise
    # The batch owns the descriptors from here on, even if it raises.
    return _native_request.NativeData(
        extension.RequestBatch(handed, datums),
        python,
        handles=handles,
        graph=graph,
    )
