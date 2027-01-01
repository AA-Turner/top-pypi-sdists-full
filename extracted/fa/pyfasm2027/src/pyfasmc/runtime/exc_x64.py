"""Pure-FASM structured exception runtime (`ExcBox`, Win64 & Linux64).

ExcBox layout (104 bytes = 13 qwords, GC-managed via `_rt_alloc`):
  [+0]  type_code : int64
  [+8]  display   : str* (str(e), never NULL -> _rt_str_empty)
  [+16] args      : ListBox* (list[str], never NULL)
  [+24] errno     : int64
  [+32] strerror  : str* (never NULL -> _rt_str_empty)
  [+40] filename  : Optional[str]* (0 = None, or 8-byte GC OptBox holding str*)
  [+48] code      : int64 (SystemExit.code)
  [+56] pos       : int64 (JSONDecodeError.pos)
  [+64] lineno    : int64 (JSONDecodeError.lineno)
  [+72] colno     : int64 (JSONDecodeError.colno)
  [+80] doc       : str* (JSONDecodeError.doc, never NULL -> _rt_str_empty)
  [+88] name      : str* (ImportError/ModuleNotFoundError/AttributeError.name)
  [+96] msg       : str* (raw msg for JSONDecodeError, else same as display)
"""

from __future__ import annotations

from collections.abc import Callable

from pyfasmc.backend.emitter import AsmEmitter


def _fn(em: AsmEmitter, name: str) -> None:
    em.blank()
    em.label(name)


def _emit_sds_bytes(em: AsmEmitter, label: str, payload: bytes) -> None:
    em.raw_line("if ($ and 0FFFh) > 0FEFh")
    em.raw_line("    rb (1000h - ($ and 0FFFh))")
    em.raw_line("end if")
    em.raw_line("    dq 05354524C454E3031h")
    em.raw_line(f"    dq {len(payload)}")
    em.data_bytes(label, payload)


def make_exc_data_emitters() -> dict[str, Callable[[AsmEmitter], None]]:
    return {
        "_rt_str_enoent": lambda e: _emit_sds_bytes(
            e, "_rt_str_enoent", b"No such file or directory"
        ),
        "_rt_str_eacces": lambda e: _emit_sds_bytes(e, "_rt_str_eacces", b"Permission denied"),
        "_rt_str_eexist": lambda e: _emit_sds_bytes(e, "_rt_str_eexist", b"File exists"),
        "_rt_str_eisdir": lambda e: _emit_sds_bytes(e, "_rt_str_eisdir", b"Is a directory"),
        "_rt_str_enotdir": lambda e: _emit_sds_bytes(e, "_rt_str_enotdir", b"Not a directory"),
        "_rt_str_eio": lambda e: _emit_sds_bytes(e, "_rt_str_eio", b"I/O error"),
        "_rt_str_errno_pfx": lambda e: _emit_sds_bytes(e, "_rt_str_errno_pfx", b"[Errno "),
        "_rt_str_errno_mid": lambda e: _emit_sds_bytes(e, "_rt_str_errno_mid", b"] "),
        "_rt_str_fname_sep": lambda e: _emit_sds_bytes(e, "_rt_str_fname_sep", b": '"),
        "_rt_str_fname_end": lambda e: _emit_sds_bytes(e, "_rt_str_fname_end", b"'"),
    }


def emit_rt_exc_new(em: AsmEmitter, *, target: str) -> None:
    """Emit _rt_exc_new(code, display_str, args_list) -> ExcBox*."""
    is_win = target == "win64"
    a1 = "rcx" if is_win else "rdi"
    a2 = "rdx" if is_win else "rsi"
    a3 = "r8" if is_win else "rdx"
    frame = "40" if is_win else "8"

    _fn(em, "_rt_exc_new")
    with em.indented():
        em.emit("push", "r12")
        em.emit("push", "r13")
        em.emit("push", "r14")
        em.emit("sub", "rsp", frame)
        em.emit("mov", "r12", a1)  # type_code
        em.emit("mov", "r13", a2)  # display_str
        em.emit("mov", "r14", a3)  # args_list
        em.emit("test", "r13", "r13")
        em.emit("jnz", ".msg_ok")
        em.emit("mov", "r13", "_rt_str_empty")
        em.raw_line(".msg_ok:")
        em.emit("test", "r14", "r14")
        em.emit("jnz", ".args_ok")
        em.emit("xor", "ecx" if is_win else "edi", "ecx" if is_win else "edi")
        em.emit("call", "_rt_list_new")
        em.emit("mov", "r14", "rax")
        em.raw_line(".args_ok:")
        em.emit("mov", "ecx" if is_win else "edi", "104")
        em.emit("call", "_rt_alloc")
        em.emit("mov", "[rax]", "r12")
        em.emit("mov", "[rax + 8]", "r13")
        em.emit("mov", "[rax + 16]", "r14")
        em.emit("mov", "rcx", "_rt_str_empty")
        em.emit("mov", "[rax + 32]", "rcx")
        em.emit("mov", "qword [rax + 40]", "0")
        em.emit("mov", "[rax + 80]", "rcx")
        em.emit("mov", "[rax + 88]", "rcx")
        em.emit("mov", "[rax + 96]", "r13")
        em.emit("add", "rsp", frame)
        em.emit("pop", "r14")
        em.emit("pop", "r13")
        em.emit("pop", "r12")
        em.emit("ret")


