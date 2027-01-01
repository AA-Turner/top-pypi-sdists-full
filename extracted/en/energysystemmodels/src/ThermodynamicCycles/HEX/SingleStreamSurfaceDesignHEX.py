"""Single-stream heat exchanger against imposed wall temperature.

Physical model: Q = U * A * LMTD, solved with a fixed-point loop.

VALIDATION (test/ThermodynamicCycles/HEX/test_single_stream_vdi_g2.py, 08/12/2026)
--------------------------------------------------------------------------------
VDI Heat Atlas, 2e ed. (2010) (`vdi_heat_atlas_2010`), G2 § 7, Table 2
p. 706 (PDF p. 728), cas (a), 3e iteration, relue sur la page : decane
0,05 kg/s entre a 0 degC, paroi interieure a 100 degC, d = 20 mm, l = 18,8 m,
alpha = 46,9 W/m2.K -> Q = 4 337,8 W, T sortie 39,9 degC. Rejoue avec
U = alpha et A = pi d l = 1,1812 m2 (la paroi a temperature imposee est
exactement l'hypothese de la classe).
Mesure : Q 4 340,8 W (+0,07 %), T sortie 39,92 degC (cp de CoolProp contre
2 173 J/kg.K de l'ouvrage). Scene « Rechauffeur a paroi chaude (VDI G2
Table 2) » (famille « 4 - Composants et utilites »), noeud existant.
"""

from ThermodynamicCycles.FluidPort.FluidPort import FluidPort, ThermoPropsSI
import math
import pandas as pd
from ThermodynamicCycles.HEX.stream_table import completer, lignes_courant


class Object:
    INTERFACE = {
        'titre': 'Échangeur à température de paroi imposée',
        'entrees': ['Inlet'], 'sorties': ['Outlet'],
        'parametres': [
            {'k': 'U', 'l': "Coefficient global d'échange", 'u': 'W/m2/K', 'defaut': 100.0},
            {'k': 'A', 'l': "Surface d'échange", 'u': 'm2', 'defaut': 1.0},
            {'k': 'T_wall_degC', 'l': 'Température de paroi', 'u': '°C', 'defaut': 100.0},
        ],
        'resultats': [
            {'k': 'Q_flow_W', 'l': 'Puissance échangée', 'u': 'W'},
            {'k': 'LMTD', 'l': 'Écart de température logarithmique moyen', 'u': 'K'},
            {'k': 'Ti_degC', 'l': "Température d'entrée", 'u': '°C'},
            {'k': 'To_degC', 'l': 'Température de sortie', 'u': '°C'},
        ],
    }

    def __init__(self):
        self.Timestamp = None

        self.Inlet = FluidPort()
        self.Outlet = FluidPort()

        self.U = 100.0
        self.A = 1.0
        self.T_wall_degC = 100.0
        self.max_iter = 50
        self.tol = 1e-3

        self.Q_flow_W = None
        self.LMTD = None
        self.Ti_degC = None
        self.To_degC = None
        self.df = []

    def calculate(self):
        fluid = self.Inlet.fluid
        P = self.Inlet.P
        h_a = self.Inlet.h
        m = self.Inlet.F if self.Inlet.F is not None else 0.0

        T_a = ThermoPropsSI('T', 'P', P, 'H', h_a, fluid)
        T_w = self.T_wall_degC + 273.15

        UA = self.U * self.A

        T_b = T_a
        h_b = h_a
        Q = 0.0
        # Débit nul : sortie = entrée, les deux écarts sont égaux.
        LMTD = T_w - T_a

        if m > 1e-9:
            converge = False
            for _ in range(self.max_iter):
                dT_l = T_w - T_a
                dT_r = T_w - T_b

                if abs(dT_l - dT_r) < 1e-6:
                    LMTD = 0.5 * (dT_l + dT_r)
                elif dT_l * dT_r <= 0:
                    LMTD = 0.5 * (dT_l + dT_r)
                else:
                    LMTD = (dT_l - dT_r) / math.log(dT_l / dT_r)

                Q = UA * LMTD
                h_b_new = h_a + Q / m
                T_b_new = ThermoPropsSI('T', 'P', P, 'H', h_b_new, fluid)

                ecart = abs(T_b_new - T_b)
                if ecart < self.tol:
                    T_b = T_b_new
                    h_b = h_b_new
                    converge = True
                    break
                T_b = T_b_new
                h_b = h_b_new
            if not converge:
                raise RuntimeError(
                    f"SingleStreamSurfaceDesignHEX : point fixe non convergé en "
                    f"{self.max_iter} itérations (dernier écart "
                    f"{ecart:.3g} K > tol = {self.tol} K)."
                )

        # Corrigé le 28/09/2026 : la condition était inversée
        # (`... if m <= 1e-9 else None`) — la DTLM de la boucle, celle qui
        # donne Q = UA * LMTD, n'était jamais publiée quand le débit est non nul.
        self.LMTD = LMTD
        self.Q_flow_W = Q

        self.Outlet.fluid = fluid
        self.Outlet.P = P
        self.Outlet.h = h_b
        self.Outlet.F = m

        self.Ti_degC = T_a - 273.15
        self.To_degC = T_b - 273.15

        self.df = pd.DataFrame(
            {'HEX_OneCanal': [self.Timestamp, fluid, m, self.Ti_degC,
                              self.To_degC, self.T_wall_degC,
                              Q / 1000.0, UA]},
            index=['Timestamp', 'fluid', 'F_kgs', 'Ti_degC', 'To_degC',
                   'Twall_degC', 'Q_kW', 'UA_WK']
        )
        self.df = completer(self.df, lignes_courant("fluide", self.Inlet, self.Outlet, Q, T_entree=self.Ti_degC,
                                                    T_sortie=self.To_degC), {"DTLM (K)": LMTD})


SingleStreamWallTemperatureHEX = Object
SingleStreamSurfaceDesignHEX = Object
