"""Stage-12b Win64 runtime wrappers over enhanced sdk/include/pygame_win64.inc."""

from __future__ import annotations

from pyfasmc.backend.emitter import AsmEmitter


def _fn(em: AsmEmitter, name: str) -> None:
    em.blank()
    em.label(name)


def rt_pg_blit_win64(em: AsmEmitter) -> None:
    # rcx=dst, rdx=src, r8=dx, r9=dy, [rbp+48]=alpha
    _fn(em, "_rt_pg_blit")
    with em.indented():
        em.emit("push", "rbp")
        em.emit("mov", "rbp", "rsp")
        em.emit("sub", "rsp", "80")
        em.emit("mov", "rax", "[rdx]")
        em.emit("mov", "[rsp + 32]", "rax")   # sw
        em.emit("mov", "rax", "[rdx + 8]")
        em.emit("mov", "[rsp + 40]", "rax")   # sh
        em.emit("mov", "[rsp + 48]", "r8")    # dx
        em.emit("mov", "[rsp + 56]", "r9")    # dy
        em.emit("mov", "rax", "[rbp + 48]")
        em.emit("mov", "[rsp + 64]", "rax")   # alpha
        em.emit("mov", "r9", "[rdx + 16]")    # pSrc
        em.emit("mov", "rdx", "[rcx]")        # dw
        em.emit("mov", "r8", "[rcx + 8]")     # dh
        em.emit("mov", "rcx", "[rcx + 16]")   # pDst
        em.emit("call", "FasmGfxBlitAlpha")
        em.emit("add", "rsp", "80")
        em.emit("pop", "rbp")
        em.emit("ret")


def rt_pg_draw_rect_ex_win64(em: AsmEmitter) -> None:
    # rcx=surf, rdx=x, r8=y, r9=w, [rbp+48]=h, [rbp+56]=color, [rbp+64]=bw, [rbp+72]=br
    _fn(em, "_rt_pg_draw_rect_ex")
    with em.indented():
        em.emit("push", "rbp")
        em.emit("mov", "rbp", "rsp")
        em.emit("sub", "rsp", "80")
        em.emit("mov", "[rsp + 32]", "r8")    # ry
        em.emit("mov", "[rsp + 40]", "r9")    # rw
        em.emit("mov", "rax", "[rbp + 48]")
        em.emit("mov", "[rsp + 48]", "rax")   # rh
        em.emit("mov", "rax", "[rbp + 56]")
        em.emit("mov", "[rsp + 56]", "rax")   # color
        em.emit("mov", "rax", "[rbp + 64]")
        em.emit("mov", "[rsp + 64]", "rax")   # bw
        em.emit("mov", "rax", "[rbp + 72]")
        em.emit("mov", "[rsp + 72]", "rax")   # br
        em.emit("mov", "r9", "rdx")           # rx
        em.emit("mov", "rdx", "[rcx]")        # width
        em.emit("mov", "r8", "[rcx + 8]")     # height
        em.emit("mov", "rcx", "[rcx + 16]")   # pPixels
        em.emit("call", "FasmGfxDrawRectAlpha")
        em.emit("add", "rsp", "80")
        em.emit("pop", "rbp")
        em.emit("ret")


def rt_pg_draw_circle_ex_win64(em: AsmEmitter) -> None:
    # rcx=surf, rdx=cx, r8=cy, r9=rad, [rbp+48]=color, [rbp+56]=bw
    _fn(em, "_rt_pg_draw_circle_ex")
    with em.indented():
        em.emit("push", "rbp")
        em.emit("mov", "rbp", "rsp")
        em.emit("sub", "rsp", "64")
        em.emit("mov", "[rsp + 32]", "r8")    # cy
        em.emit("mov", "[rsp + 40]", "r9")    # rad
        em.emit("mov", "rax", "[rbp + 48]")
        em.emit("mov", "[rsp + 48]", "rax")   # color
        em.emit("mov", "rax", "[rbp + 56]")
        em.emit("mov", "[rsp + 56]", "rax")   # bw
        em.emit("mov", "r9", "rdx")           # cx
        em.emit("mov", "rdx", "[rcx]")        # width
        em.emit("mov", "r8", "[rcx + 8]")     # height
        em.emit("mov", "rcx", "[rcx + 16]")   # pPixels
        em.emit("call", "FasmGfxDrawCircleAlpha")
        em.emit("add", "rsp", "64")
        em.emit("pop", "rbp")
        em.emit("ret")


