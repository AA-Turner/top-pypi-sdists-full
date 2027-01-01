"""Stage-8 Win64 runtime helpers: native sys.exit and os/os.path filesystem ops."""

from __future__ import annotations

from pyfasmc.backend.emitter import AsmEmitter


def _fn(em: AsmEmitter, name: str) -> None:
    em.blank()
    em.label(name)


def rt_sys_exit_win64(em: AsmEmitter) -> None:
    _fn(em, "_rt_sys_exit")
    with em.indented():
        em.emit("sub", "rsp", "40")
        em.emit("invoke", "ExitProcess", "rcx")


def rt_os_exists_win64(em: AsmEmitter) -> None:
    _fn(em, "_rt_os_exists")
    with em.indented():
        em.emit("push", "rbx")
        em.emit("sub", "rsp", "32")
        em.emit("mov", "rbx", "rcx")
        em.emit("call", "_rt_str_has_nul")
        em.emit("test", "eax", "eax")
        em.emit("jnz", ".no")
        em.emit("mov", "rcx", "rbx")
        em.emit("call", "_rt_utf8_to_utf16")
        em.emit("invoke", "GetFileAttributesW", "rax")
        em.emit("cmp", "eax", "-1")
        em.emit("setne", "al")
        em.emit("movzx", "eax", "al")
        em.emit("add", "rsp", "32")
        em.emit("pop", "rbx")
        em.emit("ret")
        em.raw_line(".no:")
        em.emit("xor", "eax", "eax")
        em.emit("add", "rsp", "32")
        em.emit("pop", "rbx")
        em.emit("ret")


def rt_os_isfile_win64(em: AsmEmitter) -> None:
    _fn(em, "_rt_os_isfile")
    with em.indented():
        em.emit("push", "rbx")
        em.emit("sub", "rsp", "32")
        em.emit("mov", "rbx", "rcx")
        em.emit("call", "_rt_str_has_nul")
        em.emit("test", "eax", "eax")
        em.emit("jnz", ".no")
        em.emit("mov", "rcx", "rbx")
        em.emit("call", "_rt_utf8_to_utf16")
        em.emit("invoke", "GetFileAttributesW", "rax")
        em.emit("cmp", "eax", "-1")
        em.emit("je", ".no")
        em.emit("test", "eax", "010h")  # FILE_ATTRIBUTE_DIRECTORY
        em.emit("setz", "al")
        em.emit("movzx", "eax", "al")
        em.emit("add", "rsp", "32")
        em.emit("pop", "rbx")
        em.emit("ret")
        em.raw_line(".no:")
        em.emit("xor", "eax", "eax")
        em.emit("add", "rsp", "32")
        em.emit("pop", "rbx")
        em.emit("ret")


def rt_os_isdir_win64(em: AsmEmitter) -> None:
    _fn(em, "_rt_os_isdir")
    with em.indented():
        em.emit("push", "rbx")
        em.emit("sub", "rsp", "32")
        em.emit("mov", "rbx", "rcx")
        em.emit("call", "_rt_str_has_nul")
        em.emit("test", "eax", "eax")
        em.emit("jnz", ".no")
        em.emit("mov", "rcx", "rbx")
        em.emit("call", "_rt_utf8_to_utf16")
        em.emit("invoke", "GetFileAttributesW", "rax")
        em.emit("cmp", "eax", "-1")
        em.emit("je", ".no")
        em.emit("test", "eax", "010h")
        em.emit("setnz", "al")
        em.emit("movzx", "eax", "al")
        em.emit("add", "rsp", "32")
        em.emit("pop", "rbx")
        em.emit("ret")
        em.raw_line(".no:")
        em.emit("xor", "eax", "eax")
        em.emit("add", "rsp", "32")
        em.emit("pop", "rbx")
        em.emit("ret")


def rt_os_remove_win64(em: AsmEmitter) -> None:
    _fn(em, "_rt_os_remove")
    with em.indented():
        em.emit("sub", "rsp", "40")
        em.emit("call", "_rt_check_path_no_nul")
        em.emit("call", "_rt_utf8_to_utf16")
        em.emit("invoke", "DeleteFileW", "rax")
        em.emit("test", "eax", "eax")
        em.emit("jnz", ".ok")
        em.emit("invoke", "GetLastError")
        em.emit("cmp", "eax", "2")  # ERROR_FILE_NOT_FOUND
        em.emit("je", ".fnf")
        em.emit("cmp", "eax", "3")  # ERROR_PATH_NOT_FOUND
        em.emit("je", ".fnf")
        em.emit("mov", "rcx", "_rt_err_os")
        em.emit("mov", "rdx", "8")
        em.emit("call", "_rt_write_err_exit")
        em.raw_line(".fnf:")
        em.emit("mov", "rcx", "_rt_err_fnf")
        em.emit("mov", "rdx", "9")
        em.emit("call", "_rt_write_err_exit")
        em.raw_line(".ok:")
        em.emit("add", "rsp", "40")
        em.emit("ret")


