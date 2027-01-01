"""AmmoniaWater -- proprietes thermodynamiques du melange ammoniac-eau (NH3-H2O).

Le couple NH3-H2O est un melange ZEOTROPE : a pression donnee, l'ebullition et la
condensation se font avec un GLISSEMENT de temperature (la composition du liquide
et de la vapeur different). C'est cette propriete qui fait fonctionner les cycles
a absorption NH3-H2O, le cycle de Kalina et les cycles binaires eau/ammoniac.
CoolProp (pseudo-pur) ne traite pas correctement ce melange -> module dedie.

Correlations de Pátek & Klomfar (1995), "Simple functions for fast calculations of
selected thermodynamic properties of the ammonia-water system", Int. J. Refrig.
18(4):228-234. Reference utilisee par R. Gicquel, "Energy Systems", chap. 13/14
(melanges a glissement) pour l'absorption NH3-H2O, Kalina et le cycle binaire.

Les 4 fonctions (composition en FRACTION MOLAIRE d'ammoniac) :
    T_bubble(p, x)  : temperature de bulle (liquide sature)   [Eq. bubble]
    T_dew(p, y)     : temperature de rosee (vapeur saturee)   [Eq. dew]
    h_liquid(T, x)  : enthalpie du liquide sature             [Eq. h_liq]
    h_vapor(T, y)   : enthalpie de la vapeur saturee          [Eq. h_vap]

Reference d'enthalpie de Pátek-Klomfar : h = 0 pour l'eau liquide saturee a
273.16 K (coherent avec les tables vapeur ; l'eau liquide a 100 C donne ~419 kJ/kg).

Conventions : p en Pa (converti en MPa en interne), T en K, x/y = fraction molaire
d'ammoniac (0 = eau pure, 1 = ammoniac pur), enthalpies en J/kg.

Option : y_equilibrium_PK95(p, x) = eq. (8) de l'article (Table 3), forme EXPLICITE
de la vapeur en equilibre ; equilibrium_vapor_mole_fraction (bissection sur les
eq. 6 et 7) reste le calcul par defaut de Object.

VALIDATION (07/12/2026, PDF lus ; test :
test/ThermodynamicCycles/AmmoniaWater/test_ammoniawater_patek_klomfar_1995.py)
    * Patek & Klomfar 1995 (`patek_klomfar_1995`), Tables 1-5 p. 230-231 relues sur
      l'image des pages : coefficients identiques au chiffre pres. ERREUR CORRIGEE :
      Table 5, i = 9 vaut -0.670515e1 (le module avait -0.670155e1, chiffres
      permutes) ; effet <= 3,6 kJ/kg x (1 - y)^0,75 sur h_vapor.
    * Coherence des eq. (6)-(8), p. 232 (1 permille en y pour x > 0,2, 5 % en
      dessous) : tenue sur 13 des 17 points ci-dessous dans le domaine de l'eq. (8)
      (p > 0,05 MPa) ; ECART DECLARE a x = 0,21 de 110 a 130 C (6,4 ; 1,5 ; 1,4
      permille) et a 130 C / 1,85 MPa / x = 0,31 (5,5 permille).
    * Tillner-Roth & Friend 1998 (`tillner_roth_friend_1998`), Table 4 p. 79 et 82,
      18 points de bulle de 10 a 130 C, 47 kPa a 1,94 MPa, xi 0,1 a 0,6 :
      T de bulle a 1,9 K (Patek & Klomfar Fig. 4 : 1,5 K contre Ziegler-Trepp) ;
      vapeur a 1,1 % ; h liquide a 7,4 kJ/kg (precision annoncee p. 234 : 4 kJ/kg
      contre Zinner, ECART DECLARE) ; h vapeur a 0,96 % de hg - hl (1 % annonce
      p. 234). Enthalpies comparees apres decalage de reference de l'ammoniac :
      w x (343,19 + 0,59) kJ/kg (NH3 liquide a 0,01 C : 343,19 chez Tillner-Roth,
      -0,59 par l'eq. 9).
"""