def rt_pg_render_text_win64(em: AsmEmitter) -> None:
    # rcx=text, rdx=fontName, r8=fontSize, r9=bold, [rbp+48]=colorBgra -> rax=SurfaceBox*
    _fn(em, "_rt_pg_render_text")
    with em.indented():
        em.emit("push", "rbp")
        em.emit("mov", "rbp", "rsp")
        em.emit("push", "rbx")
        em.emit("push", "r12")
        em.emit("push", "r13")
        em.emit("push", "r14")
        em.emit("push", "r15")
        em.emit("sub", "rsp", "88")
        em.emit("mov", "r12", "rcx")          # text
        em.emit("mov", "r13", "rdx")          # fontName
        em.emit("mov", "r14", "r8")           # fontSize
        em.emit("mov", "r15", "r9")           # bold
        em.emit("lea", "rax", "[rbp - 48]")   # &tw
        em.emit("mov", "[rsp + 32]", "rax")
        em.emit("lea", "rax", "[rbp - 56]")   # &th
        em.emit("mov", "[rsp + 40]", "rax")
        em.emit("mov", "qword [rbp - 48]", "0")
        em.emit("mov", "qword [rbp - 56]", "0")
        em.emit("call", "FasmGfxMeasureTextW")
        em.emit("mov", "rcx", "[rbp - 48]")   # tw
        em.emit("mov", "rdx", "[rbp - 56]")   # th
        em.emit("cmp", "rcx", "1")
        em.emit("jge", ".tw_ok")
        em.emit("mov", "ecx", "1")
        em.emit("mov", "[rbp - 48]", "rcx")
        em.raw_line(".tw_ok:")
        em.emit("cmp", "rdx", "1")
        em.emit("jge", ".th_ok")
        em.emit("mov", "edx", "1")
        em.emit("mov", "[rbp - 56]", "rdx")
        em.raw_line(".th_ok:")
        em.emit("call", "_rt_pg_surf_new")
        em.emit("mov", "rbx", "rax")          # SurfaceBox*
        em.emit("mov", "rcx", "r12")
        em.emit("mov", "rdx", "r13")
        em.emit("mov", "r8", "r14")
        em.emit("mov", "r9", "r15")
        em.emit("mov", "rax", "[rbp + 48]")   # colorBgra
        em.emit("mov", "[rsp + 32]", "rax")
        em.emit("mov", "rax", "[rbx + 16]")   # pixels_ptr
        em.emit("mov", "[rsp + 40]", "rax")
        em.emit("mov", "rax", "[rbp - 48]")   # tw
        em.emit("mov", "[rsp + 48]", "rax")
        em.emit("mov", "rax", "[rbp - 56]")   # th
        em.emit("mov", "[rsp + 56]", "rax")
        em.emit("call", "FasmGfxRenderTextToBufW")
        em.emit("mov", "rax", "rbx")
        em.emit("add", "rsp", "88")
        em.emit("pop", "r15")
        em.emit("pop", "r14")
        em.emit("pop", "r13")
        em.emit("pop", "r12")
        em.emit("pop", "rbx")
        em.emit("pop", "rbp")
        em.emit("ret")


def rt_pg_ev_next_win64(em: AsmEmitter) -> None:
    # () -> rax=event_type (0 if queue empty); stores [type, a, b, c] in _pg_ev_last
    _fn(em, "_rt_pg_ev_next")
    with em.indented():
        em.emit("sub", "rsp", "40")
        em.emit("mov", "rcx", "_pg_ev_last")
        em.emit("call", "FasmPgPopEvent")
        em.emit("test", "eax", "eax")
        em.emit("jz", ".empty")
        em.emit("mov", "rax", "[_pg_ev_last]")
        em.emit("add", "rsp", "40")
        em.emit("ret")
        em.raw_line(".empty:")
        em.emit("xor", "eax", "eax")
        em.emit("add", "rsp", "40")
        em.emit("ret")


def rt_pg_ev_arg_win64(em: AsmEmitter) -> None:
    # rcx=index (0..3) -> rax=qword
    _fn(em, "_rt_pg_ev_arg")
    with em.indented():
        em.emit("and", "ecx", "3")
        em.emit("mov", "rdx", "_pg_ev_last")
        em.emit("mov", "rax", "[rdx + rcx * 8]")
        em.emit("ret")


