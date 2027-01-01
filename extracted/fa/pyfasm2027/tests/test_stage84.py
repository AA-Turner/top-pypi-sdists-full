"""Stage 84 tests: runtime VtableIs, OOP narrowing/LCA, stdlib helpers, and compat passes."""

from __future__ import annotations

import os
import subprocess
from pathlib import Path

import pytest

from pyfasmc.compiler import build_file, compile_to_asm
from pyfasmc.errors import PyFasmcError

ROOT = Path(__file__).resolve().parents[1]
SDK_DIR = ROOT / "sdk"
HAS_WIN64_FASM = os.name == "nt" and (SDK_DIR / "bin" / "fasm.exe").is_file()


def _run_win64(
    tmp_path: Path, name: str, src: str, *, compat: bool = False
) -> list[str]:
    py_path = tmp_path / f"{name}.py"
    exe_path = tmp_path / f"{name}.exe"
    py_path.write_text(src, encoding="utf-8")
    res = build_file(
        py_path,
        exe_path,
        target="win64",
        opt_level=1,
        sdk_path=SDK_DIR,
        cache_dir=tmp_path / f"cache_{name}",
        use_cache=False,
        compat=compat,
    )
    proc = subprocess.run(
        [str(res.assemble_result.output_path)],
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
    )
    assert proc.returncode == 0, proc.stderr
    return proc.stdout.strip().splitlines()


