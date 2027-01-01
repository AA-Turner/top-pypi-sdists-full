"""Pure-FASM Conservative Mark-and-Sweep Garbage Collector (Win64 & Linux64).

Block layout (48-byte 16-byte-aligned header immediately before payload):
  [hdr + 0]  = next_and_mark  (bit 0 = MARK; hdr is 16-byte aligned)
  [hdr + 8]  = prev_hdr
  [hdr + 16] = scan_sz        (0 for GC_FLAG_ATOMIC)
  [hdr + 24] = flags          (0 = normal, 1 = GC_FLAG_ATOMIC, 2 = GC_FLAG_DICT)
  [hdr + 32] = user_ptr       (hdr + 48, or page-safe SDS str ptr for _rt_str_alloc)
  [hdr + 40] = raw_sz         (total OS allocation size including 48-byte header)
"""

from __future__ import annotations

from collections.abc import Callable

from pyfasmc.backend.emitter import AsmEmitter

GC_INITIAL_THRESHOLD = 4 * 1024 * 1024  # 4 MB
GC_HT_INIT_CAP = 1024
GC_MSTACK_INIT_CAP = 8192  # 64 KB of qwords
GC_SLAB_SIZE = 1024 * 1024  # 1 MB Linux64 slab
GC_STR_MAGIC = "05354524C454E3031h"


def _fn(em: AsmEmitter, name: str) -> None:
    em.blank()
    em.label(name)


def make_gc_data_emitters(*, target: str) -> dict[str, Callable[[AsmEmitter], None]]:
    items: dict[str, Callable[[AsmEmitter], None]] = {
        "_rt_gc_head": lambda e: e.data("_rt_gc_head", "dq", "0"),
        "_rt_gc_bytes_live": lambda e: e.data("_rt_gc_bytes_live", "dq", "0"),
        "_rt_gc_threshold": lambda e: e.data(
            "_rt_gc_threshold", "dq", str(GC_INITIAL_THRESHOLD)
        ),
        "_rt_gc_enabled": lambda e: e.data("_rt_gc_enabled", "dq", "1"),
        "_rt_gc_in_progress": lambda e: e.data("_rt_gc_in_progress", "dq", "0"),
        "_rt_gc_ht_ptr": lambda e: e.data("_rt_gc_ht_ptr", "dq", "0"),
        "_rt_gc_ht_cap": lambda e: e.data("_rt_gc_ht_cap", "dq", "0"),
        "_rt_gc_ht_used": lambda e: e.data("_rt_gc_ht_used", "dq", "0"),
        "_rt_gc_ht_tomb": lambda e: e.data("_rt_gc_ht_tomb", "dq", "0"),
        "_rt_gc_min_addr": lambda e: e.data("_rt_gc_min_addr", "dq", "-1"),
        "_rt_gc_max_addr": lambda e: e.data("_rt_gc_max_addr", "dq", "0"),
        "_rt_gc_mstack_ptr": lambda e: e.data("_rt_gc_mstack_ptr", "dq", "0"),
        "_rt_gc_mstack_cap": lambda e: e.data("_rt_gc_mstack_cap", "dq", "0"),
        "_rt_gc_mstack_top": lambda e: e.data("_rt_gc_mstack_top", "dq", "0"),
        "_rt_gc_pin_root": lambda e: e.data("_rt_gc_pin_root", "dq", "0"),
    }
    if target == "linux64":
        items["_rt_l64_freelist"] = lambda e: e.data("_rt_l64_freelist", "dq", "10 dup(0)")
    return items


GC_CORE_DATA_DEPS: tuple[str, ...] = (
    "_rt_gc_head",
    "_rt_gc_bytes_live",
    "_rt_gc_threshold",
    "_rt_gc_enabled",
    "_rt_gc_in_progress",
    "_rt_gc_ht_ptr",
    "_rt_gc_ht_cap",
    "_rt_gc_ht_used",
    "_rt_gc_ht_tomb",
    "_rt_gc_min_addr",
    "_rt_gc_max_addr",
    "_rt_gc_mstack_ptr",
    "_rt_gc_mstack_cap",
    "_rt_gc_mstack_top",
    "_rt_gc_pin_root",
)


def emit_rt_vm_helpers(em: AsmEmitter, *, target: str) -> None:
    """Emit _rt_vm_alloc(size) -> ptr and _rt_vm_free(ptr, size)."""
    if target == "win64":
        _fn(em, "_rt_vm_alloc")
        with em.indented():
            em.emit("sub", "rsp", "40")
            em.emit("mov", "rdx", "rcx")
            em.emit("xor", "ecx", "ecx")
            em.emit("mov", "r8d", "3000h")  # MEM_COMMIT | MEM_RESERVE
            em.emit("mov", "r9d", "4")      # PAGE_READWRITE
            em.emit("invoke", "VirtualAlloc", "rcx", "rdx", "r8d", "r9d")
            em.emit("add", "rsp", "40")
            em.emit("ret")
        _fn(em, "_rt_vm_free")
        with em.indented():
            em.emit("test", "rcx", "rcx")
            em.emit("jz", ".done")
            em.emit("sub", "rsp", "40")
            em.emit("invoke", "VirtualFree", "rcx", "0", "8000h")  # MEM_RELEASE
            em.emit("add", "rsp", "40")
            em.raw_line(".done:")
            em.emit("ret")
    else:
        _fn(em, "_rt_vm_alloc")
        with em.indented():
            # rdi=size -> rax=ptr (0 on failure)
            em.emit("mov", "rsi", "rdi")
            em.emit("xor", "edi", "edi")
            em.emit("mov", "edx", "3")      # PROT_READ | PROT_WRITE
            em.emit("mov", "r10d", "022h")  # MAP_PRIVATE | MAP_ANONYMOUS
            em.emit("mov", "r8", "-1")
            em.emit("xor", "r9d", "r9d")
            em.emit("mov", "eax", "9")      # sys_mmap
            em.emit("syscall")
            em.emit("cmp", "rax", "-4095")
            em.emit("jb", ".ok")
            em.emit("xor", "eax", "eax")
            em.raw_line(".ok:")
            em.emit("ret")
        _fn(em, "_rt_vm_free")
        with em.indented():
            # rdi=ptr, rsi=size
            em.emit("test", "rdi", "rdi")
            em.emit("jz", ".done")
            em.emit("mov", "eax", "11")     # sys_munmap
            em.emit("syscall")
            em.raw_line(".done:")
            em.emit("ret")


