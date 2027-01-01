"""Stage-18 Win64 runtime helpers: UTF-16 Win32 clipboard."""

from __future__ import annotations

from pyfasmc.backend.emitter import AsmEmitter


def rt_clipboard_set_win64(em: AsmEmitter) -> None:
    # rcx=UTF-8 cstr -> void (copies UTF-16 text into Win32 clipboard via CF_UNICODETEXT=13)
    em.blank()
    em.label("_rt_clipboard_set")
    with em.indented():
        em.emit("push", "rbx")
        em.emit("push", "rsi")
        em.emit("push", "rdi")
        em.emit("push", "r12")
        em.emit("sub", "rsp", "56")
        em.emit("mov", "rsi", "rcx")
        em.emit("invoke", "MultiByteToWideChar", "65001", "0", "rsi", "-1", "0", "0")
        em.emit("test", "eax", "eax")
        em.emit("jle", ".done")
        em.emit("mov", "r12d", "eax")  # wchar count incl. NUL
        em.emit("mov", "edx", "eax")
        em.emit("shl", "edx", "1")  # bytes
        em.emit("invoke", "GlobalAlloc", "2", "rdx")  # GMEM_MOVEABLE = 2
        em.emit("test", "rax", "rax")
        em.emit("jz", ".done")
        em.emit("mov", "rbx", "rax")
        em.emit("invoke", "GlobalLock", "rbx")
        em.emit("test", "rax", "rax")
        em.emit("jz", ".free_only")
        em.emit("mov", "rdi", "rax")
        em.emit("mov", "[rsp + 32]", "rdi")
        em.emit("mov", "[rsp + 40]", "r12d")
        em.emit("invoke", "MultiByteToWideChar", "65001", "0", "rsi", "-1", "rdi", "r12d")
        em.emit("test", "eax", "eax")
        em.emit("jle", ".unlock_free")
        em.emit("invoke", "GlobalUnlock", "rbx")
        em.emit("invoke", "OpenClipboard", "0")
        em.emit("test", "eax", "eax")
        em.emit("jz", ".free_only")
        em.emit("invoke", "EmptyClipboard")
        em.emit("invoke", "SetClipboardData", "13", "rbx")  # CF_UNICODETEXT = 13
        em.emit("test", "rax", "rax")
        em.emit("jz", ".close_free")
        em.emit("invoke", "CloseClipboard")
        em.emit("jmp", ".done")
        em.raw_line(".close_free:")
        em.emit("invoke", "CloseClipboard")
        em.emit("jmp", ".free_only")
        em.raw_line(".unlock_free:")
        em.emit("invoke", "GlobalUnlock", "rbx")
        em.raw_line(".free_only:")
        em.emit("invoke", "GlobalFree", "rbx")
        em.raw_line(".done:")
        em.emit("add", "rsp", "56")
        em.emit("pop", "r12")
        em.emit("pop", "rdi")
        em.emit("pop", "rsi")
        em.emit("pop", "rbx")
        em.emit("ret")


def rt_pg_set_icon_win64(em: AsmEmitter) -> None:
    # rcx=hwnd, rdx=surf -> void
    em.blank()
    em.label("_rt_pg_set_icon")
    with em.indented():
        em.emit("test", "rcx", "rcx")
        em.emit("jz", ".done")
        em.emit("test", "rdx", "rdx")
        em.emit("jz", ".done")
        em.emit("sub", "rsp", "40")
        em.emit("mov", "r8", "[rdx]")
        em.emit("mov", "r9", "[rdx + 8]")
        em.emit("mov", "rdx", "[rdx + 16]")
        em.emit("call", "FasmPgSetIcon")
        em.emit("add", "rsp", "40")
        em.raw_line(".done:")
        em.emit("ret")


