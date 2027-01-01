"""GradualExpansion -- diffuseur conique (elargissement progressif).

MODELE MANQUANT ajoute en 2026-09 : la bibliotheque ne connaissait que
l'elargissement BRUSQUE (SuddenExpansion, Borda-Carnot). Les fonctions
Hooper 1988 `gradual_expansion_k` existaient mais aucun modele a ports ne
les exposait.

SOURCES
-------
correlation = 'idelchik' (DEFAUT) -- TABLE du Diagramme 5.2
    I. E. Idel'chik, *Handbook of Hydraulic Resistance*, 4e ed., Begell
    House, 2008 (exemplaire detenu), Diagramme 5.2 p.338-340 : zeta_d =
    f(alpha, n, Re) transcrite dans `diffuser_tables.DIFFUSER_TABLE` et
    interpolee (trilineaire ; hors bornes : valeur de bord + `domain_note`).
    Champ de vitesse uniforme a l'entree (l0/D0 = 0).

correlation = 'idelchik_formula' -- eq. (5.7)-(5.9), section 5.1 :
        eq. (5.7)-(5.8) p.300 : zeta_exp = 3.2 k tan^1.25(alpha/2) (1 - 1/n)^2
                                k = 1 pour un diffuseur conique
        eq. (5.9)       p.300 : zeta_fr  = lambda / (8 sin(alpha/2)) (1 - 1/n^2)
    avec n = F1/F0 (rapport des sections sortie/entree), le tout rapporte a
    la vitesse d'ENTREE w0 (petite section). Domaine : alpha <= 40 deg.
    Au-dela de 40 deg phi_exp est sature a 1.0 (interpolation lineaire entre
    40 et 60 deg) et `domain_note` le signale.
    ⚠️ ECART MESURE formule / table (n = 4, Re >= 6e5, lambda = 0.0125) :
    -26 % a 3 deg, +27 % a 10 deg, -11 % a 20 deg, -8 % a 30 deg, +4 % a
    45 deg, -3 % a 90 deg. C'est pourquoi la TABLE est le defaut.

correlation = 'hooper'
    W. B. Hooper, "Calculate Head Loss Caused by Change in Pipe Size",
    Chemical Engineering, 7 nov. 1988, cas G, via
    `Hooper1988PipeSizeChange.gradual_expansion_k` (fonction deja presente).

Bilan statique (Bernoulli generalise, comme SuddenExpansion) :
    P_aval - P_amont = 0.5 rho (V_small^2 - V_large^2) - dP_frottement

Convention Python :
    Inlet  -> port amont (petite section d_hyd_small, vitesse elevee)
    Outlet -> port aval  (grande section d_hyd_large)
    Parametres : d_hyd_small, d_hyd_large, angle_deg (angle TOTAL au sommet
                 du cone), roughness (m), correlation
"""

import math
import pandas as pd
from ThermodynamicCycles.FluidPort.FluidPort import FluidPort, ThermoPropsSI
from ThermodynamicCycles.FluidPort.propagation import TwoPortPressureMixin
from ThermodynamicCycles.Hydraulic.Hooper1988PipeSizeChange import (
    darcy_friction_factor,
    gradual_expansion_k,
)
from ThermodynamicCycles.Hydraulic.diffuser_tables import diffuser_zeta_table
from ThermodynamicCycles.recalcul import refuser
from ThermodynamicCycles.results_frame import finalize_df, stamp


SOURCE = ("I. E. Idel'chik, Handbook of Hydraulic Resistance, 4th ed., "
          "Begell House, 2008, eq. (5.7)-(5.9) p.300 and Diagram 5.2 "
          "pp. 338-340")

CORRELATIONS = ('idelchik', 'idelchik_formula', 'hooper')


def idelchik_diffuser_zeta(area_ratio, angle_deg, lambda_fri):
    """zeta d'un diffuseur conique rapporte a rho.w0^2/2 (entree).

    `area_ratio` = n = F1/F0 >= 1 ; `angle_deg` = angle total du cone ;
    `lambda_fri` = coefficient de frottement de Darcy (entree).
    Rend (zeta_total, zeta_exp, zeta_fr, phi_exp, note).
    """
    n = float(area_ratio)
    a = float(angle_deg)
    if n < 1.0:
        raise ValueError("F1/F0 doit etre >= 1 pour un diffuseur, recu %r" % (n,))
    if a <= 0.0 or a > 180.0:
        raise ValueError("angle_deg doit etre dans ]0, 180], recu %r" % (a,))
    half = math.radians(a / 2.0)
    note = ''
    if a <= 40.0:
        phi = 3.2 * math.tan(half) ** 1.25
    else:
        phi40 = 3.2 * math.tan(math.radians(20.0)) ** 1.25    # 0.906
        if a < 60.0:
            phi = phi40 + (a - 40.0) / 20.0 * (1.0 - phi40)
        else:
            phi = 1.0
        note = ("alpha = %.0f deg > 40 deg : hors domaine de l'eq. (5.8) ; "
                "phi_exp sature a 1.0 d'apres les tables du Diagramme 5.2 "
                "(interpolation lineaire entre 40 et 60 deg)" % a)
    zeta_exp = phi * (1.0 - 1.0 / n) ** 2
    zeta_fr = float(lambda_fri) / (8.0 * math.sin(half)) * (1.0 - 1.0 / n ** 2)
    return zeta_exp + zeta_fr, zeta_exp, zeta_fr, phi, note


