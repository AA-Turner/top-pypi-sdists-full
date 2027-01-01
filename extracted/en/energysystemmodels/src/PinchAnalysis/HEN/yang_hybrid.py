"""Cadre hybride Yang et al. (2025) — open-source pur-Python (GEKKO/IPOPT + pymoo).

Story 8-4 (pivot evidence-based 2026-05-31). Reproduit la methode de Yang :

  - Modele inner = SWS etendu non-isotherme (Eqs 5-43). Les branches d'un split se
    remelangent a chaque etage MAIS a une **temperature d'etage `Tj,k` LIBRE** (variable),
    et la cible n'est PAS imposee a l'etage 1 : un **chauffeur extreme** (Eq.10) et un
    **refroidisseur extreme** (Eq.9) ferment l'ecart. C'est la correction qui leve le
    plateau +38% du modele precedent (voir memoire project_yang_ex1_rootcause_boundary).
  - Cout EXACT : ``TAC = sum util_cost*Q + Kf*(Cf*units + Ca*sum Area**beta)`` (Eq.42),
    LMTD de Chen (Eq.43).
  - Outer GA (pymoo) : optimise la TOPOLOGIE encodee en HEV (entiers), sous-problemes
    filtres par les ensembles de faisabilite HCP/HCU/HUC (Eqs 1-3) -> aucune penalite.

Pour beta=1 sans cout fixe (Ex1), l'inner est un NLP continu pur (IPOPT). gekko embarque
IPOPT/APOPT : 100 % pip, NFR-27 (extra ``[gekko]``).
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Any

from .errors import MissingOptionalDependencyError
from .layout import PlantLayout, network_layout_cost
from .network import Exchanger
from .timing import COUNTERS as _COUNTERS

if TYPE_CHECKING:
    from .streams import (
        ColdStream,
        ColdUtility,
        HotStream,
        HotUtility,
    )

# Cles de topologie (HEV decode)
ProcKey = tuple[str, str, int]  # (hot, cold, stage)
HeatKey = tuple[str, str, int]  # (hot_utility, cold, stage)
CoolKey = tuple[str, str, int]  # (cold_utility, hot, stage)


def _u(h1: float, h2: float) -> float:
    """Coefficient global U = 1/(1/h1 + 1/h2)."""
    return 1.0 / (1.0 / h1 + 1.0 / h2)


def _lin(t0: float, t1: float, k: int, n: int) -> float:
    return t0 + (t1 - t0) * (k - 1) / n


@dataclass(frozen=True)
class Topology:
    """Topologie figee transmise a l'inner (HEV decode). Vide => superstructure complete."""

    proc: frozenset[ProcKey] = frozenset()
    heat: frozenset[HeatKey] = frozenset()
    cool: frozenset[CoolKey] = frozenset()
    full: bool = False  # True => toutes les combinaisons faisables actives (relaxation)


@dataclass
class InnerResult:
    status: str
    tac: float | None
    exchangers: list[Exchanger] = field(default_factory=list)
    utility_loads: dict[str, float] = field(default_factory=dict)
    total_area: float = 0.0
    n_splits: int = 0
    gap_pct: float = 0.0  # gap d'optimalite (n/a pour le GA -> 0.0) ; compat reporting
    layout_annual: float = 0.0
    """Coût annuel d'implantation (tuyaux + pompage + déperditions) [USD/an].

    Renseigné seulement si le solveur a été appelé avec ``layout=`` (Story 2-7).
    C'est ce qu'il faut AJOUTER à ``tac`` pour obtenir le coût total du projet.
    """

    layout_breakdown: dict[str, float] = field(default_factory=dict)
    """Détail du coût layout (``LayoutCostReport.summary()``) — sérialisable JSON."""

    tac_exact: float | None = None
    """TAC « de rapport » : même point de fonctionnement, aires en LMTD EXACTE (Éq. 43).

    ``tac`` est l'objectif optimisé, aires calculées par la moyenne de Chen (Éq. 42).
    Yang et al. (2025) optimisent en Chen mais PUBLIENT aires et TAC en LMTD exacte :
    c'est ``tac_exact`` qu'il faut comparer aux valeurs publiées (Ex2 : 1 116 853,1
    contre 1 116 852 publié, quand ``tac`` vaut 1 119 899 — écart de pure métrique,
    docs/article-layout/verification-cas-tests.md).
    """

    total_area_exact: float = 0.0
    """Aire totale [m²] en LMTD exacte (pendant de ``total_area``, en Chen)."""

    elite: list = field(default_factory=list)
    """Les ``keep_top`` meilleurs individus DISTINCTS du GA (`hybrid_ga_yang`), du meilleur
    au moins bon, celui-ci compris ; vide si ``keep_top=0`` (défaut)."""

    extreme_approach_active: list = field(default_factory=list)
    """Courants dont la température avant l'utilité EXTRÊME bute sur le ΔTmin de cette
    utilité, au-delà de leur cible (ajout du 24/12/2026). La récupération y est plafonnée par
    la présence de l'appareil : voir ``idle_extreme="released"`` de :func:`solve_inner_nlp`."""

    released_extremes: list = field(default_factory=list)
    """Courants dont l'utilité extrême a été retirée par ``idle_extreme="released"``."""

    @property
    def n_units(self) -> int:
        return len(self.exchangers)

    @property
    def tac_with_layout(self) -> float | None:
        """TAC thermodynamique + coût d'implantation (None si non résolu)."""
        return None if self.tac is None else self.tac + self.layout_annual


def feasible_sets(
    hot: list[HotStream],
    cold: list[ColdStream],
    hot_utils: list[HotUtility],
    cold_utils: list[ColdUtility],
    dt_min: float,
) -> tuple[set[tuple[str, str]], set[tuple[str, str]], set[tuple[str, str]]]:
    """Ensembles de faisabilite HCP/HCU/HUC de Yang (Eqs 1-3), mecanisme anti-divergence.

    HCP : (i,j) process-process faisables   Tin_i - Tin_j >= dtmin
    HCU : (m,i) refroidisseur-process        Tin_i - Tcuin_m >= dtmin
    HUC : (n,j) chauffeur-process            Thuin_n - Tin_j >= dtmin
    Seuls ces appariements sont generes -> aucune topologie infaisable, aucune penalite.
    """
    hcp = {(i.name, j.name) for i in hot for j in cold if i.t_in - j.t_in >= dt_min}
    hcu = {(m.name, i.name) for m in cold_utils for i in hot if i.t_in - m.t_in >= dt_min}
    huc = {(n.name, j.name) for n in hot_utils for j in cold if n.t_in - j.t_in >= dt_min}
    return hcp, hcu, huc


