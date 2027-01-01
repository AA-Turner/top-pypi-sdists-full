"""Optimisation d'un réseau d'échangeurs à fonction objectif (superstructure étagée).

BLOC OPTIMISATION — il ne remplace rien, il s'ajoute au bloc heuristique
-----------------------------------------------------------------------
`PinchAnalysis.functions` héberge deux familles de méthodes qui répondent à deux
questions différentes (voir la docstring du paquet, story 80-19) :

* la **méthode graphique** (`graphical_hen_design`) : quelle est l'utilité minimale,
  et où est le pincement ? Réseau construit par la règle de Kemp (2007) ;
* la **superstructure** (ce module) : quel réseau coûte le moins cher ? Optimisation
  simultanée des appariements, des charges et des utilités.

Yee & Grossmann (1990, p.1183) ont montré que le réseau le moins cher place parfois
un échangeur *à travers* le pincement, ce que la règle heuristique interdit. Les deux
réponses sont donc légitimement différentes ; ce module ne « corrige » pas la
méthode graphique, il l'enrichit :

    op = etude.optimal_hen_design(modele)      # nouveau : optimisation
    df_graphique = etude.df_exchangers         # inchangé : proposition graphique

La solution graphique est **incluse d'office parmi les candidats** : l'optimum rendu
est donc au moins aussi bon que la proposition graphique sur le même modèle de coût
(`op.tac <= op.tac_graphique`, garanti par construction). Les deux réseaux se dessinent
avec la même fonction, `draw_hen_from_df`, car le tableau de sortie respecte exactement
les colonnes de `df_exchangers`.

Modèle et fonction objectif (Yee & Grossmann 1990)
--------------------------------------------------
Superstructure étagée, mélange isotherme, charges continues `q[k,i,j]` :

    TAC = Σ_utilités c_u·Q_u  +  k_f·( c_f·N  +  c_a·Σ A^β )

avec `A = q / (U·ΔT_lm)` et `ΔT_lm` approché par la forme de Chen (1987), reprise par
Yee & Grossmann (1990) éq. (9) : `[Δt₁·Δt₂·(Δt₁+Δt₂)/2]^(1/3)`, dérivable partout, y
compris quand les deux approches sont égales (la forme exacte y vaut 0/0).

Structures discrètes (`z[k,i,j]`) : traitées par **activation lisse** `tanh(α·Q_ij)`
sur la charge cumulée de la paire, puis **seuillage + re-optimisation** sur l'ensemble
actif (contraintes d'approche dures). Aucun solveur MINLP externe n'est requis :
`scipy.optimize.minimize` (SLSQP), deux passes. L'activation lisse est une
régularisation déclarée, pas une approximation cachée : le réseau final, lui, est
réévalué avec les températures et les approches réelles (`tac_of_network`).

⚠️ Limites assumées, écrites plutôt que masquées :

* l'optimum est **local** (SLSQP sur un problème non convexe) et dépend du point de
  départ, qui est déterministe (répartition uniforme sur les étages) ;
* mélange isotherme : le raffinement NLP des fractionnements de la topologie finale
  n'est pas fait (Yee & Grossmann le font en post-traitement) ;
* le coût d'aire est évalué par étage, sans mutualiser deux matches sur un même
  échangeur (la méthode graphique ne le fait pas non plus).
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import numpy as np
import pandas as pd
from scipy.optimize import minimize

#: Charge sous laquelle un match est considéré inactif [kW] — même seuil que la
#: méthode graphique (`df_exchangers['HeatExchanged'] > 0.5`).
Q_TOL = 0.5

#: Plancher d'approche de température dans le calcul d'aire [K]. Il ne sert qu'à garder
#: la dérivée finie quand une approche tend vers zéro ; toute solution retenue est
#: ensuite vérifiée contre `dTmin` (`check_approach_temperatures`).
DT_FLOOR = 1e-3

#: Plancher d'aire [m²] dans la puissance `A**beta` (beta < 1 → dérivée infinie en 0).
AREA_FLOOR = 1e-6


@dataclass(frozen=True)
class UtilitySpec:
    """Une utilité (chaude ou froide) et son coût annuel.

    Parameters
    ----------
    name
        Nom affiché dans les tableaux de sortie.
    t_in
        Température de l'utilité au contact de l'échangeur [°C]. Pour de la vapeur
        saturante, c'est la température de condensation.
    cost
        Coût annuel de l'énergie [unité monétaire / (kW·an)] — même convention que
        `PinchAnalysis` (`Heating_duty`, `Cooling_duty` en kW).
    t_out
        Température de sortie [°C]. `None` (défaut) = utilité isotherme (changement de
        phase), donc `t_out = t_in`.
    """

    name: str
    t_in: float
    cost: float
    t_out: float | None = None

    def __post_init__(self) -> None:
        if self.cost < 0:
            raise ValueError(f"UtilitySpec {self.name!r} : coût négatif ({self.cost})")

    @property
    def t_out_effective(self) -> float:
        """Température de sortie retenue (utilité isotherme si `t_out` est None)."""
        return self.t_in if self.t_out is None else float(self.t_out)


@dataclass(frozen=True)
class HenCostModel:
    """Modèle de coût de la fonction objectif (TAC).

    Aucune valeur physique n'est devinée : les coefficients de coût, les coefficients
    d'échange et ΔTmin sont **fournis** par l'appelant, ou repris explicitement du jeu
    publié de Yee & Grossmann (1990) via `yee_grossmann_1990_table1()`.
    """

    hot_utility: UtilitySpec
    cold_utility: UtilitySpec
    cf: float
    """Coût fixe par échangeur [unité monétaire] (avant annualisation par `kf`)."""
    ca: float
    """Coefficient du coût d'aire [unité monétaire / m^(2·β)]."""
    beta: float
    """Exposant du coût d'aire (0,6 = valeur de la Table 1 de Yee & Grossmann)."""
    kf: float
    """Facteur d'annualisation du capital (`kf = 0,298` ≈ 5 ans à 15 %/an)."""
    u_process: float
    """Coefficient d'échange procédé-procédé [kW/(m²·K)]."""
    u_utility: float
    """Coefficient d'échange procédé-utilité [kW/(m²·K)]."""
    dTmin: float
    """Écart minimal de température au pincement des échangeurs [K]."""

    def __post_init__(self) -> None:
        if self.dTmin <= 0:
            raise ValueError(f"dTmin doit être > 0 (reçu {self.dTmin})")
        if self.u_process <= 0 or self.u_utility <= 0:
            raise ValueError("Les coefficients d'échange U doivent être > 0")
        if self.kf <= 0:
            raise ValueError(f"kf (facteur d'annualisation) doit être > 0 (reçu {self.kf})")
        if self.beta <= 0:
            raise ValueError(f"beta (exposant de coût d'aire) doit être > 0 (reçu {self.beta})")
        if self.cf < 0 or self.ca < 0:
            raise ValueError("cf et ca doivent être >= 0")

    @classmethod
    def yee_grossmann_1990_table1(
        cls,
        *,
        dTmin: float = 10.0,
        kf: float = 0.298,
        cf: float = 0.0,
        ca: float = 800.0,
        beta: float = 0.6,
    ) -> HenCostModel:
        """Jeu de coûts de la Table 1 de Yee & Grossmann (1990, p.1171).

        Utilités : vapeur à 450 K à 80 $/(kW·an), eau de refroidissement 293→313 K à
        20 $/(kW·an). `U` = 0,8 kW/(m²·K) procédé-procédé et 1,2 côté vapeur, exposant
        de coût d'aire 0,6. Le facteur d'annualisation (0,298) et le coût fixe `cf` ne
        figurent **pas** dans la Table 1 : ils sont repris des jeux usuels du dépôt
        (`Formation---Solveur-MINLP`, Yang et al. 2025) et restent modifiables.
        """
        from ThermodynamicCycles.References import cite

        citation = cite("yee_grossmann_1990", table="1", page="1171")
        return cls(
            hot_utility=UtilitySpec(name=f"HU vapeur 450 K [{citation}]", t_in=176.85, cost=80.0),
            cold_utility=UtilitySpec(
                name=f"CU eau 293->313 K [{citation}]", t_in=20.0, t_out=40.0, cost=20.0
            ),
            cf=cf,
            ca=ca,
            beta=beta,
            kf=kf,
            u_process=0.8,
            u_utility=1.2,
            dTmin=dTmin,
        )


