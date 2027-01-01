"""Desorber (generateur) d'une machine a absorption -- COMPOSANT modulaire, TOUT COUPLE.

Chauffe la solution RICHE en refrigerant par Qg : une partie du refrigerant se
vaporise et la solution restante devient PAUVRE en refrigerant. Fonctionne pour
n'importe quel couple via un fournisseur `pair` (LiBr-H2O, NH3-H2O, NH3-LiNO3...).

Bilans (w = fraction massique de refrigerant ; absorbant non volatil conserve) :
    m_rich*(1-w_rich) = m_poor*(1-w_poor)             (absorbant)
    m_refrig = m_rich - m_poor
    Qg = m_refrig*h_vap + m_poor*h_poor - m_rich*h_rich

Ports :
    Inlet           = solution riche (porte .w_refrig, T, F)
    Solution_Outlet = solution pauvre (w_poor, T_gen)
    Vapor_Outlet    = refrigerant vapeur (a T_gen et P_cond)

Etat de la vapeur (`vapor_state`), VB39, 23/12/2026 :
    'superheated' (defaut) : h_vap = pair.h_vap(T_gen, P_cond). La vapeur quitte
        le generateur a T_gen SOUS P_cond : elle est surchauffee.
    'saturated' (calcul d'avant, bit a bit) : h_vap = pair.h_vap(T_gen), vapeur
        saturee a T_gen. Pour l'ammoniac, c'est la vapeur a Psat(100 degC) =
        62,6 bar au lieu de 11,67 : 1237 kJ/kg au lieu de 1478 (NH3-LiNO3), et
        un COP qui monte sans fin avec T_gen. Convention de Sun 1998 (Table 4
        p. 362, h1 = 1448,44 kJ/kg = vapeur saturee de son eq. 17 a 100 degC).
    LiBr-H2O : aucun effet, son h_vap = 2501 + 1,88 T ne depend pas de P.

Refus nommes (ValueError, resultats vides) : generateur trop froid (w_poor >=
w_rich : rien ne se vaporise, le debit de vapeur serait negatif) ; solution
pauvre cristallisee a T_gen si le couple sait le dire (NH3-LiNO3).

VALIDATION (09/12/2026, VA75) : ASHRAE Handbook-Fundamentals 2021 (SI),
ch. 2, Tables 7-8 p. 2.18 (``ashrae_fundamentals_2021``, relues), generateur
de la machine LiBr-H2O a simple effet : solution diluee 12 kg/s a 59,6 %
entrant a 76,1 degC (t_weak,sol), generateur a 103,5 degC (t_strong,gen),
condenseur 10,2 kPa.
    grandeur          publie     calcule    ecart
    X concentre       64,6 %     64,60 %    0,00 point
    m solution conc.  11,06      11,07      +0,10 %
    m vapeur          0,93       0,929      -0,06 %
    Q_gen (kW)        3158       3145,5     -0,40 %
Vapeur sortie prise a T_gen (l'ouvrage ne publie pas h_vapor,gen).
Test : test/ThermodynamicCycles/test_desorber_ashrae_2021_table8.py.

VALIDATION de la vapeur surchauffee (23/12/2026, VB39) : Tillner-Roth & Friend
1998 (``tillner_roth_friend_1998``), Table 5 p. 88-90, ammoniac de 0,5 a 1,5 MPa
et 75 a 125 degC, a 0,4 kJ/kg pres (`WorkingPairs_NH3LiNO3.NH3LiNO3Pair.h_vap`).
Test : test/Reference/test_vb39_absorption_ammoniac.py.
"""
from ThermodynamicCycles.FluidPort.FluidPort import FluidPort
from ThermodynamicCycles.AbsorptionChiller.WorkingPairs import LiBrH2OPair
import pandas as pd


