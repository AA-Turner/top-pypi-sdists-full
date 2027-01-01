"""Stage-153 Linux64 stub for `proc_spawn` (cross-compile placeholder)."""

from __future__ import annotations

from pyfasmc.backend.emitter import AsmEmitter


def rt_proc_spawn_sysv(em: AsmEmitter) -> None:
    em.blank()
    em.label("_rt_proc_spawn")
    with em.indented():
        em.emit("mov", "rax", "-1")
        em.emit("ret")
