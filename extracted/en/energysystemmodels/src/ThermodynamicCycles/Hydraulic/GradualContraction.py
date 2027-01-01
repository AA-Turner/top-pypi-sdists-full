"""GradualContraction -- confuseur conique (retrecissement progressif).

MODELE MANQUANT ajoute en 2026-09 : la bibliotheque ne connaissait que le
retrecissement BRUSQUE (SuddenContraction, Idel'chik 4.9). Les fonctions
Hooper 1988 `gradual_contraction_k` existaient sans modele a ports.

SOURCES
-------
correlation = 'idelchik' (DEFAUT) -- TABLE du Diagramme 5.23
    I. E. Idel'chik, *Handbook of Hydraulic Resistance*, 4e ed., Begell
    House, 2008 (exemplaire detenu), DIAGRAMME 5.23 p.375-376, << Converging
    nozzles of circular cross section in the system with l0/D0 > 0 >>,
    parois rectilignes (schema a, 1), Re >= 1e5 : table zeta = f(alpha, n0)
    transcrite dans `diffuser_tables.CONFUSER_TABLE`, interpolee
    bilineairement (hors bornes : valeur de bord + `domain_note`).

correlation = 'idelchik_formula' -- formule approchee du meme diagramme :

        zeta = (-0.0125 n0^4 + 0.0224 n0^3 - 0.00723 n0^2 + 0.00444 n0
                - 0.00745) (alpha_r^3 - 2 pi alpha_r^2 - 10 alpha_r) + zeta_fr

    avec n0 = F0/F1 <= 1 (petite section / grande section), alpha_r l'angle
    total du cone en RADIANS, le tout rapporte a la vitesse de SORTIE w0
    (petite section). zeta_fr est pris par l'eq. (5.9) p.300 ecrite pour
    la petite section : lambda / (8 sin(alpha/2)) (1 - n0^2).

    ⚠️ ECART MESURE formule / table (n0 = 0.64, lambda = 0.02) : -19 % a
    3 deg, -55 % a 10 deg, -21 % a 30 deg, 0 % a 55 deg, +13 % a 90 deg,
    +25 % a 180 deg. La source qualifie elle-meme la formule
    d'<< approximate >> ; a petit angle la perte est dominee par le
    frottement, donc par lambda, que la table ne precise pas. C'est pourquoi
    la TABLE est le defaut.

correlation = 'hooper'
    W. B. Hooper, Chemical Engineering, 7 nov. 1988, cas B, via
    `Hooper1988PipeSizeChange.gradual_contraction_k` (deja present).

Bilan statique (comme SuddenContraction) :
    P_aval - P_amont = -0.5 rho (V_small^2 - V_large^2) - dP_frottement

Convention Python :
    Inlet  -> port amont (grande section d_hyd_large)
    Outlet -> port aval  (petite section d_hyd_small, vitesse elevee)
    Parametres : d_hyd_small, d_hyd_large, angle_deg (angle TOTAL du cone),
                 roughness (m), correlation
"""

import math
import pandas as pd
from ThermodynamicCycles.FluidPort.FluidPort import FluidPort, ThermoPropsSI
from ThermodynamicCycles.FluidPort.propagation import TwoPortPressureMixin
from ThermodynamicCycles.Hydraulic.Hooper1988PipeSizeChange import (
    darcy_friction_factor,
    gradual_contraction_k,
)
from ThermodynamicCycles.Hydraulic.diffuser_tables import confuser_zeta_table
from ThermodynamicCycles.recalcul import refuser
from ThermodynamicCycles.results_frame import finalize_df, stamp


SOURCE = ("I. E. Idel'chik, Handbook of Hydraulic Resistance, 4th ed., "
          "Begell House, 2008, Diagram 5.23 pp. 375-376 (approximate "
          "formula) and eq. (5.9) p.300")

CORRELATIONS = ('idelchik', 'idelchik_formula', 'hooper')

#: Diag. 5.23, table << Values of zeta >>, ligne n0 = 0.64 : (alpha_deg, zeta).
ZETA_TABLE_N064 = ((3, 0.072), (5, 0.067), (10, 0.054), (30, 0.040),
                   (55, 0.058), (76, 0.076), (90, 0.094), (105, 0.112),
                   (120, 0.131), (150, 0.167), (180, 0.190))


