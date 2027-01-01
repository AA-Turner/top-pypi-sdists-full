# -*- coding: utf-8 -*-
"""Synthèse SÉQUENTIELLE tenant compte de l'implantation : un deuxième solveur, distinct
du GA de Yang et al. (2025), auquel le coût d'implantation s'applique aussi.

Démarche (ajout ESM du 12/12/2026) :

1. **Transbordement** de Papoulias & Grossmann (1983) (`transshipment`) pour chaque
   ΔTmin d'une liste (HRAT) : (P1) utilités minimales, (P2) appariements. Sans
   implantation, (P2) minimise le NOMBRE d'unités, comme l'article. Avec une
   implantation, chaque appariement (i, j) y est PONDÉRÉ par son coût annuel estimé :
   coût fixe de l'échangeur + coût d'implantation de sa ligne (`branch_layout_cost`)
   au débit thermique du plus petit des deux courants — les paires lointaines sont
   pénalisées dès la sélection des appariements.
2. **Réseau** : chaque sous-réseau de (P2) (séparés par les pincements, du plus chaud
   au plus froid) devient un ÉTAGE d'une superstructure SWS (Yee & Grossmann 1990) ; un
   appariement procédé y est un échangeur, un appariement avec une utilité un
   chauffeur/refroidisseur intermédiaire. Le NLP (`solve_inner_nlp`) règle débits,
   fractionnements et températures au vrai coût.
3. **Chiffrage exact** : TAC du NLP (aires de Chen corrigées en LMTD exacte) +
   coût d'implantation EXACT (`network_layout_cost`) ; ``reoptimize=True`` réoptimise
   ensuite les débits avec l'implantation DANS le NLP (`reoptimize_flows`).

Le meilleur des ΔTmin essayés est rendu ; chaque essai est publié dans
``result.search`` (rien n'est écarté sans trace).

Limites déclarées : l'estimation du coût de ligne dans (P2) prend le plus petit débit
thermique de la paire (borne basse) ; un appariement présent dans plusieurs sous-réseaux
y donne autant d'échangeurs (fidèle à (P2)) ; le SWS ajoute en outre ses utilités
extrêmes, que le NLP met à zéro si elles sont inutiles.
"""

from __future__ import annotations

from typing import Any, Iterable

from .layout import PlantLayout, branch_layout_cost, network_layout_cost
from .network import Exchanger
from .transshipment import (cold_utility, hot_utility, process_stream, transshipment,
                            transshipment_cost_milp)
from .yang_hybrid import Topology, solve_inner_nlp
from .timing import timed


def _pair_weight(case: Any, layout: PlantLayout | None, hot: str, cold: str) -> float:
    """Coût annuel estimé d'un appariement pour (P2) [USD/an]."""
    cost = case.cost
    fixed = cost["annual"] * cost["fixed_cost"]
    if layout is None:
        return 1.0
    ex = _fake_exchanger(case, hot, cold)
    if ex is None:  # utilité-utilité : sans objet
        return fixed + 1.0
    return fixed + 1.0 + branch_layout_cost(ex, layout).total_annual


def _pipe_dp_budgets(case: Any, layout: PlantLayout | None) -> dict | None:
    """``pair_budgets`` de (P2) : perte de charge de ligne cumulée par courant sous son
    admissible (``stream_line_data[nom]["max_dp_pipe_pa"]``, Souza et al. 2016 Table 14) :
    ``Σ FF · L1(appariement) · y ≤ ΔP_max``. ``None`` sans limite déclarée."""
    if layout is None or layout.piping.cost_model != "souza2016":
        return None
    from .layout import _pair_distance

    data = layout.piping.stream_line_data
    hots = [s.name for s in case.hot] + [u.name for u in case.hot_utilities]
    colds = [s.name for s in case.cold] + [u.name for u in case.cold_utilities]
    out = {}
    for name, d in data.items():
        if d.get("max_dp_pipe_pa") is None:
            continue
        coefs = {}
        for h in hots:
            for c in colds:
                if name in (h, c):
                    ex = _fake_exchanger(case, h, c)
                    if ex is not None:
                        coefs[(h, c)] = d["ff_pa_per_m"] * _pair_distance(layout, ex)[0]
        out[name] = (float(d["max_dp_pipe_pa"]), coefs)
    return out or None


