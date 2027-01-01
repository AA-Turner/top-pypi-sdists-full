"""EdgedBend -- coude vif (Modelica PressureLoss.Bend.EdgedBend).

Perte de charge dans un coude a angle vif (sans rayon de courbure).
Correlation d'Idel'chik, *Handbook of Hydraulic Resistance*, 4e ed. revue et
augmentee, Begell House, 2008 :
    ksi_loc = 0.95 * sin(delta/2)^2 + 2.05 * sin(delta/2)^4

⚠️ LES TROIS VALEURS QUE CETTE DOCSTRING ANNONCAIT ETAIENT FAUSSES, et de
deux facons differentes (mesure de la story 80-14) :

    angle   annonce   calcule par la formule   nature de l'erreur
    90 deg    1,1            0,9875            somme des COEFFICIENTS, comme
                                               si sin^2 = sin^4 = 1
    45 deg    0,137          0,1831            premier terme seul (0,1391),
                                               puis arrondi
    30 deg    0,063          0,0728            premier terme seul (0,0636)

Le code, lui, applique bien la formule complete : c'est la docstring qui
mentait, pas le calcul. Valeurs corrigees :

    A 90 deg : ksi = 0,9875
    A 45 deg : ksi = 0,1831
    A 30 deg : ksi = 0,0728

⚠️ DOUBLON ASSUME AVEC Aeraulic/EdgedBend.py (story 80-14, AC7).
Les deux modules implementent LA MEME correlation sur deux socles
differents, avec DEUX CONVENTIONS D'ANGLE INCOMPATIBLES :

    Hydraulic/EdgedBend : `delta`     en RADIANS   (ce module)
    Aeraulic/EdgedBend  : `angle_deg` en DEGRES

    conversion : delta = math.radians(angle_deg)

Passer 90 a `delta` au lieu de `math.pi/2` ne leve AUCUNE erreur : la
correlation reste definie et rend ksi ~ 0,74 au lieu de 1,1, soit -33 %
sans le moindre signal. C'est le mode de defaillance de ce doublon.

La FUSION des deux classes est HORS STORY : elles reposent sur deux socles
(`TwoPortPressureMixin` ici, `SingularLossBase` la-bas) et deux API
publiques. Le doublon est DOCUMENTE des deux cotes, pas absorbe.

VALIDATION -- DEFAUT BASCULE SUR L'OUVRAGE (VB5, 09/12/2026, decision deleguee
de Zoheir : « privilegier les sources les plus fiables et reconnues ») :
Idel'chik 2008, Diagramme 6.7 p. 433 (relu sur l'exemplaire) :
zeta = C1 . A . zeta_loc. ``zeta_model`` :
``'idelchik_6_7'`` (DEFAUT depuis le 09/12/2026) = C1 . A . zeta_loc,
zeta_loc et A interpoles dans les tables imprimees (A = 0,95 + 33,5/delta,
« tentatively », sous 20 deg), C1 = 1 en section circulaire ou carree, table
C1(a0/b0) si ``a0_over_b0`` est renseigne ; ecart au zeta de la table : 0 aux
angles tabules (interpolation lineaire entre eux).
``'historique'`` (ancien defaut, conserve au bit pres) : zeta_loc seul par la
forme 0,95 sin^2 + 2,05 sin^4, sans A : -16,9 % a 90 deg, -46,5 % a 45 deg,
-75,6 % a 20 deg devant l'ouvrage. Fonction commune :
:func:`zeta_coude_vif_idelchik`, aussi utilisee par ``Aeraulic.EdgedBend``.
Tests : test/Hydraulic/test_edged_bend_idelchik_6_7.py.

Convention Python :
    Inlet  -> port amont (I)
    Outlet -> port aval  (O)
    Parametres : d_hyd, delta (rad), K (rugosite, optionnel)
"""

import math
import pandas as pd
from ThermodynamicCycles.FluidPort.FluidPort import FluidPort, ThermoPropsSI
from ThermodynamicCycles.FluidPort.propagation import TwoPortPressureMixin
from ThermodynamicCycles.Hydraulic.HandbookCorrections import handbook_local_multiplier
from ThermodynamicCycles.recalcul import refuser
from ThermodynamicCycles.results_frame import finalize_df, stamp


