"""Stage-11 Linux64 (System V AMD64 ABI) str/bytes bridge, bytes methods, and float64 bitcasts."""

from __future__ import annotations

from pyfasmc.backend.emitter import AsmEmitter
from pyfasmc.runtime.codecs_x64 import (
    emit_rt_bytes_decode,
    emit_rt_codec_resolve,
    emit_rt_str_encode,
)


def _fn(em: AsmEmitter, name: str) -> None:
    em.blank()
    em.label(name)


def rt_codec_resolve_sysv(em: AsmEmitter) -> None:
    emit_rt_codec_resolve(em, target="linux64")


def rt_str_encode_sysv(em: AsmEmitter) -> None:
    emit_rt_str_encode(em, target="linux64")


def rt_bytes_decode_sysv(em: AsmEmitter) -> None:
    emit_rt_bytes_decode(em, target="linux64")


def rt_bytes_zero_sysv(em: AsmEmitter) -> None:
    # rdi=n -> rax=BytesBox*
    _fn(em, "_rt_bytes_zero")
    with em.indented():
        em.emit("push", "rbx")
        em.emit("mov", "rbx", "rdi")
        em.emit("test", "rbx", "rbx")
        em.emit("jl", ".neg")
        em.emit("lea", "rdi", "[rbx + 9]")
        em.emit("call", "_rt_alloc_atomic")
        em.emit("mov", "[rax]", "rbx")
        em.emit("lea", "rdi", "[rax + 8]")
        em.emit("mov", "rcx", "rbx")
        em.emit("mov", "rdx", "rax")
        em.emit("xor", "eax", "eax")
        em.emit("rep", "stosb")
        em.emit("mov", "byte [rdi]", "0")
        em.emit("mov", "rax", "rdx")
        em.emit("pop", "rbx")
        em.emit("ret")
        em.raw_line(".neg:")
        em.emit("mov", "rdi", "_rt_err_neg_bytes")
        em.emit("mov", "rsi", "7")
        em.emit("call", "_rt_write_err_exit")


def rt_bytes_mul_sysv(em: AsmEmitter) -> None:
    # rdi=BytesBox*, rsi=count -> rax=BytesBox*
    _fn(em, "_rt_bytes_mul")
    with em.indented():
        em.emit("push", "rbx")
        em.emit("push", "r12")
        em.emit("push", "r13")
        em.emit("push", "r14")
        em.emit("sub", "rsp", "8")
        em.emit("mov", "r12", "rdi")
        em.emit("mov", "r13", "rsi")
        em.emit("mov", "r14", "[r12]")
        em.emit("test", "r13", "r13")
        em.emit("jle", ".empty")
        em.emit("test", "r14", "r14")
        em.emit("jz", ".empty")
        em.emit("mov", "rbx", "r14")
        em.emit("imul", "rbx", "r13")
        em.emit("jo", ".ovf")
        em.emit("lea", "rdi", "[rbx + 9]")
        em.emit("call", "_rt_alloc_atomic")
        em.emit("mov", "[rax]", "rbx")
        em.emit("lea", "rdi", "[rax + 8]")
        em.raw_line(".outer:")
        em.emit("test", "r13", "r13")
        em.emit("jz", ".done")
        em.emit("lea", "rsi", "[r12 + 8]")
        em.emit("mov", "rcx", "r14")
        em.emit("rep", "movsb")
        em.emit("dec", "r13")
        em.emit("jmp", ".outer")
        em.raw_line(".done:")
        em.emit("mov", "byte [rdi]", "0")
        em.raw_line(".ret:")
        em.emit("add", "rsp", "8")
        em.emit("pop", "r14")
        em.emit("pop", "r13")
        em.emit("pop", "r12")
        em.emit("pop", "rbx")
        em.emit("ret")
        em.raw_line(".empty:")
        em.emit("mov", "edi", "9")
        em.emit("call", "_rt_alloc_atomic")
        em.emit("mov", "qword [rax]", "0")
        em.emit("mov", "byte [rax + 8]", "0")
        em.emit("jmp", ".ret")
        em.raw_line(".ovf:")
        em.emit("mov", "rdi", "_rt_err_ovf")
        em.emit("mov", "rsi", "2")
        em.emit("call", "_rt_write_err_exit")


