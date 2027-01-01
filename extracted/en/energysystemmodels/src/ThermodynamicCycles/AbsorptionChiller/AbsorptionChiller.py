"""AbsorptionChiller -- machine frigorifique a absorption LiBr-H2O (simple effet).

Froid PILOTE PAR LA CHALEUR (chaleur fatale, eau chaude, vapeur) au lieu de
l'electricite : cle de la trigeneration / valorisation de chaleur fatale.

Thermodynamique du couple LiBr-H2O : module `LiBrH2O` (equations d'equilibre
ASHRAE, cf. support Thermoptim MINES ParisTech). Le cycle simple effet enchaine :
    - EVAPORATEUR (T_evap) : l'eau refrigerant s'evapore -> effet de froid ;
    - ABSORBEUR (T_abs, P_evap) : la solution DILUEE absorbe la vapeur -> titre
      d'equilibre X_dilue ;
    - GENERATEUR (T_gen, P_cond) : la chaleur motrice desorbe l'eau -> solution
      CONCENTREE X_concentre (P_cond = saturation eau a T_cond) ;
    - CONDENSEUR (T_cond) : l'eau desorbee condense, rejetee vers le refroidissement.
La difference X_concentre - X_dilue = "plage de degazage" pilote la circulation.

COP = Q_froid / Q_generateur. Le COP reversible d'un frigo a absorption est le
produit d'un COP de Carnot (frigo) et d'un rendement de Carnot (moteur) :
    COP_rev = [T_E/(T_C - T_E)] * [(T_G - T_A)/T_G]   (temperatures absolues)
    COP = eta_II * COP_rev   (eta_II ~ 0.4-0.5 pour un simple effet -> COP ~0.7)
La GEOMETRIE du cycle (pressions, titres, degazage, taux de circulation) est,
elle, calculee rigoureusement depuis l'equilibre LiBrH2O.

NOTE (honnete) : un bilan enthalpique complet Q_gen = f(h_vapeur, h_solution)
exige un MEME datum d'enthalpie entre l'eau (CoolProp 'Water') et la solution
(CoolProp INCOMP::LiBr), qui different -> non fait ici sans la correlation
d'enthalpie ASHRAE Fundamentals Ch.30 referencee a l'eau. Q_froid est calcule
rigoureusement (refrigerant eau), le COP via eta_II * COP_rev (valide ~0.7).

VALIDATION (09/12/2026, VA67) -- PARTIELLE
------------------------------------------
ASHRAE Handbook-Fundamentals 2021 (SI), ch. 2, Tables 7 et 8 p. 2.18
(``ashrae_fundamentals_2021``, relu) : chiller simple effet a 2148 kW,
t_vapeur,evap 1,8 degC, t_liq,cond 46,2 degC, solution diluee 59,6 % a
40,7 degC, concentree 64,6 % a 103,5 degC, m_refr 0,93 kg/s, m_diluee 12 kg/s,
COP 0,68. Avec ces quatre temperatures :

    grandeur               classe     publie    ecart
    P_evap (kPa)           0,696      0,697     -0,15 %
    P_cond (kPa)           10,203     10,2      +0,03 %
    X concentre (%)        64,60      64,6      0,00 point
    X dilue (%)            60,51      59,6      +0,91 point  (DOCUMENTE)
    degazage (point)       4,09       5,0       -18 %
    circulation_ratio      15,80      12,9      +22 %  (= m_diluee/m_refr)
    COP (eta_II = 0,46)    0,475      0,68      COP NON CALCULE PAR LE CYCLE

Causes ecrites, non corrigees (le defaut reste identique au bit pres) :
* l'ouvrage resout avec la correlation de Hellman et Grossman (1996), la
  classe avec les equations (1)-(2) du ch. 30 (via Thermoptim) ;
* la classe calcule P depuis CoolProp, puis t' par l'inverse de l'eq. (1),
  qui donne 1,05 degC pour 0,697 kPa au lieu de 1,8 degC (l'eq. (1) est 5,7 %
  au-dessus de la saturation IAPWS a 1,8 degC) : le titre dilue en herite ;
* ``circulation_ratio`` = X_conc/(X_conc - X_dil) est le debit de solution
  DILUEE par kg de refrigerant (12/0,93 = 12,9 dans l'ouvrage), pas de
  solution concentree comme l'ecrivait le commentaire ;
* le COP vient de eta_II . COP_rev : il faudrait eta_II = 0,659 pour 0,68.
Test : test/ThermodynamicCycles/test_absorption_chiller_ashrae_2021_table8.py.

LIMITE (VB39, 23/12/2026) : T_evap_degC < 0 est refuse (ValueError), le
refrigerant est l'eau.
Refuses aussi (VB49) : evaporation au moins aussi chaude que la condensation,
generateur pas plus chaud que l'absorbeur, solution qui ne degaze pas (titre
concentre <= titre dilue). Un titre hors de 45-70 % (domaine de LiBrH2O) est
ramene a la borne avec un avertissement, sans taux de circulation.

Convention Python (patron ThermodynamicCycles) :
    ChilledWater_Inlet / _Outlet = eau glacee produite (effet de froid)
    P_el / Q flows scalaires pour generateur (chaleur motrice) et rejet.
"""

