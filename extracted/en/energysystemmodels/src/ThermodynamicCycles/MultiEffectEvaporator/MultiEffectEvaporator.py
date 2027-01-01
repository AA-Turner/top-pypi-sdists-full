"""MultiEffectEvaporator -- evapoconcentration / dessalement multi-effet.

Concentration d'un produit (solute non volatil + solvant, en general de l'eau)
par evaporation, eventuellement en plusieurs effets en serie pour reutiliser la
vapeur produite et reduire la consommation de vapeur vive.

Reference : R. Gicquel, "Energy Systems", chap. 17 (Evaporation, mechanical vapor
compression, desalination and drying), sections "Evapoconcentration",
"Single-effect concentration cycle" (Eq 17.3/17.4/17.5), "Multieffect concentration
cycle", et "Boiling point elevation" (Eq 17.1/17.2).

Le composant est fondamentalement un SEPARATEUR de masse (comme un diviseur dans
Thermoptim) double d'un bilan enthalpique :

    (17.3)  conservation du debit total   : m_feed = m_concentrate + m_vapor
    (17.4)  conservation du solute        : x_in * m_feed = x_out * m_concentrate
    (17.5)  conservation de l'enthalpie   : h_feed*m_feed + Q = h_vapor*m_vapor + h_conc*m_conc

Le bilan de matiere (17.3/17.4) fixe EXACTEMENT les debits de concentrat et de
vapeur a partir des concentrations d'entree/sortie -- independamment de tout modele
de produit. Le bilan enthalpique (17.5) donne la chaleur Q a fournir : chaleur
SENSIBLE pour porter l'alimentation a l'ebullition + chaleur LATENTE d'evaporation
du solvant. La vapeur vive de chauffe se condense en cedant sa chaleur latente.

Indicateurs de performance du livre :
    OSC (operation specific consumption) = m_steam / m_vapor   [kg vapeur vive / kg eau evaporee]
    ESC (energy specific consumption)    = energie / eau evaporee   [kWh / t]

Multi-effet : la vapeur produite dans un effet sert a chauffer l'effet suivant
(a pression/temperature plus basses a cause de l'elevation ebullioscopique et des
pertes de charge). L'economie (kg eau evaporee par kg vapeur vive) est ~ multipliee
par le nombre d'effets N : economy_N ~ N * economy_1, donc OSC_N ~ OSC_1 / N. C'est
ce qui donne, pour le triple effet du livre, une consommation divisee par ~3.

Elevation ebullioscopique (Eq 17.1/17.2) : la presence du solute abaisse la pression
de vapeur saturante (loi de Raoult) -> a pression donnee l'ebullition a lieu a une
temperature plus haute que le solvant pur, ecart dTeb :
    (17.1)  dTeb = i * x * K_eb / rho     (loi de van't Hoff, i = coefficient de van't Hoff)
    (17.2)  dTeb = K * x                  (forme lineaire, K constant sur une petite plage)

BILAN EFFET PAR EFFET (option, 2026-12-24) -- ``balance_model = 'effect_by_effect'``
------------------------------------------------------------------------------------
Le calcul par défaut (``balance_model = 'economy_times_n'``, inchangé au bit près)
pose économie_N = N x économie_1. Il ne voit ni la pression de chaque effet, ni la
détente du liquide d'un effet au suivant, ni le fait que la vapeur d'un effet est
moins abondante que la vapeur vive. L'option écrit les équations 17.3 à 17.5 de
Gicquel POUR CHAQUE EFFET, alimentation à co-courant (le liquide suit la vapeur,
fig. 17.3) :

    matière   L(i-1) = V(i) + L(i)                    (17.3)
    soluté    x(i) L(i) = x_in m_feed                 (17.4)
    énergie   L(i-1) h_L(i-1) + Q(i) = V(i) h_V(i) + L(i) h_L(i)      (17.5)
    chauffe   Q(1) = m_steam (h_steam - h_condensat) (1 - pertes)
              Q(i) = V(i-1) (h_V(i-1) - h_condensat(i-1)) (1 - pertes),  i > 1

- la vapeur V(i-1) se condense à la pression P(i-1) de l'effet qui l'a produite ;
- le liquide L(i-1) entre dans l'effet i avec son enthalpie : sa détente (auto-
  évaporation) est donc dans le bilan 17.5, sans terme ajouté ;
- la vapeur sort à la température d'ébullition de la solution (surchauffée de
  l'élévation ébullioscopique, formes 17.2 ou Raoult déjà présentes, appliquées à
  la concentration de CHAQUE effet) ;
- l'inconnue est le débit de vapeur vive, réglé (Brent) pour que la concentration
  de sortie vaille ``x_out`` ; les résidus des bilans matière et énergie sont
  MESURÉS après coup (``residual``, ``converged``).

Enthalpie du liquide (aucune propriété recodée) : mélange idéal en masse,
h_L(T, x) = (1 - x) h_eau_liquide_saturée(T) [CoolProp] + x h_soluté(T). Port
« solution » : h_soluté vient de ``food_properties.enthalpy`` sur la matière sèche
(Choi-Okos). Sinon : chaleur massique apparente du soluté constante, déduite de
``feed_cp_kJ_kgK`` à la température et à la concentration d'alimentation (elle
peut être négative pour un sel). La chaleur de dilution est négligée (déclaré).

Ce que l'option ne fait PAS (écrit, non masqué) : pas de préchauffage de
l'alimentation par les condensats ou la vapeur (absent de la fig. 17.4), pas
d'alimentation à contre-courant ou parallèle, pas de récupération de la détente
des condensats, pas de perte de charge entre un effet et la calandre suivante,
pas de surface d'échange (les pressions des effets sont des DONNÉES,
``effect_pressures_bar`` ; le modèle ne les calcule pas depuis un UA).

VALIDATION
----------
Test : ``test/ThermodynamicCycles/Evapoconcentration/test_evaporateur_multi_effets_bilan_par_effet.py``.
Ouvrage : R. Gicquel, *Energy Systems*, 2e éd. (2021), ch. 17, « Multieffect
concentration cycle », p. 472 (texte, OSC et ESC) et fig. 17.4 p. 473 (vue
synoptique Thermoptim ; pages PDF 513-514), équations 17.3 à 17.5 p. 471.
Cas : 1,22 kg/s de jus d'orange à 31,8 °C, 11,7 % -> 60 %, effets à 0,71 / 0,471 /
0,246 bar, vapeur vive à 1,08 bar et 102,1 °C.

    grandeur                     publié    défaut (N x)   effet par effet
                                                          sans pertes | pertes 3 %
    vapeur vive (kg/s)           0,467     0,3719         0,4421      | 0,4662
    OSC (kg/kg)                  0,48      0,379          0,450       | 0,475
    ESC (kWh/t)                  264       209,3          248,9       | 262,4
    évaporé effet 1 (kg/s)       0,328     -              0,3173      | 0,3273
    évaporé effet 2 (kg/s)       0,332     -              0,3287      | 0,3287
    évaporé effet 3 (kg/s)       0,322     -              0,3360      | 0,3260

Écart sur l'OSC : -21 % par défaut ; -6,2 % effet par effet sans pertes ; -1,1 %
avec 3 % de pertes par effet (``heat_loss_fraction = 0.03``). Ces 3 % ne sont PAS
publiés : ils sont déduits du bilan des états lus sur la fig. 17.4 (30, 23 et
20 kW retirés à la vapeur de chauffe de chaque effet). ÉCART RESTANT, DOCUMENTÉ,
NON CORRIGÉ : la répartition entre effets (effet 3 : +1,2 % avec pertes, +4,3 %
sans) et, sans pertes, 5,3 % sur la vapeur vive. Causes identifiées : le livre ne
publie ni la chaleur massique du jus ni son modèle de produit (ici
3,8 kJ/(kg.K) à l'alimentation, soluté à chaleur massique apparente constante,
élévation ébullioscopique non comptée faute de donnée publiée) ; les pertes et
les sous-refroidissements des condensats sont lus sur le schéma, pas dans le
texte. Résidu des bilans mesuré : inférieur à 1e-12 (relatif).
Simple effet (fig. 17.2 du test historique, 11,7 -> 16 %) : les deux modèles
donnent 0,4860 et 0,4863 kg/s de vapeur vive (0,487 publié).
"""

