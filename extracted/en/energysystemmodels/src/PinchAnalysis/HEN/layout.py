"""Coûts induits par l'implantation réelle : canalisations, pompage, déperditions.

Story 2-7 / Étape 4 du README. Complète le TAC SYNHEAT (Yang Eq. 42), qui suppose
implicitement **tous les courants au même point du plant** (distance nulle), par les
trois coûts que l'implantation physique fait apparaître :

    TAC_layout = TAC_Yang + CAPEX_tuyaux (annualisé) + OPEX_pompage + coût_déperditions

Différence avec `hen_minlp.physics.hen.piping` (non porté) (modèle « paire isolée » à débits
nominaux) : ici on chiffre un **réseau résolu**, c'est-à-dire une liste d'``Exchanger``
produite par le solveur. Le débit de CHAQUE branche est déduit de la charge et des
températures de l'échangeur lui-même (``Q = mcp · ΔT``) : chaque tuyau est donc
dimensionné pour son débit réel, ce qui rend pompage et déperditions dépendants de la
topologie et du fractionnement retenus.

Modèle physique (toutes les conventions sont paramétrables) :

1. **Longueur** — distance de Manhattan ``L1 = |Δx| + |Δy| + |Δz|`` entre les positions
   des deux courants raccordés, multipliée par ``round_trip`` (défaut 2 : aller +
   retour). L1 (et non L2) parce qu'un réseau de tuyauterie industriel suit les racks
   et les couloirs, orthogonaux par construction.
2. **Diamètre** — DN intérieur donnant ``velocity`` (défaut 1 m/s) pour le débit
   volumique de la branche, plancher ``min_dn_mm`` (DN25 : un piquage existe même à
   faible débit).
3. **Perte de charge** — Darcy-Weisbach + Colebrook-White (:mod:`.hydraulics`), majorée
   du facteur de pertes singulières ``singular_factor`` (défaut 1.5). Circuit fermé :
   pas de hauteur statique, la friction seule.
4. **Pompage** — puissance électrique ``P = Qv · Δp / η_pompe`` ; OPEX =
   ``P · heures_an · prix_kWh``.
5. **Tuyauterie** — CAPEX = ``prix_m(référence) · (DN/DN_ref)^exposant · longueur``,
   annualisé par ``annualization_factor`` (K_f, cf. :mod:`.economics`).
6. **Déperditions** — ligne isolée de conductance linéique ``u_loss_w_per_mK`` :
   ``Q_perte = u_loss · longueur · (T_moy_ligne − T_ambiante)``. Une ligne chaude
   au-dessus de l'ambiante fait consommer de la chaleur en plus (utilité chaude) ; une
   ligne froide en dessous de l'ambiante fait consommer du froid en plus (utilité
   froide). Le coût est donc ``Q_perte · coût_utilité`` (USD/an : les coûts d'utilité
   du projet sont déjà exprimés en USD/(kW·an)).

Chaque terme est **additif et séparable** : le rapport expose le détail par branche
(:class:`BranchLayoutCost`), ce qui permet d'attribuer la pénalité au bon match. Aucune
de ces fonctions n'appelle de solveur : elles sont pures, déterministes et testables
isolément (elles servent aussi d'oracle de vérification du GA).

Limites assumées (à citer dans l'article) :

- routage L1 idéal (pas d'obstacle, pas de rack partagé, pas de foisonnement) ;
- un diamètre par branche, sans économie d'échelle sur un tronçon commun ;
- pas d'échangeur thermique intermédiaire : le ΔT de ligne est supposé constant ;
- les utilités sans coordonnées sont supposées distribuées par collecteur de zone
  (longueur de raccordement = ``utility_header_bonus_m``, défaut 0).
"""

from __future__ import annotations

import dataclasses

import math
from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field, replace
from typing import Any

from .hydraulics import (
    ROUGHNESS_STEEL,
    dn_for_velocity,
    pumping_power_w,
    total_pressure_drop_pa,
)
from .network import Exchanger

Coord = tuple[float, float, float]

#: Tolérance sur les écarts de température avant de considérer une branche comme
#: isotherme des deux côtés (double changement de phase) : le débit n'est alors pas
#: déductible de la charge.
_DT_FLOOR = 1e-6

#: Vitesses usuelles de dimensionnement [m/s], à passer par courant dans
#: ``PipingCostParams.stream_properties[nom]["v"]``. Table COMMUNE à la librairie
#: (hydraulique, aéraulique, HEN), sourcée dans `ThermodynamicCycles.line_velocity` :
#: eau 1 m/s (Towler & Sinnott 2022 § 20.10 p. 987, liquides pompés 1-3 m/s), air
#: 20 m/s (même page, gaz 15-30 m/s), vapeur 25 m/s (Crane TP-410 p. A-10, 20,3-30,5 m/s).
#: Valeurs d'avant-projet : à remplacer par la règle de l'exploitant.
from ThermodynamicCycles.line_velocity import STANDARD_VELOCITY_M_S  # noqa: E402


class InvalidLayoutError(ValueError):
    """Configuration d'implantation invalide (coordonnées manquantes ou incohérentes)."""


def manhattan_distance(p_i: Coord, p_j: Coord) -> float:
    """Distance L1 = ``|dx| + |dy| + |dz|`` entre deux positions [m]."""
    return sum(abs(a - b) for a, b in zip(p_i, p_j, strict=True))


def _check_coord(name: str, coord: Any) -> Coord:
    try:
        xyz = tuple(float(v) for v in coord)
    except TypeError as e:
        raise InvalidLayoutError(
            f"Position de {name!r} illisible : {coord!r} (attendu un triplet (x, y, z) en m)"
        ) from e
    if len(xyz) != 3:
        raise InvalidLayoutError(
            f"Position de {name!r} : 3 coordonnées attendues (x, y, z), reçu {len(xyz)}"
        )
    if not all(math.isfinite(v) for v in xyz):
        raise InvalidLayoutError(f"Position de {name!r} non finie : {coord!r}")
    return (xyz[0], xyz[1], xyz[2])