def solve_inner_nlp(
    hot: list[HotStream],
    cold: list[ColdStream],
    hot_utils: list[HotUtility],
    cold_utils: list[ColdUtility],
    n_stages: int,
    topology: Topology,
    *,
    dt_min: float = 1.0,
    area_coef: float = 800.0,
    area_exp: float = 1.0,
    annual: float = 0.298,
    fixed_cost: float = 0.0,
    max_iter: int = 5000,
    extreme_utilities: dict[str, str] | None = None,
    substream_bounds: str = "parent",
    layout_nlp: Any = None,
    heater_area_coef: float | None = None,
    ipopt_start: str = "default",
    start_loads: Any = None,
    idle_extreme: str = "enforced",
    rank_layout: Any = None,
) -> InnerResult:
    """Resout le sous-probleme non-isotherme (SWS etendu, Eqs 5-43) a topologie figee.

    ``idle_extreme`` (ajout ESM du 24/12/2026, demande de la loop-article) : pincement de
    l'utilite EXTREME d'un courant.
    ``"enforced"`` (defaut, inchange au bit pres) : ``Th[i, Ns+1] >= T_sortie_utilite + dt_min``
    meme si l'appareil ne sert pas ; un courant chaud ne peut donc pas etre refroidi plus bas
    par recuperation (laiterie de l'article : 27 degC pour une cible de 20 degC).
    ``"released"`` : le pincement ne vaut que si l'appareil est charge. Les deux cas (appareil
    charge et pince, ou absent et cible atteinte par echange) forment deux domaines DISJOINTS :
    une relaxation continue resterait dans le premier. Ils sont donc resolus tous les deux, en
    retirant l'utilite des courants ou la contrainte est active (tous, puis un par un), et le
    moins cher est rendu : jamais plus cher que ``"enforced"``. Cout : quelques NLP de plus,
    seulement quand la contrainte est active ou que le premier NLP echoue.
    ``rank_layout`` : implantation dont le cout departage ces variantes (celui de
    ``layout_nlp`` par defaut) ; sans effet avec ``"enforced"``.

    ``ipopt_start`` / ``start_loads`` (ajout ESM du 12/12/2026, Huang Ex1 non convergent
    sous Linux, article §11.4) : ``"default"`` (inchange) laisse sans valeur initiale les
    temperatures de sortie des branches (th, tc, tch, thc) ; gekko leur donne 0, hors
    bornes, et chaque executable APMonitor/IPOPT embarque (Windows, Linux, macOS) les y
    ramene a sa facon : le point de depart, donc la convergence, depend de la plateforme.
    ``start_loads`` = ``{(chaud, froid, etage): charge kW}`` (reseau publie) fournit un
    point EXPLICITE et deterministe : charges publiees, debits partages a parts egales
    entre les branches d'un etage, temperatures d'etage et de branche par bilan, utilites
    extremes = reste. Avec ``"default"``, ce point n'est essaye qu'en QUATRIEME, si les
    trois strategies echouent (un calcul qui convergeait reste identique au bit pres) ;
    ``"published"`` le prend des le premier essai.

    ``heater_area_coef`` (ajout ESM du 2026-12-12) : coefficient d'aire PROPRE aux
    chauffeurs (Yee & Grossmann 1990, Ex. 1 : 1 200 pour 1 000). ``None`` (defaut) :
    ``area_coef`` pour tous les echangeurs (inchange).

    ``layout_nlp`` (ajout ESM du 2026-12-12, limite n°1 de l'article) : une
    ``PlantLayout`` dont le cout d'implantation est porte DANS l'objectif du NLP, pour que
    debits, charges et temperatures soient reoptimises en sa presence (voir
    :func:`_add_layout_terms`). ``None`` (defaut) : inchange.

    ``substream_bounds`` (ajout ESM du 2026-12-12) : bornes des temperatures de sortie
    des BRANCHES procede. ``"parent"`` (defaut, inchange) : bornes du courant parent
    [T_out, T_in], comme Yee & Grossmann (1990) et Yang et al. (2025). ``"huang2012"`` :
    bornes relachees de Huang, Al-mutairi & Karimi (2012), Chem. Eng. Sci. 73:30-43 —
    une branche chaude peut descendre SOUS la temperature finale de son parent (et une
    branche froide monter au-dessus), seuls les ecarts d'approche (>= dt_min) et le
    melange en sortie d'etage limitant (Ex3 : branche de H2 a 46,9 C pour 60 C final).

    ``extreme_utilities`` force, courant par courant, l'utilite du chauffeur/refroidisseur
    EXTREME (``{"H1": "CW"}``, ou ``{"H1": None}`` : aucune) au lieu de la regle « la moins chere » (deviation
    documentee vs Eq. 4, cf. plus bas). Sert a evaluer un reseau publie dont le choix
    d'utilite extreme differe de cette regle (Yang Ex2, Fig. 6 : CW sur H1, pas AC).

    ``topology.full=True`` => relaxation : toutes les combinaisons faisables (HCP/HCU/HUC)
    sont actives, l'inner est un NLP que IPOPT minimise (les charges inutiles -> ~0).
    Sinon seuls les appariements de ``topology`` existent (reduced inner du GA).
    """
    if idle_extreme not in ("enforced", "released"):
        raise ValueError(f"idle_extreme inconnu : {idle_extreme!r} ('enforced' ou 'released')")
    if idle_extreme == "released":
        return _solve_released(
            hot, cold, hot_utils, cold_utils, n_stages, topology, extreme_utilities,
            layout_nlp if rank_layout is None else rank_layout,
            dict(dt_min=dt_min, area_coef=area_coef, area_exp=area_exp, annual=annual,
                 fixed_cost=fixed_cost, max_iter=max_iter, substream_bounds=substream_bounds,
                 layout_nlp=layout_nlp, heater_area_coef=heater_area_coef,
                 ipopt_start=ipopt_start, start_loads=start_loads),
        )
    _COUNTERS["nlp_solves"] += 1
    try:
        from gekko import GEKKO
    except ImportError as e:  # pragma: no cover - depend de l'extra [gekko]
        raise MissingOptionalDependencyError(
            "gekko requis : pip install gekko  (IPOPT embarque, open-source ; requis par energysystemmodels)"
        ) from e

    H = {s.name: s for s in hot}
    C = {s.name: s for s in cold}
    HU = {u.name: u for u in hot_utils}
    CU = {u.name: u for u in cold_utils}
    ST = list(range(1, n_stages + 1))
    LOC = list(range(1, n_stages + 2))
    span = max(s.t_in for s in hot) - min(s.t_in for s in cold)

    hcp, hcu, huc = feasible_sets(hot, cold, hot_utils, cold_utils, dt_min)

    if topology.full:
        proc = {(i, j, k) for (i, j) in hcp for k in ST}
        heat = {(n, j, k) for (n, j) in huc for k in ST}
        cool = {(m, i, k) for (m, i) in hcu for k in ST}
    else:
        proc, heat, cool = set(topology.proc), set(topology.heat), set(topology.cool)

    # DETERMINISME (indispensable). Les appariements vivent dans des `set` : leur ordre
    # d'iteration depend du hachage des chaines, RANDOMISE a chaque processus Python.
    # Cet ordre fixe celui des variables et des equations soumises a IPOPT, donc l'optimum
    # LOCAL atteint sur ce NLP non convexe : sans tri, une meme graine de GA rendait des
    # TAC differents d'un run a l'autre (mesure : 96 982 / 96 476 / 96 982 sur la meme
    # config, identiques sous PYTHONHASHSEED=0). On construit donc TOUJOURS le modele
    # dans l'ordre trie ; les `set` ne servent plus qu'aux tests d'appartenance.
    proc_ord = sorted(proc)
    heat_ord = sorted(heat)
    cool_ord = sorted(cool)

    # DEVIATION DOCUMENTEE vs Eq.4. Yang garde, dans l'inner, des BINAIRES pour le choix
    # de l'utilite des chauffeurs/refroidisseurs extremes ; nous choisissons directement
    # la moins chere au cout unitaire, ce qui rend l'inner purement continu (IPOPT).
    # Ce n'est pas exact en toute generalite : une utilite plus chaude coute plus cher en
    # OPEX mais donne un plus grand ecart de temperature, donc moins d'aire et moins de
    # CAPEX. Verification sur Ex2 (chauffeur extreme de C2, Tc1~150 : Q~1650 kW) ->
    # MPS 82 500 OPEX + 27 016 CAPEX contre HPS 115 500 + 15 585 : MPS gagne de ~21 600
    # $/an. L'OPEX domine largement tant que Ca/Cf restent petits devant les couts
    # d'utilite (cas publies Ex1-4). A rouvrir si ce rapport change : il faudrait alors
    # porter le choix d'utilite extreme dans le HEV (un gene par courant).
    # CONTRE-EXEMPLE (2026-11-28) : refroidisseur extreme de H1 sur Ex2. La regle choisit AC
    # (5 $/kW.an) ; Yang (Fig. 6, Table 5) choisit CW (10 $/kW.an, plus grand ecart de T).
    # Sur la topologie publiee, CW force donne 1 119 899 $/an contre 1 120 396 avec AC et
    # retrouve les charges de Table 5 a 0,02 kW pres ; avec AC on retrouve en fait le reseau
    # de Na et al. 2015. La regle n'est donc PAS exacte sur Ex2 : `extreme_utilities=`
    # permet de forcer le choix ; le porter dans le HEV reste a faire
    # (validation/results/yang_ex2_fig6_extreme_utility.json).
    # chauffeur extreme : utilite la moins chere atteignant Tout_j (Thuin - Tout_j >= dtmin)
    ext_heater: dict[str, str | None] = {}
    for j in C:
        cands = [n for n in HU if HU[n].t_in - C[j].t_out >= dt_min]
        ext_heater[j] = min(cands, key=lambda n: HU[n].unit_cost) if cands else None
    # refroidisseur extreme : CU la moins chere refroidissant Tout_i (Tout_i - Tcuin >= dtmin,
    # contrainte d'extremite cote froid du contre-courant). Exclut une CU trop chaude.
    ext_cooler: dict[str, str | None] = {}
    for i in H:
        cands = [m for m in CU if H[i].t_out - CU[m].t_in >= dt_min]
        ext_cooler[i] = min(cands, key=lambda m: CU[m].unit_cost) if cands else None
    no_extreme: set[str] = set()
    for name, util in (extreme_utilities or {}).items():
        if util is None and (name in H or name in C):
            # Ajout ESM (2026-12-12) : aucune utilite extreme sur ce courant -- evaluation
            # d'un reseau publie qui n'en a pas (Huang et al. 2012, Fig. 3-4). Sans cela,
            # l'inner, qui ne voit pas le cout fixe des unites, glisse une utilite de
            # quelques kW pour economiser de l'aire. La cible est alors imposee.
            no_extreme.add(name)
            if name in H:
                ext_cooler[name] = None
            else:
                ext_heater[name] = None
        elif name in H and util in CU:
            ext_cooler[name] = util
        elif name in C and util in HU:
            ext_heater[name] = util
        else:
            raise ValueError(f"extreme_utilities : {name!r} -> {util!r} incoherent")

    m = GEKKO(remote=False)

    Th = {
        (i, k): m.Var(lb=H[i].t_out, ub=H[i].t_in, value=_lin(H[i].t_in, H[i].t_out, k, n_stages))
        for i in H
        for k in LOC
    }
    Tc = {
        (j, k): m.Var(lb=C[j].t_in, ub=C[j].t_out, value=_lin(C[j].t_out, C[j].t_in, k, n_stages))
        for j in C
        for k in LOC
    }
    for i in H:
        m.Equation(Th[(i, 1)] == H[i].t_in)
    for j in C:
        m.Equation(Tc[(j, n_stages + 1)] == C[j].t_in)
        m.Equation(Tc[(j, 1)] <= C[j].t_out)  # Tj,1 LIBRE ; chauffeur extreme ferme l'ecart
    for i in H:
        for k in ST:
            m.Equation(Th[(i, k)] >= Th[(i, k + 1)])
    for j in C:
        for k in ST:
            m.Equation(Tc[(j, k)] >= Tc[(j, k + 1)])

    # branches actives uniquement
    fh = {key: m.Var(lb=0, ub=H[key[0]].mcp, value=H[key[0]].mcp) for key in proc_ord}
    if substream_bounds == "parent":
        th_lb = {key: H[key[0]].t_out for key in proc_ord}
        tc_ub = {key: C[key[1]].t_out for key in proc_ord}
    elif substream_bounds == "huang2012":
        th_lb = {key: C[key[1]].t_in + dt_min for key in proc_ord}
        tc_ub = {key: H[key[0]].t_in - dt_min for key in proc_ord}
    else:
        raise ValueError(f"substream_bounds inconnu : {substream_bounds!r} ('parent' ou 'huang2012')")
    th = {key: m.Var(lb=th_lb[key], ub=H[key[0]].t_in) for key in proc_ord}
    if ipopt_start not in ("default", "published"):
        raise ValueError(f"ipopt_start inconnu : {ipopt_start!r} ('default' ou 'published')")
    if ipopt_start == "published" and not start_loads:
        raise ValueError("ipopt_start='published' exige start_loads (charges du reseau publie)")
    fc = {key: m.Var(lb=0, ub=C[key[1]].mcp, value=C[key[1]].mcp) for key in proc_ord}
    tc = {key: m.Var(lb=C[key[1]].t_in, ub=tc_ub[key]) for key in proc_ord}
    q = {key: m.Var(lb=0, value=20) for key in proc_ord}

    fch = {key: m.Var(lb=0, ub=C[key[1]].mcp, value=0.5) for key in heat_ord}
    tch = {key: m.Var(lb=C[key[1]].t_in, ub=C[key[1]].t_out) for key in heat_ord}
    qh = {key: m.Var(lb=0, value=1) for key in heat_ord}

    fhc = {key: m.Var(lb=0, ub=H[key[1]].mcp, value=0.5) for key in cool_ord}
    thc = {key: m.Var(lb=H[key[1]].t_out, ub=H[key[1]].t_in) for key in cool_ord}
    qc = {key: m.Var(lb=0, value=1) for key in cool_ord}

    qcu = {i: m.Var(lb=0, value=50) for i in H if ext_cooler[i]}
    qhu = {j: m.Var(lb=0, value=50) for j in C if ext_heater[j]}

    # bilans cote chaud + melange non-isotherme (Eqs 7, 21)
    for i in H:
        Fi = H[i].mcp
        for k in ST:
            outs_p = [j for j in C if (i, j, k) in proc]
            outs_c = [mm for mm in CU if (mm, i, k) in cool]
            if not outs_p and not outs_c:
                m.Equation(Th[(i, k + 1)] == Th[(i, k)])  # bypass
                continue
            m.Equation(
                sum(fh[(i, j, k)] for j in outs_p) + sum(fhc[(mm, i, k)] for mm in outs_c) == Fi
            )
            m.Equation(
                Fi * Th[(i, k + 1)]
                == sum(fh[(i, j, k)] * th[(i, j, k)] for j in outs_p)
                + sum(fhc[(mm, i, k)] * thc[(mm, i, k)] for mm in outs_c)
            )
            for j in outs_p:
                m.Equation(q[(i, j, k)] == fh[(i, j, k)] * (Th[(i, k)] - th[(i, j, k)]))
            for mm in outs_c:
                m.Equation(qc[(mm, i, k)] == fhc[(mm, i, k)] * (Th[(i, k)] - thc[(mm, i, k)]))
        if ext_cooler[i]:
            m.Equation(qcu[i] == Fi * (Th[(i, n_stages + 1)] - H[i].t_out))
        elif i in no_extreme:
            m.Equation(Th[(i, n_stages + 1)] == H[i].t_out)

    # bilans cote froid + melange non-isotherme (Eqs 8, 22)
    for j in C:
        Fj = C[j].mcp
        for k in ST:
            ins_p = [i for i in H if (i, j, k) in proc]
            ins_h = [n for n in HU if (n, j, k) in heat]
            if not ins_p and not ins_h:
                m.Equation(Tc[(j, k)] == Tc[(j, k + 1)])  # bypass
                continue
            m.Equation(sum(fc[(i, j, k)] for i in ins_p) + sum(fch[(n, j, k)] for n in ins_h) == Fj)
            m.Equation(
                Fj * Tc[(j, k)]
                == sum(fc[(i, j, k)] * tc[(i, j, k)] for i in ins_p)
                + sum(fch[(n, j, k)] * tch[(n, j, k)] for n in ins_h)
            )
            for i in ins_p:
                m.Equation(q[(i, j, k)] == fc[(i, j, k)] * (tc[(i, j, k)] - Tc[(j, k + 1)]))
            for n in ins_h:
                m.Equation(qh[(n, j, k)] == fch[(n, j, k)] * (tch[(n, j, k)] - Tc[(j, k + 1)]))
        if ext_heater[j]:
            m.Equation(qhu[j] == Fj * (C[j].t_out - Tc[(j, 1)]))
        elif j in no_extreme:
            m.Equation(Tc[(j, 1)] == C[j].t_out)

    # aires + LMTD Chen + approches >= dtmin (sur matchs actifs)
    areas: list[Any] = []
    heater_areas: list[Any] = []

    lm_wide: list[tuple[Any, float]] = []  # (LMTD, borne élargie) des échangeurs d'utilité

    def add_area(qv: Any, uu: float, dt1: Any, dt2: Any, heater: bool = False,
                 dt_max: float | None = None) -> None:
        if not isinstance(dt1, (int, float)):
            m.Equation(dt1 >= dt_min)
        if not isinstance(dt2, (int, float)):
            m.Equation(dt2 >= dt_min)
        lm = m.Var(lb=dt_min, ub=span, value=30)
        if dt_max is not None and dt_max > span:
            lm_wide.append((lm, float(dt_max)))
        av = m.Var(lb=0, value=5)
        m.Equation(lm**3 == dt1 * dt2 * (dt1 + dt2) / 2.0)
        m.Equation(av * uu * lm == qv)
        (heater_areas if heater and heater_area_coef is not None else areas).append(av)

    for i, j, k in proc_ord:
        add_area(
            q[(i, j, k)],
            _u(H[i].h, C[j].h),
            Th[(i, k)] - tc[(i, j, k)],
            th[(i, j, k)] - Tc[(j, k + 1)],
        )
    for n, j, k in heat_ord:
        add_area(
            qh[(n, j, k)],
            _u(HU[n].h, C[j].h),
            HU[n].t_in - tch[(n, j, k)],
            HU[n].t_out - Tc[(j, k + 1)],
            heater=True,
            dt_max=HU[n].t_in - C[j].t_in,
        )
    for mm, i, k in cool_ord:
        add_area(
            qc[(mm, i, k)],
            _u(H[i].h, CU[mm].h),
            Th[(i, k)] - CU[mm].t_out,
            thc[(mm, i, k)] - CU[mm].t_in,
            dt_max=H[i].t_in - CU[mm].t_in,
        )
    for j in C:
        ehj = ext_heater[j]
        if ehj:
            add_area(
                qhu[j], _u(HU[ehj].h, C[j].h), HU[ehj].t_in - C[j].t_out, HU[ehj].t_out - Tc[(j, 1)],
                heater=True, dt_max=HU[ehj].t_in - C[j].t_in,
            )
    for i in H:
        eci = ext_cooler[i]
        if eci:
            add_area(
                qcu[i],
                _u(H[i].h, CU[eci].h),
                Th[(i, n_stages + 1)] - CU[eci].t_out,
                H[i].t_out - CU[eci].t_in,
                dt_max=H[i].t_in - CU[eci].t_in,
            )

    opex = (
        sum(CU[eci].unit_cost * qcu[i] for i in H if (eci := ext_cooler[i]))
        + sum(HU[ehj].unit_cost * qhu[j] for j in C if (ehj := ext_heater[j]))
        + sum(HU[n].unit_cost * qh[(n, j, k)] for (n, j, k) in heat_ord)
        + sum(CU[mm].unit_cost * qc[(mm, i, k)] for (mm, i, k) in cool_ord)
    )
    # cout d'aire ; pour beta<1 (concave), `aire**beta` a une derivee infinie en aire->0
    # (non-convergence IPOPT). On borne le gradient via `(aire+eps)**beta` : negligeable
    # pour les aires actives (>> eps), aucun effet pour beta>=1 ni sur la faisabilite.
    eps = 1e-3 if area_exp < 1.0 else 0.0
    area_term = sum((av + eps) ** area_exp for av in areas)
    capital = annual * (fixed_cost * len(areas) + area_coef * area_term)
    if heater_areas:
        capital = capital + annual * (
            fixed_cost * len(heater_areas)
            + heater_area_coef * sum((av + eps) ** area_exp for av in heater_areas)
        )
    thermo: Any = None
    if layout_nlp is None:
        m.Minimize(opex + capital)  # chemin historique, inchange
    else:
        layout_cost = _add_layout_terms(
            m, layout_nlp, H, C, HU, CU, n_stages, proc_ord, heat_ord, cool_ord, ext_heater,
            ext_cooler, Th, Tc, th, tc, tch, thc, fh, fc, fch, fhc, qh, qc, qhu, qcu,
        )
        thermo = m.Intermediate(opex + capital)
        m.Minimize(thermo + layout_cost)
    def _start_published() -> None:
        """Point de depart explicite depuis ``start_loads`` (voir docstring)."""
        loads = {(h, c, int(k)): float(v) for (h, c, k), v in start_loads.items()}

        def put(v: Any, x: float) -> None:
            lo = v.LOWER if v.LOWER is not None else -1e30
            hi = v.UPPER if v.UPPER is not None else 1e30
            v.value = min(max(x, lo), hi)

        th_k = {(i, 1): H[i].t_in for i in H}
        for i in H:
            for k in ST:
                th_k[(i, k + 1)] = th_k[(i, k)] - sum(
                    loads.get(key, 0.0) for key in proc_ord if key[0] == i and key[2] == k) / H[i].mcp
        tc_k = {(j, n_stages + 1): C[j].t_in for j in C}
        for j in C:
            for k in reversed(ST):
                tc_k[(j, k)] = tc_k[(j, k + 1)] + sum(
                    loads.get(key, 0.0) for key in proc_ord if key[1] == j and key[2] == k) / C[j].mcp
        for key, v in Th.items():
            put(v, th_k[key])
        for key, v in Tc.items():
            put(v, tc_k[key])
        for (i, j, k) in proc_ord:
            nb_h = sum(1 for key in proc_ord if key[0] == i and key[2] == k)
            nb_c = sum(1 for key in proc_ord if key[1] == j and key[2] == k)
            qv = loads.get((i, j, k), 0.0)
            put(fh[(i, j, k)], H[i].mcp / nb_h)
            put(fc[(i, j, k)], C[j].mcp / nb_c)
            put(q[(i, j, k)], qv)
            put(th[(i, j, k)], th_k[(i, k)] - qv * nb_h / H[i].mcp)
            put(tc[(i, j, k)], tc_k[(j, k + 1)] + qv * nb_c / C[j].mcp)
        for i, v in qcu.items():
            put(v, H[i].mcp * (th_k[(i, n_stages + 1)] - H[i].t_out))
        for j, v in qhu.items():
            put(v, C[j].mcp * (C[j].t_out - tc_k[(j, 1)]))

    m.options.SOLVER = 3  # IPOPT
    # la relaxation complete (Ns=8) est un NLP non-convexe difficile : convergence parfois
    # fragile -> on retente avec des strategies IPOPT alternatives avant d'abandonner.
    strategies = [
        ["mu_strategy adaptive"],
        ["mu_strategy monotone", "bound_push 1e-2"],
        ["mu_strategy adaptive", "warm_start_init_point yes", "bound_relax_factor 1e-8"],
    ]
    last_err = ""
    if ipopt_start == "published":
        _start_published()
    elif start_loads:
        strategies = [*strategies, "published"]
    if lm_wide:
        # Dernier essai (ajout ESM du 12/12/2026) : la borne haute des LMTD vaut l'écart
        # des courants PROCÉDÉ (``span``) ; une utilité plus chaude que tout courant chaud
        # (ou plus froide que tout courant froid) peut exiger une LMTD au-delà, et le NLP
        # était alors déclaré infaisable (site à trois ateliers de l'article, eau chaude
        # 90 °C pour des courants à 50 °C au plus). La borne de ces seuls échangeurs est
        # élargie à leur plus grand écart possible. Un calcul qui convergeait ne passe
        # jamais par ici : il reste identique au bit près.
        strategies = [*strategies, "widen_lmtd"]
    for opts in strategies:
        if opts == "published":  # 4e essai : point de depart explicite (voir ipopt_start)
            _start_published()
            opts = ["mu_strategy adaptive"]
        elif opts == "widen_lmtd":
            for lm, wide in lm_wide:
                lm.UPPER = wide
            opts = ["mu_strategy adaptive"]
        m.solver_options = [f"max_iter {max_iter}", "tol 1e-6", "acceptable_tol 1e-4", *opts]
        try:
            m.solve(disp=False)
            break
        except Exception as e:  # IPOPT infeasible / non converge -> strategie suivante
            last_err = str(e)[:80]
    else:
        return InnerResult(status=f"failed: {last_err}", tac=None)

    def val(x: Any) -> float:
        return float(x.value[0])

    # BILAN MESURE (invariant n°3, ajout ESM du 2026-12-12). IPOPT peut rendre « solved »
    # sur un point qui viole les bilans : observe dans un balayage lance sur une machine
    # saturee en memoire (TAC 18 446 $/an pour un optimum de 96 446, bilans faux de
    # 95 %). Chaque courant doit echanger exactement F.(T_in - T_out), toutes charges
    # comptees (y compris celles que l'extraction ecarte sous 0,5 kW).
    residual = 0.0
    for i in H:
        duty = sum(val(q[key]) for key in proc_ord if key[0] == i)
        duty += sum(val(qc[key]) for key in cool_ord if key[1] == i)
        duty += val(qcu[i]) if i in qcu else 0.0
        residual = max(residual, abs(duty - H[i].mcp * (H[i].t_in - H[i].t_out)))
    for j in C:
        duty = sum(val(q[key]) for key in proc_ord if key[1] == j)
        duty += sum(val(qh[key]) for key in heat_ord if key[1] == j)
        duty += val(qhu[j]) if j in qhu else 0.0
        residual = max(residual, abs(duty - C[j].mcp * (C[j].t_out - C[j].t_in)))
    duty_scale = max(
        [s_.mcp * abs(s_.t_in - s_.t_out) for s_ in (*H.values(), *C.values())] + [1.0]
    )
    if residual > max(1e-3 * duty_scale, 0.1):
        return InnerResult(
            status=f"failed: bilan non ferme ({residual:.3g} kW, IPOPT annonçait solved)", tac=None
        )

    net = _extract_network(
        H,
        C,
        HU,
        CU,
        ST,
        n_stages,
        proc_ord,
        heat_ord,
        cool_ord,
        ext_heater,
        ext_cooler,
        Th,
        Tc,
        th,
        tc,
        tch,
        thc,
        q,
        qh,
        qc,
        qcu,
        qhu,
        dt_min,
        val,
    )
    loads: dict[str, float] = {}
    for i in H:
        eci = ext_cooler[i]
        if eci:
            loads[CU[eci].name] = loads.get(CU[eci].name, 0.0) + val(qcu[i])
    for j in C:
        ehj = ext_heater[j]
        if ehj:
            loads[ehj] = loads.get(ehj, 0.0) + val(qhu[j])
    for n, j, k in heat_ord:
        loads[n] = loads.get(n, 0.0) + val(qh[(n, j, k)])
    for mm, i, k in cool_ord:
        loads[mm] = loads.get(mm, 0.0) + val(qc[(mm, i, k)])

    # Utilites extremes qui BRIDENT la recuperation : pincement actif au-dela de la cible.
    active = [
        i for i in H if (eci := ext_cooler[i])
        and CU[eci].t_out + dt_min > H[i].t_out + 1e-6
        and val(Th[(i, n_stages + 1)]) - CU[eci].t_out <= dt_min + 1e-2
    ] + [
        j for j in C if (ehj := ext_heater[j])
        and HU[ehj].t_out - dt_min < C[j].t_out - 1e-6
        and HU[ehj].t_out - val(Tc[(j, 1)]) <= dt_min + 1e-2
    ]

    total_area = sum(val(av) for av in (*areas, *heater_areas))
    # Splits = un courant qui alimente >1 branche active a un etage, cote FROID (Eq. 12)
    # ET cote CHAUD (Eq. 11). Le compteur ne voyait que le cote froid : le
    # fractionnement de H1 dans la Fig. 6 d'Ex2 etait rapporte "0 split".
    n_splits = 0
    for j in C:
        for k in ST:
            nb = sum(1 for i in H if (i, j, k) in proc and val(fc[(i, j, k)]) > 0.05)
            nb += sum(1 for n in HU if (n, j, k) in heat and val(fch[(n, j, k)]) > 0.05)
            if nb > 1:
                n_splits += 1
    for i in H:
        for k in ST:
            nb = sum(1 for j in C if (i, j, k) in proc and val(fh[(i, j, k)]) > 0.05)
            nb += sum(1 for mm in CU if (mm, i, k) in cool and val(fhc[(mm, i, k)]) > 0.05)
            if nb > 1:
                n_splits += 1
    # TAC THERMODYNAMIQUE (Chen) : l'objectif seul si aucun terme d'implantation n'y est
    # ajoute ; sinon la valeur de l'intermediaire (le cout d'implantation est rechiffre
    # exactement par l'appelant).
    tac_chen = float(m.options.OBJFCNVAL) if thermo is None else float(thermo.value[0])
    # UNITES FANTOMES (correction ESM du 2026-12-12). L'objectif compte le cout FIXE de
    # chaque variable d'aire du modele, y compris les utilites extremes candidates et les
    # branches que le NLP met a zero (charge <= 0,5 kW, absentes du reseau rendu). Dans
    # l'optimisation c'est une constante sans effet ; dans le TAC PUBLIE c'est faux : sur
    # Souza et al. (2016), quatre refroidisseurs/chauffeurs extremes inexistants gonflaient
    # le TAC de 68 400 $/an. Le TAC rendu ne compte que les unites du reseau.
    n_phantom = len(areas) + len(heater_areas) - len(net)
    phantom = annual * fixed_cost * max(n_phantom, 0)
    tac_chen -= phantom
    h_of = {s.name: s.h for d in (H, C, HU, CU) for s in d.values()}
    delta_capex, total_area_exact = _exact_lmtd_correction(
        net, h_of, area_coef=area_coef, area_exp=area_exp, annual=annual, dt_min=dt_min,
        heater_area_coef=heater_area_coef,
    )
    return InnerResult(
        status="solved",
        tac=tac_chen,
        exchangers=net,
        utility_loads=loads,
        total_area=total_area,
        n_splits=n_splits,
        tac_exact=tac_chen + delta_capex,
        total_area_exact=total_area_exact,
        extreme_approach_active=active,
    )


