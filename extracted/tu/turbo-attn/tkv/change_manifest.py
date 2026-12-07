# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
"""What each kernel, op, sizing formula and race of this tree is made of, by content.

A consumer keys what it derives from turbo-attn (compiled kernels, race results, KV and workspace sizing, a record
of which kernels a configuration loads) by the hashes here, so a release invalidates exactly the entries whose
inputs it changed, and the consumer never diffs turbo-attn's sources itself. The wheel ships the manifest as
``tkv/data/change_manifest.json`` (setup.py builds it), with ``changed_since`` against the previous release.

Every hash is derived from the sources, never declared, so it cannot drift from them:

* ``cuda``: one entry per Python module that builds CUDA, over the module and the defs it calls (the generated
  sources and flags come from there) and the ``#include`` closure of every native file it names;
* ``triton`` and ``cute``: one entry per kernel (a ``triton.jit`` def, a ``cute.kernel``/``cute.jit`` def or a class
  holding them), over the def and everything it references, transitively, across tkv modules;
* ``ops``: one entry per ``torch.library`` op, over its schema-bearing def and its fake (meta) implementation;
* ``sizing``: one entry per def or constant whose name says it sizes memory (bytes, workspace, arena, scratch,
  budget), over the same closure: a consumer sizing KV or an envelope from one keys on it;
* ``races``: one entry per race turbo-attn runs, over its arms' entries and its harness, so a consumer sees which
  race re-runs because which arm or which part of the harness changed, and re-races nothing else.

stdlib only: setup.py loads this file by path to build the wheel, and ``since`` builds an older tree with it, where
neither torch nor this package can be imported.
"""

from __future__ import annotations

import argparse
import ast
import hashlib
import json
import os
import re
import subprocess
import sys
import tarfile
import tempfile

SCHEMA = "tkv-change-manifest/1"
#: Where the wheel carries the manifest, under the package.
SHIPPED = os.path.join("data", "change_manifest.json")

_NATIVE = (".cu", ".cuh", ".h", ".hpp", ".inl", ".cc", ".cpp")
_NATIVE_NAME = re.compile(r"([A-Za-z0-9_./-]+\.(?:cuh|cu|hpp|h|inl|cc|cpp))\b")
_INCLUDE = re.compile(r'^[ \t]*#[ \t]*include[ \t]*[<"]([^>"\n]+)[>"]', re.M)
_SIZING = re.compile(r"(bytes|workspace|arena|scratch|budget)", re.I)
#: Directories that hold no shipped code.
_SKIP_DIRS = {"__pycache__", "tests", "data"}

#: Modules that build, fetch, publish or log kernels, never what a kernel is: a closure stops at them, as
#: ``tkv.kernels._jit_publish.content_key`` leaves them out of a build's key. What of them does enter a build's key
#: (the binding flags and the generation's schema) is in every ``cuda`` entry by name (:data:`_BUILD_IDENTITY`).
_MACHINERY = (
    "tkv.kernels._jit_",
    "tkv.kernels._kernel_store",
    "tkv.kernels._store_",
    "tkv.kernels.kernel_tiers",
    "tkv.kernels.jit_events",
    "tkv.kernels.jit_prebuild",
    "tkv.kernels._nvcc_release",
    "tkv.kernels._devmod",
    "tkv.kernels._bake_progress",
    "tkv.kernels._parallel_bake",
    "tkv.kernels._xbuild",
    "tkv.kernels.bake_",
    "tkv.kernels.precompile",
    "tkv.errors",
    "tkv.log",
    "tkv.version",
    "tkv._version",
)
_BUILD_IDENTITY = (
    ("tkv.kernels._jit_common", "BINDING_CFLAGS"),
    ("tkv.kernels._jit_common", "_GENERATION_SCHEMA"),
    ("tkv.kernels._devmod", "DEVMOD_SCHEMA"),
)
#: Flag declarations: a closure that reaches them depends on the flags it reads, each by its default and parser
#: (``flag:<name>``), not on the whole configuration.
_CONFIG = ("tkv.config", "tkv._config_")