class Object:
    INTERFACE = {'titre': 'Désorbeur (générateur) LiBr-H2O', 'entrees': ['Inlet'], 'sorties': ['Solution_Outlet', 'Vapor_Outlet'], 'parametres': [{'k': 'T_gen_degC', 'l': 'Température de génération', 'u': '°C', 'defaut': 90.0}, {'k': 'P_cond_kPa', 'l': 'Pression de condensation', 'u': 'kPa', 'defaut': 7.38}], 'choix': [{'k': 'vapor_state', 'l': 'État de la vapeur produite', 'options': ['superheated', 'saturated'], 'defaut': 'superheated'}], 'resultats': [{'k': 'Qg_W', 'l': 'Puissance de génération', 'u': 'W'}, {'k': 'w_rich', 'l': 'Fraction massique solution riche', 'u': '-'}, {'k': 'w_poor', 'l': 'Fraction massique solution pauvre', 'u': '-'}, {'k': 'mdot_poor', 'l': 'Débit de solution pauvre', 'u': 'kg/s'}, {'k': 'mdot_refrig', 'l': 'Débit de vapeur produite', 'u': 'kg/s'}]}

    def __init__(self):
        self.Timestamp = None
        self.Inlet = FluidPort(fluid='water')
        self.Solution_Outlet = FluidPort(fluid='water')
        self.Vapor_Outlet = FluidPort(fluid='water')

        self.pair = LiBrH2OPair()      # fournisseur de couple (defaut LiBr-H2O)
        self.T_gen_degC = 90.0
        self.P_cond_kPa = None
        self.vapor_state = 'superheated'   # 'saturated' : calcul d'avant VB39

        self.w_rich = None; self.w_poor = None
        self.mdot_rich = None; self.mdot_poor = None; self.mdot_refrig = None
        self.Qg_W = None; self.df = None

    def _vider(self):
        """Aucun resultat perime apres un refus. `_F` : sans relancer l'aval."""
        self.w_rich = self.w_poor = None
        self.mdot_rich = self.mdot_poor = self.mdot_refrig = None
        self.Qg_W = None; self.df = None
        self.Solution_Outlet._F = None
        self.Solution_Outlet.w_refrig = None
        self.Solution_Outlet.T = None
        self.Vapor_Outlet._F = None
        self.Vapor_Outlet.h = None

    def calculate(self):
        try:
            self._calculate()
        except Exception:
            self._vider()
            raise

    def _calculate(self):
        if self.vapor_state not in ('superheated', 'saturated'):
            raise ValueError("Desorber: vapor_state inconnu %r ('superheated' ou "
                             "'saturated')" % (self.vapor_state,))
        Tg = self.T_gen_degC
        p = self.pair
        self.w_rich = getattr(self.Inlet, 'w_refrig', None)
        if self.w_rich is None:
            raise ValueError("Desorber: la solution riche d'entree doit porter .w_refrig")
        self.w_poor = p.w_poor(Tg, self.P_cond_kPa)
        if self.w_poor >= self.w_rich:
            raise ValueError(
                "Désorbeur : générateur trop froid. À %.2f °C et %.2f kPa, la solution "
                "%s en équilibre contient %.4f de réfrigérant (w_poor), autant ou plus "
                "que la solution riche entrante (w_rich = %.4f) : aucune vapeur n'est "
                "produite. Augmenter T_gen_degC ou baisser P_cond_kPa."
                % (Tg, self.P_cond_kPa, p.name, self.w_poor, self.w_rich))
        verifier = getattr(p, 'verifier_solution', None)
        if verifier is not None:
            verifier(Tg, self.w_poor, "sortie du générateur")

        self.mdot_rich = self.Inlet.F
        self.mdot_poor = self.mdot_rich * (1.0 - self.w_rich) / (1.0 - self.w_poor)
        self.mdot_refrig = self.mdot_rich - self.mdot_poor

        T_in = self.Inlet.T - 273.15 if self.Inlet.T else Tg
        h_rich = p.h_sol(T_in, self.w_rich)
        h_poor = p.h_sol(Tg, self.w_poor)
        h_vap = (p.h_vap(Tg) if self.vapor_state == 'saturated'
                 else p.h_vap(Tg, self.P_cond_kPa))
        self.Qg_W = (self.mdot_refrig * h_vap + self.mdot_poor * h_poor
                     - self.mdot_rich * h_rich) * 1000.0

        self.Solution_Outlet.fluid = p.refrigerant
        self.Solution_Outlet.F = self.mdot_poor
        self.Solution_Outlet.w_refrig = self.w_poor
        self.Solution_Outlet.T = Tg + 273.15
        self.Vapor_Outlet.fluid = p.refrigerant
        self.Vapor_Outlet.F = self.mdot_refrig
        self.Vapor_Outlet.h = h_vap * 1000.0

        self.df = pd.DataFrame(
            {'Desorber': [self.Timestamp, p.name, round(Tg, 2), round(self.w_rich, 4),
                          round(self.w_poor, 4), round(self.mdot_refrig, 6),
                          round(self.Qg_W / 1000.0, 3)]},
            index=['Timestamp', 'pair', 'T_gen_C', 'w_rich', 'w_poor',
                   'mdot_refrig_kgs', 'Qg_kW'])