def _solve_released(
    hot: list[HotStream],
    cold: list[ColdStream],
    hot_utils: list[HotUtility],
    cold_utils: list[ColdUtility],
    n_stages: int,
    topology: Topology,
    extreme_utilities: dict[str, str] | None,
    layout: Any,
    options: dict[str, Any],
) -> InnerResult:
    """``idle_extreme="released"`` : resout avec, puis sans les utilites extremes qui brident
    la recuperation, et rend le moins cher (voir :func:`solve_inner_nlp`)."""
    dt_min = options["dt_min"]
    fixed = dict(extreme_utilities or {})

    def solve(removed: frozenset[str]) -> tuple[float, InnerResult]:
        r = solve_inner_nlp(hot, cold, hot_utils, cold_utils, n_stages, topology,
                            extreme_utilities={**fixed, **dict.fromkeys(removed)} or None, **options)
        if r.tac is None:
            return float("inf"), r
        total = r.tac
        if layout is not None:
            total += network_layout_cost(r.exchangers, layout).total_annual
        r.released_extremes = sorted(removed)
        return total, r

    # un courant sans aucun appareil dans les etages ne peut pas se passer d'utilite extreme
    if topology.full:
        served = {s.name for s in (*hot, *cold)}
    else:
        served = ({n for i, j, _ in topology.proc for n in (i, j)}
                  | {j for _, j, _ in topology.heat} | {i for _, i, _ in topology.cool})
    best_total, best = solve(frozenset())
    if best.tac is None:
        candidates = [i.name for i in hot
                      if any(i.t_out < u.t_out + dt_min and i.t_out - u.t_in >= dt_min for u in cold_utils)]
        candidates += [j.name for j in cold
                       if any(j.t_out > u.t_out - dt_min and u.t_in - j.t_out >= dt_min for u in hot_utils)]
    else:
        candidates = list(best.extreme_approach_active)
    candidates = [n for n in candidates if n in served and n not in fixed]
    if not candidates:
        return best
    removed: frozenset[str] = frozenset()
    if len(candidates) > 1:
        total, r = solve(frozenset(candidates))
        if total < best_total:
            return r
    for name in candidates:
        total, r = solve(removed | {name})
        if total < best_total:
            best_total, best, removed = total, r, removed | {name}
    return best


