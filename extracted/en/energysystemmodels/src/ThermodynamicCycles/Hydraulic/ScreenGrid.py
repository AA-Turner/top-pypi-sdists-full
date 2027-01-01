"""ScreenGrid -- grille/ecran/perfore uniforme.

Perte locale d'un element a porosite uniforme sur la section.

    DeltaP = zeta * rho * V^2 / 2

zeta_model : 'idelchik' (defaut depuis le 10/12/2026, VB7) ou 'legacy'
---------------------------------------------------------------------
La correlation de reference est celle d'Idel'chik, *Handbook of Hydraulic
Resistance*, 4e ed. revue et augmentee, Begell House, 2008, DIAGRAMME 8.6,
page imprimee 598 (page 634 du PDF detenu) :

    zeta_wir = k0 * (1 - f) + (1/f - 1)^2     pour Re_fil = w0.d_m/nu >= 1e3

ou `f` est le taux de vide (fraction ouverte), `k0` un coefficient d'ETAT DE
SURFACE du fil, w0 la vitesse dans les mailles et d_m le diametre du fil.

⚠️ LE MODE 'legacy' N'A QUE LE SECOND TERME. Il applique
`shape_factor * ((1-f)/f)^2`, c'est-a-dire le terme quadratique seul. Le
terme `k0.(1-f)` manque, et il DOMINE A HAUTE POROSITE -- exactement le
domaine des grilles reelles. Sous-estimation mesuree contre la forme
complete (k0 = 1,3) :

    f = 0,30 -> -14 %      f = 0,50 -> -39 %
    f = 0,80 -> -81 %      f = 0,90 -> -91 %

`shape_factor` ne peut PAS compenser ce manque : il devrait varier de 1,17 a
11,5 sur cette seule plage. Il n'agit qu'en mode 'legacy' ; different de 1 en
mode 'idelchik', il est ignore AVEC un avertissement.

Le mode 'legacy' reste selectionnable, bit a bit. La bascule du defaut est la
decision du 09/12/2026 (source publiee d'abord).

k0 -- un etat de surface, PAS un facteur d'ajustement
-----------------------------------------------------
Idel'chik, eq. (8.3), page imprimee 577 (page 613 du PDF) :

    k0 = 1,0   grillage NEUF
    k0 = 1,3   fil metallique circulaire de surface courante (d'apres Adamov)
    k0 = 2,1   fil de soie

Le 1,3 du defaut n'est donc pas une constante universelle : c'est une valeur
d'etat de surface parmi trois. S'en servir pour rattraper un ecart de calcul
serait un detournement de la source.

Domaine de Reynolds (fil metallique, Diagramme 8.6 p. 598)
----------------------------------------------------------
    Re_fil >= 1e3        zeta = zeta_wir
    50 <= Re_fil < 1e3   zeta = k'_Re . zeta_wir   (table du graphe b)
    Re_fil < 50          zeta = 22/Re_fil + zeta_wir

Ces formules sont appliquees des que `d_wire` (diametre du fil, m) est donne.
SANS `d_wire`, Re_fil est inconnu : zeta_wir est rendu sans correction, et
`re_regime` / `out_of_domain` ne jugent que le Reynolds de la CONDUITE, plus
grand que celui du fil -- 'turbulent' n'y garantit donc pas Re_fil >= 1e3.
Fil de soie (k0 = 2,1) : la source donne d'autres lois (1,62 zeta_wir, k''_Re,
7/Re), non codees ; `d_wire` y est refuse.

⚠️ Le mode 'legacy' applique en faible Re un renforcement
`1 + 0,2.(1e3/Re - 1)` qui N'A AUCUNE SOURCE identifiee -- ce n'est ni
k'_Re, ni le 22/Re d'Idel'chik. Il est conserve tel quel dans ce mode et
n'est PAS repris par le mode 'idelchik'.

VALIDATION : Idel'chik 2008, Diagramme 8.6 p. 598, table zeta_wir (f = 0,05 a
0,90) a 1,7 % au plus, sauf +2,5 % a f = 0,30 et +4,7 % a f = 0,35, ou la table
imprimee s'ecarte de la formule de la meme page ; table k'_Re exacte. Test : test/Hydraulic/test_screen_grid_idelchik_8_6.py.

Ce composant suit le schema de la librairie Hydraulic:
Object + Inlet/Outlet + calculate() + df.
"""

import math
import warnings

import numpy as np
import pandas as pd

from ThermodynamicCycles.FluidPort.FluidPort import FluidPort, ThermoPropsSI
from ThermodynamicCycles.FluidPort.propagation import TwoPortPressureMixin
from ThermodynamicCycles.Hydraulic.HandbookCorrections import handbook_local_multiplier
from ThermodynamicCycles.results_frame import finalize_df, stamp


