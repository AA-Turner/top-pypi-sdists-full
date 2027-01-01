"""Modular, tree-shaken Linux x86-64 (ELF64, System V AMD64 ABI) runtime over raw syscalls."""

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
from pyfasmc.runtime.filelock_x64 import rt_file_lock_sysv, rt_file_unlock_sysv
from pyfasmc.runtime.gc_x64 import (
    GC_CORE_DATA_DEPS,
    emit_rt_gc_allocators,
    emit_rt_gc_ht,
    emit_rt_gc_mark_collect,
    emit_rt_raw_alloc_free,
    emit_rt_vm_helpers,
    make_gc_data_emitters,
)
from pyfasmc.runtime.linux64_dyn import (
    ERR_TYPE_MSG,
    rt_dyn_add_sysv,
    rt_dyn_box_sysv,
    rt_dyn_cmp_order_sysv,
    rt_dyn_contains_sysv,
    rt_dyn_div_sysv,
    rt_dyn_eq_sysv,
    rt_dyn_getitem_sysv,
    rt_dyn_len_sysv,
    rt_dyn_mul_sysv,
    rt_dyn_neg_sysv,
    rt_dyn_setitem_sysv,
    rt_dyn_sub_sysv,
    rt_dyn_tag_sysv,
    rt_dyn_to_str_sysv,
    rt_dyn_truth_sysv,
    rt_dyn_unbox_float_sysv,
    rt_dyn_unbox_int_sysv,
    rt_dyn_unbox_ptr_sysv,
)
from pyfasmc.runtime.linux64_extra import (
    rt_check_path_no_nul_sysv,
    rt_dict_keys_sysv,
    rt_dict_remove_sysv,
    rt_dict_values_sysv,
    rt_list_copy_sysv,
    rt_list_extend_sysv,
    rt_list_reverse_sysv,
    rt_list_slice_sysv,
    rt_str_find_sysv,
    rt_str_has_nul_sysv,
    rt_str_join_sysv,
    rt_str_replace_sysv,
    rt_str_slice_sysv,
    rt_str_split_sysv,
)
from pyfasmc.runtime.linux64_stage5 import (
    rt_dict_clear_sysv,
    rt_dict_items_sysv,
    rt_dict_pop_sysv,
    rt_exc_msg_str_sysv,
    rt_file_close_sysv,
    rt_file_open_sysv,
    rt_file_read_sysv,
    rt_file_readlines_sysv,
    rt_file_write_sysv,
    rt_list_sort_sysv,
)
from pyfasmc.runtime.linux64_stage7 import (
    rt_bytes_cmp_sysv,
    rt_bytes_concat_sysv,
    rt_bytes_get_sysv,
    rt_bytes_slice_sysv,
    rt_file_read_bytes_n_sysv,
    rt_file_read_bytes_sysv,
    rt_file_seek_sysv,
    rt_file_write_bytes_sysv,
    rt_print_bytes_sysv,
)
from pyfasmc.runtime.linux64_stage8 import (
    rt_os_disk_free_sysv,
    rt_os_disk_total_sysv,
    rt_os_exists_sysv,
    rt_os_filemtime_sysv,
    rt_os_filesize_sysv,
    rt_os_getcwd_sysv,
    rt_os_isdir_sysv,
    rt_os_isfile_sysv,
    rt_os_remove_sysv,
    rt_sys_exit_sysv,
)
from pyfasmc.runtime.linux64_stage9 import (
    rt_np_add_sysv,
    rt_np_alloc_sysv,
    rt_np_cols_sysv,
    rt_np_div_sysv,
    rt_np_dot_sysv,
    rt_np_fill_sysv,
    rt_np_get2_sysv,
    rt_np_get_sysv,
    rt_np_matmul_sysv,
    rt_np_max_sysv,
    rt_np_min_sysv,
    rt_np_mul_sysv,
    rt_np_rows_sysv,
    rt_np_scale_sysv,
    rt_np_set2_sysv,
    rt_np_set_sysv,
    rt_np_size_sysv,
    rt_np_sub_sysv,
    rt_np_sum_sysv,
    rt_np_transpose_sysv,
    rt_pg_draw_circle_sysv,
    rt_pg_draw_line_sysv,
    rt_pg_draw_rect_sysv,
    rt_pg_fill_sysv,
    rt_pg_get_pixel_sysv,
    rt_pg_set_pixel_sysv,
    rt_pg_surf_new_sysv,
)
from pyfasmc.runtime.linux64_stage10 import (
    rt_bytes_from_list_sysv,
    rt_float_to_fixed_sysv,
    rt_int_to_base_sysv,
    rt_time_monotonic_sysv,
    rt_time_sleep_sysv,
    rt_time_wall_sysv,
)
from pyfasmc.runtime.linux64_stage11 import (
    rt_bits_to_float_sysv,
    rt_bytes_contains_bytes_sysv,
    rt_bytes_contains_int_sysv,
    rt_bytes_decode_sysv,
    rt_bytes_endswith_sysv,
    rt_bytes_find_sysv,
    rt_bytes_hex_sysv,
    rt_bytes_mul_sysv,
    rt_bytes_startswith_sysv,
    rt_bytes_zero_sysv,
    rt_codec_resolve_sysv,
    rt_float_to_bits_sysv,
    rt_str_encode_sysv,
)
from pyfasmc.runtime.linux64_stage12 import (
    rt_os_abspath_sysv,
    rt_rng_next_u64_sysv,
    rt_rng_seed_sysv,
)
from pyfasmc.runtime.linux64_stage12_pg import (
    rt_pg_blit_sysv,
    rt_pg_draw_circle_ex_sysv,
    rt_pg_draw_rect_ex_sysv,
    rt_pg_surf_height_sysv,
    rt_pg_surf_width_sysv,
)
from pyfasmc.runtime.linux64_stage17 import (
    rt_os_getenv_sysv,
    rt_os_listdir_sysv,
    rt_os_mkdir_sysv,
    rt_os_name_sysv,
    rt_os_replace_sysv,
    rt_os_rmdir_sysv,
    rt_stderr_write_sysv,
    rt_sys_cmdline_sysv,
    rt_sys_stdin_read_sysv,
    rt_sys_stdin_readline_sysv,
)
from pyfasmc.runtime.linux64_stage18 import (
    rt_clipboard_get_sysv,
    rt_clipboard_set_sysv,
    rt_dlg_choose_color_sysv,
    rt_dlg_message_box_sysv,
    rt_dlg_open_file_sysv,
    rt_dlg_pick_folder_sysv,
    rt_pg_set_icon_sysv,
    rt_pg_surf_free_sysv,
)
from pyfasmc.runtime.linux64_stage19_net import (
    rt_tcp_accept_sysv,
    rt_tcp_close_sysv,
    rt_tcp_connect_sysv,
    rt_tcp_listen_sysv,
    rt_tcp_recv_bytes_sysv,
    rt_tcp_recv_sysv,
    rt_tcp_send_bytes_sysv,
    rt_tcp_send_sysv,
)
from pyfasmc.runtime.linux64_stage21_http import (
    rt_browser_open_sysv,
    rt_http_request_sysv,
)
from pyfasmc.runtime.linux64_stage153_proc import rt_proc_spawn_sysv
from pyfasmc.runtime.ryu_float import (
    emit_rt_float_to_str,
    emit_ryu_pow5_fwd,
    emit_ryu_pow5_inv,
)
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
class LinuxUnit:
    code_deps: tuple[str, ...]
    data_deps: tuple[str, ...]
    emit: Callable[[AsmEmitter], None]


def _fn(em: AsmEmitter, name: str) -> None:
    em.blank()
    em.label(name)


def _rt_gc_vm_helpers(em: AsmEmitter) -> None:
    emit_rt_vm_helpers(em, target="linux64")


def _rt_gc_raw_alloc_free(em: AsmEmitter) -> None:
    emit_rt_raw_alloc_free(em, target="linux64")


def _rt_gc_ht(em: AsmEmitter) -> None:
    emit_rt_gc_ht(em, target="linux64")


def _rt_gc_mark_collect(em: AsmEmitter) -> None:
    emit_rt_gc_mark_collect(em, target="linux64")


def _rt_gc_allocators(em: AsmEmitter) -> None:
    emit_rt_gc_allocators(em, target="linux64")


def _rt_strlen(em: AsmEmitter) -> None:
    _fn(em, "_rt_strlen")
    with em.indented():
        em.emit("xor", "eax", "eax")
        em.emit("test", "rdi", "rdi")
        em.emit("jz", ".done")
        em.emit("mov", "rax", "rdi")
        em.emit("and", "eax", "0FFFh")
        em.emit("cmp", "eax", "16")
        em.emit("jb", ".scan")
        em.emit("mov", "rax", "05354524C454E3031h")
        em.emit("cmp", "qword [rdi - 16]", "rax")
        em.emit("jne", ".scan")
        em.emit("mov", "rax", "[rdi - 8]")
        em.emit("ret")
        em.raw_line(".scan:")
        em.emit("xor", "eax", "eax")
        em.raw_line(".loop:")
        em.emit("cmp", "byte [rdi + rax]", "0")
        em.emit("je", ".done")
        em.emit("inc", "rax")
        em.emit("jmp", ".loop")
        em.raw_line(".done:")
        em.emit("ret")


def _rt_str_hash(em: AsmEmitter) -> None:
    _fn(em, "_rt_str_hash")
    with em.indented():
        em.emit("test", "rdi", "rdi")
        em.emit("jz", ".hzero")
        em.emit("push", "r12")
        em.emit("mov", "r12", "rdi")
        em.emit("call", "_rt_strlen")
        em.emit("mov", "r9", "rax")
        em.emit("mov", "rax", "0CBF29CE484222325h")
        em.emit("mov", "rdx", "100000001B3h")
        em.raw_line(".loop:")
        em.emit("test", "r9", "r9")
        em.emit("jz", ".end")
        em.emit("movzx", "ecx", "byte [r12]")
        em.emit("xor", "rax", "rcx")
        em.emit("imul", "rax", "rdx")
        em.emit("inc", "r12")
        em.emit("dec", "r9")
        em.emit("jmp", ".loop")
        em.raw_line(".end:")
        em.emit("pop", "r12")
        em.emit("test", "rax", "rax")
        em.emit("jz", ".hfix")
        em.emit("cmp", "rax", "-1")
        em.emit("jne", ".ret")
        em.raw_line(".hfix:")
        em.emit("mov", "rax", "1")
        em.raw_line(".ret:")
        em.emit("ret")
        em.raw_line(".hzero:")
        em.emit("mov", "rax", "0CBF29CE484222325h")
        em.emit("ret")


def _rt_int_hash(em: AsmEmitter) -> None:
    _fn(em, "_rt_int_hash")
    with em.indented():
        em.emit("mov", "rax", "rdi")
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


def _rt_str_cmp(em: AsmEmitter) -> None:
    _fn(em, "_rt_str_cmp")
    with em.indented():
        em.emit("test", "rdi", "rdi")
        em.emit("jz", ".null1")
        em.emit("test", "rsi", "rsi")
        em.emit("jz", ".ne")
        em.emit("cmp", "rdi", "rsi")
        em.emit("je", ".eq")
        em.emit("push", "r12")
        em.emit("push", "r13")
        em.emit("push", "r14")
        em.emit("mov", "r12", "rdi")
        em.emit("mov", "r13", "rsi")
        em.emit("call", "_rt_strlen")
        em.emit("mov", "r14", "rax")
        em.emit("mov", "rdi", "r13")
        em.emit("call", "_rt_strlen")
        em.emit("cmp", "r14", "rax")
        em.emit("jne", ".ne_pop")
        em.emit("test", "r14", "r14")
        em.emit("jz", ".eq_pop")
        em.emit("mov", "rsi", "r12")
        em.emit("mov", "rdi", "r13")
        em.emit("mov", "rcx", "r14")
        em.emit("repe", "cmpsb")
        em.emit("je", ".eq_pop")
        em.raw_line(".ne_pop:")
        em.emit("pop", "r14")
        em.emit("pop", "r13")
        em.emit("pop", "r12")
        em.raw_line(".ne:")
        em.emit("xor", "eax", "eax")
        em.emit("ret")
        em.raw_line(".eq_pop:")
        em.emit("pop", "r14")
        em.emit("pop", "r13")
        em.emit("pop", "r12")
        em.raw_line(".eq:")
        em.emit("mov", "eax", "1")
        em.emit("ret")
        em.raw_line(".null1:")
        em.emit("test", "rsi", "rsi")
        em.emit("jz", ".eq")
        em.emit("xor", "eax", "eax")
        em.emit("ret")


def _rt_str_cmp_order(em: AsmEmitter) -> None:
    _fn(em, "_rt_str_cmp_order")
    with em.indented():
        em.emit("push", "r12")
        em.emit("push", "r13")
        em.emit("push", "r14")
        em.emit("push", "r15")
        em.emit("mov", "r12", "rdi")
        em.emit("mov", "r13", "rsi")
        em.emit("call", "_rt_strlen")
        em.emit("mov", "r14", "rax")
        em.emit("mov", "rdi", "r13")
        em.emit("call", "_rt_strlen")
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
        em.emit("pop", "r15")
        em.emit("pop", "r14")
        em.emit("pop", "r13")
        em.emit("pop", "r12")
        em.emit("ret")


