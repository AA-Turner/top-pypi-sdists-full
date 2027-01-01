"""Modular, tree-shaken Win64 runtime emitter built on FASM Modern SDK data_structures.inc."""

from __future__ import annotations

import re
from collections.abc import Callable
from dataclasses import dataclass

from pyfasmc.backend.emitter import AsmEmitter
from pyfasmc.runtime.codecs_x64 import (
    ERR_CODEC_ERRORS_MSG,
    ERR_CODEC_LOOKUP_MSG,
    ERR_DECODE_MSG,
    ERR_ENCODE_MSG,
    emit_codec_alias_tbl,
    emit_cp866_tbl,
    emit_cp1251_tbl,
)
from pyfasmc.runtime.exc_x64 import (
    emit_rt_exc_from_raw,
    emit_rt_exc_new,
    emit_rt_raise_exc_obj,
    emit_rt_raise_os_err,
    make_exc_data_emitters,
)
from pyfasmc.runtime.filelock_x64 import rt_file_lock_win64, rt_file_unlock_win64
from pyfasmc.runtime.gc_x64 import (
    GC_CORE_DATA_DEPS,
    emit_rt_gc_allocators,
    emit_rt_gc_ht,
    emit_rt_gc_mark_collect,
    emit_rt_raw_alloc_free,
    emit_rt_vm_helpers,
    make_gc_data_emitters,
)
from pyfasmc.runtime.ryu_float import (
    emit_rt_float_to_str,
    emit_ryu_pow5_fwd,
    emit_ryu_pow5_inv,
)
from pyfasmc.runtime.win64_dyn import (
    ERR_TYPE_MSG,
    rt_dyn_add_win64,
    rt_dyn_box_win64,
    rt_dyn_cmp_order_win64,
    rt_dyn_contains_win64,
    rt_dyn_div_win64,
    rt_dyn_eq_win64,
    rt_dyn_getitem_win64,
    rt_dyn_len_win64,
    rt_dyn_mul_win64,
    rt_dyn_neg_win64,
    rt_dyn_setitem_win64,
    rt_dyn_sub_win64,
    rt_dyn_tag_win64,
    rt_dyn_to_str_win64,
    rt_dyn_truth_win64,
    rt_dyn_unbox_float_win64,
    rt_dyn_unbox_int_win64,
    rt_dyn_unbox_ptr_win64,
)
from pyfasmc.runtime.win64_extra import (
    rt_check_path_no_nul_win64,
    rt_dict_keys_win64,
    rt_dict_remove_win64,
    rt_dict_values_win64,
    rt_list_copy_win64,
    rt_list_extend_win64,
    rt_list_reverse_win64,
    rt_list_slice_win64,
    rt_str_find_win64,
    rt_str_has_nul_win64,
    rt_str_join_win64,
    rt_str_replace_win64,
    rt_str_slice_win64,
    rt_str_split_win64,
    rt_utf8_to_utf16_win64,
    rt_utf16_to_utf8_win64,
)
from pyfasmc.runtime.win64_stage5 import (
    rt_dict_clear_win64,
    rt_dict_items_win64,
    rt_dict_pop_win64,
    rt_exc_msg_str_win64,
    rt_file_close_win64,
    rt_file_open_win64,
    rt_file_read_win64,
    rt_file_readlines_win64,
    rt_file_write_win64,
    rt_list_sort_win64,
)
from pyfasmc.runtime.win64_stage7 import (
    rt_bytes_cmp_win64,
    rt_bytes_concat_win64,
    rt_bytes_get_win64,
    rt_bytes_slice_win64,
    rt_file_read_bytes_n_win64,
    rt_file_read_bytes_win64,
    rt_file_seek_win64,
    rt_file_write_bytes_win64,
    rt_print_bytes_win64,
)
from pyfasmc.runtime.win64_stage8 import (
    rt_os_disk_free_win64,
    rt_os_disk_total_win64,
    rt_os_exists_win64,
    rt_os_filemtime_win64,
    rt_os_filesize_win64,
    rt_os_getcwd_win64,
    rt_os_isdir_win64,
    rt_os_isfile_win64,
    rt_os_remove_win64,
    rt_sys_exit_win64,
)
from pyfasmc.runtime.win64_stage9 import (
    rt_np_add_win64,
    rt_np_alloc_win64,
    rt_np_cols_win64,
    rt_np_div_win64,
    rt_np_dot_win64,
    rt_np_fill_win64,
    rt_np_get2_win64,
    rt_np_get_win64,
    rt_np_matmul_win64,
    rt_np_max_win64,
    rt_np_min_win64,
    rt_np_mul_win64,
    rt_np_rows_win64,
    rt_np_scale_win64,
    rt_np_set2_win64,
    rt_np_set_win64,
    rt_np_size_win64,
    rt_np_sub_win64,
    rt_np_sum_win64,
    rt_np_transpose_win64,
    rt_pg_close_window_win64,
    rt_pg_delay_win64,
    rt_pg_draw_circle_win64,
    rt_pg_draw_line_win64,
    rt_pg_draw_rect_win64,
    rt_pg_fill_win64,
    rt_pg_flip_win64,
    rt_pg_get_pixel_win64,
    rt_pg_key_down_win64,
    rt_pg_open_window_win64,
    rt_pg_poll_events_win64,
    rt_pg_set_pixel_win64,
    rt_pg_surf_new_win64,
    rt_pg_ticks_win64,
)
from pyfasmc.runtime.win64_stage10 import (
    rt_bytes_from_list_win64,
    rt_float_to_fixed_win64,
    rt_int_to_base_win64,
    rt_time_monotonic_win64,
    rt_time_sleep_win64,
    rt_time_wall_win64,
)
from pyfasmc.runtime.win64_stage11 import (
    rt_bits_to_float_win64,
    rt_bytes_contains_bytes_win64,
    rt_bytes_contains_int_win64,
    rt_bytes_decode_win64,
    rt_bytes_endswith_win64,
    rt_bytes_find_win64,
    rt_bytes_hex_win64,
    rt_bytes_mul_win64,
    rt_bytes_startswith_win64,
    rt_bytes_zero_win64,
    rt_codec_resolve_win64,
    rt_float_to_bits_win64,
    rt_str_encode_win64,
)
from pyfasmc.runtime.win64_stage12 import (
    rt_os_abspath_win64,
    rt_rng_next_u64_win64,
    rt_rng_seed_win64,
)
from pyfasmc.runtime.win64_stage12_pg import (
    rt_pg_active_hwnd_win64,
    rt_pg_active_surf_win64,
    rt_pg_blit_win64,
    rt_pg_draw_circle_ex_win64,
    rt_pg_draw_rect_ex_win64,
    rt_pg_ev_arg_win64,
    rt_pg_ev_next_win64,
    rt_pg_mouse_buttons_win64,
    rt_pg_mouse_x_win64,
    rt_pg_mouse_y_win64,
    rt_pg_play_wav_mem_win64,
    rt_pg_render_text_win64,
    rt_pg_set_active_window_win64,
    rt_pg_set_caption_win64,
    rt_pg_set_cursor_visible_win64,
    rt_pg_surf_height_win64,
    rt_pg_surf_width_win64,
)
from pyfasmc.runtime.win64_stage17 import (
    rt_os_getenv_win64,
    rt_os_listdir_win64,
    rt_os_mkdir_win64,
    rt_os_name_win64,
    rt_os_replace_win64,
    rt_os_rmdir_win64,
    rt_stderr_write_win64,
    rt_sys_cmdline_win64,
    rt_sys_stdin_read_win64,
    rt_sys_stdin_readline_win64,
)
from pyfasmc.runtime.win64_stage18 import (
    rt_clipboard_get_win64,
    rt_clipboard_set_win64,
    rt_dlg_choose_color_win64,
    rt_dlg_message_box_win64,
    rt_dlg_open_file_win64,
    rt_dlg_pick_folder_win64,
    rt_pg_set_icon_win64,
    rt_pg_surf_free_win64,
)
from pyfasmc.runtime.win64_stage19_net import (
    rt_tcp_accept_win64,
    rt_tcp_close_win64,
    rt_tcp_connect_win64,
    rt_tcp_listen_win64,
    rt_tcp_recv_bytes_win64,
    rt_tcp_recv_win64,
    rt_tcp_send_bytes_win64,
    rt_tcp_send_win64,
)
from pyfasmc.runtime.win64_stage21_http import (
    rt_browser_open_win64,
    rt_http_request_win64,
)
from pyfasmc.runtime.win64_stage153_proc import rt_proc_spawn_win64
from pyfasmc.runtime.x64_math import (
    emit_math_atan2,
    emit_math_ceil,
    emit_math_cos,
    emit_math_exp,
    emit_math_fabs,
    emit_math_floor,
    emit_math_isfinite,
    emit_math_isinf,
    emit_math_isnan,
    emit_math_log,
    emit_math_log2,
    emit_math_log10,
    emit_math_pow,
    emit_math_sin,
    emit_math_sqrt,
    emit_math_tan,
    emit_math_trunc,
)

_IDENT_RE = re.compile(r"\b[A-Za-z_][A-Za-z0-9_]*\b")


@dataclass(frozen=True, slots=True)
class RuntimeUnit:
    """One self-contained runtime helper with explicit code/data dependencies."""

    code_deps: tuple[str, ...]
    data_deps: tuple[str, ...]
    sdk_deps: tuple[str, ...]
    emit: Callable[[AsmEmitter], None]


@dataclass(frozen=True, slots=True)
class RuntimeDataItem:
    """One static runtime data item."""

    emit: Callable[[AsmEmitter], None]


def _emit_fn(em: AsmEmitter, name: str) -> None:
    em.blank()
    em.label(name)


def _rt_gc_vm_helpers(em: AsmEmitter) -> None:
    emit_rt_vm_helpers(em, target="win64")


def _rt_gc_raw_alloc_free(em: AsmEmitter) -> None:
    emit_rt_raw_alloc_free(em, target="win64")


def _rt_gc_ht(em: AsmEmitter) -> None:
    emit_rt_gc_ht(em, target="win64")


def _rt_gc_mark_collect(em: AsmEmitter) -> None:
    emit_rt_gc_mark_collect(em, target="win64")


def _rt_gc_allocators(em: AsmEmitter) -> None:
    emit_rt_gc_allocators(em, target="win64")


def _rt_write_handle(em: AsmEmitter) -> None:
    """Write UTF-8 bytes to a Win32 handle: WriteConsoleW for real consoles, WriteFile for pipes."""
    _emit_fn(em, "_rt_write_handle")
    with em.indented():
        em.emit("push", "rbp")
        em.emit("mov", "rbp", "rsp")
        em.emit("push", "rbx")
        em.emit("push", "r12")
        em.emit("push", "r13")
        em.emit("push", "r14")
        em.emit("push", "r15")
        em.emit("sub", "rsp", "72")
        em.emit("test", "r8", "r8")
        em.emit("jz", ".done")
        em.emit("test", "rcx", "rcx")
        em.emit("jz", ".done")
        em.emit("cmp", "rcx", "-1")
        em.emit("je", ".done")
        em.emit("mov", "rbx", "rcx")
        em.emit("mov", "r12", "rdx")
        em.emit("mov", "r13", "r8")
        em.emit("lea", "rdx", "[rbp - 48]")
        em.emit("invoke", "GetConsoleMode", "rbx", "rdx")
        em.emit("test", "eax", "eax")
        em.emit("jz", ".raw_file")
        em.emit("cmp", "r13", "536870912")
        em.emit("ja", ".raw_file")
        em.emit("invoke", "MultiByteToWideChar", "65001", "8", "r12", "r13", "0", "0")
        em.emit("test", "eax", "eax")
        em.emit("jle", ".raw_file")
        em.emit("mov", "r14d", "eax")
        em.emit("mov", "rax", "[_rt_heap]")
        em.emit("test", "rax", "rax")
        em.emit("jnz", ".have_heap")
        em.emit("invoke", "GetProcessHeap")
        em.emit("mov", "[_rt_heap]", "rax")
        em.raw_line(".have_heap:")
        em.emit("mov", "ecx", "r14d")
        em.emit("shl", "rcx", "1")
        em.emit("invoke", "HeapAlloc", "rax", "8", "rcx")
        em.emit("test", "rax", "rax")
        em.emit("jz", ".raw_file")
        em.emit("mov", "r15", "rax")
        em.emit("invoke", "MultiByteToWideChar", "65001", "8", "r12", "r13", "r15", "r14")
        em.emit("test", "eax", "eax")
        em.emit("jle", ".free_raw")
        em.emit("mov", "r14d", "eax")
        em.emit("invoke", "WriteConsoleW", "rbx", "r15", "r14", "_rt_written", "0")
        em.emit("invoke", "HeapFree", "[_rt_heap]", "0", "r15")
        em.emit("jmp", ".done")
        em.raw_line(".free_raw:")
        em.emit("invoke", "HeapFree", "[_rt_heap]", "0", "r15")
        em.raw_line(".raw_file:")
        em.emit("invoke", "WriteFile", "rbx", "r12", "r13", "_rt_written", "0")
        em.raw_line(".done:")
        em.emit("add", "rsp", "72")
        em.emit("pop", "r15")
        em.emit("pop", "r14")
        em.emit("pop", "r13")
        em.emit("pop", "r12")
        em.emit("pop", "rbx")
        em.emit("pop", "rbp")
        em.emit("ret")


def _rt_write_bytes(em: AsmEmitter) -> None:
    _emit_fn(em, "_rt_write_bytes")
    with em.indented():
        em.emit("push", "rbp")
        em.emit("mov", "rbp", "rsp")
        em.emit("push", "r12")
        em.emit("push", "r13")
        em.emit("sub", "rsp", "48")
        em.emit("test", "rdx", "rdx")
        em.emit("jz", ".done")
        em.emit("mov", "r12", "rcx")
        em.emit("mov", "r13", "rdx")
        em.emit("mov", "rax", "[_rt_stdout]")
        em.emit("test", "rax", "rax")
        em.emit("jnz", ".have_out")
        em.emit("invoke", "GetStdHandle", "STD_OUTPUT_HANDLE")
        em.emit("mov", "[_rt_stdout]", "rax")
        em.raw_line(".have_out:")
        em.emit("mov", "rcx", "rax")
        em.emit("mov", "rdx", "r12")
        em.emit("mov", "r8", "r13")
        em.emit("call", "_rt_write_handle")
        em.raw_line(".done:")
        em.emit("add", "rsp", "48")
        em.emit("pop", "r13")
        em.emit("pop", "r12")
        em.emit("pop", "rbp")
        em.emit("ret")


def _rt_write_err_exit(em: AsmEmitter) -> None:
    _emit_fn(em, "_rt_write_err_exit")
    with em.indented():
        em.emit("mov", "rax", "[_rt_exc_handler]")
        em.emit("test", "rax", "rax")
        em.emit("jz", ".fatal")
        em.emit("mov", "[rax + 32]", "rdx")
        em.emit("mov", "[rax + 40]", "rcx")
        em.emit("mov", "qword [rax + 48]", "0")
        em.emit("mov", "rcx", "[rax]")
        em.emit("mov", "[_rt_exc_handler]", "rcx")
        em.emit("mov", "rbp", "[rax + 16]")
        em.emit("mov", "rsp", "[rax + 8]")
        em.emit("jmp", "qword [rax + 24]")
        em.raw_line(".fatal:")
        em.emit("push", "rbp")
        em.emit("mov", "rbp", "rsp")
        em.emit("push", "r12")
        em.emit("push", "r13")
        em.emit("push", "r14")
        em.emit("sub", "rsp", "56")
        em.emit("mov", "r12", "rcx")
        em.emit("mov", "r13", "rdx")
        em.emit("call", "FasmStrLen")
        em.emit("mov", "r14", "rax")
        em.emit("invoke", "GetStdHandle", "STD_ERROR_HANDLE")
        em.emit("mov", "rcx", "rax")
        em.emit("mov", "rdx", "r12")
        em.emit("mov", "r8", "r14")
        em.emit("call", "_rt_write_handle")
        em.raw_line(".fatal_exit:")
        em.emit("invoke", "ExitProcess", "r13")


def _rt_print_cstr(em: AsmEmitter) -> None:
    _emit_fn(em, "_rt_print_cstr")
    with em.indented():
        em.emit("push", "rbp")
        em.emit("mov", "rbp", "rsp")
        em.emit("push", "rbx")
        em.emit("sub", "rsp", "40")
        em.emit("mov", "rbx", "rcx")
        em.emit("call", "FasmStrLen")
        em.emit("mov", "rcx", "rbx")
        em.emit("mov", "rdx", "rax")
        em.emit("call", "_rt_write_bytes")
        em.emit("add", "rsp", "40")
        em.emit("pop", "rbx")
        em.emit("pop", "rbp")
        em.emit("ret")


def _rt_int_pow(em: AsmEmitter) -> None:
    _emit_fn(em, "_rt_int_pow")
    with em.indented():
        em.emit("push", "rbp")
        em.emit("mov", "rbp", "rsp")
        em.emit("sub", "rsp", "32")
        em.emit("test", "rdx", "rdx")
        em.emit("jge", ".exp_ok")
        em.emit("mov", "rcx", "_rt_err_ovf")
        em.emit("mov", "rdx", "2")
        em.emit("call", "_rt_write_err_exit")
        em.raw_line(".exp_ok:")
        em.emit("mov", "rax", "1")
        em.emit("mov", "r8", "rcx")
        em.emit("mov", "r9", "rdx")
        em.raw_line(".loop:")
        em.emit("test", "r9", "r9")
        em.emit("jz", ".done")
        em.emit("test", "r9", "1")
        em.emit("jz", ".even")
        em.emit("imul", "rax", "r8")
        em.raw_line(".even:")
        em.emit("imul", "r8", "r8")
        em.emit("shr", "r9", "1")
        em.emit("jmp", ".loop")
        em.raw_line(".done:")
        em.emit("add", "rsp", "32")
        em.emit("pop", "rbp")
        em.emit("ret")