@dataclass(frozen=True)
class PipingCostParams:
    """Paramètres économiques et hydrauliques d'une ligne de liaison.

    Les valeurs par défaut sont des ordres de grandeur « acier inoxydable calorifugé,
    site agroalimentaire européen » : elles doivent être remplacées par les données du
    site pour un chiffrage contractuel (ce ne sont PAS des constantes universelles).
    """

    pipe_cost_per_m: float = 200.0
    """CAPEX tuyauterie au mètre pour le DN de référence [USD/m]."""

    reference_dn_mm: float = 100.0
    """DN intérieur auquel se rapporte ``pipe_cost_per_m`` [mm]."""

    pipe_dn_exponent: float = 0.6
    """Exposant d'échelle du prix au DN : ``coût ∝ (DN/DN_ref)**exposant``.

    0.6 = paramètre calé (pas une loi physique). Corrélation de Stijepovic & Linke (2011,
    Energy 36:4019-4031, Éq. A1-A6), reprise par Rathjens & Fieg (2019) : exposant effectif
    ≈ 0,55-0,58 entre DN25 et DN100 et ≈ 0,79-0,89 entre DN100 et DN300 selon le schedule
    (40 ou 80). Tester la sensibilité sur [0,55 ; 0,9].
    """

    min_dn_mm: float = 25.0
    """DN plancher [mm] (piquage minimal, quel que soit le débit)."""

    annualization_factor: float = 0.298
    """K_f (cf. `hen_minlp.physics.hen.economics.capital_recovery_factor`, non porté)."""

    pipe_lifetime_years: int | None = None
    """Durée de vie de la TUYAUTERIE [ans] (comité de lecture du 13/12/2026, R2 : une
    conduite dure 20 à 30 ans, pas les 5 ans des échangeurs de Yang). Avec
    ``pipe_interest_rate``, le CAPEX des lignes est annualisé par le facteur d'annuité
    i(1+i)ⁿ/((1+i)ⁿ − 1) de Towler & Sinnott 2022 éq. (9.26), via
    ``Facture.ProjectEconomics.annual_capital_charge_ratio`` (même fonction, pas recodée).
    ``None`` (défaut) : ``annualization_factor``, inchangé au bit près. Le CAPEX des pompes
    garde ``annualization_factor``."""

    pipe_interest_rate: float | None = None
    """Taux d'actualisation de la tuyauterie [-] (0,15 = 15 %), avec ``pipe_lifetime_years``."""

    @property
    def pipe_annualization_factor(self) -> float:
        """Facteur d'annualisation du CAPEX des lignes [1/an]."""
        if self.pipe_lifetime_years is None:
            return self.annualization_factor
        from Facture.ProjectEconomics import annual_capital_charge_ratio
        from ThermodynamicCycles.References import cite

        cite("towler_sinnott_2022", chapter=9, page="eq. 9.26")
        return annual_capital_charge_ratio(self.pipe_interest_rate, self.pipe_lifetime_years)

    velocity: float = 1.0
    """Vitesse de dimensionnement [m/s] — sert à choisir le DN."""

    roughness_m: float = ROUGHNESS_STEEL
    """Rugosité absolue k_s de la tuyauterie [m] (Colebrook-White). Défaut : acier
    commercial 2e-5 m (inchangé). Ordres de grandeur pour une sensibilité : 4,5e-5 m (acier
    neuf, Moody), 1,5e-4 m, 1e-3 m (acier corrodé)."""

    singular_factor: float = 1.5
    """Majoration forfaitaire des pertes singulières (coudes, vannes) sur le linéaire.

    Un tracé Manhattan multiplie les coudes : 1.5 est un plancher raisonnable, à porter
    vers 2.0 si le tracé comporte de nombreux changements de direction.
    """

    round_trip: float = 2.0
    """Multiplicateur de la distance L1 : 2 = aller + retour."""

    pump_efficiency: float = 0.70
    """Rendement global du groupe motopompe (hydraulique × moteur)."""

    elec_price_per_kWh: float = 0.10
    """Prix de l'électricité [USD/kWh]."""

    operating_hours: float = 8000.0
    """Heures de fonctionnement annuelles [h/an]."""

    utility_header_bonus_m: float = 0.0
    """Longueur de raccordement ajoutée quand une utilité n'a pas de coordonnées [m]."""

    cost_model: str = "dn"
    """Loi de coût des lignes.

    * ``"dn"`` (défaut, modèle de l'article) : DN dimensionné, CAPEX en ``(DN/DN_ref)**α``,
      pompage, déperditions.
    * ``"souza2016"`` : Souza, Khanam & Mohanty (2016, Energy 101:484, Eq. 8-10) —
      chaque courant PROCÉDÉ de la branche parcourt la distance ALLER ``d`` (Manhattan ou
      ``routing``) à son coût linéique propre (``stream_line_data["cost_per_m"]``, NPS
      choisi par la source) ; le côté utilité n'est pas compté (collecteur). Pompage :
      ``ṁ · FF · d / (ρ · η)`` avec le facteur d'écoulement ``FF`` [Pa/m] du courant
      (débit TOTAL du courant, comme la source). Pas de déperditions.
    * ``"rathjens2019"`` : coût par appariement de Rathjens & Fieg (2019, Energies 12:784,
      Eq. 22-23), ``L · (a·W² + b·W + c)`` avec ``W = min`` des débits thermiques de la
      branche [kW/K] (pour un échangeur d'utilité : ``W`` de l'utilité), coefficients
      ``match_cost_coeffs``. Le coût de pompe y est inclus : pompage et déperditions ne
      sont PAS ajoutés (déperditions refusées si activées).
    """

    transported_side: str = "max"
    """Courant qui circule dans la ligne d'un échangeur procédé-procédé (``cost_model="dn"``),
    demande du comité de lecture du 13/12/2026 (R2) :

    * ``"max"`` (défaut, inchangé au bit près) : la ligne est dimensionnée par le côté qui
      demande le plus grand diamètre, et les déperditions suivent ``HeatLossParams.loss_side`` ;
      c'est un MAJORANT ;
    * ``"hot"`` / ``"cold"`` : seule la ligne de ce courant est posée — débit, propriétés,
      vitesse, température et déperditions de ce côté (``loss_side`` est alors ce côté) ;
    * ``"cheapest"`` : les deux sont chiffrés, le moins cher (``total_annual``) est retenu
      (``BranchLayoutCost.transported_side`` dit lequel).

    Les chauffeurs et refroidisseurs suivent ``utility_line_side``."""

    utility_line_side: str = "max"
    """Courant qui circule dans la ligne d'un chauffeur ou d'un refroidisseur (``cost_model="dn"``) :

    * ``"max"`` (défaut, inchangé au bit près) : plus grand débit des deux côtés. Une utilité
      codée avec 1 K de variation impose alors un débit fictif d'eau liquide ``Q / 1 K`` ;
    * ``"process"`` : l'appareil est au collecteur d'utilité et la ligne porte le courant
      procédé (débit, température, déperditions et pompage de ce côté)."""

    match_cost_coeffs: tuple[float, float, float] = (-0.174, 17.773, 27.426)
    """(a, b, c) de ``cost_model="rathjens2019"`` [USD/m] (Eq. 22, acier inox 304 soudé)."""

    stream_line_data: Mapping[str, Mapping[str, float]] = field(default_factory=dict)
    """``cost_model="souza2016"`` : données de ligne PAR COURANT procédé
    ``{nom: {"cost_per_m": $/m, "ff_pa_per_m": Pa/m, "rho": kg/m³, "cp": J/(kg.K),
    "mcp": kW/K}}`` (Souza et al. 2016, Tables 2, 5 et 8)."""

    stream_properties: Mapping[str, Mapping[str, float]] = field(default_factory=dict)
    """Propriétés PAR COURANT (limite n°4 de l'article, ajout du 12/12/2026), modèle de
    l'article : ``{nom: {"rho": kg/m³, "cp": J/(kg.K), "mu": Pa.s}}``. Le débit
    volumique de chaque côté procédé est ``mcp / (ρ.cp)`` ; la ligne est dimensionnée sur
    le plus grand, et sa perte de charge prise avec ρ et μ de ce côté. Un courant absent
    garde l'eau du modèle (``density_cp_kJ_per_m3K``, ρ et μ de `hydraulics`). Vide :
    inchangé.

    Clé optionnelle ``"v"`` [m/s] : vitesse de dimensionnement PROPRE au courant (eau,
    air, vapeur...) ; valeurs usuelles dans `STANDARD_VELOCITY_M_S`. Un côté sans ``"v"``
    garde ``velocity``. La ligne prend alors le côté qui demande le plus grand diamètre
    √(4·V̇/(π·v)). Un courant peut ne donner que ``{"v": ...}`` (propriétés de l'eau)."""

    max_dp_pa: float | None = None
    """Perte de charge ADMISSIBLE par branche [Pa] (limite n°4) : si la ligne
    dimensionnée à ``velocity`` la dépasse, son diamètre est AGRANDI jusqu'à la
    respecter (continu dans le modèle de l'article, DN nominal suivant en
    ``physics="esm"``). ``None`` : pas de contrainte (inchangé)."""

    pump_capex_coeffs: tuple[float, float, float] | None = None
    """Investissement de la pompe d'une branche (limite n°4) : ``a + b . P^n`` [USD],
    ``P`` puissance électrique [kW], annualisé par ``annualization_factor``. Coefficients
    fournis par l'utilisateur (devis, corrélation de coût citée) : aucun défaut, faute de
    source vérifiée ici. ``None`` : pompe non chiffrée (inchangé)."""

    dn_cost_table: Mapping[float, float] | None = None
    """Catalogue de prix TABULÉ (limite n°6 de l'article, ajout du 12/12/2026) :
    ``{diamètre intérieur [mm]: prix posé [USD/m]}``, fourni par l'utilisateur (devis,
    bordereau du site) — aucune valeur par défaut, faute de source citable. Le diamètre
    retenu est le plus petit du catalogue qui atteint le diamètre requis ; il remplace la
    loi ``pipe_cost_per_m · (d/DN_ref)^α`` et sert aussi à la perte de charge (modèle
    de l'article). Au-delà du plus grand diamètre : erreur explicite. ``None`` : inchangé."""

    isothermal_utility_w: str = "refuse"
    """``cost_model="rathjens2019"``, utilité ISOTHERME (vapeur qui condense) : son débit
    thermique est infini et l'Eq. 23 ne s'applique pas — la source n'en dit rien.
    ``"refuse"`` (défaut) lève une erreur ; ``"process_side"`` prend le débit thermique du
    côté procédé de l'échangeur (hypothèse DÉCLARÉE, pas de la source)."""

    def __post_init__(self) -> None:
        for name in (
            "pipe_cost_per_m",
            "reference_dn_mm",
            "min_dn_mm",
            "velocity",
            "roughness_m",
            "round_trip",
            "pump_efficiency",
        ):
            value = getattr(self, name)
            if not math.isfinite(value) or value <= 0:
                raise InvalidLayoutError(f"PipingCostParams.{name} doit être > 0 (reçu {value!r})")
        if self.pipe_dn_exponent < 0:
            raise InvalidLayoutError("PipingCostParams.pipe_dn_exponent doit être >= 0")
        if self.annualization_factor <= 0:
            raise InvalidLayoutError("PipingCostParams.annualization_factor doit être > 0")
        if (self.pipe_lifetime_years is None) != (self.pipe_interest_rate is None):
            raise InvalidLayoutError(
                "PipingCostParams : pipe_lifetime_years et pipe_interest_rate vont ensemble")
        if self.pipe_lifetime_years is not None:
            if int(self.pipe_lifetime_years) != self.pipe_lifetime_years or self.pipe_lifetime_years < 1:
                raise InvalidLayoutError("PipingCostParams.pipe_lifetime_years : entier >= 1")
            if not (math.isfinite(self.pipe_interest_rate) and 0.0 <= self.pipe_interest_rate < 1.0):
                raise InvalidLayoutError("PipingCostParams.pipe_interest_rate : 0 <= i < 1")
        if self.cost_model not in ("dn", "rathjens2019", "souza2016"):
            raise InvalidLayoutError(
                "PipingCostParams.cost_model : 'dn', 'rathjens2019' ou 'souza2016' "
                f"(reçu {self.cost_model!r})"
            )
        if self.transported_side not in ("max", "hot", "cold", "cheapest"):
            raise InvalidLayoutError(
                "PipingCostParams.transported_side : 'max', 'hot', 'cold' ou 'cheapest' "
                f"(reçu {self.transported_side!r})"
            )
        if self.utility_line_side not in ("max", "process"):
            raise InvalidLayoutError(
                f"PipingCostParams.utility_line_side : 'max' ou 'process' (reçu {self.utility_line_side!r})"
            )
        if self.max_dp_pa is not None and not (math.isfinite(self.max_dp_pa) and self.max_dp_pa > 0):
            raise InvalidLayoutError("PipingCostParams.max_dp_pa doit être > 0")
        if self.pump_capex_coeffs is not None and (
            len(self.pump_capex_coeffs) != 3 or any(not math.isfinite(v) or v < 0 for v in self.pump_capex_coeffs)
        ):
            raise InvalidLayoutError("PipingCostParams.pump_capex_coeffs : (a, b, n) >= 0")
        for name, props in self.stream_properties.items():
            keys = set(props) - {"v"}
            if keys not in ({"rho", "cp", "mu"}, set()) or any(not v > 0 for v in props.values()):
                raise InvalidLayoutError(
                    f"PipingCostParams.stream_properties[{name!r}] : {{'rho', 'cp', 'mu'}} > 0"
                    " et/ou {'v'} > 0"
                )
        if self.dn_cost_table is not None:
            if not self.dn_cost_table or any(
                not (math.isfinite(float(d)) and d > 0 and math.isfinite(float(c)) and c > 0)
                for d, c in self.dn_cost_table.items()
            ):
                raise InvalidLayoutError(
                    "PipingCostParams.dn_cost_table : {diamètre intérieur mm > 0: prix USD/m > 0}"
                )
        if self.isothermal_utility_w not in ("refuse", "process_side"):
            raise InvalidLayoutError(
                "PipingCostParams.isothermal_utility_w : 'refuse' ou 'process_side'"
            )
        if self.utility_header_bonus_m < 0:
            raise InvalidLayoutError("PipingCostParams.utility_header_bonus_m doit être >= 0")


