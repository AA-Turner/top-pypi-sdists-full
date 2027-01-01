"""Stage-18 Linux64 runtime helpers: headless clipboard stub."""

from __future__ import annotations

from pyfasmc.backend.emitter import AsmEmitter


def rt_clipboard_set_sysv(em: AsmEmitter) -> None:
    em.blank()
    em.label("_rt_clipboard_set")
    with em.indented():
        em.emit("xor", "eax", "eax")
        em.emit("ret")


def rt_clipboard_get_sysv(em: AsmEmitter) -> None:
    em.blank()
    em.label("_rt_clipboard_get")
    with em.indented():
        em.emit("mov", "rax", "_rt_str_empty")
        em.emit("ret")


def rt_dlg_message_box_sysv(em: AsmEmitter) -> None:
    em.blank()
    em.label("_rt_dlg_message_box")
    with em.indented():
        em.emit("xor", "eax", "eax")
        em.emit("ret")


def rt_dlg_open_file_sysv(em: AsmEmitter) -> None:
    em.blank()
    em.label("_rt_dlg_open_file")
    with em.indented():
        em.emit("mov", "rax", "_rt_str_empty")
        em.emit("ret")


def rt_dlg_pick_folder_sysv(em: AsmEmitter) -> None:
    em.blank()
    em.label("_rt_dlg_pick_folder")
    with em.indented():
        em.emit("mov", "rax", "_rt_str_empty")
        em.emit("ret")


def rt_dlg_choose_color_sysv(em: AsmEmitter) -> None:
    em.blank()
    em.label("_rt_dlg_choose_color")
    with em.indented():
        em.emit("mov", "rax", "-1")
        em.emit("ret")


def rt_pg_set_icon_sysv(em: AsmEmitter) -> None:
    em.blank()
    em.label("_rt_pg_set_icon")
    with em.indented():
        em.emit("ret")


def rt_pg_surf_free_sysv(em: AsmEmitter) -> None:
    em.blank()
    em.label("_rt_pg_surf_free")
    with em.indented():
        em.emit("ret")