def _rt_int_to_str(em: AsmEmitter) -> None:
    _emit_fn(em, "_rt_int_to_str")
    with em.indented():
        em.emit("push", "rbp")
        em.emit("mov", "rbp", "rsp")
        em.emit("push", "rbx")
        em.emit("push", "rsi")
        em.emit("push", "rdi")
        em.emit("push", "r12")
        em.emit("sub", "rsp", "64")
        em.emit("mov", "rbx", "rcx")
        em.emit("lea", "rsi", "[rsp + 63]")
        em.emit("mov", "byte [rsi]", "0")
        em.emit("xor", "r8d", "r8d")
        em.emit("mov", "rax", "rbx")
        em.emit("test", "rax", "rax")
        em.emit("jns", ".pos")
        em.emit("mov", "r8d", "1")
        em.emit("neg", "rax")
        em.raw_line(".pos:")
        em.emit("mov", "r9", "10")
        em.raw_line(".digits:")
        em.emit("xor", "edx", "edx")
        em.emit("div", "r9")
        em.emit("add", "dl", "'0'")
        em.emit("dec", "rsi")
        em.emit("mov", "[rsi]", "dl")
        em.emit("test", "rax", "rax")
        em.emit("jnz", ".digits")
        em.emit("test", "r8d", "r8d")
        em.emit("jz", ".alloc")
        em.emit("dec", "rsi")
        em.emit("mov", "byte [rsi]", "'-'")
        em.raw_line(".alloc:")
        em.emit("lea", "r12", "[rsp + 63]")
        em.emit("sub", "r12", "rsi")
        em.emit("mov", "rcx", "r12")
        em.emit("call", "_rt_str_alloc")
        em.emit("mov", "rdi", "rax")
        em.emit("mov", "rbx", "rax")
        em.emit("mov", "rcx", "r12")
        em.emit("rep", "movsb")
        em.emit("mov", "byte [rdi]", "0")
        em.emit("mov", "rax", "rbx")
        em.emit("add", "rsp", "64")
        em.emit("pop", "r12")
        em.emit("pop", "rdi")
        em.emit("pop", "rsi")
        em.emit("pop", "rbx")
        em.emit("pop", "rbp")
        em.emit("ret")


def _rt_str_to_int(em: AsmEmitter) -> None:
    _emit_fn(em, "_rt_str_to_int")
    with em.indented():
        em.emit("push", "rbp")
        em.emit("mov", "rbp", "rsp")
        em.emit("push", "rsi")
        em.emit("push", "rdi")
        em.emit("sub", "rsp", "32")
        em.emit("mov", "rsi", "rcx")
        em.emit("test", "rsi", "rsi")
        em.emit("jz", ".bad")
        em.emit("call", "FasmStrLen")
        em.emit("lea", "rdi", "[rsi + rax]")
        em.raw_line(".ws:")
        em.emit("cmp", "rsi", "rdi")
        em.emit("jae", ".bad")
        em.emit("movzx", "eax", "byte [rsi]")
        em.emit("cmp", "al", "' '")
        em.emit("je", ".adv_ws")
        em.emit("cmp", "al", "9")
        em.emit("je", ".adv_ws")
        em.emit("cmp", "al", "10")
        em.emit("je", ".adv_ws")
        em.emit("cmp", "al", "13")
        em.emit("jne", ".sign")
        em.raw_line(".adv_ws:")
        em.emit("inc", "rsi")
        em.emit("jmp", ".ws")
        em.raw_line(".sign:")
        em.emit("xor", "r8d", "r8d")
        em.emit("cmp", "al", "'-'")
        em.emit("jne", ".chk_plus")
        em.emit("mov", "r8d", "1")
        em.emit("inc", "rsi")
        em.emit("jmp", ".digits_start")
        em.raw_line(".chk_plus:")
        em.emit("cmp", "al", "'+'")
        em.emit("jne", ".digits_start")
        em.emit("inc", "rsi")
        em.raw_line(".digits_start:")
        em.emit("mov", "r10", "07FFFFFFFFFFFFFFFh")
        em.emit("test", "r8d", "1")
        em.emit("jz", "@f")
        em.emit("mov", "r10", "08000000000000000h")
        em.raw_line("@@:")
        em.emit("mov", "r11d", "10")
        em.emit("xor", "rax", "rax")
        em.emit("xor", "r9d", "r9d")
        em.raw_line(".dloop:")
        em.emit("cmp", "rsi", "rdi")
        em.emit("jae", ".dend")
        em.emit("movzx", "ecx", "byte [rsi]")
        em.emit("cmp", "cl", "'0'")
        em.emit("jb", ".trail_ws")
        em.emit("cmp", "cl", "'9'")
        em.emit("ja", ".trail_ws")
        em.emit("test", "r8d", "2")
        em.emit("jnz", ".skip_acc")
        em.emit("sub", "cl", "'0'")
        em.emit("mul", "r11")
        em.emit("test", "rdx", "rdx")
        em.emit("jnz", ".set_ovf")
        em.emit("add", "rax", "rcx")
        em.emit("jc", ".set_ovf")
        em.emit("cmp", "rax", "r10")
        em.emit("jbe", ".skip_acc")
        em.raw_line(".set_ovf:")
        em.emit("or", "r8d", "2")
        em.raw_line(".skip_acc:")
        em.emit("mov", "r9d", "1")
        em.emit("inc", "rsi")
        em.emit("jmp", ".dloop")
        em.raw_line(".trail_ws:")
        em.emit("cmp", "rsi", "rdi")
        em.emit("jae", ".dend")
        em.emit("movzx", "ecx", "byte [rsi]")
        em.emit("cmp", "cl", "' '")
        em.emit("je", ".adv_tws")
        em.emit("cmp", "cl", "9")
        em.emit("je", ".adv_tws")
        em.emit("cmp", "cl", "10")
        em.emit("je", ".adv_tws")
        em.emit("cmp", "cl", "13")
        em.emit("jne", ".dend")
        em.raw_line(".adv_tws:")
        em.emit("inc", "rsi")
        em.emit("jmp", ".trail_ws")
        em.raw_line(".dend:")
        em.emit("test", "r9d", "r9d")
        em.emit("jz", ".bad")
        em.emit("cmp", "rsi", "rdi")
        em.emit("jne", ".bad")
        em.emit("test", "r8d", "2")
        em.emit("jnz", ".ovf")
        em.emit("test", "r8d", "1")
        em.emit("jz", ".ok")
        em.emit("neg", "rax")
        em.raw_line(".ok:")
        em.emit("add", "rsp", "32")
        em.emit("pop", "rdi")
        em.emit("pop", "rsi")
        em.emit("pop", "rbp")
        em.emit("ret")
        em.raw_line(".ovf:")
        em.emit("mov", "rcx", "_rt_err_ovf")
        em.emit("mov", "rdx", "2")
        em.emit("call", "_rt_write_err_exit")
        em.raw_line(".bad:")
        em.emit("mov", "rcx", "_rt_err_int")
        em.emit("mov", "rdx", "7")
        em.emit("call", "_rt_write_err_exit")


def _rt_bool_to_str(em: AsmEmitter) -> None:
    _emit_fn(em, "_rt_bool_to_str")
    with em.indented():
        em.emit("test", "rcx", "rcx")
        em.emit("jz", ".false")
        em.emit("mov", "rax", "_rt_str_true")
        em.emit("ret")
        em.raw_line(".false:")
        em.emit("mov", "rax", "_rt_str_false")
        em.emit("ret")


def _rt_float_to_str(em: AsmEmitter) -> None:
    emit_rt_float_to_str(em, target="win64")


def _rt_str_concat(em: AsmEmitter) -> None:
    _emit_fn(em, "_rt_str_concat")
    with em.indented():
        em.emit("push", "rbp")
        em.emit("mov", "rbp", "rsp")
        em.emit("push", "r12")
        em.emit("push", "r13")
        em.emit("push", "r14")
        em.emit("push", "r15")
        em.emit("push", "rsi")
        em.emit("push", "rdi")
        em.emit("sub", "rsp", "32")
        em.emit("mov", "r12", "rcx")
        em.emit("mov", "r13", "rdx")
        em.emit("call", "FasmStrLen")
        em.emit("mov", "r14", "rax")
        em.emit("mov", "rcx", "r13")
        em.emit("call", "FasmStrLen")
        em.emit("mov", "r15", "rax")
        em.emit("lea", "rcx", "[r14 + r15]")
        em.emit("call", "_rt_str_alloc")
        em.emit("mov", "rdi", "rax")
        em.emit("push", "rax")
        em.emit("mov", "rsi", "r12")
        em.emit("mov", "rcx", "r14")
        em.emit("rep", "movsb")
        em.emit("mov", "rsi", "r13")
        em.emit("mov", "rcx", "r15")
        em.emit("rep", "movsb")
        em.emit("mov", "byte [rdi]", "0")
        em.emit("pop", "rax")
        em.emit("add", "rsp", "32")
        em.emit("pop", "rdi")
        em.emit("pop", "rsi")
        em.emit("pop", "r15")
        em.emit("pop", "r14")
        em.emit("pop", "r13")
        em.emit("pop", "r12")
        em.emit("pop", "rbp")
        em.emit("ret")


def _rt_str_mul(em: AsmEmitter) -> None:
    _emit_fn(em, "_rt_str_mul")
    with em.indented():
        em.emit("push", "rbp")
        em.emit("mov", "rbp", "rsp")
        em.emit("push", "r12")
        em.emit("push", "r13")
        em.emit("push", "r14")
        em.emit("push", "rsi")
        em.emit("push", "rdi")
        em.emit("sub", "rsp", "40")
        em.emit("test", "rdx", "rdx")
        em.emit("jg", ".pos")
        em.emit("mov", "rax", "_rt_str_empty")
        em.emit("jmp", ".done")
        em.raw_line(".pos:")
        em.emit("mov", "r12", "rcx")
        em.emit("mov", "r13", "rdx")
        em.emit("call", "FasmStrLen")
        em.emit("mov", "r14", "rax")
        em.emit("test", "r14", "r14")
        em.emit("jnz", ".nonempty")
        em.emit("mov", "rax", "_rt_str_empty")
        em.emit("jmp", ".done")
        em.raw_line(".nonempty:")
        em.emit("imul", "rax", "r13")
        em.emit("mov", "rcx", "rax")
        em.emit("call", "_rt_str_alloc")
        em.emit("mov", "rdi", "rax")
        em.emit("mov", "r8", "rax")
        em.raw_line(".repeat:")
        em.emit("mov", "rsi", "r12")
        em.emit("mov", "rcx", "r14")
        em.emit("rep", "movsb")
        em.emit("dec", "r13")
        em.emit("jnz", ".repeat")
        em.emit("mov", "byte [rdi]", "0")
        em.emit("mov", "rax", "r8")
        em.raw_line(".done:")
        em.emit("add", "rsp", "40")
        em.emit("pop", "rdi")
        em.emit("pop", "rsi")
        em.emit("pop", "r14")
        em.emit("pop", "r13")
        em.emit("pop", "r12")
        em.emit("pop", "rbp")
        em.emit("ret")


def _rt_str_len_cp(em: AsmEmitter) -> None:
    _emit_fn(em, "_rt_str_len_cp")
    with em.indented():
        em.emit("push", "r12")
        em.emit("sub", "rsp", "32")
        em.emit("mov", "r12", "rcx")
        em.emit("call", "FasmStrLen")
        em.emit("mov", "r8", "rax")  # byte_len
        em.emit("xor", "ecx", "ecx")
        em.emit("xor", "eax", "eax")
        em.emit("mov", "r9", "08080808080808080h")
        em.raw_line(".q_loop:")
        em.emit("lea", "rdx", "[rcx + 8]")
        em.emit("cmp", "rdx", "r8")
        em.emit("ja", ".b_loop")
        em.emit("test", "qword [r12 + rcx]", "r9")
        em.emit("jnz", ".b_loop")
        em.emit("add", "rcx", "8")
        em.emit("add", "rax", "8")
        em.emit("jmp", ".q_loop")
        em.raw_line(".b_loop:")
        em.emit("cmp", "rcx", "r8")
        em.emit("jae", ".done")
        em.emit("movzx", "edx", "byte [r12 + rcx]")
        em.emit("and", "edx", "0xC0")
        em.emit("cmp", "edx", "0x80")
        em.emit("je", ".b_next")
        em.emit("inc", "rax")
        em.raw_line(".b_next:")
        em.emit("inc", "rcx")
        em.emit("jmp", ".b_loop")
        em.raw_line(".done:")
        em.emit("add", "rsp", "32")
        em.emit("pop", "r12")
        em.emit("ret")


def _rt_str_index(em: AsmEmitter) -> None:
    _emit_fn(em, "_rt_str_index")
    with em.indented():
        em.emit("push", "r12")
        em.emit("push", "r13")
        em.emit("push", "r14")
        em.emit("sub", "rsp", "32")
        em.emit("mov", "r12", "rcx")
        em.emit("mov", "r13", "rdx")
        em.emit("call", "FasmStrLen")
        em.emit("mov", "r14", "rax")  # byte_len
        em.emit("mov", "rcx", "r12")
        em.emit("call", "_rt_str_len_cp")  # cp_len
        em.emit("test", "r13", "r13")
        em.emit("jge", ".chk")
        em.emit("add", "r13", "rax")
        em.raw_line(".chk:")
        em.emit("test", "r13", "r13")
        em.emit("jl", ".oob")
        em.emit("cmp", "r13", "rax")
        em.emit("jge", ".oob")
        em.emit("cmp", "rax", "r14")
        em.emit("jne", ".utf8")
        em.emit("mov", "rcx", "1")
        em.emit("call", "_rt_str_alloc")
        em.emit("mov", "dl", "[r12 + r13]")
        em.emit("mov", "[rax]", "dl")
        em.emit("mov", "byte [rax + 1]", "0")
        em.raw_line(".exit:")
        em.emit("add", "rsp", "32")
        em.emit("pop", "r14")
        em.emit("pop", "r13")
        em.emit("pop", "r12")
        em.emit("ret")
        em.raw_line(".utf8:")
        em.emit("xor", "ecx", "ecx")  # pos
        em.emit("xor", "edx", "edx")  # cp
        em.raw_line(".u_scan:")
        em.emit("cmp", "rcx", "r14")
        em.emit("jae", ".oob")
        em.emit("movzx", "eax", "byte [r12 + rcx]")
        em.emit("mov", "r8d", "eax")
        em.emit("and", "r8d", "0xC0")
        em.emit("cmp", "r8d", "0x80")
        em.emit("je", ".u_next")
        em.emit("cmp", "rdx", "r13")
        em.emit("je", ".u_found")
        em.emit("inc", "rdx")
        em.raw_line(".u_next:")
        em.emit("inc", "rcx")
        em.emit("jmp", ".u_scan")
        em.raw_line(".u_found:")
        em.emit("mov", "r13", "rcx")  # start_byte
        em.emit("mov", "r8d", "1")    # clen
        em.emit("cmp", "eax", "0x80")
        em.emit("jb", ".u_clamp")
        em.emit("mov", "r9d", "eax")
        em.emit("and", "r9d", "0xE0")
        em.emit("cmp", "r9d", "0xC0")
        em.emit("jne", "@f")
        em.emit("mov", "r8d", "2")
        em.emit("jmp", ".u_clamp")
        em.raw_line("@@:")
        em.emit("mov", "r9d", "eax")
        em.emit("and", "r9d", "0xF0")
        em.emit("cmp", "r9d", "0xE0")
        em.emit("jne", "@f")
        em.emit("mov", "r8d", "3")
        em.emit("jmp", ".u_clamp")
        em.raw_line("@@:")
        em.emit("mov", "r9d", "eax")
        em.emit("and", "r9d", "0xF8")
        em.emit("cmp", "r9d", "0xF0")
        em.emit("jne", ".u_clamp")
        em.emit("mov", "r8d", "4")
        em.raw_line(".u_clamp:")
        em.emit("mov", "rax", "r14")
        em.emit("sub", "rax", "r13")
        em.emit("cmp", "r8", "rax")
        em.emit("cmova", "r8", "rax")
        em.emit("mov", "r14", "r8")
        em.emit("mov", "rcx", "r8")
        em.emit("call", "_rt_str_alloc")
        em.emit("add", "r13", "r12")
        em.emit("xor", "ecx", "ecx")
        em.raw_line(".u_copy:")
        em.emit("cmp", "rcx", "r14")
        em.emit("jae", ".u_nul")
        em.emit("mov", "dl", "[r13 + rcx]")
        em.emit("mov", "[rax + rcx]", "dl")
        em.emit("inc", "rcx")
        em.emit("jmp", ".u_copy")
        em.raw_line(".u_nul:")
        em.emit("mov", "byte [rax + r14]", "0")
        em.emit("jmp", ".exit")
        em.raw_line(".oob:")
        em.emit("mov", "rcx", "_rt_err_idx")
        em.emit("mov", "rdx", "4")
        em.emit("call", "_rt_write_err_exit")


def _rt_str_cmp_order(em: AsmEmitter) -> None:
    _emit_fn(em, "_rt_str_cmp_order")
    with em.indented():
        em.emit("push", "r12")
        em.emit("push", "r13")
        em.emit("push", "r14")
        em.emit("push", "r15")
        em.emit("sub", "rsp", "40")
        em.emit("mov", "r12", "rcx")
        em.emit("mov", "r13", "rdx")
        em.emit("call", "FasmStrLen")
        em.emit("mov", "r14", "rax")
        em.emit("mov", "rcx", "r13")
        em.emit("call", "FasmStrLen")
        em.emit("mov", "r15", "rax")
        em.emit("mov", "r8", "r14")
        em.emit("cmp", "r15", "r8")
        em.emit("cmovb", "r8", "r15")
        em.emit("xor", "ecx", "ecx")
        em.raw_line(".loop:")
        em.emit("cmp", "rcx", "r8")
        em.emit("jae", ".len_cmp")
        em.emit("movzx", "eax", "byte [r12 + rcx]")
        em.emit("movzx", "edx", "byte [r13 + rcx]")
        em.emit("cmp", "eax", "edx")
        em.emit("jb", ".lt")
        em.emit("ja", ".gt")
        em.emit("inc", "rcx")
        em.emit("jmp", ".loop")
        em.raw_line(".len_cmp:")
        em.emit("cmp", "r14", "r15")
        em.emit("jb", ".lt")
        em.emit("ja", ".gt")
        em.emit("xor", "eax", "eax")
        em.emit("jmp", ".done")
        em.raw_line(".lt:")
        em.emit("mov", "rax", "-1")
        em.emit("jmp", ".done")
        em.raw_line(".gt:")
        em.emit("mov", "rax", "1")
        em.raw_line(".done:")
        em.emit("add", "rsp", "40")
        em.emit("pop", "r15")
        em.emit("pop", "r14")
        em.emit("pop", "r13")
        em.emit("pop", "r12")
        em.emit("ret")


