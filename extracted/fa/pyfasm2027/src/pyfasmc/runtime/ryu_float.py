"""Exact IEEE-754 float64 shortest-round-trip formatter (Ryu d2s) in pure x86-64 FASM.

Zero CRT / zero libm dependency. Matches CPython `str(float)` identically across
normal, subnormal, boundary, tie-breaking, and special (`nan`, `inf`, `-inf`, `-0.0`) values.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Literal

if TYPE_CHECKING:
    from pyfasmc.backend.emitter import AsmEmitter

_DOUBLE_POW5_INV_BITCOUNT = 125
_DOUBLE_POW5_BITCOUNT = 125
_POW5_INV_COUNT = 292
_POW5_FWD_COUNT = 326
_MASK64 = (1 << 64) - 1


def _build_pow5_inv_table() -> tuple[tuple[int, int], ...]:
    out: list[tuple[int, int]] = []
    for i in range(_POW5_INV_COUNT):
        p5 = 5**i
        bl = p5.bit_length()
        val = (1 << (bl - 1 + _DOUBLE_POW5_INV_BITCOUNT)) // p5 + 1
        out.append((val & _MASK64, val >> 64))
    return tuple(out)


def _build_pow5_fwd_table() -> tuple[tuple[int, int], ...]:
    out: list[tuple[int, int]] = []
    for i in range(_POW5_FWD_COUNT):
        p5 = 5**i
        bl = p5.bit_length()
        sh = bl - _DOUBLE_POW5_BITCOUNT
        val = (p5 >> sh) if sh >= 0 else (p5 << (-sh))
        out.append((val & _MASK64, val >> 64))
    return tuple(out)


POW5_INV_SPLIT: tuple[tuple[int, int], ...] = _build_pow5_inv_table()
POW5_FWD_SPLIT: tuple[tuple[int, int], ...] = _build_pow5_fwd_table()


def emit_ryu_pow5_inv(em: AsmEmitter) -> None:
    """Emit `_rt_ryu_pow5_inv` table (292 x 128-bit `[lo, hi]` qword pairs)."""
    em.raw_line("_rt_ryu_pow5_inv:")
    for lo, hi in POW5_INV_SPLIT:
        em.raw_line(f"    dq 0{lo:016X}h, 0{hi:016X}h")


def emit_ryu_pow5_fwd(em: AsmEmitter) -> None:
    """Emit `_rt_ryu_pow5_fwd` table (326 x 128-bit `[lo, hi]` qword pairs)."""
    em.raw_line("_rt_ryu_pow5_fwd:")
    for lo, hi in POW5_FWD_SPLIT:
        em.raw_line(f"    dq 0{lo:016X}h, 0{hi:016X}h")


def _emit_mul_shift(
    em: AsmEmitter,
    m_off: str,
    pair_reg: str,
    shift_reg: str,
    dst_off: str,
) -> None:
    # Computes ((m * pair_lo) >> 64 + m * pair_hi) >> (shift - 64).
    # Preconditions: shift in [118, 125], so cl = shift - 64 in [54, 61].
    # Clobbers: rax, rdx, rcx, r8, r9.
    em.emit("mov", "rax", m_off)
    em.emit("mul", f"qword [{pair_reg}]")
    em.emit("mov", "r8", "rdx")          # b0 >> 64
    em.emit("mov", "rax", m_off)
    em.emit("mul", f"qword [{pair_reg} + 8]")
    em.emit("add", "rax", "r8")
    em.emit("adc", "rdx", "0")
    em.emit("mov", "rcx", shift_reg)
    em.emit("sub", "ecx", "64")
    em.emit("shrd", "rax", "rdx", "cl")
    em.emit("mov", dst_off, "rax")


def emit_rt_float_to_str(
    em: AsmEmitter, *, target: Literal["win64", "linux64"]
) -> None:
    """Emit `_rt_float_to_str(xmm0=double) -> rax=cstr` using exact Ryu d2s."""
    em.blank()
    em.label("_rt_float_to_str")
    # Frame layout relative to rbp (saved rbx, rsi, rdi, r12..r15 = 56B, sub rsp 152B -> aligned):
    #   [rbp -  64] = sign (0/1)
    #   [rbp -  72] = accept_bounds (0/1)
    #   [rbp -  80] = mm_shift (0/1)
    #   [rbp -  88] = mv
    #   [rbp -  96] = mp
    #   [rbp - 104] = mm
    #   [rbp - 112] = e10 (signed qword)
    #   [rbp - 120] = vr
    #   [rbp - 128] = vp
    #   [rbp - 136] = vm
    #   [rbp - 144] = vr_tz (0/1)
    #   [rbp - 152] = vm_tz (0/1)
    #   [rbp - 160] = last_removed (0..9)
    #   [rbp - 168] = removed
    #   [rbp - 176] = round_up (0/1)
    #   [rbp - 208 .. rbp - 177] = 32-byte scratch digit buffer (ASCII digits, MSB first)
    with em.indented():
        em.emit("push", "rbp")
        em.emit("mov", "rbp", "rsp")
        em.emit("push", "rbx")
        em.emit("push", "rsi")
        em.emit("push", "rdi")
        em.emit("push", "r12")
        em.emit("push", "r13")
        em.emit("push", "r14")
        em.emit("push", "r15")
        em.emit("sub", "rsp", "152")  # total = 56 + 152 = 208 (multiple of 16)

        # Extract IEEE-754 bits
        em.emit("movq", "rax", "xmm0")
        em.emit("mov", "r12", "rax")
        em.emit("shr", "r12", "63")
        em.emit("mov", "[rbp - 64]", "r12")      # sign
        em.emit("mov", "rcx", "rax")
        em.emit("shr", "rcx", "52")
        em.emit("and", "ecx", "07FFh")           # ieee_exp
        em.emit("mov", "rdx", "000FFFFFFFFFFFFFh")
        em.emit("and", "rdx", "rax")             # ieee_mant

        # Special values: inf / nan
        em.emit("cmp", "ecx", "07FFh")
        em.emit("jne", ".not_special")
        em.emit("test", "rdx", "rdx")
        em.emit("jz", ".is_inf")
        em.emit("mov", "rax", "_rt_str_nan")
        em.emit("jmp", ".done")
        em.raw_line(".is_inf:")
        em.emit("test", "r12", "r12")
        em.emit("jz", ".pos_inf")
        em.emit("mov", "rax", "_rt_str_ninf")
        em.emit("jmp", ".done")
        em.raw_line(".pos_inf:")
        em.emit("mov", "rax", "_rt_str_inf")
        em.emit("jmp", ".done")

        # Zero check (+0.0 / -0.0)
        em.raw_line(".not_special:")
        em.emit("mov", "rax", "rcx")
        em.emit("or", "rax", "rdx")
        em.emit("jnz", ".non_zero")
        em.emit("test", "r12", "r12")
        em.emit("jz", ".pos_zero")
        em.emit("mov", "rax", "_rt_str_neg_zero")
        em.emit("jmp", ".done")
        em.raw_line(".pos_zero:")
        em.emit("mov", "rax", "_rt_str_zero_flt")
        em.emit("jmp", ".done")

        # Compute (m2 -> r13, e2 -> r14)
        em.raw_line(".non_zero:")
        em.emit("test", "ecx", "ecx")
        em.emit("jnz", ".normal")
        em.emit("mov", "r14", "-1076")           # 1 - 1023 - 52 - 2
        em.emit("mov", "r13", "rdx")
        em.emit("jmp", ".have_me")
        em.raw_line(".normal:")
        em.emit("movsxd", "r14", "ecx")
        em.emit("sub", "r14", "1077")            # ieee_exp - 1023 - 52 - 2
        em.emit("mov", "r13", "0010000000000000h")
        em.emit("or", "r13", "rdx")
        em.raw_line(".have_me:")

        # accept_bounds = (m2 & 1) == 0
        em.emit("mov", "rax", "r13")
        em.emit("and", "eax", "1")
        em.emit("xor", "eax", "1")
        em.emit("mov", "[rbp - 72]", "rax")

        # mm_shift = (ieee_mant != 0 or ieee_exp <= 1) ? 1 : 0
        em.emit("xor", "eax", "eax")
        em.emit("test", "rdx", "rdx")
        em.emit("jnz", ".mm1")
        em.emit("cmp", "ecx", "1")
        em.emit("jbe", ".mm1")
        em.emit("jmp", ".mm_st")
        em.raw_line(".mm1:")
        em.emit("mov", "eax", "1")
        em.raw_line(".mm_st:")
        em.emit("mov", "[rbp - 80]", "rax")

        # mv = 4 * m2, mp = mv + 2, mm = mv - 1 - mm_shift
        em.emit("lea", "rbx", "[r13 * 4]")
        em.emit("mov", "[rbp - 88]", "rbx")
        em.emit("lea", "rdi", "[rbx + 2]")
        em.emit("mov", "[rbp - 96]", "rdi")
        em.emit("sub", "rbx", "1")
        em.emit("sub", "rbx", "rax")
        em.emit("mov", "[rbp - 104]", "rbx")

        em.emit("mov", "qword [rbp - 144]", "0")  # vr_tz
        em.emit("mov", "qword [rbp - 152]", "0")  # vm_tz
        em.emit("mov", "qword [rbp - 160]", "0")  # last_removed

        # Branch on e2 >= 0
        em.emit("test", "r14", "r14")
        em.emit("js", ".e2_neg")

        # --- e2 >= 0 ---
        # q = max(0, ((e2 * 78913) >> 18) - 1)
        em.emit("mov", "rax", "r14")
        em.emit("imul", "rax", "78913")
        em.emit("sar", "rax", "18")
        em.emit("dec", "rax")
        em.emit("test", "rax", "rax")
        em.emit("jns", ".qp_ok")
        em.emit("xor", "eax", "eax")
        em.raw_line(".qp_ok:")
        em.emit("mov", "r15", "rax")             # q
        em.emit("mov", "[rbp - 112]", "r15")     # e10 = q
        # k = 125 + (((q * 1217359) >> 19) + 1) - 1 = 125 + ((q * 1217359) >> 19)
        em.emit("mov", "rax", "r15")
        em.emit("imul", "rax", "1217359")
        em.emit("sar", "rax", "19")
        em.emit("add", "rax", "125")
        # j = -e2 + q + k
        em.emit("mov", "r11", "rax")
        em.emit("add", "r11", "r15")
        em.emit("sub", "r11", "r14")             # j in [118, 125]
        # pair_reg = &_rt_ryu_pow5_inv[q] (16 bytes per entry)
        em.emit("mov", "rax", "r15")
        em.emit("shl", "rax", "4")
        em.emit("lea", "r10", "[_rt_ryu_pow5_inv + rax]")
        _emit_mul_shift(em, "[rbp - 88]", "r10", "r11", "[rbp - 120]")
        _emit_mul_shift(em, "[rbp - 96]", "r10", "r11", "[rbp - 128]")
        _emit_mul_shift(em, "[rbp - 104]", "r10", "r11", "[rbp - 136]")

        # Trailing zero checks for q <= 21 (matching Ryu: require mv % 5 == 0 first!)
        em.emit("cmp", "r15", "21")
        em.emit("ja", ".trim")
        em.emit("mov", "r8d", "5")
        em.emit("mov", "rax", "[rbp - 88]")
        em.emit("xor", "edx", "edx")
        em.emit("div", "r8")
        em.emit("test", "rdx", "rdx")
        em.emit("jnz", ".p5_mv_no")
        # mv is divisible by 5; check multiple_of_power_of_5(mv, q)
        em.emit("mov", "rax", "[rbp - 88]")
        em.emit("mov", "rcx", "r15")
        em.raw_line(".p5_mv:")
        em.emit("test", "rcx", "rcx")
        em.emit("jz", ".p5_mv_yes")
        em.emit("xor", "edx", "edx")
        em.emit("div", "r8")
        em.emit("test", "rdx", "rdx")
        em.emit("jnz", ".p5_mv_no")
        em.emit("dec", "rcx")
        em.emit("jmp", ".p5_mv")
        em.raw_line(".p5_mv_yes:")
        em.emit("mov", "qword [rbp - 144]", "1")
        em.emit("jmp", ".trim")
        em.raw_line(".p5_mv_no:")
        # elif accept_bounds: vm_tz = multiple_of_power_of_5(mm, q)
        em.emit("cmp", "qword [rbp - 72]", "0")
        em.emit("je", ".p5_mp")
        em.emit("mov", "rax", "[rbp - 104]")
        em.emit("mov", "rcx", "r15")
        em.raw_line(".p5_mm:")
        em.emit("test", "rcx", "rcx")
        em.emit("jz", ".p5_mm_yes")
        em.emit("xor", "edx", "edx")
        em.emit("div", "r8")
        em.emit("test", "rdx", "rdx")
        em.emit("jnz", ".trim")
        em.emit("dec", "rcx")
        em.emit("jmp", ".p5_mm")
        em.raw_line(".p5_mm_yes:")
        em.emit("mov", "qword [rbp - 152]", "1")
        em.emit("jmp", ".trim")
        # elif multiple_of_power_of_5(mp, q): vp -= 1
        em.raw_line(".p5_mp:")
        em.emit("mov", "rax", "[rbp - 96]")
        em.emit("mov", "rcx", "r15")
        em.raw_line(".p5_mp_l:")
        em.emit("test", "rcx", "rcx")
        em.emit("jz", ".p5_mp_yes")
        em.emit("xor", "edx", "edx")
        em.emit("div", "r8")
        em.emit("test", "rdx", "rdx")
        em.emit("jnz", ".trim")
        em.emit("dec", "rcx")
        em.emit("jmp", ".p5_mp_l")
        em.raw_line(".p5_mp_yes:")
        em.emit("dec", "qword [rbp - 128]")
        em.emit("jmp", ".trim")

        # --- e2 < 0 ---
        em.raw_line(".e2_neg:")
        em.emit("mov", "rax", "r14")
        em.emit("neg", "rax")                    # -e2
        em.emit("mov", "r13", "rax")             # save -e2
        em.emit("imul", "rax", "732923")
        em.emit("sar", "rax", "20")
        em.emit("dec", "rax")
        em.emit("test", "rax", "rax")
        em.emit("jns", ".qn_ok")
        em.emit("xor", "eax", "eax")
        em.raw_line(".qn_ok:")
        em.emit("mov", "r15", "rax")             # q
        # e10 = q + e2
        em.emit("mov", "rax", "r15")
        em.emit("add", "rax", "r14")
        em.emit("mov", "[rbp - 112]", "rax")
        # i = (-e2) - q
        em.emit("mov", "rsi", "r13")
        em.emit("sub", "rsi", "r15")             # i in [0, 325]
        # k = (((i * 1217359) >> 19) + 1) - 125 = ((i * 1217359) >> 19) - 124
        em.emit("mov", "rax", "rsi")
        em.emit("imul", "rax", "1217359")
        em.emit("sar", "rax", "19")
        em.emit("sub", "rax", "124")
        # j = q - k
        em.emit("mov", "r11", "r15")
        em.emit("sub", "r11", "rax")             # j in [118, 125]
        em.emit("mov", "rax", "rsi")
        em.emit("shl", "rax", "4")
        em.emit("lea", "r10", "[_rt_ryu_pow5_fwd + rax]")
        _emit_mul_shift(em, "[rbp - 88]", "r10", "r11", "[rbp - 120]")
        _emit_mul_shift(em, "[rbp - 96]", "r10", "r11", "[rbp - 128]")
        _emit_mul_shift(em, "[rbp - 104]", "r10", "r11", "[rbp - 136]")

        em.emit("cmp", "r15", "1")
        em.emit("ja", ".neg_p2")
        em.emit("mov", "qword [rbp - 144]", "1")
        em.emit("cmp", "qword [rbp - 72]", "0")
        em.emit("je", ".neg_dec_vp")
        em.emit("mov", "rax", "[rbp - 80]")
        em.emit("mov", "[rbp - 152]", "rax")
        em.emit("jmp", ".trim")
        em.raw_line(".neg_dec_vp:")
        em.emit("dec", "qword [rbp - 128]")
        em.emit("jmp", ".trim")
        em.raw_line(".neg_p2:")
        em.emit("cmp", "r15", "63")
        em.emit("jae", ".trim")
        em.emit("mov", "ecx", "r15d")
        em.emit("mov", "rax", "1")
        em.emit("shl", "rax", "cl")
        em.emit("dec", "rax")
        em.emit("test", "[rbp - 88]", "rax")
        em.emit("jnz", ".trim")
        em.emit("mov", "qword [rbp - 144]", "1")

        # --- Shortest decimal trimming ---
        em.raw_line(".trim:")
        em.emit("mov", "r12", "[rbp - 120]")     # vr
        em.emit("mov", "r13", "[rbp - 128]")     # vp
        em.emit("mov", "r14", "[rbp - 136]")     # vm
        em.emit("xor", "r15d", "r15d")           # removed = 0
        em.emit("mov", "rdi", "[rbp - 144]")     # vr_tz
        em.emit("mov", "rsi", "[rbp - 152]")     # vm_tz
        em.emit("xor", "ebx", "ebx")             # last_removed = 0

        em.emit("mov", "rax", "rdi")
        em.emit("or", "rax", "rsi")
        em.emit("jz", ".fast_trim")

        # Exact trailing-zero path
        em.emit("mov", "r8d", "10")
        em.raw_line(".tz_loop:")
        em.emit("xor", "edx", "edx")
        em.emit("mov", "rax", "r13")
        em.emit("div", "r8")
        em.emit("mov", "r9", "rax")              # vp_d
        em.emit("xor", "edx", "edx")
        em.emit("mov", "rax", "r14")
        em.emit("div", "r8")                     # vm_d = rax, vm_m = rdx
        em.emit("cmp", "r9", "rax")
        em.emit("jbe", ".tz_after1")
        em.emit("mov", "r10", "rax")             # save vm_d
        em.emit("test", "rdx", "rdx")
        em.emit("jz", ".tz_vm_ok")
        em.emit("xor", "esi", "esi")
        em.raw_line(".tz_vm_ok:")
        em.emit("test", "rbx", "rbx")
        em.emit("jz", ".tz_vr_ok")
        em.emit("xor", "edi", "edi")
        em.raw_line(".tz_vr_ok:")
        em.emit("xor", "edx", "edx")
        em.emit("mov", "rax", "r12")
        em.emit("div", "r8")                     # vr_d = rax, vr_m = rdx
        em.emit("mov", "rbx", "rdx")             # last_removed = vr_m
        em.emit("mov", "r12", "rax")
        em.emit("mov", "r13", "r9")
        em.emit("mov", "r14", "r10")
        em.emit("inc", "r15")
        em.emit("jmp", ".tz_loop")

        em.raw_line(".tz_after1:")
        em.emit("test", "rsi", "rsi")
        em.emit("jz", ".tz_round")
        em.raw_line(".tz_vm_loop:")
        em.emit("xor", "edx", "edx")
        em.emit("mov", "rax", "r14")
        em.emit("div", "r8")
        em.emit("test", "rdx", "rdx")
        em.emit("jnz", ".tz_round")
        em.emit("mov", "r14", "rax")             # vm = vm_d
        em.emit("xor", "edx", "edx")
        em.emit("mov", "rax", "r13")
        em.emit("div", "r8")
        em.emit("mov", "r13", "rax")             # vp = vp_d
        em.emit("test", "rbx", "rbx")
        em.emit("jz", ".tz_vr_ok2")
        em.emit("xor", "edi", "edi")
        em.raw_line(".tz_vr_ok2:")
        em.emit("xor", "edx", "edx")
        em.emit("mov", "rax", "r12")
        em.emit("div", "r8")
        em.emit("mov", "rbx", "rdx")
        em.emit("mov", "r12", "rax")
        em.emit("inc", "r15")
        em.emit("jmp", ".tz_vm_loop")

        em.raw_line(".tz_round:")
        # if vr_tz and last_removed == 5 and (vr & 1) == 0: last_removed = 4
        em.emit("test", "rdi", "rdi")
        em.emit("jz", ".tz_chk_inc")
        em.emit("cmp", "rbx", "5")
        em.emit("jne", ".tz_chk_inc")
        em.emit("test", "r12b", "1")
        em.emit("jnz", ".tz_chk_inc")
        em.emit("mov", "ebx", "4")
        em.raw_line(".tz_chk_inc:")
        # inc if last_removed >= 5 or (vr == vm and (not accept_bounds or not vm_tz))
        em.emit("cmp", "rbx", "5")
        em.emit("jae", ".do_inc")
        em.emit("cmp", "r12", "r14")
        em.emit("jne", ".have_out")
        em.emit("cmp", "qword [rbp - 72]", "0")
        em.emit("je", ".do_inc")
        em.emit("test", "rsi", "rsi")
        em.emit("jz", ".do_inc")
        em.emit("jmp", ".have_out")

        # Fast path (neither vm_tz nor vr_tz)
        em.raw_line(".fast_trim:")
        em.emit("xor", "ebx", "ebx")             # round_up = 0
        em.emit("mov", "r8d", "100")
        em.emit("xor", "edx", "edx")
        em.emit("mov", "rax", "r13")
        em.emit("div", "r8")
        em.emit("mov", "r9", "rax")              # vp_d
        em.emit("xor", "edx", "edx")
        em.emit("mov", "rax", "r14")
        em.emit("div", "r8")                     # vm_d
        em.emit("cmp", "r9", "rax")
        em.emit("jbe", ".fast_10")
        em.emit("mov", "r14", "rax")
        em.emit("mov", "r13", "r9")
        em.emit("xor", "edx", "edx")
        em.emit("mov", "rax", "r12")
        em.emit("div", "r8")
        em.emit("mov", "r12", "rax")
        em.emit("cmp", "rdx", "50")
        em.emit("setae", "bl")
        em.emit("movzx", "ebx", "bl")
        em.emit("add", "r15", "2")
        em.raw_line(".fast_10:")
        em.emit("mov", "r8d", "10")
        em.raw_line(".fast_loop:")
        em.emit("xor", "edx", "edx")
        em.emit("mov", "rax", "r13")
        em.emit("div", "r8")
        em.emit("mov", "r9", "rax")
        em.emit("xor", "edx", "edx")
        em.emit("mov", "rax", "r14")
        em.emit("div", "r8")
        em.emit("cmp", "r9", "rax")
        em.emit("jbe", ".fast_round")
        em.emit("mov", "r14", "rax")
        em.emit("mov", "r13", "r9")
        em.emit("xor", "edx", "edx")
        em.emit("mov", "rax", "r12")
        em.emit("div", "r8")
        em.emit("mov", "r12", "rax")
        em.emit("cmp", "rdx", "5")
        em.emit("setae", "bl")
        em.emit("movzx", "ebx", "bl")
        em.emit("inc", "r15")
        em.emit("jmp", ".fast_loop")
        em.raw_line(".fast_round:")
        em.emit("cmp", "r12", "r14")
        em.emit("je", ".do_inc")
        em.emit("test", "ebx", "ebx")
        em.emit("jz", ".have_out")

        em.raw_line(".do_inc:")
        em.emit("inc", "r12")

        # --- Convert output (r12) to ASCII digits in [rbp - 208 .. rbp - 177] ---
        em.raw_line(".have_out:")
        em.emit("mov", "r13", "[rbp - 112]")
        em.emit("add", "r13", "r15")             # exp10 = e10 + removed
        em.emit("lea", "r8", "[rbp - 176]")
        em.emit("mov", "r9", "r8")
        em.emit("mov", "rax", "r12")
        em.emit("mov", "ecx", "10")
        em.raw_line(".dloop:")
        em.emit("xor", "edx", "edx")
        em.emit("div", "rcx")
        em.emit("add", "dl", "'0'")
        em.emit("dec", "r8")
        em.emit("mov", "[r8]", "dl")
        em.emit("test", "rax", "rax")
        em.emit("jnz", ".dloop")
        em.emit("mov", "r14", "r9")
        em.emit("sub", "r14", "r8")              # ndig = r9 - r8 (1..17)
        em.emit("mov", "r15", "r13")
        em.emit("add", "r15", "r14")
        em.emit("dec", "r15")                    # sci_exp = exp10 + ndig - 1
        em.emit("mov", "r12", "r8")              # digits_ptr (preserve across _rt_alloc)
        em.emit("mov", "[rbp - 168]", "r12")
        em.emit("mov", "[rbp - 160]", "r14")
        em.emit("mov", "[rbp - 152]", "r15")

        # Allocate 32-byte result string
        if target == "win64":
            em.emit("mov", "ecx", "32")
        else:
            em.emit("mov", "edi", "32")
        em.emit("call", "_rt_alloc")
        em.emit("mov", "rdi", "rax")             # base ptr (return value)
        em.emit("mov", "rsi", "rax")             # write cursor
        em.emit("mov", "r12", "[rbp - 168]")     # digits_ptr
        em.emit("mov", "r14", "[rbp - 160]")     # ndig
        em.emit("mov", "r15", "[rbp - 152]")     # sci_exp

        # Leading minus if sign != 0
        em.emit("cmp", "qword [rbp - 64]", "0")
        em.emit("je", ".fmt_pick")
        em.emit("mov", "byte [rsi]", "'-'")
        em.emit("inc", "rsi")

        # Fixed-point iff -4 <= sci_exp < 16
        em.raw_line(".fmt_pick:")
        em.emit("cmp", "r15", "-4")
        em.emit("jl", ".fmt_sci")
        em.emit("cmp", "r15", "16")
        em.emit("jge", ".fmt_sci")

        # --- Fixed-point formatting ---
        em.emit("test", "r15", "r15")
        em.emit("js", ".fix_lt1")

        # sci_exp >= 0: int_len = sci_exp + 1
        em.emit("lea", "rbx", "[r15 + 1]")
        em.emit("cmp", "rbx", "r14")
        em.emit("jb", ".fix_split")
        # int_len >= ndig: emit all ndig digits, (int_len - ndig) zeros, ".0"
        em.emit("mov", "rcx", "r14")
        em.raw_line(".fx1:")
        em.emit("mov", "al", "[r12]")
        em.emit("mov", "[rsi]", "al")
        em.emit("inc", "r12")
        em.emit("inc", "rsi")
        em.emit("dec", "rcx")
        em.emit("jnz", ".fx1")
        em.emit("mov", "rcx", "rbx")
        em.emit("sub", "rcx", "r14")
        em.emit("jz", ".fx_dot0")
        em.raw_line(".fx_z:")
        em.emit("mov", "byte [rsi]", "'0'")
        em.emit("inc", "rsi")
        em.emit("dec", "rcx")
        em.emit("jnz", ".fx_z")
        em.raw_line(".fx_dot0:")
        em.emit("mov", "byte [rsi]", "'.'")
        em.emit("mov", "byte [rsi + 1]", "'0'")
        em.emit("add", "rsi", "2")
        em.emit("jmp", ".nul")

        # int_len < ndig: digits[:int_len] + "." + digits[int_len:]
        em.raw_line(".fix_split:")
        em.emit("mov", "rcx", "rbx")
        em.raw_line(".fx2:")
        em.emit("mov", "al", "[r12]")
        em.emit("mov", "[rsi]", "al")
        em.emit("inc", "r12")
        em.emit("inc", "rsi")
        em.emit("dec", "rcx")
        em.emit("jnz", ".fx2")
        em.emit("mov", "byte [rsi]", "'.'")
        em.emit("inc", "rsi")
        em.emit("mov", "rcx", "r14")
        em.emit("sub", "rcx", "rbx")
        em.raw_line(".fx3:")
        em.emit("mov", "al", "[r12]")
        em.emit("mov", "[rsi]", "al")
        em.emit("inc", "r12")
        em.emit("inc", "rsi")
        em.emit("dec", "rcx")
        em.emit("jnz", ".fx3")
        em.emit("jmp", ".nul")

        # -4 <= sci_exp < 0: "0." + (-sci_exp - 1)*"0" + digits
        em.raw_line(".fix_lt1:")
        em.emit("mov", "byte [rsi]", "'0'")
        em.emit("mov", "byte [rsi + 1]", "'.'")
        em.emit("add", "rsi", "2")
        em.emit("mov", "rcx", "r15")
        em.emit("neg", "rcx")
        em.emit("dec", "rcx")
        em.emit("jz", ".fx_d_cp")
        em.raw_line(".fx_lz:")
        em.emit("mov", "byte [rsi]", "'0'")
        em.emit("inc", "rsi")
        em.emit("dec", "rcx")
        em.emit("jnz", ".fx_lz")
        em.raw_line(".fx_d_cp:")
        em.emit("mov", "rcx", "r14")
        em.raw_line(".fx4:")
        em.emit("mov", "al", "[r12]")
        em.emit("mov", "[rsi]", "al")
        em.emit("inc", "r12")
        em.emit("inc", "rsi")
        em.emit("dec", "rcx")
        em.emit("jnz", ".fx4")
        em.emit("jmp", ".nul")

        # --- Scientific notation ---
        em.raw_line(".fmt_sci:")
        em.emit("mov", "al", "[r12]")
        em.emit("mov", "[rsi]", "al")
        em.emit("inc", "r12")
        em.emit("inc", "rsi")
        em.emit("cmp", "r14", "1")
        em.emit("jbe", ".sci_exp")
        em.emit("mov", "byte [rsi]", "'.'")
        em.emit("inc", "rsi")
        em.emit("lea", "rcx", "[r14 - 1]")
        em.raw_line(".sc_m:")
        em.emit("mov", "al", "[r12]")
        em.emit("mov", "[rsi]", "al")
        em.emit("inc", "r12")
        em.emit("inc", "rsi")
        em.emit("dec", "rcx")
        em.emit("jnz", ".sc_m")
        em.raw_line(".sci_exp:")
        em.emit("mov", "byte [rsi]", "'e'")
        em.emit("inc", "rsi")
        em.emit("test", "r15", "r15")
        em.emit("js", ".sc_neg")
        em.emit("mov", "byte [rsi]", "'+'")
        em.emit("jmp", ".sc_ed")
        em.raw_line(".sc_neg:")
        em.emit("mov", "byte [rsi]", "'-'")
        em.emit("neg", "r15")
        em.raw_line(".sc_ed:")
        em.emit("inc", "rsi")
        em.emit("lea", "r8", "[rbp - 176]")
        em.emit("mov", "r9", "r8")
        em.emit("mov", "rax", "r15")
        em.emit("mov", "ecx", "10")
        em.raw_line(".sc_el:")
        em.emit("xor", "edx", "edx")
        em.emit("div", "rcx")
        em.emit("add", "dl", "'0'")
        em.emit("dec", "r8")
        em.emit("mov", "[r8]", "dl")
        em.emit("test", "rax", "rax")
        em.emit("jnz", ".sc_el")
        em.emit("mov", "rax", "r9")
        em.emit("sub", "rax", "r8")
        em.emit("cmp", "rax", "1")
        em.emit("jne", ".sc_ec")
        em.emit("mov", "byte [rsi]", "'0'")
        em.emit("inc", "rsi")
        em.raw_line(".sc_ec:")
        em.emit("cmp", "r8", "r9")
        em.emit("je", ".nul")
        em.emit("mov", "al", "[r8]")
        em.emit("mov", "[rsi]", "al")
        em.emit("inc", "r8")
        em.emit("inc", "rsi")
        em.emit("jmp", ".sc_ec")

        em.raw_line(".nul:")
        em.emit("mov", "byte [rsi]", "0")
        em.emit("mov", "rax", "rdi")
        em.raw_line(".done:")
        em.emit("add", "rsp", "152")
        em.emit("pop", "r15")
        em.emit("pop", "r14")
        em.emit("pop", "r13")
        em.emit("pop", "r12")
        em.emit("pop", "rdi")
        em.emit("pop", "rsi")
        em.emit("pop", "rbx")
        em.emit("pop", "rbp")
        em.emit("ret")
