"""Unit tests for IR optimization passes across opt levels 0, 1, and 2."""

from __future__ import annotations

from pyfasmc.frontend import parse_and_validate
from pyfasmc.ir import BinOp, Copy, Jump, build_ir, optimize_module


def _count_binops(src: str, opt_level: int) -> int:
    mod = optimize_module(build_ir(parse_and_validate(src)), opt_level=opt_level)
    return sum(
        1
        for fn in mod.functions
        for blk in fn.blocks
        for instr in blk.instrs
        if isinstance(instr, BinOp)
    )


def test_constant_folding_reduces_binops() -> None:
    src = """
def calc() -> int:
    return (2 + 3) * (10 - 4)
"""
    assert _count_binops(src, opt_level=0) >= 3
    assert _count_binops(src, opt_level=2) == 0


def test_algebraic_identities_and_dce() -> None:
    src = """
def f(x: int) -> int:
    unused: int = x * 42
    y: int = x + 0
    z: int = y * 1
    return z
"""
    raw = build_ir(parse_and_validate(src))
    opt = optimize_module(raw, opt_level=2)
    fn_f = next(fn for fn in opt.functions if fn.name == "f")
    all_instrs = [ins for b in fn_f.blocks for ins in b.instrs]
    assert not any(isinstance(ins, BinOp) for ins in all_instrs)
    assert all(isinstance(ins, Copy) for ins in all_instrs)


def test_constant_branch_folding_prunes_unreachable_block() -> None:
    src = """
def f() -> int:
    if True:
        return 7
    else:
        return 9
"""
    opt = optimize_module(build_ir(parse_and_validate(src)), opt_level=2)
    fn_f = next(fn for fn in opt.functions if fn.name == "f")
    assert len(fn_f.blocks) <= 2
    assert isinstance(fn_f.blocks[0].terminator, Jump)
