"""API publique des méthodes HEN avancées de `PinchAnalysis`.

Deux méthodes d'optimisation de réseau d'échangeurs s'AJOUTENT à celles qui
existaient déjà (méthode graphique de Kemp 2007, superstructure de Yee &
Grossmann 1990 dans `functions/calculation_optimal_HEN.py`, inchangées) :

``solve_yang2025``
    Méthode de référence de Yang et al. (2025), Chem. Eng. Sci. 301:120732 :
    algorithme génétique (pymoo) sur la topologie encodée en HEV + sous-problème
    non isotherme résolu par IPOPT (gekko). Superstructure étagée ÉTENDUE (utilités
    intermédiaires possibles), coût annuel total Éq. 42, LMTD de Chen Éq. 43.

``solve_layout_aware``
    Méthode de l'article *Synthèse de réseaux d'échangeurs de chaleur tenant compte
    de l'implantation* (Hadid & Bouyahiaoui, en rédaction) : même cadre que Yang,
    avec en plus le coût d'implantation dans le fitness du GA — tuyauterie (longueur
    ``2·(|Δx|+|Δy|+|Δz|)``, distance de Manhattan aller-retour), diamètre, pompage et
    déperditions (module `layout`).

Unités : températures en °C, mCp en kW/K, coefficients de film ``h`` en kW/(m²·K),
coûts d'utilité en unité monétaire/(kW·an) — les mêmes que `PinchAnalysis.Object`.

Dépendances : gekko (IPOPT embarqué, déjà requis par energysystemmodels) et pymoo
(dépendance de ``energysystemmodels`` depuis le 12/12/2026). Une dépendance absente lève
`MissingOptionalDependencyError` : aucune méthode de repli silencieuse.

Code porté du dépôt ``Formation---Solveur-MINLP`` (paquet ``hen_minlp``) le
2026-12-12, modules `streams`, `network`, `hydraulics`, `layout`, `yang_hybrid`
repris tels quels (seuls les imports ont été réécrits) pour que les chiffres de
l'article restent reproductibles à l'identique.
"""

from __future__ import annotations

import json
import statistics
from dataclasses import asdict, dataclass, field, replace
from importlib import resources
from typing import Any, Iterable, Mapping, Sequence

from .layout import (
    HeatLossParams,
    InvalidLayoutError,
    PipingCostParams,
    STANDARD_VELOCITY_M_S,
    PlantLayout,
    heat_loss_params_from_utilities,
    network_layout_cost,
)
from .environment import solver_environment
from .timing import timed
from .network import Exchanger, network_to_dataframe
from .streams import ColdStream, ColdUtility, HotStream, HotUtility
from .yang_hybrid import (
    InnerResult, Topology, _lmtd_exact, require_layout_nlp, solve_inner_nlp, solve_yang_hen,
)

#: Cas publiés de Yang et al. (2025) embarqués dans le paquet (`HEN/cases/*.json`).
CASES = (
    "yang2025_ex1", "yang2025_ex2", "yang2025_ex3", "yang2025_ex4",
    "huang2012_ex1", "huang2012_ex2", "huang2012_ex3", "huang2012_ex4", "huang2012_ex5",
    "rathjens2019_10sp1", "souza2016_4sp", "yee_grossmann1990_ex1", "linnhoff_ahmad1990_9sp",
)

#: Prix de référence de la tuyauterie de l'implantation synthétique [USD/m] — même
#: valeur que le script de l'article (`run_layout_aware_hen.DEFAULT_PIPE_COST`).
#: Ordre de grandeur, PAS une constante : à remplacer par le prix du site.
DEFAULT_PIPE_COST = 200.0


# ---------------------------------------------------------------------------
# Cas d'étude
# ---------------------------------------------------------------------------


@dataclass
class HenCase:
    """Un problème de synthèse de HEN prêt à être optimisé.

    Attributes
    ----------
    hot, cold, hot_utilities, cold_utilities
        Courants et utilités (températures en °C, `h` en kW/(m²·K)).
    cost
        Coefficients du coût annuel total (Yang Éq. 42) : ``dt_min``, ``area_coef``,
        ``area_exp``, ``annual`` (facteur d'annualisation) et ``fixed_cost``.
    expected
        Valeurs publiées quand le cas vient de la littérature (sinon ``{}``).
    name, source
        Identification du cas.
    """

    hot: list[HotStream]
    cold: list[ColdStream]
    hot_utilities: list[HotUtility]
    cold_utilities: list[ColdUtility]
    cost: dict[str, float]
    expected: dict[str, Any] = field(default_factory=dict)
    name: str = ""
    source: str = ""
    layout: dict[str, Any] | None = None
    """Implantation PUBLIÉE avec le cas (positions et loi de coût), sinon ``None``."""

    @property
    def stream_names(self) -> list[str]:
        return [s.name for s in (*self.hot, *self.cold, *self.hot_utilities, *self.cold_utilities)]


def _case_from_dict(data: Mapping[str, Any]) -> HenCase:
    hot = [
        HotStream.create(s["name"], s["t_in_C"], s["t_out_C"], s["mcp_kW_per_K"], h=s["h"])
        for s in data["hot_streams"]
    ]
    cold = [
        ColdStream.create(s["name"], s["t_in_C"], s["t_out_C"], s["mcp_kW_per_K"], h=s["h"])
        for s in data["cold_streams"]
    ]
    hu = [
        HotUtility.create(
            u["name"], u["t_in_C"], u["t_out_C"], unit_cost=u["unit_cost_usd_per_kWy"], h=u["h"]
        )
        for u in data["hot_utilities"]
    ]
    cu = [
        ColdUtility.create(
            u["name"], u["t_in_C"], u["t_out_C"], unit_cost=u["unit_cost_usd_per_kWy"], h=u["h"]
        )
        for u in data["cold_utilities"]
    ]
    cost = {
        "dt_min": float(data["dt_min_K"]),
        "area_coef": float(data["exchanger_capital_cost_coef"]),
        "area_exp": float(data["exchanger_capital_cost_exponent"]),
        "annual": float(data["annualization_factor"]),
        "fixed_cost": float(data.get("exchanger_capital_cost_fixed", 0.0)),
    }
    if "heater_capital_cost_coef" in data:
        cost["heater_area_coef"] = float(data["heater_capital_cost_coef"])
    return HenCase(
        hot=hot,
        cold=cold,
        hot_utilities=hu,
        cold_utilities=cu,
        cost=cost,
        expected=dict(data.get("expected", {})),
        name=str(data.get("case_id", "")),
        source=str(data.get("source", "")),
        layout=dict(data["layout"]) if "layout" in data else None,
    )