def _rt_write_bytes(em: AsmEmitter) -> None:
    _fn(em, "_rt_write_bytes")
    with em.indented():
        em.emit("test", "rsi", "rsi")
        em.emit("jz", ".done")
        em.emit("mov", "rdx", "rsi")
        em.emit("mov", "rsi", "rdi")
        em.emit("mov", "edi", "1")
        em.emit("mov", "eax", "1")
        em.emit("syscall")
        em.raw_line(".done:")
        em.emit("ret")


def _rt_write_err_exit(em: AsmEmitter) -> None:
    _fn(em, "_rt_write_err_exit")
    with em.indented():
        em.emit("mov", "rax", "[_rt_exc_handler]")
        em.emit("test", "rax", "rax")
        em.emit("jz", ".fatal")
        em.emit("mov", "[rax + 32]", "rsi")
        em.emit("mov", "[rax + 40]", "rdi")
        em.emit("mov", "qword [rax + 48]", "0")
        em.emit("mov", "rcx", "[rax]")
        em.emit("mov", "[_rt_exc_handler]", "rcx")
        em.emit("mov", "rbp", "[rax + 16]")
        em.emit("mov", "rsp", "[rax + 8]")
        em.emit("jmp", "qword [rax + 24]")
        em.raw_line(".fatal:")
        em.emit("push", "rsi")
        em.emit("push", "rdi")
        em.emit("call", "_rt_strlen")
        em.emit("pop", "rsi")
        em.emit("mov", "rdx", "rax")
        em.emit("mov", "edi", "2")
        em.emit("mov", "eax", "1")
        em.emit("syscall")
        em.emit("pop", "rdi")
        em.emit("mov", "eax", "60")
        em.emit("syscall")


def _rt_print_cstr(em: AsmEmitter) -> None:
    _fn(em, "_rt_print_cstr")
    with em.indented():
        em.emit("push", "rdi")
        em.emit("call", "_rt_strlen")
        em.emit("pop", "rdi")
        em.emit("mov", "rsi", "rax")
        em.emit("jmp", "_rt_write_bytes")


def _rt_int_pow(em: AsmEmitter) -> None:
    _fn(em, "_rt_int_pow")
    with em.indented():
        em.emit("test", "rsi", "rsi")
        em.emit("jge", ".ok")
        em.emit("mov", "rdi", "_rt_err_ovf")
        em.emit("mov", "rsi", "2")
        em.emit("call", "_rt_write_err_exit")
        em.raw_line(".ok:")
        em.emit("mov", "rax", "1")
        em.raw_line(".loop:")
        em.emit("test", "rsi", "rsi")
        em.emit("jz", ".done")
        em.emit("test", "rsi", "1")
        em.emit("jz", ".even")
        em.emit("imul", "rax", "rdi")
        em.raw_line(".even:")
        em.emit("imul", "rdi", "rdi")
        em.emit("shr", "rsi", "1")
        em.emit("jmp", ".loop")
        em.raw_line(".done:")
        em.emit("ret")


def _rt_int_to_str(em: AsmEmitter) -> None:
    _fn(em, "_rt_int_to_str")
    with em.indented():
        em.emit("push", "rbx")
        em.emit("push", "r12")
        em.emit("push", "r13")
        em.emit("sub", "rsp", "32")
        em.emit("mov", "rbx", "rdi")
        em.emit("lea", "r13", "[rsp + 31]")
        em.emit("mov", "byte [r13]", "0")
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
        em.emit("dec", "r13")
        em.emit("mov", "[r13]", "dl")
        em.emit("test", "rax", "rax")
        em.emit("jnz", ".digits")
        em.emit("test", "r8d", "r8d")
        em.emit("jz", ".alloc")
        em.emit("dec", "r13")
        em.emit("mov", "byte [r13]", "'-'")
        em.raw_line(".alloc:")
        em.emit("lea", "r12", "[rsp + 31]")
        em.emit("sub", "r12", "r13")
        em.emit("mov", "rdi", "r12")
        em.emit("call", "_rt_str_alloc")
        em.emit("mov", "rdi", "rax")
        em.emit("mov", "rbx", "rax")
        em.emit("mov", "rsi", "r13")
        em.emit("mov", "rcx", "r12")
        em.emit("rep", "movsb")
        em.emit("mov", "byte [rdi]", "0")
        em.emit("mov", "rax", "rbx")
        em.emit("add", "rsp", "32")
        em.emit("pop", "r13")
        em.emit("pop", "r12")
        em.emit("pop", "rbx")
        em.emit("ret")


def _rt_str_to_int(em: AsmEmitter) -> None:
    _fn(em, "_rt_str_to_int")
    with em.indented():
        em.emit("push", "rbx")
        em.emit("push", "r12")
        em.emit("sub", "rsp", "8")
        em.emit("mov", "rbx", "rdi")
        em.emit("test", "rbx", "rbx")
        em.emit("jz", ".bad")
        em.emit("call", "_rt_strlen")
        em.emit("lea", "r12", "[rbx + rax]")
        em.emit("mov", "rsi", "rbx")
        em.raw_line(".ws:")
        em.emit("cmp", "rsi", "r12")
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
        em.emit("jmp", ".dstart")
        em.raw_line(".chk_plus:")
        em.emit("cmp", "al", "'+'")
        em.emit("jne", ".dstart")
        em.emit("inc", "rsi")
        em.raw_line(".dstart:")
        em.emit("mov", "r10", "07FFFFFFFFFFFFFFFh")
        em.emit("test", "r8d", "1")
        em.emit("jz", "@f")
        em.emit("mov", "r10", "08000000000000000h")
        em.raw_line("@@:")
        em.emit("mov", "r11d", "10")
        em.emit("xor", "rax", "rax")
        em.emit("xor", "r9d", "r9d")
        em.raw_line(".dloop:")
        em.emit("cmp", "rsi", "r12")
        em.emit("jae", ".dend")
        em.emit("movzx", "ecx", "byte [rsi]")
        em.emit("cmp", "cl", "'0'")
        em.emit("jb", ".tws")
        em.emit("cmp", "cl", "'9'")
        em.emit("ja", ".tws")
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
        em.raw_line(".tws:")
        em.emit("cmp", "rsi", "r12")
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
        em.emit("jmp", ".tws")
        em.raw_line(".dend:")
        em.emit("test", "r9d", "r9d")
        em.emit("jz", ".bad")
        em.emit("cmp", "rsi", "r12")
        em.emit("jne", ".bad")
        em.emit("test", "r8d", "2")
        em.emit("jnz", ".ovf")
        em.emit("test", "r8d", "1")
        em.emit("jz", ".ok")
        em.emit("neg", "rax")
        em.raw_line(".ok:")
        em.emit("add", "rsp", "8")
        em.emit("pop", "r12")
        em.emit("pop", "rbx")
        em.emit("ret")
        em.raw_line(".ovf:")
        em.emit("mov", "rdi", "_rt_err_ovf")
        em.emit("mov", "rsi", "2")
        em.emit("call", "_rt_write_err_exit")
        em.raw_line(".bad:")
        em.emit("mov", "rdi", "_rt_err_int")
        em.emit("mov", "rsi", "7")
        em.emit("call", "_rt_write_err_exit")


def _rt_bool_to_str(em: AsmEmitter) -> None:
    _fn(em, "_rt_bool_to_str")
    with em.indented():
        em.emit("test", "rdi", "rdi")
        em.emit("jz", ".f")
        em.emit("mov", "rax", "_rt_str_true")
        em.emit("ret")
        em.raw_line(".f:")
        em.emit("mov", "rax", "_rt_str_false")
        em.emit("ret")


def _rt_float_to_str(em: AsmEmitter) -> None:
    emit_rt_float_to_str(em, target="linux64")


def _rt_str_concat(em: AsmEmitter) -> None:
    _fn(em, "_rt_str_concat")
    with em.indented():
        em.emit("push", "r12")
        em.emit("push", "r13")
        em.emit("push", "r14")
        em.emit("push", "r15")
        em.emit("mov", "r12", "rdi")
        em.emit("mov", "r13", "rsi")
        em.emit("call", "_rt_strlen")
        em.emit("mov", "r14", "rax")
        em.emit("mov", "rdi", "r13")
        em.emit("call", "_rt_strlen")
        em.emit("mov", "r15", "rax")
        em.emit("lea", "rdi", "[r14 + r15]")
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
        em.emit("pop", "r15")
        em.emit("pop", "r14")
        em.emit("pop", "r13")
        em.emit("pop", "r12")
        em.emit("ret")


def _rt_str_mul(em: AsmEmitter) -> None:
    _fn(em, "_rt_str_mul")
    with em.indented():
        em.emit("test", "rsi", "rsi")
        em.emit("jg", ".pos")
        em.emit("mov", "rax", "_rt_str_empty")
        em.emit("ret")
        em.raw_line(".pos:")
        em.emit("push", "r12")
        em.emit("push", "r13")
        em.emit("push", "r14")
        em.emit("mov", "r12", "rdi")
        em.emit("mov", "r13", "rsi")
        em.emit("call", "_rt_strlen")
        em.emit("mov", "r14", "rax")
        em.emit("test", "r14", "r14")
        em.emit("jnz", ".nonempty")
        em.emit("mov", "rax", "_rt_str_empty")
        em.emit("pop", "r14")
        em.emit("pop", "r13")
        em.emit("pop", "r12")
        em.emit("ret")
        em.raw_line(".nonempty:")
        em.emit("imul", "rax", "r13")
        em.emit("mov", "rdi", "rax")
        em.emit("call", "_rt_str_alloc")
        em.emit("mov", "rdi", "rax")
        em.emit("mov", "r8", "rax")
        em.raw_line(".rep:")
        em.emit("mov", "rsi", "r12")
        em.emit("mov", "rcx", "r14")
        em.emit("rep", "movsb")
        em.emit("dec", "r13")
        em.emit("jnz", ".rep")
        em.emit("mov", "byte [rdi]", "0")
        em.emit("mov", "rax", "r8")
        em.emit("pop", "r14")
        em.emit("pop", "r13")
        em.emit("pop", "r12")
        em.emit("ret")


def _rt_str_len_cp(em: AsmEmitter) -> None:
    _fn(em, "_rt_str_len_cp")
    with em.indented():
        em.emit("push", "r12")
        em.emit("mov", "r12", "rdi")
        em.emit("call", "_rt_strlen")
        em.emit("mov", "r8", "rax")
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
        em.emit("pop", "r12")
        em.emit("ret")


def _rt_str_index(em: AsmEmitter) -> None:
    _fn(em, "_rt_str_index")
    with em.indented():
        em.emit("push", "r12")
        em.emit("push", "r13")
        em.emit("push", "r14")
        em.emit("mov", "r12", "rdi")
        em.emit("mov", "r13", "rsi")
        em.emit("call", "_rt_strlen")
        em.emit("mov", "r14", "rax")
        em.emit("mov", "rdi", "r12")
        em.emit("call", "_rt_str_len_cp")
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
        em.emit("mov", "edi", "1")
        em.emit("call", "_rt_str_alloc")
        em.emit("mov", "dl", "[r12 + r13]")
        em.emit("mov", "[rax]", "dl")
        em.emit("mov", "byte [rax + 1]", "0")
        em.raw_line(".exit:")
        em.emit("pop", "r14")
        em.emit("pop", "r13")
        em.emit("pop", "r12")
        em.emit("ret")
        em.raw_line(".utf8:")
        em.emit("xor", "ecx", "ecx")
        em.emit("xor", "edx", "edx")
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
        em.emit("mov", "r13", "rcx")
        em.emit("mov", "r8d", "1")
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
        em.emit("mov", "rdi", "r8")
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
        em.emit("mov", "rdi", "_rt_err_idx")
        em.emit("mov", "rsi", "4")
        em.emit("call", "_rt_write_err_exit")


def _emit_str_case(em: AsmEmitter, name: str, *, to_upper: bool) -> None:
    lo = "'a'" if to_upper else "'A'"
    hi = "'z'" if to_upper else "'Z'"
    delta = "-32" if to_upper else "32"
    _fn(em, name)
    with em.indented():
        em.emit("push", "r12")
        em.emit("push", "r13")
        em.emit("mov", "r12", "rdi")
        em.emit("call", "_rt_strlen")
        em.emit("mov", "r13", "rax")
        em.emit("mov", "rdi", "r13")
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
            em.emit("cmp", "r9b", "0x80")
            em.emit("jb", ".store2")
            em.emit("cmp", "r9b", "0x8F")
            em.emit("ja", ".chk_d1_hi")
            em.emit("mov", "dl", "0xD0")
            em.emit("add", "r9b", "0x20")
            em.emit("jmp", ".store2")
            em.raw_line(".chk_d1_hi:")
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
        em.emit("pop", "r13")
        em.emit("pop", "r12")
        em.emit("ret")


def _rt_str_lower(em: AsmEmitter) -> None:
    _emit_str_case(em, "_rt_str_lower", to_upper=False)


def _rt_str_upper(em: AsmEmitter) -> None:
    _emit_str_case(em, "_rt_str_upper", to_upper=True)


def _rt_str_strip(em: AsmEmitter) -> None:
    _fn(em, "_rt_str_strip")
    with em.indented():
        em.emit("push", "rbx")
        em.emit("push", "r12")
        em.emit("push", "r13")
        em.emit("mov", "rbx", "rdi")
        em.emit("mov", "r12", "rdi")
        em.emit("call", "_rt_strlen")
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
        em.emit("mov", "rdi", "r13")
        em.emit("call", "_rt_str_alloc")
        em.emit("mov", "rdi", "rax")
        em.emit("mov", "r8", "rax")
        em.emit("mov", "rsi", "r12")
        em.emit("mov", "rcx", "r13")
        em.emit("rep", "movsb")
        em.emit("mov", "byte [rdi]", "0")
        em.emit("mov", "rax", "r8")
        em.emit("pop", "r13")
        em.emit("pop", "r12")
        em.emit("pop", "rbx")
        em.emit("ret")