#: The races turbo-attn runs, by the code that names them: the arms are entries of this manifest, the harness the
#: modules that choose the candidates, time them and rank them. ``prefix:`` matches every entry under a module path.
RACES: dict[str, dict[str, list[str]]] = {
    "decode-splits": {
        "arms": ["cuda:tkv.kernels.turbo_attn_decode"],
        "harness": [
            "module:tkv.runtime._autotune_sweep",
            "module:tkv.runtime._autotune_ladder",
            "module:tkv.runtime._autotune_timing",
            "module:tkv.runtime._autotune_collapse",
            "module:tkv.kernels.decode_cells",
            "module:tkv.runtime._sweep_logic_version",
        ],
    },
    "verify-splits": {
        "arms": [
            "prefix:cuda:tkv.kernels.cuda.prefill",
            "prefix:cute:tkv.kernels.cuda.prefill",
            "prefix:triton:tkv.kernels.cuda.prefill",
            "cuda:tkv.kernels.cuda_prefill_split_combine",
        ],
        "harness": [
            "module:tkv.runtime.attend.verify_split_sweep",
            "module:tkv.runtime._layout_domain",
        ],
    },  # fmt: skip
    "mla-decode": {
        "arms": ["cuda:tkv.kernels.turbo_attn_decode_mla"],
        "harness": ["module:tkv.runtime.mla.decode_tune", "module:tkv.runtime._autotune_timing"],
    },
}


def _sha(text: bytes | str) -> str:
    return hashlib.sha256(text.encode() if isinstance(text, str) else text).hexdigest()[:16]


