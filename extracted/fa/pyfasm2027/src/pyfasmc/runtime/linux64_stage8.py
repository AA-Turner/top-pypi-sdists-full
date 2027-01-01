"""Stage-8 Linux64 (System V AMD64 ABI) runtime helpers: sys.exit and os/os.path syscalls."""

from __future__ import annotations

from pyfasmc.backend.emitter import AsmEmitter


def _fn(em: AsmEmitter, name: str) -> None:
    em.blank()
    em.label(name)


def rt_sys_exit_sysv(em: AsmEmitter) -> None:
    _fn(em, "_rt_sys_exit")
    with em.indented():
        em.emit("mov", "eax", "60")  # sys_exit
        em.emit("syscall")


def rt_os_exists_sysv(em: AsmEmitter) -> None:
    _fn(em, "_rt_os_exists")
    with em.indented():
        em.emit("push", "rdi")
        em.emit("call", "_rt_str_has_nul")
        em.emit("pop", "rdi")
        em.emit("test", "eax", "eax")
        em.emit("jnz", ".no")
        em.emit("xor", "esi", "esi")  # F_OK
        em.emit("mov", "eax", "21")   # sys_access
        em.emit("syscall")
        em.emit("test", "rax", "rax")
        em.emit("sete", "al")
        em.emit("movzx", "eax", "al")
        em.emit("ret")
        em.raw_line(".no:")
        em.emit("xor", "eax", "eax")
        em.emit("ret")


def rt_os_isfile_sysv(em: AsmEmitter) -> None:
    _fn(em, "_rt_os_isfile")
    with em.indented():
        em.emit("push", "rbx")
        em.emit("sub", "rsp", "160")
        em.emit("mov", "rbx", "rdi")
        em.emit("call", "_rt_str_has_nul")
        em.emit("test", "eax", "eax")
        em.emit("jnz", ".no")
        em.emit("mov", "rdi", "rbx")
        em.emit("mov", "rsi", "rsp")
        em.emit("mov", "eax", "4")  # sys_stat
        em.emit("syscall")
        em.emit("test", "rax", "rax")
        em.emit("js", ".no")
        em.emit("mov", "eax", "dword [rsp + 24]")  # st_mode
        em.emit("and", "eax", "0F000h")            # S_IFMT
        em.emit("cmp", "eax", "08000h")            # S_IFREG
        em.emit("sete", "al")
        em.emit("movzx", "eax", "al")
        em.emit("add", "rsp", "160")
        em.emit("pop", "rbx")
        em.emit("ret")
        em.raw_line(".no:")
        em.emit("xor", "eax", "eax")
        em.emit("add", "rsp", "160")
        em.emit("pop", "rbx")
        em.emit("ret")


def rt_os_isdir_sysv(em: AsmEmitter) -> None:
    _fn(em, "_rt_os_isdir")
    with em.indented():
        em.emit("push", "rbx")
        em.emit("sub", "rsp", "160")
        em.emit("mov", "rbx", "rdi")
        em.emit("call", "_rt_str_has_nul")
        em.emit("test", "eax", "eax")
        em.emit("jnz", ".no")
        em.emit("mov", "rdi", "rbx")
        em.emit("mov", "rsi", "rsp")
        em.emit("mov", "eax", "4")  # sys_stat
        em.emit("syscall")
        em.emit("test", "rax", "rax")
        em.emit("js", ".no")
        em.emit("mov", "eax", "dword [rsp + 24]")
        em.emit("and", "eax", "0F000h")
        em.emit("cmp", "eax", "04000h")  # S_IFDIR
        em.emit("sete", "al")
        em.emit("movzx", "eax", "al")
        em.emit("add", "rsp", "160")
        em.emit("pop", "rbx")
        em.emit("ret")
        em.raw_line(".no:")
        em.emit("xor", "eax", "eax")
        em.emit("add", "rsp", "160")
        em.emit("pop", "rbx")
        em.emit("ret")