def _rt_str_startswith(em: AsmEmitter) -> None:
    _fn(em, "_rt_str_startswith")
    with em.indented():
        em.emit("push", "r12")
        em.emit("push", "r13")
        em.emit("push", "r14")
        em.emit("mov", "r12", "rdi")
        em.emit("mov", "r13", "rsi")
        em.emit("call", "_rt_strlen")
        em.emit("mov", "r14", "rax")
        em.emit("mov", "rdi", "r13")
        em.emit("call", "_rt_strlen")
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
        em.emit("pop", "r14")
        em.emit("pop", "r13")
        em.emit("pop", "r12")
        em.emit("ret")


def _rt_str_endswith(em: AsmEmitter) -> None:
    _fn(em, "_rt_str_endswith")
    with em.indented():
        em.emit("push", "r12")
        em.emit("push", "r13")
        em.emit("push", "r14")
        em.emit("mov", "r12", "rdi")
        em.emit("mov", "r13", "rsi")
        em.emit("call", "_rt_strlen")
        em.emit("mov", "r14", "rax")
        em.emit("mov", "rdi", "r13")
        em.emit("call", "_rt_strlen")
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
        em.emit("pop", "r14")
        em.emit("pop", "r13")
        em.emit("pop", "r12")
        em.emit("ret")


def _rt_str_contains(em: AsmEmitter) -> None:
    _fn(em, "_rt_str_contains")
    with em.indented():
        em.emit("call", "_rt_str_find")
        em.emit("test", "rax", "rax")
        em.emit("setge", "al")
        em.emit("movzx", "eax", "al")
        em.emit("ret")


def _rt_list_new(em: AsmEmitter) -> None:
    _fn(em, "_rt_list_new")
    with em.indented():
        em.emit("push", "r12")
        em.emit("push", "r13")
        em.emit("cmp", "rdi", "4")
        em.emit("jge", ".ok")
        em.emit("mov", "rdi", "4")
        em.raw_line(".ok:")
        em.emit("mov", "r12", "rdi")
        em.emit("mov", "edi", "24")
        em.emit("call", "_rt_alloc")
        em.emit("mov", "r13", "rax")
        em.emit("mov", "rdi", "r12")
        em.emit("shl", "rdi", "3")
        em.emit("call", "_rt_alloc")
        em.emit("mov", "qword [r13]", "0")
        em.emit("mov", "[r13 + 8]", "r12")
        em.emit("mov", "[r13 + 16]", "rax")
        em.emit("mov", "rax", "r13")
        em.emit("pop", "r13")
        em.emit("pop", "r12")
        em.emit("ret")


def _rt_list_append(em: AsmEmitter) -> None:
    _fn(em, "_rt_list_append")
    with em.indented():
        em.emit("push", "r12")
        em.emit("push", "r13")
        em.emit("push", "r14")
        em.emit("mov", "r12", "rdi")
        em.emit("mov", "r13", "rsi")
        em.emit("mov", "rax", "[r12]")
        em.emit("cmp", "rax", "[r12 + 8]")
        em.emit("jb", ".store")
        em.emit("mov", "r14", "[r12 + 8]")
        em.emit("mov", "rsi", "r14")
        em.emit("shl", "rsi", "4")  # 2 * cap * 8 bytes
        em.emit("mov", "rdi", "[r12 + 16]")
        em.emit("call", "_rt_realloc")
        em.emit("shl", "r14", "1")
        em.emit("mov", "[r12 + 8]", "r14")
        em.emit("mov", "[r12 + 16]", "rax")
        em.raw_line(".store:")
        em.emit("mov", "rax", "[r12]")
        em.emit("mov", "rcx", "[r12 + 16]")
        em.emit("mov", "[rcx + rax * 8]", "r13")
        em.emit("inc", "qword [r12]")
        em.emit("pop", "r14")
        em.emit("pop", "r13")
        em.emit("pop", "r12")
        em.emit("ret")


def _rt_list_get(em: AsmEmitter) -> None:
    _fn(em, "_rt_list_get")
    with em.indented():
        em.emit("mov", "rax", "[rdi]")
        em.emit("test", "rsi", "rsi")
        em.emit("jge", ".chk")
        em.emit("add", "rsi", "rax")
        em.raw_line(".chk:")
        em.emit("test", "rsi", "rsi")
        em.emit("jl", ".oob")
        em.emit("cmp", "rsi", "rax")
        em.emit("jge", ".oob")
        em.emit("mov", "rcx", "[rdi + 16]")
        em.emit("mov", "rax", "[rcx + rsi * 8]")
        em.emit("ret")
        em.raw_line(".oob:")
        em.emit("mov", "rdi", "_rt_err_idx")
        em.emit("mov", "rsi", "4")
        em.emit("call", "_rt_write_err_exit")


def _rt_list_set(em: AsmEmitter) -> None:
    _fn(em, "_rt_list_set")
    with em.indented():
        em.emit("mov", "rax", "[rdi]")
        em.emit("test", "rsi", "rsi")
        em.emit("jge", ".chk")
        em.emit("add", "rsi", "rax")
        em.raw_line(".chk:")
        em.emit("test", "rsi", "rsi")
        em.emit("jl", ".oob")
        em.emit("cmp", "rsi", "rax")
        em.emit("jge", ".oob")
        em.emit("mov", "rcx", "[rdi + 16]")
        em.emit("mov", "[rcx + rsi * 8]", "rdx")
        em.emit("ret")
        em.raw_line(".oob:")
        em.emit("mov", "rdi", "_rt_err_idx")
        em.emit("mov", "rsi", "4")
        em.emit("call", "_rt_write_err_exit")


def _rt_list_pop(em: AsmEmitter) -> None:
    _fn(em, "_rt_list_pop")
    with em.indented():
        em.emit("mov", "r9", "[rdi]")
        em.emit("test", "r9", "r9")
        em.emit("jz", ".empty")
        em.emit("test", "rdx", "rdx")
        em.emit("jnz", ".with_idx")
        em.emit("lea", "rsi", "[r9 - 1]")
        em.emit("jmp", ".chk")
        em.raw_line(".with_idx:")
        em.emit("test", "rsi", "rsi")
        em.emit("jge", ".chk")
        em.emit("add", "rsi", "r9")
        em.raw_line(".chk:")
        em.emit("test", "rsi", "rsi")
        em.emit("jl", ".oob")
        em.emit("cmp", "rsi", "r9")
        em.emit("jge", ".oob")
        em.emit("mov", "r10", "[rdi + 16]")
        em.emit("mov", "rax", "[r10 + rsi * 8]")
        em.emit("dec", "r9")
        em.emit("mov", "[rdi]", "r9")
        em.raw_line(".shift:")
        em.emit("cmp", "rsi", "r9")
        em.emit("jge", ".done")
        em.emit("mov", "r11", "[r10 + rsi * 8 + 8]")
        em.emit("mov", "[r10 + rsi * 8]", "r11")
        em.emit("inc", "rsi")
        em.emit("jmp", ".shift")
        em.raw_line(".done:")
        em.emit("ret")
        em.raw_line(".empty:")
        em.emit("mov", "rdi", "_rt_err_pop")
        em.emit("mov", "rsi", "6")
        em.emit("call", "_rt_write_err_exit")
        em.raw_line(".oob:")
        em.emit("mov", "rdi", "_rt_err_idx")
        em.emit("mov", "rsi", "4")
        em.emit("call", "_rt_write_err_exit")


def _rt_list_contains(em: AsmEmitter) -> None:
    _fn(em, "_rt_list_contains")
    with em.indented():
        em.emit("push", "r12")
        em.emit("push", "r13")
        em.emit("push", "r14")
        em.emit("push", "r15")
        em.emit("push", "rbx")
        em.emit("mov", "r12", "[rdi + 16]")
        em.emit("mov", "r13", "[rdi]")
        em.emit("mov", "r14", "rsi")
        em.emit("mov", "r15", "rdx")
        em.emit("xor", "ebx", "ebx")
        em.raw_line(".loop:")
        em.emit("cmp", "rbx", "r13")
        em.emit("jge", ".no")
        em.emit("mov", "rdi", "[r12 + rbx * 8]")
        em.emit("cmp", "r15", "2")
        em.emit("je", ".cstr")
        em.emit("cmp", "r15", "1")
        em.emit("je", ".cflt")
        em.emit("cmp", "rdi", "r14")
        em.emit("je", ".yes")
        em.emit("jmp", ".next")
        em.raw_line(".cflt:")
        em.emit("movq", "xmm0", "rdi")
        em.emit("movq", "xmm1", "r14")
        em.emit("ucomisd", "xmm0", "xmm1")
        em.emit("jp", ".next")
        em.emit("je", ".yes")
        em.emit("jmp", ".next")
        em.raw_line(".cstr:")
        em.emit("mov", "rsi", "r14")
        em.emit("call", "_rt_str_cmp")
        em.emit("test", "eax", "eax")
        em.emit("jnz", ".yes")
        em.raw_line(".next:")
        em.emit("inc", "rbx")
        em.emit("jmp", ".loop")
        em.raw_line(".yes:")
        em.emit("mov", "eax", "1")
        em.emit("jmp", ".done")
        em.raw_line(".no:")
        em.emit("xor", "eax", "eax")
        em.raw_line(".done:")
        em.emit("pop", "rbx")
        em.emit("pop", "r15")
        em.emit("pop", "r14")
        em.emit("pop", "r13")
        em.emit("pop", "r12")
        em.emit("ret")


def _rt_tuple_get_dyn(em: AsmEmitter) -> None:
    # rdi=pTuple, rsi=idx -> rax=element (O(1) with negative-index normalization & bounds check)
    _fn(em, "_rt_tuple_get_dyn")
    with em.indented():
        em.emit("mov", "r8", "[rdi]")
        em.emit("test", "rsi", "rsi")
        em.emit("jns", ".chk")
        em.emit("add", "rsi", "r8")
        em.raw_line(".chk:")
        em.emit("cmp", "rsi", "0")
        em.emit("jl", ".oob")
        em.emit("cmp", "rsi", "r8")
        em.emit("jge", ".oob")
        em.emit("mov", "rax", "[rdi + 8 + rsi * 8]")
        em.emit("ret")
        em.raw_line(".oob:")
        em.emit("mov", "rdi", "_rt_err_idx")
        em.emit("mov", "esi", "4")
        em.emit("call", "_rt_write_err_exit")


def _rt_dict_table_new(em: AsmEmitter) -> None:
    # rdi=cap -> rax=table* (mmap'd independently so sys_munmap frees it on grow/shrink/clear)
    _fn(em, "_rt_dict_table_new")
    with em.indented():
        em.emit("push", "rbx")
        em.emit("mov", "rbx", "rdi")
        em.emit("lea", "rsi", "[rbx + rbx * 2]")
        em.emit("shl", "rsi", "3")
        em.emit("add", "rsi", "16")
        em.emit("xor", "edi", "edi")
        em.emit("mov", "edx", "3")          # PROT_READ | PROT_WRITE
        em.emit("mov", "r10d", "022h")      # MAP_PRIVATE | MAP_ANONYMOUS
        em.emit("mov", "r8", "-1")
        em.emit("xor", "r9d", "r9d")
        em.emit("mov", "eax", "9")          # sys_mmap
        em.emit("syscall")
        em.emit("cmp", "rax", "-4095")
        em.emit("jb", ".ok")
        em.emit("mov", "rdi", "_rt_err_oom")
        em.emit("mov", "esi", "36")
        em.emit("call", "_rt_write_err_exit")
        em.raw_line(".ok:")
        em.emit("mov", "[rax]", "rbx")
        em.emit("mov", "qword [rax + 8]", "0")
        em.emit("pop", "rbx")
        em.emit("ret")


def _rt_dict_table_free(em: AsmEmitter) -> None:
    # rdi=table* (may be 0)
    _fn(em, "_rt_dict_table_free")
    with em.indented():
        em.emit("test", "rdi", "rdi")
        em.emit("jz", ".done")
        em.emit("mov", "rax", "[rdi]")
        em.emit("lea", "rsi", "[rax + rax * 2]")
        em.emit("shl", "rsi", "3")
        em.emit("add", "rsi", "16")
        em.emit("mov", "eax", "11")         # sys_munmap
        em.emit("syscall")
        em.raw_line(".done:")
        em.emit("ret")


def _rt_dict_new(em: AsmEmitter) -> None:
    _fn(em, "_rt_dict_new")
    with em.indented():
        em.emit("push", "r12")
        em.emit("push", "r13")
        em.emit("push", "r14")
        em.emit("mov", "r12", "rdi")
        em.emit("mov", "edi", "16")
        em.emit("call", "_rt_dict_table_new")
        em.emit("mov", "r13", "rax")
        em.emit("mov", "edi", "16")
        em.emit("call", "_rt_list_new")
        em.emit("mov", "r14", "rax")
        em.emit("mov", "edi", "24")
        em.emit("call", "_rt_alloc_dict")
        em.emit("mov", "[rax]", "r13")
        em.emit("mov", "[rax + 8]", "r14")
        em.emit("mov", "[rax + 16]", "r12")
        em.emit("pop", "r14")
        em.emit("pop", "r13")
        em.emit("pop", "r12")
        em.emit("ret")