from math import exp, log
import pandas as pd
from ThermodynamicCycles.recalcul import oublier, publier

# --- Masses molaires (kg/mol) ---
M_NH3 = 17.0305e-3
M_H2O = 18.0153e-3

# ============================================================================
# Coefficients Pátek-Klomfar 1995 (m_i, n_i, a_i)
# ============================================================================

# Temperature de bulle : T = 100 * sum a_i (1-x)^m_i [ln(2/p_MPa)]^n_i
_BUBBLE = [
    (0, 0, +0.322302e1), (0, 1, -0.384206e0), (0, 2, +0.460965e-1),
    (0, 3, -0.378945e-2), (0, 4, +0.135610e-3), (1, 0, +0.487755e0),
    (1, 1, -0.120108e0), (1, 2, +0.106154e-1), (2, 3, -0.533589e-3),
    (4, 0, +0.785041e1), (5, 0, -0.115941e2), (5, 1, -0.523150e-1),
    (6, 0, +0.489596e1), (13, 1, +0.421059e-1),
]

# Temperature de rosee : T = 100 * sum a_i (1-y)^(m_i/4) [ln(2/p_MPa)]^n_i
_DEW = [
    (0, 0, +0.324004e1), (0, 1, -0.395920e0), (0, 2, +0.435624e-1),
    (0, 3, -0.218943e-2), (1, 0, -0.143526e1), (1, 1, +0.105256e1),
    (1, 2, -0.719281e-1), (2, 0, +0.122362e2), (2, 1, -0.224368e1),
    (3, 0, -0.201780e2), (3, 1, +0.110834e1), (4, 0, +0.145399e2),
    (4, 2, +0.644312e0), (5, 0, -0.221246e1), (5, 2, -0.756266e0),
    (6, 0, -0.135529e1), (7, 2, +0.183541e0),
]

# Enthalpie liquide : h = 100 * sum a_i (T/273.16 - 1)^m_i x^n_i   [kJ/kg]
_HLIQ = [
    (0, 1, -0.761080e1), (0, 4, +0.256905e2), (0, 8, -0.247092e3),
    (0, 9, +0.325952e3), (0, 12, -0.158854e3), (0, 14, +0.619084e2),
    (1, 0, +0.114314e2), (1, 1, +0.118157e1), (2, 1, +0.284179e1),
    (3, 3, +0.741609e1), (5, 3, +0.891844e3), (5, 4, -0.161309e4),
    (5, 5, +0.622106e3), (6, 2, -0.207588e3), (6, 4, -0.687393e1),
    (8, 0, +0.350716e1),
]

# Enthalpie vapeur : h = 1000 * sum a_i (1 - T/324)^m_i (1-y)^(n_i/4)  [kJ/kg]
_HVAP = [
    (0, 0, +0.128827e1), (1, 0, +0.125247e0), (2, 0, -0.208748e1),
    (3, 0, +0.217696e1), (0, 2, +0.235687e1), (1, 2, -0.886987e1),
    (2, 2, +0.102635e2), (3, 2, -0.237440e1), (0, 3, -0.670515e1),  # Table 5 i = 9 corrige le 07/12/2026
    (1, 3, +0.164508e2), (2, 3, -0.936849e1), (0, 4, +0.842254e1),
    (1, 4, -0.858807e1), (0, 5, -0.277049e1), (4, 6, -0.961248e0),
    (2, 7, +0.988009e0), (1, 10, +0.308482e0),
]


# Vapeur en equilibre : y = 1 - exp[ln(1-x) sum a_i (p/p0)^m_i x^(n_i/3)], p0 = 2 MPa
_YEQ = [
    (0, 0, +1.98022017e1), (0, 1, -1.18092669e1), (0, 6, +2.77479980e1),
    (0, 7, -2.88634277e1), (1, 0, -5.91616608e1), (2, 1, +5.78091305e2),
    (2, 2, -6.21736743e0), (3, 2, -3.42198402e3), (4, 3, +1.19403127e4),
    (5, 4, -2.45413777e4), (6, 5, +2.91591865e4), (7, 6, -1.84782290e4),
    (7, 7, +2.34819434e1), (8, 7, +4.80310617e3),
]