def rt_pg_surf_free_win64(em: AsmEmitter) -> None:
    # rcx = SurfaceBox* ({width, height, pixels_ptr}) -> frees pixels_ptr and SurfaceBox via GC
    em.blank()
    em.label("_rt_pg_surf_free")
    with em.indented():
        em.emit("test", "rcx", "rcx")
        em.emit("jz", ".done")
        em.emit("push", "rbx")
        em.emit("sub", "rsp", "32")
        em.emit("mov", "rbx", "rcx")
        em.emit("mov", "rcx", "[rbx + 16]")
        em.emit("test", "rcx", "rcx")
        em.emit("jz", ".free_box")
        em.emit("mov", "qword [rbx + 16]", "0")
        em.emit("call", "_rt_free")
        em.raw_line(".free_box:")
        em.emit("mov", "rcx", "rbx")
        em.emit("call", "_rt_free")
        em.emit("add", "rsp", "32")
        em.emit("pop", "rbx")
        em.raw_line(".done:")
        em.emit("ret")


def rt_clipboard_get_win64(em: AsmEmitter) -> None:
    # () -> rax = UTF-8 SDS string from Win32 clipboard (CF_UNICODETEXT=13), or "" on failure
    em.blank()
    em.label("_rt_clipboard_get")
    with em.indented():
        em.emit("push", "rbx")
        em.emit("push", "rsi")
        em.emit("push", "r12")
        em.emit("push", "r13")
        em.emit("sub", "rsp", "72")
        em.emit("invoke", "OpenClipboard", "0")
        em.emit("test", "eax", "eax")
        em.emit("jz", ".empty")
        em.emit("invoke", "GetClipboardData", "13")
        em.emit("test", "rax", "rax")
        em.emit("jz", ".close_empty")
        em.emit("mov", "rbx", "rax")
        em.emit("invoke", "GlobalLock", "rbx")
        em.emit("test", "rax", "rax")
        em.emit("jz", ".close_empty")
        em.emit("mov", "rsi", "rax")
        em.emit("mov", "qword [rsp + 32]", "0")
        em.emit("mov", "qword [rsp + 40]", "0")
        em.emit("mov", "qword [rsp + 48]", "0")
        em.emit("mov", "qword [rsp + 56]", "0")
        em.emit("invoke", "WideCharToMultiByte", "65001", "0", "rsi", "-1", "0", "0", "0", "0")
        em.emit("cmp", "eax", "1")
        em.emit("jle", ".unlock_empty")
        em.emit("mov", "r12d", "eax")  # byte count incl NUL
        em.emit("lea", "ecx", "[eax - 1]")  # payload len
        em.emit("call", "_rt_str_alloc")
        em.emit("mov", "r13", "rax")
        em.emit("mov", "[rsp + 32]", "r13")
        em.emit("mov", "[rsp + 40]", "r12d")
        em.emit("mov", "qword [rsp + 48]", "0")
        em.emit("mov", "qword [rsp + 56]", "0")
        em.emit(
            "invoke",
            "WideCharToMultiByte",
            "65001",
            "0",
            "rsi",
            "-1",
            "r13",
            "r12d",
            "0",
            "0",
        )
        em.emit("invoke", "GlobalUnlock", "rbx")
        em.emit("invoke", "CloseClipboard")
        em.emit("mov", "rax", "r13")
        em.emit("jmp", ".done")
        em.raw_line(".unlock_empty:")
        em.emit("invoke", "GlobalUnlock", "rbx")
        em.raw_line(".close_empty:")
        em.emit("invoke", "CloseClipboard")
        em.raw_line(".empty:")
        em.emit("mov", "rax", "_rt_str_empty")
        em.raw_line(".done:")
        em.emit("add", "rsp", "72")
        em.emit("pop", "r13")
        em.emit("pop", "r12")
        em.emit("pop", "rsi")
        em.emit("pop", "rbx")
        em.emit("ret")


def rt_dlg_message_box_win64(em: AsmEmitter) -> None:
    # rcx=hwnd, rdx=title UTF-8, r8=text UTF-8, r9=flags -> rax=MessageBoxW return code
    em.blank()
    em.label("_rt_dlg_message_box")
    with em.indented():
        em.emit("push", "rbx")
        em.emit("push", "r12")
        em.emit("push", "r13")
        em.emit("push", "r14")
        em.emit("sub", "rsp", "40")
        em.emit("mov", "rbx", "rcx")
        em.emit("mov", "r12", "rdx")
        em.emit("mov", "r13", "r8")
        em.emit("mov", "r14", "r9")
        em.emit("or", "r14", "10000h")  # MB_SETFOREGROUND
        em.emit("mov", "rcx", "r12")
        em.emit("call", "_rt_utf8_to_utf16")
        em.emit("mov", "r12", "rax")
        em.emit("mov", "rcx", "r13")
        em.emit("call", "_rt_utf8_to_utf16")
        em.emit("mov", "r13", "rax")
        em.emit("invoke", "MessageBoxW", "rbx", "r13", "r12", "r14d")
        em.emit("movsxd", "rax", "eax")
        em.emit("add", "rsp", "40")
        em.emit("pop", "r14")
        em.emit("pop", "r13")
        em.emit("pop", "r12")
        em.emit("pop", "rbx")
        em.emit("ret")