def _emit_str_case(em: AsmEmitter, name: str, *, to_upper: bool) -> None:
    lo = "'a'" if to_upper else "'A'"
    hi = "'z'" if to_upper else "'Z'"
    delta = "-32" if to_upper else "32"
    _emit_fn(em, name)
    with em.indented():
        em.emit("push", "rbp")
        em.emit("mov", "rbp", "rsp")
        em.emit("push", "r12")
        em.emit("push", "r13")
        em.emit("sub", "rsp", "32")
        em.emit("mov", "r12", "rcx")
        em.emit("call", "FasmStrLen")
        em.emit("mov", "r13", "rax")
        em.emit("mov", "rcx", "r13")
        em.emit("call", "_rt_str_alloc")
        em.emit("xor", "ecx", "ecx")
        em.raw_line(".loop:")
        em.emit("cmp", "rcx", "r13")
        em.emit("jae", ".done")
        em.emit("movzx", "edx", "byte [r12 + rcx]")
        em.emit("cmp", "dl", "0x80")
        em.emit("jae", ".utf8_2b")
        em.emit("cmp", "dl", lo)
        em.emit("jb", ".store")
        em.emit("cmp", "dl", hi)
        em.emit("ja", ".store")
        em.emit("add", "dl", delta)
        em.raw_line(".store:")
        em.emit("mov", "[rax + rcx]", "dl")
        em.emit("inc", "rcx")
        em.emit("jmp", ".loop")
        em.raw_line(".utf8_2b:")
        em.emit("lea", "r8", "[rcx + 1]")
        em.emit("cmp", "r8", "r13")
        em.emit("jae", ".store")
        em.emit("movzx", "r9d", "byte [r12 + rcx + 1]")
        if to_upper:
            # Cyrillic lower 0x0430..0x043F (D0 B0..BF -> D0 90..9F)
            em.emit("cmp", "dl", "0xD0")
            em.emit("jne", ".chk_d1")
            em.emit("cmp", "r9b", "0xB0")
            em.emit("jb", ".store2")
            em.emit("cmp", "r9b", "0xBF")
            em.emit("ja", ".store2")
            em.emit("sub", "r9b", "0x20")
            em.emit("jmp", ".store2")
            em.raw_line(".chk_d1:")
            em.emit("cmp", "dl", "0xD1")
            em.emit("jne", ".chk_c3")
            # Cyrillic lower 0x0440..0x044F (D1 80..8F -> D0 A0..AF)
            em.emit("cmp", "r9b", "0x80")
            em.emit("jb", ".store2")
            em.emit("cmp", "r9b", "0x8F")
            em.emit("ja", ".chk_d1_hi")
            em.emit("mov", "dl", "0xD0")
            em.emit("add", "r9b", "0x20")
            em.emit("jmp", ".store2")
            em.raw_line(".chk_d1_hi:")
            # Cyrillic lower 0x0450..0x045F (D1 90..9F -> D0 80..8F)
            em.emit("cmp", "r9b", "0x90")
            em.emit("jb", ".store2")
            em.emit("cmp", "r9b", "0x9F")
            em.emit("ja", ".store2")
            em.emit("mov", "dl", "0xD0")
            em.emit("sub", "r9b", "0x10")
            em.emit("jmp", ".store2")
            em.raw_line(".chk_c3:")
            em.emit("cmp", "dl", "0xC3")
            em.emit("jne", ".store")
            em.emit("cmp", "r9b", "0xA0")
            em.emit("jb", ".store2")
            em.emit("cmp", "r9b", "0xB7")
            em.emit("je", ".store2")
            em.emit("cmp", "r9b", "0xBE")
            em.emit("ja", ".store2")
            em.emit("sub", "r9b", "0x20")
        else:
            # Cyrillic upper: D0 90..9F->D0 B0..BF, D0 A0..AF->D1 80..8F, D0 80..8F->D1 90..9F
            em.emit("cmp", "dl", "0xD0")
            em.emit("jne", ".chk_c3")
            em.emit("cmp", "r9b", "0x80")
            em.emit("jb", ".store2")
            em.emit("cmp", "r9b", "0x8F")
            em.emit("ja", ".chk_d0_mid")
            em.emit("mov", "dl", "0xD1")
            em.emit("add", "r9b", "0x10")
            em.emit("jmp", ".store2")
            em.raw_line(".chk_d0_mid:")
            em.emit("cmp", "r9b", "0x9F")
            em.emit("ja", ".chk_d0_hi")
            em.emit("add", "r9b", "0x20")
            em.emit("jmp", ".store2")
            em.raw_line(".chk_d0_hi:")
            em.emit("cmp", "r9b", "0xAF")
            em.emit("ja", ".store2")
            em.emit("mov", "dl", "0xD1")
            em.emit("sub", "r9b", "0x20")
            em.emit("jmp", ".store2")
            em.raw_line(".chk_c3:")
            em.emit("cmp", "dl", "0xC3")
            em.emit("jne", ".store")
            em.emit("cmp", "r9b", "0x80")
            em.emit("jb", ".store2")
            em.emit("cmp", "r9b", "0x97")
            em.emit("je", ".store2")
            em.emit("cmp", "r9b", "0x9E")
            em.emit("ja", ".store2")
            em.emit("add", "r9b", "0x20")
        em.raw_line(".store2:")
        em.emit("mov", "[rax + rcx]", "dl")
        em.emit("mov", "[rax + rcx + 1]", "r9b")
        em.emit("add", "rcx", "2")
        em.emit("jmp", ".loop")
        em.raw_line(".done:")
        em.emit("mov", "byte [rax + rcx]", "0")
        em.emit("add", "rsp", "32")
        em.emit("pop", "r13")
        em.emit("pop", "r12")
        em.emit("pop", "rbp")
        em.emit("ret")


def _rt_str_lower(em: AsmEmitter) -> None:
    _emit_str_case(em, "_rt_str_lower", to_upper=False)


def _rt_str_upper(em: AsmEmitter) -> None:
    _emit_str_case(em, "_rt_str_upper", to_upper=True)


def _rt_str_strip(em: AsmEmitter) -> None:
    _emit_fn(em, "_rt_str_strip")
    with em.indented():
        em.emit("push", "rbp")
        em.emit("mov", "rbp", "rsp")
        em.emit("push", "rbx")
        em.emit("push", "r12")
        em.emit("push", "r13")
        em.emit("push", "rsi")
        em.emit("push", "rdi")
        em.emit("sub", "rsp", "40")
        em.emit("mov", "rbx", "rcx")
        em.emit("mov", "r12", "rcx")
        em.emit("call", "FasmStrLen")
        em.emit("lea", "r13", "[r12 + rax]")
        em.raw_line(".lws:")
        em.emit("cmp", "r12", "r13")
        em.emit("je", ".alloc")
        em.emit("movzx", "eax", "byte [r12]")
        em.emit("cmp", "al", "' '")
        em.emit("je", ".ladv")
        em.emit("cmp", "al", "9")
        em.emit("je", ".ladv")
        em.emit("cmp", "al", "10")
        em.emit("je", ".ladv")
        em.emit("cmp", "al", "13")
        em.emit("jne", ".rws")
        em.raw_line(".ladv:")
        em.emit("inc", "r12")
        em.emit("jmp", ".lws")
        em.raw_line(".rws:")
        em.emit("cmp", "r13", "r12")
        em.emit("je", ".alloc")
        em.emit("movzx", "eax", "byte [r13 - 1]")
        em.emit("cmp", "al", "' '")
        em.emit("je", ".radv")
        em.emit("cmp", "al", "9")
        em.emit("je", ".radv")
        em.emit("cmp", "al", "10")
        em.emit("je", ".radv")
        em.emit("cmp", "al", "13")
        em.emit("jne", ".alloc")
        em.raw_line(".radv:")
        em.emit("dec", "r13")
        em.emit("jmp", ".rws")
        em.raw_line(".alloc:")
        em.emit("sub", "r13", "r12")
        em.emit("mov", "rcx", "r13")
        em.emit("call", "_rt_str_alloc")
        em.emit("mov", "rdi", "rax")
        em.emit("mov", "r8", "rax")
        em.emit("mov", "rsi", "r12")
        em.emit("mov", "rcx", "r13")
        em.emit("rep", "movsb")
        em.emit("mov", "byte [rdi]", "0")
        em.emit("mov", "rax", "r8")
        em.emit("add", "rsp", "40")
        em.emit("pop", "rdi")
        em.emit("pop", "rsi")
        em.emit("pop", "r13")
        em.emit("pop", "r12")
        em.emit("pop", "rbx")
        em.emit("pop", "rbp")
        em.emit("ret")


def _rt_str_startswith(em: AsmEmitter) -> None:
    _emit_fn(em, "_rt_str_startswith")
    with em.indented():
        em.emit("push", "rsi")
        em.emit("push", "rdi")
        em.emit("push", "r12")
        em.emit("push", "r13")
        em.emit("push", "r14")
        em.emit("sub", "rsp", "32")
        em.emit("mov", "r12", "rcx")
        em.emit("mov", "r13", "rdx")
        em.emit("call", "FasmStrLen")
        em.emit("mov", "r14", "rax")
        em.emit("mov", "rcx", "r13")
        em.emit("call", "FasmStrLen")
        em.emit("cmp", "rax", "r14")
        em.emit("ja", ".no")
        em.emit("test", "rax", "rax")
        em.emit("jz", ".yes")
        em.emit("mov", "rsi", "r12")
        em.emit("mov", "rdi", "r13")
        em.emit("mov", "rcx", "rax")
        em.emit("repe", "cmpsb")
        em.emit("jne", ".no")
        em.raw_line(".yes:")
        em.emit("mov", "eax", "1")
        em.emit("jmp", ".done")
        em.raw_line(".no:")
        em.emit("xor", "eax", "eax")
        em.raw_line(".done:")
        em.emit("add", "rsp", "32")
        em.emit("pop", "r14")
        em.emit("pop", "r13")
        em.emit("pop", "r12")
        em.emit("pop", "rdi")
        em.emit("pop", "rsi")
        em.emit("ret")


def _rt_str_endswith(em: AsmEmitter) -> None:
    _emit_fn(em, "_rt_str_endswith")
    with em.indented():
        em.emit("push", "rsi")
        em.emit("push", "rdi")
        em.emit("push", "r12")
        em.emit("push", "r13")
        em.emit("push", "r14")
        em.emit("sub", "rsp", "32")
        em.emit("mov", "r12", "rcx")
        em.emit("mov", "r13", "rdx")
        em.emit("call", "FasmStrLen")
        em.emit("mov", "r14", "rax")
        em.emit("mov", "rcx", "r13")
        em.emit("call", "FasmStrLen")
        em.emit("cmp", "rax", "r14")
        em.emit("ja", ".no")
        em.emit("test", "rax", "rax")
        em.emit("jz", ".yes")
        em.emit("sub", "r14", "rax")
        em.emit("lea", "rsi", "[r12 + r14]")
        em.emit("mov", "rdi", "r13")
        em.emit("mov", "rcx", "rax")
        em.emit("repe", "cmpsb")
        em.emit("jne", ".no")
        em.raw_line(".yes:")
        em.emit("mov", "eax", "1")
        em.emit("jmp", ".done")
        em.raw_line(".no:")
        em.emit("xor", "eax", "eax")
        em.raw_line(".done:")
        em.emit("add", "rsp", "32")
        em.emit("pop", "r14")
        em.emit("pop", "r13")
        em.emit("pop", "r12")
        em.emit("pop", "rdi")
        em.emit("pop", "rsi")
        em.emit("ret")


def _rt_str_contains(em: AsmEmitter) -> None:
    _emit_fn(em, "_rt_str_contains")
    with em.indented():
        em.emit("sub", "rsp", "40")
        em.emit("call", "_rt_str_find")
        em.emit("test", "rax", "rax")
        em.emit("setge", "al")
        em.emit("movzx", "eax", "al")
        em.emit("add", "rsp", "40")
        em.emit("ret")


def _rt_list_new(em: AsmEmitter) -> None:
    _emit_fn(em, "_rt_list_new")
    with em.indented():
        em.emit("push", "rbp")
        em.emit("mov", "rbp", "rsp")
        em.emit("push", "r12")
        em.emit("push", "r13")
        em.emit("sub", "rsp", "32")
        em.emit("cmp", "rcx", "4")
        em.emit("jge", ".cap_ok")
        em.emit("mov", "rcx", "4")
        em.raw_line(".cap_ok:")
        em.emit("mov", "r12", "rcx")
        em.emit("mov", "rcx", "24")
        em.emit("call", "_rt_alloc")
        em.emit("mov", "r13", "rax")
        em.emit("mov", "rcx", "r12")
        em.emit("shl", "rcx", "3")
        em.emit("call", "_rt_alloc")
        em.emit("mov", "qword [r13]", "0")
        em.emit("mov", "[r13 + 8]", "r12")
        em.emit("mov", "[r13 + 16]", "rax")
        em.emit("mov", "rax", "r13")
        em.emit("add", "rsp", "32")
        em.emit("pop", "r13")
        em.emit("pop", "r12")
        em.emit("pop", "rbp")
        em.emit("ret")


def _rt_list_append(em: AsmEmitter) -> None:
    _emit_fn(em, "_rt_list_append")
    with em.indented():
        em.emit("push", "rbp")
        em.emit("mov", "rbp", "rsp")
        em.emit("push", "r12")
        em.emit("push", "r13")
        em.emit("sub", "rsp", "32")
        em.emit("mov", "r12", "rcx")
        em.emit("mov", "r13", "rdx")
        em.emit("mov", "rax", "[r12]")
        em.emit("cmp", "rax", "[r12 + 8]")
        em.emit("jb", ".store")
        em.emit("mov", "rdx", "[r12 + 8]")
        em.emit("shl", "rdx", "1")
        em.emit("mov", "[r12 + 8]", "rdx")
        em.emit("shl", "rdx", "3")
        em.emit("mov", "rcx", "[r12 + 16]")
        em.emit("call", "_rt_realloc")
        em.emit("mov", "[r12 + 16]", "rax")
        em.raw_line(".store:")
        em.emit("mov", "rax", "[r12]")
        em.emit("mov", "rcx", "[r12 + 16]")
        em.emit("mov", "[rcx + rax * 8]", "r13")
        em.emit("inc", "qword [r12]")
        em.emit("add", "rsp", "32")
        em.emit("pop", "r13")
        em.emit("pop", "r12")
        em.emit("pop", "rbp")
        em.emit("ret")


def _rt_list_get(em: AsmEmitter) -> None:
    _emit_fn(em, "_rt_list_get")
    with em.indented():
        em.emit("push", "rbp")
        em.emit("mov", "rbp", "rsp")
        em.emit("sub", "rsp", "32")
        em.emit("mov", "rax", "[rcx]")
        em.emit("test", "rdx", "rdx")
        em.emit("jge", ".chk")
        em.emit("add", "rdx", "rax")
        em.raw_line(".chk:")
        em.emit("test", "rdx", "rdx")
        em.emit("jl", ".oob")
        em.emit("cmp", "rdx", "rax")
        em.emit("jge", ".oob")
        em.emit("mov", "rcx", "[rcx + 16]")
        em.emit("mov", "rax", "[rcx + rdx * 8]")
        em.emit("add", "rsp", "32")
        em.emit("pop", "rbp")
        em.emit("ret")
        em.raw_line(".oob:")
        em.emit("mov", "rcx", "_rt_err_idx")
        em.emit("mov", "rdx", "4")
        em.emit("call", "_rt_write_err_exit")


def _rt_list_set(em: AsmEmitter) -> None:
    _emit_fn(em, "_rt_list_set")
    with em.indented():
        em.emit("push", "rbp")
        em.emit("mov", "rbp", "rsp")
        em.emit("sub", "rsp", "32")
        em.emit("mov", "rax", "[rcx]")
        em.emit("test", "rdx", "rdx")
        em.emit("jge", ".chk")
        em.emit("add", "rdx", "rax")
        em.raw_line(".chk:")
        em.emit("test", "rdx", "rdx")
        em.emit("jl", ".oob")
        em.emit("cmp", "rdx", "rax")
        em.emit("jge", ".oob")
        em.emit("mov", "rcx", "[rcx + 16]")
        em.emit("mov", "[rcx + rdx * 8]", "r8")
        em.emit("add", "rsp", "32")
        em.emit("pop", "rbp")
        em.emit("ret")
        em.raw_line(".oob:")
        em.emit("mov", "rcx", "_rt_err_idx")
        em.emit("mov", "rdx", "4")
        em.emit("call", "_rt_write_err_exit")


def _rt_list_pop(em: AsmEmitter) -> None:
    _emit_fn(em, "_rt_list_pop")
    with em.indented():
        em.emit("push", "rbp")
        em.emit("mov", "rbp", "rsp")
        em.emit("sub", "rsp", "32")
        em.emit("mov", "r9", "[rcx]")
        em.emit("test", "r9", "r9")
        em.emit("jz", ".empty")
        em.emit("test", "r8", "r8")
        em.emit("jnz", ".with_idx")
        em.emit("lea", "rdx", "[r9 - 1]")
        em.emit("jmp", ".chk")
        em.raw_line(".with_idx:")
        em.emit("test", "rdx", "rdx")
        em.emit("jge", ".chk")
        em.emit("add", "rdx", "r9")
        em.raw_line(".chk:")
        em.emit("test", "rdx", "rdx")
        em.emit("jl", ".oob")
        em.emit("cmp", "rdx", "r9")
        em.emit("jge", ".oob")
        em.emit("mov", "r10", "[rcx + 16]")
        em.emit("mov", "rax", "[r10 + rdx * 8]")
        em.emit("dec", "r9")
        em.emit("mov", "[rcx]", "r9")
        em.raw_line(".shift:")
        em.emit("cmp", "rdx", "r9")
        em.emit("jge", ".done")
        em.emit("mov", "r11", "[r10 + rdx * 8 + 8]")
        em.emit("mov", "[r10 + rdx * 8]", "r11")
        em.emit("inc", "rdx")
        em.emit("jmp", ".shift")
        em.raw_line(".done:")
        em.emit("add", "rsp", "32")
        em.emit("pop", "rbp")
        em.emit("ret")
        em.raw_line(".empty:")
        em.emit("mov", "rcx", "_rt_err_pop")
        em.emit("mov", "rdx", "6")
        em.emit("call", "_rt_write_err_exit")
        em.raw_line(".oob:")
        em.emit("mov", "rcx", "_rt_err_idx")
        em.emit("mov", "rdx", "4")
        em.emit("call", "_rt_write_err_exit")


def _rt_list_contains(em: AsmEmitter) -> None:
    _emit_fn(em, "_rt_list_contains")
    with em.indented():
        em.emit("push", "rbp")
        em.emit("mov", "rbp", "rsp")
        em.emit("push", "r12")
        em.emit("push", "r13")
        em.emit("push", "r14")
        em.emit("push", "r15")
        em.emit("sub", "rsp", "32")
        em.emit("mov", "r12", "[rcx + 16]")
        em.emit("mov", "r13", "[rcx]")
        em.emit("mov", "r14", "rdx")
        em.emit("mov", "r15", "r8")
        em.emit("xor", "edx", "edx")
        em.raw_line(".loop:")
        em.emit("cmp", "rdx", "r13")
        em.emit("jge", ".not_found")
        em.emit("mov", "rcx", "[r12 + rdx * 8]")
        em.emit("cmp", "r15", "2")
        em.emit("je", ".cmp_str")
        em.emit("cmp", "r15", "1")
        em.emit("je", ".cmp_flt")
        em.emit("cmp", "rcx", "r14")
        em.emit("je", ".found")
        em.emit("jmp", ".next")
        em.raw_line(".cmp_flt:")
        em.emit("movq", "xmm0", "rcx")
        em.emit("movq", "xmm1", "r14")
        em.emit("ucomisd", "xmm0", "xmm1")
        em.emit("jp", ".next")
        em.emit("je", ".found")
        em.emit("jmp", ".next")
        em.raw_line(".cmp_str:")
        em.emit("push", "rdx")
        em.emit("sub", "rsp", "40")
        em.emit("mov", "rdx", "r14")
        em.emit("call", "FasmStrCmp")
        em.emit("add", "rsp", "40")
        em.emit("pop", "rdx")
        em.emit("test", "eax", "eax")
        em.emit("jnz", ".found")
        em.raw_line(".next:")
        em.emit("inc", "rdx")
        em.emit("jmp", ".loop")
        em.raw_line(".found:")
        em.emit("mov", "eax", "1")
        em.emit("jmp", ".done")
        em.raw_line(".not_found:")
        em.emit("xor", "eax", "eax")
        em.raw_line(".done:")
        em.emit("add", "rsp", "32")
        em.emit("pop", "r15")
        em.emit("pop", "r14")
        em.emit("pop", "r13")
        em.emit("pop", "r12")
        em.emit("pop", "rbp")
        em.emit("ret")


