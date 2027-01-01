"""Ejector -- ejecteur composite (Modelica Ejector.Ejector).

Combinaison de Nozzle + Mixing_Chamber + Diffuser pour former un ejecteur complet.

Schema :
    port_a (HP primaire) ---> Nozzle ---> Mixing_Chamber.primary
    port_b (BP secondaire) -----------> Mixing_Chamber.secondary
    Mixing_Chamber.outlet ---> Diffuser ---> port_c (sortie recompressee)

Convention Python :
    Inlet_primary    -> port_a (haute pression, ex. detente du condenseur)
    Inlet_secondary  -> port_b (basse pression, ex. evaporateur)
    Outlet           -> port_c (sortie recompressee vers condenseur)

Parametres :
    epsilon_s, epsilon_m, epsilon_d : rendements des 3 sous-composants
    A_nozzle : section de la tuyere
    P_intermediate : pression intermediaire dans la chambre de melange
                      (= pression de port_b en convention ejecteur)

VALIDATION (test/Reference/test_vb132_ejector.py, 23/12/2026) -- PARTIELLE
-------------------------------------------------------------------------
Huang, Chang, Wang & Petrenko, Int. J. Refrigeration 22 (1999) 354-364, Tables
3 et 4 p. 360 (page 7 du PDF) : 39 essais, R141b, Pg = 0,400 a 0,604 MPa,
Pe = 0,040 et 0,047 MPa, 11 ejecteurs. Taux d'entrainement MESURE impose,
pression de refoulement critique Pc* = Psat(Tc*) comparee a la sortie calculee.
* Coefficients de l'article (p. 359) : epsilon_s = 0,95, epsilon_m = 0,80 a 0,84
  selon A3/At (eq. 19), epsilon_d = 1 (diffuseur isentropique, eq. 18) :
  Pc calculee de -16,9 a -4,3 % sous Pc* (moyenne -11,2 %, RMS 11,7 %).
* Rendements par defaut de la classe (0,7 / 0,8 / 0,7) : -50,5 a -27,6 % ;
  ils decrivent un ejecteur nettement moins bon que ceux de l'article.
ECART DOCUMENTE, NON CORRIGE -- modele different de celui de l'article : melange
a la pression Pe (l'article : a la pression du col fictif, sous Pe), quantite de
mouvement du flux entraine negligee, pas de choc droit.
LIMITES : la classe ne calcule ni le taux d'entrainement (donnee : debit
secondaire) ni la section A3 : elle ne dit pas si l'ejecteur est amorce.

Option `mixing_model='constant_area'` (24/12/2026)
-------------------------------------------------
Le défaut `'constant_pressure'` est le modèle ci-dessus, inchangé au bit près.
`'constant_area'` est le modèle de Li et Groll (Int. J. Refrigeration 28, 2005,
766-773) tel que R. Gicquel le reformule (*Energy Systems*, 1re éd. 2011,
§ 7.9.3 p. 265-268, éq. 7.9.9 à 7.9.16) :
* les DEUX flux se détendent jusqu'à P_b = `suction_pressure_factor` x P_e,
  sous la pression d'aspiration P_e, avec le même rendement `epsilon_s`
  (éq. 7.9.10 et 7.9.12) : deux `Nozzle` (`nozzle` et `suction_nozzle`) ;
* `Mixing_Chamber` résout masse, quantité de mouvement et énergie sur la
  section de mélange, somme des deux sections de passage (éq. 7.9.14 à 7.9.16),
  l'énergie cinétique du flux entraîné comprise ; la pression de mélange est un
  résultat (`P_mix`), la racine la plus haute s'il y en a deux (p. 267) ;
* `Diffuser` inchangé.
Le livre annonce (p. 265) un mélange « à pression constante » mais ses équations
de bilan (7.9.14, 7.9.16) portent la même section a_mb + a_sb de part et d'autre :
c'est ce qui est codé, d'où le nom de l'option.
Comme dans le modèle par défaut, le débit moteur vient de `A_nozzle` (ici section
de sortie de la tuyère motrice à P_b, l'A_mb du livre) et le débit entraîné est
une donnée. `suction_pressure_factor` n'est pas mesurable (p. 265) : le défaut
0,98 est la valeur de la figure 7.9.8 p. 268, pas une valeur universelle.

VALIDATION du mélange à section constante
(test/Reference/test_ejector_constant_area_gicquel_2011.py, 24/12/2026)
-------------------------------------------------------------------------------
Gicquel (2011) (`gicquel_2011`), figure 7.9.8 p. 268 (écran du composant de
Thermoptim), relue sur la page : moteur 1,3503 kg/s à 41,33 °C (h = 258,39 kJ/kg),
entraîné 0,8 kg/s à -21,37 °C (h = 386,7 kJ/kg), Pe/Pb = 0,98, tuyères 0,9,
diffuseur 0,8, frottement 1,0. Pressions déduites de l'écran (Pout/Psi = 1,247 et
Pout = 1,247 -> 1 bar ; Pmi/Pout = 9,624 -> 12 bar) ; fluide non écrit sur
l'écran : R134a, dont CoolProp rend les deux enthalpies affichées à 0,15 kJ/kg
près (258,37 et 386,56).
    grandeur               publié      calculé     écart
    Pout (bar)             1,247       1,2456      -0,11 %
    Pmel (bar)             1,203       1,2028      -0,02 %
    Tout (°C)              -21,443     -21,46      -0,02 K
    titre de sortie        0,628       0,6279      -0,0001
    Amb (mm2)              696,435     691,0       -0,8 %
    Asb (mm2)              5965,349    6003,8      +0,6 %
Sur ce cas, le modèle par défaut (mêmes rendements) rend 1,319 bar (+5,7 %).
Les sections s'écartent plus que les pressions : elles portent le volume massique
diphasique en sortie de tuyère, calculé par CoolProp et non par Thermoptim.
NON VALIDÉ : `epsilon_m` < 1. La figure 19.6.10 du même livre (p. 620 ; R123,
frottement 0,9) affiche 0,659 bar ; en multipliant la quantité de mouvement
entrante par 0,9 on obtient 0,718 bar (+9 %). La manière dont Thermoptim applique
son « friction factor » n'est pas publiée : ÉCART DOCUMENTÉ, NON CORRIGÉ.
NON VÉRIFIÉ : que la racine retenue est subsonique (pas de vitesse du son
diphasique dans CoolProp) ; les équations de choc 7.9.17 à 7.9.19 (gaz parfait)
ne sont pas codées, le livre retenant lui-même la racine haute à leur place.
"""

