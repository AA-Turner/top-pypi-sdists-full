# -*- coding: utf-8 -*-
"""``BuildingRC`` : LE modèle de thermique dynamique du bâtiment.

Un seul modèle répond aux besoins de simulation thermique dynamique de la
bibliothèque (fusion du 2026-11-29 de l'ancien ``BuildingRC`` et de
``VolumeBatiment`` ; le module ``ThermodynamicCycles.Building.volume`` a
disparu).

Le modèle retenu est le RC à deux capacités de ``BuildingRC`` — plus complet
pour la thermique du bâtiment — renforcé des idées de ``VolumeBatiment``.
Quand les deux divergeaient, c'est le choix de ``BuildingRC`` qui l'emporte.

Pourquoi une fusion
-------------------
La bibliothèque portait deux modèles de la même zone, qui savaient chacun ce
que l'autre ignorait :

* ``AHU.Building.BuildingRC`` : un RC à **deux capacités** (air + mur massif),
  donc l'**inertie** du bâti, une dalle sur sol à température fixe et un
  thermostat qui règle la température de soufflage — mais aucune source
  citée, ni apports internes, ni renouvellement d'air, ni besoin en régime
  établi, et des erreurs avalées par un ``print`` ;
* ``ThermodynamicCycles.Building.volume.VolumeBatiment`` (supprimé) : une zone à **une
  capacité** (air seul) dont l'enveloppe est calculée par le réseau
  ``HeatTransfer.ThermalNetwork`` (``UA`` global ou chaîne de parois), avec
  renouvellement d'air, apports internes, besoin à la consigne et prise en
  compte de l'air neuf de CTA **sans double compte** — mais **sans inertie
  des parois**.

La classe :class:`BuildingRC` réunit les deux. Le schéma est celui d'un nœud
d'air, plus un nœud de paroi massive facultatif ::

    C_air dT/dt  = Q_injecte + Q_apports + Q_soufflage
                   - Q_enveloppe(T, T_ext) - Q_renouvellement(T, T_ext)
                   + (T_paroi - T) / R_int + (T_sol - T) / R_sol

    C_paroi dT_paroi/dt = (T - T_paroi) / R_int + (T_ext - T_paroi) / R_ext

* ``Q_enveloppe`` : parois **légères** (vitrages, menuiseries, ponts
  thermiques…) par un ``UA`` global ou une chaîne d'éléments du réseau
  thermique, sans masse ;
* ``paroi`` (:class:`ParoiMassive`) : murs **lourds**, une capacité au milieu
  de l'épaisseur, une demi-épaisseur de conduction et un échange superficiel
  de chaque côté (schéma « 2R1C » du mur, celui de ``BuildingRC``) ;
* ``sol`` (:class:`Sol`) : échange avec un sol à température imposée.

Chaque terme est facultatif : sans paroi ni sol, on retrouve l'ancien
``VolumeBatiment`` (avec ``sous_pas_s=None``, au bit près) ; sans ``UA`` ni
renouvellement, avec paroi et sol, l'ancien ``BuildingRC``, dont l'API à
attributs survit dans :class:`Object` (au bit près, 24 cas figés avant la
fusion).

Enveloppe orientée (facultative)
--------------------------------
``parois`` (:class:`~Building.enveloppe.ParoiOrientee`), ``masses_internes``
(:class:`~Building.enveloppe.MasseInterne`) et ``fenetres`` décrivent des
parois MULTICOUCHES et des vitrages par orientation, avec soleil
(:meth:`BuildingRC.calculer_ensoleillement`, qui délègue à
``PV.ProductionElectriquePV.SolarSystem``), rayonnement vers le ciel, échange
radiatif intérieur et masse intérieure : voir :mod:`Building.enveloppe`.
Disponible dans :meth:`BuildingRC.simuler_annee` seulement ; les autres
méthodes la refusent. Confrontée à la littérature dans
``test/Building/test_buildingrc_litterature.py``.

Réserves, explicitées
---------------------
* nœud d'air parfaitement mélangé (pas de stratification) ;
* SANS enveloppe orientée : paroi massive à **une** capacité (insuffisante
  pour un mur multicouche isolé par l'intérieur), ni apports solaires, ni
  rayonnement séparé ;
* avec : coefficients d'échange constants, échanges radiatifs linéarisés, pas
  de masque géométrique (brise-soleil) ;
* pas d'humidité : le bilan est sensible seul ;
* intégration **explicite** (Euler), découpée en sous-pas assez courts devant
  la plus petite constante de temps (voir :meth:`BuildingRC.pas_de_temps`).
"""

import math
from dataclasses import dataclass, field

import pandas as pd

from CoolProp.CoolProp import PropsSI

from HeatTransfer.ExteriorConvection import vitesse_locale
from Building.vitrage import moyenne_hemispherique, resistance_vitrage_nu
from Building.enveloppe import (
    MasseInterne, ParoiOrientee, ReseauRC, chaine_rc, temperature_ciel_C,
    temperature_equivalente)
from HeatTransfer.ThermalNetwork import (
    Convection, FixedTemperature, Heat_connect, Resistance, ThermalNetwork)
from ThermodynamicCycles.References import cite
import logging

logger = logging.getLogger(__name__)

CITATION_METHODE = cite(
    'nf_iso_50015', page='annexe A',
    note="methode de bilan de charge thermique par zone, capacite globale")

#: Propriétés de l'air sec à 20 °C, 101 325 Pa (référence de calcul).
RHO_AIR = 1.204      # kg/m3
CP_AIR = 1005.0      # J/(kg.K)

#: Pression de référence pour les propriétés de l'air.
P_REF = 101325.0

#: Valeur de ``t_soufflage_C`` qui confie la température de soufflage au
#: thermostat de la zone (comportement historique de ``BuildingRC``).
THERMOSTAT = "thermostat"

#: Fraction de la plus petite constante de temps au-delà de laquelle un pas
#: explicite est signalé instable, et fraction visée par le découpage
#: automatique en sous-pas.
FRACTION_TAU_ALERTE = 0.25

#: Marqueur « paramètre non fourni » (distinct de ``None``).
_NON_FOURNI = object()
FRACTION_TAU_AUTO = 0.1


def masse_volumique_air(t_C):
    """Masse volumique de l'air à la température donnée (CoolProp)."""
    return float(PropsSI('D', 'T', t_C + 273.15, 'P', P_REF, 'Air'))


# --------------------------------------------------------------------------- #
@dataclass
class ParoiMassive:
    """Mur lourd homogène : une capacité au milieu de l'épaisseur.

    Toutes les grandeurs sont **à fournir** : il n'y a pas de matériau par
    défaut (une valeur sans source n'est pas une valeur par défaut).

    * ``surface_m2`` : surface d'échange (intérieur = extérieur) ;
    * ``epaisseur_m``, ``conductivite_W_mK``, ``masse_volumique_kg_m3``,
      ``capacite_J_kgK`` : le matériau ;
    * ``h_int_W_m2K``, ``h_ext_W_m2K`` : coefficients d'échange superficiel
      (convection + rayonnement linéarisé) côté zone et côté extérieur.

    VALIDATION
    ----------
    Çengel & Ghajar, *Heat and Mass Transfer* 5e éd. (2015) (``cengel_2015``) :

    * Example 3-1 p. 149-150 : mur de 15 m², 0,3 m, k = 0,9 W/m·K, faces à
      16 et 2 °C -> 630 W. Faces imposées par h = 1e9 W/m²·K : 630,00 W ;
      nœud de capacité à 9,00 °C, milieu de l'épaisseur (profil linéaire) ;
    * Example 3-2 p. 150-151 : vitre 1,2 m², 8 mm, k = 0,78, h = 10 / 40 ->
      R_total 0,11278 °C/W et 266 W pour 20 / -10 °C ; classe 0,112714 K/W
      (arrondis du livre), 266,16 W, surface intérieure -2,18 °C pour -2,2.

    La capacité ``capacite_J_K`` = ρ·c·A·e est une définition (pas de valeur
    publiée à confronter). Test : test/Building/test_paroi_massive_cengel_3_1_3_2.py.
    Pas de scène dédiée (élément interne du nœud 995).
    """

    surface_m2: float
    epaisseur_m: float
    conductivite_W_mK: float
    masse_volumique_kg_m3: float
    capacite_J_kgK: float
    h_int_W_m2K: float
    h_ext_W_m2K: float

    def __post_init__(self):
        for nom in ("surface_m2", "epaisseur_m", "conductivite_W_mK",
                    "masse_volumique_kg_m3", "capacite_J_kgK",
                    "h_int_W_m2K", "h_ext_W_m2K"):
            if not getattr(self, nom) > 0:
                raise ValueError(
                    "paroi massive : %s doit etre strictement positif" % nom)

    @property
    def resistance_ext_K_W(self):
        """Nœud de paroi → extérieur : échange extérieur + demi-épaisseur."""
        return (1 / (self.h_ext_W_m2K * self.surface_m2)
                + self.epaisseur_m / (2 * self.conductivite_W_mK * self.surface_m2))

    @property
    def resistance_int_K_W(self):
        """Nœud de paroi → zone : demi-épaisseur + échange intérieur."""
        return (self.epaisseur_m / (2 * self.conductivite_W_mK * self.surface_m2)
                + 1 / (self.h_int_W_m2K * self.surface_m2))

    @property
    def capacite_J_K(self):
        volume = self.surface_m2 * self.epaisseur_m
        return self.masse_volumique_kg_m3 * self.capacite_J_kgK * volume


@dataclass
class Fenetre:
    r"""Surfaces vitrées : la résistance R_fenetre entre la zone et l'extérieur.

    .. math:: R_{fenetre} = \frac{1}{U_{fenetre}\,A_{fenetre}}

    ``surface_m2`` : surface vitrée A_fenetre (m², 0 pour un bâtiment sans
    fenêtres) ; ``u_W_m2K`` : coefficient de transmission U de la fenêtre
    (vitrage + menuiserie, W/m²·K, donnée du fabricant ou de l'étude). Sans
    masse : la fenêtre n'a pas de capacité thermique.

    VALIDATION
    ----------
    ASHRAE Handbook Fundamentals (SI) 2021, ch. 15, Example 6 p. 15.33 et
    Table 10 p. 15.27, vitrage ID 25a (``ashrae_fundamentals_2021``) :
    SHGC 0,41 / 0,40 / 0,38 / 0,34 / 0,27 / 0,14 à 0 / 40 / 50 / 60 / 70 /
    80°, 0,36 diffus ; θ = 60°, E_DN = 600 W/m², E_d = 150 W/m². Fenêtre
    décrite par ``facteur_g`` = 0,41 et la table d'angle rapportée à
    l'incidence normale ; flux calculé par ``BuildingRC._solaire_transmis_W`` :

    * part directe 102,00 W/m² pour 102 (exacte) ;
    * total 155,29 W/m² pour 156 (-0,45 %) : le SHGC diffus n'est pas la
      colonne « Hemis. » de la table mais l'intégrale de Marion de la table
      d'angle (pvlib), 0,355 pour 0,36 (-1,3 %) ;
    * ``ua_W_K`` = U·A (éq. de la classe).

    Test : test/Building/test_fenetre_ashrae_2021_ch15_ex6.py. Pas de scène :
    le nœud 995 n'a pas de vitrage orienté (voir BESTEST).
    """

    surface_m2: float
    u_W_m2K: float

    # ---- facultatif : fenetre ORIENTEE (liste ``BuildingRC.fenetres``)
    azimut_deg: float = None
    inclinaison_deg: float = None
    #: Facteur solaire g a incidence normale.
    facteur_g: float = 0.0
    fraction_cadre: float = 0.0
    #: Part du rayonnement laissee passer par les masques (1 = aucun masque).
    facteur_masque: float = 1.0
    #: Correction d'angle d'incidence : ``None`` (aucune), ``'physical'`` ou
    #: ``'ashrae'`` (``pvlib.iam``, parametres par defaut de pvlib, etablis
    #: pour des couvertures de modules : approximation pour un vitrage), ou
    #: une table du vitrage ``((angle_deg, ...), (facteur, ...))`` rapportee
    #: a l'incidence normale, interpolee lineairement (nulle a 90 deg).
    modificateur_angle: object = None
    #: Echange interieur convectif de la vitre : s'il est donne, la face
    #: interieure rejoint le reseau radiatif de la zone (U inchange).
    h_int_conv_W_m2K: float = None
    #: Transmission solaire DIRECTE a incidence normale. Si elle est donnee,
    #: seule cette part traverse en rayonnement ; le reste du facteur solaire
    #: (g - transmission) est la chaleur que le verre restitue a la piece par
    #: convection et infrarouge. ``None`` : tout g est traite comme
    #: rayonnement transmis. Voir ``Building.vitrage`` (U et g seuls connus).
    transmission_solaire: float = None
    #: Face exterieure : emissivite infrarouge (ciel) et echange associe.
    emissivite: float = 0.0
    h_ext_W_m2K: float = None
    #: Requis par ``BuildingRC.convection_exterieure``.
    rugosite: str = None
    hauteur_centre_m: float = None

    def __post_init__(self):
        if not (0 <= self.facteur_g <= 1 and 0 <= self.fraction_cadre < 1
                and 0 <= self.facteur_masque <= 1):
            raise ValueError("fenetre : g, masque dans [0 ; 1], cadre dans "
                             "[0 ; 1[")
        if isinstance(self.modificateur_angle, (tuple, list)):
            angles, facteurs = self.modificateur_angle
            if (len(angles) != len(facteurs) or list(angles) != sorted(angles)
                    or not all(0 <= f <= 1 for f in facteurs)):
                raise ValueError("fenetre : table d'angle invalide")
        elif self.modificateur_angle not in (None, 'physical', 'ashrae'):
            raise ValueError("fenetre : modificateur_angle %r inconnu"
                             % self.modificateur_angle)
        if self.emissivite and not (self.h_ext_W_m2K or 0) > 0:
            raise ValueError("fenetre : emissivite sans h_ext_W_m2K")
        if self.transmission_solaire is not None and not (
                0 <= self.transmission_solaire <= self.facteur_g):
            raise ValueError("fenetre : transmission_solaire dans [0 ; g]")
        if self.surface_m2 < 0:
            raise ValueError("fenetre : surface vitree negative")
        if self.surface_m2 > 0 and not self.u_W_m2K > 0:
            raise ValueError(
                "fenetre : coefficient U a saisir (W/m2.K, strictement positif)")

    @property
    def ua_W_K(self):
        """Conductance U·A de la fenêtre (W/K) ; 0 sans surface vitrée."""
        return 0.0 if self.surface_m2 == 0 else self.u_W_m2K * self.surface_m2

    @property
    def resistance_K_W(self):
        """R_fenetre = 1/(U A) ; infinie sans surface vitrée."""
        ua = self.ua_W_K
        return float('inf') if ua == 0 else 1 / ua


