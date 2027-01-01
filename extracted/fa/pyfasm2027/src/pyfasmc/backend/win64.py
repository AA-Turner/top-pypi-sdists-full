"""Win64 PE64 backend emitting minimal, tree-shaken pure FASM 1.73.36 assembly."""

from __future__ import annotations

import struct
from pathlib import Path

from pyfasmc.backend.base import TargetBackend
from pyfasmc.backend.emitter import AsmEmitter, EmitResult
from pyfasmc.backend.win64_icon import emit_rsrc_icon_section, resolve_icon_bytes
from pyfasmc.errors import UnsupportedFeatureError
from pyfasmc.ir.builder import ENTRY_FUNC_NAME
from pyfasmc.ir.nodes import (
    DYN_BOOL,
    DYN_FLOAT,
    DYN_INT,
    BasicBlock,
    BinOp,
    Branch,
    BytesGet,
    BytesLen,
    BytesSlice,
    Call,
    Cast,
    CmpOp,
    ConstBool,
    ConstBytes,
    ConstFloat,
    ConstInt,
    ConstStr,
    Copy,
    DictClear,
    DictContains,
    DictGet,
    DictGetDefault,
    DictItems,
    DictKeyAt,
    DictKeys,
    DictLen,
    DictNew,
    DictPop,
    DictSet,
    DictValues,
    DynBinOp,
    DynBox,
    DynCmp,
    DynContains,
    DynEq,
    DynGetItem,
    DynLen,
    DynSetItem,
    DynTag,
    DynToStr,
    DynTruth,
    DynUnary,
    DynUnbox,
    ExcGetField,
    ExcNew,
    ExcSetField,
    FieldGet,
    FieldSet,
    FileClose,
    FileOpen,
    FileRead,
    FileReadBytes,
    FileReadLines,
    FileSeek,
    FileWrite,
    FileWriteBytes,
    GetExcCode,
    GetExcMsg,
    GetExcObj,
    GlobalGet,
    GlobalSet,
    Instr,
    IRFunction,
    IRModule,
    Jump,
    ListAppend,
    ListClear,
    ListContains,
    ListCopy,
    ListExtend,
    ListGet,
    ListLen,
    ListNew,
    ListPop,
    ListReverse,
    ListSet,
    ListSlice,
    ListSort,
    NativeCall,
    ObjNew,
    Operand,
    OptIsNone,
    OptNone,
    OptUnwrap,
    OptWrap,
    Print,
    RaiseExc,
    ReraiseExc,
    Return,
    SdkCall,
    SetAdd,
    SetNew,
    SetRemove,
    StrContains,
    StrFind,
    StrIndex,
    StrJoin,
    StrLen,
    StrMethod,
    StrReplace,
    StrSlice,
    StrSplit,
    Temp,
    Terminator,
    TryPop,
    TryPush,
    TupleGet,
    TupleGetDyn,
    TupleNew,
    UnaryOp,
    VirtualCall,
    VtableIs,
    operand_type,
)
from pyfasmc.native_stdlib import NATIVE_STDLIB_FUNCTIONS
from pyfasmc.runtime.win64_runtime import emit_win64_runtime_tree_shaken
from pyfasmc.sdk_bindings import SDK_FUNCTIONS
from pyfasmc.types import (
    AnyType,
    BinaryFileType,
    BoolType,
    BytesType,
    ClassType,
    DictType,
    DictViewType,
    ExcType,
    FileType,
    FloatType,
    IntType,
    ListType,
    OptionalType,
    PyType,
    SetType,
    StrType,
    TupleType,
    TypedDictType,
    format_type,
)

_WIN64_INT_REGS: tuple[str, ...] = ("rcx", "rdx", "r8", "r9")
_WIN64_FLT_REGS: tuple[str, ...] = ("xmm0", "xmm1", "xmm2", "xmm3")

_INT_SETCC: dict[str, str] = {
    "==": "sete",
    "!=": "setne",
    "<": "setl",
    "<=": "setle",
    ">": "setg",
    ">=": "setge",
}

_FLT_SETCC: dict[str, str] = {
    "==": "sete",
    "!=": "setne",
    "<": "seta",
    "<=": "setae",
    ">": "seta",
    ">=": "setae",
}

_SDK_INCLUDE_FILES: tuple[tuple[str, str], ...] = (
    ("data_structures", "data_structures.inc"),
    ("json_fast", "json_fast.inc"),
    ("net_https", "net_https.inc"),
    ("ui_fluent", "ui_fluent.inc"),
    ("numpy_fast", "numpy_fast.inc"),
    ("pygame_win64", "pygame_win64.inc"),
    ("zlib_fast", "zlib_fast.inc"),
    ("zip_ooxml", "zip_ooxml.inc"),
    ("xml_fast", "xml_fast.inc"),
    ("xlsx_ooxml", "xlsx_ooxml.inc"),
)


def _align16(value: int) -> int:
    return (value + 15) & ~15


def _emit_dyn_obj_to_str_win64(
    em: AsmEmitter,
    module: IRModule,
    fn_map: dict[str, IRFunction],
) -> None:
    str_vtables: list[tuple[str, str]] = []
    for vt_label, entries in module.vtables:
        for entry in entries:
            fn_key = entry[5:] if entry.startswith("pyfn_") else entry
            if fn_key.endswith("____str__") and fn_key in fn_map:
                str_fn = fn_map[fn_key]
                if len(str_fn.params) == 1 and isinstance(str_fn.return_type, StrType):
                    str_vtables.append((vt_label, entry))
                    break
    em.blank()
    em.label("_rt_dyn_obj_to_str")
    with em.indented():
        em.emit("test", "rcx", "rcx")
        em.emit("jz", ".repr_")
        em.emit("mov", "rax", "[rcx]")
        for idx, (vt_label, _entry) in enumerate(str_vtables):
            em.emit("mov", "rdx", vt_label)
            em.emit("cmp", "rax", "rdx")
            em.emit("je", f".s_{idx}")
        em.raw_line(".repr_:")
        em.emit("mov", "rax", "_rt_str_obj_repr")
        em.emit("ret")
        for idx, (_vt_label, entry) in enumerate(str_vtables):
            em.raw_line(f".s_{idx}:")
            em.emit("jmp", entry)


def _mangle_fn(name: str) -> str:
    return f"pyfn_{name}"


def _format_float_qword(value: float) -> str:
    raw = struct.unpack("<Q", struct.pack("<d", value))[0]
    return f"0{raw:016X}h"


class _TypeDescPool:
    """Interns static runtime TypeDesc records for recursive container print() formatting."""

    def __init__(self) -> None:
        self._cache: dict[str, str] = {}
        self._counter = 0
        self.entries: list[tuple[str, tuple[str, ...]]] = []

    def intern(self, ty: PyType) -> str:
        key = format_type(ty)
        existing = self._cache.get(key)
        if existing is not None:
            return existing
        label = f"_td_{self._counter}"
        self._counter += 1
        self._cache[key] = label
        if isinstance(ty, IntType):
            self.entries.append((label, ("0", "0", "0")))
        elif isinstance(ty, FloatType):
            self.entries.append((label, ("1", "0", "0")))
        elif isinstance(ty, BoolType):
            self.entries.append((label, ("2", "0", "0")))
        elif isinstance(ty, StrType):
            self.entries.append((label, ("3", "0", "0")))
        elif isinstance(ty, ListType):
            elem_lbl = self.intern(ty.element)
            self.entries.append((label, ("4", elem_lbl, "0")))
        elif isinstance(ty, DictType):
            k_lbl = self.intern(ty.key)
            v_lbl = self.intern(ty.value)
            self.entries.append((label, ("5", k_lbl, v_lbl)))
        elif isinstance(ty, TupleType):
            elem_lbls = tuple(self.intern(e) for e in ty.elements)
            self.entries.append((label, ("6", str(len(elem_lbls)), *elem_lbls)))
        elif isinstance(ty, SetType):
            elem_lbl = self.intern(ty.element)
            self.entries.append((label, ("7", elem_lbl, "0")))
        elif isinstance(ty, BytesType):
            self.entries.append((label, ("8", "0", "0")))
        else:
            self.entries.append((label, ("0", "0", "0")))
        return label


