"""EntranceShaft -- entree de gaine/shaft circulaire (Idelchik 4th ed, Diagram 3.18).

Modele de perte locale pour entree en puits circulaire droit avec differents
profils de tete (schemes 1..6). Coefficients zeta tabules en fonction de h/D0.

Equation:
    DeltaP = zeta * rho * w0^2 / 2

Source : Idel'chik, *Handbook of Hydraulic Resistance* 4e ed. (2008),
Diagramme 3.18 p. 211 (relu sur l'exemplaire, PDF p. 246).

CORRIGE le 08/12/2026 (demande de la loop doc -fr) : les lignes des schemas
1 et 2 etaient decalees d'une colonne -- l'ouvrage imprime « – » a
h/D0 = 0,1 et commence a 0,2. Le schema 1 a 0,2 rendait 2,15 au lieu de
4,40 (-51 %), le schema 2 6,40 au lieu de 48,0 (-87 %). Lignes recalees ;
h/D0 < 0,2 refuse pour ces deux schemas (hors table). Schemas 3 a 6 et
defaut (schema 4) inchanges. Test :
test/ThermodynamicCycles/Hydraulic/test_entrance_shaft_idelchik_3_18.py.
"""

import math
import pandas as pd

from ThermodynamicCycles.FluidPort.FluidPort import FluidPort, ThermoPropsSI
from ThermodynamicCycles.FluidPort.propagation import TwoPortPressureMixin
from ThermodynamicCycles.Hydraulic.HandbookCorrections import handbook_local_multiplier
from ThermodynamicCycles.recalcul import refuser
from ThermodynamicCycles.results_frame import finalize_df, stamp


