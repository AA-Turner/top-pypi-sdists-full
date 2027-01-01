"""TurbineBlade -- turbine a aubes avec equation de Stodola
(Modelica RotatingMachines.TurbineBlade).

Differe de la turbine volumetrique : le debit est lie a la pression amont/aval
par l'equation de Stodola (ellipse) :  m_flow^2 = K * (P_a^2 - P_b^2) / T_a

Equations :
    m_flow^2 = K * (P_a^2 - P_b^2) / T_a    (Stodola)
    h_iso_b = h(P_b, S_a)
    h_b = h_a + (h_iso_b - h_a) * epsilon_s   (detente reelle)
    P_ext = -m_flow * (h_b - h_a)             (puissance recuperee, P_ext > 0)

Convention Python :
    Inlet  -> port_a (haute pression)
    Outlet -> port_b (basse pression)

DEUX MODES (`purpose`) -- corriges le 28/09/2026
-----------------------------------------------
* "simulation" : K est une DONNEE (coefficient de la machine, calee sur un
  point de fonctionnement connu) et le debit est un RESULTAT. K n'a plus de
  valeur par defaut : l'ancien defaut K = 1,0 donnait 149 276 kg/s pour de la
  vapeur 40 bar / 400 degC detendue a 10 bar (K ~ 1,1e-9 pour 5 kg/s), sans
  avertissement. Un K absent leve `ValueError`.
* "design" : le debit nominal est une DONNEE (`m_flow_design`, sinon le debit
  porte par `Inlet.F`) et K est DEDUIT de l'equation de Stodola :
      K = m_flow^2 . T_a / (P_a^2 - P_b^2)
  La pression aval est `P_a - dp_design` (comme avant). Auparavant ce mode
  appliquait le K saisi et ne dimensionnait rien.

Dans les deux modes, `P_a <= P_b` leve `ValueError` (auparavant debit nul
sans message). Le debit de Stodola est pose sur `Inlet.F` (bilan de masse du
composant) ; le debit amont qu'il portait reste lisible dans `F_upstream` et
dans le df.
"""

from ThermodynamicCycles.FluidPort.FluidPort import FluidPort, ThermoPropsSI
import math
import pandas as pd


class Object:
    INTERFACE = {'titre': 'Étage de turbine (loi de Stodola)', 'entrees': ['Inlet'], 'sorties': ['Outlet'], 'parametres': [{'k': 'epsilon_s', 'l': 'Rendement isentropique', 'u': '-', 'defaut': 0.7}, {'k': 'K', 'l': 'Coefficient de Stodola', 'u': 'kg²·K/(s²·Pa²)', 'defaut': None}, {'k': 'dp_design', 'l': 'Écart de pression imposé (design)', 'u': 'Pa', 'defaut': 100000.0}, {'k': 'm_flow_design', 'l': 'Débit nominal (design)', 'u': 'kg/s', 'defaut': None}], 'choix': [{'k': 'purpose', 'l': 'Mode', 'options': ['simulation', 'design'], 'defaut': 'design'}], 'resultats': [{'k': 'm_flow', 'l': 'Débit massique', 'u': 'kg/s'}, {'k': 'P_ext', 'l': 'Pression de sortie', 'u': 'Pa'}, {'k': 'T_out_K', 'l': 'Température de sortie', 'u': 'K'}, {'k': 'T_iso_K', 'l': 'Température de sortie isentropique', 'u': 'K'}]}

    def __init__(self):
        self.Timestamp = None

        self.Inlet = FluidPort()
        self.Outlet = FluidPort()

        self.epsilon_s = 0.7          # rendement isentropique
        self.K = None                 # coefficient Stodola (kg^2.K.s^-2.Pa^-2) :
                                      # donnee en simulation, resultat en design
        self.purpose = "simulation"   # "simulation" : K impose / "design" : K deduit
        self.dp_design = 1e5          # delta P impose en mode design (Pa)
        self.m_flow_design = None     # debit nominal (kg/s) du mode design
                                      # (a defaut : Inlet.F)

        # Sorties
        self.m_flow = None
        self.P_ext = None
        self.T_iso_K = None
        self.T_out_K = None
        self.F_upstream = None        # debit porte par Inlet avant calcul (kg/s)
        self.df = []

    def calculate(self):
        fluid = self.Inlet.fluid
        P_a = self.Inlet.P
        h_a = self.Inlet.h

        if self.purpose not in ("design", "simulation"):
            raise ValueError(
                "TurbineBlade : purpose = %r inconnu ('design' ou 'simulation')"
                % (self.purpose,))
        if self.purpose == "design":
            P_b = P_a - self.dp_design
        else:
            P_b = self.Outlet.P
            if P_b is None:
                raise ValueError("TurbineBlade simulation : Outlet.P doit etre defini")
        if P_a <= P_b:
            raise ValueError(
                "TurbineBlade : pression amont %.6g Pa <= pression aval %.6g Pa "
                "-- aucune detente, l'equation de Stodola n'a pas de debit reel."
                % (P_a, P_b))

        T_a = ThermoPropsSI('T', 'P', P_a, 'H', h_a, fluid)
        S_a = ThermoPropsSI('S', 'P', P_a, 'H', h_a, fluid)

        # Stodola
        if self.purpose == "design":
            m_nom = (self.m_flow_design if self.m_flow_design is not None
                     else self.Inlet.F)
            if m_nom is None or m_nom <= 0:
                raise ValueError(
                    "TurbineBlade design : renseigner `m_flow_design` (kg/s) ou "
                    "Inlet.F -- le mode design deduit K du debit nominal.")
            self.K = float(m_nom) ** 2 * T_a / (P_a ** 2 - P_b ** 2)
        elif self.K is None:
            raise ValueError(
                "TurbineBlade simulation : le coefficient de Stodola K n'est "
                "pas renseigne. Le caler sur un point connu (mode 'design' avec "
                "m_flow_design) : K = m^2.T_a/(P_a^2 - P_b^2).")
        self.m_flow = math.sqrt(self.K * (P_a ** 2 - P_b ** 2) / T_a)

        # Detente
        h_iso_b = ThermoPropsSI('H', 'P', P_b, 'S', S_a, fluid)
        self.T_iso_K = ThermoPropsSI('T', 'P', P_b, 'S', S_a, fluid)
        h_b = h_a + (h_iso_b - h_a) * self.epsilon_s
        self.T_out_K = ThermoPropsSI('T', 'P', P_b, 'H', h_b, fluid)

        self.P_ext = -self.m_flow * (h_b - h_a)  # > 0 produite

        self.Outlet.fluid = fluid
        self.Outlet.P = P_b
        self.Outlet.h = h_b
        self.Outlet.F = self.m_flow
        self.F_upstream = self.Inlet.F
        self.Inlet.F = self.m_flow

        Ti_degC = T_a - 273.15
        self.df = pd.DataFrame(
            {'TurbineBlade': [self.Timestamp, fluid, self.m_flow, Ti_degC,
                              self.T_iso_K - 273.15, self.T_out_K - 273.15,
                              self.P_ext / 1000.0, P_a / 1e5, P_b / 1e5,
                              # K en texte : ~1e-9, pandas l'afficherait 0.0
                              self.purpose, '%.6g' % self.K, self.F_upstream]},
            index=['Timestamp', 'fluid', 'm_flow_kgs', 'Ti_degC',
                   'Tiso_degC', 'To_degC', 'P_ext_kW', 'Pa_bar', 'Pb_bar',
                   'purpose', 'K_stodola', 'F_upstream_kgs'])
