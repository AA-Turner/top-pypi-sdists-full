"""Stage-12b Linux64 headless surface helpers (alpha blit, rounded rect, circle alpha)."""

from __future__ import annotations

from pyfasmc.backend.emitter import AsmEmitter


def _fn(em: AsmEmitter, name: str) -> None:
    em.blank()
    em.label(name)


def rt_pg_blit_sysv(em: AsmEmitter) -> None:
    # rdi=dst, rsi=src, rdx=dxPos, rcx=dyPos, r8=surfAlpha
    _fn(em, "_rt_pg_blit")
    with em.indented():
        em.emit("push", "rbx")
        em.emit("push", "r12")
        em.emit("push", "r13")
        em.emit("push", "r14")
        em.emit("push", "r15")
        em.emit("sub", "rsp", "24")  # [rsp]=sy, [rsp+8]=sw, [rsp+16]=effAlpha
        em.emit("and", "r8d", "255")
        em.emit("test", "r8d", "r8d")
        em.emit("jz", ".done")
        em.emit("mov", "[rsp + 16]", "r8")
        em.emit("mov", "r12", "[rdi + 16]")  # pDst
        em.emit("mov", "r13", "[rdi]")       # dw
        em.emit("mov", "r14", "[rdi + 8]")   # dh
        em.emit("mov", "r15", "[rsi + 16]")  # pSrc
        em.emit("mov", "rax", "[rsi]")       # sw
        em.emit("mov", "[rsp + 8]", "rax")
        em.emit("mov", "rbx", "[rsi + 8]")   # sh
        em.emit("xor", "r9d", "r9d")         # sy = 0
        em.raw_line(".yloop:")
        em.emit("cmp", "r9", "rbx")
        em.emit("jge", ".done")
        em.emit("mov", "r10", "rcx")
        em.emit("add", "r10", "r9")          # py = dy + sy
        em.emit("test", "r10", "r10")
        em.emit("jl", ".ynext")
        em.emit("cmp", "r10", "r14")
        em.emit("jge", ".ynext")
        em.emit("mov", "[rsp]", "r9")
        em.emit("xor", "r11d", "r11d")       # sx = 0
        em.raw_line(".xloop:")
        em.emit("cmp", "r11", "[rsp + 8]")
        em.emit("jge", ".xend")
        em.emit("mov", "rax", "rdx")
        em.emit("add", "rax", "r11")         # px = dx + sx
        em.emit("test", "rax", "rax")
        em.emit("jl", ".xnext")
        em.emit("cmp", "rax", "r13")
        em.emit("jge", ".xnext")
        em.emit("push", "rdx")
        em.emit("push", "rcx")
        em.emit("push", "rax")
        em.emit("mov", "rax", "[rsp + 24]")  # sy
        em.emit("imul", "rax", "[rsp + 32]") # sy * sw
        em.emit("add", "rax", "r11")
        em.emit("mov", "r8d", "[r15 + rax * 4]")  # src BGRA
        em.emit("mov", "eax", "r8d")
        em.emit("shr", "eax", "24")
        em.emit("imul", "rax", "[rsp + 40]") # srcA * effAlpha
        em.emit("mov", "rcx", "rax")
        em.emit("shr", "rcx", "8")
        em.emit("lea", "eax", "[eax + ecx + 1]")
        em.emit("shr", "eax", "8")
        em.emit("test", "eax", "eax")
        em.emit("jz", ".skip_px")
        em.emit("mov", "r9d", "eax")         # effA
        em.emit("pop", "rax")                # px
        em.emit("imul", "r10", "r13")
        em.emit("add", "r10", "rax")
        em.emit("lea", "rcx", "[r12 + r10 * 4]")
        em.emit("cmp", "r9d", "255")
        em.emit("jne", ".blend_px")
        em.emit("or", "r8d", "0FF000000h")
        em.emit("mov", "[rcx]", "r8d")
        em.emit("jmp", ".pop_dc")
        em.raw_line(".blend_px:")
        em.emit("push", "rsi")
        em.emit("push", "rdi")
        em.emit("mov", "esi", "[rcx]")       # dst BGRA
        em.emit("mov", "edi", "255")
        em.emit("sub", "edi", "r9d")         # invA
        em.emit("movzx", "eax", "r8b")
        em.emit("imul", "eax", "r9d")
        em.emit("movzx", "edx", "sil")
        em.emit("imul", "edx", "edi")
        em.emit("add", "eax", "edx")
        em.emit("mov", "edx", "eax")
        em.emit("shr", "edx", "8")
        em.emit("lea", "eax", "[eax + edx + 1]")
        em.emit("shr", "eax", "8")
        em.emit("mov", "r10d", "eax")
        # G
        em.emit("mov", "eax", "r8d")
        em.emit("shr", "eax", "8")
        em.emit("and", "eax", "255")
        em.emit("imul", "eax", "r9d")
        em.emit("mov", "edx", "esi")
        em.emit("shr", "edx", "8")
        em.emit("and", "edx", "255")
        em.emit("imul", "edx", "edi")
        em.emit("add", "eax", "edx")
        em.emit("mov", "edx", "eax")
        em.emit("shr", "edx", "8")
        em.emit("lea", "eax", "[eax + edx + 1]")
        em.emit("shr", "eax", "8")
        em.emit("shl", "eax", "8")
        em.emit("or", "r10d", "eax")
        # R
        em.emit("mov", "eax", "r8d")
        em.emit("shr", "eax", "16")
        em.emit("and", "eax", "255")
        em.emit("imul", "eax", "r9d")
        em.emit("mov", "edx", "esi")
        em.emit("shr", "edx", "16")
        em.emit("and", "edx", "255")
        em.emit("imul", "edx", "edi")
        em.emit("add", "eax", "edx")
        em.emit("mov", "edx", "eax")
        em.emit("shr", "edx", "8")
        em.emit("lea", "eax", "[eax + edx + 1]")
        em.emit("shr", "eax", "8")
        em.emit("shl", "eax", "16")
        em.emit("or", "r10d", "eax")
        em.emit("or", "r10d", "0FF000000h")
        em.emit("mov", "[rcx]", "r10d")
        em.emit("pop", "rdi")
        em.emit("pop", "rsi")
        em.emit("jmp", ".pop_dc")
        em.raw_line(".skip_px:")
        em.emit("pop", "rax")
        em.raw_line(".pop_dc:")
        em.emit("pop", "rcx")
        em.emit("pop", "rdx")
        em.emit("mov", "r9", "[rsp]")
        em.emit("mov", "r10", "rcx")
        em.emit("add", "r10", "r9")
        em.raw_line(".xnext:")
        em.emit("inc", "r11")
        em.emit("jmp", ".xloop")
        em.raw_line(".xend:")
        em.emit("mov", "r9", "[rsp]")
        em.raw_line(".ynext:")
        em.emit("inc", "r9")
        em.emit("jmp", ".yloop")
        em.raw_line(".done:")
        em.emit("add", "rsp", "24")
        em.emit("pop", "r15")
        em.emit("pop", "r14")
        em.emit("pop", "r13")
        em.emit("pop", "r12")
        em.emit("pop", "rbx")
        em.emit("ret")


