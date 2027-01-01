"""Stage-12 Win64 runtime helpers: os.path.abspath and module-level splitmix64 PRNG."""

from __future__ import annotations

from pyfasmc.backend.emitter import AsmEmitter


def _fn(em: AsmEmitter, name: str) -> None:
    em.blank()
    em.label(name)


def rt_os_abspath_win64(em: AsmEmitter) -> None:
    # rcx=path cstr -> rax=abs path cstr
    _fn(em, "_rt_os_abspath")
    with em.indented():
        em.emit("push", "rbx")
        em.emit("push", "r12")
        em.emit("sub", "rsp", "40")
        em.emit("call", "_rt_check_path_no_nul")
        em.emit("call", "_rt_utf8_to_utf16")
        em.emit("mov", "r12", "rax")
        em.emit("mov", "rcx", "8192")
        em.emit("call", "_rt_alloc")
        em.emit("mov", "rbx", "rax")
        em.emit("invoke", "GetFullPathNameW", "r12", "4096", "rbx", "0")
        em.emit("test", "eax", "eax")
        em.emit("jz", ".fail")
        em.emit("cmp", "eax", "4096")
        em.emit("jge", ".fail")
        em.emit("mov", "rcx", "rbx")
        em.emit("call", "_rt_utf16_to_utf8")
        em.emit("add", "rsp", "40")
        em.emit("pop", "r12")
        em.emit("pop", "rbx")
        em.emit("ret")
        em.raw_line(".fail:")
        em.emit("mov", "rcx", "_rt_err_os")
        em.emit("mov", "rdx", "8")
        em.emit("call", "_rt_write_err_exit")


def rt_rng_seed_win64(em: AsmEmitter) -> None:
    # rcx=seed -> void
    _fn(em, "_rt_rng_seed")
    with em.indented():
        em.emit("mov", "[_rt_rng_state]", "rcx")
        em.emit("mov", "qword [_rt_rng_inited]", "1")
        em.emit("ret")


def rt_rng_next_u64_win64(em: AsmEmitter) -> None:
    # () -> rax=u64 (splitmix64, lazily seeded from QueryPerformanceCounter)
    _fn(em, "_rt_rng_next_u64")
    with em.indented():
        em.emit("sub", "rsp", "56")
        em.emit("cmp", "qword [_rt_rng_inited]", "0")
        em.emit("jne", ".ready")
        em.emit("lea", "rcx", "[rsp + 32]")
        em.emit("invoke", "QueryPerformanceCounter", "rcx")
        em.emit("mov", "rax", "[rsp + 32]")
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
        em.emit("add", "rsp", "56")
        em.emit("ret")
