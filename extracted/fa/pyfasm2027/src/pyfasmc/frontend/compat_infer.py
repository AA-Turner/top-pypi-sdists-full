"""Whole-module fixed-point static type annotation inference for opt-in `--compat` mode."""

from __future__ import annotations

import ast
import copy
from dataclasses import dataclass

from pyfasmc.types.types import EXC_TYPE_NAMES, exc_lca

# ---------------------------------------------------------------------------
# Lightweight internal type algebra (zero Any, strictly typed for mypy)
# ---------------------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class _Unk:
    pass


@dataclass(frozen=True, slots=True)
class _Prim:
    name: str  # "int", "float", "bool", "str", "None"


@dataclass(frozen=True, slots=True)
class _Cls:
    name: str


@dataclass(frozen=True, slots=True)
class _Tup:
    elts: tuple[_Ty, ...]


@dataclass(frozen=True, slots=True)
class _Lst:
    elem: _Ty


@dataclass(frozen=True, slots=True)
class _Set:
    elem: _Ty


@dataclass(frozen=True, slots=True)
class _Dct:
    key: _Ty
    val: _Ty


@dataclass(frozen=True, slots=True)
class _DctView:
    kind: str
    key: _Ty
    val: _Ty

    @property
    def elem(self) -> _Ty:
        if self.kind == "keys":
            return self.key
        if self.kind == "values":
            return self.val
        return _Tup((self.key, self.val))


@dataclass(frozen=True, slots=True)
class _Exc:
    name: str


@dataclass(frozen=True, slots=True)
class _Opt:
    elem: _Ty


@dataclass(frozen=True, slots=True)
class _Rec:
    fields: tuple[tuple[str, _Ty], ...]


_Ty = _Unk | _Prim | _Cls | _Tup | _Lst | _Set | _Dct | _DctView | _Exc | _Opt | _Rec

_UNK = _Unk()
_INT = _Prim("int")
_FLOAT = _Prim("float")
_BOOL = _Prim("bool")
_STR = _Prim("str")
_BYTES = _Prim("bytes")
_NONE = _Prim("None")
_ANY = _Prim("Any")

_PG_RECT = "mod_pygame___core__Rect"
_PG_SURF = "mod_pygame___core__Surface"
_PG_WIN = "mod_pygame___core__Window"
_PG_FONT = "mod_pygame___core__Font"
_PG_EVENT = "mod_pygame___core__Event"

_WIN_ONLY_METHODS = frozenset(
    {
        "get_events",
        "flip",
        "close",
        "set_caption",
        "get_mouse_pos",
        "get_mouse_pressed",
        "poll_events",
    }
)

_BUILTIN_ATTR_TYPES: dict[tuple[str, str], _Ty] = {
    (_PG_RECT, "x"): _INT,
    (_PG_RECT, "y"): _INT,
    (_PG_RECT, "w"): _INT,
    (_PG_RECT, "h"): _INT,
    (_PG_RECT, "width"): _INT,
    (_PG_RECT, "height"): _INT,
    (_PG_RECT, "left"): _INT,
    (_PG_RECT, "top"): _INT,
    (_PG_RECT, "right"): _INT,
    (_PG_RECT, "bottom"): _INT,
    (_PG_RECT, "centerx"): _INT,
    (_PG_RECT, "centery"): _INT,
    (_PG_RECT, "center"): _Tup((_INT, _INT)),
    (_PG_RECT, "topleft"): _Tup((_INT, _INT)),
    (_PG_RECT, "topright"): _Tup((_INT, _INT)),
    (_PG_RECT, "bottomleft"): _Tup((_INT, _INT)),
    (_PG_RECT, "bottomright"): _Tup((_INT, _INT)),
    (_PG_RECT, "midtop"): _Tup((_INT, _INT)),
    (_PG_RECT, "midbottom"): _Tup((_INT, _INT)),
    (_PG_RECT, "midleft"): _Tup((_INT, _INT)),
    (_PG_RECT, "midright"): _Tup((_INT, _INT)),
    (_PG_RECT, "size"): _Tup((_INT, _INT)),
    (_PG_SURF, "width"): _INT,
    (_PG_SURF, "height"): _INT,
    (_PG_WIN, "surface"): _Cls(_PG_SURF),
    (_PG_EVENT, "type"): _INT,
    (_PG_EVENT, "key"): _INT,
    (_PG_EVENT, "x"): _INT,
    (_PG_EVENT, "y"): _INT,
    (_PG_EVENT, "button"): _INT,
    (_PG_EVENT, "w"): _INT,
    (_PG_EVENT, "h"): _INT,
    (_PG_EVENT, "pos"): _Tup((_INT, _INT)),
}


def _widen_rec_to_any_dict(ty: _Ty) -> _Ty:
    if isinstance(ty, _Rec):
        return _Dct(_STR, _ANY)
    if isinstance(ty, _Lst):
        return _Lst(_widen_rec_to_any_dict(ty.elem))
    if isinstance(ty, _Opt):
        return _Opt(_widen_rec_to_any_dict(ty.elem))
    if isinstance(ty, _Dct):
        return _Dct(ty.key, _widen_rec_to_any_dict(ty.val))
    return ty


def _is_concrete(ty: _Ty) -> bool:
    if isinstance(ty, (_Unk, _Rec)):
        return False
    if isinstance(ty, _Tup):
        return all(_is_concrete(e) for e in ty.elts)
    if isinstance(ty, (_Lst, _Set)):
        return _is_concrete(ty.elem)
    if isinstance(ty, _Dct):
        return _is_concrete(ty.key) and _is_concrete(ty.val)
    if isinstance(ty, _Opt):
        return _is_concrete(ty.elem)
    return True


_CLASS_BASES: dict[str, str] = {}


def _lca_class(a: str, b: str) -> str | None:
    if a == b:
        return a
    anc_a: set[str] = set()
    ca: str | None = a
    while ca is not None:
        anc_a.add(ca)
        ca = _CLASS_BASES.get(ca)
    cb: str | None = b
    while cb is not None:
        if cb in anc_a:
            return cb
        cb = _CLASS_BASES.get(cb)
    return None


def _join(a: _Ty, b: _Ty) -> _Ty:
    if isinstance(a, _Unk):
        return b
    if isinstance(b, _Unk) or a == b:
        return a
    if a == _NONE:
        return b if isinstance(b, _Opt) else _Opt(b)
    if b == _NONE:
        return a if isinstance(a, _Opt) else _Opt(a)
    if isinstance(a, _Opt) and isinstance(b, _Opt):
        return _Opt(_join(a.elem, b.elem))
    if isinstance(a, _Opt):
        return _Opt(_join(a.elem, b))
    if isinstance(b, _Opt):
        return _Opt(_join(a, b.elem))
    if a == _ANY or b == _ANY:
        return _ANY
    if isinstance(a, _Prim) and isinstance(b, _Prim):
        pair = {a.name, b.name}
        if pair == {"int", "float"}:
            return _FLOAT
        if pair == {"bool", "int"}:
            return _INT
        if pair == {"bool", "float"}:
            return _FLOAT
        return a
    if isinstance(a, _Exc) and isinstance(b, _Exc):
        return _Exc(exc_lca([a.name, b.name]))
    if isinstance(a, _Cls) and isinstance(b, _Cls):
        if {a.name, b.name} == {_PG_WIN, _PG_SURF}:
            return _Cls(_PG_SURF)
        lca = _lca_class(a.name, b.name)
        if lca is not None:
            return _Cls(lca)
        return a
    if isinstance(a, _Lst) and isinstance(b, _Lst):
        return _Lst(_join(a.elem, b.elem))
    if isinstance(a, _Set) and isinstance(b, _Set):
        return _Set(_join(a.elem, b.elem))
    if isinstance(a, _Dct) and isinstance(b, _Dct):
        ak = a.key.elem if isinstance(a.key, _Opt) else a.key
        bk = b.key.elem if isinstance(b.key, _Opt) else b.key
        k_j = (
            bk
            if ak == _ANY and bk in (_INT, _STR, _BOOL)
            else ak
            if bk == _ANY and ak in (_INT, _STR, _BOOL)
            else _join(ak, bk)
        )
        return _Dct(k_j, _join(a.val, b.val))
    if isinstance(a, _Rec) and isinstance(b, _Rec):
        da = dict(a.fields)
        db = dict(b.fields)
        if da.keys() == db.keys():
            return _Rec(tuple((k, _join(da[k], db[k])) for k in da))
        return _UNK
    if isinstance(a, _Dct) and isinstance(b, _Rec) and a.key == _STR:
        return _Dct(_STR, _ANY)
    if isinstance(b, _Dct) and isinstance(a, _Rec) and b.key == _STR:
        return _Dct(_STR, _ANY)
    if isinstance(a, _Rec) or isinstance(b, _Rec):
        return _UNK
    if isinstance(a, _Tup) and isinstance(b, _Tup) and len(a.elts) == len(b.elts):
        return _Tup(tuple(_join(x, y) for x, y in zip(a.elts, b.elts, strict=True)))
    if (
        isinstance(a, (_Dct, _Lst, _Set))
        and isinstance(b, (_Dct, _Lst, _Set))
        and type(a) is not type(b)
    ):
        return _ANY
    return a


def _parse_ann(node: ast.expr | None, known_classes: set[str]) -> _Ty:
    if node is None:
        return _UNK
    if isinstance(node, ast.Constant):
        if node.value is None:
            return _NONE
        if isinstance(node.value, str):
            try:
                return _parse_ann(ast.parse(node.value, mode="eval").body, known_classes)
            except SyntaxError:
                return _UNK
        return _UNK
    if isinstance(node, ast.Name):
        if node.id in ("int", "float", "bool", "str", "bytes"):
            return _Prim(node.id)
        if node.id in EXC_TYPE_NAMES:
            return _Exc(node.id)
        if node.id == "None":
            return _NONE
        if node.id == "Any":
            return _ANY
        if node.id in known_classes:
            return _Cls(node.id)
        return _UNK
    if isinstance(node, ast.BinOp) and isinstance(node.op, ast.BitOr):
        lt = _parse_ann(node.left, known_classes)
        rt = _parse_ann(node.right, known_classes)
        if lt == _NONE:
            return rt if isinstance(rt, _Opt) else _Opt(rt)
        if rt == _NONE:
            return lt if isinstance(lt, _Opt) else _Opt(lt)
        return _UNK
    if isinstance(node, ast.Subscript) and isinstance(node.value, ast.Name):
        head = node.value.id
        if head in ("list", "List"):
            return _Lst(_parse_ann(node.slice, known_classes))
        if head in ("set", "Set"):
            return _Set(_parse_ann(node.slice, known_classes))
        if head in ("dict", "Dict") and isinstance(node.slice, ast.Tuple) and (
            len(node.slice.elts) == 2
        ):
            return _Dct(
                _parse_ann(node.slice.elts[0], known_classes),
                _parse_ann(node.slice.elts[1], known_classes),
            )
        if head in ("tuple", "Tuple"):
            if isinstance(node.slice, ast.Tuple):
                return _Tup(tuple(_parse_ann(e, known_classes) for e in node.slice.elts))
            return _Tup((_parse_ann(node.slice, known_classes),))
        if head == "Optional":
            inner = _parse_ann(node.slice, known_classes)
            return inner if isinstance(inner, _Opt) else _Opt(inner)
    return _UNK


def _to_ast(ty: _Ty) -> ast.expr:
    if isinstance(ty, _Prim):
        if ty.name == "None":
            return ast.Constant(value=None)
        return ast.Name(id=ty.name, ctx=ast.Load())
    if isinstance(ty, _Cls):
        return ast.Name(id=ty.name, ctx=ast.Load())
    if isinstance(ty, _Exc):
        return ast.Name(id=ty.name, ctx=ast.Load())
    if isinstance(ty, _Opt):
        return ast.BinOp(left=_to_ast(ty.elem), op=ast.BitOr(), right=ast.Constant(value=None))
    if isinstance(ty, _Lst):
        return ast.Subscript(
            value=ast.Name(id="list", ctx=ast.Load()), slice=_to_ast(ty.elem), ctx=ast.Load()
        )
    if isinstance(ty, _Set):
        return ast.Subscript(
            value=ast.Name(id="set", ctx=ast.Load()), slice=_to_ast(ty.elem), ctx=ast.Load()
        )
    if isinstance(ty, _Dct):
        k_ty = ty.key.elem if isinstance(ty.key, _Opt) else ty.key
        k_ast = ast.Name(id="str", ctx=ast.Load()) if k_ty == _ANY else _to_ast(k_ty)
        return ast.Subscript(
            value=ast.Name(id="dict", ctx=ast.Load()),
            slice=ast.Tuple(elts=[k_ast, _to_ast(ty.val)], ctx=ast.Load()),
            ctx=ast.Load(),
        )
    if isinstance(ty, _Tup):
        elts = [_to_ast(e) for e in ty.elts]
        slc: ast.expr = ast.Tuple(elts=elts, ctx=ast.Load()) if len(elts) != 1 else elts[0]
        return ast.Subscript(
            value=ast.Name(id="tuple", ctx=ast.Load()), slice=slc, ctx=ast.Load()
        )
    return ast.Constant(value=None)


# ---------------------------------------------------------------------------
# Signature table & inferencer
# ---------------------------------------------------------------------------


@dataclass(slots=True)
class _FnSig:
    node: ast.FunctionDef
    owner_class: str | None
    param_names: list[str]
    param_tys: list[_Ty]
    param_fixed: list[bool]
    ret_ty: _Ty
    ret_fixed: bool
    is_property: bool
    locals_ty: dict[str, _Ty]
    nested: dict[str, _FnSig]
    parent: _FnSig | None = None


def _fn_missing_ann(fn: ast.FunctionDef, *, is_method: bool) -> bool:
    if fn.returns is None:
        return True
    for idx, arg in enumerate(fn.args.args):
        if is_method and idx == 0 and arg.arg in ("self", "cls"):
            continue
        if arg.annotation is None:
            return True
    return False


def _is_user_fn(node: ast.FunctionDef) -> bool:
    from pyfasmc.frontend.compat import _is_stdlib_mod_sym

    return not _is_stdlib_mod_sym(node.name) or _fn_missing_ann(node, is_method=False)


def _is_user_cls(node: ast.ClassDef) -> bool:
    from pyfasmc.frontend.compat import _is_stdlib_mod_sym

    if not _is_stdlib_mod_sym(node.name):
        return True
    return any(
        isinstance(m, ast.FunctionDef) and _fn_missing_ann(m, is_method=True)
        for m in node.body
    )


def _iter_direct_nested_defs(body: list[ast.stmt]) -> list[ast.FunctionDef]:
    found: list[ast.FunctionDef] = []
    for st in body:
        if isinstance(st, ast.FunctionDef):
            found.append(st)
        elif isinstance(st, (ast.If, ast.While, ast.For)):
            found.extend(_iter_direct_nested_defs(st.body))
            found.extend(_iter_direct_nested_defs(st.orelse))
        elif isinstance(st, ast.With):
            found.extend(_iter_direct_nested_defs(st.body))
        elif isinstance(st, ast.Try):
            found.extend(_iter_direct_nested_defs(st.body))
            for h in st.handlers:
                found.extend(_iter_direct_nested_defs(h.body))
            found.extend(_iter_direct_nested_defs(st.orelse))
            found.extend(_iter_direct_nested_defs(st.finalbody))
    return found