def _fake_exchanger(case: Any, hot: str, cold: str) -> Exchanger | None:
    H = {s.name: s for s in case.hot}
    C = {s.name: s for s in case.cold}
    HU = {u.name: u for u in case.hot_utilities}
    CU = {u.name: u for u in case.cold_utilities}
    if hot in H and cold in C:
        mcp = min(H[hot].mcp, C[cold].mcp)
        ex = Exchanger("process", hot, cold, mcp * 10.0, 0.0, H[hot].t_in, H[hot].t_in - 10.0,
                       C[cold].t_in, C[cold].t_in + 10.0, stage=0)
    elif hot in HU and cold in C:
        mcp = C[cold].mcp
        ex = Exchanger("heater", hot, cold, mcp * 10.0, 0.0, HU[hot].t_in, HU[hot].t_out,
                       C[cold].t_out - 10.0, C[cold].t_out, stage="ext")
    elif hot in H and cold in CU:
        mcp = H[hot].mcp
        ex = Exchanger("cooler", hot, cold, mcp * 10.0, 0.0, H[hot].t_out + 10.0, H[hot].t_out,
                       CU[cold].t_in, CU[cold].t_out, stage="ext")
    else:  # utilité-utilité : sans objet
        return None
    return ex


def _streams(case: Any) -> list:
    out = [process_stream(s.name, s.t_in, s.t_out, s.mcp) for s in (*case.hot, *case.cold)]
    out += [hot_utility(u.name, u.t_in, u.t_out, cost=u.unit_cost) for u in case.hot_utilities]
    out += [cold_utility(u.name, u.t_in, u.t_out, cost=u.unit_cost) for u in case.cold_utilities]
    return out