def rt_bytes_hex_sysv(em: AsmEmitter) -> None:
    # rdi=BytesBox* -> rax=cstr
    _fn(em, "_rt_bytes_hex")
    with em.indented():
        em.emit("push", "rbx")
        em.emit("push", "r12")
        em.emit("push", "r13")
        em.emit("push", "r14")
        em.emit("sub", "rsp", "8")
        em.emit("mov", "r12", "rdi")
        em.emit("mov", "r13", "[r12]")
        em.emit("lea", "rdi", "[r13 * 2 + 1]")
        em.emit("call", "_rt_alloc_atomic")
        em.emit("mov", "rbx", "rax")
        em.emit("mov", "r14", "_rt_hex_digits")
        em.emit("xor", "ecx", "ecx")
        em.raw_line(".loop:")
        em.emit("cmp", "rcx", "r13")
        em.emit("jge", ".done")
        em.emit("movzx", "eax", "byte [r12 + 8 + rcx]")
        em.emit("mov", "edx", "eax")
        em.emit("shr", "edx", "4")
        em.emit("mov", "dl", "[r14 + rdx]")
        em.emit("mov", "[rbx + rcx * 2]", "dl")
        em.emit("and", "eax", "15")
        em.emit("mov", "dl", "[r14 + rax]")
        em.emit("mov", "[rbx + rcx * 2 + 1]", "dl")
        em.emit("inc", "rcx")
        em.emit("jmp", ".loop")
        em.raw_line(".done:")
        em.emit("mov", "byte [rbx + r13 * 2]", "0")
        em.emit("mov", "rax", "rbx")
        em.emit("add", "rsp", "8")
        em.emit("pop", "r14")
        em.emit("pop", "r13")
        em.emit("pop", "r12")
        em.emit("pop", "rbx")
        em.emit("ret")


def rt_bytes_contains_int_sysv(em: AsmEmitter) -> None:
    # rdi=BytesBox*, rsi=byte_val -> rax=0/1
    _fn(em, "_rt_bytes_contains_int")
    with em.indented():
        em.emit("test", "rsi", "rsi")
        em.emit("jl", ".bad")
        em.emit("cmp", "rsi", "255")
        em.emit("jg", ".bad")
        em.emit("mov", "r8", "[rdi]")
        em.emit("xor", "r9d", "r9d")
        em.raw_line(".loop:")
        em.emit("cmp", "r9", "r8")
        em.emit("jge", ".no")
        em.emit("cmp", "sil", "[rdi + 8 + r9]")
        em.emit("je", ".yes")
        em.emit("inc", "r9")
        em.emit("jmp", ".loop")
        em.raw_line(".yes:")
        em.emit("mov", "eax", "1")
        em.emit("ret")
        em.raw_line(".no:")
        em.emit("xor", "eax", "eax")
        em.emit("ret")
        em.raw_line(".bad:")
        em.emit("mov", "rdi", "_rt_err_byte_range")
        em.emit("mov", "rsi", "7")
        em.emit("call", "_rt_write_err_exit")


