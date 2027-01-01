"""Disjoint target chunks on identical CUDA replicas, with one canonical writer."""
from __future__ import annotations
from ._device import select
from concurrent.futures import ProcessPoolExecutor
from contextlib import contextmanager, ExitStack
import multiprocessing


def _load(device, model_dir, chunk):
    global _model
    xp = select(device)
    xp.cuda.set_device(device)
    from . import _index_reuse, engine
    _model = engine.ParallaxModels(model_dir, device="cuda", quiet=True)
    return _index_reuse.recipe(_model, chunk, engine._sha256_file, (True, True), True)


def _encode(records, chunk):
    from .engine import _encode_target_block
    token = {}
    output = _encode_target_block(records, _model, chunk, _already_sorted=True, _tok_out=token)
    return output, token


@contextmanager
def replicas(cards, model_dir, chunk, key, independent):
    if not cards:
        yield ()
        return
    if not independent or key is None:
        raise ValueError("Parallel indexing requires the packed CUDA encoder and fixed codebooks")
    ctx = multiprocessing.get_context('spawn')
    with ExitStack() as stack:
        workers = []
        ready = []
        for device in cards:
            pool = stack.enter_context(ProcessPoolExecutor(max_workers=1, mp_context=ctx))
            workers.append(pool)
            ready.append(pool.submit(_load, device, model_dir, chunk))
        for card, result in zip(cards, ready):
            if result.result() != (key, independent):
                raise RuntimeError(f"CUDA device {card} has a different model or arithmetic backend")
        yield workers


def chunks(records, stride, workers):
    """Give each card one normal chunk. Never split a protein or change a batch.

    The first card runs in the writer. Results are consumed in file order,
    even when a later card has finished first. Bound pending data to one
    output per card rather than buffering the entire database.
    """
    for start in range(0, max(1, len(records)), stride * (1 + len(workers))):
        pending = []
        for i, worker in enumerate(workers, start=1):
            offset = start + i * stride
            if offset >= len(records):
                break
            pending.append((offset, worker.submit(_encode, records[offset:offset + stride], stride)))
        yield start, None
        yield from pending