def _rt_dict_table_set(em: AsmEmitter) -> None:
    # rdi=table, rsi=key, rdx=val, rcx=keyKind
    # Sentinel invariant: hash==0 empty, hash==-1 tombstone.
    _fn(em, "_rt_dict_table_set")
    with em.indented():
        em.emit("push", "rbp")
        em.emit("push", "rbx")
        em.emit("push", "r12")
        em.emit("push", "r13")
        em.emit("push", "r14")
        em.emit("push", "r15")
        em.emit("mov", "rbx", "rdi")
        em.emit("mov", "r12", "rsi")
        em.emit("mov", "r13", "rdx")
        em.emit("mov", "r15", "rcx")
        em.emit("mov", "rdi", "r12")
        em.emit("test", "r15", "r15")
        em.emit("jnz", ".ih")
        em.emit("call", "_rt_str_hash")
        em.emit("jmp", ".ah")
        em.raw_line(".ih:")
        em.emit("call", "_rt_int_hash")
        em.raw_line(".ah:")
        em.emit("mov", "r14", "rax")
        em.emit("mov", "r9", "[rbx]")
        em.emit("dec", "r9")
        em.emit("and", "rax", "r9")
        em.emit("mov", "r8", "rax")
        em.emit("xor", "ebp", "ebp")        # first tombstone slot ptr
        em.emit("xor", "r11d", "r11d")      # probe counter
        em.raw_line(".probe:")
        em.emit("cmp", "r11", "[rbx]")
        em.emit("jge", ".use_tomb_or_done")
        em.emit("lea", "rax", "[r8 + r8 * 2]")
        em.emit("shl", "rax", "3")
        em.emit("lea", "rcx", "[rbx + 16 + rax]")
        em.emit("mov", "rax", "[rcx]")
        em.emit("test", "rax", "rax")
        em.emit("jz", ".empty")
        em.emit("cmp", "rax", "-1")
        em.emit("jne", ".chk_eq")
        em.emit("test", "rbp", "rbp")
        em.emit("jnz", ".next")
        em.emit("mov", "rbp", "rcx")
        em.emit("jmp", ".next")
        em.raw_line(".chk_eq:")
        em.emit("cmp", "rax", "r14")
        em.emit("jne", ".next")
        em.emit("test", "r15", "r15")
        em.emit("jnz", ".icmp")
        em.emit("push", "rcx")
        em.emit("push", "r8")
        em.emit("push", "r9")
        em.emit("push", "r11")
        em.emit("mov", "rdi", "[rcx + 8]")
        em.emit("mov", "rsi", "r12")
        em.emit("call", "_rt_str_cmp")
        em.emit("pop", "r11")
        em.emit("pop", "r9")
        em.emit("pop", "r8")
        em.emit("pop", "rcx")
        em.emit("test", "eax", "eax")
        em.emit("jnz", ".upd")
        em.emit("jmp", ".next")
        em.raw_line(".icmp:")
        em.emit("cmp", "[rcx + 8]", "r12")
        em.emit("je", ".upd")
        em.raw_line(".next:")
        em.emit("inc", "r8")
        em.emit("and", "r8", "r9")
        em.emit("inc", "r11")
        em.emit("jmp", ".probe")
        em.raw_line(".use_tomb_or_done:")
        em.emit("test", "rbp", "rbp")
        em.emit("jz", ".done")
        em.emit("jmp", ".fill_tomb")
        em.raw_line(".empty:")
        em.emit("test", "rbp", "rbp")
        em.emit("jnz", ".fill_tomb")
        em.emit("mov", "[rcx]", "r14")
        em.emit("mov", "[rcx + 8]", "r12")
        em.emit("mov", "[rcx + 16]", "r13")
        em.emit("inc", "qword [rbx + 8]")
        em.emit("jmp", ".done")
        em.raw_line(".fill_tomb:")
        em.emit("mov", "[rbp]", "r14")
        em.emit("mov", "[rbp + 8]", "r12")
        em.emit("mov", "[rbp + 16]", "r13")
        em.emit("jmp", ".done")
        em.raw_line(".upd:")
        em.emit("mov", "[rcx + 16]", "r13")
        em.raw_line(".done:")
        em.emit("pop", "r15")
        em.emit("pop", "r14")
        em.emit("pop", "r13")
        em.emit("pop", "r12")
        em.emit("pop", "rbx")
        em.emit("pop", "rbp")
        em.emit("ret")


def _rt_dict_find_slot(em: AsmEmitter) -> None:
    # rdi=pDictBox, rsi=key -> rax=slot_ptr or 0
    _fn(em, "_rt_dict_find_slot")
    with em.indented():
        em.emit("push", "rbx")
        em.emit("push", "r12")
        em.emit("push", "r13")
        em.emit("push", "r14")
        em.emit("push", "r15")
        em.emit("mov", "rbx", "[rdi]")
        em.emit("mov", "r15", "[rdi + 16]")
        em.emit("mov", "r12", "rsi")
        em.emit("mov", "rdi", "r12")
        em.emit("test", "r15", "r15")
        em.emit("jnz", ".ih")
        em.emit("call", "_rt_str_hash")
        em.emit("jmp", ".ah")
        em.raw_line(".ih:")
        em.emit("call", "_rt_int_hash")
        em.raw_line(".ah:")
        em.emit("mov", "r14", "rax")
        em.emit("mov", "r9", "[rbx]")
        em.emit("dec", "r9")
        em.emit("and", "rax", "r9")
        em.emit("mov", "r8", "rax")
        em.emit("xor", "r13d", "r13d")
        em.raw_line(".probe:")
        em.emit("cmp", "r13", "[rbx]")
        em.emit("jge", ".miss")
        em.emit("lea", "rax", "[r8 + r8 * 2]")
        em.emit("shl", "rax", "3")
        em.emit("lea", "rcx", "[rbx + 16 + rax]")
        em.emit("mov", "rax", "[rcx]")
        em.emit("test", "rax", "rax")
        em.emit("jz", ".miss")
        em.emit("cmp", "rax", "r14")
        em.emit("jne", ".next")
        em.emit("test", "r15", "r15")
        em.emit("jnz", ".icmp")
        em.emit("push", "rcx")
        em.emit("push", "r8")
        em.emit("push", "r9")
        em.emit("mov", "rdi", "[rcx + 8]")
        em.emit("mov", "rsi", "r12")
        em.emit("call", "_rt_str_cmp")
        em.emit("pop", "r9")
        em.emit("pop", "r8")
        em.emit("pop", "rcx")
        em.emit("test", "eax", "eax")
        em.emit("jnz", ".hit")
        em.emit("jmp", ".next")
        em.raw_line(".icmp:")
        em.emit("cmp", "[rcx + 8]", "r12")
        em.emit("je", ".hit")
        em.raw_line(".next:")
        em.emit("inc", "r8")
        em.emit("and", "r8", "r9")
        em.emit("inc", "r13")
        em.emit("jmp", ".probe")
        em.raw_line(".hit:")
        em.emit("mov", "rax", "rcx")
        em.emit("jmp", ".done")
        em.raw_line(".miss:")
        em.emit("xor", "eax", "eax")
        em.raw_line(".done:")
        em.emit("pop", "r15")
        em.emit("pop", "r14")
        em.emit("pop", "r13")
        em.emit("pop", "r12")
        em.emit("pop", "rbx")
        em.emit("ret")


def _rt_dict_has(em: AsmEmitter) -> None:
    _fn(em, "_rt_dict_has")
    with em.indented():
        em.emit("call", "_rt_dict_find_slot")
        em.emit("test", "rax", "rax")
        em.emit("setnz", "al")
        em.emit("movzx", "eax", "al")
        em.emit("ret")


def _rt_dict_grow(em: AsmEmitter) -> None:
    _fn(em, "_rt_dict_grow")
    with em.indented():
        em.emit("push", "rbp")
        em.emit("push", "rbx")
        em.emit("push", "r12")
        em.emit("push", "r13")
        em.emit("push", "r14")
        em.emit("push", "r15")
        em.emit("mov", "r12", "rdi")
        em.emit("mov", "rbp", "[r12]")       # save old_table for _rt_dict_table_free
        em.emit("mov", "rdi", "[rbp]")       # old_cap
        em.emit("mov", "r14", "[r12 + 8]")   # pKeys
        em.emit("mov", "rdx", "[r14]")       # live_count
        em.emit("mov", "rax", "rdx")
        em.emit("shl", "rax", "2")
        em.emit("cmp", "rax", "rdi")
        em.emit("jae", ".double_cap")
        em.emit("cmp", "rdi", "16")
        em.emit("jbe", ".alloc_tbl")
        em.emit("mov", "rax", "rdx")
        em.emit("shl", "rax", "3")
        em.emit("cmp", "rax", "rdi")
        em.emit("jae", ".alloc_tbl")
        em.emit("shr", "rdi", "1")
        em.emit("jmp", ".alloc_tbl")
        em.raw_line(".double_cap:")
        em.emit("shl", "rdi", "1")
        em.raw_line(".alloc_tbl:")
        em.emit("call", "_rt_dict_table_new")
        em.emit("mov", "r13", "rax")
        em.emit("xor", "r15d", "r15d")
        em.raw_line(".loop:")
        em.emit("cmp", "r15", "[r14]")
        em.emit("jge", ".swap")
        em.emit("mov", "rdi", "r14")
        em.emit("mov", "rsi", "r15")
        em.emit("call", "_rt_list_get")
        em.emit("mov", "rbx", "rax")
        em.emit("mov", "rdi", "r12")
        em.emit("mov", "rsi", "rbx")
        em.emit("call", "_rt_dict_find_slot")
        em.emit("mov", "rdx", "[rax + 16]")
        em.emit("mov", "rdi", "r13")
        em.emit("mov", "rsi", "rbx")
        em.emit("mov", "rcx", "[r12 + 16]")
        em.emit("call", "_rt_dict_table_set")
        em.emit("inc", "r15")
        em.emit("jmp", ".loop")
        em.raw_line(".swap:")
        em.emit("mov", "[r12]", "r13")
        em.emit("mov", "rdi", "rbp")
        em.emit("call", "_rt_dict_table_free")
        em.emit("pop", "r15")
        em.emit("pop", "r14")
        em.emit("pop", "r13")
        em.emit("pop", "r12")
        em.emit("pop", "rbx")
        em.emit("pop", "rbp")
        em.emit("ret")


def _rt_dict_set(em: AsmEmitter) -> None:
    _fn(em, "_rt_dict_set")
    with em.indented():
        em.emit("push", "r12")
        em.emit("push", "r13")
        em.emit("push", "r14")
        em.emit("mov", "r12", "rdi")
        em.emit("mov", "r13", "rsi")
        em.emit("mov", "r14", "rdx")
        em.emit("call", "_rt_dict_find_slot")
        em.emit("test", "rax", "rax")
        em.emit("jz", ".new")
        em.emit("mov", "[rax + 16]", "r14")
        em.emit("jmp", ".done")
        em.raw_line(".new:")
        em.emit("mov", "rax", "[r12]")
        em.emit("mov", "rcx", "[rax + 8]")
        em.emit("shl", "rcx", "1")
        em.emit("cmp", "rcx", "[rax]")
        em.emit("jb", ".ins")
        em.emit("mov", "rdi", "r12")
        em.emit("call", "_rt_dict_grow")
        em.raw_line(".ins:")
        em.emit("mov", "rdi", "[r12]")
        em.emit("mov", "rsi", "r13")
        em.emit("mov", "rdx", "r14")
        em.emit("mov", "rcx", "[r12 + 16]")
        em.emit("call", "_rt_dict_table_set")
        em.emit("mov", "rdi", "[r12 + 8]")
        em.emit("mov", "rsi", "r13")
        em.emit("call", "_rt_list_append")
        em.raw_line(".done:")
        em.emit("pop", "r14")
        em.emit("pop", "r13")
        em.emit("pop", "r12")
        em.emit("ret")


def _rt_dict_get(em: AsmEmitter) -> None:
    _fn(em, "_rt_dict_get")
    with em.indented():
        em.emit("call", "_rt_dict_find_slot")
        em.emit("test", "rax", "rax")
        em.emit("jz", ".miss")
        em.emit("mov", "rax", "[rax + 16]")
        em.emit("ret")
        em.raw_line(".miss:")
        em.emit("mov", "rdi", "_rt_err_key")
        em.emit("mov", "rsi", "5")
        em.emit("call", "_rt_write_err_exit")


def _rt_dict_get_default(em: AsmEmitter) -> None:
    _fn(em, "_rt_dict_get_default")
    with em.indented():
        em.emit("push", "r12")
        em.emit("mov", "r12", "rdx")
        em.emit("call", "_rt_dict_find_slot")
        em.emit("test", "rax", "rax")
        em.emit("jz", ".def")
        em.emit("mov", "rax", "[rax + 16]")
        em.emit("pop", "r12")
        em.emit("ret")
        em.raw_line(".def:")
        em.emit("mov", "rax", "r12")
        em.emit("pop", "r12")
        em.emit("ret")


def _rt_dict_key_at(em: AsmEmitter) -> None:
    _fn(em, "_rt_dict_key_at")
    with em.indented():
        em.emit("mov", "rdi", "[rdi + 8]")
        em.emit("jmp", "_rt_list_get")