#: k'_Re du fil metallique circulaire, Idel'chik 2008, Diagramme 8.6 p. 598
#: (graphe b). Le point Re = 1200 (1,02) est hors de l'emploi : zeta_wir seul
#: des Re = 1e3.
K_RE_WIRE = ((50.0, 1.44), (100.0, 1.24), (150.0, 1.13), (200.0, 1.08),
             (300.0, 1.03), (400.0, 1.01), (500.0, 1.01), (1000.0, 1.00))


def zeta_low_reynolds(zeta_wir, re_wire):
    """zeta d'un grillage metallique selon le Reynolds du FIL (Diagr. 8.6 p. 598).
    k'_Re : interpolation lineaire entre les points de la table."""
    if re_wire <= 0.0 or re_wire >= 1.0e3:
        return zeta_wir
    if re_wire < 50.0:
        return 22.0 / re_wire + zeta_wir
    re, k = zip(*K_RE_WIRE)
    return float(np.interp(re_wire, re, k)) * zeta_wir


class Object(TwoPortPressureMixin):
    INTERFACE = {
        'titre': 'Grille, écran ou tôle perforée',
        'entrees': ['Inlet'], 'sorties': ['Outlet'],
        'parametres': [
            {'k': 'd_hyd', 'l': 'Diamètre de la conduite', 'u': 'm', 'defaut': 0.1},
            {'k': 'porosity', 'l': 'Fraction ouverte', 'u': '-', 'defaut': 0.6},
            {'k': 'shape_factor', 'l': 'Facteur géométrique global', 'u': '-', 'defaut': 1.0},
            {'k': 'd_wire', 'l': 'Diamètre du fil (None = inconnu)', 'u': 'm', 'defaut': None},
            {'k': 'k0', 'l': "Coefficient d'état de surface du fil", 'u': '-', 'defaut': 1.3},
        ],
        'choix': [
            {'k': 'zeta_model', 'l': 'Corrélation du coefficient de perte', 'options': ['idelchik', 'legacy'], 'defaut': 'idelchik'},
        ],
        'resultats': [
            {'k': 'delta_P', 'l': 'Perte de charge', 'u': 'Pa'},
            {'k': 'ksi_loc', 'l': 'Coefficient de perte de charge', 'u': '-'},
            {'k': 'V', 'l': 'Vitesse', 'u': 'm/s'},
            {'k': 'Re', 'l': 'Nombre de Reynolds de la conduite', 'u': '-'},
            {'k': 're_regime', 'l': 'Régime de Reynolds', 'u': '-'},
        ],
    }

    def __init__(self):
        self.Timestamp = None

        self.Inlet = FluidPort()
        self.Outlet = FluidPort()

        # Geometrie de la ligne
        self.d_hyd = 0.10  # m

        # Parametres grille/ecran
        self.porosity = 0.6  # fraction ouverte 0<phi<1
        self.shape_factor = 1.0  # facteur geometrique global

        # 'idelchik' = correlation complete du Diagramme 8.6 p. 598 (defaut
        # depuis VB7) ; 'legacy' = comportement historique BIT A BIT.
        self.zeta_model = 'idelchik'
        # Diametre du fil (m) ; None = inconnu, pas de correction a bas Re.
        self.d_wire = None
        # Coefficient d'ETAT DE SURFACE du fil -- Idel'chik eq. (8.3), p. 577.
        # 1,0 grillage neuf | 1,3 fil metallique courant | 2,1 fil de soie.
        self.k0 = 1.3

        # Sorties
        self.rho = None
        self.eta = None
        self.A = None
        self.V = None
        self.Re = None             # Reynolds de la conduite
        self.Re_wire = None        # Reynolds du fil (si d_wire est donne)
        self.ksi_loc_base = None
        self.ksi_loc = None
        self.delta_P = None
        # Story 80-14 : signalement du domaine de Reynolds (AC4). Renseignes
        # par calculate(), jamais utilises pour borner un resultat.
        self.re_regime = None      # 'turbulent' | 'transition' | 'laminaire'
        self.out_of_domain = False
        self.df = []

        # Ajustements optionnels inspirés du handbook Idelchik.
        self.apply_handbook_corrections = False
        self.handbook_roughness_multiplier = None
        self.handbook_aspect_ratio = None

        self._wire_pressure_callbacks()

    @staticmethod
    def _ensure_bounds(name, value, low, high):
        if value is None or value <= low or value >= high:
            raise ValueError(f"{name} doit etre dans ]{low}, {high}[")

    def calculate(self):
        stamp(self)  # horodatage commun (results_frame)
        fluid = self.Inlet.fluid
        P = self._pressure_ref()
        h = self.Inlet.h
        m = self.Inlet.F if self.Inlet.F is not None else 0.0

        self._ensure_bounds('porosity', self.porosity, 0.0, 1.0)
        if self.d_hyd is None or self.d_hyd <= 0:
            raise ValueError('d_hyd doit etre > 0')

        self.rho = ThermoPropsSI('D', 'P', P, 'H', h, fluid)
        self.eta = ThermoPropsSI('V', 'P', P, 'H', h, fluid)

        self.A = math.pi * self.d_hyd ** 2 / 4.0
        self.V = m / (self.rho * self.A) if self.A > 0 else 0.0
        self.Re = self.rho * abs(self.V) * self.d_hyd / self.eta if self.eta > 0 else 0.0

        phi = float(self.porosity)

        # AC4 : le regime est SIGNALE, jamais applique en silence. Les bornes
        # sont celles d'Idel'chik, Diagramme 8.6, p. 598.
        self.Re_wire = None
        if self.Re <= 0 or self.Re >= 1.0e3:
            self.re_regime = 'turbulent'
            self.out_of_domain = False
        elif self.Re > 50.0:
            self.re_regime = 'transition'
            self.out_of_domain = True
        else:
            self.re_regime = 'laminaire'
            self.out_of_domain = True

        if self.zeta_model == 'legacy':
            self.ksi_loc_base = float(self.shape_factor) * ((1.0 - phi) / phi) ** 2
            # Renforcement simple en faible Re. ⚠️ SOURCE NON TRACEE : ce
            # n'est ni le k'_Re ni le 22/Re d'Idel'chik. Conserve tel quel
            # pour preserver le comportement historique bit a bit.
            if self.Re > 0 and self.Re < 1.0e3:
                self.ksi_loc_base *= 1.0 + 0.2 * (1.0e3 / self.Re - 1.0)
        elif self.zeta_model == 'idelchik':
            # zeta_wir = k0.(1 - f) + (1/f - 1)^2
            # Idel'chik 4e ed. 2008, Diagramme 8.6, p. 598.
            # Le terme d'etat de surface n'est PAS multiplie par shape_factor :
            # les deux termes ont des origines physiques distinctes.
            self.ksi_loc_base = (float(self.k0) * (1.0 - phi)
                                 + (1.0 / phi - 1.0) ** 2)
            if float(self.shape_factor) != 1.0:
                warnings.warn(
                    "ScreenGrid : shape_factor = %g est ignore en mode 'idelchik' "
                    "(il n'agit qu'en mode 'legacy')." % self.shape_factor,
                    UserWarning, stacklevel=2)
            if self.d_wire is not None:
                if self.d_wire <= 0:
                    raise ValueError('d_wire doit etre > 0')
                if self.k0 >= 2.0:
                    raise ValueError(
                        "ScreenGrid : lois a bas Reynolds du fil de soie non codees "
                        "(Idel'chik 2008, Diagr. 8.6 p. 598) ; laisser d_wire a None.")
                # Re = w0.d_m/nu, w0 = V/f : vitesse dans les mailles
                self.Re_wire = (self.rho * abs(self.V) / phi * self.d_wire / self.eta
                                if self.eta > 0 else 0.0)
                self.ksi_loc_base = zeta_low_reynolds(self.ksi_loc_base, self.Re_wire)
                # la correction de la source est appliquee : dans le domaine
                self.out_of_domain = False
                self.re_regime = ('turbulent' if self.Re_wire <= 0 or self.Re_wire >= 1.0e3
                                  else 'transition' if self.Re_wire >= 50.0
                                  else 'laminaire')
        else:
            raise ValueError(
                "zeta_model inconnu : %r (attendu 'legacy' ou 'idelchik')"
                % (self.zeta_model,))

        self.ksi_loc = self.ksi_loc_base * handbook_local_multiplier(
            self.Re,
            apply_corrections=self.apply_handbook_corrections,
            roughness_multiplier=self.handbook_roughness_multiplier,
            aspect_ratio=self.handbook_aspect_ratio,
        )

        self.delta_P = self.ksi_loc * 0.5 * self.rho * self.V ** 2

        self.Outlet.fluid = fluid
        self.Outlet.h = h
        self.Outlet.F = m
        self._propagate_pressure(self.delta_P)

        self.df = pd.DataFrame(
            {'ScreenGrid': [self.Timestamp, fluid, m, self.d_hyd * 1000,
                            self.porosity, self.shape_factor,
                            self.V, self.Re, self.ksi_loc_base, self.ksi_loc,
                            self.delta_P, self.delta_P / 100]},
            index=['Timestamp', 'fluid', 'F_kgs', 'd_hyd_mm',
                   'porosity', 'shape_factor',
                   'V_ms', 'Re', 'ksi_loc_base', 'ksi_loc',
                   'dP_Pa', 'dP_mbar'])
        finalize_df(self)  # lignes communes P_in/P_out/F (results_frame)
