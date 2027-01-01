"""Modèle de transbordement de Papoulias & Grossmann (1983), partie II.

S. A. Papoulias, I. E. Grossmann, *A structural optimization approach in process
synthesis — II. Heat recovery networks*, Comput. Chem. Eng. 7(6):707-721, 1983
(clé de registre ``papoulias_grossmann_1983``).

Synthèse SÉQUENTIELLE en deux programmes mathématiques :

(P1)/(RP1)  programme LINÉAIRE : coût minimal d'utilités. La chaleur des courants chauds
            descend en cascade d'intervalle de température en intervalle (« transbordement »).
            Sous forme ÉTENDUE (une variable ``Q[i, j, k]`` par paire et par intervalle),
            ce qui permet d'INTERDIRE des appariements (RP1, « restricted matches »).
(P2)        programme LINÉAIRE EN NOMBRES ENTIERS : nombre minimal d'unités, utilités
            fixées à l'optimum de (P1), une variable binaire ``y[i, j]`` par paire et par
            sous-réseau (les sous-réseaux sont séparés par les pincements).

Résolution : `scipy.optimize.linprog` et `scipy.optimize.milp` (HiGHS) — pur Python,
aucun solveur commercial (l'article utilisait LINDO).

Convention de températures : intervalles en températures DÉCALÉES, ``T* = T - ΔTmin/2``
(chauds) et ``T* = T + ΔTmin/2`` (froids), comme `PinchAnalysis.Object`.

⚠️ Choix déclaré pour les UTILITÉS : une utilité chaude fournit sa chaleur à partir de
sa température d'ENTRÉE décalée, une utilité froide l'absorbe à partir de sa température
d'ENTRÉE décalée (elle reçoit tout ce qui cascade au-dessus). Pour une utilité non
isotherme, c'est la position la plus favorable ; l'article ne précise pas la sienne. Les
valeurs publiées (utilités minimales, nombre d'unités) n'en dépendent pas sur les quatre
problèmes reproduits (`test_papoulias_grossmann_1983.py`).

Le résultat de (P2) est un ensemble d'APPARIEMENTS et de charges, pas une topologie
complète : c'est ainsi que l'article le présente (le réseau en découle ensuite).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Iterable, Mapping, Sequence

import numpy as np

#: Tolérance numérique sur les charges [unité de chaleur du problème].
TOL = 1e-6


@dataclass(frozen=True)
class TStream:
    """Courant procédé ou utilité du modèle de transbordement.

    ``fcp`` : débit de capacité thermique (kW/K, ou Btu/(h·°F)…) ; pour une utilité,
    il est sans objet (charge VARIABLE) et ``cost`` est son coût unitaire.
    """

    name: str
    t_in: float
    t_out: float
    fcp: float = 0.0
    utility: bool = False
    cost: float = 1.0

    @property
    def is_hot(self) -> bool:
        return self.t_in > self.t_out if not self.utility else self._hot_utility

    _hot_utility: bool = False


def hot_utility(name: str, t_in: float, t_out: float | None = None, cost: float = 1.0) -> TStream:
    return TStream(name, float(t_in), float(t_in if t_out is None else t_out), 0.0, True, float(cost), True)


def cold_utility(name: str, t_in: float, t_out: float | None = None, cost: float = 1.0) -> TStream:
    return TStream(name, float(t_in), float(t_in if t_out is None else t_out), 0.0, True, float(cost), False)


def process_stream(name: str, t_in: float, t_out: float, fcp: float) -> TStream:
    if fcp <= 0:
        raise ValueError(f"{name!r} : FCp doit être > 0")
    if t_in == t_out:
        raise ValueError(f"{name!r} : courant isotherme non pris en charge")
    return TStream(name, float(t_in), float(t_out), float(fcp))


@dataclass
class TransshipmentResult:
    """Résultat de (P1)/(RP1) puis (P2)."""

    utilities: dict[str, float]
    """Charge de chaque utilité à l'optimum de (P1)/(RP1)."""
    utility_cost: float
    pinches: list[float]
    """Températures DÉCALÉES des pincements (frontières où aucune chaleur ne passe)."""
    matches: list[dict[str, Any]] = field(default_factory=list)
    """Appariements de (P2) : ``{"hot", "cold", "subnetwork", "Q"}``."""
    n_units: int | None = None
    status: str = ""

    @property
    def hot_utility_total(self) -> float:
        return sum(q for n, q in self.utilities.items() if n in self._hot_names)

    @property
    def cold_utility_total(self) -> float:
        return sum(q for n, q in self.utilities.items() if n not in self._hot_names)

    _hot_names: frozenset = frozenset()

    def plot(self, **kwargs: Any) -> Any:
        """Appariements par sous-réseau (`PinchAnalysis.HEN.plot.plot_matches`) ; rend une
        ``matplotlib.figure.Figure``. Pas de schéma en grille : (P2) ne fixe ni étage ni
        température d'échangeur."""
        from .plot import plot_matches

        return plot_matches(self, **kwargs)

    @property
    def df_matches(self) -> Any:
        import pandas as pd

        return pd.DataFrame(self.matches)