def _rt_print_int(em: AsmEmitter) -> None:
    _fn(em, "_rt_print_int")
    with em.indented():
        em.emit("sub", "rsp", "40")
        em.emit("lea", "rsi", "[rsp + 32]")
        em.emit("xor", "r8d", "r8d")
        em.emit("mov", "rax", "rdi")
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
        em.emit("mov", "rdi", "rsi")
        em.emit("lea", "rax", "[rsp + 32]")
        em.emit("sub", "rax", "rsi")
        em.emit("mov", "rsi", "rax")
        em.emit("call", "_rt_write_bytes")
        em.emit("add", "rsp", "40")
        em.emit("ret")


def _rt_print_bool(em: AsmEmitter) -> None:
    _fn(em, "_rt_print_bool")
    with em.indented():
        em.emit("call", "_rt_bool_to_str")
        em.emit("mov", "rdi", "rax")
        em.emit("jmp", "_rt_print_cstr")


def _rt_print_float(em: AsmEmitter) -> None:
    _fn(em, "_rt_print_float")
    with em.indented():
        em.emit("movq", "xmm0", "rdi")
        em.emit("call", "_rt_float_to_str")
        em.emit("mov", "rdi", "rax")
        em.emit("jmp", "_rt_print_cstr")


def _rt_print_value(em: AsmEmitter) -> None:
    _fn(em, "_rt_print_value")
    with em.indented():
        em.emit("push", "rbx")
        em.emit("push", "r12")
        em.emit("push", "r13")
        em.emit("push", "r14")
        em.emit("push", "r15")
        em.emit("mov", "r12", "rdi")
        em.emit("mov", "r13", "rsi")
        em.emit("mov", "r14", "rdx")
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
        em.emit("mov", "rdi", "r12")
        em.emit("call", "_rt_print_int")
        em.emit("jmp", ".done")
        em.raw_line(".p_flt:")
        em.emit("mov", "rdi", "r12")
        em.emit("call", "_rt_print_float")
        em.emit("jmp", ".done")
        em.raw_line(".p_bool:")
        em.emit("mov", "rdi", "r12")
        em.emit("call", "_rt_print_bool")
        em.emit("jmp", ".done")
        em.raw_line(".p_str:")
        em.emit("test", "r14", "r14")
        em.emit("jz", ".raw_str")
        em.emit("mov", "rdi", "_rt_str_squote")
        em.emit("call", "_rt_print_cstr")
        em.emit("mov", "rdi", "r12")
        em.emit("call", "_rt_print_cstr")
        em.emit("mov", "rdi", "_rt_str_squote")
        em.emit("call", "_rt_print_cstr")
        em.emit("jmp", ".done")
        em.raw_line(".raw_str:")
        em.emit("mov", "rdi", "r12")
        em.emit("call", "_rt_print_cstr")
        em.emit("jmp", ".done")
        em.raw_line(".p_list:")
        em.emit("mov", "rdi", "_rt_str_lbrack")
        em.emit("call", "_rt_print_cstr")
        em.emit("xor", "r15d", "r15d")
        em.emit("mov", "rbx", "[r12]")
        em.raw_line(".lloop:")
        em.emit("cmp", "r15", "rbx")
        em.emit("jge", ".lend")
        em.emit("test", "r15", "r15")
        em.emit("jz", ".lnc")
        em.emit("mov", "rdi", "_rt_str_comma")
        em.emit("call", "_rt_print_cstr")
        em.raw_line(".lnc:")
        em.emit("mov", "rdi", "r12")
        em.emit("mov", "rsi", "r15")
        em.emit("call", "_rt_list_get")
        em.emit("mov", "rdi", "rax")
        em.emit("mov", "rsi", "[r13 + 8]")
        em.emit("mov", "edx", "1")
        em.emit("call", "_rt_print_value")
        em.emit("inc", "r15")
        em.emit("jmp", ".lloop")
        em.raw_line(".lend:")
        em.emit("mov", "rdi", "_rt_str_rbrack")
        em.emit("call", "_rt_print_cstr")
        em.emit("jmp", ".done")
        em.raw_line(".p_dict:")
        em.emit("mov", "rdi", "_rt_str_lbrace")
        em.emit("call", "_rt_print_cstr")
        em.emit("xor", "r15d", "r15d")
        em.emit("mov", "rax", "[r12 + 8]")
        em.emit("mov", "rbx", "[rax]")
        em.raw_line(".dloop:")
        em.emit("cmp", "r15", "rbx")
        em.emit("jge", ".dend")
        em.emit("test", "r15", "r15")
        em.emit("jz", ".dnc")
        em.emit("mov", "rdi", "_rt_str_comma")
        em.emit("call", "_rt_print_cstr")
        em.raw_line(".dnc:")
        em.emit("mov", "rdi", "r12")
        em.emit("mov", "rsi", "r15")
        em.emit("call", "_rt_dict_key_at")
        em.emit("mov", "r14", "rax")
        em.emit("mov", "rsi", "[r13 + 8]")
        em.emit("cmp", "qword [rsi]", "8")
        em.emit("je", ".d_boxed")
        em.emit("mov", "rdi", "r14")
        em.emit("mov", "edx", "1")
        em.emit("call", "_rt_print_value")
        em.emit("mov", "rdi", "_rt_str_colon")
        em.emit("call", "_rt_print_cstr")
        em.emit("mov", "rdi", "r12")
        em.emit("mov", "rsi", "r14")
        em.emit("call", "_rt_dict_get")
        em.emit("mov", "rdi", "rax")
        em.emit("mov", "rsi", "[r13 + 16]")
        em.emit("mov", "edx", "1")
        em.emit("call", "_rt_print_value")
        em.emit("jmp", ".d_next")
        em.raw_line(".d_boxed:")
        em.emit("mov", "rdi", "r12")
        em.emit("mov", "rsi", "r14")
        em.emit("call", "_rt_dict_get")
        em.emit("mov", "r14", "rax")
        em.emit("mov", "rdi", "[r14 + 8]")
        em.emit("mov", "rsi", "[r13 + 8]")
        em.emit("mov", "edx", "1")
        em.emit("call", "_rt_print_value")
        em.emit("mov", "rdi", "_rt_str_colon")
        em.emit("call", "_rt_print_cstr")
        em.emit("mov", "rdi", "[r14 + 16]")
        em.emit("mov", "rsi", "[r13 + 16]")
        em.emit("mov", "edx", "1")
        em.emit("call", "_rt_print_value")
        em.raw_line(".d_next:")
        em.emit("inc", "r15")
        em.emit("jmp", ".dloop")
        em.raw_line(".dend:")
        em.emit("mov", "rdi", "_rt_str_rbrace")
        em.emit("call", "_rt_print_cstr")
        em.emit("jmp", ".done")
        em.raw_line(".p_tuple:")
        em.emit("mov", "rdi", "_rt_str_lparen")
        em.emit("call", "_rt_print_cstr")
        em.emit("xor", "r15d", "r15d")
        em.emit("mov", "rbx", "[r13 + 8]")
        em.raw_line(".tloop:")
        em.emit("cmp", "r15", "rbx")
        em.emit("jge", ".tend")
        em.emit("test", "r15", "r15")
        em.emit("jz", ".tnc")
        em.emit("mov", "rdi", "_rt_str_comma")
        em.emit("call", "_rt_print_cstr")
        em.raw_line(".tnc:")
        em.emit("mov", "rdi", "[r12 + 8 + r15 * 8]")
        em.emit("mov", "rsi", "[r13 + 16 + r15 * 8]")
        em.emit("mov", "edx", "1")
        em.emit("call", "_rt_print_value")
        em.emit("inc", "r15")
        em.emit("jmp", ".tloop")
        em.raw_line(".tend:")
        em.emit("cmp", "rbx", "1")
        em.emit("jne", ".tclose")
        em.emit("mov", "rdi", "_rt_str_comma_bare")
        em.emit("call", "_rt_print_cstr")
        em.raw_line(".tclose:")
        em.emit("mov", "rdi", "_rt_str_rparen")
        em.emit("call", "_rt_print_cstr")
        em.emit("jmp", ".done")
        em.raw_line(".p_set:")
        em.emit("mov", "rax", "[r12 + 8]")
        em.emit("mov", "rbx", "[rax]")
        em.emit("test", "rbx", "rbx")
        em.emit("jnz", ".snonempty")
        em.emit("mov", "rdi", "_rt_str_empty_set")
        em.emit("call", "_rt_print_cstr")
        em.emit("jmp", ".done")
        em.raw_line(".snonempty:")
        em.emit("mov", "rdi", "_rt_str_lbrace")
        em.emit("call", "_rt_print_cstr")
        em.emit("xor", "r15d", "r15d")
        em.raw_line(".sloop:")
        em.emit("cmp", "r15", "rbx")
        em.emit("jge", ".send")
        em.emit("test", "r15", "r15")
        em.emit("jz", ".snc")
        em.emit("mov", "rdi", "_rt_str_comma")
        em.emit("call", "_rt_print_cstr")
        em.raw_line(".snc:")
        em.emit("mov", "rdi", "r12")
        em.emit("mov", "rsi", "r15")
        em.emit("call", "_rt_dict_key_at")
        em.emit("mov", "rsi", "[r13 + 8]")
        em.emit("cmp", "qword [rsi]", "6")
        em.emit("je", ".s_load_val")
        em.emit("cmp", "qword [rsi]", "8")
        em.emit("jne", ".s_use_key")
        em.raw_line(".s_load_val:")
        em.emit("mov", "rdi", "r12")
        em.emit("mov", "rsi", "rax")
        em.emit("call", "_rt_dict_get")
        em.emit("mov", "rsi", "[r13 + 8]")
        em.raw_line(".s_use_key:")
        em.emit("mov", "rdi", "rax")
        em.emit("mov", "edx", "1")
        em.emit("call", "_rt_print_value")
        em.emit("inc", "r15")
        em.emit("jmp", ".sloop")
        em.raw_line(".send:")
        em.emit("mov", "rdi", "_rt_str_rbrace")
        em.emit("call", "_rt_print_cstr")
        em.emit("jmp", ".done")
        em.raw_line(".p_bytes:")
        em.emit("mov", "rdi", "r12")
        em.emit("call", "_rt_print_bytes")
        em.raw_line(".done:")
        em.emit("pop", "r15")
        em.emit("pop", "r14")
        em.emit("pop", "r13")
        em.emit("pop", "r12")
        em.emit("pop", "rbx")
        em.emit("ret")