def emit_rt_exc_from_raw(em: AsmEmitter, *, target: str) -> None:
    """Emit _rt_exc_from_raw(pRawMsg, code) -> ExcBox*."""
    is_win = target == "win64"
    a1 = "rcx" if is_win else "rdi"
    a2 = "rdx" if is_win else "rsi"
    a3 = "r8" if is_win else "rdx"
    strlen_fn = "FasmStrLen" if is_win else "_rt_strlen"
    frame = "40" if is_win else "8"

    _fn(em, "_rt_exc_from_raw")
    with em.indented():
        em.emit("push", "r12")
        em.emit("push", "r13")
        em.emit("push", "r14")
        em.emit("sub", "rsp", frame)
        em.emit("mov", "r12", a2)  # code
        em.emit("call", "_rt_exc_msg_str")
        em.emit("mov", "r13", "rax")  # msg
        em.emit("mov", "ecx" if is_win else "edi", "1")
        em.emit("call", "_rt_list_new")
        em.emit("mov", "r14", "rax")  # args
        em.emit("mov", a1, "r13")
        em.emit("call", strlen_fn)
        em.emit("test", "rax", "rax")
        em.emit("jz", ".mk_box")
        em.emit("mov", a1, "r14")
        em.emit("mov", a2, "r13")
        em.emit("call", "_rt_list_append")
        em.raw_line(".mk_box:")
        em.emit("mov", a1, "r12")
        em.emit("mov", a2, "r13")
        em.emit("mov", a3, "r14")
        em.emit("call", "_rt_exc_new")
        em.emit("add", "rsp", frame)
        em.emit("pop", "r14")
        em.emit("pop", "r13")
        em.emit("pop", "r12")
        em.emit("ret")


def emit_rt_raise_exc_obj(em: AsmEmitter, *, target: str) -> None:
    """Emit _rt_raise_exc_obj(pRawMsg, code, exc_obj)."""
    is_win = target == "win64"
    a2 = "rdx" if is_win else "rsi"
    a1 = "rcx" if is_win else "rdi"
    a3 = "r8" if is_win else "rdx"

    _fn(em, "_rt_raise_exc_obj")
    with em.indented():
        em.emit("mov", "rax", "[_rt_exc_handler]")
        em.emit("test", "rax", "rax")
        em.emit("jz", ".fatal")
        em.emit("mov", "[rax + 32]", a2)
        em.emit("mov", "[rax + 40]", a1)
        em.emit("mov", "[rax + 48]", a3)
        em.emit("mov", "rcx", "[rax]")
        em.emit("mov", "[_rt_exc_handler]", "rcx")
        em.emit("mov", "rbp", "[rax + 16]")
        em.emit("mov", "rsp", "[rax + 8]")
        em.emit("jmp", "qword [rax + 24]")
        em.raw_line(".fatal:")
        em.emit("jmp", "_rt_write_err_exit")