def emit_rt_raw_alloc_free(em: AsmEmitter, *, target: str) -> None:
    """Emit _rt_raw_alloc(size) -> (rax=zeroed ptr, rdx=actual raw_sz) and _rt_raw_free(ptr, sz)."""
    if target == "win64":
        _fn(em, "_rt_raw_alloc")
        with em.indented():
            em.emit("push", "rbx")
            em.emit("sub", "rsp", "32")
            em.emit("add", "rcx", "15")
            em.emit("and", "rcx", "-16")
            em.emit("mov", "rbx", "rcx")
            em.emit("mov", "rax", "[_rt_heap]")
            em.emit("test", "rax", "rax")
            em.emit("jnz", ".have_heap")
            em.emit("invoke", "GetProcessHeap")
            em.emit("mov", "[_rt_heap]", "rax")
            em.raw_line(".have_heap:")
            em.emit("invoke", "HeapAlloc", "rax", "8", "rbx")
            em.emit("mov", "rdx", "rbx")
            em.emit("add", "rsp", "32")
            em.emit("pop", "rbx")
            em.emit("ret")
        _fn(em, "_rt_raw_free")
        with em.indented():
            em.emit("test", "rcx", "rcx")
            em.emit("jz", ".done")
            em.emit("sub", "rsp", "40")
            em.emit("mov", "r8", "rcx")
            em.emit("invoke", "HeapFree", "[_rt_heap]", "0", "r8")
            em.emit("add", "rsp", "40")
            em.raw_line(".done:")
            em.emit("ret")
    else:
        # Linux64: 10 size-class buckets (64..32768) carved from 1 MB slabs + direct mmap (>32768).
        _fn(em, "_rt_raw_alloc")
        with em.indented():
            em.emit("push", "rbx")
            em.emit("push", "r12")
            em.emit("cmp", "rdi", "32768")
            em.emit("ja", ".large")
            em.emit("mov", "rcx", "64")
            em.emit("xor", "r12d", "r12d")
            em.raw_line(".b_find:")
            em.emit("cmp", "rdi", "rcx")
            em.emit("jbe", ".b_got")
            em.emit("shl", "rcx", "1")
            em.emit("inc", "r12d")
            em.emit("jmp", ".b_find")
            em.raw_line(".b_got:")
            em.emit("mov", "rbx", "rcx")    # bucket size
            em.emit("lea", "r8", "[_rt_l64_freelist]")
            em.emit("mov", "rax", "[r8 + r12 * 8]")
            em.emit("test", "rax", "rax")
            em.emit("jz", ".slab")
            em.emit("mov", "rcx", "[rax]")
            em.emit("mov", "[r8 + r12 * 8]", "rcx")
            # Zero recycled block
            em.emit("push", "rax")
            em.emit("mov", "rdi", "rax")
            em.emit("mov", "rcx", "rbx")
            em.emit("shr", "rcx", "3")
            em.emit("xor", "eax", "eax")
            em.emit("rep", "stosq")
            em.emit("pop", "rax")
            em.emit("mov", "rdx", "rbx")
            em.emit("pop", "r12")
            em.emit("pop", "rbx")
            em.emit("ret")
            em.raw_line(".slab:")
            em.emit("mov", "rax", "[_rt_brk_cur]")
            em.emit("lea", "rcx", "[rax + rbx]")
            em.emit("cmp", "rcx", "[_rt_brk_end]")
            em.emit("jbe", ".bump")
            em.emit("mov", "edi", str(GC_SLAB_SIZE))
            em.emit("call", "_rt_vm_alloc")
            em.emit("test", "rax", "rax")
            em.emit("jz", ".oom_ret")
            em.emit("mov", "[_rt_brk_cur]", "rax")
            em.emit("lea", "rcx", "[rax + " + str(GC_SLAB_SIZE) + "]")
            em.emit("mov", "[_rt_brk_end]", "rcx")
            em.emit("lea", "rcx", "[rax + rbx]")
            em.raw_line(".bump:")
            em.emit("mov", "[_rt_brk_cur]", "rcx")
            em.emit("mov", "rdx", "rbx")
            em.emit("pop", "r12")
            em.emit("pop", "rbx")
            em.emit("ret")
            em.raw_line(".large:")
            em.emit("add", "rdi", "4095")
            em.emit("and", "rdi", "-4096")
            em.emit("mov", "rbx", "rdi")
            em.emit("call", "_rt_vm_alloc")
            em.emit("mov", "rdx", "rbx")
            em.raw_line(".oom_ret:")
            em.emit("pop", "r12")
            em.emit("pop", "rbx")
            em.emit("ret")
        _fn(em, "_rt_raw_free")
        with em.indented():
            # rdi=ptr, rsi=raw_sz
            em.emit("test", "rdi", "rdi")
            em.emit("jz", ".done")
            em.emit("cmp", "rsi", "32768")
            em.emit("ja", ".munmap")
            em.emit("mov", "rcx", "64")
            em.emit("xor", "edx", "edx")
            em.raw_line(".f_find:")
            em.emit("cmp", "rsi", "rcx")
            em.emit("jbe", ".f_push")
            em.emit("shl", "rcx", "1")
            em.emit("inc", "edx")
            em.emit("jmp", ".f_find")
            em.raw_line(".f_push:")
            em.emit("lea", "r8", "[_rt_l64_freelist]")
            em.emit("mov", "rax", "[r8 + rdx * 8]")
            em.emit("mov", "[rdi]", "rax")
            em.emit("mov", "[r8 + rdx * 8]", "rdi")
            em.raw_line(".done:")
            em.emit("ret")
            em.raw_line(".munmap:")
            em.emit("mov", "eax", "11")  # sys_munmap
            em.emit("syscall")
            em.emit("ret")