@dataclass(frozen=True)
class HeatLossParams:
    """Déperditions thermiques des lignes (calorifuge) et valorisation des pertes."""

    u_loss_w_per_mK: float = 1.5
    """Conductance thermique linéique de la ligne isolée [W/(m·K)].

    Ordre de grandeur : DN100 calorifugé 40 mm de laine minérale ~1.0 a 1.5 W/(m·K)
    (fluide chaud) ; 1.5 a 2.5 non isolé.
    """

    ambient_C: float = 20.0
    """Température ambiante du local [°C]."""

    hot_utility_cost: float = 0.0
    """Coût de la chaleur de compensation [USD/(kW·an)] (0 = déperditions non valorisées)."""

    cold_utility_cost: float = 0.0
    """Coût du froid de compensation [USD/(kW·an)] (0 = gains non valorisés)."""

    enabled: bool = True
    """Coupe le terme déperditions sans toucher au reste du modèle."""

    insulation: str = "laine minérale"
    """Isolant (``physics="esm"`` seulement) : clé de
    ``HeatTransfer.PipeInsulationAnalysis.Object.INSULATION_MATERIALS``."""

    insulation_thickness_m: float = 0.04
    """Épaisseur d'isolant [m] (``physics="esm"`` seulement)."""

    emissivity: float | None = None
    """Émissivité de la surface extérieure (``physics="esm"`` seulement). ``None`` (défaut,
    inchangé au bit près) : valeur de la classe, 0,01, soit un rayonnement presque nul ;
    0,9 pour un revêtement non métallique ou peint."""

    pipe_material: str = "Acier"
    """Matériau du tube (``physics="esm"`` seulement)."""

    loss_side: str = "both"
    """Fluide(s) dont la ligne est comptée (limite n°5 de l'article, ajout du 12/12/2026).
    ``"both"`` (défaut, inchangé) : le côté chaud perd s'il est au-dessus de l'ambiante,
    le côté froid gagne s'il est en dessous ; ``"hot"`` : seul le courant chaud est
    transporté jusqu'à l'échangeur (le froid est sur place), sa ligne perd ou gagne selon
    sa température ; ``"cold"`` : l'inverse — une ligne froide à 80 °C perd alors aussi. Choix d'implantation de l'ingénieur,
    pas une donnée physique : aucun défaut n'est « juste »."""

    leg_temperatures: str | None = None
    """Température des deux tronçons de la ligne (ajout du 12/12/2026, remarque de Zoheir :
    « les retours aussi présentent des déperditions »). La longueur ``round_trip × L1``
    compte DÉJÀ l'aller et le retour ; seule leur température change :
    ``None`` (défaut) : ``"legs"`` en ``physics="esm"`` (décision de Zoheir du
    12/12/2026), ``"mean"`` en ``physics="article"`` (chiffres de l'article inchangés) ;
    ``"mean"`` : toute la ligne à la moyenne entrée/sortie de
    l'échangeur, et seul le cas « chaud au-dessus / froid en dessous de l'ambiante » est
    compté en mode ``"both"`` ; ``"legs"`` : l'aller (moitié de la longueur) à la
    température d'ENTRÉE dans l'échangeur, le retour à celle de SORTIE, chaque tronçon
    signé (perte compensée par l'utilité chaude, gain par l'utilité froide). En modèle
    ``"article"`` (U linéaire) les deux options coïncident tant qu'aucun tronçon ne
    franchit l'ambiante ; en ``physics="esm"`` (pertes non linéaires en T) elles diffèrent."""

    def __post_init__(self) -> None:
        if self.leg_temperatures not in (None, "mean", "legs"):
            raise InvalidLayoutError(
                f"HeatLossParams.leg_temperatures inconnu : {self.leg_temperatures!r} ('mean' ou 'legs')"
            )
        if self.loss_side not in ("both", "hot", "cold"):
            raise InvalidLayoutError(
                f"HeatLossParams.loss_side inconnu : {self.loss_side!r} ('both', 'hot' ou 'cold')"
            )
        if self.u_loss_w_per_mK < 0:
            raise InvalidLayoutError("HeatLossParams.u_loss_w_per_mK doit être >= 0")
        if self.hot_utility_cost < 0 or self.cold_utility_cost < 0:
            raise InvalidLayoutError("HeatLossParams : les coûts d'utilité doivent être >= 0")


def heat_loss_params_from_utilities(
    hot_utility_cost: float, cold_utility_cost: float, **kwargs: Any
) -> HeatLossParams:
    """Paramètres de déperditions reprenant les coûts d'utilité marginaux du cas.

    Les coûts d'utilité du projet sont déjà en USD/(kW·an) : une déperdition de 1 kW sur
    une ligne chaude coûte ``hot_utility_cost`` USD/an de chauffage de compensation.
    Passer les coûts des utilités **les moins chères** du cas : une déperdition se
    compense par l'utilité marginale, pas par la plus chère.
    """
    return HeatLossParams(
        hot_utility_cost=float(hot_utility_cost),
        cold_utility_cost=float(cold_utility_cost),
        **kwargs,
    )


