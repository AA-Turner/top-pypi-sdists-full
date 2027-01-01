"""Pure-FASM x86-64 codec engine (Win64 & Linux64): UTF-8, UTF-8-SIG, ASCII,
Latin-1, CP1251, CP866, UTF-16LE, UTF-16BE with strict/ignore/replace modes.
"""

from __future__ import annotations

from pyfasmc.backend.emitter import AsmEmitter

CODEC_UTF8 = 0
CODEC_ASCII = 1
CODEC_LATIN1 = 2
CODEC_CP1251 = 3
CODEC_CP866 = 4
CODEC_UTF16LE = 5
CODEC_UTF16BE = 6
CODEC_UTF8_SIG = 7

ERR_STRICT = 0
ERR_IGNORE = 1
ERR_REPLACE = 2

CODEC_ALIASES: dict[str, int] = {
    "utf8": CODEC_UTF8,
    "ascii": CODEC_ASCII,
    "usascii": CODEC_ASCII,
    "latin1": CODEC_LATIN1,
    "iso88591": CODEC_LATIN1,
    "cp1251": CODEC_CP1251,
    "windows1251": CODEC_CP1251,
    "win1251": CODEC_CP1251,
    "cp866": CODEC_CP866,
    "ibm866": CODEC_CP866,
    "866": CODEC_CP866,
    "utf16le": CODEC_UTF16LE,
    "utf16be": CODEC_UTF16BE,
    "utf8sig": CODEC_UTF8_SIG,
}

ERR_MODE_MAP: dict[str, int] = {
    "strict": ERR_STRICT,
    "ignore": ERR_IGNORE,
    "replace": ERR_REPLACE,
}

ERR_CODEC_LOOKUP_MSG = b"LookupError: unknown encoding\n"
ERR_CODEC_ERRORS_MSG = b"LookupError: unknown error handler\n"
ERR_DECODE_MSG = b"UnicodeDecodeError: invalid byte sequence\n"
ERR_ENCODE_MSG = b"UnicodeEncodeError: cannot encode character\n"


def normalize_codec_name(name: str) -> str:
    """Normalize codec/error name by lowering ASCII letters and stripping '-', '_', ' '."""
    out: list[str] = []
    for ch in name:
        if ch in ("-", "_", " "):
            continue
        o = ord(ch)
        if 65 <= o <= 90:
            out.append(chr(o + 32))
        else:
            out.append(ch)
    return "".join(out)


def pack_codec_flags(codec_id: int, err_mode: int) -> int:
    return codec_id | (err_mode << 8)


def _build_cp_table(encoding: str) -> list[int]:
    tbl: list[int] = []
    for b in range(128, 256):
        try:
            tbl.append(ord(bytes([b]).decode(encoding)))
        except UnicodeDecodeError:
            tbl.append(0xFFFF)
    return tbl


_CP1251_TABLE: tuple[int, ...] = tuple(_build_cp_table("cp1251"))
_CP866_TABLE: tuple[int, ...] = tuple(_build_cp_table("cp866"))


def _emit_word_table(em: AsmEmitter, label: str, entries: tuple[int, ...]) -> None:
    em.label(label)
    with em.indented():
        for i in range(0, len(entries), 8):
            chunk = ", ".join(f"0{v:04X}h" for v in entries[i : i + 8])
            em.emit("dw", chunk)


def emit_cp1251_tbl(em: AsmEmitter) -> None:
    _emit_word_table(em, "_rt_cp1251_tbl", _CP1251_TABLE)


def emit_cp866_tbl(em: AsmEmitter) -> None:
    _emit_word_table(em, "_rt_cp866_tbl", _CP866_TABLE)


def emit_codec_alias_tbl(em: AsmEmitter) -> None:
    em.label("_rt_codec_alias_tbl")
    with em.indented():
        for name, cid in CODEC_ALIASES.items():
            raw = ", ".join(str(b) for b in name.encode("ascii"))
            em.emit("db", f"{raw}, 0, {cid}")
        em.emit("db", "0")


def _fn(em: AsmEmitter, name: str) -> None:
    em.blank()
    em.label(name)