def emit_rt_gc_ht(em: AsmEmitter, *, target: str) -> None:
    """Emit open-addressing pointer->header hash table (entry = {user_ptr, hdr_ptr})."""
    is_win = target == "win64"
    a1 = "rcx" if is_win else "rdi"
    a2 = "rdx" if is_win else "rsi"
    frame = "40" if is_win else "8"

    _fn(em, "_rt_gc_ht_lookup")
    with em.indented():
        # arg1=user_ptr -> rax=hdr_ptr (0 if missing), rdx=entry_ptr (valid when rax!=0)
        em.emit("mov", "r8", "[_rt_gc_ht_ptr]")
        em.emit("test", "r8", "r8")
        em.emit("jz", ".miss")
        em.emit("mov", "r9", "[_rt_gc_ht_cap]")
        em.emit("dec", "r9")  # mask
        em.emit("mov", "rax", a1)
        em.emit("mov", "r10", "09E3779B97F4A7C15h")
        em.emit("imul", "rax", "r10")
        em.emit("shr", "rax", "32")
        em.emit("and", "rax", "r9")
        em.raw_line(".probe:")
        em.emit("mov", "r10", "rax")
        em.emit("shl", "r10", "4")
        em.emit("lea", "r11", "[r8 + r10]")
        em.emit("mov", "r10", "[r11]")
        em.emit("test", "r10", "r10")
        em.emit("jz", ".miss")
        em.emit("cmp", "r10", a1)
        em.emit("je", ".hit")
        em.emit("inc", "rax")
        em.emit("and", "rax", "r9")
        em.emit("jmp", ".probe")
        em.raw_line(".hit:")
        em.emit("mov", "rax", "[r11 + 8]")
        em.emit("mov", "rdx", "r11")
        em.emit("ret")
        em.raw_line(".miss:")
        em.emit("xor", "eax", "eax")
        em.emit("xor", "edx", "edx")
        em.emit("ret")

    _fn(em, "_rt_gc_ht_rehash")
    with em.indented():
        # arg1=new_cap (power of 2)
        em.emit("push", "rbx")
        em.emit("push", "r12")
        em.emit("push", "r13")
        em.emit("push", "r14")
        em.emit("push", "r15")
        em.emit("sub", "rsp", frame)
        em.emit("mov", "r12", a1)                   # new_cap
        em.emit("mov", "r13", "[_rt_gc_ht_ptr]")    # old_ptr
        em.emit("mov", "r14", "[_rt_gc_ht_cap]")    # old_cap
        em.emit("mov", a1, "r12")
        em.emit("shl", a1, "4")
        em.emit("call", "_rt_vm_alloc")
        em.emit("test", "rax", "rax")
        em.emit("jz", ".fail")
        em.emit("mov", "r15", "rax")                # new_ptr
        em.emit("mov", "rbx", "r12")
        em.emit("dec", "rbx")                       # mask
        em.emit("xor", "r8d", "r8d")                # live count
        em.emit("test", "r13", "r13")
        em.emit("jz", ".swap")
        em.emit("xor", "r9d", "r9d")                # i
        em.raw_line(".copy_loop:")
        em.emit("cmp", "r9", "r14")
        em.emit("jae", ".free_old")
        em.emit("mov", "rax", "r9")
        em.emit("shl", "rax", "4")
        em.emit("mov", "rcx", "[r13 + rax]")
        em.emit("test", "rcx", "rcx")
        em.emit("jz", ".next")
        em.emit("cmp", "rcx", "-1")
        em.emit("je", ".next")
        em.emit("mov", "rdx", "[r13 + rax + 8]")
        em.emit("mov", "rax", "rcx")
        em.emit("mov", "r10", "09E3779B97F4A7C15h")
        em.emit("imul", "rax", "r10")
        em.emit("shr", "rax", "32")
        em.emit("and", "rax", "rbx")
        em.raw_line(".ins_probe:")
        em.emit("mov", "r10", "rax")
        em.emit("shl", "r10", "4")
        em.emit("cmp", "qword [r15 + r10]", "0")
        em.emit("je", ".ins_put")
        em.emit("inc", "rax")
        em.emit("and", "rax", "rbx")
        em.emit("jmp", ".ins_probe")
        em.raw_line(".ins_put:")
        em.emit("mov", "[r15 + r10]", "rcx")
        em.emit("mov", "[r15 + r10 + 8]", "rdx")
        em.emit("inc", "r8")
        em.raw_line(".next:")
        em.emit("inc", "r9")
        em.emit("jmp", ".copy_loop")
        em.raw_line(".free_old:")
        em.emit("mov", a1, "r13")
        em.emit("mov", a2, "r14")
        em.emit("shl", a2, "4")
        em.emit("push", "r8")
        em.emit("sub", "rsp", "40" if is_win else "8")
        em.emit("call", "_rt_vm_free")
        em.emit("add", "rsp", "40" if is_win else "8")
        em.emit("pop", "r8")
        em.raw_line(".swap:")
        em.emit("mov", "[_rt_gc_ht_ptr]", "r15")
        em.emit("mov", "[_rt_gc_ht_cap]", "r12")
        em.emit("mov", "[_rt_gc_ht_used]", "r8")
        em.emit("mov", "qword [_rt_gc_ht_tomb]", "0")
        em.raw_line(".fail:")
        em.emit("add", "rsp", frame)
        em.emit("pop", "r15")
        em.emit("pop", "r14")
        em.emit("pop", "r13")
        em.emit("pop", "r12")
        em.emit("pop", "rbx")
        em.emit("ret")

    _fn(em, "_rt_gc_ht_insert")
    with em.indented():
        # arg1=user_ptr, arg2=hdr_ptr
        em.emit("push", "r12")
        em.emit("push", "r13")
        em.emit("sub", "rsp", "40" if is_win else "8")
        em.emit("mov", "r12", a1)
        em.emit("mov", "r13", a2)
        em.emit("mov", "rax", "[_rt_gc_ht_cap]")
        em.emit("test", "rax", "rax")
        em.emit("jnz", ".have_tbl")
        em.emit("mov", a1, str(GC_HT_INIT_CAP))
        em.emit("call", "_rt_gc_ht_rehash")
        em.emit("jmp", ".do_ins")
        em.raw_line(".have_tbl:")
        em.emit("mov", "rcx", "[_rt_gc_ht_used]")
        em.emit("inc", "rcx")
        em.emit("shl", "rcx", "2")
        em.emit("lea", "rdx", "[rax + rax * 2]")  # cap * 3
        em.emit("cmp", "rcx", "rdx")
        em.emit("jb", ".do_ins")
        em.emit("mov", "r8", "[_rt_gc_ht_tomb]")
        em.emit("shl", "r8", "1")
        em.emit("cmp", "r8", "[_rt_gc_ht_used]")
        em.emit("jae", ".compact")
        em.emit("shl", "rax", "1")
        em.raw_line(".compact:")
        em.emit("mov", a1, "rax")
        em.emit("call", "_rt_gc_ht_rehash")
        em.raw_line(".do_ins:")
        em.emit("mov", "r8", "[_rt_gc_ht_ptr]")
        em.emit("mov", "r9", "[_rt_gc_ht_cap]")
        em.emit("dec", "r9")
        em.emit("mov", "rax", "r12")
        em.emit("mov", "r10", "09E3779B97F4A7C15h")
        em.emit("imul", "rax", "r10")
        em.emit("shr", "rax", "32")
        em.emit("and", "rax", "r9")
        em.emit("xor", "r11d", "r11d")  # first tombstone slot ptr
        em.raw_line(".probe:")
        em.emit("mov", "rcx", "rax")
        em.emit("shl", "rcx", "4")
        em.emit("lea", "rdx", "[r8 + rcx]")
        em.emit("mov", "rcx", "[rdx]")
        em.emit("test", "rcx", "rcx")
        em.emit("jz", ".empty")
        em.emit("cmp", "rcx", "r12")
        em.emit("je", ".update")
        em.emit("cmp", "rcx", "-1")
        em.emit("jne", ".next")
        em.emit("test", "r11", "r11")
        em.emit("jnz", ".next")
        em.emit("mov", "r11", "rdx")
        em.raw_line(".next:")
        em.emit("inc", "rax")
        em.emit("and", "rax", "r9")
        em.emit("jmp", ".probe")
        em.raw_line(".empty:")
        em.emit("test", "r11", "r11")
        em.emit("jnz", ".use_tomb")
        em.emit("mov", "[rdx]", "r12")
        em.emit("mov", "[rdx + 8]", "r13")
        em.emit("inc", "qword [_rt_gc_ht_used]")
        em.emit("jmp", ".bounds")
        em.raw_line(".use_tomb:")
        em.emit("mov", "[r11]", "r12")
        em.emit("mov", "[r11 + 8]", "r13")
        em.emit("dec", "qword [_rt_gc_ht_tomb]")
        em.emit("jmp", ".bounds")
        em.raw_line(".update:")
        em.emit("mov", "[rdx + 8]", "r13")
        em.raw_line(".bounds:")
        em.emit("cmp", "r12", "[_rt_gc_min_addr]")
        em.emit("jae", ".chk_max")
        em.emit("mov", "[_rt_gc_min_addr]", "r12")
        em.raw_line(".chk_max:")
        em.emit("cmp", "r12", "[_rt_gc_max_addr]")
        em.emit("jbe", ".done")
        em.emit("mov", "[_rt_gc_max_addr]", "r12")
        em.raw_line(".done:")
        em.emit("add", "rsp", "40" if is_win else "8")
        em.emit("pop", "r13")
        em.emit("pop", "r12")
        em.emit("ret")


