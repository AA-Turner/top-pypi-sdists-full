"""Proprietes thermiques des aliments / solutions aqueuses -- modele de Choi-Okos.

References :
  - ASHRAE, "Thermal Properties of Foods", Refrigeration Handbook, chapitre 8 (SI), 2002.
  - Choi Y., Okos M.R., 1986, "Effects of temperature and composition on the thermal
    properties of foods", in Food Engineering and Process Applications, vol.1, p.93-101,
    M. LeMaguer & P. Jelen eds., Elsevier Applied Science, London.

Un aliment / une solution est decrit par la fraction MASSIQUE de ses constituants :
    water, protein, fat, carbohydrate, fiber, ash
Chaque propriete d'un constituant est un polynome de la temperature (degC), valide
typiquement de -40 a 150 degC. Les proprietes du melange sont composees :
    - cp (J/kg/K)   : moyenne ponderee par la fraction MASSIQUE   cp = Sum x_i cp_i
    - rho (kg/m3)   : 1 / Sum (x_i / rho_i)
    - k (W/m/K)     : modele parallele, ponderee par la fraction VOLUMIQUE
    - h (J/kg)      : Sum x_i * integrale de cp_i de 0 degC a T (reference h=0 a 0 degC)

Ce module ne fournit QUE les proprietes thermiques (Choi-Okos). L'elevation
ebullioscopique (loi de Raoult) est traitee separement (MultiEffectEvaporator).
"""

# Coefficients Choi-Okos (ASHRAE Ch.8, T en degC).
# cp_i(T)  = a + b*T + c*T^2         [J/kg/K]
# rho_i(T) = a + b*T + c*T^2         [kg/m3]
# k_i(T)   = a + b*T + c*T^2         [W/m/K]
_CP = {
    'water':        (4176.2, -9.0864e-2,  5.4731e-3),
    'protein':      (2008.2,  1.2089e+0, -1.3129e-3),
    'fat':          (1984.2,  1.4733e+0, -4.8008e-3),
    'carbohydrate': (1548.8,  1.9625e+0, -5.9399e-3),
    'fiber':        (1845.9,  1.8306e+0, -4.6509e-3),
    'ash':          (1092.6,  1.8896e+0, -3.6817e-3),
}
_RHO = {
    'water':        (997.18,  3.1439e-3, -3.7574e-3),
    'protein':      (1329.9, -5.1840e-1,  0.0),
    'fat':          (925.59, -4.1757e-1,  0.0),
    'carbohydrate': (1599.1, -3.1046e-1,  0.0),
    'fiber':        (1311.5, -3.6589e-1,  0.0),
    'ash':          (2423.8, -2.8063e-1,  0.0),
}
_K = {
    'water':        (0.57109, 1.7625e-3, -6.7036e-6),
    'protein':      (0.17881, 1.1958e-3, -2.7178e-6),
    'fat':          (0.18071, -2.7604e-4, -1.7749e-7),
    'carbohydrate': (0.20141, 1.3874e-3, -4.3312e-6),
    'fiber':        (0.18331, 1.2497e-3, -3.1683e-6),
    'ash':          (0.32961, 1.4011e-3, -2.9069e-6),
}
COMPONENTS = tuple(_CP.keys())


def _poly(coef, T):
    a, b, c = coef
    return a + b * T + c * T * T


def _norm(composition):
    """Normalise la composition massique sur les constituants connus."""
    comp = {k: float(composition.get(k, 0.0)) for k in COMPONENTS}
    total = sum(comp.values())
    if total <= 0:
        raise ValueError("food_properties: composition massique vide ou invalide")
    return {k: v / total for k, v in comp.items()}


def specific_heat(T_c, composition):
    """cp (J/kg/K) du melange a T (degC) -- moyenne ponderee massique (Choi-Okos)."""
    comp = _norm(composition)
    return sum(comp[k] * _poly(_CP[k], T_c) for k in COMPONENTS)


def density(T_c, composition):
    """rho (kg/m3) du melange a T (degC) -- 1 / Sum(x_i/rho_i) (Choi-Okos)."""
    comp = _norm(composition)
    inv = sum(comp[k] / _poly(_RHO[k], T_c) for k in COMPONENTS)
    return 1.0 / inv


def thermal_conductivity(T_c, composition):
    """k (W/m/K) du melange a T (degC) -- modele parallele, fraction volumique."""
    comp = _norm(composition)
    vfrac = {k: comp[k] / _poly(_RHO[k], T_c) for k in COMPONENTS}
    vtot = sum(vfrac.values())
    return sum((vfrac[k] / vtot) * _poly(_K[k], T_c) for k in COMPONENTS)


def enthalpy(T_c, composition):
    """h (J/kg) du melange a T (degC), reference h=0 a 0 degC.
    h = Sum x_i * integrale(cp_i, 0 -> T) ; integrale de a+bT+cT^2 = aT + bT^2/2 + cT^3/3."""
    comp = _norm(composition)
    h = 0.0
    for k in COMPONENTS:
        a, b, c = _CP[k]
        h += comp[k] * (a * T_c + b * T_c ** 2 / 2.0 + c * T_c ** 3 / 3.0)
    return h


def temperature_from_enthalpy(h, composition, T_lo=-40.0, T_hi=150.0, tol=1e-6):
    """Inverse h(T) par bissection -> T (degC). h monotone croissant en T."""
    lo, hi = T_lo, T_hi
    for _ in range(100):
        mid = 0.5 * (lo + hi)
        if enthalpy(mid, composition) < h:
            lo = mid
        else:
            hi = mid
        if hi - lo < tol:
            break
    return 0.5 * (lo + hi)


def dry_matter_fraction(composition):
    """Fraction massique de matiere seche (tout sauf l'eau)."""
    comp = _norm(composition)
    return 1.0 - comp['water']