def rt_pg_draw_rect_ex_sysv(em: AsmEmitter) -> None:
    # rdi=surf, rsi=x, rdx=y, rcx=w, r8=h, r9=color, [rsp+8]=bw, [rsp+16]=br
    # Simple headless filled/stroked rect forwarding cleanly to _rt_pg_draw_rect for bw<=0
    _fn(em, "_rt_pg_draw_rect_ex")
    with em.indented():
        em.emit("mov", "rax", "[rsp + 8]")   # bw
        em.emit("test", "rax", "rax")
        em.emit("jg", ".stroke")
        em.emit("jmp", "_rt_pg_draw_rect")
        em.raw_line(".stroke:")
        em.emit("push", "rbp")
        em.emit("mov", "rbp", "rsp")
        em.emit("push", "rbx")
        em.emit("push", "r12")
        em.emit("push", "r13")
        em.emit("push", "r14")
        em.emit("push", "r15")
        em.emit("sub", "rsp", "24")
        em.emit("mov", "r12", "rdi")
        em.emit("mov", "r13", "rsi")
        em.emit("mov", "r14", "rdx")
        em.emit("mov", "r15", "rcx")
        em.emit("mov", "rbx", "r8")
        em.emit("mov", "[rbp - 48]", "r9")   # color
        em.emit("mov", "[rbp - 56]", "rax")  # bw
        # top edge
        em.emit("mov", "r8", "rax")
        em.emit("call", "_rt_pg_draw_rect")
        # bottom edge
        em.emit("mov", "rax", "[rbp - 56]")
        em.emit("mov", "rdi", "r12")
        em.emit("mov", "rsi", "r13")
        em.emit("mov", "rdx", "r14")
        em.emit("add", "rdx", "rbx")
        em.emit("sub", "rdx", "rax")
        em.emit("mov", "rcx", "r15")
        em.emit("mov", "r8", "rax")
        em.emit("mov", "r9", "[rbp - 48]")
        em.emit("call", "_rt_pg_draw_rect")
        # left edge
        em.emit("mov", "rax", "[rbp - 56]")
        em.emit("mov", "rdi", "r12")
        em.emit("mov", "rsi", "r13")
        em.emit("mov", "rdx", "r14")
        em.emit("mov", "rcx", "rax")
        em.emit("mov", "r8", "rbx")
        em.emit("mov", "r9", "[rbp - 48]")
        em.emit("call", "_rt_pg_draw_rect")
        # right edge
        em.emit("mov", "rax", "[rbp - 56]")
        em.emit("mov", "rdi", "r12")
        em.emit("mov", "rsi", "r13")
        em.emit("add", "rsi", "r15")
        em.emit("sub", "rsi", "rax")
        em.emit("mov", "rdx", "r14")
        em.emit("mov", "rcx", "rax")
        em.emit("mov", "r8", "rbx")
        em.emit("mov", "r9", "[rbp - 48]")
        em.emit("call", "_rt_pg_draw_rect")
        em.emit("add", "rsp", "24")
        em.emit("pop", "r15")
        em.emit("pop", "r14")
        em.emit("pop", "r13")
        em.emit("pop", "r12")
        em.emit("pop", "rbx")
        em.emit("pop", "rbp")
        em.emit("ret")


def rt_pg_draw_circle_ex_sysv(em: AsmEmitter) -> None:
    # rdi=surf, rsi=cx, rdx=cy, rcx=rad, r8=color, r9=bw
    _fn(em, "_rt_pg_draw_circle_ex")
    with em.indented():
        em.emit("jmp", "_rt_pg_draw_circle")


def rt_pg_surf_width_sysv(em: AsmEmitter) -> None:
    _fn(em, "_rt_pg_surf_width")
    with em.indented():
        em.emit("mov", "rax", "[rdi]")
        em.emit("ret")


def rt_pg_surf_height_sysv(em: AsmEmitter) -> None:
    _fn(em, "_rt_pg_surf_height")
    with em.indented():
        em.emit("mov", "rax", "[rdi + 8]")
        em.emit("ret")