@dataclass(frozen=True)
class PlantLayout:
    """Implantation physique du site : positions des courants + paramètres de coût.

    ``positions`` associe un nom de courant (ou d'utilité) à un triplet ``(x, y, z)`` en
    mètres, dans un repère de site arbitraire mais **commun** à tous les courants.
    """

    positions: Mapping[str, Coord]
    piping: PipingCostParams = field(default_factory=PipingCostParams)
    heat_loss: HeatLossParams = field(default_factory=HeatLossParams)
    density_cp_kJ_per_m3K: float = 4167.0
    """Capacité thermique volumique [kJ/(m³·K)] pour convertir mcp → débit volumique.

    Défaut = eau à 25 °C (997 kg/m³ × 4.18 kJ/(kg·K)). Pour un autre fluide, fournir
    ``rho[kg/m³] * cp[kJ/(kg·K)]``.
    """

    physics: str = "article"
    """Modèles physiques des lignes.

    * ``"article"`` (défaut, inchangé) : eau à 25 °C à propriétés constantes, Colebrook
      itéré (:mod:`.hydraulics`), DN continu, déperdition ``u_loss_w_per_mK`` constante.
      C'est le modèle des résultats de l'article (balayage rejoué au bit près).
    * ``"esm"`` : délégation aux classes de la librairie — DN NOMINAL (table de
      ``HeatTransfer.PipeInsulationAnalysis``, plus petit DN dont le diamètre intérieur
      atteint le DN de dimensionnement), perte de charge par
      ``ThermodynamicCycles.Hydraulic.StraightPipe.line_pressure_drop`` (eau CoolProp à la
      température moyenne du côté qui dimensionne la ligne, pression ``line_pressure_pa``),
      déperdition par ``HeatTransfer.PipeInsulationAnalysis`` (Cengel & Ghajar 2015 :
      paroi, isolant, convection naturelle et rayonnement) au DN nominal et à la
      température moyenne de chaque côté. ``u_loss_w_per_mK`` n'y sert pas.
    """

    line_pressure_pa: float = 20e5
    """Pression des lignes d'eau [Pa] (``physics="esm"``) : doit garder l'eau liquide."""

    routing: Any = None
    """Tracé des lignes (:mod:`.routing`) : ``None`` (défaut) = Manhattan 3D ;
    `RackGraph` (chemins existants imposés par l'usine, plus court chemin),
    `DistanceMatrix` (distances relevées sur plan) ou `DetourFactor` (détour par paire)."""

    series_header: str | None = None
    """Nourrice partagée par courant, tracé EN SÉRIE (limite n°2 de l'article, ajout du
    12/12/2026). ``None`` (défaut, inchangé) : une ligne aller-retour par échangeur
    procédé. ``"hot"`` (resp. ``"cold"``) : chaque courant chaud (resp. froid) a UNE
    ligne qui part de sa position, passe par les échangeurs de ses partenaires dans
    l'ordre des étages (échangeur posé chez le partenaire) et revient — tour fermé, plus
    court que la somme des allers-retours (inégalité triangulaire). Elle est dimensionnée
    sur le débit TOTAL du courant (plus grande somme des branches d'un même étage) et
    ses déperditions sont celles de ce fluide. Hypothèse de tracé DÉCLARÉE, inspirée du
    tracé en série de Bravim & Zemp (2024) dont les équations ne sont pas reprises ici.
    Utilités : inchangées (une ligne par échangeur). Modèle ``cost_model="dn"`` seul."""

    stream_endpoints: Mapping[str, tuple[Coord, Coord]] = field(default_factory=dict)
    """Trajet EXISTANT d'un courant procédé : ``{nom: (entrée, sortie)}``, de l'équipement
    source à l'équipement puits (comité de lecture du 13/12/2026, R2 ; plan de Zoheir,
    point 2). Pour un échangeur procédé-procédé, la ligne du courant qui va à l'échangeur
    (posé au piquage ``positions`` de son partenaire, comme dans le modèle aller-retour)
    n'est plus l'aller-retour ``round_trip × L1`` mais le DÉTOUR
    d(entrée, X) + d(X, sortie) − d(entrée, sortie), d par le même tracé (Manhattan ou
    ``routing``). Un côté sans entrée/sortie garde l'aller-retour ; ``transported_side``
    choisit le côté (``"max"`` : le plus long des deux). Vide (défaut) : inchangé.
    Chauffeurs et refroidisseurs : inchangés (collecteur d'utilité)."""

    def __post_init__(self) -> None:
        if self.series_header not in (None, "hot", "cold"):
            raise InvalidLayoutError(
                f"PlantLayout.series_header : None, 'hot' ou 'cold' (reçu {self.series_header!r})"
            )
        if self.series_header is not None and self.piping.cost_model != "dn":
            raise InvalidLayoutError("PlantLayout.series_header exige cost_model='dn'")
        if self.physics not in ("article", "esm"):
            raise InvalidLayoutError(
                f"PlantLayout.physics : 'article' ou 'esm' (reçu {self.physics!r})"
            )
        cleaned = {name: _check_coord(name, coord) for name, coord in self.positions.items()}
        object.__setattr__(self, "positions", cleaned)
        ends = {}
        for name, pair in self.stream_endpoints.items():
            if len(pair) != 2:
                raise InvalidLayoutError(
                    f"PlantLayout.stream_endpoints[{name!r}] : (entrée, sortie) attendu")
            ends[name] = (_check_coord(f"{name} (entrée)", pair[0]),
                          _check_coord(f"{name} (sortie)", pair[1]))
        object.__setattr__(self, "stream_endpoints", ends)
        if ends and self.series_header is not None:
            raise InvalidLayoutError(
                "PlantLayout : stream_endpoints et series_header ne se combinent pas (non codé)")
        if self.density_cp_kJ_per_m3K <= 0:
            raise InvalidLayoutError("PlantLayout.density_cp_kJ_per_m3K doit être > 0")

    # -- géométrie ---------------------------------------------------------
    def position(self, name: str) -> Coord:
        """Position d'un courant, ou :class:`InvalidLayoutError` s'il est absent."""
        try:
            return self.positions[name]
        except KeyError as e:
            raise InvalidLayoutError(
                f"Aucune position pour {name!r} : renseigner PlantLayout.positions"
                " (tous les courants procédé doivent être localisés)"
            ) from e

    def has_position(self, name: str) -> bool:
        return name in self.positions

    def l1(self, name_i: str, name_j: str) -> float:
        """Distance de Manhattan [m] entre deux courants localisés."""
        return self.route_length(name_i, name_j)

    def route_length(self, name_i: str, name_j: str) -> float:
        """Longueur ALLER [m] entre deux courants localisés : Manhattan, ou le tracé
        imposé par ``routing``."""
        p_i, p_j = self.position(name_i), self.position(name_j)
        if self.routing is None:
            return manhattan_distance(p_i, p_j)
        return float(self.routing.distance(name_i, p_i, name_j, p_j))

    def point_route_length(self, name_a: str, p_a: Coord, name_b: str, p_b: Coord) -> float:
        """Longueur [m] entre deux POINTS (même tracé que :meth:`route_length`)."""
        if self.routing is None:
            return manhattan_distance(p_a, p_b)
        return float(self.routing.distance(name_a, p_a, name_b, p_b))

    def detour_length(self, stream: str, via: str) -> float:
        """Détour [m] du trajet existant de ``stream`` (``stream_endpoints``) pour passer
        par le piquage de ``via`` : d(A, X) + d(X, B) − d(A, B), ≥ 0."""
        a, b = self.stream_endpoints[stream]
        x = self.position(via)
        ea, eb = f"{stream} (entrée)", f"{stream} (sortie)"
        d = (self.point_route_length(ea, a, via, x) + self.point_route_length(via, x, eb, b)
             - self.point_route_length(ea, a, eb, b))
        return max(d, 0.0)

    def distance_matrix(
        self, names_a: Iterable[str], names_b: Iterable[str]
    ) -> dict[tuple[str, str], float]:
        """Matrice ``{(a, b): L1}`` — utile pour inspecter l'implantation d'un cas."""
        return {(a, b): self.l1(a, b) for a in names_a for b in names_b}

    def with_piping(self, **kwargs: Any) -> PlantLayout:
        """Copie avec des paramètres de tuyauterie modifiés (analyse de sensibilité)."""
        return replace(self, piping=replace(self.piping, **kwargs))

    def with_heat_loss(self, **kwargs: Any) -> PlantLayout:
        """Copie avec des paramètres de déperditions modifiés."""
        return replace(self, heat_loss=replace(self.heat_loss, **kwargs))


