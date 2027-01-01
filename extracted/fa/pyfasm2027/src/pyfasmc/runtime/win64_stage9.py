"""Stage-9 Win64 runtime wrappers over sdk/include/numpy_fast.inc and pygame_win64.inc.

NdArrayBox layout (40 bytes):
  [+0]  ndim (qword)
  [+8]  rows (qword)
  [+16] cols (qword)
  [+24] size (qword = rows * cols)
  [+32] data_ptr (qword -> contiguous float64 buffer)

SurfaceBox layout (24 bytes):
  [+0]  width (qword)
  [+8]  height (qword)
  [+16] pixels_ptr (qword -> width * height * 4 BGRA bytes)
"""

from __future__ import annotations

from pyfasmc.backend.emitter import AsmEmitter


def _fn(em: AsmEmitter, name: str) -> None:
    em.blank()
    em.label(name)


def rt_np_alloc_win64(em: AsmEmitter) -> None:
    # rcx=ndim, rdx=rows, r8=cols -> rax=NdArrayBox*
    _fn(em, "_rt_np_alloc")
    with em.indented():
        em.emit("push", "rbp")
        em.emit("mov", "rbp", "rsp")
        em.emit("push", "r12")
        em.emit("push", "r13")
        em.emit("push", "r14")
        em.emit("push", "r15")
        em.emit("sub", "rsp", "40")
        em.emit("mov", "r12", "rcx")
        em.emit("mov", "r13", "rdx")
        em.emit("mov", "r14", "r8")
        em.emit("test", "r13", "r13")
        em.emit("jl", ".bad")
        em.emit("test", "r14", "r14")
        em.emit("jl", ".bad")
        em.emit("mov", "r15", "r13")
        em.emit("imul", "r15", "r14")
        em.emit("mov", "rcx", "40")
        em.emit("call", "_rt_alloc")
        em.emit("mov", "[rax]", "r12")
        em.emit("mov", "[rax + 8]", "r13")
        em.emit("mov", "[rax + 16]", "r14")
        em.emit("mov", "[rax + 24]", "r15")
        em.emit("mov", "r12", "rax")
        em.emit("mov", "rcx", "r15")
        em.emit("shl", "rcx", "3")
        em.emit("call", "_rt_alloc_atomic")
        em.emit("mov", "[r12 + 32]", "rax")
        em.emit("mov", "rax", "r12")
        em.emit("add", "rsp", "40")
        em.emit("pop", "r15")
        em.emit("pop", "r14")
        em.emit("pop", "r13")
        em.emit("pop", "r12")
        em.emit("pop", "rbp")
        em.emit("ret")
        em.raw_line(".bad:")
        em.emit("mov", "rcx", "_rt_err_idx")
        em.emit("mov", "rdx", "7")
        em.emit("call", "_rt_write_err_exit")


def rt_np_fill_win64(em: AsmEmitter) -> None:
    _fn(em, "_rt_np_fill")
    with em.indented():
        em.emit("sub", "rsp", "40")
        em.emit("mov", "r8", "[rcx + 24]")
        em.emit("mov", "rcx", "[rcx + 32]")
        em.emit("movq", "rdx", "xmm1")
        em.emit("call", "FasmVecFillF64")
        em.emit("add", "rsp", "40")
        em.emit("ret")


def rt_np_size_win64(em: AsmEmitter) -> None:
    _fn(em, "_rt_np_size")
    with em.indented():
        em.emit("mov", "rax", "[rcx + 24]")
        em.emit("ret")


def rt_np_rows_win64(em: AsmEmitter) -> None:
    _fn(em, "_rt_np_rows")
    with em.indented():
        em.emit("mov", "rax", "[rcx + 8]")
        em.emit("ret")


def rt_np_cols_win64(em: AsmEmitter) -> None:
    _fn(em, "_rt_np_cols")
    with em.indented():
        em.emit("mov", "rax", "[rcx + 16]")
        em.emit("ret")


