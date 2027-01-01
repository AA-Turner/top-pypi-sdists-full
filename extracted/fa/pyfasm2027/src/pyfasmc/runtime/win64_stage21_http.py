"""Stage-21 Win64 runtime helpers: WININET HTTPS/HTTP client and SHELL32 browser launcher."""

from __future__ import annotations

from pyfasmc.backend.emitter import AsmEmitter


def _fn(em: AsmEmitter, name: str) -> None:
    em.blank()
    em.label(name)


def rt_http_request_win64(em: AsmEmitter) -> None:
    """Perform HTTP/HTTPS request via WININET.DLL with TLS, gzip decoding, status, and timeout.

    Args (Win64 ABI):
      rcx = scheme ("http" or "https")
      rdx = host cstr
      r8  = port (int)
      r9  = path+query cstr
      [rbp + 48] = method cstr ("GET", "POST", ...)
      [rbp + 56] = headers cstr ("K: V\\r\\n...")
      [rbp + 64] = body cstr
      [rbp + 72] = timeout_ms (int)
    Returns rax = heap cstr "<status_code>\\n<body>" or "-2\\ntimeout" / "-1\\nerror".
    """
    _fn(em, "_rt_http_request")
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
        em.emit("sub", "rsp", "136")  # 72 + 136 = 208 (16-byte aligned for all calls)

        # Determine HTTPS flag safely without reading past NUL on short schemes.
        em.emit("xor", "r15d", "r15d")
        em.emit("test", "rcx", "rcx")
        em.emit("jz", ".scheme_done")
        for idx, ch in enumerate(("h", "t", "t", "p", "s")):
            disp = f"byte [rcx + {idx}]" if idx else "byte [rcx]"
            em.emit("movzx", "eax", disp)
            em.emit("or", "al", "20h")
            em.emit("cmp", "al", f"'{ch}'")
            em.emit("jne", ".scheme_done")
        em.emit("mov", "r15d", "1")
        em.raw_line(".scheme_done:")

        em.emit("mov", "r12", "rdx")  # host
        em.emit("mov", "dword [rsp + 64]", "r8d")  # port
        em.emit("mov", "r13", "r9")  # path
        em.emit("mov", "rax", "[rbp + 48]")
        em.emit("mov", "[rsp + 72]", "rax")  # method
        em.emit("mov", "rax", "[rbp + 56]")
        em.emit("mov", "[rsp + 80]", "rax")  # headers
        em.emit("mov", "rax", "[rbp + 64]")
        em.emit("mov", "[rsp + 88]", "rax")  # body
        em.emit("mov", "rax", "[rbp + 72]")
        em.emit("cmp", "eax", "0")
        em.emit("jg", ".tm_ok")
        em.emit("mov", "eax", "15000")
        em.raw_line(".tm_ok:")
        em.emit("mov", "dword [rsp + 96]", "eax")  # timeout_ms

        # InternetOpenA(agent, INTERNET_OPEN_TYPE_PRECONFIG=0, 0, 0, 0)
        em.emit("lea", "rcx", "[_rt_str_http_agent]")
        em.emit("invoke", "InternetOpen", "rcx", "0", "0", "0", "0")
        em.emit("test", "rax", "rax")
        em.emit("jz", ".ret_err")
        em.emit("mov", "rbx", "rax")  # hInternet

        # Set connect (2) and receive (6) timeouts, plus HTTP_DECODING (65) for gzip/deflate
        em.emit("lea", "r8", "[rsp + 96]")
        em.emit("invoke", "InternetSetOptionA", "rbx", "2", "r8", "4")
        em.emit("lea", "r8", "[rsp + 96]")
        em.emit("invoke", "InternetSetOptionA", "rbx", "6", "r8", "4")
        em.emit("mov", "dword [rsp + 100]", "1")
        em.emit("lea", "r8", "[rsp + 100]")
        em.emit("invoke", "InternetSetOptionA", "rbx", "65", "r8", "4")

        # InternetConnectA(hInternet, host, port, 0, 0, INTERNET_SERVICE_HTTP=3, 0, 0)
        em.emit("movzx", "r8d", "word [rsp + 64]")
        em.emit("invoke", "InternetConnectA", "rbx", "r12", "r8", "0", "0", "3", "0", "0")
        em.emit("test", "rax", "rax")
        em.emit("jz", ".fail_open")
        em.emit("mov", "r14", "rax")  # hConnect

        # HttpOpenRequestA(hConnect, method, path, "HTTP/1.1", 0, 0, flags, 0)
        em.emit("mov", "eax", "84000000h")  # RELOAD | NO_CACHE_WRITE
        em.emit("test", "r15d", "r15d")
        em.emit("jz", ".flags_ok")
        em.emit("or", "eax", "00800000h")  # INTERNET_FLAG_SECURE
        em.raw_line(".flags_ok:")
        em.emit("mov", "rdx", "[rsp + 72]")
        em.emit("lea", "r9", "[_rt_str_http_ver]")
        em.emit("invoke", "HttpOpenRequestA", "r14", "rdx", "r13", "r9", "0", "0", "rax", "0")
        em.emit("test", "rax", "rax")
        em.emit("jz", ".fail_conn")
        em.emit("mov", "rsi", "rax")  # hReq

        # Measure headers & body lengths
        em.emit("xor", "r12d", "r12d")
        em.emit("mov", "rcx", "[rsp + 80]")
        em.emit("test", "rcx", "rcx")
        em.emit("jz", ".hdr_len_done")
        em.emit("call", "FasmStrLen")
        em.emit("mov", "r12", "rax")
        em.raw_line(".hdr_len_done:")

        em.emit("xor", "r13d", "r13d")
        em.emit("mov", "rcx", "[rsp + 88]")
        em.emit("test", "rcx", "rcx")
        em.emit("jz", ".body_len_done")
        em.emit("call", "FasmStrLen")
        em.emit("mov", "r13", "rax")
        em.raw_line(".body_len_done:")

        em.emit("mov", "rdx", "[rsp + 80]")
        em.emit("test", "r12", "r12")
        em.emit("jnz", ".hdr_ptr_ok")
        em.emit("xor", "edx", "edx")
        em.raw_line(".hdr_ptr_ok:")
        em.emit("mov", "r9", "[rsp + 88]")
        em.emit("test", "r13", "r13")
        em.emit("jnz", ".body_ptr_ok")
        em.emit("xor", "r9d", "r9d")
        em.raw_line(".body_ptr_ok:")

        # HttpSendRequestA(hReq, pHeaders, hdrLen, pBody, bodyLen)
        em.emit("invoke", "HttpSendRequestA", "rsi", "rdx", "r12", "r9", "r13")
        em.emit("test", "eax", "eax")
        em.emit("jz", ".send_failed")

        # HttpQueryInfoA(hReq, HTTP_QUERY_STATUS_CODE | HTTP_QUERY_FLAG_NUMBER, &status, &sz, 0)
        em.emit("mov", "dword [rsp + 100]", "200")
        em.emit("mov", "dword [rsp + 96]", "4")
        em.emit("lea", "r8", "[rsp + 100]")
        em.emit("lea", "r9", "[rsp + 96]")
        em.emit("invoke", "HttpQueryInfoA", "rsi", "20000013h", "r8", "r9", "0")
        em.emit("mov", "r15d", "dword [rsp + 100]")

        # Allocate raw 1 MiB read buffer (keeps gzip bytes intact before checking magic 1F 8B)
        em.emit("mov", "ecx", "1048576")
        em.emit("call", "_rt_alloc")
        em.emit("mov", "[rsp + 104]", "rax")  # rawBuf

        # Read raw response body in loop up to 1 MiB
        em.emit("mov", "r12", "rax")  # raw write cursor
        em.emit("mov", "r13d", "1048576")  # remaining bytes
        em.raw_line(".rloop:")
        em.emit("test", "r13", "r13")
        em.emit("jle", ".rdone")
        em.emit("mov", "dword [rsp + 96]", "0")
        em.emit("lea", "r9", "[rsp + 96]")
        em.emit("invoke", "InternetReadFile", "rsi", "r12", "r13", "r9")
        em.emit("test", "eax", "eax")
        em.emit("jz", ".rdone")
        em.emit("mov", "eax", "dword [rsp + 96]")
        em.emit("test", "eax", "eax")
        em.emit("jz", ".rdone")
        em.emit("add", "r12", "rax")
        em.emit("sub", "r13", "rax")
        em.emit("jmp", ".rloop")
        em.raw_line(".rdone:")
        em.emit("mov", "rax", "[rsp + 104]")
        em.emit("sub", "r12", "rax")
        em.emit("mov", "[rsp + 112]", "r12")  # rawLen

        # Allocate 1 MiB + 64 bytes for "<status>\n<body>\0"
        em.emit("mov", "ecx", "1048640")
        em.emit("call", "_rt_alloc")
        em.emit("mov", "rdi", "rax")

        # Write decimal status code into [rdi..], followed by '\n'
        em.emit("mov", "eax", "r15d")
        em.emit("lea", "r12", "[rsp + 92]")
        em.emit("xor", "ecx", "ecx")
        em.emit("mov", "r10d", "10")
        em.raw_line(".st_digits:")
        em.emit("xor", "edx", "edx")
        em.emit("div", "r10d")
        em.emit("add", "dl", "'0'")
        em.emit("dec", "r12")
        em.emit("mov", "byte [r12]", "dl")
        em.emit("inc", "ecx")
        em.emit("test", "eax", "eax")
        em.emit("jnz", ".st_digits")
        em.emit("mov", "r10", "rdi")
        em.raw_line(".st_copy:")
        em.emit("mov", "al", "byte [r12]")
        em.emit("mov", "byte [r10]", "al")
        em.emit("inc", "r12")
        em.emit("inc", "r10")
        em.emit("dec", "ecx")
        em.emit("jnz", ".st_copy")
        em.emit("mov", "byte [r10]", "10")  # '\n'
        em.emit("inc", "r10")
        em.emit("mov", "[rsp + 128]", "r10")  # bodyDst

        # Fallback gzip decompression when raw bytes start with 0x1F 0x8B
        em.emit("mov", "r12", "[rsp + 104]")  # rawBuf
        em.emit("mov", "r13", "[rsp + 112]")  # rawLen
        em.emit("cmp", "r13", "10")
        em.emit("jb", ".copy_raw")
        em.emit("cmp", "word [r12]", "8B1Fh")
        em.emit("jne", ".copy_raw")
        em.emit("mov", "qword [rsp + 120]", "0")  # outLen
        em.emit("mov", "rcx", "r12")
        em.emit("mov", "rdx", "r13")
        em.emit("mov", "r8", "r10")
        em.emit("mov", "r9d", "1048575")
        em.emit("lea", "r11", "[rsp + 120]")
        em.emit("sub", "rsp", "48")
        em.emit("mov", "[rsp + 32]", "r11")
        em.emit("call", "FasmZlibInflateGzip")
        em.emit("add", "rsp", "48")
        em.emit("test", "eax", "eax")
        em.emit("jnz", ".copy_raw")
        em.emit("mov", "r10", "[rsp + 128]")
        em.emit("mov", "rax", "[rsp + 120]")
        em.emit("mov", "byte [r10 + rax]", "0")
        em.emit("jmp", ".body_done")

        em.raw_line(".copy_raw:")
        em.emit("push", "rsi")
        em.emit("push", "rdi")
        em.emit("mov", "rsi", "[rsp + 120]")  # rawBuf (+16 from 2 pushes)
        em.emit("mov", "rcx", "[rsp + 128]")  # rawLen (+16 from 2 pushes)
        em.emit("mov", "rdi", "[rsp + 144]")  # bodyDst (+16 from 2 pushes)
        em.emit("rep movsb")
        em.emit("mov", "byte [rdi]", "0")
        em.emit("pop", "rdi")
        em.emit("pop", "rsi")

        em.raw_line(".body_done:")
        em.emit("invoke", "InternetCloseHandle", "rsi")
        em.emit("invoke", "InternetCloseHandle", "r14")
        em.emit("invoke", "InternetCloseHandle", "rbx")
        em.emit("mov", "rax", "rdi")
        em.raw_line(".done:")
        em.emit("add", "rsp", "136")
        em.emit("pop", "r15")
        em.emit("pop", "r14")
        em.emit("pop", "r13")
        em.emit("pop", "r12")
        em.emit("pop", "rdi")
        em.emit("pop", "rsi")
        em.emit("pop", "rbx")
        em.emit("pop", "rbp")
        em.emit("ret")

        em.raw_line(".send_failed:")
        em.emit("invoke", "GetLastError")
        em.emit("mov", "r15d", "eax")
        em.emit("invoke", "InternetCloseHandle", "rsi")
        em.emit("invoke", "InternetCloseHandle", "r14")
        em.emit("invoke", "InternetCloseHandle", "rbx")
        em.emit("cmp", "r15d", "12002")  # ERROR_INTERNET_TIMEOUT
        em.emit("jne", ".ret_err")
        em.emit("lea", "rax", "[_rt_str_http_timeout]")
        em.emit("jmp", ".done")

        em.raw_line(".fail_conn:")
        em.emit("invoke", "InternetCloseHandle", "r14")
        em.raw_line(".fail_open:")
        em.emit("invoke", "InternetCloseHandle", "rbx")
        em.raw_line(".ret_err:")
        em.emit("lea", "rax", "[_rt_str_http_err]")
        em.emit("jmp", ".done")


def rt_browser_open_win64(em: AsmEmitter) -> None:
    # rcx = url UTF-8 cstr -> rax = 1 if ShellExecuteW > 32 else 0
    _fn(em, "_rt_browser_open")
    with em.indented():
        em.emit("sub", "rsp", "56")  # aligned; 6-arg invoke uses [rsp+32] & [rsp+40]
        em.emit("call", "_rt_utf8_to_utf16")
        em.emit("lea", "rdx", "[_rt_str_shell_open]")
        em.emit("invoke", "ShellExecuteW", "0", "rdx", "rax", "0", "0", "1")
        em.emit("cmp", "rax", "32")
        em.emit("jg", ".ok")
        em.emit("xor", "eax", "eax")
        em.raw_line(".done:")
        em.emit("add", "rsp", "56")
        em.emit("ret")
        em.raw_line(".ok:")
        em.emit("mov", "eax", "1")
        em.emit("jmp", ".done")