def test_stage84_strict_rejects_unsound_compat_patterns() -> None:
    cases = [
        # list invariance: list[Sub] is not assignable to list[Base] in strict mode.
        """
class Base:
    x: int
    def __init__(self, x: int) -> None:
        self.x = x

class Sub(Base):
    y: int
    def __init__(self, x: int, y: int) -> None:
        super().__init__(x)
        self.y = y

def take(xs: list[Base]) -> int:
    return len(xs)

def main() -> None:
    subs: list[Sub] = [Sub(1, 2)]
    print(take(subs))
""",
        # Unnarrowed Base cannot access Sub-only attribute.
        """
class Base:
    x: int
    def __init__(self, x: int) -> None:
        self.x = x

class Sub(Base):
    y: int
    def __init__(self, x: int, y: int) -> None:
        super().__init__(x)
        self.y = y

def read_sub(a: Base) -> int:
    return a.y
""",
        # Mixed bool and str returns rejected in strict mode.
        """
def take_hit(parried: bool) -> bool:
    if parried:
        return "parried"
    return True
""",
        # Mismatched RGB vs RGBA tuple branches rejected in strict mode.
        """
def pick_color(alpha: bool) -> tuple[int, int, int]:
    return (10, 20, 30, 80) if alpha else (10, 20, 30)
""",
    ]
    for idx, src in enumerate(cases):
        with pytest.raises(PyFasmcError):
            compile_to_asm(
                src, filename=f"s84_strict_{idx}.py", sdk_path=SDK_DIR, compat=False
            )


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_stage84_vtable_isinstance_tuple_str_and_stdlib_win64(tmp_path: Path) -> None:
    strict_src = """
import json
import pygame

def main() -> None:
    print(str(()), str((7,)), str((3, 4)), f"{(5, 6)}")

    r: pygame.Rect = pygame.Rect(10, 10, 20, 20)
    seg1: list[tuple[int, int]] = r.clipline((0.0, 20.0), (40.0, 20.0))
    seg2: list[tuple[int, int]] = r.clipline((0.0, 0.0), (5.0, 5.0))
    print(len(seg1), seg1[0][0], seg1[0][1], seg1[1][0], seg1[1][1], len(seg2))

    surf: pygame.Surface = pygame.Surface((8, 8))
    surf.fill((10, 20, 30))
    surf.set_at((3, 4), (100, 150, 200))
    sub: pygame.Surface = surf.subsurface(pygame.Rect(2, 3, 4, 4))
    px: tuple[int, int, int] = sub.get_at((1, 1))
    print(px[0], px[1], px[2])

    jv: json.JsonValue = json.loads('[1,"hi",true,null]')
    print(json.dumps_value(jv))

if __name__ == "__main__":
    main()
"""
    strict_out = _run_win64(tmp_path, "s84_strict_stdlib", strict_src, compat=False)
    assert strict_out == [
        "() (7,) (3, 4) (5, 6)",
        "2 10 20 30 20 0",
        "100 150 200",
        '[1,"hi",true,null]',
    ]

    vt_src = """
from typing import Optional

class Animal:
    hp: int
    def __init__(self, hp: int) -> None:
        self.hp = hp

class Dog(Animal):
    barks: int
    def __init__(self, hp: int, barks: int) -> None:
        super().__init__(hp)
        self.barks = barks

class Cat(Animal):
    lives: int
    def __init__(self, hp: int, lives: int) -> None:
        super().__init__(hp)
        self.lives = lives

def describe(a: Optional[Animal]) -> str:
    if a is None:
        return "none"
    if isinstance(a, Dog):
        return f"dog:{a.hp}:{a.barks}"
    if isinstance(a, Cat):
        return f"cat:{a.hp}:{a.lives}"
    return "animal"

def main() -> None:
    d: Dog = Dog(10, 3)
    c: Cat = Cat(8, 9)
    n: Optional[Animal] = None
    print(describe(d), describe(c), describe(n))
    print(isinstance(d, (Dog, Cat)), isinstance(n, (Dog, Cat)), isinstance(d, Cat))
    print(isinstance(c, Dog), isinstance(c, Cat))

if __name__ == "__main__":
    main()
"""
    vt_out = _run_win64(tmp_path, "s84_vtable_is", vt_src, compat=True)
    assert vt_out == [
        "dog:10:3 cat:8:9 none",
        "True False False",
        "False True",
    ]


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_stage84_compat_oop_dispatch_and_rewrites_win64(tmp_path: Path) -> None:
    save_file = (tmp_path / "override.json").as_posix()
    src = f"""
import json
import os
from dataclasses import dataclass
from typing import Any, Dict, List, Optional

@dataclass
class NoteRec:
    number: int
    name: str
    tags: List[str]

    def to_dict(self) -> dict:
        return {{"number": self.number, "name": self.name, "tags": list(self.tags)}}

    @staticmethod
    def from_dict(d: dict) -> "NoteRec":
        return NoteRec(
            number=int(d.get("number", 0)),
            name=str(d.get("name", "")),
            tags=[str(t) for t in d.get("tags", [])],
        )

def save_note_override(rec: NoteRec) -> bool:
    try:
        data: Dict[str, dict] = {{}}
        if os.path.exists("{save_file}"):
            with open("{save_file}", "r", encoding="utf-8") as f:
                raw = json.load(f)
            if isinstance(raw, dict):
                data = raw
        data[str(rec.number)] = rec.to_dict()
        with open("{save_file}", "w", encoding="utf-8") as f:
            json.dump(data, f)
        return True
    except Exception:
        return False

def load_note_overrides() -> Dict[int, NoteRec]:
    out: Dict[int, NoteRec] = {{}}
    if not os.path.exists("{save_file}"):
        return out
    with open("{save_file}", "r", encoding="utf-8") as f:
        raw = json.load(f)
    if isinstance(raw, dict):
        for k, v in raw.items():
            out[int(k)] = NoteRec.from_dict(v)
    return out

def clamp(v, lo, hi):
    return max(lo, min(hi, v))

class Alpha:
    x: int
    def __init__(self, x: int) -> None:
        self.x = x

class Beta:
    x: int
    def __init__(self, x: int) -> None:
        self.x = x

class Minion:
    hp: int
    max_hp: int
    atk: int
    name: str
    def __init__(self, hp: int, atk: int, name: str) -> None:
        self.hp = hp
        self.max_hp = hp
        self.atk = atk
        self.name = name

    def get_hp(self) -> int:
        return self.hp

class Hero:
    hp: int
    max_hp: int
    base_atk: int
    name: str
    def __init__(self, hp: int, base_atk: int, name: str) -> None:
        self.hp = hp
        self.max_hp = hp
        self.base_atk = base_atk
        self.name = name

    def get_hp(self) -> int:
        return self.hp

    @property
    def atk(self) -> int:
        return self.base_atk + 1

@dataclass
class AttackAnim:
    target: Any
    on_impact: Any = None

class Engine:
    anims: List[AttackAnim]
    log: List[str]
    minions: List[Minion]
    hero: Hero
    selected: List[Any]

    def __init__(self) -> None:
        self.anims = []
        self.log = []
        self.minions = [Minion(5, 2, "imp")]
        self.hero = Hero(30, 3, "mage")
        self.selected = [self.hero]

    def bump(self, ent, dx: int) -> int:
        ent.x += dx
        return ent.x

    def bump_both(self, a: Alpha, b: Beta) -> tuple[int, int]:
        return (self.bump(a, 2), self.bump(b, 5))

    def ping(self) -> None:
        self.log.append("ping")

    def launch(self, tgt: Any) -> None:
        dmg = 4
        self.anims.append(
            AttackAnim(
                target=tgt,
                on_impact=lambda: self.log.append(f"{{tgt.name}}:{{dmg}}"),
            )
        )

    def resolve(self) -> None:
        for anim in self.anims:
            if isinstance(anim.target, (Minion, Hero)):
                anim.target.hp -= anim.target.atk
            if anim.on_impact is not None:
                anim.on_impact()
        self.anims = []

    def build_command_card(self) -> List[dict]:
        cmds: List[dict] = []
        bonus = 7
        cmds.append({{"label": "boost", "action": lambda b=bonus: self.log.append(f"b={{b}}")}})
        cmds.append({{"label": "ping", "action": self.ping}})
        return cmds

    def run_cards(self) -> None:
        cmds = self.build_command_card()
        for cmd in cmds:
            cmd["action"]()

    def hit_status(self, parry: bool):
        if parry:
            return "parried"
        return False

    def describe_any(self, first: Any) -> str:
        return "h" if isinstance(first, Hero) else f"m:{{first.atk}}"

def main() -> None:
    eng = Engine()
    all_ents = list(eng.minions) + [eng.hero]
    print(len(all_ents), all_ents[0].atk, all_ents[1].atk)

    if len(eng.selected) == 1 and isinstance(eng.selected[0], Hero):
        h = eng.selected[0]
        print(h.name, h.base_atk)

    eng.launch(eng.minions[0])
    eng.resolve()
    eng.run_cards()
    print(",".join(eng.log), eng.minions[0].hp)

    # Exact-2-subclass else narrowing
    print(eng.describe_any(eng.minions[0]))

    # Polymorphic clamp & duck-method specialization
    ci: int = clamp(15, 0, 10)
    cf: float = clamp(1.5, 0.0, 1.0)
    a = Alpha(1)
    b = Beta(10)
    bp = eng.bump_both(a, b)
    print(ci, int(cf * 10), bp[0], bp[1])

    # Split tuple assign with None, bool/str return normalization, SoA list dict
    best_t, best_s = None, -1.0
    if best_t is None:
        best_t = eng.minions[0]
        best_s = 2.5
    gates = {{}}
    gates[(1, 2)] = ["iron", 3, (10, 20)]
    gates[(1, 2)][1] += 2
    g_sum = 0
    for k, info in gates.items():
        g_sum += info[1]
    print(int(best_s * 10), g_sum, eng.hit_status(True), eng.hit_status(False) == "")

    # JSON dataclass serde round-trip
    saved = save_note_override(NoteRec(7, "boss", ["fire", "fast"]))
    loaded = load_note_overrides()
    r = loaded[7]
    print(saved, r.number, r.name, ",".join(r.tags))

if __name__ == "__main__":
    main()
"""
    out = _run_win64(tmp_path, "s84_compat", src, compat=True)
    assert out == [
        "2 2 4",
        "mage 3",
        "imp:4,b=7,ping 3",
        "m:2",
        "10 10 3 15",
        "25 5 parried True",
        "True 7 boss fire,fast",
    ]