@dataclass(frozen=True)
class BranchLayoutCost:
    """Détail du coût layout d'UNE branche (un échangeur du réseau résolu)."""

    kind: str
    hot: str
    cold: str
    stage: object
    q_kW: float
    mcp_kW_per_K: float
    flow_m3_per_s: float
    l1_m: float
    length_m: float
    dn_mm: float
    dp_pa: float
    pump_kW: float
    pipe_capex_annual: float
    pump_opex_annual: float
    heat_loss_hot_kW: float
    heat_loss_cold_kW: float
    heat_loss_annual: float
    pump_capex_annual: float = 0.0
    """Investissement annualisé de la pompe (``pump_capex_coeffs``), 0 sinon."""
    transported_side: str = "max"
    """Côté effectivement posé (``PipingCostParams.transported_side`` ; ``"hot"`` ou
    ``"cold"`` après le choix ``"cheapest"``)."""

    @property
    def total_annual(self) -> float:
        return (self.pipe_capex_annual + self.pump_opex_annual + self.heat_loss_annual
                + self.pump_capex_annual)

    def as_dict(self) -> dict[str, Any]:
        """Ligne de rapport (JSON-sérialisable, arrondis d'affichage)."""
        return {
            "kind": self.kind,
            "hot": self.hot,
            "cold": self.cold,
            "stage": self.stage,
            "q_kW": round(self.q_kW, 3),
            "mcp_kW_per_K": round(self.mcp_kW_per_K, 4),
            "flow_m3_per_h": round(self.flow_m3_per_s * 3600.0, 3),
            "L1_m": round(self.l1_m, 2),
            "length_m": round(self.length_m, 2),
            "DN_mm": round(self.dn_mm, 1),
            "dp_kPa": round(self.dp_pa / 1000.0, 2),
            "pump_kW": round(self.pump_kW, 3),
            "pipe_capex_annual": round(self.pipe_capex_annual, 2),
            "pump_opex_annual": round(self.pump_opex_annual, 2),
            "heat_loss_hot_kW": round(self.heat_loss_hot_kW, 3),
            "heat_loss_cold_kW": round(self.heat_loss_cold_kW, 3),
            "heat_loss_annual": round(self.heat_loss_annual, 2),
            "total_annual": round(self.total_annual, 2),
        }


@dataclass(frozen=True)
class LayoutCostReport:
    """Résultat agrégé du chiffrage layout d'un réseau résolu."""

    branches: tuple[BranchLayoutCost, ...] = ()
    min_duty_kW: float = 0.5
    stream_pipe_dp_pa: dict = field(default_factory=dict)
    """``cost_model="souza2016"`` : perte de charge de ligne cumulée par courant procédé,
    ``FF × Σ L1`` [Pa] (Souza et al. 2016, Eq. 10 et Table 14). Vide sinon."""
    dp_violations: dict = field(default_factory=dict)
    """Courants dont la perte de charge de ligne dépasse ``stream_line_data[nom]
    ["max_dp_pipe_pa"]`` : ``{nom: (ΔP, ΔP admissible)}``. Un réseau qui en a est
    INFAISABLE au sens de la source ; les solveurs le refusent."""

    @property
    def pipe_capex_annual(self) -> float:
        return sum(b.pipe_capex_annual for b in self.branches)

    @property
    def pump_opex_annual(self) -> float:
        return sum(b.pump_opex_annual for b in self.branches)

    @property
    def heat_loss_annual(self) -> float:
        return sum(b.heat_loss_annual for b in self.branches)

    @property
    def heat_loss_hot_kW(self) -> float:
        return sum(b.heat_loss_hot_kW for b in self.branches)

    @property
    def heat_loss_cold_kW(self) -> float:
        return sum(b.heat_loss_cold_kW for b in self.branches)

    @property
    def pump_total_kW(self) -> float:
        return sum(b.pump_kW for b in self.branches)

    @property
    def pipe_length_m(self) -> float:
        return sum(b.length_m for b in self.branches)

    @property
    def pump_capex_annual(self) -> float:
        return sum(b.pump_capex_annual for b in self.branches)

    @property
    def total_annual(self) -> float:
        """Ce qu'il faut AJOUTER au TAC thermodynamique [USD/an]."""
        return (self.pipe_capex_annual + self.pump_opex_annual + self.heat_loss_annual
                + self.pump_capex_annual)

    def summary(self) -> dict[str, Any]:
        """Agrégats JSON-sérialisables (ordre stable, arrondis d'affichage). La clé
        ``pump_capex_annual`` n'apparaît que si la pompe est chiffrée."""
        extra = ({"pump_capex_annual": round(self.pump_capex_annual, 2)}
                 if self.pump_capex_annual else {})
        return {**extra,
            "pipe_capex_annual": round(self.pipe_capex_annual, 2),
            "pump_opex_annual": round(self.pump_opex_annual, 2),
            "heat_loss_annual": round(self.heat_loss_annual, 2),
            "total_annual": round(self.total_annual, 2),
            "n_branches": len(self.branches),
            "pipe_length_m": round(self.pipe_length_m, 1),
            "pump_kW": round(self.pump_total_kW, 3),
            "heat_loss_hot_kW": round(self.heat_loss_hot_kW, 3),
            "heat_loss_cold_kW": round(self.heat_loss_cold_kW, 3),
            **({"stream_pipe_dp_pa": {k: round(v, 1) for k, v in self.stream_pipe_dp_pa.items()}}
               if self.stream_pipe_dp_pa else {}),
            **({"dp_violations": {k: [round(a, 1), b] for k, (a, b) in self.dp_violations.items()}}
               if self.dp_violations else {}),
        }

    def to_dataframe(self) -> Any:
        """Tableau par branche (DataFrame pandas) — extra ``[df]`` requis."""
        import pandas as pd

        df = pd.DataFrame([b.as_dict() for b in self.branches])
        if not df.empty:
            df = df.sort_values("total_annual", ascending=False).reset_index(drop=True)
        return df


def _branch_mcp(ex: Exchanger, side: str = "max") -> float:
    """Débit thermique de la branche [kW/K] déduit de la charge et des températures.

    On prend le **maximum** des deux côtés (chaud, froid) : ils doivent coïncider à la
    tolérance de convergence du solveur près, et le maximum dimensionne le tuyau le plus
    contraignant (même convention que :func:`.piping.piping_pumping_annual_cost`).

    Une branche doublement isotherme (changement de phase des deux côtés) rend 0 : le
    débit n'est pas déductible, la ligne est alors chiffrée au DN plancher sans pompage.
    """
    candidates: list[float] = []
    dt_hot = abs(ex.hs_t_in - ex.hs_t_out)
    dt_cold = abs(ex.cs_t_out - ex.cs_t_in)
    if dt_hot > _DT_FLOOR and side in ("max", "hot"):
        candidates.append(ex.q_kW / dt_hot)
    if dt_cold > _DT_FLOOR and side in ("max", "cold"):
        candidates.append(ex.q_kW / dt_cold)
    return max(candidates) if candidates else 0.0


def _pair_distance(layout: PlantLayout, ex: Exchanger, side: str = "max") -> tuple[float, float]:
    """(distance L1, longueur de ligne) d'une branche.

    Les DEUX extrémités d'un match procédé-procédé doivent être localisées : une
    coordonnée manquante y est une erreur de saisie, pas un cas dégradé. Pour un
    chauffeur/refroidisseur, l'extrémité non localisée est une **utilité** : elle est
    supposée distribuée par un collecteur de zone, à la distance forfaitaire
    ``utility_header_bonus_m`` du piquage procédé.
    """
    p_hot = layout.positions.get(ex.hot)
    p_cold = layout.positions.get(ex.cold)
    bonus = layout.piping.utility_header_bonus_m

    if ex.kind == "process":
        if p_hot is None or p_cold is None:
            missing = [n for n, p in ((ex.hot, p_hot), (ex.cold, p_cold)) if p is None]
            raise InvalidLayoutError(
                f"Aucune position pour {', '.join(missing)} : impossible de chiffrer la "
                f"canalisation du match procédé {ex.hot!r}-{ex.cold!r}"
            )
        # mypy ne peut pas réduire le type de (p_hot, p_cold) après le test : on repasse
        # par `position()` qui lève InvalidLayoutError si la clé manquait.
        l1 = layout.route_length(ex.hot, ex.cold)
        ends = layout.stream_endpoints
        if not ends or (ex.hot not in ends and ex.cold not in ends):
            return l1, l1 * layout.piping.round_trip
        # trajets existants : détour du courant posé, aller-retour pour un côté sans trajet
        par_cote = {
            "hot": layout.detour_length(ex.hot, ex.cold) if ex.hot in ends else l1 * layout.piping.round_trip,
            "cold": layout.detour_length(ex.cold, ex.hot) if ex.cold in ends else l1 * layout.piping.round_trip,
        }
        return l1, (max(par_cote.values()) if side not in par_cote else par_cote[side])

    # heater : côté froid = procédé (obligatoire), côté chaud = utilité (collecteur)
    # cooler : côté chaud = procédé (obligatoire), côté froid = utilité (collecteur)
    process_pos = p_cold if ex.kind == "heater" else p_hot
    utility_pos = p_hot if ex.kind == "heater" else p_cold
    if process_pos is None:
        stream = ex.cold if ex.kind == "heater" else ex.hot
        raise InvalidLayoutError(
            f"Aucune position pour {stream!r} : le piquage procédé de la branche "
            f"{ex.hot!r}-{ex.cold!r} doit être localisé"
        )
    l1 = bonus if utility_pos is None else layout.route_length(ex.hot, ex.cold)
    return l1, l1 * layout.piping.round_trip


# ---------------------------------------------------------------------------
# physics="esm" : délégation aux classes de la librairie
# ---------------------------------------------------------------------------


