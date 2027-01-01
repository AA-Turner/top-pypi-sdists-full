"""Shared pure x86-64 (SSE2/x87) math intrinsics for both Win64 and Linux64 (zero CRT/DLL)."""

from __future__ import annotations

from pyfasmc.backend.emitter import AsmEmitter


def _fn(em: AsmEmitter, name: str) -> None:
    em.blank()
    em.label(name)


def emit_math_sqrt(em: AsmEmitter) -> None:
    _fn(em, "_rt_math_sqrt")
    with em.indented():
        em.emit("sqrtsd", "xmm0", "xmm0")
        em.emit("ret")


def emit_math_fabs(em: AsmEmitter) -> None:
    _fn(em, "_rt_math_fabs")
    with em.indented():
        em.emit("movq", "rax", "xmm0")
        em.emit("mov", "rcx", "07FFFFFFFFFFFFFFFh")
        em.emit("and", "rax", "rcx")
        em.emit("movq", "xmm0", "rax")
        em.emit("ret")


def emit_math_floor(em: AsmEmitter) -> None:
    _fn(em, "_rt_math_floor")
    with em.indented():
        em.emit("sub", "rsp", "24")
        em.emit("movq", "[rsp]", "xmm0")
        em.emit("fnstcw", "word [rsp + 8]")
        em.emit("mov", "ax", "word [rsp + 8]")
        em.emit("and", "ax", "0F3FFh")
        em.emit("or", "ax", "00400h")  # round toward -inf
        em.emit("mov", "word [rsp + 10]", "ax")
        em.emit("fldcw", "word [rsp + 10]")
        em.emit("fld", "qword [rsp]")
        em.emit("frndint")
        em.emit("fistp", "qword [rsp + 16]")
        em.emit("fldcw", "word [rsp + 8]")
        em.emit("mov", "rax", "[rsp + 16]")
        em.emit("add", "rsp", "24")
        em.emit("ret")


def emit_math_ceil(em: AsmEmitter) -> None:
    _fn(em, "_rt_math_ceil")
    with em.indented():
        em.emit("sub", "rsp", "24")
        em.emit("movq", "[rsp]", "xmm0")
        em.emit("fnstcw", "word [rsp + 8]")
        em.emit("mov", "ax", "word [rsp + 8]")
        em.emit("and", "ax", "0F3FFh")
        em.emit("or", "ax", "00800h")  # round toward +inf
        em.emit("mov", "word [rsp + 10]", "ax")
        em.emit("fldcw", "word [rsp + 10]")
        em.emit("fld", "qword [rsp]")
        em.emit("frndint")
        em.emit("fistp", "qword [rsp + 16]")
        em.emit("fldcw", "word [rsp + 8]")
        em.emit("mov", "rax", "[rsp + 16]")
        em.emit("add", "rsp", "24")
        em.emit("ret")


def emit_math_trunc(em: AsmEmitter) -> None:
    _fn(em, "_rt_math_trunc")
    with em.indented():
        em.emit("cvttsd2si", "rax", "xmm0")
        em.emit("ret")


def emit_math_isnan(em: AsmEmitter) -> None:
    _fn(em, "_rt_math_isnan")
    with em.indented():
        em.emit("ucomisd", "xmm0", "xmm0")
        em.emit("setp", "al")
        em.emit("movzx", "eax", "al")
        em.emit("ret")


def emit_math_isinf(em: AsmEmitter) -> None:
    _fn(em, "_rt_math_isinf")
    with em.indented():
        em.emit("movq", "rax", "xmm0")
        em.emit("mov", "rcx", "07FFFFFFFFFFFFFFFh")
        em.emit("and", "rax", "rcx")
        em.emit("mov", "rcx", "07FF0000000000000h")
        em.emit("cmp", "rax", "rcx")
        em.emit("sete", "al")
        em.emit("movzx", "eax", "al")
        em.emit("ret")