def load_case(name: str) -> HenCase:
    """Charge un cas publié : Yang et al. (2025) ``"yang2025_ex1"`` à ``"_ex4"``, ou
    Huang, Al-mutairi & Karimi (2012) ``"huang2012_ex1"`` à ``"_ex5"`` (Table 1).

    Données (courants, utilités, coûts, résultats publiés) recopiées des Tables de
    l'article ; la clé ``expected`` porte les valeurs publiées (Table 3 pour Ex1,
    Table 5 pour Ex2, Table 7 pour Ex3, Ex4).
    """
    if name not in CASES:
        raise ValueError(f"Cas inconnu {name!r} : choisir parmi {', '.join(CASES)}")
    from ThermodynamicCycles.References import cite

    text = resources.files(__package__).joinpath("cases", f"{name}.json").read_text(encoding="utf-8")
    case = _case_from_dict(json.loads(text))
    ref = str(case.expected.get("reference_table", "")).replace(", Yang et al. 2025", "")
    if name.startswith("huang2012"):
        citation = cite("huang_2012", table="1", note=ref)
    elif name.startswith("yee_grossmann1990"):
        citation = cite("yee_grossmann_1990", table="1", note=ref)
    elif name.startswith("souza2016"):
        citation = cite("souza_2016", table="1-8, 16", note=ref)
    elif name.startswith("linnhoff_ahmad1990"):
        citation = cite("zamora_2020", table="1", note="Fig. 11 ; données : Linnhoff & Ahmad 1990")
    elif name.startswith("rathjens2019"):
        citation = cite("rathjens_fieg_2019", table="1, 3", note=ref)
    else:
        citation = cite("yang_2025", table=ref.replace("Table ", ""))
    case.source = f"{case.source} [{citation}]"
    return case


def case_from_dataframe(
    df: Any,
    *,
    hot_utilities: Sequence[Mapping[str, Any]],
    cold_utilities: Sequence[Mapping[str, Any]],
    dt_min: float,
    area_coef: float,
    annual: float,
    area_exp: float = 1.0,
    fixed_cost: float = 0.0,
    h: float | None = None,
    name: str = "",
) -> HenCase:
    """Construit un cas depuis un tableau de courants au format `PinchAnalysis`.

    ``df`` porte les colonnes ``Ti``, ``To``, ``mCp`` (et ``name`` ou ``id``) ; une
    colonne ``integration`` à False exclut le courant, comme dans `PinchAnalysis.Object`.
    Le coefficient de film vient de la colonne ``h`` si elle existe, sinon de
    l'argument ``h`` ; s'il manque des deux côtés, l'appel est REFUSÉ (aucune valeur
    devinée).

    Les utilités sont des dictionnaires ``{"name", "t_in", "t_out", "cost", "h"}``
    (°C, unité monétaire/(kW·an), kW/(m²·K)).
    """
    rows = df
    if "integration" in getattr(df, "columns", []):
        rows = df[df["integration"].fillna(True) == True]  # noqa: E712 — même règle que Object
    has_h = "h" in getattr(rows, "columns", [])
    if not has_h and h is None:
        raise ValueError(
            "Coefficient de film manquant : ajouter une colonne 'h' [kW/(m2.K)] au tableau "
            "des courants ou passer h=... (aucune valeur par défaut n'est supposée)."
        )
    hot: list[HotStream] = []
    cold: list[ColdStream] = []
    for idx, r in rows.iterrows():
        label = str(r["name"]) if "name" in rows.columns else (
            str(r["id"]) if "id" in rows.columns else f"S{idx}"
        )
        hh = float(r["h"]) if has_h and r["h"] == r["h"] else h
        if hh is None:
            raise ValueError(f"Courant {label!r} : coefficient de film 'h' vide")
        if float(r["Ti"]) > float(r["To"]):
            hot.append(HotStream.create(label, float(r["Ti"]), float(r["To"]), float(r["mCp"]), h=hh))
        else:
            cold.append(ColdStream.create(label, float(r["Ti"]), float(r["To"]), float(r["mCp"]), h=hh))
    if not hot or not cold:
        raise ValueError("Il faut au moins un courant chaud et un courant froid")
    hu = [
        HotUtility.create(u["name"], u["t_in"], u.get("t_out", u["t_in"]), unit_cost=u["cost"], h=u["h"])
        for u in hot_utilities
    ]
    cu = [
        ColdUtility.create(u["name"], u["t_in"], u.get("t_out", u["t_in"]), unit_cost=u["cost"], h=u["h"])
        for u in cold_utilities
    ]
    if not hu or not cu:
        raise ValueError("Il faut au moins une utilité chaude et une utilité froide")
    return HenCase(
        hot=hot,
        cold=cold,
        hot_utilities=hu,
        cold_utilities=cu,
        cost={
            "dt_min": float(dt_min),
            "area_coef": float(area_coef),
            "area_exp": float(area_exp),
            "annual": float(annual),
            "fixed_cost": float(fixed_cost),
        },
        name=name,
    )


# ---------------------------------------------------------------------------
# Résultat
# ---------------------------------------------------------------------------


@dataclass
class HenResult:
    """Résultat d'une optimisation Yang 2025 ou layout-aware.

    ``tac`` est l'objectif optimisé (aires en moyenne de Chen, Éq. 42) ; ``tac_exact``
    le même point de fonctionnement chiffré en LMTD exacte — c'est lui qu'il faut
    comparer aux valeurs publiées par Yang et al. (2025). ``layout_annual`` n'est non
    nul que si une implantation a été fournie.
    """

    method: str
    status: str
    tac: float | None
    tac_exact: float | None
    exchangers: list[Exchanger]
    utility_loads: dict[str, float]
    total_area: float
    total_area_exact: float
    n_splits: int
    layout_annual: float = 0.0
    layout_breakdown: dict[str, float] = field(default_factory=dict)
    case_name: str = ""
    reoptimization: dict[str, Any] | None = None
    """Avant/après MESURÉ de `reoptimize_flows` (``None`` si non demandé)."""
    search: list[dict[str, Any]] | None = None
    """Essais de `solve_sequential` (un par ΔTmin), ``None`` pour les autres méthodes."""
    elite: list[HenResult] | None = None
    """Meilleurs individus distincts du GA (``keep_top``), ``None`` si non demandé."""
    graphical_seed: dict[str, Any] | None = None
    """Comparaison MESURÉE GA / réseau de la méthode graphique (``seed_graphical=True``) :
    objectif et récupération de chacun, ``retenu`` = ``"ga"`` ou ``"graphique"``."""
    environment: dict[str, Any] = field(default_factory=dict)
    """Plateforme, GEKKO et binaire APM (SHA-256) qui ont produit le résultat
    (`environment.solver_environment`) : un écart Linux/Windows reste attribuable."""
    timing: dict[str, Any] = field(default_factory=dict)
    """Temps MESURÉ de l'appel qui a rendu ce résultat (`timing.timed`) : ``wall_s``,
    ``cpu_s`` (processus appelant), ``nlp_solves``, ``ga_evaluations``."""
    extreme_approach_active: list[str] = field(default_factory=list)
    """Courants dont l'utilité extrême plafonne la récupération (ΔTmin actif au-delà de la cible)."""
    released_extremes: list[str] = field(default_factory=list)
    """Courants dont l'utilité extrême a été retirée (``idle_extreme="released"``)."""

    @property
    def n_units(self) -> int:
        return len(self.exchangers)

    @property
    def tac_with_layout(self) -> float | None:
        """Coût annuel total + coût d'implantation (None si non résolu)."""
        return None if self.tac is None else self.tac + self.layout_annual

    def plot(self, case: Any = None, **kwargs: Any) -> Any:
        """Schéma en grille du réseau (`PinchAnalysis.HEN.plot.plot_network`) ; rend une
        ``matplotlib.figure.Figure`` (``fig.savefig("reseau.png")``)."""
        from .plot import plot_network

        return plot_network(self, case, **kwargs)

    @property
    def df(self) -> Any:
        """Tous les échangeurs (procédé, chauffeurs, refroidisseurs), tri par charge."""
        return network_to_dataframe(self.exchangers)

    @property
    def df_exchangers(self) -> Any:
        """Échangeurs PROCÉDÉ aux colonnes de `PinchAnalysis.Object.df_exchangers`.

        Même tableau que la méthode graphique et `optimal_hen_design` : il se dessine
        donc avec `draw_hen_from_df` sans adaptation. Les utilités sont dans
        `df_utilities`.
        """
        import pandas as pd

        rows = []
        for e in self.exchangers:
            if e.kind != "process" or e.q_kW <= 0.5:
                continue
            dt1, dt2 = e.hs_t_in - e.cs_t_out, e.hs_t_out - e.cs_t_in
            lm = _lmtd_exact(dt1, dt2)
            rows.append(
                {
                    "stage k": e.stage,
                    "HS_name": e.hot,
                    "HS_mCp": e.q_kW / (e.hs_t_in - e.hs_t_out) if e.hs_t_in != e.hs_t_out else float("nan"),
                    "HS_Ti": e.hs_t_in,
                    "HS_To": e.hs_t_out,
                    "CS_name": e.cold,
                    "CS_mCp": e.q_kW / (e.cs_t_out - e.cs_t_in) if e.cs_t_out != e.cs_t_in else float("nan"),
                    "CS_Ti": e.cs_t_in,
                    "CS_To": e.cs_t_out,
                    "HeatExchanged": e.q_kW,
                    "delta_tlm": lm,
                    "UA": e.q_kW / lm if lm > 0 else float("nan"),
                    "ExchangeArea": e.area_m2,
                }
            )
        df = pd.DataFrame(rows)
        if len(df):
            df = df.sort_values(by="HeatExchanged", ascending=False).reset_index(drop=True)
        return df

    @property
    def df_utilities(self) -> Any:
        """Chauffeurs et refroidisseurs (une ligne par unité)."""
        d = self.df
        return d[d["type"] != "process"].reset_index(drop=True) if len(d) else d

    def summary(self) -> dict[str, Any]:
        return {
            "method": self.method,
            "case": self.case_name,
            "status": self.status,
            "tac": self.tac,
            "tac_exact": self.tac_exact,
            "layout_annual": self.layout_annual,
            "tac_with_layout": self.tac_with_layout,
            "n_units": self.n_units,
            "n_splits": self.n_splits,
            "total_area_m2": self.total_area,
            "utility_loads_kW": dict(self.utility_loads),
        }