def rt_dlg_open_file_win64(em: AsmEmitter) -> None:
    # Args: rcx=hwnd, rdx=title, r8=initial_dir, r9=initial_file,
    #       [rsp+40]=filter_spec (tab-separated pairs), [rsp+48]=multi,
    #       [rsp+56]=save_mode, [rsp+64]=def_ext
    # Returns: rax = UTF-8 SDS string ("" on cancel, or "\n"-joined paths when multi=1)
    em.blank()
    em.label("_rt_dlg_open_file")
    with em.indented():
        em.emit("push", "rbp")
        em.emit("mov", "rbp", "rsp")
        em.emit("push", "rbx")
        em.emit("push", "rsi")
        em.emit("push", "rdi")
        em.emit("push", "r12")
        em.emit("push", "r13")
        em.emit("push", "r14")
        em.emit("push", "r15")
        # Local frame: 152 bytes OPENFILENAMEW at [rbp-224]
        # (8 pushes = 64 bytes -> sub 248 aligns rsp to 16)
        em.emit("sub", "rsp", "248")
        em.emit("mov", "[rbp + 16]", "rcx")  # hwnd
        em.emit("mov", "[rbp + 24]", "rdx")  # title
        em.emit("mov", "[rbp + 32]", "r8")   # initial_dir
        em.emit("mov", "[rbp + 40]", "r9")   # initial_file

        # Zero OPENFILENAMEW (152 bytes = 19 qwords) at [rbp - 224]
        em.emit("lea", "rdi", "[rbp - 224]")
        em.emit("xor", "eax", "eax")
        em.emit("mov", "ecx", "19")
        em.emit("rep", "stosq")

        # Allocate 65536-byte (32768 WCHAR) file buffer
        em.emit("mov", "ecx", "65536")
        em.emit("call", "_rt_alloc")
        em.emit("mov", "r12", "rax")  # lpstrFile
        em.emit("mov", "rdi", "r12")
        em.emit("xor", "eax", "eax")
        em.emit("mov", "ecx", "8192")
        em.emit("rep", "stosq")

        # Pre-fill initial_file if non-empty
        em.emit("mov", "rcx", "[rbp + 40]")
        em.emit("test", "rcx", "rcx")
        em.emit("jz", ".no_initfile")
        em.emit("cmp", "byte [rcx]", "0")
        em.emit("je", ".no_initfile")
        em.emit("mov", "rsi", "rcx")
        em.emit("mov", "qword [rsp + 32]", "r12")
        em.emit("mov", "qword [rsp + 40]", "32760")
        em.emit("invoke", "MultiByteToWideChar", "65001", "0", "rsi", "-1", "r12", "32760")
        em.raw_line(".no_initfile:")

        # Convert title
        em.emit("xor", "r13d", "r13d")
        em.emit("mov", "rcx", "[rbp + 24]")
        em.emit("test", "rcx", "rcx")
        em.emit("jz", ".no_title")
        em.emit("cmp", "byte [rcx]", "0")
        em.emit("je", ".no_title")
        em.emit("call", "_rt_utf8_to_utf16")
        em.emit("mov", "r13", "rax")
        em.raw_line(".no_title:")

        # Convert initial_dir
        em.emit("xor", "r14d", "r14d")
        em.emit("mov", "rcx", "[rbp + 32]")
        em.emit("test", "rcx", "rcx")
        em.emit("jz", ".no_initdir")
        em.emit("cmp", "byte [rcx]", "0")
        em.emit("je", ".no_initdir")
        em.emit("call", "_rt_utf8_to_utf16")
        em.emit("mov", "r14", "rax")
        em.raw_line(".no_initdir:")

        # Convert def_ext ([rbp + 72])
        em.emit("xor", "r15d", "r15d")
        em.emit("mov", "rcx", "[rbp + 72]")
        em.emit("test", "rcx", "rcx")
        em.emit("jz", ".no_defext")
        em.emit("cmp", "byte [rcx]", "0")
        em.emit("je", ".no_defext")
        em.emit("call", "_rt_utf8_to_utf16")
        em.emit("mov", "r15", "rax")
        em.raw_line(".no_defext:")

        # Convert filter_spec ([rbp + 48]): replace '\t' (0x0009) with WCHAR(0)
        em.emit("xor", "ebx", "ebx")
        em.emit("mov", "rcx", "[rbp + 48]")
        em.emit("test", "rcx", "rcx")
        em.emit("jz", ".no_filter")
        em.emit("cmp", "byte [rcx]", "0")
        em.emit("je", ".no_filter")
        em.emit("call", "_rt_utf8_to_utf16")
        em.emit("mov", "rbx", "rax")
        em.emit("mov", "rsi", "rbx")
        em.raw_line(".flt_loop:")
        em.emit("mov", "ax", "[rsi]")
        em.emit("test", "ax", "ax")
        em.emit("jz", ".flt_done")
        em.emit("cmp", "ax", "9")
        em.emit("jne", ".flt_next")
        em.emit("mov", "word [rsi]", "0")
        em.raw_line(".flt_next:")
        em.emit("add", "rsi", "2")
        em.emit("jmp", ".flt_loop")
        em.raw_line(".flt_done:")
        # Append extra trailing NUL wchar (safe: allocate a clean buffer with +2 bytes)
        em.emit("sub", "rsi", "rbx")  # byte offset of terminator
        em.emit("lea", "rcx", "[rsi + 4]")
        em.emit("mov", "[rbp - 64]", "rsi")
        em.emit("call", "_rt_alloc")
        em.emit("mov", "rdi", "rax")
        em.emit("mov", "rsi", "rbx")
        em.emit("mov", "rcx", "[rbp - 64]")
        em.emit("rep", "movsb")
        em.emit("mov", "dword [rdi]", "0")
        em.emit("mov", "rbx", "rax")
        em.raw_line(".no_filter:")

        # Populate OPENFILENAMEW at [rbp - 224] (offsets for Win64 x64 ABI)
        em.emit("lea", "rsi", "[rbp - 224]")
        em.emit("mov", "dword [rsi + 0]", "152")        # lStructSize
        em.emit("mov", "rax", "[rbp + 16]")
        em.emit("mov", "[rsi + 8]", "rax")              # hwndOwner
        em.emit("mov", "[rsi + 24]", "rbx")             # lpstrFilter
        em.emit("mov", "[rsi + 48]", "r12")             # lpstrFile
        em.emit("mov", "dword [rsi + 56]", "32768")     # nMaxFile
        em.emit("mov", "[rsi + 80]", "r14")             # lpstrInitialDir
        em.emit("mov", "[rsi + 88]", "r13")             # lpstrTitle
        em.emit("mov", "[rsi + 104]", "r15")            # lpstrDefExt

        # Flags = OFN_EXPLORER | OFN_NOCHANGEDIR | OFN_PATHMUSTEXIST
        em.emit("mov", "eax", "00080808h")
        em.emit("cmp", "qword [rbp + 64]", "0")         # save_mode?
        em.emit("je", ".open_flags")
        em.emit("or", "eax", "00000002h")               # OFN_OVERWRITEPROMPT
        em.emit("mov", "dword [rsi + 96]", "eax")
        em.emit("invoke", "GetSaveFileNameW", "rsi")
        em.emit("jmp", ".after_dlg")
        em.raw_line(".open_flags:")
        em.emit("or", "eax", "00001000h")               # OFN_FILEMUSTEXIST
        em.emit("cmp", "qword [rbp + 56]", "0")         # multi?
        em.emit("je", ".do_open")
        em.emit("or", "eax", "00000200h")               # OFN_ALLOWMULTISELECT
        em.raw_line(".do_open:")
        em.emit("mov", "dword [rsi + 96]", "eax")
        em.emit("invoke", "GetOpenFileNameW", "rsi")
        em.raw_line(".after_dlg:")
        em.emit("test", "eax", "eax")
        em.emit("jz", ".cancel")

        # If multi && second wchar string exists after first NUL, join dir + "\\" + name with "\n"
        em.emit("cmp", "qword [rbp + 56]", "0")
        em.emit("je", ".single")
        em.emit("mov", "rsi", "r12")
        em.raw_line(".find_dir_end:")
        em.emit("cmp", "word [rsi]", "0")
        em.emit("je", ".at_dir_end")
        em.emit("add", "rsi", "2")
        em.emit("jmp", ".find_dir_end")
        em.raw_line(".at_dir_end:")
        em.emit("cmp", "word [rsi + 2]", "0")
        em.emit("je", ".single")
        # Multi-select! Build UTF-16 buffer of "dir\\file1\ndir\\file2\n..." then trim last '\n'
        em.emit("lea", "rbx", "[rsi + 2]")              # first filename pointer
        em.emit("mov", "r14", "rsi")
        em.emit("sub", "r14", "r12")
        em.emit("shr", "r14", "1")                      # dir wchar len
        em.emit("mov", "ecx", "131072")
        em.emit("call", "_rt_alloc")
        em.emit("mov", "r13", "rax")                    # out WCHAR buf
        em.emit("mov", "rdi", "r13")
        em.emit("xor", "r15d", "r15d")                  # count
        em.raw_line(".ms_loop:")
        em.emit("cmp", "word [rbx]", "0")
        em.emit("je", ".ms_done")
        em.emit("test", "r15", "r15")
        em.emit("jz", ".ms_no_nl")
        em.emit("mov", "word [rdi]", "10")              # '\n'
        em.emit("add", "rdi", "2")
        em.raw_line(".ms_no_nl:")
        em.emit("mov", "rsi", "r12")
        em.emit("mov", "rcx", "r14")
        em.emit("rep", "movsw")
        em.emit("test", "r14", "r14")
        em.emit("jz", ".ms_no_sep")
        em.emit("cmp", "word [rdi - 2]", "92")          # '\\'
        em.emit("je", ".ms_no_sep")
        em.emit("cmp", "word [rdi - 2]", "47")          # '/'
        em.emit("je", ".ms_no_sep")
        em.emit("mov", "word [rdi]", "92")              # '\\'
        em.emit("add", "rdi", "2")
        em.raw_line(".ms_no_sep:")
        em.raw_line(".ms_copy_name:")
        em.emit("mov", "ax", "[rbx]")
        em.emit("add", "rbx", "2")
        em.emit("test", "ax", "ax")
        em.emit("jz", ".ms_next_file")
        em.emit("mov", "[rdi]", "ax")
        em.emit("add", "rdi", "2")
        em.emit("jmp", ".ms_copy_name")
        em.raw_line(".ms_next_file:")
        em.emit("inc", "r15")
        em.emit("jmp", ".ms_loop")
        em.raw_line(".ms_done:")
        em.emit("mov", "word [rdi]", "0")
        em.emit("mov", "rcx", "r13")
        em.emit("jmp", ".to_utf8_sds")

        em.raw_line(".single:")
        em.emit("mov", "rcx", "r12")
        em.raw_line(".to_utf8_sds:")
        em.emit("mov", "rsi", "rcx")
        em.emit("mov", "qword [rsp + 32]", "0")
        em.emit("mov", "qword [rsp + 40]", "0")
        em.emit("mov", "qword [rsp + 48]", "0")
        em.emit("mov", "qword [rsp + 56]", "0")
        em.emit("invoke", "WideCharToMultiByte", "65001", "0", "rsi", "-1", "0", "0", "0", "0")
        em.emit("cmp", "eax", "1")
        em.emit("jle", ".cancel")
        em.emit("mov", "r12d", "eax")
        em.emit("lea", "ecx", "[eax - 1]")
        em.emit("call", "_rt_str_alloc")
        em.emit("mov", "r13", "rax")
        em.emit("mov", "[rsp + 32]", "r13")
        em.emit("mov", "[rsp + 40]", "r12d")
        em.emit("mov", "qword [rsp + 48]", "0")
        em.emit("mov", "qword [rsp + 56]", "0")
        em.emit(
            "invoke",
            "WideCharToMultiByte",
            "65001",
            "0",
            "rsi",
            "-1",
            "r13",
            "r12d",
            "0",
            "0",
        )
        em.emit("mov", "rax", "r13")
        em.emit("jmp", ".done")
        em.raw_line(".cancel:")
        em.emit("mov", "rax", "_rt_str_empty")
        em.raw_line(".done:")
        em.emit("add", "rsp", "248")
        em.emit("pop", "r15")
        em.emit("pop", "r14")
        em.emit("pop", "r13")
        em.emit("pop", "r12")
        em.emit("pop", "rdi")
        em.emit("pop", "rsi")
        em.emit("pop", "rbx")
        em.emit("pop", "rbp")
        em.emit("ret")