LINUX64_DATA_REGISTRY: dict[str, Callable[[AsmEmitter], None]] = {
    "_rt_brk_cur": lambda e: e.data("_rt_brk_cur", "dq", "0"),
    "_rt_brk_end": lambda e: e.data("_rt_brk_end", "dq", "0"),
    "_rt_exc_handler": lambda e: e.data("_rt_exc_handler", "dq", "0"),
    "_rt_rng_state": lambda e: e.data("_rt_rng_state", "dq", "0"),
    "_rt_str_os_posix": lambda e: e.data("_rt_str_os_posix", "db", "'posix', 0"),
    "_rt_str_http_unimpl": lambda e: e.data(
        "_rt_str_http_unimpl", "db", "'-1', 10, 'http client unavailable on linux64', 0"
    ),
    "_rt_rng_inited": lambda e: e.data("_rt_rng_inited", "dq", "0"),
    "_rt_str_true": lambda e: e.data_bytes("_rt_str_true", b"True"),
    "_rt_str_false": lambda e: e.data_bytes("_rt_str_false", b"False"),
    "_rt_str_empty": lambda e: e.data_bytes("_rt_str_empty", b""),
    "_rt_str_nan": lambda e: e.data_bytes("_rt_str_nan", b"nan"),
    "_rt_str_inf": lambda e: e.data_bytes("_rt_str_inf", b"inf"),
    "_rt_str_ninf": lambda e: e.data_bytes("_rt_str_ninf", b"-inf"),
    "_rt_str_neg_zero": lambda e: e.data_bytes("_rt_str_neg_zero", b"-0.0"),
    "_rt_str_zero_flt": lambda e: e.data_bytes("_rt_str_zero_flt", b"0.0"),
    "_rt_str_lbrack": lambda e: e.data_bytes("_rt_str_lbrack", b"["),
    "_rt_str_rbrack": lambda e: e.data_bytes("_rt_str_rbrack", b"]"),
    "_rt_str_lbrace": lambda e: e.data_bytes("_rt_str_lbrace", b"{"),
    "_rt_str_rbrace": lambda e: e.data_bytes("_rt_str_rbrace", b"}"),
    "_rt_str_lparen": lambda e: e.data_bytes("_rt_str_lparen", b"("),
    "_rt_str_rparen": lambda e: e.data_bytes("_rt_str_rparen", b")"),
    "_rt_str_comma": lambda e: e.data_bytes("_rt_str_comma", b", "),
    "_rt_str_comma_bare": lambda e: e.data_bytes("_rt_str_comma_bare", b","),
    "_rt_str_empty_set": lambda e: e.data_bytes("_rt_str_empty_set", b"set()"),
    "_rt_hex_digits": lambda e: e.data_bytes("_rt_hex_digits", b"0123456789abcdef"),
    "_rt_hex_digits_up": lambda e: e.data_bytes("_rt_hex_digits_up", b"0123456789ABCDEF"),
    "_rt_err_byte_range": lambda e: e.data_bytes(
        "_rt_err_byte_range", b"ValueError: bytes must be in range(0, 256)\n"
    ),
    "_rt_err_encoding": lambda e: e.data_bytes(
        "_rt_err_encoding", b"ValueError: invalid encoding or non-ASCII byte\n"
    ),
    "_rt_cp1251_tbl": emit_cp1251_tbl,
    "_rt_cp866_tbl": emit_cp866_tbl,
    "_rt_codec_alias_tbl": emit_codec_alias_tbl,
    "_rt_err_codec_lookup": lambda e: e.data_bytes("_rt_err_codec_lookup", ERR_CODEC_LOOKUP_MSG),
    "_rt_err_codec_errors": lambda e: e.data_bytes("_rt_err_codec_errors", ERR_CODEC_ERRORS_MSG),
    "_rt_err_decode": lambda e: e.data_bytes("_rt_err_decode", ERR_DECODE_MSG),
    "_rt_err_encode": lambda e: e.data_bytes("_rt_err_encode", ERR_ENCODE_MSG),
    "_rt_err_neg_bytes": lambda e: e.data_bytes(
        "_rt_err_neg_bytes", b"ValueError: negative count\n"
    ),
    "_rt_err_none": lambda e: e.data_bytes(
        "_rt_err_none", b"ValueError: unexpected None value\n"
    ),
    "_rt_str_colon": lambda e: e.data_bytes("_rt_str_colon", b": "),
    "_rt_str_squote": lambda e: e.data_bytes("_rt_str_squote", b"'"),
    "_rt_err_ovf": lambda e: e.data_bytes("_rt_err_ovf", b"OverflowError: integer overflow\n"),
    "_rt_err_neg_shift": lambda e: e.data_bytes(
        "_rt_err_neg_shift", b"ValueError: negative shift count\n"
    ),
    "_rt_err_div0": lambda e: e.data_bytes(
        "_rt_err_div0", b"ZeroDivisionError: division or modulo by zero\n"
    ),
    "_rt_err_idx": lambda e: e.data_bytes("_rt_err_idx", b"IndexError: index out of range\n"),
    "_rt_err_key": lambda e: e.data_bytes("_rt_err_key", b"KeyError: key not found\n"),
    "_rt_err_pop": lambda e: e.data_bytes("_rt_err_pop", b"IndexError: pop from empty list\n"),
    "_rt_err_int": lambda e: e.data_bytes(
        "_rt_err_int", b"ValueError: invalid literal for int()\n"
    ),
    "_rt_err_nul_path": lambda e: e.data_bytes(
        "_rt_err_nul_path", b"ValueError: embedded null character\n"
    ),
    "_rt_err_mode": lambda e: e.data_bytes("_rt_err_mode", b"ValueError: invalid file mode\n"),
    "_rt_err_closed": lambda e: e.data_bytes(
        "_rt_err_closed", b"ValueError: I/O operation on closed file\n"
    ),
    "_rt_err_oom": lambda e: e.data_bytes("_rt_err_oom", b"MemoryError: out of memory\n"),
    "_rt_err_os": lambda e: e.data_bytes("_rt_err_os", b"OSError: file I/O failed\n"),
    "_rt_err_np_shape": lambda e: e.data_bytes(
        "_rt_err_np_shape", b"ValueError: ndarray shape mismatch\n"
    ),
    "_rt_err_np_empty": lambda e: e.data_bytes("_rt_err_np_empty", b"ValueError: empty ndarray\n"),
    "_rt_err_fnf": lambda e: e.data_bytes("_rt_err_fnf", b"FileNotFoundError: file not found\n"),
    "_rt_ryu_pow5_inv": emit_ryu_pow5_inv,
    "_rt_ryu_pow5_fwd": emit_ryu_pow5_fwd,
    "_rt_flt_zero": lambda e: e.data("_rt_flt_zero", "dq", "00000000000000000h"),
    "_rt_str_none": lambda e: e.data_bytes("_rt_str_none", b"None"),
    "_rt_str_bytes_repr": lambda e: e.data_bytes("_rt_str_bytes_repr", b"<bytes>"),
    "_rt_str_obj_repr": lambda e: e.data_bytes("_rt_str_obj_repr", b"<object>"),
    "_rt_str_list_repr": lambda e: e.data_bytes("_rt_str_list_repr", b"<list>"),
    "_rt_str_dict_repr": lambda e: e.data_bytes("_rt_str_dict_repr", b"<dict>"),
    "_rt_str_tuple_repr": lambda e: e.data_bytes("_rt_str_tuple_repr", b"<tuple>"),
    "_rt_err_type": lambda e: e.data_bytes("_rt_err_type", ERR_TYPE_MSG),
    **make_gc_data_emitters(target="linux64"),
    **make_exc_data_emitters(),
}

