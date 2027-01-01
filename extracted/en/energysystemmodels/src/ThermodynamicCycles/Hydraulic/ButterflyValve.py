"""ButterflyValve -- Vanne papillon (butterfly valve).

Modèle de perte de charge pour vanne papillon.
Deux variantes : disque centré ou excentré (offcentering = présent offset en fermeture).

Caractéristique : Très faible perte en ouverture complète. Perte augmente
très rapidement lors de la fermeture (effet géométrique du disque de rotation).
Très utilisée en HVAC pour son peu d'encombrement.

Formule Hooper 2K :
    ζ = (K1/Re) + K∞(1 + 1/D_in)

Coefficients typiques (Hooper 1988, CRANE TP410) :
- Vanne papillon centré ouverte : K1=0.4, K∞=0.3
- Vanne papillon excentré ouverte : K1=0.35, K∞=0.25

Références :
- CRANE TP 410 : Flow of Fluids Through Valves, Fittings and Pipe
- Hooper, W.B. (1988)
- ProcessS.free.fr : Coefficients de perte de charge

Convention Python :
    Inlet  -> port amont
    Outlet -> port aval
    Paramètres : d_hyd (m), D_in_pouces (diamètre nominal pouces),
                 center_type ('centered' ou 'eccentric'),
                 angle_opening (0-90°), ouverture (0-1)
"""

import math
import warnings

import pandas as pd
from ThermodynamicCycles.Hydraulic import crane_valves
from ThermodynamicCycles.FluidPort.FluidPort import FluidPort, ThermoPropsSI
from ThermodynamicCycles.FluidPort.propagation import TwoPortPressureMixin
from ThermodynamicCycles.results_frame import finalize_df, stamp