def _p_MPa(p_Pa):
    return p_Pa / 1e6


def T_bubble(p_Pa, x):
    """Temperature de bulle (K) du liquide, x = fraction molaire d'ammoniac."""
    L = log(2.0 / _p_MPa(p_Pa))
    return 100.0 * sum(a * (1.0 - x) ** m * L ** n for m, n, a in _BUBBLE)


def T_dew(p_Pa, y):
    """Temperature de rosee (K) de la vapeur, y = fraction molaire d'ammoniac."""
    L = log(2.0 / _p_MPa(p_Pa))
    return 100.0 * sum(a * (1.0 - y) ** (m / 4.0) * L ** n for m, n, a in _DEW)


def h_liquid(T_K, x):
    """Enthalpie du liquide sature (J/kg), x = fraction molaire d'ammoniac."""
    t = T_K / 273.16 - 1.0
    h_kJ = 100.0 * sum(a * t ** m * x ** n for m, n, a in _HLIQ)
    return h_kJ * 1000.0


def h_vapor(T_K, y):
    """Enthalpie de la vapeur saturee (J/kg), y = fraction molaire d'ammoniac."""
    t = 1.0 - T_K / 324.0
    h_kJ = 1000.0 * sum(a * t ** m * (1.0 - y) ** (n / 4.0) for m, n, a in _HVAP)
    return h_kJ * 1000.0


def y_equilibrium_PK95(p_Pa, x):
    """Fraction molaire d'ammoniac de la vapeur en equilibre, eq. (8) EXPLICITE de
    Patek & Klomfar 1995 (Table 3). Domaine de l'article : x > 0,05, p > 0,05 MPa."""
    if not 0.05 <= x < 1.0 or p_Pa < 0.05e6:
        raise ValueError("y_equilibrium_PK95 : hors domaine de l'eq. (8) "
                         "(x >= 0,05 et p >= 0,05 MPa ; x=%r, p=%r Pa)" % (x, p_Pa))
    pr = _p_MPa(p_Pa) / 2.0
    s = sum(a * pr ** m * x ** (n / 3.0) for m, n, a in _YEQ)
    return 1.0 - exp(log(1.0 - x) * s)


def mass_to_mole(w_NH3):
    """Fraction massique d'ammoniac -> fraction molaire."""
    n_nh3 = w_NH3 / M_NH3
    n_h2o = (1.0 - w_NH3) / M_H2O
    return n_nh3 / (n_nh3 + n_h2o)


def mole_to_mass(x_NH3):
    """Fraction molaire d'ammoniac -> fraction massique."""
    m_nh3 = x_NH3 * M_NH3
    m_h2o = (1.0 - x_NH3) * M_H2O
    return m_nh3 / (m_nh3 + m_h2o)


def equilibrium_vapor_mole_fraction(p_Pa, x):
    """Fraction molaire d'ammoniac dans la vapeur en equilibre avec un liquide x.

    A l'equilibre L-V, la temperature de bulle du liquide (p, x) egale la
    temperature de rosee de la vapeur (p, y). On resout y par bissection.
    """
    Tb = T_bubble(p_Pa, x)
    lo, hi = x, 1.0    # la vapeur est toujours plus riche en ammoniac (plus volatil)
    for _ in range(80):
        mid = 0.5 * (lo + hi)
        if T_dew(p_Pa, mid) > Tb:
            lo = mid
        else:
            hi = mid
    return 0.5 * (lo + hi)


