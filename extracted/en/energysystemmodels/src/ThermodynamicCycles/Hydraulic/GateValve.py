"""GateValve -- Vanne d'isolement (gate valve).

Modèle de perte de charge pour vanne d'isolement / vanne papillon.
Deux variantes : passage standard ou passage intégral (full-bore).

Caractéristique : Perte de charge très faible en ouverture maximale.
Bien adaptée pour l'isolement (peu de perte) et le sectionnement.

Formule Hooper 2K :
    ζ = (K1/Re) + K∞(1 + 1/D_in)

Coefficients 'legacy' (défaut, conservé bit à bit -- règle D1) :
- Vanne plate standard ouverte : K1=0.7, K∞=0.35
- Vanne à passage intégral ouverte : K1=0.5, K∞=0.2

⚠️ SOURCE NON RETROUVÉE (constat du 28/09/2026). Ces quatre valeurs étaient
attribuées à « Hooper 1988, CRANE TP410 » sans page ; aucune des deux sources ne
les contient. Crane TP-410 éd. 2009, p. A-28 (vérifiée sur la page rendue)
donne pour une vanne à opercule grande ouverte (β = 1, θ = 0) : K1 = 8 f_T,
soit 0,152 en 2" (f_T = 0,019, p. A-27) -- le 'legacy' standard vaut
0,35 × (1 + 1/2) = 0,525, **3,45 fois plus**. `source='crane'` donne la valeur
publiée. Le basculement du défaut vers 'crane' est un arbitrage humain (règle
D1, verrouillée par test_crane_valve_coefficients), pas une décision de ce
module : l'écart est ÉCRIT, NON CORRIGÉ.

Loi d'ouverture ('legacy' seulement) : K / (ouverture**2.5 + 0.01).
⚠️ SOURCE NON TRACÉE, écrite pour des vannes papillon ; à ouverture 0 elle
donne 100 fois la perte grande ouverte -- la vanne n'est jamais fermée.
Crane ne publie que la vanne grande ouverte : en `source='crane'`, une
ouverture < 1 lève une exception (plus de retombée silencieuse sur la valeur
grande ouverte, corrigé le 28/09/2026).

Références :
- CRANE TP 410 : Flow of Fluids Through Valves, Fittings and Pipe
- Hooper, W.B. (1988)
- ProcessS.free.fr : Coefficients de perte de charge

Convention Python :
    Inlet  -> port amont
    Outlet -> port aval
    Paramètres : d_hyd (m), D_in_pouces (diamètre nominal pouces),
                 bore_type ('standard' ou 'full-bore'), ouverture (0-1)
"""

import math
import pandas as pd
from ThermodynamicCycles.Hydraulic import crane_valves
from ThermodynamicCycles.FluidPort.FluidPort import FluidPort, ThermoPropsSI
from ThermodynamicCycles.FluidPort.propagation import TwoPortPressureMixin
from ThermodynamicCycles.results_frame import finalize_df, stamp