def _strip_docstrings(tree: ast.AST) -> ast.AST:
    for node in ast.walk(tree):
        if isinstance(node, (ast.Module, ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            body = node.body
            if body and isinstance(body[0], ast.Expr) and isinstance(body[0].value, ast.Constant):
                if isinstance(body[0].value.value, str):
                    node.body = body[1:] or [ast.Pass()]
    return tree


def _meaning(node: ast.AST) -> str:
    """A node's digest by meaning: no docstrings, comments, formatting or line numbers."""
    import copy

    return _sha(ast.dump(_strip_docstrings(copy.deepcopy(node)), include_attributes=False))


class _Module:
    def __init__(self, name: str, path: str, rel: str) -> None:
        self.name, self.path, self.rel = name, path, rel
        with open(path, "rb") as fh:
            self.tree = ast.parse(fh.read())
        self.defs: dict[str, ast.AST] = {}
        self.imports: dict[str, tuple[str, str | None]] = {}
        is_pkg = os.path.basename(path) == "__init__.py"
        base = name if is_pkg else name.rpartition(".")[0]
        for node in self.tree.body:
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                self.defs[node.name] = node
            elif isinstance(node, (ast.Assign, ast.AnnAssign)):
                targets = node.targets if isinstance(node, ast.Assign) else [node.target]
                for t in targets:
                    for n in ast.walk(t):
                        if isinstance(n, ast.Name):
                            self.defs[n.id] = node
        for node in ast.walk(self.tree):
            if isinstance(node, ast.ImportFrom):
                mod = node.module or ""
                if node.level:
                    up = base
                    for _ in range(node.level - 1):
                        up = up.rpartition(".")[0]
                    mod = f"{up}.{mod}" if mod else up
                for a in node.names:
                    self.imports[a.asname or a.name] = (mod, a.name)
            elif isinstance(node, ast.Import):
                for a in node.names:
                    self.imports[a.asname or a.name.partition(".")[0]] = (
                        (a.name, None) if a.asname else (a.name.partition(".")[0], None)
                    )


class Tree:
    """The tkv package under ``root`` (the repository or an installed site-packages directory), parsed."""

    def __init__(self, root: str) -> None:
        self.root = os.path.abspath(root)
        self.pkg = os.path.join(self.root, "tkv")
        self.modules: dict[str, _Module] = {}
        self.native: dict[str, str] = {}
        for dirpath, dirnames, names in os.walk(self.pkg):
            dirnames[:] = sorted(d for d in dirnames if d not in _SKIP_DIRS)
            for fname in sorted(names):
                path = os.path.join(dirpath, fname)
                rel = os.path.relpath(path, self.root).replace(os.sep, "/")
                if fname.endswith(".py"):
                    mod = rel[:-3].replace("/", ".")
                    mod = mod[: -len(".__init__")] if mod.endswith(".__init__") else mod
                    try:
                        self.modules[mod] = _Module(mod, path, rel)
                    except SyntaxError:
                        continue
                elif fname.endswith(_NATIVE):
                    self.native[rel] = path
        self._file_sha: dict[str, str] = {}

    # -- Python: a def and everything it references, transitively --------------------------------------------

    def _resolve(self, mod: _Module, name: str) -> tuple[str, str] | None:
        if name in mod.defs:
            return mod.name, name
        target = mod.imports.get(name)
        if target is None:
            return None
        module, attr = target
        if attr is None or not module.startswith("tkv"):
            return None
        if f"{module}.{attr}" in self.modules:
            return f"{module}.{attr}", "*"
        if module in self.modules and attr in self.modules[module].defs:
            return module, attr
        return None

    def closure(self, module: str, name: str) -> dict[str, str]:
        """``{"<module>:<name>": meaning}`` of ``name`` and what it references, transitively, across tkv modules.

        ``name == "*"`` is the whole module (a module referenced as an object)."""
        out: dict[str, str] = {}
        pending = [(module, name)]
        flags = self.flags()
        while pending:
            m, n = pending.pop()
            ident = f"{m}:{n}"
            if ident in out or m not in self.modules:
                continue
            if (m, n) != (module, name) and m.startswith(_MACHINERY + _CONFIG):
                continue
            mod = self.modules[m]
            node = mod.tree if n == "*" else mod.defs.get(n)
            if node is None:
                continue
            out[ident] = _meaning(node)
            for sub in ast.walk(node):
                if isinstance(sub, ast.Attribute) and sub.attr in flags:
                    out[f"flag:{sub.attr}"] = flags[sub.attr]
                if isinstance(sub, ast.Name):
                    found = self._resolve(mod, sub.id)
                    if found:
                        pending.append(found)
                elif isinstance(sub, ast.Attribute) and isinstance(sub.value, ast.Name):
                    target = mod.imports.get(sub.value.id)
                    if target and target[1] is None and target[0] in self.modules:
                        alias = target[0]
                    elif target and target[1] and f"{target[0]}.{target[1]}" in self.modules:
                        alias = f"{target[0]}.{target[1]}"
                    else:
                        continue
                    if sub.attr in self.modules[alias].defs:
                        pending.append((alias, sub.attr))
                    elif f"{alias}.{sub.attr}" in self.modules:
                        pending.append((f"{alias}.{sub.attr}", "*"))
        return dict(sorted(out.items()))

    def flags(self) -> dict[str, str]:
        """``{flag name: digest of its declaration without its help text}`` of every ``*_FLAG_SPECS`` entry."""
        if getattr(self, "_flags", None) is None:
            self._flags = {}
            for name, mod in self.modules.items():
                if not name.startswith(_CONFIG):
                    continue
                for node in ast.walk(mod.tree):
                    if not isinstance(node, ast.Dict):
                        continue
                    for key, value in zip(node.keys, node.values, strict=True):
                        if (
                            isinstance(key, ast.Constant)
                            and isinstance(key.value, str)
                            and isinstance(value, ast.Call)
                        ):
                            # _spec(env, default, type, doc, parse, choices): all but the help text.
                            parts = [a for i, a in enumerate(value.args) if i != 3]
                            parts += [k.value for k in value.keywords if k.arg != "doc"]
                            self._flags[key.value] = _sha("|".join(ast.dump(a) for a in parts))
        return self._flags

    # -- native: the #include closure ------------------------------------------------------------------------

    def _sha_of(self, rel: str) -> str:
        if rel not in self._file_sha:
            with open(self.native[rel], "rb") as fh:
                self._file_sha[rel] = _sha(fh.read())
        return self._file_sha[rel]

    def _locate(self, name: str, beside: str) -> str | None:
        """A native file named ``name`` from ``beside`` (a directory relative to the root): beside it, then under
        any directory of the package (the include roots builds pass all sit inside tkv/kernels)."""
        name = name.lstrip("./")
        direct = os.path.normpath(os.path.join(beside, name)).replace(os.sep, "/")
        if direct in self.native:
            return direct
        hits = sorted(r for r in self.native if r == name or r.endswith("/" + name))
        return hits[0] if hits else None

    def native_closure(self, seeds: list[str]) -> dict[str, str]:
        out: dict[str, str] = {}
        pending = list(seeds)
        while pending:
            rel = pending.pop()
            if rel in out:
                continue
            out[rel] = self._sha_of(rel)
            with open(self.native[rel], "rb") as fh:
                text = fh.read().decode(errors="replace")
            for inc in _INCLUDE.findall(text):
                found = self._locate(inc, os.path.dirname(rel))
                if found:
                    pending.append(found)
        return dict(sorted(out.items()))

    def _named_native(self, mod: _Module) -> list[str]:
        """Native files the module names in a string: a path, or an ``#include`` in a source it generates."""
        found: set[str] = set()
        beside = os.path.dirname(mod.rel)
        for node in ast.walk(mod.tree):
            if isinstance(node, ast.Constant) and isinstance(node.value, str) and "." in node.value:
                for name in _NATIVE_NAME.findall(node.value):
                    hit = self._locate(name, beside)
                    if hit:
                        found.add(hit)
        return sorted(found)

    # -- entries -------------------------------------------------------------------------------------------

    def entries(self) -> dict[str, dict[str, dict]]:
        sections: dict[str, dict[str, dict]] = {
            k: {} for k in ("cuda", "triton", "cute", "ops", "sizing")
        }
        for name, mod in sorted(self.modules.items()):
            seeds = self._named_native(mod)
            if seeds and name != "tkv.change_manifest" and not name.startswith(_CONFIG):
                # A build tool's own native sources (the device-module runtime) are its entry; its Python is not.
                deps = {} if name.startswith(_MACHINERY) else self.closure(name, "*")
                deps.update(self.native_closure(seeds))
                for m, n in _BUILD_IDENTITY:
                    if m in self.modules and n in self.modules[m].defs:
                        deps[f"{m}:{n}"] = _meaning(self.modules[m].defs[n])
                sections["cuda"][f"cuda:{name}"] = {**_entry(deps), "names": _build_names(mod.tree)}
            for dname, node in mod.defs.items():
                if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                    kind = _kernel_kind(node)
                    if kind:
                        sections[kind][f"{kind}:{name}:{dname}"] = _entry(self.closure(name, dname))
                    for op in _ops_of(node):
                        # What a compiled graph holds of an op: its schema (the decorator and the signature it is
                        # inferred from) and its fake implementation, never the eager body it dispatches to.
                        deps = {f"{name}:{dname}#schema": _signature(node)}
                        for fake in _fakes_of(mod, dname):
                            deps.update(self.closure(name, fake))
                        sections["ops"][f"op:{op}"] = _entry(deps)
                if _SIZING.search(dname) and not name.startswith(("tkv.integrations", "tkv.debug")):
                    sections["sizing"][f"sizing:{name}:{dname}"] = _entry(self.closure(name, dname))
        # A native file no module builds is a header library consumers compile against (tkv/kernels/cuda/include):
        # one entry per directory of them, so every native file is in some entry.
        reached = {d for e in sections["cuda"].values() for d in e["deps"] if "/" in d}
        loose: dict[str, list[str]] = {}
        for rel in self.native:
            if rel not in reached:
                loose.setdefault(os.path.dirname(rel), []).append(rel)
        for directory, files in sorted(loose.items()):
            sections["cuda"][f"headers:{directory}"] = _entry(self.native_closure(files))
        sections["races"] = self._races(sections)
        return sections

    def _races(self, sections: dict[str, dict[str, dict]]) -> dict[str, dict]:
        flat = {k: v for sec in sections.values() for k, v in sec.items()}
        out: dict[str, dict] = {}
        for race, spec in RACES.items():
            arms: dict[str, str] = {}
            for want in spec["arms"]:
                if want.startswith("prefix:"):
                    pre = want[len("prefix:") :]
                    arms.update({k: v["hash"] for k, v in flat.items() if k.startswith(pre)})
                elif want in flat:
                    arms[want] = flat[want]["hash"]
            # The harness is what the race times besides its arms: each module and everything it calls into, so
            # the launch path between the timer and the kernel re-runs the race when it changes.
            harness: dict[str, str] = {}
            modules = []
            for want in spec["harness"]:
                module = want.partition(":")[2]
                if module in self.modules:
                    modules.append(want)
                    harness.update(self.closure(module, "*"))
            deps = {**dict(sorted(arms.items())), **dict(sorted(harness.items()))}
            out[f"race:{race}"] = {**_entry(deps), "arms": sorted(arms), "harness": sorted(modules)}
        return out


#: How a build module names what it builds: the loaded module (``tkv_unified_splitk_g16_..._dev-<key>-sm89``) and
#: its entry points start with one of these.
_BUILD_NAME = re.compile(r"(?:tkv|tq)_[a-z0-9_]*[a-z0-9]_?")


def _build_names(tree: ast.AST) -> list[str]:
    """The literal heads of the names a build module gives what it builds, so a consumer maps a loaded module back
    to its entry by longest prefix (an f-string's leading literal, or a whole literal name)."""
    names: set[str] = set()
    for node in ast.walk(tree):
        if (
            isinstance(node, ast.JoinedStr)
            and node.values
            and isinstance(node.values[0], ast.Constant)
        ):
            head = node.values[0].value
        elif isinstance(node, ast.Constant) and isinstance(node.value, str):
            head = node.value
        else:
            continue
        if isinstance(head, str) and _BUILD_NAME.fullmatch(head):
            names.add(head)
    return sorted(names)


def _entry(deps: dict[str, str]) -> dict:
    return {"hash": _sha(json.dumps(deps, sort_keys=True)), "deps": deps}


def _decorators(node: ast.AST) -> list[str]:
    return [ast.unparse(d) for d in getattr(node, "decorator_list", [])]


def _kernel_kind(node: ast.AST) -> str | None:
    decos = _decorators(node)
    if isinstance(node, ast.ClassDef):
        inner = [d for sub in node.body for d in _decorators(sub)]
        return "cute" if any(re.match(r"cute\.(kernel|jit)", d) for d in inner + decos) else None
    if any(
        re.match(r"(triton\.)?(jit|autotune|heuristics)\b", d) and "cute" not in d for d in decos
    ):
        if any("jit" in d for d in decos) and not any(d.startswith("cute") for d in decos):
            return "triton"
    if any(re.match(r"cute\.(kernel|jit)", d) for d in decos):
        return "cute"
    return None


def _ops_of(node: ast.AST) -> list[str]:
    out = []
    for d in getattr(node, "decorator_list", []):
        if isinstance(d, ast.Call) and ast.unparse(d.func).endswith("custom_op") and d.args:
            first = d.args[0]
            if isinstance(first, ast.Constant) and isinstance(first.value, str):
                out.append(first.value)
    return out


def _signature(node: ast.AST) -> str:
    return _sha(
        "|".join(
            [
                *_decorators(node),
                ast.dump(node.args),
                ast.dump(node.returns) if node.returns else "",
            ]
        )
    )


def _fakes_of(mod: _Module, op_def: str) -> list[str]:
    """Defs registered as ``op_def``'s fake implementation (``@<op_def>.register_fake``)."""
    out = []
    for name, node in mod.defs.items():
        for d in getattr(node, "decorator_list", []):
            text = ast.unparse(d)
            if text.startswith(f"{op_def}.register_fake") or text.startswith(
                f"{op_def}.register_autograd"
            ):
                out.append(name)
    return out


def build(root: str, release: str | None = None) -> dict:
    """The manifest of the tkv package under ``root``."""
    entries = Tree(root).entries()
    return {
        "schema": SCHEMA,
        "release": release,
        "sections": {k: dict(sorted(v.items())) for k, v in entries.items()},
        "digests": {
            k: _sha(json.dumps({e: v["hash"] for e, v in sorted(entries[k].items())}))
            for k in entries
        },
    }


def diff(old: dict, new: dict) -> dict:
    """What changed from ``old`` to ``new``: per section, the entries changed (with the deps that moved), added and
    removed, and per race the arms and harness parts that moved."""
    out: dict[str, dict] = {"from": old.get("release"), "to": new.get("release"), "sections": {}}
    for sec in sorted(set(old.get("sections", {})) | set(new.get("sections", {}))):
        a, b = old.get("sections", {}).get(sec, {}), new.get("sections", {}).get(sec, {})
        changed = {}
        for k in sorted(set(a) & set(b)):
            if a[k]["hash"] != b[k]["hash"]:
                da, db = a[k]["deps"], b[k]["deps"]
                changed[k] = sorted(d for d in set(da) | set(db) if da.get(d) != db.get(d))
        out["sections"][sec] = {
            "changed": changed,
            "added": sorted(set(b) - set(a)),
            "removed": sorted(set(a) - set(b)),
            "unchanged": len([k for k in set(a) & set(b) if a[k]["hash"] == b[k]["hash"]]),
        }
    return out


def owner_of(manifest: dict, built: str) -> str | None:
    """The ``cuda`` entry that built the loaded module or kernel named ``built``: longest build-name prefix."""
    best, owner = "", None
    for key, entry in manifest["sections"]["cuda"].items():
        for name in entry.get("names") or ():
            if built.startswith(name) and len(name) > len(best):
                best, owner = name, key
    return owner


def tree_of_ref(ref: str, repo: str, dest: str) -> str:
    """Extract ``ref``'s tkv package from the git repository ``repo`` under ``dest``."""
    blob = subprocess.run(
        ["git", "-C", repo, "archive", "--format=tar", ref, "tkv"], check=True, capture_output=True
    ).stdout
    path = os.path.join(dest, "tree.tar")
    with open(path, "wb") as fh:
        fh.write(blob)
    with tarfile.open(path) as tar:
        tar.extractall(dest, filter="data")
    return dest


def previous_release(repo: str, ref: str = "HEAD") -> str | None:
    """The newest ``v*`` tag strictly before ``ref``, or None."""
    for args in (["describe", "--tags", "--abbrev=0", "--match", "v[0-9]*", f"{ref}^"],):
        got = subprocess.run(["git", "-C", repo, *args], capture_output=True, text=True)
        if got.returncode == 0 and got.stdout.strip():
            return got.stdout.strip()
    return None


def with_changes_since(manifest: dict, repo: str, ref: str) -> dict:
    """``manifest`` with ``changed_since``: its diff against ``ref``'s tree, built by this generator."""
    with tempfile.TemporaryDirectory(prefix="tkv-manifest-") as tmp:
        old = build(tree_of_ref(ref, repo, tmp), release=ref)
    return {**manifest, "changed_since": diff(old, manifest)}


def load(package_dir: str | None = None) -> dict:
    """The installed package's manifest: the shipped file, or built from the installed sources (an editable or
    source checkout carries none)."""
    pkg = package_dir or os.path.dirname(os.path.abspath(__file__))
    shipped = os.path.join(pkg, SHIPPED)
    if os.path.isfile(shipped):
        with open(shipped) as fh:
            return json.load(fh)
    return build(os.path.dirname(pkg))


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(
        prog="python -m tkv.change_manifest", description=__doc__.split("\n")[0]
    )
    sub = p.add_subparsers(dest="cmd", required=True)
    b = sub.add_parser("build", help="the manifest of a tree (default: this checkout)")
    b.add_argument("--root", default=os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    b.add_argument("--since", help="also record changed_since against this git ref")
    b.add_argument("--release")
    b.add_argument("--out")
    d = sub.add_parser(
        "diff", help="what changed between two manifests, or two git refs of this repository"
    )
    d.add_argument("old")
    d.add_argument("new")
    d.add_argument("--repo", default=os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    args = p.parse_args(argv)
    if args.cmd == "build":
        out = build(args.root, release=args.release)
        if args.since:
            out = with_changes_since(out, args.root, args.since)
        text = json.dumps(out, indent=1, sort_keys=True)
        if args.out:
            with open(args.out, "w") as fh:
                fh.write(text + "\n")
        else:
            print(text)
        return 0
    manifests = []
    for ref in (args.old, args.new):
        if os.path.isfile(ref):
            with open(ref) as fh:
                manifests.append(json.load(fh))
        else:
            with tempfile.TemporaryDirectory(prefix="tkv-manifest-") as tmp:
                manifests.append(build(tree_of_ref(ref, args.repo, tmp), release=ref))
    print(json.dumps(diff(*manifests), indent=1, sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