def emit_rt_raise_os_err(em: AsmEmitter, *, target: str) -> None:
    """Emit _rt_raise_os_err(code, errno_val, strerror_str, filename_str, raw_msg)."""
    is_win = target == "win64"
    a1 = "rcx" if is_win else "rdi"
    a2 = "rdx" if is_win else "rsi"
    a3 = "r8" if is_win else "rdx"
    # After push rbp (8) + 5 callee-saved pushes (40) = 48B: rsp = rbp - 40.
    # Win64: sub rsp, 56 -> rsp = rbp - 96 (16B aligned); shadow [rbp-96..rbp-65].
    # Linux64: sub rsp, 24 -> rsp = rbp - 64 (16B aligned).
    # Fixed slots: [rbp-48]=args_list, [rbp-56]=errno_str, [rbp-64]=exc_box.
    frame = "56" if is_win else "24"

    _fn(em, "_rt_raise_os_err")
    with em.indented():
        em.emit("push", "rbp")
        em.emit("mov", "rbp", "rsp")
        em.emit("push", "rbx")
        em.emit("push", "r12")
        em.emit("push", "r13")
        em.emit("push", "r14")
        em.emit("push", "r15")
        em.emit("sub", "rsp", frame)
        em.emit("mov", "r12", a1)  # code
        em.emit("mov", "r13", a2)  # errno_val
        em.emit("mov", "r14", a3)  # strerror_str
        em.emit("mov", "r15", "r9" if is_win else "rcx")  # filename_str
        em.emit("mov", "rbx", "[rbp + 48]" if is_win else "r8")  # raw_msg
        em.emit("test", "r14", "r14")
        em.emit("jnz", ".strerr_ok")
        em.emit("mov", "r14", "_rt_str_empty")
        em.raw_line(".strerr_ok:")

        # Build args list -> [rbp - 48]
        em.emit("mov", "ecx" if is_win else "edi", "2")
        em.emit("call", "_rt_list_new")
        em.emit("mov", "[rbp - 48]", "rax")

        em.emit("test", "r13", "r13")
        em.emit("jz", ".no_errno")
        # args = [str(errno), strerror]
        em.emit("mov", a1, "r13")
        em.emit("call", "_rt_int_to_str")
        em.emit("mov", "[rbp - 56]", "rax")
        em.emit("mov", a1, "[rbp - 48]")
        em.emit("mov", a2, "rax")
        em.emit("call", "_rt_list_append")
        em.emit("mov", a1, "[rbp - 48]")
        em.emit("mov", a2, "r14")
        em.emit("call", "_rt_list_append")
        # display = "[Errno " + errno_str + "] " + strerror
        em.emit("mov", a1, "_rt_str_errno_pfx")
        em.emit("mov", a2, "[rbp - 56]")
        em.emit("call", "_rt_str_concat")
        em.emit("mov", a1, "rax")
        em.emit("mov", a2, "_rt_str_errno_mid")
        em.emit("call", "_rt_str_concat")
        em.emit("mov", a1, "rax")
        em.emit("mov", a2, "r14")
        em.emit("call", "_rt_str_concat")
        # Optionally append ": '" + filename + "'"
        em.emit("test", "r15", "r15")
        em.emit("jz", ".have_disp")
        em.emit("mov", a1, "rax")
        em.emit("mov", a2, "_rt_str_fname_sep")
        em.emit("call", "_rt_str_concat")
        em.emit("mov", a1, "rax")
        em.emit("mov", a2, "r15")
        em.emit("call", "_rt_str_concat")
        em.emit("mov", a1, "rax")
        em.emit("mov", a2, "_rt_str_fname_end")
        em.emit("call", "_rt_str_concat")
        em.emit("jmp", ".have_disp")

        em.raw_line(".no_errno:")
        em.emit("mov", a1, "[rbp - 48]")
        em.emit("mov", a2, "r14")
        em.emit("call", "_rt_list_append")
        em.emit("mov", "rax", "r14")

        em.raw_line(".have_disp:")
        em.emit("mov", "rcx" if is_win else "rdi", "r12")
        em.emit("mov", "rdx" if is_win else "rsi", "rax")
        em.emit("mov", "r8" if is_win else "rdx", "[rbp - 48]")
        em.emit("call", "_rt_exc_new")
        em.emit("mov", "[rbp - 64]", "rax")
        em.emit("mov", "[rax + 24]", "r13")  # errno
        em.emit("mov", "[rax + 32]", "r14")  # strerror
        em.emit("test", "r15", "r15")
        em.emit("jz", ".do_raise")
        em.emit("mov", "ecx" if is_win else "edi", "8")
        em.emit("call", "_rt_alloc")
        em.emit("mov", "[rax]", "r15")
        em.emit("mov", "rcx", "[rbp - 64]")
        em.emit("mov", "[rcx + 40]", "rax")
        em.emit("mov", "rax", "rcx")

        em.raw_line(".do_raise:")
        em.emit("mov", a1, "rbx")
        em.emit("mov", a2, "r12")
        em.emit("mov", a3, "rax")
        em.emit("call", "_rt_raise_exc_obj")
        em.emit("add", "rsp", frame)
        em.emit("pop", "r15")
        em.emit("pop", "r14")
        em.emit("pop", "r13")
        em.emit("pop", "r12")
        em.emit("pop", "rbx")
        em.emit("pop", "rbp")
        em.emit("ret")
