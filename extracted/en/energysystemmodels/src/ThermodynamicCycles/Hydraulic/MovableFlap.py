"""MovableFlap -- clapet mobile.

Source : I. E. Idel'chik, *Handbook of Hydraulic Resistance*, 4e ed. revue et
augmentee, Begell House, 2008, DIAGRAMME 4.23, p. 270-272 de l'ouvrage
(p. 306-308 du PDF ; exemplaire detenu).
Citation completee par la story 80-14 : la docstring anterieure disait
<< Diagram 4.23 >> sans page. L'edition, elle, etait deja juste -- mais le
registre de sources la donnait a tort pour 1966 avant la correction de 80-1
(commit 7a121fc).

Modele de perte locale pour clapets/volets mobiles avec tables zeta en fonction
- du rapport lfl/bfl
- de l'angle alpha (deg)
- du type de clapet : graphe a (``single_top_hinged``, volet simple articule
  en haut, extraction), c (``single_center_hinged``, articule au centre),
  d (``double_top_hinged``, volets doubles articules en haut), e
  (``double_top_bottom_hinged``, l'un en haut, l'autre en bas, ajoute le
  08/12/2026).

CORRIGE le 08/12/2026 (demande de la loop doc -fr, relu sur l'exemplaire) :
``single_center_hinged`` portait la table du graphe d (14 au lieu de 46 a 15 deg,
-70 %) et ``double_top_hinged`` celle du graphe b (21 au lieu de 31 a 15 deg,
l/b 2, -32 %) ; leurs lignes « infini » n'etaient pas imprimees (inventees).
Seules les lignes publiees sont gardees : graphe c (1,0 et infini), d (1,0 et
2,0 : l/b > 2 refuse), e (1,0 ; 2,0 ; infini). « Infini » reste pris a l/b = 10,
convention du module (graphe a). Le defaut (``single_top_hinged``, graphe a)
est inchange. Test : test/ThermodynamicCycles/Hydraulic/test_movable_flap_idelchik_4_23.py.

Equation:
    DeltaP = zeta * rho * w0^2 / 2
"""

import math
import pandas as pd

from ThermodynamicCycles.FluidPort.FluidPort import FluidPort, ThermoPropsSI
from ThermodynamicCycles.FluidPort.propagation import TwoPortPressureMixin
from ThermodynamicCycles.Hydraulic.HandbookCorrections import handbook_local_multiplier
from ThermodynamicCycles.recalcul import refuser
from ThermodynamicCycles.results_frame import finalize_df, stamp


