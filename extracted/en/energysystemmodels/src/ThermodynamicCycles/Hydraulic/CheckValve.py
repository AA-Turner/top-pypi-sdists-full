"""CheckValve -- Clapet anti-retour (check valve).

Modèles de pertes de charge pour clapets anti-retour.
Trois types courants :
1. Clapet à disque basculant (Tilting disk) : ζ ≈ 1.0-1.5 à 5°
2. Clapet à battant (Swing check) : ζ ≈ 2.0-2.5 typique
3. Clapet à ressort (Lift check) : ζ ≈ 4.0-6.0 (plus élevé)

Caractéristique :
- Écoulement direct (forward) : perte de charge calculée
- Écoulement inverse (backward) : clapet FERMÉ. Le débit inverse imposé en
  amont est RETENU : ``Outlet.F = 0`` et ``blocked_flow`` (kg/s) publie le débit
  refusé. Convention de pression conservée : P_out = P_in - ΔP_crack.
  (Jusqu'au 28/09/2026, ``Outlet.F = Inlet.F`` : le débit inverse traversait le
  clapet fermé -- défaut relevé par le guide.)

Coefficients
------------
- ``source='crane'`` : K = n · f_T, Crane TP-410 éd. 2009, p. A-28 (vérifiée sur
  la page rendue le 28/09/2026) : battant (swing) 100 f_T, soulèvement (lift)
  600 f_T, disque basculant (tilting) 40/30/20 f_T à α = 5° et 120/90/60 f_T à
  α = 15° selon la plage de diamètre (2-8", 10-14", 16-48"). ``D_in_pouces``
  (diamètre nominal, pouces) choisit f_T (p. A-27) ; il vaut 2,0 par défaut,
  cohérent avec ``d_hyd = 0,05`` -- il n'était pas créé avant le 28/09/2026 et
  la voie 'crane' levait AttributeError.
- ``source='legacy'`` (défaut, bit à bit -- règle D1) : ζ = 1,0 / 2,0 / 4,5.
  ⚠️ SOURCE NON TRACÉE : aucune citation ; écart à Crane en 2" : lift 4,5 contre
  11,4 (×2,53), swing 2,0 contre 1,9. ÉCRIT, NON CORRIGÉ (arbitrage humain).
  Le ζ 'legacy' du disque basculant est donné « à 5° » : un autre ``alpha`` y
  est refusé (il était ignoré en silence).
- ``alpha`` (rad) n'a de sens que pour ``check_type='tilting'``.
- Un ``check_type`` inconnu lève ``ValueError`` (il recevait 2,0 en silence).

Références :
- CRANE TP 410 : Flow of Fluids Through Valves, Fittings and Pipe
- Idel'Cik : Handbook of Hydraulic Resistance

Convention Python :
    Inlet  -> port amont (direction normale, ouverture)
    Outlet -> port aval
    Paramètres : d_hyd (m), check_type ('tilting', 'swing', 'lift'),
                 alpha (rad, angle d'inclinaison pour tilting)
"""

import math
import pandas as pd
from ThermodynamicCycles.Hydraulic import crane_valves
from ThermodynamicCycles.FluidPort.FluidPort import FluidPort, ThermoPropsSI
from ThermodynamicCycles.FluidPort.propagation import TwoPortPressureMixin
from ThermodynamicCycles.results_frame import finalize_df, stamp