def case_to_dataframe(case: str | HenCase) -> Any:
    """Tableau de courants d'un cas, au format `PinchAnalysis.Object` (inverse de
    `case_from_dataframe`, ajout du 12/12/2026) : ``id``, ``name``, ``Ti``, ``To``,
    ``mCp``, ``dTmin2`` (= ΔTmin/2 du cas), ``h``. Sert à tracer le réseau d'un cas publié
    avec ``PinchAnalysis.Object(HEN.case_to_dataframe(cas)).plot_hen(résultat)``. Les
    utilités ne sont pas des courants : elles restent dans le cas."""
    import pandas as pd

    if isinstance(case, str):
        case = load_case(case)
    half = float(case.cost["dt_min"]) / 2.0
    return pd.DataFrame([
        {"id": n + 1, "name": s.name, "Ti": s.t_in, "To": s.t_out, "mCp": s.mcp, "dTmin2": half, "h": s.h}
        for n, s in enumerate((*case.hot, *case.cold))])


def _wrap(method: str, r: InnerResult, case: HenCase) -> HenResult:
    return HenResult(
        method=method,
        status=str(r.status),
        tac=r.tac,
        tac_exact=r.tac_exact,
        exchangers=list(r.exchangers),
        utility_loads=dict(r.utility_loads),
        total_area=r.total_area,
        total_area_exact=r.total_area_exact,
        n_splits=r.n_splits,
        layout_annual=r.layout_annual,
        layout_breakdown=dict(r.layout_breakdown),
        case_name=case.name,
        environment=solver_environment(),
        extreme_approach_active=list(r.extreme_approach_active),
        released_extremes=list(r.released_extremes),
    )


# ---------------------------------------------------------------------------
# Solveurs
# ---------------------------------------------------------------------------


def _topology(
    topology: Topology | Iterable[tuple[str, str, int]] | None,
) -> Topology | None:
    if topology is None or isinstance(topology, Topology):
        return topology
    return Topology(proc=frozenset((str(h), str(c), int(k)) for h, c, k in topology))


