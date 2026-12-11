import numpy as np
from collections.abc import Mapping, Sequence
from typing import Any

INKS: tuple[str, str, str, str, str, str, str, str, str]

def neugebauer_primaries(primaries: Mapping[str, Sequence[float]]) -> tuple[np.ndarray, np.ndarray]: ...

class PressModel:
    n: Any
    tvi: Any

    def __init__(
        self,
        primaries: Mapping[str, Sequence[float]],
        tvi: Sequence[float],
        yule_nielsen: float,
        tac: float,
        gcr: float,
        black_start: float,
        black_max: float,
    ) -> None: ...
    def reflectance(self, ink: np.ndarray) -> np.ndarray: ...
    def lab(self, ink: np.ndarray) -> np.ndarray: ...
    def k_for_lightness(self, lightness: np.ndarray) -> np.ndarray: ...
    def separate(self, lab: np.ndarray) -> np.ndarray: ...

def solve3(a: np.ndarray, b: np.ndarray) -> np.ndarray: ...
def project(x: np.ndarray, limit: np.ndarray) -> np.ndarray: ...