def _rt_int_hash(em: AsmEmitter) -> None:
    _emit_fn(em, "_rt_int_hash")
    with em.indented():
        em.emit("mov", "rax", "rcx")
        em.emit("mov", "rdx", "09E3779B97F4A7C15h")
        em.emit("xor", "rax", "rdx")
        em.emit("mov", "rdx", "0BF58476D1CE4E5B9h")
        em.emit("imul", "rax", "rdx")
        em.emit("mov", "rdx", "rax")
        em.emit("shr", "rdx", "30")
        em.emit("xor", "rax", "rdx")
        em.emit("test", "rax", "rax")
        em.emit("jz", ".hfix")
        em.emit("cmp", "rax", "-1")
        em.emit("jne", ".ok")
        em.raw_line(".hfix:")
        em.emit("mov", "rax", "1")
        em.raw_line(".ok:")
        em.emit("ret")


def _rt_tuple_get_dyn(em: AsmEmitter) -> None:
    # rcx=pTuple, rdx=idx -> rax=element (O(1) with negative-index normalization & bounds check)
    _emit_fn(em, "_rt_tuple_get_dyn")
    with em.indented():
        em.emit("mov", "r8", "[rcx]")
        em.emit("test", "rdx", "rdx")
        em.emit("jns", ".chk")
        em.emit("add", "rdx", "r8")
        em.raw_line(".chk:")
        em.emit("cmp", "rdx", "0")
        em.emit("jl", ".oob")
        em.emit("cmp", "rdx", "r8")
        em.emit("jge", ".oob")
        em.emit("mov", "rax", "[rcx + 8 + rdx * 8]")
        em.emit("ret")
        em.raw_line(".oob:")
        em.emit("sub", "rsp", "40")
        em.emit("mov", "rcx", "_rt_err_idx")
        em.emit("mov", "rdx", "4")
        em.emit("call", "_rt_write_err_exit")


def _rt_dict_new(em: AsmEmitter) -> None:
    _emit_fn(em, "_rt_dict_new")
    with em.indented():
        em.emit("push", "rbp")
        em.emit("mov", "rbp", "rsp")
        em.emit("push", "r12")
        em.emit("push", "r13")
        em.emit("push", "r14")
        em.emit("sub", "rsp", "40")
        em.emit("mov", "r12", "rcx")
        em.emit("mov", "rcx", "16")
        em.emit("call", "FasmDictCreate")
        em.emit("test", "rax", "rax")
        em.emit("jnz", ".tbl_ok")
        em.emit("mov", "rcx", "_rt_err_oom")
        em.emit("mov", "rdx", "36")
        em.emit("call", "_rt_write_err_exit")
        em.raw_line(".tbl_ok:")
        em.emit("mov", "r13", "rax")
        em.emit("mov", "rcx", "16")
        em.emit("call", "_rt_list_new")
        em.emit("mov", "r14", "rax")
        em.emit("mov", "rcx", "24")
        em.emit("call", "_rt_alloc_dict")
        em.emit("mov", "[rax]", "r13")
        em.emit("mov", "[rax + 8]", "r14")
        em.emit("mov", "[rax + 16]", "r12")
        em.emit("add", "rsp", "40")
        em.emit("pop", "r14")
        em.emit("pop", "r13")
        em.emit("pop", "r12")
        em.emit("pop", "rbp")
        em.emit("ret")


def _rt_dict_int_set(em: AsmEmitter) -> None:
    _emit_fn(em, "_rt_dict_int_set")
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
        em.emit("sub", "rsp", "40")
        em.emit("mov", "rbx", "rcx")
        em.emit("mov", "rsi", "rdx")
        em.emit("mov", "r12", "r8")
        em.emit("mov", "rcx", "rsi")
        em.emit("call", "_rt_int_hash")
        em.emit("mov", "r13", "rax")
        em.emit("mov", "r14", "[rbx]")
        em.emit("dec", "r14")
        em.emit("and", "rax", "r14")
        em.emit("mov", "rdi", "rax")
        em.emit("xor", "r15d", "r15d")  # first tombstone slot ptr
        em.emit("xor", "r11d", "r11d")  # probe counter
        em.raw_line(".probe:")
        em.emit("cmp", "r11", "[rbx]")
        em.emit("jge", ".use_tomb_or_done")
        em.emit("lea", "rax", "[rdi + rdi * 2]")
        em.emit("shl", "rax", "3")
        em.emit("lea", "rcx", "[rbx + 16 + rax]")
        em.emit("mov", "rax", "[rcx]")
        em.emit("test", "rax", "rax")
        em.emit("jz", ".empty")
        em.emit("cmp", "rax", "-1")
        em.emit("jne", ".chk_eq")
        em.emit("test", "r15", "r15")
        em.emit("jnz", ".next")
        em.emit("mov", "r15", "rcx")
        em.emit("jmp", ".next")
        em.raw_line(".chk_eq:")
        em.emit("cmp", "rax", "r13")
        em.emit("jne", ".next")
        em.emit("cmp", "[rcx + 8]", "rsi")
        em.emit("je", ".update")
        em.raw_line(".next:")
        em.emit("inc", "rdi")
        em.emit("and", "rdi", "r14")
        em.emit("inc", "r11")
        em.emit("jmp", ".probe")
        em.raw_line(".use_tomb_or_done:")
        em.emit("test", "r15", "r15")
        em.emit("jz", ".done")
        em.emit("jmp", ".fill_tomb")
        em.raw_line(".empty:")
        em.emit("test", "r15", "r15")
        em.emit("jnz", ".fill_tomb")
        em.emit("mov", "[rcx]", "r13")
        em.emit("mov", "[rcx + 8]", "rsi")
        em.emit("mov", "[rcx + 16]", "r12")
        em.emit("inc", "qword [rbx + 8]")
        em.emit("jmp", ".done")
        em.raw_line(".fill_tomb:")
        # Tombstone already counted in used_slots ([rbx + 8]).
        em.emit("mov", "[r15]", "r13")
        em.emit("mov", "[r15 + 8]", "rsi")
        em.emit("mov", "[r15 + 16]", "r12")
        em.emit("jmp", ".done")
        em.raw_line(".update:")
        em.emit("mov", "[rcx + 16]", "r12")
        em.raw_line(".done:")
        em.emit("add", "rsp", "40")
        em.emit("pop", "r15")
        em.emit("pop", "r14")
        em.emit("pop", "r13")
        em.emit("pop", "r12")
        em.emit("pop", "rdi")
        em.emit("pop", "rsi")
        em.emit("pop", "rbx")
        em.emit("pop", "rbp")
        em.emit("ret")


def _rt_dict_find_slot(em: AsmEmitter) -> None:
    _emit_fn(em, "_rt_dict_find_slot")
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
        em.emit("sub", "rsp", "40")
        em.emit("mov", "rbx", "[rcx]")
        em.emit("mov", "r15", "[rcx + 16]")
        em.emit("mov", "rsi", "rdx")
        em.emit("mov", "rcx", "rsi")
        em.emit("test", "r15", "r15")
        em.emit("jnz", ".ihash")
        em.emit("call", "FasmStrHash")
        em.emit("jmp", ".after_hash")
        em.raw_line(".ihash:")
        em.emit("call", "_rt_int_hash")
        em.raw_line(".after_hash:")
        em.emit("mov", "r13", "rax")
        em.emit("mov", "r14", "[rbx]")
        em.emit("dec", "r14")
        em.emit("and", "rax", "r14")
        em.emit("mov", "rdi", "rax")
        em.emit("xor", "r12d", "r12d")
        em.raw_line(".probe:")
        em.emit("cmp", "r12", "[rbx]")
        em.emit("jge", ".miss")
        em.emit("lea", "rax", "[rdi + rdi * 2]")
        em.emit("shl", "rax", "3")
        em.emit("lea", "rcx", "[rbx + 16 + rax]")
        em.emit("mov", "rax", "[rcx]")
        em.emit("test", "rax", "rax")
        em.emit("jz", ".miss")
        em.emit("cmp", "rax", "r13")
        em.emit("jne", ".next")
        em.emit("test", "r15", "r15")
        em.emit("jnz", ".icmp")
        em.emit("push", "rcx")
        em.emit("sub", "rsp", "40")
        em.emit("mov", "rcx", "[rcx + 8]")
        em.emit("mov", "rdx", "rsi")
        em.emit("call", "FasmStrCmp")
        em.emit("add", "rsp", "40")
        em.emit("pop", "rcx")
        em.emit("test", "eax", "eax")
        em.emit("jnz", ".hit")
        em.emit("jmp", ".next")
        em.raw_line(".icmp:")
        em.emit("cmp", "[rcx + 8]", "rsi")
        em.emit("je", ".hit")
        em.raw_line(".next:")
        em.emit("inc", "rdi")
        em.emit("and", "rdi", "r14")
        em.emit("inc", "r12")
        em.emit("jmp", ".probe")
        em.raw_line(".hit:")
        em.emit("mov", "rax", "rcx")
        em.emit("jmp", ".done")
        em.raw_line(".miss:")
        em.emit("xor", "eax", "eax")
        em.raw_line(".done:")
        em.emit("add", "rsp", "40")
        em.emit("pop", "r15")
        em.emit("pop", "r14")
        em.emit("pop", "r13")
        em.emit("pop", "r12")
        em.emit("pop", "rdi")
        em.emit("pop", "rsi")
        em.emit("pop", "rbx")
        em.emit("pop", "rbp")
        em.emit("ret")


def _rt_dict_has(em: AsmEmitter) -> None:
    _emit_fn(em, "_rt_dict_has")
    with em.indented():
        em.emit("push", "rbp")
        em.emit("mov", "rbp", "rsp")
        em.emit("sub", "rsp", "32")
        em.emit("call", "_rt_dict_find_slot")
        em.emit("test", "rax", "rax")
        em.emit("setnz", "al")
        em.emit("movzx", "eax", "al")
        em.emit("add", "rsp", "32")
        em.emit("pop", "rbp")
        em.emit("ret")


def _rt_dict_grow(em: AsmEmitter) -> None:
    _emit_fn(em, "_rt_dict_grow")
    with em.indented():
        em.emit("push", "rbp")
        em.emit("mov", "rbp", "rsp")
        em.emit("push", "rbx")
        em.emit("push", "r12")
        em.emit("push", "r13")
        em.emit("push", "r14")
        em.emit("push", "r15")
        em.emit("sub", "rsp", "56")
        em.emit("mov", "r12", "rcx")
        em.emit("mov", "rax", "[r12]")
        em.emit("mov", "[rbp - 48]", "rax")  # save old_table for FasmDictFree
        em.emit("mov", "rcx", "[rax]")       # old_cap
        em.emit("mov", "r14", "[r12 + 8]")   # pKeys
        em.emit("mov", "rdx", "[r14]")       # live_count
        # Choose new_cap: shrink if <12.5% live (and >16), compact if <25% live, else double.
        em.emit("mov", "rax", "rdx")
        em.emit("shl", "rax", "2")
        em.emit("cmp", "rax", "rcx")
        em.emit("jae", ".double_cap")
        em.emit("cmp", "rcx", "16")
        em.emit("jbe", ".alloc_tbl")
        em.emit("mov", "rax", "rdx")
        em.emit("shl", "rax", "3")
        em.emit("cmp", "rax", "rcx")
        em.emit("jae", ".alloc_tbl")
        em.emit("shr", "rcx", "1")
        em.emit("jmp", ".alloc_tbl")
        em.raw_line(".double_cap:")
        em.emit("shl", "rcx", "1")
        em.raw_line(".alloc_tbl:")
        em.emit("call", "FasmDictCreate")
        em.emit("test", "rax", "rax")
        em.emit("jnz", ".tbl_ok")
        em.emit("mov", "rcx", "_rt_err_oom")
        em.emit("mov", "rdx", "36")
        em.emit("call", "_rt_write_err_exit")
        em.raw_line(".tbl_ok:")
        em.emit("mov", "r13", "rax")
        em.emit("xor", "r15d", "r15d")
        em.raw_line(".loop:")
        em.emit("cmp", "r15", "[r14]")
        em.emit("jge", ".swap")
        em.emit("mov", "rcx", "r14")
        em.emit("mov", "rdx", "r15")
        em.emit("call", "_rt_list_get")
        em.emit("mov", "rbx", "rax")
        em.emit("mov", "rcx", "r12")
        em.emit("mov", "rdx", "rbx")
        em.emit("call", "_rt_dict_find_slot")
        em.emit("mov", "r8", "[rax + 16]")
        em.emit("mov", "rcx", "r13")
        em.emit("mov", "rdx", "rbx")
        em.emit("cmp", "qword [r12 + 16]", "0")
        em.emit("jne", ".int_ins")
        em.emit("call", "FasmDictSet")
        em.emit("jmp", ".next")
        em.raw_line(".int_ins:")
        em.emit("call", "_rt_dict_int_set")
        em.raw_line(".next:")
        em.emit("inc", "r15")
        em.emit("jmp", ".loop")
        em.raw_line(".swap:")
        em.emit("mov", "[r12]", "r13")
        em.emit("mov", "rcx", "[rbp - 48]")
        em.emit("call", "FasmDictFree")
        em.emit("add", "rsp", "56")
        em.emit("pop", "r15")
        em.emit("pop", "r14")
        em.emit("pop", "r13")
        em.emit("pop", "r12")
        em.emit("pop", "rbx")
        em.emit("pop", "rbp")
        em.emit("ret")


def _rt_dict_set(em: AsmEmitter) -> None:
    _emit_fn(em, "_rt_dict_set")
    with em.indented():
        em.emit("push", "rbp")
        em.emit("mov", "rbp", "rsp")
        em.emit("push", "r12")
        em.emit("push", "r13")
        em.emit("push", "r14")
        em.emit("push", "r15")
        em.emit("sub", "rsp", "32")
        em.emit("mov", "r12", "rcx")
        em.emit("mov", "r13", "rdx")
        em.emit("mov", "r14", "r8")
        em.emit("call", "_rt_dict_find_slot")
        em.emit("test", "rax", "rax")
        em.emit("jz", ".insert_new")
        em.emit("mov", "[rax + 16]", "r14")
        em.emit("jmp", ".done")
        em.raw_line(".insert_new:")
        em.emit("mov", "rax", "[r12]")
        em.emit("mov", "rcx", "[rax + 8]")
        em.emit("shl", "rcx", "1")
        em.emit("cmp", "rcx", "[rax]")
        em.emit("jb", ".do_insert")
        em.emit("mov", "rcx", "r12")
        em.emit("call", "_rt_dict_grow")
        em.raw_line(".do_insert:")
        em.emit("mov", "rcx", "[r12]")
        em.emit("mov", "rdx", "r13")
        em.emit("mov", "r8", "r14")
        em.emit("cmp", "qword [r12 + 16]", "0")
        em.emit("jne", ".int_set")
        em.emit("call", "FasmDictSet")
        em.emit("jmp", ".push_key")
        em.raw_line(".int_set:")
        em.emit("call", "_rt_dict_int_set")
        em.raw_line(".push_key:")
        em.emit("mov", "rcx", "[r12 + 8]")
        em.emit("mov", "rdx", "r13")
        em.emit("call", "_rt_list_append")
        em.raw_line(".done:")
        em.emit("add", "rsp", "32")
        em.emit("pop", "r15")
        em.emit("pop", "r14")
        em.emit("pop", "r13")
        em.emit("pop", "r12")
        em.emit("pop", "rbp")
        em.emit("ret")


def _rt_dict_get(em: AsmEmitter) -> None:
    _emit_fn(em, "_rt_dict_get")
    with em.indented():
        em.emit("push", "rbp")
        em.emit("mov", "rbp", "rsp")
        em.emit("push", "r12")
        em.emit("push", "r13")
        em.emit("sub", "rsp", "32")
        em.emit("mov", "r12", "rcx")
        em.emit("mov", "r13", "rdx")
        em.emit("call", "_rt_dict_find_slot")
        em.emit("test", "rax", "rax")
        em.emit("jz", ".missing")
        em.emit("cmp", "qword [r12 + 16]", "0")
        em.emit("jne", ".from_slot")
        em.emit("mov", "rcx", "[r12]")
        em.emit("mov", "rdx", "r13")
        em.emit("xor", "r8d", "r8d")
        em.emit("call", "FasmDictGet")
        em.emit("jmp", ".done")
        em.raw_line(".from_slot:")
        em.emit("mov", "rax", "[rax + 16]")
        em.raw_line(".done:")
        em.emit("add", "rsp", "32")
        em.emit("pop", "r13")
        em.emit("pop", "r12")
        em.emit("pop", "rbp")
        em.emit("ret")
        em.raw_line(".missing:")
        em.emit("mov", "rcx", "_rt_err_key")
        em.emit("mov", "rdx", "5")
        em.emit("call", "_rt_write_err_exit")


def _rt_dict_get_default(em: AsmEmitter) -> None:
    _emit_fn(em, "_rt_dict_get_default")
    with em.indented():
        em.emit("push", "rbp")
        em.emit("mov", "rbp", "rsp")
        em.emit("push", "r12")
        em.emit("push", "r13")
        em.emit("push", "r14")
        em.emit("sub", "rsp", "40")
        em.emit("mov", "r12", "rcx")
        em.emit("mov", "r13", "rdx")
        em.emit("mov", "r14", "r8")
        em.emit("call", "_rt_dict_find_slot")
        em.emit("test", "rax", "rax")
        em.emit("jz", ".ret_def")
        em.emit("mov", "rax", "[rax + 16]")
        em.emit("jmp", ".done")
        em.raw_line(".ret_def:")
        em.emit("mov", "rax", "r14")
        em.raw_line(".done:")
        em.emit("add", "rsp", "40")
        em.emit("pop", "r14")
        em.emit("pop", "r13")
        em.emit("pop", "r12")
        em.emit("pop", "rbp")
        em.emit("ret")


def _rt_dict_key_at(em: AsmEmitter) -> None:
    _emit_fn(em, "_rt_dict_key_at")
    with em.indented():
        em.emit("mov", "rcx", "[rcx + 8]")
        em.emit("jmp", "_rt_list_get")