@timed
def solve_yang2025(
    case: HenCase,
    n_stages: int | None = None,
    *,
    pop_size: int = 20,
    max_gen: int = 200,
    seed: int = 7,
    topology: Topology | Iterable[tuple[str, str, int]] | None = None,
    extreme_utility: dict[str, str | None] | None = None,
    layout: PlantLayout | None = None,
    n_split: int = 1,
    n_split_cool: int = 1,
    n_split_heat: int = 1,
    warm_start: bool = True,
    operators: str = "categorical",
    max_iter: int = 5000,
    substream_bounds: str = "parent",
    extreme_utility_gene: bool = False,
    workers: int = 1,
    seed_topologies: Iterable[Topology] | None = None,
    ipopt_start: str = "default",
    start_loads: Mapping[tuple[str, str, int], float] | None = None,
    keep_top: int = 0,
    seed_graphical: bool = False,
    tie_break_rel: float | None = None,
    idle_extreme: str = "enforced",
) -> HenResult:
    """Méthode de Yang et al. (2025) : GA (topologie) + IPOPT (débits et températures).

    ``keep_top`` : les ``keep_top`` meilleurs individus distincts du GA sont rendus dans
    ``result.elite`` (polissage final, `solve_layout_aware(reoptimize_top=…)`).

    Parameters
    ----------
    case
        Cas à résoudre (`load_case`, `case_from_dataframe`).
    n_stages
        Nombre d'étages ``Ns`` de la superstructure (défaut : ``max(N_chauds, N_froids)``).
        Yang et al. utilisent Ns = 8 (Ex1), 3 (Ex2), 5 (Ex3), 6 (Ex4).
    pop_size, max_gen, seed
        Population, générations et graine du GA. Défauts = Table 1 de l'article (Ex1).
    topology
        Topologie IMPOSÉE : liste ``[(chaud, froid, étage), ...]`` ou `Topology`. Le GA
        n'est alors pas lancé : seul le sous-problème continu est résolu (évaluation
        d'un réseau publié, par exemple Fig. 6 d'Ex2).
    extreme_utility
        Utilité imposée au chauffeur/refroidisseur EXTRÊME d'un courant
        (``{"H1": "CW"}``) au lieu de la règle « la moins chère ».
    layout
        Implantation : si fournie, son coût est ajouté au fitness du GA — c'est alors la
        méthode de l'article (préférer `solve_layout_aware`, plus explicite).
    n_split, n_split_cool, n_split_heat
        Budgets de branches ``Scr``, ``Scu``, ``Shu`` (Table 1 de Yang et al.).
    substream_bounds
        ``"parent"`` (défaut, Yee & Grossmann 1990 / Yang 2025) ou ``"huang2012"`` :
        bornes relâchées des branches de Huang, Al-mutairi & Karimi (2012).
    extreme_utility_gene
        ``True`` : le choix de l'utilité extrême de chaque courant (quand plusieurs sont
        faisables) devient un gène du GA au lieu de la règle « la moins chère ».
    seed_topologies
        Topologies injectées dans la population initiale du GA (par exemple celles de
        `solve_sequential`, via `topology_of`), à côté de la relaxation.
    seed_graphical
        ``True`` : le réseau de la méthode graphique (méthode du pincement) est converti en
        étages (`graphical_seed.graphical_topology`) et ajouté aux amorces du GA ; il est
        AUSSI évalué seul (`graphical_seed.graphical_candidate` : IPOPT parti de ses charges,
        utilité d'extrémité retirée des courants qu'il solde) et le meilleur des deux, à
        l'objectif du GA, est rendu (comparaison dans ``result.graphical_seed``). Raison
        (C13) : le GA garde l'utilité d'extrémité de chaque courant, dont la contrainte
        d'approche reste active à charge nulle — à ΔTmin 10 K, un condenseur 45 → 30 °C
        refroidi à l'eau 15 → 25 °C ne pouvait pas descendre sous 35 °C dans le procédé.
        ``False`` (défaut) : inchangé.
    tie_break_rel
        Départage des quasi-égalités (C11) : un réseau du GA dont l'objectif est à moins de
        ``tie_break_rel`` (relatif) du meilleur le remplace s'il a strictement moins d'unités ;
        le fitness vu par le GA ne change pas. ``None`` (défaut) : inchangé.
    idle_extreme
        ``"enforced"`` (défaut, inchangé) : l'utilité extrême d'un courant impose son ΔTmin
        même si elle ne sert pas ; ``"released"`` : seulement si elle est chargée
        (`yang_hybrid.solve_inner_nlp`). ``result.extreme_approach_active`` liste les courants
        dont la récupération est plafonnée par cette contrainte.
    workers
        Processus évaluant en parallèle les individus d'une génération (même résultat
        qu'en série, mesuré).
    ipopt_start, start_loads
        Topologie imposée seulement. ``start_loads`` = ``{(chaud, froid, étage): kW}``
        (charges d'un réseau publié) donne à IPOPT un point de départ explicite et
        déterministe, identique sur toutes les plateformes. ``"default"`` : départ
        historique, ce point n'étant essayé que si les trois stratégies échouent (un
        calcul qui convergeait ne change pas) ; ``"published"`` : ce point d'emblée.

    Returns
    -------
    HenResult
    """
    ns = int(n_stages) if n_stages else max(len(case.hot), len(case.cold))
    topo = _topology(topology)
    method = "layout" if layout is not None else "yang2025"
    idle = {} if idle_extreme == "enforced" else {"idle_extreme": idle_extreme}
    if topo is not None:
        r = solve_inner_nlp(
            case.hot,
            case.cold,
            case.hot_utilities,
            case.cold_utilities,
            ns,
            topo,
            extreme_utilities=extreme_utility,
            max_iter=max_iter,
            substream_bounds=substream_bounds,
            ipopt_start=ipopt_start,
            start_loads=start_loads,
            **{**case.cost, **idle, **({"rank_layout": layout} if idle and layout is not None else {})},
        )
        if layout is not None and r.tac is not None:
            rep = network_layout_cost(r.exchangers, layout)
            r.layout_annual = rep.total_annual
            r.layout_breakdown = rep.summary()
        return _wrap(method, r, case)
    if extreme_utility is not None:
        raise ValueError(
            "extreme_utility n'est pris en compte qu'avec une topologie imposée (topology=...)"
        )
    seeds = list(seed_topologies) if seed_topologies else []
    if seed_graphical:
        from .graphical_seed import graphical_topology

        if pop_size < len(seeds) + 3:  # individu dense, relaxation, amorces
            raise ValueError("seed_graphical : population trop petite pour contenir l'amorce")
        topo_g = graphical_topology(case, ns)
        if topo_g.proc:
            seeds.append(topo_g)
    r = solve_yang_hen(
        case.hot,
        case.cold,
        case.hot_utilities,
        case.cold_utilities,
        ns,
        pop_size=pop_size,
        max_gen=max_gen,
        ga_seed=seed,
        n_split=n_split,
        n_split_cool=n_split_cool,
        n_split_heat=n_split_heat,
        warm_start=warm_start,
        operators=operators,
        layout=layout,
        substream_bounds=substream_bounds,
        extreme_utility_gene=extreme_utility_gene,
        workers=workers,
        extra_seeds=seeds or None,
        keep_top=keep_top,
        tie_break_rel=tie_break_rel,
        **{**case.cost, **idle},
    )
    res = _wrap(method, r, case)
    if keep_top:
        res.elite = [_wrap(method, e, case) for e in r.elite]
    if seed_graphical:
        from .graphical_seed import graphical_candidate

        g = graphical_candidate(case, ns, layout=layout, max_iter=max_iter,
                                substream_bounds=substream_bounds)
        res = _best_of_graphical(res, g)
    return res


def _objective(r: HenResult) -> float | None:
    """Objectif du GA : TAC + implantation (nul sans implantation)."""
    return r.tac_with_layout


def _best_of_graphical(ga: HenResult, g: HenResult | None) -> HenResult:
    """Le meilleur, à l'objectif du GA, du résultat du GA et du réseau graphique évalué."""

    def recup(r: HenResult | None) -> float | None:
        if r is None or r.tac is None:
            return None
        return sum(e.q_kW for e in r.exchangers if e.kind == "process")

    og = _objective(ga)
    oc = None if g is None else _objective(g)
    garder_g = oc is not None and (og is None or oc < og)
    out = g if garder_g else ga
    out.graphical_seed = {
        "ga_objectif": og, "ga_recupere_kW": recup(ga),
        "graphique_objectif": oc, "graphique_recupere_kW": recup(g),
        "graphique_statut": None if g is None else g.status,
        "retenu": "graphique" if garder_g else "ga",
    }
    if garder_g:
        out.method, out.elite, out.timing = ga.method, ga.elite, ga.timing
    return out


@timed
def solve_published(
    case: str | HenCase,
    *,
    substream_bounds: str | None = None,
    max_iter: int = 5000,
    ipopt_start: str = "default",
) -> HenResult:
    """Rechiffre le réseau PUBLIÉ d'un cas (topologie de la figure de l'article).

    Tout ce qu'il faut pour retrouver le chiffre publié est lu dans le cas : topologie
    ``expected["network"]``, nombre d'étages ``expected["n_stages"]``, utilités extrêmes
    présentes sur la figure ``expected["extreme_utilities_kept"]`` (toutes les autres sont
    supprimées : le courant atteint sa cible par échange seul) et bornes des branches
    ``expected["substream_bounds"]``. IPOPT règle débits et températures.

    Un cas sans réseau publié encodé est refusé (pas de repli sur un GA).

    Parameters
    ----------
    case
        Nom (``"huang2012_ex3"``) ou `HenCase`.
    substream_bounds
        Force les bornes des branches (``"parent"`` ou ``"huang2012"``) ; défaut : celles
        du cas — c'est ainsi qu'on montre que l'Ex3 de Huang est hors d'atteinte avec
        ``"parent"``.
    ipopt_start
        ``"default"`` : départ historique, puis repli sur le point de départ construit
        depuis les charges publiées si IPOPT échoue (dans le même modèle, puis, si cela
        échoue encore, dans un modèle neuf) ; ``"published"`` : ce point d'emblée
        (voir `solve_inner_nlp`).
    """
    if isinstance(case, str):
        case = load_case(case)
    exp = case.expected
    if not exp.get("network") or "n_stages" not in exp:
        raise ValueError(
            f"{case.name} : aucun réseau publié encodé (topologie de la figure absente) ; "
            "utiliser solve_yang2025 pour l'optimiser"
        )
    topo = [(h, c, int(k)) for h, c, k, *_ in exp["network"]]
    kept = set(exp.get("extreme_utilities_kept", ()))
    extreme = {s.name: None for s in (*case.hot, *case.cold) if s.name not in kept}
    bounds = substream_bounds or exp.get("substream_bounds", "parent")

    def run(start: str) -> HenResult:
        return solve_yang2025(
            case,
            int(exp["n_stages"]),
            topology=topo,
            extreme_utility=extreme,
            substream_bounds=bounds,
            max_iter=max_iter,
            ipopt_start=start,
            start_loads={(h, c, int(k)): float(qv) for h, c, k, qv, *_ in exp["network"]},
        )

    r = run(ipopt_start)
    if r.tac_exact is None and ipopt_start == "default":
        # Repli sur un MODÈLE NEUF au départ publié (boucle C1, 13/12/2026) : après trois
        # échecs, le 4e essai interne repart de la dernière solution que gekko a gardée,
        # qui dépend du binaire IPOPT et de la machine (mesuré en CI : Huang Ex1 rendu
        # sous Ubuntu à un run, « Solution Not Found » au suivant). Un calcul qui
        # convergeait ne passe jamais par ici : il reste identique au bit près.
        r = run("published")
    return r


