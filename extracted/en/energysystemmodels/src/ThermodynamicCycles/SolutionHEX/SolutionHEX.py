"""SolutionHEX -- echangeur de solution (SHE) d'une machine a absorption, TOUT COUPLE.

Prechauffe la solution RICHE (qui monte vers le generateur) avec la solution PAUVRE
chaude (qui redescend vers l'absorbeur) -> augmente le COP. Modele par efficacite E :
    Q      = E * Cmin * (T_hot_in - T_cold_in)
    T_cold_out = T_cold_in + Q / C_cold ;  T_hot_out = T_hot_in - Q / C_hot
avec C = m * cp_sol (cp fourni par le couple `pair`).

Deux methodes (`method`) :
    'enthalpy' (defaut depuis le 10/11/2026) : le meme modele par efficacite,
        ecrit sur les ENTHALPIES du couple (`pair.h_sol`) :
            Q_max = min(m_r*(h_r(T_p,in) - h_r,in), m_p*(h_p,in - h_p(T_r,in)))
            Q = E*Q_max ; h_r,out = h_r,in + Q/m_r ; h_p,out = h_p,in - Q/m_p
        Le bilan d'energie de l'echangeur est EXACT. Les temperatures de sortie
        s'obtiennent en inversant h_sol.
    'cp_constant' (historique, bit a bit) : formules ci-dessus avec cp pris aux
        temperatures d'ENTREE. Avec h_sol (polynome ASHRAE) pour relire les
        courants, la chaleur cedee par la solution pauvre n'egale plus celle
        recue par la riche. Mesure sur l'exemple LiBr-H2O de PyqtSimulator :
        3,38 kW recus contre 3,13 kW cedes, et 0,25 kW de bilan global de la
        machine non ferme.

Refus (VB39, 23/12/2026) : solution pauvre cristallisee a la sortie froide, si le
couple fournit `verifier_solution` (NH3-LiNO3, Infante Ferreira 1984).

Ports (porte .w_refrig) :
    Rich_Inlet / Rich_Outlet   = solution riche (froide -> prechauffee)
    Poor_Inlet / Poor_Outlet   = solution pauvre (chaude -> refroidie)

VALIDATION (09/12/2026, VA106) : ASHRAE Handbook Fundamentals (SI) 2021,
ch. 2, Tables 9-10 p. 2.19 (double effet H2O/LiBr, Fig. 21), echangeur basse
temperature (points 2-3 et 4-5). Avec E = (t4 - t5)/(t4 - t2) = 0,704,
methode 'enthalpy' : t5 58,81 degC pour 58,8, t3 75,61 degC pour 75,6,
Q 609 kW pour 617 (-1,3 %, polynome h_sol contre les h de la table).
ECART DE DEFINITION, DOCUMENTE, NON CORRIGE : le 0,6 de la Table 9 est le
rapport de temperatures du cote RICHE ((t3 - t2)/(t4 - t2) = 0,599) ; ici
E = Q/Q_max (C_min = solution pauvre). E = 0,6 saisi tel quel rend t3 =
70,7 degC au lieu de 75,6. Test :
test/ThermodynamicCycles/test_solution_hex_ashrae_table10.py.
"""
from ThermodynamicCycles.FluidPort.FluidPort import FluidPort
from ThermodynamicCycles.AbsorptionChiller.WorkingPairs import LiBrH2OPair
import pandas as pd
from ThermodynamicCycles.HEX.stream_table import completer, lignes_courant


def _T_from_h(pair, h_target, T_degC, w):
    """T (degC) telle que pair.h_sol(T, w) = h_target : Newton sur cp_sol."""
    for _ in range(50):
        dh = h_target - pair.h_sol(T_degC, w)
        if abs(dh) < 1e-10:
            return T_degC
        T_degC += dh / pair.cp_sol(T_degC, w)
    raise ValueError("SolutionHEX: inversion de h_sol non convergee (h = %.6g kJ/kg, "
                     "w = %.4f)" % (h_target, w))