def rt_np_get_win64(em: AsmEmitter) -> None:
    _fn(em, "_rt_np_get")
    with em.indented():
        em.emit("sub", "rsp", "40")
        em.emit("mov", "rax", "[rcx + 24]")
        em.emit("test", "rdx", "rdx")
        em.emit("jge", ".chk")
        em.emit("add", "rdx", "rax")
        em.raw_line(".chk:")
        em.emit("test", "rdx", "rdx")
        em.emit("jl", ".oob")
        em.emit("cmp", "rdx", "rax")
        em.emit("jge", ".oob")
        em.emit("mov", "r8", "[rcx + 32]")
        em.emit("movsd", "xmm0", "[r8 + rdx * 8]")
        em.emit("add", "rsp", "40")
        em.emit("ret")
        em.raw_line(".oob:")
        em.emit("mov", "rcx", "_rt_err_idx")
        em.emit("mov", "rdx", "4")
        em.emit("call", "_rt_write_err_exit")


def rt_np_set_win64(em: AsmEmitter) -> None:
    _fn(em, "_rt_np_set")
    with em.indented():
        em.emit("sub", "rsp", "40")
        em.emit("mov", "rax", "[rcx + 24]")
        em.emit("test", "rdx", "rdx")
        em.emit("jge", ".chk")
        em.emit("add", "rdx", "rax")
        em.raw_line(".chk:")
        em.emit("test", "rdx", "rdx")
        em.emit("jl", ".oob")
        em.emit("cmp", "rdx", "rax")
        em.emit("jge", ".oob")
        em.emit("mov", "r8", "[rcx + 32]")
        em.emit("movsd", "[r8 + rdx * 8]", "xmm2")
        em.emit("add", "rsp", "40")
        em.emit("ret")
        em.raw_line(".oob:")
        em.emit("mov", "rcx", "_rt_err_idx")
        em.emit("mov", "rdx", "4")
        em.emit("call", "_rt_write_err_exit")


def rt_np_get2_win64(em: AsmEmitter) -> None:
    # rcx=a, rdx=r, r8=c
    _fn(em, "_rt_np_get2")
    with em.indented():
        em.emit("sub", "rsp", "40")
        em.emit("test", "rdx", "rdx")
        em.emit("jl", ".oob")
        em.emit("cmp", "rdx", "[rcx + 8]")
        em.emit("jge", ".oob")
        em.emit("test", "r8", "r8")
        em.emit("jl", ".oob")
        em.emit("cmp", "r8", "[rcx + 16]")
        em.emit("jge", ".oob")
        em.emit("imul", "rdx", "[rcx + 16]")
        em.emit("add", "rdx", "r8")
        em.emit("mov", "r9", "[rcx + 32]")
        em.emit("movsd", "xmm0", "[r9 + rdx * 8]")
        em.emit("add", "rsp", "40")
        em.emit("ret")
        em.raw_line(".oob:")
        em.emit("mov", "rcx", "_rt_err_idx")
        em.emit("mov", "rdx", "4")
        em.emit("call", "_rt_write_err_exit")


def rt_np_set2_win64(em: AsmEmitter) -> None:
    # rcx=a, rdx=r, r8=c, xmm3=val
    _fn(em, "_rt_np_set2")
    with em.indented():
        em.emit("sub", "rsp", "40")
        em.emit("test", "rdx", "rdx")
        em.emit("jl", ".oob")
        em.emit("cmp", "rdx", "[rcx + 8]")
        em.emit("jge", ".oob")
        em.emit("test", "r8", "r8")
        em.emit("jl", ".oob")
        em.emit("cmp", "r8", "[rcx + 16]")
        em.emit("jge", ".oob")
        em.emit("imul", "rdx", "[rcx + 16]")
        em.emit("add", "rdx", "r8")
        em.emit("mov", "r9", "[rcx + 32]")
        em.emit("movsd", "[r9 + rdx * 8]", "xmm3")
        em.emit("add", "rsp", "40")
        em.emit("ret")
        em.raw_line(".oob:")
        em.emit("mov", "rcx", "_rt_err_idx")
        em.emit("mov", "rdx", "4")
        em.emit("call", "_rt_write_err_exit")


