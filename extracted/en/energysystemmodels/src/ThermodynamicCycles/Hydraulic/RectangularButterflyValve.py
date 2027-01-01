"""RectangularButterflyValve -- vanne papillon rectangulaire (Idelchik 9.18).

Forme adoptee par defaut (``zeta_model='legacy'``, Re quelconque):
    zeta = (120/Re) * [1 + 0.5(1 + sin(delta))(1 - sin(delta))^2]
           + max(1 - 50/Re, 0) * zeta_quad(delta)

Le handbook renvoie zeta_quad a une courbe; on utilise ici une correlation
analytique pratique cohérente avec la tendance (ouverte faible, fermeture forte):
    zeta_quad = (1.56 / (1 - sin(delta)) - 1)^2

avec delta en degres, 0 deg = ouverte, 90 deg = fermee.

OPTION ``zeta_model='idelchik_9_18'`` (ajoutee le 08/12/2026, VA39)
--------------------------------------------------------------------
Idel'chik, *Handbook of Hydraulic Resistance* 4e ed. (2008), Diagram 9.18
p. 647 (``idelchik``) :
    zeta = (120/Re) * [1 + 0.5(1 + sin d)] / (1 - sin d)^2
           + (1 - 50/Re) zeta_quad(d),   1 - 50/Re = 0 si Re <= 50
zeta_quad lu dans le tableau « Values of zeta_quad » de la meme page,
``curve`` = 1 a 4 (1 : clapet plan mince a0/b0 0,5-1,0, 150-300 mm ;
2 : a0/b0 1,5-2 ; 3 : a0/b0 0,5, 25-40 mm ; 4 : clapet plan biseaute),
delta de 0 a 70 deg. Entre deux points du tableau : interpolation lineaire
de ln(zeta_quad) (les courbes sont quasi exponentielles). Hors tableau
(delta > 70 deg, ou case vide : courbe 3 a 0 deg) : ValueError, pas
d'extrapolation.

VALIDATION
----------
Option 'idelchik_9_18' : les 34 valeurs du tableau p. 647 sont rendues
exactement aux angles tabules, et le terme laminaire suit la formule de la
meme page (test/ThermodynamicCycles/Hydraulic/
test_rect_butterfly_idelchik_9_18.py ; scene PyqtSimulator « Papillon
rectangulaire (Idelchik diagramme 9.18) »).

ECART DU DEFAUT 'legacy', DOCUMENTE, NON CORRIGE (bascule du defaut =
arbitrage de Zoheir, elle changerait les scenes enregistrees) :
* terme laminaire mal transcrit : (1 + sin d)(1 - sin d)^2 au lieu de
  (1 + sin d) / (1 - sin d)^2 -- identiques a 0 deg (1,5), 1,017 contre
  107,7 a 60 deg ;
* zeta_quad sans source : 0,314 / 4,49 / 113 / 618 a 0 / 30 / 60 / 70 deg
  pour 0,04 / 3,00 / 60 / 190 publies (courbe 1), soit +684 % / +50 % /
  +88 % / +225 %.
"""

import math
import pandas as pd

from ThermodynamicCycles.FluidPort.FluidPort import FluidPort, ThermoPropsSI
from ThermodynamicCycles.FluidPort.propagation import TwoPortPressureMixin
from ThermodynamicCycles.results_frame import finalize_df, stamp


