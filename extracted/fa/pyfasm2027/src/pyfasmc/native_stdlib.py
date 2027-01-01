"""Native pure-FASM stdlib intrinsic specs (Win64 + Linux64 parity, zero CPython/CRT)."""

from __future__ import annotations

from dataclasses import dataclass

from pyfasmc.types import BOOL, BYTES, FLOAT, INT, NONE, STR, ListType, PyType


@dataclass(frozen=True, slots=True)
class NativeFuncSpec:
    """One pure-FASM intrinsic called by pyfasmc's compiled stdlib modules."""

    name: str
    params: tuple[PyType, ...]
    return_type: PyType
    asm_target: str


NATIVE_STDLIB_FUNCTIONS: dict[str, NativeFuncSpec] = {
    "math_sqrt": NativeFuncSpec("math_sqrt", (FLOAT,), FLOAT, "_rt_math_sqrt"),
    "math_fabs": NativeFuncSpec("math_fabs", (FLOAT,), FLOAT, "_rt_math_fabs"),
    "math_floor": NativeFuncSpec("math_floor", (FLOAT,), INT, "_rt_math_floor"),
    "math_ceil": NativeFuncSpec("math_ceil", (FLOAT,), INT, "_rt_math_ceil"),
    "math_trunc": NativeFuncSpec("math_trunc", (FLOAT,), INT, "_rt_math_trunc"),
    "math_isnan": NativeFuncSpec("math_isnan", (FLOAT,), BOOL, "_rt_math_isnan"),
    "math_isinf": NativeFuncSpec("math_isinf", (FLOAT,), BOOL, "_rt_math_isinf"),
    "math_isfinite": NativeFuncSpec("math_isfinite", (FLOAT,), BOOL, "_rt_math_isfinite"),
    "math_sin": NativeFuncSpec("math_sin", (FLOAT,), FLOAT, "_rt_math_sin"),
    "math_cos": NativeFuncSpec("math_cos", (FLOAT,), FLOAT, "_rt_math_cos"),
    "math_tan": NativeFuncSpec("math_tan", (FLOAT,), FLOAT, "_rt_math_tan"),
    "math_atan2": NativeFuncSpec("math_atan2", (FLOAT, FLOAT), FLOAT, "_rt_math_atan2"),
    "math_exp": NativeFuncSpec("math_exp", (FLOAT,), FLOAT, "_rt_math_exp"),
    "math_log": NativeFuncSpec("math_log", (FLOAT,), FLOAT, "_rt_math_log"),
    "math_log2": NativeFuncSpec("math_log2", (FLOAT,), FLOAT, "_rt_math_log2"),
    "math_log10": NativeFuncSpec("math_log10", (FLOAT,), FLOAT, "_rt_math_log10"),
    "math_pow": NativeFuncSpec("math_pow", (FLOAT, FLOAT), FLOAT, "_rt_math_pow"),
    "sys_exit": NativeFuncSpec("sys_exit", (INT,), NONE, "_rt_sys_exit"),
    "os_exists": NativeFuncSpec("os_exists", (STR,), BOOL, "_rt_os_exists"),
    "os_isfile": NativeFuncSpec("os_isfile", (STR,), BOOL, "_rt_os_isfile"),
    "os_isdir": NativeFuncSpec("os_isdir", (STR,), BOOL, "_rt_os_isdir"),
    "os_remove": NativeFuncSpec("os_remove", (STR,), NONE, "_rt_os_remove"),
    "os_getcwd": NativeFuncSpec("os_getcwd", (), STR, "_rt_os_getcwd"),
    "os_disk_total": NativeFuncSpec("os_disk_total", (STR,), INT, "_rt_os_disk_total"),
    "os_disk_free": NativeFuncSpec("os_disk_free", (STR,), INT, "_rt_os_disk_free"),
    "os_filesize": NativeFuncSpec("os_filesize", (STR,), INT, "_rt_os_filesize"),
    "os_filemtime": NativeFuncSpec("os_filemtime", (STR,), INT, "_rt_os_filemtime"),
    # Pure-FASM numpy (SSE2 float64 contiguous NdArray over sdk/include/numpy_fast.inc)
    "np_alloc": NativeFuncSpec("np_alloc", (INT, INT, INT), INT, "_rt_np_alloc"),
    "np_fill": NativeFuncSpec("np_fill", (INT, FLOAT), NONE, "_rt_np_fill"),
    "np_size": NativeFuncSpec("np_size", (INT,), INT, "_rt_np_size"),
    "np_rows": NativeFuncSpec("np_rows", (INT,), INT, "_rt_np_rows"),
    "np_cols": NativeFuncSpec("np_cols", (INT,), INT, "_rt_np_cols"),
    "np_get": NativeFuncSpec("np_get", (INT, INT), FLOAT, "_rt_np_get"),
    "np_set": NativeFuncSpec("np_set", (INT, INT, FLOAT), NONE, "_rt_np_set"),
    "np_get2": NativeFuncSpec("np_get2", (INT, INT, INT), FLOAT, "_rt_np_get2"),
    "np_set2": NativeFuncSpec("np_set2", (INT, INT, INT, FLOAT), NONE, "_rt_np_set2"),
    "np_add": NativeFuncSpec("np_add", (INT, INT), INT, "_rt_np_add"),
    "np_sub": NativeFuncSpec("np_sub", (INT, INT), INT, "_rt_np_sub"),
    "np_mul": NativeFuncSpec("np_mul", (INT, INT), INT, "_rt_np_mul"),
    "np_div": NativeFuncSpec("np_div", (INT, INT), INT, "_rt_np_div"),
    "np_scale": NativeFuncSpec("np_scale", (INT, FLOAT), INT, "_rt_np_scale"),
    "np_dot": NativeFuncSpec("np_dot", (INT, INT), FLOAT, "_rt_np_dot"),
    "np_sum": NativeFuncSpec("np_sum", (INT,), FLOAT, "_rt_np_sum"),
    "np_min": NativeFuncSpec("np_min", (INT,), FLOAT, "_rt_np_min"),
    "np_max": NativeFuncSpec("np_max", (INT,), FLOAT, "_rt_np_max"),
    "np_matmul": NativeFuncSpec("np_matmul", (INT, INT), INT, "_rt_np_matmul"),
    "np_transpose": NativeFuncSpec("np_transpose", (INT,), INT, "_rt_np_transpose"),
    # Pure-FASM pygame (software BGRA framebuffer + Win32/GDI32 over sdk/include/pygame_win64.inc)
    "pg_surf_new": NativeFuncSpec("pg_surf_new", (INT, INT), INT, "_rt_pg_surf_new"),
    "pg_fill": NativeFuncSpec("pg_fill", (INT, INT), NONE, "_rt_pg_fill"),
    "pg_set_pixel": NativeFuncSpec("pg_set_pixel", (INT, INT, INT, INT), NONE, "_rt_pg_set_pixel"),
    "pg_get_pixel": NativeFuncSpec("pg_get_pixel", (INT, INT, INT), INT, "_rt_pg_get_pixel"),
    "pg_draw_rect": NativeFuncSpec(
        "pg_draw_rect", (INT, INT, INT, INT, INT, INT), NONE, "_rt_pg_draw_rect"
    ),
    "pg_draw_circle": NativeFuncSpec(
        "pg_draw_circle", (INT, INT, INT, INT, INT), NONE, "_rt_pg_draw_circle"
    ),
    "pg_draw_line": NativeFuncSpec(
        "pg_draw_line", (INT, INT, INT, INT, INT, INT), NONE, "_rt_pg_draw_line"
    ),
    "pg_open_window": NativeFuncSpec("pg_open_window", (STR, INT, INT), INT, "_rt_pg_open_window"),
    "pg_flip": NativeFuncSpec("pg_flip", (INT, INT), NONE, "_rt_pg_flip"),
    "pg_poll_events": NativeFuncSpec("pg_poll_events", (INT,), BOOL, "_rt_pg_poll_events"),
    "pg_close_window": NativeFuncSpec("pg_close_window", (INT,), NONE, "_rt_pg_close_window"),
    "pg_key_down": NativeFuncSpec("pg_key_down", (INT,), BOOL, "_rt_pg_key_down"),
    "pg_delay": NativeFuncSpec("pg_delay", (INT,), NONE, "_rt_pg_delay"),
    "pg_ticks": NativeFuncSpec("pg_ticks", (), INT, "_rt_pg_ticks"),
    # Stage-10 intrinsics: time, bytes builder, and f-string format helpers
    "time_monotonic": NativeFuncSpec("time_monotonic", (), FLOAT, "_rt_time_monotonic"),
    "time_wall": NativeFuncSpec("time_wall", (), FLOAT, "_rt_time_wall"),
    "time_sleep": NativeFuncSpec("time_sleep", (FLOAT,), NONE, "_rt_time_sleep"),
    "bytes_from_list": NativeFuncSpec(
        "bytes_from_list", (ListType(INT),), BYTES, "_rt_bytes_from_list"
    ),
    "fmt_int_base": NativeFuncSpec("fmt_int_base", (INT, INT, BOOL), STR, "_rt_int_to_base"),
    "fmt_float_fixed": NativeFuncSpec("fmt_float_fixed", (FLOAT, INT), STR, "_rt_float_to_fixed"),
    # Stage-298 conservative mark-and-sweep GC intrinsics
    "gc_collect": NativeFuncSpec("gc_collect", (), INT, "_rt_gc_collect"),
    "gc_enable": NativeFuncSpec("gc_enable", (), NONE, "_rt_gc_enable"),
    "gc_disable": NativeFuncSpec("gc_disable", (), NONE, "_rt_gc_disable"),
    "gc_isenabled": NativeFuncSpec("gc_isenabled", (), BOOL, "_rt_gc_isenabled"),
    # Stage-11/297 intrinsics: str/bytes bridge, codecs, bytes methods, and float64 bitcasts
    "codec_resolve": NativeFuncSpec("codec_resolve", (STR, STR), INT, "_rt_codec_resolve"),
    "str_encode": NativeFuncSpec("str_encode", (STR, INT), BYTES, "_rt_str_encode"),
    "bytes_decode": NativeFuncSpec("bytes_decode", (BYTES, INT), STR, "_rt_bytes_decode"),
    "bytes_zero": NativeFuncSpec("bytes_zero", (INT,), BYTES, "_rt_bytes_zero"),
    "bytes_mul": NativeFuncSpec("bytes_mul", (BYTES, INT), BYTES, "_rt_bytes_mul"),
    "bytes_hex": NativeFuncSpec("bytes_hex", (BYTES,), STR, "_rt_bytes_hex"),
    "bytes_contains_int": NativeFuncSpec(
        "bytes_contains_int", (BYTES, INT), BOOL, "_rt_bytes_contains_int"
    ),
    "bytes_contains_bytes": NativeFuncSpec(
        "bytes_contains_bytes", (BYTES, BYTES), BOOL, "_rt_bytes_contains_bytes"
    ),
    "bytes_startswith": NativeFuncSpec(
        "bytes_startswith", (BYTES, BYTES), BOOL, "_rt_bytes_startswith"
    ),
    "bytes_endswith": NativeFuncSpec("bytes_endswith", (BYTES, BYTES), BOOL, "_rt_bytes_endswith"),
    "bytes_find": NativeFuncSpec("bytes_find", (BYTES, BYTES), INT, "_rt_bytes_find"),
    "float_to_bits": NativeFuncSpec("float_to_bits", (FLOAT,), INT, "_rt_float_to_bits"),
    "bits_to_float": NativeFuncSpec("bits_to_float", (INT,), FLOAT, "_rt_bits_to_float"),
    # Stage-12 intrinsics: abspath, module-level PRNG, enhanced pygame (alpha/fonts/events/audio)
    "os_abspath": NativeFuncSpec("os_abspath", (STR,), STR, "_rt_os_abspath"),
    "rng_seed": NativeFuncSpec("rng_seed", (INT,), NONE, "_rt_rng_seed"),
    "rng_next_u64": NativeFuncSpec("rng_next_u64", (), INT, "_rt_rng_next_u64"),
    "pg_blit": NativeFuncSpec("pg_blit", (INT, INT, INT, INT, INT), NONE, "_rt_pg_blit"),
    "pg_draw_rect_ex": NativeFuncSpec(
        "pg_draw_rect_ex",
        (INT, INT, INT, INT, INT, INT, INT, INT),
        NONE,
        "_rt_pg_draw_rect_ex",
    ),
    "pg_draw_circle_ex": NativeFuncSpec(
        "pg_draw_circle_ex",
        (INT, INT, INT, INT, INT, INT),
        NONE,
        "_rt_pg_draw_circle_ex",
    ),
    "pg_render_text": NativeFuncSpec(
        "pg_render_text", (STR, STR, INT, BOOL, INT), INT, "_rt_pg_render_text"
    ),
    "pg_ev_next": NativeFuncSpec("pg_ev_next", (), INT, "_rt_pg_ev_next"),
    "pg_ev_arg": NativeFuncSpec("pg_ev_arg", (INT,), INT, "_rt_pg_ev_arg"),
    "pg_set_caption": NativeFuncSpec("pg_set_caption", (INT, STR), NONE, "_rt_pg_set_caption"),
    "pg_set_cursor_visible": NativeFuncSpec(
        "pg_set_cursor_visible", (BOOL,), NONE, "_rt_pg_set_cursor_visible"
    ),
    "pg_mouse_x": NativeFuncSpec("pg_mouse_x", (INT,), INT, "_rt_pg_mouse_x"),
    "pg_mouse_y": NativeFuncSpec("pg_mouse_y", (INT,), INT, "_rt_pg_mouse_y"),
    "pg_mouse_buttons": NativeFuncSpec("pg_mouse_buttons", (), INT, "_rt_pg_mouse_buttons"),
    "pg_play_wav_mem": NativeFuncSpec("pg_play_wav_mem", (BYTES,), NONE, "_rt_pg_play_wav_mem"),
    "pg_surf_width": NativeFuncSpec("pg_surf_width", (INT,), INT, "_rt_pg_surf_width"),
    "pg_surf_height": NativeFuncSpec("pg_surf_height", (INT,), INT, "_rt_pg_surf_height"),
    "pg_set_active_window": NativeFuncSpec(
        "pg_set_active_window", (INT, INT), NONE, "_rt_pg_set_active_window"
    ),
    "pg_active_hwnd": NativeFuncSpec("pg_active_hwnd", (), INT, "_rt_pg_active_hwnd"),
    "pg_active_surf": NativeFuncSpec("pg_active_surf", (), INT, "_rt_pg_active_surf"),
    # Stage-17 intrinsics: os.name, os.getenv, and sys.stderr output
    "os_name": NativeFuncSpec("os_name", (), STR, "_rt_os_name"),
    "os_getenv": NativeFuncSpec("os_getenv", (STR, STR), STR, "_rt_os_getenv"),
    "sys_stderr_write": NativeFuncSpec("sys_stderr_write", (STR,), NONE, "_rt_stderr_write"),
    # Stage-18 intrinsics: Win32 UTF-16 clipboard & window icons for GUI frameworks
    "clipboard_set": NativeFuncSpec("clipboard_set", (STR,), NONE, "_rt_clipboard_set"),
    "clipboard_get": NativeFuncSpec("clipboard_get", (), STR, "_rt_clipboard_get"),
    "dlg_message_box": NativeFuncSpec(
        "dlg_message_box", (INT, STR, STR, INT), INT, "_rt_dlg_message_box"
    ),
    "dlg_open_file": NativeFuncSpec(
        "dlg_open_file",
        (INT, STR, STR, STR, STR, BOOL, BOOL, STR),
        STR,
        "_rt_dlg_open_file",
    ),
    "dlg_pick_folder": NativeFuncSpec(
        "dlg_pick_folder", (INT, STR, STR), STR, "_rt_dlg_pick_folder"
    ),
    "dlg_choose_color": NativeFuncSpec(
        "dlg_choose_color", (INT, INT), INT, "_rt_dlg_choose_color"
    ),
    "pg_set_icon": NativeFuncSpec("pg_set_icon", (INT, INT), NONE, "_rt_pg_set_icon"),
    "pg_surf_free": NativeFuncSpec("pg_surf_free", (INT,), NONE, "_rt_pg_surf_free"),
    # Stage-19 intrinsics: Winsock2 / POSIX TCP sockets for pure-FASM FastAPI & uvicorn
    "tcp_listen": NativeFuncSpec("tcp_listen", (STR, INT), INT, "_rt_tcp_listen"),
    "tcp_connect": NativeFuncSpec("tcp_connect", (STR, INT), INT, "_rt_tcp_connect"),
    "tcp_accept": NativeFuncSpec("tcp_accept", (INT,), INT, "_rt_tcp_accept"),
    "tcp_recv": NativeFuncSpec("tcp_recv", (INT, INT), STR, "_rt_tcp_recv"),
    "tcp_send": NativeFuncSpec("tcp_send", (INT, STR), INT, "_rt_tcp_send"),
    "tcp_recv_bytes": NativeFuncSpec("tcp_recv_bytes", (INT, INT), BYTES, "_rt_tcp_recv_bytes"),
    "tcp_send_bytes": NativeFuncSpec("tcp_send_bytes", (INT, BYTES), INT, "_rt_tcp_send_bytes"),
    "tcp_close": NativeFuncSpec("tcp_close", (INT,), NONE, "_rt_tcp_close"),
    # Stage-21 intrinsics: WinInet HTTPS/HTTP client and desktop URL launcher
    "http_request": NativeFuncSpec(
        "http_request",
        (STR, STR, INT, STR, STR, STR, STR, INT),
        STR,
        "_rt_http_request",
    ),
    "browser_open": NativeFuncSpec("browser_open", (STR,), BOOL, "_rt_browser_open"),
    # Stage-23 intrinsics: recursive os.makedirs and Win32 sys.argv command line
    "os_mkdir": NativeFuncSpec("os_mkdir", (STR,), BOOL, "_rt_os_mkdir"),
    "sys_cmdline": NativeFuncSpec("sys_cmdline", (), STR, "_rt_sys_cmdline"),
    # Stage-24 intrinsics: atomic os.replace
    "os_replace": NativeFuncSpec("os_replace", (STR, STR), NONE, "_rt_os_replace"),
    # Stage-88 intrinsics: native sys.stdin reading (Win64 ReadFile / Linux64 sys_read)
    "sys_stdin_readline": NativeFuncSpec(
        "sys_stdin_readline", (), STR, "_rt_sys_stdin_readline"
    ),
    "sys_stdin_read": NativeFuncSpec("sys_stdin_read", (), STR, "_rt_sys_stdin_read"),
    # Stage-109 intrinsics: native directory listing and removal (Win64 / Linux64)
    "os_listdir": NativeFuncSpec("os_listdir", (STR,), STR, "_rt_os_listdir"),
    "os_rmdir": NativeFuncSpec("os_rmdir", (STR,), BOOL, "_rt_os_rmdir"),
    # Stage-153 intrinsics: native subprocess spawner (Win64 CreateProcessA)
    "proc_spawn": NativeFuncSpec("proc_spawn", (STR, STR, BOOL), INT, "_rt_proc_spawn"),
    # Stage-300 intrinsics: OS-level transactional file locking (Win64 LockFileEx / Linux64 flock)
    "file_lock": NativeFuncSpec("file_lock", (STR, BOOL, INT), INT, "_rt_file_lock"),
    "file_unlock": NativeFuncSpec("file_unlock", (INT,), NONE, "_rt_file_unlock"),
}
