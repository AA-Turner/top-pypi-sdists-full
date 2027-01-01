"""Huiles minerales de graissage et de regulation (ISO VG) -- fournisseur de
proprietes au format ``PropsSI``.

POURQUOI CE MODULE
------------------
Les circuits d'huile d'une usine (graissage des paliers de turbines et de
compresseurs, huile de regulation, reservoirs, pompes, refrigerants eau/huile)
se calculent avec les classes existantes (``Pump``, ``Hydraulic.StraightPipe``,
``HydraulicNetwork``, ``HEX.TwoStreamSteadyHEX``...), qui lisent toutes leurs
proprietes par ``FluidPort.ThermoPropsSI``. Il leur manquait le FLUIDE :

* les huiles THERMIQUES sont deja dans CoolProp (backend ``INCOMP`` :
  ``INCOMP::T66`` Therminol 66, ``INCOMP::TX22`` Texatherm 22,
  ``INCOMP::DowQ``, ``INCOMP::DowJ``, ``INCOMP::TVP1``, ``INCOMP::XLT``...) et
  passent telles quelles dans Pump / StraightPipe / HEX (mesure du 22/12/2026,
  test_huile_minerale.py) : rien n'est ajoute pour elles ;
* les huiles minerales de GRAISSAGE (ISO VG 32, 46, 68...) n'y sont pas. Ce
  module les ajoute, ACTIVE UNIQUEMENT par un nom de fluide commencant par
  ``'Oil_'`` (``'Oil_ISO_VG46'``...). Aucun fluide CoolProp ne porte ce
  prefixe : tout fluide existant garde exactement son calcul.

MODELE (une huile = nu40, nu100, masse volumique de reference)
--------------------------------------------------------------
Toutes les correlations viennent de Khonsari & Booser, *Applied Tribology*,
2e ed., Wiley 2008, ch.2 (registre ``khonsari_booser_2008``) :

* viscosite cinematique (cSt), equation de Walther = ASTM D341, eq. 2.3 p.31 :
  ``log10 log10(nu + 0,7) = A - B log10(T)``, T en K, A et B tires de nu40 et
  nu100 (les deux points des fiches techniques) ;
* masse volumique, eq. 2.16 p.43 : ``rho = rho_ref [1 - 0,00063 (t - t_ref)]`` ;
* chaleur massique, eq. 2.21 p.44 : ``cp = 1800 (1 + 0,002 t)`` J/(kg.K) ;
* conductivite, eq. 2.22 p.44 : ``k = 0,1312 (1 - 6,3e-4 t)`` W/(m.K)
  (t en degC) ;
* viscosite dynamique ``mu = nu . rho`` (Table 2.5 p.30).

Etat thermodynamique d'un liquide INCOMPRESSIBLE (choix declare) :
``h = integrale de cp de 0 degC a t + (P - P0)/rho(t)``, ``s = integrale de
cp/T`` (independante de P), P0 = 101 325 Pa. Une compression isentropique
garde donc T et donne ``dh = dP/rho`` : la puissance hydraulique Q.dP de la
pompe (Khonsari eq. 2.32 p.58). L'effet de la pression sur rho (eq. 2.17,
significatif au GPa) est NEGLIGE : 0,06 % a 10 bar.

Huiles fournies (``OILS``)
~~~~~~~~~~~~~~~~~~~~~~~~~~
* ``Oil_ISO_VG32`` / ``Oil_ISO_VG46`` / ``Oil_ISO_VG68`` : huiles hydrauliques
  minerales HM, fiches Shell Tellus S2 M (registre ``shell_tellus_s2m``,
  p.2) : 32/5,4 cSt 875 kg/m3 ; 46/6,7 cSt 879 kg/m3 ; 68/8,6 cSt 886 kg/m3
  (masse volumique a 15 degC) ;
* ``Oil_turbine_light`` / ``_medium`` / ``_heavy`` : huiles de turbine de la
  Table 2.3 p.26 de Khonsari & Booser (31/5,4 ; 64/8,7 ; 79/9,9 cSt ;
  densites 0,863 / 0,876 / 0,879 a 15,6 degC).

Toute autre huile (fiche du fournisseur de l'usine) : ``register_oil('Oil_xxx',
nu40, nu100, rho, T_rho_C)``. Un nom ``'Oil_...'`` inconnu LEVE (invariant 2),
il ne retombe jamais sur une huile voisine.

Domaine : -10 a 150 degC (les fiches mesurent 0, 40 et 100 degC ; au-dela,
extrapolation declaree). Hors domaine : ``ValueError``. Pas de pression de
vapeur ni de point critique (``'Q'``, ``'Pcrit'`` levent, comme pour les
fluides ``INCOMP::`` de CoolProp).

VALIDATION (test/Hydraulic/test_huile_minerale.py, 22/12/2026)
---------------------------------------------------------------
* Khonsari & Booser 2008, Exemple 2.2 p.37-38 (huile turbine legere 31/5,4
  cSt) : nu(65 degC) = 12,7934 cSt pour 12,794 publie (-5e-5) ; rho(65) =
  836,14 kg/m3 pour 0,836 g/cm3 ; mu(65) = 10,697 mPa.s pour 10,7.
* Shell Tellus S2 M, viscosite mesuree a 0 degC (hors des deux points de
  calage, ASTM D445) : VG32 336,0 cSt pour 338 (-0,6 %) ; VG46 596,8 pour 580
  (+2,9 %) ; VG68 1060,4 pour 1040 (+2,0 %).
* Bergman et al., *Fundamentals of Heat and Mass Transfer*, 7e ed. 2011,
  Table A.5 p.1000, huile moteur neuve (source independante, autre huile) :
  calee sur ses nu40/nu100 et rho(15,6 degC), de 290 a 400 K : rho a 0,4 %,
  cp a 3,5 %, nu a 3 % (+7,8 % a 290 K, +39 % a 273 K : sous 300 K l'huile
  moteur s'ecarte de Walther, extrapolation hors des points de calage) ;
  k de Khonsari eq. 2.22 = -9 a -12 % sous le k de Bergman -- ECART DOCUMENTE,
  NON CORRIGE (eq. 2.22 vise les huiles de petrole de graissage, Khonsari est
  la source primaire de ce module).
* Khonsari & Booser, Exemple 2.3 p.55-58 : nu(115 degF) de l'huile VG-32 =
  24,28 cSt par Walther pour 26 cSt lus par l'ouvrage sur la Fig. 2.3
  (-6,6 %) ; puissance de la pompe 10,4 hp retrouvee ; perte de charge de la
  conduite : voir le test.
* Bergman et al. 2011, Exemple 11.1 p.716-717 (refrigerant d'huile de turbine
  a gaz, contre-courant, UA = q/DTLM publies) : voir le test.
"""