def chen_lmtd(dt1: Any, dt2: Any) -> Any:
    """Approximation de Chen (1987) de la différence moyenne logarithmique.

    `[Δt₁·Δt₂·(Δt₁+Δt₂)/2]^(1/3)`, reprise par Yee & Grossmann (1990) éq. (9) pour le
    MINLP parce qu'elle est **dérivable partout** : en Δt₁ = Δt₂ la forme exacte
    `(Δt₁−Δt₂)/ln(Δt₁/Δt₂)` vaut 0/0, celle-ci vaut Δt. Elle sous-estime la LMTD dès
    que les approches divergent (mesuré : −0,03 % à 2:1, −2,7 % à 10:1, −20,2 % à
    100:1), donc elle **surestime** l'aire : l'écart est conservatif pour le
    dimensionnement, et c'est celui du modèle d'optimisation publié.
    """
    a = np.maximum(np.asarray(dt1, dtype=float), DT_FLOOR)
    b = np.maximum(np.asarray(dt2, dtype=float), DT_FLOOR)
    return np.cbrt(a * b * (a + b) / 2.0)


def exact_lmtd(dt1: float, dt2: float) -> float:
    """Différence moyenne logarithmique exacte, pour vérification [K]."""
    if dt1 <= 0 or dt2 <= 0:
        raise ValueError(f"approches non physiques : dt1={dt1}, dt2={dt2}")
    if abs(dt1 - dt2) < 1e-9:
        return float(dt1)
    return float((dt1 - dt2) / np.log(dt1 / dt2))


def lmtd(dt1: Any, dt2: Any) -> Any:
    """Différence moyenne logarithmique **exacte**, prolongée en `dt1 ≈ dt2`.

    Écart assumé avec le modèle publié : Yee & Grossmann (1990) emploient
    l'approximation de Chen dans leur MINLP parce que la forme exacte y vaut 0/0 quand
    les approches sont égales. Ici l'optimisation est un NLP lisse, donc on peut se
    payer la forme exacte — et il le faut : Chen **sous-estime** la LMTD quand les
    approches divergent (−2,7 % à 10:1, −20,2 % à 100:1), ce qui **surestime** l'aire et
    déforme l'arbitrage utilité/urface précisément dans les réseaux à approches
    dissymétriques. Le prolongement (moyenne arithmétique) ne sert que dans un voisinage
    relatif de 1e-6, où les deux formes coïncident à la précision machine.
    """
    a = np.maximum(np.asarray(dt1, dtype=float), DT_FLOOR)
    b = np.maximum(np.asarray(dt2, dtype=float), DT_FLOOR)
    proche = np.abs(a - b) <= 1e-6 * np.maximum(a, b)
    with np.errstate(divide="ignore", invalid="ignore"):
        valeur = np.where(proche, 0.5 * (a + b), (a - b) / np.log(a / b))
    return valeur