def _emit_np_binop_win64(em: AsmEmitter, name: str, sdk_fn: str) -> None:
    _fn(em, name)
    with em.indented():
        em.emit("push", "r12")
        em.emit("push", "r13")
        em.emit("push", "r14")
        em.emit("sub", "rsp", "40")
        em.emit("mov", "r12", "rcx")
        em.emit("mov", "r13", "rdx")
        em.emit("mov", "rax", "[r12 + 24]")
        em.emit("cmp", "rax", "[r13 + 24]")
        em.emit("jne", ".shape_err")
        em.emit("mov", "rcx", "[r12]")
        em.emit("mov", "rdx", "[r12 + 8]")
        em.emit("mov", "r8", "[r12 + 16]")
        em.emit("call", "_rt_np_alloc")
        em.emit("mov", "r14", "rax")
        em.emit("mov", "rcx", "[r14 + 32]")
        em.emit("mov", "rdx", "[r12 + 32]")
        em.emit("mov", "r8", "[r13 + 32]")
        em.emit("mov", "r9", "[r12 + 24]")
        em.emit("call", sdk_fn)
        em.emit("mov", "rax", "r14")
        em.emit("add", "rsp", "40")
        em.emit("pop", "r14")
        em.emit("pop", "r13")
        em.emit("pop", "r12")
        em.emit("ret")
        em.raw_line(".shape_err:")
        em.emit("mov", "rcx", "_rt_err_np_shape")
        em.emit("mov", "rdx", "7")
        em.emit("call", "_rt_write_err_exit")


def rt_np_add_win64(em: AsmEmitter) -> None:
    _emit_np_binop_win64(em, "_rt_np_add", "FasmVecAddF64")


def rt_np_sub_win64(em: AsmEmitter) -> None:
    _emit_np_binop_win64(em, "_rt_np_sub", "FasmVecSubF64")


def rt_np_mul_win64(em: AsmEmitter) -> None:
    _emit_np_binop_win64(em, "_rt_np_mul", "FasmVecMulF64")


def rt_np_div_win64(em: AsmEmitter) -> None:
    _emit_np_binop_win64(em, "_rt_np_div", "FasmVecDivF64")


def rt_np_scale_win64(em: AsmEmitter) -> None:
    _fn(em, "_rt_np_scale")
    with em.indented():
        em.emit("push", "r12")
        em.emit("push", "r13")
        em.emit("sub", "rsp", "40")
        em.emit("mov", "r12", "rcx")
        em.emit("movq", "[rsp + 32]", "xmm1")
        em.emit("mov", "rcx", "[r12]")
        em.emit("mov", "rdx", "[r12 + 8]")
        em.emit("mov", "r8", "[r12 + 16]")
        em.emit("call", "_rt_np_alloc")
        em.emit("mov", "r13", "rax")
        em.emit("mov", "rcx", "[r13 + 32]")
        em.emit("mov", "rdx", "[r12 + 32]")
        em.emit("mov", "r8", "[rsp + 32]")
        em.emit("mov", "r9", "[r12 + 24]")
        em.emit("call", "FasmVecScaleF64")
        em.emit("mov", "rax", "r13")
        em.emit("add", "rsp", "40")
        em.emit("pop", "r13")
        em.emit("pop", "r12")
        em.emit("ret")


def rt_np_dot_win64(em: AsmEmitter) -> None:
    _fn(em, "_rt_np_dot")
    with em.indented():
        em.emit("sub", "rsp", "40")
        em.emit("mov", "r8", "[rcx + 24]")
        em.emit("cmp", "r8", "[rdx + 24]")
        em.emit("jne", ".shape_err")
        em.emit("mov", "rcx", "[rcx + 32]")
        em.emit("mov", "rdx", "[rdx + 32]")
        em.emit("call", "FasmVecDotF64")
        em.emit("add", "rsp", "40")
        em.emit("ret")
        em.raw_line(".shape_err:")
        em.emit("mov", "rcx", "_rt_err_np_shape")
        em.emit("mov", "rdx", "7")
        em.emit("call", "_rt_write_err_exit")


def rt_np_sum_win64(em: AsmEmitter) -> None:
    _fn(em, "_rt_np_sum")
    with em.indented():
        em.emit("sub", "rsp", "40")
        em.emit("mov", "rdx", "[rcx + 24]")
        em.emit("mov", "rcx", "[rcx + 32]")
        em.emit("call", "FasmVecSumF64")
        em.emit("add", "rsp", "40")
        em.emit("ret")


def rt_np_min_win64(em: AsmEmitter) -> None:
    _fn(em, "_rt_np_min")
    with em.indented():
        em.emit("sub", "rsp", "40")
        em.emit("mov", "rdx", "[rcx + 24]")
        em.emit("test", "rdx", "rdx")
        em.emit("jz", ".empty")
        em.emit("mov", "rcx", "[rcx + 32]")
        em.emit("call", "FasmVecMinF64")
        em.emit("add", "rsp", "40")
        em.emit("ret")
        em.raw_line(".empty:")
        em.emit("mov", "rcx", "_rt_err_np_empty")
        em.emit("mov", "rdx", "7")
        em.emit("call", "_rt_write_err_exit")