def _rt_print_int(em: AsmEmitter) -> None:
    _emit_fn(em, "_rt_print_int")
    with em.indented():
        em.emit("push", "rsi")
        em.emit("sub", "rsp", "64")
        em.emit("lea", "rsi", "[rsp + 64]")
        em.emit("xor", "r8d", "r8d")
        em.emit("mov", "rax", "rcx")
        em.emit("test", "rax", "rax")
        em.emit("jns", ".pos")
        em.emit("mov", "r8d", "1")
        em.emit("neg", "rax")
        em.raw_line(".pos:")
        em.emit("mov", "r9", "10")
        em.raw_line(".digits:")
        em.emit("xor", "edx", "edx")
        em.emit("div", "r9")
        em.emit("add", "dl", "'0'")
        em.emit("dec", "rsi")
        em.emit("mov", "[rsi]", "dl")
        em.emit("test", "rax", "rax")
        em.emit("jnz", ".digits")
        em.emit("test", "r8d", "r8d")
        em.emit("jz", ".emit")
        em.emit("dec", "rsi")
        em.emit("mov", "byte [rsi]", "'-'")
        em.raw_line(".emit:")
        em.emit("mov", "rcx", "rsi")
        em.emit("lea", "rdx", "[rsp + 64]")
        em.emit("sub", "rdx", "rsi")
        em.emit("call", "_rt_write_bytes")
        em.emit("add", "rsp", "64")
        em.emit("pop", "rsi")
        em.emit("ret")


def _rt_print_bool(em: AsmEmitter) -> None:
    _emit_fn(em, "_rt_print_bool")
    with em.indented():
        em.emit("push", "rbp")
        em.emit("mov", "rbp", "rsp")
        em.emit("sub", "rsp", "32")
        em.emit("call", "_rt_bool_to_str")
        em.emit("mov", "rcx", "rax")
        em.emit("call", "_rt_print_cstr")
        em.emit("add", "rsp", "32")
        em.emit("pop", "rbp")
        em.emit("ret")


def _rt_print_float(em: AsmEmitter) -> None:
    _emit_fn(em, "_rt_print_float")
    with em.indented():
        em.emit("push", "rbp")
        em.emit("mov", "rbp", "rsp")
        em.emit("sub", "rsp", "32")
        em.emit("movq", "xmm0", "rcx")
        em.emit("call", "_rt_float_to_str")
        em.emit("mov", "rcx", "rax")
        em.emit("call", "_rt_print_cstr")
        em.emit("add", "rsp", "32")
        em.emit("pop", "rbp")
        em.emit("ret")


def _rt_print_value(em: AsmEmitter) -> None:
    _emit_fn(em, "_rt_print_value")
    with em.indented():
        em.emit("push", "rbp")
        em.emit("mov", "rbp", "rsp")
        em.emit("push", "rbx")
        em.emit("push", "r12")
        em.emit("push", "r13")
        em.emit("push", "r14")
        em.emit("push", "r15")
        em.emit("sub", "rsp", "40")
        em.emit("mov", "r12", "rcx")
        em.emit("mov", "r13", "rdx")
        em.emit("mov", "r14", "r8")
        em.emit("mov", "rax", "[r13]")
        em.emit("cmp", "rax", "0")
        em.emit("je", ".p_int")
        em.emit("cmp", "rax", "1")
        em.emit("je", ".p_flt")
        em.emit("cmp", "rax", "2")
        em.emit("je", ".p_bool")
        em.emit("cmp", "rax", "3")
        em.emit("je", ".p_str")
        em.emit("cmp", "rax", "4")
        em.emit("je", ".p_list")
        em.emit("cmp", "rax", "5")
        em.emit("je", ".p_dict")
        em.emit("cmp", "rax", "6")
        em.emit("je", ".p_tuple")
        em.emit("cmp", "rax", "7")
        em.emit("je", ".p_set")
        em.emit("cmp", "rax", "8")
        em.emit("je", ".p_bytes")
        em.emit("jmp", ".done")
        em.raw_line(".p_int:")
        em.emit("mov", "rcx", "r12")
        em.emit("call", "_rt_int_to_str")
        em.emit("mov", "rcx", "rax")
        em.emit("call", "_rt_print_cstr")
        em.emit("jmp", ".done")
        em.raw_line(".p_flt:")
        em.emit("movq", "xmm0", "r12")
        em.emit("call", "_rt_float_to_str")
        em.emit("mov", "rcx", "rax")
        em.emit("call", "_rt_print_cstr")
        em.emit("jmp", ".done")
        em.raw_line(".p_bool:")
        em.emit("mov", "rcx", "r12")
        em.emit("call", "_rt_bool_to_str")
        em.emit("mov", "rcx", "rax")
        em.emit("call", "_rt_print_cstr")
        em.emit("jmp", ".done")
        em.raw_line(".p_str:")
        em.emit("test", "r14", "r14")
        em.emit("jz", ".p_str_raw")
        em.emit("mov", "rcx", "_rt_str_squote")
        em.emit("call", "_rt_print_cstr")
        em.emit("mov", "rcx", "r12")
        em.emit("call", "_rt_print_cstr")
        em.emit("mov", "rcx", "_rt_str_squote")
        em.emit("call", "_rt_print_cstr")
        em.emit("jmp", ".done")
        em.raw_line(".p_str_raw:")
        em.emit("mov", "rcx", "r12")
        em.emit("call", "_rt_print_cstr")
        em.emit("jmp", ".done")
        em.raw_line(".p_list:")
        em.emit("mov", "rcx", "_rt_str_lbrack")
        em.emit("call", "_rt_print_cstr")
        em.emit("xor", "r15d", "r15d")
        em.emit("mov", "rbx", "[r12]")
        em.raw_line(".lloop:")
        em.emit("cmp", "r15", "rbx")
        em.emit("jge", ".lend")
        em.emit("test", "r15", "r15")
        em.emit("jz", ".lno_comma")
        em.emit("mov", "rcx", "_rt_str_comma")
        em.emit("call", "_rt_print_cstr")
        em.raw_line(".lno_comma:")
        em.emit("mov", "rcx", "r12")
        em.emit("mov", "rdx", "r15")
        em.emit("call", "_rt_list_get")
        em.emit("mov", "rcx", "rax")
        em.emit("mov", "rdx", "[r13 + 8]")
        em.emit("mov", "r8", "1")
        em.emit("call", "_rt_print_value")
        em.emit("inc", "r15")
        em.emit("jmp", ".lloop")
        em.raw_line(".lend:")
        em.emit("mov", "rcx", "_rt_str_rbrack")
        em.emit("call", "_rt_print_cstr")
        em.emit("jmp", ".done")
        em.raw_line(".p_dict:")
        em.emit("mov", "rcx", "_rt_str_lbrace")
        em.emit("call", "_rt_print_cstr")
        em.emit("xor", "r15d", "r15d")
        em.emit("mov", "rax", "[r12 + 8]")
        em.emit("mov", "rbx", "[rax]")
        em.raw_line(".dloop:")
        em.emit("cmp", "r15", "rbx")
        em.emit("jge", ".dend")
        em.emit("test", "r15", "r15")
        em.emit("jz", ".dno_comma")
        em.emit("mov", "rcx", "_rt_str_comma")
        em.emit("call", "_rt_print_cstr")
        em.raw_line(".dno_comma:")
        em.emit("mov", "rcx", "r12")
        em.emit("mov", "rdx", "r15")
        em.emit("call", "_rt_dict_key_at")
        em.emit("mov", "r14", "rax")
        em.emit("mov", "rdx", "[r13 + 8]")
        em.emit("cmp", "qword [rdx]", "8")
        em.emit("je", ".d_boxed")
        em.emit("mov", "rcx", "r14")
        em.emit("mov", "r8", "1")
        em.emit("call", "_rt_print_value")
        em.emit("mov", "rcx", "_rt_str_colon")
        em.emit("call", "_rt_print_cstr")
        em.emit("mov", "rcx", "r12")
        em.emit("mov", "rdx", "r14")
        em.emit("call", "_rt_dict_get")
        em.emit("mov", "rcx", "rax")
        em.emit("mov", "rdx", "[r13 + 16]")
        em.emit("mov", "r8", "1")
        em.emit("call", "_rt_print_value")
        em.emit("jmp", ".d_next")
        em.raw_line(".d_boxed:")
        em.emit("mov", "rcx", "r12")
        em.emit("mov", "rdx", "r14")
        em.emit("call", "_rt_dict_get")
        em.emit("mov", "r14", "rax")
        em.emit("mov", "rcx", "[r14 + 8]")
        em.emit("mov", "rdx", "[r13 + 8]")
        em.emit("mov", "r8", "1")
        em.emit("call", "_rt_print_value")
        em.emit("mov", "rcx", "_rt_str_colon")
        em.emit("call", "_rt_print_cstr")
        em.emit("mov", "rcx", "[r14 + 16]")
        em.emit("mov", "rdx", "[r13 + 16]")
        em.emit("mov", "r8", "1")
        em.emit("call", "_rt_print_value")
        em.raw_line(".d_next:")
        em.emit("inc", "r15")
        em.emit("jmp", ".dloop")
        em.raw_line(".dend:")
        em.emit("mov", "rcx", "_rt_str_rbrace")
        em.emit("call", "_rt_print_cstr")
        em.emit("jmp", ".done")
        em.raw_line(".p_tuple:")
        em.emit("mov", "rcx", "_rt_str_lparen")
        em.emit("call", "_rt_print_cstr")
        em.emit("xor", "r15d", "r15d")
        em.emit("mov", "rbx", "[r13 + 8]")
        em.raw_line(".tloop:")
        em.emit("cmp", "r15", "rbx")
        em.emit("jge", ".tend")
        em.emit("test", "r15", "r15")
        em.emit("jz", ".tno_comma")
        em.emit("mov", "rcx", "_rt_str_comma")
        em.emit("call", "_rt_print_cstr")
        em.raw_line(".tno_comma:")
        em.emit("mov", "rcx", "[r12 + 8 + r15 * 8]")
        em.emit("mov", "rdx", "[r13 + 16 + r15 * 8]")
        em.emit("mov", "r8", "1")
        em.emit("call", "_rt_print_value")
        em.emit("inc", "r15")
        em.emit("jmp", ".tloop")
        em.raw_line(".tend:")
        em.emit("cmp", "rbx", "1")
        em.emit("jne", ".tclose")
        em.emit("mov", "rcx", "_rt_str_comma_bare")
        em.emit("call", "_rt_print_cstr")
        em.raw_line(".tclose:")
        em.emit("mov", "rcx", "_rt_str_rparen")
        em.emit("call", "_rt_print_cstr")
        em.emit("jmp", ".done")
        em.raw_line(".p_set:")
        em.emit("mov", "rax", "[r12 + 8]")
        em.emit("mov", "rbx", "[rax]")
        em.emit("test", "rbx", "rbx")
        em.emit("jnz", ".snonempty")
        em.emit("mov", "rcx", "_rt_str_empty_set")
        em.emit("call", "_rt_print_cstr")
        em.emit("jmp", ".done")
        em.raw_line(".snonempty:")
        em.emit("mov", "rcx", "_rt_str_lbrace")
        em.emit("call", "_rt_print_cstr")
        em.emit("xor", "r15d", "r15d")
        em.raw_line(".sloop:")
        em.emit("cmp", "r15", "rbx")
        em.emit("jge", ".send")
        em.emit("test", "r15", "r15")
        em.emit("jz", ".sno_comma")
        em.emit("mov", "rcx", "_rt_str_comma")
        em.emit("call", "_rt_print_cstr")
        em.raw_line(".sno_comma:")
        em.emit("mov", "rcx", "r12")
        em.emit("mov", "rdx", "r15")
        em.emit("call", "_rt_dict_key_at")
        em.emit("mov", "rdx", "[r13 + 8]")
        em.emit("cmp", "qword [rdx]", "6")
        em.emit("je", ".s_load_val")
        em.emit("cmp", "qword [rdx]", "8")
        em.emit("jne", ".s_use_key")
        em.raw_line(".s_load_val:")
        em.emit("mov", "rcx", "r12")
        em.emit("mov", "rdx", "rax")
        em.emit("call", "_rt_dict_get")
        em.emit("mov", "rdx", "[r13 + 8]")
        em.raw_line(".s_use_key:")
        em.emit("mov", "rcx", "rax")
        em.emit("mov", "r8", "1")
        em.emit("call", "_rt_print_value")
        em.emit("inc", "r15")
        em.emit("jmp", ".sloop")
        em.raw_line(".send:")
        em.emit("mov", "rcx", "_rt_str_rbrace")
        em.emit("call", "_rt_print_cstr")
        em.emit("jmp", ".done")
        em.raw_line(".p_bytes:")
        em.emit("mov", "rcx", "r12")
        em.emit("call", "_rt_print_bytes")
        em.raw_line(".done:")
        em.emit("add", "rsp", "40")
        em.emit("pop", "r15")
        em.emit("pop", "r14")
        em.emit("pop", "r13")
        em.emit("pop", "r12")
        em.emit("pop", "rbx")
        em.emit("pop", "rbp")
        em.emit("ret")


# SDK FFI wrapper helpers (json_fast.inc, net_https.inc, ui_fluent.inc).
def _rt_sdk_json_get_str(em: AsmEmitter) -> None:
    _emit_fn(em, "_rt_sdk_json_get_str")
    with em.indented():
        # RCX=pJson, RDX=pKey, R8=maxLen -> RAX=heap cstr
        em.emit("push", "rbp")
        em.emit("mov", "rbp", "rsp")
        em.emit("push", "r12")
        em.emit("push", "r13")
        em.emit("push", "r14")
        em.emit("push", "r15")
        em.emit("sub", "rsp", "32")
        em.emit("mov", "r12", "rcx")
        em.emit("mov", "r13", "rdx")
        em.emit("mov", "r14", "r8")
        em.emit("lea", "rcx", "[r14 + 1]")
        em.emit("call", "_rt_alloc")
        em.emit("mov", "r15", "rax")
        em.emit("mov", "rcx", "r12")
        em.emit("mov", "rdx", "r13")
        em.emit("mov", "r8", "r15")
        em.emit("mov", "r9", "r14")
        em.emit("call", "JsonGetStr")
        em.emit("mov", "rax", "r15")
        em.emit("add", "rsp", "32")
        em.emit("pop", "r15")
        em.emit("pop", "r14")
        em.emit("pop", "r13")
        em.emit("pop", "r12")
        em.emit("pop", "rbp")
        em.emit("ret")


def _rt_sdk_https_get(em: AsmEmitter) -> None:
    _emit_fn(em, "_rt_sdk_https_get")
    with em.indented():
        # RCX=pUrl, RDX=pUserAgent, R8=maxBytes -> RAX=heap cstr
        em.emit("push", "rbp")
        em.emit("mov", "rbp", "rsp")
        em.emit("push", "r12")
        em.emit("push", "r13")
        em.emit("push", "r14")
        em.emit("push", "r15")
        em.emit("sub", "rsp", "32")
        em.emit("mov", "r12", "rcx")
        em.emit("mov", "r13", "rdx")
        em.emit("mov", "r14", "r8")
        em.emit("lea", "rcx", "[r14 + 1]")
        em.emit("call", "_rt_alloc")
        em.emit("mov", "r15", "rax")
        em.emit("mov", "rcx", "r12")
        em.emit("mov", "rdx", "r13")
        em.emit("mov", "r8", "r15")
        em.emit("mov", "r9", "r14")
        em.emit("call", "HttpsGet")
        em.emit("mov", "rax", "r15")
        em.emit("add", "rsp", "32")
        em.emit("pop", "r15")
        em.emit("pop", "r14")
        em.emit("pop", "r13")
        em.emit("pop", "r12")
        em.emit("pop", "rbp")
        em.emit("ret")


def _rt_sdk_enable_dark_mode(em: AsmEmitter) -> None:
    _emit_fn(em, "_rt_sdk_enable_dark_mode")
    with em.indented():
        # RCX=hwnd
        em.emit("push", "rbp")
        em.emit("mov", "rbp", "rsp")
        em.emit("sub", "rsp", "32")
        em.raw_line("EnableImmersiveDarkMode rcx")
        em.emit("add", "rsp", "32")
        em.emit("pop", "rbp")
        em.emit("ret")


def _rt_sdk_message_box(em: AsmEmitter) -> None:
    _emit_fn(em, "_rt_sdk_message_box")
    with em.indented():
        # RCX=pTitle (UTF-8), RDX=pText (UTF-8) -> RAX=button id
        em.emit("push", "rbp")
        em.emit("mov", "rbp", "rsp")
        em.emit("push", "r12")
        em.emit("push", "r13")
        em.emit("sub", "rsp", "48")
        em.emit("mov", "r13", "rdx")
        em.emit("call", "_rt_utf8_to_utf16")
        em.emit("mov", "r12", "rax")
        em.emit("mov", "rcx", "r13")
        em.emit("call", "_rt_utf8_to_utf16")
        em.emit("invoke", "MessageBoxW", "0", "rax", "r12", "MB_OK")
        em.emit("add", "rsp", "48")
        em.emit("pop", "r13")
        em.emit("pop", "r12")
        em.emit("pop", "rbp")
        em.emit("ret")