@dataclass
class Sol:
    r"""Échange de la zone avec un sol à température imposée.

    .. math:: R_{sol} = \frac{1}{h_{sol} A_{sol}} + \frac{e_{sol}}{\lambda_{sol} A_{sol}}

    Échange superficiel air/plancher, plus — si ``epaisseur_m`` et
    ``conductivite_W_mK`` sont donnés — la conduction à travers la dalle
    jusqu'au sol. Le sol lui-même est une température fixe (capacité
    infinie : pas d'inertie du terrain). Sans dalle, ``R = 1/(h A)`` comme
    avant la correction du 2026-11-29 (résultats inchangés au bit près).

    VALIDATION
    ----------
    Çengel & Ghajar, *Heat and Mass Transfer* 5e éd. (2015), Example 3-2
    p. 150-151 (``cengel_2015``), résistances publiées pour 1,2 m² :
    R_conv,1 = 1/(10 × 1,2) = 0,08333 °C/W et R_verre = 0,008/(0,78 × 1,2)
    = 0,00855 °C/W. ``Sol(1,2, 10, ...)`` sans dalle redonne R_conv,1
    (0,083333) ; avec la dalle 8 mm / 0,78 W/m·K, R_conv,1 + R_verre
    (0,091880 pour 0,09188). Complété par R_o = 0,02083 °C/W, le flux
    20 → -10 °C vaut 266,16 W pour 266. Aucune référence n'existe pour la
    température de sol elle-même, imposée (capacité infinie, déclaré).
    Test : test/Building/test_sol_cengel_3_2.py ; pas de scène dédiée.
    """

    surface_m2: float
    h_W_m2K: float
    t_sol_C: float
    epaisseur_m: float = None
    conductivite_W_mK: float = None

    def __post_init__(self):
        if not self.surface_m2 > 0 or not self.h_W_m2K > 0:
            raise ValueError("sol : surface et h doivent etre strictement positifs")
        if (self.epaisseur_m is None) != (self.conductivite_W_mK is None):
            raise ValueError(
                "sol : epaisseur ET conductivite de la dalle, ou ni l'une ni "
                "l'autre")
        if self.epaisseur_m is not None and not (
                self.epaisseur_m > 0 and self.conductivite_W_mK > 0):
            raise ValueError(
                "sol : epaisseur et conductivite de la dalle strictement "
                "positives")

    @property
    def resistance_K_W(self):
        r = 1 / (self.h_W_m2K * self.surface_m2)
        if self.epaisseur_m is not None:
            r = r + self.epaisseur_m / (self.conductivite_W_mK * self.surface_m2)
        return r