class _Model:
    """Intervalles, offres et demandes du problème (forme étendue)."""

    def __init__(self, streams: Sequence[TStream], dt_min: float):
        self.dt = float(dt_min)
        self.hot = [s for s in streams if s.is_hot]
        self.cold = [s for s in streams if not s.is_hot]
        if not self.hot or not self.cold:
            raise ValueError("Il faut au moins une source et un puits de chaleur")
        h = self.dt / 2.0
        pts = set()
        for s in self.hot:
            pts.update((s.t_in - h, s.t_out - h))
        for s in self.cold:
            pts.update((s.t_in + h, s.t_out + h))
        self.bounds = sorted(pts, reverse=True)  # frontières décalées, du haut vers le bas
        self.K = len(self.bounds) - 1
        # Offre fixe des chauds procédé et demande fixe des froids procédé par intervalle.
        self.supply = np.zeros((len(self.hot), self.K))
        self.demand = np.zeros((len(self.cold), self.K))
        for i, s in enumerate(self.hot):
            top, bot = s.t_in - h, s.t_out - h
            for k in range(self.K):
                if s.utility:
                    continue
                self.supply[i, k] = s.fcp * self._overlap(top, bot, k)
        for j, s in enumerate(self.cold):
            top, bot = s.t_out + h, s.t_in + h
            for k in range(self.K):
                if s.utility:
                    continue
                self.demand[j, k] = s.fcp * self._overlap(top, bot, k)
        # Intervalle d'entrée des utilités (voir docstring du module).
        self.hu_k = {i: self._interval_below(s.t_in - h) for i, s in enumerate(self.hot) if s.utility}
        self.cu_k = {j: self._interval_above(s.t_in + h) for j, s in enumerate(self.cold) if s.utility}

    def _overlap(self, top: float, bot: float, k: int) -> float:
        hi, lo = self.bounds[k], self.bounds[k + 1]
        return max(0.0, min(top, hi) - max(bot, lo))

    def _interval_below(self, t: float) -> int:
        for k in range(self.K):
            if self.bounds[k] <= t + 1e-12 and self.bounds[k + 1] < t:
                return k
        return self.K - 1

    def _interval_above(self, t: float) -> int:
        for k in reversed(range(self.K)):
            if self.bounds[k + 1] >= t - 1e-12:
                return k
        return 0

    def can_deliver(self, i: int, k: int) -> bool:
        """Le chaud i dispose-t-il de chaleur dans l'intervalle k (cascade comprise) ?"""
        if i in self.hu_k:
            return k >= self.hu_k[i]
        return bool(self.supply[i, : k + 1].sum() > TOL)

    def can_receive(self, j: int, k: int) -> bool:
        if j in self.cu_k:
            return k == self.cu_k[j]
        return bool(self.demand[j, k] > TOL)