def rt_dlg_pick_folder_win64(em: AsmEmitter) -> None:
    # rcx=hwnd, rdx=title UTF-8, r8=initial_dir UTF-8 -> rax=UTF-8 SDS path ("" on cancel)
    em.blank()
    em.label("_rt_dlg_pick_folder")
    with em.indented():
        em.emit("push", "rbp")
        em.emit("mov", "rbp", "rsp")
        em.emit("push", "rbx")
        em.emit("push", "rsi")
        em.emit("push", "rdi")
        em.emit("push", "r12")
        em.emit("push", "r13")
        em.emit("sub", "rsp", "136")
        em.emit("mov", "rbx", "rcx")
        em.emit("mov", "r12", "rdx")
        em.emit("invoke", "CoInitializeEx", "0", "2")  # COINIT_APARTMENTTHREADED

        em.emit("xor", "r13d", "r13d")
        em.emit("test", "r12", "r12")
        em.emit("jz", ".no_t")
        em.emit("cmp", "byte [r12]", "0")
        em.emit("je", ".no_t")
        em.emit("mov", "rcx", "r12")
        em.emit("call", "_rt_utf8_to_utf16")
        em.emit("mov", "r13", "rax")
        em.raw_line(".no_t:")

        em.emit("mov", "ecx", "1024")
        em.emit("call", "_rt_alloc")
        em.emit("mov", "rsi", "rax")  # pszDisplayName
        em.emit("mov", "ecx", "2048")
        em.emit("call", "_rt_alloc")
        em.emit("mov", "rdi", "rax")  # path out buf

        # Zero 64-byte BROWSEINFOW at [rbp - 112]
        em.emit("lea", "rax", "[rbp - 112]")
        em.emit("xor", "ecx", "ecx")
        for off in range(0, 64, 8):
            em.emit("mov", f"[rax + {off}]", "rcx")
        em.emit("mov", "[rax + 0]", "rbx")             # hwndOwner
        em.emit("mov", "[rax + 16]", "rsi")            # pszDisplayName
        em.emit("mov", "[rax + 24]", "r13")            # lpszTitle
        em.emit("mov", "dword [rax + 32]", "41h")      # BIF_RETURNONLYFSDIRS | BIF_NEWDIALOGSTYLE
        em.emit("invoke", "SHBrowseForFolderW", "rax")
        em.emit("test", "rax", "rax")
        em.emit("jz", ".cancel")
        em.emit("mov", "rbx", "rax")                   # pidl
        em.emit("invoke", "SHGetPathFromIDListW", "rbx", "rdi")
        em.emit("mov", "r12d", "eax")
        em.emit("invoke", "CoTaskMemFree", "rbx")
        em.emit("test", "r12d", "r12d")
        em.emit("jz", ".cancel")

        em.emit("mov", "qword [rsp + 32]", "0")
        em.emit("mov", "qword [rsp + 40]", "0")
        em.emit("mov", "qword [rsp + 48]", "0")
        em.emit("mov", "qword [rsp + 56]", "0")
        em.emit("invoke", "WideCharToMultiByte", "65001", "0", "rdi", "-1", "0", "0", "0", "0")
        em.emit("cmp", "eax", "1")
        em.emit("jle", ".cancel")
        em.emit("mov", "r12d", "eax")
        em.emit("lea", "ecx", "[eax - 1]")
        em.emit("call", "_rt_str_alloc")
        em.emit("mov", "r13", "rax")
        em.emit("mov", "[rsp + 32]", "r13")
        em.emit("mov", "[rsp + 40]", "r12d")
        em.emit("mov", "qword [rsp + 48]", "0")
        em.emit("mov", "qword [rsp + 56]", "0")
        em.emit(
            "invoke",
            "WideCharToMultiByte",
            "65001",
            "0",
            "rdi",
            "-1",
            "r13",
            "r12d",
            "0",
            "0",
        )
        em.emit("mov", "rax", "r13")
        em.emit("jmp", ".done")
        em.raw_line(".cancel:")
        em.emit("mov", "rax", "_rt_str_empty")
        em.raw_line(".done:")
        em.emit("add", "rsp", "136")
        em.emit("pop", "r13")
        em.emit("pop", "r12")
        em.emit("pop", "rdi")
        em.emit("pop", "rsi")
        em.emit("pop", "rbx")
        em.emit("pop", "rbp")
        em.emit("ret")


