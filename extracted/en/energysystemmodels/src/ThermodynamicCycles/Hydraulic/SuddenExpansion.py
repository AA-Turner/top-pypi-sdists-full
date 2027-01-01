"""SuddenExpansion -- elargissement brusque (Modelica PressureLoss.Orifice.SuddenExpansionOrifice).

Perte de charge par theoreme de Borda-Carnot :
    ksi_LOC = (1 - A_small/A_large)^2     (ramene a V_small = V_amont)
    delta_P_friction = ksi * 0.5 * rho * V_small^2

Bilan statique (Bernoulli generalise):
    P_static_amont + 0.5*rho*V_small^2 = P_static_aval + 0.5*rho*V_large^2 + delta_P_friction
    => P_aval - P_amont = 0.5*rho*(V_small^2 - V_large^2) - delta_P_friction
       (la pression statique remonte, mais moins qu'en ecoulement parfait)

Convention Python :
    Inlet  -> port amont (cote petite section, vitesse elevee)
    Outlet -> port aval (cote grande section)
    Parametres : d_hyd_small, d_hyd_large

VALIDATION (09/12/2026, VA95) : Idel'chik, *Handbook of Hydraulic Resistance*
4e éd. (2008), Diagram 4.1 p. 246 (``idelchik``, relu), Re >= 3,3e3, sans
chicane : la corrélation par défaut (Borda-Carnot) retrouve la table « Values
of zeta' » courbe 1 pour F0/F2 = 0,1 à 0,8 (0,81 ... 0,04) à 0,01 près ; seul
F0/F2 = 0,3 diffère (0,49 calculé, 0,50 imprimé). Non couverts : régime
500 <= Re < 3,3e3 (graph b) et option chicanes (0,6 x). Test :
test/Hydraulic/test_changement_section_idelchik_4_1_4_9.py.
"""

import math
import pandas as pd
from ThermodynamicCycles.FluidPort.FluidPort import FluidPort, ThermoPropsSI
from ThermodynamicCycles.FluidPort.propagation import TwoPortPressureMixin
from ThermodynamicCycles.Hydraulic.Hooper1988PipeSizeChange import (
    darcy_friction_factor,
    sharp_expansion_k,
)
from ThermodynamicCycles.Hydraulic.HandbookCorrections import handbook_local_multiplier
from ThermodynamicCycles.recalcul import refuser
from ThermodynamicCycles.results_frame import finalize_df, stamp


