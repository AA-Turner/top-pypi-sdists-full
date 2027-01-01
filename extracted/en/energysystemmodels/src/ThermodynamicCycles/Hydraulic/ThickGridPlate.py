"""ThickGridPlate -- grille epaisse/plaque perforee.

Source : I. E. Idel'chik, *Handbook of Hydraulic Resistance*, 4e ed. revue et
augmentee, Begell House, 2008, DIAGRAMME 8.3, p. 594 de l'ouvrage (exemplaire
detenu ; p. 629-630 du PDF). Citation completee par la story 80-14 : la
docstring anterieure disait << Diagram 8.3 >> sans page ni edition.

CORRIGE le 08/12/2026 (demande de la loop doc -fr, relu sur l'exemplaire) :
``_tau_formula`` calculait tau = (2,4 - l)·phi avec phi borne a min(l, 1) ;
la colonne tau imprimee (1,35 ; 1,22 ; 1,10 ; 0,84 ; 0,42 ; 0,24 ; 0,10 ;
0,02 ; 0 de l = 0 a 3) vaut (2,4 - l)·10^(-phi), et tau devenait negatif
au-dela de l = 2,4. zeta1 etait faux de -342 % a +49 % contre la table
« Values of zeta1 at lambda = 0,02 ». ``tau_model`` :

* ``'table'`` (defaut) : colonne tau imprimee, interpolee lineairement,
  0 au-dela de l = 3 ; zeta1 retrouve les 254 cellules de la table a 2,4 %
  pres, hors deux coquilles de l'ouvrage (976 a l = 0,2 / f = 0,08 et 2382
  a l = 0,6 / f = 0,04, la ou la ligne appelle environ 376 et 1383) ;
* ``'formule'`` : tau = max(0, 2,4 - l)·10^(-phi),
  phi = 0,25 + 0,535 l^8 / (0,05 + l^7) (a 8 % de la colonne a l = 0,6) ;
* ``'legacy'`` : l'ancien calcul, pour rejouer une scene anterieure.

Test : test/ThermodynamicCycles/Hydraulic/test_thick_grid_plate_idelchik_8_3.py.

Diagram 8.3:
    zeta = [0.5(1-f)^0.75 + tau(1-f)^1.375 + (1-f)^2 + lambda*l/dh] / f^2
avec tau lu dans la colonne imprimee (voir ``tau_model``), l_bar = l/dh.

lambda est traite ici comme parametre global (perte lineaire locale equivalente).
"""

import math
import pandas as pd

from ThermodynamicCycles.FluidPort.FluidPort import FluidPort, ThermoPropsSI
from ThermodynamicCycles.FluidPort.propagation import TwoPortPressureMixin
from ThermodynamicCycles.Hydraulic.HandbookCorrections import handbook_local_multiplier
from ThermodynamicCycles.results_frame import finalize_df, stamp