WIN64_DATA_REGISTRY: dict[str, RuntimeDataItem] = {
    "_rt_heap": RuntimeDataItem(lambda e: e.data("_rt_heap", "dq", "0")),
    "_rt_stdout": RuntimeDataItem(lambda e: e.data("_rt_stdout", "dq", "0")),
    "_rt_written": RuntimeDataItem(lambda e: e.data("_rt_written", "dq", "0")),
    "_rt_exc_handler": RuntimeDataItem(lambda e: e.data("_rt_exc_handler", "dq", "0")),
    "_rt_rng_state": RuntimeDataItem(lambda e: e.data("_rt_rng_state", "dq", "0")),
    "_rt_str_os_nt": RuntimeDataItem(lambda e: e.data("_rt_str_os_nt", "db", "'nt', 0")),
    "_rt_rng_inited": RuntimeDataItem(lambda e: e.data("_rt_rng_inited", "dq", "0")),
    "_pg_ev_q": RuntimeDataItem(lambda e: e.data("_pg_ev_q", "dq", "256 dup(0)")),
    "_pg_ev_head": RuntimeDataItem(lambda e: e.data("_pg_ev_head", "dq", "0")),
    "_pg_ev_tail": RuntimeDataItem(lambda e: e.data("_pg_ev_tail", "dq", "0")),
    "_pg_ev_last": RuntimeDataItem(lambda e: e.data("_pg_ev_last", "dq", "4 dup(0)")),
    "_pg_active_hwnd": RuntimeDataItem(lambda e: e.data("_pg_active_hwnd", "dq", "0")),
    "_pg_active_surf": RuntimeDataItem(lambda e: e.data("_pg_active_surf", "dq", "0")),
    "_rt_str_true": RuntimeDataItem(lambda e: e.data_bytes("_rt_str_true", b"True")),
    "_rt_str_false": RuntimeDataItem(lambda e: e.data_bytes("_rt_str_false", b"False")),
    "_rt_str_empty": RuntimeDataItem(lambda e: e.data_bytes("_rt_str_empty", b"")),
    "_rt_str_nan": RuntimeDataItem(lambda e: e.data_bytes("_rt_str_nan", b"nan")),
    "_rt_str_inf": RuntimeDataItem(lambda e: e.data_bytes("_rt_str_inf", b"inf")),
    "_rt_str_ninf": RuntimeDataItem(lambda e: e.data_bytes("_rt_str_ninf", b"-inf")),
    "_rt_str_neg_zero": RuntimeDataItem(lambda e: e.data_bytes("_rt_str_neg_zero", b"-0.0")),
    "_rt_str_zero_flt": RuntimeDataItem(lambda e: e.data_bytes("_rt_str_zero_flt", b"0.0")),
    "_rt_str_lbrack": RuntimeDataItem(lambda e: e.data_bytes("_rt_str_lbrack", b"[")),
    "_rt_str_rbrack": RuntimeDataItem(lambda e: e.data_bytes("_rt_str_rbrack", b"]")),
    "_rt_str_lbrace": RuntimeDataItem(lambda e: e.data_bytes("_rt_str_lbrace", b"{")),
    "_rt_str_rbrace": RuntimeDataItem(lambda e: e.data_bytes("_rt_str_rbrace", b"}")),
    "_rt_str_lparen": RuntimeDataItem(lambda e: e.data_bytes("_rt_str_lparen", b"(")),
    "_rt_str_rparen": RuntimeDataItem(lambda e: e.data_bytes("_rt_str_rparen", b")")),
    "_rt_str_comma": RuntimeDataItem(lambda e: e.data_bytes("_rt_str_comma", b", ")),
    "_rt_str_comma_bare": RuntimeDataItem(lambda e: e.data_bytes("_rt_str_comma_bare", b",")),
    "_rt_str_empty_set": RuntimeDataItem(lambda e: e.data_bytes("_rt_str_empty_set", b"set()")),
    "_rt_hex_digits": RuntimeDataItem(
        lambda e: e.data_bytes("_rt_hex_digits", b"0123456789abcdef")
    ),
    "_rt_hex_digits_up": RuntimeDataItem(
        lambda e: e.data_bytes("_rt_hex_digits_up", b"0123456789ABCDEF")
    ),
    "_rt_err_byte_range": RuntimeDataItem(
        lambda e: e.data_bytes(
            "_rt_err_byte_range", b"ValueError: bytes must be in range(0, 256)\n"
        )
    ),
    "_rt_err_encoding": RuntimeDataItem(
        lambda e: e.data_bytes(
            "_rt_err_encoding", b"ValueError: invalid encoding or non-ASCII byte\n"
        )
    ),
    "_rt_cp1251_tbl": RuntimeDataItem(emit_cp1251_tbl),
    "_rt_cp866_tbl": RuntimeDataItem(emit_cp866_tbl),
    "_rt_codec_alias_tbl": RuntimeDataItem(emit_codec_alias_tbl),
    "_rt_err_codec_lookup": RuntimeDataItem(
        lambda e: e.data_bytes("_rt_err_codec_lookup", ERR_CODEC_LOOKUP_MSG)
    ),
    "_rt_err_codec_errors": RuntimeDataItem(
        lambda e: e.data_bytes("_rt_err_codec_errors", ERR_CODEC_ERRORS_MSG)
    ),
    "_rt_err_decode": RuntimeDataItem(
        lambda e: e.data_bytes("_rt_err_decode", ERR_DECODE_MSG)
    ),
    "_rt_err_encode": RuntimeDataItem(
        lambda e: e.data_bytes("_rt_err_encode", ERR_ENCODE_MSG)
    ),
    **{k: RuntimeDataItem(v) for k, v in make_gc_data_emitters(target="win64").items()},
    **{k: RuntimeDataItem(v) for k, v in make_exc_data_emitters().items()},
    "_rt_err_neg_bytes": RuntimeDataItem(
        lambda e: e.data_bytes("_rt_err_neg_bytes", b"ValueError: negative count\n")
    ),
    "_rt_err_none": RuntimeDataItem(
        lambda e: e.data_bytes("_rt_err_none", b"ValueError: unexpected None value\n")
    ),
    "_rt_str_colon": RuntimeDataItem(lambda e: e.data_bytes("_rt_str_colon", b": ")),
    "_rt_str_squote": RuntimeDataItem(lambda e: e.data_bytes("_rt_str_squote", b"'")),
    "_rt_err_ovf": RuntimeDataItem(
        lambda e: e.data_bytes("_rt_err_ovf", b"OverflowError: integer overflow\n")
    ),
    "_rt_err_neg_shift": RuntimeDataItem(
        lambda e: e.data_bytes("_rt_err_neg_shift", b"ValueError: negative shift count\n")
    ),
    "_rt_err_div0": RuntimeDataItem(
        lambda e: e.data_bytes(
            "_rt_err_div0", b"ZeroDivisionError: division or modulo by zero\n"
        )
    ),
    "_rt_err_idx": RuntimeDataItem(
        lambda e: e.data_bytes("_rt_err_idx", b"IndexError: index out of range\n")
    ),
    "_rt_err_key": RuntimeDataItem(
        lambda e: e.data_bytes("_rt_err_key", b"KeyError: key not found\n")
    ),
    "_rt_err_pop": RuntimeDataItem(
        lambda e: e.data_bytes("_rt_err_pop", b"IndexError: pop from empty list\n")
    ),
    "_rt_err_int": RuntimeDataItem(
        lambda e: e.data_bytes("_rt_err_int", b"ValueError: invalid literal for int()\n")
    ),
    "_rt_err_nul_path": RuntimeDataItem(
        lambda e: e.data_bytes("_rt_err_nul_path", b"ValueError: embedded null character\n")
    ),
    "_rt_err_mode": RuntimeDataItem(
        lambda e: e.data_bytes("_rt_err_mode", b"ValueError: invalid file mode\n")
    ),
    "_rt_err_closed": RuntimeDataItem(
        lambda e: e.data_bytes("_rt_err_closed", b"ValueError: I/O operation on closed file\n")
    ),
    "_rt_err_oom": RuntimeDataItem(
        lambda e: e.data_bytes("_rt_err_oom", b"MemoryError: out of memory\n")
    ),
    "_rt_err_os": RuntimeDataItem(
        lambda e: e.data_bytes("_rt_err_os", b"OSError: file I/O failed\n")
    ),
    "_rt_err_np_shape": RuntimeDataItem(
        lambda e: e.data_bytes("_rt_err_np_shape", b"ValueError: ndarray shape mismatch\n")
    ),
    "_rt_err_np_empty": RuntimeDataItem(
        lambda e: e.data_bytes("_rt_err_np_empty", b"ValueError: empty ndarray\n")
    ),
    "_rt_pg_cls": RuntimeDataItem(
        lambda e: e.data_bytes("_rt_pg_cls", b"PyFasmcPygameWnd")
    ),
    "_rt_err_fnf": RuntimeDataItem(
        lambda e: e.data_bytes("_rt_err_fnf", b"FileNotFoundError: file not found\n")
    ),
    "_rt_ryu_pow5_inv": RuntimeDataItem(emit_ryu_pow5_inv),
    "_rt_ryu_pow5_fwd": RuntimeDataItem(emit_ryu_pow5_fwd),
    "_rt_flt_zero": RuntimeDataItem(
        lambda e: e.data("_rt_flt_zero", "dq", "00000000000000000h")
    ),
    "_rt_wsa_started": RuntimeDataItem(lambda e: e.data("_rt_wsa_started", "dq", "0")),
    "_rt_wsadata": RuntimeDataItem(lambda e: e.data("_rt_wsadata", "rb", "408")),
    "_rt_str_http_agent": RuntimeDataItem(
        lambda e: e.data("_rt_str_http_agent", "db", "'pyfasmc-requests/1.0', 0")
    ),
    "_rt_str_http_ver": RuntimeDataItem(
        lambda e: e.data("_rt_str_http_ver", "db", "'HTTP/1.1', 0")
    ),
    "_rt_str_http_timeout": RuntimeDataItem(
        lambda e: e.data("_rt_str_http_timeout", "db", "'-2', 10, 'timeout', 0")
    ),
    "_rt_str_http_err": RuntimeDataItem(
        lambda e: e.data("_rt_str_http_err", "db", "'-1', 10, 'network error', 0")
    ),
    "_rt_str_shell_open": RuntimeDataItem(
        lambda e: e.data("_rt_str_shell_open", "dw", "'o', 'p', 'e', 'n', 0")
    ),
    "_rt_str_none": RuntimeDataItem(lambda e: e.data_bytes("_rt_str_none", b"None")),
    "_rt_str_bytes_repr": RuntimeDataItem(
        lambda e: e.data_bytes("_rt_str_bytes_repr", b"<bytes>")
    ),
    "_rt_str_obj_repr": RuntimeDataItem(lambda e: e.data_bytes("_rt_str_obj_repr", b"<object>")),
    "_rt_str_list_repr": RuntimeDataItem(lambda e: e.data_bytes("_rt_str_list_repr", b"<list>")),
    "_rt_str_dict_repr": RuntimeDataItem(lambda e: e.data_bytes("_rt_str_dict_repr", b"<dict>")),
    "_rt_str_tuple_repr": RuntimeDataItem(lambda e: e.data_bytes("_rt_str_tuple_repr", b"<tuple>")),
    "_rt_err_type": RuntimeDataItem(lambda e: e.data_bytes("_rt_err_type", ERR_TYPE_MSG)),
}