@timed
def solve_sequential(
    case: Any,
    layout: PlantLayout | None = None,
    *,
    hrat: Iterable[float] = (5.0, 10.0, 15.0, 20.0),
    reoptimize: bool = False,
    max_iter: int = 5000,
    milp: str = "p1p2",
) -> Any:
    """Synthèse séquentielle (transbordement + NLP), avec ou sans implantation.

    Parameters
    ----------
    case
        `HenCase` (`load_case`, `case_from_dataframe`).
    layout
        Implantation : si fournie, (P2) pénalise les appariements par leur coût de ligne
        et le coût total publié inclut l'implantation EXACTE.
    hrat
        ΔTmin essayés pour (P1)/(P2) (le NLP garde ensuite l'EMAT du cas).
    reoptimize
        Réoptimiser débits et charges avec l'implantation dans le NLP (`reoptimize_flows`).
    milp
        ``"p1p2"`` (défaut) : Papoulias & Grossmann, utilités fixées au minimum par (P1)
        puis (P2) par sous-réseau ; ``"cost"`` : un seul MILP à utilités LIBRES
        (`transshipment_cost_milp`) qui arbitre énergie, coût fixe des appareils et coût
        de ligne (ajout du 12/12/2026). Des pertes de charge de ligne admissibles
        (``max_dp_pipe_pa``) imposent ``"cost"``.

    Returns
    -------
    HenResult
        Meilleur réseau (``method="sequential"``) ; ``search`` détaille chaque ΔTmin.
    """
    from .api import _wrap, reoptimize_flows

    procs = {s.name for s in (*case.hot, *case.cold)}
    streams = _streams(case)
    weights = None
    budgets = None
    if layout is not None:
        hots = [s.name for s in case.hot] + [u.name for u in case.hot_utilities]
        colds = [s.name for s in case.cold] + [u.name for u in case.cold_utilities]
        weights = {(h, c): _pair_weight(case, layout, h, c) for h in hots for c in colds}
    budgets = _pipe_dp_budgets(case, layout)
    if milp not in ("p1p2", "cost"):
        raise ValueError(f"solve_sequential : milp={milp!r} inconnu ('p1p2' ou 'cost')")
    free = milp == "cost" or bool(budgets)
    if free and weights is None:
        fixed = case.cost["annual"] * case.cost["fixed_cost"]
        hots = [s.name for s in case.hot] + [u.name for u in case.hot_utilities]
        colds = [s.name for s in case.cold] + [u.name for u in case.cold_utilities]
        weights = {(h, c): fixed + 1.0 for h in hots for c in colds}
    search: list[dict[str, Any]] = []
    best: Any = None
    for dt in hrat:
        entry: dict[str, Any] = {"hrat": float(dt), "milp": "cost" if free else "p1p2"}
        try:
            if free:
                # lignes limitées par la perte de charge : les utilités ne peuvent plus être
                # fixées à leur minimum -> MILP unique à utilités libres (coûts annuels).
                w = weights if weights is not None else {}
                ts = transshipment_cost_milp(streams, float(dt), weights=w, pair_budgets=budgets)
            else:
                ts = transshipment(streams, float(dt), weights=weights)
        except RuntimeError as e:
            entry.update(status=f"failed: transbordement ({e})")
            search.append(entry)
            continue
        hu = {u.name for u in case.hot_utilities}
        cu = {u.name for u in case.cold_utilities}
        n_sub = 1 + max((m["subnetwork"] for m in ts.matches), default=0)
        proc, heat, cool = set(), set(), set()
        for m in ts.matches:
            k = int(m["subnetwork"]) + 1  # sous-réseaux du plus chaud au plus froid
            if m["hot"] in procs and m["cold"] in procs:
                proc.add((m["hot"], m["cold"], k))
            elif m["hot"] in hu and m["cold"] in procs:
                heat.add((m["hot"], m["cold"], k))
            elif m["hot"] in procs and m["cold"] in cu:
                cool.add((m["cold"], m["hot"], k))
        if free:
            # Une utilité à l'extrémité chaude (chauffeur) ou froide (refroidisseur) d'un
            # courant est confiée à l'utilité EXTRÊME de la superstructure : sinon le NLP
            # répartit la charge entre deux appareils (deux lignes, perte de charge doublée).
            for (u, j, k) in sorted(heat):
                if all(k <= kk for (_, jj, kk) in proc if jj == j):
                    heat.discard((u, j, k))
            for (u, i, k) in sorted(cool):
                if all(k >= kk for (ii, _, kk) in proc if ii == i):
                    cool.discard((u, i, k))
        entry.update(matches=[(m["hot"], m["cold"], int(m["subnetwork"]) + 1, round(m["Q"], 3))
                              for m in ts.matches],
                     utility_cost_p1=ts.utility_cost, n_stages=n_sub)
        if not proc:
            entry.update(status="failed: aucun appariement procédé")
            search.append(entry)
            continue
        topo = Topology(proc=frozenset(proc), heat=frozenset(heat), cool=frozenset(cool))
        r = solve_inner_nlp(case.hot, case.cold, case.hot_utilities, case.cold_utilities, n_sub,
                            topo, max_iter=max_iter, **case.cost)
        if r.tac is None:
            entry.update(status=f"failed: NLP ({r.status})")
            search.append(entry)
            continue
        if layout is not None:
            rep = network_layout_cost(r.exchangers, layout)
            r.layout_annual, r.layout_breakdown = rep.total_annual, rep.summary()
            if rep.dp_violations:
                entry.update(status="infeasible: perte de charge de ligne",
                             dp_violations={k: list(v) for k, v in rep.dp_violations.items()},
                             total=r.tac + r.layout_annual)
                search.append(entry)
                continue
        res = _wrap("sequential", r, case)
        if reoptimize and layout is not None:
            res = reoptimize_flows(case, res, layout, n_stages=n_sub, max_iter=max_iter)
        entry.update(status="solved", tac=res.tac, tac_exact=res.tac_exact,
                     layout_annual=res.layout_annual, total=res.tac_with_layout,
                     n_units=res.n_units)
        search.append(entry)
        if best is None or res.tac_with_layout < best.tac_with_layout:
            best = res
    if best is None:
        from .api import HenResult

        return HenResult(method="sequential", status="no_feasible", tac=None, tac_exact=None,
                         exchangers=[], utility_loads={}, total_area=0.0, total_area_exact=0.0,
                         n_splits=0, case_name=case.name, search=search)
    best.search = search
    return best


__all__ = ["solve_sequential"]
