"""Sound intra-procedural release of non-escaping temporary pygame Surfaces.

Prevents unbounded heap growth in tight render loops (e.g. per-frame overlay dims,
ball trails, particles, shockwaves, and transient Font.render() surfaces) without
modifying user code or adding a general garbage collector.
"""

from __future__ import annotations

from dataclasses import dataclass

from pyfasmc.ir.nodes import (
    BasicBlock,
    Call,
    ConstInt,
    Copy,
    FieldGet,
    FieldSet,
    Instr,
    IRFunction,
    IRModule,
    NativeCall,
    ObjNew,
    Operand,
    Return,
    Temp,
)
from pyfasmc.types import INT, ClassType

_SURFACE_CLASS = "mod_pygame___core__Surface"
_SURFACE_INIT = "mod_pygame___core__Surface____init__"

_FRESH_PRODUCERS: frozenset[str] = frozenset(
    {
        "mod_pygame___core__create_surface",
        "mod_pygame___core__create_surface_size",
        "mod_pygame___core__Font__render",
        "mod_pygame___core__Font__render_rgb",
        "mod_pygame___core__Surface__copy",
        "mod_pygame__transform__flip",
        "mod_pygame__transform__rotate",
        "mod_pygame__transform__rotozoom",
        "mod_pygame__transform__scale",
        "mod_pygame__transform__smoothscale",
    }
)

_SAFE_ARG0_CALLS: frozenset[str] = frozenset(
    {
        _SURFACE_INIT,
        "mod_pygame___core__Surface__set_alpha",
        "mod_pygame___core__Surface__fill",
        "mod_pygame___core__Surface__fill_rgba",
        "mod_pygame___core__Surface__fill_rgb",
        "mod_pygame___core__Surface__fill_color_rgba",
        "mod_pygame___core__Surface__get_width",
        "mod_pygame___core__Surface__get_height",
        "mod_pygame___core__Surface__get_size",
        "mod_pygame___core__Surface__set_at",
        "mod_pygame___core__Surface__set_at_rgba",
        "mod_pygame___core__Surface__get_at",
        "mod_pygame___core__Surface__get_at_rgba",
        "mod_pygame___core__Surface__rect",
        "mod_pygame___core__Surface__rect_ex",
        "mod_pygame___core__Surface__circle",
        "mod_pygame___core__Surface__circle_ex",
        "mod_pygame___core__Surface__line",
        "mod_pygame___core__Surface__lines",
        "mod_pygame___core__Surface__get_rect",
        "mod_pygame___core__Surface__get_rect_center",
        "mod_pygame___core__Surface__get_rect_midbottom",
        "mod_pygame___core__Surface__get_rect_right_centery",
        "mod_pygame__draw__rect",
        "mod_pygame__draw__rect_rgba",
        "mod_pygame__draw__rect_tuple",
        "mod_pygame__draw__rect_rgba_tuple",
        "mod_pygame__draw__circle",
        "mod_pygame__draw__circle_rgba",
        "mod_pygame__draw__line",
        "mod_pygame__draw__line_rgba",
        "mod_pygame__draw__lines",
        "mod_pygame__draw__polygon",
        "mod_pygame__draw__polygon_rgba",
        "mod_pygame__draw__ellipse",
        "mod_pygame__draw__ellipse_rgba",
        "mod_pygame__draw__ellipse_tuple",
        "mod_pygame__draw__ellipse_rgba_tuple",
        "mod_pygame__draw__arc",
        "mod_pygame__draw__arc_tuple",
    }
)

_SAFE_ARG1_CALLS: frozenset[str] = frozenset(
    {
        "mod_pygame___core__Surface__blit",
        "mod_pygame___core__Surface__blit_pos",
        "mod_pygame___core__Surface__blit_rect",
        "mod_pygame___core__Surface__blit_sub",
    }
)


def _surface_handle_offset(mod: IRModule) -> int | None:
    has_vt = any(cname == f"_vt_{_SURFACE_CLASS}" for cname, _methods in mod.vtables)
    for cls in mod.classes:
        if cls.name == _SURFACE_CLASS:
            off = 8 if has_vt else 0
            for fname, _fty in cls.fields:
                if fname == "handle":
                    return off
                off += 8
            return None
    return None


def _is_surface_temp(op: Operand) -> bool:
    return (
        isinstance(op, Temp)
        and isinstance(op.ty, ClassType)
        and op.ty.class_name == _SURFACE_CLASS
    )


def _is_internal_temp_name(name: str) -> bool:
    return name.startswith("_t") and name[2:].isdigit()


class _UnionFind:
    def __init__(self) -> None:
        self._parent: dict[str, str] = {}

    def add(self, name: str) -> None:
        self._parent.setdefault(name, name)

    def find(self, name: str) -> str:
        root = name
        while self._parent[root] != root:
            root = self._parent[root]
        cur = name
        while self._parent[cur] != root:
            nxt = self._parent[cur]
            self._parent[cur] = root
            cur = nxt
        return root

    def union(self, a: str, b: str) -> None:
        self.add(a)
        self.add(b)
        ra = self.find(a)
        rb = self.find(b)
        if ra != rb:
            self._parent[ra] = rb