WIN64_RUNTIME_REGISTRY: dict[str, RuntimeUnit] = {
    "_rt_vm_alloc": RuntimeUnit((), (), (), _rt_gc_vm_helpers),
    "_rt_vm_free": RuntimeUnit(("_rt_vm_alloc",), (), (), lambda e: None),
    "_rt_raw_alloc": RuntimeUnit((), ("_rt_heap",), (), _rt_gc_raw_alloc_free),
    "_rt_raw_free": RuntimeUnit(("_rt_raw_alloc",), (), (), lambda e: None),
    "_rt_gc_ht_lookup": RuntimeUnit(
        ("_rt_vm_alloc", "_rt_vm_free"), GC_CORE_DATA_DEPS, (), _rt_gc_ht
    ),
    "_rt_gc_ht_rehash": RuntimeUnit(("_rt_gc_ht_lookup",), (), (), lambda e: None),
    "_rt_gc_ht_insert": RuntimeUnit(("_rt_gc_ht_lookup",), (), (), lambda e: None),
    "_rt_gc_mark_word": RuntimeUnit(
        ("_rt_gc_ht_lookup", "_rt_vm_alloc", "_rt_vm_free", "_rt_raw_free"),
        GC_CORE_DATA_DEPS,
        (),
        _rt_gc_mark_collect,
    ),
    "_rt_gc_collect": RuntimeUnit(("_rt_gc_mark_word",), (), (), lambda e: None),
    "_rt_alloc_core": RuntimeUnit(
        (
            "_rt_raw_alloc",
            "_rt_raw_free",
            "_rt_gc_collect",
            "_rt_gc_ht_insert",
            "_rt_gc_ht_lookup",
            "_rt_write_err_exit",
        ),
        (*GC_CORE_DATA_DEPS, "_rt_err_oom"),
        (),
        _rt_gc_allocators,
    ),
    "_rt_alloc": RuntimeUnit(("_rt_alloc_core",), (), (), lambda e: None),
    "_rt_alloc_atomic": RuntimeUnit(("_rt_alloc_core",), (), (), lambda e: None),
    "_rt_alloc_dict": RuntimeUnit(("_rt_alloc_core",), (), (), lambda e: None),
    "_rt_str_alloc": RuntimeUnit(("_rt_alloc_core",), (), (), lambda e: None),
    "_rt_free": RuntimeUnit(("_rt_alloc_core",), (), (), lambda e: None),
    "_rt_realloc": RuntimeUnit(("_rt_alloc_core",), (), (), lambda e: None),
    "_rt_gc_enable": RuntimeUnit(("_rt_alloc_core",), (), (), lambda e: None),
    "_rt_gc_disable": RuntimeUnit(("_rt_alloc_core",), (), (), lambda e: None),
    "_rt_gc_isenabled": RuntimeUnit(("_rt_alloc_core",), (), (), lambda e: None),
    "_rt_write_handle": RuntimeUnit(
        (), ("_rt_heap", "_rt_written"), ("console_w",), _rt_write_handle
    ),
    "_rt_write_bytes": RuntimeUnit(
        ("_rt_write_handle",), ("_rt_stdout",), (), _rt_write_bytes
    ),
    "_rt_write_err_exit": RuntimeUnit(
        ("_rt_write_handle",), ("_rt_exc_handler",), ("data_structures",), _rt_write_err_exit
    ),
    "_rt_print_cstr": RuntimeUnit(("_rt_write_bytes",), (), ("data_structures",), _rt_print_cstr),
    "_rt_print_int": RuntimeUnit(("_rt_write_bytes",), (), (), _rt_print_int),
    "_rt_print_bool": RuntimeUnit(("_rt_bool_to_str", "_rt_print_cstr"), (), (), _rt_print_bool),
    "_rt_print_float": RuntimeUnit(("_rt_float_to_str", "_rt_print_cstr"), (), (), _rt_print_float),
    "_rt_int_pow": RuntimeUnit(("_rt_write_err_exit",), ("_rt_err_ovf",), (), _rt_int_pow),
    "_rt_int_to_str": RuntimeUnit(("_rt_str_alloc",), (), (), _rt_int_to_str),
    "_rt_str_to_int": RuntimeUnit(
        ("_rt_write_err_exit",),
        ("_rt_err_int", "_rt_err_ovf"),
        ("data_structures",),
        _rt_str_to_int,
    ),
    "_rt_bool_to_str": RuntimeUnit((), ("_rt_str_true", "_rt_str_false"), (), _rt_bool_to_str),
    "_rt_float_to_str": RuntimeUnit(
        ("_rt_alloc",),
        (
            "_rt_str_nan",
            "_rt_str_inf",
            "_rt_str_ninf",
            "_rt_str_neg_zero",
            "_rt_str_zero_flt",
            "_rt_ryu_pow5_inv",
            "_rt_ryu_pow5_fwd",
        ),
        (),
        _rt_float_to_str,
    ),
    "_rt_str_concat": RuntimeUnit(("_rt_str_alloc",), (), ("data_structures",), _rt_str_concat),
    "_rt_str_mul": RuntimeUnit(
        ("_rt_str_alloc",), ("_rt_str_empty",), ("data_structures",), _rt_str_mul
    ),
    "_rt_str_len_cp": RuntimeUnit((), (), ("data_structures",), _rt_str_len_cp),
    "_rt_str_index": RuntimeUnit(
        ("_rt_str_len_cp", "_rt_str_alloc", "_rt_write_err_exit"),
        ("_rt_err_idx",),
        ("data_structures",),
        _rt_str_index,
    ),
    "_rt_str_cmp_order": RuntimeUnit((), (), ("data_structures",), _rt_str_cmp_order),
    "_rt_str_lower": RuntimeUnit(("_rt_str_alloc",), (), ("data_structures",), _rt_str_lower),
    "_rt_str_upper": RuntimeUnit(("_rt_str_alloc",), (), ("data_structures",), _rt_str_upper),
    "_rt_str_strip": RuntimeUnit(("_rt_str_alloc",), (), ("data_structures",), _rt_str_strip),
    "_rt_str_startswith": RuntimeUnit((), (), ("data_structures",), _rt_str_startswith),
    "_rt_str_endswith": RuntimeUnit((), (), ("data_structures",), _rt_str_endswith),
    "_rt_str_contains": RuntimeUnit(("_rt_str_find",), (), (), _rt_str_contains),
    "_rt_list_new": RuntimeUnit(("_rt_alloc",), (), (), _rt_list_new),
    "_rt_list_append": RuntimeUnit(("_rt_realloc",), (), (), _rt_list_append),
    "_rt_list_get": RuntimeUnit(("_rt_write_err_exit",), ("_rt_err_idx",), (), _rt_list_get),
    "_rt_list_set": RuntimeUnit(("_rt_write_err_exit",), ("_rt_err_idx",), (), _rt_list_set),
    "_rt_list_pop": RuntimeUnit(
        ("_rt_write_err_exit",), ("_rt_err_idx", "_rt_err_pop"), (), _rt_list_pop
    ),
    "_rt_list_contains": RuntimeUnit((), (), ("data_structures",), _rt_list_contains),
    "_rt_tuple_get_dyn": RuntimeUnit(
        ("_rt_write_err_exit",), ("_rt_err_idx",), (), _rt_tuple_get_dyn
    ),
    "_rt_int_hash": RuntimeUnit((), (), (), _rt_int_hash),
    "_rt_dict_new": RuntimeUnit(
        ("_rt_list_new", "_rt_alloc_dict", "_rt_write_err_exit"),
        ("_rt_err_oom",),
        ("data_structures",),
        _rt_dict_new,
    ),
    "_rt_dict_int_set": RuntimeUnit(("_rt_int_hash",), (), (), _rt_dict_int_set),
    "_rt_dict_find_slot": RuntimeUnit(
        ("_rt_int_hash",), (), ("data_structures",), _rt_dict_find_slot
    ),
    "_rt_dict_has": RuntimeUnit(("_rt_dict_find_slot",), (), (), _rt_dict_has),
    "_rt_dict_grow": RuntimeUnit(
        ("_rt_list_get", "_rt_dict_find_slot", "_rt_dict_int_set", "_rt_write_err_exit"),
        ("_rt_err_oom",),
        ("data_structures",),
        _rt_dict_grow,
    ),
    "_rt_dict_set": RuntimeUnit(
        ("_rt_dict_find_slot", "_rt_dict_grow", "_rt_dict_int_set", "_rt_list_append"),
        (),
        ("data_structures",),
        _rt_dict_set,
    ),
    "_rt_dict_get": RuntimeUnit(
        ("_rt_dict_find_slot", "_rt_write_err_exit"),
        ("_rt_err_key",),
        ("data_structures",),
        _rt_dict_get,
    ),
    "_rt_dict_get_default": RuntimeUnit(("_rt_dict_find_slot",), (), (), _rt_dict_get_default),
    "_rt_dict_key_at": RuntimeUnit(("_rt_list_get",), (), (), _rt_dict_key_at),
    "_rt_print_value": RuntimeUnit(
        (
            "_rt_int_to_str",
            "_rt_float_to_str",
            "_rt_bool_to_str",
            "_rt_print_cstr",
            "_rt_list_get",
            "_rt_dict_key_at",
            "_rt_dict_get",
            "_rt_print_bytes",
        ),
        (
            "_rt_str_squote",
            "_rt_str_lbrack",
            "_rt_str_rbrack",
            "_rt_str_lbrace",
            "_rt_str_rbrace",
            "_rt_str_lparen",
            "_rt_str_rparen",
            "_rt_str_comma",
            "_rt_str_comma_bare",
            "_rt_str_empty_set",
            "_rt_str_colon",
        ),
        (),
        _rt_print_value,
    ),
    "_rt_sdk_json_get_str": RuntimeUnit(("_rt_alloc",), (), ("json_fast",), _rt_sdk_json_get_str),
    "_rt_sdk_https_get": RuntimeUnit(("_rt_alloc",), (), ("net_https",), _rt_sdk_https_get),
    "_rt_sdk_enable_dark_mode": RuntimeUnit((), (), ("ui_fluent",), _rt_sdk_enable_dark_mode),
    "_rt_sdk_message_box": RuntimeUnit(
        ("_rt_utf8_to_utf16",), (), ("user32",), _rt_sdk_message_box
    ),
    "_rt_str_slice": RuntimeUnit(
        ("_rt_str_len_cp", "_rt_str_alloc", "_rt_alloc", "_rt_free", "_rt_write_err_exit"),
        ("_rt_err_div0",),
        ("data_structures",),
        rt_str_slice_win64,
    ),
    "_rt_list_slice": RuntimeUnit(
        ("_rt_list_new", "_rt_list_append", "_rt_write_err_exit"),
        ("_rt_err_div0",),
        (),
        rt_list_slice_win64,
    ),
    "_rt_str_find": RuntimeUnit((), (), ("data_structures",), rt_str_find_win64),
    "_rt_str_replace": RuntimeUnit(
        ("_rt_str_alloc",), (), ("data_structures",), rt_str_replace_win64
    ),
    "_rt_str_split": RuntimeUnit(
        (
            "_rt_str_alloc",
            "_rt_list_new",
            "_rt_list_append",
            "_rt_write_err_exit",
        ),
        ("_rt_err_int",),
        ("data_structures",),
        rt_str_split_win64,
    ),
    "_rt_str_join": RuntimeUnit(
        ("_rt_list_get", "_rt_str_alloc"),
        ("_rt_str_empty",),
        ("data_structures",),
        rt_str_join_win64,
    ),
    "_rt_list_reverse": RuntimeUnit((), (), (), rt_list_reverse_win64),
    "_rt_list_copy": RuntimeUnit(("_rt_list_new",), (), (), rt_list_copy_win64),
    "_rt_list_extend": RuntimeUnit(
        ("_rt_list_get", "_rt_list_append"), (), (), rt_list_extend_win64
    ),
    "_rt_dict_keys": RuntimeUnit(("_rt_list_copy",), (), (), rt_dict_keys_win64),
    "_rt_dict_values": RuntimeUnit(
        ("_rt_list_new", "_rt_list_append", "_rt_dict_key_at", "_rt_dict_get"),
        (),
        (),
        rt_dict_values_win64,
    ),
    "_rt_dict_remove": RuntimeUnit(
        ("_rt_dict_find_slot", "_rt_write_err_exit", "_rt_dict_grow"),
        ("_rt_err_key",),
        ("data_structures",),
        rt_dict_remove_win64,
    ),
    "_rt_exc_msg_str": RuntimeUnit(
        ("_rt_str_alloc",), ("_rt_str_empty",), ("data_structures",), rt_exc_msg_str_win64
    ),
    "_rt_exc_new": RuntimeUnit(
        ("_rt_alloc", "_rt_list_new"),
        ("_rt_str_empty",),
        (),
        lambda e: emit_rt_exc_new(e, target="win64"),
    ),
    "_rt_exc_from_raw": RuntimeUnit(
        ("_rt_exc_msg_str", "_rt_list_new", "_rt_list_append", "_rt_exc_new"),
        ("_rt_str_empty",),
        ("data_structures",),
        lambda e: emit_rt_exc_from_raw(e, target="win64"),
    ),
    "_rt_raise_exc_obj": RuntimeUnit(
        ("_rt_write_err_exit",),
        ("_rt_exc_handler",),
        (),
        lambda e: emit_rt_raise_exc_obj(e, target="win64"),
    ),
    "_rt_raise_os_err": RuntimeUnit(
        (
            "_rt_list_new",
            "_rt_list_append",
            "_rt_int_to_str",
            "_rt_str_concat",
            "_rt_alloc",
            "_rt_exc_new",
            "_rt_raise_exc_obj",
        ),
        (
            "_rt_str_empty",
            "_rt_str_errno_pfx",
            "_rt_str_errno_mid",
            "_rt_str_fname_sep",
            "_rt_str_fname_end",
        ),
        (),
        lambda e: emit_rt_raise_os_err(e, target="win64"),
    ),
    "_rt_dict_clear": RuntimeUnit(
        ("_rt_write_err_exit",), ("_rt_err_oom",), ("data_structures",), rt_dict_clear_win64
    ),
    "_rt_dict_pop": RuntimeUnit(
        ("_rt_dict_find_slot", "_rt_dict_remove", "_rt_write_err_exit"),
        ("_rt_err_key",),
        (),
        rt_dict_pop_win64,
    ),
    "_rt_dict_items": RuntimeUnit(
        ("_rt_list_new", "_rt_list_append", "_rt_dict_key_at", "_rt_dict_get", "_rt_alloc"),
        (),
        (),
        rt_dict_items_win64,
    ),
    "_rt_list_sort": RuntimeUnit(("_rt_str_cmp_order",), (), (), rt_list_sort_win64),
    "_rt_utf8_to_utf16": RuntimeUnit(("_rt_alloc",), (), ("utf16_win",), rt_utf8_to_utf16_win64),
    "_rt_utf16_to_utf8": RuntimeUnit(("_rt_alloc",), (), ("utf16_win",), rt_utf16_to_utf8_win64),
    "_rt_str_has_nul": RuntimeUnit((), (), ("data_structures",), rt_str_has_nul_win64),
    "_rt_check_path_no_nul": RuntimeUnit(
        ("_rt_str_has_nul", "_rt_write_err_exit"),
        ("_rt_err_nul_path",),
        (),
        rt_check_path_no_nul_win64,
    ),
    "_rt_file_open": RuntimeUnit(
        (
            "_rt_alloc",
            "_rt_check_path_no_nul",
            "_rt_utf8_to_utf16",
            "_rt_write_err_exit",
            "_rt_raise_os_err",
        ),
        (
            "_rt_err_mode",
            "_rt_err_os",
            "_rt_err_fnf",
            "_rt_str_enoent",
            "_rt_str_eacces",
            "_rt_str_eexist",
            "_rt_str_enotdir",
            "_rt_str_eio",
        ),
        ("file_io",),
        rt_file_open_win64,
    ),
    "_rt_file_read": RuntimeUnit(
        ("_rt_str_alloc", "_rt_write_err_exit"),
        ("_rt_written", "_rt_str_empty", "_rt_err_closed", "_rt_err_os"),
        ("file_io",),
        rt_file_read_win64,
    ),
    "_rt_file_readlines": RuntimeUnit(
        ("_rt_file_read", "_rt_list_new", "_rt_str_alloc", "_rt_list_append"),
        (),
        ("data_structures",),
        rt_file_readlines_win64,
    ),
    "_rt_file_write": RuntimeUnit(
        ("_rt_write_err_exit",),
        ("_rt_written", "_rt_err_closed", "_rt_err_os"),
        ("data_structures", "file_io"),
        rt_file_write_win64,
    ),
    "_rt_file_close": RuntimeUnit((), (), ("file_io",), rt_file_close_win64),
    "_rt_bytes_get": RuntimeUnit(("_rt_write_err_exit",), ("_rt_err_idx",), (), rt_bytes_get_win64),
    "_rt_bytes_concat": RuntimeUnit(("_rt_alloc_atomic",), (), (), rt_bytes_concat_win64),
    "_rt_bytes_cmp": RuntimeUnit((), (), (), rt_bytes_cmp_win64),
    "_rt_bytes_slice": RuntimeUnit(
        ("_rt_alloc_atomic", "_rt_write_err_exit"), ("_rt_err_div0",), (), rt_bytes_slice_win64
    ),
    "_rt_print_bytes": RuntimeUnit(
        ("_rt_alloc_atomic", "_rt_write_bytes"), ("_rt_hex_digits",), (), rt_print_bytes_win64
    ),
    "_rt_file_read_bytes": RuntimeUnit(
        ("_rt_alloc_atomic", "_rt_write_err_exit"),
        ("_rt_written", "_rt_err_closed", "_rt_err_os"),
        ("file_io",),
        rt_file_read_bytes_win64,
    ),
    "_rt_file_read_bytes_n": RuntimeUnit(
        ("_rt_alloc_atomic", "_rt_write_err_exit", "_rt_file_read_bytes"),
        ("_rt_written", "_rt_err_closed", "_rt_err_os"),
        ("file_io",),
        rt_file_read_bytes_n_win64,
    ),
    "_rt_file_write_bytes": RuntimeUnit(
        ("_rt_write_err_exit",),
        ("_rt_written", "_rt_err_closed", "_rt_err_os"),
        ("file_io",),
        rt_file_write_bytes_win64,
    ),
    "_rt_file_seek": RuntimeUnit(
        ("_rt_write_err_exit",),
        ("_rt_err_closed", "_rt_err_os"),
        ("file_io",),
        rt_file_seek_win64,
    ),
    "_rt_math_sqrt": RuntimeUnit((), (), (), emit_math_sqrt),
    "_rt_math_fabs": RuntimeUnit((), (), (), emit_math_fabs),
    "_rt_math_floor": RuntimeUnit((), (), (), emit_math_floor),
    "_rt_math_ceil": RuntimeUnit((), (), (), emit_math_ceil),
    "_rt_math_trunc": RuntimeUnit((), (), (), emit_math_trunc),
    "_rt_math_isnan": RuntimeUnit((), (), (), emit_math_isnan),
    "_rt_math_isinf": RuntimeUnit((), (), (), emit_math_isinf),
    "_rt_math_isfinite": RuntimeUnit((), (), (), emit_math_isfinite),
    "_rt_math_sin": RuntimeUnit((), (), (), emit_math_sin),
    "_rt_math_cos": RuntimeUnit((), (), (), emit_math_cos),
    "_rt_math_tan": RuntimeUnit((), (), (), emit_math_tan),
    "_rt_math_atan2": RuntimeUnit((), (), (), emit_math_atan2),
    "_rt_math_exp": RuntimeUnit((), (), (), emit_math_exp),
    "_rt_math_log": RuntimeUnit((), (), (), emit_math_log),
    "_rt_math_log2": RuntimeUnit((), (), (), emit_math_log2),
    "_rt_math_log10": RuntimeUnit((), (), (), emit_math_log10),
    "_rt_math_pow": RuntimeUnit(("_rt_math_log", "_rt_math_exp"), (), (), emit_math_pow),
    "_rt_sys_exit": RuntimeUnit((), (), (), rt_sys_exit_win64),
    "_rt_os_exists": RuntimeUnit(
        ("_rt_str_has_nul", "_rt_utf8_to_utf16"), (), ("os_fs",), rt_os_exists_win64
    ),
    "_rt_os_isfile": RuntimeUnit(
        ("_rt_str_has_nul", "_rt_utf8_to_utf16"), (), ("os_fs",), rt_os_isfile_win64
    ),
    "_rt_os_isdir": RuntimeUnit(
        ("_rt_str_has_nul", "_rt_utf8_to_utf16"), (), ("os_fs",), rt_os_isdir_win64
    ),
    "_rt_os_remove": RuntimeUnit(
        ("_rt_check_path_no_nul", "_rt_utf8_to_utf16", "_rt_write_err_exit"),
        ("_rt_err_os", "_rt_err_fnf"),
        ("os_fs",),
        rt_os_remove_win64,
    ),
    "_rt_os_getcwd": RuntimeUnit(
        ("_rt_alloc", "_rt_utf16_to_utf8", "_rt_write_err_exit"),
        ("_rt_err_os",),
        ("os_fs",),
        rt_os_getcwd_win64,
    ),
    "_rt_os_disk_total": RuntimeUnit(
        ("_rt_check_path_no_nul", "_rt_utf8_to_utf16", "_rt_write_err_exit"),
        ("_rt_err_os",),
        ("os_fs",),
        rt_os_disk_total_win64,
    ),
    "_rt_os_disk_free": RuntimeUnit(
        ("_rt_check_path_no_nul", "_rt_utf8_to_utf16", "_rt_write_err_exit"),
        ("_rt_err_os",),
        ("os_fs",),
        rt_os_disk_free_win64,
    ),
    "_rt_os_filesize": RuntimeUnit(
        ("_rt_check_path_no_nul", "_rt_utf8_to_utf16", "_rt_write_err_exit"),
        ("_rt_err_os",),
        ("os_fs",),
        rt_os_filesize_win64,
    ),
    "_rt_os_filemtime": RuntimeUnit(
        ("_rt_check_path_no_nul", "_rt_utf8_to_utf16", "_rt_write_err_exit"),
        ("_rt_err_os",),
        ("os_fs",),
        rt_os_filemtime_win64,
    ),
    "_rt_np_alloc": RuntimeUnit(
        ("_rt_alloc", "_rt_alloc_atomic", "_rt_write_err_exit"),
        ("_rt_err_idx",),
        (),
        rt_np_alloc_win64,
    ),
    "_rt_np_fill": RuntimeUnit((), (), ("numpy_fast",), rt_np_fill_win64),
    "_rt_np_size": RuntimeUnit((), (), (), rt_np_size_win64),
    "_rt_np_rows": RuntimeUnit((), (), (), rt_np_rows_win64),
    "_rt_np_cols": RuntimeUnit((), (), (), rt_np_cols_win64),
    "_rt_np_get": RuntimeUnit(("_rt_write_err_exit",), ("_rt_err_idx",), (), rt_np_get_win64),
    "_rt_np_set": RuntimeUnit(("_rt_write_err_exit",), ("_rt_err_idx",), (), rt_np_set_win64),
    "_rt_np_get2": RuntimeUnit(("_rt_write_err_exit",), ("_rt_err_idx",), (), rt_np_get2_win64),
    "_rt_np_set2": RuntimeUnit(("_rt_write_err_exit",), ("_rt_err_idx",), (), rt_np_set2_win64),
    "_rt_np_add": RuntimeUnit(
        ("_rt_np_alloc", "_rt_write_err_exit"),
        ("_rt_err_np_shape",),
        ("numpy_fast",),
        rt_np_add_win64,
    ),
    "_rt_np_sub": RuntimeUnit(
        ("_rt_np_alloc", "_rt_write_err_exit"),
        ("_rt_err_np_shape",),
        ("numpy_fast",),
        rt_np_sub_win64,
    ),
    "_rt_np_mul": RuntimeUnit(
        ("_rt_np_alloc", "_rt_write_err_exit"),
        ("_rt_err_np_shape",),
        ("numpy_fast",),
        rt_np_mul_win64,
    ),
    "_rt_np_div": RuntimeUnit(
        ("_rt_np_alloc", "_rt_write_err_exit"),
        ("_rt_err_np_shape",),
        ("numpy_fast",),
        rt_np_div_win64,
    ),
    "_rt_np_scale": RuntimeUnit(("_rt_np_alloc",), (), ("numpy_fast",), rt_np_scale_win64),
    "_rt_np_dot": RuntimeUnit(
        ("_rt_write_err_exit",), ("_rt_err_np_shape",), ("numpy_fast",), rt_np_dot_win64
    ),
    "_rt_np_sum": RuntimeUnit((), (), ("numpy_fast",), rt_np_sum_win64),
    "_rt_np_min": RuntimeUnit(
        ("_rt_write_err_exit",), ("_rt_err_np_empty",), ("numpy_fast",), rt_np_min_win64
    ),
    "_rt_np_max": RuntimeUnit(
        ("_rt_write_err_exit",), ("_rt_err_np_empty",), ("numpy_fast",), rt_np_max_win64
    ),
    "_rt_np_matmul": RuntimeUnit(
        ("_rt_np_alloc", "_rt_write_err_exit"),
        ("_rt_err_np_shape",),
        ("numpy_fast",),
        rt_np_matmul_win64,
    ),
    "_rt_np_transpose": RuntimeUnit(("_rt_np_alloc",), (), ("numpy_fast",), rt_np_transpose_win64),
    "_rt_pg_surf_new": RuntimeUnit(
        ("_rt_alloc", "_rt_alloc_atomic"), (), (), rt_pg_surf_new_win64
    ),
    "_rt_pg_fill": RuntimeUnit((), (), ("pygame_win64", "pygame_win"), rt_pg_fill_win64),
    "_rt_pg_set_pixel": RuntimeUnit((), (), ("pygame_win64", "pygame_win"), rt_pg_set_pixel_win64),
    "_rt_pg_get_pixel": RuntimeUnit((), (), ("pygame_win64", "pygame_win"), rt_pg_get_pixel_win64),
    "_rt_pg_draw_rect": RuntimeUnit((), (), ("pygame_win64", "pygame_win"), rt_pg_draw_rect_win64),
    "_rt_pg_draw_circle": RuntimeUnit(
        (), (), ("pygame_win64", "pygame_win"), rt_pg_draw_circle_win64
    ),
    "_rt_pg_draw_line": RuntimeUnit((), (), ("pygame_win64", "pygame_win"), rt_pg_draw_line_win64),
    "_rt_pg_open_window": RuntimeUnit(
        (), ("_rt_pg_cls",), ("pygame_win64", "pygame_win"), rt_pg_open_window_win64
    ),
    "_rt_pg_flip": RuntimeUnit((), (), ("pygame_win64", "pygame_win"), rt_pg_flip_win64),
    "_rt_pg_poll_events": RuntimeUnit(
        (), (), ("pygame_win64", "pygame_win"), rt_pg_poll_events_win64
    ),
    "_rt_pg_close_window": RuntimeUnit((), (), ("pygame_win",), rt_pg_close_window_win64),
    "_rt_pg_key_down": RuntimeUnit((), (), ("pygame_win",), rt_pg_key_down_win64),
    "_rt_pg_delay": RuntimeUnit((), (), ("pygame_win",), rt_pg_delay_win64),
    "_rt_pg_ticks": RuntimeUnit((), (), ("pygame_win",), rt_pg_ticks_win64),
    "_rt_time_monotonic": RuntimeUnit((), (), ("time_win",), rt_time_monotonic_win64),
    "_rt_time_wall": RuntimeUnit((), (), ("time_win",), rt_time_wall_win64),
    "_rt_time_sleep": RuntimeUnit((), (), ("time_win",), rt_time_sleep_win64),
    "_rt_bytes_from_list": RuntimeUnit(
        ("_rt_alloc", "_rt_write_err_exit"),
        ("_rt_err_byte_range",),
        (),
        rt_bytes_from_list_win64,
    ),
    "_rt_int_to_base": RuntimeUnit(
        ("_rt_str_alloc",),
        ("_rt_hex_digits", "_rt_hex_digits_up"),
        (),
        rt_int_to_base_win64,
    ),
    "_rt_float_to_fixed": RuntimeUnit(
        ("_rt_str_alloc", "_rt_int_to_base", "_rt_float_to_str"),
        ("_rt_str_nan", "_rt_str_inf", "_rt_str_ninf"),
        ("data_structures",),
        rt_float_to_fixed_win64,
    ),
    "_rt_codec_resolve": RuntimeUnit(
        ("_rt_write_err_exit",),
        ("_rt_codec_alias_tbl", "_rt_err_codec_lookup", "_rt_err_codec_errors"),
        ("data_structures",),
        rt_codec_resolve_win64,
    ),
    "_rt_str_encode": RuntimeUnit(
        ("_rt_alloc_atomic", "_rt_write_err_exit"),
        ("_rt_cp1251_tbl", "_rt_cp866_tbl", "_rt_err_encode"),
        ("data_structures",),
        rt_str_encode_win64,
    ),
    "_rt_bytes_decode": RuntimeUnit(
        ("_rt_str_alloc", "_rt_write_err_exit"),
        ("_rt_cp1251_tbl", "_rt_cp866_tbl", "_rt_err_decode"),
        (),
        rt_bytes_decode_win64,
    ),
    "_rt_bytes_zero": RuntimeUnit(
        ("_rt_alloc_atomic", "_rt_write_err_exit"),
        ("_rt_err_neg_bytes",),
        (),
        rt_bytes_zero_win64,
    ),
    "_rt_bytes_mul": RuntimeUnit(
        ("_rt_alloc_atomic", "_rt_write_err_exit"),
        ("_rt_err_ovf",),
        (),
        rt_bytes_mul_win64,
    ),
    "_rt_bytes_hex": RuntimeUnit(
        ("_rt_alloc_atomic",), ("_rt_hex_digits",), (), rt_bytes_hex_win64
    ),
    "_rt_bytes_contains_int": RuntimeUnit(
        ("_rt_write_err_exit",),
        ("_rt_err_byte_range",),
        (),
        rt_bytes_contains_int_win64,
    ),
    "_rt_bytes_find": RuntimeUnit((), (), (), rt_bytes_find_win64),
    "_rt_bytes_contains_bytes": RuntimeUnit(
        ("_rt_bytes_find",), (), (), rt_bytes_contains_bytes_win64
    ),
    "_rt_bytes_startswith": RuntimeUnit((), (), (), rt_bytes_startswith_win64),
    "_rt_bytes_endswith": RuntimeUnit((), (), (), rt_bytes_endswith_win64),
    "_rt_float_to_bits": RuntimeUnit((), (), (), rt_float_to_bits_win64),
    "_rt_bits_to_float": RuntimeUnit((), (), (), rt_bits_to_float_win64),
    "_rt_os_abspath": RuntimeUnit(
        (
            "_rt_check_path_no_nul",
            "_rt_alloc",
            "_rt_utf8_to_utf16",
            "_rt_utf16_to_utf8",
            "_rt_write_err_exit",
        ),
        ("_rt_err_os",),
        ("os_fs",),
        rt_os_abspath_win64,
    ),
    "_rt_rng_seed": RuntimeUnit((), ("_rt_rng_state", "_rt_rng_inited"), (), rt_rng_seed_win64),
    "_rt_rng_next_u64": RuntimeUnit(
        (), ("_rt_rng_state", "_rt_rng_inited"), ("time_win",), rt_rng_next_u64_win64
    ),
    "_rt_pg_blit": RuntimeUnit((), (), ("pygame_win64", "pygame_win"), rt_pg_blit_win64),
    "_rt_pg_draw_rect_ex": RuntimeUnit(
        (), (), ("pygame_win64", "pygame_win"), rt_pg_draw_rect_ex_win64
    ),
    "_rt_pg_draw_circle_ex": RuntimeUnit(
        (), (), ("pygame_win64", "pygame_win"), rt_pg_draw_circle_ex_win64
    ),
    "_rt_pg_render_text": RuntimeUnit(
        ("_rt_pg_surf_new",), (), ("pygame_win64", "pygame_win"), rt_pg_render_text_win64
    ),
    "_rt_pg_ev_next": RuntimeUnit(
        (), ("_pg_ev_last",), ("pygame_win64", "pygame_win"), rt_pg_ev_next_win64
    ),
    "_rt_pg_ev_arg": RuntimeUnit((), ("_pg_ev_last",), (), rt_pg_ev_arg_win64),
    "_rt_pg_set_caption": RuntimeUnit(
        (), (), ("pygame_win64", "pygame_win"), rt_pg_set_caption_win64
    ),
    "_rt_pg_set_cursor_visible": RuntimeUnit(
        (), (), ("pygame_win64", "pygame_win"), rt_pg_set_cursor_visible_win64
    ),
    "_rt_pg_mouse_x": RuntimeUnit((), (), ("pygame_win64", "pygame_win"), rt_pg_mouse_x_win64),
    "_rt_pg_mouse_y": RuntimeUnit((), (), ("pygame_win64", "pygame_win"), rt_pg_mouse_y_win64),
    "_rt_pg_mouse_buttons": RuntimeUnit(
        (), (), ("pygame_win64", "pygame_win"), rt_pg_mouse_buttons_win64
    ),
    "_rt_pg_play_wav_mem": RuntimeUnit(
        (), (), ("pygame_win64", "pygame_win"), rt_pg_play_wav_mem_win64
    ),
    "_rt_pg_surf_width": RuntimeUnit((), (), (), rt_pg_surf_width_win64),
    "_rt_pg_surf_height": RuntimeUnit((), (), (), rt_pg_surf_height_win64),
    "_rt_pg_set_active_window": RuntimeUnit(
        (),
        ("_pg_active_hwnd", "_pg_active_surf", "_rt_gc_pin_root"),
        (),
        rt_pg_set_active_window_win64,
    ),
    "_rt_pg_active_hwnd": RuntimeUnit((), ("_pg_active_hwnd",), (), rt_pg_active_hwnd_win64),
    "_rt_pg_active_surf": RuntimeUnit((), ("_pg_active_surf",), (), rt_pg_active_surf_win64),
    "_rt_os_name": RuntimeUnit((), ("_rt_str_os_nt",), (), rt_os_name_win64),
    "_rt_os_getenv": RuntimeUnit(
        ("_rt_alloc", "_rt_utf8_to_utf16", "_rt_utf16_to_utf8"),
        (),
        ("os_fs",),
        rt_os_getenv_win64,
    ),
    "_rt_stderr_write": RuntimeUnit(
        (), ("_rt_written",), ("data_structures",), rt_stderr_write_win64
    ),
    "_rt_clipboard_set": RuntimeUnit(
        (), (), ("clipboard_win",), rt_clipboard_set_win64
    ),
    "_rt_clipboard_get": RuntimeUnit(
        ("_rt_str_alloc",),
        ("_rt_str_empty",),
        ("clipboard_win", "utf16_win"),
        rt_clipboard_get_win64,
    ),
    "_rt_dlg_message_box": RuntimeUnit(
        ("_rt_utf8_to_utf16",), (), ("user32",), rt_dlg_message_box_win64
    ),
    "_rt_dlg_open_file": RuntimeUnit(
        ("_rt_alloc", "_rt_str_alloc", "_rt_utf8_to_utf16"),
        ("_rt_str_empty",),
        ("dlg_comdlg", "utf16_win"),
        rt_dlg_open_file_win64,
    ),
    "_rt_dlg_pick_folder": RuntimeUnit(
        ("_rt_alloc", "_rt_str_alloc", "_rt_utf8_to_utf16"),
        ("_rt_str_empty",),
        ("dlg_folder", "utf16_win"),
        rt_dlg_pick_folder_win64,
    ),
    "_rt_dlg_choose_color": RuntimeUnit(
        (), (), ("dlg_comdlg",), rt_dlg_choose_color_win64
    ),
    "_rt_pg_set_icon": RuntimeUnit(
        (), (), ("pygame_win64", "pygame_win"), rt_pg_set_icon_win64
    ),
    "_rt_pg_surf_free": RuntimeUnit(("_rt_free",), (), (), rt_pg_surf_free_win64),
    "_rt_tcp_listen": RuntimeUnit(
        (), ("_rt_wsa_started", "_rt_wsadata"), ("net_ws2",), rt_tcp_listen_win64
    ),
    "_rt_tcp_connect": RuntimeUnit(
        (), ("_rt_wsa_started", "_rt_wsadata"), ("net_ws2",), rt_tcp_connect_win64
    ),
    "_rt_tcp_accept": RuntimeUnit((), (), ("net_ws2",), rt_tcp_accept_win64),
    "_rt_tcp_recv": RuntimeUnit(("_rt_alloc",), (), ("net_ws2",), rt_tcp_recv_win64),
    "_rt_tcp_send": RuntimeUnit((), (), ("data_structures", "net_ws2"), rt_tcp_send_win64),
    "_rt_tcp_recv_bytes": RuntimeUnit(
        ("_rt_alloc",), (), ("net_ws2",), rt_tcp_recv_bytes_win64
    ),
    "_rt_tcp_send_bytes": RuntimeUnit((), (), ("net_ws2",), rt_tcp_send_bytes_win64),
    "_rt_tcp_close": RuntimeUnit((), (), ("net_ws2",), rt_tcp_close_win64),
    "_rt_http_request": RuntimeUnit(
        ("_rt_alloc",),
        (
            "_rt_str_http_agent",
            "_rt_str_http_ver",
            "_rt_str_http_timeout",
            "_rt_str_http_err",
        ),
        ("data_structures", "net_https", "zlib_fast"),
        rt_http_request_win64,
    ),
    "_rt_browser_open": RuntimeUnit(
        ("_rt_utf8_to_utf16",), ("_rt_str_shell_open",), ("shell32",), rt_browser_open_win64
    ),
    "_rt_proc_spawn": RuntimeUnit(
        ("_rt_utf8_to_utf16", "_rt_free"), (), ("proc_win",), rt_proc_spawn_win64
    ),
    "_rt_file_lock": RuntimeUnit(
        ("_rt_check_path_no_nul", "_rt_utf8_to_utf16", "_rt_free"),
        (),
        ("file_lock",),
        rt_file_lock_win64,
    ),
    "_rt_file_unlock": RuntimeUnit((), (), ("file_lock",), rt_file_unlock_win64),
    "_rt_os_mkdir": RuntimeUnit(
        ("_rt_check_path_no_nul", "_rt_utf8_to_utf16"), (), ("os_fs",), rt_os_mkdir_win64
    ),
    "_rt_sys_cmdline": RuntimeUnit(("_rt_utf16_to_utf8",), (), ("sys_win",), rt_sys_cmdline_win64),
    "_rt_sys_stdin_readline": RuntimeUnit(
        ("_rt_alloc", "_rt_str_alloc", "_rt_free"),
        ("_rt_written", "_rt_str_empty"),
        ("stdin_win",),
        rt_sys_stdin_readline_win64,
    ),
    "_rt_sys_stdin_read": RuntimeUnit(
        ("_rt_alloc", "_rt_str_alloc", "_rt_free"),
        ("_rt_written", "_rt_str_empty"),
        ("stdin_win",),
        rt_sys_stdin_read_win64,
    ),
    "_rt_os_replace": RuntimeUnit(
        ("_rt_check_path_no_nul", "_rt_utf8_to_utf16", "_rt_write_err_exit"),
        ("_rt_err_os", "_rt_err_fnf"),
        ("os_fs",),
        rt_os_replace_win64,
    ),
    "_rt_os_rmdir": RuntimeUnit(
        ("_rt_check_path_no_nul", "_rt_utf8_to_utf16"), (), ("os_fs",), rt_os_rmdir_win64
    ),
    "_rt_os_listdir": RuntimeUnit(
        (
            "_rt_check_path_no_nul",
            "_rt_alloc",
            "_rt_utf8_to_utf16",
            "_rt_utf16_to_utf8",
            "_rt_write_err_exit",
        ),
        ("_rt_err_os", "_rt_err_fnf", "_rt_str_empty"),
        ("data_structures", "os_fs"),
        rt_os_listdir_win64,
    ),
    "_rt_dyn_box": RuntimeUnit(("_rt_alloc",), (), (), rt_dyn_box_win64),
    "_rt_dyn_tag": RuntimeUnit((), (), (), rt_dyn_tag_win64),
    "_rt_dyn_unbox_int": RuntimeUnit(
        ("_rt_write_err_exit",), ("_rt_err_type",), (), rt_dyn_unbox_int_win64
    ),
    "_rt_dyn_unbox_float": RuntimeUnit(
        ("_rt_write_err_exit",), ("_rt_err_type",), (), rt_dyn_unbox_float_win64
    ),
    "_rt_dyn_unbox_ptr": RuntimeUnit(
        ("_rt_write_err_exit",), ("_rt_err_type",), (), rt_dyn_unbox_ptr_win64
    ),
    "_rt_dyn_truth": RuntimeUnit((), (), ("data_structures",), rt_dyn_truth_win64),
    "_rt_dyn_to_str": RuntimeUnit(
        ("_rt_int_to_str", "_rt_float_to_str", "_rt_bool_to_str"),
        (
            "_rt_str_none",
            "_rt_str_bytes_repr",
            "_rt_str_obj_repr",
            "_rt_str_list_repr",
            "_rt_str_dict_repr",
            "_rt_str_tuple_repr",
        ),
        (),
        rt_dyn_to_str_win64,
    ),
    "_rt_dyn_eq": RuntimeUnit(
        ("_rt_dict_key_at", "_rt_dict_has", "_rt_dict_get"),
        (),
        ("data_structures",),
        rt_dyn_eq_win64,
    ),
    "_rt_dyn_add": RuntimeUnit(
        ("_rt_dyn_box", "_rt_str_concat", "_rt_bytes_concat", "_rt_write_err_exit"),
        ("_rt_err_type",),
        (),
        rt_dyn_add_win64,
    ),
    "_rt_dyn_sub": RuntimeUnit(
        ("_rt_dyn_box", "_rt_write_err_exit"), ("_rt_err_type",), (), rt_dyn_sub_win64
    ),
    "_rt_dyn_mul": RuntimeUnit(
        ("_rt_dyn_box", "_rt_str_mul", "_rt_bytes_mul", "_rt_write_err_exit"),
        ("_rt_err_type",),
        (),
        rt_dyn_mul_win64,
    ),
    "_rt_dyn_div": RuntimeUnit(
        ("_rt_dyn_box", "_rt_write_err_exit"),
        ("_rt_err_type", "_rt_err_div0"),
        (),
        rt_dyn_div_win64,
    ),
    "_rt_dyn_neg": RuntimeUnit(
        ("_rt_dyn_box", "_rt_write_err_exit"), ("_rt_err_type",), (), rt_dyn_neg_win64
    ),
    "_rt_dyn_cmp_order": RuntimeUnit(
        ("_rt_str_cmp_order", "_rt_write_err_exit"),
        ("_rt_err_type",),
        (),
        rt_dyn_cmp_order_win64,
    ),
    "_rt_dyn_len": RuntimeUnit(
        ("_rt_str_len_cp", "_rt_write_err_exit"),
        ("_rt_err_type",),
        (),
        rt_dyn_len_win64,
    ),
    "_rt_dyn_getitem": RuntimeUnit(
        (
            "_rt_dict_get",
            "_rt_list_get",
            "_rt_str_index",
            "_rt_bytes_get",
            "_rt_dyn_box",
            "_rt_write_err_exit",
        ),
        ("_rt_err_type",),
        (),
        rt_dyn_getitem_win64,
    ),
    "_rt_dyn_setitem": RuntimeUnit(
        ("_rt_dict_set", "_rt_list_set", "_rt_write_err_exit"),
        ("_rt_err_type",),
        (),
        rt_dyn_setitem_win64,
    ),
    "_rt_dyn_contains": RuntimeUnit(
        (
            "_rt_dict_has",
            "_rt_dyn_eq",
            "_rt_str_contains",
            "_rt_bytes_contains_int",
            "_rt_bytes_contains_bytes",
            "_rt_write_err_exit",
        ),
        ("_rt_err_type",),
        (),
        rt_dyn_contains_win64,
    ),
}

