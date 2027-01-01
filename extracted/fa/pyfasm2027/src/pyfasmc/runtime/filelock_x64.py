"""Stage-300 OS-level transactional file locking runtime (Win64 + Linux64)."""

from __future__ import annotations

from pyfasmc.backend.emitter import AsmEmitter


def rt_file_lock_win64(em: AsmEmitter) -> None:
    """Acquire an OS-level advisory/byte-range lock on `path`.

    Signature: `rcx = path UTF-8 cstr`, `rdx = exclusive (0/1)`, `r8 = timeout_ms`.
    Returns open Win32 `HANDLE` (> 0) on success, or `-1` on failure/timeout.
    """
    em.blank()
    em.label("_rt_file_lock")
    with em.indented():
        em.emit("push", "rbx")
        em.emit("push", "rsi")
        em.emit("push", "rdi")
        em.emit("push", "r12")
        em.emit("push", "r13")
        em.emit("push", "r14")
        em.emit("push", "r15")
        # Entry rsp%16==8; 7 pushes=56 (rsp%16==0); sub 128 -> rsp%16==0.
        # [0..31]=shadow, [32..55]=stack args 5..7, [64..95]=OVERLAPPED (32 B).
        em.emit("sub", "rsp", "128")
        em.emit("call", "_rt_check_path_no_nul")
        em.emit("mov", "r12", "rcx")
        em.emit("mov", "r13", "rdx")
        em.emit("mov", "r14", "r8")
        em.emit("test", "r14", "r14")
        em.emit("jns", ".timeout_ok")
        em.emit("xor", "r14d", "r14d")
        em.raw_line(".timeout_ok:")

        em.emit("mov", "rcx", "r12")
        em.emit("call", "_rt_utf8_to_utf16")
        em.emit("test", "rax", "rax")
        em.emit("jz", ".fail")
        em.emit("mov", "r12", "rax")

        # CreateFileW(pathW, GENERIC_READ|GENERIC_WRITE, FILE_SHARE_READ|FILE_SHARE_WRITE,
        #             NULL, OPEN_ALWAYS, FILE_ATTRIBUTE_NORMAL, NULL)
        em.emit("mov", "dword [rsp+32]", "4")
        em.emit("mov", "dword [rsp+40]", "080h")
        em.emit("mov", "qword [rsp+48]", "0")
        em.emit("mov", "rcx", "r12")
        em.emit("mov", "edx", "0C0000000h")
        em.emit("mov", "r8d", "3")
        em.emit("xor", "r9d", "r9d")
        em.emit("call", "[CreateFileW]")
        em.emit("mov", "rbx", "rax")

        # Free UTF-16 path buffer unconditionally.
        em.emit("mov", "rcx", "r12")
        em.emit("call", "_rt_free")

        em.emit("cmp", "rbx", "-1")
        em.emit("je", ".fail")
        em.emit("test", "rbx", "rbx")
        em.emit("jz", ".fail")

        # dwFlags: LOCKFILE_FAIL_IMMEDIATELY (1) | optional LOCKFILE_EXCLUSIVE_LOCK (2)
        em.emit("mov", "r15d", "1")
        em.emit("test", "r13", "r13")
        em.emit("jz", ".retry")
        em.emit("or", "r15d", "2")

        em.raw_line(".retry:")
        # Zero OVERLAPPED (32 B at [rsp+64..95]).
        em.emit("mov", "qword [rsp+64]", "0")
        em.emit("mov", "qword [rsp+72]", "0")
        em.emit("mov", "qword [rsp+80]", "0")
        em.emit("mov", "qword [rsp+88]", "0")

        # LockFileEx(hFile, dwFlags, 0, 1, 0, &ov)
        em.emit("mov", "dword [rsp+32]", "0")
        em.emit("lea", "rax", "[rsp+64]")
        em.emit("mov", "[rsp+40]", "rax")
        em.emit("mov", "rcx", "rbx")
        em.emit("mov", "edx", "r15d")
        em.emit("xor", "r8d", "r8d")
        em.emit("mov", "r9d", "1")
        em.emit("call", "[LockFileEx]")
        em.emit("test", "eax", "eax")
        em.emit("jnz", ".locked")

        em.emit("test", "r14", "r14")
        em.emit("jle", ".fail_close")
        em.emit("mov", "ecx", "10")
        em.emit("call", "[Sleep]")
        em.emit("sub", "r14", "10")
        em.emit("jmp", ".retry")

        em.raw_line(".locked:")
        em.emit("mov", "rax", "rbx")
        em.emit("jmp", ".done")

        em.raw_line(".fail_close:")
        em.emit("mov", "rcx", "rbx")
        em.emit("call", "[CloseHandle]")

        em.raw_line(".fail:")
        em.emit("mov", "rax", "-1")

        em.raw_line(".done:")
        em.emit("add", "rsp", "128")
        em.emit("pop", "r15")
        em.emit("pop", "r14")
        em.emit("pop", "r13")
        em.emit("pop", "r12")
        em.emit("pop", "rdi")
        em.emit("pop", "rsi")
        em.emit("pop", "rbx")
        em.emit("ret")


