"""FreeDischarge -- sortie libre de tube/canal (Idelchik, section 11).

Modele simple de perte a la sortie:
- profil uniforme: zeta = 1.0
- profil puissance (exposant m):
  zeta = (2m+1)^3 (m+1)^3 / [4 m^4 (2m+3)(m+3)]

Puis:
  DeltaP = zeta * rho * w0^2 / 2

VALIDATION (09/12/2026, VA93)
-----------------------------
Idel'chik, *Handbook of Hydraulic Resistance* 4e éd. (2008), Diagram 11.1
p. 719 (``idelchik``, relu), tube circulaire, table « Values of zeta » :
m = 1 / 1,35 / 2 / 3 / 4 / 7 / infini -> 2,70 / 1,9955 / 1,5067 / 1,2547 /
1,1557 / 1,0584 / 1,0 pour 2,70 / 2,00 / 1,50 / 1,25 / 1,15 / 1,06 / 1,00
(écart <= 0,45 % ; à m = 2 la formule du diagramme donne 1,507, la table
imprime 1,50 : la table n'est pas arrondie au plus proche, le code suit la formule). Le tube PLAN (courbe 2) n'est
pas implémenté. Test : test/Hydraulic/test_free_discharge_idelchik_11_1.py.
"""

import math
import pandas as pd

from ThermodynamicCycles.FluidPort.FluidPort import FluidPort, ThermoPropsSI
from ThermodynamicCycles.FluidPort.propagation import TwoPortPressureMixin
from ThermodynamicCycles.recalcul import refuser
from ThermodynamicCycles.results_frame import finalize_df, stamp


class Object(TwoPortPressureMixin):
    INTERFACE = {
        'titre': 'Sortie libre (Idelchik)',
        'entrees': ['Inlet'], 'sorties': ['Outlet'],
        'parametres': [
            {'k': 'd_hyd', 'l': 'Diamètre hydraulique', 'u': 'm', 'defaut': 0.1},
            {'k': 'm_profile', 'l': 'Exposant du profil en loi puissance', 'u': '-', 'defaut': 7.0},
        ],
        'choix': [
            {'k': 'velocity_profile', 'l': 'Profil de vitesse', 'options': ['uniform', 'power_law'], 'defaut': 'uniform'},
        ],
        'resultats': [
            {'k': 'delta_P', 'l': 'Perte de charge', 'u': 'Pa'},
            {'k': 'ksi_loc', 'l': 'Coefficient de perte de charge', 'u': '-'},
            {'k': 'w0', 'l': 'Vitesse', 'u': 'm/s'},
        ],
    }

    def __init__(self):
        self.Timestamp = None
        self.Inlet = FluidPort()
        self.Outlet = FluidPort()

        self.d_hyd = 0.10
        self.velocity_profile = 'uniform'  # uniform | power_law
        self.m_profile = 7.0

        self.rho = None
        self.A = None
        self.w0 = None
        self.ksi_loc = None
        self.delta_P = None
        self.df = []

        self._wire_pressure_callbacks()

    @staticmethod
    def _check_positive(name, value):
        if value is None or value <= 0:
            raise ValueError(f"{name} doit etre > 0")

    def _zeta_profile(self):
        profil = (self.velocity_profile or 'uniform').strip().lower()
        if profil not in ('uniform', 'power_law'):                      # VB49
            refuser(self, "FreeDischarge : velocity_profile = %r inconnu ; attendu 'uniform' "
                    "ou 'power_law'" % (self.velocity_profile,))
        if profil == 'uniform':
            return 1.0
        m = float(self.m_profile)
        if m <= 0:
            raise ValueError('m_profile doit etre > 0')
        num = (2.0 * m + 1.0) ** 3 * (m + 1.0) ** 3
        den = 4.0 * m**4 * (2.0 * m + 3.0) * (m + 3.0)
        return num / den

    def calculate(self):
        stamp(self)  # horodatage commun (results_frame)
        self._check_positive('d_hyd', self.d_hyd)

        fluid = self.Inlet.fluid
        P = self._pressure_ref()
        h = self.Inlet.h
        m = self.Inlet.F if self.Inlet.F is not None else 0.0

        self.rho = ThermoPropsSI('D', 'P', P, 'H', h, fluid)

        self.A = math.pi * self.d_hyd**2 / 4.0
        self.w0 = m / (self.rho * self.A) if self.A > 0 and self.rho > 0 else 0.0

        self.ksi_loc = self._zeta_profile()
        self.delta_P = self.ksi_loc * 0.5 * self.rho * self.w0**2

        self.Outlet.fluid = fluid
        self.Outlet.h = h
        self.Outlet.F = m
        self._propagate_pressure(self.delta_P)

        self.df = pd.DataFrame(
            {'FreeDischarge': [self.Timestamp, fluid, m, self.d_hyd * 1000,
                               self.velocity_profile, self.m_profile,
                               self.w0, self.ksi_loc, self.delta_P]},
            index=['Timestamp', 'fluid', 'F_kgs', 'd_hyd_mm',
                   'velocity_profile', 'm_profile',
                   'w0_ms', 'ksi_loc', 'dP_Pa'])
        finalize_df(self)  # lignes communes P_in/P_out/F (results_frame)