def emit_rt_codec_resolve(em: AsmEmitter, *, target: str) -> None:
    """Resolve (enc_str, err_str) -> flags = codec_id | (err_mode << 8)."""
    is_win = target == "win64"
    arg1 = "rcx" if is_win else "rdi"
    arg2 = "rdx" if is_win else "rsi"
    strlen_fn = "FasmStrLen" if is_win else "_rt_strlen"
    frame = "120" if is_win else "88"

    _fn(em, "_rt_codec_resolve")
    with em.indented():
        em.emit("push", "rbp")
        em.emit("mov", "rbp", "rsp")
        em.emit("push", "rbx")
        em.emit("push", "r12")
        em.emit("push", "r13")
        em.emit("push", "r14")
        em.emit("push", "r15")
        em.emit("sub", "rsp", frame)
        em.emit("mov", "r12", arg1)  # enc_str
        em.emit("mov", "r13", arg2)  # err_str

        # Normalize enc_str into [rbp - 80] (max 31 bytes)
        em.emit("mov", arg1, "r12")
        em.emit("call", strlen_fn)
        em.emit("mov", "r14", "rax")  # enc_len
        em.emit("xor", "ecx", "ecx")  # read i
        em.emit("xor", "edx", "edx")  # write o
        em.raw_line(".enc_norm:")
        em.emit("cmp", "rcx", "r14")
        em.emit("jae", ".enc_norm_done")
        em.emit("movzx", "eax", "byte [r12 + rcx]")
        em.emit("inc", "rcx")
        em.emit("test", "al", "al")
        em.emit("jz", ".bad_enc")
        em.emit("cmp", "al", "'-'")
        em.emit("je", ".enc_norm")
        em.emit("cmp", "al", "'_'")
        em.emit("je", ".enc_norm")
        em.emit("cmp", "al", "' '")
        em.emit("je", ".enc_norm")
        em.emit("cmp", "al", "'A'")
        em.emit("jb", ".enc_store")
        em.emit("cmp", "al", "'Z'")
        em.emit("ja", ".enc_store")
        em.emit("add", "al", "32")
        em.raw_line(".enc_store:")
        em.emit("cmp", "rdx", "31")
        em.emit("jae", ".bad_enc")
        em.emit("mov", "[rbp - 80 + rdx]", "al")
        em.emit("inc", "rdx")
        em.emit("jmp", ".enc_norm")
        em.raw_line(".enc_norm_done:")
        em.emit("test", "rdx", "rdx")
        em.emit("jz", ".bad_enc")
        em.emit("mov", "byte [rbp - 80 + rdx]", "0")

        # Match normalized enc_str against _rt_codec_alias_tbl
        em.emit("mov", "r15", "_rt_codec_alias_tbl")
        em.raw_line(".tbl_loop:")
        em.emit("cmp", "byte [r15]", "0")
        em.emit("je", ".bad_enc")
        em.emit("xor", "ecx", "ecx")
        em.raw_line(".tbl_cmp:")
        em.emit("mov", "al", "[r15 + rcx]")
        em.emit("mov", "dl", "[rbp - 80 + rcx]")
        em.emit("cmp", "al", "dl")
        em.emit("jne", ".tbl_skip")
        em.emit("test", "al", "al")
        em.emit("jz", ".tbl_hit")
        em.emit("inc", "rcx")
        em.emit("jmp", ".tbl_cmp")
        em.raw_line(".tbl_skip:")
        em.emit("cmp", "byte [r15 + rcx]", "0")
        em.emit("je", ".tbl_next")
        em.emit("inc", "rcx")
        em.emit("jmp", ".tbl_skip")
        em.raw_line(".tbl_next:")
        em.emit("lea", "r15", "[r15 + rcx + 2]")
        em.emit("jmp", ".tbl_loop")
        em.raw_line(".tbl_hit:")
        em.emit("movzx", "ebx", "byte [r15 + rcx + 1]")  # codec_id in rbx

        # Normalize err_str into [rbp - 112] (max 15 bytes)
        em.emit("mov", arg1, "r13")
        em.emit("call", strlen_fn)
        em.emit("mov", "r14", "rax")
        em.emit("xor", "ecx", "ecx")
        em.emit("xor", "edx", "edx")
        em.raw_line(".err_norm:")
        em.emit("cmp", "rcx", "r14")
        em.emit("jae", ".err_norm_done")
        em.emit("movzx", "eax", "byte [r13 + rcx]")
        em.emit("inc", "rcx")
        em.emit("test", "al", "al")
        em.emit("jz", ".bad_err")
        em.emit("cmp", "al", "'A'")
        em.emit("jb", ".err_store")
        em.emit("cmp", "al", "'Z'")
        em.emit("ja", ".err_store")
        em.emit("add", "al", "32")
        em.raw_line(".err_store:")
        em.emit("cmp", "rdx", "15")
        em.emit("jae", ".bad_err")
        em.emit("mov", "[rbp - 112 + rdx]", "al")
        em.emit("inc", "rdx")
        em.emit("jmp", ".err_norm")
        em.raw_line(".err_norm_done:")
        em.emit("mov", "byte [rbp - 112 + rdx]", "0")

        # Match strict (0) / ignore (1) / replace (2)
        em.emit("cmp", "rdx", "6")
        em.emit("jne", ".chk_rep")
        em.emit("mov", "eax", "dword [rbp - 112]")
        em.emit("cmp", "eax", "069727473h")  # 'stri'
        em.emit("jne", ".chk_ign")
        em.emit("cmp", "word [rbp - 108]", "07463h")  # 'ct'
        em.emit("jne", ".bad_err")
        em.emit("mov", "eax", "ebx")
        em.emit("jmp", ".done")
        em.raw_line(".chk_ign:")
        em.emit("cmp", "eax", "06F6E6769h")  # 'igno'
        em.emit("jne", ".bad_err")
        em.emit("cmp", "word [rbp - 108]", "06572h")  # 're'
        em.emit("jne", ".bad_err")
        em.emit("lea", "eax", "[rbx + 256]")
        em.emit("jmp", ".done")
        em.raw_line(".chk_rep:")
        em.emit("cmp", "rdx", "7")
        em.emit("jne", ".bad_err")
        em.emit("mov", "eax", "dword [rbp - 112]")
        em.emit("cmp", "eax", "06C706572h")  # 'repl'
        em.emit("jne", ".bad_err")
        em.emit("cmp", "dword [rbp - 108]", "000656361h")  # 'ace\0'
        em.emit("jne", ".bad_err")
        em.emit("lea", "eax", "[rbx + 512]")
        em.raw_line(".done:")
        em.emit("add", "rsp", frame)
        em.emit("pop", "r15")
        em.emit("pop", "r14")
        em.emit("pop", "r13")
        em.emit("pop", "r12")
        em.emit("pop", "rbx")
        em.emit("pop", "rbp")
        em.emit("ret")

        em.raw_line(".bad_enc:")
        em.emit("mov", arg1, "_rt_err_codec_lookup")
        em.emit("mov", arg2, "38")
        em.emit("call", "_rt_write_err_exit")
        em.raw_line(".bad_err:")
        em.emit("mov", arg1, "_rt_err_codec_errors")
        em.emit("mov", arg2, "38")
        em.emit("call", "_rt_write_err_exit")