class Object(TwoPortPressureMixin):
    INTERFACE = {'titre': 'Registre papillon rectangulaire', 'entrees': ['Inlet'], 'sorties': ['Outlet'], 'parametres': [{'k': 'd_hyd', 'l': 'Diamètre hydraulique', 'u': 'm', 'defaut': 0.1}, {'k': 'delta_deg', 'l': 'Angle du volet (0 ouvert, 90 fermé)', 'u': '°', 'defaut': 0.0}], 'choix': [{'k': 'zeta_model', 'l': 'Modèle de coefficient', 'options': ['legacy', 'idelchik_9_18'], 'defaut': 'legacy'}, {'k': 'curve', 'l': 'Courbe du diagramme 9.18', 'options': [1, 2, 3, 4], 'defaut': 1}], 'resultats': [{'k': 'delta_P', 'l': 'Perte de charge', 'u': 'Pa'}, {'k': 'V', 'l': 'Vitesse', 'u': 'm/s'}, {'k': 'Re', 'l': 'Nombre de Reynolds', 'u': ''}, {'k': 'ksi_loc', 'l': 'Coefficient de perte locale', 'u': ''}]}

    def __init__(self):
        self.Timestamp = None
        self.Inlet = FluidPort()
        self.Outlet = FluidPort()

        self.d_hyd = 0.10  # m
        self.delta_deg = 0.0  # deg, 0 ouverte -> 90 fermee
        # 'legacy' (defaut, inchange) ou 'idelchik_9_18' (Diagram 9.18 p. 647)
        self.zeta_model = 'legacy'
        self.curve = 1  # courbe du tableau 9.18 (1 a 4), option idelchik seulement

        self.rho = None
        self.mu = None
        self.A = None
        self.V = None
        self.Re = None
        self.ksi_loc_lam = None
        self.ksi_loc_quad = None
        self.ksi_loc = None
        self.delta_P = None
        self.df = []

        self._wire_pressure_callbacks()

    @staticmethod
    def _check_positive(name, value):
        if value is None or value <= 0:
            raise ValueError(f"{name} doit etre > 0")

    #: Idel'chik (2008) Diagram 9.18 p. 647, « Values of zeta_quad » (None = case vide)
    IDELCHIK_918_DELTA = (0, 10, 20, 30, 40, 50, 60, 65, 70)
    IDELCHIK_918_ZETA_QUAD = {
        1: (0.04, 0.30, 1.10, 3.00, 8.00, 23.0, 60.0, 100.0, 190.0),
        2: (0.04, 0.35, 1.25, 3.60, 10.0, 29.0, 80.0, None, 230.0),
        3: (None, 0.45, 1.34, 3.54, 9.30, 25.0, 77.0, 158.0, 368.0),
        4: (0.50, 0.65, 1.60, 4.00, 9.40, 24.0, 67.0, 120.0, 215.0),
    }

    @classmethod
    def zeta_quad_idelchik(cls, delta_deg, curve=1):
        """zeta_quad du tableau 9.18 (interpolation lineaire de ln zeta)."""
        try:
            row = cls.IDELCHIK_918_ZETA_QUAD[int(curve)]
        except (KeyError, TypeError, ValueError):
            raise ValueError("curve doit valoir 1, 2, 3 ou 4 (Idelchik 9.18)")
        pts = [(d, z) for d, z in zip(cls.IDELCHIK_918_DELTA, row) if z is not None]
        d = float(delta_deg)
        if d < pts[0][0] or d > pts[-1][0]:
            raise ValueError(
                "delta = %g deg hors du tableau Idelchik 9.18 (courbe %d : %g a %g deg)"
                % (d, int(curve), pts[0][0], pts[-1][0]))
        for (d0, z0), (d1, z1) in zip(pts, pts[1:]):
            if d0 <= d <= d1:
                t = (d - d0) / (d1 - d0)
                return math.exp(math.log(z0) + t * (math.log(z1) - math.log(z0)))
        return pts[-1][1]

    @staticmethod
    def _zeta_quad(delta_deg):
        # Protection numerique proche de 90 deg.
        delta = max(0.0, min(float(delta_deg), 89.5))
        s = math.sin(math.radians(delta))
        den = max(1e-4, 1.0 - s)
        return (1.56 / den - 1.0) ** 2

    def calculate(self):
        stamp(self)  # horodatage commun (results_frame)
        self._check_positive('d_hyd', self.d_hyd)

        fluid = self.Inlet.fluid
        P = self._pressure_ref()
        h = self.Inlet.h
        m = self.Inlet.F if self.Inlet.F is not None else 0.0

        self.rho = ThermoPropsSI('D', 'P', P, 'H', h, fluid)
        self.mu = ThermoPropsSI('V', 'P', P, 'H', h, fluid)

        self.A = math.pi * self.d_hyd**2 / 4.0
        self.V = m / (self.rho * self.A) if self.A > 0 and self.rho > 0 else 0.0
        self.Re = self.rho * abs(self.V) * self.d_hyd / self.mu if self.mu and self.mu > 0 else 0.0

        if self.zeta_model == 'idelchik_9_18':
            delta = float(self.delta_deg)
            self.ksi_loc_quad = self.zeta_quad_idelchik(delta, self.curve)
            s = math.sin(math.radians(delta))
            shape_term = (1.0 + 0.5 * (1.0 + s)) / (1.0 - s) ** 2
            self.ksi_loc_lam = (120.0 / max(self.Re, 1e-12)) * shape_term
        elif self.zeta_model == 'legacy':
            delta = max(0.0, min(float(self.delta_deg), 89.5))
            s = math.sin(math.radians(delta))

            shape_term = 1.0 + 0.5 * (1.0 + s) * (1.0 - s) ** 2
            self.ksi_loc_lam = (120.0 / max(self.Re, 1e-12)) * shape_term
            self.ksi_loc_quad = self._zeta_quad(delta)
        else:
            raise ValueError("zeta_model = %r inconnu ('legacy' ou 'idelchik_9_18')"
                             % (self.zeta_model,))

        k_re = max(1.0 - 50.0 / max(self.Re, 1e-12), 0.0)
        self.ksi_loc = self.ksi_loc_lam + k_re * self.ksi_loc_quad

        self.delta_P = self.ksi_loc * 0.5 * self.rho * self.V**2

        self.Outlet.fluid = fluid
        self.Outlet.h = h
        self.Outlet.F = m
        self._propagate_pressure(self.delta_P)

        self.df = pd.DataFrame(
            {'RectangularButterflyValve': [self.Timestamp, fluid, m, self.d_hyd * 1000,
                                           self.delta_deg, self.V, self.Re,
                                           self.ksi_loc_lam, self.ksi_loc_quad,
                                           self.ksi_loc, self.delta_P]},
            index=['Timestamp', 'fluid', 'F_kgs', 'd_hyd_mm',
                   'delta_deg', 'V_ms', 'Re',
                   'ksi_loc_lam', 'ksi_loc_quad',
                   'ksi_loc', 'dP_Pa'])
        finalize_df(self)  # lignes communes P_in/P_out/F (results_frame)
