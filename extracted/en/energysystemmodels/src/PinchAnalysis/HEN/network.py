"""Réseau d'échangeurs (HEN) : structure + export DataFrame (façon df_exchangers).

Capacité par défaut du projet de résolution : tout solveur HEN produit une liste
d'``Exchanger`` ; ``network_to_dataframe`` la rend en DataFrame trié par charge,
au même format que la méthode graphique pinch (``df_exchangers``).
pandas est optionnel (extra ``[df]``), importé en lazy.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, Any

from .errors import MissingOptionalDependencyError

if TYPE_CHECKING:
    import pandas as pd  # type: ignore[import-untyped]


@dataclass
class Exchanger:
    """Un échangeur retenu dans le réseau (process / heater / cooler)."""

    kind: str  # "process" | "heater" | "cooler"
    hot: str  # nom du courant/utilité chaud
    cold: str  # nom du courant/utilité froid
    q_kW: float
    area_m2: float
    hs_t_in: float
    hs_t_out: float
    cs_t_in: float
    cs_t_out: float
    stage: object = "-"


def network_to_dataframe(exchangers: list[Exchanger], min_duty_kW: float = 0.5) -> pd.DataFrame:
    """Réseau d'échangeurs en DataFrame trié par charge décroissante (façon df_exchangers).

    Filtre les échangeurs sous ``min_duty_kW`` (matchs inactifs), comme la méthode graphique.
    """
    try:
        import pandas as pd
    except ImportError as e:
        raise MissingOptionalDependencyError(
            "pandas requis pour le DataFrame réseau : pip install pandas"
        ) from e

    rows: list[dict[str, Any]] = [
        {
            "type": e.kind,
            "HS": e.hot,
            "CS": e.cold,
            "stage": e.stage,
            "HS_Ti": round(e.hs_t_in, 1),
            "HS_To": round(e.hs_t_out, 1),
            "CS_Ti": round(e.cs_t_in, 1),
            "CS_To": round(e.cs_t_out, 1),
            "Q_kW": round(e.q_kW, 1),
            "Area_m2": round(e.area_m2, 2),
        }
        for e in exchangers
        if e.q_kW > min_duty_kW
    ]
    df = pd.DataFrame(rows)
    if not df.empty:
        df = df.sort_values("Q_kW", ascending=False).reset_index(drop=True)
    return df