LINUX64_RUNTIME_REGISTRY: dict[str, LinuxUnit] = {
    "_rt_vm_alloc": LinuxUnit((), (), _rt_gc_vm_helpers),
    "_rt_vm_free": LinuxUnit(("_rt_vm_alloc",), (), lambda e: None),
    "_rt_raw_alloc": LinuxUnit(
        ("_rt_vm_alloc",), ("_rt_brk_cur", "_rt_brk_end", "_rt_l64_freelist"), _rt_gc_raw_alloc_free
    ),
    "_rt_raw_free": LinuxUnit(("_rt_raw_alloc",), (), lambda e: None),
    "_rt_gc_ht_lookup": LinuxUnit(("_rt_vm_alloc", "_rt_vm_free"), GC_CORE_DATA_DEPS, _rt_gc_ht),
    "_rt_gc_ht_rehash": LinuxUnit(("_rt_gc_ht_lookup",), (), lambda e: None),
    "_rt_gc_ht_insert": LinuxUnit(("_rt_gc_ht_lookup",), (), lambda e: None),
    "_rt_gc_mark_word": LinuxUnit(
        ("_rt_gc_ht_lookup", "_rt_vm_alloc", "_rt_vm_free", "_rt_raw_free"),
        GC_CORE_DATA_DEPS,
        _rt_gc_mark_collect,
    ),
    "_rt_gc_collect": LinuxUnit(("_rt_gc_mark_word",), (), lambda e: None),
    "_rt_alloc_core": LinuxUnit(
        (
            "_rt_raw_alloc",
            "_rt_raw_free",
            "_rt_gc_collect",
            "_rt_gc_ht_insert",
            "_rt_gc_ht_lookup",
            "_rt_write_err_exit",
        ),
        (*GC_CORE_DATA_DEPS, "_rt_err_oom"),
        _rt_gc_allocators,
    ),
    "_rt_alloc": LinuxUnit(("_rt_alloc_core",), (), lambda e: None),
    "_rt_alloc_atomic": LinuxUnit(("_rt_alloc_core",), (), lambda e: None),
    "_rt_alloc_dict": LinuxUnit(("_rt_alloc_core",), (), lambda e: None),
    "_rt_str_alloc": LinuxUnit(("_rt_alloc_core",), (), lambda e: None),
    "_rt_free": LinuxUnit(("_rt_alloc_core",), (), lambda e: None),
    "_rt_realloc": LinuxUnit(("_rt_alloc_core",), (), lambda e: None),
    "_rt_gc_enable": LinuxUnit(("_rt_alloc_core",), (), lambda e: None),
    "_rt_gc_disable": LinuxUnit(("_rt_alloc_core",), (), lambda e: None),
    "_rt_gc_isenabled": LinuxUnit(("_rt_alloc_core",), (), lambda e: None),
    "_rt_strlen": LinuxUnit((), (), _rt_strlen),
    "_rt_str_hash": LinuxUnit(("_rt_strlen",), (), _rt_str_hash),
    "_rt_int_hash": LinuxUnit((), (), _rt_int_hash),
    "_rt_str_cmp": LinuxUnit(("_rt_strlen",), (), _rt_str_cmp),
    "_rt_str_cmp_order": LinuxUnit(("_rt_strlen",), (), _rt_str_cmp_order),
    "_rt_write_bytes": LinuxUnit((), (), _rt_write_bytes),
    "_rt_write_err_exit": LinuxUnit(("_rt_strlen",), ("_rt_exc_handler",), _rt_write_err_exit),
    "_rt_print_cstr": LinuxUnit(("_rt_strlen", "_rt_write_bytes"), (), _rt_print_cstr),
    "_rt_int_pow": LinuxUnit(("_rt_write_err_exit",), ("_rt_err_ovf",), _rt_int_pow),
    "_rt_int_to_str": LinuxUnit(("_rt_str_alloc",), (), _rt_int_to_str),
    "_rt_str_to_int": LinuxUnit(
        ("_rt_strlen", "_rt_write_err_exit"), ("_rt_err_int", "_rt_err_ovf"), _rt_str_to_int
    ),
    "_rt_bool_to_str": LinuxUnit((), ("_rt_str_true", "_rt_str_false"), _rt_bool_to_str),
    "_rt_float_to_str": LinuxUnit(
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
        _rt_float_to_str,
    ),
    "_rt_str_concat": LinuxUnit(("_rt_strlen", "_rt_str_alloc"), (), _rt_str_concat),
    "_rt_str_mul": LinuxUnit(("_rt_strlen", "_rt_str_alloc"), ("_rt_str_empty",), _rt_str_mul),
    "_rt_str_len_cp": LinuxUnit(("_rt_strlen",), (), _rt_str_len_cp),
    "_rt_str_index": LinuxUnit(
        ("_rt_strlen", "_rt_str_len_cp", "_rt_str_alloc", "_rt_write_err_exit"),
        ("_rt_err_idx",),
        _rt_str_index,
    ),
    "_rt_str_lower": LinuxUnit(("_rt_strlen", "_rt_str_alloc"), (), _rt_str_lower),
    "_rt_str_upper": LinuxUnit(("_rt_strlen", "_rt_str_alloc"), (), _rt_str_upper),
    "_rt_str_strip": LinuxUnit(("_rt_strlen", "_rt_str_alloc"), (), _rt_str_strip),
    "_rt_str_startswith": LinuxUnit(("_rt_strlen",), (), _rt_str_startswith),
    "_rt_str_endswith": LinuxUnit(("_rt_strlen",), (), _rt_str_endswith),
    "_rt_str_contains": LinuxUnit(("_rt_str_find",), (), _rt_str_contains),
    "_rt_list_new": LinuxUnit(("_rt_alloc",), (), _rt_list_new),
    "_rt_list_append": LinuxUnit(("_rt_realloc",), (), _rt_list_append),
    "_rt_list_get": LinuxUnit(("_rt_write_err_exit",), ("_rt_err_idx",), _rt_list_get),
    "_rt_list_set": LinuxUnit(("_rt_write_err_exit",), ("_rt_err_idx",), _rt_list_set),
    "_rt_list_pop": LinuxUnit(
        ("_rt_write_err_exit",), ("_rt_err_idx", "_rt_err_pop"), _rt_list_pop
    ),
    "_rt_list_contains": LinuxUnit(("_rt_str_cmp",), (), _rt_list_contains),
    "_rt_tuple_get_dyn": LinuxUnit(("_rt_write_err_exit",), ("_rt_err_idx",), _rt_tuple_get_dyn),
    "_rt_dict_table_new": LinuxUnit(("_rt_write_err_exit",), ("_rt_err_oom",), _rt_dict_table_new),
    "_rt_dict_table_free": LinuxUnit((), (), _rt_dict_table_free),
    "_rt_dict_new": LinuxUnit(
        ("_rt_dict_table_new", "_rt_list_new", "_rt_alloc_dict"), (), _rt_dict_new
    ),
    "_rt_dict_table_set": LinuxUnit(
        ("_rt_str_hash", "_rt_int_hash", "_rt_str_cmp"), (), _rt_dict_table_set
    ),
    "_rt_dict_find_slot": LinuxUnit(
        ("_rt_str_hash", "_rt_int_hash", "_rt_str_cmp"), (), _rt_dict_find_slot
    ),
    "_rt_dict_has": LinuxUnit(("_rt_dict_find_slot",), (), _rt_dict_has),
    "_rt_dict_grow": LinuxUnit(
        (
            "_rt_dict_table_new",
            "_rt_dict_table_free",
            "_rt_list_get",
            "_rt_dict_find_slot",
            "_rt_dict_table_set",
        ),
        (),
        _rt_dict_grow,
    ),
    "_rt_dict_set": LinuxUnit(
        ("_rt_dict_find_slot", "_rt_dict_grow", "_rt_dict_table_set", "_rt_list_append"),
        (),
        _rt_dict_set,
    ),
    "_rt_dict_get": LinuxUnit(
        ("_rt_dict_find_slot", "_rt_write_err_exit"), ("_rt_err_key",), _rt_dict_get
    ),
    "_rt_dict_get_default": LinuxUnit(("_rt_dict_find_slot",), (), _rt_dict_get_default),
    "_rt_dict_key_at": LinuxUnit(("_rt_list_get",), (), _rt_dict_key_at),
    "_rt_print_int": LinuxUnit(("_rt_write_bytes",), (), _rt_print_int),
    "_rt_print_bool": LinuxUnit(("_rt_bool_to_str", "_rt_print_cstr"), (), _rt_print_bool),
    "_rt_print_float": LinuxUnit(("_rt_float_to_str", "_rt_print_cstr"), (), _rt_print_float),
    "_rt_print_value": LinuxUnit(
        (
            "_rt_print_int",
            "_rt_print_float",
            "_rt_print_bool",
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
        _rt_print_value,
    ),
    "_rt_str_slice": LinuxUnit(
        (
            "_rt_strlen",
            "_rt_str_len_cp",
            "_rt_str_alloc",
            "_rt_alloc",
            "_rt_free",
            "_rt_write_err_exit",
        ),
        ("_rt_err_div0",),
        rt_str_slice_sysv,
    ),
    "_rt_list_slice": LinuxUnit(
        ("_rt_list_new", "_rt_list_append", "_rt_write_err_exit"),
        ("_rt_err_div0",),
        rt_list_slice_sysv,
    ),
    "_rt_str_find": LinuxUnit(("_rt_strlen",), (), rt_str_find_sysv),
    "_rt_str_replace": LinuxUnit(
        ("_rt_strlen", "_rt_str_alloc"), (), rt_str_replace_sysv
    ),
    "_rt_str_split": LinuxUnit(
        (
            "_rt_strlen",
            "_rt_str_alloc",
            "_rt_list_new",
            "_rt_list_append",
            "_rt_write_err_exit",
        ),
        ("_rt_err_int",),
        rt_str_split_sysv,
    ),
    "_rt_str_join": LinuxUnit(
        ("_rt_strlen", "_rt_list_get", "_rt_str_alloc"), ("_rt_str_empty",), rt_str_join_sysv
    ),
    "_rt_list_reverse": LinuxUnit((), (), rt_list_reverse_sysv),
    "_rt_list_copy": LinuxUnit(("_rt_list_new",), (), rt_list_copy_sysv),
    "_rt_list_extend": LinuxUnit(("_rt_list_get", "_rt_list_append"), (), rt_list_extend_sysv),
    "_rt_dict_keys": LinuxUnit(("_rt_list_copy",), (), rt_dict_keys_sysv),
    "_rt_dict_values": LinuxUnit(
        ("_rt_list_new", "_rt_list_append", "_rt_dict_key_at", "_rt_dict_get"),
        (),
        rt_dict_values_sysv,
    ),
    "_rt_dict_remove": LinuxUnit(
        ("_rt_dict_find_slot", "_rt_write_err_exit", "_rt_str_cmp", "_rt_dict_grow"),
        ("_rt_err_key",),
        rt_dict_remove_sysv,
    ),
    "_rt_exc_msg_str": LinuxUnit(
        ("_rt_strlen", "_rt_str_alloc"), ("_rt_str_empty",), rt_exc_msg_str_sysv
    ),
    "_rt_exc_new": LinuxUnit(
        ("_rt_alloc", "_rt_list_new"),
        ("_rt_str_empty",),
        lambda e: emit_rt_exc_new(e, target="linux64"),
    ),
    "_rt_exc_from_raw": LinuxUnit(
        ("_rt_exc_msg_str", "_rt_list_new", "_rt_list_append", "_rt_strlen", "_rt_exc_new"),
        ("_rt_str_empty",),
        lambda e: emit_rt_exc_from_raw(e, target="linux64"),
    ),
    "_rt_raise_exc_obj": LinuxUnit(
        ("_rt_write_err_exit",),
        ("_rt_exc_handler",),
        lambda e: emit_rt_raise_exc_obj(e, target="linux64"),
    ),
    "_rt_raise_os_err": LinuxUnit(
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
        lambda e: emit_rt_raise_os_err(e, target="linux64"),
    ),
    "_rt_dict_clear": LinuxUnit(
        ("_rt_dict_table_new", "_rt_dict_table_free"), (), rt_dict_clear_sysv
    ),
    "_rt_dict_pop": LinuxUnit(
        ("_rt_dict_find_slot", "_rt_dict_remove", "_rt_write_err_exit"),
        ("_rt_err_key",),
        rt_dict_pop_sysv,
    ),
    "_rt_dict_items": LinuxUnit(
        ("_rt_list_new", "_rt_list_append", "_rt_dict_key_at", "_rt_dict_get", "_rt_alloc"),
        (),
        rt_dict_items_sysv,
    ),
    "_rt_list_sort": LinuxUnit(("_rt_str_cmp_order",), (), rt_list_sort_sysv),
    "_rt_str_has_nul": LinuxUnit(("_rt_strlen",), (), rt_str_has_nul_sysv),
    "_rt_check_path_no_nul": LinuxUnit(
        ("_rt_str_has_nul", "_rt_write_err_exit"),
        ("_rt_err_nul_path",),
        rt_check_path_no_nul_sysv,
    ),
    "_rt_file_open": LinuxUnit(
        ("_rt_alloc", "_rt_check_path_no_nul", "_rt_write_err_exit", "_rt_raise_os_err"),
        (
            "_rt_err_mode",
            "_rt_err_os",
            "_rt_err_fnf",
            "_rt_str_enoent",
            "_rt_str_eacces",
            "_rt_str_eexist",
            "_rt_str_eisdir",
            "_rt_str_enotdir",
            "_rt_str_eio",
        ),
        rt_file_open_sysv,
    ),
    "_rt_file_read": LinuxUnit(
        ("_rt_str_alloc", "_rt_write_err_exit"),
        ("_rt_str_empty", "_rt_err_closed", "_rt_err_os"),
        rt_file_read_sysv,
    ),
    "_rt_file_readlines": LinuxUnit(
        ("_rt_file_read", "_rt_strlen", "_rt_list_new", "_rt_str_alloc", "_rt_list_append"),
        (),
        rt_file_readlines_sysv,
    ),
    "_rt_file_write": LinuxUnit(
        ("_rt_strlen", "_rt_write_err_exit"),
        ("_rt_err_closed", "_rt_err_os"),
        rt_file_write_sysv,
    ),
    "_rt_file_close": LinuxUnit((), (), rt_file_close_sysv),
    "_rt_bytes_get": LinuxUnit(("_rt_write_err_exit",), ("_rt_err_idx",), rt_bytes_get_sysv),
    "_rt_bytes_concat": LinuxUnit(("_rt_alloc_atomic",), (), rt_bytes_concat_sysv),
    "_rt_bytes_cmp": LinuxUnit((), (), rt_bytes_cmp_sysv),
    "_rt_bytes_slice": LinuxUnit(
        ("_rt_alloc_atomic", "_rt_write_err_exit"), ("_rt_err_div0",), rt_bytes_slice_sysv
    ),
    "_rt_print_bytes": LinuxUnit(
        ("_rt_alloc_atomic", "_rt_write_bytes"), ("_rt_hex_digits",), rt_print_bytes_sysv
    ),
    "_rt_file_read_bytes": LinuxUnit(
        ("_rt_alloc_atomic", "_rt_write_err_exit"),
        ("_rt_err_closed", "_rt_err_os"),
        rt_file_read_bytes_sysv,
    ),
    "_rt_file_read_bytes_n": LinuxUnit(
        ("_rt_alloc_atomic", "_rt_write_err_exit", "_rt_file_read_bytes"),
        ("_rt_err_closed", "_rt_err_os"),
        rt_file_read_bytes_n_sysv,
    ),
    "_rt_file_write_bytes": LinuxUnit(
        ("_rt_write_err_exit",), ("_rt_err_closed", "_rt_err_os"), rt_file_write_bytes_sysv
    ),
    "_rt_file_seek": LinuxUnit(
        ("_rt_write_err_exit",), ("_rt_err_closed", "_rt_err_os"), rt_file_seek_sysv
    ),
    "_rt_math_sqrt": LinuxUnit((), (), emit_math_sqrt),
    "_rt_math_fabs": LinuxUnit((), (), emit_math_fabs),
    "_rt_math_floor": LinuxUnit((), (), emit_math_floor),
    "_rt_math_ceil": LinuxUnit((), (), emit_math_ceil),
    "_rt_math_trunc": LinuxUnit((), (), emit_math_trunc),
    "_rt_math_isnan": LinuxUnit((), (), emit_math_isnan),
    "_rt_math_isinf": LinuxUnit((), (), emit_math_isinf),
    "_rt_math_isfinite": LinuxUnit((), (), emit_math_isfinite),
    "_rt_math_sin": LinuxUnit((), (), emit_math_sin),
    "_rt_math_cos": LinuxUnit((), (), emit_math_cos),
    "_rt_math_tan": LinuxUnit((), (), emit_math_tan),
    "_rt_math_atan2": LinuxUnit((), (), emit_math_atan2),
    "_rt_math_exp": LinuxUnit((), (), emit_math_exp),
    "_rt_math_log": LinuxUnit((), (), emit_math_log),
    "_rt_math_log2": LinuxUnit((), (), emit_math_log2),
    "_rt_math_log10": LinuxUnit((), (), emit_math_log10),
    "_rt_math_pow": LinuxUnit(("_rt_math_log", "_rt_math_exp"), (), emit_math_pow),
    "_rt_sys_exit": LinuxUnit((), (), rt_sys_exit_sysv),
    "_rt_os_exists": LinuxUnit(("_rt_str_has_nul",), (), rt_os_exists_sysv),
    "_rt_os_isfile": LinuxUnit(("_rt_str_has_nul",), (), rt_os_isfile_sysv),
    "_rt_os_isdir": LinuxUnit(("_rt_str_has_nul",), (), rt_os_isdir_sysv),
    "_rt_os_remove": LinuxUnit(
        ("_rt_check_path_no_nul", "_rt_write_err_exit"),
        ("_rt_err_os", "_rt_err_fnf"),
        rt_os_remove_sysv,
    ),
    "_rt_os_getcwd": LinuxUnit(
        ("_rt_alloc", "_rt_write_err_exit"), ("_rt_err_os",), rt_os_getcwd_sysv
    ),
    "_rt_os_disk_total": LinuxUnit(
        ("_rt_check_path_no_nul", "_rt_write_err_exit"),
        ("_rt_err_os",),
        rt_os_disk_total_sysv,
    ),
    "_rt_os_disk_free": LinuxUnit(
        ("_rt_check_path_no_nul", "_rt_write_err_exit"),
        ("_rt_err_os",),
        rt_os_disk_free_sysv,
    ),
    "_rt_os_filesize": LinuxUnit(
        ("_rt_check_path_no_nul", "_rt_write_err_exit"),
        ("_rt_err_os",),
        rt_os_filesize_sysv,
    ),
    "_rt_os_filemtime": LinuxUnit(
        ("_rt_check_path_no_nul", "_rt_write_err_exit"),
        ("_rt_err_os",),
        rt_os_filemtime_sysv,
    ),
    "_rt_np_alloc": LinuxUnit(
        ("_rt_alloc", "_rt_alloc_atomic", "_rt_write_err_exit"), ("_rt_err_idx",), rt_np_alloc_sysv
    ),
    "_rt_np_fill": LinuxUnit((), (), rt_np_fill_sysv),
    "_rt_np_size": LinuxUnit((), (), rt_np_size_sysv),
    "_rt_np_rows": LinuxUnit((), (), rt_np_rows_sysv),
    "_rt_np_cols": LinuxUnit((), (), rt_np_cols_sysv),
    "_rt_np_get": LinuxUnit(("_rt_write_err_exit",), ("_rt_err_idx",), rt_np_get_sysv),
    "_rt_np_set": LinuxUnit(("_rt_write_err_exit",), ("_rt_err_idx",), rt_np_set_sysv),
    "_rt_np_get2": LinuxUnit(("_rt_write_err_exit",), ("_rt_err_idx",), rt_np_get2_sysv),
    "_rt_np_set2": LinuxUnit(("_rt_write_err_exit",), ("_rt_err_idx",), rt_np_set2_sysv),
    "_rt_np_add": LinuxUnit(
        ("_rt_np_alloc", "_rt_write_err_exit"), ("_rt_err_np_shape",), rt_np_add_sysv
    ),
    "_rt_np_sub": LinuxUnit(
        ("_rt_np_alloc", "_rt_write_err_exit"), ("_rt_err_np_shape",), rt_np_sub_sysv
    ),
    "_rt_np_mul": LinuxUnit(
        ("_rt_np_alloc", "_rt_write_err_exit"), ("_rt_err_np_shape",), rt_np_mul_sysv
    ),
    "_rt_np_div": LinuxUnit(
        ("_rt_np_alloc", "_rt_write_err_exit"), ("_rt_err_np_shape",), rt_np_div_sysv
    ),
    "_rt_np_scale": LinuxUnit(("_rt_np_alloc",), (), rt_np_scale_sysv),
    "_rt_np_dot": LinuxUnit(("_rt_write_err_exit",), ("_rt_err_np_shape",), rt_np_dot_sysv),
    "_rt_np_sum": LinuxUnit((), (), rt_np_sum_sysv),
    "_rt_np_min": LinuxUnit(("_rt_write_err_exit",), ("_rt_err_np_empty",), rt_np_min_sysv),
    "_rt_np_max": LinuxUnit(("_rt_write_err_exit",), ("_rt_err_np_empty",), rt_np_max_sysv),
    "_rt_np_matmul": LinuxUnit(
        ("_rt_np_alloc", "_rt_write_err_exit"), ("_rt_err_np_shape",), rt_np_matmul_sysv
    ),
    "_rt_np_transpose": LinuxUnit(("_rt_np_alloc",), (), rt_np_transpose_sysv),
    "_rt_pg_surf_new": LinuxUnit(("_rt_alloc", "_rt_alloc_atomic"), (), rt_pg_surf_new_sysv),
    "_rt_pg_fill": LinuxUnit((), (), rt_pg_fill_sysv),
    "_rt_pg_set_pixel": LinuxUnit((), (), rt_pg_set_pixel_sysv),
    "_rt_pg_get_pixel": LinuxUnit((), (), rt_pg_get_pixel_sysv),
    "_rt_pg_draw_rect": LinuxUnit((), (), rt_pg_draw_rect_sysv),
    "_rt_pg_draw_circle": LinuxUnit((), (), rt_pg_draw_circle_sysv),
    "_rt_pg_draw_line": LinuxUnit((), (), rt_pg_draw_line_sysv),
    "_rt_time_monotonic": LinuxUnit((), (), rt_time_monotonic_sysv),
    "_rt_time_wall": LinuxUnit((), (), rt_time_wall_sysv),
    "_rt_time_sleep": LinuxUnit((), (), rt_time_sleep_sysv),
    "_rt_bytes_from_list": LinuxUnit(
        ("_rt_alloc", "_rt_write_err_exit"),
        ("_rt_err_byte_range",),
        rt_bytes_from_list_sysv,
    ),
    "_rt_int_to_base": LinuxUnit(
        ("_rt_str_alloc",),
        ("_rt_hex_digits", "_rt_hex_digits_up"),
        rt_int_to_base_sysv,
    ),
    "_rt_float_to_fixed": LinuxUnit(
        ("_rt_str_alloc", "_rt_int_to_base", "_rt_float_to_str", "_rt_strlen"),
        ("_rt_str_nan", "_rt_str_inf", "_rt_str_ninf"),
        rt_float_to_fixed_sysv,
    ),
    "_rt_codec_resolve": LinuxUnit(
        ("_rt_strlen", "_rt_write_err_exit"),
        ("_rt_codec_alias_tbl", "_rt_err_codec_lookup", "_rt_err_codec_errors"),
        rt_codec_resolve_sysv,
    ),
    "_rt_str_encode": LinuxUnit(
        ("_rt_alloc_atomic", "_rt_strlen", "_rt_write_err_exit"),
        ("_rt_cp1251_tbl", "_rt_cp866_tbl", "_rt_err_encode"),
        rt_str_encode_sysv,
    ),
    "_rt_bytes_decode": LinuxUnit(
        ("_rt_str_alloc", "_rt_write_err_exit"),
        ("_rt_cp1251_tbl", "_rt_cp866_tbl", "_rt_err_decode"),
        rt_bytes_decode_sysv,
    ),
    "_rt_bytes_zero": LinuxUnit(
        ("_rt_alloc_atomic", "_rt_write_err_exit"),
        ("_rt_err_neg_bytes",),
        rt_bytes_zero_sysv,
    ),
    "_rt_bytes_mul": LinuxUnit(
        ("_rt_alloc_atomic", "_rt_write_err_exit"),
        ("_rt_err_ovf",),
        rt_bytes_mul_sysv,
    ),
    "_rt_bytes_hex": LinuxUnit(("_rt_alloc_atomic",), ("_rt_hex_digits",), rt_bytes_hex_sysv),
    "_rt_bytes_contains_int": LinuxUnit(
        ("_rt_write_err_exit",),
        ("_rt_err_byte_range",),
        rt_bytes_contains_int_sysv,
    ),
    "_rt_bytes_find": LinuxUnit((), (), rt_bytes_find_sysv),
    "_rt_bytes_contains_bytes": LinuxUnit(("_rt_bytes_find",), (), rt_bytes_contains_bytes_sysv),
    "_rt_bytes_startswith": LinuxUnit((), (), rt_bytes_startswith_sysv),
    "_rt_bytes_endswith": LinuxUnit((), (), rt_bytes_endswith_sysv),
    "_rt_float_to_bits": LinuxUnit((), (), rt_float_to_bits_sysv),
    "_rt_bits_to_float": LinuxUnit((), (), rt_bits_to_float_sysv),
    "_rt_os_abspath": LinuxUnit(
        ("_rt_check_path_no_nul", "_rt_os_getcwd", "_rt_strlen", "_rt_alloc"),
        (),
        rt_os_abspath_sysv,
    ),
    "_rt_rng_seed": LinuxUnit((), ("_rt_rng_state", "_rt_rng_inited"), rt_rng_seed_sysv),
    "_rt_rng_next_u64": LinuxUnit((), ("_rt_rng_state", "_rt_rng_inited"), rt_rng_next_u64_sysv),
    "_rt_pg_blit": LinuxUnit((), (), rt_pg_blit_sysv),
    "_rt_pg_draw_rect_ex": LinuxUnit(("_rt_pg_draw_rect",), (), rt_pg_draw_rect_ex_sysv),
    "_rt_pg_draw_circle_ex": LinuxUnit(("_rt_pg_draw_circle",), (), rt_pg_draw_circle_ex_sysv),
    "_rt_pg_surf_width": LinuxUnit((), (), rt_pg_surf_width_sysv),
    "_rt_pg_surf_height": LinuxUnit((), (), rt_pg_surf_height_sysv),
    "_rt_os_name": LinuxUnit((), ("_rt_str_os_posix",), rt_os_name_sysv),
    "_rt_os_getenv": LinuxUnit((), (), rt_os_getenv_sysv),
    "_rt_stderr_write": LinuxUnit(("_rt_strlen",), (), rt_stderr_write_sysv),
    "_rt_clipboard_set": LinuxUnit((), (), rt_clipboard_set_sysv),
    "_rt_clipboard_get": LinuxUnit((), ("_rt_str_empty",), rt_clipboard_get_sysv),
    "_rt_dlg_message_box": LinuxUnit((), (), rt_dlg_message_box_sysv),
    "_rt_dlg_open_file": LinuxUnit((), ("_rt_str_empty",), rt_dlg_open_file_sysv),
    "_rt_dlg_pick_folder": LinuxUnit((), ("_rt_str_empty",), rt_dlg_pick_folder_sysv),
    "_rt_dlg_choose_color": LinuxUnit((), (), rt_dlg_choose_color_sysv),
    "_rt_pg_set_icon": LinuxUnit((), (), rt_pg_set_icon_sysv),
    "_rt_pg_surf_free": LinuxUnit((), (), rt_pg_surf_free_sysv),
    "_rt_tcp_listen": LinuxUnit((), (), rt_tcp_listen_sysv),
    "_rt_tcp_connect": LinuxUnit((), (), rt_tcp_connect_sysv),
    "_rt_tcp_accept": LinuxUnit((), (), rt_tcp_accept_sysv),
    "_rt_tcp_recv": LinuxUnit(("_rt_alloc",), (), rt_tcp_recv_sysv),
    "_rt_tcp_send": LinuxUnit(("_rt_strlen",), (), rt_tcp_send_sysv),
    "_rt_tcp_recv_bytes": LinuxUnit(("_rt_alloc",), (), rt_tcp_recv_bytes_sysv),
    "_rt_tcp_send_bytes": LinuxUnit((), (), rt_tcp_send_bytes_sysv),
    "_rt_tcp_close": LinuxUnit((), (), rt_tcp_close_sysv),
    "_rt_http_request": LinuxUnit((), ("_rt_str_http_unimpl",), rt_http_request_sysv),
    "_rt_browser_open": LinuxUnit((), (), rt_browser_open_sysv),
    "_rt_proc_spawn": LinuxUnit((), (), rt_proc_spawn_sysv),
    "_rt_file_lock": LinuxUnit(("_rt_check_path_no_nul",), (), rt_file_lock_sysv),
    "_rt_file_unlock": LinuxUnit((), (), rt_file_unlock_sysv),
    "_rt_os_mkdir": LinuxUnit(("_rt_check_path_no_nul",), (), rt_os_mkdir_sysv),
    "_rt_sys_cmdline": LinuxUnit((), ("_rt_str_empty",), rt_sys_cmdline_sysv),
    "_rt_sys_stdin_readline": LinuxUnit(
        ("_rt_alloc", "_rt_str_alloc", "_rt_free"), (), rt_sys_stdin_readline_sysv
    ),
    "_rt_sys_stdin_read": LinuxUnit(
        ("_rt_alloc", "_rt_str_alloc", "_rt_free"), (), rt_sys_stdin_read_sysv
    ),
    "_rt_os_replace": LinuxUnit(
        ("_rt_check_path_no_nul", "_rt_write_err_exit"),
        ("_rt_err_os", "_rt_err_fnf"),
        rt_os_replace_sysv,
    ),
    "_rt_os_rmdir": LinuxUnit(("_rt_check_path_no_nul",), (), rt_os_rmdir_sysv),
    "_rt_os_listdir": LinuxUnit(
        ("_rt_check_path_no_nul", "_rt_alloc", "_rt_strlen", "_rt_write_err_exit"),
        ("_rt_err_os", "_rt_err_fnf"),
        rt_os_listdir_sysv,
    ),
    "_rt_dyn_box": LinuxUnit(("_rt_alloc",), (), rt_dyn_box_sysv),
    "_rt_dyn_tag": LinuxUnit((), (), rt_dyn_tag_sysv),
    "_rt_dyn_unbox_int": LinuxUnit(
        ("_rt_write_err_exit",), ("_rt_err_type",), rt_dyn_unbox_int_sysv
    ),
    "_rt_dyn_unbox_float": LinuxUnit(
        ("_rt_write_err_exit",), ("_rt_err_type",), rt_dyn_unbox_float_sysv
    ),
    "_rt_dyn_unbox_ptr": LinuxUnit(
        ("_rt_write_err_exit",), ("_rt_err_type",), rt_dyn_unbox_ptr_sysv
    ),
    "_rt_dyn_truth": LinuxUnit(("_rt_strlen",), (), rt_dyn_truth_sysv),
    "_rt_dyn_to_str": LinuxUnit(
        ("_rt_int_to_str", "_rt_float_to_str", "_rt_bool_to_str"),
        (
            "_rt_str_none",
            "_rt_str_bytes_repr",
            "_rt_str_obj_repr",
            "_rt_str_list_repr",
            "_rt_str_dict_repr",
            "_rt_str_tuple_repr",
        ),
        rt_dyn_to_str_sysv,
    ),
    "_rt_dyn_eq": LinuxUnit(
        ("_rt_str_cmp", "_rt_dict_key_at", "_rt_dict_has", "_rt_dict_get"), (), rt_dyn_eq_sysv
    ),
    "_rt_dyn_add": LinuxUnit(
        ("_rt_dyn_box", "_rt_str_concat", "_rt_bytes_concat", "_rt_write_err_exit"),
        ("_rt_err_type",),
        rt_dyn_add_sysv,
    ),
    "_rt_dyn_sub": LinuxUnit(
        ("_rt_dyn_box", "_rt_write_err_exit"), ("_rt_err_type",), rt_dyn_sub_sysv
    ),
    "_rt_dyn_mul": LinuxUnit(
        ("_rt_dyn_box", "_rt_str_mul", "_rt_bytes_mul", "_rt_write_err_exit"),
        ("_rt_err_type",),
        rt_dyn_mul_sysv,
    ),
    "_rt_dyn_div": LinuxUnit(
        ("_rt_dyn_box", "_rt_write_err_exit"),
        ("_rt_err_type", "_rt_err_div0"),
        rt_dyn_div_sysv,
    ),
    "_rt_dyn_neg": LinuxUnit(
        ("_rt_dyn_box", "_rt_write_err_exit"), ("_rt_err_type",), rt_dyn_neg_sysv
    ),
    "_rt_dyn_cmp_order": LinuxUnit(
        ("_rt_str_cmp_order", "_rt_write_err_exit"),
        ("_rt_err_type",),
        rt_dyn_cmp_order_sysv,
    ),
    "_rt_dyn_len": LinuxUnit(
        ("_rt_str_len_cp", "_rt_write_err_exit"), ("_rt_err_type",), rt_dyn_len_sysv
    ),
    "_rt_dyn_getitem": LinuxUnit(
        (
            "_rt_dict_get",
            "_rt_list_get",
            "_rt_str_index",
            "_rt_bytes_get",
            "_rt_dyn_box",
            "_rt_write_err_exit",
        ),
        ("_rt_err_type",),
        rt_dyn_getitem_sysv,
    ),
    "_rt_dyn_setitem": LinuxUnit(
        ("_rt_dict_set", "_rt_list_set", "_rt_write_err_exit"),
        ("_rt_err_type",),
        rt_dyn_setitem_sysv,
    ),
    "_rt_dyn_contains": LinuxUnit(
        (
            "_rt_dict_has",
            "_rt_dyn_eq",
            "_rt_str_contains",
            "_rt_bytes_contains_int",
            "_rt_bytes_contains_bytes",
            "_rt_write_err_exit",
        ),
        ("_rt_err_type",),
        rt_dyn_contains_sysv,
    ),
}


def emit_linux64_runtime_tree_shaken(em: AsmEmitter) -> None:
    """Emit only Linux64 runtime data and helpers transitively referenced in `text`."""
    seed_tokens: set[str] = set()
    for line in em.section_lines("text"):
        seed_tokens.update(_IDENT_RE.findall(line))

    needed_code: set[str] = set()
    needed_data: set[str] = {tok for tok in seed_tokens if tok in LINUX64_DATA_REGISTRY}
    stack = [tok for tok in seed_tokens if tok in LINUX64_RUNTIME_REGISTRY]
    while stack:
        name = stack.pop()
        if name in needed_code:
            continue
        needed_code.add(name)
        unit = LINUX64_RUNTIME_REGISTRY[name]
        needed_data.update(unit.data_deps)
        for dep in unit.code_deps:
            if dep not in needed_code:
                stack.append(dep)

    if needed_data:
        with em.in_section("data"):
            em.comment("Linux64 runtime state and constants (tree-shaken)")
            for name in LINUX64_DATA_REGISTRY:
                if name in needed_data:
                    LINUX64_DATA_REGISTRY[name](em)
    if needed_code:
        with em.in_section("runtime"):
            em.comment("Linux64 runtime helpers (tree-shaken)")
            for name in LINUX64_RUNTIME_REGISTRY:
                if name in needed_code:
                    LINUX64_RUNTIME_REGISTRY[name].emit(em)
