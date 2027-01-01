"""Chiffrage d'un réseau d'échangeurs ENTIÈREMENT SPÉCIFIÉ, de topologie quelconque.

Un réseau publié se donne échangeur par échangeur : charge, températures d'entrée et de
sortie des deux côtés. Aucune superstructure n'est supposée : branches, échangeurs en
série dans une branche, sous-fractionnements (Toffolo 2009, « unconstrained topology »)
se chiffrent de la même façon. C'est l'outil qui permet de comparer des réseaux issus
de méthodes différentes sur LE MÊME modèle de coût — et de leur appliquer ensuite le
coût d'implantation (`layout.network_layout_cost` prend la même liste d'`Exchanger`).

Aire : ``A = Q / (U · LMTD)`` en LMTD EXACTE ; coût d'un échangeur
``fixe + coef · A^exposant`` par type (procédé, chauffeur, refroidisseur) ; coût annuel
total = annualisation · Σ coûts d'échangeurs + Σ coût unitaire · charge des utilités.

Contrôles (jamais silencieux) : approche minimale mesurée et comparée à ``dt_min`` ;
bilan de chaque courant procédé (somme des charges = FCp · |ΔT|) si les courants sont
fournis. Un écart lève `NetworkCheckError`.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Any, Iterable, Mapping

from .network import Exchanger


class NetworkCheckError(ValueError):
    """Réseau incohérent : approche négative, approche < ΔTmin, bilan d'un courant faux."""


def lmtd_exact(dt1: float, dt2: float) -> float:
    if dt1 <= 0 or dt2 <= 0:
        raise NetworkCheckError(f"approche non positive ({dt1:.3g}, {dt2:.3g}) : croisement de températures")
    if abs(dt1 - dt2) <= 1e-9 * max(dt1, dt2):
        return dt1
    return (dt1 - dt2) / math.log(dt1 / dt2)


@dataclass
class NetworkCost:
    tac: float
    capex_annual: float
    opex: float
    n_units: int
    areas: list[float]
    min_approach: float
    utility_loads: dict[str, float] = field(default_factory=dict)

    @property
    def total_area(self) -> float:
        return float(sum(self.areas))


def network_tac(
    exchangers: Iterable[Exchanger],
    *,
    u: Mapping[str, float],
    cost: Mapping[str, tuple[float, float, float]],
    utility_cost: Mapping[str, float],
    annual: float = 1.0,
    dt_min: float | None = None,
    streams: Mapping[str, float] | None = None,
    balance_tol: float = 1e-3,
) -> NetworkCost:
    """Coût annuel total d'un réseau entièrement spécifié.

    Parameters
    ----------
    exchangers
        Échangeurs (``kind`` = ``"process"``, ``"heater"`` ou ``"cooler"`` ; pour un
        refroidisseur, ``cold`` est l'utilité froide ; pour un chauffeur, ``hot`` est
        l'utilité chaude).
    u
        Coefficient global par type : ``{"process": 0.8, "heater": 1.2, "cooler": 0.8}``.
    cost
        ``{type: (fixe, coef, exposant)}`` du coût d'un échangeur.
    utility_cost
        Coût unitaire de chaque utilité, par nom.
    annual
        Facteur d'annualisation du coût d'investissement.
    dt_min
        Si fourni, toute approche inférieure (à 1e-6 près) lève `NetworkCheckError`.
    streams
        ``{nom: charge totale}`` des courants procédé : contrôle des bilans.
    """
    exs = list(exchangers)
    areas: list[float] = []
    capex = 0.0
    loads: dict[str, float] = {}
    approach = math.inf
    for e in exs:
        dt1, dt2 = e.hs_t_in - e.cs_t_out, e.hs_t_out - e.cs_t_in
        approach = min(approach, dt1, dt2)
        a = e.q_kW / (u[e.kind] * lmtd_exact(dt1, dt2))
        e.area_m2 = a
        areas.append(a)
        f, c, b = cost[e.kind]
        capex += f + c * a**b
        if e.kind == "heater":
            loads[e.hot] = loads.get(e.hot, 0.0) + e.q_kW
        elif e.kind == "cooler":
            loads[e.cold] = loads.get(e.cold, 0.0) + e.q_kW
    if dt_min is not None and approach < dt_min - 1e-6:
        raise NetworkCheckError(f"approche minimale {approach:.4g} < ΔTmin {dt_min}")
    if streams:
        for name, duty in streams.items():
            q = sum(e.q_kW for e in exs if name in (e.hot, e.cold))
            if abs(q - duty) > balance_tol * max(1.0, abs(duty)):
                raise NetworkCheckError(f"bilan de {name} : {q:.6g} échangés pour {duty:.6g}")
    opex = sum(utility_cost[n] * q for n, q in loads.items())
    return NetworkCost(
        tac=annual * capex + opex,
        capex_annual=annual * capex,
        opex=opex,
        n_units=len(exs),
        areas=areas,
        min_approach=approach,
        utility_loads=loads,
    )


def exchangers_from_records(records: Iterable[Mapping[str, Any]]) -> list[Exchanger]:
    """``[{"kind", "hot", "cold", "Q", "hot_in", "hot_out", "cold_in", "cold_out"}, ...]``."""
    return [
        Exchanger(
            r["kind"], r["hot"], r["cold"], float(r["Q"]), 0.0,
            float(r["hot_in"]), float(r["hot_out"]), float(r["cold_in"]), float(r["cold_out"]),
            stage=r.get("branch", "-"),
        )
        for r in records
    ]


#: Réseaux publiés embarqués (`HEN/cases/*.json`).
NETWORK_CASES = ("toffolo2009_4sp", "toffolo2009_6sp")


def published_network(name: str) -> tuple[list[Exchanger], dict[str, Any], dict[str, Any]]:
    """Réseau publié : ``(échangeurs, arguments de network_tac, valeurs publiées)``."""
    import json
    from importlib import resources

    from ThermodynamicCycles.References import cite

    if name not in NETWORK_CASES:
        raise ValueError(f"Réseau inconnu {name!r} : choisir parmi {', '.join(NETWORK_CASES)}")
    d = json.loads(resources.files(__package__).joinpath("cases", f"{name}.json").read_text(encoding="utf-8"))
    kw = {
        "u": d["u"],
        "cost": {k: tuple(v) for k, v in d["cost"].items()},
        "utility_cost": {n: u["cost"] for n, u in d["utilities"].items()},
        "annual": d["annualization_factor"],
        "dt_min": d["dt_min_K"],
        "streams": {n: v[2] * abs(v[0] - v[1]) for n, v in d["streams"].items()},
    }
    expected = dict(d["expected"])
    expected["citation"] = str(cite("toffolo_2009", note=expected.get("reference_table", "")))
    return exchangers_from_records(d["network"]), kw, expected


__all__ = ["NETWORK_CASES", "published_network", "NetworkCheckError", "NetworkCost", "exchangers_from_records", "lmtd_exact", "network_tac"]