@dataclass
class HevSpace:
    """Positions du HEV (Eqs 1-3) : chaque position = un appariement faisable activable.

    Pour 1 seul froid, l'encodage entier de Yang (gene = index du froid) se reduit a un
    masque binaire ; on garde l'ordre proc/heat/cool pour le decodage.
    """

    proc_keys: list[ProcKey]
    heat_keys: list[HeatKey]
    cool_keys: list[CoolKey]

    @property
    def n_var(self) -> int:
        return len(self.proc_keys) + len(self.heat_keys) + len(self.cool_keys)

    def decode(self, mask: Any) -> Topology:
        np_ = len(self.proc_keys)
        nh = len(self.heat_keys)
        proc = {self.proc_keys[i] for i in range(np_) if mask[i] > 0.5}
        heat = {self.heat_keys[i] for i in range(nh) if mask[np_ + i] > 0.5}
        cool = {self.cool_keys[i] for i in range(len(self.cool_keys)) if mask[np_ + nh + i] > 0.5}
        return Topology(proc=frozenset(proc), heat=frozenset(heat), cool=frozenset(cool))


def build_hev_space(
    hot: list[HotStream],
    cold: list[ColdStream],
    hot_utils: list[HotUtility],
    cold_utils: list[ColdUtility],
    n_stages: int,
    dt_min: float,
) -> HevSpace:
    """Construit l'espace HEV : produit (appariements faisables HCP/HCU/HUC) x etages."""
    hcp, hcu, huc = feasible_sets(hot, cold, hot_utils, cold_utils, dt_min)
    ST = list(range(1, n_stages + 1))
    proc_keys = [(i, j, k) for (i, j) in sorted(hcp) for k in ST]
    heat_keys = [(n, j, k) for (n, j) in sorted(huc) for k in ST]
    cool_keys = [(m, i, k) for (m, i) in sorted(hcu) for k in ST]
    return HevSpace(proc_keys, heat_keys, cool_keys)


@dataclass(frozen=True)
class HevGene:
    """Un gene ENTIER du HEV de Yang.

    ``kind``   : "proc" | "heat" | "cool".
    ``owner``  : le courant qui porte le gene (chaud pour proc/cool, froid pour heat).
    ``stage``  : l'etage.
    ``branch`` : l'indice de branche (1..Scr / 1..Scu / 1..Shu) — c'est LUI qui borne
                 le nombre de splits, mecanisme de l'article absent de l'encodage binaire.
    ``allowed``: partenaires thermodynamiquement faisables (HCP/HCU/HUC). La valeur 0
                 signifie "pas d'echangeur" ; la valeur v>0 designe ``allowed[v-1]``.
    """

    kind: str
    owner: str
    stage: int
    branch: int
    allowed: tuple[str, ...]

    @property
    def upper(self) -> int:
        return len(self.allowed)


@dataclass
class IntegerHevSpace:
    """Encodage HEV **entier** de Yang (§2.2 + Suppl. Part A) — fidele a l'article.

    Chaque gene vaut l'INDICE du partenaire apparie (0 = aucun), et il y a exactement
    ``Scr`` genes process par (courant chaud, etage), ``Scu`` genes refroidisseur par
    (courant chaud, etage) et ``Shu`` genes chauffeur par (courant froid, etage).

    Pourquoi cela compte (et pourquoi le masque binaire ne suffit pas) : le masque
    autorise TOUS les appariements faisables simultanement a un etage. L'article, lui,
    borne le nombre de branches par courant et par etage (``Scr=Scu=Shu=1`` Table 1).
    Avec un seul courant froid (Ex1) les deux coincident — d'ou la deviation documentee
    a l'origine. Des Ex2 (3 froids) elles divergent : le masque explore des topologies
    que Yang n'autorise pas, et l'espace de recherche explose (2^n au lieu de (n+1)^m).
    Le split cote FROID reste possible : deux courants chauds peuvent viser le meme
    froid au meme etage, chacun via son propre gene.
    """

    genes: list[HevGene]

    @property
    def n_var(self) -> int:
        return len(self.genes)

    @property
    def upper(self) -> list[int]:
        return [g.upper for g in self.genes]

    def decode(self, x: Any) -> Topology:
        proc: set[ProcKey] = set()
        heat: set[HeatKey] = set()
        cool: set[CoolKey] = set()
        for gene, raw in zip(self.genes, x, strict=True):
            v = round(float(raw))  # les operateurs pymoo peuvent rendre des flottants
            if v <= 0 or v > gene.upper:
                continue  # 0 = pas d'echangeur ; hors borne = idem (robustesse operateurs)
            partner = gene.allowed[v - 1]
            if gene.kind == "proc":
                proc.add((gene.owner, partner, gene.stage))
            elif gene.kind == "heat":
                heat.add((partner, gene.owner, gene.stage))
            else:
                cool.add((partner, gene.owner, gene.stage))
        return Topology(proc=frozenset(proc), heat=frozenset(heat), cool=frozenset(cool))

    def encode(self, topo: Topology) -> list[int]:
        """Topologie -> vecteur de genes (amorcage de la population par la relaxation).

        Les appariements au-dela du budget de branches (``Scr``/``Scu``/``Shu``) sont
        TRONQUES : c'est la contrainte de l'article, pas une perte accidentelle.
        """
        wanted: dict[tuple[str, str, int], list[str]] = {}
        for i, j, k in sorted(topo.proc):
            wanted.setdefault(("proc", i, k), []).append(j)
        for n, j, k in sorted(topo.heat):
            wanted.setdefault(("heat", j, k), []).append(n)
        for m, i, k in sorted(topo.cool):
            wanted.setdefault(("cool", i, k), []).append(m)
        used: dict[tuple[str, str, int], int] = {}
        out: list[int] = []
        for gene in self.genes:
            key = (gene.kind, gene.owner, gene.stage)
            todo = wanted.get(key, [])
            idx = used.get(key, 0)
            value = 0
            while idx < len(todo):
                partner = todo[idx]
                idx += 1
                if partner in gene.allowed:
                    value = gene.allowed.index(partner) + 1
                    break
            used[key] = idx
            out.append(value)
        return out


