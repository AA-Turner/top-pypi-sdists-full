# -*- coding: utf-8 -*-
"""Réseau de la méthode graphique (méthode du pincement) converti en topologie à étages,
pour amorcer l'algorithme génétique (C13, 15/12/2026)."""
from __future__ import annotations

from typing import Any

from .yang_hybrid import Topology


def graphical_topology(case: Any, n_stages: int | None = None) -> Topology:
    """Topologie seule (voir `graphical_start_loads` pour les charges)."""
    return Topology(proc=frozenset(graphical_start_loads(case, n_stages)))


def graphical_start_loads(case: Any, n_stages: int | None = None) -> dict[tuple[str, str, int], float]:
    """Charges (kW) des appariements procédé de ``Object.graphical_hen_design(split_streams=True)``
    rangés en étages (1 = extrémité chaude) : ``{(chaud, froid, étage): kW}``, point de départ
    d'IPOPT (``ipopt_start="published"``) avec la topologie correspondante.

    Deux échangeurs d'un même courant se suivent quand leurs plages de température se
    suivent (étages différents) et sont en parallèle quand elles se recouvrent. Au-delà de
    ``n_stages`` niveaux, les niveaux voisins sont regroupés : c'est une AMORCE, le NLP
    recalcule débits et charges, et rien ne garantit la même récupération.
    """
    from PinchAnalysis.PinchAnalysis import Object

    from .api import case_to_dataframe

    ns = int(n_stages) if n_stages else max(len(case.hot), len(case.cold))
    obj = Object(case_to_dataframe(case))
    obj.graphical_hen_design(split_streams=True)
    df = obj.df_exchangers
    if df is None or df.empty:
        return {}
    ex = [(str(r.HS_name), str(r.CS_name), float(r.HS_Ti), float(r.HS_To), float(r.CS_Ti), float(r.CS_To), float(r.HeatExchanged))
          for r in df.itertuples() if float(r.HeatExchanged) > 0.5]
    ex.sort(key=lambda e: (-(e[2] + e[3] + e[4] + e[5]), e[0], e[1]))  # du plus chaud au plus froid
    tol = 1e-3
    niveau: list[int] = []
    for n, b in enumerate(ex):
        avant = [niveau[m] for m, a in enumerate(ex[:n])
                 if (a[0] == b[0] and a[3] >= b[2] - tol) or (a[1] == b[1] and a[4] >= b[5] - tol)]
        niveau.append(1 + max(avant, default=0))
    total = max(niveau, default=1)
    etage = (lambda k: k) if total <= ns else (lambda k: 1 + (k - 1) * ns // total)
    charges: dict[tuple[str, str, int], float] = {}
    for (h, c, *_), k, q in zip(ex, niveau, (e[6] for e in ex)):
        cle = (h, c, etage(k))
        charges[cle] = charges.get(cle, 0.0) + q
    return charges


def graphical_candidate(case: Any, n_stages: int | None = None, **kwargs: Any) -> Any:
    """Réseau graphique évalué par le NLP de Yang : topologie et charges de
    `graphical_start_loads` (départ d'IPOPT), utilité d'extrémité retirée des courants que
    le réseau graphique solde entièrement (sa contrainte d'approche, active même à charge
    nulle, interdirait la récupération ; C13). ``None`` si la méthode graphique ne rend
    aucun échangeur. ``kwargs`` : ``layout``, ``max_iter``, ``substream_bounds``.
    """
    from .api import solve_yang2025

    charges = graphical_start_loads(case, n_stages)
    if not charges:
        return None
    echange: dict[str, float] = {}
    for (h, c, _), q in charges.items():
        echange[h] = echange.get(h, 0.0) + q
        echange[c] = echange.get(c, 0.0) + q
    solde = {s.name: None for s in (*case.hot, *case.cold)
             if abs(echange.get(s.name, 0.0) - s.mcp * abs(s.t_in - s.t_out)) <= 0.5}
    return solve_yang2025(case, n_stages, topology=list(charges), start_loads=charges,
                          ipopt_start="published", extreme_utility=solde or None, **kwargs)
