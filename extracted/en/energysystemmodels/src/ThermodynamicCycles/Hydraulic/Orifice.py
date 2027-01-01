"""Orifice -- Singularité d'orifice (mince ou épais).

Modèle de perte de charge pour un orifice fixe dans une paroi.
Deux régimes : orifice mince (L/d < 1) et orifice épais (1 < L/d < 5).

Formule de perte de charge pour orifice mince (Hooper) :
    ζ = (K1/Re) + K∞(1 + 1/D_in)

avec coefficients calibrés pour contractions/expansions brusques.

Pour un orifice épais (L/d > 5), le traiter comme :
    - Contraction brusque θ=180°
    - Tuyau de longueur L et diamètre d
    - Expansion brusque

Références :
- W. Hooper (1988), "Calculate Head Loss Caused by Change in Pipe Size"
  Chemical Engineering, November 7, 1988
- CRANE TP 410 : Flow of Fluids Through Valves, Fittings and Pipe

Convention Python :
    Inlet  -> port amont (diamètre D1)
    Outlet -> port aval  (diamètre d, orifice)
    Paramètres : d (m, diamètre orifice), D1 (m, diamètre amont),
                 L (m, épaisseur paroi), type ('thin', 'thick' ou 'crane')

OPTION orifice_type = 'crane' (08/12/2026) : perte PERMANENTE d'un orifice
mince en plaque, formule de Crane TP-410 (2009), Example 7-12 p. 7-7, étape 7 :
    K = [ sqrt(1 - beta^4 (1 - Cd^2)) / (Cd beta^2) - 1 ]^2
K rapporté à la vitesse DANS LA CONDUITE ; Cd = C sqrt(1 - beta^4), C lu sur
l'abaque A-21 (non tabulé : Cd est donc une DONNÉE, ``self.Cd``, sans
défaut ; absent -> ValueError). ``zeta_total`` reste rapporté à la vitesse
dans l'orifice (zeta = K beta^4) ; ``K_pipe`` publie K.

VALIDATION (test/ThermodynamicCycles/Hydraulic/test_orifice_crane_ex7_12.py, 08/12/2026)
--------------------------------------------------------------------------------------
Crane TP-410 (`crane_tp410`), Example 7-12 p. 7-7, étapes 8 à 10, relues sur
la page : beta 0,70 / Cd 0,6102 -> K 4,34 ; 0,65 / 0,6073 -> 7,14 ;
0,67 / 0,6094 -> 5,84. Mesuré : 4,336 / 7,136 / 5,838 (écart <= 0,05 %).
Scène « Orifice mince (Crane ex. 7-12) » (famille 4).

ORIFICE MINCE ('thin'), DÉFAUT CORRIGÉ LE 23/12/2026 (VB8) : zeta_model =
'idelchik', Idel'chik 2008 (`idelchik`), Diagramme 4.14 p. 259, arête vive
dans un tube droit, l/Dh <= 0,015, Re >= 1e5. Avec f = F0/F1 :
    zeta (vitesse dans l'orifice) = [ (1 - f) + 0,707 (1 - f)^0,5 ]^2
Coquille de l'ouvrage : la formule imprimée porte l'exposant 0,375, qui
s'écarte de la TABLE de la même page de +8 % (f = 0,43) à +74 % (f = 0,95) ;
l'exposant 0,5 retrouve les 35 cellules à 3,3 % près (4,0 % à f = 0,95) et
les trois K de Crane ci-dessus à 2,5 % près (sans Cd à fournir).
L'ancien calcul (zeta_model = 'legacy', 0,5 (1 - beta^2)^2) ne comptait que
la contraction : K = 0,754 pour 5,84 publié à beta = 0,67 (-87 %).
Test : test/Reference/test_vb8_9_10_defauts.py.
"""

