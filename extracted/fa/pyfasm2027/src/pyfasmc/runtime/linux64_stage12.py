"""Stage-12 Linux64 (System V AMD64 ABI) runtime helpers: os.path.abspath and module-level PRNG."""

from __future__ import annotations

from pyfasmc.backend.emitter import AsmEmitter


def _fn(em: AsmEmitter, name: str) -> None:
    em.blank()
    em.label(name)


def rt_os_abspath_sysv(em: AsmEmitter) -> None:
    # rdi=path cstr -> rax=joined abs path (POSIX '.'/'..' collapsed in os/path.py)
    _fn(em, "_rt_os_abspath")
    with em.indented():
        em.emit("push", "rbx")
        em.emit("push", "r12")
        em.emit("push", "r13")
        em.emit("mov", "r12", "rdi")
        em.emit("call", "_rt_check_path_no_nul")
        em.emit("cmp", "byte [r12]", "'/'")
        em.emit("je", ".dup")
        em.emit("call", "_rt_os_getcwd")
        em.emit("mov", "rbx", "rax")
        em.emit("mov", "rdi", "rbx")
        em.emit("call", "_rt_strlen")
        em.emit("mov", "r13", "rax")
        em.emit("mov", "rdi", "r12")
        em.emit("call", "_rt_strlen")
        em.emit("lea", "rdi", "[r13 + rax + 2]")
        em.emit("call", "_rt_alloc")
        em.emit("mov", "rdx", "rax")
        em.emit("xor", "ecx", "ecx")
        em.raw_line(".c1:")
        em.emit("mov", "r8b", "[rbx + rcx]")
        em.emit("test", "r8b", "r8b")
        em.emit("jz", ".sep")
        em.emit("mov", "[rdx + rcx]", "r8b")
        em.emit("inc", "rcx")
        em.emit("jmp", ".c1")
        em.raw_line(".sep:")
        em.emit("mov", "byte [rdx + rcx]", "'/'")
        em.emit("inc", "rcx")
        em.emit("xor", "r9d", "r9d")
        em.raw_line(".c2:")
        em.emit("mov", "r8b", "[r12 + r9]")
        em.emit("mov", "[rdx + rcx]", "r8b")
        em.emit("test", "r8b", "r8b")
        em.emit("jz", ".ret_joined")
        em.emit("inc", "rcx")
        em.emit("inc", "r9")
        em.emit("jmp", ".c2")
        em.raw_line(".ret_joined:")
        em.emit("mov", "rax", "rdx")
        em.emit("pop", "r13")
        em.emit("pop", "r12")
        em.emit("pop", "rbx")
        em.emit("ret")
        em.raw_line(".dup:")
        em.emit("mov", "rax", "r12")
        em.emit("pop", "r13")
        em.emit("pop", "r12")
        em.emit("pop", "rbx")
        em.emit("ret")


def rt_rng_seed_sysv(em: AsmEmitter) -> None:
    _fn(em, "_rt_rng_seed")
    with em.indented():
        em.emit("mov", "[_rt_rng_state]", "rdi")
        em.emit("mov", "qword [_rt_rng_inited]", "1")
        em.emit("ret")


def rt_rng_next_u64_sysv(em: AsmEmitter) -> None:
    _fn(em, "_rt_rng_next_u64")
    with em.indented():
        em.emit("sub", "rsp", "24")
        em.emit("cmp", "qword [_rt_rng_inited]", "0")
        em.emit("jne", ".ready")
        em.emit("mov", "edi", "1")  # CLOCK_MONOTONIC
        em.emit("mov", "rsi", "rsp")
        em.emit("mov", "eax", "228")  # sys_clock_gettime
        em.emit("syscall")
        em.emit("mov", "rax", "[rsp]")
        em.emit("xor", "rax", "[rsp + 8]")
        em.emit("mov", "[_rt_rng_state]", "rax")
        em.emit("mov", "qword [_rt_rng_inited]", "1")
        em.raw_line(".ready:")
        em.emit("mov", "rax", "[_rt_rng_state]")
        em.emit("mov", "rcx", "09E3779B97F4A7C15h")
        em.emit("add", "rax", "rcx")
        em.emit("mov", "[_rt_rng_state]", "rax")
        em.emit("mov", "rcx", "rax")
        em.emit("shr", "rcx", "30")
        em.emit("xor", "rax", "rcx")
        em.emit("mov", "rcx", "0BF58476D1CE4E5B9h")
        em.emit("imul", "rax", "rcx")
        em.emit("mov", "rcx", "rax")
        em.emit("shr", "rcx", "27")
        em.emit("xor", "rax", "rcx")
        em.emit("mov", "rcx", "094D049BB133111EBh")
        em.emit("imul", "rax", "rcx")
        em.emit("mov", "rcx", "rax")
        em.emit("shr", "rcx", "31")
        em.emit("xor", "rax", "rcx")
        em.emit("add", "rsp", "24")
        em.emit("ret")