class Object(TwoPortPressureMixin):
    INTERFACE = {'titre': 'Entrée de puits circulaire (Idelchik 3.18)', 'entrees': ['Inlet'], 'sorties': ['Outlet'], 'parametres': [{'k': 'd_hyd', 'l': 'Diamètre D0', 'u': 'm', 'defaut': 0.2}, {'k': 'h_over_D', 'l': 'Rapport h/D0', 'u': '', 'defaut': 0.5}], 'choix': [{'k': 'scheme', 'l': 'Schéma du diagramme 3.18', 'options': [1, 2, 3, 4, 5, 6], 'defaut': 4}, {'k': 'apply_handbook_corrections', 'l': 'Appliquer les corrections du handbook', 'options': [False, True], 'defaut': False}], 'resultats': [{'k': 'delta_P', 'l': 'Perte de charge', 'u': 'Pa'}, {'k': 'V', 'l': 'Vitesse', 'u': 'm/s'}, {'k': 'Re', 'l': 'Nombre de Reynolds', 'u': ''}, {'k': 'ksi_loc', 'l': 'Coefficient de perte locale', 'u': ''}]}

    def __init__(self):
        self.Timestamp = None
        self.Inlet = FluidPort()
        self.Outlet = FluidPort()

        self.d_hyd = 0.20  # m, D0
        self.scheme = 4  # 1..6 selon diagramme
        self.h_over_D = 0.5

        self.rho = None
        self.eta = None
        self.A = None
        self.V = None
        self.Re = None
        self.ksi_loc_base = None
        self.ksi_loc = None
        self.delta_P = None
        self.df = []

        self.apply_handbook_corrections = False
        self.handbook_roughness_multiplier = None
        self.handbook_aspect_ratio = None

        # Idelchik 4th ed Diagram 3.18 (pages extraites).
        # Colonnes h/D = 0.1..1.0 puis inf.
        self._hd_cols = [0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1.0, 10.0]
        self._zeta_table = {
            # schemas 1 et 2 : « – » a 0,1 dans l'ouvrage, premiere valeur a 0,2
            1: [None, 4.40, 2.15, 1.78, 1.58, 1.35, 1.23, 1.13, 1.10, 1.06, 1.06],
            2: [None, 48.0, 6.40, 2.72, 1.73, 1.47, 1.26, 1.16, 1.07, 1.06, 1.06],
            3: [2.63, 1.83, 1.53, 1.39, 1.31, 1.19, 1.15, 1.08, 1.07, 1.06, 1.06],
            4: [2.13, 1.30, 0.95, 0.84, 0.75, 0.70, 0.65, 0.63, 0.60, 0.60, 0.60],
            5: [2.90, 1.90, 1.59, 1.41, 1.33, 1.25, 1.15, 1.10, 1.07, 1.06, 1.06],
            6: [1.32, 0.77, 0.60, 0.48, 0.41, 0.30, 0.29, 0.28, 0.25, 0.25, 0.25],
        }

        self._wire_pressure_callbacks()

    @staticmethod
    def _lin_interp(x, xs, ys):
        if x <= xs[0]:
            return ys[0]
        if x >= xs[-1]:
            return ys[-1]
        for i in range(len(xs) - 1):
            if xs[i] <= x <= xs[i + 1]:
                x0, x1 = xs[i], xs[i + 1]
                y0, y1 = ys[i], ys[i + 1]
                if x1 == x0:
                    return y0
                t = (x - x0) / (x1 - x0)
                return y0 + t * (y1 - y0)
        return ys[-1]

    def _zeta_from_table(self):
        if self.scheme not in self._zeta_table:
            raise ValueError('scheme doit etre dans 1..6')
        hd = float(self.h_over_D)
        if hd <= 0:
            raise ValueError('h_over_D doit etre > 0')
        y = self._zeta_table[self.scheme]
        if y[0] is None:
            if hd < self._hd_cols[1]:
                raise ValueError("EntranceShaft schema %d : h/D0 = %g < 0,2, hors de la "
                                 "table (Idel'chik 2008 Diagr. 3.18 p. 211)."
                                 % (self.scheme, hd))
            return self._lin_interp(hd, self._hd_cols[1:], y[1:])
        if hd < self._hd_cols[0]:                                       # VB49
            refuser(self, "EntranceShaft schema %d : h/D0 = %g < 0,1, hors de la table "
                    "(Idel'chik 2008 Diagr. 3.18 p. 211)." % (self.scheme, hd))
        return self._lin_interp(hd, self._hd_cols, y)

    def calculate(self):
        stamp(self)  # horodatage commun (results_frame)
        if self.d_hyd is None or self.d_hyd <= 0:
            raise ValueError('d_hyd doit etre > 0')

        fluid = self.Inlet.fluid
        P = self._pressure_ref()
        h = self.Inlet.h
        m = self.Inlet.F if self.Inlet.F is not None else 0.0

        self.rho = ThermoPropsSI('D', 'P', P, 'H', h, fluid)
        self.eta = ThermoPropsSI('V', 'P', P, 'H', h, fluid)

        self.A = math.pi * self.d_hyd ** 2 / 4.0
        self.V = m / (self.rho * self.A) if self.A > 0 else 0.0
        self.Re = self.rho * abs(self.V) * self.d_hyd / self.eta if self.eta > 0 else 0.0

        self.ksi_loc_base = self._zeta_from_table()
        self.ksi_loc = self.ksi_loc_base * handbook_local_multiplier(
            self.Re,
            apply_corrections=self.apply_handbook_corrections,
            roughness_multiplier=self.handbook_roughness_multiplier,
            aspect_ratio=self.handbook_aspect_ratio,
        )

        self.delta_P = self.ksi_loc * 0.5 * self.rho * self.V ** 2

        self.Outlet.fluid = fluid
        self.Outlet.h = h
        self.Outlet.F = m
        self._propagate_pressure(self.delta_P)

        self.df = pd.DataFrame(
            {'EntranceShaft': [self.Timestamp, fluid, m, self.d_hyd * 1000,
                               self.scheme, self.h_over_D,
                               self.V, self.Re, self.ksi_loc_base, self.ksi_loc,
                               self.delta_P, self.delta_P / 100]},
            index=['Timestamp', 'fluid', 'F_kgs', 'd_hyd_mm',
                   'scheme', 'h_over_D',
                   'V_ms', 'Re', 'ksi_loc_base', 'ksi_loc',
                   'dP_Pa', 'dP_mbar'])
        finalize_df(self)  # lignes communes P_in/P_out/F (results_frame)