def emit_rt_bytes_decode(em: AsmEmitter, *, target: str) -> None:
    """Decode BytesBox* with packed flags -> NUL-safe SDS str*."""
    is_win = target == "win64"
    arg1 = "rcx" if is_win else "rdi"
    arg2 = "rdx" if is_win else "rsi"
    frame = "40" if is_win else "8"

    _fn(em, "_rt_bytes_decode")
    with em.indented():
        em.emit("push", "rbx")
        em.emit("push", "rsi")
        em.emit("push", "rdi")
        em.emit("push", "r12")
        em.emit("push", "r13")
        em.emit("push", "r14")
        em.emit("push", "r15")
        em.emit("sub", "rsp", frame)
        em.emit("mov", "r12", arg1)       # BytesBox*
        em.emit("mov", "r13", "[r12]")    # in_len
        em.emit("mov", "r14", arg2)
        em.emit("and", "r14", "0FFh")     # codec_id
        em.emit("mov", "r15", arg2)
        em.emit("shr", "r15", "8")
        em.emit("and", "r15", "0FFh")     # err_mode

        # Compute worst-case UTF-8 output length
        em.emit("mov", arg1, "r13")
        em.emit("test", "r15", "r15")
        em.emit("jnz", ".worst_3x")
        em.emit("test", "r14", "r14")     # utf-8 strict -> exact in_len
        em.emit("jz", ".alloc_out")
        em.emit("cmp", "r14", str(CODEC_UTF8_SIG))
        em.emit("je", ".alloc_out")
        em.emit("cmp", "r14", str(CODEC_ASCII))
        em.emit("je", ".alloc_out")
        em.raw_line(".worst_3x:")
        em.emit("lea", arg1, "[r13 + r13 * 2 + 3]")
        em.raw_line(".alloc_out:")
        em.emit("call", "_rt_str_alloc")
        em.emit("mov", "rbx", "rax")      # out_ptr (SDS)
        em.emit("xor", "esi", "esi")      # read offset i
        em.emit("xor", "edi", "edi")      # write offset o

        # Dispatch codec_id
        em.emit("cmp", "r14", str(CODEC_UTF8))
        em.emit("je", ".utf8_loop")
        em.emit("cmp", "r14", str(CODEC_UTF8_SIG))
        em.emit("je", ".utf8_sig")
        em.emit("cmp", "r14", str(CODEC_ASCII))
        em.emit("je", ".ascii_loop")
        em.emit("cmp", "r14", str(CODEC_LATIN1))
        em.emit("je", ".latin1_loop")
        em.emit("cmp", "r14", str(CODEC_CP1251))
        em.emit("je", ".cp1251_setup")
        em.emit("cmp", "r14", str(CODEC_CP866))
        em.emit("je", ".cp866_setup")
        em.emit("cmp", "r14", str(CODEC_UTF16LE))
        em.emit("je", ".u16_loop")
        em.emit("cmp", "r14", str(CODEC_UTF16BE))
        em.emit("je", ".u16_loop")
        em.emit("jmp", ".dec_err_fatal")

        # --- UTF-8-SIG: skip leading EF BB BF ---
        em.raw_line(".utf8_sig:")
        em.emit("cmp", "r13", "3")
        em.emit("jb", ".utf8_loop")
        em.emit("cmp", "byte [r12 + 8]", "0EFh")
        em.emit("jne", ".utf8_loop")
        em.emit("cmp", "byte [r12 + 9]", "0BBh")
        em.emit("jne", ".utf8_loop")
        em.emit("cmp", "byte [r12 + 10]", "0BFh")
        em.emit("jne", ".utf8_loop")
        em.emit("mov", "esi", "3")

        # --- UTF-8 (RFC 3629 strict validation, preserves 0x00) ---
        em.raw_line(".utf8_loop:")
        em.emit("cmp", "rsi", "r13")
        em.emit("jae", ".done")
        em.emit("movzx", "eax", "byte [r12 + 8 + rsi]")
        em.emit("cmp", "eax", "080h")
        em.emit("jae", ".u8_multi")
        em.emit("mov", "[rbx + rdi]", "al")
        em.emit("inc", "rdi")
        em.emit("inc", "rsi")
        em.emit("jmp", ".utf8_loop")
        em.raw_line(".u8_multi:")
        em.emit("cmp", "eax", "0C2h")
        em.emit("jb", ".u8_bad")
        em.emit("cmp", "eax", "0DFh")
        em.emit("jbe", ".u8_2")
        em.emit("cmp", "eax", "0EFh")
        em.emit("jbe", ".u8_3")
        em.emit("cmp", "eax", "0F4h")
        em.emit("jbe", ".u8_4")
        em.emit("jmp", ".u8_bad")
        em.raw_line(".u8_2:")
        em.emit("lea", "rcx", "[rsi + 1]")
        em.emit("cmp", "rcx", "r13")
        em.emit("jae", ".u8_bad")
        em.emit("movzx", "edx", "byte [r12 + 8 + rcx]")
        em.emit("mov", "r8d", "edx")
        em.emit("and", "r8d", "0C0h")
        em.emit("cmp", "r8d", "080h")
        em.emit("jne", ".u8_bad")
        em.emit("mov", "[rbx + rdi]", "al")
        em.emit("mov", "[rbx + rdi + 1]", "dl")
        em.emit("add", "rdi", "2")
        em.emit("add", "rsi", "2")
        em.emit("jmp", ".utf8_loop")
        em.raw_line(".u8_3:")
        em.emit("lea", "rcx", "[rsi + 2]")
        em.emit("cmp", "rcx", "r13")
        em.emit("jae", ".u8_bad")
        em.emit("movzx", "edx", "byte [r12 + 9 + rsi]")
        em.emit("movzx", "r9d", "byte [r12 + 10 + rsi]")
        em.emit("mov", "r8d", "edx")
        em.emit("and", "r8d", "0C0h")
        em.emit("cmp", "r8d", "080h")
        em.emit("jne", ".u8_bad")
        em.emit("mov", "r8d", "r9d")
        em.emit("and", "r8d", "0C0h")
        em.emit("cmp", "r8d", "080h")
        em.emit("jne", ".u8_bad")
        # Reject overlong E0 < A0 and UTF-16 surrogates ED >= A0
        em.emit("cmp", "eax", "0E0h")
        em.emit("jne", ".u8_3_chk_ed")
        em.emit("cmp", "edx", "0A0h")
        em.emit("jb", ".u8_bad")
        em.raw_line(".u8_3_chk_ed:")
        em.emit("cmp", "eax", "0EDh")
        em.emit("jne", ".u8_3_ok")
        em.emit("cmp", "edx", "0A0h")
        em.emit("jae", ".u8_bad")
        em.raw_line(".u8_3_ok:")
        em.emit("mov", "[rbx + rdi]", "al")
        em.emit("mov", "[rbx + rdi + 1]", "dl")
        em.emit("mov", "[rbx + rdi + 2]", "r9b")
        em.emit("add", "rdi", "3")
        em.emit("add", "rsi", "3")
        em.emit("jmp", ".utf8_loop")
        em.raw_line(".u8_4:")
        em.emit("lea", "rcx", "[rsi + 3]")
        em.emit("cmp", "rcx", "r13")
        em.emit("jae", ".u8_bad")
        em.emit("movzx", "edx", "byte [r12 + 9 + rsi]")
        em.emit("movzx", "r9d", "byte [r12 + 10 + rsi]")
        em.emit("movzx", "r10d", "byte [r12 + 11 + rsi]")
        em.emit("mov", "r8d", "edx")
        em.emit("and", "r8d", "0C0h")
        em.emit("cmp", "r8d", "080h")
        em.emit("jne", ".u8_bad")
        em.emit("mov", "r8d", "r9d")
        em.emit("and", "r8d", "0C0h")
        em.emit("cmp", "r8d", "080h")
        em.emit("jne", ".u8_bad")
        em.emit("mov", "r8d", "r10d")
        em.emit("and", "r8d", "0C0h")
        em.emit("cmp", "r8d", "080h")
        em.emit("jne", ".u8_bad")
        # Reject overlong F0 < 90 and > U+10FFFF (F4 >= 90)
        em.emit("cmp", "eax", "0F0h")
        em.emit("jne", ".u8_4_chk_f4")
        em.emit("cmp", "edx", "090h")
        em.emit("jb", ".u8_bad")
        em.raw_line(".u8_4_chk_f4:")
        em.emit("cmp", "eax", "0F4h")
        em.emit("jne", ".u8_4_ok")
        em.emit("cmp", "edx", "090h")
        em.emit("jae", ".u8_bad")
        em.raw_line(".u8_4_ok:")
        em.emit("mov", "[rbx + rdi]", "al")
        em.emit("mov", "[rbx + rdi + 1]", "dl")
        em.emit("mov", "[rbx + rdi + 2]", "r9b")
        em.emit("mov", "[rbx + rdi + 3]", "r10b")
        em.emit("add", "rdi", "4")
        em.emit("add", "rsi", "4")
        em.emit("jmp", ".utf8_loop")
        em.raw_line(".u8_bad:")
        em.emit("inc", "rsi")
        em.emit("test", "r15", "r15")
        em.emit("jz", ".dec_err_fatal")
        em.emit("cmp", "r15", "1")
        em.emit("je", ".utf8_loop")
        em.emit("mov", "byte [rbx + rdi]", "0EFh")
        em.emit("mov", "byte [rbx + rdi + 1]", "0BFh")
        em.emit("mov", "byte [rbx + rdi + 2]", "0BDh")
        em.emit("add", "rdi", "3")
        em.emit("jmp", ".utf8_loop")

        # --- ASCII ---
        em.raw_line(".ascii_loop:")
        em.emit("cmp", "rsi", "r13")
        em.emit("jae", ".done")
        em.emit("movzx", "eax", "byte [r12 + 8 + rsi]")
        em.emit("inc", "rsi")
        em.emit("test", "al", "al")
        em.emit("js", ".ascii_bad")
        em.emit("mov", "[rbx + rdi]", "al")
        em.emit("inc", "rdi")
        em.emit("jmp", ".ascii_loop")
        em.raw_line(".ascii_bad:")
        em.emit("test", "r15", "r15")
        em.emit("jz", ".dec_err_fatal")
        em.emit("cmp", "r15", "1")
        em.emit("je", ".ascii_loop")
        em.emit("mov", "byte [rbx + rdi]", "0EFh")
        em.emit("mov", "byte [rbx + rdi + 1]", "0BFh")
        em.emit("mov", "byte [rbx + rdi + 2]", "0BDh")
        em.emit("add", "rdi", "3")
        em.emit("jmp", ".ascii_loop")

        # --- LATIN-1 ---
        em.raw_line(".latin1_loop:")
        em.emit("cmp", "rsi", "r13")
        em.emit("jae", ".done")
        em.emit("movzx", "eax", "byte [r12 + 8 + rsi]")
        em.emit("inc", "rsi")
        em.emit("cmp", "eax", "080h")
        em.emit("jae", ".lat_hi")
        em.emit("mov", "[rbx + rdi]", "al")
        em.emit("inc", "rdi")
        em.emit("jmp", ".latin1_loop")
        em.raw_line(".lat_hi:")
        em.emit("mov", "edx", "eax")
        em.emit("shr", "edx", "6")
        em.emit("or", "edx", "0C0h")
        em.emit("mov", "[rbx + rdi]", "dl")
        em.emit("and", "eax", "03Fh")
        em.emit("or", "eax", "080h")
        em.emit("mov", "[rbx + rdi + 1]", "al")
        em.emit("add", "rdi", "2")
        em.emit("jmp", ".latin1_loop")

        # --- CP1251 / CP866 ---
        em.raw_line(".cp1251_setup:")
        em.emit("mov", "r11", "_rt_cp1251_tbl")
        em.emit("jmp", ".cp_loop")
        em.raw_line(".cp866_setup:")
        em.emit("mov", "r11", "_rt_cp866_tbl")
        em.raw_line(".cp_loop:")
        em.emit("cmp", "rsi", "r13")
        em.emit("jae", ".done")
        em.emit("movzx", "eax", "byte [r12 + 8 + rsi]")
        em.emit("inc", "rsi")
        em.emit("cmp", "eax", "080h")
        em.emit("jae", ".cp_hi")
        em.emit("mov", "[rbx + rdi]", "al")
        em.emit("inc", "rdi")
        em.emit("jmp", ".cp_loop")
        em.raw_line(".cp_hi:")
        em.emit("sub", "eax", "128")
        em.emit("movzx", "eax", "word [r11 + rax * 2]")
        em.emit("cmp", "eax", "0FFFFh")
        em.emit("je", ".cp_bad")
        em.emit("mov", "r10", ".cp_loop")
        em.emit("jmp", ".emit_cp")
        em.raw_line(".cp_bad:")
        em.emit("test", "r15", "r15")
        em.emit("jz", ".dec_err_fatal")
        em.emit("cmp", "r15", "1")
        em.emit("je", ".cp_loop")
        em.emit("mov", "byte [rbx + rdi]", "0EFh")
        em.emit("mov", "byte [rbx + rdi + 1]", "0BFh")
        em.emit("mov", "byte [rbx + rdi + 2]", "0BDh")
        em.emit("add", "rdi", "3")
        em.emit("jmp", ".cp_loop")

        # --- UTF-16LE / UTF-16BE ---
        em.raw_line(".u16_loop:")
        em.emit("cmp", "rsi", "r13")
        em.emit("jae", ".done")
        em.emit("lea", "rcx", "[rsi + 2]")
        em.emit("cmp", "rcx", "r13")
        em.emit("ja", ".u16_odd")
        em.emit("movzx", "eax", "byte [r12 + 8 + rsi]")
        em.emit("movzx", "edx", "byte [r12 + 9 + rsi]")
        em.emit("cmp", "r14", str(CODEC_UTF16BE))
        em.emit("jne", ".u16_le1")
        em.emit("shl", "eax", "8")
        em.emit("or", "eax", "edx")
        em.emit("jmp", ".u16_got1")
        em.raw_line(".u16_le1:")
        em.emit("shl", "edx", "8")
        em.emit("or", "eax", "edx")
        em.raw_line(".u16_got1:")
        em.emit("add", "rsi", "2")
        em.emit("cmp", "eax", "0D800h")
        em.emit("jb", ".u16_emit")
        em.emit("cmp", "eax", "0DBFFh")
        em.emit("ja", ".u16_chk_lo")
        # High surrogate: try pair
        em.emit("lea", "rcx", "[rsi + 2]")
        em.emit("cmp", "rcx", "r13")
        em.emit("ja", ".u16_bad")
        em.emit("movzx", "r8d", "byte [r12 + 8 + rsi]")
        em.emit("movzx", "r9d", "byte [r12 + 9 + rsi]")
        em.emit("cmp", "r14", str(CODEC_UTF16BE))
        em.emit("jne", ".u16_le2")
        em.emit("shl", "r8d", "8")
        em.emit("or", "r8d", "r9d")
        em.emit("jmp", ".u16_got2")
        em.raw_line(".u16_le2:")
        em.emit("shl", "r9d", "8")
        em.emit("or", "r8d", "r9d")
        em.raw_line(".u16_got2:")
        em.emit("cmp", "r8d", "0DC00h")
        em.emit("jb", ".u16_bad")
        em.emit("cmp", "r8d", "0DFFFh")
        em.emit("ja", ".u16_bad")
        em.emit("add", "rsi", "2")
        em.emit("sub", "eax", "0D800h")
        em.emit("shl", "eax", "10")
        em.emit("sub", "r8d", "0DC00h")
        em.emit("add", "eax", "r8d")
        em.emit("add", "eax", "010000h")
        em.raw_line(".u16_emit:")
        em.emit("mov", "r10", ".u16_loop")
        em.emit("jmp", ".emit_cp")
        em.raw_line(".u16_chk_lo:")
        em.emit("cmp", "eax", "0DFFFh")
        em.emit("ja", ".u16_emit")
        em.raw_line(".u16_bad:")
        em.emit("test", "r15", "r15")
        em.emit("jz", ".dec_err_fatal")
        em.emit("cmp", "r15", "1")
        em.emit("je", ".u16_loop")
        em.emit("mov", "byte [rbx + rdi]", "0EFh")
        em.emit("mov", "byte [rbx + rdi + 1]", "0BFh")
        em.emit("mov", "byte [rbx + rdi + 2]", "0BDh")
        em.emit("add", "rdi", "3")
        em.emit("jmp", ".u16_loop")
        em.raw_line(".u16_odd:")
        em.emit("mov", "rsi", "r13")
        em.emit("jmp", ".u16_bad")

        # --- Shared UTF-8 encoder for codepoint eax, returning to [r10] ---
        em.raw_line(".emit_cp:")
        em.emit("cmp", "eax", "080h")
        em.emit("jae", ".ecp_2")
        em.emit("mov", "[rbx + rdi]", "al")
        em.emit("inc", "rdi")
        em.emit("jmp", "r10")
        em.raw_line(".ecp_2:")
        em.emit("cmp", "eax", "0800h")
        em.emit("jae", ".ecp_3")
        em.emit("mov", "edx", "eax")
        em.emit("shr", "edx", "6")
        em.emit("or", "edx", "0C0h")
        em.emit("mov", "[rbx + rdi]", "dl")
        em.emit("and", "eax", "03Fh")
        em.emit("or", "eax", "080h")
        em.emit("mov", "[rbx + rdi + 1]", "al")
        em.emit("add", "rdi", "2")
        em.emit("jmp", "r10")
        em.raw_line(".ecp_3:")
        em.emit("cmp", "eax", "010000h")
        em.emit("jae", ".ecp_4")
        em.emit("mov", "edx", "eax")
        em.emit("shr", "edx", "12")
        em.emit("or", "edx", "0E0h")
        em.emit("mov", "[rbx + rdi]", "dl")
        em.emit("mov", "edx", "eax")
        em.emit("shr", "edx", "6")
        em.emit("and", "edx", "03Fh")
        em.emit("or", "edx", "080h")
        em.emit("mov", "[rbx + rdi + 1]", "dl")
        em.emit("and", "eax", "03Fh")
        em.emit("or", "eax", "080h")
        em.emit("mov", "[rbx + rdi + 2]", "al")
        em.emit("add", "rdi", "3")
        em.emit("jmp", "r10")
        em.raw_line(".ecp_4:")
        em.emit("mov", "edx", "eax")
        em.emit("shr", "edx", "18")
        em.emit("or", "edx", "0F0h")
        em.emit("mov", "[rbx + rdi]", "dl")
        em.emit("mov", "edx", "eax")
        em.emit("shr", "edx", "12")
        em.emit("and", "edx", "03Fh")
        em.emit("or", "edx", "080h")
        em.emit("mov", "[rbx + rdi + 1]", "dl")
        em.emit("mov", "edx", "eax")
        em.emit("shr", "edx", "6")
        em.emit("and", "edx", "03Fh")
        em.emit("or", "edx", "080h")
        em.emit("mov", "[rbx + rdi + 2]", "dl")
        em.emit("and", "eax", "03Fh")
        em.emit("or", "eax", "080h")
        em.emit("mov", "[rbx + rdi + 3]", "al")
        em.emit("add", "rdi", "4")
        em.emit("jmp", "r10")

        em.raw_line(".dec_err_fatal:")
        em.emit("mov", arg1, "_rt_err_decode")
        em.emit("mov", arg2, "25")
        em.emit("call", "_rt_write_err_exit")

        em.raw_line(".done:")
        em.emit("mov", "[rbx - 8]", "rdi")
        em.emit("mov", "byte [rbx + rdi]", "0")
        em.emit("mov", "rax", "rbx")
        em.emit("add", "rsp", frame)
        em.emit("pop", "r15")
        em.emit("pop", "r14")
        em.emit("pop", "r13")
        em.emit("pop", "r12")
        em.emit("pop", "rdi")
        em.emit("pop", "rsi")
        em.emit("pop", "rbx")
        em.emit("ret")