class Object(TwoPortPressureMixin):
    """Clapet anti-retour avec perte de charge dépendante du type."""

    INTERFACE = {'titre': 'Clapet anti-retour', 'entrees': ['Inlet'], 'sorties': ['Outlet'], 'parametres': [{'k': 'd_hyd', 'l': 'Diamètre hydraulique', 'u': 'm', 'defaut': 0.05}, {'k': 'dp_crack', 'l': 'Pression d’ouverture', 'u': 'Pa', 'defaut': 500}], 'choix': [{'k': 'check_type', 'l': 'Type de clapet', 'options': ['swing', 'tilting', 'lift'], 'defaut': 'swing'}], 'resultats': [{'k': 'delta_P', 'l': 'Perte de charge', 'u': 'Pa'}, {'k': 'zeta', 'l': 'Coefficient de perte', 'u': ''}, {'k': 'is_open', 'l': 'Clapet ouvert', 'u': ''}, {'k': 'V', 'l': 'Vitesse', 'u': 'm/s'}]}

    def __init__(self):
        self.Timestamp = None
        self.Inlet = FluidPort()
        self.Outlet = FluidPort()
        self.Outlet.callback = self.on_pressure_change
        self.df = []

        # Paramètres
        self.d_hyd = 0.05  # Diamètre hydraulique (m)
        self.check_type = 'swing'  # 'tilting', 'swing', ou 'lift'
        # Story 80-11 : 'legacy' = comportement inchange bit-a-bit ;
        # 'crane' = K = n * f_T (Crane TP-410 ed.2009, pp. A-28/A-29).
        self.source = 'legacy'
        self.alpha = math.radians(5)  # Angle d'inclinaison pour tilting (rad)
        # Diametre nominal (pouces) : indexe f_T de Crane p. A-27 (source='crane').
        # 2.0 = coherent avec d_hyd = 0.05, meme defaut que GateValve.
        self.D_in_pouces = 2.0
        self.dp_crack = 500  # Différence pression d'ouverture (Pa)

        # Coefficients ζ typiques selon type
        self.zeta_coeff = {
            'tilting': 1.0,  # À 5° d'inclinaison
            'swing': 2.0,
            'lift': 4.5,
        }

        # Résultats
        self.rho = 998.2  # kg/m³
        self.eta = None  # Viscosité dynamique (Pa·s)
        self.V = None  # Vitesse (m/s)
        self.Re = None  # Nombre de Reynolds
        self.zeta = None  # Coefficient de perte (-)
        self.delta_P = 0  # Perte de charge (Pa)
        self.m_flow = None  # Débit massique (kg/s)
        self.is_open = True  # État du clapet
        self.flow_direction = 'forward'  # 'forward' ou 'backward'
        self.blocked_flow = 0.0  # Debit inverse retenu par le clapet ferme (kg/s)

    def on_pressure_change(self):
        """Callback appelé lors d'un changement de pression."""
        self.calculate()

    def calculate(self):
        """Calcule la perte de charge du clapet anti-retour."""
        stamp(self)  # horodatage commun (results_frame)
        self.m_flow = self.Inlet.F

        # Déterminer direction du flux
        if self.Inlet.F >= 0:
            self.flow_direction = 'forward'
        else:
            self.flow_direction = 'backward'

        # Propriétés du fluide
        self.rho = ThermoPropsSI('D', 'P', self.Inlet.P, 'H', self.Inlet.h, self.Inlet.fluid)
        self.eta = ThermoPropsSI('V', 'P', self.Inlet.P, 'H', self.Inlet.h, self.Inlet.fluid)

        # Géométrie
        A = (math.pi * self.d_hyd**2) / 4
        self.V = abs(self.Inlet.F) / (self.rho * A) if A > 0 else 0

        # Nombre de Reynolds
        self.Re = self._calculate_reynolds(self.rho, self.V, self.d_hyd, self.eta)

        # Coefficient et perte de charge selon direction
        if self.flow_direction == 'forward':
            # Écoulement normal : clapet ouvert
            self.is_open = True
            self.blocked_flow = 0.0
            self.zeta = self._zeta_forward()
            self.delta_P = self.zeta * (0.5 * self.rho * self.V**2)
        else:
            # Écoulement inverse : clapet fermé, le débit est RETENU.
            self.is_open = False
            self.blocked_flow = abs(self.Inlet.F)
            self.zeta = float('inf')  # Blocage théorique
            self.delta_P = self.dp_crack  # Perte due à la fermeture du clapet

        # Propagation de pression
        self.Outlet.h = self.Inlet.h
        # Clapet fermé : aucun débit ne passe (corrigé le 28/09/2026).
        self.Outlet.F = self.Inlet.F if self.is_open else 0.0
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
                'CheckValve': [
                    self.Timestamp,
                    self.Inlet.fluid,
                    self.check_type,
                    self.flow_direction,
                    'Ouvert' if self.is_open else 'Fermé',
                    round(self.V, 3),
                    round(self.Re, 0),
                    round(self.zeta if self.zeta != float('inf') else -1, 4),
                    round(self.delta_P, 1),
                    round(self.Inlet.P, 0),
                    round(self.Outlet.P, 0),
                ]
            },
            index=[
                'Timestamp',
                'fluid',
                'Type',
                'Direction',
                'État',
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

    def _zeta_forward(self):
        """
        Calcule le coefficient ζ en écoulement normal (direct).
        Ajuste selon le type de clapet et le nombre de Reynolds (pour laminaire).
        """
        # Story 80-11 : bascule EXPLICITE vers la source primaire.
        if self.source == 'crane':
            if self.check_type == 'tilting':
                return crane_valves.tilting_check_zeta(math.degrees(self.alpha),
                                                       self.D_in_pouces)
            families = {'swing': 'swing_check', 'lift': 'lift_check'}
            if self.check_type not in families:
                raise ValueError(
                    "type de clapet %r sans equivalent tabule par Crane TP-410 p.A-28 ; "
                    "familles couvertes : %s" % (self.check_type, sorted(families) + ['tilting']))
            return crane_valves.zeta(families[self.check_type], self.D_in_pouces)
        if self.source != 'legacy':
            raise ValueError(
                "source %r inconnue ; attendu 'legacy' ou 'crane'" % (self.source,))

        base_zeta = self._legacy_base_zeta()

        # Correction laminaire : augmenter ζ pour faible Re
        if self.Re > 0 and self.Re < 2300:
            # Facteur d'amplification pour laminaire
            laminar_factor = max(1.0, 2300 / self.Re)
            return base_zeta * laminar_factor
        else:
            return base_zeta

    def _legacy_base_zeta(self):
        """ζ 'legacy' du type de clapet (sans source tracée, voir en-tête)."""
        if self.check_type not in self.zeta_coeff:
            raise ValueError(
                "CheckValve : check_type %r inconnu ; attendu l'un de %s"
                % (self.check_type, sorted(self.zeta_coeff)))
        if (self.check_type == 'tilting'
                and abs(math.degrees(self.alpha) - 5.0) > 1e-6):
            raise ValueError(
                "CheckValve legacy : le zeta du disque basculant n'est donne "
                "qu'a alpha = 5 deg (alpha = %g deg demande) ; utiliser "
                "source='crane' (Crane TP-410 p. A-28 : 5 et 15 deg)."
                % math.degrees(self.alpha))
        return self.zeta_coeff[self.check_type]

    def _zeta_backward(self):
        """
        Coefficient en flux inverse : pratiquement fermé.
        Utilise dp_crack pour la fermeture effective.
        """
        # Perte de charge très élevée (clapet fermé)
        return 100.0  # Coefficient très élevé pour blocage

    def network_plot_kwargs(self):
        """Arguments pour le tracé de courbe réseau."""
        return {
            'model': self,
            'x_label': 'Débit (m³/h)',
            'y_label': 'ΔP (Pa)',
            'title': f'Clapet anti-retour {self.check_type}',
        }

    def Plot(self):
        """Génère un graphique de la perte de charge en fonction du débit."""
        import numpy as np
        import matplotlib.pyplot as plt

        # Plage de débits (positifs seulement pour affichage normal)
        Q_min = 0.1
        Q_max = max(10, abs(self.Inlet.F) * 3600 * 2) if self.Inlet.F else 20
        Q_array = np.linspace(Q_min, Q_max, 100)

        delta_P_array = []
        for Q in Q_array:
            F = Q / 3600  # m³/h → kg/s (approximation eau)
            A = (math.pi * self.d_hyd**2) / 4
            V = F / (self.rho * A) if A > 0 else 0
            Re = self._calculate_reynolds(self.rho, V, self.d_hyd, self.eta or 1e-3)

            # Calcul ζ pour ce débit
            if Re > 0 and Re < 2300:
                laminar_factor = max(1.0, 2300 / Re)
                zeta = self._legacy_base_zeta() * laminar_factor
            else:
                zeta = self._legacy_base_zeta()

            dP = zeta * (0.5 * self.rho * V**2)
            delta_P_array.append(dP)

        fig, ax = plt.subplots()
        ax.plot(Q_array, delta_P_array, 'b-', linewidth=2, label=f'{self.check_type} (direct)')
        ax.scatter([abs(self.Inlet.F) * 3600], [self.delta_P], color='red', s=100, zorder=5, label='Point actuel')
        ax.set_xlabel('Débit (m³/h)')
        ax.set_ylabel('ΔP (Pa)')
        ax.set_title(f'Clapet anti-retour : Type {self.check_type}, d_hyd={self.d_hyd*1000:.1f}mm')
        ax.grid(True)
        ax.legend()
        return fig