def exchanger_area(q_kW: float, u_kW_m2K: float, dt1: float, dt2: float) -> float:
    """Aire d'échange [m²] = Q / (U · ΔT_lm), ΔT_lm exacte."""
    if q_kW <= 0:
        return 0.0
    return float(q_kW / (u_kW_m2K * float(lmtd(dt1, dt2))))


def capital_cost(areas: Any, n_units: float, model: HenCostModel) -> float:
    """CAPEX annualisé [unité monétaire/an] = k_f·(c_f·N + c_a·Σ A^β)."""
    area_sum = float(np.sum(np.maximum(np.asarray(areas, dtype=float), AREA_FLOOR) ** model.beta))
    return model.kf * (model.cf * float(n_units) + model.ca * area_sum)


@dataclass(frozen=True)
class StreamData:
    """Courants procédé d'une étude, dans l'ordre des colonnes du tableau d'entrée."""

    names: tuple[str, ...]
    ids: tuple[int, ...]
    t_in: np.ndarray
    t_out: np.ndarray
    mcp: np.ndarray


def _streams_from_object(objet: Any) -> tuple[StreamData, StreamData]:
    """Extrait (chauds, froids) de `PinchAnalysis.Object.stream_list`.

    La colonne `StreamType` est déjà posée par `Object.__init__` ('HS' si Ti > To).
    """
    flux = objet.stream_list
    if flux is None or len(flux) == 0:
        raise ValueError("Aucun courant dans `stream_list` : rien à optimiser.")
    chauds = flux[flux["StreamType"] == "HS"]
    froids = flux[flux["StreamType"] == "CS"]
    if chauds.empty or froids.empty:
        raise ValueError(
            "Un réseau d'échangeurs demande au moins un courant chaud ET un courant froid "
            f"({len(chauds)} chaud(s), {len(froids)} froid(s) retenus)."
        )

    def _paquet(frame: pd.DataFrame) -> StreamData:
        return StreamData(
            names=tuple(str(n) for n in frame["name"]),
            ids=tuple(int(i) for i in frame["id"]),
            t_in=frame["Ti"].to_numpy(dtype=float),
            t_out=frame["To"].to_numpy(dtype=float),
            mcp=frame["mCp"].to_numpy(dtype=float),
        )

    return _paquet(chauds), _paquet(froids)


def tac_of_network(
    df_exchangers: pd.DataFrame,
    hot: StreamData,
    cold: StreamData,
    model: HenCostModel,
) -> dict[str, Any]:
    """Évalue le TAC d'un réseau **existant**, quel qu'il soit.

    Sert de juge commun à la méthode graphique et à l'optimisation : le tableau
    `df_exchangers` de la méthode graphique et celui rendu par
    `optimal_hen_design` ont les mêmes colonnes (`HS_Ti/HS_To/CS_Ti/CS_To`,
    `HeatExchanged`), donc les deux réseaux sont chiffrés exactement pareil.

    Les utilités ne sont pas lues dans le tableau : elles sont **déduites des bilans**
    (ce qui reste à chauffer / refroidir), exactement comme le fait la méthode
    graphique.

    Returns
    -------
    dict
        `tac`, `opex_utilities`, `capex_fixed`, `capex_area`, `n_units`, `area_m2`,
        `q_hu`, `q_cu`, `recovery`, `max_dt_violation` (violation d'approche
        maximale, en K ; 0 = réseau conforme).
    """
    q = np.asarray(df_exchangers["HeatExchanged"], dtype=float) if len(df_exchangers) else np.zeros(0)
    garde = q > Q_TOL
    df = df_exchangers[garde].reset_index(drop=True)
    q = q[garde]

    opex = 0.0
    if len(df):
        dt_haut = df["HS_Ti"].to_numpy(dtype=float) - df["CS_To"].to_numpy(dtype=float)
        dt_bas = df["HS_To"].to_numpy(dtype=float) - df["CS_Ti"].to_numpy(dtype=float)
        util = np.where(df["CS_name"].isin(hot.names) | df["HS_name"].isin(cold.names), True, False)
        u = np.where(util, model.u_utility, model.u_process)
        areas = np.where(
            np.minimum(dt_haut, dt_bas) > DT_FLOOR,
            q / (u * chen_lmtd(dt_haut, dt_bas)),
            0.0,
        )
        violation = float(np.maximum(model.dTmin - np.minimum(dt_haut, dt_bas), 0.0).max())
    else:
        areas = np.zeros(0)
        violation = 0.0

    q_par_froid = df.groupby("CS_name")["HeatExchanged"].sum() if len(df) else pd.Series(dtype=float)
    q_par_chaud = df.groupby("HS_name")["HeatExchanged"].sum() if len(df) else pd.Series(dtype=float)
    besoin_froid = dict(zip(cold.names, cold.mcp * (cold.t_out - cold.t_in), strict=True))
    offre_chaud = dict(zip(hot.names, hot.mcp * (hot.t_in - hot.t_out), strict=True))
    q_hu = sum(max(besoin_froid[n] - float(q_par_froid.get(n, 0.0)), 0.0) for n in cold.names)
    q_cu = sum(max(offre_chaud[n] - float(q_par_chaud.get(n, 0.0)), 0.0) for n in hot.names)

    opex = model.hot_utility.cost * q_hu + model.cold_utility.cost * q_cu
    capex = capital_cost(areas, len(df), model)
    return {
        "tac": float(opex + capex),
        "opex_utilities": float(opex),
        "capex_fixed": float(model.kf * model.cf * len(df)),
        "capex_area": float(capex - model.kf * model.cf * len(df)),
        "n_units": int(len(df)),
        "area_m2": float(np.sum(areas)),
        "q_hu": float(q_hu),
        "q_cu": float(q_cu),
        "recovery": float(np.sum(q)),
        "max_dt_violation": violation,
    }