from ThermodynamicCycles.FluidPort.FluidPort import FluidPort
from ThermodynamicCycles.Ejector.Nozzle import Object as Nozzle
from ThermodynamicCycles.Ejector.Mixing_Chamber import Object as MixingChamber
from ThermodynamicCycles.Ejector.Diffuser import Object as Diffuser
from ThermodynamicCycles.Ejector.Mixing_Chamber import MIXING_MODELS
from ThermodynamicCycles.References import cite
import pandas as pd

#: Modèle de mélange à section constante (option `mixing_model='constant_area'`).
CITATION_CONSTANT_AREA = cite(
    'gicquel_2011', chapter=7, section='7.9.3', page='265-268',
    note="éq. 7.9.9 à 7.9.16 : éjecteur de Li et Groll (2005), détente des deux "
         "flux jusqu'à P_b puis bilans de masse, de quantité de mouvement et "
         "d'énergie sur la section de mélange")
#: P_b / P_e de la figure 7.9.8 (« Pe/Pb factor » = 0,98 ; ΔP affiché 0,02 bar
#: pour P_e = 1 bar). Facteur non mesurable d'après le livre (p. 265).
CITATION_SUCTION_FACTOR = cite(
    'gicquel_2011', chapter=7, section='7.9.3', page='268',
    note="figure 7.9.8 : « Pe/Pb factor » = 0,98")
SUCTION_PRESSURE_FACTOR_FIG_7_9_8 = 0.98


