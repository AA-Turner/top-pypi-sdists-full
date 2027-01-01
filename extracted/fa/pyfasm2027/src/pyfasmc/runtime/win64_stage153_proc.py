"""Stage-153/262 Win64 native `CreateProcessW` (UTF-16LE) subprocess spawner."""

from __future__ import annotations

from pyfasmc.backend.emitter import AsmEmitter


def rt_proc_spawn_win64(em: AsmEmitter) -> None:
    """Spawn a child process via `CreateProcessW`.

    Signature: `rcx = cmdline UTF-8 cstr`, `rdx = cwd UTF-8 cstr` (empty -> NULL),
    `r8 = wait (0/1)`.
    Returns:
      - `-1` on failure.
      - `dwProcessId` (> 0) when `wait == 0`.
      - child exit code when `wait != 0`.
    """
    em.blank()
    em.label("_rt_proc_spawn")
    with em.indented():
        em.emit("push", "rbx")
        em.emit("push", "rsi")
        em.emit("push", "rdi")
        em.emit("push", "r12")
        em.emit("push", "r13")
        em.emit("push", "r14")
        # Entry rsp%16==8; 6 pushes=48 (rsp%16==8); sub 232 -> rsp%16==0.
        # [0..31]=shadow, [32..79]=stack args 5..10, [80..183]=STARTUPINFOW(104),
        # [184..207]=PROCESS_INFORMATION(24), [208..211]=exitCode.
        em.emit("sub", "rsp", "232")
        em.emit("mov", "r12", "rcx")
        em.emit("mov", "r13", "rdx")
        em.emit("mov", "r14", "r8")

        # Allocate fresh mutable UTF-16LE command line (CreateProcessW may mutate it).
        em.emit("mov", "rcx", "r12")
        em.emit("call", "_rt_utf8_to_utf16")
        em.emit("test", "rax", "rax")
        em.emit("jz", ".fail")
        em.emit("mov", "r12", "rax")

        em.emit("invoke", "GetProcessHeap")
        em.emit("mov", "rbx", "rax")

        # Empty cwd string -> NULL (inherit current directory); else UTF-16LE.
        em.emit("test", "r13", "r13")
        em.emit("jz", ".cwd_ready")
        em.emit("cmp", "byte [r13]", "0")
        em.emit("jne", ".cwd_conv")
        em.emit("xor", "r13d", "r13d")
        em.emit("jmp", ".cwd_ready")
        em.raw_line(".cwd_conv:")
        em.emit("mov", "rcx", "r13")
        em.emit("call", "_rt_utf8_to_utf16")
        em.emit("mov", "r13", "rax")
        em.raw_line(".cwd_ready:")

        # Zero STARTUPINFOW (104 B) + PROCESS_INFORMATION (24 B) = 128 B = 16 qwords.
        em.emit("lea", "rdi", "[rsp+80]")
        em.emit("xor", "eax", "eax")
        em.emit("mov", "ecx", "16")
        em.raw_line("rep stosq")
        em.emit("mov", "dword [rsp+80]", "104")

        # CreateProcessW(NULL, lpCmdW, NULL, NULL, FALSE, 0, NULL, lpCwdW, &si, &pi)
        em.emit("lea", "rax", "[rsp+80]")
        em.emit("lea", "rdx", "[rsp+184]")
        em.emit("mov", "qword [rsp+32]", "0")
        em.emit("mov", "qword [rsp+40]", "0")
        em.emit("mov", "qword [rsp+48]", "0")
        em.emit("mov", "[rsp+56]", "r13")
        em.emit("mov", "[rsp+64]", "rax")
        em.emit("mov", "[rsp+72]", "rdx")
        em.emit("xor", "ecx", "ecx")
        em.emit("mov", "rdx", "r12")
        em.emit("xor", "r8d", "r8d")
        em.emit("xor", "r9d", "r9d")
        em.emit("call", "[CreateProcessW]")
        em.emit("mov", "r13d", "eax")

        # Free mutable command-line buffer unconditionally.
        em.emit("mov", "rcx", "r12")
        em.emit("call", "_rt_free")
        em.emit("test", "r13d", "r13d")
        em.emit("jz", ".fail")

        em.emit("mov", "rbx", "[rsp+184]")      # hProcess
        em.emit("mov", "r12", "[rsp+192]")      # hThread
        em.emit("mov", "r13d", "dword [rsp+200]")  # dwProcessId
        em.emit("test", "r14", "r14")
        em.emit("jz", ".no_wait")

        em.emit("invoke", "WaitForSingleObject", "rbx", "0FFFFFFFFh")
        em.emit("mov", "dword [rsp+208]", "0")
        em.emit("lea", "rdx", "[rsp+208]")
        em.emit("invoke", "GetExitCodeProcess", "rbx", "rdx")
        em.emit("invoke", "CloseHandle", "r12")
        em.emit("invoke", "CloseHandle", "rbx")
        em.emit("mov", "eax", "dword [rsp+208]")
        em.emit("jmp", ".done")

        em.raw_line(".no_wait:")
        em.emit("invoke", "CloseHandle", "r12")
        em.emit("invoke", "CloseHandle", "rbx")
        em.emit("mov", "eax", "r13d")
        em.emit("jmp", ".done")

        em.raw_line(".fail:")
        em.emit("mov", "rax", "-1")

        em.raw_line(".done:")
        em.emit("add", "rsp", "232")
        em.emit("pop", "r14")
        em.emit("pop", "r13")
        em.emit("pop", "r12")
        em.emit("pop", "rdi")
        em.emit("pop", "rsi")
        em.emit("pop", "rbx")
        em.emit("ret")