class Object:
    """Point d'etat d'un melange NH3-H2O sature (liquide et/ou vapeur a p, x)."""

    INTERFACE = {
        'titre': 'Équilibre liquide-vapeur ammoniac-eau',
        'entrees': [], 'sorties': [],
        'parametres': [
            {'k': 'P_bar', 'l': 'Pression', 'u': 'bar', 'defaut': 10.0},
            {'k': 'x_NH3_mole', 'l': "Fraction molaire d'ammoniac du liquide", 'u': '-', 'defaut': 0.5},
            {'k': 'w_NH3_mass', 'l': "Fraction massique d'ammoniac (alternative)", 'u': '-', 'defaut': None},
        ],
        'choix': [],
        'resultats': [
            {'k': 'T_bubble_degC', 'l': 'Température de bulle', 'u': '°C'},
            {'k': 'T_dew_degC', 'l': 'Température de rosée', 'u': '°C'},
            {'k': 'y_NH3_mole', 'l': "Fraction molaire d'ammoniac de la vapeur", 'u': '-'},
            {'k': 'h_liquid_kJ_kg', 'l': 'Enthalpie du liquide', 'u': 'kJ/kg'},
            {'k': 'h_vapor_kJ_kg', 'l': 'Enthalpie de la vapeur', 'u': 'kJ/kg'},
            {'k': 'glide_K', 'l': 'Glissement de température', 'u': 'K'},
        ],
    }

    def __init__(self):
        self.Timestamp = None
        self.P_bar = None
        self.x_NH3_mole = None       # fraction molaire d'ammoniac dans le liquide
        self.w_NH3_mass = None       # fraction massique (alternative)
        # sorties
        self.T_bubble_degC = None
        self.T_dew_degC = None
        self.y_NH3_mole = None       # vapeur en equilibre
        self.h_liquid_kJ_kg = None
        self.h_vapor_kJ_kg = None
        self.glide_K = None          # glissement de temperature bulle->rosee
        self.df = []
        from ThermodynamicCycles.References import cite
        self.citations = [cite('patek_klomfar_1995', page='230-231',
                               note='eq. (6), (7), (9), (10), Tables 1, 2, 4, 5')]

    def calculate(self):
        oublier(self)           # fraction convertie au tour precedent (VB61)
        if self.P_bar is None:
            raise ValueError("AmmoniaWater: definir P_bar")
        if self.x_NH3_mole is None:
            if self.w_NH3_mass is None:
                raise ValueError("AmmoniaWater: definir x_NH3_mole ou w_NH3_mass")
            publier(self, 'x_NH3_mole', mass_to_mole(self.w_NH3_mass))
        if self.w_NH3_mass is None:
            publier(self, 'w_NH3_mass', mole_to_mass(self.x_NH3_mole))

        p = self.P_bar * 1e5
        x = self.x_NH3_mole
        Tb = T_bubble(p, x)
        self.y_NH3_mole = equilibrium_vapor_mole_fraction(p, x)
        Td = T_dew(p, self.y_NH3_mole)

        self.T_bubble_degC = Tb - 273.15
        self.T_dew_degC = Td - 273.15
        self.glide_K = Td - Tb
        self.h_liquid_kJ_kg = h_liquid(Tb, x) / 1000.0
        self.h_vapor_kJ_kg = h_vapor(Td, self.y_NH3_mole) / 1000.0

        self.df = pd.DataFrame(
            {'AmmoniaWater': [
                self.Timestamp,
                round(self.P_bar, 4),
                round(self.x_NH3_mole, 4),
                round(self.w_NH3_mass, 4),
                round(self.y_NH3_mole, 4),
                round(self.T_bubble_degC, 2),
                round(self.T_dew_degC, 2),
                round(self.glide_K, 2),
                round(self.h_liquid_kJ_kg, 1),
                round(self.h_vapor_kJ_kg, 1),
            ]},
            index=['Timestamp', 'P_bar', 'x_NH3_mole', 'w_NH3_mass', 'y_NH3_mole',
                   'T_bubble_C', 'T_dew_C', 'glide_K', 'h_liquid_kJ_kg', 'h_vapor_kJ_kg'])