class Object(TwoPortPressureMixin):
    """Vanne papillon (butterfly valve)."""

    INTERFACE = {'titre': 'Vanne papillon', 'entrees': ['Inlet'], 'sorties': ['Outlet'], 'parametres': [{'k': 'd_hyd', 'l': 'Diamètre hydraulique', 'u': 'm', 'defaut': 0.05}, {'k': 'ouverture', 'l': 'Ouverture (0 à 1)', 'u': '', 'defaut': 1.0}], 'choix': [{'k': 'center_type', 'l': 'Disque', 'options': ['centered', 'eccentric'], 'defaut': 'centered'}], 'resultats': [{'k': 'delta_P', 'l': 'Perte de charge', 'u': 'Pa'}, {'k': 'zeta', 'l': 'Coefficient de perte', 'u': ''}, {'k': 'V', 'l': 'Vitesse', 'u': 'm/s'}, {'k': 'Re', 'l': 'Nombre de Reynolds', 'u': ''}]}

    def __init__(self):
        self.Timestamp = None
        self.Inlet = FluidPort()
        self.Outlet = FluidPort()
        self.Outlet.callback = self.on_pressure_change
        self.df = []

        # Paramètres
        self.d_hyd = 0.05  # Diamètre hydraulique (m)
        self.D_in_pouces = 2.0  # Diamètre nominal (pouces)
        self.center_type = 'centered'  # 'centered' ou 'eccentric'
        # Story 80-11 : 'legacy' = comportement inchange bit-a-bit ;
        # 'crane' = K = n * f_T (Crane TP-410 ed.2009, p. A-29, matrice 3x3).
        self.source = 'legacy'
        # Type de disque au sens de Crane, pour lever l'ambiguite du mapping
        # centered/eccentric : 'centric' | 'double_offset' | 'triple_offset'.
        self.crane_disc_type = None
        self.ouverture = 1.0  # Position d'ouverture (0.0-1.0 = 0°-90°)
        self.angle_opening = 0.0  # Angle d'ouverture actuel (°)

        # Coefficients Hooper 2K selon variante
        self.coeff_base = {
            'centered': {'K1': 0.4, 'K_inf': 0.3},
            'eccentric': {'K1': 0.35, 'K_inf': 0.25},
        }

        # Résultats
        self.rho = 998.2  # kg/m³
        self.eta = None  # Viscosité dynamique (Pa·s)
        self.V = None  # Vitesse (m/s)
        self.Re = None  # Nombre de Reynolds
        self.K1 = None  # Coefficient laminaire
        self.K_inf = None  # Coefficient turbulent
        self.zeta = None  # Coefficient de perte (-)
        self.delta_P = 0  # Perte de charge (Pa)
        self.m_flow = None  # Débit massique (kg/s)

    def on_pressure_change(self):
        """Callback appelé lors d'un changement de pression."""
        self.calculate()

    def set_opening(self, opening_percent):
        """Définit l'ouverture de la vanne (0-100% = 0°-90°)."""
        self.ouverture = max(0.0, min(1.0, opening_percent / 100.0))
        self.angle_opening = self.ouverture * 90.0  # Conversion en degrés
        self.calculate()

    def calculate(self):
        """Calcule la perte de charge de la vanne papillon."""
        stamp(self)  # horodatage commun (results_frame)
        self.m_flow = self.Inlet.F

        # Propriétés du fluide
        self.rho = ThermoPropsSI('D', 'P', self.Inlet.P, 'H', self.Inlet.h, self.Inlet.fluid)
        self.eta = ThermoPropsSI('V', 'P', self.Inlet.P, 'H', self.Inlet.h, self.Inlet.fluid)

        # Géométrie
        A = (math.pi * self.d_hyd**2) / 4
        self.V = self.Inlet.F / (self.rho * A) if A > 0 else 0

        # Nombre de Reynolds
        self.Re = self._calculate_reynolds(self.rho, self.V, self.d_hyd, self.eta)

        # Coefficients avec effet d'angle d'ouverture
        base = self.coeff_base.get(self.center_type, self.coeff_base['centered'])
        self.K1, self.K_inf = self._apply_angle_factor(base['K1'], base['K_inf'])

        # Coefficient ζ (Hooper 2K)
        self.zeta = self._calculate_zeta()

        # Perte de charge
        self.delta_P = self.zeta * (0.5 * self.rho * self.V**2)

        # Propagation de pression
        self.Outlet.h = self.Inlet.h
        self.Outlet.F = self.Inlet.F
        self.Outlet.fluid = self.Inlet.fluid

        # Nature du fluide (fluid_regime) : liquide inchange ; gaz au-dela de
        # 10 % de perte -> masse volumique moyenne ; vapeur humide -> refus.
        self.delta_P = self._adapt_dp_to_fluid(self.delta_P, self.Inlet.P, None, False)
        # Outlet.P IMPOSEE -> on remonte Inlet.P ; Outlet.P calculee par nous au
        # tour precedent -> calcul direct (VB62, regle de TwoPortPressureMixin)
        if self._pp_prefer_upstream(self.Inlet.P, self.Outlet.P):
            self._pp_outlet_value = None
            self.Inlet.P = self.delta_P + self.Outlet.P
        else:
            if self.Inlet.P is not None:
                self._pp_outlet_value = self.Inlet.P - self.delta_P
                self.Outlet.P = self._pp_outlet_value

        # Logging
        self.df = pd.DataFrame(
            {
                'ButterflyValve': [
                    self.Timestamp,
                    self.Inlet.fluid,
                    self.center_type,
                    round(self.ouverture * 100, 1),
                    round(self.angle_opening, 1),
                    round(self.V, 3),
                    round(self.Re, 0),
                    round(self.zeta, 4),
                    round(self.delta_P, 1),
                    round(self.Inlet.P, 0),
                    round(self.Outlet.P, 0),
                ]
            },
            index=[
                'Timestamp',
                'fluid',
                'Center type',
                'Ouverture (%)',
                'Angle (°)',
                'V (m/s)',
                'Re',
                'ζ (-)',
                'ΔP (Pa)',
                'P_in (Pa)',
                'P_out (Pa)',
            ]
        )
        finalize_df(self)  # lignes communes P_in/P_out/F (results_frame)

    @staticmethod
    def _calculate_reynolds(rho, V, d_hyd, eta):
        """Calcule le nombre de Reynolds."""
        if eta > 0:
            return (rho * V * d_hyd) / eta
        return 0

    def _apply_angle_factor(self, K1_base, K_inf_base):
        """
        Applique un facteur basé sur l'angle d'ouverture (disque rotatif).
        Papillon : très rapide augmentation de perte en fermeture (sin²θ).
        """
        if self.ouverture <= 0:
            return 100 * K1_base, 100 * K_inf_base
        elif self.ouverture >= 1.0:
            return K1_base, K_inf_base
        else:
            # Loi du disque rotatif : ζ ∝ (1/cos(θ))³
            # Angle 0-90° correspondant à ouverture 1.0 → 0.0
            angle_rad = (1.0 - self.ouverture) * math.pi / 2  # 0 → 90°
            cos_angle = max(0.01, math.cos(angle_rad))  # Protection
            factor = 1.0 / (cos_angle**3 + 0.001)
            return K1_base * factor, K_inf_base * factor

    def _calculate_zeta(self):
        """Calcule le coefficient ζ selon Hooper 2K."""
        if self.ouverture <= 0 and self.Inlet.F:
            # VB49 : le ζ d'une vanne fermée était plus FAIBLE qu'à 10 %
            raise ValueError("ButterflyValve fermée : aucun débit possible, reçu %g kg/s"
                             % (self.Inlet.F,))
        # Story 80-11 : bascule EXPLICITE vers la source primaire.
        # ⚠️ Crane classe les papillons en centric / double offset / triple offset
        # (matrice 3x3 avec la plage de taille, p. A-29), là où ce module ne connaît
        # que 'centered' / 'eccentric'. Le mapping ci-dessous est le plus proche
        # défendable ; 'triple_offset' n'a AUCUN équivalent ici et se demande par
        # crane_disc_type. Voir AUDIT_COEFFICIENTS_2026-08.md.
        if self.source == 'crane':
            if self.ouverture < 1.0:
                warnings.warn("ButterflyValve source='crane' : ouverture = %g ignoree, Crane TP-410 "
                              "ne publie K que grande ouverte" % (self.ouverture,), stacklevel=3)
            disc = self.crane_disc_type
            if disc is None:
                disc = {'centered': 'centric', 'eccentric': 'double_offset'}.get(
                    self.center_type)
            if disc is None:
                raise ValueError(
                    "center_type %r sans equivalent Crane ; preciser crane_disc_type "
                    "parmi 'centric', 'double_offset', 'triple_offset'"
                    % (self.center_type,))
            return crane_valves.butterfly_zeta(disc, self.D_in_pouces)
        if self.source != 'legacy':
            raise ValueError(
                "source %r inconnue ; attendu 'legacy' ou 'crane'" % (self.source,))

        if self.Re > 0:
            return (self.K1 / self.Re) + self.K_inf * (1 + 1 / max(self.D_in_pouces, 0.5))
        else:
            return 0

    def network_plot_kwargs(self):
        """Arguments pour le tracé de courbe réseau."""
        return {
            'model': self,
            'x_label': 'Débit (m³/h)',
            'y_label': 'ΔP (Pa)',
            'title': f'Vanne papillon {self.center_type} - Ouverture={self.angle_opening:.0f}°',
        }

    def Plot(self):
        """Génère un graphique de la perte de charge en fonction du débit."""
        import numpy as np
        import matplotlib.pyplot as plt

        Q_min = 0.1
        Q_max = max(50, abs(self.Inlet.F) * 3600 * 2) if self.Inlet.F else 60
        Q_array = np.linspace(Q_min, Q_max, 100)

        delta_P_array = []
        for Q in Q_array:
            F = Q / 3600
            A = (math.pi * self.d_hyd**2) / 4
            V = F / (self.rho * A) if A > 0 else 0
            Re = self._calculate_reynolds(self.rho, V, self.d_hyd, self.eta or 1e-3)
            base = self.coeff_base.get(self.center_type, self.coeff_base['centered'])
            K1, K_inf = self._apply_angle_factor(base['K1'], base['K_inf'])
            if Re > 0:
                zeta = (K1 / Re) + K_inf * (1 + 1 / max(self.D_in_pouces, 0.5))
            else:
                zeta = 0
            dP = zeta * (0.5 * self.rho * V**2)
            delta_P_array.append(dP)

        fig, ax = plt.subplots()
        ax.plot(Q_array, delta_P_array, 'b-', linewidth=2, label=f'{self.center_type}')
        ax.scatter([abs(self.Inlet.F) * 3600], [self.delta_P], color='red', s=100, zorder=5, label='Point actuel')
        ax.set_xlabel('Débit (m³/h)')
        ax.set_ylabel('ΔP (Pa)')
        ax.set_title(f'Vanne papillon {self.center_type} : {self.angle_opening:.0f}° ({self.ouverture*100:.0f}%)')
        ax.grid(True)
        ax.legend()
        return fig
