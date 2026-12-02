"""The pure-Python xxh64 agrees with the C module, byte for byte.

This is the whole warrant for having two implementations of the hash every
trace, eval and optimization run is keyed by. `cmpnd/ir/encode.py` pins its byte
stream as a cross-language contract, so a *correct* xxh64 cannot disagree — but
"correct" is the claim under test, and xxh64's structure (four interleaved lanes
over 32-byte blocks, then an 8/4/1-byte tail, then an avalanche) has exactly the
shape where an off-by-one in one branch hides behind three that work.

So the battery targets the branches rather than sampling uniformly: every length
from 0 to 40 walks each tail step and the first block boundary, and the sizes
either side of 32 and 64 are named explicitly. Three seeds, because a seed only
enters through lane initialization and getting it wrong is invisible at seed 0 —
the SDK's only seed, which is exactly why it is not the only one tested.
"""

from __future__ import annotations

import random

import pytest

from cmpnd.ir import xxh64

pytest.importorskip("xxhash", reason="the C module is the reference this compares against")

import xxhash  # noqa: E402

_SEEDS = (0, 1, 0xDEADBEEFCAFEBABE)


def _inputs() -> list[bytes]:
    rng = random.Random(20260727)
    cases: list[bytes] = [b""]
    # Every tail branch and the first 32-byte block boundary.
    cases += [bytes(rng.randrange(256) for _ in range(n)) for n in range(1, 41)]
    # The boundaries called out by name, so a failure report says which one.
    cases += [b"\x00" * n for n in (31, 32, 33, 63, 64, 65)]
    cases += [b"\xff" * n for n in (31, 32, 33, 63, 64, 65)]
    # All 256 byte values, in order and reversed: catches a sign or width slip
    # in the single-byte tail step.
    cases.append(bytes(range(256)))
    cases.append(bytes(reversed(range(256))))
    # Multi-KB, i.e. many block iterations rather than one.
    cases.append(bytes(rng.randrange(256) for _ in range(8192)))
    # An IR-shaped stream: tag byte, u32 length, utf-8 text — the actual thing
    # being hashed in production, at production sizes.
    for _ in range(20):
        name = "".join(chr(rng.randrange(97, 123)) for _ in range(rng.randrange(1, 24)))
        encoded = name.encode()
        cases.append(bytes([0xC0]) + len(encoded).to_bytes(4, "little") + encoded)
    # And a spread of arbitrary lengths, to catch anything the above misses.
    cases += [bytes(rng.randrange(256) for _ in range(rng.randrange(0, 600))) for _ in range(140)]
    return cases


@pytest.mark.parametrize("seed", _SEEDS)
def test_pure_python_matches_the_c_module(seed):
    for data in _inputs():
        expected = xxhash.xxh64_intdigest(data, seed=seed)
        assert xxh64._pure_intdigest(data, seed) == expected, (len(data), seed, data[:32])


def test_intdigest_routes_to_the_c_module_when_it_is_there():
    """The fast path is the one a normal install takes."""
    assert xxh64._xxhash is not None
    for data in (b"", b"x", bytes(range(200))):
        assert xxh64.intdigest(data) == xxhash.xxh64_intdigest(data)


def test_intdigest_falls_back_without_the_c_module(monkeypatch):
    """With ``xxhash`` unimportable — the guest's situation — the answer is the same."""
    monkeypatch.setattr(xxh64, "_xxhash", None)
    for data in (b"", b"x", bytes(range(200))):
        assert xxh64.intdigest(data) == xxhash.xxh64_intdigest(data)


def test_program_hash_is_unchanged_by_the_fallback(monkeypatch):
    """The end-to-end claim: a program's identity does not depend on which
    implementation computed it."""
    import dspy

    import cmpnd.ir.hash
    from cmpnd.ir import reflect

    programs = [
        dspy.Predict("question -> answer"),
        dspy.ChainOfThought("question -> answer"),
        dspy.Predict("question -> answers: list[str]"),
    ]
    with_c = [cmpnd.ir.hash.program_signature_hash(reflect(p)) for p in programs]

    monkeypatch.setattr(xxh64, "_xxhash", None)
    without_c = [cmpnd.ir.hash.program_signature_hash(reflect(p)) for p in programs]

    assert with_c == without_c
    # And still a signed int64, since that is what the BIGINT column holds.
    for value in without_c:
        assert -(2**63) <= value < 2**63
