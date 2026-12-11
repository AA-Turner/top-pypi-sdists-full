import numpy as np

__all__ = ["read_colorant_table"]

def read_colorant_table(body: bytes, pcs: str, *, legacy: bool = False) -> list[tuple[str, np.ndarray]]: ...