def rt_np_max_win64(em: AsmEmitter) -> None:
    _fn(em, "_rt_np_max")
    with em.indented():
        em.emit("sub", "rsp", "40")
        em.emit("mov", "rdx", "[rcx + 24]")
        em.emit("test", "rdx", "rdx")
        em.emit("jz", ".empty")
        em.emit("mov", "rcx", "[rcx + 32]")
        em.emit("call", "FasmVecMaxF64")
        em.emit("add", "rsp", "40")
        em.emit("ret")
        em.raw_line(".empty:")
        em.emit("mov", "rcx", "_rt_err_np_empty")
        em.emit("mov", "rdx", "7")
        em.emit("call", "_rt_write_err_exit")


def rt_np_matmul_win64(em: AsmEmitter) -> None:
    _fn(em, "_rt_np_matmul")
    with em.indented():
        em.emit("push", "r12")
        em.emit("push", "r13")
        em.emit("push", "r14")
        em.emit("sub", "rsp", "64")
        em.emit("mov", "r12", "rcx")
        em.emit("mov", "r13", "rdx")
        em.emit("mov", "rax", "[r12 + 16]")
        em.emit("cmp", "rax", "[r13 + 8]")
        em.emit("jne", ".shape_err")
        em.emit("mov", "rcx", "2")
        em.emit("mov", "rdx", "[r12 + 8]")
        em.emit("mov", "r8", "[r13 + 16]")
        em.emit("call", "_rt_np_alloc")
        em.emit("mov", "r14", "rax")
        em.emit("mov", "rax", "[r12 + 16]")
        em.emit("mov", "[rsp + 32]", "rax")
        em.emit("mov", "rax", "[r13 + 16]")
        em.emit("mov", "[rsp + 40]", "rax")
        em.emit("mov", "rcx", "[r14 + 32]")
        em.emit("mov", "rdx", "[r12 + 32]")
        em.emit("mov", "r8", "[r13 + 32]")
        em.emit("mov", "r9", "[r12 + 8]")
        em.emit("call", "FasmMatMulF64")
        em.emit("mov", "rax", "r14")
        em.emit("add", "rsp", "64")
        em.emit("pop", "r14")
        em.emit("pop", "r13")
        em.emit("pop", "r12")
        em.emit("ret")
        em.raw_line(".shape_err:")
        em.emit("mov", "rcx", "_rt_err_np_shape")
        em.emit("mov", "rdx", "7")
        em.emit("call", "_rt_write_err_exit")


def rt_np_transpose_win64(em: AsmEmitter) -> None:
    _fn(em, "_rt_np_transpose")
    with em.indented():
        em.emit("push", "r12")
        em.emit("push", "r13")
        em.emit("sub", "rsp", "40")
        em.emit("mov", "r12", "rcx")
        em.emit("mov", "rcx", "2")
        em.emit("mov", "rdx", "[r12 + 16]")
        em.emit("mov", "r8", "[r12 + 8]")
        em.emit("call", "_rt_np_alloc")
        em.emit("mov", "r13", "rax")
        em.emit("mov", "rcx", "[r13 + 32]")
        em.emit("mov", "rdx", "[r12 + 32]")
        em.emit("mov", "r8", "[r12 + 8]")
        em.emit("mov", "r9", "[r12 + 16]")
        em.emit("call", "FasmMatTransposeF64")
        em.emit("mov", "rax", "r13")
        em.emit("add", "rsp", "40")
        em.emit("pop", "r13")
        em.emit("pop", "r12")
        em.emit("ret")


# ---------------------------------------------------------------------------
# Pygame Win64 wrappers over sdk/include/pygame_win64.inc
# ---------------------------------------------------------------------------