def build_integer_hev_space(
    hot: list[HotStream],
    cold: list[ColdStream],
    hot_utils: list[HotUtility],
    cold_utils: list[ColdUtility],
    n_stages: int,
    dt_min: float,
    *,
    n_split_proc: int = 1,
    n_split_cool: int = 1,
    n_split_heat: int = 1,
) -> IntegerHevSpace:
    """Construit le HEV entier de Yang. Defauts = Table 1 (``Scr = Scu = Shu = 1``)."""
    hcp, hcu, huc = feasible_sets(hot, cold, hot_utils, cold_utils, dt_min)
    stages = range(1, n_stages + 1)
    genes: list[HevGene] = []
    for i in sorted(s.name for s in hot):
        partners = tuple(sorted(j for (ii, j) in hcp if ii == i))
        coolers = tuple(sorted(m for (m, ii) in hcu if ii == i))
        for k in stages:
            for b in range(1, n_split_proc + 1):
                if partners:
                    genes.append(HevGene("proc", i, k, b, partners))
            for b in range(1, n_split_cool + 1):
                if coolers:
                    genes.append(HevGene("cool", i, k, b, coolers))
    for j in sorted(s.name for s in cold):
        heaters = tuple(sorted(n for (n, jj) in huc if jj == j))
        for k in stages:
            for b in range(1, n_split_heat + 1):
                if heaters:
                    genes.append(HevGene("heat", j, k, b, heaters))
    return IntegerHevSpace(genes)


def _require_pymoo() -> None:
    """Lève une erreur EXPLICITE si pymoo manque (jamais de repli silencieux)."""
    try:
        import pymoo  # noqa: F401
    except ImportError as e:
        raise MissingOptionalDependencyError(
            "pymoo requis pour l'algorithme genetique de Yang et al. (2025) : "
            "pip install energysystemmodels[hen]  (ou pip install pymoo ; pymoo est une dependance de energysystemmodels depuis le 12/12/2026 : environnement installe sans ses dependances ?)"
        ) from e


def _categorical_reset_mutation_class() -> type:
    """Fabrique paresseuse : pymoo n'est importe qu'a l'usage (dependance de ``energysystemmodels``)."""
    import numpy as np
    from pymoo.core.mutation import Mutation

    class _CategoricalResetMutation(Mutation):
        """Chaque gene est, avec probabilite ``prob_gene``, retire au hasard parmi
        ``{0..xu_i}`` (0 = pas d'echangeur). Aucune notion de voisinage numerique :
        c'est la mutation naturelle d'un gene categoriel."""

        def __init__(self, xu: Any, prob_gene: float, seed: int) -> None:
            super().__init__()
            self._xu = np.asarray(xu, dtype=int)
            self._prob_gene = prob_gene
            # Generateur PROPRE, seede par la graine du GA : pymoo 0.6 ne seede pas
            # np.random global (mesure : deux runs a graine fixee differaient).
            self._rng = np.random.default_rng(seed)

        def _do(self, problem: Any, X: Any, **kwargs: Any) -> Any:
            X = X.copy()
            mask = self._rng.random(X.shape) < self._prob_gene
            fresh = self._rng.integers(0, self._xu + 1, size=X.shape)
            X[mask] = fresh[mask]
            return X

    return _CategoricalResetMutation


def _remplace_meilleur(f: float, n_units: int, best_f: float, best_n: int | None,
                       tie_break_rel: float | None) -> bool:
    """Le reseau evalue (objectif ``f``, ``n_units`` unites) remplace-t-il le meilleur ?

    Plus petit objectif ; avec ``tie_break_rel``, une QUASI-EGALITE (ecart relatif au
    meilleur <= ``tie_break_rel``) est departagee par le nombre d'unites (strictement moins).
    """
    if f < best_f:
        return True
    if tie_break_rel is None or best_n is None:
        return False
    return abs(f - best_f) <= tie_break_rel * abs(best_f) and n_units < best_n