def rt_bytes_find_sysv(em: AsmEmitter) -> None:
    # rdi=BytesBox*, rsi=sub BytesBox* -> rax=index or -1
    _fn(em, "_rt_bytes_find")
    with em.indented():
        em.emit("mov", "r8", "[rdi]")
        em.emit("mov", "r9", "[rsi]")
        em.emit("test", "r9", "r9")
        em.emit("jz", ".zero")
        em.emit("cmp", "r9", "r8")
        em.emit("jg", ".miss")
        em.emit("sub", "r8", "r9")
        em.emit("xor", "eax", "eax")
        em.raw_line(".outer:")
        em.emit("cmp", "rax", "r8")
        em.emit("jg", ".miss")
        em.emit("xor", "r10d", "r10d")
        em.raw_line(".inner:")
        em.emit("cmp", "r10", "r9")
        em.emit("jge", ".found")
        em.emit("mov", "r11", "rax")
        em.emit("add", "r11", "r10")
        em.emit("mov", "r11b", "[rdi + 8 + r11]")
        em.emit("cmp", "r11b", "[rsi + 8 + r10]")
        em.emit("jne", ".next")
        em.emit("inc", "r10")
        em.emit("jmp", ".inner")
        em.raw_line(".next:")
        em.emit("inc", "rax")
        em.emit("jmp", ".outer")
        em.raw_line(".zero:")
        em.emit("xor", "eax", "eax")
        em.raw_line(".found:")
        em.emit("ret")
        em.raw_line(".miss:")
        em.emit("mov", "rax", "-1")
        em.emit("ret")


def rt_bytes_contains_bytes_sysv(em: AsmEmitter) -> None:
    _fn(em, "_rt_bytes_contains_bytes")
    with em.indented():
        em.emit("sub", "rsp", "8")
        em.emit("call", "_rt_bytes_find")
        em.emit("test", "rax", "rax")
        em.emit("setge", "al")
        em.emit("movzx", "eax", "al")
        em.emit("add", "rsp", "8")
        em.emit("ret")


def rt_bytes_startswith_sysv(em: AsmEmitter) -> None:
    _fn(em, "_rt_bytes_startswith")
    with em.indented():
        em.emit("mov", "r8", "[rdi]")
        em.emit("mov", "r9", "[rsi]")
        em.emit("cmp", "r9", "r8")
        em.emit("jg", ".no")
        em.emit("xor", "r10d", "r10d")
        em.raw_line(".loop:")
        em.emit("cmp", "r10", "r9")
        em.emit("jge", ".yes")
        em.emit("mov", "al", "[rdi + 8 + r10]")
        em.emit("cmp", "al", "[rsi + 8 + r10]")
        em.emit("jne", ".no")
        em.emit("inc", "r10")
        em.emit("jmp", ".loop")
        em.raw_line(".yes:")
        em.emit("mov", "eax", "1")
        em.emit("ret")
        em.raw_line(".no:")
        em.emit("xor", "eax", "eax")
        em.emit("ret")


def rt_bytes_endswith_sysv(em: AsmEmitter) -> None:
    _fn(em, "_rt_bytes_endswith")
    with em.indented():
        em.emit("mov", "r8", "[rdi]")
        em.emit("mov", "r9", "[rsi]")
        em.emit("cmp", "r9", "r8")
        em.emit("jg", ".no")
        em.emit("sub", "r8", "r9")
        em.emit("xor", "r10d", "r10d")
        em.raw_line(".loop:")
        em.emit("cmp", "r10", "r9")
        em.emit("jge", ".yes")
        em.emit("mov", "r11", "r8")
        em.emit("add", "r11", "r10")
        em.emit("mov", "al", "[rdi + 8 + r11]")
        em.emit("cmp", "al", "[rsi + 8 + r10]")
        em.emit("jne", ".no")
        em.emit("inc", "r10")
        em.emit("jmp", ".loop")
        em.raw_line(".yes:")
        em.emit("mov", "eax", "1")
        em.emit("ret")
        em.raw_line(".no:")
        em.emit("xor", "eax", "eax")
        em.emit("ret")


def rt_float_to_bits_sysv(em: AsmEmitter) -> None:
    _fn(em, "_rt_float_to_bits")
    with em.indented():
        em.emit("movq", "rax", "xmm0")
        em.emit("ret")


def rt_bits_to_float_sysv(em: AsmEmitter) -> None:
    _fn(em, "_rt_bits_to_float")
    with em.indented():
        em.emit("movq", "xmm0", "rdi")
        em.emit("ret")