# --------------------------------------------------------------------------- #
@dataclass
class BuildingRC:
    """Zone de bâtiment parfaitement mélangée, avec inertie de paroi facultative.

    Paramètres (les sept premiers gardent l'ordre positionnel de l'ancien
    ``VolumeBatiment``) :

    * ``volume_m3`` : volume d'air intérieur ;
    * ``t_ext_C`` : température extérieure ;
    * ``ua_enveloppe_W_K`` : conductance des parois **légères** (sans masse),
      traduite en une ``Resistance`` du réseau thermique ;
    * ``debit_renouv_m3h`` : renouvellement d'air (infiltrations + air neuf) ;
    * ``t_consigne_C`` : consigne de chauffage ;
    * ``apports_internes_W`` : apports internes ;
    * ``reseau_enveloppe`` : chaîne d'éléments du réseau thermique décrivant
      l'enveloppe légère, à la place de ``ua_enveloppe_W_K`` ;
    * ``paroi`` : :class:`ParoiMassive`, l'inertie du bâti ;
    * ``sol`` : :class:`Sol` ;
    * ``t_consigne_froid_C`` : consigne de rafraîchissement (thermostat) ;
    * ``masse_volumique_air_kg_m3`` : masse volumique qui fixe la capacité de
      l'air ; ``masse_volumique_variable`` : si vrai (défaut), les débits
      d'air sont convertis en débit massique avec la masse volumique CoolProp
      à leur température, sinon avec ``masse_volumique_air_kg_m3`` ;
    * ``cp_air_J_kgK`` : capacité thermique massique de l'air.

    Une zone sans aucune déperdition (ni ``UA``, ni réseau, ni paroi, ni sol)
    est refusée.
    """

    volume_m3: float
    t_ext_C: float
    ua_enveloppe_W_K: float = None
    debit_renouv_m3h: float = 0.0
    t_consigne_C: float = 20.0
    apports_internes_W: float = 0.0
    reseau_enveloppe: list = None

    t_zone_C: float = None
    besoin_chauffage_W: float = None
    pertes_enveloppe_W: float = None
    pertes_renouv_W: float = None
    capacite_J_K: float = None
    avertissements: list = None

    paroi: ParoiMassive = None
    #: Fenêtres (``Fenetre``) : définit l'enveloppe légère par la surface
    #: vitrée, R_fenetre = 1/(U A). Exclusif de ``ua_enveloppe_W_K`` et de
    #: ``reseau_enveloppe`` (qui restent acceptés pour un UA global ou une
    #: paroi décrite par le réseau thermique).
    fenetre: "Fenetre" = None
    sol: Sol = None
    t_consigne_froid_C: float = None

    # ---- ENVELOPPE ORIENTEE (facultative) : voir Building.enveloppe.
    #: Parois exterieures orientees (``ParoiOrientee``).
    parois: list = None
    #: Parois interieures (``MasseInterne``).
    masses_internes: list = None
    #: Fenetres orientees (``Fenetre`` avec azimut et inclinaison).
    fenetres: list = None
    #: Echange radiatif interieur entre faces (W/m2.K, 0 : aucun).
    h_rad_int_W_m2K: float = 0.0
    #: Part du solaire transmis qui va directement a l'air ; le reste va sur
    #: les faces opaques. Sans defaut : a declarer des qu'un vitrage transmet.
    fraction_convective_solaire: float = None
    #: Absorptance solaire des faces interieures. Si elle est donnee, la
    #: repartition du rayonnement transmis suit EnergyPlus (Engineering
    #: Reference 26.2, sections 5.4.8 et 5.4.9) : le direct frappe le plancher
    #: (``plancher=True``), qui en absorbe cette part ; le reste et le diffus
    #: se repartissent sur les faces opaques et les vitrages, et ce qui frappe
    #: les vitrages RESSORT. Aucun rayonnement ne va directement dans l'air.
    #: Exclusif de ``part_solaire`` et d'une fraction_convective_solaire non
    #: nulle.
    absorptance_solaire_interieure: float = None
    #: Part RADIATIVE des apports internes (0 : tout dans l'air).
    fraction_radiative_apports: float = 0.0
    #: Ensoleillement par orientation ``{(azimut, inclinaison): DataFrame}``
    #: (colonnes ``poa_global``, ``poa_direct``, ``poa_sky_diffuse``,
    #: ``poa_ground_diffuse``, ``aoi``) : voir :meth:`calculer_ensoleillement`.
    ensoleillement: dict = field(default=None, repr=False)
    #: Rayonnement infrarouge horizontal du ciel, W/m2, serie horaire.
    infrarouge_ciel_W_m2: object = field(default=None, repr=False)
    #: Option (enveloppe orientee) :
    #: :class:`Building.convection_exterieure.ConvectionDOE2`. L'echange
    #: exterieur des parois et des vitres suit alors le vent, la pluie et la
    #: temperature de surface (celle de l'heure precedente) ; ``mur.he`` et
    #: ``Fenetre.h_ext_W_m2K`` ne servent plus. Chaque surface exposee declare
    #: ``rugosite`` et ``hauteur_centre_m``. ``None`` : coefficients constants.
    convection_exterieure: object = None
    q_solaire_transmis_horaire_W: list = field(default=None, repr=False)
    masse_volumique_air_kg_m3: float = RHO_AIR
    masse_volumique_variable: bool = True
    cp_air_J_kgK: float = CP_AIR

    t_paroi_C: float = None
    pertes_paroi_W: float = None
    pertes_sol_W: float = None
    flux_soufflage_W: float = None
    t_soufflage_effective_C: float = None

    #: Appoint de chauffage (émetteurs, batterie terminale…) injecté dans
    #: l'air de la zone. Attribut — et non argument — pour pouvoir être
    #: PILOTÉ PAR SIGNAL depuis le nœud qui fournit la chaleur (chaudière,
    #: émetteur, échangeur…). Les deux unités s'additionnent : W pour un
    #: nœud qui publie des watts, kW pour une chaudière qui publie ``Qth``.
    puissance_chauffage_W: float = 0.0
    puissance_chauffage_kW: float = 0.0

    #: Air d'INFILTRATION (m³/h) : air neuf qui quitte la zone hors de
    #: l'extraction, par des fuites non contrôlées. Bilan de masse de l'air :
    #: air neuf (port d'entrée) = air extrait (port de sortie) + infiltration.
    #: Il sort à la température de zone, comme l'air extrait : le bilan
    #: thermique de la zone n'en dépend pas, seul le débit rendu à la CTA (donc
    #: sa récupération) baisse. 0 par défaut : air extrait = air neuf.
    debit_infiltration_m3h: float = 0.0

    #: Année horaire de température extérieure (8 760 ou 8 784 valeurs, °C),
    #: reçue par signal d'un nœud météo : voir :meth:`simuler_annee`.
    t_ext_horaire_C: list = field(default=None, repr=False)

    # Résultats de simuler_annee()
    besoin_annuel_chauffage_kWh: float = None
    besoin_annuel_froid_kWh: float = None
    puissance_max_chauffage_W: float = None
    puissance_max_froid_W: float = None
    heures_sous_consigne_h: float = None
    heures_au_dessus_consigne_froid_h: float = None
    t_zone_min_C: float = None
    t_zone_max_C: float = None
    t_zone_horaire_C: list = field(default=None, repr=False)
    q_chauffage_horaire_W: list = field(default=None, repr=False)

    #: Température de soufflage quand l'appelant ne la donne pas : le
    #: thermostat (l'ancien ``VolumeBatiment`` ignorait alors le soufflage ;
    #: passer ``None`` explicitement pour ce comportement).
    SOUFFLAGE_PAR_DEFAUT = THERMOSTAT

    #: Découpage d'un pas en sous-pas : ``"auto"`` (≤ 0,1 τ), un nombre de
    #: secondes (sous-pas maximal), ou ``None`` (un seul pas explicite).
    sous_pas_s: object = field(default="auto", repr=False)

    @property
    def appoint_chauffage_W(self):
        """Appoint de chauffage total reçu, en W (W + 1000 × kW)."""
        return self.puissance_chauffage_W + self.puissance_chauffage_kW * 1000.0

    def __post_init__(self):
        self.avertissements = []
        if self.volume_m3 <= 0:
            raise ValueError("volume nul ou negatif")
        if self.debit_renouv_m3h < 0:
            raise ValueError(
                "le debit de renouvellement ne peut pas etre negatif")
        if self.debit_infiltration_m3h < 0:
            raise ValueError(
                "le debit d'infiltration ne peut pas etre negatif")
        if self.fenetre is not None:
            if (self.ua_enveloppe_W_K is not None
                    or self.reseau_enveloppe is not None):
                raise ValueError(
                    "fenetre OU ua_enveloppe_W_K / reseau_enveloppe : la "
                    "surface vitree definit deja l'enveloppe legere")
            self.ua_enveloppe_W_K = self.fenetre.ua_W_K
        if not 0 <= self.fraction_radiative_apports <= 1:
            raise ValueError("fraction_radiative_apports dans [0 ; 1]")
        if self.h_rad_int_W_m2K < 0:
            raise ValueError("h_rad_int_W_m2K negatif")
        if self.absorptance_solaire_interieure is not None:
            if not 0 < self.absorptance_solaire_interieure <= 1:
                raise ValueError("absorptance_solaire_interieure dans ]0 ; 1]")
            if self.fraction_convective_solaire:
                raise ValueError(
                    "absorptance_solaire_interieure : aucun rayonnement ne va "
                    "directement dans l'air ; retirer "
                    "fraction_convective_solaire")
            if any(e.part_solaire is not None for e in
                   list(self.parois or []) + list(self.masses_internes or [])):
                raise ValueError(
                    "absorptance_solaire_interieure OU part_solaire par "
                    "element")
        for f in (self.fenetres or []):
            if f.azimut_deg is None or f.inclinaison_deg is None:
                raise ValueError(
                    "fenetres : chaque fenetre orientee a un azimut et une "
                    "inclinaison")
        if (self.ua_enveloppe_W_K is None and self.reseau_enveloppe is None
                and self.paroi is None and self.sol is None
                and not self.parois and not self.fenetres):
            raise ValueError(
                "il faut soit ua_enveloppe_W_K, soit reseau_enveloppe (ou une "
                "paroi massive, ou un sol) : un volume sans deperdition n'a "
                "pas de sens")
        if self.ua_enveloppe_W_K is not None and self.ua_enveloppe_W_K < 0:
            raise ValueError("UA negatif")
        if (self.t_consigne_froid_C is not None
                and self.t_consigne_froid_C < self.t_consigne_C):
            raise ValueError(
                "consigne de froid (%.1f degC) inferieure a la consigne de "
                "chauffage (%.1f degC)" % (self.t_consigne_froid_C,
                                            self.t_consigne_C))
        self.capacite_J_K = (self.masse_volumique_air_kg_m3 * self.cp_air_J_kgK
                             * self.volume_m3)
        self.pertes_enveloppe_W = 0.0
        self.pertes_renouv_W = 0.0
        self.pertes_paroi_W = 0.0
        self.pertes_sol_W = 0.0
        self.flux_soufflage_W = 0.0

    # ------------------------------------------------------------------ #
    @property
    def capacite_paroi_J_K(self):
        return 0.0 if self.paroi is None else self.paroi.capacite_J_K

    def _rho(self, t_C):
        """Masse volumique servant à convertir un débit d'air à ``t_C``."""
        if self.masse_volumique_variable:
            return masse_volumique_air(t_C)
        return self.masse_volumique_air_kg_m3

    def _increment(self, flux_W, dt_s, capacite_J_K):
        """Variation de température d'un nœud sur un sous-pas (Euler)."""
        return flux_W * dt_s / capacite_J_K

    # ------------------------------------------------------------------ #
    def pertes(self, t_zone_C, debit_renouv_m3h=None):
        """Pertes de l'enveloppe légère et du renouvellement, en W.

        L'enveloppe est calculée par un élément du réseau thermique
        (``Resistance`` de ``1/UA``, ou chaîne d'éléments fournie par
        l'appelant). Le renouvellement est un ``Convection`` de conductance
        ``ṁ c_p``, puisque ``Q = ṁ c_p (T_zone − T_ext)``.

        Les paroi massive et sol n'y figurent pas : ils ont leur propre nœud
        (voir :meth:`besoin_chauffage` et :meth:`pas_de_temps`).

        ``debit_renouv_m3h`` remplace, pour cet appel, le débit de
        renouvellement entrant à ``T_ext`` (part non couverte par l'air neuf
        de la CTA, voir :meth:`pas_de_temps`).

        Les températures imposées sont **détachées** de la chaîne de
        l'appelant après résolution : un second appel retrouve la chaîne dans
        son état d'origine (avant la fusion, chaque appel y soudait une zone
        et un extérieur de plus).
        """
        debit = (self.debit_renouv_m3h if debit_renouv_m3h is None
                 else debit_renouv_m3h)
        if (self.reseau_enveloppe is None and not self.ua_enveloppe_W_K
                and debit <= 0):
            return 0.0, 0.0         # rien a resoudre (zone RC pure)

        zone = FixedTemperature(t_zone_C)
        exterieur = FixedTemperature(self.t_ext_C)
        elements = []
        env = None
        renouv = None

        # --- enveloppe : un seul element R = 1/UA, ou la chaine de l'appelant
        if self.reseau_enveloppe is None:
            if self.ua_enveloppe_W_K is not None and self.ua_enveloppe_W_K > 0:
                env = Resistance(1.0 / self.ua_enveloppe_W_K)
                Heat_connect(env.port_a, zone.port)
                Heat_connect(env.port_b, exterieur.port)
                elements.append(env)
        else:
            elements.extend(self.reseau_enveloppe)
            extremites = []
            for e in self.reseau_enveloppe:
                for p in getattr(e, "ports", ()):
                    if len(p.connected) <= 1:
                        extremites.append(p)
            if extremites:
                Heat_connect(zone.port, extremites[0])
            if len(extremites) > 1:
                Heat_connect(exterieur.port, extremites[-1])

        # --- renouvellement d'air : Convection dont G = m_dot * c_p
        if debit > 0:
            m_dot = self._rho(self.t_ext_C) * debit / 3600.0
            renouv = Convection(h=m_dot * self.cp_air_J_kgK, area=1.0)
            Heat_connect(renouv.port_a, zone.port)
            Heat_connect(renouv.port_b, exterieur.port)
            elements.append(renouv)

        if not elements:
            return 0.0, 0.0

        try:
            reseau = ThermalNetwork(zone, exterieur, *elements)
            reseau.solve()
        finally:
            for imposee in (zone.port, exterieur.port):
                for voisin in list(imposee.connected):
                    if imposee in voisin.connected:
                        voisin.connected.remove(imposee)
                imposee.connected.clear()

        # Q_W d'un element : de port_a (cote zone) vers port_b (exterieur).
        p_renouv = 0.0
        if renouv is not None:
            p_renouv += renouv.Q_W or 0.0
        if self.reseau_enveloppe is None:
            p_enveloppe = 0.0
            if env is not None:
                p_enveloppe += env.Q_W or 0.0
        else:
            # Chaine de l'appelant : la perte est ce que la zone fournit au
            # reseau, moins le renouvellement. Avant la fusion, chaque element
            # ``Convection`` de la chaine etait compte comme du RENOUVELLEMENT
            # et chaque element en serie ajoutait son flux : une paroi
            # Convection + couche + Convection donnait p_env = Q et
            # p_renouv = 2 Q de trop, donc un besoin de chauffage compte
            # TROIS fois la paroi (le flux traverse les trois elements en
            # serie, et chacun etait additionne).
            p_enveloppe = (zone.Q_W or 0.0) - p_renouv
        self.pertes_enveloppe_W = p_enveloppe
        self.pertes_renouv_W = p_renouv
        return p_enveloppe, p_renouv

    def _pertes_massives_etablies(self, t_zone_C):
        """Pertes en régime établi de la paroi massive et du sol, en W."""
        p_paroi = 0.0
        p_sol = 0.0
        if self.paroi is not None:
            p_paroi = ((t_zone_C - self.t_ext_C)
                       / (self.paroi.resistance_int_K_W
                          + self.paroi.resistance_ext_K_W))
        if self.sol is not None:
            p_sol = (t_zone_C - self.sol.t_sol_C) / self.sol.resistance_K_W
        return p_paroi, p_sol

    # ------------------------------------------------------------------ #
    def besoin_chauffage(self, t_soufflage_C=None, debit_soufflage_m3h=0.0):
        """Puissance à injecter pour tenir la consigne en **régime établi**, en W.

        En régime établi, la paroi massive n'accumule plus : elle n'est
        qu'une résistance ``R_int + R_ext`` entre la zone et l'extérieur.

        **Bilan d'air.** Tout l'air du port d'entrée (``debit_soufflage_m3h``
        à ``t_soufflage_C``) traverse la zone et en ressort à la consigne :
        terme ``ṁ_souff c_p (T − T_souff)``, une seule branche R_air pour
        l'entrée ET la sortie (air extrait + infiltration). Le
        renouvellement ``debit_renouv_m3h`` est le besoin d'air extérieur
        total : la part fournie par le port en est déduite, seul le reste
        entre à ``t_ext_C`` (pas de double compte). Même bilan que
        :meth:`pas_de_temps` et :meth:`simuler_annee` : le besoin établi est
        le régime permanent de la dynamique.
        """
        self._refuser_enveloppe_orientee('besoin_chauffage')
        p_paroi, p_sol = self._pertes_massives_etablies(self.t_consigne_C)
        if t_soufflage_C is None or debit_soufflage_m3h <= 0:
            p_env, p_renouv = self.pertes(self.t_consigne_C)
            besoin = p_env + p_renouv - self.apports_internes_W
            besoin = besoin + p_paroi + p_sol
            self.pertes_enveloppe_W, self.pertes_renouv_W = p_env, p_renouv
            self._noter_massives(p_paroi, p_sol)
            self.besoin_chauffage_W = besoin
            return besoin

        part_cta = min(debit_soufflage_m3h, self.debit_renouv_m3h)
        part_ext = self.debit_renouv_m3h - part_cta
        p_env, _ = self.pertes(self.t_consigne_C)

        rho_ext = self._rho(self.t_ext_C)
        p_ext = (rho_ext * part_ext / 3600.0 * self.cp_air_J_kgK
                 * (self.t_consigne_C - self.t_ext_C))

        # TOUT l'air du port entre a t_soufflage et ressort a la consigne :
        # meme terme que pas_de_temps() et simuler_annee(). Avant le
        # 2026-11-29, la part au-dela du renouvellement etait ecartee
        # (« recyclage ») : le besoin etabli ne correspondait plus au regime
        # permanent de la dynamique, et un renouvellement nul effacait la CTA.
        rho_souffle = self._rho(t_soufflage_C)
        p_cta = (rho_souffle * debit_soufflage_m3h / 3600.0 * self.cp_air_J_kgK
                 * (self.t_consigne_C - t_soufflage_C))

        besoin = p_env + p_ext + p_cta - self.apports_internes_W
        besoin = besoin + p_paroi + p_sol
        if p_ext + p_cta < 0:
            self.avertissements.append(
                "l'air souffle a %.1f degC apporte plus que les pertes "
                "(%.0f W) : la zone serait en surchauffe, le chauffage devrait "
                "s'arreter" % (t_soufflage_C, -(p_ext + p_cta)))

        self.pertes_enveloppe_W = p_env
        self.pertes_renouv_W = p_ext + p_cta
        self._noter_massives(p_paroi, p_sol)
        self.besoin_chauffage_W = besoin
        return besoin

    def temperature_equilibre(self, t_soufflage_C=None, debit_soufflage_m3h=0.0,
                              q_chauffage_W=None, tolerance_W=1e-6,
                              iterations_max=50):
        """Température de zone en régime établi sous un appoint donné, en °C.

        C'est la question inverse de :meth:`besoin_chauffage` : à quelle
        température la zone se stabilise-t-elle si le nœud de chauffage ne
        lui fournit que ``q_chauffage_W`` (par défaut
        :attr:`appoint_chauffage_W`, l'appoint reçu par signal) ?

        Le besoin est affine en température tant que l'enveloppe est
        linéaire ; une sécante converge alors en une itération. Le résidu
        est **mesuré** ; s'il ne descend pas sous ``tolerance_W``, une
        ``RuntimeError`` est levée (pas de valeur approchée silencieuse).
        L'état de la zone (consigne, pertes, besoin, avertissements) est
        restauré à la sortie.
        """
        q = self.appoint_chauffage_W if q_chauffage_W is None else q_chauffage_W
        memo = (self.t_consigne_C, self.besoin_chauffage_W,
                self.pertes_enveloppe_W, self.pertes_renouv_W,
                self.pertes_paroi_W, self.pertes_sol_W,
                list(self.avertissements))

        def residu(t):
            self.t_consigne_C = t
            return self.besoin_chauffage(t_soufflage_C, debit_soufflage_m3h) - q

        try:
            t0 = memo[0]
            t1 = t0 - 1.0
            r0, r1 = residu(t0), residu(t1)
            for _ in range(iterations_max):
                if abs(r1) <= tolerance_W:
                    self.residu_equilibre_W = r1
                    return t1
                if r1 == r0:
                    break
                t0, t1 = t1, t1 - r1 * (t1 - t0) / (r1 - r0)
                r0, r1 = r1, residu(t1)
            raise RuntimeError(
                "temperature d'equilibre non convergee : residu %.3g W apres "
                "%d iterations" % (r1, iterations_max))
        finally:
            (self.t_consigne_C, self.besoin_chauffage_W,
             self.pertes_enveloppe_W, self.pertes_renouv_W,
             self.pertes_paroi_W, self.pertes_sol_W) = memo[:6]
            self.avertissements = memo[6]

    def debit_air_extrait_kg_s(self, debit_air_neuf_kg_s, t_zone_C=None):
        """Débit massique d'air extrait (port de sortie), en kg/s.

        Bilan de masse : air neuf = air extrait + air d'infiltration. L'air
        d'infiltration sort à la température de zone (masse volumique CoolProp
        à ``t_zone_C``, par défaut la température courante ou la consigne).
        Lève ``ValueError`` si l'infiltration dépasse l'air neuf : l'air
        manquant devrait alors entrer par ailleurs, ce que le modèle ne
        représente pas.
        """
        if self.debit_infiltration_m3h == 0:
            return debit_air_neuf_kg_s
        t = t_zone_C
        if t is None:
            t = self.t_zone_C if self.t_zone_C is not None else self.t_consigne_C
        m_inf = self._rho(t) * self.debit_infiltration_m3h / 3600.0
        if m_inf > debit_air_neuf_kg_s:
            raise ValueError(
                "infiltration (%.4f kg/s) superieure a l'air neuf (%.4f kg/s) : "
                "air neuf = air extrait + infiltration" % (m_inf,
                                                           debit_air_neuf_kg_s))
        return debit_air_neuf_kg_s - m_inf

    def _noter_massives(self, p_paroi, p_sol):
        """Range les pertes de paroi massive et de sol.

        ``pertes_enveloppe_W`` reste l'enveloppe LÉGÈRE (``UA`` ou réseau) ;
        la paroi massive a son propre poste, ``pertes_paroi_W``.
        """
        self.pertes_paroi_W = p_paroi
        self.pertes_sol_W = p_sol

    # ------------------------------------------------------------------ #
    def temperature_soufflage_thermostat(self, t_zone_C=None):
        """Température de soufflage choisie par le thermostat de la zone.

        Sous la consigne de chauffage : soufflage à la consigne de chauffage ;
        au-dessus de la consigne de froid : soufflage à la consigne de froid ;
        entre les deux : soufflage à la température de zone (neutre).
        """
        t = self.t_zone_C if t_zone_C is None else t_zone_C
        if self.t_consigne_froid_C is not None and t > self.t_consigne_froid_C:
            return self.t_consigne_froid_C
        if t < self.t_consigne_C:
            return self.t_consigne_C
        return t

    def conductance_enveloppe_legere_W_K(self):
        """Conductance de l'enveloppe légère (``UA``, ou mesurée sur le réseau)."""
        if self.ua_enveloppe_W_K is not None:
            return self.ua_enveloppe_W_K
        if self.reseau_enveloppe is None:
            return 0.0
        # chaine de l'appelant : pertes sous 1 K d'ecart, renouvellement coupe
        memo = (self.pertes_enveloppe_W, self.pertes_renouv_W)
        renouv, self.debit_renouv_m3h = self.debit_renouv_m3h, 0.0
        try:
            g, _ = self.pertes(self.t_ext_C + 1.0)
        finally:
            self.debit_renouv_m3h = renouv
            self.pertes_enveloppe_W, self.pertes_renouv_W = memo
        return g

    def conductance_air_W_K(self, debit_soufflage_m3h=0.0, t_soufflage_C=None):
        """Somme des conductances vues par le nœud d'air, en W/K.

        Ordre des termes : enveloppe légère, renouvellement, soufflage, paroi,
        sol (celui du contrôle historique, conservé pour que l'avertissement de
        pas trop grand reste identique).
        """
        rho_e = self._rho(self.t_ext_C)
        m_renouv = rho_e * self.debit_renouv_m3h / 3600.0
        g = self.conductance_enveloppe_legere_W_K() + m_renouv * self.cp_air_J_kgK
        if t_soufflage_C is not None and debit_soufflage_m3h > 0:
            g += (self._rho(t_soufflage_C) * self.cp_air_J_kgK
                  * debit_soufflage_m3h / 3600.0)
        if self.paroi is not None:
            g += 1 / self.paroi.resistance_int_K_W
        if self.sol is not None:
            g += 1 / self.sol.resistance_K_W
        return g

    def constantes_de_temps_s(self, debit_soufflage_m3h=0.0, t_soufflage_C=None):
        """``(τ_air, τ_paroi)`` en secondes ; ``τ_paroi`` vaut ``None`` sans paroi."""
        g = self.conductance_air_W_K(debit_soufflage_m3h, t_soufflage_C)
        tau_air = self.capacite_J_K / g if g > 0 else float('inf')
        tau_paroi = None
        if self.paroi is not None:
            tau_paroi = self.paroi.capacite_J_K / (
                1 / self.paroi.resistance_int_K_W
                + 1 / self.paroi.resistance_ext_K_W)
        return tau_air, tau_paroi

    # ------------------------------------------------------------------ #
    def pas_de_temps(self, dt_s, q_injecte_W=0.0, t_soufflage_C=_NON_FOURNI,
                     debit_soufflage_m3h=0.0):
        """Avance la zone de ``dt_s`` secondes ; rend la température de zone.

        * ``q_injecte_W`` : puissance injectée directement dans l'air
          (émetteur, batterie terminale…), ajoutée à l'appoint reçu par
          signal (:attr:`appoint_chauffage_W`) ;
        * ``t_soufflage_C`` / ``debit_soufflage_m3h`` : air soufflé par une
          CTA. ``t_soufflage_C = THERMOSTAT`` confie la température de
          soufflage au thermostat (:meth:`temperature_soufflage_thermostat`),
          évaluée une fois en début de pas. C'est aussi le **défaut** quand
          un débit est donné sans température (choix de ``BuildingRC``) ;
          ``None`` ignore le soufflage. Tout l'air soufflé traverse la zone
          (entrée à ``T_souff``, sortie à ``T``) ; il couvre d'abord le
          renouvellement, dont seul le reste entre à ``T_ext``.

        Intégration explicite, découpée selon ``sous_pas_s`` : en ``"auto"``,
        chaque sous-pas vaut au plus 0,1 fois la plus petite constante de
        temps ; un sous-pas supérieur au quart de ``τ_air`` est signalé.
        """
        self._refuser_enveloppe_orientee('pas_de_temps')
        if dt_s <= 0:
            raise ValueError("pas de temps nul ou negatif")
        if self.t_zone_C is None:
            raise ValueError(
                "temperature de zone inconnue : appeler initialiser() avant le "
                "premier pas")
        if self.paroi is not None and self.t_paroi_C is None:
            self.t_paroi_C = self.t_zone_C
        if t_soufflage_C is _NON_FOURNI:
            t_soufflage_C = self.SOUFFLAGE_PAR_DEFAUT

        if isinstance(t_soufflage_C, str):
            if t_soufflage_C != THERMOSTAT:
                raise ValueError(
                    "t_soufflage_C : un nombre, None ou THERMOSTAT, pas %r"
                    % t_soufflage_C)
            t_soufflage_C = self.temperature_soufflage_thermostat()
        souffle = t_soufflage_C is not None and debit_soufflage_m3h > 0
        self.t_soufflage_effective_C = t_soufflage_C
        # L'air du port couvre d'abord le renouvellement : la part couverte
        # n'entre plus a T_ext. Tout l'air du port traverse la zone (terme de
        # soufflage complet). Meme bilan que besoin_chauffage ; avant la
        # fusion, le pas de temps comptait l'air neuf deux fois.
        part_cta = (min(debit_soufflage_m3h, self.debit_renouv_m3h)
                    if souffle else 0.0)
        debit_ext = self.debit_renouv_m3h - part_cta
        q_total = q_injecte_W + self.appoint_chauffage_W
        m_souffle = 0.0
        if souffle:
            m_souffle = self._rho(t_soufflage_C) * debit_soufflage_m3h / 3600.0

        # ---- decoupage en sous-pas
        mode = self.sous_pas_s
        if mode is None:
            n = 1
        elif mode == "auto":
            tau_air, tau_paroi = self.constantes_de_temps_s(
                debit_soufflage_m3h if souffle else 0.0,
                t_soufflage_C if souffle else None)
            tau_min = min(t for t in (tau_air, tau_paroi) if t is not None)
            n = max(1, int(math.ceil(dt_s / (FRACTION_TAU_AUTO * tau_min))))
        else:
            n = max(1, int(dt_s / mode))
        dt_pas = dt_s / n

        # ---- controle de stabilite sur le sous-pas
        g = self.conductance_air_W_K(debit_soufflage_m3h if souffle else 0.0,
                                     t_soufflage_C if souffle else None)
        alerte = self.capacite_J_K / g if g > 0 else float('inf')
        if dt_pas > FRACTION_TAU_ALERTE * alerte:
            self.avertissements.append(
                "pas de temps %.0f s superieur a un quart de la constante de "
                "temps (%.0f s) : l'integration explicite devient instable, "
                "reduire le pas" % (dt_pas, alerte))

        for _ in range(n):
            self._sous_pas(dt_pas, q_total, t_soufflage_C, m_souffle, debit_ext)
        return self.t_zone_C

    def _sous_pas(self, dt, q_injecte_W, t_soufflage_C, m_souffle,
                  debit_renouv_m3h=None):
        """Un pas explicite : dérivées évaluées à l'état courant, puis mise à jour."""
        t = self.t_zone_C
        p_env, p_renouv = self.pertes(t, debit_renouv_m3h)
        flux = q_injecte_W - p_env - p_renouv + self.apports_internes_W

        gain_paroi = 0.0
        if self.paroi is not None:
            gain_paroi = (self.t_paroi_C - t) / self.paroi.resistance_int_K_W
        gain_sol = 0.0
        if self.sol is not None:
            gain_sol = (self.sol.t_sol_C - t) / self.sol.resistance_K_W
        flux = flux + gain_paroi + gain_sol

        if m_souffle > 0:
            flux += m_souffle * self.cp_air_J_kgK * (t_soufflage_C - t)

        if self.paroi is not None:
            flux_paroi = ((t - self.t_paroi_C) / self.paroi.resistance_int_K_W
                          + (self.t_ext_C - self.t_paroi_C)
                          / self.paroi.resistance_ext_K_W)
            self.t_paroi_C += self._increment(
                flux_paroi, dt, self.paroi.capacite_J_K)

        self.t_zone_C += self._increment(flux, dt, self.capacite_J_K)

        # ---- bilans a l'etat final du sous-pas (signe : sortant de la zone)
        if self.paroi is not None:
            self.pertes_paroi_W = ((self.t_paroi_C - self.t_ext_C)
                                   / self.paroi.resistance_ext_K_W)
        if self.sol is not None:
            self.pertes_sol_W = ((self.t_zone_C - self.sol.t_sol_C)
                                 / self.sol.resistance_K_W)
        self.flux_soufflage_W = 0.0
        if m_souffle > 0:
            self.flux_soufflage_W = (m_souffle * self.cp_air_J_kgK
                                     * (t_soufflage_C - self.t_zone_C))

    def initialiser(self, t_initiale_C=None, t_paroi_C=None):
        """Fixe la température de départ de la zone (et de la paroi massive).

        Sans ``t_paroi_C``, la paroi part à la température de zone.
        """
        self.t_zone_C = (self.t_consigne_C if t_initiale_C is None
                         else float(t_initiale_C))
        if self.paroi is not None:
            self.t_paroi_C = (self.t_zone_C if t_paroi_C is None
                              else float(t_paroi_C))
        return self.t_zone_C

    # ------------------------------------------------------------------ #
    def energie_stockee_J(self, t_reference_C=0.0):
        """Énergie sensible stockée dans l'air et la paroi, par rapport à ``t_reference_C``."""
        e = self.capacite_J_K * (self.t_zone_C - t_reference_C)
        if self.paroi is not None:
            e += self.paroi.capacite_J_K * (self.t_paroi_C - t_reference_C)
        return e

    # ------------------------------------------------------------------ #
    def simuler_annee(self, t_ext_horaire_C=None, t_initiale_C=None,
                      t_soufflage_C=None, debit_soufflage_m3h=0.0,
                      puissance_max_W=None, tolerance_K=0.05,
                      chauffage_actif=None, froid_actif=None,
                      jours_prechauffage=0):
        """Simulation horaire d'une année, chauffage et froid **idéaux**.

        * ``t_ext_horaire_C`` : la série (8 760 ou 8 784 valeurs) ; par défaut
          :attr:`t_ext_horaire_C`, reçue par signal d'un nœud météo ;
        * chaque heure, l'émetteur fournit la puissance constante qui ramène
          la zone à ``t_consigne_C`` en fin d'heure (zéro si elle n'en a pas
          besoin), plafonnée par ``puissance_max_W`` — par défaut l'appoint
          reçu par signal (:attr:`appoint_chauffage_W`), illimitée s'il est
          nul ; avec ``t_consigne_froid_C``, le froid fait de même au-dessus ;
        * ``t_soufflage_C`` / ``debit_soufflage_m3h`` : CTA constante, air
          neuf jusqu'à concurrence du renouvellement (règle de
          :meth:`pas_de_temps`).

        **Discrétisation exacte** heure par heure (exponentielle de matrice,
        entrées constantes sur l'heure, masse volumique de l'air neuf à la
        température extérieure de l'heure) : stable quel que soit le rapport
        entre l'heure et les constantes de temps, contrairement à Euler.
        L'enveloppe légère doit être **linéaire** (``UA`` ou chaîne de
        résistances) : une chaîne non linéaire (rayonnement) est refusée.

        Résultats dans ``besoin_annuel_chauffage_kWh``,
        ``puissance_max_chauffage_W``, ``heures_sous_consigne_h`` (heures où
        la puissance plafonnée ne suffit pas, à ``tolerance_K`` près),
        ``t_zone_min_C``… et les séries ``t_zone_horaire_C``,
        ``q_chauffage_horaire_W`` (froid négatif). Rend le besoin annuel de
        chauffage en kWh.
        """
        import numpy as np
        from scipy.linalg import expm

        if self._enveloppe_orientee():
            return self._simuler_annee_orientee(
                t_ext_horaire_C, t_initiale_C, t_soufflage_C,
                debit_soufflage_m3h, puissance_max_W, tolerance_K,
                chauffage_actif, froid_actif, jours_prechauffage)
        if (chauffage_actif is not None or froid_actif is not None
                or jours_prechauffage):
            raise NotImplementedError(
                "saisons de chauffe/froid et prechauffage : disponibles avec "
                "l'enveloppe orientee (parois, masses_internes, fenetres)")

        serie = self.t_ext_horaire_C if t_ext_horaire_C is None else t_ext_horaire_C
        if serie is None:
            raise ValueError(
                "aucune temperature exterieure horaire : relier le signal "
                "t_horaire_C d'un noeud meteo, ou passer la serie")
        serie = [float(x) for x in serie]
        if len(serie) not in (8760, 8784):
            raise ValueError(
                "serie de %d valeurs : une annee horaire en compte 8 760 "
                "(8 784 en annee bissextile)" % len(serie))

        if puissance_max_W is None:
            appoint = self.appoint_chauffage_W
            puissance_max_W = appoint if appoint > 0 else float('inf')

        # enveloppe legere : conductance mesuree sur le reseau, et lineaire
        g_env = self.conductance_enveloppe_legere_W_K()
        if self.reseau_enveloppe is not None:
            renouv, self.debit_renouv_m3h = self.debit_renouv_m3h, 0.0
            try:
                p10, _ = self.pertes(self.t_ext_C + 10.0)
            finally:
                self.debit_renouv_m3h = renouv
            if abs(p10 / 10.0 - g_env) > 1e-6 * max(abs(g_env), 1e-12):
                raise NotImplementedError(
                    "enveloppe non lineaire (rayonnement ?) : %.6g W/K sous "
                    "1 K, %.6g W/K sous 10 K ; simulation annuelle non prise "
                    "en charge" % (g_env, p10 / 10.0))

        souffle = t_soufflage_C is not None and debit_soufflage_m3h > 0
        part_cta = (min(debit_soufflage_m3h, self.debit_renouv_m3h)
                    if souffle else 0.0)
        debit_ext = self.debit_renouv_m3h - part_cta
        g_s = (self._rho(t_soufflage_C) * debit_soufflage_m3h / 3600.0
               * self.cp_air_J_kgK) if souffle else 0.0
        t_s = t_soufflage_C if souffle else 0.0
        g_sol = 1 / self.sol.resistance_K_W if self.sol is not None else 0.0
        t_sol = self.sol.t_sol_C if self.sol is not None else 0.0
        c_a = self.capacite_J_K
        n = 2 if self.paroi is not None else 1
        g_i = g_e = c_p = None
        if n == 2:
            g_i = 1 / self.paroi.resistance_int_K_W
            g_e = 1 / self.paroi.resistance_ext_K_W
            c_p = self.paroi.capacite_J_K

        t_a = self.t_consigne_C if t_initiale_C is None else float(t_initiale_C)
        x = np.zeros(n)
        x[0] = t_a
        if n == 2:      # paroi a l'equilibre entre la zone et la 1re heure
            x[1] = (g_i * t_a + g_e * serie[0]) / (g_i + g_e)

        dt = 3600.0
        t_froid = self.t_consigne_froid_C
        t_zone, q_h = [], []
        cache = {}
        for t_e in serie:
            g_ren = self._rho(t_e) * debit_ext / 3600.0 * self.cp_air_J_kgK
            if g_ren not in cache:
                # x' = A x + b q + I f : bloc augmente [[A, b, I], [0, 0, 0]]
                m = np.zeros((2 * n + 1, 2 * n + 1))
                m[0, 0] = -(g_env + g_ren + g_s + g_sol) / c_a
                if n == 2:
                    m[0, 0] -= g_i / c_a
                    m[0, 1] = g_i / c_a
                    m[1, 0] = g_i / c_p
                    m[1, 1] = -(g_i + g_e) / c_p
                m[0, n] = 1.0 / c_a
                m[:n, n + 1:] = np.eye(n)
                e = expm(m * dt)
                cache[g_ren] = (e[:n, :n], e[:n, n], e[:n, n + 1:])
            phi, gam_q, gam_f = cache[g_ren]
            forcage = np.zeros(n)
            forcage[0] = ((g_env + g_ren) * t_e + g_s * t_s + g_sol * t_sol
                          + self.apports_internes_W) / c_a
            if n == 2:
                forcage[1] = g_e * t_e / c_p
            libre = phi @ x + gam_f @ forcage
            q = 0.0
            if libre[0] < self.t_consigne_C:
                q = min((self.t_consigne_C - libre[0]) / gam_q[0],
                        puissance_max_W)
            elif t_froid is not None and libre[0] > t_froid:
                q = (t_froid - libre[0]) / gam_q[0]
            x = libre + gam_q * q
            t_zone.append(float(x[0]))
            q_h.append(float(q))

        self.t_zone_C = t_zone[-1]
        if n == 2:
            self.t_paroi_C = float(x[1])
        return self._ranger_resultats_annuels(t_zone, q_h, tolerance_K)

    def _ranger_resultats_annuels(self, t_zone, q_h, tolerance_K,
                                  chauffage_actif=None, froid_actif=None):
        """Synthese d'une simulation horaire ; les heures hors saison ne sont
        pas comptees « sous consigne » ni « au-dessus »."""
        t_froid = self.t_consigne_froid_C
        n_h = len(t_zone)
        chauffe = [True] * n_h if chauffage_actif is None else chauffage_actif
        refroidit = [True] * n_h if froid_actif is None else froid_actif
        self.t_zone_horaire_C = t_zone
        self.q_chauffage_horaire_W = q_h
        self.t_zone_C = t_zone[-1]
        chaud = [q for q in q_h if q > 0]
        froid = [-q for q in q_h if q < 0]
        self.besoin_annuel_chauffage_kWh = sum(chaud) / 1000.0
        self.besoin_annuel_froid_kWh = sum(froid) / 1000.0
        self.puissance_max_chauffage_W = max(chaud) if chaud else 0.0
        self.puissance_max_froid_W = max(froid) if froid else 0.0
        self.heures_sous_consigne_h = float(sum(
            1 for t, a in zip(t_zone, chauffe)
            if a and t < self.t_consigne_C - tolerance_K))
        self.heures_au_dessus_consigne_froid_h = float(sum(
            1 for t, a in zip(t_zone, refroidit)
            if a and t_froid is not None and t > t_froid + tolerance_K))
        self.t_zone_min_C = min(t_zone)
        self.t_zone_max_C = max(t_zone)
        return self.besoin_annuel_chauffage_kWh

    # ------------------------------------------------------------------ #
    # Enveloppe orientee
    # ------------------------------------------------------------------ #
    def _enveloppe_orientee(self):
        return bool(self.parois or self.masses_internes or self.fenetres)

    def _refuser_enveloppe_orientee(self, methode):
        if self._enveloppe_orientee():
            raise NotImplementedError(
                "%s ne prend pas encore en charge l'enveloppe orientee "
                "(parois, masses_internes, fenetres) : utiliser "
                "simuler_annee()" % methode)

    def _orientations(self):
        cles = [(p.azimut_deg, p.inclinaison_deg)
                for p in (self.parois or []) if p.absorptance > 0]
        cles += [(f.azimut_deg, f.inclinaison_deg)
                 for f in (self.fenetres or []) if f.facteur_g > 0]
        return sorted(set(cles))

    def calculer_ensoleillement(self, meteo, latitude, longitude, altitude,
                                albedo, decalage_position_min=None,
                                modele_ciel=None):
        """Ensoleillement de chaque orientation de l'enveloppe, par
        ``PV.ProductionElectriquePV.SolarSystem.calculer_irradiance``.

        ``meteo`` : colonnes ``ghi``, ``dni``, ``dhi``, ``temp_air`` (et
        ``ghi_infrared`` pour le rayonnement vers le ciel).

        TROIS DONNÉES SANS DÉFAUT : ``albedo`` ; ``decalage_position_min``,
        minutes entre l'horodatage de la météo et l'instant où placer le
        soleil (30 pour un EPW lu par ``pvlib.iotools.read_epw`` : avec 0, le
        total d'été des façades ouest est inférieur de 10 à 18 % à celui
        d'EnergyPlus) ; ``modele_ciel`` (``'perez'``, le plus proche
        d'EnergyPlus, ``'haydavies'`` ou ``'isotropic'``). Pose aussi ``t_ext_horaire_C`` : temperature et rayonnement
        viennent ainsi de la MEME meteo.
        """
        from PV.ProductionElectriquePV import SolarSystem

        if albedo is None:
            raise ValueError("albedo du sol requis (donnee du site)")
        if decalage_position_min is None or modele_ciel is None:
            raise ValueError(
                "decalage_position_min et modele_ciel a declarer (EPW lu par "
                "pvlib : 30 min ; ciel 'perez' le plus proche d'EnergyPlus)")
        ensoleillement = {}
        for azimut, inclinaison in self._orientations():
            plan = SolarSystem(latitude, longitude, 'zone', altitude,
                               str(meteo.index.tz), azimut, inclinaison)
            plan.albedo = albedo
            plan.modele_ciel = modele_ciel
            plan.decalage_position_min = decalage_position_min
            plan.weather = meteo
            irradiance = pd.DataFrame(plan.calculer_irradiance()).fillna(0.0)
            irradiance['aoi'] = plan.aoi
            ensoleillement[(azimut, inclinaison)] = irradiance
        self.ensoleillement = ensoleillement
        self.infrarouge_ciel_W_m2 = (
            meteo['ghi_infrared'].to_numpy(dtype=float)
            if 'ghi_infrared' in meteo.columns else None)
        self.t_ext_horaire_C = meteo['temp_air'].astype(float).tolist()
        return ensoleillement

    def _plan_solaire(self, element, n_heures):
        cle = (element.azimut_deg, element.inclinaison_deg)
        if not self.ensoleillement or cle not in self.ensoleillement:
            raise ValueError(
                "ensoleillement absent pour l'orientation (azimut %g, "
                "inclinaison %g) : appeler calculer_ensoleillement()" % cle)
        plan = self.ensoleillement[cle]
        if len(plan) != n_heures:
            raise ValueError("ensoleillement de %d heures pour une serie de %d"
                             % (len(plan), n_heures))
        return plan

    def _solaire_transmis_W(self, fenetre, n_heures):
        import numpy as np

        if not fenetre.facteur_g:
            return np.zeros(n_heures)
        plan = self._plan_solaire(fenetre, n_heures)
        if fenetre.modificateur_angle is None:
            efficace = plan['poa_global'].to_numpy(dtype=float)
        else:
            import pvlib

            modele = fenetre.modificateur_angle
            aoi = plan['aoi'].to_numpy(dtype=float)
            if isinstance(modele, str):
                direct = np.nan_to_num(np.asarray(
                    getattr(pvlib.iam, modele)(aoi), dtype=float))
                diffus = pvlib.iam.marion_diffuse(modele,
                                                  fenetre.inclinaison_deg)
            else:
                angles, facteurs = modele

                def table(a):
                    return np.interp(np.abs(a), list(angles) + [90.0],
                                     list(facteurs) + [0.0])

                direct = np.where(np.abs(aoi) < 90, table(aoi), 0.0)
                diffus = {r: pvlib.iam.marion_integrate(
                    table, fenetre.inclinaison_deg, r)
                    for r in ('sky', 'ground')}
            efficace = (plan['poa_direct'].to_numpy(dtype=float) * direct
                        + plan['poa_sky_diffuse'].to_numpy(dtype=float)
                        * float(diffus['sky'])
                        + plan['poa_ground_diffuse'].to_numpy(dtype=float)
                        * float(np.nan_to_num(diffus['ground'])))
        coefficient = (fenetre.facteur_g if fenetre.transmission_solaire is None
                       else fenetre.transmission_solaire)
        return (coefficient * fenetre.surface_m2
                * (1 - fenetre.fraction_cadre) * fenetre.facteur_masque
                * efficace)

    @staticmethod
    def _surface_captante_m2(fenetre):
        return (fenetre.surface_m2 * (1 - fenetre.fraction_cadre)
                * fenetre.facteur_masque)

    def _solaire_direct_transmis_W(self, fenetre, n_heures):
        """Part DIRECTE (faisceau) de :meth:`_solaire_transmis_W`."""
        plan = self._plan_solaire(fenetre, n_heures)
        direct = plan['poa_direct'].to_numpy(dtype=float)
        modificateur = self._fonction_angle(fenetre)
        if modificateur is not None:
            direct = direct * modificateur(plan['aoi'].to_numpy(dtype=float))
        coefficient = (fenetre.facteur_g if fenetre.transmission_solaire is None
                       else fenetre.transmission_solaire)
        return coefficient * self._surface_captante_m2(fenetre) * direct

    @staticmethod
    def _fonction_angle(fenetre):
        """Modificateur d'angle en fonction de l'angle en degres, ou None."""
        import numpy as np

        modele = fenetre.modificateur_angle
        if modele is None:
            return None
        if isinstance(modele, str):
            import pvlib

            return lambda a: np.nan_to_num(np.asarray(
                getattr(pvlib.iam, modele)(a), dtype=float))
        angles, facteurs = modele
        return lambda a: np.where(
            np.abs(a) < 90,
            np.interp(np.abs(a), list(angles) + [90.0], list(facteurs) + [0.0]),
            0.0)

    def _reseau_orientee(self, serie, g_soufflage_W_K):
        """Assemble le reseau RC et ses entrees horaires.

        Rend ``(reseau, entrees, noeuds)`` : ``entrees[h, e]`` est l'entree
        ``e`` a l'heure ``h`` ; la conductance de renouvellement (variable avec
        la masse volumique) est ajoutee a part.
        """
        import numpy as np

        n_h = len(serie)
        parois = self.parois or []
        masses = self.masses_internes or []
        fenetres = self.fenetres or []
        colonnes = [np.asarray(serie, dtype=float),               # 0 T_ext
                    np.full(n_h, self.sol.t_sol_C if self.sol else 0.0),  # 1
                    np.zeros(n_h),                                # 2 T_souff
                    np.zeros(n_h),                                # 3 solaire
                    np.full(n_h, float(self.apports_internes_W))]  # 4

        def entree(valeurs):
            colonnes.append(np.asarray(valeurs, dtype=float))
            return len(colonnes) - 1

        t_ciel = None
        if self.infrarouge_ciel_W_m2 is not None:
            t_ciel = temperature_ciel_C(self.infrarouge_ciel_W_m2)
            if len(t_ciel) != n_h:
                raise ValueError("rayonnement du ciel : serie de longueur "
                                 "differente")

        r = ReseauRC(0)
        air = r.noeud(self.capacite_J_K)
        radiant = r.noeud() if self.h_rad_int_W_m2K > 0 else None
        faces_opaques = []                                   # (noeud, aire)
        faces_solaires = []                     # (noeud, part ou None)
        faces_plancher = []                                  # (noeud, aire)
        convection = self.convection_exterieure
        variables = []                   # surfaces a echange exterieur horaire
        if convection is not None and len(convection.pluie) != n_h:
            raise ValueError("convection exterieure : series de %d valeurs pour"
                             " %d heures" % (len(convection.pluie), n_h))

        def surface_variable(noeud, surface, aire, absorptance, resistance):
            """Declare une face exterieure dont l'echange change chaque heure.
            ``resistance`` : entre le noeud et la face exterieure (m2.K/W)."""
            if surface.rugosite is None or surface.hauteur_centre_m is None:
                raise ValueError(
                    "convection exterieure : rugosite et hauteur_centre_m a "
                    "declarer sur chaque surface exposee")
            irradiance = 0.0
            if absorptance > 0:
                irradiance = self._plan_solaire(
                    surface, n_h)['poa_global'].to_numpy()
            # flux solaire et ciel, en W/m2 (he = 1 : ecart = flux)
            flux = temperature_equivalente(
                colonnes[0], 1.0, absorptance, irradiance, surface.emissivite,
                surface.inclinaison_deg, t_ciel) - colonnes[0]
            variables.append(dict(
                noeud=noeud, entree=entree(np.zeros(n_h)), aire=aire,
                resistance=resistance, flux=np.broadcast_to(flux, (n_h,)),
                vitesse=vitesse_locale(convection.vitesse_vent_m_s,
                                       surface.hauteur_centre_m,
                                       convection.terrain),
                rugosite=surface.rugosite, azimut=surface.azimut_deg,
                inclinaison=surface.inclinaison_deg))

        def face_interieure(noeud, aire, h_conv):
            r.lien(noeud, air, h_conv * aire)
            if radiant is not None:
                r.lien(noeud, radiant, self.h_rad_int_W_m2K * aire)

        def couches(depart, element):
            """Chaine RC depuis la face exterieure ; rend la face interieure."""
            aire = element.mur.A
            resistances, capacites = chaine_rc(element)
            courant = depart
            for i, resistance in enumerate(resistances):
                suivant = (r.noeud(capacites[i] * aire)
                           if i < len(capacites) else r.noeud())
                # une resistance nulle (bord de reduction) reste un lien fort
                r.lien(courant, suivant, aire / max(resistance, 1e-9))
                courant = suivant
            return courant

        for p in parois:
            aire = p.mur.A
            if convection is not None and p.temperature_imposee_C is None:
                exterieur = r.noeud()
                surface_variable(exterieur, p, aire, p.absorptance, 0.0)
                interieur = couches(exterieur, p)
                face_interieure(interieur, aire, p.mur.hi)
                faces_opaques.append((interieur, aire))
                faces_solaires.append((interieur, p.part_solaire))
                if p.plancher:
                    faces_plancher.append((interieur, aire))
                continue
            irradiance = 0.0
            if p.absorptance > 0:
                irradiance = self._plan_solaire(p, n_h)['poa_global'].to_numpy()
            t_eq = temperature_equivalente(
                colonnes[0], p.mur.he, p.absorptance, irradiance,
                p.emissivite, p.inclinaison_deg, t_ciel)
            if p.temperature_imposee_C is not None:
                t_eq = np.full(n_h, float(p.temperature_imposee_C))
            exterieur = r.noeud()
            r.borne(exterieur, entree(t_eq), p.mur.he * aire)
            interieur = couches(exterieur, p)
            face_interieure(interieur, aire, p.mur.hi)
            faces_opaques.append((interieur, aire))
            faces_solaires.append((interieur, p.part_solaire))
            if p.plancher:
                faces_plancher.append((interieur, aire))

        for m in masses:
            aire = m.mur.A
            arriere = r.noeud()
            avant = couches(arriere, m)
            face_interieure(avant, aire, m.mur.hi)
            faces_opaques.append((avant, aire))
            if m.plancher:
                faces_plancher.append((avant, aire))
            faces = [avant]
            if m.deux_faces:
                face_interieure(arriere, aire, m.mur.he)
                faces_opaques.append((arriere, aire))
                faces.append(arriere)
            for noeud in faces:
                faces_solaires.append(
                    (noeud, None if m.part_solaire is None
                     else m.part_solaire / len(faces)))

        transmis = np.zeros(n_h)
        direct = np.zeros(n_h)
        verre_air = np.zeros(n_h)       # chaleur du verre restituee a l'air
        verre_ray = np.zeros(n_h)       # ... et par infrarouge aux faces
        retour_m2 = 0.0                 # surface equivalente qui laisse ressortir
        alpha = self.absorptance_solaire_interieure
        for f in fenetres:
            if f.surface_m2 == 0:
                continue
            transmis += self._solaire_transmis_W(f, n_h)
            if alpha is not None and f.facteur_g:
                direct += self._solaire_direct_transmis_W(f, n_h)
                tau = (f.facteur_g if f.transmission_solaire is None
                       else f.transmission_solaire)
                angle = self._fonction_angle(f)
                if angle is not None:
                    tau = tau * moyenne_hemispherique(angle)
                retour_m2 += tau * f.surface_m2 * (1 - f.fraction_cadre)
            if f.transmission_solaire is not None and f.facteur_g:
                rendu = ((f.facteur_g - f.transmission_solaire)
                         * self._surface_captante_m2(f)
                         * self._plan_solaire(f, n_h)['poa_global'].to_numpy(
                             dtype=float))
                if self.h_rad_int_W_m2K > 0 and f.h_int_conv_W_m2K is not None:
                    part_air = f.h_int_conv_W_m2K / (
                        f.h_int_conv_W_m2K + self.h_rad_int_W_m2K)
                else:
                    part_air = 1.0
                verre_air += part_air * rendu
                verre_ray += (1 - part_air) * rendu
            if convection is not None:
                if f.h_int_conv_W_m2K is None:
                    raise ValueError(
                        "convection exterieure : h_int_conv_W_m2K a declarer "
                        "sur les fenetres")
                vitre = r.noeud()
                surface_variable(vitre, f, f.surface_m2, 0.0,
                                 resistance_vitrage_nu(f.u_W_m2K))
                face_interieure(vitre, f.surface_m2, f.h_int_conv_W_m2K)
                continue
            if f.emissivite:
                t_eq = temperature_equivalente(
                    colonnes[0], f.h_ext_W_m2K, emissivite=f.emissivite,
                    inclinaison_deg=f.inclinaison_deg, t_ciel_C=t_ciel)
                e_f = entree(t_eq)
            else:
                e_f = 0
            if f.h_int_conv_W_m2K is None:
                r.borne(air, e_f, f.ua_W_K)
                continue
            h_int = f.h_int_conv_W_m2K + self.h_rad_int_W_m2K
            reste = 1 / f.u_W_m2K - 1 / h_int
            if not reste > 0:
                raise ValueError(
                    "fenetre : U = %g incompatible avec l'echange interieur "
                    "%g W/m2.K" % (f.u_W_m2K, h_int))
            vitre = r.noeud()
            r.borne(vitre, e_f, f.surface_m2 / reste)
            face_interieure(vitre, f.surface_m2, f.h_int_conv_W_m2K)
        colonnes[3] = transmis
        self.q_solaire_transmis_horaire_W = transmis.tolist()
        if verre_air.any():
            r.flux(air, entree(verre_air), 1.0)
        if verre_ray.any():
            r.flux(radiant, entree(verre_ray), 1.0)

        # ---- sources : part convective a l'air, part radiative aux faces
        aire_totale = sum(a for _, a in faces_opaques)

        def repartir(indice, part_air):
            r.flux(air, indice, part_air)
            if part_air < 1:
                if not aire_totale:
                    raise ValueError(
                        "part radiative sans face opaque pour la recevoir")
                for noeud, aire in faces_opaques:
                    r.flux(noeud, indice, (1 - part_air) * aire / aire_totale)

        parts = [p for _, p in faces_solaires if p is not None]
        if transmis.any() and alpha is not None:
            aire_opaque = sum(a for _, a in faces_opaques)
            if not aire_opaque:
                raise ValueError("aucune face opaque pour absorber le solaire")
            total_m2 = alpha * aire_opaque + retour_m2
            aire_plancher = sum(a for _, a in faces_plancher)
            # sans plancher declare, le direct se repartit comme le diffus
            au_sol = direct if aire_plancher else np.zeros(n_h)
            if aire_plancher:
                e_sol = entree(alpha * au_sol)
                for noeud, aire in faces_plancher:
                    r.flux(noeud, e_sol, aire / aire_plancher)
            e_diffus = entree(transmis - au_sol + (1 - alpha) * au_sol)
            for noeud, aire in faces_opaques:
                r.flux(noeud, e_diffus, alpha * aire / total_m2)
        elif transmis.any() and parts:
            part = self.fraction_convective_solaire or 0.0
            if min(parts) < 0 or not 0 <= part <= 1 \
                    or sum(parts) + part > 1 + 1e-9:
                raise ValueError(
                    "parts solaires negatives ou de somme superieure a 1")
            r.flux(air, 3, part)
            for noeud, p_face in faces_solaires:
                if p_face:
                    r.flux(noeud, 3, p_face)
        elif transmis.any():
            part = self.fraction_convective_solaire
            if part is None or not 0 <= part <= 1:
                raise ValueError(
                    "fraction_convective_solaire (dans [0 ; 1]) a declarer : "
                    "part du solaire transmis qui va directement a l'air")
            repartir(3, part)
        repartir(4, 1 - self.fraction_radiative_apports)

        # ---- termes herites de la zone : enveloppe legere, paroi, sol, CTA
        g_env = self.conductance_enveloppe_legere_W_K()
        if g_env:
            r.borne(air, 0, g_env)
        if self.paroi is not None:
            mur = r.noeud(self.paroi.capacite_J_K)
            r.borne(mur, 0, 1 / self.paroi.resistance_ext_K_W)
            r.lien(mur, air, 1 / self.paroi.resistance_int_K_W)
        if self.sol is not None:
            r.borne(air, 1, 1 / self.sol.resistance_K_W)
        if g_soufflage_W_K:
            r.borne(air, 2, g_soufflage_W_K)
        r.nb_entrees = len(colonnes)
        r.surfaces_variables = variables
        return r, np.column_stack(colonnes), air

    def _simuler_annee_orientee(self, t_ext_horaire_C, t_initiale_C,
                                t_soufflage_C, debit_soufflage_m3h,
                                puissance_max_W, tolerance_K,
                                chauffage_actif, froid_actif,
                                jours_prechauffage):
        """:meth:`simuler_annee` avec l'enveloppe orientee : meme principe
        (discretisation exacte, entrees constantes sur l'heure, puissance
        constante qui ramene l'AIR a la consigne en fin d'heure)."""
        import numpy as np
        from scipy.linalg import expm

        if self.reseau_enveloppe is not None:
            raise NotImplementedError(
                "reseau_enveloppe et enveloppe orientee : non combines")
        serie = self.t_ext_horaire_C if t_ext_horaire_C is None else t_ext_horaire_C
        if serie is None:
            raise ValueError("aucune temperature exterieure horaire")
        serie = [float(x) for x in serie]
        if len(serie) not in (8760, 8784):
            raise ValueError("serie de %d valeurs : une annee horaire en compte "
                             "8 760 (8 784 en annee bissextile)" % len(serie))
        n_h = len(serie)

        def saison(valeurs, nom):
            if valeurs is None:
                return [True] * n_h
            valeurs = [bool(v) for v in valeurs]
            if len(valeurs) != n_h:
                raise ValueError("%s : %d valeurs pour %d heures"
                                 % (nom, len(valeurs), n_h))
            return valeurs

        chauffe = saison(chauffage_actif, 'chauffage_actif')
        refroidit = saison(froid_actif, 'froid_actif')
        if puissance_max_W is None:
            appoint = self.appoint_chauffage_W
            puissance_max_W = appoint if appoint > 0 else float('inf')

        souffle = t_soufflage_C is not None and debit_soufflage_m3h > 0
        part_cta = (min(debit_soufflage_m3h, self.debit_renouv_m3h)
                    if souffle else 0.0)
        debit_ext = self.debit_renouv_m3h - part_cta
        g_s = (self._rho(t_soufflage_C) * debit_soufflage_m3h / 3600.0
               * self.cp_air_J_kgK) if souffle else 0.0
        reseau, u, air = self._reseau_orientee(serie, g_s)
        if souffle:
            u[:, 2] = t_soufflage_C
        variables = reseau.surfaces_variables
        if variables:
            capacitifs, sans_masse, assembler = reseau.assembleur_variable(
                [(v['noeud'], v['entree']) for v in variables])
            rang_z = [sans_masse.index(v['noeud']) for v in variables]
        else:
            s, f, capacitifs = reseau.matrices()
        c = np.array([reseau.capacites[i] for i in capacitifs])
        i_air = capacitifs.index(air)
        n = len(c)

        cache = {}

        def discretiser(s, g_ren, duree_s=3600.0):
            a = -s.copy()
            a[i_air, i_air] -= g_ren
            a = a / c[:, None]
            phi = expm(a * duree_s)
            # x(t+h) = phi x + A^-1 (phi - I) forcage
            gamma = np.linalg.solve(a, phi - np.eye(n))
            return phi, gamma, gamma[:, i_air] / c[i_air]

        def matrices_horaires(g_ren):
            if g_ren not in cache:
                cache[g_ren] = discretiser(s, g_ren)
            return cache[g_ren]

        t_surfaces = [None] * len(variables)

        def echanges_exterieurs(h, pluie):
            """Conductances et temperatures equivalentes de l'heure ``h``,
            surfaces mouillees a la fraction ``pluie``."""
            convection = self.convection_exterieure
            conductances = np.empty(len(variables))
            films = []
            for k, v in enumerate(variables):
                t_surface = serie[h] if t_surfaces[k] is None else t_surfaces[k]
                h_conv, t_conv = convection.echange(
                    h, serie[h], t_surface, v['vitesse'][h], v['rugosite'],
                    v['azimut'], v['inclinaison'], pluie=pluie)
                he = h_conv + convection.h_rad_ext_W_m2K
                if not he > 0:
                    raise ValueError("convection exterieure : echange nul")
                t_eq = (h_conv * t_conv + convection.h_rad_ext_W_m2K * serie[h]
                        + v['flux'][h]) / he
                u[h, v['entree']] = t_eq
                conductances[k] = v['aire'] / (v['resistance'] + 1.0 / he)
                films.append((t_eq, he))
            return conductances, films

        t_a = self.t_consigne_C if t_initiale_C is None else float(t_initiale_C)
        x = np.full(n, t_a)
        t_froid = self.t_consigne_froid_C
        rangs = (list(range(n_h - 24 * int(jours_prechauffage), n_h))
                 + list(range(n_h)))
        debut = len(rangs) - n_h
        t_zone, q_h = [], []
        for position, h in enumerate(rangs):
            g_ren = (self._rho(serie[h]) * debit_ext / 3600.0
                     * self.cp_air_J_kgK)
            # une heure en partie pluvieuse compte deux sous-pas, sec puis
            # mouille (ConvectionDOE2.regimes) ; toute autre, un seul
            regimes = (self.convection_exterieure.regimes(h) if variables
                       else [(1.0, None)])
            for rang, (part_h, pluie) in enumerate(regimes):
                if variables:
                    conductances, films_r = echanges_exterieurs(h, pluie)
                    s, f, zx_r, zu_r = assembler(conductances)
                    phi, gamma, gam_r = discretiser(s, g_ren, 3600.0 * part_h)
                else:
                    phi, gamma, gam_r = matrices_horaires(g_ren)
                forcage = f @ u[h]
                forcage[i_air] += g_ren * serie[h]
                if rang == 0:
                    libre = phi @ x + gamma @ (forcage / c)
                    gam_q = gam_r
                    if variables:
                        films, zx, zu, u_face = films_r, zx_r, zu_r, u[h].copy()
                        libre_face, gam_face = libre, gam_q
                else:               # puissance constante sur toute l'heure
                    libre = phi @ libre + gamma @ (forcage / c)
                    gam_q = phi @ gam_q + gam_r
            q = 0.0
            if chauffe[h] and libre[i_air] < self.t_consigne_C:
                q = min((self.t_consigne_C - libre[i_air]) / gam_q[i_air],
                        puissance_max_W)
            elif (refroidit[h] and t_froid is not None
                  and libre[i_air] > t_froid):
                q = (t_froid - libre[i_air]) / gam_q[i_air]
            x = libre + gam_q * q
            if variables:
                # temperature de la face exterieure, pour l'heure suivante
                # (fin du regime sec s'il y en a deux : seul son coefficient
                # depend de la temperature de surface)
                z = zu @ u_face - zx @ (libre_face + gam_face * q)
                for k, v in enumerate(variables):
                    t_eq, he = films[k]
                    part = (1.0 / he) / (v['resistance'] + 1.0 / he)
                    t_surfaces[k] = float(t_eq + (z[rang_z[k]] - t_eq) * part)
            if position >= debut:
                t_zone.append(float(x[i_air]))
                q_h.append(float(q))
        return self._ranger_resultats_annuels(t_zone, q_h, tolerance_K,
                                              chauffe, refroidit)