def rt_pg_surf_new_win64(em: AsmEmitter) -> None:
    _fn(em, "_rt_pg_surf_new")
    with em.indented():
        em.emit("push", "r12")
        em.emit("push", "r13")
        em.emit("push", "r14")
        em.emit("sub", "rsp", "40")
        em.emit("mov", "r12", "rcx")
        em.emit("mov", "r13", "rdx")
        em.emit("mov", "rcx", "24")
        em.emit("call", "_rt_alloc")
        em.emit("mov", "r14", "rax")
        em.emit("mov", "[r14]", "r12")
        em.emit("mov", "[r14 + 8]", "r13")
        em.emit("mov", "rcx", "r12")
        em.emit("imul", "rcx", "r13")
        em.emit("shl", "rcx", "2")
        em.emit("call", "_rt_alloc_atomic")
        em.emit("mov", "[r14 + 16]", "rax")
        em.emit("mov", "rax", "r14")
        em.emit("add", "rsp", "40")
        em.emit("pop", "r14")
        em.emit("pop", "r13")
        em.emit("pop", "r12")
        em.emit("ret")


def rt_pg_fill_win64(em: AsmEmitter) -> None:
    _fn(em, "_rt_pg_fill")
    with em.indented():
        em.emit("sub", "rsp", "40")
        em.emit("mov", "r8", "rdx")
        em.emit("mov", "rdx", "[rcx]")
        em.emit("imul", "rdx", "[rcx + 8]")
        em.emit("mov", "rcx", "[rcx + 16]")
        em.emit("call", "FasmGfxFill")
        em.emit("add", "rsp", "40")
        em.emit("ret")


def rt_pg_set_pixel_win64(em: AsmEmitter) -> None:
    # rcx=surf, rdx=x, r8=y, r9=color
    _fn(em, "_rt_pg_set_pixel")
    with em.indented():
        em.emit("sub", "rsp", "56")
        em.emit("mov", "[rsp + 32]", "r8")
        em.emit("mov", "[rsp + 40]", "r9")
        em.emit("mov", "r9", "rdx")
        em.emit("mov", "rdx", "[rcx]")
        em.emit("mov", "r8", "[rcx + 8]")
        em.emit("mov", "rcx", "[rcx + 16]")
        em.emit("call", "FasmGfxSetPixel")
        em.emit("add", "rsp", "56")
        em.emit("ret")


def rt_pg_get_pixel_win64(em: AsmEmitter) -> None:
    # rcx=surf, rdx=x, r8=y -> eax=bgra
    _fn(em, "_rt_pg_get_pixel")
    with em.indented():
        em.emit("sub", "rsp", "40")
        em.emit("mov", "[rsp + 32]", "r8")
        em.emit("mov", "r9", "rdx")
        em.emit("mov", "rdx", "[rcx]")
        em.emit("mov", "r8", "[rcx + 8]")
        em.emit("mov", "rcx", "[rcx + 16]")
        em.emit("call", "FasmGfxGetPixel")
        em.emit("add", "rsp", "40")
        em.emit("ret")


def rt_pg_draw_rect_win64(em: AsmEmitter) -> None:
    # rcx=surf, rdx=x, r8=y, r9=w, [rbp+48]=h, [rbp+56]=color
    _fn(em, "_rt_pg_draw_rect")
    with em.indented():
        em.emit("push", "rbp")
        em.emit("mov", "rbp", "rsp")
        em.emit("sub", "rsp", "64")
        em.emit("mov", "[rsp + 32]", "r8")
        em.emit("mov", "[rsp + 40]", "r9")
        em.emit("mov", "rax", "[rbp + 48]")
        em.emit("mov", "[rsp + 48]", "rax")
        em.emit("mov", "rax", "[rbp + 56]")
        em.emit("mov", "[rsp + 56]", "rax")
        em.emit("mov", "r9", "rdx")
        em.emit("mov", "rdx", "[rcx]")
        em.emit("mov", "r8", "[rcx + 8]")
        em.emit("mov", "rcx", "[rcx + 16]")
        em.emit("call", "FasmGfxDrawRect")
        em.emit("add", "rsp", "64")
        em.emit("pop", "rbp")
        em.emit("ret")


def rt_pg_draw_circle_win64(em: AsmEmitter) -> None:
    # rcx=surf, rdx=cx, r8=cy, r9=rad, [rbp+48]=color
    _fn(em, "_rt_pg_draw_circle")
    with em.indented():
        em.emit("push", "rbp")
        em.emit("mov", "rbp", "rsp")
        em.emit("sub", "rsp", "64")
        em.emit("mov", "[rsp + 32]", "r8")
        em.emit("mov", "[rsp + 40]", "r9")
        em.emit("mov", "rax", "[rbp + 48]")
        em.emit("mov", "[rsp + 48]", "rax")
        em.emit("mov", "r9", "rdx")
        em.emit("mov", "rdx", "[rcx]")
        em.emit("mov", "r8", "[rcx + 8]")
        em.emit("mov", "rcx", "[rcx + 16]")
        em.emit("call", "FasmGfxDrawCircle")
        em.emit("add", "rsp", "64")
        em.emit("pop", "rbp")
        em.emit("ret")