def _build_lp(m: _Model, forbidden: set[tuple[str, str]], bounds_k: tuple[int, int] | None = None):
    """Variables : Q[i,j,k] admissibles, R[i,k] (k = 0..K-2, cascade sous k), U[n] utilités."""
    k0, k1 = (0, m.K) if bounds_k is None else bounds_k
    qv = [
        (i, j, k)
        for i in range(len(m.hot))
        for j in range(len(m.cold))
        for k in range(k0, k1)
        if (m.hot[i].name, m.cold[j].name) not in forbidden and m.can_deliver(i, k) and m.can_receive(j, k)
    ]
    rv = [(i, k) for i in range(len(m.hot)) for k in range(k0, k1 - 1)]
    uv = [("h", i) for i in m.hu_k] + [("c", j) for j in m.cu_k]
    nq, nr = len(qv), len(rv)
    idx_q = {v: n for n, v in enumerate(qv)}
    idx_r = {v: nq + n for n, v in enumerate(rv)}
    idx_u = {v: nq + nr + n for n, v in enumerate(uv)}
    rows, rhs = [], []
    nv = nq + nr + len(uv)
    # Bilan du chaud i dans l'intervalle k : R_ik - R_i,k-1 + Σ_j Q_ijk = offre (+ U si utilité)
    for i in range(len(m.hot)):
        for k in range(k0, k1):
            a = np.zeros(nv)
            if (i, k) in idx_r:
                a[idx_r[(i, k)]] += 1.0
            if (i, k - 1) in idx_r:
                a[idx_r[(i, k - 1)]] -= 1.0
            for j in range(len(m.cold)):
                if (i, j, k) in idx_q:
                    a[idx_q[(i, j, k)]] += 1.0
            b = m.supply[i, k]
            if i in m.hu_k and k == m.hu_k[i]:
                a[idx_u[("h", i)]] -= 1.0
            rows.append(a)
            rhs.append(b)
    # Bilan du froid j dans l'intervalle k : Σ_i Q_ijk = demande (+ U si utilité)
    for j in range(len(m.cold)):
        for k in range(k0, k1):
            a = np.zeros(nv)
            for i in range(len(m.hot)):
                if (i, j, k) in idx_q:
                    a[idx_q[(i, j, k)]] += 1.0
            b = m.demand[j, k]
            if j in m.cu_k and k == m.cu_k[j]:
                a[idx_u[("c", j)]] -= 1.0
            rows.append(a)
            rhs.append(b)
    return qv, rv, uv, idx_q, idx_r, idx_u, np.array(rows), np.array(rhs), nv