#: Diagramme 6.7 p. 433 : zeta_loc imprime = f(delta, deg). La formule
#: 0,95 sin^2 + 2,05 sin^4 s'en ecarte sous 60 deg (0,031 pour 0,05 a 20 deg,
#: 0,183 pour 0,17 a 45 deg) : l'option lit la table (VB12, 09/12/2026).
ZLOC_TABLE_6_7 = ((0.0, 0.0), (20.0, 0.05), (30.0, 0.07), (45.0, 0.17), (60.0, 0.37),
                  (75.0, 0.63), (90.0, 0.99), (110.0, 1.56), (130.0, 2.16),
                  (150.0, 2.67), (180.0, 3.00))
#: Diagramme 6.7 p. 433 : A = f(delta, deg) et C1 = f(a0/b0).
A_TABLE_6_7 = ((20.0, 2.50), (30.0, 2.22), (45.0, 1.87), (60.0, 1.50),
               (75.0, 1.28), (90.0, 1.20), (180.0, 1.20))
C1_TABLE_6_7 = ((0.25, 1.10), (0.50, 1.07), (0.75, 1.04), (1.0, 1.00), (1.5, 0.95),
                (2.0, 0.90), (3.0, 0.83), (4.0, 0.78), (5.0, 0.75), (6.0, 0.72),
                (7.0, 0.71), (8.0, 0.70))


def _interp_table(x, pts):
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        if x0 <= x <= x1:
            return y0 + (x - x0) / (x1 - x0) * (y1 - y0)
    raise ValueError("hors de la table : %r" % (x,))


def zeta_loc_coude_vif(delta_deg):
    """zeta_loc = 0,95 sin^2(delta/2) + 2,05 sin^4(delta/2) (Diagr. 6.7)."""
    s = math.sin(math.radians(delta_deg) / 2.0)
    return 0.95 * s ** 2 + 2.05 * s ** 4


def zeta_loc_table_coude_vif(delta_deg):
    """zeta_loc lu dans la table imprimee du Diagramme 6.7 (interpolation
    lineaire, 0 a 180 deg)."""
    d = float(delta_deg)
    if not 0.0 < d <= 180.0:
        raise ValueError("coude vif : angle %r hors de ]0 ; 180] deg." % (delta_deg,))
    return _interp_table(d, ZLOC_TABLE_6_7)


def facteur_A_coude_vif(delta_deg):
    """A du Diagramme 6.7 : table (20 a 180 deg) ; sous 20 deg, formule
    « tentatively » de l'ouvrage A = 0,95 + 33,5/delta."""
    d = float(delta_deg)
    if not 0.0 < d <= 180.0:
        raise ValueError("coude vif : angle %r hors de ]0 ; 180] deg." % (delta_deg,))
    if d < 20.0:
        return 0.95 + 33.5 / d
    return _interp_table(d, A_TABLE_6_7)


def zeta_coude_vif_idelchik(delta_deg, a0_over_b0=None):
    """zeta = C1 . A . zeta_loc (zeta_loc et A lus dans les tables imprimees),
    Idel'chik 2008 Diagr. 6.7 p. 433, parois
    lisses, Re >= 2e5 ; C1 = 1 en section circulaire ou carree
    (``a0_over_b0`` None), sinon table C1 (0,25 a 8, refus hors table)."""
    c1 = 1.0
    if a0_over_b0 is not None:
        c1 = _interp_table(float(a0_over_b0), C1_TABLE_6_7)
    return c1 * facteur_A_coude_vif(delta_deg) * zeta_loc_table_coude_vif(delta_deg)