class Object(TwoPortPressureMixin):
    INTERFACE = {'titre': 'Grille épaisse (Idelchik 8.3)', 'entrees': ['Inlet'], 'sorties': ['Outlet'], 'parametres': [{'k': 'd_hyd', 'l': 'Diamètre hydraulique', 'u': 'm', 'defaut': 0.1}, {'k': 'free_area_ratio', 'l': 'Taux de vide f = F0/F1', 'u': '', 'defaut': 0.6}, {'k': 'l_over_dh', 'l': 'Rapport épaisseur / diamètre hydraulique', 'u': '', 'defaut': 0.2}, {'k': 'lambda_fric', 'l': 'Coefficient de frottement', 'u': '', 'defaut': 0.02}, {'k': 'tau_override', 'l': 'Coefficient tau imposé', 'u': '', 'defaut': None}], 'choix': [{'k': 'tau_model', 'l': 'Calcul de tau', 'options': ['table', 'formule', 'legacy'], 'defaut': 'table'}, {'k': 'apply_handbook_corrections', 'l': 'Appliquer les corrections du handbook', 'options': [False, True], 'defaut': False}], 'resultats': [{'k': 'delta_P', 'l': 'Perte de charge', 'u': 'Pa'}, {'k': 'V', 'l': 'Vitesse', 'u': 'm/s'}, {'k': 'Re', 'l': 'Nombre de Reynolds', 'u': ''}, {'k': 'tau', 'l': 'Coefficient tau', 'u': ''}, {'k': 'ksi_loc', 'l': 'Coefficient de perte locale', 'u': ''}]}

    def __init__(self):
        self.Timestamp = None
        self.Inlet = FluidPort()
        self.Outlet = FluidPort()

        self.d_hyd = 0.10  # m

        # Parametres Diagram 8.3
        self.free_area_ratio = 0.60  # f = F0/F1
        self.l_over_dh = 0.20
        self.lambda_fric = 0.02
        self.tau_override = None
        self.tau_model = 'table'  # 'table' | 'formule' | 'legacy' (avant le 08/12/2026)

        self.rho = None
        self.mu = None
        self.A = None
        self.V = None
        self.Re = None
        self.tau = None
        self.ksi_loc_base = None
        self.ksi_loc = None
        self.delta_P = None
        self.df = []

        self.apply_handbook_corrections = False
        self.handbook_roughness_multiplier = None
        self.handbook_aspect_ratio = None

        self._wire_pressure_callbacks()

    @staticmethod
    def _check_positive(name, value):
        if value is None or value <= 0:
            raise ValueError(f"{name} doit etre > 0")

    #: Colonne tau imprimee, Diagramme 8.3 p. 594 (l = l/dh -> tau).
    TAU_TABLE = ((0.0, 1.35), (0.2, 1.22), (0.4, 1.10), (0.6, 0.84), (0.8, 0.42),
                 (1.0, 0.24), (1.4, 0.10), (2.0, 0.02), (3.0, 0.0))

    @classmethod
    def _tau_table(cls, l_over_dh):
        lbar = max(0.0, float(l_over_dh))
        pts = cls.TAU_TABLE
        if lbar >= pts[-1][0]:
            return 0.0
        for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
            if x0 <= lbar <= x1:
                return y0 + (lbar - x0) / (x1 - x0) * (y1 - y0)
        return pts[0][1]

    @staticmethod
    def _tau_formule_ouvrage(l_over_dh):
        lbar = max(0.0, float(l_over_dh))
        phi = 0.25 + 0.535 * lbar ** 8 / (0.05 + lbar ** 7)
        return max(0.0, 2.4 - lbar) * 10.0 ** (-phi)

    def _tau(self):
        if self.tau_override is not None:
            return float(self.tau_override)
        if self.tau_model == 'table':
            return self._tau_table(self.l_over_dh)
        if self.tau_model == 'formule':
            return self._tau_formule_ouvrage(self.l_over_dh)
        if self.tau_model == 'legacy':
            return self._tau_formula(self.l_over_dh)
        raise ValueError("tau_model %r inconnu ('table', 'formule' ou 'legacy')."
                         % (self.tau_model,))

    @staticmethod
    def _tau_formula(l_over_dh):
        """Ancien calcul (``tau_model='legacy'``), FAUX devant l'ouvrage."""
        lbar = max(0.0, float(l_over_dh))
        x = min(lbar, 1.0)
        phi = 0.25 + 0.535 * x**8 / (0.05 + x**8)
        return (2.4 - lbar) * phi

    def calculate(self):
        stamp(self)  # horodatage commun (results_frame)
        self._check_positive('d_hyd', self.d_hyd)
        self._check_positive('l_over_dh', self.l_over_dh)
        if self.lambda_fric is None or self.lambda_fric < 0:
            raise ValueError('lambda_fric doit etre >= 0')
        f = self.free_area_ratio
        if f is None or f <= 0 or f >= 1:
            raise ValueError('free_area_ratio doit etre dans ]0,1[')

        fluid = self.Inlet.fluid
        P = self._pressure_ref()
        h = self.Inlet.h
        m = self.Inlet.F if self.Inlet.F is not None else 0.0

        self.rho = ThermoPropsSI('D', 'P', P, 'H', h, fluid)
        self.mu = ThermoPropsSI('V', 'P', P, 'H', h, fluid)

        self.A = math.pi * self.d_hyd**2 / 4.0
        self.V = m / (self.rho * self.A) if self.A > 0 and self.rho > 0 else 0.0
        self.Re = self.rho * abs(self.V) * self.d_hyd / self.mu if self.mu and self.mu > 0 else 0.0

        self.tau = self._tau()

        one_minus_f = 1.0 - f
        num = (
            0.5 * one_minus_f**0.75
            + self.tau * one_minus_f**1.375
            + one_minus_f**2
            + self.lambda_fric * self.l_over_dh
        )
        self.ksi_loc_base = num / (f**2)

        self.ksi_loc = self.ksi_loc_base * handbook_local_multiplier(
            self.Re,
            apply_corrections=self.apply_handbook_corrections,
            roughness_multiplier=self.handbook_roughness_multiplier,
            aspect_ratio=self.handbook_aspect_ratio,
        )

        self.delta_P = self.ksi_loc * 0.5 * self.rho * self.V**2

        self.Outlet.fluid = fluid
        self.Outlet.h = h
        self.Outlet.F = m
        self._propagate_pressure(self.delta_P)

        self.df = pd.DataFrame(
            {'ThickGridPlate': [self.Timestamp, fluid, m, self.d_hyd * 1000,
                                self.free_area_ratio, self.l_over_dh,
                                self.lambda_fric, self.tau,
                                self.V, self.Re, self.ksi_loc_base,
                                self.ksi_loc, self.delta_P]},
            index=['Timestamp', 'fluid', 'F_kgs', 'd_hyd_mm',
                   'free_area_ratio', 'l_over_dh',
                   'lambda_fric', 'tau',
                   'V_ms', 'Re', 'ksi_loc_base',
                   'ksi_loc', 'dP_Pa'])
        finalize_df(self)  # lignes communes P_in/P_out/F (results_frame)