class Object(TwoPortPressureMixin):
    """Vanne d'isolement (gate valve)."""

    INTERFACE = {'titre': 'Robinet-vanne', 'entrees': ['Inlet'], 'sorties': ['Outlet'], 'parametres': [{'k': 'd_hyd', 'l': 'Diamètre hydraulique', 'u': 'm', 'defaut': 0.05}, {'k': 'D_in_pouces', 'l': 'Diamètre nominal', 'u': 'pouces', 'defaut': 2.0}, {'k': 'ouverture', 'l': "Position d'ouverture (0-1)", 'u': '-', 'defaut': 1.0}], 'choix': [{'k': 'bore_type', 'l': 'Type de passage', 'options': ['standard', 'full-bore'], 'defaut': 'standard'}, {'k': 'source', 'l': 'Source des coefficients', 'options': ['legacy', 'crane'], 'defaut': 'legacy'}], 'resultats': [{'k': 'delta_P', 'l': 'Perte de charge', 'u': 'Pa'}, {'k': 'V', 'l': 'Vitesse', 'u': 'm/s'}, {'k': 'Re', 'l': 'Nombre de Reynolds', 'u': '-'}, {'k': 'zeta', 'l': 'Coefficient de perte', 'u': '-'}, {'k': 'm_flow', 'l': 'Débit massique', 'u': 'kg/s'}]}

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
        self.ouverture = 1.0  # Position d'ouverture (0.0-1.0)

        # Coefficients Hooper 2K selon variante
        self.coeff_base = {
            'standard': {'K1': 0.7, 'K_inf': 0.35},
            'full-bore': {'K1': 0.5, 'K_inf': 0.2},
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
        """Définit l'ouverture de la vanne (0-100%)."""
        self.ouverture = max(0.0, min(1.0, opening_percent / 100.0))
        self.calculate()

    def calculate(self):
        """Calcule la perte de charge de la vanne d'isolement."""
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

        # Coefficients avec effet d'ouverture. Un bore_type inconnu leve
        # (il retombait sur 'standard' en silence jusqu'au 28/09/2026).
        base = self._base_coefficients()
        self.K1, self.K_inf = self._apply_opening_factor(base['K1'], base['K_inf'])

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
                'GateValve': [
                    self.Timestamp,
                    self.Inlet.fluid,
                    self.bore_type,
                    round(self.ouverture * 100, 1),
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
                'V (m/s)',
                'Re',
                'ζ (-)',
                'ΔP (Pa)',
                'P_in (Pa)',
                'P_out (Pa)',
            ]
        )
        finalize_df(self)  # lignes communes P_in/P_out/F (results_frame)

    def _base_coefficients(self):
        """Coefficients 2K 'legacy' de la variante ``bore_type``."""
        if self.bore_type not in self.coeff_base:
            raise ValueError(
                "GateValve : bore_type %r inconnu ; attendu l'un de %s"
                % (self.bore_type, sorted(self.coeff_base)))
        return self.coeff_base[self.bore_type]

    @staticmethod
    def _calculate_reynolds(rho, V, d_hyd, eta):
        """Calcule le nombre de Reynolds."""
        if eta > 0:
            return (rho * V * d_hyd) / eta
        return 0

    def _apply_opening_factor(self, K1_base, K_inf_base):
        """
        Applique un facteur d'ouverture quadratique (typique pour vannes papillon).
        Fermeture progressive au-dessous de 50%, puis très non-linéaire.
        """
        if self.ouverture <= 0:
            return 100 * K1_base, 100 * K_inf_base
        elif self.ouverture >= 1.0:
            return K1_base, K_inf_base
        else:
            # Modèle quadratique inverse pour vanne papillon
            # Non-linéarité croissante en fermeture
            factor = self.ouverture**2.5
            return K1_base / (factor + 0.01), K_inf_base / (factor + 0.01)

    def _calculate_zeta(self):
        """Calcule le coefficient ζ selon Hooper 2K."""
        # Story 80-11 : bascule EXPLICITE vers la source primaire.
        if self.source == 'crane':
            families = {'standard': 'gate', 'full-bore': 'gate'}
            if self.bore_type not in families:
                raise ValueError(
                    "variante %r sans equivalent tabule par Crane TP-410 ; "
                    "familles couvertes : %s" % (self.bore_type, sorted(families)))
            if self.ouverture < 1.0:
                raise ValueError(
                    "GateValve source='crane' : Crane TP-410 p. A-28 ne publie K "
                    "que pour la vanne grande ouverte (beta = 1, theta = 0) ; "
                    "ouverture = %g non couverte (la loi d'ouverture 'legacy' "
                    "est sans source)." % (self.ouverture,))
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
            'title': f'Vanne papillon {self.bore_type} - Ouverture={self.ouverture*100:.0f}%',
        }

    def Plot(self):
        """Génère un graphique de la perte de charge en fonction du débit."""
        import numpy as np
        import matplotlib.pyplot as plt

        Q_min = 0.1
        Q_max = max(30, abs(self.Inlet.F) * 3600 * 2) if self.Inlet.F else 40
        Q_array = np.linspace(Q_min, Q_max, 100)

        delta_P_array = []
        for Q in Q_array:
            F = Q / 3600
            A = (math.pi * self.d_hyd**2) / 4
            V = F / (self.rho * A) if A > 0 else 0
            Re = self._calculate_reynolds(self.rho, V, self.d_hyd, self.eta or 1e-3)
            base = self._base_coefficients()
            K1, K_inf = self._apply_opening_factor(base['K1'], base['K_inf'])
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
        ax.set_title(f'Vanne d\'isolement {self.bore_type} : Ouverture={self.ouverture*100:.0f}%')
        ax.grid(True)
        ax.legend()
        return fig