# =========================================================================== #
# API historique « Object »
# =========================================================================== #
# ``Object`` : API historique de ``BuildingRC`` (attributs à la française).
#
# C'était tout le module ``AHU.Building.BuildingRC`` : un RC à deux capacités (air +
# mur massif), une dalle sur sol à température fixe et un thermostat qui règle
# la température de soufflage d'une CTA. Depuis la fusion du 2026-11-29, les
# équations sont celles de :class:`BuildingRC` ci-dessus (:class:`ParoiMassive`,
# :class:`Sol`, :meth:`BuildingRC.pas_de_temps`).
#
# Cette classe garde l'API d'origine — attributs publics, valeurs par défaut,
# ``history``, ``df`` à neuf lignes, ``get_energy_status()`` — et rend les
# mêmes résultats **au bit près** (24 cas figés avant la fusion, et les valeurs
# publiées de ``test/HeatTransfer/test_Building_RC*.py``).
#
# Renforcé à la fusion avec les idées de l'ancien ``VolumeBatiment`` — attributs
# **facultatifs**, neutres par défaut (à zéro, résultats inchangés au bit près) :
#
# * ``apports_internes`` [W] : occupants, éclairage, équipements ;
# * ``debit_renouvellement`` [m³/h] : infiltrations et air neuf hors CTA,
#   entrant à ``T_ext`` (le soufflage CTA reste ``debit_soufflage``) ;
# * ``UA_leger`` [W/K] ou ``reseau_enveloppe`` : parois **légères** sans masse
#   (vitrages, menuiseries, ponts thermiques), en parallèle du mur massif — un
#   ``UA`` global ou une chaîne d'éléments ``HeatTransfer.ThermalNetwork`` ;
# * ``Q_chauffage`` [W] : puissance injectée directement dans l'air
#   (émetteurs) ;
# * :meth:`besoin_chauffage` : puissance pour tenir ``T_consigne_chaud`` en
#   régime établi ; :meth:`constantes_de_temps` : τ de l'air et du mur.
#
# Les bilans correspondants (``Q_renouv``, ``Q_env_leger``, ``Q_apports``,
# ``Q_chauffage``) sont dans ``history`` et ``get_energy_status()`` ; ils
# n'entrent dans ``df`` que si l'option est active (le tableau garde sinon ses
# neuf lignes). ``Q_total`` somme les **échanges** de la zone (ventilation,
# mur, sol, renouvellement, parois légères), pas les apports ni le chauffage.
#
# Réserves héritées, conservées telles quelles pour ne rien déplacer :
#
# * les valeurs par défaut (mur béton de 20 cm, ``h_int = 7,7``, ``h_ext = 25``,
#   ``h_sol = 5,9`` W/m²K, sol à 18 °C) sont celles d'un **scénario**, pas des
#   valeurs sourcées ; la classe ``BuildingRC`` n'a, elle, aucun matériau par défaut ;
# * une erreur de calcul est **imprimée** et l'état reste inchangé (le moteur,
#   lui, lève une exception explicite) ;
# * masse volumique de l'air fixe (``rho_air``), y compris pour le
#   renouvellement : la classe ``BuildingRC`` prend CoolProp par défaut.