@dataclass(frozen=True, slots=True)
class _ProducerSite:
    block_idx: int
    instr_idx: int
    target: Temp
    is_obj_new: bool


def _iter_other_temps(node: object) -> list[Temp]:
    out: list[Temp] = []
    slots = getattr(node, "__slots__", ())
    for attr in slots:
        val = getattr(node, attr)
        if isinstance(val, Temp):
            out.append(val)
        elif isinstance(val, tuple):
            for elem in val:
                if isinstance(elem, Temp):
                    out.append(elem)
                elif isinstance(elem, tuple):
                    for sub in elem:
                        if isinstance(sub, Temp):
                            out.append(sub)
    return out


def _analyze_function(fn: IRFunction) -> tuple[dict[str, _UnionFind], list[_ProducerSite]] | None:
    if not fn.blocks:
        return None
    surf_temps: set[str] = set()
    param_names: set[str] = {p.name for p in fn.params}
    uf = _UnionFind()
    producers: list[_ProducerSite] = []
    obj_new_inited: set[tuple[int, int]] = set()
    poisoned: set[str] = set()

    for b_idx, blk in enumerate(fn.blocks):
        instrs = blk.instrs
        for i_idx, instr in enumerate(instrs):
            if (
                isinstance(instr, Call)
                and instr.dst is not None
                and instr.callee in _FRESH_PRODUCERS
                and _is_surface_temp(instr.dst)
            ):
                surf_temps.add(instr.dst.name)
                uf.add(instr.dst.name)
                producers.append(_ProducerSite(b_idx, i_idx, instr.dst, is_obj_new=False))
                continue
            if (
                isinstance(instr, ObjNew)
                and instr.class_name == _SURFACE_CLASS
                and _is_surface_temp(instr.dst)
            ):
                surf_temps.add(instr.dst.name)
                uf.add(instr.dst.name)
                # Require immediate Surface.__init__ in the same block.
                nxt_i = instrs[i_idx + 1] if i_idx + 1 < len(instrs) else None
                if (
                    isinstance(nxt_i, Call)
                    and nxt_i.callee == _SURFACE_INIT
                    and nxt_i.args
                    and isinstance(nxt_i.args[0], Temp)
                    and nxt_i.args[0].name == instr.dst.name
                ):
                    obj_new_inited.add((b_idx, i_idx))
                    producers.append(_ProducerSite(b_idx, i_idx + 1, instr.dst, is_obj_new=True))
                else:
                    poisoned.add(instr.dst.name)
                continue
            if isinstance(instr, Copy) and _is_surface_temp(instr.dst):
                surf_temps.add(instr.dst.name)
                uf.add(instr.dst.name)
                if isinstance(instr.src, Temp) and _is_surface_temp(instr.src):
                    uf.add(instr.src.name)
                    uf.union(instr.dst.name, instr.src.name)
                else:
                    poisoned.add(instr.dst.name)
                continue
            dst_attr = getattr(instr, "dst", None)
            if isinstance(dst_attr, Temp) and _is_surface_temp(dst_attr):
                surf_temps.add(dst_attr.name)
                uf.add(dst_attr.name)
                poisoned.add(dst_attr.name)

    if not producers:
        return None

    for pname in param_names:
        if pname in surf_temps:
            poisoned.add(pname)

    # Validate every instruction and terminator against all surface temps.
    for b_idx, blk in enumerate(fn.blocks):
        for i_idx, instr in enumerate(blk.instrs):
            if isinstance(instr, Copy):
                if (
                    isinstance(instr.src, Temp)
                    and instr.src.name in surf_temps
                    and not (isinstance(instr.dst, Temp) and _is_surface_temp(instr.dst))
                ):
                    poisoned.add(instr.src.name)
                continue
            if isinstance(instr, ObjNew) and (b_idx, i_idx) in obj_new_inited:
                continue
            if isinstance(instr, Call):
                if (
                    instr.dst is not None
                    and instr.callee in _FRESH_PRODUCERS
                    and _is_surface_temp(instr.dst)
                ):
                    for arg in instr.args:
                        if isinstance(arg, Temp) and arg.name in surf_temps:
                            poisoned.add(arg.name)
                    continue
                for a_idx, arg in enumerate(instr.args):
                    if not (isinstance(arg, Temp) and arg.name in surf_temps):
                        continue
                    safe_0 = a_idx == 0 and instr.callee in _SAFE_ARG0_CALLS
                    safe_1 = a_idx == 1 and instr.callee in _SAFE_ARG1_CALLS
                    if not (safe_0 or safe_1):
                        poisoned.add(arg.name)
                continue
            if isinstance(instr, FieldGet):
                if (
                    isinstance(instr.obj, Temp)
                    and instr.obj.name in surf_temps
                    and instr.field_name == "handle"
                ):
                    poisoned.add(instr.obj.name)
                continue
            if isinstance(instr, FieldSet):
                if isinstance(instr.value, Temp) and instr.value.name in surf_temps:
                    poisoned.add(instr.value.name)
                continue
            for t in _iter_other_temps(instr):
                if t.name in surf_temps:
                    poisoned.add(t.name)

        if isinstance(blk.terminator, Return) and isinstance(blk.terminator.value, Temp):
            if blk.terminator.value.name in surf_temps:
                poisoned.add(blk.terminator.value.name)
        elif not isinstance(blk.terminator, Return):
            for t in _iter_other_temps(blk.terminator):
                if t.name in surf_temps:
                    poisoned.add(t.name)

    # Check poisoned roots and multi-owner aliasing conservatively.
    poisoned_roots = {uf.find(n) for n in poisoned if n in surf_temps}
    root_named_vars: dict[str, set[str]] = {}
    for name in surf_temps:
        root = uf.find(name)
        if root in poisoned_roots:
            continue
        if not _is_internal_temp_name(name):
            root_named_vars.setdefault(root, set()).add(name)

    for root, names in root_named_vars.items():
        if len(names) > 1:
            poisoned_roots.add(root)

    valid_producers = [p for p in producers if uf.find(p.target.name) not in poisoned_roots]
    if not valid_producers:
        return None
    # Guard against two distinct fresh allocations stored into unnamed temps of one component.
    root_prod_count: dict[str, int] = {}
    for p in valid_producers:
        r = uf.find(p.target.name)
        root_prod_count[r] = root_prod_count.get(r, 0) + 1
    filtered = [
        p
        for p in valid_producers
        if root_prod_count[uf.find(p.target.name)] == 1
        or len(root_named_vars.get(uf.find(p.target.name), ())) == 1
    ]
    if not filtered:
        return None
    return ({n: uf for n in surf_temps if uf.find(n) not in poisoned_roots}, filtered)