def transshipment(
    streams: Iterable[TStream],
    dt_min: float,
    *,
    forbidden: Iterable[tuple[str, str]] = (),
    weights: Mapping[tuple[str, str], float] | None = None,
    min_units: bool = True,
    pair_budgets: Mapping[str, tuple[float, Mapping[tuple[str, str], float]]] | None = None,
) -> TransshipmentResult:
    """Résout (P1) ou (RP1), puis (P2) si ``min_units``.

    Parameters
    ----------
    streams
        Courants procédé (`process_stream`) et utilités (`hot_utility`, `cold_utility`).
    dt_min
        Écart minimal de température en tout point du réseau.
    forbidden
        Appariements interdits ``(chaud, froid)`` — modèle restreint (RP1).
    weights
        Poids des appariements dans l'objectif de (P2) (appariements préférés,
        Annexe de l'article) ; 1 par défaut.
    pair_budgets
        Contraintes de ressource sur les appariements (ajout ESM du 12/12/2026) :
        ``{nom: (limite, {(chaud, froid): coefficient})}`` impose
        ``Σ coefficient · y(chaud, froid, sous-réseau) ≤ limite`` sur TOUS les sous-réseaux
        à la fois (ex. longueur de ligne cumulée d'un courant sous sa perte de charge
        admissible, Souza et al. 2016 Table 14). Les sous-réseaux sont alors résolus dans
        UN seul MILP couplé. ``None`` (défaut) : inchangé, un MILP par sous-réseau.
    """
    from scipy.optimize import Bounds, LinearConstraint, linprog, milp

    streams = list(streams)
    m = _Model(streams, dt_min)
    forb = {(str(a), str(b)) for a, b in forbidden}
    qv, rv, uv, iq, ir, iu, A, b, nv = _build_lp(m, forb)
    c = np.zeros(nv)
    for (kind, n), col in iu.items():
        c[col] = (m.hot if kind == "h" else m.cold)[n].cost
    lp = linprog(c, A_eq=A, b_eq=b, bounds=[(0, None)] * nv, method="highs")
    if lp.status != 0:
        raise RuntimeError(f"(P1) sans solution : {lp.message}")
    x = lp.x
    utilities = {(m.hot if k == "h" else m.cold)[n].name: float(x[col]) for (k, n), col in iu.items()}

    # Pincements : frontières par lesquelles AUCUNE chaleur ne peut passer à l'optimum
    # (max de la cascade totale à coût d'utilités fixé = 0). Un LP par frontière.
    fix = np.zeros(nv)
    for col in iu.values():
        fix[col] = c[col]
    A2 = np.vstack([A, fix])
    b2 = np.append(b, lp.fun)
    pinch_k: list[int] = []
    for k in range(m.K - 1):
        obj = np.zeros(nv)
        for i in range(len(m.hot)):
            if (i, k) in ir:
                obj[ir[(i, k)]] = -1.0
        r = linprog(obj, A_eq=A2, b_eq=b2, bounds=[(0, None)] * nv, method="highs")
        if r.status == 0 and -r.fun <= TOL * max(1.0, abs(lp.fun)):
            pinch_k.append(k)
    # Une frontière au-dessus (ou au-dessous) de TOUS les courants procédé n'est pas un
    # pincement : seule une utilité s'y trouve, aucune chaleur procédé ne peut y passer.
    h = m.dt / 2.0
    t_hi = max([s.t_in - h for s in m.hot if not s.utility] + [s.t_out + h for s in m.cold if not s.utility])
    t_lo = min([s.t_out - h for s in m.hot if not s.utility] + [s.t_in + h for s in m.cold if not s.utility])
    pinch_k = [k for k in pinch_k if t_lo < m.bounds[k + 1] < t_hi]
    pinches = [m.bounds[k + 1] for k in pinch_k]

    res = TransshipmentResult(
        utilities=utilities,
        utility_cost=float(lp.fun),
        pinches=pinches,
        status="P1 optimal",
    )
    res._hot_names = frozenset(s.name for s in m.hot if s.utility)
    if not min_units:
        return res

    # (P2) : un MILP par sous-réseau, utilités fixées à l'optimum de (P1).
    cuts = [0] + [k + 1 for k in pinch_k] + [m.K]
    matches: list[dict[str, Any]] = []
    total_units = 0
    blocks: list[dict[str, Any]] = []

    def _collect(bl: dict[str, Any], xs: Any) -> int:
        n = 0
        for p, (i, j) in enumerate(bl["pairs"]):
            q = sum(xs[bl["iq"][(i, j, k)]] for k in range(bl["k0"], bl["k1"]) if (i, j, k) in bl["iq"])
            if xs[bl["nv"] + p] > 0.5 and q > TOL:
                matches.append(
                    {"hot": m.hot[i].name, "cold": m.cold[j].name, "subnetwork": bl["s_idx"], "Q": float(q)}
                )
                n += 1
        return n

    for s_idx, (k0, k1) in enumerate(zip(cuts[:-1], cuts[1:])):
        qv_s, rv_s, uv_s, iq_s, ir_s, iu_s, A_s, b_s, nv_s = _build_lp(m, forb, (k0, k1))
        # Utilités : une utilité dont l'intervalle d'entrée est dans ce sous-réseau y
        # reçoit sa charge de (P1) ; sinon 0.
        lb = np.zeros(nv_s)
        ub = np.full(nv_s, np.inf)
        for (kind, n), col in iu_s.items():
            name = (m.hot if kind == "h" else m.cold)[n].name
            kk = m.hu_k[n] if kind == "h" else m.cu_k[n]
            val = utilities[name] if k0 <= kk < k1 else 0.0
            lb[col] = ub[col] = val
        pairs = sorted({(i, j) for (i, j, _k) in qv_s})
        if not pairs:
            continue
        ny = len(pairs)
        nt = nv_s + ny
        # U_ij : borne naturelle min(chaleur disponible du chaud, demande du froid).
        def _hot_avail(i):
            if i in m.hu_k:
                return lb[iu_s[("h", i)]] if ("h", i) in iu_s else 0.0
            return float(m.supply[i, :k1].sum())

        def _cold_need(j):
            if j in m.cu_k:
                return lb[iu_s[("c", j)]] if ("c", j) in iu_s else 0.0
            return float(m.demand[j, k0:k1].sum())

        Arows = [np.hstack([A_s, np.zeros((A_s.shape[0], ny))])]
        lo = [b_s]
        hi = [b_s]
        link = np.zeros((ny, nt))
        for p, (i, j) in enumerate(pairs):
            for k in range(k0, k1):
                if (i, j, k) in iq_s:
                    link[p, iq_s[(i, j, k)]] = 1.0
            link[p, nv_s + p] = -max(_hot_avail(i), _cold_need(j), 0.0) - 1.0
        Arows.append(link)
        lo.append(np.full(ny, -np.inf))
        hi.append(np.zeros(ny))
        cost = np.zeros(nt)
        for p, (i, j) in enumerate(pairs):
            w = 1.0 if weights is None else float(weights.get((m.hot[i].name, m.cold[j].name), 1.0))
            cost[nv_s + p] = w
        integrality = np.r_[np.zeros(nv_s), np.ones(ny)]
        block = dict(A=np.vstack(Arows), lo=np.concatenate(lo), hi=np.concatenate(hi), cost=cost,
                     integ=integrality, lb=np.r_[lb, np.zeros(ny)], ub=np.r_[ub, np.ones(ny)],
                     pairs=pairs, nv=nv_s, iq=iq_s, k0=k0, k1=k1, s_idx=s_idx)
        if pair_budgets:
            blocks.append(block)
            continue
        sol = milp(
            cost,
            constraints=LinearConstraint(block["A"], block["lo"], block["hi"]),
            integrality=integrality,
            bounds=Bounds(block["lb"], block["ub"]),
        )
        if sol.status != 0:
            raise RuntimeError(f"(P2) sous-réseau {s_idx} sans solution : {sol.message}")
        total_units += _collect(block, sol.x)
    if pair_budgets and blocks:
        from scipy.linalg import block_diag

        offs = np.cumsum([0] + [len(bl["cost"]) for bl in blocks])
        A = block_diag(*[bl["A"] for bl in blocks])
        lo_all = [np.concatenate([bl["lo"] for bl in blocks])]
        hi_all = [np.concatenate([bl["hi"] for bl in blocks])]
        rows = []
        for name, (limit, coefs) in pair_budgets.items():
            row = np.zeros(offs[-1])
            for bl, off in zip(blocks, offs):
                for p, (i, j) in enumerate(bl["pairs"]):
                    row[off + bl["nv"] + p] = float(coefs.get((m.hot[i].name, m.cold[j].name), 0.0))
            if row.any():
                rows.append(row)
                lo_all.append(np.array([-np.inf]))
                hi_all.append(np.array([float(limit)]))
        if rows:
            A = np.vstack([A, np.array(rows)])
        sol = milp(
            np.concatenate([bl["cost"] for bl in blocks]),
            constraints=LinearConstraint(A, np.concatenate(lo_all), np.concatenate(hi_all)),
            integrality=np.concatenate([bl["integ"] for bl in blocks]),
            bounds=Bounds(np.concatenate([bl["lb"] for bl in blocks]), np.concatenate([bl["ub"] for bl in blocks])),
        )
        if sol.status != 0:
            raise RuntimeError(f"(P2) couplé par pair_budgets sans solution : {sol.message}")
        for bl, off in zip(blocks, offs):
            total_units += _collect(bl, sol.x[off:off + len(bl["cost"])])
    res.matches = matches
    res.n_units = total_units
    res.status = "P2 optimal"
    return res