def _needs_inference(tree: ast.Module) -> bool:
    def check_fn(fn: ast.FunctionDef, is_method: bool) -> bool:
        if fn.returns is None:
            return True
        for idx, arg in enumerate(fn.args.args):
            if is_method and idx == 0 and arg.arg == "self":
                continue
            if arg.annotation is None:
                return True
        if any(check_fn(st, False) for st in _iter_direct_nested_defs(fn.body)):
            return True
        tup_assigns: set[str] = set()
        none_locals: set[str] = set()
        dict_locals: set[str] = set()
        for nd in ast.walk(fn):
            if isinstance(nd, ast.Assign) and len(nd.targets) == 1 and isinstance(
                nd.targets[0], ast.Name
            ):
                nm = nd.targets[0].id
                if isinstance(nd.value, ast.Tuple):
                    if nm in tup_assigns:
                        return True
                    tup_assigns.add(nm)
                elif isinstance(nd.value, ast.Constant) and nd.value.value is None:
                    none_locals.add(nm)
                elif isinstance(nd.value, ast.Dict):
                    if not nd.value.keys or any(
                        isinstance(v, ast.List) and not v.elts for v in nd.value.values
                    ):
                        return True
                    dict_locals.add(nm)
                elif (isinstance(nd.value, ast.List) and not nd.value.elts) or (
                    isinstance(nd.value, ast.Call)
                    and isinstance(nd.value.func, ast.Name)
                    and nd.value.func.id in ("set", "deque", "mod_collections__deque")
                    and not nd.value.args
                ):
                    return True
        return bool(none_locals & dict_locals)

    for st in tree.body:
        if isinstance(st, ast.FunctionDef) and _is_user_fn(st) and check_fn(st, False):
            return True
        if isinstance(st, ast.ClassDef) and _is_user_cls(st):
            declared = {
                b.target.id
                for b in st.body
                if isinstance(b, ast.AnnAssign) and isinstance(b.target, ast.Name)
            }
            for mem in st.body:
                if isinstance(mem, ast.FunctionDef):
                    if check_fn(mem, True):
                        return True
                    for nd in ast.walk(mem):
                        if (
                            isinstance(nd, (ast.Assign, ast.AnnAssign))
                            and (
                                (
                                    isinstance(nd, ast.AnnAssign)
                                    and isinstance(nd.target, ast.Attribute)
                                    and isinstance(nd.target.value, ast.Name)
                                    and nd.target.value.id == "self"
                                    and nd.target.attr not in declared
                                )
                                or (
                                    isinstance(nd, ast.Assign)
                                    and len(nd.targets) == 1
                                    and isinstance(nd.targets[0], ast.Attribute)
                                    and isinstance(nd.targets[0].value, ast.Name)
                                    and nd.targets[0].value.id == "self"
                                    and nd.targets[0].attr not in declared
                                )
                            )
                        ):
                            return True
        elif not isinstance(st, (ast.FunctionDef, ast.ClassDef, ast.Import, ast.ImportFrom)):
            for nd in ast.walk(st):
                if isinstance(nd, ast.Assign) and len(nd.targets) == 1 and isinstance(
                    nd.targets[0], ast.Name
                ) and (
                    (isinstance(nd.value, ast.Dict) and not nd.value.keys)
                    or (isinstance(nd.value, ast.List) and not nd.value.elts)
                ):
                    return True
    return False


def _is_classmethod(fn: ast.FunctionDef) -> bool:
    return any(isinstance(d, ast.Name) and d.id == "classmethod" for d in fn.decorator_list)


def _uses_win_only_method(fn: ast.FunctionDef, param_name: str) -> bool:
    for nd in ast.walk(fn):
        if (
            isinstance(nd, ast.Call)
            and isinstance(nd.func, ast.Attribute)
            and isinstance(nd.func.value, ast.Name)
            and nd.func.value.id == param_name
            and nd.func.attr in _WIN_ONLY_METHODS
        ):
            return True
    return False