_SDK_DIRECT_SYMS: dict[str, str] = {
    "FasmStrHash": "data_structures",
    "FasmStrCmp": "data_structures",
    "FasmStrLen": "data_structures",
    "FasmDictCreate": "data_structures",
    "FasmDictSet": "data_structures",
    "FasmDictGet": "data_structures",
    "FasmDictDelete": "data_structures",
    "FasmDictFree": "data_structures",
    "FasmDictGrow": "data_structures",
    "JsonGetStr": "json_fast",
    "JsonGetInt": "json_fast",
    "HttpsGet": "net_https",
    "EnableImmersiveDarkMode": "ui_fluent",
}


def resolve_needed_runtime(
    em: AsmEmitter,
    *,
    registry: dict[str, RuntimeUnit] = WIN64_RUNTIME_REGISTRY,
    data_registry: dict[str, RuntimeDataItem] = WIN64_DATA_REGISTRY,
    extra_roots: tuple[str, ...] = (),
) -> tuple[list[str], list[str], set[str]]:
    """Compute deterministic transitive closure of runtime code, data, and SDK deps."""
    seed_tokens: set[str] = set(extra_roots)
    for line in em.section_lines("text"):
        seed_tokens.update(_IDENT_RE.findall(line))

    needed_code: set[str] = set()
    needed_data: set[str] = {tok for tok in seed_tokens if tok in data_registry}
    needed_sdk: set[str] = {
        _SDK_DIRECT_SYMS[tok] for tok in seed_tokens if tok in _SDK_DIRECT_SYMS
    }

    stack = [tok for tok in seed_tokens if tok in registry]
    while stack:
        name = stack.pop()
        if name in needed_code:
            continue
        needed_code.add(name)
        unit = registry[name]
        needed_data.update(unit.data_deps)
        needed_sdk.update(unit.sdk_deps)
        for dep in unit.code_deps:
            if dep not in needed_code:
                stack.append(dep)

    if "pygame_win64" in needed_sdk:
        needed_sdk.add("pygame_win")
        needed_data.update(("_pg_ev_q", "_pg_ev_head", "_pg_ev_tail"))

    ordered_code = [name for name in registry if name in needed_code]
    ordered_data = [name for name in data_registry if name in needed_data]
    return ordered_code, ordered_data, needed_sdk


def emit_win64_runtime_tree_shaken(
    em: AsmEmitter,
    *,
    extra_roots: tuple[str, ...] = (),
) -> set[str]:
    """Emit only referenced Win64 runtime data and routines; return required SDK modules."""
    ordered_code, ordered_data, needed_sdk = resolve_needed_runtime(
        em, extra_roots=extra_roots
    )
    if ordered_data:
        with em.in_section("data"):
            em.comment("Runtime state and constants (tree-shaken)")
            for name in ordered_data:
                WIN64_DATA_REGISTRY[name].emit(em)
    if ordered_code:
        with em.in_section("runtime"):
            em.comment("Runtime helpers (tree-shaken)")
            for name in ordered_code:
                WIN64_RUNTIME_REGISTRY[name].emit(em)
    return needed_sdk