def case_layout(case: str | HenCase, **kwargs: Any) -> PlantLayout:
    """Implantation PUBLIÉE avec le cas (positions et loi de coût de la source).

    ``kwargs`` est transmis à `build_layout` (et l'emporte sur les réglages du cas).
    Un cas sans implantation publiée est refusé.
    """
    if isinstance(case, str):
        case = load_case(case)
    if not case.layout:
        raise ValueError(f"{case.name} : aucune implantation publiée avec ce cas")
    lay = dict(case.layout)
    opts: dict[str, Any] = {"heat_loss": bool(lay.get("heat_loss", True))}
    for key in ("cost_model", "isothermal_utility_w", "stream_line_data", "pump_efficiency",
                "operating_hours", "elec_price", "annualization_factor"):
        if lay.get(key) is not None:
            opts[key] = lay[key]
    if lay.get("utility_header_z") is not None:
        from .routing import UtilityHeader

        names = tuple(u.name for u in (*case.hot_utilities, *case.cold_utilities))
        opts["routing"] = UtilityHeader(z=float(lay["utility_header_z"]), utilities=names)
    opts.update(kwargs)
    return build_layout(case, lay["positions"], **opts)


@timed
def published_network_tac(
    case: str | HenCase, layout: PlantLayout | None = None, *, source: str | None = None
) -> HenResult:
    """Rechiffre un réseau publié ENTIÈREMENT spécifié (charges, fractions et températures
    de chaque échangeur, ``expected["published_network"]``) : aires en LMTD exacte avec
    ``U = 1/(1/h_chaud + 1/h_froid)``, coût d'aire et d'utilités du cas, plus le coût
    d'implantation (``layout``, défaut : implantation publiée du cas s'il en a une).

    Aucune optimisation : c'est le chiffrage de la figure de l'article source.
    ``source`` choisit un AUTRE réseau publié du même cas
    (``expected["published_networks"][source]``, p. ex. ``"na_2015"``).
    """
    if isinstance(case, str):
        case = load_case(case)
    if source is None:
        recs = case.expected.get("published_network")
    else:
        recs = case.expected.get("published_networks", {}).get(source)
    if not recs:
        known = ", ".join(case.expected.get("published_networks", {})) or "aucun"
        quoi = "" if source is None else f" (source {source!r})"
        raise ValueError(f"{case.name} : aucun réseau publié entièrement spécifié{quoi} "
                         f"(autres réseaux publiés : {known})")
    from .network_eval import lmtd_exact

    h = {s.name: s.h for s in (*case.hot, *case.cold, *case.hot_utilities, *case.cold_utilities)}
    price = {u.name: u.unit_cost for u in (*case.hot_utilities, *case.cold_utilities)}
    c = case.cost
    exchangers: list[Exchanger] = []
    capex = 0.0
    loads: dict[str, float] = {}
    for r in recs:
        dt1 = r["hs_t_in"] - r["cs_t_out"]
        dt2 = r["hs_t_out"] - r["cs_t_in"]
        u = 1.0 / (1.0 / h[r["hot"]] + 1.0 / h[r["cold"]])
        area = r["q_kW"] / (u * lmtd_exact(dt1, dt2))
        coef = c["area_coef"]
        if r["kind"] == "heater" and c.get("heater_area_coef") is not None:
            coef = c["heater_area_coef"]
        capex += c["fixed_cost"] + coef * area ** c["area_exp"]
        if r["kind"] != "process":
            util = r["cold"] if r["kind"] == "cooler" else r["hot"]
            loads[util] = loads.get(util, 0.0) + r["q_kW"]
        exchangers.append(Exchanger(
            kind=r["kind"], hot=r["hot"], cold=r["cold"], q_kW=r["q_kW"], area_m2=area,
            hs_t_in=r["hs_t_in"], hs_t_out=r["hs_t_out"], cs_t_in=r["cs_t_in"],
            cs_t_out=r["cs_t_out"], stage=r["stage"],
        ))
    tac = c["annual"] * capex + sum(price[k] * q for k, q in loads.items())
    if layout is None and case.layout:
        layout = case_layout(case)
    res = HenResult(
        method="published" if source is None else f"published:{source}", status="evaluated", tac=tac, tac_exact=tac, exchangers=exchangers,
        utility_loads=loads, total_area=sum(e.area_m2 for e in exchangers),
        total_area_exact=sum(e.area_m2 for e in exchangers),
        n_splits=len(
            {r["hot"] for r in recs if r.get("hot_fraction", 1) < 1}
            | {r["cold"] for r in recs if r.get("cold_fraction", 1) < 1}
        ),
        case_name=case.name,
    )
    if layout is not None:
        rep = network_layout_cost(exchangers, layout)
        res.layout_annual = rep.total_annual
        res.layout_breakdown = rep.summary()
    return res


def topology_of(result: HenResult, case: HenCase) -> Topology:
    """Topologie (appariements actifs par étage) d'un résultat : échangeurs procédé, et
    chauffeurs/refroidisseurs INTERMÉDIAIRES ; les utilités extrêmes sont re-décidées par
    le sous-problème (règle « la moins chère »). Le côté utilité d'un chauffeur ou d'un
    refroidisseur est reconnu par son NOM (les deux conventions d'écriture existent)."""
    utils = {u.name for u in (*case.hot_utilities, *case.cold_utilities)}
    proc, heat, cool = set(), set(), set()
    for e in result.exchangers:
        if not isinstance(e.stage, int):
            continue
        if e.kind == "process":
            proc.add((e.hot, e.cold, e.stage))
        elif e.kind == "heater":
            util, stream = (e.hot, e.cold) if e.hot in utils else (e.cold, e.hot)
            heat.add((util, stream, e.stage))
        elif e.kind == "cooler":
            util, stream = (e.cold, e.hot) if e.cold in utils else (e.hot, e.cold)
            cool.add((util, stream, e.stage))
    return Topology(proc=frozenset(proc), heat=frozenset(heat), cool=frozenset(cool))


def _check_nlp_layout(layout: PlantLayout, nlp_layout: PlantLayout | None) -> None:
    """Le coût d'implantation du NLP doit s'écrire en équations, sur le MÊME site."""
    if nlp_layout is not None and dict(nlp_layout.positions) != dict(layout.positions):
        raise ValueError("nlp_layout : positions différentes de celles de layout")
    require_layout_nlp(layout if nlp_layout is None else nlp_layout)