class _CompatInferencer:
    def __init__(self, tree: ast.Module) -> None:
        self.tree = tree
        self.classes: set[str] = {
            st.name for st in tree.body if isinstance(st, ast.ClassDef)
        }
        self.class_bases: dict[str, list[str]] = {
            st.name: [
                b.id for b in st.bases if isinstance(b, ast.Name) and b.id in self.classes
            ]
            for st in tree.body
            if isinstance(st, ast.ClassDef)
        }
        self.funcs: dict[str, _FnSig] = {}
        self.methods: dict[tuple[str, str], _FnSig] = {}
        self.class_fields: dict[str, dict[str, _Ty]] = {c: {} for c in self.classes}
        self.fixed_class_fields: dict[str, set[str]] = {c: set() for c in self.classes}
        self.class_props: dict[str, set[str]] = {c: set() for c in self.classes}
        self.globals_ty: dict[str, _Ty] = {}
        self.user_fns: list[_FnSig] = []
        self.user_classes: list[ast.ClassDef] = []
        self._seed()
        self._user_method_names: set[str] = {
            mn for cls_nm, mn in self.methods if not cls_nm.startswith("mod_")
        }
        self._defer_incomplete_dicts = True
        self._clamp_helpers: dict[str, _FnSig] = {}
        self._detect_clamp_helpers()
        self._param_seen_classes: dict[tuple[int, int], set[str]] = {}

    def _lookup_method(self, cls_nm: str, method: str) -> _FnSig | None:
        stack = [cls_nm]
        seen: set[str] = set()
        while stack:
            cur = stack.pop(0)
            if cur in seen:
                continue
            seen.add(cur)
            hit = self.methods.get((cur, method))
            if hit is not None:
                return hit
            stack.extend(self.class_bases.get(cur, ()))
        return None

    def _lookup_field(self, cls_nm: str, field: str) -> _Ty | None:
        stack = [cls_nm]
        seen: set[str] = set()
        while stack:
            cur = stack.pop(0)
            if cur in seen:
                continue
            seen.add(cur)
            hit = self.class_fields.get(cur, {}).get(field)
            if hit is not None and not isinstance(hit, _Unk):
                return hit
            stack.extend(self.class_bases.get(cur, ()))
        return None

    def _detect_clamp_helpers(self) -> None:
        for sig in self.user_fns:
            if (
                sig.owner_class is not None
                or sig.parent is not None
                or len(sig.param_names) != 3
                or any(sig.param_fixed)
                or sig.ret_fixed
                or sig.node.args.defaults
                or sig.node.args.kwonlyargs
                or len(sig.node.body) != 1
            ):
                continue
            ret_st = sig.node.body[0]
            if not isinstance(ret_st, ast.Return) or not isinstance(ret_st.value, ast.Call):
                continue
            outer = ret_st.value
            if (
                not isinstance(outer.func, ast.Name)
                or outer.func.id not in ("min", "max")
                or len(outer.args) != 2
                or outer.keywords
            ):
                continue
            inner_op = "max" if outer.func.id == "min" else "min"
            names_used: list[str] = []
            inner_found = False
            for oa in outer.args:
                if isinstance(oa, ast.Name):
                    names_used.append(oa.id)
                elif (
                    isinstance(oa, ast.Call)
                    and isinstance(oa.func, ast.Name)
                    and oa.func.id == inner_op
                    and len(oa.args) == 2
                    and not oa.keywords
                    and isinstance(oa.args[0], ast.Name)
                    and isinstance(oa.args[1], ast.Name)
                ):
                    inner_found = True
                    names_used.extend([oa.args[0].id, oa.args[1].id])
                else:
                    inner_found = False
                    break
            if inner_found and set(names_used) == set(sig.param_names) and len(names_used) == 3:
                self._clamp_helpers[sig.node.name] = sig

    def _register_fn(
        self,
        fn: ast.FunctionDef,
        owner: str | None,
        parent: _FnSig | None,
        is_user: bool,
    ) -> _FnSig:
        pnames = [a.arg for a in fn.args.args]
        ptys: list[_Ty] = []
        pfixed: list[bool] = []
        for idx, arg in enumerate(fn.args.args):
            if owner is not None and idx == 0 and (
                arg.arg == "self" or (arg.arg == "cls" and _is_classmethod(fn))
            ):
                ptys.append(_Cls(owner))
                pfixed.append(True)
            elif arg.annotation is not None:
                ptys.append(_parse_ann(arg.annotation, self.classes))
                pfixed.append(True)
            else:
                ptys.append(_UNK)
                pfixed.append(False)
        ret_ty = _parse_ann(fn.returns, self.classes) if fn.returns is not None else _UNK
        is_prop = any(isinstance(d, ast.Name) and d.id == "property" for d in fn.decorator_list)
        sig = _FnSig(
            node=fn,
            owner_class=owner,
            param_names=pnames,
            param_tys=ptys,
            param_fixed=pfixed,
            ret_ty=ret_ty,
            ret_fixed=fn.returns is not None,
            is_property=is_prop,
            locals_ty={},
            nested={},
            parent=parent,
        )
        if is_user:
            self.user_fns.append(sig)
            for st in _iter_direct_nested_defs(fn.body):
                ns = self._register_fn(st, None, sig, True)
                sig.nested[st.name] = ns
        return sig

    def _seed(self) -> None:
        for st in self.tree.body:
            if isinstance(st, ast.AnnAssign) and isinstance(st.target, ast.Name):
                ty = _parse_ann(st.annotation, self.classes)
                if not isinstance(ty, _Unk):
                    self.globals_ty[st.target.id] = ty
            elif isinstance(st, ast.FunctionDef):
                sig = self._register_fn(st, None, None, _is_user_fn(st))
                self.funcs[st.name] = sig
            elif isinstance(st, ast.ClassDef):
                is_u = _is_user_cls(st)
                if is_u:
                    self.user_classes.append(st)
                for mem in st.body:
                    if isinstance(mem, ast.AnnAssign) and isinstance(mem.target, ast.Name):
                        f_ty = _parse_ann(mem.annotation, self.classes)
                        self.class_fields[st.name][mem.target.id] = f_ty
                        if _is_concrete(f_ty) and f_ty not in (_NONE, _ANY):
                            self.fixed_class_fields[st.name].add(mem.target.id)
                    elif isinstance(mem, ast.FunctionDef):
                        for b in mem.body:
                            if (
                                isinstance(b, ast.AnnAssign)
                                and isinstance(b.target, ast.Attribute)
                                and isinstance(b.target.value, ast.Name)
                                and b.target.value.id == "self"
                            ):
                                f_ty = _parse_ann(b.annotation, self.classes)
                                if b.target.attr not in self.class_fields[st.name] and (
                                    mem.name == "__init__"
                                    or (_is_concrete(f_ty) and f_ty not in (_NONE, _ANY))
                                ):
                                    self.class_fields[st.name][b.target.attr] = f_ty
                                    if _is_concrete(f_ty) and f_ty not in (_NONE, _ANY):
                                        self.fixed_class_fields[st.name].add(b.target.attr)
                        msig = self._register_fn(mem, st.name, None, is_u)
                        self.methods[(st.name, mem.name)] = msig
                        if msig.is_property:
                            self.class_props[st.name].add(mem.name)

    def _lookup_var(self, name: str, scope: _FnSig | None) -> _Ty:
        cur = scope
        while cur is not None:
            if name in cur.locals_ty:
                return cur.locals_ty[name]
            for pn, pt in zip(cur.param_names, cur.param_tys, strict=True):
                if pn == name:
                    return pt
            cur = cur.parent
        return self.globals_ty.get(name, _UNK)

    def _set_var(self, name: str, ty: _Ty, scope: _FnSig | None) -> bool:
        if isinstance(ty, _Unk):
            return False
        if scope is None:
            old = self.globals_ty.get(name, _UNK)
            nxt = _join(old, ty)
            if nxt != old:
                self.globals_ty[name] = nxt
                return True
            return False
        if name in scope.param_names:
            idx = scope.param_names.index(name)
            if not scope.param_fixed[idx]:
                old = scope.param_tys[idx]
                nxt = _join(old, ty)
                if nxt != old:
                    scope.param_tys[idx] = nxt
                    return True
            return False
        old = scope.locals_ty.get(name, _UNK)
        nxt = _join(old, ty)
        if nxt != old:
            scope.locals_ty[name] = nxt
            return True
        return False

    def _lookup_fn(self, name: str, scope: _FnSig | None) -> _FnSig | None:
        cur = scope
        while cur is not None:
            if name in cur.nested:
                return cur.nested[name]
            cur = cur.parent
        return self.funcs.get(name)

    def _update_param(self, sig: _FnSig, idx: int, ty: _Ty) -> bool:
        if idx < 0 or idx >= len(sig.param_tys) or sig.param_fixed[idx] or isinstance(ty, _Unk):
            return False
        # Do not specialize a Window parameter to Window if the body never uses Window-only APIs;
        # widening to Surface allows both Window and Surface callers seamlessly.
        if (
            isinstance(ty, _Cls)
            and ty.name == _PG_WIN
            and not _uses_win_only_method(sig.node, sig.param_names[idx])
        ):
            ty = _Cls(_PG_SURF)
        old = sig.param_tys[idx]
        nxt = _join(old, ty)
        if nxt != old:
            sig.param_tys[idx] = nxt
            return True
        return False

    def _iter_elem(self, seq_ty: _Ty) -> _Ty:
        if isinstance(seq_ty, (_Lst, _Set)):
            return seq_ty.elem
        if isinstance(seq_ty, _Tup) and seq_ty.elts:
            acc = seq_ty.elts[0]
            for e in seq_ty.elts[1:]:
                acc = _join(acc, e)
            return acc
        if isinstance(seq_ty, _DctView):
            return seq_ty.elem
        if isinstance(seq_ty, _Dct):
            return seq_ty.key
        if seq_ty == _STR:
            return _STR
        if seq_ty == _BYTES:
            return _INT
        if seq_ty == _ANY:
            return _ANY
        return _UNK

    def _infer_expr(self, expr: ast.expr, scope: _FnSig | None) -> _Ty:
        if isinstance(expr, ast.Constant):
            v = expr.value
            if v is None:
                return _NONE
            if isinstance(v, bool):
                return _BOOL
            if isinstance(v, int):
                return _INT
            if isinstance(v, float):
                return _FLOAT
            if isinstance(v, str):
                return _STR
            if isinstance(v, bytes):
                return _BYTES
            return _UNK
        if isinstance(expr, ast.Name):
            return self._lookup_var(expr.id, scope)
        if isinstance(expr, ast.JoinedStr):
            return _STR
        if isinstance(expr, ast.Compare):
            return _BOOL
        if isinstance(expr, ast.UnaryOp):
            if isinstance(expr.op, ast.Not):
                return _BOOL
            return self._infer_expr(expr.operand, scope)
        if isinstance(expr, ast.BoolOp):
            if isinstance(expr.op, ast.Or) and expr.values:
                acc_or: _Ty = _UNK
                for bv in expr.values[:-1]:
                    bt = self._infer_expr(bv, scope)
                    if bt == _NONE:
                        continue
                    acc_or = _join(acc_or, bt.elem) if isinstance(bt, _Opt) else _join(acc_or, bt)
                last_t = self._infer_expr(expr.values[-1], scope)
                return _join(acc_or, last_t)
            acc: _Ty = _UNK
            for bv in expr.values:
                acc = _join(acc, self._infer_expr(bv, scope))
            return acc
        if isinstance(expr, ast.BinOp):
            lt = self._infer_expr(expr.left, scope)
            rt = self._infer_expr(expr.right, scope)
            if isinstance(expr.op, ast.Div):
                if (isinstance(lt, _Cls) and lt.name == "mod_pathlib__Path") or rt == _STR:
                    return _Cls("mod_pathlib__Path")
                return _FLOAT
            if isinstance(expr.op, (ast.FloorDiv, ast.Mod)):
                if lt == _FLOAT or rt == _FLOAT:
                    return _FLOAT
                return _INT
            if isinstance(expr.op, ast.Mult):
                if isinstance(lt, _Lst) and rt in (_INT, _BOOL):
                    return lt
                if isinstance(rt, _Lst) and lt in (_INT, _BOOL):
                    return rt
            if isinstance(expr.op, ast.Add) and isinstance(lt, _Lst) and isinstance(rt, _Lst):
                return _Lst(_join(lt.elem, rt.elem))
            if isinstance(expr.op, (ast.BitOr, ast.BitAnd, ast.Sub, ast.BitXor)):
                if isinstance(lt, (_Set, _DctView)) and isinstance(rt, (_Set, _DctView)):
                    return _Set(_join(lt.elem, rt.elem))
                if isinstance(lt, _Set):
                    return lt
                if isinstance(rt, _Set):
                    return rt
            if lt == _STR or rt == _STR:
                return _STR
            if lt == _FLOAT or rt == _FLOAT:
                return _FLOAT
            if isinstance(expr.op, (ast.Add, ast.Sub, ast.Mult)) and (
                lt in (_INT, _BOOL) or rt in (_INT, _BOOL)
            ):
                return _INT
            return _UNK
        if isinstance(expr, ast.IfExp):
            body_ty = self._infer_expr(expr.body, scope)
            else_ty = self._infer_expr(expr.orelse, scope)
            t = expr.test
            if (
                isinstance(t, ast.Compare)
                and len(t.ops) == 1
                and isinstance(t.ops[0], ast.IsNot)
                and isinstance(t.left, ast.Name)
                and isinstance(t.comparators[0], ast.Constant)
                and t.comparators[0].value is None
                and isinstance(expr.body, ast.Name)
                and expr.body.id == t.left.id
                and isinstance(body_ty, _Opt)
            ):
                body_ty = body_ty.elem
            elif (
                isinstance(t, ast.Compare)
                and len(t.ops) == 1
                and isinstance(t.ops[0], ast.Is)
                and isinstance(t.left, ast.Name)
                and isinstance(t.comparators[0], ast.Constant)
                and t.comparators[0].value is None
                and isinstance(expr.orelse, ast.Name)
                and expr.orelse.id == t.left.id
                and isinstance(else_ty, _Opt)
            ):
                else_ty = else_ty.elem
            elif (
                isinstance(t, ast.Name)
                and isinstance(expr.body, ast.Name)
                and expr.body.id == t.id
                and isinstance(body_ty, _Opt)
            ):
                body_ty = body_ty.elem
            return _join(body_ty, else_ty)
        if isinstance(expr, ast.Tuple):
            return _Tup(tuple(self._infer_expr(e, scope) for e in expr.elts))
        if isinstance(expr, ast.List):
            acc = _UNK
            for e in expr.elts:
                acc = _join(acc, self._infer_expr(e, scope))
            return _Lst(acc)
        if isinstance(expr, ast.Set):
            acc_s: _Ty = _UNK
            for e in expr.elts:
                acc_s = _join(acc_s, self._infer_expr(e, scope))
            return _Set(acc_s)
        if isinstance(expr, ast.Dict):
            keys_s: list[str] = []
            v_list: list[_Ty] = []
            all_const_str = bool(expr.keys)
            kt: _Ty = _UNK
            vt: _Ty = _UNK
            for dk, dv in zip(expr.keys, expr.values, strict=True):
                if dk is not None:
                    kt = _join(kt, self._infer_expr(dk, scope))
                    if isinstance(dk, ast.Constant) and isinstance(dk.value, str):
                        keys_s.append(dk.value)
                    else:
                        all_const_str = False
                else:
                    all_const_str = False
                dvt = self._infer_expr(dv, scope)
                v_list.append(dvt)
                vt = _join(vt, dvt)
            if (
                all_const_str
                and len(set(keys_s)) == len(keys_s)
                and len(keys_s) >= 2
                and all(not isinstance(t, _Unk) for t in v_list)
                and len(set(v_list)) >= 2
            ):
                return _Rec(tuple(zip(keys_s, v_list, strict=True)))
            if (
                self._defer_incomplete_dicts
                and all_const_str
                and len(set(keys_s)) == len(keys_s)
                and len(keys_s) >= 2
                and any(isinstance(t, _Unk) for t in v_list)
            ):
                return _UNK
            prim_names = {t.name for t in v_list if isinstance(t, _Prim)}
            if len(prim_names) >= 2 and not prim_names <= {"int", "float", "bool"}:
                vt = _ANY
            return _Dct(kt, vt)
        if isinstance(expr, ast.ListComp):
            saved = dict(scope.locals_ty) if scope is not None else dict(self.globals_ty)
            for gen in expr.generators:
                self._bind_for_target(gen.target, self._infer_iter(gen.iter, scope), scope)
            elt_ty = self._infer_expr(expr.elt, scope)
            if scope is not None:
                scope.locals_ty = saved
            else:
                self.globals_ty = saved
            return _Lst(elt_ty)
        if isinstance(expr, ast.DictComp):
            saved = dict(scope.locals_ty) if scope is not None else dict(self.globals_ty)
            for gen in expr.generators:
                self._bind_for_target(gen.target, self._infer_iter(gen.iter, scope), scope)
            k_ty = self._infer_expr(expr.key, scope)
            v_ty = self._infer_expr(expr.value, scope)
            if scope is not None:
                scope.locals_ty = saved
            else:
                self.globals_ty = saved
            return _Dct(k_ty, v_ty)
        if isinstance(expr, ast.Subscript):
            val_ty = self._infer_expr(expr.value, scope)
            if isinstance(expr.slice, ast.Slice):
                if isinstance(val_ty, _Lst):
                    return val_ty
                if val_ty == _STR:
                    return _STR
                if val_ty == _BYTES:
                    return _BYTES
                if isinstance(val_ty, _Tup):
                    s_lo = (
                        expr.slice.lower.value
                        if isinstance(expr.slice.lower, ast.Constant)
                        and type(expr.slice.lower.value) is int
                        else None
                    )
                    s_hi = (
                        expr.slice.upper.value
                        if isinstance(expr.slice.upper, ast.Constant)
                        and type(expr.slice.upper.value) is int
                        else None
                    )
                    s_st = (
                        expr.slice.step.value
                        if isinstance(expr.slice.step, ast.Constant)
                        and type(expr.slice.step.value) is int
                        else (
                            -expr.slice.step.operand.value
                            if isinstance(expr.slice.step, ast.UnaryOp)
                            and isinstance(expr.slice.step.op, ast.USub)
                            and isinstance(expr.slice.step.operand, ast.Constant)
                            and type(expr.slice.step.operand.value) is int
                            else 1
                        )
                    )
                    if (expr.slice.lower is None or s_lo is not None) and (
                        expr.slice.upper is None or s_hi is not None
                    ):
                        idxs = range(*slice(s_lo, s_hi, s_st).indices(len(val_ty.elts)))
                        return _Tup(tuple(val_ty.elts[i] for i in idxs))
                return _UNK
            if isinstance(val_ty, _Lst):
                return val_ty.elem
            if val_ty == _BYTES:
                return _INT
            if val_ty == _STR:
                return _STR
            if isinstance(val_ty, _Dct):
                return val_ty.val
            if isinstance(val_ty, _Opt) and isinstance(val_ty.elem, _Rec):
                val_ty = val_ty.elem
            if isinstance(val_ty, _Rec):
                if isinstance(expr.slice, ast.Constant) and isinstance(expr.slice.value, str):
                    return dict(val_ty.fields).get(expr.slice.value, _UNK)
                return _UNK
            if (
                isinstance(val_ty, _Tup)
                and isinstance(expr.slice, ast.Constant)
                and type(expr.slice.value) is int
            ):
                idx = expr.slice.value
                if idx < 0:
                    idx += len(val_ty.elts)
                if 0 <= idx < len(val_ty.elts):
                    return val_ty.elts[idx]
            return _UNK
        if isinstance(expr, ast.Attribute):
            obj_ty = self._infer_expr(expr.value, scope)
            if isinstance(obj_ty, _Opt) and isinstance(obj_ty.elem, (_Cls, _Exc)):
                obj_ty = obj_ty.elem
            if isinstance(obj_ty, _Exc):
                if expr.attr == "args":
                    return _Lst(_STR)
                if expr.attr in ("errno", "code", "pos", "lineno", "colno"):
                    return _INT
                if expr.attr in ("msg", "strerror", "doc", "name"):
                    return _STR
                if expr.attr == "filename":
                    return _Opt(_STR)
                return _UNK
            if isinstance(obj_ty, _Cls):
                if (obj_ty.name, expr.attr) in _BUILTIN_ATTR_TYPES:
                    return _BUILTIN_ATTR_TYPES[(obj_ty.name, expr.attr)]
                if expr.attr in self.class_props.get(obj_ty.name, set()):
                    ms = self._lookup_method(obj_ty.name, expr.attr)
                    if ms is not None:
                        return ms.ret_ty
                fty_hit = self._lookup_field(obj_ty.name, expr.attr)
                if fty_hit is not None:
                    return fty_hit
            return _UNK
        if isinstance(expr, ast.Call):
            return self._infer_call(expr, scope)
        return _UNK

    def _infer_iter(self, node: ast.expr, scope: _FnSig | None) -> _Ty:
        if isinstance(node, ast.Call):
            if isinstance(node.func, ast.Name):
                if node.func.id == "range":
                    return _INT
                if node.func.id == "enumerate" and node.args:
                    return _Tup((_INT, self._infer_iter(node.args[0], scope)))
                if node.func.id == "reversed" and node.args:
                    return self._infer_iter(node.args[0], scope)
                if node.func.id == "zip" and node.args:
                    return _Tup(tuple(self._infer_iter(a, scope) for a in node.args))
            elif isinstance(node.func, ast.Attribute) and node.func.attr == "items":
                dty = self._infer_expr(node.func.value, scope)
                if isinstance(dty, _Dct):
                    return _Tup((dty.key, dty.val))
        return self._iter_elem(self._infer_expr(node, scope))

    def _infer_call(self, call: ast.Call, scope: _FnSig | None) -> _Ty:
        if isinstance(call.func, ast.Name):
            nm = call.func.id
            if nm in ("len", "int", "id", "ord"):
                return _INT
            if nm == "float":
                return _FLOAT
            if nm in ("bool", "any", "all"):
                return _BOOL
            if nm == "mod_struct__pack":
                return _BYTES
            if nm in ("mod_struct__unpack", "mod_struct__unpack_from"):
                return _Lst(_INT)
            if nm == "str":
                return _STR
            if nm == "bytes":
                return _BYTES
            if nm == "bytearray":
                return _Lst(_INT)
            if nm == "memoryview" and call.args:
                return self._infer_expr(call.args[0], scope)
            if nm in ("abs", "mod_copy__deepcopy") and call.args:
                return self._infer_expr(call.args[0], scope)
            if nm == "mod_random__choice" and call.args:
                return self._iter_elem(self._infer_expr(call.args[0], scope))
            if nm in ("mod_random__uniform", "mod_random__random"):
                return _FLOAT
            if nm in ("mod_random__randint", "mod_random__randrange"):
                return _INT
            if nm.startswith("mod_math__"):
                m_fn = nm.removeprefix("mod_math__")
                if m_fn in ("floor", "ceil", "trunc", "gcd", "lcm", "factorial"):
                    return _INT
                return _FLOAT
            if nm == "sum" and call.args:
                a0 = call.args[0]
                if isinstance(a0, ast.GeneratorExp):
                    saved = dict(scope.locals_ty) if scope is not None else dict(self.globals_ty)
                    for gen in a0.generators:
                        self._bind_for_target(gen.target, self._infer_iter(gen.iter, scope), scope)
                    et = self._infer_expr(a0.elt, scope)
                    if scope is not None:
                        scope.locals_ty = saved
                    else:
                        self.globals_ty = saved
                    return _FLOAT if et == _FLOAT else _INT
                st = self._infer_expr(a0, scope)
                et = self._iter_elem(st)
                return _FLOAT if et == _FLOAT else _INT
            if nm in ("min", "max") and call.args:
                if len(call.args) == 1:
                    return self._iter_elem(self._infer_expr(call.args[0], scope))
                acc = self._infer_expr(call.args[0], scope)
                for a in call.args[1:]:
                    acc = _join(acc, self._infer_expr(a, scope))
                return acc
            if nm == "dict" and len(call.args) == 1 and not call.keywords:
                return self._infer_expr(call.args[0], scope)
            if nm == "list":
                if not call.args:
                    return _Lst(_UNK)
                return _Lst(self._infer_iter(call.args[0], scope))
            if nm == "sorted" and call.args:
                return _Lst(self._infer_iter(call.args[0], scope))
            if nm == "next" and call.args:
                na0 = call.args[0]
                if isinstance(na0, ast.GeneratorExp):
                    saved_n = (
                        dict(scope.locals_ty) if scope is not None else dict(self.globals_ty)
                    )
                    for gen_n in na0.generators:
                        self._bind_for_target(
                            gen_n.target, self._infer_iter(gen_n.iter, scope), scope
                        )
                    et_n = self._infer_expr(na0.elt, scope)
                    if scope is not None:
                        scope.locals_ty = saved_n
                    else:
                        self.globals_ty = saved_n
                elif (
                    isinstance(na0, ast.Call)
                    and isinstance(na0.func, ast.Name)
                    and na0.func.id == "iter"
                    and len(na0.args) == 1
                ):
                    et_n = self._infer_iter(na0.args[0], scope)
                else:
                    et_n = self._infer_iter(na0, scope)
                if len(call.args) >= 2:
                    return _join(et_n, self._infer_expr(call.args[1], scope))
                return et_n
            if nm == "mod_re__sub":
                return _STR
            if nm == "mod_re__findall":
                return _Lst(_STR)
            if nm == "mod_csv__reader":
                return _Lst(_Lst(_STR))
            if nm == "tuple" and len(call.args) == 1 and not call.keywords:
                ta0 = call.args[0]
                if isinstance(ta0, ast.GeneratorExp):
                    saved_t = (
                        dict(scope.locals_ty) if scope is not None else dict(self.globals_ty)
                    )
                    for gen in ta0.generators:
                        self._bind_for_target(gen.target, self._infer_iter(gen.iter, scope), scope)
                    et_t = self._infer_expr(ta0.elt, scope)
                    if scope is not None:
                        scope.locals_ty = saved_t
                    else:
                        self.globals_ty = saved_t
                    return _Lst(et_t)
                tt0 = self._infer_expr(ta0, scope)
                if isinstance(tt0, (_Tup, _Lst)):
                    return tt0
                return _Lst(self._iter_elem(tt0))
            if nm == "set":
                if not call.args:
                    return _Set(_UNK)
                return _Set(self._infer_iter(call.args[0], scope))
            if nm in ("deque", "mod_collections__deque"):
                if call.args:
                    return _Lst(self._infer_iter(call.args[0], scope))
                return _Lst(_UNK)
            if nm == _PG_RECT:
                return _Cls(_PG_RECT)
            if nm == "mod_collections__Counter" and len(call.args) == 1 and not call.keywords:
                c_at = self._infer_expr(call.args[0], scope)
                if c_at in (_BYTES, _ANY) or (
                    isinstance(c_at, _Lst) and c_at.elem in (_INT, _BOOL)
                ):
                    return _Dct(_INT, _INT)
                return _Cls(nm)
            if nm in self.classes:
                return _Cls(nm)
            if nm in self._clamp_helpers and len(call.args) == 3 and not call.keywords:
                acc_c = self._infer_expr(call.args[0], scope)
                acc_c = _join(acc_c, self._infer_expr(call.args[1], scope))
                acc_c = _join(acc_c, self._infer_expr(call.args[2], scope))
                return acc_c
            sig = self._lookup_fn(nm, scope)
            if sig is not None:
                return sig.ret_ty
            return _UNK
        if isinstance(call.func, ast.Attribute):
            m = call.func.attr
            if (
                m == "from_bytes"
                and isinstance(call.func.value, ast.Name)
                and call.func.value.id == "int"
            ):
                return _INT
            if m == "to_bytes":
                recv_tb = self._infer_expr(call.func.value, scope)
                if recv_tb in (_INT, _BOOL, _UNK):
                    return _BYTES
            if m in ("decode", "hexdigest"):
                return _STR
            if m in ("encode", "digest"):
                return _BYTES
            if (
                m == "choice"
                and len(call.args) == 1
                and isinstance(call.func.value, ast.Name)
                and call.func.value.id in ("random", "mod_random")
            ):
                return self._iter_elem(self._infer_expr(call.args[0], scope))
            if (
                m in ("uniform", "random")
                and isinstance(call.func.value, ast.Name)
                and call.func.value.id in ("random", "mod_random")
            ):
                return _FLOAT
            if (
                m in ("randint", "randrange")
                and isinstance(call.func.value, ast.Name)
                and call.func.value.id in ("random", "mod_random")
            ):
                return _INT
            if (
                isinstance(call.func.value, ast.Name)
                and call.func.value.id in ("math", "mod_math")
            ):
                if m in ("floor", "ceil", "trunc", "gcd", "lcm", "factorial"):
                    return _INT
                return _FLOAT
            if (
                m == "deepcopy"
                and len(call.args) == 1
                and isinstance(call.func.value, ast.Name)
                and call.func.value.id in ("copy", "mod_copy")
            ):
                return self._infer_expr(call.args[0], scope)
            if isinstance(call.func.value, ast.Name) and call.func.value.id in ("re", "mod_re"):
                if m == "sub":
                    return _STR
                if m == "findall":
                    return _Lst(_STR)
            if (
                m == "reader"
                and isinstance(call.func.value, ast.Name)
                and call.func.value.id in ("csv", "mod_csv")
            ):
                return _Lst(_Lst(_STR))
            if isinstance(call.func.value, ast.Name) and call.func.value.id in (
                "sqlite3",
                "mod_sqlite3",
            ):
                if m == "connect":
                    return _Cls("mod_sqlite3__Connection")
                if m == "_row_at":
                    return _Cls("mod_json__JsonValue")
            if isinstance(call.func.value, ast.Name) and call.func.value.id in self.classes:
                msig = self._lookup_method(call.func.value.id, m)
                if msig is not None:
                    return msig.ret_ty
            recv = self._infer_expr(call.func.value, scope)
            if recv == _STR:
                if m in (
                    "strip",
                    "lstrip",
                    "rstrip",
                    "lower",
                    "upper",
                    "title",
                    "capitalize",
                    "swapcase",
                    "casefold",
                    "replace",
                    "ljust",
                    "rjust",
                    "center",
                    "zfill",
                    "expandtabs",
                    "join",
                ):
                    return _STR
                if m in ("find", "rfind", "index", "rindex", "count"):
                    return _INT
                if m in (
                    "startswith",
                    "endswith",
                    "isdigit",
                    "isalpha",
                    "isalnum",
                    "isspace",
                    "isupper",
                    "islower",
                    "isascii",
                    "isnumeric",
                    "isdecimal",
                    "isidentifier",
                    "istitle",
                    "isprintable",
                ):
                    return _BOOL
                if m in ("split", "rsplit", "splitlines"):
                    return _Lst(_STR)
            if isinstance(recv, _Opt) and isinstance(recv.elem, _Cls):
                recv = recv.elem
            if isinstance(recv, _Lst):
                if m == "pop":
                    return recv.elem
                if m in ("index", "count"):
                    return _INT
                if m == "copy":
                    return recv
                return _NONE
            if isinstance(recv, _Dct) and m == "get":
                return recv.val
            if isinstance(recv, _Dct) and m in ("keys", "values", "items"):
                return _DctView(m, recv.key, recv.val)
            if isinstance(recv, _DctView) and m == "isdisjoint":
                return _BOOL
            if recv == _ANY and m == "get":
                return _ANY
            if isinstance(recv, _Rec) and m == "get" and call.args:
                if isinstance(call.args[0], ast.Constant) and isinstance(call.args[0].value, str):
                    return dict(recv.fields).get(call.args[0].value, _UNK)
                return _UNK
            if isinstance(recv, _Cls):
                if recv.name == _PG_FONT and m == "render":
                    return _Cls(_PG_SURF)
                if recv.name == "mod_pygame__mixer__Sound" and m == "play":
                    return _Cls("mod_pygame__mixer__Channel")
                if recv.name == _PG_SURF and m == "get_rect":
                    return _Cls(_PG_RECT)
                if recv.name == _PG_RECT:
                    if m in ("inflate", "move", "copy"):
                        return _Cls(_PG_RECT)
                    if m in ("collidepoint", "colliderect"):
                        return _BOOL
                if recv.name in (_PG_WIN, _PG_SURF):
                    if m in ("get_width", "get_height"):
                        return _INT
                    if m == "get_size":
                        return _Tup((_INT, _INT))
                if recv.name == "mod_json__JsonValue":
                    if m == "values":
                        return _Lst(_Cls("mod_json__JsonValue"))
                    if m == "keys":
                        return _Lst(_STR)
                    if m == "get":
                        return _Cls("mod_json__JsonValue")
                    if m == "items":
                        return _Lst(_Tup((_STR, _Cls("mod_json__JsonValue"))))
                if recv.name == "mod_sqlite3__Connection" and m in (
                    "execute",
                    "executemany",
                    "executescript",
                ):
                    return _Cls("mod_sqlite3__Cursor")
                if recv.name == "mod_sqlite3__Cursor":
                    if m == "fetchall":
                        return _Lst(_Cls("mod_sqlite3__Row"))
                    if m == "fetchone":
                        return _Opt(_Cls("mod_sqlite3__Row"))
                if recv.name == "mod_sqlite3__Row":
                    if m == "to_dict":
                        return _Dct(_STR, _Cls("mod_json__JsonValue"))
                    if m == "at":
                        return _Cls("mod_json__JsonValue")
                msig = self._lookup_method(recv.name, m)
                if msig is not None:
                    return msig.ret_ty
        return _UNK

    def _bind_for_target(self, target: ast.expr, elem_ty: _Ty, scope: _FnSig | None) -> bool:
        if isinstance(target, ast.Name):
            return self._set_var(target.id, elem_ty, scope)
        if isinstance(target, ast.Tuple) and isinstance(elem_ty, _Tup):
            chg = False
            for elt, ety in zip(target.elts, elem_ty.elts, strict=False):
                chg = self._bind_for_target(elt, ety, scope) or chg
            return chg
        return False

    def _propagate_call_args(self, call: ast.Call, scope: _FnSig | None) -> bool:
        chg = False
        sig: _FnSig | None = None
        offset = 0
        is_heappush = (
            isinstance(call.func, ast.Name) and call.func.id == "mod_heapq__heappush"
        ) or (
            isinstance(call.func, ast.Attribute)
            and call.func.attr == "heappush"
            and isinstance(call.func.value, ast.Name)
            and call.func.value.id in ("heapq", "mod_heapq")
        )
        if is_heappush and len(call.args) == 2 and not call.keywords:
            hp_ty = self._infer_expr(call.args[1], scope)
            if not isinstance(hp_ty, _Unk):
                chg = self._assign_container_elem(call.args[0], hp_ty, scope) or chg
            return chg
        re_fn = ""
        str_pos = -1
        if (
            isinstance(call.func, ast.Attribute)
            and isinstance(call.func.value, ast.Name)
            and call.func.value.id in ("re", "mod_re")
        ):
            re_fn = call.func.attr
        elif isinstance(call.func, ast.Name) and call.func.id.startswith("mod_re__"):
            re_fn = call.func.id.removeprefix("mod_re__")
        if re_fn in ("sub", "search", "match", "fullmatch", "findall", "split"):
            str_pos = 2 if re_fn == "sub" else 1
            if str_pos < len(call.args):
                re_target = call.args[str_pos]
                if isinstance(re_target, ast.Name):
                    chg = self._set_var(re_target.id, _STR, scope) or chg
            return chg
        if isinstance(call.func, ast.Name):
            if call.func.id in self.classes:
                sig = self._lookup_method(call.func.id, "__init__")
                offset = 1
            else:
                sig = self._lookup_fn(call.func.id, scope)
        elif isinstance(call.func, ast.Attribute):
            if isinstance(call.func.value, ast.Name) and call.func.value.id in self.classes:
                msig = self._lookup_method(call.func.value.id, call.func.attr)
                if msig is not None:
                    sig = msig
                    offset = 1 if _is_classmethod(msig.node) else 0
            else:
                recv = self._infer_expr(call.func.value, scope)
                if isinstance(recv, _Opt) and isinstance(recv.elem, _Cls):
                    recv = recv.elem
                if isinstance(recv, _Lst) and call.func.attr in ("append", "insert"):
                    arg_idx = 0 if call.func.attr == "append" else 1
                    if arg_idx < len(call.args):
                        el_ty = self._infer_expr(call.args[arg_idx], scope)
                        if not isinstance(el_ty, _Unk):
                            if (
                                isinstance(recv.elem, _Prim)
                                and isinstance(el_ty, _Prim)
                                and recv.elem.name != el_ty.name
                                and "str" in (recv.elem.name, el_ty.name)
                            ):
                                chg = (
                                    self._assign_container_elem(call.func.value, _ANY, scope)
                                    or chg
                                )
                            else:
                                chg = (
                                    self._assign_container_elem(call.func.value, el_ty, scope)
                                    or chg
                                )
                        chg = (
                            self._backprop_container_arg(call.args[arg_idx], recv.elem, scope)
                            or chg
                        )
                elif (
                    isinstance(recv, _Lst)
                    and call.func.attr == "extend"
                    and len(call.args) == 1
                ):
                    el_ty = self._iter_elem(self._infer_expr(call.args[0], scope))
                    if not isinstance(el_ty, _Unk):
                        chg = (
                            self._assign_container_elem(call.func.value, el_ty, scope) or chg
                        )
                elif (
                    isinstance(recv, _Unk)
                    and call.func.attr in ("append", "insert", "extend")
                    and call.func.attr not in self._user_method_names
                ):
                    if call.func.attr == "extend" and len(call.args) == 1:
                        el_ty = self._iter_elem(self._infer_expr(call.args[0], scope))
                    else:
                        arg_idx = 0 if call.func.attr == "append" else 1
                        el_ty = (
                            self._infer_expr(call.args[arg_idx], scope)
                            if arg_idx < len(call.args)
                            else _UNK
                        )
                    if not isinstance(el_ty, _Unk):
                        chg = (
                            self._assign_container_elem(call.func.value, el_ty, scope) or chg
                        )
                elif isinstance(recv, _Set) and call.func.attr == "add" and len(call.args) == 1:
                    el_ty = self._infer_expr(call.args[0], scope)
                    if not isinstance(el_ty, _Unk):
                        chg = self._assign_container_elem(
                            call.func.value, el_ty, scope, is_set=True
                        ) or chg
                elif isinstance(recv, _Cls):
                    sig = self._lookup_method(recv.name, call.func.attr)
                    offset = 1
        if sig is not None:
            p_cur = offset
            for arg in call.args:
                if isinstance(arg, ast.Starred):
                    sty = self._infer_expr(arg.value, scope)
                    if isinstance(sty, _Tup):
                        for et in sty.elts:
                            chg = self._update_param(sig, p_cur, et) or chg
                            p_cur += 1
                    continue
                p_idx = p_cur
                p_cur += 1
                aty = self._infer_expr(arg, scope)
                if (
                    sig.owner_class is not None
                    and p_idx < len(sig.param_fixed)
                    and not sig.param_fixed[p_idx]
                    and isinstance(aty, _Cls)
                    and aty.name in self.classes
                    and not aty.name.startswith("mod_")
                ):
                    self._param_seen_classes.setdefault((id(sig), p_idx), set()).add(aty.name)
                elif (
                    sig.owner_class is not None
                    and p_idx < len(sig.param_fixed)
                    and not sig.param_fixed[p_idx]
                    and isinstance(aty, _Opt)
                    and isinstance(aty.elem, _Cls)
                    and aty.elem.name in self.classes
                    and not aty.elem.name.startswith("mod_")
                ):
                    self._param_seen_classes.setdefault((id(sig), p_idx), set()).add(
                        aty.elem.name
                    )
                chg = self._update_param(sig, p_idx, aty) or chg
                if p_idx < len(sig.param_tys):
                    chg = self._backprop_container_arg(arg, sig.param_tys[p_idx], scope) or chg
            for kw in call.keywords:
                if kw.arg is not None and kw.arg in sig.param_names:
                    k_idx = sig.param_names.index(kw.arg)
                    aty = self._infer_expr(kw.value, scope)
                    chg = self._update_param(sig, k_idx, aty) or chg
                    if k_idx < len(sig.param_tys):
                        chg = (
                            self._backprop_container_arg(kw.value, sig.param_tys[k_idx], scope)
                            or chg
                        )
        elif isinstance(call.func, ast.Name) and call.func.id in self.class_fields:
            fmap = self.class_fields[call.func.id]
            fvals = list(fmap.values())
            for p_idx, arg in enumerate(call.args):
                if isinstance(arg, ast.Starred):
                    break
                if p_idx < len(fvals):
                    chg = self._backprop_container_arg(arg, fvals[p_idx], scope) or chg
            for kw in call.keywords:
                if kw.arg is not None and kw.arg in fmap:
                    chg = self._backprop_container_arg(kw.value, fmap[kw.arg], scope) or chg
        return chg

    def _backprop_container_arg(
        self, arg: ast.expr, expected_ty: _Ty, scope: _FnSig | None
    ) -> bool:
        if not isinstance(arg, (ast.Name, ast.Attribute)):
            return False
        if not _is_concrete(expected_ty):
            return False
        aty = self._infer_expr(arg, scope)
        if not (
            isinstance(aty, _Unk)
            or (isinstance(aty, (_Lst, _Set, _Dct)) and not _is_concrete(aty))
        ):
            return False
        if isinstance(expected_ty, _Lst):
            return self._assign_container_elem(arg, expected_ty.elem, scope)
        if isinstance(expected_ty, _Set):
            return self._assign_container_elem(arg, expected_ty.elem, scope, is_set=True)
        if isinstance(expected_ty, _Dct):
            return self._update_dict_container(arg, expected_ty.key, expected_ty.val, scope)
        return False

    def _assign_container_elem(
        self,
        container: ast.expr,
        elem_ty: _Ty,
        scope: _FnSig | None,
        *,
        is_set: bool = False,
    ) -> bool:
        wrapped: _Ty = _Set(elem_ty) if is_set else _Lst(elem_ty)
        if isinstance(container, ast.Subscript):
            base_ty = self._infer_expr(container.value, scope)
            if isinstance(base_ty, _Dct):
                key_ty = self._infer_expr(container.slice, scope)
                return self._update_dict_container(container.value, key_ty, wrapped, scope)
            return self._assign_container_elem(container.value, wrapped, scope, is_set=False)
        if isinstance(container, ast.Name):
            return self._set_var(container.id, wrapped, scope)
        if isinstance(container, ast.Attribute):
            obj_ty = self._infer_expr(container.value, scope)
            if isinstance(obj_ty, _Opt) and isinstance(obj_ty.elem, _Cls):
                obj_ty = obj_ty.elem
            if isinstance(obj_ty, _Cls) and obj_ty.name in self.class_fields:
                if container.attr in self.fixed_class_fields.get(obj_ty.name, set()):
                    return False
                old = self.class_fields[obj_ty.name].get(container.attr, _UNK)
                nxt = _join(old, wrapped)
                if nxt != old:
                    self.class_fields[obj_ty.name][container.attr] = nxt
                    return True
        return False

    def _update_dict_container(
        self, container: ast.expr, key_ty: _Ty, val_ty: _Ty, scope: _FnSig | None
    ) -> bool:
        if isinstance(container, ast.Name):
            cur = self._lookup_var(container.id, scope)
            if isinstance(cur, _Lst):
                return False
            if (
                scope is not None
                and container.id not in scope.locals_ty
                and container.id not in scope.param_names
                and container.id in self.globals_ty
            ):
                old = self.globals_ty[container.id]
                if isinstance(old, _Lst):
                    return False
                nxt = _join(old, _Dct(key_ty, val_ty))
                if nxt != old:
                    self.globals_ty[container.id] = nxt
                    return True
                return False
            return self._set_var(container.id, _Dct(key_ty, val_ty), scope)
        if isinstance(container, ast.Subscript):
            outer_k = self._infer_expr(container.slice, scope)
            return self._update_dict_container(
                container.value, outer_k, _Dct(key_ty, val_ty), scope
            )
        if isinstance(container, ast.Attribute):
            obj_ty = self._infer_expr(container.value, scope)
            if isinstance(obj_ty, _Opt) and isinstance(obj_ty.elem, _Cls):
                obj_ty = obj_ty.elem
            if isinstance(obj_ty, _Cls) and obj_ty.name in self.class_fields:
                if container.attr in self.fixed_class_fields.get(obj_ty.name, set()):
                    return False
                old = self.class_fields[obj_ty.name].get(container.attr, _UNK)
                if (
                    isinstance(old, (_Lst, _Rec))
                    or (isinstance(old, _Opt) and isinstance(old.elem, _Rec))
                    or (
                        self._defer_incomplete_dicts
                        and (old == _NONE or isinstance(old, _Unk))
                    )
                ):
                    return False
                nxt = _join(old, _Dct(key_ty, val_ty))
                if nxt != old:
                    self.class_fields[obj_ty.name][container.attr] = nxt
                    return True
        return False

    def _assign_target(self, target: ast.expr, val_ty: _Ty, scope: _FnSig | None) -> bool:
        if isinstance(target, ast.Name):
            return self._set_var(target.id, val_ty, scope)
        if isinstance(target, ast.Tuple):
            if isinstance(val_ty, _Cls) and val_ty.name == _PG_RECT and len(target.elts) == 4:
                chg = False
                for e in target.elts:
                    chg = self._assign_target(e, _INT, scope) or chg
                return chg
            if isinstance(val_ty, _Tup) and len(val_ty.elts) == len(target.elts):
                chg = False
                for e, ety in zip(target.elts, val_ty.elts, strict=True):
                    chg = self._assign_target(e, ety, scope) or chg
                return chg
            return False
        if isinstance(target, ast.Attribute):
            obj_ty = self._infer_expr(target.value, scope)
            if isinstance(obj_ty, _Cls) and obj_ty.name in self.class_fields:
                if target.attr in self.fixed_class_fields.get(obj_ty.name, set()):
                    return False
                old = self.class_fields[obj_ty.name].get(target.attr, _UNK)
                nxt = _join(old, val_ty)
                if nxt != old:
                    self.class_fields[obj_ty.name][target.attr] = nxt
                    return True
            return False
        if isinstance(target, ast.Subscript):
            if isinstance(target.slice, ast.Slice):
                if isinstance(target.value, ast.Name):
                    elem_t: _Ty = _UNK
                    if isinstance(val_ty, _Lst):
                        elem_t = val_ty.elem
                    elif isinstance(val_ty, _Prim) and val_ty.name == "bytes":
                        elem_t = _INT
                    elif isinstance(val_ty, _Tup) and val_ty.elts:
                        acc_t: _Ty = val_ty.elts[0]
                        for et in val_ty.elts[1:]:
                            acc_t = _join(acc_t, et)
                        elem_t = acc_t
                    cur_t = self._lookup_var(target.value.id, scope)
                    if elem_t != _UNK and (isinstance(cur_t, _Lst) or cur_t == _UNK):
                        return self._set_var(target.value.id, _Lst(elem_t), scope)
                return False
            slc_ty = self._infer_expr(target.slice, scope)
            return self._update_dict_container(target.value, slc_ty, val_ty, scope)
        return False

    def _narrow_opt_facts(self, test: ast.expr) -> list[tuple[ast.expr, bool]]:
        facts: list[tuple[ast.expr, bool]] = []
        if isinstance(test, ast.BoolOp) and isinstance(test.op, ast.And):
            for v in test.values:
                for expr_t, pos in self._narrow_opt_facts(v):
                    if pos:
                        facts.append((expr_t, True))
            return facts
        if isinstance(test, ast.BoolOp) and isinstance(test.op, ast.Or):
            for v in test.values:
                for expr_t, pos in self._narrow_opt_facts(v):
                    if not pos:
                        facts.append((expr_t, False))
            return facts
        if isinstance(test, ast.Name) or (
            isinstance(test, ast.Attribute) and isinstance(test.value, ast.Name)
        ):
            return [(test, True)]
        if (
            isinstance(test, ast.Compare)
            and len(test.ops) == 1
            and len(test.comparators) == 1
            and isinstance(test.comparators[0], ast.Constant)
            and test.comparators[0].value is None
            and (
                isinstance(test.left, ast.Name)
                or (isinstance(test.left, ast.Attribute) and isinstance(test.left.value, ast.Name))
            )
        ):
            if isinstance(test.ops[0], (ast.IsNot, ast.NotEq)):
                return [(test.left, True)]
            if isinstance(test.ops[0], (ast.Is, ast.Eq)):
                return [(test.left, False)]
        return facts

    def _scan_with_narrow(
        self,
        stmts: list[ast.stmt],
        facts: list[tuple[ast.expr, bool]],
        positive: bool,
        scope: _FnSig | None,
    ) -> bool:
        applicable = [expr_t for expr_t, pos in facts if pos == positive]
        if not applicable:
            return self._scan_stmts(stmts, scope)
        saved_locals: list[tuple[str, bool, _Ty | None]] = []
        saved_fields: list[tuple[str, str, _Ty]] = []
        for expr_t in applicable:
            if isinstance(expr_t, ast.Name) and scope is not None:
                cur_ty = self._lookup_var(expr_t.id, scope)
                if isinstance(cur_ty, _Opt):
                    n_ty: _Ty = cur_ty.elem
                elif cur_ty == _NONE:
                    n_ty = _UNK
                else:
                    continue
                saved_locals.append(
                    (expr_t.id, expr_t.id in scope.locals_ty, scope.locals_ty.get(expr_t.id))
                )
                scope.locals_ty[expr_t.id] = n_ty
            elif isinstance(expr_t, ast.Attribute) and isinstance(expr_t.value, ast.Name):
                obj_ty = self._lookup_var(expr_t.value.id, scope)
                if isinstance(obj_ty, _Cls) and obj_ty.name in self.class_fields:
                    f_ty = self.class_fields[obj_ty.name].get(expr_t.attr, _UNK)
                    if isinstance(f_ty, _Opt):
                        saved_fields.append((obj_ty.name, expr_t.attr, f_ty))
                        self.class_fields[obj_ty.name][expr_t.attr] = f_ty.elem
                    elif f_ty == _NONE:
                        saved_fields.append((obj_ty.name, expr_t.attr, f_ty))
                        self.class_fields[obj_ty.name][expr_t.attr] = _UNK
        try:
            return self._scan_stmts(stmts, scope)
        finally:
            for nm, had, prev in reversed(saved_locals):
                assert scope is not None
                if had and prev is not None:
                    scope.locals_ty[nm] = prev
                else:
                    scope.locals_ty.pop(nm, None)
            for cname, fname, prev_f in reversed(saved_fields):
                self.class_fields[cname][fname] = prev_f

    def _walk_calls_scoped(self, node: ast.AST, scope: _FnSig | None) -> bool:
        chg = False
        if (
            isinstance(node, ast.Compare)
            and len(node.ops) == 1
            and len(node.comparators) == 1
            and isinstance(node.ops[0], (ast.In, ast.NotIn))
        ):
            rhs_t = self._infer_expr(node.comparators[0], scope)
            if isinstance(rhs_t, _Dct):
                lhs_t = self._infer_expr(node.left, scope)
                if lhs_t in (_INT, _STR, _BOOL):
                    chg = (
                        self._update_dict_container(node.comparators[0], lhs_t, _UNK, scope)
                        or chg
                    )
        if isinstance(node, (ast.ListComp, ast.SetComp, ast.DictComp, ast.GeneratorExp)):
            saved = dict(scope.locals_ty) if scope is not None else dict(self.globals_ty)
            for gen in node.generators:
                chg = self._walk_calls_scoped(gen.iter, scope) or chg
                self._bind_for_target(gen.target, self._infer_iter(gen.iter, scope), scope)
                for if_e in gen.ifs:
                    chg = self._walk_calls_scoped(if_e, scope) or chg
            if isinstance(node, ast.DictComp):
                chg = self._walk_calls_scoped(node.key, scope) or chg
                chg = self._walk_calls_scoped(node.value, scope) or chg
            else:
                chg = self._walk_calls_scoped(node.elt, scope) or chg
            if scope is not None:
                scope.locals_ty = saved
            else:
                self.globals_ty = saved
            return chg
        if isinstance(node, ast.Call):
            chg = self._propagate_call_args(node, scope) or chg
        for ch in ast.iter_child_nodes(node):
            chg = self._walk_calls_scoped(ch, scope) or chg
        return chg

    def _scan_stmts(self, stmts: list[ast.stmt], scope: _FnSig | None) -> bool:
        chg = False
        for st in stmts:
            if isinstance(st, (ast.FunctionDef, ast.ClassDef)):
                continue
            if not isinstance(st, (ast.If, ast.While, ast.For, ast.With, ast.Try)):
                chg = self._walk_calls_scoped(st, scope) or chg
            else:
                test_node: ast.expr | None = (
                    st.test if isinstance(st, (ast.If, ast.While)) else None
                )
                if test_node is not None:
                    chg = self._walk_calls_scoped(test_node, scope) or chg
                if isinstance(st, ast.For):
                    chg = self._walk_calls_scoped(st.iter, scope) or chg
            if isinstance(st, ast.Assign) and len(st.targets) == 1:
                vty = self._infer_expr(st.value, scope)
                chg = self._assign_target(st.targets[0], vty, scope) or chg
            elif isinstance(st, ast.AnnAssign) and isinstance(st.target, ast.Name):
                aty = _parse_ann(st.annotation, self.classes)
                chg = self._set_var(st.target.id, aty, scope) or chg
            elif isinstance(st, ast.AnnAssign) and isinstance(st.target, ast.Attribute):
                aty = _parse_ann(st.annotation, self.classes)
                chg = self._assign_target(st.target, aty, scope) or chg
            elif isinstance(st, ast.Return) and scope is not None and not scope.ret_fixed:
                rty = self._infer_expr(st.value, scope) if st.value is not None else _NONE
                nxt = _join(scope.ret_ty, rty)
                if nxt != scope.ret_ty:
                    scope.ret_ty = nxt
                    chg = True
            elif isinstance(st, ast.For):
                elem_ty = self._infer_iter(st.iter, scope)
                chg = self._bind_for_target(st.target, elem_ty, scope) or chg
                chg = self._scan_stmts(st.body, scope) or chg
                chg = self._scan_stmts(st.orelse, scope) or chg
            elif isinstance(st, ast.If):
                facts = self._narrow_opt_facts(st.test)
                chg = self._scan_with_narrow(st.body, facts, True, scope) or chg
                chg = self._scan_with_narrow(st.orelse, facts, False, scope) or chg
            elif isinstance(st, ast.While):
                chg = self._scan_stmts(st.body, scope) or chg
                chg = self._scan_stmts(st.orelse, scope) or chg
            elif isinstance(st, ast.With):
                for wit in st.items:
                    if wit.optional_vars is not None and isinstance(wit.optional_vars, ast.Name):
                        wty = self._infer_expr(wit.context_expr, scope)
                        if not isinstance(wty, _Unk):
                            chg = self._set_var(wit.optional_vars.id, wty, scope) or chg
                chg = self._scan_stmts(st.body, scope) or chg
            elif isinstance(st, ast.Try):
                chg = self._scan_stmts(st.body, scope) or chg
                for h in st.handlers:
                    if h.name is not None and scope is not None:
                        exc_nm = "BaseException"
                        if isinstance(h.type, ast.Name) and h.type.id in EXC_TYPE_NAMES:
                            exc_nm = h.type.id
                        elif isinstance(h.type, ast.Tuple):
                            nms = [
                                e.id
                                for e in h.type.elts
                                if isinstance(e, ast.Name) and e.id in EXC_TYPE_NAMES
                            ]
                            if nms:
                                exc_nm = exc_lca(nms)
                        if scope.locals_ty.get(h.name) != _Exc(exc_nm):
                            scope.locals_ty[h.name] = _Exc(exc_nm)
                            chg = True
                    chg = self._scan_stmts(h.body, scope) or chg
                chg = self._scan_stmts(st.orelse, scope) or chg
                chg = self._scan_stmts(st.finalbody, scope) or chg
        return chg

    def run(self) -> None:
        tk_bound_methods: set[tuple[str, str]] = set()
        for sig in self.user_fns:
            if sig.owner_class is None:
                continue
            for nd in ast.walk(sig.node):
                if (
                    isinstance(nd, ast.Call)
                    and isinstance(nd.func, ast.Attribute)
                    and nd.func.attr == "bind"
                    and len(nd.args) >= 2
                    and isinstance(nd.args[1], ast.Attribute)
                    and isinstance(nd.args[1].value, ast.Name)
                    and nd.args[1].value.id == "self"
                ):
                    tk_bound_methods.add((sig.owner_class, nd.args[1].attr))
        # Seed defaults first so optional params with defaults start typed.
        for sig in self.user_fns:
            if sig.node.args.defaults:
                off = len(sig.param_names) - len(sig.node.args.defaults)
                for i, dnode in enumerate(sig.node.args.defaults):
                    dty = self._infer_expr(dnode, None)
                    self._update_param(sig, off + i, dty)
            if (
                sig.owner_class is not None
                and sig.node.name in ("__eq__", "__ne__", "__lt__", "__le__", "__gt__", "__ge__")
                and len(sig.param_names) == 2
                and not sig.param_fixed[1]
                and isinstance(sig.param_tys[1], _Unk)
            ):
                other_nm = sig.param_names[1]
                for nd in ast.walk(sig.node):
                    if (
                        isinstance(nd, ast.Call)
                        and isinstance(nd.func, ast.Name)
                        and nd.func.id == "isinstance"
                        and len(nd.args) == 2
                        and isinstance(nd.args[0], ast.Name)
                        and nd.args[0].id == other_nm
                        and isinstance(nd.args[1], ast.Name)
                        and nd.args[1].id == sig.owner_class
                    ):
                        sig.param_tys[1] = _Cls(sig.owner_class)
                        break
            ev_cls_nm = (
                "mod_tkinter__Event"
                if "mod_tkinter__Event" in self.classes
                else ("mod__tk_event__Event" if "mod__tk_event__Event" in self.classes else None)
            )
            is_tk_handler = sig.node.name.startswith("_on_") or (
                sig.owner_class is not None
                and (sig.owner_class, sig.node.name) in tk_bound_methods
            )
            if ev_cls_nm is not None and is_tk_handler:
                def_off = len(sig.param_names) - len(sig.node.args.defaults)
                for p_idx, p_nm in enumerate(sig.param_names):
                    if p_nm != "event" or sig.param_fixed[p_idx]:
                        continue
                    has_none_def = False
                    if p_idx >= def_off:
                        dn = sig.node.args.defaults[p_idx - def_off]
                        has_none_def = isinstance(dn, ast.Constant) and dn.value is None
                    if isinstance(sig.param_tys[p_idx], _Unk) or (
                        has_none_def and sig.param_tys[p_idx] is _NONE
                    ):
                        ev_ty: _Ty = _Cls(ev_cls_nm)
                        sig.param_tys[p_idx] = _Opt(ev_ty) if has_none_def else ev_ty
            if "mod_bs4__PageElement" in self.classes:
                for p_idx, p_nm in enumerate(sig.param_names):
                    if sig.param_fixed[p_idx] or not isinstance(sig.param_tys[p_idx], _Unk):
                        continue
                    for nd in ast.walk(sig.node):
                        if (
                            isinstance(nd, ast.Call)
                            and isinstance(nd.func, ast.Name)
                            and nd.func.id == "isinstance"
                            and len(nd.args) == 2
                            and isinstance(nd.args[0], ast.Name)
                            and nd.args[0].id == p_nm
                            and isinstance(nd.args[1], ast.Name)
                            and nd.args[1].id in ("mod_bs4__NavigableString", "mod_bs4__Tag")
                        ):
                            sig.param_tys[p_idx] = _Cls("mod_bs4__PageElement")
                            break

        # Propagate concrete parameter types from direct nested helpers back to unannotated outer
        # parameters (e.g. `extract_inline_segments(node)` calling `_walk(node)`).
        for sig in self.user_fns:
            if not sig.nested:
                continue
            for nd in ast.walk(sig.node):
                if (
                    isinstance(nd, ast.Call)
                    and isinstance(nd.func, ast.Name)
                    and nd.func.id in sig.nested
                ):
                    nsig = sig.nested[nd.func.id]
                    for a_idx, arg_e in enumerate(nd.args):
                        if a_idx >= len(nsig.param_names) or not isinstance(arg_e, ast.Name):
                            continue
                        nty = nsig.param_tys[a_idx]
                        if isinstance(nty, _Unk):
                            continue
                        for p_idx, p_nm in enumerate(sig.param_names):
                            if (
                                p_nm == arg_e.id
                                and not sig.param_fixed[p_idx]
                                and isinstance(sig.param_tys[p_idx], _Unk)
                            ):
                                sig.param_tys[p_idx] = nty

        entry_stmts = [
            st
            for st in self.tree.body
            if not isinstance(st, (ast.FunctionDef, ast.ClassDef, ast.Import, ast.ImportFrom))
        ]
        for _it in range(16):
            self._defer_incomplete_dicts = _it < 8
            chg = self._scan_stmts(entry_stmts, None)
            for sig in self.user_fns:
                chg = self._scan_stmts(sig.node.body, sig) or chg
            if not chg and not self._defer_incomplete_dicts:
                break

        # Functions with no concrete return inferred default to None.
        # Unannotated functions returning a value on only some paths widen to Optional[T].
        def _always_returns_value(stmts: list[ast.stmt]) -> bool:
            for st in stmts:
                if isinstance(st, ast.Return):
                    return st.value is not None
                if isinstance(st, ast.Raise):
                    return True
                if isinstance(st, ast.If):
                    if st.orelse and _always_returns_value(st.body) and _always_returns_value(
                        st.orelse
                    ):
                        return True
                elif isinstance(st, ast.With):
                    if _always_returns_value(st.body):
                        return True
                elif isinstance(st, ast.Try):
                    body_ok = _always_returns_value(st.body) or _always_returns_value(st.orelse)
                    handlers_ok = all(_always_returns_value(h.body) for h in st.handlers)
                    if (body_ok and handlers_ok) or _always_returns_value(st.finalbody):
                        return True
            return False

        for sig in self.user_fns:
            if not sig.ret_fixed:
                if isinstance(sig.ret_ty, _Unk):
                    sig.ret_ty = _NONE
                elif (
                    sig.ret_ty is not _NONE
                    and not isinstance(sig.ret_ty, _Opt)
                    and not _always_returns_value(sig.node.body)
                ):
                    sig.ret_ty = _Opt(sig.ret_ty)

        self._specialize_int_clamp_helpers()
        self._specialize_duck_methods()
        self._materialize(entry_stmts)

    def _specialize_duck_methods(self) -> None:
        """Clone `self.<m>(ent, ...)` as `<m>__<Cls>` for distinct duck-typed classes."""
        cls_map = {c.name: c for c in self.user_classes}
        to_spec: list[tuple[_FnSig, int, str, list[str]]] = []
        for sig in self.user_fns:
            if sig.owner_class is None or sig.owner_class not in cls_map:
                continue
            if sig.node.name.startswith("__"):
                continue
            for p_idx in range(1, len(sig.param_names)):
                if sig.param_fixed[p_idx]:
                    continue
                seen = self._param_seen_classes.get((id(sig), p_idx), set())
                if len(seen) < 2:
                    continue
                cur_ty = sig.param_tys[p_idx]
                base_cls = (
                    cur_ty.elem.name
                    if isinstance(cur_ty, _Opt) and isinstance(cur_ty.elem, _Cls)
                    else (cur_ty.name if isinstance(cur_ty, _Cls) else None)
                )
                if base_cls is None or base_cls not in seen:
                    continue
                # Skip classes sharing an inheritance base class (they already unify via upcast).
                if any(
                    _lca_class(base_cls, other) is not None for other in seen if other != base_cls
                ):
                    continue
                others = sorted(o for o in seen if o != base_cls)
                to_spec.append((sig, p_idx, base_cls, others))
                break
        if not to_spec:
            return
        for sig, p_idx, _base_cls, others in to_spec:
            assert sig.owner_class is not None
            owner_cls = cls_map[sig.owner_class]
            call_pos = p_idx - 1
            for other_cls in others:
                clone = copy.deepcopy(sig.node)
                clone.name = f"{sig.node.name}__{other_cls}"
                for idx_a, arg_a in enumerate(clone.args.args):
                    if idx_a == 0:
                        continue
                    if idx_a == p_idx:
                        arg_a.annotation = ast.Name(other_cls, ast.Load())
                    elif arg_a.annotation is None and _is_concrete(sig.param_tys[idx_a]):
                        arg_a.annotation = _to_ast(sig.param_tys[idx_a])
                if clone.returns is None and _is_concrete(sig.ret_ty):
                    clone.returns = _to_ast(sig.ret_ty)
                ast.fix_missing_locations(clone)
                owner_cls.body.append(clone)
            # Rewrite calls inside `owner_cls` passing one of `others` at `call_pos`.
            for m_sig in self.user_fns:
                if m_sig.owner_class != sig.owner_class:
                    continue
                for nd in ast.walk(m_sig.node):
                    if (
                        isinstance(nd, ast.Call)
                        and isinstance(nd.func, ast.Attribute)
                        and isinstance(nd.func.value, ast.Name)
                        and nd.func.value.id == "self"
                        and nd.func.attr == sig.node.name
                        and call_pos < len(nd.args)
                    ):
                        aty_c = self._infer_expr(nd.args[call_pos], m_sig)
                        cname_c = (
                            aty_c.elem.name
                            if isinstance(aty_c, _Opt) and isinstance(aty_c.elem, _Cls)
                            else (aty_c.name if isinstance(aty_c, _Cls) else None)
                        )
                        if cname_c in others:
                            nd.func.attr = f"{sig.node.name}__{cname_c}"

    def _specialize_int_clamp_helpers(self) -> None:
        """Emit `<name>__int(int, int, int) -> int` for pure 3-arg min/max clamp helpers."""
        clamp_sigs = {
            nm: sig for nm, sig in self._clamp_helpers.items() if sig.ret_ty == _FLOAT
        }
        if not clamp_sigs:
            return
        created_fns: list[ast.FunctionDef] = []
        used_int: set[str] = set()

        def _rewrite_in_scope(stmts: list[ast.stmt], scope: _FnSig | None) -> None:
            class _ClampRw(ast.NodeTransformer):
                def __init__(self, inf: _CompatInferencer, sc: _FnSig | None) -> None:
                    self._inf = inf
                    self._sc = sc

                def visit_FunctionDef(self, node: ast.FunctionDef) -> ast.AST:
                    return node

                def visit_ClassDef(self, node: ast.ClassDef) -> ast.AST:
                    return node

                def visit_Call(self, node: ast.Call) -> ast.AST:
                    node = self.generic_visit(node)  # type: ignore[assignment]
                    if (
                        isinstance(node.func, ast.Name)
                        and node.func.id in clamp_sigs
                        and len(node.args) == 3
                        and not node.keywords
                        and all(
                            self._inf._infer_expr(a, self._sc) == _INT for a in node.args
                        )
                    ):
                        used_int.add(node.func.id)
                        node.func = ast.copy_location(
                            ast.Name(id=f"{node.func.id}__int", ctx=ast.Load()),
                            node.func,
                        )
                    return node

            rw = _ClampRw(self, scope)
            for i, s in enumerate(stmts):
                res = rw.visit(s)
                if isinstance(res, ast.stmt):
                    stmts[i] = res

        entry_stmts = [
            st
            for st in self.tree.body
            if not isinstance(st, (ast.FunctionDef, ast.ClassDef, ast.Import, ast.ImportFrom))
        ]
        _rewrite_in_scope(entry_stmts, None)
        for sig in self.user_fns:
            _rewrite_in_scope(sig.node.body, sig)
        for fn_nm in used_int:
            orig = clamp_sigs[fn_nm].node
            int_fn = copy.deepcopy(orig)
            int_fn.name = f"{fn_nm}__int"
            for a in int_fn.args.args:
                a.annotation = ast.Name(id="int", ctx=ast.Load())
            int_fn.returns = ast.Name(id="int", ctx=ast.Load())
            ast.fix_missing_locations(int_fn)
            created_fns.append(int_fn)
        if created_fns:
            idx = 0
            while idx < len(self.tree.body):
                cur = self.tree.body[idx]
                if isinstance(cur, (ast.Import, ast.ImportFrom)) or (
                    isinstance(cur, ast.Expr) and isinstance(cur.value, ast.Constant)
                ):
                    idx += 1
                else:
                    break
            self.tree.body[idx:idx] = created_fns

    def _materialize_empty_containers(
        self, stmts: list[ast.stmt], scope: _FnSig | None
    ) -> None:
        for i, st in enumerate(stmts):
            if isinstance(st, ast.FunctionDef):
                continue
            if isinstance(st, ast.Assign) and len(st.targets) == 1 and isinstance(
                st.targets[0], ast.Name
            ):
                nm = st.targets[0].id
                is_empty_list = (
                    (isinstance(st.value, ast.List) and not st.value.elts)
                    or (
                        isinstance(st.value, ast.Call)
                        and isinstance(st.value.func, ast.Name)
                        and st.value.func.id in ("deque", "mod_collections__deque")
                        and not st.value.args
                    )
                )
                is_empty_set = (
                    isinstance(st.value, ast.Call)
                    and isinstance(st.value.func, ast.Name)
                    and st.value.func.id == "set"
                    and not st.value.args
                )
                is_empty_dict = isinstance(st.value, ast.Dict) and not st.value.keys
                is_dict_with_empty_list = isinstance(st.value, ast.Dict) and any(
                    isinstance(v, ast.List) and not v.elts for v in st.value.values
                )
                if is_empty_list or is_empty_set or is_empty_dict or is_dict_with_empty_list:
                    ty = self._lookup_var(nm, scope)
                    if _is_concrete(ty) and isinstance(ty, (_Lst, _Set, _Dct)):
                        ann = ast.AnnAssign(
                            target=st.targets[0],
                            annotation=_to_ast(ty),
                            value=st.value,
                            simple=1,
                        )
                        ast.copy_location(ann, st)
                        stmts[i] = ann
                elif (
                    isinstance(st.value, ast.List)
                    and st.value.elts
                    and self._lookup_var(nm, scope) == _Lst(_ANY)
                ):
                    ann_la = ast.AnnAssign(
                        target=st.targets[0],
                        annotation=_to_ast(_Lst(_ANY)),
                        value=st.value,
                        simple=1,
                    )
                    ast.copy_location(ann_la, st)
                    stmts[i] = ann_la
                elif (
                    isinstance(st.value, ast.Constant)
                    and st.value.value is None
                    and scope is not None
                    and nm in scope.locals_ty
                    and nm not in scope.param_names
                    and isinstance(loc_ty := scope.locals_ty[nm], _Opt)
                    and isinstance(loc_ty.elem, (_Tup, _Cls))
                    and _is_concrete(loc_ty)
                ):
                    ann_n = ast.AnnAssign(
                        target=st.targets[0],
                        annotation=_to_ast(loc_ty),
                        value=st.value,
                        simple=1,
                    )
                    ast.copy_location(ann_n, st)
                    stmts[i] = ann_n
                elif (
                    isinstance(st.value, ast.Tuple)
                    and scope is not None
                    and nm in scope.locals_ty
                    and nm not in scope.param_names
                ):
                    final_ty = scope.locals_ty[nm]
                    rhs_ty = self._infer_expr(st.value, scope)
                    if (
                        _is_concrete(final_ty)
                        and isinstance(final_ty, _Tup)
                        and isinstance(rhs_ty, _Tup)
                        and len(final_ty.elts) == len(rhs_ty.elts)
                        and final_ty != rhs_ty
                        and all(
                            f == r or (f == _FLOAT and r in (_INT, _BOOL))
                            for f, r in zip(final_ty.elts, rhs_ty.elts, strict=True)
                        )
                    ):
                        ann_t = ast.AnnAssign(
                            target=st.targets[0],
                            annotation=_to_ast(final_ty),
                            value=st.value,
                            simple=1,
                        )
                        ast.copy_location(ann_t, st)
                        stmts[i] = ann_t
            elif isinstance(st, (ast.If, ast.While, ast.For)):
                self._materialize_empty_containers(st.body, scope)
                self._materialize_empty_containers(st.orelse, scope)
            elif isinstance(st, ast.With):
                self._materialize_empty_containers(st.body, scope)
            elif isinstance(st, ast.Try):
                self._materialize_empty_containers(st.body, scope)
                for h in st.handlers:
                    self._materialize_empty_containers(h.body, scope)
                self._materialize_empty_containers(st.orelse, scope)
                self._materialize_empty_containers(st.finalbody, scope)

    def _expand_starred_tuple_calls(
        self, stmts: list[ast.stmt], scope: _FnSig
    ) -> None:
        class _StarRw(ast.NodeTransformer):
            def __init__(self, inf: _CompatInferencer, sc: _FnSig) -> None:
                self._inf = inf
                self._sc = sc
                self._env: dict[str, _Ty] = dict(sc.locals_ty)

            def _bind(self, tgt: ast.expr, ty: _Ty) -> None:
                if isinstance(tgt, ast.Name):
                    self._env[tgt.id] = ty
                elif isinstance(tgt, ast.Tuple) and isinstance(ty, _Tup):
                    for e, et in zip(tgt.elts, ty.elts, strict=False):
                        self._bind(e, et)

            def _lookup_t(self, expr: ast.expr) -> _Ty:
                if isinstance(expr, ast.Name) and expr.id in self._env:
                    return self._env[expr.id]
                return self._inf._infer_expr(expr, self._sc)

            def visit_ListComp(self, node: ast.ListComp) -> ast.AST:
                saved = dict(self._env)
                for gen in node.generators:
                    it_ty = self._inf._infer_iter(gen.iter, self._sc)
                    self._bind(gen.target, it_ty)
                res = self.generic_visit(node)
                self._env = saved
                return res

            def visit_For(self, node: ast.For) -> ast.AST:
                saved = dict(self._env)
                it_ty = self._inf._infer_iter(node.iter, self._sc)
                self._bind(node.target, it_ty)
                res = self.generic_visit(node)
                self._env = saved
                return res

            def visit_Call(self, node: ast.Call) -> ast.AST:
                node = self.generic_visit(node)  # type: ignore[assignment]
                if not any(isinstance(a, ast.Starred) for a in node.args):
                    return node
                new_args: list[ast.expr] = []
                changed = False
                for a in node.args:
                    if isinstance(a, ast.Starred):
                        sty = self._lookup_t(a.value)
                        if isinstance(sty, _Tup) and sty.elts:
                            for ti in range(len(sty.elts)):
                                sub = ast.Subscript(
                                    value=copy.deepcopy(a.value),
                                    slice=ast.Constant(ti),
                                    ctx=ast.Load(),
                                )
                                ast.copy_location(sub, a)
                                new_args.append(sub)
                            changed = True
                            continue
                    new_args.append(a)
                if changed:
                    node.args = new_args
                return node

        rw = _StarRw(self, scope)
        for st in stmts:
            rw.visit(st)

    def _materialize(self, entry_stmts: list[ast.stmt]) -> None:
        # 1. Function, method, and nested function signatures.
        for sig in self.user_fns:
            fn = sig.node
            for idx, arg in enumerate(fn.args.args):
                if sig.owner_class is not None and idx == 0 and (
                    arg.arg == "self" or (arg.arg == "cls" and _is_classmethod(fn))
                ):
                    continue
                if arg.annotation is None:
                    if _is_concrete(sig.param_tys[idx]):
                        arg.annotation = _to_ast(sig.param_tys[idx])
                    else:
                        widened_p = _widen_rec_to_any_dict(sig.param_tys[idx])
                        if _is_concrete(widened_p):
                            arg.annotation = _to_ast(widened_p)
            if fn.returns is None:
                if _is_concrete(sig.ret_ty):
                    fn.returns = _to_ast(sig.ret_ty)
                else:
                    widened_ret = _widen_rec_to_any_dict(sig.ret_ty)
                    if _is_concrete(widened_ret):
                        fn.returns = _to_ast(widened_ret)
            self._materialize_empty_containers(fn.body, sig)
            self._expand_starred_tuple_calls(fn.body, sig)

        # 2. User class field annotations (placed at top of class body).
        for cls in self.user_classes:
            existing_fields = {
                st.target.id
                for st in cls.body
                if isinstance(st, ast.AnnAssign) and isinstance(st.target, ast.Name)
            }
            for st in cls.body:
                if isinstance(st, ast.FunctionDef) and st.name == "__init__":
                    for b in st.body:
                        if (
                            isinstance(b, ast.AnnAssign)
                            and isinstance(b.target, ast.Attribute)
                            and isinstance(b.target.value, ast.Name)
                            and b.target.value.id == "self"
                        ):
                            existing_fields.add(b.target.attr)
            anc_queue: list[str] = list(self.class_bases.get(cls.name, ()))
            anc_seen: set[str] = {cls.name}
            while anc_queue:
                anc = anc_queue.pop()
                if anc in anc_seen:
                    continue
                anc_seen.add(anc)
                for bfname, bfty in self.class_fields.get(anc, {}).items():
                    if _is_concrete(bfty) and bfty != _NONE:
                        cfty = self.class_fields[cls.name].get(bfname, _UNK)
                        if (
                            cfty in (_UNK, bfty)
                            or (isinstance(cfty, _Opt) and cfty.elem == bfty)
                            or (isinstance(bfty, _Opt) and bfty.elem == cfty)
                        ):
                            existing_fields.add(bfname)
                anc_queue.extend(self.class_bases.get(anc, ()))
            new_decls: list[ast.stmt] = []
            for fname, fty in self.class_fields[cls.name].items():
                if fname not in existing_fields and fty != _NONE:
                    eff_fty = fty if _is_concrete(fty) else _widen_rec_to_any_dict(fty)
                    if _is_concrete(eff_fty) and eff_fty != _NONE:
                        decl = ast.AnnAssign(
                            target=ast.Name(id=fname, ctx=ast.Store()),
                            annotation=_to_ast(eff_fty),
                            value=None,
                            simple=1,
                        )
                        ast.copy_location(decl, cls)
                        new_decls.append(decl)
            if new_decls:
                cls.body = [*new_decls, *cls.body]

        # 3. Module-level empty dict/list annotations (e.g. `font_cache: dict[...] = {}`).
        for i, st in enumerate(self.tree.body):
            if (
                isinstance(st, ast.Assign)
                and len(st.targets) == 1
                and isinstance(st.targets[0], ast.Name)
                and (
                    (isinstance(st.value, ast.Dict) and not st.value.keys)
                    or (isinstance(st.value, ast.List) and not st.value.elts)
                )
            ):
                nm = st.targets[0].id
                ty = self.globals_ty.get(nm, _UNK)
                if _is_concrete(ty) and isinstance(ty, (_Dct, _Lst)):
                    ann = ast.AnnAssign(
                        target=st.targets[0],
                        annotation=_to_ast(ty),
                        value=st.value,
                        simple=1,
                    )
                    ast.copy_location(ann, st)
                    self.tree.body[i] = ann
        self._materialize_local_opt_dict_records()
        _ = entry_stmts

    def _materialize_local_opt_dict_records(self) -> None:
        from pyfasmc.frontend.compat_records import (
            _ensure_dataclass_import,
            _is_const_str_dict,
            _make_record_call,
            _make_record_cls,
        )

        created: list[ast.ClassDef] = []
        rec_counter = 0

        for sig in self.user_fns:
            fn = sig.node
            assigns: dict[str, list[ast.Assign]] = {}
            sub_assigned: set[str] = set()
            dict_types: dict[int, list[_Ty]] = {}

            def _collect(
                stmts: list[ast.stmt],
                cur_sig: _FnSig,
                cur_assigns: dict[str, list[ast.Assign]],
                cur_sub_assigned: set[str],
                cur_dict_types: dict[int, list[_Ty]],
            ) -> None:
                for st in stmts:
                    if isinstance(st, (ast.FunctionDef, ast.ClassDef)):
                        continue
                    if isinstance(st, ast.Assign) and len(st.targets) == 1:
                        tgt = st.targets[0]
                        if isinstance(tgt, ast.Name):
                            cur_assigns.setdefault(tgt.id, []).append(st)
                            if isinstance(st.value, ast.Dict):
                                cur_dict_types[id(st)] = [
                                    self._infer_expr(v, cur_sig) for v in st.value.values
                                ]
                        elif (
                            isinstance(tgt, ast.Subscript)
                            and isinstance(tgt.value, ast.Name)
                        ):
                            cur_sub_assigned.add(tgt.value.id)
                    elif isinstance(st, (ast.If, ast.While)):
                        facts = self._narrow_opt_facts(st.test)
                        saved_loc: list[tuple[str, bool, _Ty | None]] = []
                        for ex, pos in facts:
                            if pos and isinstance(ex, ast.Name):
                                ct = self._lookup_var(ex.id, cur_sig)
                                if isinstance(ct, _Opt):
                                    saved_loc.append(
                                        (
                                            ex.id,
                                            ex.id in cur_sig.locals_ty,
                                            cur_sig.locals_ty.get(ex.id),
                                        )
                                    )
                                    cur_sig.locals_ty[ex.id] = ct.elem
                        try:
                            _collect(
                                st.body, cur_sig, cur_assigns, cur_sub_assigned, cur_dict_types
                            )
                        finally:
                            for lnm, had, prev in reversed(saved_loc):
                                if had and prev is not None:
                                    cur_sig.locals_ty[lnm] = prev
                                else:
                                    cur_sig.locals_ty.pop(lnm, None)
                        _collect(st.orelse, cur_sig, cur_assigns, cur_sub_assigned, cur_dict_types)
                    elif isinstance(st, (ast.For, ast.With)):
                        _collect(st.body, cur_sig, cur_assigns, cur_sub_assigned, cur_dict_types)
                        if isinstance(st, ast.For):
                            _collect(
                                st.orelse, cur_sig, cur_assigns, cur_sub_assigned, cur_dict_types
                            )
                    elif isinstance(st, ast.Try):
                        _collect(st.body, cur_sig, cur_assigns, cur_sub_assigned, cur_dict_types)
                        for h in st.handlers:
                            _collect(h.body, cur_sig, cur_assigns, cur_sub_assigned, cur_dict_types)
                        _collect(st.orelse, cur_sig, cur_assigns, cur_sub_assigned, cur_dict_types)
                        _collect(
                            st.finalbody, cur_sig, cur_assigns, cur_sub_assigned, cur_dict_types
                        )

            _collect(fn.body, sig, assigns, sub_assigned, dict_types)

            rewrites: dict[str, tuple[str, list[str]]] = {}
            for nm, st_list in assigns.items():
                if nm in sig.param_names or nm in sub_assigned:
                    continue
                has_none = any(
                    isinstance(a.value, ast.Constant) and a.value.value is None for a in st_list
                )
                dict_sts = [a for a in st_list if isinstance(a.value, ast.Dict)]
                if not has_none or not dict_sts or len(dict_sts) + sum(
                    1
                    for a in st_list
                    if isinstance(a.value, ast.Constant) and a.value.value is None
                ) != len(st_list):
                    continue
                parsed_list = [_is_const_str_dict(a.value) for a in dict_sts]
                if not all(p is not None for p in parsed_list):
                    continue
                first_p = parsed_list[0]
                assert first_p is not None
                keys0 = first_p[0]
                if (
                    len(keys0) < 2
                    or not all(k.isidentifier() for k in keys0)
                    or not all(p is not None and p[0] == keys0 for p in parsed_list[1:])
                ):
                    continue
                joined_tys: list[_Ty] = [_UNK] * len(keys0)
                for a_st in dict_sts:
                    v_tys = dict_types.get(id(a_st), [])
                    if len(v_tys) != len(keys0):
                        joined_tys = [_UNK] * len(keys0)
                        break
                    joined_tys = [
                        _join(cur_t, new_t)
                        for cur_t, new_t in zip(joined_tys, v_tys, strict=True)
                    ]
                if any(not _is_concrete(t) or t == _NONE for t in joined_tys):
                    continue
                if len(set(joined_tys)) < 2:
                    continue
                rname = f"_CompatRec_L{rec_counter}_{nm}"
                rec_counter += 1
                fields_ast = [(k, _to_ast(t)) for k, t in zip(keys0, joined_tys, strict=True)]
                created.append(_make_record_cls(rname, fields_ast))
                rewrites[nm] = (rname, keys0)

            if not rewrites:
                continue

            annotated_none: set[str] = set()
            key_sets = {nm: set(ks) for nm, (_rn, ks) in rewrites.items()}

            class _SubRw(ast.NodeTransformer):
                def __init__(
                    self, rw: dict[str, tuple[str, list[str]]], ks: dict[str, set[str]]
                ) -> None:
                    self._rw = rw
                    self._ks = ks

                def visit_FunctionDef(self, node: ast.FunctionDef) -> ast.AST:
                    return node

                def visit_ClassDef(self, node: ast.ClassDef) -> ast.AST:
                    return node

                def visit_Subscript(self, node: ast.Subscript) -> ast.AST:
                    node = self.generic_visit(node)  # type: ignore[assignment]
                    if (
                        isinstance(node.value, ast.Name)
                        and node.value.id in self._ks
                        and isinstance(node.slice, ast.Constant)
                        and isinstance(node.slice.value, str)
                        and node.slice.value in self._ks[node.value.id]
                    ):
                        rep = ast.Attribute(value=node.value, attr=node.slice.value, ctx=node.ctx)
                        return ast.copy_location(rep, node)
                    return node

            sub_rw = _SubRw(rewrites, key_sets)

            def _apply(
                stmts: list[ast.stmt],
                rw_map: dict[str, tuple[str, list[str]]],
                ann_done: set[str],
                srw: _SubRw,
            ) -> list[ast.stmt]:
                out_s: list[ast.stmt] = []
                for st in stmts:
                    if isinstance(st, (ast.FunctionDef, ast.ClassDef)):
                        out_s.append(st)
                        continue
                    if (
                        isinstance(st, ast.Assign)
                        and len(st.targets) == 1
                        and isinstance(st.targets[0], ast.Name)
                        and st.targets[0].id in rw_map
                    ):
                        nm = st.targets[0].id
                        rname, _keys0 = rw_map[nm]
                        if (
                            isinstance(st.value, ast.Constant)
                            and st.value.value is None
                            and nm not in ann_done
                        ):
                            ann_done.add(nm)
                            ann_nd = ast.AnnAssign(
                                target=st.targets[0],
                                annotation=ast.BinOp(
                                    left=ast.Name(id=rname, ctx=ast.Load()),
                                    op=ast.BitOr(),
                                    right=ast.Constant(value=None),
                                ),
                                value=st.value,
                                simple=1,
                            )
                            ast.copy_location(ann_nd, st)
                            out_s.append(ann_nd)
                            continue
                        if isinstance(st.value, ast.Dict):
                            parsed = _is_const_str_dict(st.value)
                            assert parsed is not None
                            _, dvals = parsed
                            new_vals = [srw.visit(v) for v in dvals]
                            st.value = _make_record_call(rname, new_vals)
                            out_s.append(st)
                            continue
                    if isinstance(st, (ast.If, ast.While)):
                        st.test = srw.visit(st.test)
                        st.body = _apply(st.body, rw_map, ann_done, srw)
                        st.orelse = _apply(st.orelse, rw_map, ann_done, srw)
                    elif isinstance(st, ast.For):
                        st.iter = srw.visit(st.iter)
                        st.body = _apply(st.body, rw_map, ann_done, srw)
                        st.orelse = _apply(st.orelse, rw_map, ann_done, srw)
                    elif isinstance(st, ast.With):
                        for item in st.items:
                            item.context_expr = srw.visit(item.context_expr)
                        st.body = _apply(st.body, rw_map, ann_done, srw)
                    elif isinstance(st, ast.Try):
                        st.body = _apply(st.body, rw_map, ann_done, srw)
                        for h in st.handlers:
                            h.body = _apply(h.body, rw_map, ann_done, srw)
                        st.orelse = _apply(st.orelse, rw_map, ann_done, srw)
                        st.finalbody = _apply(st.finalbody, rw_map, ann_done, srw)
                    else:
                        srw.visit(st)
                    out_s.append(st)
                return out_s

            fn.body = _apply(fn.body, rewrites, annotated_none, sub_rw)

        # Also materialize class `self.<attr> = None` fields assigned heterogeneous const-str dicts
        # after whole-module inference has resolved all attribute types (e.g. `self.player.magic`).
        for cls in self.user_classes:
            f_map = self.class_fields.get(cls.name, {})
            for fname, fty in list(f_map.items()):
                if not (isinstance(fty, _Opt) and isinstance(fty.elem, _Rec)):
                    continue
                rec_fields = fty.elem.fields
                if not all(_is_concrete(t) and t != _NONE for _, t in rec_fields):
                    continue
                keys0 = [k for k, _ in rec_fields]
                key_set = set(keys0)
                if not all(k.isidentifier() for k in keys0):
                    continue
                # Verify all assignments to `self.<fname>` are None, matching const-str dicts,
                # or `dict(local_var)` where `local_var` is assigned a matching const-str dict.
                dict_assigns: list[ast.Assign] = []
                dict_copy_assigns: list[tuple[ast.Assign, str]] = []
                local_dict_vars: dict[str, ast.Assign] = {}
                safe_f = True
                for m in cls.body:
                    if not isinstance(m, ast.FunctionDef):
                        continue
                    loc_d: dict[str, ast.Assign] = {}
                    for nd in ast.walk(m):
                        if (
                            isinstance(nd, ast.Assign)
                            and len(nd.targets) == 1
                            and isinstance(nd.targets[0], ast.Name)
                            and isinstance(nd.value, ast.Dict)
                        ):
                            p_loc = _is_const_str_dict(nd.value)
                            if p_loc is not None and p_loc[0] == keys0:
                                loc_d[nd.targets[0].id] = nd
                    for nd in ast.walk(m):
                        if (
                            isinstance(nd, ast.Assign)
                            and len(nd.targets) == 1
                            and isinstance(nd.targets[0], ast.Attribute)
                            and isinstance(nd.targets[0].value, ast.Name)
                            and nd.targets[0].value.id == "self"
                            and nd.targets[0].attr == fname
                        ):
                            if isinstance(nd.value, ast.Constant) and nd.value.value is None:
                                continue
                            parsed_d = _is_const_str_dict(nd.value)
                            if parsed_d is not None and parsed_d[0] == keys0:
                                dict_assigns.append(nd)
                                continue
                            if (
                                isinstance(nd.value, ast.Call)
                                and isinstance(nd.value.func, ast.Name)
                                and nd.value.func.id == "dict"
                                and len(nd.value.args) == 1
                                and not nd.value.keywords
                                and isinstance(nd.value.args[0], ast.Name)
                                and nd.value.args[0].id in loc_d
                            ):
                                src_nm = nd.value.args[0].id
                                dict_copy_assigns.append((nd, src_nm))
                                local_dict_vars[src_nm] = loc_d[src_nm]
                                continue
                            safe_f = False
                            break
                    if not safe_f:
                        break
                if not safe_f or not dict_assigns:
                    continue
                rname = f"_CompatRec_F_{cls.name}_{fname}"
                fields_ast = [(k, _to_ast(t)) for k, t in rec_fields]
                created.append(_make_record_cls(rname, fields_ast))
                cls.body = [
                    st
                    for st in cls.body
                    if not (
                        isinstance(st, ast.AnnAssign)
                        and isinstance(st.target, ast.Name)
                        and st.target.id == fname
                        and st.value is None
                    )
                ]
                cls.body.insert(
                    0,
                    ast.AnnAssign(
                        target=ast.Name(fname, ast.Store()),
                        annotation=ast.BinOp(
                            left=ast.Name(rname, ast.Load()),
                            op=ast.BitOr(),
                            right=ast.Constant(None),
                        ),
                        value=None,
                        simple=1,
                    ),
                )
                ast.fix_missing_locations(cls.body[0])
                for da in dict_assigns:
                    parsed_d = _is_const_str_dict(da.value)
                    assert parsed_d is not None
                    da.value = _make_record_call(rname, parsed_d[1])
                for la in local_dict_vars.values():
                    parsed_l = _is_const_str_dict(la.value)
                    assert parsed_l is not None
                    la.value = _make_record_call(rname, parsed_l[1])
                for dc, src_nm in dict_copy_assigns:
                    dc.value = _make_record_call(
                        rname,
                        [
                            ast.Attribute(ast.Name(src_nm, ast.Load()), k, ast.Load())
                            for k in keys0
                        ],
                    )
                for m in cls.body:
                    if not isinstance(m, ast.FunctionDef):
                        continue
                    alias_vars: set[str] = set(local_dict_vars.keys())
                    for nd in ast.walk(m):
                        if (
                            isinstance(nd, ast.Assign)
                            and len(nd.targets) == 1
                            and isinstance(nd.targets[0], ast.Name)
                        ):
                            if (
                                isinstance(nd.value, ast.Attribute)
                                and isinstance(nd.value.value, ast.Name)
                                and nd.value.value.id == "self"
                                and nd.value.attr == fname
                            ):
                                alias_vars.add(nd.targets[0].id)
                            elif (
                                isinstance(nd.value, ast.Call)
                                and isinstance(nd.value.func, ast.Name)
                                and nd.value.func.id == "dict"
                                and len(nd.value.args) == 1
                                and not nd.value.keywords
                                and isinstance(nd.value.args[0], ast.Attribute)
                                and isinstance(nd.value.args[0].value, ast.Name)
                                and nd.value.args[0].value.id == "self"
                                and nd.value.args[0].attr == fname
                            ):
                                src_attr = nd.value.args[0]
                                nd.value = _make_record_call(
                                    rname,
                                    [
                                        ast.Attribute(
                                            ast.Attribute(
                                                ast.Name("self", ast.Load()),
                                                fname,
                                                ast.Load(),
                                            ),
                                            k,
                                            ast.Load(),
                                        )
                                        for k in keys0
                                    ],
                                )
                                ast.copy_location(nd.value, src_attr)
                                alias_vars.add(nd.targets[0].id)

                    class _SelfDictSub(ast.NodeTransformer):
                        def __init__(self, fn_nm: str, avs: set[str], ks: set[str]) -> None:
                            self._fn = fn_nm
                            self._avs = avs
                            self._ks = ks

                        def visit_Subscript(self, node: ast.Subscript) -> ast.AST:
                            node = self.generic_visit(node)  # type: ignore[assignment]
                            if not (
                                isinstance(node.slice, ast.Constant)
                                and isinstance(node.slice.value, str)
                                and node.slice.value in self._ks
                            ):
                                return node
                            if (
                                isinstance(node.value, ast.Attribute)
                                and isinstance(node.value.value, ast.Name)
                                and node.value.value.id == "self"
                                and node.value.attr == self._fn
                            ) or (isinstance(node.value, ast.Name) and node.value.id in self._avs):
                                rep = ast.Attribute(
                                    value=node.value, attr=node.slice.value, ctx=node.ctx
                                )
                                return ast.copy_location(rep, node)
                            return node

                    _SelfDictSub(fname, alias_vars, key_set).visit(m)

        # Also materialize class `self.<attr> = []` fields whose element type is `_Rec(...)`
        # (e.g. `TimeManager.buffer` storing snapshots with `.append(snap)` / `.pop()`).
        for cls in self.user_classes:
            f_map = self.class_fields.get(cls.name, {})
            for fname, fty in list(f_map.items()):
                if not (isinstance(fty, _Lst) and isinstance(fty.elem, _Rec)):
                    continue
                rec_fields = fty.elem.fields
                if not all(_is_concrete(t) and t != _NONE for _, t in rec_fields):
                    continue
                keys0 = [k for k, _ in rec_fields]
                key_set = set(keys0)
                if not all(k.isidentifier() for k in keys0):
                    continue
                rname = f"_CompatRec_L_{cls.name}_{fname}"
                fields_ast = [(k, _to_ast(t)) for k, t in rec_fields]
                dict_assigns_l: list[ast.Assign] = []
                append_calls_l: list[ast.Call] = []
                safe_l = True
                for m in cls.body:
                    if not isinstance(m, ast.FunctionDef):
                        continue
                    local_d_map: dict[str, ast.Assign] = {}
                    for nd in ast.walk(m):
                        if (
                            isinstance(nd, ast.Assign)
                            and len(nd.targets) == 1
                            and isinstance(nd.targets[0], ast.Name)
                            and isinstance(nd.value, ast.Dict)
                        ):
                            local_d_map[nd.targets[0].id] = nd
                    for nd in ast.walk(m):
                        if (
                            isinstance(nd, ast.Call)
                            and isinstance(nd.func, ast.Attribute)
                            and nd.func.attr == "append"
                            and isinstance(nd.func.value, ast.Attribute)
                            and isinstance(nd.func.value.value, ast.Name)
                            and nd.func.value.value.id == "self"
                            and nd.func.value.attr == fname
                            and len(nd.args) == 1
                        ):
                            a0 = nd.args[0]
                            if _is_const_str_dict(a0) is not None:
                                append_calls_l.append(nd)
                            elif isinstance(a0, ast.Name) and a0.id in local_d_map:
                                p_ld = _is_const_str_dict(local_d_map[a0.id].value)
                                if p_ld is not None and p_ld[0] == keys0:
                                    dict_assigns_l.append(local_d_map[a0.id])
                                else:
                                    safe_l = False
                                    break
                            else:
                                safe_l = False
                                break
                    if not safe_l:
                        break
                if not safe_l or (not dict_assigns_l and not append_calls_l):
                    continue
                created.append(_make_record_cls(rname, fields_ast))
                cls.body = [
                    st
                    for st in cls.body
                    if not (
                        isinstance(st, ast.AnnAssign)
                        and isinstance(st.target, ast.Name)
                        and st.target.id == fname
                        and st.value is None
                    )
                ]
                cls.body.insert(
                    0,
                    ast.AnnAssign(
                        target=ast.Name(fname, ast.Store()),
                        annotation=ast.Subscript(
                            ast.Name("list", ast.Load()),
                            ast.Name(rname, ast.Load()),
                            ast.Load(),
                        ),
                        value=None,
                        simple=1,
                    ),
                )
                ast.fix_missing_locations(cls.body[0])
                for da in dict_assigns_l:
                    pd = _is_const_str_dict(da.value)
                    assert pd is not None
                    da.value = _make_record_call(rname, pd[1])
                for ac in append_calls_l:
                    pa = _is_const_str_dict(ac.args[0])
                    assert pa is not None
                    ac.args[0] = _make_record_call(rname, pa[1])
                for m in cls.body:
                    if not isinstance(m, ast.FunctionDef):
                        continue
                    reassign_locals: set[str] = set()
                    for nd in ast.walk(m):
                        if (
                            isinstance(nd, ast.AnnAssign)
                            and isinstance(nd.target, ast.Attribute)
                            and isinstance(nd.target.value, ast.Name)
                            and nd.target.value.id == "self"
                            and nd.target.attr == fname
                        ):
                            new_ann: ast.expr = ast.Subscript(
                                ast.Name("list", ast.Load()),
                                ast.Name(rname, ast.Load()),
                                ast.Load(),
                            )
                            ast.copy_location(new_ann, nd.annotation)
                            ast.fix_missing_locations(new_ann)
                            nd.annotation = new_ann
                        elif (
                            isinstance(nd, ast.Assign)
                            and len(nd.targets) == 1
                            and isinstance(nd.targets[0], ast.Attribute)
                            and isinstance(nd.targets[0].value, ast.Name)
                            and nd.targets[0].value.id == "self"
                            and nd.targets[0].attr == fname
                            and isinstance(nd.value, ast.Name)
                        ):
                            reassign_locals.add(nd.value.id)
                    if reassign_locals:
                        class _ReassignListAnn(ast.NodeTransformer):
                            def __init__(self, rls: set[str], rn: str) -> None:
                                self._rls = rls
                                self._rn = rn

                            def _list_ann(self) -> ast.expr:
                                return ast.Subscript(
                                    ast.Name("list", ast.Load()),
                                    ast.Name(self._rn, ast.Load()),
                                    ast.Load(),
                                )

                            def visit_AnnAssign(self, node: ast.AnnAssign) -> ast.AST:
                                if (
                                    isinstance(node.target, ast.Name)
                                    and node.target.id in self._rls
                                ):
                                    na = self._list_ann()
                                    ast.copy_location(na, node.annotation)
                                    ast.fix_missing_locations(na)
                                    node.annotation = na
                                return self.generic_visit(node)

                            def visit_Assign(self, node: ast.Assign) -> ast.AST:
                                if (
                                    len(node.targets) == 1
                                    and isinstance(node.targets[0], ast.Name)
                                    and node.targets[0].id in self._rls
                                    and isinstance(node.value, ast.List)
                                    and not node.value.elts
                                ):
                                    rep = ast.AnnAssign(
                                        target=ast.Name(node.targets[0].id, ast.Store()),
                                        annotation=self._list_ann(),
                                        value=node.value,
                                        simple=1,
                                    )
                                    ast.copy_location(rep, node)
                                    ast.fix_missing_locations(rep)
                                    return rep
                                return self.generic_visit(node)

                        _ReassignListAnn(reassign_locals, rname).visit(m)
                    pop_vars: set[str] = set()
                    for nd in ast.walk(m):
                        if (
                            isinstance(nd, ast.Assign)
                            and len(nd.targets) == 1
                            and isinstance(nd.targets[0], ast.Name)
                            and isinstance(nd.value, ast.Call)
                            and isinstance(nd.value.func, ast.Attribute)
                            and nd.value.func.attr == "pop"
                            and isinstance(nd.value.func.value, ast.Attribute)
                            and isinstance(nd.value.func.value.value, ast.Name)
                            and nd.value.func.value.value.id == "self"
                            and nd.value.func.value.attr == fname
                        ):
                            pop_vars.add(nd.targets[0].id)
                        elif (
                            isinstance(nd, ast.For)
                            and isinstance(nd.target, ast.Name)
                            and isinstance(nd.iter, ast.Attribute)
                            and isinstance(nd.iter.value, ast.Name)
                            and nd.iter.value.id == "self"
                            and nd.iter.attr == fname
                        ):
                            pop_vars.add(nd.target.id)
                        elif (
                            isinstance(nd, ast.Assign)
                            and len(nd.targets) == 1
                            and isinstance(nd.targets[0], ast.Name)
                            and isinstance(nd.value, ast.Subscript)
                            and isinstance(nd.value.value, ast.Attribute)
                            and isinstance(nd.value.value.value, ast.Name)
                            and nd.value.value.value.id == "self"
                            and nd.value.value.attr == fname
                        ):
                            pop_vars.add(nd.targets[0].id)
                    class _PopRecSub(ast.NodeTransformer):
                        def __init__(
                            self, pvs: set[str], ks: set[str], fnm: str
                        ) -> None:
                            self._pvs = pvs
                            self._ks = ks
                            self._fnm = fnm

                        def visit_Subscript(self, node: ast.Subscript) -> ast.AST:
                            node = self.generic_visit(node)  # type: ignore[assignment]
                            if (
                                isinstance(node.slice, ast.Constant)
                                and isinstance(node.slice.value, str)
                                and node.slice.value in self._ks
                            ):
                                if isinstance(node.value, ast.Name) and node.value.id in self._pvs:
                                    rep = ast.Attribute(node.value, node.slice.value, node.ctx)
                                    return ast.copy_location(rep, node)
                                if (
                                    isinstance(node.value, ast.Subscript)
                                    and isinstance(node.value.value, ast.Attribute)
                                    and isinstance(node.value.value.value, ast.Name)
                                    and node.value.value.value.id == "self"
                                    and node.value.value.attr == self._fnm
                                ):
                                    rep = ast.Attribute(node.value, node.slice.value, node.ctx)
                                    return ast.copy_location(rep, node)
                            return node

                        def visit_Call(self, node: ast.Call) -> ast.AST:
                            node = self.generic_visit(node)  # type: ignore[assignment]
                            if (
                                isinstance(node.func, ast.Attribute)
                                and node.func.attr == "get"
                                and isinstance(node.func.value, ast.Name)
                                and node.func.value.id in self._pvs
                                and node.args
                                and isinstance(node.args[0], ast.Constant)
                                and isinstance(node.args[0].value, str)
                                and node.args[0].value in self._ks
                            ):
                                rep = ast.Attribute(
                                    node.func.value, node.args[0].value, ast.Load()
                                )
                                return ast.copy_location(rep, node)
                            return node

                    _PopRecSub(pop_vars, key_set, fname).visit(m)

        if created:
            _ensure_dataclass_import(self.tree)
            insert_at = 0
            while insert_at < len(self.tree.body):
                cur_st = self.tree.body[insert_at]
                if isinstance(cur_st, (ast.Import, ast.ImportFrom)) or (
                    isinstance(cur_st, ast.Expr) and isinstance(cur_st.value, ast.Constant)
                ):
                    insert_at += 1
                else:
                    break
            self.tree.body[insert_at:insert_at] = created


def infer_compat_annotations(tree: ast.Module) -> None:
    """Annotate unannotated user functions, methods, classes, and empty containers statically."""
    if not _needs_inference(tree):
        return
    prev_bases = dict(_CLASS_BASES)
    _CLASS_BASES.clear()
    for st in tree.body:
        if (
            isinstance(st, ast.ClassDef)
            and st.bases
            and isinstance(st.bases[0], ast.Name)
        ):
            _CLASS_BASES[st.name] = st.bases[0].id
    try:
        _CompatInferencer(tree).run()
    finally:
        _CLASS_BASES.clear()
        _CLASS_BASES.update(prev_bases)