class Win64Backend(TargetBackend):
    """Generates standalone pure-FASM PE64 console binaries using FASM Modern SDK."""

    target_name = "win64"
    default_suffix = ".exe"

    def __init__(
        self,
        sdk_path: Path | None = None,
        *,
        opt_level: int = 1,
        icon_path: Path | None = None,
    ) -> None:
        super().__init__(sdk_path=sdk_path, opt_level=opt_level)
        self.icon_path = icon_path

    def _sdk_include_path(self, filename: str) -> str:
        if self.sdk_path is not None:
            return (self.sdk_path / "include" / filename).resolve().as_posix()
        return f"sdk/include/{filename}"

    def emit_module(self, module: IRModule) -> EmitResult:
        em = AsmEmitter(python_file=module.source_file)
        td_pool = _TypeDescPool()
        fn_map = {fn.name: fn for fn in module.functions}

        with em.in_section("data"):
            em.directive("section '.data' data readable writeable")
            for label, text in module.string_literals:
                raw_utf8 = text.encode("utf-8")
                em.raw_line("if ($ and 0FFFh) > 0FEFh")
                em.raw_line("    rb (1000h - ($ and 0FFFh))")
                em.raw_line("end if")
                em.raw_line(f"dq 05354524C454E3031h, {len(raw_utf8)}")
                em.data_bytes(label, raw_utf8, null_terminated=True)
            for label, val in module.float_literals:
                em.data(label, "dq", _format_float_qword(val))
            for label, raw in module.bytes_literals:
                em.label(label)
                with em.indented():
                    em.emit("dq", str(len(raw)))
                    byte_vals = ", ".join(str(b) for b in (*raw, 0))
                    em.emit("db", byte_vals)
            for vt_label, entries in module.vtables:
                em.data(vt_label, "dq", ", ".join(entries) if entries else "0")
            used_globals = {
                ins.name
                for fn in module.functions
                for blk in fn.blocks
                for ins in blk.instrs
                if isinstance(ins, (GlobalGet, GlobalSet))
            }
            em.data("_rt_stack_bottom", "dq", "0")
            em.label("_rt_groot_start")
            for gv_name in module.global_vars:
                if gv_name in used_globals:
                    em.data(f"_gv_{gv_name}", "dq", "0")
            em.label("_rt_groot_end")

        with em.in_section("text_head"):
            em.directive("section '.text' code readable executable")

        with em.in_section("text"):
            em.label("start")
            with em.indented():
                em.emit("mov", "[_rt_stack_bottom]", "rsp")
                em.emit("sub", "rsp", "40")
                em.emit("call", _mangle_fn(ENTRY_FUNC_NAME))
                em.emit("invoke", "ExitProcess", "rax")

            for fn in module.functions:
                self._emit_function(em, fn, fn_map, td_pool, module.source_file)
            if any(
                isinstance(ins, DynToStr)
                for fn in module.functions
                for blk in fn.blocks
                for ins in blk.instrs
            ):
                _emit_dyn_obj_to_str_win64(em, module, fn_map)

        # Emit only runtime code/data actually referenced by user code.
        needed_sdk = emit_win64_runtime_tree_shaken(em)
        is_gui_app = "pygame_win" in needed_sdk
        with em.in_section("header"):
            em.comment(f"Generated by pyfasmc from {module.source_file} (target=win64, pure FASM)")
            em.directive("format PE64 GUI 5.0" if is_gui_app else "format PE64 console 5.0")
            em.directive("stack 16777216, 65536")
            em.directive("entry start")
            em.directive("include 'win64a.inc'")

        # Emit only required SDK includes inside '.text' before user code.
        sdk_includes = [
            (key, inc_name) for key, inc_name in _SDK_INCLUDE_FILES if key in needed_sdk
        ]
        if sdk_includes:
            with em.in_section("sdk"):
                for _key, inc_name in sdk_includes:
                    em.directive(f"include '{self._sdk_include_path(inc_name)}'")

        if td_pool.entries:
            with em.in_section("data"):
                em.blank()
                em.comment("Static TypeDesc records for container print()")
                for lbl, fields in td_pool.entries:
                    em.data(lbl, "dq", ", ".join(fields))

        self._emit_imports(em, needed_sdk)
        if is_gui_app or (self.icon_path is not None and self.icon_path.is_file()):
            is_plot_app = any(
                fn.name.startswith(("mod_matplotlib__backends__", "mod_customtkinter__"))
                for fn in module.functions
            )
            ico_bytes = resolve_icon_bytes(
                module.source_file, self.icon_path, is_plot_app=is_plot_app
            )
            emit_rsrc_icon_section(em, ico_bytes)
        return em.render(peephole=self.opt_level >= 2)

    def _emit_imports(self, em: AsmEmitter, needed_sdk: set[str]) -> None:
        k32_syms = (
            "ExitProcess, 'ExitProcess', "
            "GetStdHandle, 'GetStdHandle', "
            "WriteFile, 'WriteFile', "
            "VirtualAlloc, 'VirtualAlloc', "
            "VirtualFree, 'VirtualFree', "
            "GetProcessHeap, 'GetProcessHeap', "
            "HeapAlloc, 'HeapAlloc', "
            "HeapReAlloc, 'HeapReAlloc', "
            "HeapFree, 'HeapFree'"
        )
        if "file_io" in needed_sdk:
            k32_syms += (
                ", CreateFileW, 'CreateFileW', "
                "ReadFile, 'ReadFile', "
                "GetFileSizeEx, 'GetFileSizeEx', "
                "SetFilePointerEx, 'SetFilePointerEx'"
            )
        if "os_fs" in needed_sdk:
            k32_syms += (
                ", GetFileAttributesW, 'GetFileAttributesW', "
                "GetFileAttributesExW, 'GetFileAttributesExW', "
                "DeleteFileW, 'DeleteFileW', "
                "MoveFileExW, 'MoveFileExW', "
                "CreateDirectoryW, 'CreateDirectoryW', "
                "RemoveDirectoryW, 'RemoveDirectoryW', "
                "FindFirstFileW, 'FindFirstFileW', "
                "FindNextFileW, 'FindNextFileW', "
                "FindClose, 'FindClose', "
                "GetCurrentDirectoryW, 'GetCurrentDirectoryW', "
                "GetDiskFreeSpaceExW, 'GetDiskFreeSpaceExW', "
                "GetFullPathNameW, 'GetFullPathNameW', "
                "GetEnvironmentVariableW, 'GetEnvironmentVariableW'"
            )
        if any(s in needed_sdk for s in ("file_io", "os_fs", "net_https")):
            k32_syms += ", GetLastError, 'GetLastError'"
        if "sys_win" in needed_sdk:
            k32_syms += ", GetCommandLineW, 'GetCommandLineW'"
        if "stdin_win" in needed_sdk and "file_io" not in needed_sdk:
            k32_syms += ", ReadFile, 'ReadFile'"
        if "pygame_win" in needed_sdk:
            k32_syms += (
                ", GetModuleHandleA, 'GetModuleHandleA', "
                "GetTickCount, 'GetTickCount'"
            )
        if "clipboard_win" in needed_sdk:
            k32_syms += (
                ", GlobalAlloc, 'GlobalAlloc', "
                "GlobalLock, 'GlobalLock', "
                "GlobalUnlock, 'GlobalUnlock', "
                "GlobalFree, 'GlobalFree'"
            )
        if (
            "utf16_win" in needed_sdk
            or "pygame_win" in needed_sdk
            or "clipboard_win" in needed_sdk
            or "console_w" in needed_sdk
        ):
            k32_syms += ", MultiByteToWideChar, 'MultiByteToWideChar'"
        if "console_w" in needed_sdk:
            k32_syms += (
                ", GetConsoleMode, 'GetConsoleMode', "
                "WriteConsoleW, 'WriteConsoleW'"
            )
        if "utf16_win" in needed_sdk:
            k32_syms += ", WideCharToMultiByte, 'WideCharToMultiByte'"
        if "time_win" in needed_sdk:
            k32_syms += (
                ", QueryPerformanceCounter, 'QueryPerformanceCounter', "
                "QueryPerformanceFrequency, 'QueryPerformanceFrequency', "
                "GetSystemTimeAsFileTime, 'GetSystemTimeAsFileTime'"
            )
        if "pygame_win" in needed_sdk or "time_win" in needed_sdk or "file_lock" in needed_sdk:
            k32_syms += ", Sleep, 'Sleep'"
        if "proc_win" in needed_sdk:
            k32_syms += (
                ", CreateProcessW, 'CreateProcessW', "
                "WaitForSingleObject, 'WaitForSingleObject', "
                "GetExitCodeProcess, 'GetExitCodeProcess'"
            )
        if "file_lock" in needed_sdk:
            k32_syms += ", LockFileEx, 'LockFileEx', UnlockFileEx, 'UnlockFileEx'"
            if "file_io" not in needed_sdk:
                k32_syms += ", CreateFileW, 'CreateFileW'"
        if "file_io" in needed_sdk or "proc_win" in needed_sdk or "file_lock" in needed_sdk:
            k32_syms += ", CloseHandle, 'CloseHandle'"
        libs: list[tuple[str, str, str]] = [("kernel32", "KERNEL32.DLL", k32_syms)]
        user32_syms: list[str] = []
        if "user32" in needed_sdk:
            user32_syms.append("MessageBoxW, 'MessageBoxW'")
        if "clipboard_win" in needed_sdk:
            user32_syms.append(
                "OpenClipboard, 'OpenClipboard', "
                "EmptyClipboard, 'EmptyClipboard', "
                "GetClipboardData, 'GetClipboardData', "
                "SetClipboardData, 'SetClipboardData', "
                "CloseClipboard, 'CloseClipboard'"
            )
        if "pygame_win" in needed_sdk:
            user32_syms.append(
                "RegisterClassExW, 'RegisterClassExW', "
                "AdjustWindowRect, 'AdjustWindowRect', "
                "CreateWindowExW, 'CreateWindowExW', "
                "DefWindowProcW, 'DefWindowProcW', "
                "PeekMessageW, 'PeekMessageW', "
                "TranslateMessage, 'TranslateMessage', "
                "DispatchMessageW, 'DispatchMessageW', "
                "DestroyWindow, 'DestroyWindow', "
                "GetDC, 'GetDC', "
                "ReleaseDC, 'ReleaseDC', "
                "GetAsyncKeyState, 'GetAsyncKeyState', "
                "GetCursorPos, 'GetCursorPos', "
                "ScreenToClient, 'ScreenToClient', "
                "SetWindowTextW, 'SetWindowTextW', "
                "ShowCursor, 'ShowCursor', "
                "ShowWindow, 'ShowWindow', "
                "UpdateWindow, 'UpdateWindow', "
                "PostQuitMessage, 'PostQuitMessage', "
                "LoadCursorA, 'LoadCursorA', "
                "LoadImageA, 'LoadImageA', "
                "GetSystemMetrics, 'GetSystemMetrics', "
                "SendMessageA, 'SendMessageA', "
                "SetClassLongPtrA, 'SetClassLongPtrA', "
                "CreateIconIndirect, 'CreateIconIndirect', "
                "IsWindow, 'IsWindow'"
            )
        if user32_syms:
            libs.append(("user32", "USER32.DLL", ", ".join(user32_syms)))
        if "pygame_win" in needed_sdk:
            libs.append(
                (
                    "gdi32",
                    "GDI32.DLL",
                    "StretchDIBits, 'StretchDIBits', "
                    "CreateBitmap, 'CreateBitmap', "
                    "CreateCompatibleDC, 'CreateCompatibleDC', "
                    "CreateDIBSection, 'CreateDIBSection', "
                    "CreateFontW, 'CreateFontW', "
                    "DeleteDC, 'DeleteDC', "
                    "DeleteObject, 'DeleteObject', "
                    "GdiFlush, 'GdiFlush', "
                    "GetTextExtentPoint32W, 'GetTextExtentPoint32W', "
                    "SelectObject, 'SelectObject', "
                    "SetBkMode, 'SetBkMode', "
                    "SetTextColor, 'SetTextColor', "
                    "TextOutW, 'TextOutW'",
                )
            )
            libs.append(("winmm", "WINMM.DLL", "PlaySoundA, 'PlaySoundA'"))
        if "net_https" in needed_sdk:
            libs.append(
                (
                    "wininet",
                    "WININET.DLL",
                    "InternetOpen, 'InternetOpenA', "
                    "InternetOpenUrl, 'InternetOpenUrlA', "
                    "InternetSetOptionA, 'InternetSetOptionA', "
                    "InternetConnectA, 'InternetConnectA', "
                    "HttpOpenRequestA, 'HttpOpenRequestA', "
                    "HttpSendRequestA, 'HttpSendRequestA', "
                    "HttpQueryInfoA, 'HttpQueryInfoA', "
                    "InternetReadFile, 'InternetReadFile', "
                    "InternetCloseHandle, 'InternetCloseHandle'",
                )
            )
        shell32_syms: list[str] = []
        if "shell32" in needed_sdk:
            shell32_syms.append("ShellExecuteW, 'ShellExecuteW'")
        if "dlg_folder" in needed_sdk:
            shell32_syms.append(
                "SHBrowseForFolderW, 'SHBrowseForFolderW', "
                "SHGetPathFromIDListW, 'SHGetPathFromIDListW'"
            )
        if shell32_syms:
            libs.append(("shell32", "SHELL32.DLL", ", ".join(shell32_syms)))
        if "dlg_folder" in needed_sdk:
            libs.append(
                (
                    "ole32",
                    "OLE32.DLL",
                    "CoInitializeEx, 'CoInitializeEx', CoTaskMemFree, 'CoTaskMemFree'",
                )
            )
        if "dlg_comdlg" in needed_sdk:
            libs.append(
                (
                    "comdlg32",
                    "COMDLG32.DLL",
                    "GetOpenFileNameW, 'GetOpenFileNameW', "
                    "GetSaveFileNameW, 'GetSaveFileNameW', "
                    "ChooseColorW, 'ChooseColorW'",
                )
            )
        if "ui_fluent" in needed_sdk:
            libs.append(
                ("dwmapi", "DWMAPI.DLL", "DwmSetWindowAttribute, 'DwmSetWindowAttribute'")
            )
        if "net_ws2" in needed_sdk:
            libs.append(
                (
                    "ws2_32",
                    "WS2_32.DLL",
                    "WSAStartup, 'WSAStartup', "
                    "WSACleanup, 'WSACleanup', "
                    "socket, 'socket', "
                    "setsockopt, 'setsockopt', "
                    "bind, 'bind', "
                    "connect, 'connect', "
                    "listen, 'listen', "
                    "accept, 'accept', "
                    "recv, 'recv', "
                    "send, 'send', "
                    "closesocket, 'closesocket', "
                    "htons, 'htons', "
                    "inet_addr, 'inet_addr', "
                    "getaddrinfo, 'getaddrinfo', "
                    "freeaddrinfo, 'freeaddrinfo'",
                )
            )

        with em.in_section("idata"):
            em.directive("section '.idata' import data readable writeable")
            lib_decl = ", ".join(f"{name}, '{dll}'" for name, dll, _ in libs)
            em.raw_line(f"library {lib_decl}")
            for name, _dll, symbols in libs:
                em.raw_line(f"import {name}, {symbols}")

    def _emit_function(
        self,
        em: AsmEmitter,
        fn: IRFunction,
        fn_map: dict[str, IRFunction],
        td_pool: _TypeDescPool,
        filename: str,
    ) -> None:
        slots: dict[str, int] = {
            tmp.name: (idx + 1) * 8 for idx, tmp in enumerate(fn.locals)
        }
        locals_bytes = len(fn.locals) * 8
        exc_offsets: dict[str, int] = {}
        for blk in fn.blocks:
            for instr in blk.instrs:
                if isinstance(instr, TryPush) and instr.frame_id not in exc_offsets:
                    locals_bytes += 56
                    exc_offsets[instr.frame_id] = locals_bytes
        max_call_args = max(
            [6]
            + [
                len(instr.args)
                for blk in fn.blocks
                for instr in blk.instrs
                if isinstance(instr, (Call, SdkCall, NativeCall, VirtualCall))
            ]
        )
        out_area = _align16(max_call_args * 8)
        frame_size = _align16(locals_bytes + out_area)

        em.blank()
        em.comment(f"def {fn.name} -> {format_type(fn.return_type)}")
        em.label(_mangle_fn(fn.name))
        with em.span(fn.span), em.indented():
            em.emit("push", "rbp")
            em.emit("mov", "rbp", "rsp")
            if frame_size >= 4096:
                self._emit_stack_probe(em, frame_size)
            elif frame_size > 0:
                em.emit("sub", "rsp", str(frame_size))

            for idx, param in enumerate(fn.params):
                off = slots[param.name]
                if idx < 4:
                    if isinstance(param.ty, FloatType):
                        em.emit("movq", f"[rbp - {off}]", _WIN64_FLT_REGS[idx])
                    else:
                        em.emit("mov", f"[rbp - {off}]", _WIN64_INT_REGS[idx])
                else:
                    caller_off = 48 + (idx - 4) * 8
                    em.emit("mov", "rax", f"[rbp + {caller_off}]")
                    em.emit("mov", f"[rbp - {off}]", "rax")

        for blk in fn.blocks:
            self._emit_block(em, blk, slots, exc_offsets, fn, fn_map, td_pool, filename)

    def _emit_stack_probe(self, em: AsmEmitter, frame_size: int) -> None:
        loop_lbl = em.make_label("stkprobe")
        em.emit("mov", "r10", "rsp")
        em.emit("mov", "r11", str(frame_size))
        em.label(loop_lbl)
        em.emit("sub", "r10", "4096")
        em.emit("sub", "r11", "4096")
        em.emit("cmp", "dword [r10]", "0")
        em.emit("cmp", "r11", "4096")
        em.emit("ja", loop_lbl)
        em.emit("sub", "rsp", str(frame_size))
        em.emit("cmp", "dword [rsp]", "0")

    def _load_int_reg(self, em: AsmEmitter, reg: str, op: Operand, slots: dict[str, int]) -> None:
        if isinstance(op, Temp):
            em.emit("mov", reg, f"[rbp - {slots[op.name]}]")
        elif isinstance(op, ConstInt):
            if op.value == 0:
                reg32 = {
                    "rax": "eax",
                    "rcx": "ecx",
                    "rdx": "edx",
                    "r8": "r8d",
                    "r9": "r9d",
                }.get(reg, reg)
                em.emit("xor", reg32, reg32) if reg32 != reg else em.emit("mov", reg, "0")
            else:
                em.emit("mov", reg, str(op.value))
        elif isinstance(op, ConstBool):
            em.emit("mov", reg, "1" if op.value else "0")
        elif isinstance(op, ConstStr | ConstBytes):
            em.emit("mov", reg, op.label)
        elif isinstance(op, ConstFloat):
            em.emit("mov", reg, f"[{op.label}]")
        else:
            em.emit("xor", "eax", "eax") if reg == "rax" else em.emit("mov", reg, "0")

    def _load_flt_reg(self, em: AsmEmitter, xmm: str, op: Operand, slots: dict[str, int]) -> None:
        if isinstance(op, Temp):
            em.emit("movsd", xmm, f"[rbp - {slots[op.name]}]")
        elif isinstance(op, ConstFloat):
            em.emit("movsd", xmm, f"[{op.label}]")
        else:
            self._load_int_reg(em, "rax", op, slots)
            em.emit("cvtsi2sd", xmm, "rax")

    def _store_slot(self, em: AsmEmitter, dst: Temp, reg: str, slots: dict[str, int]) -> None:
        em.emit("mov", f"[rbp - {slots[dst.name]}]", reg)

    def _emit_block(
        self,
        em: AsmEmitter,
        blk: BasicBlock,
        slots: dict[str, int],
        exc_offsets: dict[str, int],
        fn: IRFunction,
        fn_map: dict[str, IRFunction],
        td_pool: _TypeDescPool,
        filename: str,
    ) -> None:
        em.label(blk.label)
        with em.indented():
            for instr in blk.instrs:
                with em.span(instr.span):
                    self._emit_instr(em, instr, slots, exc_offsets, fn_map, td_pool, filename)
            with em.span(blk.terminator.span):
                self._emit_terminator(em, blk.terminator, slots, fn)

    def _emit_terminator(
        self,
        em: AsmEmitter,
        term: Terminator,
        slots: dict[str, int],
        fn: IRFunction,
    ) -> None:
        if isinstance(term, Jump):
            em.emit("jmp", term.target)
        elif isinstance(term, Branch):
            self._load_int_reg(em, "rax", term.cond, slots)
            em.emit("test", "rax", "rax")
            em.emit("jnz", term.then_label)
            em.emit("jmp", term.else_label)
        elif isinstance(term, Return):
            if term.value is not None:
                if isinstance(fn.return_type, FloatType):
                    self._load_flt_reg(em, "xmm0", term.value, slots)
                else:
                    self._load_int_reg(em, "rax", term.value, slots)
            else:
                em.emit("xor", "eax", "eax")
            em.emit("mov", "rsp", "rbp")
            em.emit("pop", "rbp")
            em.emit("ret")

    def _emit_instr(
        self,
        em: AsmEmitter,
        instr: Instr,
        slots: dict[str, int],
        exc_offsets: dict[str, int],
        fn_map: dict[str, IRFunction],
        td_pool: _TypeDescPool,
        filename: str,
    ) -> None:
        if isinstance(instr, Copy):
            self._load_int_reg(em, "rax", instr.src, slots)
            self._store_slot(em, instr.dst, "rax", slots)
        elif isinstance(instr, UnaryOp):
            self._emit_unary(em, instr, slots)
        elif isinstance(instr, BinOp):
            self._emit_binop(em, instr, slots)
        elif isinstance(instr, CmpOp):
            self._emit_cmp(em, instr, slots)
        elif isinstance(instr, Cast):
            self._emit_cast(em, instr, slots)
        elif isinstance(instr, Call):
            self._emit_call(em, instr, slots, fn_map)
        elif isinstance(instr, SdkCall):
            self._emit_sdk_call(em, instr, slots)
        elif isinstance(instr, NativeCall):
            self._emit_native_call(em, instr, slots)
        elif isinstance(instr, Print):
            self._emit_print(em, instr, slots, td_pool, filename)
        elif isinstance(instr, ObjNew):
            em.emit("mov", "rcx", str(instr.size_bytes))
            em.emit("call", "_rt_alloc")
            if instr.vtable_label:
                em.emit("mov", "rcx", instr.vtable_label)
                em.emit("mov", "[rax]", "rcx")
            self._store_slot(em, instr.dst, "rax", slots)
        elif isinstance(instr, FieldGet):
            self._load_int_reg(em, "rcx", instr.obj, slots)
            em.emit("mov", "rax", f"[rcx + {instr.offset}]")
            self._store_slot(em, instr.dst, "rax", slots)
        elif isinstance(instr, FieldSet):
            self._load_int_reg(em, "rcx", instr.obj, slots)
            self._load_int_reg(em, "rax", instr.value, slots)
            em.emit("mov", f"[rcx + {instr.offset}]", "rax")
        elif isinstance(instr, GlobalGet):
            em.emit("mov", "rax", f"qword [_gv_{instr.name}]")
            self._store_slot(em, instr.dst, "rax", slots)
        elif isinstance(instr, GlobalSet):
            self._load_int_reg(em, "rax", instr.src, slots)
            em.emit("mov", f"qword [_gv_{instr.name}]", "rax")
        elif isinstance(instr, ListNew):
            self._emit_list_new(em, instr, slots)
        elif isinstance(instr, ListLen):
            self._load_int_reg(em, "rcx", instr.target, slots)
            em.emit("mov", "rax", "[rcx]")
            self._store_slot(em, instr.dst, "rax", slots)
        elif isinstance(instr, ListGet):
            self._load_int_reg(em, "rcx", instr.target, slots)
            self._load_int_reg(em, "rdx", instr.index, slots)
            em.emit("call", "_rt_list_get")
            self._store_slot(em, instr.dst, "rax", slots)
        elif isinstance(instr, ListSet):
            self._load_int_reg(em, "rcx", instr.target, slots)
            self._load_int_reg(em, "rdx", instr.index, slots)
            self._load_int_reg(em, "r8", instr.value, slots)
            em.emit("call", "_rt_list_set")
        elif isinstance(instr, ListAppend):
            self._load_int_reg(em, "rcx", instr.target, slots)
            self._load_int_reg(em, "rdx", instr.value, slots)
            em.emit("call", "_rt_list_append")
        elif isinstance(instr, ListPop):
            self._load_int_reg(em, "rcx", instr.target, slots)
            if instr.index is not None:
                self._load_int_reg(em, "rdx", instr.index, slots)
                em.emit("mov", "r8", "1")
            else:
                em.emit("xor", "edx", "edx")
                em.emit("xor", "r8d", "r8d")
            em.emit("call", "_rt_list_pop")
            self._store_slot(em, instr.dst, "rax", slots)
        elif isinstance(instr, ListContains):
            kind = {"int": "0", "float": "1", "str": "2"}[instr.elem_kind]
            self._load_int_reg(em, "rcx", instr.target, slots)
            self._load_int_reg(em, "rdx", instr.value, slots)
            em.emit("mov", "r8", kind)
            em.emit("call", "_rt_list_contains")
            self._store_slot(em, instr.dst, "rax", slots)
        elif isinstance(instr, DictNew):
            self._emit_dict_new(em, instr, slots)
        elif isinstance(instr, DictLen):
            self._load_int_reg(em, "rcx", instr.target, slots)
            em.emit("mov", "rcx", "[rcx + 8]")
            em.emit("mov", "rax", "[rcx]")
            self._store_slot(em, instr.dst, "rax", slots)
        elif isinstance(instr, DictGet):
            self._load_int_reg(em, "rcx", instr.target, slots)
            self._load_int_reg(em, "rdx", instr.key, slots)
            em.emit("call", "_rt_dict_get")
            self._store_slot(em, instr.dst, "rax", slots)
        elif isinstance(instr, DictGetDefault):
            self._load_int_reg(em, "rcx", instr.target, slots)
            self._load_int_reg(em, "rdx", instr.key, slots)
            self._load_int_reg(em, "r8", instr.default, slots)
            em.emit("call", "_rt_dict_get_default")
            self._store_slot(em, instr.dst, "rax", slots)
        elif isinstance(instr, DictSet):
            self._load_int_reg(em, "rcx", instr.target, slots)
            self._load_int_reg(em, "rdx", instr.key, slots)
            self._load_int_reg(em, "r8", instr.value, slots)
            em.emit("call", "_rt_dict_set")
        elif isinstance(instr, DictContains):
            self._load_int_reg(em, "rcx", instr.target, slots)
            self._load_int_reg(em, "rdx", instr.key, slots)
            em.emit("call", "_rt_dict_has")
            self._store_slot(em, instr.dst, "rax", slots)
        elif isinstance(instr, DictKeyAt):
            self._load_int_reg(em, "rcx", instr.target, slots)
            self._load_int_reg(em, "rdx", instr.index, slots)
            em.emit("call", "_rt_dict_key_at")
            self._store_slot(em, instr.dst, "rax", slots)
        elif isinstance(instr, StrLen):
            self._load_int_reg(em, "rcx", instr.target, slots)
            em.emit("call", "_rt_str_len_cp")
            self._store_slot(em, instr.dst, "rax", slots)
        elif isinstance(instr, StrIndex):
            self._load_int_reg(em, "rcx", instr.target, slots)
            self._load_int_reg(em, "rdx", instr.index, slots)
            em.emit("call", "_rt_str_index")
            self._store_slot(em, instr.dst, "rax", slots)
        elif isinstance(instr, StrContains):
            self._load_int_reg(em, "rcx", instr.target, slots)
            self._load_int_reg(em, "rdx", instr.needle, slots)
            em.emit("call", "_rt_str_contains")
            self._store_slot(em, instr.dst, "rax", slots)
        elif isinstance(instr, StrMethod):
            self._load_int_reg(em, "rcx", instr.target, slots)
            if instr.arg is not None:
                self._load_int_reg(em, "rdx", instr.arg, slots)
            em.emit("call", f"_rt_str_{instr.method}")
            self._store_slot(em, instr.dst, "rax", slots)
        elif isinstance(instr, (StrSlice, ListSlice)):
            flags = (1 if instr.has_start else 0) | (2 if instr.has_stop else 0)
            self._load_int_reg(em, "rcx", instr.target, slots)
            self._load_int_reg(em, "rdx", instr.start, slots)
            self._load_int_reg(em, "r8", instr.stop, slots)
            self._load_int_reg(em, "r9", instr.step, slots)
            em.emit("mov", "qword [rsp + 32]", str(flags))
            helper = "_rt_str_slice" if isinstance(instr, StrSlice) else "_rt_list_slice"
            em.emit("call", helper)
            self._store_slot(em, instr.dst, "rax", slots)
        elif isinstance(instr, StrFind):
            self._load_int_reg(em, "rcx", instr.target, slots)
            self._load_int_reg(em, "rdx", instr.sub, slots)
            em.emit("call", "_rt_str_find")
            self._store_slot(em, instr.dst, "rax", slots)
        elif isinstance(instr, StrReplace):
            self._load_int_reg(em, "rcx", instr.target, slots)
            self._load_int_reg(em, "rdx", instr.old, slots)
            self._load_int_reg(em, "r8", instr.new, slots)
            em.emit("call", "_rt_str_replace")
            self._store_slot(em, instr.dst, "rax", slots)
        elif isinstance(instr, StrSplit):
            self._load_int_reg(em, "rcx", instr.target, slots)
            self._load_int_reg(em, "rdx", instr.sep, slots)
            em.emit("call", "_rt_str_split")
            self._store_slot(em, instr.dst, "rax", slots)
        elif isinstance(instr, StrJoin):
            self._load_int_reg(em, "rcx", instr.sep, slots)
            self._load_int_reg(em, "rdx", instr.items, slots)
            em.emit("call", "_rt_str_join")
            self._store_slot(em, instr.dst, "rax", slots)
        elif isinstance(instr, ListClear):
            self._load_int_reg(em, "rcx", instr.target, slots)
            em.emit("mov", "qword [rcx]", "0")
        elif isinstance(instr, ListReverse):
            self._load_int_reg(em, "rcx", instr.target, slots)
            em.emit("call", "_rt_list_reverse")
        elif isinstance(instr, ListCopy):
            self._load_int_reg(em, "rcx", instr.target, slots)
            em.emit("call", "_rt_list_copy")
            self._store_slot(em, instr.dst, "rax", slots)
        elif isinstance(instr, ListExtend):
            self._load_int_reg(em, "rcx", instr.target, slots)
            self._load_int_reg(em, "rdx", instr.other, slots)
            em.emit("call", "_rt_list_extend")
        elif isinstance(instr, DictKeys):
            self._load_int_reg(em, "rcx", instr.target, slots)
            em.emit("call", "_rt_dict_keys")
            self._store_slot(em, instr.dst, "rax", slots)
        elif isinstance(instr, DictValues):
            self._load_int_reg(em, "rcx", instr.target, slots)
            em.emit("call", "_rt_dict_values")
            self._store_slot(em, instr.dst, "rax", slots)
        elif isinstance(instr, TupleNew):
            size_bytes = max(8, (len(instr.items) + 1) * 8)
            em.emit("mov", "rcx", str(size_bytes))
            em.emit("call", "_rt_alloc")
            em.emit("mov", "qword [rax]", str(len(instr.items)))
            self._store_slot(em, instr.dst, "rax", slots)
            for idx, item in enumerate(instr.items):
                self._load_int_reg(em, "rax", item, slots)
                self._load_int_reg(em, "rcx", instr.dst, slots)
                em.emit("mov", f"[rcx + {8 + idx * 8}]", "rax")
        elif isinstance(instr, TupleGet):
            self._load_int_reg(em, "rcx", instr.target, slots)
            em.emit("mov", "rax", f"[rcx + {8 + instr.index * 8}]")
            self._store_slot(em, instr.dst, "rax", slots)
        elif isinstance(instr, TupleGetDyn):
            self._load_int_reg(em, "rcx", instr.target, slots)
            self._load_int_reg(em, "rdx", instr.index, slots)
            em.emit("call", "_rt_tuple_get_dyn")
            self._store_slot(em, instr.dst, "rax", slots)
        elif isinstance(instr, SetNew):
            key_kind = (
                "0"
                if isinstance(
                    instr.elem_type,
                    (
                        StrType,
                        BytesType,
                        TupleType,
                        ClassType,
                        OptionalType,
                        ListType,
                        AnyType,
                        FloatType,
                    ),
                )
                else "1"
            )
            em.emit("mov", "rcx", key_kind)
            em.emit("call", "_rt_dict_new")
            self._store_slot(em, instr.dst, "rax", slots)
            for item in instr.items:
                self._load_int_reg(em, "rcx", instr.dst, slots)
                self._load_int_reg(em, "rdx", item, slots)
                em.emit("mov", "r8", "1")
                em.emit("call", "_rt_dict_set")
        elif isinstance(instr, SetAdd):
            self._load_int_reg(em, "rcx", instr.target, slots)
            self._load_int_reg(em, "rdx", instr.value, slots)
            em.emit("mov", "r8", "1")
            em.emit("call", "_rt_dict_set")
        elif isinstance(instr, SetRemove):
            self._load_int_reg(em, "rcx", instr.target, slots)
            self._load_int_reg(em, "rdx", instr.value, slots)
            em.emit("mov", "r8", "1" if instr.raise_if_missing else "0")
            em.emit("call", "_rt_dict_remove")
        elif isinstance(instr, TryPush):
            off = exc_offsets[instr.frame_id]
            em.emit("lea", "rax", f"[rbp - {off}]")
            em.emit("mov", "rcx", "[_rt_exc_handler]")
            em.emit("mov", "[rax]", "rcx")
            em.emit("mov", "[rax + 8]", "rsp")
            em.emit("mov", "[rax + 16]", "rbp")
            em.emit("mov", "rcx", instr.catch_label)
            em.emit("mov", "[rax + 24]", "rcx")
            em.emit("mov", "qword [rax + 32]", "0")
            em.emit("mov", "qword [rax + 40]", "0")
            em.emit("mov", "qword [rax + 48]", "0")
            em.emit("mov", "[_rt_exc_handler]", "rax")
        elif isinstance(instr, TryPop):
            off = exc_offsets[instr.frame_id]
            em.emit("lea", "rax", f"[rbp - {off}]")
            em.emit("mov", "rcx", "[rax]")
            em.emit("mov", "[_rt_exc_handler]", "rcx")
        elif isinstance(instr, GetExcCode):
            off = exc_offsets[instr.frame_id]
            em.emit("mov", "rax", f"[rbp - {off} + 32]")
            self._store_slot(em, instr.dst, "rax", slots)
        elif isinstance(instr, RaiseExc):
            self._load_int_reg(em, "rcx", instr.msg, slots)
            if isinstance(instr.code, int):
                em.emit("mov", "rdx", str(instr.code))
            else:
                self._load_int_reg(em, "rdx", instr.code, slots)
            if instr.exc_obj is not None:
                self._load_int_reg(em, "r8", instr.exc_obj, slots)
                em.emit("call", "_rt_raise_exc_obj")
            else:
                em.emit("call", "_rt_write_err_exit")
        elif isinstance(instr, ReraiseExc):
            off = exc_offsets[instr.frame_id]
            em.emit("mov", "rcx", f"[rbp - {off} + 40]")
            em.emit("mov", "rdx", f"[rbp - {off} + 32]")
            em.emit("mov", "r8", f"[rbp - {off} + 48]")
            em.emit("call", "_rt_raise_exc_obj")
        elif isinstance(instr, GetExcMsg):
            off = exc_offsets[instr.frame_id]
            em.emit("mov", "rcx", f"[rbp - {off} + 40]")
            em.emit("call", "_rt_exc_msg_str")
            self._store_slot(em, instr.dst, "rax", slots)
        elif isinstance(instr, GetExcObj):
            off = exc_offsets[instr.frame_id]
            ok_lbl = em.make_label("exo_ok")
            em.emit("mov", "rax", f"[rbp - {off} + 48]")
            em.emit("test", "rax", "rax")
            em.emit("jnz", ok_lbl)
            em.emit("mov", "rcx", f"[rbp - {off} + 40]")
            em.emit("mov", "rdx", f"[rbp - {off} + 32]")
            em.emit("call", "_rt_exc_from_raw")
            em.emit("mov", f"[rbp - {off} + 48]", "rax")
            em.label(ok_lbl)
            self._store_slot(em, instr.dst, "rax", slots)
        elif isinstance(instr, ExcNew):
            if isinstance(instr.code, int):
                em.emit("mov", "rcx", str(instr.code))
            else:
                self._load_int_reg(em, "rcx", instr.code, slots)
            self._load_int_reg(em, "rdx", instr.msg, slots)
            if instr.args is not None:
                self._load_int_reg(em, "r8", instr.args, slots)
            else:
                em.emit("xor", "r8d", "r8d")
            em.emit("call", "_rt_exc_new")
            self._store_slot(em, instr.dst, "rax", slots)
        elif isinstance(instr, ExcGetField):
            self._load_int_reg(em, "rax", instr.obj, slots)
            em.emit("mov", "rax", f"[rax + {instr.offset}]")
            self._store_slot(em, instr.dst, "rax", slots)
        elif isinstance(instr, ExcSetField):
            self._load_int_reg(em, "rcx", instr.obj, slots)
            self._load_int_reg(em, "rdx", instr.value, slots)
            em.emit("mov", f"[rcx + {instr.offset}]", "rdx")
        elif isinstance(instr, DictClear):
            self._load_int_reg(em, "rcx", instr.target, slots)
            em.emit("call", "_rt_dict_clear")
        elif isinstance(instr, DictPop):
            self._load_int_reg(em, "rcx", instr.target, slots)
            self._load_int_reg(em, "rdx", instr.key, slots)
            if instr.default is not None:
                self._load_int_reg(em, "r8", instr.default, slots)
                em.emit("mov", "r9", "1")
            else:
                em.emit("xor", "r8d", "r8d")
                em.emit("xor", "r9d", "r9d")
            em.emit("call", "_rt_dict_pop")
            self._store_slot(em, instr.dst, "rax", slots)
        elif isinstance(instr, DictItems):
            self._load_int_reg(em, "rcx", instr.target, slots)
            em.emit("call", "_rt_dict_items")
            self._store_slot(em, instr.dst, "rax", slots)
        elif isinstance(instr, ListSort):
            kind = {"int": "0", "float": "1", "str": "2"}[instr.elem_kind]
            self._load_int_reg(em, "rcx", instr.target, slots)
            em.emit("mov", "rdx", kind)
            self._load_int_reg(em, "r8", instr.reverse, slots)
            em.emit("call", "_rt_list_sort")
        elif isinstance(instr, FileOpen):
            self._load_int_reg(em, "rcx", instr.path, slots)
            self._load_int_reg(em, "rdx", instr.mode, slots)
            em.emit("call", "_rt_file_open")
            self._store_slot(em, instr.dst, "rax", slots)
        elif isinstance(instr, FileRead):
            self._load_int_reg(em, "rcx", instr.target, slots)
            em.emit("call", "_rt_file_read")
            self._store_slot(em, instr.dst, "rax", slots)
        elif isinstance(instr, FileReadLines):
            self._load_int_reg(em, "rcx", instr.target, slots)
            em.emit("call", "_rt_file_readlines")
            self._store_slot(em, instr.dst, "rax", slots)
        elif isinstance(instr, FileWrite):
            self._load_int_reg(em, "rcx", instr.target, slots)
            self._load_int_reg(em, "rdx", instr.data, slots)
            em.emit("call", "_rt_file_write")
            self._store_slot(em, instr.dst, "rax", slots)
        elif isinstance(instr, FileClose):
            self._load_int_reg(em, "rcx", instr.target, slots)
            em.emit("call", "_rt_file_close")
        elif isinstance(instr, BytesLen):
            self._load_int_reg(em, "rcx", instr.target, slots)
            em.emit("mov", "rax", "[rcx]")
            self._store_slot(em, instr.dst, "rax", slots)
        elif isinstance(instr, BytesGet):
            self._load_int_reg(em, "rcx", instr.target, slots)
            self._load_int_reg(em, "rdx", instr.index, slots)
            em.emit("call", "_rt_bytes_get")
            self._store_slot(em, instr.dst, "rax", slots)
        elif isinstance(instr, BytesSlice):
            flags = (1 if instr.has_start else 0) | (2 if instr.has_stop else 0)
            self._load_int_reg(em, "rcx", instr.target, slots)
            self._load_int_reg(em, "rdx", instr.start, slots)
            self._load_int_reg(em, "r8", instr.stop, slots)
            self._load_int_reg(em, "r9", instr.step, slots)
            em.emit("mov", "qword [rsp + 32]", str(flags))
            em.emit("call", "_rt_bytes_slice")
            self._store_slot(em, instr.dst, "rax", slots)
        elif isinstance(instr, FileReadBytes):
            self._load_int_reg(em, "rcx", instr.target, slots)
            if instr.size is not None:
                self._load_int_reg(em, "rdx", instr.size, slots)
                em.emit("call", "_rt_file_read_bytes_n")
            else:
                em.emit("call", "_rt_file_read_bytes")
            self._store_slot(em, instr.dst, "rax", slots)
        elif isinstance(instr, FileWriteBytes):
            self._load_int_reg(em, "rcx", instr.target, slots)
            self._load_int_reg(em, "rdx", instr.data, slots)
            em.emit("call", "_rt_file_write_bytes")
            self._store_slot(em, instr.dst, "rax", slots)
        elif isinstance(instr, FileSeek):
            self._load_int_reg(em, "rcx", instr.target, slots)
            self._load_int_reg(em, "rdx", instr.offset, slots)
            self._load_int_reg(em, "r8", instr.whence, slots)
            em.emit("call", "_rt_file_seek")
            self._store_slot(em, instr.dst, "rax", slots)
        elif isinstance(instr, OptNone):
            em.emit("mov", f"qword [rbp - {slots[instr.dst.name]}]", "0")
        elif isinstance(instr, OptWrap):
            em.emit("mov", "ecx", "8")
            em.emit("call", "_rt_alloc")
            if isinstance(operand_type(instr.value), FloatType):
                self._load_flt_reg(em, "xmm0", instr.value, slots)
                em.emit("movq", "[rax]", "xmm0")
            else:
                self._load_int_reg(em, "rcx", instr.value, slots)
                em.emit("mov", "[rax]", "rcx")
            self._store_slot(em, instr.dst, "rax", slots)
        elif isinstance(instr, OptUnwrap):
            ok_lbl = f".opt_ok_{instr.dst.name}"
            self._load_int_reg(em, "rcx", instr.target, slots)
            em.emit("test", "rcx", "rcx")
            em.emit("jnz", ok_lbl)
            em.emit("mov", "rcx", "_rt_err_none")
            em.emit("mov", "rdx", "7")
            em.emit("call", "_rt_write_err_exit")
            em.raw_line(f"{ok_lbl}:")
            if isinstance(instr.dst.ty, FloatType):
                em.emit("movsd", "xmm0", "[rcx]")
                em.emit("movq", f"[rbp - {slots[instr.dst.name]}]", "xmm0")
            else:
                em.emit("mov", "rax", "[rcx]")
                self._store_slot(em, instr.dst, "rax", slots)
        elif isinstance(instr, OptIsNone):
            self._load_int_reg(em, "rcx", instr.target, slots)
            em.emit("test", "rcx", "rcx")
            em.emit("setnz" if instr.negate else "setz", "al")
            em.emit("movzx", "eax", "al")
            self._store_slot(em, instr.dst, "rax", slots)
        elif isinstance(instr, DynBox):
            em.emit("mov", "rcx", str(instr.tag))
            if isinstance(operand_type(instr.value), FloatType):
                self._load_flt_reg(em, "xmm0", instr.value, slots)
                em.emit("movq", "rdx", "xmm0")
            else:
                self._load_int_reg(em, "rdx", instr.value, slots)
            em.emit("call", "_rt_dyn_box")
            self._store_slot(em, instr.dst, "rax", slots)
        elif isinstance(instr, DynTag):
            self._load_int_reg(em, "rcx", instr.target, slots)
            em.emit("call", "_rt_dyn_tag")
            self._store_slot(em, instr.dst, "rax", slots)
        elif isinstance(instr, DynUnbox):
            self._load_int_reg(em, "rcx", instr.target, slots)
            if instr.tag == DYN_FLOAT:
                em.emit("call", "_rt_dyn_unbox_float")
                em.emit("movq", f"[rbp - {slots[instr.dst.name]}]", "xmm0")
            elif instr.tag in (DYN_INT, DYN_BOOL):
                em.emit("call", "_rt_dyn_unbox_int")
                if instr.tag == DYN_BOOL:
                    em.emit("test", "rax", "rax")
                    em.emit("setne", "al")
                    em.emit("movzx", "eax", "al")
                self._store_slot(em, instr.dst, "rax", slots)
            else:
                em.emit("mov", "rdx", str(instr.tag))
                em.emit("call", "_rt_dyn_unbox_ptr")
                self._store_slot(em, instr.dst, "rax", slots)
        elif isinstance(instr, DynTruth):
            self._load_int_reg(em, "rcx", instr.target, slots)
            em.emit("call", "_rt_dyn_truth")
            self._store_slot(em, instr.dst, "rax", slots)
        elif isinstance(instr, DynToStr):
            self._load_int_reg(em, "rcx", instr.target, slots)
            em.emit("call", "_rt_dyn_to_str")
            self._store_slot(em, instr.dst, "rax", slots)
        elif isinstance(instr, DynEq):
            self._load_int_reg(em, "rcx", instr.left, slots)
            self._load_int_reg(em, "rdx", instr.right, slots)
            em.emit("call", "_rt_dyn_eq")
            if instr.negate:
                em.emit("xor", "eax", "1")
            self._store_slot(em, instr.dst, "rax", slots)
        elif isinstance(instr, DynBinOp):
            self._load_int_reg(em, "rcx", instr.left, slots)
            self._load_int_reg(em, "rdx", instr.right, slots)
            helper = {
                "+": "_rt_dyn_add",
                "-": "_rt_dyn_sub",
                "*": "_rt_dyn_mul",
                "/": "_rt_dyn_div",
            }[instr.op]
            em.emit("call", helper)
            self._store_slot(em, instr.dst, "rax", slots)
        elif isinstance(instr, DynUnary):
            self._load_int_reg(em, "rcx", instr.target, slots)
            em.emit("mov", "rdx", "1" if instr.op == "neg" else "0")
            em.emit("call", "_rt_dyn_neg")
            self._store_slot(em, instr.dst, "rax", slots)
        elif isinstance(instr, DynCmp):
            self._load_int_reg(em, "rcx", instr.left, slots)
            self._load_int_reg(em, "rdx", instr.right, slots)
            em.emit("call", "_rt_dyn_cmp_order")
            if instr.op == "<":
                em.emit("cmp", "rax", "-1")
                em.emit("sete", "al")
                em.emit("movzx", "eax", "al")
            elif instr.op == "<=":
                em.emit("cmp", "rax", "0")
                em.emit("setle", "al")
                em.emit("movzx", "eax", "al")
            elif instr.op == ">":
                em.emit("cmp", "rax", "1")
                em.emit("sete", "al")
                em.emit("movzx", "eax", "al")
            else:
                em.emit("cmp", "rax", "1")
                em.emit("sete", "cl")
                em.emit("test", "rax", "rax")
                em.emit("setz", "dl")
                em.emit("or", "cl", "dl")
                em.emit("movzx", "eax", "cl")
            self._store_slot(em, instr.dst, "rax", slots)
        elif isinstance(instr, DynLen):
            self._load_int_reg(em, "rcx", instr.target, slots)
            em.emit("call", "_rt_dyn_len")
            self._store_slot(em, instr.dst, "rax", slots)
        elif isinstance(instr, DynGetItem):
            self._load_int_reg(em, "rcx", instr.target, slots)
            self._load_int_reg(em, "rdx", instr.key, slots)
            em.emit("call", "_rt_dyn_getitem")
            self._store_slot(em, instr.dst, "rax", slots)
        elif isinstance(instr, DynSetItem):
            self._load_int_reg(em, "rcx", instr.target, slots)
            self._load_int_reg(em, "rdx", instr.key, slots)
            self._load_int_reg(em, "r8", instr.value, slots)
            em.emit("call", "_rt_dyn_setitem")
        elif isinstance(instr, DynContains):
            self._load_int_reg(em, "rcx", instr.target, slots)
            self._load_int_reg(em, "rdx", instr.item, slots)
            em.emit("call", "_rt_dyn_contains")
            self._store_slot(em, instr.dst, "rax", slots)
        elif isinstance(instr, VtableIs):
            yes_lbl = em.make_label("vt_yes")
            end_lbl = em.make_label("vt_end")
            self._load_int_reg(em, "rax", instr.obj, slots)
            em.emit("xor", "edx", "edx")
            em.emit("test", "rax", "rax")
            em.emit("jz", end_lbl)
            em.emit("mov", "rax", "[rax]")
            for vlbl in instr.vtable_labels:
                em.emit("mov", "rcx", vlbl)
                em.emit("cmp", "rax", "rcx")
                em.emit("je", yes_lbl)
            em.emit("jmp", end_lbl)
            em.label(yes_lbl)
            em.emit("mov", "edx", "1")
            em.label(end_lbl)
            self._store_slot(em, instr.dst, "rdx", slots)
        elif isinstance(instr, VirtualCall):
            self._emit_virtual_call(em, instr, slots)

    def _emit_unary(self, em: AsmEmitter, instr: UnaryOp, slots: dict[str, int]) -> None:
        if instr.op == "flt_abs":
            self._load_flt_reg(em, "xmm0", instr.operand, slots)
            em.emit("movq", "rax", "xmm0")
            em.emit("mov", "rcx", "07FFFFFFFFFFFFFFFh")
            em.emit("and", "rax", "rcx")
            self._store_slot(em, instr.dst, "rax", slots)
        elif instr.op == "neg":
            if isinstance(instr.dst.ty, FloatType):
                self._load_flt_reg(em, "xmm0", instr.operand, slots)
                em.emit("movq", "rax", "xmm0")
                em.emit("mov", "rcx", "08000000000000000h")
                em.emit("xor", "rax", "rcx")
                self._store_slot(em, instr.dst, "rax", slots)
            else:
                self._load_int_reg(em, "rax", instr.operand, slots)
                em.emit("neg", "rax")
                self._store_slot(em, instr.dst, "rax", slots)
        elif instr.op == "pos":
            self._load_int_reg(em, "rax", instr.operand, slots)
            self._store_slot(em, instr.dst, "rax", slots)
        elif instr.op == "not":
            self._load_int_reg(em, "rax", instr.operand, slots)
            em.emit("test", "rax", "rax")
            em.emit("setz", "al")
            em.emit("movzx", "eax", "al")
            self._store_slot(em, instr.dst, "rax", slots)
        elif instr.op == "bitnot":
            self._load_int_reg(em, "rax", instr.operand, slots)
            em.emit("not", "rax")
            self._store_slot(em, instr.dst, "rax", slots)

    def _emit_binop(self, em: AsmEmitter, instr: BinOp, slots: dict[str, int]) -> None:
        if instr.op == "concat":
            self._load_int_reg(em, "rcx", instr.left, slots)
            self._load_int_reg(em, "rdx", instr.right, slots)
            em.emit("call", "_rt_str_concat")
            self._store_slot(em, instr.dst, "rax", slots)
            return
        if instr.op == "bytes_concat":
            self._load_int_reg(em, "rcx", instr.left, slots)
            self._load_int_reg(em, "rdx", instr.right, slots)
            em.emit("call", "_rt_bytes_concat")
            self._store_slot(em, instr.dst, "rax", slots)
            return
        if instr.op == "str_mul":
            self._load_int_reg(em, "rcx", instr.left, slots)
            self._load_int_reg(em, "rdx", instr.right, slots)
            em.emit("call", "_rt_str_mul")
            self._store_slot(em, instr.dst, "rax", slots)
            return
        if isinstance(instr.dst.ty, FloatType):
            self._load_flt_reg(em, "xmm0", instr.left, slots)
            self._load_flt_reg(em, "xmm1", instr.right, slots)
            if instr.op in ("+", "-", "*", "/"):
                op_map = {"+": "addsd", "-": "subsd", "*": "mulsd", "/": "divsd"}
                if instr.op == "/":
                    ok_lbl = em.make_label("fdiv_ok")
                    em.emit("ucomisd", "xmm1", "[_rt_flt_zero]")
                    em.emit("jne", ok_lbl)
                    em.emit("jp", ok_lbl)
                    em.emit("mov", "rcx", "_rt_err_div0")
                    em.emit("mov", "rdx", "3")
                    em.emit("call", "_rt_write_err_exit")
                    em.label(ok_lbl)
                em.emit(op_map[instr.op], "xmm0", "xmm1")
                em.emit("movq", f"[rbp - {slots[instr.dst.name]}]", "xmm0")
                return
            if instr.op in ("//", "%"):
                ok_lbl = em.make_label("ffdiv_ok")
                em.emit("ucomisd", "xmm1", "[_rt_flt_zero]")
                em.emit("jne", ok_lbl)
                em.emit("jp", ok_lbl)
                em.emit("mov", "rcx", "_rt_err_div0")
                em.emit("mov", "rdx", "3")
                em.emit("call", "_rt_write_err_exit")
                em.label(ok_lbl)
                em.emit("movsd", "xmm2", "xmm0")
                em.emit("divsd", "xmm2", "xmm1")
                # Pure SSE2 + x87 floor-to-double (avoids SSE4.1 `roundsd` and int64 overflow).
                em.emit("sub", "rsp", "16")
                em.emit("movq", "[rsp]", "xmm2")
                em.emit("fnstcw", "word [rsp + 8]")
                em.emit("mov", "ax", "word [rsp + 8]")
                em.emit("and", "ax", "0F3FFh")
                em.emit("or", "ax", "00400h")
                em.emit("mov", "word [rsp + 10]", "ax")
                em.emit("fldcw", "word [rsp + 10]")
                em.emit("fld", "qword [rsp]")
                em.emit("frndint")
                em.emit("fstp", "qword [rsp]")
                em.emit("fldcw", "word [rsp + 8]")
                em.emit("movsd", "xmm2", "[rsp]")
                em.emit("add", "rsp", "16")
                if instr.op == "//":
                    em.emit("movq", f"[rbp - {slots[instr.dst.name]}]", "xmm2")
                else:
                    em.emit("mulsd", "xmm2", "xmm1")
                    em.emit("subsd", "xmm0", "xmm2")
                    em.emit("movq", f"[rbp - {slots[instr.dst.name]}]", "xmm0")
                return
            if instr.op == "**":
                em.emit("call", "_rt_math_pow")
                em.emit("movq", f"[rbp - {slots[instr.dst.name]}]", "xmm0")
                return

        if instr.op == "**":
            self._load_int_reg(em, "rcx", instr.left, slots)
            self._load_int_reg(em, "rdx", instr.right, slots)
            em.emit("call", "_rt_int_pow")
            self._store_slot(em, instr.dst, "rax", slots)
            return

        if instr.op in ("//", "%"):
            self._emit_int_floordiv(em, instr, slots)
            return

        if instr.op in ("<<", ">>"):
            self._emit_int_shift(em, instr, slots)
            return

        self._load_int_reg(em, "rax", instr.left, slots)
        self._load_int_reg(em, "rcx", instr.right, slots)
        int_ops = {
            "+": ("add", "rax", "rcx"),
            "-": ("sub", "rax", "rcx"),
            "*": ("imul", "rax", "rcx"),
            "&": ("and", "rax", "rcx"),
            "|": ("or", "rax", "rcx"),
            "^": ("xor", "rax", "rcx"),
        }
        mnemonic, lhs_reg, rhs_reg = int_ops[instr.op]
        em.emit(mnemonic, lhs_reg, rhs_reg)
        self._store_slot(em, instr.dst, "rax", slots)

    def _emit_int_shift(self, em: AsmEmitter, instr: BinOp, slots: dict[str, int]) -> None:
        ok_lbl = em.make_label("sh_ok")
        norm_lbl = em.make_label("sh_norm")
        done_lbl = em.make_label("sh_done")
        self._load_int_reg(em, "rax", instr.left, slots)
        self._load_int_reg(em, "rcx", instr.right, slots)
        em.emit("test", "rcx", "rcx")
        em.emit("jns", ok_lbl)
        em.emit("mov", "rcx", "_rt_err_neg_shift")
        em.emit("mov", "rdx", "7")
        em.emit("call", "_rt_write_err_exit")
        em.label(ok_lbl)
        em.emit("cmp", "rcx", "64")
        em.emit("jb", norm_lbl)
        if instr.op == "<<":
            em.emit("xor", "eax", "eax")
        else:
            em.emit("sar", "rax", "63")
        em.emit("jmp", done_lbl)
        em.label(norm_lbl)
        em.emit("shl" if instr.op == "<<" else "sar", "rax", "cl")
        em.label(done_lbl)
        self._store_slot(em, instr.dst, "rax", slots)

    def _emit_int_floordiv(self, em: AsmEmitter, instr: BinOp, slots: dict[str, int]) -> None:
        div_ok = em.make_label("div_ok")
        ovf_ok = em.make_label("ovf_ok")
        adj_done = em.make_label("adj_done")
        self._load_int_reg(em, "rax", instr.left, slots)
        self._load_int_reg(em, "rcx", instr.right, slots)
        em.emit("test", "rcx", "rcx")
        em.emit("jnz", div_ok)
        em.emit("mov", "rcx", "_rt_err_div0")
        em.emit("mov", "rdx", "3")
        em.emit("call", "_rt_write_err_exit")
        em.label(div_ok)
        em.emit("cmp", "rcx", "-1")
        em.emit("jne", ovf_ok)
        em.emit("mov", "r8", "08000000000000000h")
        em.emit("cmp", "rax", "r8")
        em.emit("jne", ovf_ok)
        em.emit("mov", "rcx", "_rt_err_ovf")
        em.emit("mov", "rdx", "2")
        em.emit("call", "_rt_write_err_exit")
        em.label(ovf_ok)
        em.emit("cqo")
        em.emit("idiv", "rcx")
        em.emit("test", "rdx", "rdx")
        em.emit("jz", adj_done)
        em.emit("mov", "r8", "rdx")
        em.emit("xor", "r8", "rcx")
        em.emit("jns", adj_done)
        em.emit("dec", "rax")
        em.emit("add", "rdx", "rcx")
        em.label(adj_done)
        self._store_slot(em, instr.dst, "rax" if instr.op == "//" else "rdx", slots)

    def _emit_cmp(self, em: AsmEmitter, instr: CmpOp, slots: dict[str, int]) -> None:
        if instr.cmp_kind == "str":
            self._load_int_reg(em, "rcx", instr.left, slots)
            self._load_int_reg(em, "rdx", instr.right, slots)
            if instr.op in ("==", "!="):
                em.emit("call", "FasmStrCmp")
                if instr.op == "!=":
                    em.emit("xor", "eax", "1")
                self._store_slot(em, instr.dst, "rax", slots)
                return
            em.emit("call", "_rt_str_cmp_order")
            em.emit("cmp", "rax", "0")
            em.emit(_INT_SETCC[instr.op], "al")
            em.emit("movzx", "eax", "al")
            self._store_slot(em, instr.dst, "rax", slots)
            return

        if instr.cmp_kind == "bytes":
            self._load_int_reg(em, "rcx", instr.left, slots)
            self._load_int_reg(em, "rdx", instr.right, slots)
            em.emit("call", "_rt_bytes_cmp")
            if instr.op == "!=":
                em.emit("xor", "eax", "1")
            self._store_slot(em, instr.dst, "rax", slots)
            return
        if instr.cmp_kind == "float":
            if instr.op in ("<", "<="):
                self._load_flt_reg(em, "xmm0", instr.right, slots)
                self._load_flt_reg(em, "xmm1", instr.left, slots)
            else:
                self._load_flt_reg(em, "xmm0", instr.left, slots)
                self._load_flt_reg(em, "xmm1", instr.right, slots)
            em.emit("ucomisd", "xmm0", "xmm1")
            if instr.op == "!=":
                em.emit("setne", "al")
                em.emit("setp", "cl")
                em.emit("or", "al", "cl")
            elif instr.op in ("==", "<", "<=", ">", ">="):
                em.emit(_FLT_SETCC[instr.op], "al")
                em.emit("setnp", "cl")
                em.emit("and", "al", "cl")
            em.emit("movzx", "eax", "al")
            self._store_slot(em, instr.dst, "rax", slots)
            return

        self._load_int_reg(em, "rax", instr.left, slots)
        self._load_int_reg(em, "rcx", instr.right, slots)
        em.emit("cmp", "rax", "rcx")
        em.emit(_INT_SETCC[instr.op], "al")
        em.emit("movzx", "eax", "al")
        self._store_slot(em, instr.dst, "rax", slots)

    def _emit_cast(self, em: AsmEmitter, instr: Cast, slots: dict[str, int]) -> None:
        src_ty = operand_type(instr.operand)
        if isinstance(instr.target, FloatType):
            self._load_int_reg(em, "rax", instr.operand, slots)
            em.emit("cvtsi2sd", "xmm0", "rax")
            em.emit("movq", f"[rbp - {slots[instr.dst.name]}]", "xmm0")
            return
        if isinstance(instr.target, IntType):
            if isinstance(src_ty, FloatType):
                self._load_flt_reg(em, "xmm0", instr.operand, slots)
                em.emit("cvttsd2si", "rax", "xmm0")
                self._store_slot(em, instr.dst, "rax", slots)
            elif isinstance(src_ty, StrType):
                self._load_int_reg(em, "rcx", instr.operand, slots)
                em.emit("call", "_rt_str_to_int")
                self._store_slot(em, instr.dst, "rax", slots)
            else:
                self._load_int_reg(em, "rax", instr.operand, slots)
                self._store_slot(em, instr.dst, "rax", slots)
            return
        if isinstance(instr.target, BoolType):
            if isinstance(src_ty, FloatType):
                self._load_flt_reg(em, "xmm0", instr.operand, slots)
                em.emit("ucomisd", "xmm0", "[_rt_flt_zero]")
                em.emit("setne", "al")
                em.emit("setp", "cl")
                em.emit("or", "al", "cl")
                em.emit("movzx", "eax", "al")
            elif isinstance(src_ty, StrType):
                self._load_int_reg(em, "rcx", instr.operand, slots)
                em.emit("call", "FasmStrLen")
                em.emit("test", "rax", "rax")
                em.emit("setnz", "al")
                em.emit("movzx", "eax", "al")
            elif isinstance(src_ty, (ListType, TupleType, BytesType)):
                self._load_int_reg(em, "rcx", instr.operand, slots)
                em.emit("cmp", "qword [rcx]", "0")
                em.emit("setne", "al")
                em.emit("movzx", "eax", "al")
            elif isinstance(src_ty, (DictType, SetType, DictViewType)):
                self._load_int_reg(em, "rcx", instr.operand, slots)
                em.emit("mov", "rcx", "[rcx + 8]")
                em.emit("cmp", "qword [rcx]", "0")
                em.emit("setne", "al")
                em.emit("movzx", "eax", "al")
            elif isinstance(src_ty, ExcType):
                em.emit("mov", "eax", "1")
            else:
                self._load_int_reg(em, "rax", instr.operand, slots)
                em.emit("test", "rax", "rax")
                em.emit("setnz", "al")
                em.emit("movzx", "eax", "al")
            self._store_slot(em, instr.dst, "rax", slots)
            return
        if isinstance(instr.target, StrType):
            if isinstance(src_ty, IntType):
                self._load_int_reg(em, "rcx", instr.operand, slots)
                em.emit("call", "_rt_int_to_str")
            elif isinstance(src_ty, FloatType):
                self._load_flt_reg(em, "xmm0", instr.operand, slots)
                em.emit("call", "_rt_float_to_str")
            elif isinstance(src_ty, BoolType):
                self._load_int_reg(em, "rcx", instr.operand, slots)
                em.emit("call", "_rt_bool_to_str")
            elif isinstance(src_ty, ExcType):
                self._load_int_reg(em, "rax", instr.operand, slots)
                em.emit("mov", "rax", "[rax + 8]")
            else:
                self._load_int_reg(em, "rax", instr.operand, slots)
            self._store_slot(em, instr.dst, "rax", slots)

    def _emit_call(
        self,
        em: AsmEmitter,
        instr: Call,
        slots: dict[str, int],
        fn_map: dict[str, IRFunction],
    ) -> None:
        callee_fn = fn_map[instr.callee]
        for idx, arg in enumerate(instr.args):
            pty = callee_fn.params[idx].ty
            if idx < 4:
                if isinstance(pty, FloatType):
                    self._load_flt_reg(em, _WIN64_FLT_REGS[idx], arg, slots)
                else:
                    self._load_int_reg(em, _WIN64_INT_REGS[idx], arg, slots)
            else:
                self._load_int_reg(em, "rax", arg, slots)
                em.emit("mov", f"[rsp + {32 + (idx - 4) * 8}]", "rax")
        em.emit("call", _mangle_fn(instr.callee))
        if instr.dst is not None:
            if isinstance(callee_fn.return_type, FloatType):
                em.emit("movq", f"[rbp - {slots[instr.dst.name]}]", "xmm0")
            else:
                self._store_slot(em, instr.dst, "rax", slots)

    def _emit_virtual_call(
        self, em: AsmEmitter, instr: VirtualCall, slots: dict[str, int]
    ) -> None:
        for idx, arg in enumerate(instr.args):
            pty = operand_type(arg)
            if idx < 4:
                if isinstance(pty, FloatType):
                    self._load_flt_reg(em, _WIN64_FLT_REGS[idx], arg, slots)
                else:
                    self._load_int_reg(em, _WIN64_INT_REGS[idx], arg, slots)
            else:
                self._load_int_reg(em, "rax", arg, slots)
                em.emit("mov", f"[rsp + {32 + (idx - 4) * 8}]", "rax")
        self._load_int_reg(em, "r10", instr.obj, slots)
        em.emit("mov", "r10", "[r10]")
        em.emit("call", f"qword [r10 + {instr.slot * 8}]")
        if instr.dst is not None:
            if isinstance(instr.return_type, FloatType):
                em.emit("movq", f"[rbp - {slots[instr.dst.name]}]", "xmm0")
            else:
                self._store_slot(em, instr.dst, "rax", slots)

    def _emit_sdk_call(self, em: AsmEmitter, instr: SdkCall, slots: dict[str, int]) -> None:
        spec = SDK_FUNCTIONS[instr.symbol]
        for idx, arg in enumerate(instr.args):
            self._load_int_reg(em, _WIN64_INT_REGS[idx], arg, slots)
        em.emit("call", spec.asm_target)
        if instr.dst is not None:
            self._store_slot(em, instr.dst, "rax", slots)

    def _emit_native_call(
        self, em: AsmEmitter, instr: NativeCall, slots: dict[str, int]
    ) -> None:
        spec = NATIVE_STDLIB_FUNCTIONS[instr.symbol]
        for idx, arg in enumerate(instr.args):
            pty = spec.params[idx]
            if idx < 4:
                if isinstance(pty, FloatType):
                    self._load_flt_reg(em, _WIN64_FLT_REGS[idx], arg, slots)
                else:
                    self._load_int_reg(em, _WIN64_INT_REGS[idx], arg, slots)
            else:
                self._load_int_reg(em, "rax", arg, slots)
                em.emit("mov", f"[rsp + {32 + (idx - 4) * 8}]", "rax")
        em.emit("call", spec.asm_target)
        if instr.dst is not None:
            if isinstance(spec.return_type, FloatType):
                em.emit("movq", f"[rbp - {slots[instr.dst.name]}]", "xmm0")
            else:
                self._store_slot(em, instr.dst, "rax", slots)

    def _emit_print(
        self,
        em: AsmEmitter,
        instr: Print,
        slots: dict[str, int],
        td_pool: _TypeDescPool,
        filename: str,
    ) -> None:
        for idx, arg in enumerate(instr.args):
            if idx > 0:
                self._load_int_reg(em, "rcx", instr.sep, slots)
                em.emit("call", "_rt_print_cstr")
            ty = operand_type(arg)
            if isinstance(ty, ClassType):
                raise UnsupportedFeatureError(
                    f"print() is not supported for class instance '{ty.class_name}'",
                    span=instr.span,
                    filename=filename,
                )
            if isinstance(ty, (FileType, BinaryFileType, TypedDictType)) or (
                isinstance(ty, DictType) and isinstance(ty.key, TupleType)
            ):
                raise UnsupportedFeatureError(
                    f"print() is not supported for '{format_type(ty)}'",
                    span=instr.span,
                    filename=filename,
                )
            # Use minimal scalar printers so unused container/float runtimes are tree-shaken out.
            if isinstance(ty, IntType):
                self._load_int_reg(em, "rcx", arg, slots)
                em.emit("call", "_rt_print_int")
            elif isinstance(ty, BoolType):
                self._load_int_reg(em, "rcx", arg, slots)
                em.emit("call", "_rt_print_bool")
            elif isinstance(ty, FloatType):
                self._load_int_reg(em, "rcx", arg, slots)
                em.emit("call", "_rt_print_float")
            elif isinstance(ty, StrType):
                self._load_int_reg(em, "rcx", arg, slots)
                em.emit("call", "_rt_print_cstr")
            elif isinstance(ty, BytesType):
                self._load_int_reg(em, "rcx", arg, slots)
                em.emit("call", "_rt_print_bytes")
            elif isinstance(ty, ExcType):
                self._load_int_reg(em, "rcx", arg, slots)
                em.emit("mov", "rcx", "[rcx + 8]")
                em.emit("call", "_rt_print_cstr")
            else:
                td_label = td_pool.intern(ty)
                self._load_int_reg(em, "rcx", arg, slots)
                em.emit("mov", "rdx", td_label)
                em.emit("xor", "r8d", "r8d")
                em.emit("call", "_rt_print_value")
        self._load_int_reg(em, "rcx", instr.end, slots)
        em.emit("call", "_rt_print_cstr")

    def _emit_list_new(self, em: AsmEmitter, instr: ListNew, slots: dict[str, int]) -> None:
        cap = max(4, len(instr.items))
        em.emit("mov", "rcx", str(cap))
        em.emit("call", "_rt_list_new")
        self._store_slot(em, instr.dst, "rax", slots)
        for item in instr.items:
            self._load_int_reg(em, "rcx", instr.dst, slots)
            self._load_int_reg(em, "rdx", item, slots)
            em.emit("call", "_rt_list_append")

    def _emit_dict_new(self, em: AsmEmitter, instr: DictNew, slots: dict[str, int]) -> None:
        key_kind = (
            "0"
            if isinstance(
                instr.key_type,
                (
                    StrType,
                    BytesType,
                    TupleType,
                    ClassType,
                    OptionalType,
                    ListType,
                    AnyType,
                    FloatType,
                ),
            )
            else "1"
        )
        em.emit("mov", "rcx", key_kind)
        em.emit("call", "_rt_dict_new")
        self._store_slot(em, instr.dst, "rax", slots)
        for k, v in instr.pairs:
            self._load_int_reg(em, "rcx", instr.dst, slots)
            self._load_int_reg(em, "rdx", k, slots)
            self._load_int_reg(em, "r8", v, slots)
            em.emit("call", "_rt_dict_set")