def transshipment_cost_milp(
    streams: Iterable[TStream],
    dt_min: float,
    *,
    weights: Mapping[tuple[str, str], float],
    forbidden: Iterable[tuple[str, str]] = (),
    pair_budgets: Mapping[str, tuple[float, Mapping[tuple[str, str], float]]] | None = None,
) -> TransshipmentResult:
    """MILP de transbordement à utilités LIBRES (ajout ESM du 12/12/2026) : un seul
    problème sur toute la plage de températures, objectif
    ``Σ coût_u · U + Σ poids(chaud, froid) · y(chaud, froid)``.

    Généralise (P1)+(P2) de Papoulias & Grossmann (1983) quand les utilités ne sont plus
    fixées à leur minimum : le compromis énergie / nombre d'appariements / coût de ligne
    est arbitré par un seul MILP (``weights`` en unités monétaires annuelles, comme le coût
    des utilités). Seul moyen d'honorer des ``pair_budgets`` qui interdisent le réseau à
    énergie minimale (lignes limitées par la perte de charge, Souza et al. 2016).

    Les appariements sont rendus avec ``subnetwork`` = rang de leur centre thermique
    (moyenne des intervalles pondérée par la charge, du plus chaud au plus froid), pour
    être placés dans une superstructure par étages.
    """
    from scipy.optimize import Bounds, LinearConstraint, milp

    streams = list(streams)
    m = _Model(streams, dt_min)
    forb = {(str(a), str(b)) for a, b in forbidden}
    qv, rv, uv, iq, ir, iu, A, b, nv = _build_lp(m, forb)
    pairs = sorted({(i, j) for (i, j, _k) in qv})
    ny = len(pairs)
    nt = nv + ny
    big = float(m.supply.sum() + m.demand.sum()) + 1.0
    link = np.zeros((ny, nt))
    for p, (i, j) in enumerate(pairs):
        for k in range(m.K):
            if (i, j, k) in iq:
                link[p, iq[(i, j, k)]] = 1.0
        link[p, nv + p] = -big
    rows = [np.hstack([A, np.zeros((A.shape[0], ny))]), link]
    lo, hi = [b, np.full(ny, -np.inf)], [b, np.zeros(ny)]
    for name, (limit, coefs) in (pair_budgets or {}).items():
        row = np.zeros(nt)
        for p, (i, j) in enumerate(pairs):
            row[nv + p] = float(coefs.get((m.hot[i].name, m.cold[j].name), 0.0))
        if row.any():
            rows.append(row[None, :])
            lo.append(np.array([-np.inf]))
            hi.append(np.array([float(limit)]))
    cost = np.zeros(nt)
    for (kind, n), col in iu.items():
        cost[col] = (m.hot if kind == "h" else m.cold)[n].cost
    for p, (i, j) in enumerate(pairs):
        cost[nv + p] = float(weights.get((m.hot[i].name, m.cold[j].name), 1.0))
    sol = milp(cost, constraints=LinearConstraint(np.vstack(rows), np.concatenate(lo), np.concatenate(hi)),
               integrality=np.r_[np.zeros(nv), np.ones(ny)],
               bounds=Bounds(np.zeros(nt), np.r_[np.full(nv, np.inf), np.ones(ny)]))
    if sol.status != 0:
        raise RuntimeError(f"MILP de transbordement à utilités libres sans solution : {sol.message}")
    x = sol.x
    utilities = {(m.hot if k == "h" else m.cold)[n].name: float(x[col]) for (k, n), col in iu.items()}
    found = []
    for p, (i, j) in enumerate(pairs):
        qk = [(k, x[iq[(i, j, k)]]) for k in range(m.K) if (i, j, k) in iq]
        q = sum(v for _, v in qk)
        if x[nv + p] > 0.5 and q > TOL:
            found.append((sum(k * v for k, v in qk) / q, m.hot[i].name, m.cold[j].name, float(q)))
    centres = sorted({round(c, 6) for c, *_ in found})
    res = TransshipmentResult(
        utilities=utilities,
        utility_cost=float(sum(cost[col] * x[col] for col in iu.values())),
        pinches=[],
        matches=[{"hot": h, "cold": c, "subnetwork": centres.index(round(k, 6)), "Q": q}
                 for k, h, c, q in sorted(found)],
        n_units=len(found),
        status="MILP utilités libres optimal",
    )
    res._hot_names = frozenset(s.name for s in m.hot if s.utility)
    return res