def _line_flow_with_properties(
    ex: Exchanger, layout: PlantLayout, water_flow: float, side: str = "max"
) -> tuple[float, dict[str, float], float]:
    """(débit volumique de la ligne [m³/s], ``{"rho", "mu"}`` du côté retenu) avec les
    propriétés par courant de ``stream_properties`` ; un côté sans propriétés garde
    l'eau du modèle."""
    props = layout.piping.stream_properties
    v0 = layout.piping.velocity
    sides: list[tuple[float, dict[str, float], float]] = []
    for which, name, dt in (("hot", ex.hot, abs(ex.hs_t_in - ex.hs_t_out)),
                            ("cold", ex.cold, abs(ex.cs_t_out - ex.cs_t_in))):
        if dt <= _DT_FLOOR or side not in ("max", which):
            continue
        mcp = ex.q_kW / dt
        p = props.get(name, {})
        v = p.get("v", v0)
        if "rho" in p:
            sides.append((mcp * 1000.0 / (p["rho"] * p["cp"]), {"rho": p["rho"], "mu": p["mu"]}, v))
        else:
            sides.append((mcp / layout.density_cp_kJ_per_m3K, {}, v))
    if not sides:
        return water_flow, {}, v0
    # côté qui dimensionne : plus grand diamètre √(4·V̇/(π·v)) (= plus grand V̇ à v égale)
    return max(sides, key=lambda t: t[0] / t[2])


def _article_upsize_for_dp(
    flow: float, d0: float, length: float, piping: PipingCostParams, rho_mu: dict[str, float]
) -> float:
    """Plus petit diamètre continu >= ``d0`` respectant ``max_dp_pa`` (bissection : la
    perte de charge décroît avec le diamètre)."""
    def dp(d: float) -> float:
        return total_pressure_drop_pa(flow, d, length, singular_factor=piping.singular_factor,
                                      roughness_m=piping.roughness_m, **rho_mu)

    lo, hi = d0, d0
    while dp(hi) > piping.max_dp_pa:
        lo, hi = hi, hi * 2.0
        if hi > 10.0:
            raise InvalidLayoutError("max_dp_pa inatteignable sous 10 m de diamètre")
    for _ in range(80):
        mid = 0.5 * (lo + hi)
        lo, hi = (mid, hi) if dp(mid) > piping.max_dp_pa else (lo, mid)
    return hi


def _esm_upsize_for_dp(
    ex: Exchanger, layout: PlantLayout, flow: float, dn_nominal: int, length: float,
    side: str = "max",
) -> tuple[int, float, float]:
    """DN nominal suivant de la table tant que ``max_dp_pa`` est dépassée."""
    from HeatTransfer.PipeInsulationAnalysis import Object as _Pipe

    for dn_nom in sorted(d for d in _Pipe.DN_TABLE if d > dn_nominal):
        d_i = _Pipe.DN_TABLE[dn_nom]["di"]
        dp = _esm_pressure_drop(ex, layout, flow, d_i, length, side)
        if dp <= layout.piping.max_dp_pa:
            return dn_nom, d_i, dp
    raise InvalidLayoutError(
        f"max_dp_pa = {layout.piping.max_dp_pa:.0f} Pa inatteignable avec la table des DN "
        f"(branche {ex.hot}-{ex.cold})"
    )


def _catalogue_price(table: Mapping[float, float], d_required_m: float) -> tuple[float, float]:
    """(diamètre intérieur retenu [m], prix [USD/m]) : plus petit diamètre du catalogue
    ``dn_cost_table`` qui atteint ``d_required_m``."""
    for d_mm in sorted(table):
        if float(d_mm) / 1000.0 >= d_required_m - 1e-12:
            return float(d_mm) / 1000.0, float(table[d_mm])
    raise InvalidLayoutError(
        f"Diamètre requis {d_required_m * 1000:.0f} mm au-delà du catalogue dn_cost_table "
        f"(plus grand : {max(table):.0f} mm)"
    )


def _nominal_dn(d_required_m: float) -> tuple[int, float]:
    """(DN nominal, diamètre intérieur [m]) : plus petit DN de la table de
    ``PipeInsulationAnalysis`` dont le diamètre intérieur atteint ``d_required_m``."""
    from HeatTransfer.PipeInsulationAnalysis import Object as _Pipe

    for dn_nom in sorted(_Pipe.DN_TABLE):
        d_i = _Pipe.DN_TABLE[dn_nom]["di"]
        if d_i >= d_required_m - 1e-12:
            return dn_nom, d_i
    raise InvalidLayoutError(
        f"Diamètre requis {d_required_m * 1000:.0f} mm au-delà du plus grand DN tabulé "
        f"(DN{max(_Pipe.DN_TABLE)}) : ligne hors du domaine du modèle 'esm'"
    )


def _sizing_side_temperature(ex: Exchanger, side: str = "max") -> float:
    """Température moyenne [°C] du côté qui dimensionne la ligne (débit maximal, même
    convention que :func:`_branch_mcp`), ou du côté transporté imposé."""
    dt_hot = abs(ex.hs_t_in - ex.hs_t_out)
    dt_cold = abs(ex.cs_t_out - ex.cs_t_in)
    t_hot = 0.5 * (ex.hs_t_in + ex.hs_t_out)
    t_cold = 0.5 * (ex.cs_t_in + ex.cs_t_out)
    if side in ("hot", "cold"):
        return t_hot if side == "hot" else t_cold
    if dt_cold > _DT_FLOOR and (dt_hot <= _DT_FLOOR or dt_cold < dt_hot):
        return t_cold
    return t_hot


def _liquid_water_state(layout: PlantLayout, t_c: float) -> tuple[float, float]:
    """(h [J/kg], rho [kg/m³]) de l'eau à ``t_c`` et ``line_pressure_pa`` ; refuse un
    état non liquide (pas de repli silencieux sur une autre phase)."""
    from CoolProp.CoolProp import PropsSI

    p = layout.line_pressure_pa
    t_sat = PropsSI("T", "P", p, "Q", 0, "Water") - 273.15
    if t_c >= t_sat:
        raise InvalidLayoutError(
            f"Eau à {t_c:.1f} °C non liquide à {p / 1e5:.1f} bar (saturation {t_sat:.1f} °C) : "
            "augmenter PlantLayout.line_pressure_pa"
        )
    t_k = t_c + 273.15
    return PropsSI("H", "P", p, "T", t_k, "Water"), PropsSI("D", "P", p, "T", t_k, "Water")


def _esm_pressure_drop(
    ex: Exchanger, layout: PlantLayout, flow_m3s: float, d_i: float, length: float,
    side: str = "max",
) -> float:
    """Perte de charge totale [Pa] : ``StraightPipe.line_pressure_drop`` (linéaire, eau
    CoolProp) majorée du même facteur de pertes singulières que le modèle de l'article."""
    if flow_m3s <= 0 or length <= 0:
        return 0.0
    from ThermodynamicCycles.Hydraulic.StraightPipe import line_pressure_drop

    h, rho = _liquid_water_state(layout, _sizing_side_temperature(ex, side))
    dp_lin = line_pressure_drop(
        "Water", layout.line_pressure_pa, h, flow_m3s * rho, d_i, length, roughness=layout.piping.roughness_m
    )
    return layout.piping.singular_factor * float(dp_lin)


def _esm_line_loss_w_per_m(layout: PlantLayout, dn_nominal: int, t_c: float, flow_m3s: float) -> float:
    """Déperdition linéique [W/m] (> 0 : perte d'une ligne chaude ; < 0 : gain d'une
    ligne froide) par ``HeatTransfer.PipeInsulationAnalysis`` (Cengel & Ghajar 2015)."""
    from HeatTransfer.PipeInsulationAnalysis import Object as _Pipe

    _liquid_water_state(layout, t_c)  # même contrôle de phase que la perte de charge
    loss = layout.heat_loss
    pipe = _Pipe(
        "Water",
        t_c,
        F_m3h=flow_m3s * 3600.0,
        DN=dn_nominal,
        material=loss.pipe_material,
        insulation=loss.insulation,
        insulation_thickness=loss.insulation_thickness_m,
        Tamb=loss.ambient_C,
        L_tube=1.0,
        P_fluid=layout.line_pressure_pa,
        **({} if loss.emissivity is None else {"emissivity": loss.emissivity}),
    )
    pipe.calculate()
    return float(pipe.q_total)