import math
from dataclasses import dataclass, field

from ThermodynamicCycles.References import cite


#: Prefixe qui active ce fournisseur (aucun fluide CoolProp ne le porte).
OIL_PREFIX = 'Oil_'
#: Pression de reference de l'enthalpie (Pa).
P_REF = 101325.0
_K0 = 273.15
#: Domaine de temperature accepte (degC).
T_MIN_C = -10.0
T_MAX_C = 150.0

CITATION_WALTHER = cite('khonsari_booser_2008', chapter=2, section='Viscosity-temperature relations',
                        page=31, note='eq. 2.3 (Walther, ASTM D341)')
CITATION_DENSITY = cite('khonsari_booser_2008', chapter=2, section='2.4 Density and compressibility',
                        page=43, note='eq. 2.16, 0,00063 /degC')
CITATION_THERMAL = cite('khonsari_booser_2008', chapter=2, section='2.5 Thermal Properties',
                        page=44, note='eq. 2.21 (cp) et 2.22 (k)')
CITATION_TURBINE_OILS = cite('khonsari_booser_2008', chapter=2, table='2.3', page=26)
CITATION_TELLUS = cite('shell_tellus_s2m', page=2, note='Typical Physical Characteristics')

#: Khonsari & Booser 2008, eq. 2.3 p.31 : decalage de nu (cSt) dans Walther.
WALTHER_SHIFT_CST = 0.7
#: eq. 2.16 p.43 : coefficient de dilatation des huiles minerales (1/degC).
EXPANSION_PER_C = 0.00063
#: eq. 2.21 p.44 : cp = CP_0 (1 + CP_1 t).
CP_0 = 1800.0
CP_1 = 0.002
#: eq. 2.22 p.44 : k = K_0 (1 - K_1 t).
K_0 = 0.1312
K_1 = 6.3e-4

#: Khonsari & Booser 2008, Table 2.6 p.30 : viscosite a 40 degC (cSt) admise
#: par classe ISO VG (minimum, maximum) -- ISO 3448.
ISO_VG_RANGES = {
    22: (19.8, 24.2), 32: (28.8, 35.2), 46: (41.4, 50.6), 68: (61.2, 74.8),
    100: (90.0, 110.0), 150: (135.0, 165.0), 220: (198.0, 242.0),
    320: (288.0, 352.0), 460: (414.0, 506.0), 680: (612.0, 748.0),
}


class OilPropertyError(ValueError):
    """Etat ou propriete non disponible pour une huile minerale."""