import math
import pandas as pd
from ThermodynamicCycles.FluidPort.FluidPort import FluidPort, ThermoPropsSI
from ThermodynamicCycles.FluidPort.propagation import TwoPortPressureMixin
from ThermodynamicCycles.results_frame import finalize_df, stamp


class Object(TwoPortPressureMixin):
    """Singularité d'orifice : contraction + éventuellement tube + expansion."""

    INTERFACE = {'titre': 'Orifice (diaphragme)', 'entrees': ['Inlet'], 'sorties': ['Outlet'], 'parametres': [{'k': 'D1', 'l': 'Diamètre amont', 'u': 'm', 'defaut': 0.05}, {'k': 'd', 'l': "Diamètre de l'orifice", 'u': 'm', 'defaut': 0.025}, {'k': 'L', 'l': 'Épaisseur de paroi', 'u': 'm', 'defaut': 0.002}, {'k': 'Cd', 'l': 'Coefficient de décharge (option crane)', 'u': '', 'defaut': None}], 'choix': [{'k': 'orifice_type', 'l': "Type d'orifice", 'options': ['thin', 'thick', 'crane'], 'defaut': 'thin'}, {'k': 'zeta_model', 'l': "Perte de l'orifice mince", 'options': ['idelchik', 'legacy'], 'defaut': 'idelchik'}], 'resultats': [{'k': 'delta_P', 'l': 'Perte de charge', 'u': 'Pa'}, {'k': 'zeta_total', 'l': 'Coefficient de perte', 'u': ''}, {'k': 'V', 'l': "Vitesse dans l'orifice", 'u': 'm/s'}, {'k': 'Re', 'l': 'Nombre de Reynolds', 'u': ''}]}

    def __init__(self):
        self.Timestamp = None
        self.Inlet = FluidPort()
        self.Outlet = FluidPort()
        self.Outlet.callback = self.on_pressure_change
        self.df = []

        # Paramètres géométriques
        self.D1 = 0.05  # Diamètre amont (m)
        self.d = 0.025  # Diamètre orifice (m)
        self.L = 0.002  # Épaisseur paroi / longueur orifice (m)
        self.orifice_type = 'thin'  # 'thin', 'thick' ou 'crane'
        self.zeta_model = 'idelchik'  # orifice mince : 'idelchik' (Diagr. 4.14) ou 'legacy'
        self.Cd = None  # coefficient de décharge, option 'crane' seulement (abaque A-21 de Crane)

        # Résultats
        self.rho = 998.2  # kg/m³
        self.eta = None  # Viscosité dynamique (Pa·s)
        self.V = None  # Vitesse dans l'orifice (m/s)
        self.Re = None  # Nombre de Reynolds
        self.zeta_total = None  # Coefficient de perte total (-)
        self.delta_P = 0  # Perte de charge (Pa)
        self.m_flow = None  # Débit massique (kg/s)

    def on_pressure_change(self):
        """Callback appelé lors d'un changement de pression."""
        self.calculate()

    def calculate(self):
        """Calcule la perte de charge de l'orifice."""
        if self.orifice_type not in ('thin', 'thick', 'crane'):
            raise ValueError("orifice_type %r inconnu ; attendu 'thin', 'thick' ou 'crane'"
                             % (self.orifice_type,))
        if not 0 < self.d <= self.D1:
            raise ValueError("orifice : 0 < d <= D1 requis, reçu d = %r et D1 = %r m"
                             % (self.d, self.D1))
        stamp(self)  # horodatage commun (results_frame)
        self.m_flow = self.Inlet.F

        # Propriétés du fluide
        self.rho = ThermoPropsSI('D', 'P', self.Inlet.P, 'H', self.Inlet.h, self.Inlet.fluid)
        self.eta = ThermoPropsSI('V', 'P', self.Inlet.P, 'H', self.Inlet.h, self.Inlet.fluid)

        # Géométrie
        A_orifice = (math.pi * self.d**2) / 4
        self.V = self.Inlet.F / (self.rho * A_orifice) if A_orifice > 0 else 0

        # Nombre de Reynolds (basé sur orifice)
        self.Re = self._calculate_reynolds(self.rho, self.V, self.d, self.eta)

        # Coefficient ζ selon le type d'orifice
        if self.orifice_type == 'crane':
            # Orifice mince, perte permanente de Crane (Cd imposé)
            self.zeta_total = self._zeta_crane()
        elif self.orifice_type == 'thick' and self.L > self.d:
            # Orifice épais : contraction + tube + expansion
            self.zeta_total = self._zeta_thick_orifice()
        else:
            # Orifice mince
            if self.orifice_type == 'thick':
                import warnings
                warnings.warn("orifice 'thick' avec L = %g m <= d = %g m : calcule "
                              "comme un orifice mince" % (self.L, self.d))
            self.zeta_total = self._zeta_thin_orifice()

        # Perte de charge : ΔP = ζ · (ρ·V²/2)
        self.delta_P = self.zeta_total * (0.5 * self.rho * self.V**2)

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
                try:
                    self.Outlet.P = self._pp_outlet_value
                except ValueError as erreur:
                    if self.delta_P < self.Inlet.P:
                        raise
                    raise ValueError(
                        "orifice : perte de charge %.4g bar >= pression amont %.4g bar "
                        "(absolue) ; ce debit ne passe pas dans d = %g m"
                        % (self.delta_P / 1e5, self.Inlet.P / 1e5, self.d)) from erreur

        # Logging
        self.df = pd.DataFrame(
            {
                'Orifice': [
                    self.Timestamp,
                    self.Inlet.fluid,
                    round(self.V, 3),
                    round(self.Re, 0),
                    round(self.zeta_total, 4),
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
                'ζ_total (-)',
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

    def _zeta_thin_orifice(self):
        """Perte d'un orifice mince, rapportée à la vitesse dans l'orifice."""
        modele = getattr(self, "zeta_model", "idelchik")
        if modele == "legacy":
            return self._zeta_thin_legacy()
        if modele != "idelchik":
            raise ValueError("zeta_model %r inconnu ; attendu 'idelchik' ou 'legacy'"
                             % (modele,))
        from ThermodynamicCycles.References import cite
        cite("idelchik", chapter="4", page="259")
        f = (self.d / self.D1) ** 2 if self.D1 else 0
        if not 0 < f <= 1:
            raise ValueError("orifice : 0 < d <= D1 requis, reçu d = %r et D1 = %r m"
                             % (self.d, self.D1))
        self.K_pipe = ((1 - f) + 0.707 * math.sqrt(1 - f)) ** 2 / f ** 2
        return self.K_pipe * f ** 2

    def _zeta_thin_legacy(self):
        """
        Ancien calcul (contraction seule), conservé en option.
        Formule Hooper simplifiée pour contraction brusque :
        ζ ≈ 0.5 à 0.6 en régime turbulent
        """
        # Contractions brusques (Crane) : ζ ≈ 0.5 × (1 - (d/D1)²)² en turbulent
        area_ratio = (self.d / self.D1)**2 if self.D1 > 0 else 0
        zeta_contraction = 0.5 * (1 - area_ratio)**2

        # Ajout terme laminaire (pour faible Re)
        if self.Re > 0:
            zeta_laminar = max(0, 0.5 / self.Re)
        else:
            zeta_laminar = 0

        return zeta_contraction + zeta_laminar

    def _zeta_crane(self):
        """Crane TP-410 Ex. 7-12 étape 7 ; rend zeta rapporté à l'orifice."""
        from ThermodynamicCycles.References import cite
        cite("crane_tp410", chapter="7", page="7-7")
        cd = getattr(self, "Cd", None)
        if cd is None or not 0 < cd <= 1:
            raise ValueError("orifice_type 'crane' : Cd (0 < Cd <= 1) doit être "
                             "fourni (abaque A-21 de Crane, non tabulé)")
        beta = self.d / self.D1 if self.D1 else 0
        if not 0 < beta < 1:
            raise ValueError("orifice_type 'crane' : 0 < d/D1 < 1 requis")
        b2 = beta ** 2
        self.K_pipe = (math.sqrt(1 - b2 ** 2 * (1 - cd ** 2)) / (cd * b2) - 1) ** 2
        return self.K_pipe * b2 ** 2

    def _zeta_thick_orifice(self):
        """
        Perte pour orifice épais (1 < L/d < 5).
        Décomposition : contraction + tube + expansion
        """
        # Contraction (0.5 x coefficient)
        area_ratio = (self.d / self.D1)**2 if self.D1 > 0 else 0
        zeta_contr = 0.5 * (1 - area_ratio)**2

        # Tube droit : friction (Colebrook-White, approximé)
        Re = self.Re
        if Re > 2300:
            # Colebrook pour turbulent
            f = self._colebrook_friction(Re, 0.0015 * 1e-3, self.d)
        elif Re > 0:
            # Hagen-Poiseuille pour laminaire
            f = 64 / Re
        else:
            f = 0
        zeta_tube = f * (self.L / self.d)

        # Expansion brusque : ζ = (1 - (d/D1)²)²
        zeta_expan = (1 - area_ratio)**2

        return zeta_contr + zeta_tube + zeta_expan

    @staticmethod
    def _colebrook_friction(Re, K, d_hyd):
        """Approximation de Colebrook-White pour facteur de friction."""
        k_r = K / d_hyd  # Rugosité relative
        # Approximation itérative simple (1 itération)
        f_init = 0.064  # Valeur initiale pour turbulent
        f = 1 / (2 * math.log10(k_r / 3.7 + 5.74 / (Re**0.9)))**2
        return max(f, 0.008)  # Limiter à minimum physique

    def network_plot_kwargs(self):
        """Arguments pour le tracé de courbe réseau."""
        return {
            'model': self,
            'x_label': 'Débit (m³/h)',
            'y_label': 'ΔP (Pa)',
            'title': f'Orifice {self.orifice_type} - d/D1={self.d/self.D1:.3f}',
        }

    def Plot(self):
        """Génère un graphique de la perte de charge en fonction du débit."""
        import numpy as np
        import matplotlib.pyplot as plt

        # Plage de débits
        Q_min = 0.1
        Q_max = max(10, self.Inlet.F * 3600 * 2) if self.Inlet.F else 20
        Q_array = np.linspace(Q_min, Q_max, 100)

        delta_P_array = []
        for Q in Q_array:
            F = Q / 3600
            A_orifice = (math.pi * self.d**2) / 4
            V = F / (self.rho * A_orifice) if A_orifice > 0 else 0
            Re = self._calculate_reynolds(self.rho, V, self.d, self.eta or 1e-3)
            if self.orifice_type == 'crane':
                zeta = self._zeta_crane()
            elif self.orifice_type == 'thick' and self.L > self.d:
                zeta = self._zeta_thick_orifice()
            else:
                zeta = self._zeta_thin_orifice()
            dP = zeta * (0.5 * self.rho * V**2)
            delta_P_array.append(dP)

        fig, ax = plt.subplots()
        ax.plot(Q_array, delta_P_array, 'b-', linewidth=2, label=f'Orifice {self.orifice_type}')
        ax.scatter([self.Inlet.F * 3600], [self.delta_P], color='red', s=100, zorder=5, label='Point actuel')
        ax.set_xlabel('Débit (m³/h)')
        ax.set_ylabel('ΔP (Pa)')
        ax.set_title(f'Orifice : d={self.d*1000:.1f}mm, D1={self.D1*1000:.1f}mm, L={self.L*1000:.2f}mm')
        ax.grid(True)
        ax.legend()
        return fig