def rt_pg_set_caption_win64(em: AsmEmitter) -> None:
    _fn(em, "_rt_pg_set_caption")
    with em.indented():
        em.emit("sub", "rsp", "40")
        em.emit("call", "FasmPgSetCaption")
        em.emit("add", "rsp", "40")
        em.emit("ret")


def rt_pg_set_cursor_visible_win64(em: AsmEmitter) -> None:
    _fn(em, "_rt_pg_set_cursor_visible")
    with em.indented():
        em.emit("sub", "rsp", "40")
        em.emit("call", "FasmPgSetCursorVisible")
        em.emit("add", "rsp", "40")
        em.emit("ret")


def rt_pg_mouse_x_win64(em: AsmEmitter) -> None:
    _fn(em, "_rt_pg_mouse_x")
    with em.indented():
        em.emit("sub", "rsp", "56")
        em.emit("lea", "rdx", "[rsp + 32]")
        em.emit("call", "FasmPgGetMousePos")
        em.emit("mov", "rax", "[rsp + 32]")
        em.emit("add", "rsp", "56")
        em.emit("ret")


def rt_pg_mouse_y_win64(em: AsmEmitter) -> None:
    _fn(em, "_rt_pg_mouse_y")
    with em.indented():
        em.emit("sub", "rsp", "56")
        em.emit("lea", "rdx", "[rsp + 32]")
        em.emit("call", "FasmPgGetMousePos")
        em.emit("mov", "rax", "[rsp + 40]")
        em.emit("add", "rsp", "56")
        em.emit("ret")


def rt_pg_mouse_buttons_win64(em: AsmEmitter) -> None:
    _fn(em, "_rt_pg_mouse_buttons")
    with em.indented():
        em.emit("sub", "rsp", "40")
        em.emit("call", "FasmPgGetMouseButtons")
        em.emit("add", "rsp", "40")
        em.emit("ret")


def rt_pg_play_wav_mem_win64(em: AsmEmitter) -> None:
    # rcx=BytesBox* -> plays embedded RIFF/WAVE asynchronously via WINMM.DLL PlaySoundA
    # Empty BytesBox (len == 0) stops currently playing audio.
    _fn(em, "_rt_pg_play_wav_mem")
    with em.indented():
        em.emit("sub", "rsp", "40")
        em.emit("cmp", "qword [rcx]", "0")
        em.emit("je", ".stop")
        em.emit("lea", "rcx", "[rcx + 8]")
        em.emit("jmp", ".play")
        em.raw_line(".stop:")
        em.emit("xor", "ecx", "ecx")
        em.raw_line(".play:")
        em.emit("call", "FasmPgPlayWavMem")
        em.emit("add", "rsp", "40")
        em.emit("ret")


def rt_pg_surf_width_win64(em: AsmEmitter) -> None:
    _fn(em, "_rt_pg_surf_width")
    with em.indented():
        em.emit("mov", "rax", "[rcx]")
        em.emit("ret")


def rt_pg_surf_height_win64(em: AsmEmitter) -> None:
    _fn(em, "_rt_pg_surf_height")
    with em.indented():
        em.emit("mov", "rax", "[rcx + 8]")
        em.emit("ret")


def rt_pg_set_active_window_win64(em: AsmEmitter) -> None:
    # rcx=hwnd, rdx=surf handle
    _fn(em, "_rt_pg_set_active_window")
    with em.indented():
        em.emit("mov", "[_pg_active_hwnd]", "rcx")
        em.emit("mov", "[_pg_active_surf]", "rdx")
        em.emit("mov", "[_rt_gc_pin_root]", "rdx")
        em.emit("ret")


def rt_pg_active_hwnd_win64(em: AsmEmitter) -> None:
    _fn(em, "_rt_pg_active_hwnd")
    with em.indented():
        em.emit("mov", "rax", "[_pg_active_hwnd]")
        em.emit("ret")


def rt_pg_active_surf_win64(em: AsmEmitter) -> None:
    _fn(em, "_rt_pg_active_surf")
    with em.indented():
        em.emit("mov", "rax", "[_pg_active_surf]")
        em.emit("ret")