def emit_rt_gc_mark_collect(em: AsmEmitter, *, target: str) -> None:
    is_win = target == "win64"
    a1 = "rcx" if is_win else "rdi"
    a2 = "rdx" if is_win else "rsi"

    _fn(em, "_rt_gc_mark_word")
    with em.indented():
        # arg1 = candidate pointer word (preserves callee-saved regs)
        em.emit("test", a1, "7")
        em.emit("jnz", ".ret")
        em.emit("cmp", a1, "[_rt_gc_min_addr]")
        em.emit("jb", ".ret")
        em.emit("cmp", a1, "[_rt_gc_max_addr]")
        em.emit("ja", ".ret")
        em.emit("sub", "rsp", "40" if is_win else "8")
        em.emit("call", "_rt_gc_ht_lookup")
        em.emit("test", "rax", "rax")
        em.emit("jz", ".done")
        em.emit("test", "qword [rax]", "1")
        em.emit("jnz", ".done")
        em.emit("or", "qword [rax]", "1")
        em.emit("cmp", "qword [rax + 24]", "1")  # GC_FLAG_ATOMIC
        em.emit("je", ".done")
        # Push hdr (rax) onto mark stack
        em.emit("mov", "r8", "[_rt_gc_mstack_top]")
        em.emit("mov", "r9", "[_rt_gc_mstack_cap]")
        em.emit("cmp", "r8", "r9")
        em.emit("jb", ".push_ok")
        # Grow mark stack 2x
        em.emit("push", "rax")
        em.emit("push", "rsi")
        em.emit("push", "rdi")
        em.emit("push", "r12")
        em.emit("push", "r13")
        em.emit("push", "r14")
        if is_win:
            em.emit("sub", "rsp", "32")
        em.emit("mov", "r12", "[_rt_gc_mstack_ptr]")
        em.emit("mov", "r13", "r9")
        em.emit("lea", "r14", "[r9 * 2]")
        em.emit("mov", a1, "r14")
        em.emit("shl", a1, "3")
        em.emit("call", "_rt_vm_alloc")
        em.emit("test", "rax", "rax")
        em.emit("jz", ".grow_fail")
        em.emit("mov", "rdi", "rax")
        em.emit("mov", "rsi", "r12")
        em.emit("mov", "rcx", "r13")
        em.emit("rep", "movsq")
        em.emit("mov", "[_rt_gc_mstack_ptr]", "rax")
        em.emit("mov", "[_rt_gc_mstack_cap]", "r14")
        em.emit("mov", a1, "r12")
        em.emit("mov", a2, "r13")
        em.emit("shl", a2, "3")
        em.emit("call", "_rt_vm_free")
        em.raw_line(".grow_fail:")
        if is_win:
            em.emit("add", "rsp", "32")
        em.emit("pop", "r14")
        em.emit("pop", "r13")
        em.emit("pop", "r12")
        em.emit("pop", "rdi")
        em.emit("pop", "rsi")
        em.emit("pop", "rax")
        em.emit("mov", "r8", "[_rt_gc_mstack_top]")
        em.emit("cmp", "r8", "[_rt_gc_mstack_cap]")
        em.emit("jae", ".done")
        em.raw_line(".push_ok:")
        em.emit("mov", "r10", "[_rt_gc_mstack_ptr]")
        em.emit("mov", "[r10 + r8 * 8]", "rax")
        em.emit("inc", "r8")
        em.emit("mov", "[_rt_gc_mstack_top]", "r8")
        em.raw_line(".done:")
        em.emit("add", "rsp", "40" if is_win else "8")
        em.raw_line(".ret:")
        em.emit("ret")

    _fn(em, "_rt_gc_collect")
    with em.indented():
        em.emit("cmp", "qword [_rt_gc_in_progress]", "0")
        em.emit("jne", ".busy")
        em.emit("mov", "qword [_rt_gc_in_progress]", "1")
        em.emit("push", "rbp")
        em.emit("push", "rbx")
        em.emit("push", "r12")
        em.emit("push", "r13")
        em.emit("push", "r14")
        em.emit("push", "r15")
        em.emit("push", "rsi")
        em.emit("push", "rdi")
        # 8 pushes = 64 B -> rsp % 16 == entry % 16 == 8; align by sub 40 (Win) / 8 (Lin).
        em.emit("mov", "r12", "rsp")  # scan_lo covers all pushed GPRs + caller stack
        em.emit("sub", "rsp", "40" if is_win else "8")

        em.emit("cmp", "qword [_rt_gc_head], 0")
        em.emit("je", ".finish_zero")

        # Lazy mark stack init
        em.emit("cmp", "qword [_rt_gc_mstack_ptr], 0")
        em.emit("jne", ".mstack_ok")
        em.emit("mov", a1, str(GC_MSTACK_INIT_CAP * 8))
        em.emit("call", "_rt_vm_alloc")
        em.emit("test", "rax", "rax")
        em.emit("jz", ".finish_zero")
        em.emit("mov", "[_rt_gc_mstack_ptr]", "rax")
        em.emit("mov", "qword [_rt_gc_mstack_cap]", str(GC_MSTACK_INIT_CAP))
        em.raw_line(".mstack_ok:")
        em.emit("mov", "qword [_rt_gc_mstack_top]", "0")

        # 1a. Scan stack [r12 .. _rt_stack_bottom)
        em.emit("mov", "r13", "[_rt_stack_bottom]")
        em.emit("test", "r13", "r13")
        em.emit("jz", ".scan_globals")
        em.raw_line(".stk_loop:")
        em.emit("cmp", "r12", "r13")
        em.emit("jae", ".scan_globals")
        em.emit("mov", a1, "[r12]")
        em.emit("call", "_rt_gc_mark_word")
        em.emit("add", "r12", "8")
        em.emit("jmp", ".stk_loop")

        # 1b. Scan module global variables [_rt_groot_start .. _rt_groot_end)
        em.raw_line(".scan_globals:")
        em.emit("mov", "r12", "_rt_groot_start")
        em.emit("mov", "r13", "_rt_groot_end")
        em.raw_line(".gv_loop:")
        em.emit("cmp", "r12", "r13")
        em.emit("jae", ".scan_pinned")
        em.emit("mov", a1, "[r12]")
        em.emit("call", "_rt_gc_mark_word")
        em.emit("add", "r12", "8")
        em.emit("jmp", ".gv_loop")

        em.raw_line(".scan_pinned:")
        em.emit("mov", a1, "[_rt_gc_pin_root]")
        em.emit("call", "_rt_gc_mark_word")

        # 2. Drain mark stack iteratively
        em.raw_line(".mark_drain:")
        em.emit("mov", "rax", "[_rt_gc_mstack_top]")
        em.emit("test", "rax", "rax")
        em.emit("jz", ".sweep_start")
        em.emit("dec", "rax")
        em.emit("mov", "[_rt_gc_mstack_top]", "rax")
        em.emit("mov", "rcx", "[_rt_gc_mstack_ptr]")
        em.emit("mov", "r14", "[rcx + rax * 8]")  # hdr
        em.emit("mov", "r12", "[r14 + 32]")       # user_ptr
        em.emit("mov", "r13", "[r14 + 16]")       # scan_sz
        em.emit("and", "r13", "-8")
        em.emit("add", "r13", "r12")              # end_ptr
        em.raw_line(".pay_loop:")
        em.emit("cmp", "r12", "r13")
        em.emit("jae", ".chk_dict")
        em.emit("mov", a1, "[r12]")
        em.emit("call", "_rt_gc_mark_word")
        em.emit("add", "r12", "8")
        em.emit("jmp", ".pay_loop")

        em.raw_line(".chk_dict:")
        em.emit("cmp", "qword [r14 + 24]", "2")   # GC_FLAG_DICT
        em.emit("jne", ".mark_drain")
        em.emit("mov", "rax", "[r14 + 32]")       # DictBox*
        em.emit("mov", "r14", "[rax]")            # pTable*
        em.emit("test", "r14", "r14")
        em.emit("jz", ".mark_drain")
        em.emit("mov", "r15", "[r14]")            # cap
        em.emit("xor", "ebx", "ebx")              # slot index
        em.raw_line(".dict_loop:")
        em.emit("cmp", "rbx", "r15")
        em.emit("jae", ".mark_drain")
        em.emit("lea", "rax", "[rbx + rbx * 2]")
        em.emit("shl", "rax", "3")
        em.emit("lea", "r12", "[r14 + 16 + rax]")
        em.emit("mov", "rcx", "[r12]")
        em.emit("test", "rcx", "rcx")
        em.emit("jz", ".dict_next")
        em.emit("cmp", "rcx", "-1")
        em.emit("je", ".dict_next")
        em.emit("mov", a1, "[r12 + 8]")           # key
        em.emit("call", "_rt_gc_mark_word")
        em.emit("mov", a1, "[r12 + 16]")          # value
        em.emit("call", "_rt_gc_mark_word")
        em.raw_line(".dict_next:")
        em.emit("inc", "rbx")
        em.emit("jmp", ".dict_loop")

        # 3. Sweep doubly-linked list _rt_gc_head
        em.raw_line(".sweep_start:")
        em.emit("mov", "r12", "[_rt_gc_head]")    # cur hdr
        em.emit("xor", "r14d", "r14d")            # live_count
        em.emit("xor", "r15d", "r15d")            # swept_count
        em.raw_line(".sw_loop:")
        em.emit("test", "r12", "r12")
        em.emit("jz", ".sw_done")
        em.emit("mov", "rax", "[r12]")            # next_and_mark
        em.emit("mov", "r13", "rax")
        em.emit("and", "r13", "-2")               # next hdr
        em.emit("test", "al", "1")
        em.emit("jz", ".sw_free")
        # Live: clear mark bit
        em.emit("mov", "[r12]", "r13")
        em.emit("inc", "r14")
        em.emit("mov", "r12", "r13")
        em.emit("jmp", ".sw_loop")

        em.raw_line(".sw_free:")
        # Unlink r12 (prev's mark bit is already 0)
        em.emit("mov", "rbx", "[r12 + 8]")        # prev
        em.emit("test", "rbx", "rbx")
        em.emit("jz", ".sw_head")
        em.emit("mov", "[rbx]", "r13")
        em.emit("jmp", ".sw_next_fix")
        em.raw_line(".sw_head:")
        em.emit("mov", "[_rt_gc_head]", "r13")
        em.raw_line(".sw_next_fix:")
        em.emit("test", "r13", "r13")
        em.emit("jz", ".sw_del_ht")
        em.emit("mov", "[r13 + 8]", "rbx")
        em.raw_line(".sw_del_ht:")
        em.emit("mov", a1, "[r12 + 32]")          # user_ptr
        em.emit("call", "_rt_gc_ht_lookup")
        em.emit("test", "rdx", "rdx")
        em.emit("jz", ".sw_sub")
        em.emit("mov", "qword [rdx]", "-1")
        em.emit("mov", "qword [rdx + 8]", "0")
        em.emit("inc", "qword [_rt_gc_ht_tomb]")
        em.raw_line(".sw_sub:")
        em.emit("mov", "rax", "[r12 + 40]")       # raw_sz
        em.emit("sub", "[_rt_gc_bytes_live]", "rax")
        em.emit("inc", "r15")
        # If DictBox, free pTable (VirtualFree / sys_munmap)
        em.emit("cmp", "qword [r12 + 24]", "2")
        em.emit("jne", ".sw_free_hdr")
        em.emit("mov", "rax", "[r12 + 32]")
        em.emit("mov", a1, "[rax]")
        em.emit("test", a1, a1)
        em.emit("jz", ".sw_free_hdr")
        if is_win:
            em.emit("xor", "edx", "edx")
        else:
            em.emit("mov", "rcx", "[" + a1 + "]")
            em.emit("lea", a2, "[rcx + rcx * 2]")
            em.emit("shl", a2, "3")
            em.emit("add", a2, "16")
        em.emit("call", "_rt_vm_free")
        em.raw_line(".sw_free_hdr:")
        em.emit("mov", a1, "r12")
        em.emit("mov", a2, "[r12 + 40]")
        em.emit("call", "_rt_raw_free")
        em.emit("mov", "r12", "r13")
        em.emit("jmp", ".sw_loop")

        em.raw_line(".sw_done:")
        # threshold = max(4 MB, live_bytes * 2)
        em.emit("mov", "rax", "[_rt_gc_bytes_live]")
        em.emit("shl", "rax", "1")
        em.emit("mov", "rcx", str(GC_INITIAL_THRESHOLD))
        em.emit("cmp", "rax", "rcx")
        em.emit("cmovb", "rax", "rcx")
        em.emit("mov", "[_rt_gc_threshold]", "rax")

        # Rehash pointer table if tombstones > live_count or underfilled (>1024 and live*8 < cap)
        em.emit("mov", "rcx", "[_rt_gc_ht_cap]")
        em.emit("test", "rcx", "rcx")
        em.emit("jz", ".finish")
        em.emit("cmp", "[_rt_gc_ht_tomb]", "r14")
        em.emit("ja", ".do_rehash")
        em.emit("cmp", "rcx", str(GC_HT_INIT_CAP))
        em.emit("jbe", ".finish")
        em.emit("mov", "rax", "r14")
        em.emit("shl", "rax", "3")
        em.emit("cmp", "rax", "rcx")
        em.emit("jae", ".finish")
        em.raw_line(".do_rehash:")
        em.emit("mov", "rdx", "r14")
        em.emit("shl", "rdx", "2")
        em.emit("mov", "rax", str(GC_HT_INIT_CAP))
        em.raw_line(".rh_pow2:")
        em.emit("cmp", "rax", "rdx")
        em.emit("jae", ".rh_go")
        em.emit("shl", "rax", "1")
        em.emit("jmp", ".rh_pow2")
        em.raw_line(".rh_go:")
        em.emit("mov", a1, "rax")
        em.emit("call", "_rt_gc_ht_rehash")

        em.raw_line(".finish:")
        em.emit("mov", "rax", "r15")
        em.emit("jmp", ".ret_ok")
        em.raw_line(".finish_zero:")
        em.emit("xor", "eax", "eax")
        em.raw_line(".ret_ok:")
        em.emit("mov", "qword [_rt_gc_in_progress]", "0")
        em.emit("add", "rsp", "40" if is_win else "8")
        em.emit("pop", "rdi")
        em.emit("pop", "rsi")
        em.emit("pop", "r15")
        em.emit("pop", "r14")
        em.emit("pop", "r13")
        em.emit("pop", "r12")
        em.emit("pop", "rbx")
        em.emit("pop", "rbp")
        em.emit("ret")
        em.raw_line(".busy:")
        em.emit("xor", "eax", "eax")
        em.emit("ret")