from ThermodynamicCycles.FluidPort.FluidPort import FluidPort, ThermoPropsSI
from CoolProp.CoolProp import PropsSI
import pandas as pd
from ThermodynamicCycles.recalcul import oublier, publier
from ThermodynamicCycles.References import cite

#: Modèles de bilan thermique. Le premier est le calcul historique (défaut).
BALANCE_MODELS = ('economy_times_n', 'effect_by_effect')

#: Équations du bilan effet par effet (matière, soluté, enthalpie) et cas de validation.
REFERENCE_EFFECT_BALANCE = cite(
    'gicquel_2021', chapter=17, section='Single-effect / Multieffect concentration cycle',
    page='471-473',
    note="Éq. 17.3 à 17.5 p. 471, écrites pour chaque effet ; cas de la fig. 17.4 p. 473 "
         "(OSC 0,48 et ESC 264 kWh/t, texte p. 472).")


def boiling_point_elevation(x, K=None, i=None, K_eb=None, rho=None):
    """Elevation ebullioscopique dTeb (degres) pour une concentration massique x.

    - Forme lineaire (17.2) si K est fourni :        dTeb = K * x
    - Forme van't Hoff (17.1) sinon (i, K_eb, rho) : dTeb = i * x * K_eb / rho

    Ces deux formes sont les approximations DILUEES derivees de la loi de Raoult.
    Pour l'evapoconcentration (fortes concentrations), preferer la forme rigoureuse
    raoult_boiling_temperature() ci-dessous.
    """
    if K is not None:
        return K * x
    if None in (i, K_eb, rho):
        raise ValueError("boiling_point_elevation: fournir K (17.2) ou (i, K_eb, rho) (17.1)")
    return i * x * K_eb / rho


