"""Whole chunks can finish out of order but have only one write order."""
from concurrent.futures import Future
import pytest

from parallax import _index_cards


@pytest.mark.parametrize('n', (0, 1, 5, 6, 7, 15, 20))
def test_device_groups_preserve_every_writer_interval(n):
    class Device:
        def submit(self, fn, records, stride):
            result = Future()
            result.set_result(records)
            return result

    records = list(range(n))
    for devices in ([], [Device()], [Device(), Device(), Device()]):
        seen = []
        for start, job in _index_cards.chunks(records, 3, devices):
            assert start == len(seen)
            rows = records[start:start+3] if job is None else job.result()
            assert rows == records[start:start+3]
            seen.extend(rows)
        assert seen == records


def test_malformed_or_aliased_device_ids_are_rejected():
    import argparse
    from parallax.cli import _device_list
    assert _device_list('3,0,5') == (3, 0, 5)
    for value in ('', '0,-1', '1,,2', '1,cuda', '3,3'):
        with pytest.raises(argparse.ArgumentTypeError):
            _device_list(value)


def test_replica_mismatch_never_submits_work_and_closes_all_devices(monkeypatch):
    active = set()
    calls = []

    class Pool:
        def __init__(self, max_workers, mp_context):
            assert max_workers == 1

        def __enter__(self):
            active.add(self)
            return self

        def __exit__(self, *_):
            active.remove(self)

        def submit(self, fn, device, model_dir, chunk):
            assert fn is _index_cards._load
            calls.append(device)
            result = Future()
            result.set_result((b'same' if device == 1 else b'other', True))
            return result

    monkeypatch.setattr(_index_cards, 'ProcessPoolExecutor', Pool)
    with pytest.raises(ValueError):
        with _index_cards.replicas([1, 2], None, 8, b'same', False):
            pytest.fail('a dependent encoder cannot run in parallel')
    assert not calls and not active
    with pytest.raises(RuntimeError):
        with _index_cards.replicas([1, 2], None, 8, b'same', True):
            pytest.fail('incompatible card entered the writer')
    assert calls == [1, 2] and not active
