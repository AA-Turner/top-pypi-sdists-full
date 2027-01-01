# -*- coding: utf-8 -*-
"""Indicateurs énergie et CO₂ d'un réseau HEN résolu (boucle de correction C7, 13/12/2026).

Le comité de lecture (Energy Conversion and Management) demande, à côté du coût, ce que
le réseau change en énergie : utilités consommées, chaleur récupérée, électricité de
pompage des lignes, déperditions, émissions. Tout est DÉDUIT de ce que le solveur a déjà
calculé — aucune nouvelle physique :

* charges d'utilités ``HenResult.utility_loads`` [kW] et échangeurs de procédé ;
* pompage et déperditions : résumé d'implantation ``HenResult.layout_breakdown``
  (`network_layout_cost`), ou recalculé si ``layout`` est fourni ;
* énergie annuelle = puissance × heures de fonctionnement.

Aucune valeur par défaut sans source (invariant n°1) : les heures viennent de
l'implantation (``PipingCostParams.operating_hours``, celles qui chiffrent déjà le
pompage) ou de l'appelant ; les facteurs d'émission sont TOUJOURS donnés par
l'appelant (kg CO₂/kWh par utilité, et pour l'électricité). Un facteur manquant laisse
les émissions à ``None`` et nomme l'utilité concernée, au lieu de compter zéro.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any

__all__ = ["EnergyIndicators", "energy_indicators"]


@dataclass
class EnergyIndicators:
    """Bilan annuel d'un réseau résolu. Énergies en MWh/an, émissions en t CO₂/an."""

    hours_per_year: float
    hot_utility_MWh: dict[str, float]
    cold_utility_MWh: dict[str, float]
    recovered_MWh: float
    pumping_MWh_el: float
    heat_loss_MWh: float
    co2_t: float | None
    co2_by_source_t: dict[str, float] = field(default_factory=dict)
    co2_missing_factors: list[str] = field(default_factory=list)
    hours_source: str = ""

    @property
    def hot_utility_total_MWh(self) -> float:
        return sum(self.hot_utility_MWh.values())

    @property
    def cold_utility_total_MWh(self) -> float:
        return sum(self.cold_utility_MWh.values())

    def as_dict(self) -> dict[str, Any]:
        d = asdict(self)
        d["hot_utility_total_MWh"] = self.hot_utility_total_MWh
        d["cold_utility_total_MWh"] = self.cold_utility_total_MWh
        return d


def energy_indicators(
    result: Any,
    case: Any = None,
    *,
    hours_per_year: float | None = None,
    layout: Any = None,
    co2_kg_per_kWh: dict[str, float] | None = None,
    elec_co2_kg_per_kWh: float | None = None,
) -> EnergyIndicators:
    """Indicateurs énergie et CO₂ d'un `HenResult` (ou de tout objet qui porte
    ``exchangers``, ``utility_loads`` et ``layout_breakdown``).

    Parameters
    ----------
    result
        Résultat d'un solveur HEN (`solve_yang2025`, `solve_layout_aware`,
        `published_network_tac`…).
    case
        Cas (`HenCase` ou nom) : sépare utilités chaudes et froides. Défaut : le cas
        nommé par ``result.case_name``.
    hours_per_year
        Heures de fonctionnement [h/an]. Défaut : ``layout.piping.operating_hours``
        (les heures qui chiffrent déjà le pompage). Sans implantation ni valeur :
        refusé (``ValueError``), pas de valeur inventée.
    layout
        Implantation (`PlantLayout`) : recalcule pompage et déperditions par
        `network_layout_cost`. Sans elle, ``result.layout_breakdown`` est lu (vide si
        le réseau a été résolu sans implantation : pompage et déperditions nuls,
        écrits comme tels).
    co2_kg_per_kWh
        Facteur d'émission par utilité, en kg CO₂ par kWh d'utilité (ex. vapeur
        produite par une chaudière gaz). Donnée de l'appelant, sourcée par lui.
    elec_co2_kg_per_kWh
        Facteur d'émission de l'électricité de pompage [kg CO₂/kWh].

    Exemple ::

        >>> r = HEN.published_network_tac("souza2016_4sp")
        >>> ind = HEN.energy_indicators(r, hours_per_year=8000,
        ...                             co2_kg_per_kWh={"HU": 0.227, "CU": 0.0})
        >>> round(ind.hot_utility_total_MWh)        # 2 700 kW × 8 000 h
        21600
    """
    from .api import load_case

    if case is None:
        case = result.case_name
    if isinstance(case, str):
        case = load_case(case)
    report = None
    if layout is not None:
        from .layout import network_layout_cost

        report = network_layout_cost(result.exchangers, layout)
    if hours_per_year is None:
        if layout is None:
            raise ValueError("energy_indicators : donner hours_per_year ou une implantation "
                             "(layout.piping.operating_hours) — aucune valeur par défaut")
        hours_per_year = float(layout.piping.operating_hours)
        hours_source = "layout.piping.operating_hours"
    else:
        hours_source = "appelant"
    h = float(hours_per_year)
    if h <= 0:
        raise ValueError("energy_indicators : hours_per_year doit être > 0")

    hot_names = {u.name for u in case.hot_utilities}
    cold_names = {u.name for u in case.cold_utilities}
    loads = dict(result.utility_loads)
    unknown = sorted(set(loads) - hot_names - cold_names)
    if unknown:
        raise ValueError(f"energy_indicators : utilités inconnues du cas {case.name!r} : {unknown}")
    hot = {k: v * h / 1000.0 for k, v in loads.items() if k in hot_names}
    cold = {k: v * h / 1000.0 for k, v in loads.items() if k in cold_names}
    recovered = sum(e.q_kW for e in result.exchangers if e.kind == "process") * h / 1000.0

    if report is not None:
        pump_kw = report.pump_total_kW
        loss_kw = report.heat_loss_hot_kW + report.heat_loss_cold_kW
    else:
        b = dict(getattr(result, "layout_breakdown", {}) or {})
        pump_kw = float(b.get("pump_kW", 0.0))
        loss_kw = float(b.get("heat_loss_hot_kW", 0.0)) + float(b.get("heat_loss_cold_kW", 0.0))
    pumping = pump_kw * h / 1000.0

    factors = dict(co2_kg_per_kWh or {})
    by_source: dict[str, float] = {}
    missing: list[str] = []
    for name, mwh in {**hot, **cold}.items():
        if mwh <= 0:
            continue
        if name in factors:
            by_source[name] = mwh * factors[name]  # MWh × kg/kWh = t
        else:
            missing.append(name)
    if pumping > 0:
        if elec_co2_kg_per_kWh is None:
            missing.append("electricite_pompage")
        else:
            by_source["electricite_pompage"] = pumping * elec_co2_kg_per_kWh
    co2 = None if missing else sum(by_source.values())
    return EnergyIndicators(
        hours_per_year=h, hot_utility_MWh=hot, cold_utility_MWh=cold, recovered_MWh=recovered,
        pumping_MWh_el=pumping, heat_loss_MWh=loss_kw * h / 1000.0, co2_t=co2,
        co2_by_source_t=by_source, co2_missing_factors=missing, hours_source=hours_source)