def rt_pg_draw_line_win64(em: AsmEmitter) -> None:
    # rcx=surf, rdx=x0, r8=y0, r9=x1, [rbp+48]=y1, [rbp+56]=color
    _fn(em, "_rt_pg_draw_line")
    with em.indented():
        em.emit("push", "rbp")
        em.emit("mov", "rbp", "rsp")
        em.emit("sub", "rsp", "64")
        em.emit("mov", "[rsp + 32]", "r8")
        em.emit("mov", "[rsp + 40]", "r9")
        em.emit("mov", "rax", "[rbp + 48]")
        em.emit("mov", "[rsp + 48]", "rax")
        em.emit("mov", "rax", "[rbp + 56]")
        em.emit("mov", "[rsp + 56]", "rax")
        em.emit("mov", "r9", "rdx")
        em.emit("mov", "rdx", "[rcx]")
        em.emit("mov", "r8", "[rcx + 8]")
        em.emit("mov", "rcx", "[rcx + 16]")
        em.emit("call", "FasmGfxDrawLine")
        em.emit("add", "rsp", "64")
        em.emit("pop", "rbp")
        em.emit("ret")


def rt_pg_open_window_win64(em: AsmEmitter) -> None:
    # rcx=title, rdx=width, r8=height -> rax=hwnd
    _fn(em, "_rt_pg_open_window")
    with em.indented():
        em.emit("sub", "rsp", "40")
        em.emit("mov", "r9", "r8")
        em.emit("mov", "r8", "rdx")
        em.emit("mov", "rdx", "rcx")
        em.emit("mov", "rcx", "_rt_pg_cls")
        em.emit("call", "FasmPgOpenWindow")
        em.emit("add", "rsp", "40")
        em.emit("ret")


def rt_pg_flip_win64(em: AsmEmitter) -> None:
    # rcx=hwnd, rdx=surf
    _fn(em, "_rt_pg_flip")
    with em.indented():
        em.emit("sub", "rsp", "40")
        em.emit("mov", "r8", "[rdx]")
        em.emit("mov", "r9", "[rdx + 8]")
        em.emit("mov", "rdx", "[rdx + 16]")
        em.emit("call", "FasmPgFlip")
        em.emit("add", "rsp", "40")
        em.emit("ret")


def rt_pg_poll_events_win64(em: AsmEmitter) -> None:
    _fn(em, "_rt_pg_poll_events")
    with em.indented():
        em.emit("sub", "rsp", "40")
        em.emit("call", "FasmPgPollEvents")
        em.emit("add", "rsp", "40")
        em.emit("ret")


def rt_pg_close_window_win64(em: AsmEmitter) -> None:
    _fn(em, "_rt_pg_close_window")
    with em.indented():
        em.emit("sub", "rsp", "40")
        em.emit("test", "rcx", "rcx")
        em.emit("jz", ".done")
        em.emit("invoke", "DestroyWindow", "rcx")
        em.raw_line(".done:")
        em.emit("add", "rsp", "40")
        em.emit("ret")


def rt_pg_key_down_win64(em: AsmEmitter) -> None:
    _fn(em, "_rt_pg_key_down")
    with em.indented():
        em.emit("sub", "rsp", "40")
        em.emit("invoke", "GetAsyncKeyState", "rcx")
        em.emit("test", "ax", "08000h")
        em.emit("setnz", "al")
        em.emit("movzx", "eax", "al")
        em.emit("add", "rsp", "40")
        em.emit("ret")


def rt_pg_delay_win64(em: AsmEmitter) -> None:
    _fn(em, "_rt_pg_delay")
    with em.indented():
        em.emit("sub", "rsp", "40")
        em.emit("invoke", "Sleep", "rcx")
        em.emit("add", "rsp", "40")
        em.emit("ret")


def rt_pg_ticks_win64(em: AsmEmitter) -> None:
    _fn(em, "_rt_pg_ticks")
    with em.indented():
        em.emit("sub", "rsp", "40")
        em.emit("invoke", "GetTickCount")
        em.emit("mov", "eax", "eax")
        em.emit("add", "rsp", "40")
        em.emit("ret")