def emit_rt_str_encode(em: AsmEmitter, *, target: str) -> None:
    """Encode SDS str* with packed flags -> BytesBox*."""
    is_win = target == "win64"
    arg1 = "rcx" if is_win else "rdi"
    arg2 = "rdx" if is_win else "rsi"
    strlen_fn = "FasmStrLen" if is_win else "_rt_strlen"
    frame = "40" if is_win else "8"

    _fn(em, "_rt_str_encode")
    with em.indented():
        em.emit("push", "rbx")
        em.emit("push", "rsi")
        em.emit("push", "rdi")
        em.emit("push", "r12")
        em.emit("push", "r13")
        em.emit("push", "r14")
        em.emit("push", "r15")
        em.emit("sub", "rsp", frame)
        em.emit("mov", "r12", arg1)       # str*
        em.emit("mov", "r14", arg2)
        em.emit("and", "r14", "0FFh")     # codec_id
        em.emit("mov", "r15", arg2)
        em.emit("shr", "r15", "8")
        em.emit("and", "r15", "0FFh")     # err_mode
        em.emit("call", strlen_fn)
        em.emit("mov", "r13", "rax")      # in_len

        # Fast paths for UTF-8 and UTF-8-SIG
        em.emit("test", "r14", "r14")
        em.emit("jz", ".fast_utf8")
        em.emit("cmp", "r14", str(CODEC_UTF8_SIG))
        em.emit("je", ".fast_utf8_sig")

        # Worst-case buffer: in_len * 2 + 4 bytes + 9 header/NUL
        em.emit("lea", arg1, "[r13 * 2 + 13]")
        em.emit("call", "_rt_alloc_atomic")
        em.emit("mov", "rbx", "rax")
        em.emit("xor", "esi", "esi")      # read offset i
        em.emit("xor", "edi", "edi")      # write offset o
        em.emit("cmp", "r14", str(CODEC_CP1251))
        em.emit("jne", ".chk_cp866")
        em.emit("mov", "r11", "_rt_cp1251_tbl")
        em.emit("jmp", ".cp_loop")
        em.raw_line(".chk_cp866:")
        em.emit("cmp", "r14", str(CODEC_CP866))
        em.emit("jne", ".cp_loop")
        em.emit("mov", "r11", "_rt_cp866_tbl")

        # --- Decode one UTF-8 codepoint from [r12 + rsi .. r13) into eax ---
        em.raw_line(".cp_loop:")
        em.emit("cmp", "rsi", "r13")
        em.emit("jae", ".done")
        em.emit("movzx", "eax", "byte [r12 + rsi]")
        em.emit("inc", "rsi")
        em.emit("cmp", "eax", "080h")
        em.emit("jb", ".have_cp")
        em.emit("cmp", "eax", "0C2h")
        em.emit("jb", ".bad_src")
        em.emit("cmp", "eax", "0DFh")
        em.emit("jbe", ".dec2")
        em.emit("cmp", "eax", "0EFh")
        em.emit("jbe", ".dec3")
        em.emit("cmp", "eax", "0F4h")
        em.emit("jbe", ".dec4")
        em.raw_line(".bad_src:")
        em.emit("mov", "eax", "0FFFDh")
        em.emit("jmp", ".have_cp")
        em.raw_line(".dec2:")
        em.emit("cmp", "rsi", "r13")
        em.emit("jae", ".bad_src")
        em.emit("and", "eax", "01Fh")
        em.emit("shl", "eax", "6")
        em.emit("movzx", "edx", "byte [r12 + rsi]")
        em.emit("inc", "rsi")
        em.emit("and", "edx", "03Fh")
        em.emit("or", "eax", "edx")
        em.emit("jmp", ".have_cp")
        em.raw_line(".dec3:")
        em.emit("lea", "rcx", "[rsi + 1]")
        em.emit("cmp", "rcx", "r13")
        em.emit("jae", ".bad_src")
        em.emit("and", "eax", "0Fh")
        em.emit("shl", "eax", "12")
        em.emit("movzx", "edx", "byte [r12 + rsi]")
        em.emit("and", "edx", "03Fh")
        em.emit("shl", "edx", "6")
        em.emit("or", "eax", "edx")
        em.emit("movzx", "edx", "byte [r12 + rsi + 1]")
        em.emit("and", "edx", "03Fh")
        em.emit("or", "eax", "edx")
        em.emit("add", "rsi", "2")
        em.emit("jmp", ".have_cp")
        em.raw_line(".dec4:")
        em.emit("lea", "rcx", "[rsi + 2]")
        em.emit("cmp", "rcx", "r13")
        em.emit("jae", ".bad_src")
        em.emit("and", "eax", "7")
        em.emit("shl", "eax", "18")
        em.emit("movzx", "edx", "byte [r12 + rsi]")
        em.emit("and", "edx", "03Fh")
        em.emit("shl", "edx", "12")
        em.emit("or", "eax", "edx")
        em.emit("movzx", "edx", "byte [r12 + rsi + 1]")
        em.emit("and", "edx", "03Fh")
        em.emit("shl", "edx", "6")
        em.emit("or", "eax", "edx")
        em.emit("movzx", "edx", "byte [r12 + rsi + 2]")
        em.emit("and", "edx", "03Fh")
        em.emit("or", "eax", "edx")
        em.emit("add", "rsi", "3")

        em.raw_line(".have_cp:")
        em.emit("cmp", "r14", str(CODEC_ASCII))
        em.emit("je", ".enc_ascii")
        em.emit("cmp", "r14", str(CODEC_LATIN1))
        em.emit("je", ".enc_latin1")
        em.emit("cmp", "r14", str(CODEC_UTF16LE))
        em.emit("je", ".enc_u16")
        em.emit("cmp", "r14", str(CODEC_UTF16BE))
        em.emit("je", ".enc_u16")
        # CP1251 / CP866 (r11 holds table pointer)
        em.emit("cmp", "eax", "080h")
        em.emit("jb", ".store_1")
        em.emit("cmp", "eax", "0FFFFh")
        em.emit("jae", ".enc_bad")
        em.emit("xor", "ecx", "ecx")
        em.raw_line(".cp_scan:")
        em.emit("cmp", "ecx", "128")
        em.emit("jae", ".enc_bad")
        em.emit("movzx", "edx", "word [r11 + rcx * 2]")
        em.emit("cmp", "edx", "eax")
        em.emit("je", ".cp_found")
        em.emit("inc", "ecx")
        em.emit("jmp", ".cp_scan")
        em.raw_line(".cp_found:")
        em.emit("lea", "eax", "[ecx + 128]")
        em.emit("jmp", ".store_1")

        em.raw_line(".enc_ascii:")
        em.emit("cmp", "eax", "080h")
        em.emit("jae", ".enc_bad")
        em.emit("jmp", ".store_1")

        em.raw_line(".enc_latin1:")
        em.emit("cmp", "eax", "0100h")
        em.emit("jae", ".enc_bad")
        em.raw_line(".store_1:")
        em.emit("mov", "[rbx + 8 + rdi]", "al")
        em.emit("inc", "rdi")
        em.emit("jmp", ".cp_loop")

        em.raw_line(".enc_bad:")
        em.emit("test", "r15", "r15")
        em.emit("jz", ".enc_err_fatal")
        em.emit("cmp", "r15", "1")
        em.emit("je", ".cp_loop")
        em.emit("mov", "byte [rbx + 8 + rdi]", "03Fh")  # '?'
        em.emit("inc", "rdi")
        em.emit("jmp", ".cp_loop")

        em.raw_line(".enc_u16:")
        em.emit("cmp", "eax", "010000h")
        em.emit("jae", ".enc_u16_sur")
        em.emit("cmp", "r14", str(CODEC_UTF16BE))
        em.emit("jne", ".u16_wle")
        em.emit("mov", "edx", "eax")
        em.emit("shr", "edx", "8")
        em.emit("mov", "[rbx + 8 + rdi]", "dl")
        em.emit("mov", "[rbx + 9 + rdi]", "al")
        em.emit("add", "rdi", "2")
        em.emit("jmp", ".cp_loop")
        em.raw_line(".u16_wle:")
        em.emit("mov", "[rbx + 8 + rdi]", "ax")
        em.emit("add", "rdi", "2")
        em.emit("jmp", ".cp_loop")
        em.raw_line(".enc_u16_sur:")
        em.emit("sub", "eax", "010000h")
        em.emit("mov", "edx", "eax")
        em.emit("shr", "edx", "10")
        em.emit("or", "edx", "0D800h")
        em.emit("and", "eax", "03FFh")
        em.emit("or", "eax", "0DC00h")
        em.emit("cmp", "r14", str(CODEC_UTF16BE))
        em.emit("jne", ".u16_sle")
        em.emit("mov", "ecx", "edx")
        em.emit("shr", "ecx", "8")
        em.emit("mov", "[rbx + 8 + rdi]", "cl")
        em.emit("mov", "[rbx + 9 + rdi]", "dl")
        em.emit("mov", "ecx", "eax")
        em.emit("shr", "ecx", "8")
        em.emit("mov", "[rbx + 10 + rdi]", "cl")
        em.emit("mov", "[rbx + 11 + rdi]", "al")
        em.emit("add", "rdi", "4")
        em.emit("jmp", ".cp_loop")
        em.raw_line(".u16_sle:")
        em.emit("mov", "[rbx + 8 + rdi]", "dx")
        em.emit("mov", "[rbx + 10 + rdi]", "ax")
        em.emit("add", "rdi", "4")
        em.emit("jmp", ".cp_loop")

        em.raw_line(".fast_utf8:")
        em.emit("lea", arg1, "[r13 + 9]")
        em.emit("call", "_rt_alloc_atomic")
        em.emit("mov", "rbx", "rax")
        em.emit("lea", "rdi", "[rbx + 8]")
        em.emit("mov", "rsi", "r12")
        em.emit("mov", "rcx", "r13")
        em.emit("rep", "movsb")
        em.emit("mov", "rdi", "r13")
        em.emit("jmp", ".done")

        em.raw_line(".fast_utf8_sig:")
        em.emit("lea", arg1, "[r13 + 12]")
        em.emit("call", "_rt_alloc_atomic")
        em.emit("mov", "rbx", "rax")
        em.emit("mov", "byte [rbx + 8]", "0EFh")
        em.emit("mov", "byte [rbx + 9]", "0BBh")
        em.emit("mov", "byte [rbx + 10]", "0BFh")
        em.emit("lea", "rdi", "[rbx + 11]")
        em.emit("mov", "rsi", "r12")
        em.emit("mov", "rcx", "r13")
        em.emit("rep", "movsb")
        em.emit("lea", "rdi", "[r13 + 3]")
        em.emit("jmp", ".done")

        em.raw_line(".enc_err_fatal:")
        em.emit("mov", arg1, "_rt_err_encode")
        em.emit("mov", arg2, "26")
        em.emit("call", "_rt_write_err_exit")

        em.raw_line(".done:")
        em.emit("mov", "[rbx]", "rdi")
        em.emit("mov", "byte [rbx + 8 + rdi]", "0")
        em.emit("mov", "rax", "rbx")
        em.emit("add", "rsp", frame)
        em.emit("pop", "r15")
        em.emit("pop", "r14")
        em.emit("pop", "r13")
        em.emit("pop", "r12")
        em.emit("pop", "rdi")
        em.emit("pop", "rsi")
        em.emit("pop", "rbx")
        em.emit("ret")