class Object(TwoPortPressureMixin):
    INTERFACE = {'titre': 'Élargissement conique', 'entrees': ['Inlet'], 'sorties': ['Outlet'], 'parametres': [{'k': 'd_hyd_large', 'l': 'Grand diamètre', 'u': 'm', 'defaut': 0.1}, {'k': 'd_hyd_small', 'l': 'Petit diamètre', 'u': 'm', 'defaut': 0.04}, {'k': 'angle_deg', 'l': 'Angle total du cône', 'u': '°', 'defaut': 10.0}, {'k': 'roughness', 'l': 'Rugosité absolue', 'u': 'm', 'defaut': 1.5e-06}], 'choix': [{'k': 'correlation', 'l': 'Corrélation', 'options': ['idelchik', 'legacy'], 'defaut': 'idelchik'}], 'resultats': [{'k': 'ksi_loc', 'l': 'Coefficient de perte (vitesse du petit diamètre)', 'u': ''}, {'k': 'V_small', 'l': 'Vitesse dans le petit diamètre', 'u': 'm/s'}]}

    def __init__(self):
        self.Timestamp = None

        self.Inlet = FluidPort()
        self.Outlet = FluidPort()

        # Parametres
        self.d_hyd_small = 0.04          # m -- amont (Inlet)
        self.d_hyd_large = 0.10          # m -- aval (Outlet)
        self.angle_deg = 10.0            # angle TOTAL du cone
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
        self.darcy_factor = None
        self.ksi_loc = None              # rapporte a V_small
        self.ksi_exp = None
        self.ksi_fr = None
        self.phi_exp = None
        self.domain_note = ''
        self.length = None               # longueur du cone, m (info)
        self.delta_P_friction = None     # perte irreversible, Pa
        self.delta_P_static = None       # P_aval - P_amont, Pa
        self.df = []

        self._wire_pressure_callbacks()

    def calculate(self):
        stamp(self)  # horodatage commun (results_frame)
        if self.correlation not in CORRELATIONS:
            raise ValueError("correlation inconnue %r ; attendu %s"
                             % (self.correlation, " | ".join(CORRELATIONS)))
        if not 0 < self.d_hyd_small <= self.d_hyd_large:          # VB49
            refuser(self, "GradualExpansion : 0 < d_hyd_small <= d_hyd_large attendu, recu %r et %r m"
                    % (self.d_hyd_small, self.d_hyd_large))
        if not 0 < self.angle_deg <= 180:
            refuser(self, "GradualExpansion : angle_deg = %r, angle total du cone dans ]0 ; 180] deg attendu"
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
        self.darcy_factor = darcy_friction_factor(
            self.Re_small, self.roughness / self.d_hyd_small)
        self.length = ((self.d_hyd_large - self.d_hyd_small) / 2.0
                       / math.tan(math.radians(self.angle_deg / 2.0)))

        n = self.A_large / self.A_small
        if self.correlation == 'hooper':
            self.ksi_loc = gradual_expansion_k(
                self.d_hyd_small / self.d_hyd_large, self.darcy_factor,
                self.angle_deg)
            self.ksi_exp, self.ksi_fr, self.phi_exp = None, None, None
            self.domain_note = ''
        elif self.correlation == 'idelchik_formula':
            (self.ksi_loc, self.ksi_exp, self.ksi_fr, self.phi_exp,
             self.domain_note) = idelchik_diffuser_zeta(
                n, self.angle_deg, self.darcy_factor)
        else:
            self.ksi_loc, self.domain_note = diffuser_zeta_table(
                n, self.angle_deg, self.Re_small)
            self.ksi_exp, self.ksi_fr, self.phi_exp = None, None, None

        self.delta_P_friction = self.ksi_loc * 0.5 * self.rho * self.V_small ** 2
        dP_cinetique = 0.5 * self.rho * (self.V_small ** 2 - self.V_large ** 2)
        self.delta_P_static = dP_cinetique - self.delta_P_friction

        self.Outlet.fluid = fluid
        self.Outlet.h = h
        self.Outlet.F = m
        self._propagate_pressure(-self.delta_P_static)

        self.df = pd.DataFrame(
            {'GradualExpansion': [self.Timestamp, fluid, m,
                                  self.d_hyd_small * 1000, self.d_hyd_large * 1000,
                                  self.angle_deg, self.length,
                                  self.V_small, self.V_large, self.Re_small,
                                  self.correlation, self.darcy_factor,
                                  self.ksi_exp, self.ksi_fr, self.ksi_loc,
                                  self.delta_P_friction, self.delta_P_static]},
            index=['Timestamp', 'fluid', 'F_kgs', 'd_small_mm', 'd_large_mm',
                   'angle_deg', 'length_m', 'V_small_ms', 'V_large_ms',
                   'Re_small', 'correlation', 'darcy_factor',
                   'ksi_exp', 'ksi_fr', 'ksi_loc',
                   'dP_friction_Pa', 'dP_static_Pa'])
        finalize_df(self)  # lignes communes P_in/P_out/F (results_frame)

    def network_plot_kwargs(self):
        dns, dnl = int(self.d_hyd_small * 1000), int(self.d_hyd_large * 1000)
        info = [
            "DN amont: %d mm  →  DN aval: %d mm" % (dns, dnl),
            "Angle: %.1f°" % self.angle_deg,
            "Vitesse amont: %.2f m/s" % (self.V_small or 0.0),
            "ξ local: %.3f" % (self.ksi_loc or 0.0),
        ]
        return dict(
            dp_series=[("delta_P_friction", "Diffuseur conique (frottement)")],
            set_flow=lambda m, F: setattr(m.Inlet, "F", F),
            get_flow=lambda m: m.Inlet.F,
            area=self.A_small,
            title="Courbe de réseau - Diffuseur DN%d→DN%d" % (dns, dnl),
            info=info,
        )

    def Plot(self):
        from ThermodynamicCycles.Hydraulic.network_plot import plot_pressure_network
        return plot_pressure_network(self, **self.network_plot_kwargs())