def hybrid_ga_yang(
    hot: list[HotStream],
    cold: list[ColdStream],
    hot_utils: list[HotUtility],
    cold_utils: list[ColdUtility],
    n_stages: int,
    *,
    pop_size: int = 20,
    max_gen: int = 200,
    ga_seed: int = 7,
    seed_topologies: list[Topology] | None = None,
    unit_penalty: float = 0.0,
    on_gen: Any = None,
    encoding: str = "integer",
    n_split: int = 1,
    n_split_cool: int = 1,
    n_split_heat: int = 1,
    operators: str = "categorical",
    layout: PlantLayout | None = None,
    layout_min_duty_kW: float = 0.5,
    extreme_utility_gene: bool = False,
    workers: int = 1,
    keep_top: int = 0,
    tie_break_rel: float | None = None,
    **cost: Any,
) -> InnerResult:
    """Cadre hybride Yang (Fig 3) : GA outer (HEV) + inner reduit (IPOPT).

    ``keep_top`` (ajout du 13/12/2026, comité de lecture R1) : garde les ``keep_top``
    meilleurs individus distincts évalués (fitness du GA) dans ``result.elite``, pour un
    polissage final de plusieurs topologies et non de la seule meilleure. 0 : inchangé.

    ``extreme_utility_gene`` (ajout ESM du 2026-12-12, limite n°7 de l'article ;
    encodage entier seulement) : un gene de plus par courant qui a PLUSIEURS utilites
    extremes faisables, valant l'indice de l'utilite retenue (0 = la moins chere). Le
    choix d'utilite extreme, fait sinon par la regle « la moins chere » (deviation
    documentee vs Eq. 4), est alors optimise par le GA. Les courants deja fixes par
    ``extreme_utilities`` ne recoivent pas de gene. ``False`` (defaut) : inchange.

    ``workers`` (limite n°8) : nombre de processus evaluant en parallele les individus
    NOUVEAUX d'une generation. Le meilleur individu est mis a jour dans l'ordre de la
    population, comme en serie : meme resultat, temps divise.

    ``operators`` (encodage entier seulement) — defaut ``"categorical"`` depuis les
    campagnes du 2026-09-10 : Ex1 10/10 dans la bande (reseau publie retrouve par
    3 graines/10) contre 9/10 en SBX ; Ex2 3/3 a +0,32 % (topologie publiee, split
    de H1) contre 0/3 en SBX meme a 200 generations.
        ``"sbx"`` = SBX + mutation polynomiale avec arrondi : traite l'indice du
        partenaire comme une grandeur ORDINALE (un croisement arithmetique entre
        "C1" et "C3" donne "C2"), ce qui n'a pas de sens pour un gene categoriel.
        ``"categorical"`` = croisement uniforme + mutation par reinitialisation
        aleatoire d'un gene parmi ses valeurs admissibles : les operateurs
        "adaptes au HEV" de l'article (Suppl. Part A) sont de cette famille.

    Budgets de branches (Table 1 de l'article) : ``n_split`` = ``Scr`` (appariements
    process par courant chaud et par etage), ``n_split_cool`` = ``Scu`` (refroidisseurs
    intermediaires), ``n_split_heat`` = ``Shu`` (chauffeurs intermediaires).
    Ex1 : 1/1/1 (Ns=8) ; Ex2 : 2/2/1 (Ns=3) ; Ex3 : 3/2/1 (Ns=5) ; Ex4 : 2/1/1 (Ns=6).
    Sans ``Scr=2``, la topologie publiee d'Ex2 (H1 fractionne, Fig 6) est hors espace.

    Le GA optimise la topologie encodee en HEV ; chaque individu est decode en
    ``Topology`` et evalue via ``solve_inner_nlp`` (sous-probleme reduit). Les ensembles
    HCP/HCU/HUC garantissent que seuls des appariements faisables sont generes : AUCUNE
    fonction de penalite (mecanisme anti-divergence de l'article).

    ``encoding``
        ``"integer"`` (defaut) = HEV ENTIER de l'article : ``n_split`` genes par
        (courant, etage), chaque gene valant l'indice du partenaire apparie. Seul
        encodage fidele des qu'il y a plusieurs courants froids (Ex2-4), car il borne
        le nombre de branches par courant et par etage (``Scr = Scu = Shu``, Table 1).
        ``"binary"`` = masque d'appariements actifs — equivalent pour UN seul courant
        froid (Ex1), mais il autorise ailleurs des topologies que Yang exclut et fait
        exploser l'espace de recherche. Conserve pour comparaison/ablation.
    ``n_split``
        Budget de branches par courant et par etage (``Scr = Scu = Shu``, Table 1 : 1).
        Le split cote FROID reste possible sans l'augmenter : deux courants chauds
        peuvent viser le meme froid au meme etage via leurs propres genes.
    ``unit_penalty`` : departage par nombre d'unites (lexicographique TAC puis #unites).
    Utile quand ``Cf=0`` (Ex1) rend le nombre d'unites degenere a TAC egal ; garder
    petit (ex. 1e-2) pour ne pas polluer le classement TAC. Le ``tac`` rapporte reste brut.
    ``tie_break_rel`` (C11, 18/12/2026) : departage des QUASI-EGALITES sans toucher au
    fitness vu par le GA. Un reseau dont l'objectif est a moins de ``tie_break_rel`` (relatif)
    du meilleur retenu le remplace s'il a strictement moins d'unites. ``None`` (defaut) :
    meilleur = plus petit objectif, inchange.

    ``layout`` : implantation physique du site (Story 2-7). Quand elle est fournie, le
    cout d'implantation du reseau decode (tuyauterie au metre selon L1 Manhattan +
    pompage + deperditions, cf. :mod:`PinchAnalysis.HEN.layout`) est **ajoute au
    fitness** du GA : l'optimum rendu minimise ``TAC_Yang + cout_layout`` et non plus le
    seul TAC thermodynamique. Le ``tac`` rapporte reste le TAC thermodynamique ; le cout
    total est ``res.tac_with_layout``.

    Pourquoi dans le GA et pas dans l'inner : le terme de tuyauterie comporte un cout
    FIXE par branche (une ligne existe des que le match existe), non differentiable et
    non representable par un terme lineaire dans IPOPT. L'evaluer sur le reseau resolu
    (post-traitement exact) puis le renvoyer au GA est la maniere propre de le faire
    entrer dans la boucle d'optimisation sans ajouter de nonlinearite fragile a l'inner.
    Limite assumee : pour une topologie donnee, l'inner continue d'optimiser les debits
    sur le seul TAC thermodynamique (pas de re-optimisation des splits sous cout layout).
    """
    import numpy as np

    _require_pymoo()
    from pymoo.algorithms.soo.nonconvex.ga import GA
    from pymoo.core.problem import Problem
    from pymoo.operators.crossover.pntx import TwoPointCrossover
    from pymoo.operators.crossover.sbx import SBX
    from pymoo.operators.mutation.bitflip import BitflipMutation
    from pymoo.operators.mutation.pm import PM
    from pymoo.operators.repair.rounding import RoundingRepair
    from pymoo.optimize import minimize

    if encoding not in ("integer", "binary"):
        raise ValueError(f"encoding inconnu : {encoding!r} (attendu integer ou binary)")
    if operators not in ("sbx", "categorical"):
        raise ValueError(f"operators inconnu : {operators!r} (attendu sbx ou categorical)")
    dt_min = cost.get("dt_min", 1.0)
    space: Any
    if encoding == "integer":
        space = build_integer_hev_space(
            hot,
            cold,
            hot_utils,
            cold_utils,
            n_stages,
            dt_min,
            n_split_proc=n_split,
            n_split_cool=n_split_cool,
            n_split_heat=n_split_heat,
        )
    else:
        space = build_hev_space(hot, cold, hot_utils, cold_utils, n_stages, dt_min)
    n_topo = space.n_var
    ext_genes: list[tuple[str, list[str]]] = []
    if extreme_utility_gene:
        if encoding != "integer":
            raise ValueError("extreme_utility_gene exige encoding='integer'")
        fixed = set((cost.get("extreme_utilities") or {}))
        for s_ in hot:
            cands = sorted((u for u in cold_utils if s_.t_out - u.t_in >= dt_min),
                           key=lambda u: u.unit_cost)
            if len(cands) > 1 and s_.name not in fixed:
                ext_genes.append((s_.name, [u.name for u in cands]))
        for s_ in cold:
            cands = sorted((u for u in hot_utils if u.t_in - s_.t_out >= dt_min),
                           key=lambda u: u.unit_cost)
            if len(cands) > 1 and s_.name not in fixed:
                ext_genes.append((s_.name, [u.name for u in cands]))
    n_var = n_topo + len(ext_genes)
    best: dict[str, Any] = {"fitness": float("inf"), "tac": float("inf"), "res": None}
    cache: dict[tuple[int, ...], float] = {}
    elite: list[tuple[float, int, tuple, InnerResult]] = []  # (fitness, ordre, réseau, résultat)

    def _inner_args(mask: Any) -> tuple[Topology, dict[str, Any]] | None:
        topo = space.decode(mask[:n_topo])
        if not topo.proc:  # aucune recuperation -> inutile
            return None
        kw = dict(cost)
        if layout is not None and kw.get("idle_extreme") == "released":
            kw.setdefault("rank_layout", layout)
        if ext_genes:
            ext = dict(cost.get("extreme_utilities") or {})
            for (name, cands), raw in zip(ext_genes, mask[n_topo:], strict=True):
                ext[name] = cands[min(max(round(float(raw)), 0), len(cands) - 1)]
            kw["extreme_utilities"] = ext
        return topo, kw

    def _record(key: tuple[int, ...], r: InnerResult | None) -> float:
        if r is None or r.tac is None:
            cache[key] = 1e12
            return 1e12
        if layout is not None:
            report = network_layout_cost(r.exchangers, layout, min_duty_kW=layout_min_duty_kW)
            r.layout_annual = report.total_annual
            r.layout_breakdown = report.summary()
        f = r.tac + r.layout_annual + unit_penalty * r.n_units
        if layout is not None and report.dp_violations:
            # ajout ESM (12/12/2026) : perte de charge de ligne au-dessus de l'admissible
            # (Souza et al. 2016) -> individu infaisable, penalise et non retenu.
            f += 1e9 * (1.0 + sum(dp / lim - 1.0 for dp, lim in report.dp_violations.values()))
        cache[key] = f
        if keep_top > 0 and f < 1e9:
            # distinct = RÉSEAU distinct : deux génomes peuvent donner le même réseau une
            # fois les unités sans charge retirées ; on garde le meilleur des deux.
            sig = tuple(sorted((e.kind, e.hot, e.cold, str(e.stage)) for e in r.exchangers))
            same = [t for t in elite if t[2] == sig]
            if not same or f < same[0][0]:
                elite[:] = [t for t in elite if t[2] != sig] + [(f, len(cache), sig, r)]
                elite.sort(key=lambda t: (t[0], t[1]))
                del elite[keep_top:]
        if _remplace_meilleur(f, r.n_units, best["fitness"],
                              None if best["res"] is None else best["res"].n_units, tie_break_rel):
            best["fitness"] = f
            best["tac"] = r.tac
            best["res"] = r
        return f

    def evaluate_one(mask: np.ndarray) -> float:
        _COUNTERS["ga_evaluations"] += 1
        key = tuple(int(b) for b in mask)
        if key in cache:
            return cache[key]
        args = _inner_args(mask)
        if args is None:
            cache[key] = 1e12
            return 1e12
        topo, kw = args
        return _record(key, solve_inner_nlp(hot, cold, hot_utils, cold_utils, n_stages, topo, **kw))

    class _Topo(Problem):
        def __init__(self, upper: Any, vtype: type) -> None:
            super().__init__(n_var=n_var, n_obj=1, n_constr=0, xl=0, xu=upper, vtype=vtype)

        def _evaluate(self, X: np.ndarray, out: dict, *a: object, **k: object) -> None:
            if pool is not None:
                _evaluate_parallel(X)
            out["F"] = np.array([[evaluate_one(row)] for row in X])

    pool: Any = None

    def _evaluate_parallel(X: np.ndarray) -> None:
        """Resout en parallele les individus nouveaux, puis les enregistre DANS L'ORDRE
        de la population (meme meilleur individu qu'en serie)."""
        todo: list[tuple[tuple[int, ...], Any]] = []
        seen: set[tuple[int, ...]] = set()
        for row in X:
            key = tuple(int(b) for b in row)
            if key in cache or key in seen:
                continue
            seen.add(key)
            todo.append((key, _inner_args(row)))
        jobs = [(hot, cold, hot_utils, cold_utils, n_stages, a[0], a[1]) for _, a in todo if a]
        _COUNTERS["nlp_solves"] += len(jobs)
        _COUNTERS["parallel_jobs"] += len(jobs)
        results = iter(pool.map(_solve_inner_job, jobs))
        for key, a in todo:
            _record(key, next(results) if a else None)

    rng = np.random.default_rng(ga_seed)
    crossover: Any
    mutation: Any
    if encoding == "integer":
        xu = np.array(list(space.upper) + [len(c) - 1 for _, c in ext_genes], dtype=int)
        problem = _Topo(xu, int)
        init = rng.integers(0, xu + 1, size=(pop_size, n_var))
        init[0] = xu  # individu 0 = topologie la plus dense representable
        if operators == "categorical":
            from pymoo.operators.crossover.ux import UniformCrossover

            crossover = UniformCrossover(prob=0.9)
            mutation = _categorical_reset_mutation_class()(
                xu, prob_gene=1.0 / max(n_var, 1), seed=ga_seed
            )
        else:
            crossover = SBX(prob=0.9, eta=15, vtype=float, repair=RoundingRepair())
            mutation = PM(prob=0.2, eta=20, vtype=float, repair=RoundingRepair())
    else:
        problem = _Topo(1, bool)
        init = rng.integers(0, 2, size=(pop_size, n_var)).astype(bool)
        init[0] = True  # superstructure complete (relaxation)
        crossover = TwoPointCrossover(prob=0.9)
        mutation = BitflipMutation(prob=0.08)

    # amorcage : topologies fournies (relaxation, pincement) injectees dans la population
    for s, topo in enumerate(seed_topologies or [], start=1):
        if s >= pop_size:
            break
        if encoding == "integer":
            init[s] = np.array(list(space.encode(topo)) + [0] * len(ext_genes), dtype=int)
            continue
        row = np.zeros(n_var, dtype=bool)
        for idx, kk in enumerate(space.proc_keys):
            row[idx] = kk in topo.proc
        off = len(space.proc_keys)
        for idx, kk in enumerate(space.heat_keys):
            row[off + idx] = kk in topo.heat
        off += len(space.heat_keys)
        for idx, kk in enumerate(space.cool_keys):
            row[off + idx] = kk in topo.cool
        init[s] = row

    gen = [0]

    def _cb(algo: object) -> None:
        gen[0] += 1
        if on_gen is not None:
            on_gen(gen[0], best["tac"])

    algo = GA(
        pop_size=pop_size,
        sampling=init,
        crossover=crossover,
        mutation=mutation,
        eliminate_duplicates=True,
    )
    if workers > 1:
        from concurrent.futures import ProcessPoolExecutor

        pool = ProcessPoolExecutor(max_workers=int(workers))
    try:
        minimize(problem, algo, ("n_gen", max_gen), seed=ga_seed, callback=_cb, verbose=False)
    finally:
        if pool is not None:
            pool.shutdown()
    res = best["res"]
    if res is not None and keep_top > 0:
        res.elite = [r for *_, r in elite]
    if res is not None and best["fitness"] >= 1e9:
        # Correction ESM du 12/12/2026 (brief article, point 4) : AUCUN individu n'a respecte
        # la perte de charge admissible par courant (Souza et al. 2016, Eq. 10) ; le meilleur
        # rendu est le MOINS PENALISE, pas un reseau faisable. Il etait rendu « solved »
        # (mesure : Souza 4SP, GA 10x10 graine 1, C1 a 1 130 Pa pour 1 000 admis). Le statut
        # le dit desormais (invariant n°2 : pas de repli silencieux) ; les chiffres restent.
        viol = (res.layout_breakdown or {}).get("dp_violations") or {}
        res.status = "infeasible: perte de charge admissible depassee " + ", ".join(
            f"{k} {v[0]:.0f} Pa > {v[1]:.0f}" for k, v in sorted(viol.items()))
    return res if res is not None else InnerResult(status="no_feasible", tac=None)


def _solve_inner_job(args: tuple) -> InnerResult:
    """Tache d'un processus de `hybrid_ga_yang(workers>1)` (fonction de module : picklable)."""
    hot, cold, hot_utils, cold_utils, n_stages, topo, kw = args
    return solve_inner_nlp(hot, cold, hot_utils, cold_utils, n_stages, topo, **kw)