class Object(TwoPortPressureMixin):
    INTERFACE = {'titre': 'Coude à angle vif', 'entrees': ['Inlet'], 'sorties': ['Outlet'], 'parametres': [{'k': 'd_hyd', 'l': 'Diamètre hydraulique', 'u': 'm', 'defaut': 0.04}, {'k': 'delta', 'l': 'Angle du coude', 'u': 'rad', 'defaut': None}], 'choix': [{'k': 'zeta_model', 'l': 'Corrélation', 'options': ['idelchik_6_7', 'historique'], 'defaut': 'idelchik_6_7'}], 'resultats': [{'k': 'delta_P', 'l': 'Perte de charge', 'u': 'Pa'}, {'k': 'ksi_loc', 'l': 'Coefficient de perte singulière', 'u': ''}, {'k': 'V', 'l': 'Vitesse', 'u': 'm/s'}, {'k': 'Re', 'l': 'Nombre de Reynolds', 'u': ''}]}

    def __init__(self):
        self.Timestamp = None

        self.Inlet = FluidPort()
        self.Outlet = FluidPort()

        # Parametres
        self.d_hyd = 0.04                # m
        self.delta = math.pi / 2         # rad -- angle (defaut 90°)
        self.zeta_model = 'idelchik_6_7'  # defaut (VB5) : C1.A.zeta_loc, Diagr. 6.7 | 'historique' : zeta_loc seul
        self.a0_over_b0 = None           # section rectangulaire : C1 du Diagr. 6.7

        # Sorties
        self.rho = None
        self.eta = None
        self.A = None
        self.V = None
        self.Re = None
        self.ksi_loc = None
        self.ksi_loc_base = None
        self.delta_P = None              # Pa
        self.df = []

        # Ajustements optionnels inspirés du handbook Idelchik.
        self.apply_handbook_corrections = False
        self.handbook_roughness_multiplier = None
        self.handbook_aspect_ratio = None

        # Propagation de pression backend (callback Outlet/Inlet -> recalcul).
        self._wire_pressure_callbacks()

    def calculate(self):
        stamp(self)  # horodatage commun (results_frame)
        if not self.d_hyd > 0:               # VB49
            refuser(self, "EdgedBend : d_hyd = %r m, diametre > 0 attendu" % (self.d_hyd,))
        fluid = self.Inlet.fluid
        P = self._pressure_ref()   # Inlet.P sinon Outlet.P (remontee aval possible)
        h = self.Inlet.h
        m = self.Inlet.F if self.Inlet.F is not None else 0.0

        self.rho = ThermoPropsSI('D', 'P', P, 'H', h, fluid)
        self.eta = ThermoPropsSI('V', 'P', P, 'H', h, fluid)

        self.A = math.pi * self.d_hyd ** 2 / 4
        self.V = m / (self.rho * self.A) if self.A > 0 else 0.0
        self.Re = self.rho * self.V * self.d_hyd / self.eta if self.eta > 0 else 0.0

        # Correlation Idel'cik pour coude vif
        if self.zeta_model == 'historique':
            s = math.sin(self.delta / 2)
            self.ksi_loc_base = 0.95 * s ** 2 + 2.05 * s ** 4
        elif self.zeta_model == 'idelchik_6_7':
            self.ksi_loc_base = zeta_coude_vif_idelchik(math.degrees(self.delta),
                                                        self.a0_over_b0)
        else:
            raise ValueError("zeta_model %r inconnu ('historique' ou 'idelchik_6_7')."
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
            {'EdgedBend': [self.Timestamp, fluid, m, self.d_hyd * 1000,
                           math.degrees(self.delta),
                           self.V, self.Re, self.ksi_loc_base, self.ksi_loc,
                           self.delta_P, self.delta_P / 100]},
            index=['Timestamp', 'fluid', 'F_kgs', 'd_hyd_mm',
                       'delta_deg', 'V_ms', 'Re', 'ksi_loc_base', 'ksi_loc',
                   'dP_Pa', 'dP_mbar'])
        finalize_df(self)  # lignes communes P_in/P_out/F (results_frame)

    def network_plot_kwargs(self):
        dn = int(self.d_hyd * 1000)
        Re = self.Re or 0.0
        regime = "Laminaire" if Re < 2300 else ("Turbulent" if Re > 4000 else "Transitoire")
        info = [
            "DN: %d mm" % dn,
            "Section: %.2f cm²" % ((self.A or 0.0) * 1e4),
            "Vitesse actuelle: %.2f m/s" % (self.V or 0.0),
            "ξ local: %.3f" % (self.ksi_loc or 0.0),
            "Reynolds: %.0f (%s)" % (Re, regime),
        ]
        return dict(
            dp_series=[("delta_P", "Coude vif")],
            set_flow=lambda m, F: setattr(m.Inlet, "F", F),
            get_flow=lambda m: m.Inlet.F,
            area=self.A,
            title="Courbe de réseau - Coude vif DN%d" % dn,
            curve_label="Coude vif DN%d (Re=%.0f)" % (dn, Re),
            info=info, regime=regime,
        )

    def Plot(self):
        """Courbe de réseau (perte de charge vs débit) + point de fonctionnement."""
        from ThermodynamicCycles.Hydraulic.network_plot import plot_pressure_network
        return plot_pressure_network(self, **self.network_plot_kwargs())