def rt_os_remove_sysv(em: AsmEmitter) -> None:
    _fn(em, "_rt_os_remove")
    with em.indented():
        em.emit("sub", "rsp", "8")
        em.emit("call", "_rt_check_path_no_nul")
        em.emit("add", "rsp", "8")
        em.emit("mov", "eax", "87")  # sys_unlink
        em.emit("syscall")
        em.emit("test", "rax", "rax")
        em.emit("jns", ".ok")
        em.emit("cmp", "rax", "-2")  # -ENOENT
        em.emit("je", ".fnf")
        em.emit("mov", "rdi", "_rt_err_os")
        em.emit("mov", "rsi", "8")
        em.emit("call", "_rt_write_err_exit")
        em.raw_line(".fnf:")
        em.emit("mov", "rdi", "_rt_err_fnf")
        em.emit("mov", "rsi", "9")
        em.emit("call", "_rt_write_err_exit")
        em.raw_line(".ok:")
        em.emit("ret")


def rt_os_getcwd_sysv(em: AsmEmitter) -> None:
    _fn(em, "_rt_os_getcwd")
    with em.indented():
        em.emit("push", "rbx")
        em.emit("mov", "rdi", "4096")
        em.emit("call", "_rt_alloc")
        em.emit("mov", "rbx", "rax")
        em.emit("mov", "rdi", "rbx")
        em.emit("mov", "rsi", "4096")
        em.emit("mov", "eax", "79")  # sys_getcwd
        em.emit("syscall")
        em.emit("test", "rax", "rax")
        em.emit("jle", ".fail")
        em.emit("mov", "rax", "rbx")
        em.emit("pop", "rbx")
        em.emit("ret")
        em.raw_line(".fail:")
        em.emit("mov", "rdi", "_rt_err_os")
        em.emit("mov", "rsi", "8")
        em.emit("call", "_rt_write_err_exit")


def _emit_os_disk_query_sysv(em: AsmEmitter, label: str, blk_offset: int) -> None:
    _fn(em, label)
    with em.indented():
        em.emit("sub", "rsp", "136")
        em.emit("call", "_rt_check_path_no_nul")
        em.emit("mov", "rsi", "rsp")
        em.emit("mov", "eax", "137")  # sys_statfs
        em.emit("syscall")
        em.emit("test", "rax", "rax")
        em.emit("js", ".fail")
        em.emit("mov", "rax", "qword [rsp + 8]")  # f_bsize
        em.emit("imul", "rax", f"qword [rsp + {blk_offset}]")
        em.emit("add", "rsp", "136")
        em.emit("ret")
        em.raw_line(".fail:")
        em.emit("mov", "rdi", "_rt_err_os")
        em.emit("mov", "rsi", "8")
        em.emit("call", "_rt_write_err_exit")


def rt_os_disk_total_sysv(em: AsmEmitter) -> None:
    _emit_os_disk_query_sysv(em, "_rt_os_disk_total", 16)


def rt_os_disk_free_sysv(em: AsmEmitter) -> None:
    _emit_os_disk_query_sysv(em, "_rt_os_disk_free", 32)


def _emit_os_stat_field_sysv(em: AsmEmitter, label: str, offset: int) -> None:
    _fn(em, label)
    with em.indented():
        em.emit("sub", "rsp", "152")
        em.emit("call", "_rt_check_path_no_nul")
        em.emit("mov", "rsi", "rsp")
        em.emit("mov", "eax", "4")  # sys_stat
        em.emit("syscall")
        em.emit("test", "rax", "rax")
        em.emit("js", ".fail")
        em.emit("mov", "rax", f"qword [rsp + {offset}]")
        em.emit("add", "rsp", "152")
        em.emit("ret")
        em.raw_line(".fail:")
        em.emit("mov", "rdi", "_rt_err_os")
        em.emit("mov", "rsi", "8")
        em.emit("call", "_rt_write_err_exit")


def rt_os_filesize_sysv(em: AsmEmitter) -> None:
    _emit_os_stat_field_sysv(em, "_rt_os_filesize", 48)  # st_size


def rt_os_filemtime_sysv(em: AsmEmitter) -> None:
    _emit_os_stat_field_sysv(em, "_rt_os_filemtime", 88)  # st_mtime