def reoptimize_flows(
    case: HenCase,
    result: HenResult,
    layout: PlantLayout,
    *,
    n_stages: int | None = None,
    max_iter: int = 5000,
    substream_bounds: str = "parent",
    nlp_layout: PlantLayout | None = None,
    idle_extreme: str = "enforced",
) -> HenResult:
    """Réoptimise débits, charges et températures d'une topologie FIGÉE avec le coût
    d'implantation DANS le NLP (limite n°1 de l'article levée).

    Dans le GA, l'implantation n'est chiffrée qu'APRÈS le NLP : les débits sont ceux qui
    minimisent le seul TAC thermodynamique. Ici le NLP voit aussi tuyauterie, pompage et
    déperditions (`yang_hybrid._add_layout_terms`, modèle de l'article). Le résultat est
    rechiffré EXACTEMENT ; il n'est retenu que s'il est meilleur, et ``reoptimization``
    publie l'avant/après mesuré (jamais d'amélioration supposée).

    ``nlp_layout`` : implantation SUBSTITUT écrite dans les équations quand ``layout`` ne
    peut pas l'être (``physics="esm"``, catalogue…), mêmes positions exigées. Elle ne fait
    que proposer des débits : l'avant et l'après sont chiffrés sur ``layout``.
    ``idle_extreme`` : voir `solve_yang2025`.
    """
    _check_nlp_layout(layout, nlp_layout)
    ns = int(n_stages) if n_stages else max(
        (e.stage for e in result.exchangers if isinstance(e.stage, int)),
        default=max(len(case.hot), len(case.cold)),
    )
    before = result.tac_with_layout
    r = solve_inner_nlp(
        case.hot, case.cold, case.hot_utilities, case.cold_utilities, ns, topology_of(result, case),
        max_iter=max_iter, substream_bounds=substream_bounds,
        layout_nlp=layout if nlp_layout is None else nlp_layout,
        **{**case.cost, **({} if idle_extreme == "enforced"
                           else {"idle_extreme": idle_extreme, "rank_layout": layout})},
    )
    info: dict[str, Any] = {"before_total": before, "status": r.status}
    if r.tac is None:
        info.update(accepted=False, after_total=None)
        result.reoptimization = info
        return result
    rep = network_layout_cost(r.exchangers, layout)
    r.layout_annual = rep.total_annual
    r.layout_breakdown = rep.summary()
    new = _wrap(result.method, r, case)
    after = new.tac_with_layout
    info.update(after_total=after, gain=None if before is None else before - after,
                accepted=before is None or after < before)
    if nlp_layout is not None:
        info["nlp_layout"] = {"physics": nlp_layout.physics, "cost_model": nlp_layout.piping.cost_model}
    chosen = new if info["accepted"] else result
    chosen.reoptimization = info
    return chosen


def polish_with_layout(
    case: HenCase,
    result: HenResult,
    layout: PlantLayout,
    *,
    substream_bounds: str = "huang2012",
    max_iter: int = 5000,
) -> HenResult:
    """« Polissage » d'un réseau (ajout du 12/12/2026) : topologie figée, utilités extrêmes
    restreintes à celles qui portent une charge dans ``result`` (les autres courants
    atteignent leur cible par échange seul), bornes de branches de Huang et al. (2012),
    NLP thermique puis réoptimisation des débits AVEC le coût d'implantation dans le NLP
    (`reoptimize_flows`). Rend le meilleur des deux, chiffré exactement ;
    ``.reoptimization`` en garde la trace."""
    utils = {u.name for u in (*case.hot_utilities, *case.cold_utilities)}
    topo = topology_of(result, case)
    ns = max(k for (_, _, k) in topo.proc)
    # Utilité « extrême » : hors étage, ou à l'extrémité du courant (refroidisseur après son
    # dernier échange, chauffeur avant son premier) — conventions des figures publiées.
    kept = set()
    for e in result.exchangers:
        if e.q_kW <= 0.5 or e.kind == "process":
            continue
        stream = e.hot if e.hot not in utils else e.cold
        if not isinstance(e.stage, int):
            kept.add(stream)
        elif e.kind == "cooler" and all(e.stage >= k for (i, _, k) in topo.proc if i == stream):
            kept.add(stream)
        elif e.kind == "heater" and all(e.stage <= k for (_, j, k) in topo.proc if j == stream):
            kept.add(stream)
    ext = {s.name: None for s in (*case.hot, *case.cold) if s.name not in kept}
    r = solve_yang2025(case, ns, topology=sorted(topo.proc), extreme_utility=ext,
                       substream_bounds=substream_bounds, max_iter=max_iter)
    if r.tac is None:
        return result
    rep = network_layout_cost(r.exchangers, layout)
    r.layout_annual, r.layout_breakdown = rep.total_annual, rep.summary()
    try:
        r2 = reoptimize_flows(case, r, layout, n_stages=ns, max_iter=max_iter,
                              substream_bounds=substream_bounds)
    except (ValueError, InvalidLayoutError):  # loi de coût non écrite en équations
        r2 = r
    best = min((x for x in (result, r, r2) if x.tac_with_layout is not None),
               key=lambda x: x.tac_with_layout)
    return best


@timed
def solve_layout_hybrid(
    case: HenCase,
    layout: PlantLayout,
    n_stages: int | None = None,
    *,
    hrat: Iterable[float] = (5.0, 10.0, 15.0, 20.0),
    reoptimize: bool = False,
    polish: bool = True,
    seed_published: bool = False,
    **ga: Any,
) -> HenResult:
    """Stratégie hybride du cadre générique : `solve_sequential` (aveugle puis avec
    implantation) fournit des topologies qui AMORCENT le GA avec implantation
    (`solve_layout_aware`) ; le meilleur des trois réseaux, chiffré exactement, est rendu.

    ``result.search`` publie tous les candidats (aucun n'est écarté sans trace).
    ``polish`` (défaut) : chaque candidat est aussi « poli » (`polish_with_layout`).
    ``seed_published`` : le réseau PUBLIÉ du cas (s'il est encodé) est un candidat et une
    amorce de plus — à déclarer comme tel quand on compare à la référence.
    ``ga`` : paramètres de `solve_yang2025` (``pop_size``, ``max_gen``, ``seed``…).
    """
    from .sequential import solve_sequential

    cands: list[tuple[str, HenResult]] = []
    seeds: list[Topology] = []
    for label, lay in (("séquentiel aveugle", None), ("séquentiel implantation", layout)):
        r = solve_sequential(case, lay, hrat=hrat)
        if r.tac is None:
            continue
        if lay is None:
            rep = network_layout_cost(r.exchangers, layout)
            r.layout_annual, r.layout_breakdown = rep.total_annual, rep.summary()
        cands.append((label, r))
        seeds.append(topology_of(r, case))
    ns = int(n_stages) if n_stages else max(
        [max(len(case.hot), len(case.cold))]
        + [k for t in seeds for (_, _, k) in (*t.proc, *t.heat, *t.cool)])
    if seed_published and case.expected.get("published_network"):
        pub = published_network_tac(case, layout)
        cands.append(("réseau publié", pub))
        seeds.append(topology_of(pub, case))
    ga_res = solve_layout_aware(case, layout, ns, seed_topologies=seeds, **ga)
    cands.append(("GA implantation amorcé", ga_res))
    if polish:
        cands += [(f"{lab} + polissage", polish_with_layout(case, r, layout))
                  for lab, r in list(cands) if r.tac is not None and r.exchangers]
    if reoptimize:
        cands = [(lab, reoptimize_flows(case, r, layout, max_iter=ga.get("max_iter", 5000)))
                 if r.tac is not None else (lab, r) for lab, r in cands]
    ok = [(lab, r) for lab, r in cands if r.tac_with_layout is not None
          and not (r.layout_breakdown or {}).get("dp_violations")]
    if not ok:
        raise RuntimeError("solve_layout_hybrid : aucun candidat faisable (pertes de charge de ligne)")
    label, best = min(ok, key=lambda c: c[1].tac_with_layout)
    best.search = [{"candidate": lab, "tac": r.tac, "layout_annual": r.layout_annual,
                    "total": r.tac_with_layout, "n_units": r.n_units, "retenu": lab == label}
                   for lab, r in cands]
    best.method = "hybrid_layout"
    return best