def emit_math_isfinite(em: AsmEmitter) -> None:
    _fn(em, "_rt_math_isfinite")
    with em.indented():
        em.emit("movq", "rax", "xmm0")
        em.emit("shr", "rax", "52")
        em.emit("and", "eax", "07FFh")
        em.emit("cmp", "eax", "07FFh")
        em.emit("setne", "al")
        em.emit("movzx", "eax", "al")
        em.emit("ret")


def emit_math_sin(em: AsmEmitter) -> None:
    _fn(em, "_rt_math_sin")
    with em.indented():
        em.emit("sub", "rsp", "16")
        em.emit("movq", "[rsp]", "xmm0")
        em.emit("fld", "qword [rsp]")
        em.emit("fsin")
        em.emit("fstp", "qword [rsp]")
        em.emit("movq", "xmm0", "[rsp]")
        em.emit("add", "rsp", "16")
        em.emit("ret")


def emit_math_cos(em: AsmEmitter) -> None:
    _fn(em, "_rt_math_cos")
    with em.indented():
        em.emit("sub", "rsp", "16")
        em.emit("movq", "[rsp]", "xmm0")
        em.emit("fld", "qword [rsp]")
        em.emit("fcos")
        em.emit("fstp", "qword [rsp]")
        em.emit("movq", "xmm0", "[rsp]")
        em.emit("add", "rsp", "16")
        em.emit("ret")


def emit_math_tan(em: AsmEmitter) -> None:
    _fn(em, "_rt_math_tan")
    with em.indented():
        em.emit("sub", "rsp", "16")
        em.emit("movq", "[rsp]", "xmm0")
        em.emit("fld", "qword [rsp]")
        em.emit("fptan")
        em.emit("fstp", "st0")
        em.emit("fstp", "qword [rsp]")
        em.emit("movq", "xmm0", "[rsp]")
        em.emit("add", "rsp", "16")
        em.emit("ret")


def emit_math_atan2(em: AsmEmitter) -> None:
    _fn(em, "_rt_math_atan2")
    with em.indented():
        em.emit("sub", "rsp", "16")
        em.emit("movq", "[rsp]", "xmm0")
        em.emit("movq", "[rsp + 8]", "xmm1")
        em.emit("fld", "qword [rsp]")      # y -> ST(1)
        em.emit("fld", "qword [rsp + 8]")  # x -> ST(0)
        em.emit("fpatan")
        em.emit("fstp", "qword [rsp]")
        em.emit("movq", "xmm0", "[rsp]")
        em.emit("add", "rsp", "16")
        em.emit("ret")


def emit_math_exp(em: AsmEmitter) -> None:
    _fn(em, "_rt_math_exp")
    with em.indented():
        em.emit("ucomisd", "xmm0", "xmm0")
        em.emit("jp", ".ret_self")
        em.emit("mov", "rax", "040862E42FEFA39EFh")  # ~709.782712893384 (ln(DBL_MAX))
        em.emit("movq", "xmm1", "rax")
        em.emit("comisd", "xmm0", "xmm1")
        em.emit("ja", ".ret_inf")
        em.emit("mov", "rax", "0C0874910D52D3051h")  # ~-745.133219101941
        em.emit("movq", "xmm1", "rax")
        em.emit("comisd", "xmm0", "xmm1")
        em.emit("jb", ".ret_zero")
        em.emit("sub", "rsp", "16")
        em.emit("movq", "[rsp]", "xmm0")
        em.emit("fldl2e")
        em.emit("fmul", "qword [rsp]")
        em.emit("fld", "st0")
        em.emit("frndint")
        em.emit("fsub", "st1", "st0")
        em.emit("fxch", "st1")
        em.emit("f2xm1")
        em.emit("fld1")
        em.emit("faddp", "st1", "st0")
        em.emit("fscale")
        em.emit("fstp", "st1")
        em.emit("fstp", "qword [rsp]")
        em.emit("movq", "xmm0", "[rsp]")
        em.emit("add", "rsp", "16")
        em.emit("ret")
        em.raw_line(".ret_inf:")
        em.emit("mov", "rax", "07FF0000000000000h")
        em.emit("movq", "xmm0", "rax")
        em.emit("ret")
        em.raw_line(".ret_zero:")
        em.emit("xorpd", "xmm0", "xmm0")
        em.raw_line(".ret_self:")
        em.emit("ret")