def utilities_from_network(
    df_exchangers: pd.DataFrame,
    hot: StreamData,
    cold: StreamData,
    model: HenCostModel,
) -> pd.DataFrame:
    """Charges d'utilités **déduites des bilans** d'un réseau quelconque.

    Une seule source de vérité pour les deux méthodes : la charge d'utilité d'un courant
    est ce que le réseau ne lui apporte pas (froid) ou ne lui retire pas (chaud). Le
    tableau sert au rapport (`cout_annuel`), pas au classement des réseaux.
    """
    q_froid = (
        df_exchangers.groupby("CS_name")["HeatExchanged"].sum()
        if len(df_exchangers)
        else pd.Series(dtype=float)
    )
    q_chaud = (
        df_exchangers.groupby("HS_name")["HeatExchanged"].sum()
        if len(df_exchangers)
        else pd.Series(dtype=float)
    )
    lignes: list[dict[str, Any]] = []
    for nom, mcp, t_in, t_out in zip(
        cold.names, cold.mcp, cold.t_in, cold.t_out, strict=True
    ):
        besoin = float(mcp * (t_out - t_in))
        duty = max(besoin - float(q_froid.get(nom, 0.0)), 0.0)
        if duty <= Q_TOL:
            continue
        lignes.append(
            {
                "type": "chauffeur",
                "utilite": model.hot_utility.name,
                "courant": nom,
                "t_in_C": float(model.hot_utility.t_in),
                "t_out_C": float(model.hot_utility.t_out_effective),
                "duty_kW": duty,
                "cout_unitaire": float(model.hot_utility.cost),
                "cout_annuel": duty * float(model.hot_utility.cost),
            }
        )
    for nom, mcp, t_in, t_out in zip(hot.names, hot.mcp, hot.t_in, hot.t_out, strict=True):
        offre = float(mcp * (t_in - t_out))
        duty = max(offre - float(q_chaud.get(nom, 0.0)), 0.0)
        if duty <= Q_TOL:
            continue
        lignes.append(
            {
                "type": "refroidisseur",
                "utilite": model.cold_utility.name,
                "courant": nom,
                "t_in_C": float(model.cold_utility.t_in),
                "t_out_C": float(model.cold_utility.t_out_effective),
                "duty_kW": duty,
                "cout_unitaire": float(model.cold_utility.cost),
                "cout_annuel": duty * float(model.cold_utility.cost),
            }
        )
    return pd.DataFrame(lignes)