# masse molaire de l'eau (solvant par defaut)
_M_WATER = 0.018015  # kg/mol


def raoult_boiling_temperature(P_pa, x_mass, M_solute, i=1.0, solvent='water',
                               M_solvent=_M_WATER):
    """Temperature d'ebullition d'une solution par la LOI DE RAOULT (rigoureuse).

    Un solute NON VOLATIL abaisse la pression de vapeur du solvant a son activite
    a_w (fraction molaire de solvant, comptant i particules par molecule de solute
    dissociee) : p_solvant = a_w * Psat_pur(T)  (Raoult ideal).

    A l'ebullition, la pression de vapeur du solvant egale la pression ambiante P :
        a_w * Psat_pur(T_boil) = P   =>   Psat_pur(T_boil) = P / a_w
    d'ou T_boil en inversant la courbe de saturation du solvant pur (CoolProp), et
    l'elevation ebullioscopique dTeb = T_boil - Tsat_pur(P).

    Valable a TOUTE concentration (contrairement aux formes lineaires diluees 17.1/17.2).
    Renvoie (T_boil_degC, dTeb_deg).
    """
    n_solvent = (1.0 - x_mass) / M_solvent           # moles de solvant / kg de solution
    n_solute = i * x_mass / M_solute                 # moles de particules de solute / kg
    a_w = n_solvent / (n_solvent + n_solute)         # activite du solvant (Raoult ideal)
    T_pure = PropsSI('T', 'P', P_pa, 'Q', 0, solvent)
    T_boil = PropsSI('T', 'P', P_pa / a_w, 'Q', 0, solvent)   # inversion Psat(T)=P/a_w
    return T_boil - 273.15, T_boil - T_pure