def _emit_log_common(em: AsmEmitter, name: str, scale_op: str) -> None:
    _fn(em, name)
    with em.indented():
        em.emit("ucomisd", "xmm0", "xmm0")
        em.emit("jp", ".ret_self")
        em.emit("xorpd", "xmm1", "xmm1")
        em.emit("comisd", "xmm0", "xmm1")
        em.emit("jb", ".ret_nan")
        em.emit("je", ".ret_ninf")
        em.emit("sub", "rsp", "16")
        em.emit("movq", "[rsp]", "xmm0")
        em.emit(scale_op)
        em.emit("fld", "qword [rsp]")
        em.emit("fyl2x")
        em.emit("fstp", "qword [rsp]")
        em.emit("movq", "xmm0", "[rsp]")
        em.emit("add", "rsp", "16")
        em.emit("ret")
        em.raw_line(".ret_ninf:")
        em.emit("mov", "rax", "0FFF0000000000000h")
        em.emit("movq", "xmm0", "rax")
        em.emit("ret")
        em.raw_line(".ret_nan:")
        em.emit("mov", "rax", "07FF8000000000000h")
        em.emit("movq", "xmm0", "rax")
        em.raw_line(".ret_self:")
        em.emit("ret")


def emit_math_log(em: AsmEmitter) -> None:
    _emit_log_common(em, "_rt_math_log", "fldln2")


def emit_math_log2(em: AsmEmitter) -> None:
    _emit_log_common(em, "_rt_math_log2", "fld1")


def emit_math_log10(em: AsmEmitter) -> None:
    _emit_log_common(em, "_rt_math_log10", "fldlg2")