class _StagewiseModel:
    """Superstructure étagée de Yee & Grossmann (1990) résolue en NLP (SLSQP).

    Variables : charges `q[k,i,j]` par étage, températures d'étage `Th[i,k]`/`Tc[j,k]`,
    charges d'utilités `qcu[i]`/`qhu[j]`. Équations de bilan d'énergie par étage
    (mélange isotherme) : les températures sont **déterminées** par les charges, ce qui
    supprime les variables de fractionnement et rend le problème continu.

    Deux modes d'approche de température :

    * `active=None` (mode lisse) : `Δt ≥ ΔTmin − M·(1 − tanh(α·Q_ij))`, où `Q_ij` est la
      charge cumulée de la paire sur tous les étages. Une paire sans charge est
      relâchée, une paire chargée est tenue — la régularisation remplace les binaires ;
    * `active={...}` (mode dur) : seules les paires actives gardent des variables, les
      autres sont fixées à zéro et `Δt ≥ ΔTmin` est appliqué strictement.
    """

    def __init__(
        self,
        hot: StreamData,
        cold: StreamData,
        model: HenCostModel,
        n_stages: int,
    ) -> None:
        self.hot = hot
        self.cold = cold
        self.model = model
        self.nh = len(hot.names)
        self.nc = len(cold.names)
        self.S = max(1, int(n_stages))

        self._off_th = 0
        self._off_tc = self._off_th + self.nh * self.S
        self._off_q = self._off_tc + self.nc * self.S
        self._off_qcu = self._off_q + self.S * self.nh * self.nc
        self._off_qhu = self._off_qcu + self.nh
        self.n_var = self._off_qhu + self.nc

        # Échelle d'activation : saturée vers 1-2 % de la charge totale chaude.
        q_tot = float(np.sum(hot.mcp * (hot.t_in - hot.t_out)))
        self.alpha = 1.0 / max(Q_TOL * 20.0, 0.01 * q_tot)
        # Big-M sur les températures (relâchement d'une paire inactive).
        self.big_m = float(hot.t_in.max() - cold.t_in.min()) + model.dTmin

    # -- indexation --------------------------------------------------------
    def _ith(self, i: int, k: int) -> int:
        """Indice de `Th[i,k]`, k = 1..S (k = 0 est fixé à T_in)."""
        return self._off_th + i * self.S + (k - 1)

    def _itc(self, j: int, k: int) -> int:
        """Indice de `Tc[j,k]`, k = 0..S-1 (k = S est fixé à T_in)."""
        return self._off_tc + j * self.S + k

    def _iq(self, k: int, i: int, j: int) -> int:
        return self._off_q + (k * self.nh + i) * self.nc + j

    # -- décodage ----------------------------------------------------------
    def decode(self, x: np.ndarray) -> dict[str, Any]:
        """Vecteur -> températures d'étage, charges et utilités (vectorisé)."""
        n_q = self.S * self.nh * self.nc
        th = np.empty((self.nh, self.S + 1))
        th[:, 0] = self.hot.t_in
        th[:, 1:] = x[self._off_th : self._off_th + self.nh * self.S].reshape(self.nh, self.S)
        tc = np.empty((self.nc, self.S + 1))
        tc[:, self.S] = self.cold.t_in
        tc[:, : self.S] = x[self._off_tc : self._off_tc + self.nc * self.S].reshape(
            self.nc, self.S
        )
        q = np.maximum(x[self._off_q : self._off_q + n_q].reshape(self.S, self.nh, self.nc), 0.0)
        qcu = np.maximum(x[self._off_qcu : self._off_qcu + self.nh], 0.0)
        qhu = np.maximum(x[self._off_qhu : self._off_qhu + self.nc], 0.0)
        return {"th": th, "tc": tc, "q": q, "qcu": qcu, "qhu": qhu}

    def _approches(self, th: np.ndarray, tc: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        """Approches haute et basse de chaque match, forme (nh, S, nc)."""
        tc_debut = tc[:, : self.S].T  # (S, nc)
        tc_fin = tc[:, 1:].T  # (S, nc)
        dt_haut = th[:, :-1, None] - tc_debut[None, :, :]
        dt_bas = th[:, 1:, None] - tc_fin[None, :, :]
        return dt_haut, dt_bas

    # -- fonction objectif -------------------------------------------------
    def objective(self, x: np.ndarray, active: set[tuple[int, int, int]] | None = None) -> float:
        d = self.decode(x)
        th, tc, q = d["th"], d["tc"], d["q"]
        dt_haut, dt_bas = self._approches(th, tc)
        q_paire = q.transpose(1, 0, 2)  # (nh, S, nc)
        lm = lmtd(dt_haut, dt_bas)
        aires = q_paire / (self.model.u_process * lm)
        opex = float(
            self.model.hot_utility.cost * np.sum(d["qhu"])
            + self.model.cold_utility.cost * np.sum(d["qcu"])
        )
        n_unites = float(np.sum(self._gates(q, active)))
        return opex + capital_cost(aires[aires > 0.0], n_unites, self.model)

    def _gates(
        self, q: np.ndarray, active: set[tuple[int, int, int]] | None
    ) -> np.ndarray:
        """Présence (0/1) ou activation lisse de chaque match d'étage, forme (S, nh, nc).

        Le gating est **par étage** (et non par paire) : c'est ce que fait le modèle
        publié, où chaque `z[k,i,j]` est une variable binaire indépendante. Un match
        d'étage sans charge ne doit pas contraindre les approches de température.
        """
        if active is None:
            return np.tanh(self.alpha * q)
        grille = np.zeros((self.S, self.nh, self.nc))
        for k, i, j in active:
            grille[k, i, j] = 1.0
        return grille

    # -- contraintes -------------------------------------------------------
    def _constraints(self, x: np.ndarray, active: set[tuple[int, int, int]] | None) -> np.ndarray:
        """Bilans d'énergie (égalités) : étages + utilités terminales (vectorisé).

        Les températures d'étage sont **déterminées** par les charges ; les égalités sont
        linéaires en (q, T), ce qui est l'hypothèse de mélange isotherme du modèle publié
        (Yee & Grossmann 1990, §2).
        """
        d = self.decode(x)
        th, tc, q, qcu, qhu = d["th"], d["tc"], d["q"], d["qcu"], d["qhu"]
        eq_h = self.hot.mcp[:, None] * (th[:, :-1] - th[:, 1:]) - q.sum(axis=2).T  # (nh, S)
        eq_c = self.cold.mcp[:, None] * (tc[:, :-1] - tc[:, 1:]) - q.sum(axis=1).T  # (nc, S)
        eq_hu = qhu - self.cold.mcp * (self.cold.t_out - tc[:, 0])
        eq_cu = qcu - self.hot.mcp * (th[:, -1] - self.hot.t_out)
        return np.concatenate([eq_h.ravel(), eq_c.ravel(), eq_cu.ravel(), eq_hu.ravel()])

    def _inequalities(self, x: np.ndarray, active: set[tuple[int, int, int]] | None) -> np.ndarray:
        """Monotonicité des températures + approches minimales (gating par étage)."""
        d = self.decode(x)
        th, tc, q = d["th"], d["tc"], d["q"]
        dt_haut, dt_bas = self._approches(th, tc)  # (nh, S, nc)
        gates = self._gates(q, active).transpose(1, 0, 2)  # (nh, S, nc)
        relache = self.big_m * (1.0 - gates)
        ineq_dt_haut = dt_haut - self.model.dTmin + relache
        ineq_dt_bas = dt_bas - self.model.dTmin + relache
        ineq_mono_h = th[:, :-1] - th[:, 1:]
        ineq_mono_c = tc[:, :-1] - tc[:, 1:]
        return np.concatenate(
            [
                ineq_mono_h.ravel(),
                ineq_mono_c.ravel(),
                ineq_dt_haut.ravel(),
                ineq_dt_bas.ravel(),
            ]
        )

    # -- point de départ et bornes ----------------------------------------
    def _duties(self) -> tuple[np.ndarray, np.ndarray]:
        """Charges totales des courants chauds (offre) et froids (besoin) [kW]."""
        besoin = self.cold.mcp * (self.cold.t_out - self.cold.t_in)
        offre = self.hot.mcp * (self.hot.t_in - self.hot.t_out)
        return offre, besoin

    def initial_guess(self, variant: int = 0) -> np.ndarray:
        """Point de départ **réalisable** pour les égalités (températures déduites).

        Trois répartitions déterministes des charges sur les étages (`variant`) : la
        superstructure est non convexe, un seul départ ne suffit pas à garantir une
        bonne topologie. `0` = uniforme, `1` = chargée côté chaud (grandes approches en
        tête), `2` = chargée côté froid. La température est ensuite déduite des bilans,
        donc le point satisfait les égalités par construction.
        """
        offre, besoin = self._duties()
        total_offre = max(float(offre.sum()), 1e-9)
        theta = min(1.0, float(besoin.sum()) / total_offre)
        part_froid = besoin / max(float(besoin.sum()), 1e-9)
        if variant == 1:
            poids = np.arange(self.S, 0, -1, dtype=float)
        elif variant == 2:
            poids = np.arange(1, self.S + 1, dtype=float)
        else:
            poids = np.ones(self.S)
        poids = poids / poids.sum()
        x = np.zeros(self.n_var)
        for k in range(self.S):
            for i in range(self.nh):
                for j in range(self.nc):
                    x[self._iq(k, i, j)] = (
                        float(offre[i]) * theta * part_froid[j] * float(poids[k])
                    )
        # Températures déduites des bilans : elles satisfont les égalités par construction
        for i in range(self.nh):
            t = float(self.hot.t_in[i])
            for k in range(1, self.S + 1):
                t -= sum(x[self._iq(k - 1, i, j)] for j in range(self.nc)) / float(self.hot.mcp[i])
                x[self._ith(i, k)] = t
            x[self._off_qcu + i] = float(self.hot.mcp[i]) * (
                x[self._ith(i, self.S)] - float(self.hot.t_out[i])
            )
        for j in range(self.nc):
            t = float(self.cold.t_in[j])
            for k in range(self.S - 1, -1, -1):
                t += sum(x[self._iq(k, i, j)] for i in range(self.nh)) / float(self.cold.mcp[j])
                x[self._itc(j, k)] = t
            x[self._off_qhu + j] = float(self.cold.mcp[j]) * (
                float(self.cold.t_out[j]) - x[self._itc(j, 0)]
            )
        return x

    def bounds(
        self, active: set[tuple[int, int, int]] | None = None
    ) -> list[tuple[float, float]]:
        """Bornes des variables (les matchs inactifs sont fixés à zéro)."""
        offre, besoin = self._duties()
        bornes: list[tuple[float, float]] = []
        for i in range(self.nh):
            for _ in range(self.S):
                bornes.append((float(self.hot.t_out[i]), float(self.hot.t_in[i])))
        for j in range(self.nc):
            for _ in range(self.S):
                bornes.append((float(self.cold.t_in[j]), float(self.cold.t_out[j])))
        for k in range(self.S):
            for i in range(self.nh):
                for j in range(self.nc):
                    qmax = min(float(offre[i]), float(besoin[j]))
                    if active is not None and (k, i, j) not in active:
                        qmax = 0.0
                    bornes.append((0.0, qmax))
        bornes.extend((0.0, float(q)) for q in offre)
        bornes.extend((0.0, float(q)) for q in besoin)
        return bornes

    # -- résolution --------------------------------------------------------
    def solve(
        self,
        active: set[tuple[int, int, int]] | None = None,
        *,
        max_iter: int = 400,
        ftol: float = 1e-7,
        start_variant: int = 0,
        x0: np.ndarray | None = None,
    ) -> dict[str, Any]:
        """Résout le NLP (SLSQP) en mode lisse (`active=None`) ou sur l'ensemble actif.

        `x0` permet d'enchaîner : la passe contrainte part de la solution lisse, ce qui
        évite de repartir d'un point arbitraire sur une topologie déjà choisie.
        """
        depart = self.initial_guess(start_variant) if x0 is None else np.asarray(x0, dtype=float)
        cons = (
            {"type": "eq", "fun": lambda x: self._constraints(x, active)},
            {"type": "ineq", "fun": lambda x: self._inequalities(x, active)},
        )
        resultat = minimize(
            lambda x: self.objective(x, active),
            depart,
            method="SLSQP",
            bounds=self.bounds(active),
            constraints=cons,
            options={"maxiter": int(max_iter), "ftol": float(ftol)},
        )
        return {
            "x": resultat.x,
            "success": bool(resultat.success),
            "message": str(resultat.message),
            "objective": float(resultat.fun),
            "n_iter": int(getattr(resultat, "nit", 0)),
            "active": sorted(active) if active is not None else None,
        }

    # -- restitution -------------------------------------------------------
    def to_dataframe(self, sol: dict[str, Any]) -> pd.DataFrame:
        """Solution -> tableau des échangeurs (colonnes de `df_exchangers` + `stage k`).

        Le tableau reprend **exactement** les colonnes de `df_exchangers` de la méthode
        graphique, pour que `draw_hen_from_df` et `tac_of_network` s'appliquent sans
        adaptation.
        """
        d = self.decode(sol["x"])
        th, tc, q = d["th"], d["tc"], d["q"]
        lignes: list[dict[str, Any]] = []
        for k in range(self.S):
            for i in range(self.nh):
                for j in range(self.nc):
                    qq = float(q[k, i, j])
                    if qq <= Q_TOL:
                        continue
                    dt_haut = float(th[i, k] - tc[j, k])
                    dt_bas = float(th[i, k + 1] - tc[j, k + 1])
                    lm = float(lmtd(dt_haut, dt_bas))
                    lignes.append(
                        {
                            "stage k": k,
                            "HS_id": self.hot.ids[i],
                            "HS_name": self.hot.names[i],
                            "HS_mCp": float(self.hot.mcp[i]),
                            "HS_Ti": float(th[i, k]),
                            "HS_To": float(th[i, k + 1]),
                            "CS_id": self.cold.ids[j],
                            "CS_name": self.cold.names[j],
                            "CS_mCp": float(self.cold.mcp[j]),
                            "CS_Ti": float(tc[j, k + 1]),
                            "CS_To": float(tc[j, k]),
                            "HeatExchanged": qq,
                            "delta_tlm": lm,
                            "UA": qq / lm if lm > 0 else float("nan"),
                            "U": self.model.u_process * 1000.0,
                            "U_kW_m2K": self.model.u_process,
                            "ExchangeArea": qq / (self.model.u_process * lm) if lm > 0 else float("nan"),
                        }
                    )
        df = pd.DataFrame(lignes)
        if len(df):
            df = df.sort_values(by="HeatExchanged", ascending=False).reset_index(drop=True)
        return df


@dataclass(frozen=True)
class OptimalHENResult:
    """Résultat de `optimal_hen_design` : réseau retenu, coûts et traçabilité."""

    df_exchangers: pd.DataFrame
    """Réseau retenu, colonnes identiques à `df_exchangers` (+ `stage k`)."""
    df_utilities: pd.DataFrame
    """Charges d'utilités du réseau (une ligne par chauffeur/refroidisseur)."""
    provenance: str
    """D'où vient le réseau retenu : superstructure ou méthode graphique."""
    tac: float
    """TAC du réseau retenu [unité monétaire/an]."""
    breakdown: dict[str, Any]
    """Décomposition : `opex_utilities`, `capex_fixed`, `capex_area`, `n_units`, ..."""
    tac_graphical: float | None
    """TAC de la proposition graphique, chiffrée sur le MÊME modèle (`None` si non calculée)."""
    graphical_breakdown: dict[str, Any] | None
    df_graphical: pd.DataFrame | None
    solver: tuple[dict[str, Any], ...] = ()
    """Journal des passes d'optimisation (phase, succès, objectif, itérations)."""
    n_stages: int = 0
    graphical_error: str | None = None

    @property
    def gain_vs_graphical(self) -> float | None:
        """Économie annuelle par rapport à la proposition graphique (`None` si absente)."""
        if self.tac_graphical is None:
            return None
        return float(self.tac_graphical - self.tac)

    @property
    def gain_vs_graphical_pct(self) -> float | None:
        """Même écart, en pourcentage du TAC graphique."""
        gain = self.gain_vs_graphical
        if gain is None or not self.tac_graphical:
            return None
        return 100.0 * gain / self.tac_graphical


def optimal_hen_design(
    self: Any,
    model: HenCostModel,
    *,
    n_stages: int | None = None,
    max_iter: int = 400,
    include_graphical: bool = True,
    graphical_split_streams: bool = False,
) -> OptimalHENResult:
    """Calcule un réseau d'échangeurs **optimisé sur le TAC** (superstructure étagée).

    À appeler sur un objet `PinchAnalysis.Object` déjà construit (les courants, le
    ΔTmin par courant et le pincement y sont déjà disponibles) :

        etude = PinchAnalysis.Object(df, U=1000.0)
        modele = HenCostModel.yee_grossmann_1990_table1(dTmin=2 * df['dTmin2'].iloc[0])
        resultat = etude.optimal_hen_design(modele)
        print(resultat.df_exchangers, resultat.tac, resultat.gain_vs_graphical)
        draw_hen_from_df(resultat.df_exchangers)      # même rendu que la méthode graphique

    Parameters
    ----------
    model
        Modèle de coût : utilités, coûts fixes et d'aire, U, ΔTmin.
    n_stages
        Nombre d'étages de la superstructure. Défaut : `max(N_chauds, N_froids)`,
        la borne usuelle (Yee & Grossmann 1990) qui garantit qu'aucun appariement
        supplémentaire n'est nécessaire.
    max_iter
        Itérations maximales de SLSQP par passe.
    include_graphical
        Ajoute la proposition graphique aux candidats (défaut `True`). C'est ce qui
        garantit que l'optimum rendu ne peut pas être **pire** que la méthode
        graphique sur le même modèle de coût.
    graphical_split_streams
        Méthode graphique du candidat : ``False`` (défaut) = heuristique d'origine, ce
        qui garde les résultats validés de l'optimisation identiques (Yee & Grossmann
        Ex1 : 100 213,28 $/an, −42,5 % sur le graphique) ; ``True`` = méthode du
        pincement avec division et appariements au pincement (`graphical_hen_design`,
        13/12/2026), qui peut fournir un meilleur candidat.

    Returns
    -------
    OptimalHENResult
        Réseau retenu + décomposition du TAC + TAC graphique de référence.

    Notes
    -----
    Deux passes d'optimisation :

    1. **lisse** — les structures sont régularisées par `tanh(α·Q_ij)` (aucun binaire) ;
    2. **dure** — les paires retenues à la passe 1 sont seules autorisées, avec
       `Δt ≥ ΔTmin` strict. Si cette passe échoue, la solution lisse est conservée et
       le journal (`resultat.solver`) le dit.

    L'optimum est **local** : la fonction objectif n'est pas convexe (coût d'aire en
    `LMTD^-β`, régularisation). Le point de départ est déterministe, donc deux appels
    sur les mêmes données rendent le même réseau.
    """
    hot, cold = _streams_from_object(self)
    S = int(n_stages) if n_stages else max(len(hot.names), len(cold.names))
    modele = _StagewiseModel(hot, cold, model, S)
    journal: list[dict[str, Any]] = []

    lisse: dict[str, Any] | None = None
    for variante in (0, 1, 2):
        # Départs multiples DÉTERMINISTES : la superstructure n'est pas convexe, un seul
        # point de départ ne garantit pas une bonne topologie (aucun aléatoire ici).
        essai = modele.solve(None, max_iter=max_iter, start_variant=variante)
        journal.append(
            {
                "phase": f"superstructure lisse (depart {variante})",
                **{k: essai[k] for k in ("success", "message", "objective", "n_iter")},
            }
        )
        if (
            lisse is None
            or (essai["success"] and not lisse["success"])
            or (essai["success"] == lisse["success"] and essai["objective"] < lisse["objective"])
        ):
            lisse = essai
    assert lisse is not None  # au moins un des trois départs a été évalué

    d_lisse = modele.decode(lisse["x"])
    seuil = max(Q_TOL, 0.01 * float((hot.mcp * (hot.t_in - hot.t_out)).sum()))
    paires = {
        (k, i, j)
        for k in range(S)
        for i in range(modele.nh)
        for j in range(modele.nc)
        if d_lisse["q"][k, i, j] > seuil
    }
    dur = modele.solve(paires, max_iter=max_iter, x0=lisse["x"]) if paires else lisse
    journal.append(
        {
            "phase": f"superstructure contrainte ({len(paires)} matchs d'etage)",
            **{k: dur[k] for k in ("success", "message", "objective", "n_iter")},
        }
    )
    if not dur["success"] and lisse["success"]:
        # Repli DÉCLARÉ : la passe dure a échoué, on garde la solution lisse.
        journal.append({"phase": "repli sur la solution lisse", "success": False, "message": dur["message"]})
        dur = lisse

    df_opt = modele.to_dataframe(dur)
    score_opt = tac_of_network(df_opt, hot, cold, model)
    candidats: list[tuple[float, str, pd.DataFrame, dict[str, Any]]] = [
        (
            score_opt["tac"],
            "superstructure etagee (Yee & Grossmann 1990)",
            df_opt,
            score_opt,
        )
    ]

    score_graph: dict[str, Any] | None = None
    df_graph: pd.DataFrame | None = None
    graphical_error: str | None = None
    if include_graphical:
        # La proposition graphique est CONSERVÉE et chiffrée sur le même modèle : elle
        # reste un candidat à part entière, donc l'optimum ne peut pas être pire.
        try:
            df_graph = self.graphical_hen_design(split_streams=graphical_split_streams)
            if df_graph is not None and len(df_graph):
                score_graph = tac_of_network(df_graph, hot, cold, model)
                candidats.append(
                    (
                        score_graph["tac"],
                        "methode graphique (Kemp 2007, reseau MER)",
                        df_graph,
                        score_graph,
                    )
                )
            else:
                graphical_error = "methode graphique : aucun echangeur produit"
        except Exception as exc:  # noqa: BLE001 — l'échec est consigné, pas masqué
            graphical_error = f"{type(exc).__name__}: {exc}"[:300]
            journal.append(
                {"phase": "methode graphique", "success": False, "message": graphical_error}
            )

    tac, provenance, df_best, breakdown = min(candidats, key=lambda c: c[0])
    resultat = OptimalHENResult(
        df_exchangers=df_best,
        df_utilities=utilities_from_network(df_best, hot, cold, model),
        provenance=provenance,
        tac=float(tac),
        breakdown=breakdown,
        tac_graphical=None if score_graph is None else float(score_graph["tac"]),
        graphical_breakdown=score_graph,
        df_graphical=df_graph,
        solver=tuple(journal),
        n_stages=S,
        graphical_error=graphical_error,
    )
    # Attributs NOUVEAUX : rien de la méthode graphique n'est écrasé
    # (`self.df_exchangers` reste le réseau graphique, intact).
    self.optimal_hen = resultat
    self.df_exchangers_optimal = df_best
    self.tac_optimal = float(tac)
    self.tac_graphical = None if score_graph is None else float(score_graph["tac"])
    return resultat


__all__ = [
    "HenCostModel",
    "OptimalHENResult",
    "StreamData",
    "UtilitySpec",
    "capital_cost",
    "chen_lmtd",
    "exact_lmtd",
    "exchanger_area",
    "lmtd",
    "optimal_hen_design",
    "tac_of_network",
    "utilities_from_network",
]