def rt_file_unlock_win64(em: AsmEmitter) -> None:
    """Release a lock acquired by `_rt_file_lock` and close the handle.

    Signature: `rcx = handle`. No-op for `0` or `-1`.
    """
    em.blank()
    em.label("_rt_file_unlock")
    with em.indented():
        em.emit("cmp", "rcx", "-1")
        em.emit("je", ".noop")
        em.emit("test", "rcx", "rcx")
        em.emit("jz", ".noop")

        em.emit("push", "rbx")
        # Entry rsp%16==8; push rbx=8 (rsp%16==0); sub 96 -> rsp%16==0.
        # [0..31]=shadow, [32..39]=arg5 (&ov), [48..79]=OVERLAPPED (32 B).
        em.emit("sub", "rsp", "96")
        em.emit("mov", "rbx", "rcx")

        em.emit("mov", "qword [rsp+48]", "0")
        em.emit("mov", "qword [rsp+56]", "0")
        em.emit("mov", "qword [rsp+64]", "0")
        em.emit("mov", "qword [rsp+72]", "0")

        # UnlockFileEx(hFile, 0, 1, 0, &ov)
        em.emit("lea", "rax", "[rsp+48]")
        em.emit("mov", "[rsp+32]", "rax")
        em.emit("mov", "rcx", "rbx")
        em.emit("xor", "edx", "edx")
        em.emit("mov", "r8d", "1")
        em.emit("xor", "r9d", "r9d")
        em.emit("call", "[UnlockFileEx]")

        em.emit("mov", "rcx", "rbx")
        em.emit("call", "[CloseHandle]")

        em.emit("add", "rsp", "96")
        em.emit("pop", "rbx")
        em.raw_line(".noop:")
        em.emit("ret")


def rt_file_lock_sysv(em: AsmEmitter) -> None:
    """Linux64 `sys_open` + polling `sys_flock` (LOCK_EX|LOCK_NB / LOCK_SH|LOCK_NB).

    Signature: `rdi = path UTF-8 cstr`, `rsi = exclusive (0/1)`, `rdx = timeout_ms`.
    Returns open fd (>= 0) on success, or `-1` on failure/timeout.
    """
    em.blank()
    em.label("_rt_file_lock")
    with em.indented():
        em.emit("push", "rbx")
        em.emit("push", "r12")
        em.emit("push", "r13")
        em.emit("push", "r14")
        em.emit("sub", "rsp", "24")  # [rsp..rsp+15] = struct timespec
        em.emit("call", "_rt_check_path_no_nul")

        em.emit("mov", "r12", "rsi")
        em.emit("mov", "r13", "rdx")
        em.emit("test", "r13", "r13")
        em.emit("jns", ".timeout_ok")
        em.emit("xor", "r13d", "r13d")
        em.raw_line(".timeout_ok:")

        # open(path, O_RDWR | O_CREAT = 0x42, 0644o = 420)
        em.emit("mov", "eax", "2")
        em.emit("mov", "esi", "042h")
        em.emit("mov", "edx", "01A4h")
        em.emit("syscall")
        em.emit("test", "rax", "rax")
        em.emit("js", ".fail")
        em.emit("mov", "rbx", "rax")

        # flock op: LOCK_SH|LOCK_NB (5) or LOCK_EX|LOCK_NB (6)
        em.emit("mov", "r14d", "5")
        em.emit("test", "r12", "r12")
        em.emit("jz", ".retry")
        em.emit("mov", "r14d", "6")

        em.raw_line(".retry:")
        em.emit("mov", "eax", "73")  # sys_flock
        em.emit("mov", "rdi", "rbx")
        em.emit("mov", "esi", "r14d")
        em.emit("syscall")
        em.emit("test", "rax", "rax")
        em.emit("jz", ".locked")

        # Retry only on EAGAIN/EWOULDBLOCK (-11) or EINTR (-4).
        em.emit("cmp", "rax", "-11")
        em.emit("je", ".check_wait")
        em.emit("cmp", "rax", "-4")
        em.emit("jne", ".fail_close")

        em.raw_line(".check_wait:")
        em.emit("test", "r13", "r13")
        em.emit("jle", ".fail_close")

        # nanosleep({0, 10_000_000}, NULL)
        em.emit("mov", "qword [rsp]", "0")
        em.emit("mov", "qword [rsp+8]", "10000000")
        em.emit("mov", "eax", "35")
        em.emit("mov", "rdi", "rsp")
        em.emit("xor", "esi", "esi")
        em.emit("syscall")
        em.emit("sub", "r13", "10")
        em.emit("jmp", ".retry")

        em.raw_line(".locked:")
        em.emit("mov", "rax", "rbx")
        em.emit("jmp", ".done")

        em.raw_line(".fail_close:")
        em.emit("mov", "eax", "3")  # sys_close
        em.emit("mov", "rdi", "rbx")
        em.emit("syscall")

        em.raw_line(".fail:")
        em.emit("mov", "rax", "-1")

        em.raw_line(".done:")
        em.emit("add", "rsp", "24")
        em.emit("pop", "r14")
        em.emit("pop", "r13")
        em.emit("pop", "r12")
        em.emit("pop", "rbx")
        em.emit("ret")


def rt_file_unlock_sysv(em: AsmEmitter) -> None:
    """Release a lock acquired by `_rt_file_lock` and close the fd."""
    em.blank()
    em.label("_rt_file_unlock")
    with em.indented():
        em.emit("test", "rdi", "rdi")
        em.emit("js", ".noop")
        em.emit("push", "rbx")
        em.emit("mov", "rbx", "rdi")
        em.emit("mov", "eax", "73")  # sys_flock
        em.emit("mov", "rdi", "rbx")
        em.emit("mov", "esi", "8")   # LOCK_UN
        em.emit("syscall")
        em.emit("mov", "eax", "3")   # sys_close
        em.emit("mov", "rdi", "rbx")
        em.emit("syscall")
        em.emit("pop", "rbx")
        em.raw_line(".noop:")
        em.emit("ret")