class Object(TwoPortPressureMixin):
    INTERFACE = {'titre': 'Volet mobile (Idel’chik)', 'entrees': ['Inlet'], 'sorties': ['Outlet'], 'parametres': [{'k': 'd_hyd', 'l': 'Diamètre hydraulique', 'u': 'm', 'defaut': 0.2}, {'k': 'alpha_deg', 'l': "Angle d'ouverture", 'u': '°', 'defaut': 45.0}, {'k': 'l_over_b', 'l': 'Rapport l/b du volet', 'u': '-', 'defaut': 1.0}], 'choix': [{'k': 'flap_type', 'l': 'Type de volet', 'options': ['single_top_hinged', 'double_top_hinged', 'single_center_hinged'], 'defaut': 'single_top_hinged'}, {'k': 'apply_handbook_corrections', 'l': 'Appliquer les corrections du handbook', 'options': [False, True], 'defaut': False}], 'resultats': [{'k': 'delta_P', 'l': 'Perte de charge', 'u': 'Pa'}, {'k': 'ksi_loc', 'l': 'Coefficient de perte local', 'u': '-'}, {'k': 'V', 'l': 'Vitesse', 'u': 'm/s'}, {'k': 'Re', 'l': 'Nombre de Reynolds', 'u': '-'}]}

    def __init__(self):
        self.Timestamp = None
        self.Inlet = FluidPort()
        self.Outlet = FluidPort()

        self.d_hyd = 0.20
        self.flap_type = 'single_top_hinged'  # single_top_hinged | double_top_hinged | single_center_hinged
        self.alpha_deg = 45.0
        self.l_over_b = 1.0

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

        self._alpha_cols = [15, 20, 25, 30, 45, 60, 90]

        # Lignes lfl/bfl publiees par graphe (infini pris a 10), p. 270-272.
        self._r_rows_par_type = {
            'single_top_hinged': [1.0, 2.0, 10.0],          # graphe a
            'single_center_hinged': [1.0, 10.0],            # graphe c
            'double_top_hinged': [1.0, 2.0],                # graphe d
            'double_top_bottom_hinged': [1.0, 2.0, 10.0],   # graphe e
        }
        self._r_rows = [1.0, 2.0, 10.0]
        self._zeta = {
            'single_top_hinged': [
                [11.0, 6.3, 4.5, 4.0, 3.0, 2.5, 2.0],
                [17.0, 12.0, 8.5, 6.9, 4.0, 3.1, 2.5],
                [30.0, 16.0, 11.0, 8.6, 4.7, 3.3, 2.5],
            ],
            'double_top_hinged': [                      # graphe d, p. 271
                [14.0, 9.0, 6.0, 4.9, 3.8, 3.0, 2.4],
                [31.0, 21.0, 14.0, 9.8, 5.2, 3.5, 2.4],
            ],
            'single_center_hinged': [                   # graphe c, p. 271
                [46.0, 26.0, 16.0, 11.0, 5.0, 3.0, 2.0],
                [59.0, 35.0, 21.0, 14.0, 5.0, 3.0, 2.4],
            ],
            'double_top_bottom_hinged': [               # graphe e, p. 272
                [19.0, 13.0, 8.5, 6.3, 3.8, 3.0, 2.4],
                [44.0, 24.0, 15.0, 11.0, 6.0, 4.0, 2.8],
                [59.0, 36.0, 24.0, 17.0, 8.6, 5.7, 2.8],
            ],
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

    def _zeta_from_tables(self):
        if self.flap_type not in self._zeta:
            raise ValueError('flap_type invalide')
        a = float(self.alpha_deg)
        r = float(self.l_over_b)
        if a <= 0:
            raise ValueError('alpha_deg doit etre > 0')
        if r <= 0:
            raise ValueError('l_over_b doit etre > 0')
        if not self._alpha_cols[0] <= a <= self._alpha_cols[-1]:       # VB49
            refuser(self, "MovableFlap : alpha_deg = %g hors du graphe (15 a 90 deg, "
                    "Idel'chik 2008 Diagr. 4.23)" % a)

        # Interpolation sur alpha pour chaque ligne de r.
        rows = self._zeta[self.flap_type]
        z_r = [self._lin_interp(a, self._alpha_cols, row) for row in rows]
        # Interpolation sur les lignes publiees du graphe (infini pris a 10)
        r_rows = self._r_rows_par_type[self.flap_type]
        if r > r_rows[-1] and r_rows[-1] < 10.0:
            raise ValueError("MovableFlap %s : l/b = %g hors du graphe (lignes "
                             "publiees jusqu'a %g, Idel'chik 2008 Diagr. 4.23)."
                             % (self.flap_type, r, r_rows[-1]))
        return self._lin_interp(min(r, 10.0), r_rows, z_r)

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

        self.ksi_loc_base = self._zeta_from_tables()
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
            {'MovableFlap': [self.Timestamp, fluid, m, self.d_hyd * 1000,
                             self.flap_type, self.alpha_deg, self.l_over_b,
                             self.V, self.Re, self.ksi_loc_base, self.ksi_loc,
                             self.delta_P, self.delta_P / 100]},
            index=['Timestamp', 'fluid', 'F_kgs', 'd_hyd_mm',
                   'flap_type', 'alpha_deg', 'l_over_b',
                   'V_ms', 'Re', 'ksi_loc_base', 'ksi_loc',
                   'dP_Pa', 'dP_mbar'])
        finalize_df(self)  # lignes communes P_in/P_out/F (results_frame)