def rt_os_getcwd_win64(em: AsmEmitter) -> None:
    _fn(em, "_rt_os_getcwd")
    with em.indented():
        em.emit("push", "rbx")
        em.emit("sub", "rsp", "32")
        em.emit("mov", "rcx", "8192")
        em.emit("call", "_rt_alloc")
        em.emit("mov", "rbx", "rax")
        em.emit("invoke", "GetCurrentDirectoryW", "4096", "rbx")
        em.emit("test", "eax", "eax")
        em.emit("jz", ".fail")
        em.emit("cmp", "eax", "4096")
        em.emit("jge", ".fail")
        em.emit("mov", "rcx", "rbx")
        em.emit("call", "_rt_utf16_to_utf8")
        em.emit("add", "rsp", "32")
        em.emit("pop", "rbx")
        em.emit("ret")
        em.raw_line(".fail:")
        em.emit("mov", "rcx", "_rt_err_os")
        em.emit("mov", "rdx", "8")
        em.emit("call", "_rt_write_err_exit")


def _emit_os_disk_query_win64(em: AsmEmitter, label: str, result_offset: int) -> None:
    _fn(em, label)
    with em.indented():
        em.emit("sub", "rsp", "72")
        em.emit("call", "_rt_check_path_no_nul")
        em.emit("call", "_rt_utf8_to_utf16")
        em.emit("xor", "ecx", "ecx")
        em.emit("mov", "qword [rsp + 32]", "rcx")
        em.emit("mov", "qword [rsp + 40]", "rcx")
        em.emit("mov", "qword [rsp + 48]", "rcx")
        em.emit("lea", "rdx", "[rsp + 32]")
        em.emit("lea", "r8", "[rsp + 40]")
        em.emit("lea", "r9", "[rsp + 48]")
        em.emit("invoke", "GetDiskFreeSpaceExW", "rax", "rdx", "r8", "r9")
        em.emit("test", "eax", "eax")
        em.emit("jz", ".fail")
        em.emit("mov", "rax", f"qword [rsp + {result_offset}]")
        em.emit("add", "rsp", "72")
        em.emit("ret")
        em.raw_line(".fail:")
        em.emit("mov", "rcx", "_rt_err_os")
        em.emit("mov", "rdx", "8")
        em.emit("call", "_rt_write_err_exit")


def rt_os_disk_total_win64(em: AsmEmitter) -> None:
    _emit_os_disk_query_win64(em, "_rt_os_disk_total", 40)


def rt_os_disk_free_win64(em: AsmEmitter) -> None:
    _emit_os_disk_query_win64(em, "_rt_os_disk_free", 32)


def _emit_os_attr_ex_win64(em: AsmEmitter, label: str, is_mtime: bool) -> None:
    _fn(em, label)
    with em.indented():
        em.emit("sub", "rsp", "88")
        em.emit("call", "_rt_check_path_no_nul")
        em.emit("call", "_rt_utf8_to_utf16")
        em.emit("xor", "edx", "edx")  # GetFileExInfoStandard
        em.emit("lea", "r8", "[rsp + 32]")  # WIN32_FILE_ATTRIBUTE_DATA (36 bytes)
        em.emit("invoke", "GetFileAttributesExW", "rax", "rdx", "r8")
        em.emit("test", "eax", "eax")
        em.emit("jz", ".fail")
        if is_mtime:
            em.emit("mov", "rax", "qword [rsp + 52]")  # ftLastWriteTime (100ns since 1601)
            em.emit("mov", "rcx", "116444736000000000")
            em.emit("cmp", "rax", "rcx")
            em.emit("jb", ".zero")
            em.emit("sub", "rax", "rcx")
            em.emit("xor", "edx", "edx")
            em.emit("mov", "rcx", "10000000")
            em.emit("div", "rcx")
            em.emit("add", "rsp", "88")
            em.emit("ret")
            em.raw_line(".zero:")
            em.emit("xor", "eax", "eax")
        else:
            em.emit("mov", "eax", "dword [rsp + 60]")  # nFileSizeHigh
            em.emit("shl", "rax", "32")
            em.emit("mov", "ecx", "dword [rsp + 64]")  # nFileSizeLow
            em.emit("or", "rax", "rcx")
        em.emit("add", "rsp", "88")
        em.emit("ret")
        em.raw_line(".fail:")
        em.emit("mov", "rcx", "_rt_err_os")
        em.emit("mov", "rdx", "8")
        em.emit("call", "_rt_write_err_exit")


def rt_os_filesize_win64(em: AsmEmitter) -> None:
    _emit_os_attr_ex_win64(em, "_rt_os_filesize", False)


def rt_os_filemtime_win64(em: AsmEmitter) -> None:
    _emit_os_attr_ex_win64(em, "_rt_os_filemtime", True)