def emit_rt_gc_allocators(em: AsmEmitter, *, target: str) -> None:
    """Emit _rt_alloc_core, _rt_alloc, _rt_alloc_atomic, _rt_alloc_dict,
    _rt_str_alloc, _rt_realloc, _rt_free, and gc.{enable,disable,isenabled}.
    """
    is_win = target == "win64"
    a1 = "rcx" if is_win else "rdi"
    a2 = "rdx" if is_win else "rsi"

    _fn(em, "_rt_alloc_core")
    with em.indented():
        # arg1 = size, arg2 = flags (0=normal, 1=atomic, 2=dict) -> rax = user_ptr
        em.emit("push", "rbx")
        em.emit("push", "r12")
        em.emit("push", "r13")
        em.emit("push", "r14")
        em.emit("sub", "rsp", "40" if is_win else "8")
        em.emit("mov", "r12", a1)       # requested size
        em.emit("mov", "r13", a2)       # flags
        em.emit("test", "r12", "r12")
        em.emit("jnz", ".sz_ok")
        em.emit("mov", "r12", "1")
        em.raw_line(".sz_ok:")
        # Trigger GC before allocation when threshold reached
        em.emit("cmp", "qword [_rt_gc_enabled]", "0")
        em.emit("je", ".no_gc")
        em.emit("cmp", "qword [_rt_gc_in_progress]", "0")
        em.emit("jne", ".no_gc")
        em.emit("cmp", "qword [_rt_stack_bottom]", "0")
        em.emit("je", ".no_gc")
        em.emit("mov", "rax", "[_rt_gc_bytes_live]")
        em.emit("cmp", "rax", "[_rt_gc_threshold]")
        em.emit("jb", ".no_gc")
        em.emit("call", "_rt_gc_collect")
        em.raw_line(".no_gc:")
        em.emit("lea", a1, "[r12 + 48]")
        em.emit("call", "_rt_raw_alloc")
        em.emit("test", "rax", "rax")
        em.emit("jz", ".oom")
        em.emit("mov", "rbx", "rax")    # hdr
        em.emit("mov", "r14", "rdx")    # raw_sz
        em.emit("lea", "rax", "[rbx + 48]")  # user_ptr
        # Populate header
        em.emit("mov", "rcx", "[_rt_gc_head]")
        em.emit("mov", "[rbx]", "rcx")
        em.emit("mov", "qword [rbx + 8]", "0")
        em.emit("test", "rcx", "rcx")
        em.emit("jz", ".no_old_head")
        em.emit("mov", "[rcx + 8]", "rbx")
        em.raw_line(".no_old_head:")
        em.emit("mov", "[_rt_gc_head]", "rbx")
        em.emit("mov", "[rbx + 16]", "r12")
        em.emit("mov", "[rbx + 24]", "r13")
        em.emit("mov", "[rbx + 32]", "rax")
        em.emit("mov", "[rbx + 40]", "r14")
        em.emit("add", "[_rt_gc_bytes_live]", "r14")
        em.emit("mov", "r12", "rax")
        em.emit("mov", a1, "rax")
        em.emit("mov", a2, "rbx")
        em.emit("call", "_rt_gc_ht_insert")
        em.emit("mov", "rax", "r12")
        em.raw_line(".done:")
        em.emit("add", "rsp", "40" if is_win else "8")
        em.emit("pop", "r14")
        em.emit("pop", "r13")
        em.emit("pop", "r12")
        em.emit("pop", "rbx")
        em.emit("ret")
        em.raw_line(".oom:")
        em.emit("mov", a1, "_rt_err_oom")
        em.emit("mov", "edx" if is_win else "esi", "36")
        em.emit("call", "_rt_write_err_exit")

    _fn(em, "_rt_alloc")
    with em.indented():
        em.emit("xor", "edx" if is_win else "esi", "edx" if is_win else "esi")
        em.emit("jmp", "_rt_alloc_core")

    _fn(em, "_rt_alloc_atomic")
    with em.indented():
        em.emit("mov", "edx" if is_win else "esi", "1")
        em.emit("jmp", "_rt_alloc_core")

    _fn(em, "_rt_alloc_dict")
    with em.indented():
        em.emit("mov", "edx" if is_win else "esi", "2")
        em.emit("jmp", "_rt_alloc_core")

    _fn(em, "_rt_str_alloc")
    with em.indented():
        # arg1 = byte_len -> rax = page-safe SDS str* (atomic GC block)
        em.emit("push", "rbx")
        em.emit("push", "r12")
        em.emit("push", "r13")
        em.emit("push", "r14")
        em.emit("sub", "rsp", "40" if is_win else "8")
        em.emit("mov", "r12", a1)       # byte_len
        em.emit("cmp", "qword [_rt_gc_enabled]", "0")
        em.emit("je", ".no_gc")
        em.emit("cmp", "qword [_rt_gc_in_progress]", "0")
        em.emit("jne", ".no_gc")
        em.emit("cmp", "qword [_rt_stack_bottom]", "0")
        em.emit("je", ".no_gc")
        em.emit("mov", "rax", "[_rt_gc_bytes_live]")
        em.emit("cmp", "rax", "[_rt_gc_threshold]")
        em.emit("jb", ".no_gc")
        em.emit("call", "_rt_gc_collect")
        em.raw_line(".no_gc:")
        em.emit("lea", a1, "[r12 + 81]")  # 48 hdr + 33 SDS slack/NUL
        em.emit("call", "_rt_raw_alloc")
        em.emit("test", "rax", "rax")
        em.emit("jz", ".oom")
        em.emit("mov", "rbx", "rax")      # hdr
        em.emit("mov", "r14", "rdx")      # raw_sz
        em.emit("lea", "r13", "[rbx + 64]")  # hdr + 48 + 16
        em.emit("mov", "rcx", "r13")
        em.emit("and", "ecx", "0FFFh")
        em.emit("cmp", "ecx", "16")
        em.emit("jae", ".aligned")
        em.emit("add", "r13", "16")
        em.raw_line(".aligned:")
        em.emit("mov", "rcx", GC_STR_MAGIC)
        em.emit("mov", "[r13 - 16]", "rcx")
        em.emit("mov", "[r13 - 8]", "r12")
        em.emit("mov", "byte [r13 + r12]", "0")
        # Link hdr into _rt_gc_head
        em.emit("mov", "rcx", "[_rt_gc_head]")
        em.emit("mov", "[rbx]", "rcx")
        em.emit("mov", "qword [rbx + 8]", "0")
        em.emit("test", "rcx", "rcx")
        em.emit("jz", ".no_old")
        em.emit("mov", "[rcx + 8]", "rbx")
        em.raw_line(".no_old:")
        em.emit("mov", "[_rt_gc_head]", "rbx")
        em.emit("mov", "qword [rbx + 16]", "0")   # GC_FLAG_ATOMIC scan_sz=0
        em.emit("mov", "qword [rbx + 24]", "1")   # GC_FLAG_ATOMIC
        em.emit("mov", "[rbx + 32]", "r13")       # user_ptr = SDS p
        em.emit("mov", "[rbx + 40]", "r14")       # raw_sz
        em.emit("add", "[_rt_gc_bytes_live]", "r14")
        em.emit("mov", a1, "r13")
        em.emit("mov", a2, "rbx")
        em.emit("call", "_rt_gc_ht_insert")
        em.emit("mov", "rax", "r13")
        em.raw_line(".done:")
        em.emit("add", "rsp", "40" if is_win else "8")
        em.emit("pop", "r14")
        em.emit("pop", "r13")
        em.emit("pop", "r12")
        em.emit("pop", "rbx")
        em.emit("ret")
        em.raw_line(".oom:")
        em.emit("mov", a1, "_rt_err_oom")
        em.emit("mov", "edx" if is_win else "esi", "36")
        em.emit("call", "_rt_write_err_exit")

    _fn(em, "_rt_free")
    with em.indented():
        # arg1 = user_ptr (safe no-op on NULL / unmanaged / double-free)
        em.emit("test", a1, a1)
        em.emit("jz", ".ret")
        em.emit("push", "rbx")
        em.emit("push", "r12")
        em.emit("sub", "rsp", "40" if is_win else "8")
        em.emit("call", "_rt_gc_ht_lookup")
        em.emit("test", "rax", "rax")
        em.emit("jz", ".done")
        em.emit("mov", "r12", "rax")              # hdr
        em.emit("mov", "qword [rdx]", "-1")       # tombstone
        em.emit("mov", "qword [rdx + 8]", "0")
        em.emit("inc", "qword [_rt_gc_ht_tomb]")
        # Unlink doubly-linked node
        em.emit("mov", "rcx", "[r12]")
        em.emit("and", "rcx", "-2")               # next
        em.emit("mov", "rbx", "[r12 + 8]")        # prev
        em.emit("test", "rbx", "rbx")
        em.emit("jz", ".upd_head")
        em.emit("mov", "rax", "[rbx]")
        em.emit("and", "rax", "1")
        em.emit("or", "rax", "rcx")
        em.emit("mov", "[rbx]", "rax")
        em.emit("jmp", ".upd_next")
        em.raw_line(".upd_head:")
        em.emit("mov", "[_rt_gc_head]", "rcx")
        em.raw_line(".upd_next:")
        em.emit("test", "rcx", "rcx")
        em.emit("jz", ".do_free")
        em.emit("mov", "[rcx + 8]", "rbx")
        em.raw_line(".do_free:")
        em.emit("mov", a2, "[r12 + 40]")
        em.emit("sub", "[_rt_gc_bytes_live]", a2)
        # If DictBox, free pTable (VirtualFree / sys_munmap)
        em.emit("cmp", "qword [r12 + 24]", "2")
        em.emit("jne", ".free_hdr")
        em.emit("mov", "rax", "[r12 + 32]")
        em.emit("mov", a1, "[rax]")
        em.emit("test", a1, a1)
        em.emit("jz", ".free_hdr")
        if is_win:
            em.emit("xor", "edx", "edx")
        else:
            em.emit("mov", "rcx", "[" + a1 + "]")
            em.emit("lea", a2, "[rcx + rcx * 2]")
            em.emit("shl", a2, "3")
            em.emit("add", a2, "16")
        em.emit("call", "_rt_vm_free")
        em.raw_line(".free_hdr:")
        em.emit("mov", a1, "r12")
        em.emit("mov", a2, "[r12 + 40]")
        em.emit("call", "_rt_raw_free")
        em.raw_line(".done:")
        em.emit("add", "rsp", "40" if is_win else "8")
        em.emit("pop", "r12")
        em.emit("pop", "rbx")
        em.raw_line(".ret:")
        em.emit("ret")

    _fn(em, "_rt_realloc")
    with em.indented():
        # arg1 = old_ptr, arg2 = new_size -> rax = new_ptr
        em.emit("test", a1, a1)
        em.emit("jnz", ".have_old")
        em.emit("mov", a1, a2)
        em.emit("jmp", "_rt_alloc")
        em.raw_line(".have_old:")
        em.emit("push", "rbx")
        em.emit("push", "rsi")
        em.emit("push", "rdi")
        em.emit("push", "r12")
        em.emit("push", "r13")
        em.emit("push", "r14")
        em.emit("push", "r15")
        if is_win:
            em.emit("sub", "rsp", "32")
        em.emit("mov", "r12", a1)       # old_ptr (callee-saved: rooted across _rt_alloc_core!)
        em.emit("mov", "r13", a2)       # new_size
        em.emit("call", "_rt_gc_ht_lookup")
        em.emit("xor", "r14d", "r14d")
        em.emit("xor", "r15d", "r15d")
        em.emit("test", "rax", "rax")
        em.emit("jz", ".do_alloc")
        em.emit("mov", "r14", "[rax + 16]")  # old requested size
        em.emit("mov", "r15", "[rax + 24]")  # old flags
        em.raw_line(".do_alloc:")
        em.emit("mov", a1, "r13")
        em.emit("mov", a2, "r15")
        em.emit("call", "_rt_alloc_core")
        em.emit("test", "rax", "rax")
        em.emit("jz", ".done")
        em.emit("mov", "rbx", "rax")    # new_ptr
        em.emit("mov", "rcx", "r14")
        em.emit("cmp", "r13", "rcx")
        em.emit("cmovb", "rcx", "r13")
        em.emit("test", "rcx", "rcx")
        em.emit("jz", ".free_old")
        em.emit("mov", "rdi", "rbx")
        em.emit("mov", "rsi", "r12")
        em.emit("rep", "movsb")
        em.raw_line(".free_old:")
        em.emit("mov", a1, "r12")
        em.emit("call", "_rt_free")
        em.emit("mov", "rax", "rbx")
        em.raw_line(".done:")
        if is_win:
            em.emit("add", "rsp", "32")
        em.emit("pop", "r15")
        em.emit("pop", "r14")
        em.emit("pop", "r13")
        em.emit("pop", "r12")
        em.emit("pop", "rdi")
        em.emit("pop", "rsi")
        em.emit("pop", "rbx")
        em.emit("ret")

    _fn(em, "_rt_gc_enable")
    with em.indented():
        em.emit("mov", "qword [_rt_gc_enabled]", "1")
        em.emit("ret")

    _fn(em, "_rt_gc_disable")
    with em.indented():
        em.emit("mov", "qword [_rt_gc_enabled]", "0")
        em.emit("ret")

    _fn(em, "_rt_gc_isenabled")
    with em.indented():
        em.emit("mov", "rax", "[_rt_gc_enabled]")
        em.emit("ret")
