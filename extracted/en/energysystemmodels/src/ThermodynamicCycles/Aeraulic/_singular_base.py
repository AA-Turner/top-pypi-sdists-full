import math

import pandas as pd

from ThermodynamicCycles.FluidPort.FluidPort import FluidPort, ThermoPropsSI
from ThermodynamicCycles.results_frame import finalize_df, model_name, stamp


class SingularLossBase:
    """Base pour composants aerauliques a perte singuliere.

    Chaque composant definit sa loi via `_compute_delta_p_from_flow(qv_m3_s, rho, u)`.
    """

    def __init__(self):
        self.Timestamp = None
        self.Inlet = FluidPort()
        self.Outlet = FluidPort()
        self.df = []

        self.shape = 'circular'  # circular | rectangular
        self.d_hyd = None
        self.a = None
        self.b = None
        self.S = None

        self.delta_P = None
        self.rho = None
        self.u = None
        self.qv_m3_s = None

        self.rho_override = None

    @staticmethod
    def _ensure_positive(name, value):
        if value is None or value <= 0:
            raise ValueError(f"{name} doit etre > 0")

    def _resolve_section(self):
        shape = (self.shape or 'circular').strip().lower()
        if self.a is not None and self.b is not None and shape == 'circular':
            shape = 'rectangular'

        if shape == 'rectangular':
            self._ensure_positive('a', self.a)
            self._ensure_positive('b', self.b)
            self.S = self.a * self.b
            self.d_hyd = 4.0 * self.S / (2.0 * (self.a + self.b))
            return

        self._ensure_positive('d_hyd', self.d_hyd)
        self.S = math.pi * (self.d_hyd**2) / 4.0

    def _resolve_rho(self):
        if self.rho_override is not None:
            self.rho = float(self.rho_override)
            return

        if self.Inlet.P is None or self.Inlet.h is None:
            raise ValueError('Inlet.P et Inlet.h sont requis sans rho_override')

        self.rho = ThermoPropsSI('D', 'P', self.Inlet.P, 'H', self.Inlet.h, self.Inlet.fluid)

    def _compute_delta_p_from_flow(self, qv_m3_s, rho, u):
        raise NotImplementedError

    def calculate(self):
        stamp(self)  # horodatage commun (results_frame)

        self._resolve_section()
        self._resolve_rho()
        self._ensure_positive('rho', self.rho)

        mass_flow = self.Inlet.F if self.Inlet.F is not None else 0.0
        self.qv_m3_s = mass_flow / self.rho
        self.u = self.qv_m3_s / self.S if self.S > 0 else 0.0

        self.delta_P = self._compute_delta_p_from_flow(self.qv_m3_s, self.rho, self.u)

        self.Outlet.F = self.Inlet.F
        self.Outlet.h = self.Inlet.h
        self.Outlet.fluid = self.Inlet.fluid
        # Ecriture silencieuse pour eviter un flash P-H parfois invalide
        # sur des etats de test simplifies (ex: air avec h arbitraire).
        self.Outlet._P = self.Inlet.P - self.delta_P if self.Inlet.P is not None else None

        self.df = pd.DataFrame(
            {
                model_name(self): [  # colonne = module (Filter, IrisDamper...)
                    self.Timestamp,
                    self.S,
                    self.rho,
                    self.qv_m3_s,
                    self.u,
                    self.delta_P,
                ]
            },
            index=['Timestamp', 'section (m2)', 'rho (kg/m3)', 'Qv (m3/s)', 'u (m/s)', 'delta_P (Pa)'],
        )
        finalize_df(self)  # P_in_Pa / P_out_Pa (results_frame)