class Object:
    INTERFACE = {
        'titre': 'Échangeur de solution LiBr-H2O',
        'entrees': ['Rich_Inlet', 'Poor_Inlet'], 'sorties': ['Rich_Outlet', 'Poor_Outlet'],
        'parametres': [
            {'k': 'effectiveness', 'l': "Efficacité de l'échangeur", 'u': '-', 'defaut': 0.7},
        ],
        'choix': [
            {'k': 'method', 'l': 'Méthode', 'options': ['enthalpy', 'cp_constant'], 'defaut': 'enthalpy'},
        ],
        'resultats': [
            {'k': 'Q_she_W', 'l': 'Puissance échangée', 'u': 'W'},
            {'k': 'T_rich_out_degC', 'l': 'Température de sortie de la solution riche', 'u': '°C'},
            {'k': 'T_poor_out_degC', 'l': 'Température de sortie de la solution pauvre', 'u': '°C'},
        ],
    }

    def __init__(self):
        self.Timestamp = None
        self.Rich_Inlet = FluidPort(fluid='water')
        self.Rich_Outlet = FluidPort(fluid='water')
        self.Poor_Inlet = FluidPort(fluid='water')
        self.Poor_Outlet = FluidPort(fluid='water')

        self.pair = LiBrH2OPair()
        self.effectiveness = 0.7
        self.method = 'enthalpy'
        self.Q_she_W = None
        self.T_rich_out_degC = None
        self.T_poor_out_degC = None
        self.df = None

    def calculate(self):
        p = self.pair
        E = self.effectiveness
        Tr_in = self.Rich_Inlet.T - 273.15
        Tp_in = self.Poor_Inlet.T - 273.15
        wr = getattr(self.Rich_Inlet, 'w_refrig')
        wp = getattr(self.Poor_Inlet, 'w_refrig')
        mr, mp = self.Rich_Inlet.F, self.Poor_Inlet.F

        if self.method == 'cp_constant':
            cpr = p.cp_sol(Tr_in, wr)
            cpp = p.cp_sol(Tp_in, wp)
            Cr, Cp = mr * cpr, mp * cpp
            Cmin = min(Cr, Cp)

            Q = E * Cmin * (Tp_in - Tr_in)         # chaud (pauvre) -> froid (riche)
            self.T_rich_out_degC = Tr_in + Q / Cr
            self.T_poor_out_degC = Tp_in - Q / Cp
        elif self.method == 'enthalpy':
            hr_in, hp_in = p.h_sol(Tr_in, wr), p.h_sol(Tp_in, wp)
            Q_max = min(mr * (p.h_sol(Tp_in, wr) - hr_in),
                        mp * (hp_in - p.h_sol(Tr_in, wp)))
            Q = E * Q_max
            self.T_rich_out_degC = _T_from_h(p, hr_in + Q / mr, Tr_in, wr)
            self.T_poor_out_degC = _T_from_h(p, hp_in - Q / mp, Tp_in, wp)
        else:
            raise ValueError("SolutionHEX: methode inconnue %r ('enthalpy' ou "
                             "'cp_constant')" % (self.method,))
        # Cristallisation (VB39) : la solution pauvre refroidie est le point le
        # plus expose du cycle ; seulement si le couple sait la calculer
        verifier = getattr(p, 'verifier_solution', None)
        if verifier is not None:
            T_froide = self.T_poor_out_degC
            try:
                verifier(T_froide, wp, "sortie froide de l'échangeur de solution")
            except ValueError:
                self.T_rich_out_degC = self.T_poor_out_degC = None
                self.Q_she_W = None; self.df = None
                for port in (self.Rich_Outlet, self.Poor_Outlet):
                    port._F = None; port.T = None; port.w_refrig = None
                raise
        self.Q_she_W = Q * 1000.0

        self.Rich_Outlet.fluid = p.refrigerant; self.Rich_Outlet.F = mr
        self.Rich_Outlet.w_refrig = wr; self.Rich_Outlet.T = self.T_rich_out_degC + 273.15
        self.Poor_Outlet.fluid = p.refrigerant; self.Poor_Outlet.F = mp
        self.Poor_Outlet.w_refrig = wp; self.Poor_Outlet.T = self.T_poor_out_degC + 273.15

        self.df = pd.DataFrame(
            {'SolutionHEX': [self.Timestamp, round(E, 3), round(self.T_rich_out_degC, 2),
                             round(self.T_poor_out_degC, 2), round(Q, 3)]},
            index=['Timestamp', 'effectiveness', 'T_rich_out_C', 'T_poor_out_C', 'Q_she_kW'])
        self.df = completer(
            self.df,
            lignes_courant("solution riche", self.Rich_Inlet, self.Rich_Outlet, self.Q_she_W, T_entree=Tr_in,
                           T_sortie=self.T_rich_out_degC),
            lignes_courant("solution pauvre", self.Poor_Inlet, self.Poor_Outlet, self.Q_she_W, T_entree=Tp_in,
                           T_sortie=self.T_poor_out_degC))