def emit_math_pow(em: AsmEmitter) -> None:
    # xmm0=x, xmm1=y -> xmm0=x**y (common ABI on Win64 & SysV)
    _fn(em, "_rt_math_pow")
    with em.indented():
        em.emit("sub", "rsp", "40")
        em.emit("xorpd", "xmm2", "xmm2")
        em.emit("ucomisd", "xmm1", "xmm2")
        em.emit("jp", ".chk_x_one")
        em.emit("je", ".ret_one")
        em.raw_line(".chk_x_one:")
        em.emit("mov", "rax", "03FF0000000000000h")
        em.emit("movq", "xmm2", "rax")
        em.emit("ucomisd", "xmm0", "xmm2")
        em.emit("jp", ".chk_base")
        em.emit("je", ".ret_one")
        em.raw_line(".chk_base:")
        em.emit("ucomisd", "xmm0", "xmm0")
        em.emit("jp", ".ret_nan")
        em.emit("ucomisd", "xmm1", "xmm1")
        em.emit("jp", ".ret_nan")
        em.emit("xorpd", "xmm2", "xmm2")
        em.emit("ucomisd", "xmm0", "xmm2")
        em.emit("je", ".zero_base")
        # Fast exact binary exponentiation for small integer exponents (-64 <= y <= 64).
        em.emit("cvttsd2si", "rax", "xmm1")
        em.emit("cmp", "rax", "-64")
        em.emit("jl", ".general_base")
        em.emit("cmp", "rax", "64")
        em.emit("jg", ".general_base")
        em.emit("cvtsi2sd", "xmm2", "rax")
        em.emit("ucomisd", "xmm1", "xmm2")
        em.emit("jp", ".general_base")
        em.emit("jne", ".general_base")
        em.emit("mov", "rcx", "rax")
        em.emit("xor", "edx", "edx")
        em.emit("test", "rcx", "rcx")
        em.emit("jge", ".ipow_pos")
        em.emit("neg", "rcx")
        em.emit("mov", "edx", "1")
        em.raw_line(".ipow_pos:")
        em.emit("mov", "rax", "03FF0000000000000h")
        em.emit("movq", "xmm2", "rax")
        em.emit("movapd", "xmm3", "xmm0")
        em.raw_line(".ipow_loop:")
        em.emit("test", "cl", "1")
        em.emit("jz", ".ipow_sq")
        em.emit("mulsd", "xmm2", "xmm3")
        em.raw_line(".ipow_sq:")
        em.emit("shr", "rcx", "1")
        em.emit("jz", ".ipow_done")
        em.emit("mulsd", "xmm3", "xmm3")
        em.emit("jmp", ".ipow_loop")
        em.raw_line(".ipow_done:")
        em.emit("test", "edx", "edx")
        em.emit("jz", ".ipow_ret_pos")
        em.emit("mov", "rax", "03FF0000000000000h")
        em.emit("movq", "xmm0", "rax")
        em.emit("divsd", "xmm0", "xmm2")
        em.emit("jmp", ".done")
        em.raw_line(".ipow_ret_pos:")
        em.emit("movapd", "xmm0", "xmm2")
        em.emit("jmp", ".done")
        em.raw_line(".general_base:")
        em.emit("xorpd", "xmm2", "xmm2")
        em.emit("comisd", "xmm0", "xmm2")
        em.emit("ja", ".pos_base")
        em.emit("je", ".zero_base")
        # Negative base: valid only for integer exponents.
        em.emit("cvttsd2si", "rax", "xmm1")
        em.emit("cvtsi2sd", "xmm2", "rax")
        em.emit("ucomisd", "xmm1", "xmm2")
        em.emit("jne", ".ret_nan")
        em.emit("mov", "[rsp + 16]", "rax")
        em.emit("movq", "rcx", "xmm0")
        em.emit("mov", "rdx", "07FFFFFFFFFFFFFFFh")
        em.emit("and", "rcx", "rdx")
        em.emit("movq", "xmm0", "rcx")
        em.emit("movq", "[rsp + 8]", "xmm1")
        em.emit("call", "_rt_math_log")
        em.emit("mulsd", "xmm0", "qword [rsp + 8]")
        em.emit("call", "_rt_math_exp")
        em.emit("test", "qword [rsp + 16]", "1")
        em.emit("jz", ".done")
        em.emit("movq", "rax", "xmm0")
        em.emit("mov", "rcx", "08000000000000000h")
        em.emit("xor", "rax", "rcx")
        em.emit("movq", "xmm0", "rax")
        em.emit("jmp", ".done")
        em.raw_line(".zero_base:")
        em.emit("comisd", "xmm1", "xmm2")
        em.emit("ja", ".ret_zero")
        em.emit("mov", "rax", "07FF0000000000000h")
        em.emit("movq", "xmm0", "rax")
        em.emit("jmp", ".done")
        em.raw_line(".pos_base:")
        em.emit("movq", "[rsp + 8]", "xmm1")
        em.emit("call", "_rt_math_log")
        em.emit("mulsd", "xmm0", "qword [rsp + 8]")
        em.emit("call", "_rt_math_exp")
        em.emit("jmp", ".done")
        em.raw_line(".ret_one:")
        em.emit("mov", "rax", "03FF0000000000000h")
        em.emit("movq", "xmm0", "rax")
        em.emit("jmp", ".done")
        em.raw_line(".ret_zero:")
        em.emit("xorpd", "xmm0", "xmm0")
        em.emit("jmp", ".done")
        em.raw_line(".ret_nan:")
        em.emit("mov", "rax", "07FF8000000000000h")
        em.emit("movq", "xmm0", "rax")
        em.raw_line(".done:")
        em.emit("add", "rsp", "40")
        em.emit("ret")