@timed
def solve_layout_aware(
    case: HenCase,
    layout: PlantLayout,
    n_stages: int | None = None,
    *,
    reoptimize: bool = False,
    reoptimize_top: int = 0,
    nlp_layout: PlantLayout | None = None,
    **kwargs: Any,
) -> HenResult:
    """Méthode de l'article : Yang 2025 + coût d'implantation (Manhattan) dans l'objectif.

    Mêmes paramètres que `solve_yang2025` ; ``layout`` est obligatoire. Le résultat
    expose ``tac`` (coût thermodynamique), ``layout_annual`` (tuyauterie + pompage +
    déperditions) et ``tac_with_layout`` (leur somme, objectif optimisé).

    ``reoptimize=True`` : la meilleure topologie du GA est ensuite réoptimisée avec le
    coût d'implantation dans le NLP (`reoptimize_flows`) ; l'avant/après mesuré est dans
    ``result.reoptimization``.

    ``reoptimize_top=k`` (comité de lecture du 13/12/2026, R1) : POLISSAGE FINAL des ``k``
    meilleurs individus distincts du GA, chacun réoptimisé avec le coût d'implantation dans
    le NLP ; le meilleur, chiffré exactement, est rendu. ``reoptimization["top"]`` garde
    l'avant/après de chacun. L'emporte sur ``reoptimize`` (qui vaut ``k = 1``).

    Le polissage exige un coût de ligne écrit en équations : sinon (``physics="esm"``,
    catalogue…) le refus tombe AVANT le GA. ``nlp_layout`` donne alors l'implantation
    substitut du polissage (modèle de l'article, mêmes positions) ; le chiffrage et la
    comparaison restent faits sur ``layout`` (`reoptimize_flows`).
    """
    if layout is None:
        raise ValueError("solve_layout_aware exige une implantation (layout=PlantLayout(...))")
    if reoptimize or reoptimize_top:
        _check_nlp_layout(layout, nlp_layout)
    elif nlp_layout is not None:
        raise ValueError("nlp_layout ne sert qu'au polissage (reoptimize ou reoptimize_top)")
    if reoptimize_top:
        if kwargs.get("topology") is not None:
            raise ValueError("reoptimize_top exige le GA (pas de topologie imposée)")
        res = solve_yang2025(case, n_stages, layout=layout, keep_top=int(reoptimize_top), **kwargs)
        sb = kwargs.get("substream_bounds", "parent")
        polis = [reoptimize_flows(case, e, layout, n_stages=n_stages, substream_bounds=sb,
                                  nlp_layout=nlp_layout,
                                  idle_extreme=kwargs.get("idle_extreme", "enforced"))
                 for e in (res.elite or []) if e.tac is not None]
        ok = [p for p in polis if p.tac_with_layout is not None]
        if not ok:
            return res
        best = min(ok, key=lambda p: p.tac_with_layout)
        best.reoptimization = {
            **(best.reoptimization or {}), "top_k": int(reoptimize_top),
            "ga_best_total": res.tac_with_layout,
            "top": [{"rang": i, **(p.reoptimization or {}), "total": p.tac_with_layout,
                     "n_units": p.n_units} for i, p in enumerate(polis, start=1)],
        }
        best.elite = res.elite
        return best
    res = solve_yang2025(case, n_stages, layout=layout, **kwargs)
    if reoptimize and res.tac is not None:
        res = reoptimize_flows(
            case, res, layout, n_stages=n_stages,
            substream_bounds=kwargs.get("substream_bounds", "parent"), nlp_layout=nlp_layout,
            idle_extreme=kwargs.get("idle_extreme", "enforced"),
        )
    return res


# ---------------------------------------------------------------------------
# Implantation
# ---------------------------------------------------------------------------


def build_layout(
    case: HenCase,
    positions: Mapping[str, Sequence[float]],
    *,
    pipe_cost_per_m: float = DEFAULT_PIPE_COST,
    heat_loss: bool = True,
    elec_price: float = 0.10,
    u_loss: float | None = None,
    dn_exponent: float = 0.6,
    physics: str = "article",
    insulation: str = "laine minérale",
    insulation_thickness: float = 0.04,
    line_pressure_pa: float = 20e5,
    routing: Any = None,
    loss_side: str = "both",
    leg_temperatures: str | None = None,
    series_header: str | None = None,
    emissivity: float | None = None,
    **piping: Any,
) -> PlantLayout:
    """Assemble une implantation : positions ``{nom: (x, y, z)}`` [m] + coûts.

    Les déperditions sont valorisées au coût des utilités MARGINALES du cas (les moins
    chères). Les valeurs par défaut sont celles de l'article : des ordres de grandeur
    déclarés, à remplacer par les données du site (voir `PipingCostParams`).

    ``physics="article"`` (défaut) : déperdition à conductance linéique constante
    ``u_loss`` (1,5 W/(m·K) si omis). ``physics="esm"`` : perte de charge, DN nominal et
    déperditions calculés par les classes de la librairie (`PlantLayout.physics`) ;
    l'isolant est alors décrit par ``insulation`` / ``insulation_thickness`` [m] et
    ``u_loss`` est refusé (il serait ignoré). ``emissivity`` : émissivité de la surface isolée
    (``physics="esm"`` seulement ; ``None`` = 0,01, valeur de la classe).
    """
    if physics == "esm" and u_loss is not None:
        raise ValueError(
            "physics='esm' calcule la déperdition depuis l'isolant : ne pas passer u_loss "
            "(utiliser insulation / insulation_thickness)"
        )
    if physics != "esm" and emissivity is not None:
        raise ValueError("emissivity n'agit qu'avec physics='esm' (elle serait ignorée)")
    if u_loss is None:
        u_loss = 1.5
    piping.setdefault("annualization_factor", float(case.cost["annual"]))
    cost = PipingCostParams(
        pipe_cost_per_m=pipe_cost_per_m,
        elec_price_per_kWh=elec_price,
        pipe_dn_exponent=dn_exponent,
        **piping,
    )
    if heat_loss:
        hot_price = min(u.unit_cost for u in case.hot_utilities)
        cold_price = min(u.unit_cost for u in case.cold_utilities)
        loss = heat_loss_params_from_utilities(
            hot_price,
            cold_price,
            u_loss_w_per_mK=u_loss,
            insulation=insulation,
            insulation_thickness_m=insulation_thickness,
            loss_side=loss_side,
            leg_temperatures=leg_temperatures,
        )
        if emissivity is not None:
            loss = replace(loss, emissivity=float(emissivity))
    else:
        loss = HeatLossParams(enabled=False)
    coords = {str(k): tuple(float(v) for v in xyz) for k, xyz in positions.items()}
    return PlantLayout(
        positions=coords,
        piping=cost,
        heat_loss=loss,
        physics=physics,
        line_pressure_pa=line_pressure_pa,
        routing=routing,
        series_header=series_header,
    )