def _rewrite_function(fn: IRFunction, handle_off: int) -> IRFunction:
    analysis = _analyze_function(fn)
    if analysis is None:
        return fn
    uf_map, producers = analysis
    root_to_slot: dict[str, Temp] = {}
    new_locals = list(fn.locals)
    used_names = {t.name for t in fn.locals} | {p.name for p in fn.params}
    idx = 0

    def _fresh_local(prefix: str) -> Temp:
        nonlocal idx
        while True:
            cand = f"__{prefix}_{idx}"
            idx += 1
            if cand not in used_names:
                used_names.add(cand)
                tmp = Temp(name=cand, ty=INT)
                new_locals.append(tmp)
                return tmp

    insert_after: dict[tuple[int, int], list[Instr]] = {}
    for prod in producers:
        root = uf_map[prod.target.name].find(prod.target.name)
        slot = root_to_slot.get(root)
        if slot is None:
            slot = _fresh_local("surf_own")
            root_to_slot[root] = slot
        h_tmp = _fresh_local("surf_h")
        span = fn.blocks[prod.block_idx].instrs[prod.instr_idx].span
        insert_after.setdefault((prod.block_idx, prod.instr_idx), []).extend(
            [
                NativeCall(
                    dst=None,
                    symbol="pg_surf_free",
                    args=(slot,),
                    span=span,
                ),
                FieldGet(
                    dst=h_tmp,
                    obj=prod.target,
                    class_name=_SURFACE_CLASS,
                    field_name="handle",
                    offset=handle_off,
                    span=span,
                ),
                Copy(dst=slot, src=h_tmp, span=span),
            ]
        )

    slots = list(root_to_slot.values())
    new_blocks: list[BasicBlock] = []
    for b_idx, blk in enumerate(fn.blocks):
        instrs: list[Instr] = []
        if b_idx == 0:
            for slot in slots:
                instrs.append(Copy(dst=slot, src=ConstInt(0), span=fn.span))
        for i_idx, instr in enumerate(blk.instrs):
            instrs.append(instr)
            extra = insert_after.get((b_idx, i_idx))
            if extra:
                instrs.extend(extra)
        if isinstance(blk.terminator, Return):
            for slot in slots:
                instrs.append(
                    NativeCall(
                        dst=None,
                        symbol="pg_surf_free",
                        args=(slot,),
                        span=blk.terminator.span,
                    )
                )
        new_blocks.append(
            BasicBlock(label=blk.label, instrs=tuple(instrs), terminator=blk.terminator)
        )

    return IRFunction(
        name=fn.name,
        params=fn.params,
        return_type=fn.return_type,
        locals=tuple(new_locals),
        blocks=tuple(new_blocks),
        is_entry=fn.is_entry,
        span=fn.span,
    )


def release_non_escaping_surfaces(mod: IRModule) -> IRModule:
    """Insert pg_surf_free() calls for non-escaping local pygame Surfaces."""
    handle_off = _surface_handle_offset(mod)
    if handle_off is None:
        return mod
    new_fns = tuple(_rewrite_function(fn, handle_off) for fn in mod.functions)
    if new_fns == mod.functions:
        return mod
    return IRModule(
        name=mod.name,
        source_file=mod.source_file,
        functions=new_fns,
        string_literals=mod.string_literals,
        float_literals=mod.float_literals,
        classes=mod.classes,
        bytes_literals=mod.bytes_literals,
        vtables=mod.vtables,
        global_vars=mod.global_vars,
    )