def require_layout_nlp(layout: Any) -> None:
    """Refuse une implantation dont le coût ne s'écrit pas en équations dans le NLP
    (:func:`_add_layout_terms`). Appelée aussi AVANT le GA par ``solve_layout_aware`` : un
    polissage impossible ne doit pas se découvrir après des heures de calcul (C5)."""
    if layout.piping.cost_model == "rathjens2019":
        if layout.heat_loss.enabled:
            from .layout import InvalidLayoutError

            raise InvalidLayoutError("cost_model='rathjens2019' : désactiver les déperditions")
        return
    if (getattr(layout, "physics", "article") != "article" or layout.piping.cost_model != "dn"
            or layout.piping.dn_cost_table is not None or layout.piping.stream_properties
            or layout.piping.max_dp_pa is not None or layout.piping.pump_capex_coeffs is not None):
        raise ValueError(
            "layout_nlp : seul le modele de l'article (physics='article', cost_model='dn', "
            "sans catalogue, proprietes par courant, dP admissible ni cout de pompe) s'ecrit "
            "en equations ; les classes ESM et les lois publiees restent evaluees "
            "a posteriori"
        )


def _add_layout_terms(
    m: Any, layout: Any, H: dict, C: dict, HU: dict, CU: dict, n_stages: int,
    proc_ord: list, heat_ord: list, cool_ord: list, ext_heater: dict, ext_cooler: dict,
    Th: dict, Tc: dict, th: dict, tc: dict, tch: dict, thc: dict, fh: dict, fc: dict,
    fch: dict, fhc: dict, qh: dict, qc: dict, qhu: dict, qcu: dict,
) -> Any:
    """Cout d'implantation (modele de l'article, ``physics="article"``, ``cost_model="dn"``)
    ecrit en equations GEKKO, branche par branche, EXACTEMENT comme
    :func:`PinchAnalysis.HEN.layout.branch_layout_cost` :

    * debit thermique de ligne ``w = max`` des debits des deux cotes (variable ``w`` >= a
      chacun : le cout etant croissant en ``w``, l'optimum est sur le max) ;
    * DN ``d = max(sqrt(4 Q/(pi v)), DN_min)`` (meme reformulation) ;
    * CAPEX ``K_f . prix . (d/DN_ref)^alpha . L`` ;
    * pompage ``Q . 1,5 f L/d . rho V^2/2 / eta`` avec Colebrook-White ECRIT IMPLICITEMENT
      (``1/sqrt f = -2 log10(eps/3,7d + 2,51/(Re sqrt f))``) ;
    * deperditions ``u . L . max(T_moy - T_amb, 0)`` (et symetrique cote froid).

    Ecart connu, ecrit : en regime LAMINAIRE (Re < 2300) le modele exact prend 64/Re, ici
    Colebrook est garde ; et une branche a moins de 0,5 kW est comptee ici alors que le
    chiffrage exact l'ignore. Le chiffrage EXACT (``network_layout_cost``) est toujours
    refait sur la solution : c'est lui qui est publie.
    """
    import math

    from .hydraulics import MU_WATER, RHO_WATER
    from .layout import _pair_distance
    from .network import Exchanger as _Ex

    if layout.piping.cost_model == "rathjens2019":
        return _add_rathjens_terms(m, layout, H, C, HU, CU, n_stages, proc_ord, heat_ord, cool_ord,
                                   ext_heater, ext_cooler, fh, fc, fch, fhc, qh, qc, qhu, qcu)
    require_layout_nlp(layout)
    pip, loss = layout.piping, layout.heat_loss
    dcp = layout.density_cp_kJ_per_m3K
    dmin = pip.min_dn_mm / 1000.0
    terms: list[Any] = []

    def length(kind: str, hot: str, cold: str) -> float:
        ex = _Ex(kind, hot, cold, 1.0, 0.0, 0.0, 0.0, 0.0, 0.0, stage=0)
        return _pair_distance(layout, ex)[1]

    process_only = pip.utility_line_side == "process"

    def branch(flows: list[Any], L: float, t_hot: Any, t_cold: Any, only: str | None = None) -> None:
        if L <= 0:
            return
        w = m.Var(lb=1e-6, value=max([f if isinstance(f, (int, float)) else 1.0 for f in flows]))
        for f in flows:
            m.Equation(w >= f)
        qv = w / dcp  # m3/s
        d = m.Var(lb=dmin, value=max(dmin, math.sqrt(4 * 1.0 / dcp / (math.pi * pip.velocity))))
        m.Equation(d**2 >= 4.0 * qv / (math.pi * pip.velocity))
        capex = (
            pip.pipe_annualization_factor * pip.pipe_cost_per_m
            * (d * 1000.0 / pip.reference_dn_mm) ** pip.pipe_dn_exponent * L
        )
        vel = qv / (math.pi * d**2 / 4.0)
        re = RHO_WATER * vel * d / MU_WATER
        sf = m.Var(lb=1.0, ub=40.0, value=7.0)  # 1/sqrt(f)
        m.Equation(sf == -2.0 * m.log10(pip.roughness_m / (3.7 * d) + 2.51 * sf / re))
        dp = pip.singular_factor * (1.0 / sf**2) * (L / d) * RHO_WATER * vel**2 / 2.0
        pump_kw = qv * dp / pip.pump_efficiency / 1000.0
        terms.append(capex + pump_kw * pip.operating_hours * pip.elec_price_per_kWh)
        if loss.enabled and loss.u_loss_w_per_mK > 0:
            if loss.loss_side == "both" and only is None:
                lines = ((t_hot, 1.0, loss.hot_utility_cost), (t_cold, -1.0, loss.cold_utility_cost))
            else:
                t_line = t_hot if (only or loss.loss_side) == "hot" else t_cold
                lines = ((t_line, 1.0, loss.hot_utility_cost), (t_line, -1.0, loss.cold_utility_cost))
            for t_mean, sign, price in lines:
                if price <= 0:
                    continue
                e = m.Var(lb=0.0, value=0.0)
                m.Equation(e >= sign * (t_mean - loss.ambient_C))
                terms.append(loss.u_loss_w_per_mK * L * e / 1000.0 * price)

    for i, j, k in proc_ord:
        branch([fh[(i, j, k)], fc[(i, j, k)]], length("process", i, j),
               (Th[(i, k)] + th[(i, j, k)]) / 2.0, (tc[(i, j, k)] + Tc[(j, k + 1)]) / 2.0)
    for n, j, k in heat_ord:
        dtu = HU[n].t_in - HU[n].t_out
        flows = [fch[(n, j, k)]] + ([qh[(n, j, k)] / dtu] if dtu > 1e-6 and not process_only else [])
        branch(flows, length("heater", n, j), (HU[n].t_in + HU[n].t_out) / 2.0,
               (tch[(n, j, k)] + Tc[(j, k + 1)]) / 2.0, "cold" if process_only else None)
    for mm, i, k in cool_ord:
        dtu = CU[mm].t_out - CU[mm].t_in
        flows = [fhc[(mm, i, k)]] + ([qc[(mm, i, k)] / dtu] if dtu > 1e-6 and not process_only else [])
        branch(flows, length("cooler", i, mm), (Th[(i, k)] + thc[(mm, i, k)]) / 2.0,
               (CU[mm].t_in + CU[mm].t_out) / 2.0, "hot" if process_only else None)
    for j in C:
        n = ext_heater[j]
        if n:
            dtu = HU[n].t_in - HU[n].t_out
            flows = [C[j].mcp] + ([qhu[j] / dtu] if dtu > 1e-6 and not process_only else [])
            branch(flows, length("heater", n, j), (HU[n].t_in + HU[n].t_out) / 2.0,
                   (Tc[(j, 1)] + C[j].t_out) / 2.0, "cold" if process_only else None)
    for i in H:
        mm = ext_cooler[i]
        if mm:
            dtu = CU[mm].t_out - CU[mm].t_in
            flows = [H[i].mcp] + ([qcu[i] / dtu] if dtu > 1e-6 and not process_only else [])
            branch(flows, length("cooler", i, mm), (Th[(i, n_stages + 1)] + H[i].t_out) / 2.0,
                   (CU[mm].t_in + CU[mm].t_out) / 2.0, "hot" if process_only else None)
    return sum(terms) if terms else 0.0


def _add_rathjens_terms(
    m: Any, layout: Any, H: dict, C: dict, HU: dict, CU: dict, n_stages: int,
    proc_ord: list, heat_ord: list, cool_ord: list, ext_heater: dict, ext_cooler: dict,
    fh: dict, fc: dict, fch: dict, fhc: dict, qh: dict, qc: dict, qhu: dict, qcu: dict,
) -> Any:
    """Coût de ligne de Rathjens & Fieg (2019, Eq. 22-23) en équations GEKKO (ajout du
    12/12/2026) : ``K_f · L · (a W² + b W + c)``, ``W`` = MIN des débits thermiques de la
    branche (procédé), ou débit de l'utilité (chauffeur, refroidisseur), exactement comme
    :func:`PinchAnalysis.HEN.layout._rathjens_w`. Le min est lissé
    (``(x + y - sqrt((x - y)² + ε²)) / 2``, ε = 1e-3 kW/K) ; le chiffrage EXACT est refait
    sur la solution."""
    from .layout import InvalidLayoutError, _DT_FLOOR, _pair_distance
    from .network import Exchanger as _Ex

    if layout.heat_loss.enabled:
        raise InvalidLayoutError("cost_model='rathjens2019' : désactiver les déperditions")
    pip = layout.piping
    a, b, c = pip.match_cost_coeffs
    eps = 1e-3
    terms: list[Any] = []

    def length(kind: str, hot: str, cold: str) -> float:
        return _pair_distance(layout, _Ex(kind, hot, cold, 1.0, 0.0, 0.0, 0.0, 0.0, 0.0, stage=0))[1]

    def add(w: Any, L: float) -> None:
        if L > 0:
            terms.append(pip.pipe_annualization_factor * L * (a * w * w + b * w + c))

    def util_w(q: Any, dtu: float, f_proc: Any) -> Any:
        if dtu > _DT_FLOOR:
            return q / dtu
        if pip.isothermal_utility_w == "process_side":
            return f_proc
        raise InvalidLayoutError("Utilité isotherme : W de l'Eq. 23 indéfini (isothermal_utility_w)")

    for i, j, k in proc_ord:
        x, y = fh[(i, j, k)], fc[(i, j, k)]
        add((x + y - m.sqrt((x - y) ** 2 + eps**2)) / 2.0, length("process", i, j))
    for n, j, k in heat_ord:
        add(util_w(qh[(n, j, k)], HU[n].t_in - HU[n].t_out, fch[(n, j, k)]), length("heater", n, j))
    for mm, i, k in cool_ord:
        add(util_w(qc[(mm, i, k)], CU[mm].t_out - CU[mm].t_in, fhc[(mm, i, k)]), length("cooler", i, mm))
    for j in C:
        n = ext_heater[j]
        if n:
            add(util_w(qhu[j], HU[n].t_in - HU[n].t_out, C[j].mcp), length("heater", n, j))
    for i in H:
        mm = ext_cooler[i]
        if mm:
            add(util_w(qcu[i], CU[mm].t_out - CU[mm].t_in, H[i].mcp), length("cooler", i, mm))
    return sum(terms) if terms else 0.0