def synthetic_positions(case: HenCase, scale: float = 1.0) -> dict[str, tuple[float, float, float]]:
    """Implantation synthétique de l'article [m] : chauds à x=0, froids à x=120,
    utilités chaudes à x=-60, froides à x=180 ; ``scale`` (λ) dilate tout le site.

    λ = 0 ramène tous les courants au même point : la méthode de l'article doit alors
    redonner l'optimum de Yang (contrôle de réduction).
    """
    lam = float(scale)
    coords: dict[str, tuple[float, float, float]] = {}
    for i, s in enumerate(case.hot):
        coords[s.name] = (0.0, lam * 30.0 * i, 0.0)
    for j, s in enumerate(case.cold):
        coords[s.name] = (lam * 120.0, lam * 30.0 * j, 0.0)
    for n, u in enumerate(case.hot_utilities):
        coords[u.name] = (lam * -60.0, lam * 10.0 * n, 0.0)
    for m, u in enumerate(case.cold_utilities):
        coords[u.name] = (lam * 180.0, lam * (60.0 + 20.0 * m), 0.0)
    return coords


def synthetic_layout(case: HenCase, scale: float = 1.0, **kwargs: Any) -> PlantLayout:
    """`build_layout` sur l'implantation synthétique de l'article (`synthetic_positions`)."""
    return build_layout(case, synthetic_positions(case, scale), **kwargs)


# ---------------------------------------------------------------------------
# Balayage de sensibilité (protocole de validation de l'article)
# ---------------------------------------------------------------------------


def _stats(xs: list[float]) -> dict[str, float]:
    return {
        "mean": statistics.fmean(xs),
        "min": min(xs),
        "max": max(xs),
        "sd": statistics.stdev(xs) if len(xs) > 1 else 0.0,
        "n": len(xs),
    }


@dataclass
class LayoutSweepResult:
    """Résultats d'un balayage : optimum aveugle (Yang) vs layout-aware, par graine."""

    case: HenCase
    blind: dict[int, HenResult]
    aware: list[tuple[dict[str, Any], HenResult]]
    layout_kwargs: dict[str, Any] = field(default_factory=dict)

    def _plant(self, point: Mapping[str, Any]) -> PlantLayout:
        kw = {**self.layout_kwargs, "pipe_cost_per_m": point["price"]}
        return synthetic_layout(self.case, point["scale"], **kw)

    def summary(self) -> list[dict[str, Any]]:
        """Gain du layout-aware sur l'optimum aveugle RE-CHIFFRÉ sur la même implantation."""
        groups: dict[tuple[float, float], list[dict[str, float]]] = {}
        for point, r in self.aware:
            b = self.blind.get(point["seed"])
            if b is None or b.tac is None or r.tac is None:
                continue
            plant = self._plant(point)
            b_layout = network_layout_cost(b.exchangers, plant).total_annual
            b_total = b.tac + b_layout
            a_total = r.tac + r.layout_annual
            groups.setdefault((point["scale"], point["price"]), []).append(
                {
                    "gain_pct": 100.0 * (b_total - a_total) / b_total if b_total else 0.0,
                    "tac_penalty_pct": 100.0 * (r.tac - b.tac) / b.tac,
                    "blind_units": b.n_units,
                    "aware_units": r.n_units,
                }
            )
        return [
            {
                "scale": lam,
                "price": price,
                "n_seeds": len(g),
                **{k: _stats([x[k] for x in g]) for k in g[0]},
            }
            for (lam, price), g in sorted(groups.items())
        ]

    def envelope(self) -> list[dict[str, Any]]:
        """Écart de chaque optimum layout-aware au MEILLEUR réseau connu sur la même
        implantation (tous réseaux trouvés re-chiffrés) : borne INFÉRIEURE de la
        sous-optimalité du GA (Proposition 3 de l'article)."""
        nets = [b for b in self.blind.values() if b.tac is not None]
        nets += [r for _, r in self.aware if r.tac is not None]
        rows = []
        for point, r in self.aware:
            if r.tac is None:
                continue
            plant = self._plant(point)
            found = r.tac + r.layout_annual
            best = min(n.tac + network_layout_cost(n.exchangers, plant).total_annual for n in nets)
            rows.append({**point, "found": found, "envelope": best, "gap_pct": 100.0 * (found / best - 1.0)})
        return rows


def layout_sweep(
    case: HenCase,
    *,
    scales: Sequence[float] = (0.0, 0.25, 0.5, 1.0, 2.0),
    prices: Sequence[float] = (100.0, 200.0, 400.0),
    seeds: Sequence[int] = (1, 2, 3, 4, 5),
    n_stages: int | None = None,
    pop_size: int = 10,
    max_gen: int = 4,
    on_run: Any = None,
    **layout_kwargs: Any,
) -> LayoutSweepResult:
    """Balayage de sensibilité de la méthode de l'article (séquentiel).

    Pour chaque graine, l'optimum AVEUGLE (Yang, implantation ignorée) est calculé une
    fois, puis re-chiffré sur chaque implantation ; l'optimum layout-aware est calculé
    pour chaque point (λ, prix). Grille par défaut = celle de l'article (cas Ex1).
    Coûteux : 5 graines × 14 points ≈ 75 optimisations ; réduire la grille pour un essai.
    """
    blind: dict[int, HenResult] = {}
    aware: list[tuple[dict[str, Any], HenResult]] = []
    for s in seeds:
        blind[s] = solve_yang2025(case, n_stages, pop_size=pop_size, max_gen=max_gen, seed=s)
        if on_run:
            on_run({"kind": "blind", "seed": s}, blind[s])
        for lam in scales:
            for price in prices:
                if lam == 0.0 and price != prices[len(prices) // 2]:
                    continue  # contrôle de réduction : un seul prix suffit
                point = {"scale": float(lam), "price": float(price), "seed": s}
                plant = synthetic_layout(case, lam, pipe_cost_per_m=price, **layout_kwargs)
                r = solve_layout_aware(case, plant, n_stages, pop_size=pop_size, max_gen=max_gen, seed=s)
                aware.append((point, r))
                if on_run:
                    on_run({"kind": "aware", **point}, r)
    return LayoutSweepResult(case=case, blind=blind, aware=aware, layout_kwargs=dict(layout_kwargs))


__all__ = [
    "CASES",
    "solver_environment",
    "DEFAULT_PIPE_COST",
    "HenCase",
    "HenResult",
    "LayoutSweepResult",
    "PlantLayout",
    "PipingCostParams",
    "STANDARD_VELOCITY_M_S",
    "HeatLossParams",
    "Topology",
    "build_layout",
    "case_from_dataframe",
    "case_to_dataframe",
    "layout_sweep",
    "load_case",
    "network_layout_cost",
    "solve_published",
    "reoptimize_flows",
    "solve_layout_hybrid",
    "polish_with_layout",
    "topology_of",
    "case_layout",
    "published_network_tac",
    "solve_layout_aware",
    "solve_yang2025",
    "synthetic_layout",
    "synthetic_positions",
]