def walther_constants(nu40_cSt, nu100_cSt):
    """Constantes (A, B) de l'equation de Walther passant par nu40 et nu100.

    Khonsari & Booser 2008, eq. 2.3 p.31, resolue comme dans l'Exemple 2.2
    p.38 (T en K)."""
    if not (nu40_cSt > nu100_cSt > 0):
        raise OilPropertyError('Walther : il faut nu40 > nu100 > 0 (cSt), recu %r et %r'
                               % (nu40_cSt, nu100_cSt))
    y40 = math.log10(math.log10(nu40_cSt + WALTHER_SHIFT_CST))
    y100 = math.log10(math.log10(nu100_cSt + WALTHER_SHIFT_CST))
    x40, x100 = math.log10(40.0 + _K0), math.log10(100.0 + _K0)
    B = (y40 - y100) / (x100 - x40)
    return y40 + B * x40, B


@dataclass(frozen=True)
class MineralOil:
    """Une huile minerale decrite par sa fiche : nu40, nu100 (cSt) et sa masse
    volumique ``rho_ref`` (kg/m3) a ``T_rho_C`` (degC)."""

    name: str
    nu40_cSt: float
    nu100_cSt: float
    rho_ref: float
    T_rho_C: float = 15.0
    citation: object = None
    description: str = ''
    A: float = field(init=False)
    B: float = field(init=False)

    def __post_init__(self):
        A, B = walther_constants(self.nu40_cSt, self.nu100_cSt)
        object.__setattr__(self, 'A', A)
        object.__setattr__(self, 'B', B)

    # --- proprietes fonction de la seule temperature t (degC) --------------
    def kinematic_viscosity_cSt(self, t):
        return 10.0 ** (10.0 ** (self.A - self.B * math.log10(t + _K0))) - WALTHER_SHIFT_CST

    def density(self, t):
        return self.rho_ref * (1.0 - EXPANSION_PER_C * (t - self.T_rho_C))

    def dynamic_viscosity(self, t):
        return self.kinematic_viscosity_cSt(t) * 1e-6 * self.density(t)

    @staticmethod
    def specific_heat(t):
        return CP_0 * (1.0 + CP_1 * t)

    @staticmethod
    def thermal_conductivity(t):
        return K_0 * (1.0 - K_1 * t)

    @staticmethod
    def enthalpy_T(t):
        """Integrale de cp de 0 degC a t (J/kg)."""
        return CP_0 * (t + 0.5 * CP_1 * t * t)

    @staticmethod
    def entropy(t):
        """Integrale de cp/T de 0 degC a t (J/kg/K) : cp = CP_0 (a + CP_1 T)."""
        T = t + _K0
        a = 1.0 - CP_1 * _K0
        return CP_0 * (a * math.log(T / _K0) + CP_1 * (T - _K0))

    def enthalpy(self, t, P):
        return self.enthalpy_T(t) + (P - P_REF) / self.density(t)


OILS = {}
_BUILTIN = set()


def _add(oil, builtin=False):
    OILS[oil.name] = oil
    if builtin:
        _BUILTIN.add(oil.name)
    return oil.name


for _n, _nu40, _nu100, _rho in (('Oil_ISO_VG32', 32.0, 5.4, 875.0),
                                ('Oil_ISO_VG46', 46.0, 6.7, 879.0),
                                ('Oil_ISO_VG68', 68.0, 8.6, 886.0)):
    _add(MineralOil(_n, _nu40, _nu100, _rho, 15.0, CITATION_TELLUS,
                    'Huile hydraulique minerale HM (Shell Tellus S2 M)'), builtin=True)
for _n, _nu40, _nu100, _sg in (('Oil_turbine_light', 31.0, 5.4, 0.863),
                               ('Oil_turbine_medium', 64.0, 8.7, 0.876),
                               ('Oil_turbine_heavy', 79.0, 9.9, 0.879)):
    _add(MineralOil(_n, _nu40, _nu100, 1000.0 * _sg, 15.6, CITATION_TURBINE_OILS,
                    'Huile de turbine (Khonsari & Booser Table 2.3)'), builtin=True)


def register_oil(name, nu40_cSt, nu100_cSt, rho_kg_m3, T_rho_C=15.0, description=''):
    """Declare une huile de fiche technique : ``fluid = name`` la rend
    utilisable par tous les composants. ``name`` doit commencer par
    ``'Oil_'`` ; les huiles fournies ne se redefinissent pas."""
    if not isinstance(name, str) or not name.startswith(OIL_PREFIX):
        raise OilPropertyError("le nom d'une huile doit commencer par %r : %r" % (OIL_PREFIX, name))
    if name in _BUILTIN:
        raise OilPropertyError('%r est une huile fournie, choisir un autre nom' % name)
    return _add(MineralOil(name, float(nu40_cSt), float(nu100_cSt), float(rho_kg_m3),
                           float(T_rho_C), None, description or 'Huile declaree par register_oil'))