def relaxation_topology(
    hot: list[HotStream],
    cold: list[ColdStream],
    hot_utils: list[HotUtility],
    cold_utils: list[ColdUtility],
    n_stages: int,
    *,
    duty_threshold: float = 0.5,
    **cost: Any,
) -> tuple[Topology, InnerResult]:
    """Resout la relaxation complete et en deduit la topologie des matchs actifs (q>seuil).

    Sert d'amorçage de qualite pour le GA (la relaxation est deja a ~+2% sur Ex1).
    La relaxation est resolue en cout d'aire LINEAIRE (``area_exp=1``) meme si le cas a
    ``beta<1`` : avec toutes les branches actives, le terme concave ``aire**beta`` a une
    derivee infinie quand l'aire->0 (non-convergence IPOPT). Le seed ne sert qu'a la
    topologie ; le GA evalue ensuite avec le vrai ``beta`` (aires actives bornees > 0).
    """
    seed_cost = {**cost, "area_exp": 1.0, "fixed_cost": 0.0}
    full = solve_inner_nlp(
        hot, cold, hot_utils, cold_utils, n_stages, Topology(full=True), **seed_cost
    )
    proc: set[ProcKey] = set()
    heat: set[HeatKey] = set()
    cool: set[CoolKey] = set()
    for e in full.exchangers:
        if e.stage == "ext":
            continue
        if e.kind == "process":
            proc.add((e.hot, e.cold, int(e.stage)))
        elif e.kind == "heater":
            heat.add((e.hot, e.cold, int(e.stage)))
        elif e.kind == "cooler":
            cool.add((e.cold, e.hot, int(e.stage)))  # CoolKey = (utilite, courant, etage)
    return Topology(proc=frozenset(proc), heat=frozenset(heat), cool=frozenset(cool)), full


def solve_yang_hen(
    hot: list[HotStream],
    cold: list[ColdStream],
    hot_utils: list[HotUtility],
    cold_utils: list[ColdUtility],
    n_stages: int = 8,
    *,
    pop_size: int = 20,
    max_gen: int = 200,
    ga_seed: int = 7,
    unit_penalty: float = 0.0,
    on_gen: Any = None,
    encoding: str = "integer",
    n_split: int = 1,
    n_split_cool: int = 1,
    n_split_heat: int = 1,
    warm_start: bool = True,
    operators: str = "categorical",
    layout: PlantLayout | None = None,
    layout_min_duty_kW: float = 0.5,
    extreme_utility_gene: bool = False,
    workers: int = 1,
    extra_seeds: list[Topology] | None = None,
    keep_top: int = 0,
    tie_break_rel: float | None = None,
    **cost: Any,
) -> InnerResult:
    """Point d'entree complet : amorçage par la relaxation + GA hybride Yang (Fig 3).

    Resout d'abord la relaxation complete (NLP) pour amorcer la population du GA avec une
    topologie de qualite, puis lance le GA+HEV. Data-driven (tout N×M, tout Ns).
    Defauts = Table 1 Ex1 (Npop=20, Gen=200, Ns=8).

    DEGRADATION GRACIEUSE : sur les cas plus gros (Ex2-4), la relaxation COMPLETE non-
    isotherme peut ne pas converger (NLP dur). Dans ce cas on lance le GA sans seed de
    relaxation (les individus creux du GA donnent des inner reduits plus faciles). Un seed
    pincement/isotherme (cf. litterature) reste la piste pour fiabiliser le gros.

    ``layout`` : implantation physique (Story 2-7). Quand elle est fournie, le cout
    d'implantation du reseau (tuyauterie L1 Manhattan + pompage + deperditions) est
    ajoute au fitness du GA : l'optimum minimise ``TAC + cout_layout`` et le resultat
    expose ``layout_annual`` / ``layout_breakdown`` / ``tac_with_layout``.
    """
    # ``warm_start=False`` : ABLATION. Depart aleatoire pur, comme la procedure de Yang
    # (Steps 1-7, aucune relaxation). Sert a mesurer ce que le cadre trouve SEUL, sans
    # l'amorcage par la relaxation qui, lui, place deja un individu a ~+4 % en gen 0.
    seeds = None
    if warm_start:
        seed_topo, full = relaxation_topology(hot, cold, hot_utils, cold_utils, n_stages, **cost)
        seeds = [seed_topo] if (full.tac is not None and seed_topo.proc) else None
    if extra_seeds:
        # ajout ESM (2026-12-12) : topologies d'un autre solveur (ex. solve_sequential)
        # injectees dans la population initiale, a cote de la relaxation.
        seeds = (seeds or []) + list(extra_seeds)
    return hybrid_ga_yang(
        hot,
        cold,
        hot_utils,
        cold_utils,
        n_stages,
        pop_size=pop_size,
        max_gen=max_gen,
        ga_seed=ga_seed,
        seed_topologies=seeds,
        unit_penalty=unit_penalty,
        on_gen=on_gen,
        encoding=encoding,
        n_split=n_split,
        n_split_cool=n_split_cool,
        n_split_heat=n_split_heat,
        operators=operators,
        layout=layout,
        layout_min_duty_kW=layout_min_duty_kW,
        extreme_utility_gene=extreme_utility_gene,
        workers=workers,
        keep_top=keep_top,
        tie_break_rel=tie_break_rel,
        **cost,
    )


def _area_phys(q: float, u: float, dt1: float, dt2: float, dt_min: float) -> float:
    a = max(dt1, dt_min)
    b = max(dt2, dt_min)
    lmtd = (a * b * (a + b) / 2.0) ** (1.0 / 3.0)
    return q / (u * lmtd) if (u > 0 and lmtd > 0) else 0.0


def _lmtd_exact(dt1: float, dt2: float) -> float:
    """Moyenne logarithmique exacte (limite dt1 = dt2 traitée)."""
    if abs(dt1 - dt2) < 1e-9 * max(dt1, dt2, 1.0):
        return 0.5 * (dt1 + dt2)
    return (dt1 - dt2) / math.log(dt1 / dt2)


def _exact_lmtd_correction(
    net: list[Exchanger],
    h_of: dict[str, float],
    *,
    area_coef: float,
    area_exp: float,
    annual: float,
    dt_min: float,
    heater_area_coef: float | None = None,
) -> tuple[float, float]:
    """Correction de CAPEX quand on passe des aires de Chen aux aires en LMTD exacte.

    Seul le terme d'aire change (charges, utilités, nombre d'unités identiques) :
    ``Δ = K_f · coef · Σ (A_exact^β − A_chen^β)``. Mêmes planchers ``dt_min`` que
    ``_area_phys``. Renvoie ``(Δ, Σ A_exact)``.
    """
    delta = 0.0
    total = 0.0
    for e in net:
        if e.q_kW <= 0 or e.area_m2 <= 0:
            continue
        u = _u(h_of[e.hot], h_of[e.cold])
        dt1 = max(e.hs_t_in - e.cs_t_out, dt_min)
        dt2 = max(e.hs_t_out - e.cs_t_in, dt_min)
        a_exact = e.q_kW / (u * _lmtd_exact(dt1, dt2))
        total += a_exact
        coef = heater_area_coef if (e.kind == "heater" and heater_area_coef is not None) else area_coef
        delta += coef * (a_exact**area_exp - e.area_m2**area_exp)
    return annual * delta, total


def _extract_network(
    H: dict[str, Any],
    C: dict[str, Any],
    HU: dict[str, Any],
    CU: dict[str, Any],
    ST: list[int],
    n_stages: int,
    proc: set[ProcKey],
    heat: set[HeatKey],
    cool: set[CoolKey],
    ext_heater: dict[str, str | None],
    ext_cooler: dict[str, str | None],
    Th: dict[Any, Any],
    Tc: dict[Any, Any],
    th: dict[Any, Any],
    tc: dict[Any, Any],
    tch: dict[Any, Any],
    thc: dict[Any, Any],
    q: dict[Any, Any],
    qh: dict[Any, Any],
    qc: dict[Any, Any],
    qcu: dict[Any, Any],
    qhu: dict[Any, Any],
    dt_min: float,
    val: Any,
) -> list[Exchanger]:
    net: list[Exchanger] = []
    for i, j, k in proc:
        if val(q[(i, j, k)]) <= 0.5:
            continue
        hti, hto = val(Th[(i, k)]), val(th[(i, j, k)])
        cti, cto = val(Tc[(j, k + 1)]), val(tc[(i, j, k)])
        a = _area_phys(val(q[(i, j, k)]), _u(H[i].h, C[j].h), hti - cto, hto - cti, dt_min)
        net.append(Exchanger("process", i, j, val(q[(i, j, k)]), a, hti, hto, cti, cto, stage=k))
    for n, j, k in heat:
        if val(qh[(n, j, k)]) <= 0.5:
            continue
        cti, cto = val(Tc[(j, k + 1)]), val(tch[(n, j, k)])
        a = _area_phys(
            val(qh[(n, j, k)]), _u(HU[n].h, C[j].h), HU[n].t_in - cto, HU[n].t_out - cti, dt_min
        )
        net.append(
            Exchanger(
                "heater", n, j, val(qh[(n, j, k)]), a, HU[n].t_in, HU[n].t_out, cti, cto, stage=k
            )
        )
    for mm, i, k in cool:
        if val(qc[(mm, i, k)]) <= 0.5:
            continue
        hti, hto = val(Th[(i, k)]), val(thc[(mm, i, k)])
        a = _area_phys(
            val(qc[(mm, i, k)]), _u(H[i].h, CU[mm].h), hti - CU[mm].t_out, hto - CU[mm].t_in, dt_min
        )
        net.append(
            Exchanger(
                "cooler",
                i,  # convention network.Exchanger : hot = courant chaud (procede)
                mm,  # cold = utilite froide
                val(qc[(mm, i, k)]),
                a,
                hti,
                hto,
                CU[mm].t_in,
                CU[mm].t_out,
                stage=k,
            )
        )
    for j in C:
        ehj = ext_heater[j]
        if ehj and val(qhu[j]) > 0.5:
            cti, cto = val(Tc[(j, 1)]), C[j].t_out
            a = _area_phys(
                val(qhu[j]), _u(HU[ehj].h, C[j].h), HU[ehj].t_in - cto, HU[ehj].t_out - cti, dt_min
            )
            net.append(
                Exchanger(
                    "heater",
                    ehj,
                    j,
                    val(qhu[j]),
                    a,
                    HU[ehj].t_in,
                    HU[ehj].t_out,
                    cti,
                    cto,
                    stage="ext",
                )
            )
    for i in H:
        eci = ext_cooler[i]
        if eci and val(qcu[i]) > 0.5:
            hti, hto = val(Th[(i, n_stages + 1)]), H[i].t_out
            a = _area_phys(
                val(qcu[i]), _u(H[i].h, CU[eci].h), hti - CU[eci].t_out, hto - CU[eci].t_in, dt_min
            )
            net.append(
                Exchanger(
                    "cooler",
                    i,  # convention network.Exchanger : hot = courant chaud (procede)
                    eci,  # cold = utilite froide
                    val(qcu[i]),
                    a,
                    hti,
                    hto,
                    CU[eci].t_in,
                    CU[eci].t_out,
                    stage="ext",
                )
            )
    return net
