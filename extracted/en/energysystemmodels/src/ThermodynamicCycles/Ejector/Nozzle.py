"""Nozzle -- tuyere (Modelica Ejector.Nozzle).

Detente d'un fluide haute pression vers basse pression avec acceleration.
Le fluide est suppose initialement au repos (v_a = 0).

Equations :
    P_a, h_a -> S_a (entropie a l'aspiration)
    h_iso_b = h(P_b, S_a)              (etat isentropique apres detente)
    h_b = h_a - epsilon_s * (h_a - h_iso_b)    (h_b est l'enthalpie reelle)
    v_1^2 / 2 = epsilon_s * (h_a - h_iso_b)    (vitesse en sortie)
    m_flow = v_1 * rho_b * A           (continuite)

Convention Python :
    Inlet  -> port_a (entree HP, fluide au repos)
    Outlet -> port_b (sortie BP, fluide accelere)

Entrees obligatoires (corrige le 28/09/2026) : Inlet.fluid, Inlet.P, Inlet.h
et Outlet.P. Une entree absente leve `ValueError` en la nommant (auparavant
`TypeError: PropsSI(): incompatible function arguments`, brut, de CoolProp),
et une pression aval >= pression amont aussi (auparavant vitesse nulle sans
message). `Outlet.T` est calcule (`Outlet.calculate_properties()`).

VALIDATION (test/ThermodynamicCycles/test_nozzle_moran_2003.py, 07/12/2026)
-------------------------------------------------------------------------
Moran, Shapiro, Munson & DeWitt, *Introduction to Thermal Systems
Engineering* (2003) (`moran_2003`), Example 9.6 p. 313-315 (turbojet ideal),
relu sur la page : tuyere ISENTROPE de 77,2 a 11,8 lbf/in.2,
h4 = 449,5 Btu/lb, h5 = 265,8 Btu/lb, V5 = 3034 ft/s (entree au repos).
Etat 4 reconstruit en air reel CoolProp a partir de l'ecart publie
h4 - ha = 449,5 - 102,7 Btu/lb (etat a : 11,8 lbf/in.2, 430 degR ; les
enthalpies de reference du livre et de CoolProp different). Mesure avec
epsilon_s = 1 : h4 - h5 = 183,62 Btu/lb pour 183,7 ; V5 = 3032,2 ft/s
(-0,06 %). epsilon_s < 1 : pas d'exemple chiffre, NON VALIDE.
Scene PyqtSimulator « Tuyere de turboreacteur (Moran 2003 ex. 9.6) »
(famille « 1 - Cycles thermodynamiques »), noeud existant.
"""

from ThermodynamicCycles.FluidPort.FluidPort import FluidPort, ThermoPropsSI
import math
import pandas as pd


class Object:
    INTERFACE = {
        'titre': "Tuyère d'éjecteur",
        'entrees': ['Inlet'], 'sorties': ['Outlet'],
        'parametres': [
            {'k': 'epsilon_s', 'l': 'Rendement isentropique', 'u': '-', 'defaut': 0.7},
            {'k': 'A', 'l': 'Section de sortie', 'u': 'm2', 'defaut': 0.001},
        ],
        'choix': [],
        'resultats': [
            {'k': 'v_1', 'l': 'Vitesse de sortie', 'u': 'm/s'},
            {'k': 'm_flow', 'l': 'Débit massique', 'u': 'kg/s'},
            {'k': 'x', 'l': 'Titre vapeur en sortie', 'u': '-'},
        ],
    }

    def __init__(self):
        self.Timestamp = None

        self.Inlet = FluidPort()
        self.Outlet = FluidPort()

        self.epsilon_s = 0.7          # rendement isentropique
        self.A = 1e-3                 # section sortie (m2)

        # Sorties
        self.v_1 = None               # vitesse sortie (m/s)
        self.m_flow = None            # debit massique (kg/s)
        self.x = None                 # titre vapeur en sortie
        self.df = []

    def calculate(self):
        fluid = self.Inlet.fluid
        P_a = self.Inlet.P
        h_a = self.Inlet.h
        P_b = self.Outlet.P
        manquants = [nom for nom, val in (("Inlet.fluid", fluid),
                                          ("Inlet.P", P_a),
                                          ("Inlet.h", h_a),
                                          ("Outlet.P (pression aval)", P_b))
                     if val is None]
        if manquants:
            raise ValueError(
                "Nozzle : entree(s) obligatoire(s) non renseignee(s) : %s."
                % ", ".join(manquants))
        if P_b >= P_a:
            raise ValueError(
                "Nozzle : pression aval %.6g Pa >= pression amont %.6g Pa -- "
                "aucune detente, la tuyere n'accelere pas le fluide."
                % (P_b, P_a))

        S_a = ThermoPropsSI('S', 'P', P_a, 'H', h_a, fluid)
        h_iso_b = ThermoPropsSI('H', 'P', P_b, 'S', S_a, fluid)

        # Vitesse sortie
        delta_h = max(0.0, h_a - h_iso_b)
        self.v_1 = math.sqrt(2 * self.epsilon_s * delta_h)

        # Enthalpie sortie reelle
        h_b = h_a - self.epsilon_s * delta_h

        # Densite sortie
        rho_b = ThermoPropsSI('D', 'P', P_b, 'H', h_b, fluid)

        # Debit
        self.m_flow = self.v_1 * rho_b * self.A

        # Titre vapeur sortie
        try:
            h_l = ThermoPropsSI('H', 'P', P_b, 'Q', 0, fluid)
            h_v = ThermoPropsSI('H', 'P', P_b, 'Q', 1, fluid)
            self.x = max(0.0, min(1.0, (h_b - h_l) / (h_v - h_l)))
        except Exception:
            self.x = None

        self.Outlet.fluid = fluid
        self.Outlet.h = h_b
        self.Outlet.F = self.m_flow
        self.Inlet.F = self.m_flow
        self.Outlet.calculate_properties()

        self.df = pd.DataFrame(
            {'Nozzle': [self.Timestamp, fluid, P_a / 1e5, P_b / 1e5,
                        self.v_1, self.m_flow, self.x, rho_b]},
            index=['Timestamp', 'fluid', 'Pa_bar', 'Pb_bar',
                   'v1_ms', 'm_flow_kgs', 'x_out', 'rho_out'])