class Object:
    INTERFACE = {'titre': 'Évaporateur à multiples effets', 'entrees': ['Feed_Inlet'], 'sorties': ['Concentrate_Outlet', 'Vapor_Outlet'], 'parametres': [{'k': 'mdot_feed', 'l': "Débit d'alimentation", 'u': 'kg/s', 'defaut': 1.22}, {'k': 'x_in', 'l': 'Fraction massique de soluté en entrée', 'u': '-', 'defaut': 0.117}, {'k': 'x_out', 'l': 'Fraction massique de soluté visée', 'u': '-', 'defaut': 0.16}, {'k': 'n_effects', 'l': "Nombre d'effets", 'u': '-', 'defaut': 1}, {'k': 'P_steam_bar', 'l': 'Pression de la vapeur de chauffe', 'u': 'bar', 'defaut': 1.08}, {'k': 'P_evap_bar', 'l': "Pression d'évaporation", 'u': 'bar', 'defaut': 1.0}, {'k': 'feed_cp_kJ_kgK', 'l': 'Chaleur massique du produit', 'u': 'kJ/(kg·K)', 'defaut': 3.8}, {'k': 'T_feed_in_degC', 'l': "Température d'alimentation", 'u': '°C', 'defaut': 23.2}, {'k': 'heat_loss_fraction', 'l': 'Pertes thermiques par effet (bilan effet par effet)', 'u': '-', 'defaut': 0.0}, {'k': 'condensate_subcooling_K', 'l': 'Sous-refroidissement des condensats (bilan effet par effet)', 'u': 'K', 'defaut': 0.0}], 'choix': [{'k': 'balance_model', 'l': 'Bilan thermique', 'options': ['economy_times_n', 'effect_by_effect'], 'defaut': 'economy_times_n'}], 'resultats': [{'k': 'mdot_vapor', 'l': 'Eau évaporée', 'u': 'kg/s'}, {'k': 'mdot_concentrate', 'l': 'Débit de concentrat', 'u': 'kg/s'}, {'k': 'mdot_steam', 'l': 'Vapeur vive consommée', 'u': 'kg/s'}, {'k': 'economy', 'l': 'Économie de vapeur', 'u': 'kg/kg'}, {'k': 'ESC_kWh_per_t', 'l': 'Consommation spécifique', 'u': 'kWh/t'}, {'k': 'T_boil_degC', 'l': "Température d'ébullition", 'u': '°C'}]}

    def __init__(self):
        self.Timestamp = None

        # --- Ports (produit = eau + solute ; modelise cote solvant eau) ---
        self.Feed_Inlet = FluidPort(fluid='water')
        self.Concentrate_Outlet = FluidPort(fluid='water')
        self.Vapor_Outlet = FluidPort(fluid='water')

        # --- Entrees ---
        self.mdot_feed = None        # kg/s, debit d'alimentation
        self.x_in = None             # fraction massique de solute a l'entree (0-1)
        self.x_out = None            # fraction massique de solute visee (concentrat)
        self.n_effects = 1           # nombre d'effets en serie

        # --- Parametres thermiques ---
        self.P_steam_bar = 1.08      # pression de la vapeur vive de chauffe
        self.P_evap_bar = 1.0        # pression cote evaporation (vapeur solvant)
        self.feed_cp_kJ_kgK = 3.8    # chaleur massique du produit (jus ~3.8)
        self.T_feed_in_degC = 23.2   # temperature d'alimentation
        # Chaleur latente EFFECTIVE de la vapeur de chauffe pour l'ESC. Deduite du
        # couple OSC/ESC du livre (ESC/OSC = 557/550/582 kWh/t sur les 3 config du
        # ch.17 -> ~1990 kJ/kg), coherente avec le modele de produit (jus d'orange,
        # Choi-Okos) que Thermoptim utilise et que l'on ne replique pas ici.
        self.Lv_eff_kJ_kg = 1990.0

        # --- Elevation ebullioscopique ---
        # Priorite : (1) K_ebull explicite -> forme lineaire empirique (17.2) ;
        #            (2) sinon M_solute_kg_mol -> LOI DE RAOULT rigoureuse ;
        #            (3) sinon aucune (dTeb = 0).
        self.K_ebull = None          # coeff lineaire Eq 17.2 (deg par unite de x) ; None -> ignore
        self.M_solute_kg_mol = None  # masse molaire du solute (kg/mol) -> active Raoult
        self.i_vant_hoff = 1.0       # coefficient de dissociation (NaCl=2, sucre=1)

        # --- Modèle de bilan thermique (2026-12-24) ---
        # 'economy_times_n' : calcul historique, économie = N x simple effet (DÉFAUT).
        # 'effect_by_effect' : éq. 17.3 à 17.5 écrites pour chaque effet (co-courant).
        self.balance_model = 'economy_times_n'
        # Les attributs ci-dessous ne servent QU'AU bilan effet par effet.
        self.effect_pressures_bar = None     # pression de chaque effet (liste de N) ; None permis si N = 1 (P_evap_bar)
        self.T_steam_degC = None             # vapeur vive surchauffée ; None -> saturée à P_steam_bar
        self.heat_loss_fraction = 0.0        # part de la chaleur de chauffe perdue, par effet (nombre ou liste de N)
        self.condensate_subcooling_K = 0.0   # sous-refroidissement des condensats, par effet (nombre ou liste de N)
        self.tolerance = 1e-9                # seuil NUMÉRIQUE du résidu relatif (pas une grandeur physique)
        self.effects = None                  # liste de dict, un par effet (sortie)
        self.df_effects = None               # les mêmes, en tableau
        self.residual = None                 # résidu relatif mesuré des bilans (None : non mesuré)
        self.converged = None                # None : non mesuré (calcul historique, sans itération)
        self.mdot_vapor_last_effect = None   # vapeur du dernier effet, envoyée au condenseur

        # --- Sorties ---
        self.mdot_concentrate = None
        self.mdot_vapor = None       # eau totale evaporee (utile en dessalement)
        self.mdot_steam = None       # vapeur vive de chauffe consommee
        self.economy = None          # kg eau evaporee / kg vapeur vive
        self.economy_single = None   # economie ramenee a un seul effet
        self.OSC = None              # operation specific consumption
        self.ESC_kWh_per_t = None    # energy specific consumption
        self.Q_single_kW = None      # chaleur d'un seul effet (sensible + latente)
        self.dT_eb = None            # elevation ebullioscopique du concentrat
        self.T_boil_degC = None      # temperature d'ebullition effective
        self.df = []

    def calculate(self):
        oublier(self)           # x_in et mdot_feed lus sur le port (VB61)
        # --- Alimentation via un PORT SOLUTION (Choi-Okos) : en deriver x_in, mdot, cp ---
        # (la matiere seche voyage SUR le port ; sinon on garde les attributs scalaires)
        feed = self.Feed_Inlet
        self._feed_is_solution = getattr(feed, 'thermo_backend', None) == 'solution' and bool(feed.composition)
        if self._feed_is_solution:
            from ThermodynamicCycles.FluidPort import food_properties as _food
            if self.x_in is None:
                publier(self, 'x_in', _food.dry_matter_fraction(feed.composition))
            if self.mdot_feed is None and feed.F is not None:
                publier(self, 'mdot_feed', feed.F)
            # cp du produit a la temperature d'alimentation (remplace le scalaire)
            self.feed_cp_kJ_kgK = _food.specific_heat(self.T_feed_in_degC, feed.composition) / 1000.0

        if None in (self.mdot_feed, self.x_in, self.x_out):
            raise ValueError("MultiEffectEvaporator: definir mdot_feed, x_in, x_out")
        if not (0 < self.x_in < self.x_out < 1):
            raise ValueError("MultiEffectEvaporator: il faut 0 < x_in < x_out < 1 (on concentre)")
        if self.n_effects < 1:
            raise ValueError("MultiEffectEvaporator: n_effects >= 1")

        # --- (17.3)/(17.4) Bilan de matiere : EXACT, sans modele de produit ---
        self.mdot_concentrate = self.x_in * self.mdot_feed / self.x_out
        self.mdot_vapor = self.mdot_feed - self.mdot_concentrate

        if self.balance_model not in BALANCE_MODELS:
            raise ValueError("MultiEffectEvaporator: balance_model = %r inconnu (attendu : %s)"
                             % (self.balance_model, ", ".join(BALANCE_MODELS)))
        self.effects = self.df_effects = self.residual = self.converged = None
        self.mdot_vapor_last_effect = None
        if self.balance_model == 'effect_by_effect':
            self._calculate_effect_by_effect()
            self._publish_ports_and_table()
            return

        # --- Proprietes de l'eau (CoolProp, etats de saturation) ---
        P_s = self.P_steam_bar * 1e5
        P_e = self.P_evap_bar * 1e5
        Lv_steam = PropsSI('H', 'P', P_s, 'Q', 1, 'water') - PropsSI('H', 'P', P_s, 'Q', 0, 'water')
        Lv_vapor = PropsSI('H', 'P', P_e, 'Q', 1, 'water') - PropsSI('H', 'P', P_e, 'Q', 0, 'water')
        T_boil = PropsSI('T', 'P', P_e, 'Q', 0, 'water') - 273.15

        # --- Elevation ebullioscopique : le concentrat bout plus haut ---
        if self.K_ebull is not None:
            # (1) forme lineaire empirique (17.2), override explicite
            self.dT_eb = boiling_point_elevation(self.x_out, K=self.K_ebull)
            self.T_boil_degC = T_boil + self.dT_eb
        elif self.M_solute_kg_mol is not None:
            # (2) LOI DE RAOULT rigoureuse (activite solvant, inversion Psat)
            self.T_boil_degC, self.dT_eb = raoult_boiling_temperature(
                P_e, self.x_out, self.M_solute_kg_mol, i=self.i_vant_hoff)
        else:
            # (3) aucune ebullioscopie
            self.dT_eb = 0.0
            self.T_boil_degC = T_boil

        # --- (17.5) Chaleur d'un seul effet : sensible (portee a ebullition) + latente ---
        Q_sensible = self.mdot_feed * self.feed_cp_kJ_kgK * 1000.0 * (self.T_boil_degC - self.T_feed_in_degC)
        Q_latent = self.mdot_vapor * Lv_vapor
        self.Q_single_kW = (Q_sensible + Q_latent) / 1000.0
        steam_single = (Q_sensible + Q_latent) / Lv_steam
        self.economy_single = self.mdot_vapor / steam_single

        # --- Multi-effet : la vapeur est reutilisee N fois -> economie ~ x N ---
        self.economy = self.economy_single * self.n_effects
        self.mdot_steam = self.mdot_vapor / self.economy
        self.OSC = self.mdot_steam / self.mdot_vapor          # = 1 / economy

        # --- ESC : energie de vapeur vive par tonne d'eau evaporee (kWh/t) ---
        #   OSC [kg/kg] * Lv_eff [kJ/kg] / 3.6 -> kWh/t
        self.ESC_kWh_per_t = self.OSC * self.Lv_eff_kJ_kg / 3.6

        self._publish_ports_and_table()

    def _publish_ports_and_table(self):
        """Ports et tableau de synthèse, communs aux deux modèles de bilan."""
        # --- Peuplement des ports (bilan de masse) ---
        self.Feed_Inlet.F = self.mdot_feed
        self.Concentrate_Outlet.F = self.mdot_concentrate
        self.Vapor_Outlet.F = self.mdot_vapor

        # Si l'alimentation est une solution, le CONCENTRAT sort aussi comme solution :
        # la matiere seche est concentree (x_in -> x_out), les composants secs gardent
        # leurs proportions relatives, l'eau passe a (1 - x_out). La matiere seche
        # voyage ainsi sur le port de sortie (chainage vers un secheur, cristalliseur...).
        if self._feed_is_solution:
            comp_in = dict(self.Feed_Inlet.composition)
            factor = self.x_out / self.x_in            # concentration de la matiere seche
            conc = {k: v * factor for k, v in comp_in.items() if k != 'water'}
            conc['water'] = max(0.0, 1.0 - self.x_out)
            self.Concentrate_Outlet.set_solution(
                conc, P=self.P_evap_bar * 1e5, T=self.T_boil_degC + 273.15,
                F=self.mdot_concentrate)
            # la vapeur produite est de l'eau pure (solvant evapore)
            self.Vapor_Outlet.fluid = 'water'
            self.Vapor_Outlet.thermo_backend = 'coolprop'

        self.df = pd.DataFrame(
            {'MultiEffectEvaporator': [
                self.Timestamp,
                self.n_effects,
                round(self.mdot_feed, 4),
                round(self.mdot_concentrate, 4),
                round(self.mdot_vapor, 4),
                round(self.mdot_steam, 4),
                round(self.economy, 3),
                round(self.OSC, 3),
                round(self.ESC_kWh_per_t, 1),
                round(self.dT_eb, 2),
                round(self.T_boil_degC, 2),
            ]},
            index=['Timestamp', 'n_effects', 'feed_kg_s', 'concentrate_kg_s', 'vapor_kg_s',
                   'live_steam_kg_s', 'economy', 'OSC', 'ESC_kWh_per_t', 'dT_ebull_C', 'T_boil_C'])

    # ------------------------------------------------------------------ effet par effet
    def _per_effect(self, value, name):
        """Nombre ou liste de N valeurs -> liste de N valeurs (refus explicite sinon)."""
        n = int(self.n_effects)
        if isinstance(value, (list, tuple)):
            if len(value) != n:
                raise ValueError("MultiEffectEvaporator: %s compte %d valeurs pour %d effets"
                                 % (name, len(value), n))
            return [float(v) for v in value]
        return [float(value)] * n

    def _solute_enthalpy_function(self):
        """h_soluté(T en °C), J/kg de matière sèche, référence 0 °C.

        Port « solution » : Choi-Okos sur la matière sèche (``food_properties``).
        Sinon : chaleur massique apparente constante, déduite de ``feed_cp_kJ_kgK``
        par la règle de mélange en masse à l'état d'alimentation."""
        if self._feed_is_solution:
            from ThermodynamicCycles.FluidPort import food_properties as _food
            dry = {k: v for k, v in self.Feed_Inlet.composition.items() if k != 'water' and v}
            return lambda T_c: _food.enthalpy(T_c, dry)
        cp_water = ThermoPropsSI('C', 'T', self.T_feed_in_degC + 273.15, 'Q', 0, 'water')
        cp_solute = (self.feed_cp_kJ_kgK * 1000.0 - (1.0 - self.x_in) * cp_water) / self.x_in
        self.cp_solute_apparent_kJ_kgK = cp_solute / 1000.0
        return lambda T_c: cp_solute * T_c

    def _boiling(self, P_pa, x):
        """(T d'ébullition en °C, élévation ébullioscopique en K) à la pression P et à la concentration x."""
        T_pure = ThermoPropsSI('T', 'P', P_pa, 'Q', 0, 'water') - 273.15
        if self.K_ebull is not None:
            dT = boiling_point_elevation(x, K=self.K_ebull)
            return T_pure + dT, dT
        if self.M_solute_kg_mol is not None:
            return raoult_boiling_temperature(P_pa, x, self.M_solute_kg_mol, i=self.i_vant_hoff)
        return T_pure, 0.0

    @staticmethod
    def _vapor_enthalpy(P_pa, T_c, dT_eb):
        """Vapeur d'eau quittant la solution : saturée, ou surchauffée de l'élévation ébullioscopique."""
        if dT_eb > 1e-9:
            return ThermoPropsSI('H', 'T', T_c + 273.15, 'P', P_pa, 'water')
        return ThermoPropsSI('H', 'P', P_pa, 'Q', 1, 'water')

    @staticmethod
    def _condensate_enthalpy(P_pa, subcooling):
        if subcooling > 0:
            T_sat = ThermoPropsSI('T', 'P', P_pa, 'Q', 0, 'water')
            return ThermoPropsSI('H', 'T', T_sat - subcooling, 'P', P_pa, 'water')
        return ThermoPropsSI('H', 'P', P_pa, 'Q', 0, 'water')

    def _calculate_effect_by_effect(self):
        """Bilans matière, soluté et enthalpie de chaque effet (Gicquel, éq. 17.3 à 17.5)."""
        from scipy.optimize import brentq

        n = int(self.n_effects)
        if self.effect_pressures_bar is None:
            if n != 1:
                raise ValueError(
                    "MultiEffectEvaporator: le bilan effet par effet demande la pression de chaque "
                    "effet (effect_pressures_bar, %d valeurs) ; elle n'est pas devinée." % n)
            pressures = [self.P_evap_bar * 1e5]
        else:
            pressures = [p * 1e5 for p in self._per_effect(list(self.effect_pressures_bar), 'effect_pressures_bar')]
        P_s = self.P_steam_bar * 1e5
        for i, (p_up, p) in enumerate(zip([P_s] + pressures[:-1], pressures), 1):
            if not p < p_up:
                raise ValueError("MultiEffectEvaporator: la pression de l'effet %d (%.4g bar) doit être "
                                 "inférieure à celle de sa vapeur de chauffe (%.4g bar)" % (i, p / 1e5, p_up / 1e5))
        losses = self._per_effect(self.heat_loss_fraction, 'heat_loss_fraction')
        subcoolings = self._per_effect(self.condensate_subcooling_K, 'condensate_subcooling_K')
        if any(not 0.0 <= f < 1.0 for f in losses) or any(sc < 0 for sc in subcoolings):
            raise ValueError("MultiEffectEvaporator: heat_loss_fraction dans [0, 1[ et condensate_subcooling_K >= 0")

        h_solute = self._solute_enthalpy_function()

        def h_liquid(T_c, x):
            return (1.0 - x) * ThermoPropsSI('H', 'T', T_c + 273.15, 'Q', 0, 'water') + x * h_solute(T_c)

        # Vapeur vive : saturée, ou surchauffée si T_steam_degC est donnée.
        T_sat_steam = ThermoPropsSI('T', 'P', P_s, 'Q', 1, 'water') - 273.15
        if self.T_steam_degC is not None and self.T_steam_degC > T_sat_steam + 1e-9:
            h_steam = ThermoPropsSI('H', 'T', self.T_steam_degC + 273.15, 'P', P_s, 'water')
        elif self.T_steam_degC is not None and self.T_steam_degC < T_sat_steam - 1e-6:
            raise ValueError("MultiEffectEvaporator: T_steam_degC = %.2f °C est sous la saturation à %.3f bar "
                             "(%.2f °C)" % (self.T_steam_degC, self.P_steam_bar, T_sat_steam))
        else:
            h_steam = ThermoPropsSI('H', 'P', P_s, 'Q', 1, 'water')

        m_solute = self.x_in * self.mdot_feed
        h_feed = h_liquid(self.T_feed_in_degC, self.x_in)
        X_DRY = 0.999        # borne numérique de la recherche (solution quasi sèche), pas une donnée physique

        def march(m_steam):
            """Parcourt les effets pour un débit de vapeur vive donné."""
            rows, L, x, h_L = [], self.mdot_feed, self.x_in, h_feed
            m_heat, h_heat, P_heat = m_steam, h_steam, P_s
            for i in range(n):
                P = pressures[i]
                h_cond = self._condensate_enthalpy(P_heat, subcoolings[i])
                Q_gross = m_heat * (h_heat - h_cond)
                Q = Q_gross * (1.0 - losses[i])
                H_in = L * h_L + Q

                def energy(V):
                    x_o = m_solute / (L - V)
                    T_b, dT = self._boiling(P, x_o)
                    return H_in - V * self._vapor_enthalpy(P, T_b, dT) - (L - V) * h_liquid(T_b, x_o)

                V_max = L - m_solute / X_DRY
                if energy(0.0) <= 0.0:
                    # pas d'ébullition : le liquide sort sous-refroidi, avec toute la chaleur reçue
                    V, state = 0.0, 'no_boiling'
                elif energy(V_max) >= 0.0:
                    V, state = V_max, 'dry'
                else:
                    V, state = brentq(energy, 0.0, V_max, xtol=1e-15, rtol=8.9e-16), 'boiling'
                L_out = L - V
                x_out = m_solute / L_out
                if state == 'no_boiling':
                    h_out, T_b, dT, h_V = H_in / L_out, None, None, None
                else:
                    T_b, dT = self._boiling(P, x_out)
                    h_V = self._vapor_enthalpy(P, T_b, dT)
                    h_out = h_liquid(T_b, x_out)
                rows.append({'effect': i + 1, 'state': state, 'P_bar': P / 1e5, 'T_boil_degC': T_b, 'dT_eb': dT,
                             'm_heating_kg_s': m_heat, 'Q_heating_kW': Q / 1000.0,
                             'Q_loss_kW': (Q_gross - Q) / 1000.0, 'L_in_kg_s': L, 'V_kg_s': V,
                             'L_out_kg_s': L_out, 'x_out': x_out, 'h_L_in': h_L, 'h_L_out': h_out,
                             'h_V': h_V, 'energy_residual_W': H_in - V * (h_V or 0.0) - L_out * h_out})
                L, x, h_L = L_out, x_out, h_out
                m_heat, h_heat, P_heat = V, (h_V if h_V is not None else 0.0), P
            return rows

        def gap(m_steam):
            return sum(r['V_kg_s'] for r in march(m_steam)) - self.mdot_vapor

        if gap(0.0) >= 0.0:
            raise ValueError("MultiEffectEvaporator: la seule détente de l'alimentation dépasse la concentration "
                             "visée (x_out = %g) : aucune vapeur vive à calculer." % self.x_out)
        m_hi = self.mdot_vapor / n
        for _ in range(60):
            if gap(m_hi) > 0.0:
                break
            m_hi *= 2.0
        else:
            raise ValueError("MultiEffectEvaporator: aucun débit de vapeur vive n'atteint x_out = %g" % self.x_out)
        m_steam = brentq(gap, 0.0, m_hi, xtol=1e-15, rtol=8.9e-16)
        rows = march(m_steam)
        if any(r['state'] == 'dry' for r in rows):
            raise ValueError("MultiEffectEvaporator: un effet s'assèche avant d'atteindre x_out = %g" % self.x_out)

        if rows[-1]['state'] != 'boiling':
            raise ValueError("MultiEffectEvaporator: le dernier effet ne bout pas ; vérifier les pressions.")

        # --- Résidus MESURÉS (relatifs) : matière, soluté, énergie de chaque effet et énergie globale ---
        Q_total = sum(r['Q_heating_kW'] for r in rows) * 1000.0
        H_out = rows[-1]['L_out_kg_s'] * rows[-1]['h_L_out'] + sum(
            r['V_kg_s'] * r['h_V'] for r in rows if r['h_V'] is not None)
        # chaque vapeur intermédiaire sort du bilan global par son condensat et ses pertes
        H_cond = sum(nxt['m_heating_kg_s'] * self._condensate_enthalpy(pressures[k], subcoolings[k + 1])
                     for k, nxt in enumerate(rows[1:]))
        H_vap_inter = sum(r['V_kg_s'] * r['h_V'] for r in rows[:-1] if r['h_V'] is not None)
        Q_first, loss_inter = rows[0]['Q_heating_kW'] * 1000.0, sum(r['Q_loss_kW'] for r in rows[1:]) * 1000.0
        global_energy = (self.mdot_feed * h_feed + Q_first
                         - (H_out - H_vap_inter) - H_cond - loss_inter)
        scale = max(abs(Q_total), 1.0)
        self.residual = max(
            abs(rows[-1]['L_out_kg_s'] - self.mdot_concentrate) / self.mdot_feed,
            abs(rows[-1]['x_out'] - self.x_out) / self.x_out,
            max(abs(r['energy_residual_W']) for r in rows) / scale,
            abs(global_energy) / scale)
        self.converged = bool(self.residual <= self.tolerance)

        # --- Sorties ---
        self.effects = rows
        self.df_effects = pd.DataFrame(rows).set_index('effect')
        self.mdot_steam = m_steam
        self.mdot_vapor_last_effect = rows[-1]['V_kg_s']
        self.economy = self.mdot_vapor / self.mdot_steam
        self.economy_single = None            # sans objet : chaque effet a son propre bilan
        self.OSC = self.mdot_steam / self.mdot_vapor
        self.ESC_kWh_per_t = self.OSC * self.Lv_eff_kJ_kg / 3.6      # même définition que le calcul historique
        self.Q_single_kW = rows[0]['Q_heating_kW']                    # chaleur cédée par la vapeur vive (effet 1)
        self.T_boil_degC = rows[-1]['T_boil_degC']                    # dernier effet (concentrat)
        self.dT_eb = rows[-1]['dT_eb']