def _rathjens_w(ex: Exchanger, isothermal: str = "refuse") -> float:
    """``W`` de Rathjens & Fieg (2019) : min des débits thermiques de la branche (Eq. 22),
    débit thermique de l'UTILITÉ pour un chauffeur ou un refroidisseur (Eq. 23)."""
    dt_hot = abs(ex.hs_t_in - ex.hs_t_out)
    dt_cold = abs(ex.cs_t_out - ex.cs_t_in)
    if ex.kind == "process":
        sides = [ex.q_kW / dt for dt in (dt_hot, dt_cold) if dt > _DT_FLOOR]
        if not sides:
            raise InvalidLayoutError(f"Branche {ex.hot}-{ex.cold} isotherme des deux côtés : W indéfini")
        return min(sides)
    dt_util = dt_hot if ex.kind == "heater" else dt_cold
    dt_proc = dt_cold if ex.kind == "heater" else dt_hot
    if dt_util <= _DT_FLOOR and isothermal == "process_side" and dt_proc > _DT_FLOOR:
        return ex.q_kW / dt_proc
    if dt_util <= _DT_FLOOR:
        raise InvalidLayoutError(
            f"Utilité isotherme ({ex.hot if ex.kind == 'heater' else ex.cold}) : W de l'Eq. 23 "
            "de Rathjens & Fieg indéfini (isothermal_utility_w='process_side' pour prendre "
            "le côté procédé, hypothèse déclarée)"
        )
    return ex.q_kW / dt_util


def _rathjens_branch_cost(ex: Exchanger, layout: PlantLayout) -> BranchLayoutCost:
    piping = layout.piping
    if layout.heat_loss.enabled:
        raise InvalidLayoutError(
            "cost_model='rathjens2019' : le modèle source ne compte pas de déperditions ; "
            "désactiver HeatLossParams (heat_loss=False)"
        )
    l1, length = _pair_distance(layout, ex)
    w = _rathjens_w(ex, piping.isothermal_utility_w)
    a, b, c = piping.match_cost_coeffs
    capex = piping.pipe_annualization_factor * length * (a * w * w + b * w + c)
    return BranchLayoutCost(
        kind=ex.kind, hot=ex.hot, cold=ex.cold, stage=ex.stage, q_kW=ex.q_kW,
        mcp_kW_per_K=w, flow_m3_per_s=0.0, l1_m=l1, length_m=length, dn_mm=0.0, dp_pa=0.0,
        pump_kW=0.0, pipe_capex_annual=capex, pump_opex_annual=0.0,
        heat_loss_hot_kW=0.0, heat_loss_cold_kW=0.0, heat_loss_annual=0.0,
    )


def _souza_branch_cost(ex: Exchanger, layout: PlantLayout) -> BranchLayoutCost:
    piping = layout.piping
    if layout.heat_loss.enabled:
        raise InvalidLayoutError(
            "cost_model='souza2016' : le modèle source ne compte pas de déperditions ; "
            "désactiver HeatLossParams (heat_loss=False)"
        )
    l1, _ = _pair_distance(layout, ex)
    process = {"process": (ex.hot, ex.cold), "heater": (ex.cold,), "cooler": (ex.hot,)}[ex.kind]
    capex = 0.0
    pump_w = 0.0
    for name in process:
        data = piping.stream_line_data.get(name)
        if data is None:
            raise InvalidLayoutError(
                f"cost_model='souza2016' : aucune donnée de ligne pour le courant {name!r} "
                "(PipingCostParams.stream_line_data)"
            )
        capex += data["cost_per_m"] * l1
        m_dot = data["mcp"] * 1000.0 / data["cp"]
        pump_w += m_dot * data["ff_pa_per_m"] * l1 / (data["rho"] * piping.pump_efficiency)
    pump_kw = pump_w / 1000.0
    return BranchLayoutCost(
        kind=ex.kind, hot=ex.hot, cold=ex.cold, stage=ex.stage, q_kW=ex.q_kW,
        mcp_kW_per_K=0.0, flow_m3_per_s=0.0, l1_m=l1, length_m=l1 * len(process), dn_mm=0.0,
        dp_pa=0.0, pump_kW=pump_kw, pipe_capex_annual=piping.pipe_annualization_factor * capex,
        pump_opex_annual=pump_kw * piping.operating_hours * piping.elec_price_per_kWh,
        heat_loss_hot_kW=0.0, heat_loss_cold_kW=0.0, heat_loss_annual=0.0,
    )


def branch_layout_cost(
    ex: Exchanger, layout: PlantLayout, *, _lengths: tuple[float, float] | None = None
) -> BranchLayoutCost:
    """Chiffre une branche : tuyau + pompage + déperditions (coûts annuels USD/an).

    ``_lengths`` (interne, nourrices en série) : ``(L1, longueur de ligne)`` imposés."""
    piping = layout.piping
    if piping.cost_model == "rathjens2019":
        return _rathjens_branch_cost(ex, layout)
    if piping.cost_model == "souza2016":
        return _souza_branch_cost(ex, layout)
    side = piping.transported_side if ex.kind == "process" else "max"
    if ex.kind != "process" and piping.utility_line_side == "process":
        side = "cold" if ex.kind == "heater" else "hot"
    if side == "cheapest":
        # les deux lignes possibles, chacune chiffrée seule ; la moins chère est posée
        options = [branch_layout_cost(ex, replace(layout, piping=replace(piping, transported_side=s)),
                                      _lengths=_lengths) for s in ("hot", "cold")]
        return min(options, key=lambda c: c.total_annual)
    mcp = _branch_mcp(ex, side)
    flow = mcp / layout.density_cp_kJ_per_m3K if mcp > 0 else 0.0
    rho_mu: dict[str, float] = {}
    velocity = piping.velocity
    if piping.stream_properties and layout.physics != "esm":
        flow, rho_mu, velocity = _line_flow_with_properties(ex, layout, flow, side)
    l1, length = _pair_distance(layout, ex, side) if _lengths is None else _lengths

    # DN : dimensionnement à vitesse cible, plancher DN minimal
    dn = max(dn_for_velocity(flow, velocity) if flow > 0 else 0.0, piping.min_dn_mm / 1000.0)
    table_price = None
    if piping.dn_cost_table is not None and layout.physics != "esm":
        dn, table_price = _catalogue_price(piping.dn_cost_table, dn)
    if layout.physics == "esm":
        dn_nominal, dn = _nominal_dn(dn)
        if piping.dn_cost_table is not None:
            _, table_price = _catalogue_price(piping.dn_cost_table, dn)
        dp = _esm_pressure_drop(ex, layout, flow, dn, length, side)
        if piping.max_dp_pa is not None and dp > piping.max_dp_pa:
            dn_nominal, dn, dp = _esm_upsize_for_dp(ex, layout, flow, dn_nominal, length, side)
            if piping.dn_cost_table is not None:
                _, table_price = _catalogue_price(piping.dn_cost_table, dn)
    else:
        dn_nominal = None
        dp = total_pressure_drop_pa(flow, dn, length, singular_factor=piping.singular_factor,
                                    roughness_m=piping.roughness_m, **rho_mu)
        if piping.max_dp_pa is not None and dp > piping.max_dp_pa:
            dn = _article_upsize_for_dp(flow, dn, length, piping, rho_mu)
            if piping.dn_cost_table is not None:
                dn, table_price = _catalogue_price(piping.dn_cost_table, dn)
            dp = total_pressure_drop_pa(flow, dn, length, singular_factor=piping.singular_factor,
                                    roughness_m=piping.roughness_m, **rho_mu)
    pump_kw = pumping_power_w(flow, dp, piping.pump_efficiency) / 1000.0
    pump_capex = 0.0
    if piping.pump_capex_coeffs is not None and pump_kw > 0:
        a, b, n = piping.pump_capex_coeffs
        pump_capex = piping.annualization_factor * (a + b * pump_kw**n)

    if table_price is not None:
        pipe_capex = piping.pipe_annualization_factor * table_price * length
    else:
        pipe_capex = (
            piping.pipe_annualization_factor
            * piping.pipe_cost_per_m
            * (dn * 1000.0 / piping.reference_dn_mm) ** piping.pipe_dn_exponent
            * length
        )
    pump_opex = pump_kw * piping.operating_hours * piping.elec_price_per_kWh

    loss = layout.heat_loss
    if side in ("hot", "cold"):
        loss = replace(loss, loss_side=side)  # seule la ligne posée perd ou gagne
    loss_hot_kw = 0.0
    loss_cold_kw = 0.0
    loss_annual = 0.0
    legs_mode = loss.leg_temperatures or ("legs" if layout.physics == "esm" else "mean")
    if loss.enabled and legs_mode == "legs" and length > 0 and (
        layout.physics == "esm" or loss.u_loss_w_per_mK > 0
    ):
        sides = {"both": ("hot", "cold"), "hot": ("hot",), "cold": ("cold",)}[loss.loss_side]
        legs = []
        for side in sides:
            legs += [ex.hs_t_in, ex.hs_t_out] if side == "hot" else [ex.cs_t_in, ex.cs_t_out]
        for t_leg in legs:  # aller (entrée de l'échangeur) puis retour (sortie)
            if layout.physics == "esm":
                dq = _esm_line_loss_w_per_m(layout, dn_nominal, t_leg, flow) * 0.5 * length / 1000.0
            else:
                dq = loss.u_loss_w_per_mK * 0.5 * length * (t_leg - loss.ambient_C) / 1000.0
            if dq > 0:
                loss_hot_kw += dq
            else:
                loss_cold_kw -= dq
        loss_annual = loss_hot_kw * loss.hot_utility_cost + loss_cold_kw * loss.cold_utility_cost
    elif layout.physics == "esm" and loss.enabled and length > 0:
        t_hot_mean = 0.5 * (ex.hs_t_in + ex.hs_t_out)
        t_cold_mean = 0.5 * (ex.cs_t_in + ex.cs_t_out)
        if loss.loss_side != "both":
            t_line = t_hot_mean if loss.loss_side == "hot" else t_cold_mean
            q_line = _esm_line_loss_w_per_m(layout, dn_nominal, t_line, flow) * length / 1000.0
            loss_hot_kw, loss_cold_kw = (q_line, 0.0) if t_line > loss.ambient_C else (0.0, -q_line)
        elif t_hot_mean > loss.ambient_C:
            loss_hot_kw = _esm_line_loss_w_per_m(layout, dn_nominal, t_hot_mean, flow) * length / 1000.0
        if loss.loss_side == "both" and t_cold_mean < loss.ambient_C:
            loss_cold_kw = -_esm_line_loss_w_per_m(layout, dn_nominal, t_cold_mean, flow) * length / 1000.0
        loss_annual = loss_hot_kw * loss.hot_utility_cost + loss_cold_kw * loss.cold_utility_cost
    elif loss.enabled and loss.u_loss_w_per_mK > 0 and length > 0:
        t_hot_mean = 0.5 * (ex.hs_t_in + ex.hs_t_out)
        t_cold_mean = 0.5 * (ex.cs_t_in + ex.cs_t_out)
        loss_hot_kw = (
            loss.u_loss_w_per_mK * length * max(t_hot_mean - loss.ambient_C, 0.0)
        ) / 1000.0
        loss_cold_kw = (
            loss.u_loss_w_per_mK * length * max(loss.ambient_C - t_cold_mean, 0.0)
        ) / 1000.0
        if loss.loss_side != "both":
            # une seule ligne, celle du fluide transporté : elle perd (T > ambiante,
            # compensée par l'utilité chaude) ou gagne (T < ambiante, utilité froide).
            t_line = t_hot_mean if loss.loss_side == "hot" else t_cold_mean
            dq = loss.u_loss_w_per_mK * length * (t_line - loss.ambient_C) / 1000.0
            loss_hot_kw, loss_cold_kw = max(dq, 0.0), max(-dq, 0.0)
        loss_annual = loss_hot_kw * loss.hot_utility_cost + loss_cold_kw * loss.cold_utility_cost

    return BranchLayoutCost(
        kind=ex.kind,
        hot=ex.hot,
        cold=ex.cold,
        stage=ex.stage,
        q_kW=ex.q_kW,
        mcp_kW_per_K=mcp,
        flow_m3_per_s=flow,
        l1_m=l1,
        length_m=length,
        dn_mm=dn * 1000.0,
        dp_pa=dp,
        pump_kW=pump_kw,
        pipe_capex_annual=pipe_capex,
        pump_opex_annual=pump_opex,
        heat_loss_hot_kW=loss_hot_kw,
        heat_loss_cold_kW=loss_cold_kw,
        heat_loss_annual=loss_annual,
        pump_capex_annual=pump_capex,
        transported_side=side,
    )