class _ZoneRCHistorique(BuildingRC):
    """Moteur avec la mise à jour d'origine de ``Object`` (``flux / C · dt``),
    qui diffère au dernier bit de ``flux · dt / C`` : résultats au bit près."""

    def _increment(self, flux_W, dt_s, capacite_J_K):
        return flux_W / capacite_J_K * dt_s


class Object:
    """Façade historique : attributs « à plat » (mur massif, sol, air,
    ventilation par soufflage) traduits à chaque pas en un moteur
    ``BuildingRC`` (``to_zone``) ; les valeurs par défaut sont celles d'un
    scénario, pas des valeurs sourcées (voir le commentaire ci-dessus).

    VALIDATION
    ----------
    Çengel & Ghajar, *Heat and Mass Transfer* 5e éd. (2015), Example 3-2
    p. 150-151 (``cengel_2015``) : vitre simple 1,2 m², 8 mm, k = 0,78 W/m·K,
    h = 10 / 40 W/m²·K, 20 °C dedans, -10 °C dehors -> 266 W, surface
    intérieure -2,2 °C. Rejoué en « mur » de la façade (A_env 1,2 m²,
    e_mur 8 mm, λ 0,78, h_int 10, h_ext 40), chauffage imposé à 266 W,
    simulé jusqu'au régime établi :

    * zone 19,99 °C pour 20 ; déperdition 266,06 W pour 266 ;
    * surface intérieure -2,18 °C pour -2,2 ;
    * R_int + R_ext du mur 0,11271 K/W pour 0,11278 (arrondis du livre).

    Test : test/Building/test_buildingrc_object_cengel_3_2.py. Pas de scène :
    le nœud 995 emploie ``BuildingRC`` directement, pas cette façade.
    """
    INTERFACE = {'titre': 'Bâtiment monozone RC (air + enveloppe)', 'entrees': [], 'sorties': [], 'parametres': [{'k': 'V_int', 'l': 'Volume intérieur', 'u': 'm³', 'defaut': 1000.0}, {'k': 'A_env', 'l': 'Surface des murs', 'u': 'm²', 'defaut': 800.0}, {'k': 'A_sol', 'l': 'Surface du sol', 'u': 'm²', 'defaut': 200.0}, {'k': 'e_mur', 'l': 'Épaisseur des murs', 'u': 'm', 'defaut': 0.2}, {'k': 'lambda_mur', 'l': 'Conductivité thermique des murs', 'u': 'W/(m·K)', 'defaut': 1.7}, {'k': 'rho_mur', 'l': 'Masse volumique des murs', 'u': 'kg/m³', 'defaut': 2300}, {'k': 'cp_mur', 'l': 'Capacité thermique massique des murs', 'u': 'J/(kg·K)', 'defaut': 880}, {'k': 'T_ext', 'l': 'Température extérieure', 'u': '°C', 'defaut': 5.0}, {'k': 'T_sol', 'l': 'Température du sol', 'u': '°C', 'defaut': 18}, {'k': 'T_consigne_chaud', 'l': 'Consigne de chauffage', 'u': '°C', 'defaut': 19.0}, {'k': 'T_consigne_froid', 'l': 'Consigne de rafraîchissement', 'u': '°C', 'defaut': 25.0}, {'k': 'debit_soufflage', 'l': 'Débit de soufflage', 'u': 'm³/h', 'defaut': 0.0}, {'k': 'apports_internes', 'l': 'Apports internes', 'u': 'W', 'defaut': 0.0}, {'k': 'debit_renouvellement', 'l': 'Infiltrations et air neuf hors CTA', 'u': 'm³/h', 'defaut': 0.0}, {'k': 'A_fenetre', 'l': 'Surface vitrée', 'u': 'm²', 'defaut': 0.0}, {'k': 'U_fenetre', 'l': 'Coefficient U des fenêtres', 'u': 'W/(m²·K)', 'defaut': None}], 'choix': [], 'resultats': [{'k': 'T_int', 'l': 'Température intérieure', 'u': '°C'}, {'k': 'T_mur', 'l': 'Température de l’enveloppe', 'u': '°C'}, {'k': 'Q_dep', 'l': 'Déperditions par les murs', 'u': 'W'}, {'k': 'Q_vent', 'l': 'Puissance de ventilation', 'u': 'W'}, {'k': 'Q_sol', 'l': 'Puissance échangée avec le sol', 'u': 'W'}, {'k': 'Q_total', 'l': 'Puissance totale', 'u': 'W'}, {'k': 'E_air', 'l': 'Énergie stockée dans l’air', 'u': 'kWh'}, {'k': 'E_mur', 'l': 'Énergie stockée dans les murs', 'u': 'kWh'}]}

    def __init__(self):
        # État initial
        self.T_int = 20.0  # Température intérieure [°C]
        self.T_mur = 20.0  # Température enveloppe [°C]

        # Paramètres physiques du bâtiment
        self.V_int = 1000.0    # Volume intérieur [m³]
        self.A_env = 800.0     # Surface des murs A_mur [m²] (alias A_mur)
        self.A_sol = 200.0     # Surface sol [m²]

        # Propriétés des matériaux
        self.e_mur = 0.2       # Épaisseur mur [m]
        self.lambda_mur = 1.7   # Conductivité thermique [W/m·K]
        self.rho_mur = 2300    # Masse volumique mur [kg/m³]
        self.cp_mur = 880      # Capacité thermique mur [J/kg·K]

        # Coefficients d'échange
        self.h_ext = 25.0      # Coefficient convection ext [W/m²·K]
        self.h_int = 7.7       # Coefficient convection int [W/m²·K]
        self.h_sol = 5.9       # Coefficient convection sol [W/m²·K]
        self.e_sol = 0.0       # Épaisseur de la dalle [m] (0 = échange seul)
        self.lambda_sol = None # Conductivité de la dalle [W/m·K]

        # Propriétés de l'air
        self.rho_air = 1.2     # Masse volumique [kg/m³]
        self.cp_air = 1005     # Capacité thermique [J/kg·K]

        # Variables de suivi
        self.Q_vent = 0.0      # Puissance ventilation [W]
        self.Q_dep = 0.0       # Déperditions par les murs [W]
        self.Q_sol = 0.0       # Puissance sol [W]
        self.Q_total = 0.0     # Puissance totale [W]

        # Pour simulation
        self.T_ext = 5.0       # Température extérieure [°C]
        self.T_sol = 18      # Température sol constante [°C]
        self.T_soufflage = 20.0  # Température soufflage [°C]
        self.debit_soufflage = 0.0  # Débit soufflage [m³/h]

        # Suivi énergétique
        self.C_air = None      # Capacité thermique air [J/K]
        self.C_mur = None      # Capacité thermique mur [J/K]
        self.E_air_init = None # Énergie initiale air [J]
        self.E_mur_init = None # Énergie initiale mur [J]
        self.E_air = 0.0      # Énergie stockée air [kWh]
        self.E_mur = 0.0      # Énergie stockée mur [kWh]

        # Constante de conversion
        self.J_to_kWh = 1/3600000  # 1 kWh = 3.6e6 Joules

        self.history = {
            'T_int': [],
            'T_mur': [],
            'T_ext': [],
            'Q_vent': [],
            'Q_dep': [],
            'Q_sol': [],
            'Q_total': [],
            'E_air': [],
            'E_mur': []
        }

        # Consignes de température
        self.T_consigne_chaud = 19.0  # Consigne chauffage [°C]
        self.T_consigne_froid = 25.0  # Consigne rafraîchissement [°C]
        self.T_soufflage = self.T_consigne_chaud  # Température soufflage initiale [°C]
        self.df = None

        # Options reprises de l'ancien VolumeBatiment (neutres a zero)
        self.apports_internes = 0.0     # Apports internes [W]
        self.debit_renouvellement = 0.0  # Infiltrations + air neuf hors CTA [m³/h]
        self.UA_leger = 0.0             # Parois légères sans masse [W/K]
        self.A_fenetre = 0.0            # Surface vitrée [m²] (0 = sans fenêtres)
        self.U_fenetre = None           # U des fenêtres [W/m²·K]
        self.reseau_enveloppe = None    # ou chaîne d'éléments ThermalNetwork
        self.Q_chauffage = 0.0          # Puissance injectée dans l'air [W]

        # Bilans correspondants (positif = gain pour la zone)
        self.Q_renouv = 0.0
        self.Q_env_leger = 0.0
        self.Q_apports = 0.0
        for cle in ('Q_renouv', 'Q_env_leger', 'Q_apports', 'Q_chauffage'):
            self.history[cle] = []

        #: Le moteur du dernier pas (``BuildingRC``).
        self.zone = None

    def _options_actives(self):
        return bool(self.apports_internes or self.debit_renouvellement
                    or self.UA_leger or self.A_fenetre
                    or self.reseau_enveloppe is not None
                    or self.Q_chauffage)

    @property
    def A_mur(self):
        """Surface des murs A_mur [m²] (nom historique : ``A_env``)."""
        return self.A_env

    @A_mur.setter
    def A_mur(self, valeur):
        self.A_env = valeur

    def initialize_thermal_masses(self):
        """Initialise les masses thermiques et énergies de référence"""
        self.C_air = self.rho_air * self.cp_air * self.V_int
        self.C_mur = self.rho_mur * self.cp_mur * self.A_env * self.e_mur

        # Énergies initiales (référence à 0°C)
        self.E_air_init = self.C_air * self.T_int
        self.E_mur_init = self.C_mur * self.T_mur

    def to_zone(self):
        """Traduit les attributs courants en un moteur ``BuildingRC`` équivalent.

        Air à masse volumique fixe (``rho_air``), mur massif, sol, et les
        options (parois légères, renouvellement, apports) ; sous-pas de 30 s
        au plus, comme avant.
        """
        zone = _ZoneRCHistorique(
            volume_m3=self.V_int,
            t_ext_C=self.T_ext,
            # UA_leger ET A_fenetre : refuse par le modele (pas d'arbitrage
            # silencieux entre deux descriptions de la meme enveloppe)
            ua_enveloppe_W_K=self.UA_leger if self.UA_leger else None,
            fenetre=(Fenetre(self.A_fenetre, self.U_fenetre)
                     if self.A_fenetre else None),
            debit_renouv_m3h=self.debit_renouvellement,
            t_consigne_C=self.T_consigne_chaud,
            apports_internes_W=self.apports_internes,
            reseau_enveloppe=self.reseau_enveloppe,
            paroi=ParoiMassive(
                surface_m2=self.A_env, epaisseur_m=self.e_mur,
                conductivite_W_mK=self.lambda_mur,
                masse_volumique_kg_m3=self.rho_mur,
                capacite_J_kgK=self.cp_mur,
                h_int_W_m2K=self.h_int, h_ext_W_m2K=self.h_ext),
            sol=Sol(surface_m2=self.A_sol, h_W_m2K=self.h_sol,
                    t_sol_C=self.T_sol,
                    epaisseur_m=self.e_sol if self.e_sol else None,
                    conductivite_W_mK=self.lambda_sol if self.e_sol else None),
            masse_volumique_air_kg_m3=self.rho_air,
            masse_volumique_variable=False,
            cp_air_J_kgK=self.cp_air,
            sous_pas_s=30,
        )
        zone.t_zone_C = self.T_int
        zone.t_paroi_C = self.T_mur
        return zone

    def calculate(self, dt=60):
        """Calcule l'évolution des températures selon le modèle RC"""
        try:
            if self.C_air is None:
                self.initialize_thermal_masses()

            zone = self.to_zone()
            self.zone = zone

            # Thermostat historique : évalué une fois, en début de pas.
            if self.T_int > self.T_consigne_froid:
                self.T_soufflage = self.T_consigne_froid
            elif self.T_int < self.T_consigne_chaud:
                self.T_soufflage = self.T_consigne_chaud
            else:
                self.T_soufflage = self.T_int

            zone.pas_de_temps(dt, self.Q_chauffage, self.T_soufflage,
                              self.debit_soufflage)
            self.T_int = zone.t_zone_C
            self.T_mur = zone.t_paroi_C

            # Bilans (positif = gain pour la zone)
            m_air_dot = self.debit_soufflage * self.rho_air / 3600  # kg/s
            self.Q_vent = m_air_dot * self.cp_air * (self.T_soufflage - self.T_int)
            # face extérieure du mur : ce qui part dehors, même si une part de
            # l'énergie va dans la capacité du mur
            self.Q_dep = (self.T_ext - self.T_mur) / zone.paroi.resistance_ext_K_W
            self.Q_sol = (self.T_sol - self.T_int) / zone.sol.resistance_K_W
            # options : parois legeres et renouvellement a l'etat final
            if self.UA_leger or self.A_fenetre                     or self.reseau_enveloppe is not None                     or self.debit_renouvellement:
                p_env, p_renouv = zone.pertes(self.T_int)
                self.Q_env_leger = -p_env
                self.Q_renouv = -p_renouv
            else:
                self.Q_env_leger = 0.0
                self.Q_renouv = 0.0
            self.Q_apports = self.apports_internes
            self.Q_total = self.Q_vent + self.Q_dep + self.Q_sol
            if self.Q_renouv or self.Q_env_leger:
                self.Q_total = self.Q_total + self.Q_renouv + self.Q_env_leger

            self.E_air = (self.C_air * self.T_int - self.E_air_init) * self.J_to_kWh
            self.E_mur = (self.C_mur * self.T_mur - self.E_mur_init) * self.J_to_kWh

            self._save_state()

            self.df = pd.DataFrame({'BuildingRC': [
                    round(self.T_int, 2), round(self.T_mur, 2),
                    round(self.T_ext, 2), round(self.Q_vent, 1),
                    round(self.Q_dep, 1), round(self.Q_sol, 1),
                    round(self.Q_total, 1), round(self.E_air, 4),
                    round(self.E_mur, 4)]},
                    index=['T_int (C)', 'T_mur (C)', 'T_ext (C)',
                    'Q_vent (W)', 'Q_dep (W)', 'Q_sol (W)',
                    'Q_total (W)', 'E_air (kWh)', 'E_mur (kWh)'])
            if self._options_actives():
                self.df.loc['Q_renouv (W)'] = round(self.Q_renouv, 1)
                self.df.loc['Q_env_leger (W)'] = round(self.Q_env_leger, 1)
                self.df.loc['Q_apports (W)'] = round(self.Q_apports, 1)
                self.df.loc['Q_chauffage (W)'] = round(self.Q_chauffage, 1)

        except Exception as e:
            logger.exception("Error in building calculation: %s", e)

    def _save_state(self):
        """Sauvegarde l'état actuel dans l'historique"""
        self.history['T_int'].append(self.T_int)
        self.history['T_mur'].append(self.T_mur)
        self.history['T_ext'].append(self.T_ext)
        self.history['Q_vent'].append(self.Q_vent)
        self.history['Q_dep'].append(self.Q_dep)
        self.history['Q_sol'].append(self.Q_sol)
        self.history['Q_total'].append(self.Q_total)
        self.history['E_air'].append(self.E_air)
        self.history['E_mur'].append(self.E_mur)
        self.history['Q_renouv'].append(self.Q_renouv)
        self.history['Q_env_leger'].append(self.Q_env_leger)
        self.history['Q_apports'].append(self.Q_apports)
        self.history['Q_chauffage'].append(self.Q_chauffage)

    def get_energy_status(self):
        """Retourne un résumé du statut énergétique"""
        return {
            'T_int': self.T_int,
            'T_mur': self.T_mur,
            'Q_vent': self.Q_vent / 1000,
            'Q_dep': self.Q_dep / 1000,
            'Q_sol': self.Q_sol / 1000,
            'Q_total': self.Q_total / 1000,
            'E_air': self.E_air,
            'E_mur': self.E_mur,
            'Q_renouv': self.Q_renouv / 1000,
            'Q_env_leger': self.Q_env_leger / 1000,
            'Q_apports': self.Q_apports / 1000,
            'Q_chauffage': self.Q_chauffage / 1000,
        }

    def besoin_chauffage(self):
        """Puissance [W] pour tenir ``T_consigne_chaud`` en régime établi.

        Mur massif (``R_int + R_ext``), sol, parois légères, renouvellement,
        moins les apports internes. Le soufflage CTA n'y entre pas : au
        régime établi, le thermostat souffle à la consigne, donc sans effet.
        """
        return self.to_zone().besoin_chauffage()

    def constantes_de_temps(self):
        """``(τ_air, τ_mur)`` en heures, avec le débit de soufflage courant."""
        zone = self.to_zone()
        tau_air, tau_mur = zone.constantes_de_temps_s(
            self.debit_soufflage, self.T_soufflage)
        return tau_air / 3600.0, tau_mur / 3600.0

    def update(self, dt=60):
        """Met à jour l'état thermique du bâtiment"""
        self.calculate(dt)