class Object:
    INTERFACE = {'exemple_entrees': [{'fluide': 'water', 'debit_kg_s': 0.1, 't_c': 200, 'p_bar': 10}, {'fluide': 'water', 'debit_kg_s': 0.05, 't_c': 50, 'p_bar': 0.1}], 'titre': 'Éjecteur', 'entrees': ['Inlet_primary', 'Inlet_secondary'], 'sorties': ['Outlet'], 'parametres': [{'k': 'epsilon_s', 'l': 'Rendement de la tuyère', 'u': '', 'defaut': 0.7}, {'k': 'epsilon_m', 'l': 'Rendement de la chambre de mélange', 'u': '', 'defaut': 0.8}, {'k': 'epsilon_d', 'l': 'Rendement du diffuseur', 'u': '', 'defaut': 0.7}, {'k': 'A_nozzle', 'l': 'Section de la tuyère', 'u': 'm²', 'defaut': 0.001}, {'k': 'suction_pressure_factor', 'l': 'Pression d’entrée du mélange / pression d’aspiration (section constante)', 'u': '', 'defaut': 0.98}], 'choix': [{'k': 'mixing_model', 'l': 'Modèle de mélange', 'options': ['constant_pressure', 'constant_area'], 'defaut': 'constant_pressure'}], 'resultats': [{'k': 'entrainment_ratio', 'l': 'Taux d’entraînement (débit secondaire / primaire)', 'u': ''}, {'k': 'compression_ratio', 'l': 'Taux de compression (P sortie / P secondaire)', 'u': ''}]}

    def __init__(self):
        self.Timestamp = None

        self.Inlet_primary = FluidPort()
        self.Inlet_secondary = FluidPort()
        self.Outlet = FluidPort()

        # Parametres
        self.epsilon_s = 0.7
        self.epsilon_m = 0.8
        self.epsilon_d = 0.7
        self.A_nozzle = 1e-3
        # 'constant_pressure' (défaut, calcul historique) ou 'constant_area'
        # (Gicquel 2011 § 7.9.3). suction_pressure_factor = P_b / P_e, lu
        # seulement par 'constant_area'.
        self.mixing_model = 'constant_pressure'
        self.suction_pressure_factor = SUCTION_PRESSURE_FACTOR_FIG_7_9_8

        # Sous-composants
        self.nozzle = Nozzle()
        self.mixer = MixingChamber()
        self.diffuser = Diffuser()
        self.suction_nozzle = Nozzle()   # détente du flux entraîné ('constant_area')

        # Sortie reporting
        self.entrainment_ratio = None  # m_secondary / m_primary
        self.compression_ratio = None  # P_out / P_secondary
        self.P_mix = None              # pression en sortie de mélange (Pa)
        self.A_mix = None              # section de mélange (m2), 'constant_area'
        self.A_secondary = None        # section du flux entraîné (m2), 'constant_area'
        self.df = []

    def citations(self):
        """Sources du modèle de mélange en service (vide pour le modèle par défaut)."""
        if self.mixing_model == 'constant_area':
            return [CITATION_CONSTANT_AREA, CITATION_SUCTION_FACTOR]
        return []

    def calculate(self):
        if self.mixing_model not in MIXING_MODELS:
            raise ValueError(
                "Ejector : mixing_model inconnu %r (%s)."
                % (self.mixing_model, " ou ".join(repr(m) for m in MIXING_MODELS)))
        constant_area = self.mixing_model == 'constant_area'
        self.P_mix = self.A_mix = self.A_secondary = None
        if constant_area:
            factor = self.suction_pressure_factor
            if factor is None or not (0.0 < factor < 1.0):
                raise ValueError(
                    "Ejector (constant_area) : suction_pressure_factor = P_b / P_e "
                    "doit être strictement entre 0 et 1 (reçu %r) : les deux flux "
                    "se détendent sous la pression d'aspiration." % (factor,))
            if self.Inlet_secondary.P is None:
                raise ValueError("Ejector : Inlet_secondary.P n'est pas renseignée.")
            P_b = factor * self.Inlet_secondary.P
        else:
            P_b = self.Inlet_secondary.P  # P_intermediate

        # 1. Nozzle : detente de port_a vers P_intermediate (= P_secondary)
        self.nozzle.Inlet.fluid = self.Inlet_primary.fluid
        self.nozzle.Inlet.P = self.Inlet_primary.P
        self.nozzle.Inlet.h = self.Inlet_primary.h
        self.nozzle.Outlet.P = P_b
        self.nozzle.epsilon_s = self.epsilon_s
        self.nozzle.A = self.A_nozzle
        self.nozzle.calculate()

        # 2. Mixing_Chamber
        self.mixer.Inlet_primary.fluid = self.nozzle.Outlet.fluid
        self.mixer.Inlet_primary.P = self.nozzle.Outlet.P
        self.mixer.Inlet_primary.h = self.nozzle.Outlet.h
        self.mixer.Inlet_primary.F = self.nozzle.Outlet.F

        self.mixer.Inlet_secondary.fluid = self.Inlet_secondary.fluid
        if constant_area:
            # 1 bis. Détente du flux entraîné de P_e à P_b (éq. 7.9.12), même
            # rendement ; la section de cette tuyère fictive est sans effet (le
            # débit entraîné est une donnée), seuls v_1 et Outlet.h sont repris.
            self.suction_nozzle.Inlet.fluid = self.Inlet_secondary.fluid
            self.suction_nozzle.Inlet.P = self.Inlet_secondary.P
            self.suction_nozzle.Inlet.h = self.Inlet_secondary.h
            self.suction_nozzle.Outlet.P = P_b
            self.suction_nozzle.epsilon_s = self.epsilon_s
            self.suction_nozzle.calculate()
            self.mixer.Inlet_secondary.P = P_b
            self.mixer.Inlet_secondary.h = self.suction_nozzle.Outlet.h
            self.mixer.v_secondary = self.suction_nozzle.v_1
        else:
            self.mixer.Inlet_secondary.P = self.Inlet_secondary.P
            self.mixer.Inlet_secondary.h = self.Inlet_secondary.h
            self.mixer.v_secondary = None
        self.mixer.Inlet_secondary.F = (self.Inlet_secondary.F
                                        if self.Inlet_secondary.F is not None
                                        else 0.0)

        self.mixer.mixing_model = self.mixing_model
        self.mixer.epsilon_m = self.epsilon_m
        self.mixer.v_1 = self.nozzle.v_1
        self.mixer.calculate()

        # 3. Diffuser
        self.diffuser.Inlet.fluid = self.mixer.Outlet.fluid
        self.diffuser.Inlet.P = self.mixer.Outlet.P
        self.diffuser.Inlet.h = self.mixer.Outlet.h
        self.diffuser.Inlet.F = self.mixer.Outlet.F
        self.diffuser.epsilon_d = self.epsilon_d
        self.diffuser.v_3 = self.mixer.v_3
        self.diffuser.calculate()

        # Outlet ejecteur
        self.Outlet.fluid = self.diffuser.Outlet.fluid
        self.Outlet.P = self.diffuser.Outlet.P
        self.Outlet.h = self.diffuser.Outlet.h
        self.Outlet.F = self.diffuser.Outlet.F
        self.Outlet.calculate_properties()   # Outlet.T (restait None avant le 28/09/2026)

        self.P_mix = self.mixer.Outlet.P
        self.A_mix = self.mixer.A_mix
        self.A_secondary = self.mixer.A_secondary

        # Indicateurs cles
        m_p = self.nozzle.m_flow
        m_s = self.mixer.Inlet_secondary.F
        if m_p > 1e-9:
            self.entrainment_ratio = m_s / m_p
        else:
            self.entrainment_ratio = 0.0
        if self.Inlet_secondary.P and self.Inlet_secondary.P > 0:
            self.compression_ratio = self.Outlet.P / self.Inlet_secondary.P
        else:
            self.compression_ratio = None

        self.df = pd.DataFrame(
            {'Ejector': [self.Timestamp, self.Inlet_primary.fluid,
                         m_p, m_s, m_p + m_s,
                         self.Inlet_primary.P / 1e5,
                         self.Inlet_secondary.P / 1e5,
                         self.Outlet.P / 1e5,
                         self.entrainment_ratio, self.compression_ratio]},
            index=['Timestamp', 'fluid', 'm_primary', 'm_secondary', 'm_total',
                   'Pp_bar', 'Ps_bar', 'Pout_bar',
                   'entrainment_ratio', 'compression_ratio'])
