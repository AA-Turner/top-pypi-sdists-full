"""BallValve -- Vanne à boule (ball valve).

Modèle de perte de charge pour vanne à boule.
Deux variantes : passage standard ou passage intégral (full-bore).

Caractéristique : Très basse perte de charge en ouverture complète,
commutation rapide (fermeture à 90°). La perte augmente légèrement
avec l'angle d'ouverture selon le design internal.

Formule Hooper 2K :
    ζ = (K1/Re) + K∞(1 + 1/D_in)

Coefficients typiques (Hooper 1988, CRANE TP410) :
- Vanne à boule standard ouverte : K1=0.5, K∞=0.25
- Vanne à boule passage intégral ouverte : K1=0.3, K∞=0.15

Références :
- CRANE TP 410 : Flow of Fluids Through Valves, Fittings and Pipe
- Hooper, W.B. (1988)
- ProcessS.free.fr : Coefficients de perte de charge

Convention Python :
    Inlet  -> port amont
    Outlet -> port aval
    Paramètres : d_hyd (m), D_in_pouces (diamètre nominal pouces),
                 bore_type ('standard' ou 'full-bore'),
                 angle_opening (0-90°, effet sur perte), ouverture (0-1)
"""

import math
import warnings

import pandas as pd
from ThermodynamicCycles.Hydraulic import crane_valves
from ThermodynamicCycles.FluidPort.FluidPort import FluidPort, ThermoPropsSI
from ThermodynamicCycles.FluidPort.propagation import TwoPortPressureMixin
from ThermodynamicCycles.results_frame import finalize_df, stamp


class Object(TwoPortPressureMixin):
    """Vanne à boule (ball valve)."""

    INTERFACE = {
        'titre': 'Vanne à boisseau sphérique', 'entrees': ['Inlet'], 'sorties': ['Outlet'], 'parametres': [{'k': 'd_hyd', 'l': 'Diamètre hydraulique', 'u': 'm', 'defaut': 0.05}, {'k': 'ouverture', 'l': 'Ouverture (0 à 1)', 'u': '', 'defaut': 1.0}], 'choix': [{'k': 'bore_type', 'l': 'Passage', 'options': ['standard', 'full-bore'], 'defaut': 'standard'}], 'resultats': [{'k': 'delta_P', 'l': 'Perte de charge', 'u': 'Pa'}, {'k': 'zeta', 'l': 'Coefficient de perte', 'u': ''}, {'k': 'V', 'l': 'Vitesse', 'u': 'm/s'}, {'k': 'Re', 'l': 'Nombre de Reynolds', 'u': ''}]}

    def __init__(self):
        self.Timestamp = None
        self.Inlet = FluidPort()
        self.Outlet = FluidPort()
        self.Outlet.callback = self.on_pressure_change
        self.df = []

        # Paramètres
        self.d_hyd = 0.05  # Diamètre hydraulique (m)
        self.D_in_pouces = 2.0  # Diamètre nominal (pouces)
        self.bore_type = 'standard'  # 'standard' ou 'full-bore'
        # Story 80-11 : 'legacy' = comportement inchange bit-a-bit ;
        # 'crane' = K = n * f_T (Crane TP-410 ed.2009, pp. A-28/A-29).
        self.source = 'legacy'
        self.ouverture = 1.0  # Position d'ouverture (0.0-1.0 = 0°-90°)
        self.angle_opening = 0.0  # Angle d'ouverture actuel (°)

        # Coefficients Hooper 2K selon variante
        self.coeff_base = {
            'standard': {'K1': 0.5, 'K_inf': 0.25},
            'full-bore': {'K1': 0.3, 'K_inf': 0.15},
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
        """Calcule la perte de charge de la vanne à boule."""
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
        base = self.coeff_base.get(self.bore_type, self.coeff_base['standard'])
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
                'BallValve': [
                    self.Timestamp,
                    self.Inlet.fluid,
                    self.bore_type,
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
                'Bore type',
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
        Applique un facteur basé sur l'angle d'ouverture.
        Vanne à boule : fermeture non-linéaire, surtout en derniers degrés.
        """
        if self.ouverture <= 0:
            return 100 * K1_base, 100 * K_inf_base
        elif self.ouverture >= 1.0:
            return K1_base, K_inf_base
        else:
            # Modèle quadratique : légère augmentation de perte près de fermeture
            # Vanne boule : généralement linéaire jusqu'à ~10°, puis rapide
            angle_frac = self.ouverture  # 0 à 1 correspondant 0° à 90°
            factor = angle_frac**2.2  # Exposant > 2 pour non-linéarité
            return K1_base / (factor + 0.001), K_inf_base / (factor + 0.001)

    def _calculate_zeta(self):
        """Calcule le coefficient ζ selon Hooper 2K."""
        if self.ouverture <= 0 and self.Inlet.F:
            # VB49 : le ζ d'une vanne fermée était plus FAIBLE qu'à 10 %
            raise ValueError("BallValve fermée : aucun débit possible, reçu %g kg/s"
                             % (self.Inlet.F,))
        # Story 80-11 : bascule EXPLICITE vers la source primaire.
        if self.source == 'crane':
            if self.ouverture < 1.0:
                warnings.warn("BallValve source='crane' : ouverture = %g ignoree, Crane TP-410 "
                              "ne publie K que grande ouverte" % (self.ouverture,), stacklevel=3)
            families = {'standard': 'ball', 'full-bore': 'ball'}
            if self.bore_type not in families:
                raise ValueError(
                    "variante %r sans equivalent tabule par Crane TP-410 ; "
                    "familles couvertes : %s" % (self.bore_type, sorted(families)))
            return crane_valves.zeta(families[self.bore_type], self.D_in_pouces)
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
            'title': f'Vanne à boule {self.bore_type} - Ouverture={self.angle_opening:.0f}°',
        }

    def Plot(self):
        """Génère un graphique de la perte de charge en fonction du débit."""
        import numpy as np
        import matplotlib.pyplot as plt

        Q_min = 0.1
        Q_max = max(40, abs(self.Inlet.F) * 3600 * 2) if self.Inlet.F else 50
        Q_array = np.linspace(Q_min, Q_max, 100)

        delta_P_array = []
        for Q in Q_array:
            F = Q / 3600
            A = (math.pi * self.d_hyd**2) / 4
            V = F / (self.rho * A) if A > 0 else 0
            Re = self._calculate_reynolds(self.rho, V, self.d_hyd, self.eta or 1e-3)
            base = self.coeff_base.get(self.bore_type, self.coeff_base['standard'])
            K1, K_inf = self._apply_angle_factor(base['K1'], base['K_inf'])
            if Re > 0:
                zeta = (K1 / Re) + K_inf * (1 + 1 / max(self.D_in_pouces, 0.5))
            else:
                zeta = 0
            dP = zeta * (0.5 * self.rho * V**2)
            delta_P_array.append(dP)

        fig, ax = plt.subplots()
        ax.plot(Q_array, delta_P_array, 'b-', linewidth=2, label=f'{self.bore_type}')
        ax.scatter([abs(self.Inlet.F) * 3600], [self.delta_P], color='red', s=100, zorder=5, label='Point actuel')
        ax.set_xlabel('Débit (m³/h)')
        ax.set_ylabel('ΔP (Pa)')
        ax.set_title(f'Vanne à boule {self.bore_type} : {self.angle_opening:.0f}° ({self.ouverture*100:.0f}%)')
        ax.grid(True)
        ax.legend()
        return fig