def network_layout_cost(
    exchangers: Iterable[Exchanger],
    layout: PlantLayout,
    *,
    min_duty_kW: float = 0.5,
) -> LayoutCostReport:
    """Chiffre le coût layout d'un réseau résolu (liste d'``Exchanger``).

    Les échangeurs sous ``min_duty_kW`` sont ignorés : ce sont des matchs inactifs dont
    la charge résiduelle est un artefact numérique du solveur (même seuil que
    :func:`PinchAnalysis.HEN.network.network_to_dataframe`).

    Parameters
    ----------
    exchangers
        Réseau issu du solveur (``InnerResult.exchangers``) ou d'un fichier publié.
    layout
        Implantation physique du site (positions + paramètres de coût).
    min_duty_kW
        Seuil d'activation d'une branche [kW].

    Returns
    -------
    LayoutCostReport
        Détail par branche + agrégats ; ``total_annual`` est ce qu'il faut AJOUTER au
        TAC thermodynamique pour obtenir le TAC layout-aware.
    """
    active = [ex for ex in exchangers if ex.q_kW > min_duty_kW]
    if layout.series_header is None:
        branches = tuple(branch_layout_cost(ex, layout) for ex in active)
    else:
        process = [ex for ex in active if ex.kind == "process"]
        branches = tuple(branch_layout_cost(ex, layout) for ex in active if ex.kind != "process")
        branches += _series_headers(process, layout)
    dps: dict[str, float] = {}
    viol: dict[str, tuple[float, float]] = {}
    if layout.piping.cost_model == "souza2016":
        data = layout.piping.stream_line_data
        for br in branches:
            names = {"process": (br.hot, br.cold), "heater": (br.cold,), "cooler": (br.hot,)}[br.kind]
            for name in names:
                dps[name] = dps.get(name, 0.0) + data[name]["ff_pa_per_m"] * br.l1_m
        for name, dp in dps.items():
            lim = data[name].get("max_dp_pipe_pa")
            if lim is not None and dp > float(lim) * (1.0 + 1e-9):
                viol[name] = (dp, float(lim))
    return LayoutCostReport(branches=branches, min_duty_kW=min_duty_kW,
                            stream_pipe_dp_pa=dps, dp_violations=viol)


def _series_headers(process: list[Exchanger], layout: PlantLayout) -> tuple[BranchLayoutCost, ...]:
    """Une nourrice par courant voyageur (``layout.series_header``) : tour fermé par les
    partenaires dans l'ordre des étages, débit total, déperditions de ce fluide."""
    hot_side = layout.series_header == "hot"
    groups: dict[str, list[Exchanger]] = {}
    for ex in process:
        groups.setdefault(ex.hot if hot_side else ex.cold, []).append(ex)
    amb = layout.heat_loss.ambient_C
    out: list[BranchLayoutCost] = []
    for stream, exs in sorted(groups.items()):
        exs = sorted(exs, key=lambda e: (e.stage if isinstance(e.stage, int) else 0, e.cold if hot_side else e.hot))
        partners: list[str] = []
        for e in exs:
            p = e.cold if hot_side else e.hot
            if p not in partners:
                partners.append(p)
        stops = [stream, *partners, stream]
        tour = sum(layout.route_length(a, b) for a, b in zip(stops, stops[1:]))
        per_stage: dict[Any, float] = {}
        for e in exs:
            dt = abs(e.hs_t_in - e.hs_t_out) if hot_side else abs(e.cs_t_out - e.cs_t_in)
            if dt > _DT_FLOOR:
                per_stage[e.stage] = per_stage.get(e.stage, 0.0) + e.q_kW / dt
        mcp = max(per_stage.values(), default=0.0)
        if hot_side:
            t_a, t_b = max(e.hs_t_in for e in exs), min(e.hs_t_out for e in exs)
        else:
            t_a, t_b = max(e.cs_t_out for e in exs), min(e.cs_t_in for e in exs)
        # La ligne transporte UN fluide : il est placé du côté « chaud » de l'échangeur
        # fictif s'il est au-dessus de l'ambiante (il perd), du côté « froid » sinon (il
        # gagne) ; l'autre côté est à l'ambiante. Ses déperditions sont donc comptées
        # quel que soit son rôle dans le réseau (une ligne FROIDE à 80 °C perd aussi).
        duty = mcp * (t_a - t_b)
        if 0.5 * (t_a + t_b) > amb:
            fake = Exchanger("process", stream, stream, duty, 0.0, t_a, t_b, amb, amb, stage="header")
        else:
            fake = Exchanger("process", stream, stream, duty, 0.0, amb, amb, t_b, t_a, stage="header")
        br = branch_layout_cost(fake, layout, _lengths=(tour / 2.0, tour))
        out.append(dataclasses.replace(br, kind="header", q_kW=sum(e.q_kW for e in exs)))
    return tuple(out)


__all__ = [
    "BranchLayoutCost",
    "Coord",
    "HeatLossParams",
    "InvalidLayoutError",
    "LayoutCostReport",
    "PipingCostParams",
    "PlantLayout",
    "STANDARD_VELOCITY_M_S",
    "branch_layout_cost",
    "heat_loss_params_from_utilities",
    "manhattan_distance",
    "network_layout_cost",
]