from ThermodynamicCycles.FluidPort.FluidPort import FluidPort
from ThermodynamicCycles.AbsorptionChiller import LiBrH2O
from CoolProp.CoolProp import PropsSI
import warnings

import pandas as pd

from ThermodynamicCycles.recalcul import refuser


class Object:
    INTERFACE = {'titre': 'Groupe froid à absorption LiBr-eau simple effet', 'entrees': ['ChilledWater_Inlet'], 'sorties': ['ChilledWater_Outlet'], 'parametres': [{'k': 'T_evap_degC', 'l': "Température d'évaporation", 'u': '°C', 'defaut': 5.0}, {'k': 'T_cond_degC', 'l': 'Température de condensation', 'u': '°C', 'defaut': 35.0}, {'k': 'T_abs_degC', 'l': "Température d'absorption", 'u': '°C', 'defaut': 35.0}, {'k': 'T_gen_degC', 'l': 'Température du générateur', 'u': '°C', 'defaut': 90.0}, {'k': 'eta_II', 'l': 'Rendement exergétique (2nd principe)', 'u': '', 'defaut': 0.46}, {'k': 'COP', 'l': 'COP imposé (prioritaire sur eta_II)', 'u': '', 'defaut': None}, {'k': 'Q_evap_W', 'l': 'Capacité de froid', 'u': 'W', 'defaut': 100000.0}, {'k': 'T_chilled_out_degC', 'l': 'Consigne de départ eau glacée', 'u': '°C', 'defaut': None}], 'choix': [], 'resultats': [{'k': 'Q_evap', 'l': 'Froid produit', 'u': 'W'}, {'k': 'Q_gen', 'l': 'Chaleur motrice au générateur', 'u': 'W'}, {'k': 'Q_reject', 'l': 'Chaleur rejetée (condenseur + absorbeur)', 'u': 'W'}, {'k': 'COP_out', 'l': 'COP retenu', 'u': ''}, {'k': 'COP_rev', 'l': 'COP réversible', 'u': ''}, {'k': 'X_dilute', 'l': 'Concentration LiBr solution diluée', 'u': '%'}, {'k': 'X_concentrated', 'l': 'Concentration LiBr solution concentrée', 'u': '%'}, {'k': 'circulation_ratio', 'l': 'Taux de circulation', 'u': 'kg/kg'}]}

    def __init__(self):
        self.Timestamp = None

        self.ChilledWater_Inlet = FluidPort(fluid='water')   # eau glacee (retour chaud)
        self.ChilledWater_Outlet = FluidPort(fluid='water')  # eau glacee (depart froid)

        # --- Temperatures caracteristiques du cycle (degC) ---
        self.T_evap_degC = 5.0     # evaporateur (froid produit)
        self.T_cond_degC = 35.0    # condenseur (rejet)
        self.T_abs_degC = 35.0     # absorbeur (rejet)
        self.T_gen_degC = 90.0     # generateur (chaleur motrice)

        # --- Performance ---
        self.eta_II = 0.46         # rendement 2nd principe (simple effet ~0.4-0.5)
        self.COP = None            # si impose, prioritaire sur eta_II

        # --- Dimensionnement : capacite froid OU eau glacee (Inlet.F + setpoint) ---
        self.Q_evap_W = 100.0e3    # capacite de froid (W) ; ignoree si eau glacee pilote
        self.T_chilled_out_degC = None  # consigne depart eau glacee (si Inlet.F fourni)

        # --- Sorties ---
        self.COP_rev = None
        self.COP_out = None
        self.Q_gen = None          # W chaleur motrice au generateur
        self.Q_reject = None       # W rejetes (condenseur + absorbeur)
        self.Q_evap = None         # W froid produit
        self.P_evap_kPa = None
        self.P_cond_kPa = None
        self.X_dilute = None       # % LiBr solution diluee (absorbeur)
        self.X_concentrated = None # % LiBr solution concentree (generateur)
        self.degassing_range = None
        self.circulation_ratio = None   # kg solution / kg refrigerant
        self.df = []

    def _refuser(self, message):
        self.P_evap_kPa = self.P_cond_kPa = self.degassing_range = None
        refuser(self, "AbsorptionChiller : " + message, sorties=('ChilledWater_Outlet',))

    def calculate(self):
        Te, Tc, Ta, Tg = self.T_evap_degC, self.T_cond_degC, self.T_abs_degC, self.T_gen_degC
        try:
            LiBrH2O.verifier_evaporateur(T_evap_degC=Te)      # l'eau gele a 0 degC (VB39)
        except ValueError:
            for nom in ('COP_rev', 'COP_out', 'Q_gen', 'Q_reject', 'Q_evap', 'P_evap_kPa',
                        'P_cond_kPa', 'X_dilute', 'X_concentrated', 'degassing_range',
                        'circulation_ratio'):
                setattr(self, nom, None)
            self.df = []
            self.ChilledWater_Outlet._F = None
            self.ChilledWater_Outlet.h = None
            raise

        if Te >= Tc:
            self._refuser("T_evap_degC = %g >= T_cond_degC = %g : pas de cycle frigorifique" % (Te, Tc))
        if Tg <= Ta:
            self._refuser("T_gen_degC = %g <= T_abs_degC = %g : le generateur ne peut pas "
                          "regenerer la solution" % (Tg, Ta))

        # --- COP reversible (Carnot frigo x Carnot moteur) ---
        TeK, TcK, TaK, TgK = Te + 273.15, Tc + 273.15, Ta + 273.15, Tg + 273.15
        self.COP_rev = (TeK / (TcK - TeK)) * ((TgK - TaK) / TgK)
        self.COP_out = self.COP if self.COP is not None else self.eta_II * self.COP_rev

        # --- Geometrie du cycle depuis l'equilibre LiBrH2O ---
        self.P_evap_kPa = PropsSI('P', 'T', TeK, 'Q', 1, 'water') / 1000.0
        self.P_cond_kPa = PropsSI('P', 'T', TcK, 'Q', 1, 'water') / 1000.0
        t_ref_evap = LiBrH2O.refrig_temp_from_pressure(self.P_evap_kPa)
        t_ref_cond = LiBrH2O.refrig_temp_from_pressure(self.P_cond_kPa)
        # absorbeur a T_abs sous P_evap -> solution diluee ; generateur a T_gen sous P_cond -> concentree
        self.X_dilute = LiBrH2O.concentration(Ta, t_ref_evap)
        self.X_concentrated = LiBrH2O.concentration(Tg, t_ref_cond)
        self.degassing_range = self.X_concentrated - self.X_dilute
        if self.degassing_range <= 0:
            self._refuser("T_gen_degC = %g trop bas : la solution sort du generateur a %.2f %% de LiBr "
                          "pour %.2f %% a l'absorbeur, aucun refrigerant n'est degaze"
                          % (Tg, self.X_concentrated, self.X_dilute))
        bornes = [n for n, x in (('X_dilute', self.X_dilute), ('X_concentrated', self.X_concentrated))
                  if not LiBrH2O.X_MIN + 1e-6 < x < LiBrH2O.X_MAX - 1e-6]
        if bornes:
            warnings.warn("AbsorptionChiller : %s hors du domaine des equations LiBr-H2O (%g a %g %%), "
                          "ramene a la borne ; taux de circulation non calcule (T_gen %g, T_cond %g, "
                          "T_abs %g, T_evap %g degC)" % (' et '.join(bornes), LiBrH2O.X_MIN,
                                                         LiBrH2O.X_MAX, Tg, Tc, Ta, Te), stacklevel=2)
        if not bornes:
            # kg de solution DILUEE pompee par kg de refrigerant desorbe
            # (X_conc / degazage ; VA67 : 12/0,93 = 12,9 dans ASHRAE 2021 Table 8)
            self.circulation_ratio = self.X_concentrated / self.degassing_range
        else:
            self.circulation_ratio = None

        # --- Effet de froid ---
        if self.T_chilled_out_degC is not None and self.ChilledWater_Inlet.F is not None:
            cp = PropsSI('C', 'T', self.ChilledWater_Inlet.T, 'P',
                         self.ChilledWater_Inlet.P or 2e5, 'water')
            self.Q_evap = self.ChilledWater_Inlet.F * cp * (
                self.ChilledWater_Inlet.T - 273.15 - self.T_chilled_out_degC)
        else:
            self.Q_evap = self.Q_evap_W

        # --- Bilan energie via COP ---
        self.Q_gen = self.Q_evap / self.COP_out if self.COP_out > 0 else float('inf')
        self.Q_reject = self.Q_gen + self.Q_evap   # pompe negligee

        # --- Eau glacee en sortie ---
        self.ChilledWater_Outlet.fluid = 'water'
        self.ChilledWater_Outlet.F = self.ChilledWater_Inlet.F
        self.ChilledWater_Outlet.P = self.ChilledWater_Inlet.P
        if self.T_chilled_out_degC is not None:
            self.ChilledWater_Outlet.h = PropsSI(
                'H', 'T', self.T_chilled_out_degC + 273.15,
                'P', self.ChilledWater_Inlet.P or 2e5, 'water')
        elif (self.ChilledWater_Inlet.F and self.ChilledWater_Inlet.h is not None):
            # Capacite imposee (Q_evap_W) et eau glacee reliee (item 16,
            # 2026-12-01) : bilan de l'evaporateur, h_out = h_in - Q / F.
            self.ChilledWater_Outlet.h = (self.ChilledWater_Inlet.h
                                          - self.Q_evap / self.ChilledWater_Inlet.F)

        self.df = pd.DataFrame(
            {'AbsorptionChiller': [
                self.Timestamp,
                round(self.Q_evap / 1000.0, 3),
                round(self.Q_gen / 1000.0, 3),
                round(self.Q_reject / 1000.0, 3),
                round(self.COP_out, 4),
                round(self.COP_rev, 4),
                round(self.P_evap_kPa, 4),
                round(self.P_cond_kPa, 4),
                round(self.X_dilute, 3),
                round(self.X_concentrated, 3),
                round(self.degassing_range, 3),
                round(self.circulation_ratio, 3) if self.circulation_ratio else None,
            ]},
            index=['Timestamp', 'Q_froid_kW', 'Q_generateur_kW', 'Q_rejet_kW',
                   'COP', 'COP_reversible', 'P_evap_kPa', 'P_cond_kPa',
                   'X_dilue_pct', 'X_concentre_pct', 'Plage_degazage_pct',
                   'Taux_circulation'])
