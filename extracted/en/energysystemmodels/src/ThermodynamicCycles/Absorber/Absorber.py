"""Absorber d'une machine a absorption -- COMPOSANT modulaire, TOUT COUPLE.

La solution PAUVRE en refrigerant absorbe la vapeur de refrigerant (evaporateur) et
redevient RICHE, en rejetant Qa. Fonctionne pour tout couple via `pair`.
Bilans (w = fraction massique de refrigerant) :
    m_poor + m_refrig = m_rich
    m_poor*(1-w_poor) = m_rich*(1-w_rich)      (absorbant conserve)
    Qa = m_poor*h_poor + m_refrig*h_vap - m_rich*h_rich

Sortie riche, deux regles (`w_rich_mode`) :
    'mass_balance' (defaut, historique) : w_rich deduit du bilan d'absorbant --
        conservation exacte, quel que soit l'etat des entrees ;
    'equilibrium' : w_rich = solution SATUREE a (T_abs, P_evap) -- hypothese de
        l'absorbeur ideal, la meme que l'assemblage de reference
        (`test_AbsorptionModular.solve_cycle` : w_rich = pair.w_rich(Ta, P_evap)).
        C'est la regle d'une BOUCLE fermee : avec
        le bilan seul, tout w_rich est un point fixe (la boucle ne le corrige
        jamais) et le resultat dependrait de l'estimation de depart. Le
        desequilibre du bilan d'absorbant est alors MESURE
        (`absorbent_imbalance_kgs`) : nul au point fixe de la boucle.

Refus (VB39, 23/12/2026) : solution cristallisee a l'entree (T, w_poor) ou a la
sortie (T_abs, w_rich), si le couple fournit `verifier_solution` (NH3-LiNO3).

Ports :
    Solution_Inlet = solution pauvre (.w_refrig, T)
    Vapor_Inlet    = refrigerant vapeur (evaporateur)
    Outlet         = solution riche (w_rich, T_abs)

VALIDATION (09/12/2026, VA112) : ASHRAE Handbook Fundamentals (SI) 2021,
ch. 2, Tables 6-8 p. 2.18 (simple effet H2O/LiBr, Fig. 20). Mode
'mass_balance', solution forte a l'enthalpie de 62,4 degC (detendeur
adiabatique) : w_rich 59,59 % LiBr pour 59,6 ; Q_abs 2975 kW pour 2984
(-0,3 %). Mode 'equilibrium' : 60,5 % LiBr a (40,7 degC ; 0,697 kPa) pour
59,6 publie -- ecart de proprietes du couple, DOCUMENTE, NON CORRIGE.
Test : test/ThermodynamicCycles/test_absorbeur_ashrae_table8.py.
"""
from ThermodynamicCycles.FluidPort.FluidPort import FluidPort
from ThermodynamicCycles.AbsorptionChiller.WorkingPairs import LiBrH2OPair
import pandas as pd


class Object:
    INTERFACE = {'titre': 'Absorbeur LiBr-H2O', 'entrees': ['Solution_Inlet', 'Vapor_Inlet'], 'sorties': ['Outlet'], 'parametres': [{'k': 'T_abs_degC', 'l': "Température d'absorption", 'u': '°C', 'defaut': 35.0}, {'k': 'P_evap_kPa', 'l': "Pression d'évaporation", 'u': 'kPa', 'defaut': 0.697}], 'choix': [{'k': 'w_rich_mode', 'l': 'Fraction de la solution riche', 'options': ['mass_balance', 'equilibrium'], 'defaut': 'mass_balance'}], 'resultats': [{'k': 'Qa_W', 'l': "Puissance d'absorption rejetée", 'u': 'W'}, {'k': 'w_rich', 'l': 'Fraction massique solution riche', 'u': '-'}, {'k': 'w_poor', 'l': 'Fraction massique solution pauvre', 'u': '-'}, {'k': 'mdot_rich', 'l': 'Débit de solution riche', 'u': 'kg/s'}, {'k': 'mdot_refrig', 'l': 'Débit de vapeur absorbée', 'u': 'kg/s'}, {'k': 'absorbent_imbalance_kgs', 'l': "Déséquilibre de bilan d'absorbant", 'u': 'kg/s'}]}

    def __init__(self):
        self.Timestamp = None
        self.Solution_Inlet = FluidPort(fluid='water')
        self.Vapor_Inlet = FluidPort(fluid='water')
        self.Outlet = FluidPort(fluid='water')

        self.pair = LiBrH2OPair()
        self.T_abs_degC = 35.0
        self.P_evap_kPa = None
        self.w_rich_mode = 'mass_balance'
        self.absorbent_imbalance_kgs = None

        self.w_poor = None; self.w_rich = None
        self.mdot_poor = None; self.mdot_refrig = None; self.mdot_rich = None
        self.Qa_W = None; self.df = None

    def calculate(self):
        Ta = self.T_abs_degC
        p = self.pair
        self.w_poor = getattr(self.Solution_Inlet, 'w_refrig', None)
        if self.w_poor is None:
            raise ValueError("Absorber: la solution pauvre d'entree doit porter .w_refrig")
        self.w_rich = p.w_rich(Ta, self.P_evap_kPa)

        self.mdot_poor = self.Solution_Inlet.F
        self.mdot_refrig = self.Vapor_Inlet.F
        self.mdot_rich = self.mdot_poor + self.mdot_refrig
        if self.w_rich_mode == 'mass_balance':
            # coherence : w_rich impose par le bilan de masse (absorbant conserve)
            self.w_rich = 1.0 - self.mdot_poor * (1.0 - self.w_poor) / self.mdot_rich
        elif self.w_rich_mode != 'equilibrium':
            raise ValueError("Absorber: w_rich_mode inconnu %r ('mass_balance' ou "
                             "'equilibrium')" % (self.w_rich_mode,))
        self.absorbent_imbalance_kgs = (self.mdot_poor * (1.0 - self.w_poor)
                                        - self.mdot_rich * (1.0 - self.w_rich))

        T_in = self.Solution_Inlet.T - 273.15 if self.Solution_Inlet.T else Ta
        T_vap = self.Vapor_Inlet.T - 273.15 if self.Vapor_Inlet.T else Ta
        # Cristallisation (VB39) : seulement si le couple sait la calculer
        verifier = getattr(p, 'verifier_solution', None)
        if verifier is not None:
            verifier(T_in, self.w_poor, "entrée de l'absorbeur")
            verifier(Ta, self.w_rich, "sortie de l'absorbeur")
        h_poor = p.h_sol(T_in, self.w_poor)
        h_rich = p.h_sol(Ta, self.w_rich)
        h_vap = (self.Vapor_Inlet.h / 1000.0 if self.Vapor_Inlet.h else p.h_vap(T_vap))
        self.Qa_W = (self.mdot_poor * h_poor + self.mdot_refrig * h_vap
                     - self.mdot_rich * h_rich) * 1000.0

        self.Outlet.fluid = p.refrigerant
        self.Outlet.F = self.mdot_rich
        self.Outlet.w_refrig = self.w_rich
        self.Outlet.T = Ta + 273.15

        self.df = pd.DataFrame(
            {'Absorber': [self.Timestamp, p.name, round(Ta, 2), round(self.w_poor, 4),
                          round(self.w_rich, 4), round(self.mdot_rich, 6),
                          round(self.Qa_W / 1000.0, 3)]},
            index=['Timestamp', 'pair', 'T_abs_C', 'w_poor', 'w_rich',
                   'mdot_rich_kgs', 'Qa_kW'])