def is_oil(fluid):
    """Vrai si le nom de fluide releve de ce fournisseur (prefixe ``Oil_``)."""
    return isinstance(fluid, str) and fluid.startswith(OIL_PREFIX)


def get_oil(fluid):
    oil = OILS.get(fluid)
    if oil is None:
        raise OilPropertyError(
            'huile %r inconnue. Huiles disponibles : %s. Pour une autre huile, '
            'declarer sa fiche : register_oil(%r, nu40, nu100, rho, T_rho_C).'
            % (fluid, ', '.join(sorted(OILS)), fluid))
    return oil


def _check_T(oil, t):
    if not (T_MIN_C <= t <= T_MAX_C):
        raise OilPropertyError('%s : %.2f degC hors du domaine [%g ; %g] degC'
                               % (oil.name, t, T_MIN_C, T_MAX_C))


def _solve_T(oil, target, fun):
    """t (degC) tel que fun(t) = target ; fun croissante sur le domaine."""
    from scipy.optimize import brentq
    lo, hi = fun(T_MIN_C) - target, fun(T_MAX_C) - target
    if lo > 0 or hi < 0:
        raise OilPropertyError('%s : etat hors du domaine [%g ; %g] degC'
                               % (oil.name, T_MIN_C, T_MAX_C))
    return brentq(lambda t: fun(t) - target, T_MIN_C, T_MAX_C, xtol=1e-12, rtol=1e-15, maxiter=200)


_ALIASES = {'CPMASS': 'C', 'CVMASS': 'C', 'DMASS': 'D', 'HMASS': 'H', 'SMASS': 'S',
            'T': 'T', 'P': 'P', 'H': 'H', 'D': 'D', 'C': 'C', 'S': 'S', 'L': 'L',
            'V': 'V', 'U': 'U', 'UMASS': 'U', 'PRANDTL': 'PRANDTL'}


def PropsOilSI(Pro, I1, ValI1, I2, ValI2, fluid):
    """API type ``CoolProp.PropsSI`` pour une huile minerale (unites SI).

    Entrees : (P, T), (P, H), (P, S) dans un ordre quelconque ; P absente =
    101 325 Pa. Sorties : T, P, H, D, C (= CPMASS = CVMASS), S, U, L, V,
    PRANDTL ; sans entree (``I1 is None``) : TMIN, TMAX."""
    oil = get_oil(fluid)
    out = str(Pro).upper()
    if I1 is None:
        if out == 'TMIN':
            return T_MIN_C + _K0
        if out == 'TMAX':
            return T_MAX_C + _K0
        raise OilPropertyError("%s : propriete %r non definie pour une huile minerale "
                               "(ni point critique ni saturation)" % (oil.name, Pro))
    pairs = {str(I1).upper(): float(ValI1), str(I2).upper(): float(ValI2)}
    if 'Q' in pairs:
        raise OilPropertyError('%s : pas de saturation (titre Q) pour une huile minerale' % oil.name)
    P = pairs.pop('P', P_REF)
    if len(pairs) != 1:
        raise OilPropertyError('%s : couple d entrees (%s, %s) non pris en charge'
                               % (oil.name, I1, I2))
    (key, val), = pairs.items()
    if key == 'T':
        t = val - _K0
    elif key in ('H', 'HMASS'):
        t = _solve_T(oil, val, lambda x: oil.enthalpy(x, P))
    elif key in ('S', 'SMASS'):
        t = _solve_T(oil, val, oil.entropy)
    else:
        raise OilPropertyError('%s : entree %r non prise en charge' % (oil.name, key))
    _check_T(oil, t)
    q = _ALIASES.get(out)
    if q is None:
        raise OilPropertyError('%s : sortie %r non prise en charge' % (oil.name, Pro))
    if q == 'T':
        return t + _K0
    if q == 'P':
        return P
    if q == 'H':
        return oil.enthalpy(t, P)
    if q == 'D':
        return oil.density(t)
    if q == 'C':
        return oil.specific_heat(t)
    if q == 'S':
        return oil.entropy(t)
    if q == 'U':
        return oil.enthalpy(t, P) - P / oil.density(t)
    if q == 'L':
        return oil.thermal_conductivity(t)
    if q == 'V':
        return oil.dynamic_viscosity(t)
    return oil.specific_heat(t) * oil.dynamic_viscosity(t) / oil.thermal_conductivity(t)
