"""HooperMethod2K -- Méthode 2K (Hooper, 1981).

Modèle générique de perte de charge tenant compte du nombre de Reynolds.

Formule de Hooper (1981) :
    ζ = (K1/Re) + K∞(1 + 1/D_in)

où :
    - K1 : coefficient pour régime laminaire
    - K∞ : coefficient pour régime turbulent
    - D_in : diamètre nominal du raccordement (pouces)
    - Re : nombre de Reynolds

Cette méthode améliore les coefficients statiques en les rendant dépendants du Re,
ce qui est crucial pour les régimes laminaires et les transitions.

Références :
- W. Hooper (1981), "The Two K Method Predicts Head Losses in Pipe Fittings"
  Chemical Engineering, August 17, 1981

Convention Python :
    Inlet  -> port amont
    Outlet -> port aval
    Paramètres : d_hyd (m), K1, K_inf, D_in_pouces
"""

import math
import pandas as pd
from ThermodynamicCycles.FluidPort.FluidPort import FluidPort, ThermoPropsSI
from ThermodynamicCycles.FluidPort.propagation import TwoPortPressureMixin
from ThermodynamicCycles.results_frame import finalize_df, stamp


class Object(TwoPortPressureMixin):
    """Singularité hydraulique utilisant la méthode 2K de Hooper."""

    INTERFACE = {
        'titre': 'Singularité hydraulique (méthode 2K de Hooper)',
        'entrees': ['Inlet'], 'sorties': ['Outlet'],
        'parametres': [
            {'k': 'd_hyd', 'l': 'Diamètre hydraulique', 'u': 'm', 'defaut': 0.05},
            {'k': 'D_in_pouces', 'l': 'Diamètre nominal', 'u': 'pouce', 'defaut': 2.0},
            {'k': 'K1', 'l': 'Coefficient laminaire K1', 'u': '-', 'defaut': 0.5},
            {'k': 'K_inf', 'l': 'Coefficient turbulent asymptotique K_inf', 'u': '-', 'defaut': 0.3},
        ],
        'resultats': [
            {'k': 'delta_P', 'l': 'Perte de charge', 'u': 'Pa'},
            {'k': 'zeta', 'l': 'Coefficient de perte', 'u': '-'},
            {'k': 'V', 'l': 'Vitesse', 'u': 'm/s'},
            {'k': 'Re', 'l': 'Nombre de Reynolds', 'u': '-'},
            {'k': 'm_flow', 'l': 'Débit massique', 'u': 'kg/s'},
        ],
    }

    def __init__(self):
        self.Timestamp = None
        self.Inlet = FluidPort()
        self.Outlet = FluidPort()
        self.Outlet.callback = self.on_pressure_change
        self.df = []

        # Paramètres géométriques
        self.d_hyd = 0.05  # Diamètre hydraulique (m)
        self.D_in_pouces = 2.0  # Diamètre nominal en pouces

        # Coefficients 2K (à définir selon l'accessoire)
        self.K1 = 0.5  # Coefficient régime laminaire (augmente perte à faible Re)
        self.K_inf = 0.3  # Coefficient régime turbulent asymptotique

        # Résultats
        self.rho = 998.2  # kg/m³
        self.eta = None  # Viscosité dynamique (Pa·s)
        self.V = None  # Vitesse (m/s)
        self.Re = None  # Nombre de Reynolds
        self.zeta = None  # Coefficient de perte (-)
        self.delta_P = 0  # Perte de charge (Pa)
        self.m_flow = None  # Débit massique (kg/s)

    def on_pressure_change(self):
        """Callback appelé lors d'un changement de pression."""
        self.calculate()

    def calculate(self):
        """Calcule la perte de charge selon la méthode 2K de Hooper."""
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

        # Coefficient ζ selon Hooper
        self.zeta = self._hooper_zeta(self.Re, self.D_in_pouces)

        # Perte de charge : ΔP = ζ · (ρ·V²/2)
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
            # Mode inverse
            self.Inlet.P = self.delta_P + self.Outlet.P
        else:
            # Mode direct
            if self.Inlet.P is not None:
                self._pp_outlet_value = self.Inlet.P - self.delta_P
                self.Outlet.P = self._pp_outlet_value

        # Logging
        self.df = pd.DataFrame(
            {
                'HooperMethod2K': [
                    self.Timestamp,
                    self.Inlet.fluid,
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

    def _hooper_zeta(self, Re, D_in):
        """
        Formule de Hooper 2K :
        ζ = (K1/Re) + K∞·(1 + 1/D_in)
        """
        if Re <= 0:
            return 0
        # Éviter division par zéro
        term1 = self.K1 / Re if Re > 0 else 0
        term2 = self.K_inf * (1 + 1 / D_in) if D_in > 0 else self.K_inf
        return term1 + term2

    def network_plot_kwargs(self):
        """Arguments pour le tracé de courbe réseau (débit vs perte de charge)."""
        return {
            'model': self,
            'x_label': 'Débit (m³/h)',
            'y_label': 'ΔP (Pa)',
            'title': f'Hooper 2K - K1={self.K1}, K∞={self.K_inf}',
        }

    def Plot(self):
        """Génère un graphique de la perte de charge en fonction du débit."""
        import numpy as np
        import matplotlib.pyplot as plt

        # Plage de débits
        Q_min = 0.1  # m³/h
        Q_max = max(10, self.Inlet.F * 3600 * 2) if self.Inlet.F else 20  # m³/h
        Q_array = np.linspace(Q_min, Q_max, 100)

        delta_P_array = []
        for Q in Q_array:
            # Calcul fictif pour chaque débit
            F = Q / 3600  # Conversion m³/h → kg/s (approximation eau)
            A = (math.pi * self.d_hyd**2) / 4
            V = F / (self.rho * A) if A > 0 else 0
            Re = self._calculate_reynolds(self.rho, V, self.d_hyd, self.eta or 1e-3)
            zeta = self._hooper_zeta(Re, self.D_in_pouces)
            dP = zeta * (0.5 * self.rho * V**2)
            delta_P_array.append(dP)

        fig, ax = plt.subplots()
        ax.plot(Q_array, delta_P_array, 'b-', linewidth=2, label='Hooper 2K')
        ax.scatter([self.Inlet.F * 3600], [self.delta_P], color='red', s=100, zorder=5, label='Point actuel')
        ax.set_xlabel('Débit (m³/h)')
        ax.set_ylabel('ΔP (Pa)')
        ax.set_title(f'Hooper 2K : K1={self.K1}, K∞={self.K_inf}, D_in={self.D_in_pouces}"')
        ax.grid(True)
        ax.legend()
        return fig