def idelchik_confuser_zeta(area_ratio_small, angle_deg, lambda_fri):
    """zeta d'un confuseur conique rapporte a rho.w0^2/2 (SORTIE, petite section).

    `area_ratio_small` = n0 = F0/F1 <= 1 ; `angle_deg` = angle total du cone.
    Rend (zeta_total, zeta_conv, zeta_fr).
    """
    n0 = float(area_ratio_small)
    a = float(angle_deg)
    if not 0.0 < n0 <= 1.0:
        raise ValueError("F0/F1 doit etre dans ]0, 1], recu %r" % (n0,))
    if a <= 0.0 or a > 180.0:
        raise ValueError("angle_deg doit etre dans ]0, 180], recu %r" % (a,))
    ar = math.radians(a)
    poly = (-0.0125 * n0 ** 4 + 0.0224 * n0 ** 3 - 0.00723 * n0 ** 2
            + 0.00444 * n0 - 0.00745)
    zeta_conv = poly * (ar ** 3 - 2.0 * math.pi * ar ** 2 - 10.0 * ar)
    zeta_fr = float(lambda_fri) / (8.0 * math.sin(ar / 2.0)) * (1.0 - n0 ** 2)
    return zeta_conv + zeta_fr, zeta_conv, zeta_fr


class Object(TwoPortPressureMixin):
    INTERFACE = {'titre': 'Réduction conique (rétrécissement)', 'entrees': ['Inlet'], 'sorties': ['Outlet'], 'parametres': [{'k': 'd_hyd_large', 'l': 'Grand diamètre', 'u': 'm', 'defaut': 0.1}, {'k': 'd_hyd_small', 'l': 'Petit diamètre', 'u': 'm', 'defaut': 0.04}, {'k': 'angle_deg', 'l': 'Angle total du cône', 'u': '°', 'defaut': 30.0}, {'k': 'roughness', 'l': 'Rugosité absolue', 'u': 'm', 'defaut': 1.5e-06}], 'choix': [{'k': 'correlation', 'l': 'Corrélation', 'options': ['idelchik', 'legacy'], 'defaut': 'idelchik'}], 'resultats': [{'k': 'ksi_loc', 'l': 'Coefficient de perte (vitesse du petit diamètre)', 'u': ''}, {'k': 'V_small', 'l': 'Vitesse dans le petit diamètre', 'u': 'm/s'}]}

    def __init__(self):
        self.Timestamp = None

        self.Inlet = FluidPort()
        self.Outlet = FluidPort()

        # Parametres
        self.d_hyd_small = 0.04          # m -- aval (Outlet)
        self.d_hyd_large = 0.10          # m -- amont (Inlet)
        self.angle_deg = 30.0            # angle TOTAL du cone
        self.roughness = 1.5e-6          # m
        self.correlation = 'idelchik'

        # Sorties
        self.rho = None
        self.eta = None
        self.A_small = None
        self.A_large = None
        self.V_small = None
        self.V_large = None
        self.Re_small = None
        self.Re_large = None
        self.darcy_factor = None
        self.ksi_loc = None              # rapporte a V_small (sortie)
        self.ksi_conv = None
        self.ksi_fr = None
        self.length = None
        self.domain_note = ''
        self.delta_P_friction = None
        self.delta_P_static = None       # P_aval - P_amont (negatif)
        self.df = []

        self._wire_pressure_callbacks()

    def calculate(self):
        stamp(self)  # horodatage commun (results_frame)
        if self.correlation not in CORRELATIONS:
            raise ValueError("correlation inconnue %r ; attendu %s"
                             % (self.correlation, " | ".join(CORRELATIONS)))
        if not 0 < self.d_hyd_small <= self.d_hyd_large:          # VB49
            refuser(self, "GradualContraction : 0 < d_hyd_small <= d_hyd_large attendu, recu %r et %r m"
                    % (self.d_hyd_small, self.d_hyd_large))
        if not 0 < self.angle_deg <= 180:
            refuser(self, "GradualContraction : angle_deg = %r, angle total du cone dans ]0 ; 180] deg attendu"
                    % (self.angle_deg,))
        fluid = self.Inlet.fluid
        P = self._pressure_ref()
        h = self.Inlet.h
        m = self.Inlet.F if self.Inlet.F is not None else 0.0

        self.rho = ThermoPropsSI('D', 'P', P, 'H', h, fluid)
        self.eta = ThermoPropsSI('V', 'P', P, 'H', h, fluid)

        self.A_small = math.pi * self.d_hyd_small ** 2 / 4
        self.A_large = math.pi * self.d_hyd_large ** 2 / 4
        self.V_small = m / (self.rho * self.A_small) if self.A_small > 0 else 0.0
        self.V_large = m / (self.rho * self.A_large) if self.A_large > 0 else 0.0
        self.Re_small = (self.rho * abs(self.V_small) * self.d_hyd_small / self.eta
                         if self.eta > 0 else 0.0)
        self.Re_large = (self.rho * abs(self.V_large) * self.d_hyd_large / self.eta
                         if self.eta > 0 else 0.0)
        self.length = ((self.d_hyd_large - self.d_hyd_small) / 2.0
                       / math.tan(math.radians(self.angle_deg / 2.0)))

        if self.correlation == 'hooper':
            self.darcy_factor = darcy_friction_factor(
                self.Re_large, self.roughness / self.d_hyd_large)
            self.ksi_loc = gradual_contraction_k(
                self.d_hyd_small / self.d_hyd_large, self.Re_large,
                self.darcy_factor, self.angle_deg)
            self.ksi_conv, self.ksi_fr = None, None
        elif self.correlation == 'idelchik_formula':
            self.darcy_factor = darcy_friction_factor(
                self.Re_small, self.roughness / self.d_hyd_small)
            self.ksi_loc, self.ksi_conv, self.ksi_fr = idelchik_confuser_zeta(
                self.A_small / self.A_large, self.angle_deg, self.darcy_factor)
            self.domain_note = ''
        else:
            self.darcy_factor = darcy_friction_factor(
                self.Re_small, self.roughness / self.d_hyd_small)
            self.ksi_loc, self.domain_note = confuser_zeta_table(
                self.A_small / self.A_large, self.angle_deg)
            self.ksi_conv, self.ksi_fr = None, None

        self.delta_P_friction = self.ksi_loc * 0.5 * self.rho * self.V_small ** 2
        dP_cinetique = 0.5 * self.rho * (self.V_small ** 2 - self.V_large ** 2)
        self.delta_P_static = -(dP_cinetique + self.delta_P_friction)

        self.Outlet.fluid = fluid
        self.Outlet.h = h
        self.Outlet.F = m
        self._propagate_pressure(-self.delta_P_static)

        self.df = pd.DataFrame(
            {'GradualContraction': [self.Timestamp, fluid, m,
                                    self.d_hyd_small * 1000, self.d_hyd_large * 1000,
                                    self.angle_deg, self.length,
                                    self.V_small, self.V_large, self.Re_small,
                                    self.correlation, self.darcy_factor,
                                    self.ksi_conv, self.ksi_fr, self.ksi_loc,
                                    self.delta_P_friction, self.delta_P_static]},
            index=['Timestamp', 'fluid', 'F_kgs', 'd_small_mm', 'd_large_mm',
                   'angle_deg', 'length_m', 'V_small_ms', 'V_large_ms',
                   'Re_small', 'correlation', 'darcy_factor',
                   'ksi_conv', 'ksi_fr', 'ksi_loc',
                   'dP_friction_Pa', 'dP_static_Pa'])
        finalize_df(self)  # lignes communes P_in/P_out/F (results_frame)

    def network_plot_kwargs(self):
        dns, dnl = int(self.d_hyd_small * 1000), int(self.d_hyd_large * 1000)
        info = [
            "DN amont: %d mm  →  DN aval: %d mm" % (dnl, dns),
            "Angle: %.1f°" % self.angle_deg,
            "Vitesse aval: %.2f m/s" % (self.V_small or 0.0),
            "ξ local: %.3f" % (self.ksi_loc or 0.0),
        ]
        return dict(
            dp_series=[("delta_P_friction", "Confuseur conique (frottement)")],
            set_flow=lambda m, F: setattr(m.Inlet, "F", F),
            get_flow=lambda m: m.Inlet.F,
            area=self.A_small,
            title="Courbe de réseau - Confuseur DN%d→DN%d" % (dnl, dns),
            info=info,
        )

    def Plot(self):
        from ThermodynamicCycles.Hydraulic.network_plot import plot_pressure_network
        return plot_pressure_network(self, **self.network_plot_kwargs())