def rt_dlg_choose_color_win64(em: AsmEmitter) -> None:
    # rcx=hwnd, rdx=init_rgb (0xRRGGBB) -> rax=0xRRGGBB or -1 on cancel
    em.blank()
    em.label("_rt_dlg_choose_color")
    with em.indented():
        em.emit("push", "rbp")
        em.emit("mov", "rbp", "rsp")
        em.emit("sub", "rsp", "192")  # 72 bytes CHOOSECOLORW + 64 bytes custom colors + shadow
        # Zero CHOOSECOLORW at [rbp - 80] and custom colors at [rbp - 144]
        em.emit("lea", "rax", "[rbp - 144]")
        em.emit("xor", "r8d", "r8d")
        for off in range(0, 144, 8):
            em.emit("mov", f"[rax + {off}]", "r8")
        # Convert 0xRRGGBB -> COLORREF (0x00BBGGRR)
        em.emit("mov", "r9d", "edx")
        em.emit("shr", "r9d", "16")
        em.emit("and", "r9d", "0FFh")     # R
        em.emit("mov", "r10d", "edx")
        em.emit("and", "r10d", "0FF00h")  # G << 8
        em.emit("mov", "r11d", "edx")
        em.emit("and", "r11d", "0FFh")
        em.emit("shl", "r11d", "16")      # B << 16
        em.emit("or", "r9d", "r10d")
        em.emit("or", "r9d", "r11d")
        em.emit("lea", "rax", "[rbp - 80]")
        em.emit("mov", "dword [rax + 0]", "72")          # lStructSize
        em.emit("mov", "[rax + 8]", "rcx")               # hwndOwner
        em.emit("mov", "dword [rax + 24]", "r9d")        # rgbResult
        em.emit("lea", "rcx", "[rbp - 144]")
        em.emit("mov", "[rax + 32]", "rcx")              # lpCustColors
        em.emit("mov", "dword [rax + 40]", "3")          # CC_RGBINIT | CC_FULLOPEN
        em.emit("invoke", "ChooseColorW", "rax")
        em.emit("test", "eax", "eax")
        em.emit("jz", ".cancel")
        em.emit("mov", "edx", "dword [rbp - 80 + 24]")
        # Convert COLORREF (0x00BBGGRR) -> 0xRRGGBB
        em.emit("mov", "eax", "edx")
        em.emit("and", "eax", "0FFh")
        em.emit("shl", "eax", "16")                      # R << 16
        em.emit("mov", "ecx", "edx")
        em.emit("and", "ecx", "0FF00h")                  # G << 8
        em.emit("shr", "edx", "16")
        em.emit("and", "edx", "0FFh")                    # B
        em.emit("or", "eax", "ecx")
        em.emit("or", "eax", "edx")
        em.emit("jmp", ".done")
        em.raw_line(".cancel:")
        em.emit("mov", "rax", "-1")
        em.raw_line(".done:")
        em.emit("add", "rsp", "192")
        em.emit("pop", "rbp")
        em.emit("ret")