def transshipment_from_object(
    objet: Any,
    *,
    hot_utilities: Sequence[Mapping[str, Any]],
    cold_utilities: Sequence[Mapping[str, Any]],
    dt_min: float | None = None,
    **kwargs: Any,
) -> TransshipmentResult:
    """(P1)+(P2) sur les courants d'un `PinchAnalysis.Object`.

    Utilités : ``{"name", "t_in", "t_out" (facultatif), "cost" (facultatif)}``. ΔTmin :
    ``2·dTmin2`` du premier courant si non fourni (il doit être commun à tous).
    """
    df = objet.stream_list
    if dt_min is None:
        dts = set(float(v) for v in df["dTmin2"])
        if len(dts) != 1:
            raise ValueError("dTmin2 différent selon les courants : passer dt_min=")
        dt_min = 2.0 * dts.pop()
    streams = [
        process_stream(str(r["name"]) if "name" in df.columns else str(r["id"]), r["Ti"], r["To"], r["mCp"])
        for _, r in df.iterrows()
    ]
    streams += [hot_utility(u["name"], u["t_in"], u.get("t_out"), u.get("cost", 1.0)) for u in hot_utilities]
    streams += [cold_utility(u["name"], u["t_in"], u.get("t_out"), u.get("cost", 1.0)) for u in cold_utilities]
    return transshipment(streams, dt_min, **kwargs)


__all__ = [
    "TStream",
    "TransshipmentResult",
    "cold_utility",
    "hot_utility",
    "process_stream",
    "transshipment",
    "transshipment_from_object",
]