class Object(TwoPortPressureMixin):
    INTERFACE = {'titre': 'Élargissement brusque', 'entrees': ['Inlet'], 'sorties': ['Outlet'], 'parametres': [{'k': 'd_hyd_small', 'l': 'Diamètre amont', 'u': 'm', 'defaut': 0.04}, {'k': 'd_hyd_large', 'l': 'Diamètre aval', 'u': 'm', 'defaut': 0.1}, {'k': 'roughness', 'l': 'Rugosité absolue', 'u': 'm', 'defaut': 1.5e-06}, {'k': 'correlation', 'l': 'Corrélation (Borda-Carnot, Hooper…)', 'u': '', 'defaut': 'Borda-Carnot'}], 'choix': [{'k': 'apply_handbook_corrections', 'l': 'Corrections Idelchik', 'options': [False, True], 'defaut': False}], 'resultats': [{'k': 'delta_P_friction', 'l': 'Perte de charge irréversible', 'u': 'Pa'}, {'k': 'delta_P_static', 'l': 'Variation de pression statique', 'u': 'Pa'}, {'k': 'ksi_loc', 'l': 'Coefficient de perte', 'u': ''}, {'k': 'V_small', 'l': 'Vitesse amont', 'u': 'm/s'}, {'k': 'Re_small', 'l': 'Nombre de Reynolds amont', 'u': ''}]}

    def __init__(self):
        self.Timestamp = None

        self.Inlet = FluidPort()
        self.Outlet = FluidPort()

        # Parametres
        self.d_hyd_small = 0.04          # m -- amont (Inlet)
        self.d_hyd_large = 0.10          # m -- aval (Outlet)
        self.correlation = "Borda-Carnot"
        self.roughness = 1.5e-6          # m

        # Sorties
        self.rho = None
        self.A_small = None
        self.A_large = None
        self.V_small = None
        self.V_large = None
        self.ksi_loc = None
        self.ksi_loc_base = None
        self.Re_small = None
        self.darcy_factor = None
        self.delta_P_friction = None     # frottement (perte irreversible)
        self.delta_P_static = None       # P_aval - P_amont (= dP_cinetique - dP_friction, cf. calculate)
        self.df = []

        # Ajustements optionnels inspirés du handbook Idelchik.
        self.apply_handbook_corrections = False
        self.handbook_roughness_multiplier = None
        self.handbook_aspect_ratio = None

        # Propagation de pression backend (callback Outlet/Inlet -> recalcul).
        self._wire_pressure_callbacks()

    def calculate(self):
        stamp(self)  # horodatage commun (results_frame)
        if not 0 < self.d_hyd_small <= self.d_hyd_large:          # VB49
            refuser(self, "SuddenExpansion : 0 < d_hyd_small <= d_hyd_large attendu, recu %r et %r m"
                    % (self.d_hyd_small, self.d_hyd_large))
        if not str(self.correlation).lower().startswith(('borda', 'idel', 'hooper')):
            refuser(self, "SuddenExpansion : correlation = %r inconnue ; attendu 'Borda-Carnot' ou 'Hooper 1988'"
                    % (self.correlation,))
        fluid = self.Inlet.fluid
        P = self._pressure_ref()   # Inlet.P sinon Outlet.P (remontee aval possible)
        h = self.Inlet.h
        m = self.Inlet.F if self.Inlet.F is not None else 0.0

        self.rho = ThermoPropsSI('D', 'P', P, 'H', h, fluid)

        self.A_small = math.pi * self.d_hyd_small ** 2 / 4
        self.A_large = math.pi * self.d_hyd_large ** 2 / 4

        self.V_small = m / (self.rho * self.A_small) if self.A_small > 0 else 0.0
        self.V_large = m / (self.rho * self.A_large) if self.A_large > 0 else 0.0

        # Both correlations are referenced to V_small (upstream).
        ratio = self.A_small / self.A_large if self.A_large > 0 else 0.0
        # Reynolds calcule quelle que soit la correlation (VB54, 23/12/2026) : la
        # correction de rugosite en depend, elle restait sans effet par defaut
        mu = ThermoPropsSI('V', 'P', P, 'H', h, fluid)
        self.Re_small = (
            self.rho * abs(self.V_small) * self.d_hyd_small / mu
            if mu > 0 else 0.0
        )
        if str(self.correlation).lower().startswith("hooper"):
            self.darcy_factor = darcy_friction_factor(
                self.Re_small,
                self.roughness / self.d_hyd_small,
            )
            self.ksi_loc_base = sharp_expansion_k(
                self.d_hyd_small / self.d_hyd_large,
                self.darcy_factor,
            )
        else:
            # Historical/default Borda-Carnot behaviour.
            self.ksi_loc_base = (1.0 - ratio) ** 2

        self.ksi_loc = self.ksi_loc_base * handbook_local_multiplier(
            self.Re_small,
            apply_corrections=self.apply_handbook_corrections,
            roughness_multiplier=self.handbook_roughness_multiplier,
            aspect_ratio=self.handbook_aspect_ratio,
        )

        self.delta_P_friction = self.ksi_loc * 0.5 * self.rho * self.V_small ** 2

        # Variation pression statique : dP_cinetique = 0.5*rho*(V_small^2 - V_large^2) > 0
        # P_aval = P_amont + dP_cinetique - dP_friction
        dP_cinetique = 0.5 * self.rho * (self.V_small ** 2 - self.V_large ** 2)
        # P_static rises if dP_cinetique > dP_friction
        delta_P_total = dP_cinetique - self.delta_P_friction
        self.delta_P_static = delta_P_total

        self.Outlet.fluid = fluid
        self.Outlet.h = h
        self.Outlet.F = m
        # delta_P_total = P_aval - P_amont (signe) -> perte = -delta_P_total.
        self._propagate_pressure(-delta_P_total)       # >0 -> P statique remonte

        self.df = pd.DataFrame(
            {'SuddenExpansion': [self.Timestamp, fluid, m,
                                 self.d_hyd_small * 1000, self.d_hyd_large * 1000,
                                 self.V_small, self.V_large,
                                     self.correlation, self.Re_small,
                                     self.darcy_factor, self.ksi_loc_base, self.ksi_loc, self.delta_P_friction,
                                 self.delta_P_static]},
            index=['Timestamp', 'fluid', 'F_kgs',
                   'd_small_mm', 'd_large_mm',
                   'V_small_ms', 'V_large_ms',
                   'correlation', 'Re_small', 'darcy_factor',
                             'ksi_loc_base', 'ksi_loc', 'dP_friction_Pa', 'dP_static_Pa'])
        finalize_df(self)  # lignes communes P_in/P_out/F (results_frame)

    def network_plot_kwargs(self):
        dns, dnl = int(self.d_hyd_small * 1000), int(self.d_hyd_large * 1000)
        info = [
            "DN amont: %d mm  →  DN aval: %d mm" % (dns, dnl),
            "Section amont: %.2f cm²" % ((self.A_small or 0.0) * 1e4),
            "Vitesse amont: %.2f m/s" % (self.V_small or 0.0),
            "ξ local: %.3f" % (self.ksi_loc or 0.0),
        ]
        return dict(
            dp_series=[("delta_P_friction", "Élargissement brusque (frottement)")],
            set_flow=lambda m, F: setattr(m.Inlet, "F", F),
            get_flow=lambda m: m.Inlet.F,
            area=self.A_small,
            title="Courbe de réseau - Élargissement brusque DN%d→DN%d" % (dns, dnl),
            info=info,
        )

    def Plot(self):
        """Courbe de réseau (perte de charge vs débit) + point de fonctionnement."""
        from ThermodynamicCycles.Hydraulic.network_plot import plot_pressure_network
        return plot_pressure_network(self, **self.network_plot_kwargs())
