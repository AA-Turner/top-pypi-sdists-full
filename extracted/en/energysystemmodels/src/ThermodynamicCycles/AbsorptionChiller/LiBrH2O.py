"""LiBrH2O -- proprietes du couple bromure de lithium / eau (froid a absorption).

Equilibre : equations ASHRAE (1) et (2) [couple LiBr-H2O], telles que reprises
dans le support de cours Thermoptim (MINES ParisTech, "Proprietes du systeme
LiBr-H2O") -- generalisation de la loi de tension saturante du refrigerant (eau)
au melange, la temperature d'eau t' etant remplacee par une fonction lineaire de
la temperature de solution t :

    log10(P) = C + D/(t'+273.15) + E/(t'+273.15)^2            (1)   P en kPa
    t' = ( t - sum_i Bi X^i ) / ( sum_i Ai X^i )              (2)

    t  = temperature de la SOLUTION (degC)
    t' = temperature d'equilibre du REFRIGERANT / eau (degC) (rosee de la vapeur)
    X  = titre massique en LiBr (%),  P = pression (kPa)

Validite : -15 < t' < 110 degC, 5 < t < 175 degC, 45 < X < 70 % (titre LiBr).

Enthalpie/densite/cp de la SOLUTION : CoolProp INCOMP::LiBr (fraction massique
0..1). Refrigerant (eau/vapeur) : CoolProp 'Water'. -- backends deja presents.
"""

from CoolProp.CoolProp import PropsSI

# Coefficients ASHRAE (Tableau 3 du support Thermoptim)
_A = (-2.00755, 0.16976, -3.13e-3, 1.98e-5)
_B = (124.937, -7.71649, 0.152286, -7.95e-4)
_C, _D, _E = 7.05, -1596.49, -104095.5

# Bornes de validite
X_MIN, X_MAX = 45.0, 70.0          # % LiBr
T_SOL_MIN, T_SOL_MAX = 5.0, 175.0  # degC
T_REF_MIN, T_REF_MAX = -15.0, 110.0


# Pression de saturation de l'eau a 0 degC (kPa) : en dessous, le refrigerant gele
P_EVAP_MIN_kPa = PropsSI('P', 'T', 273.15, 'Q', 1, 'water') / 1000.0


def verifier_evaporateur(T_evap_degC=None, P_evap_kPa=None):
    """Refuse un evaporateur sous 0 degC : le refrigerant est l'EAU, elle gele
    (VB39, 23/12/2026). CoolProp rend pourtant une pression de saturation (eau en
    surfusion, 0,4218 kPa a -5 degC) et l'eq. (1) admet t' jusqu'a -15 degC.
    Tolerance de 0,1 % sur la pression : 0,611 kPa saisi vaut 0 degC."""
    if T_evap_degC is not None and T_evap_degC < 0.0:
        raise ValueError(
            "LiBr-H2O : évaporateur à %.2f °C impossible, le réfrigérant est l'eau et "
            "gèle à 0 °C. Froid négatif : prendre un couple à l'ammoniac (NH3-H2O ou "
            "NH3-LiNO3)." % T_evap_degC)
    if P_evap_kPa is not None and P_evap_kPa < P_EVAP_MIN_kPa * (1.0 - 1e-3):
        raise ValueError(
            "LiBr-H2O : pression d'évaporation %.4f kPa inférieure à celle de l'eau à "
            "0 °C (%.4f kPa) : le réfrigérant est l'eau, il gèle. Froid négatif : prendre "
            "un couple à l'ammoniac (NH3-H2O ou NH3-LiNO3)." % (P_evap_kPa, P_EVAP_MIN_kPa))


def _poly(coeffs, X):
    return coeffs[0] + coeffs[1] * X + coeffs[2] * X ** 2 + coeffs[3] * X ** 3


def refrig_temp(t_sol_degC, X_pct):
    """t' (degC) : temperature d'equilibre du refrigerant (eau) -- eq (2)."""
    return (t_sol_degC - _poly(_B, X_pct)) / _poly(_A, X_pct)


def pressure_kPa(t_refrig_degC):
    """P (kPa) : pression d'equilibre a partir de t' -- eq (1)."""
    tk = t_refrig_degC + 273.15
    return 10.0 ** (_C + _D / tk + _E / tk ** 2)


def refrig_temp_from_pressure(P_kPa):
    """t' (degC) inverse de l'eq (1) : E u^2 + D u + (C - log10 P) = 0, u = 1/(t'+273.15)."""
    import math
    c = _C - math.log10(P_kPa)
    disc = _D ** 2 - 4 * _E * c
    if disc < 0:
        raise ValueError("LiBrH2O: pression hors domaine (discriminant < 0)")
    # racine physique : u > 0 (t' > -273.15). E<0, D<0 -> prendre la racine qui donne u>0
    u1 = (-_D + math.sqrt(disc)) / (2 * _E)
    u2 = (-_D - math.sqrt(disc)) / (2 * _E)
    u = max(u1, u2)   # 1/(t'+273.15) > 0
    return 1.0 / u - 273.15


def solution_temp(P_kPa, X_pct):
    """t (degC) : temperature de solution a l'equilibre pour (P, X). Inverse eq (1)+(2)."""
    tprime = refrig_temp_from_pressure(P_kPa)
    return tprime * _poly(_A, X_pct) + _poly(_B, X_pct)


def concentration(t_sol_degC, t_refrig_degC, lo=X_MIN, hi=X_MAX):
    """X (% LiBr) : titre a l'equilibre pour (t_solution, t_refrigerant). Bissection sur eq (2)."""
    def f(X):
        return refrig_temp(t_sol_degC, X) - t_refrig_degC
    flo, fhi = f(lo), f(hi)
    if flo * fhi > 0:
        # hors domaine : renvoyer la borne la plus proche
        return lo if abs(flo) < abs(fhi) else hi
    for _ in range(80):
        mid = 0.5 * (lo + hi)
        if f(lo) * f(mid) <= 0:
            hi = mid
        else:
            lo = mid
    return 0.5 * (lo + hi)


def solution_enthalpy(t_sol_degC, X_pct, P=None):
    """Enthalpie de la solution LiBr (J/kg) via CoolProp INCOMP::LiBr (fraction massique)."""
    x = X_pct / 100.0
    P = P if P is not None else 101325.0
    return PropsSI('H', 'T', t_sol_degC + 273.15, 'P', P, f'INCOMP::LiBr[{x:.4f}]')


def solution_cp(t_sol_degC, X_pct, P=None):
    x = X_pct / 100.0
    P = P if P is not None else 101325.0
    return PropsSI('C', 'T', t_sol_degC + 273.15, 'P', P, f'INCOMP::LiBr[{x:.4f}]')


# --- Enthalpie ASHRAE de la solution LiBr-H2O, REFERENCEE EAU (kJ/kg) --------
# ASHRAE Fundamentals, ch. "Thermophysical Properties of Refrigerants" (forme de
# McNeely). PAS Kaita 2001 (relu le 09/12/2026 : son eq. (8) p. 379 est une autre
# forme, H = (A0+A1X)T + 0,5(B0+B1X)T^2 + Sum Di X^i, 40-210 degC) ; coefficients
# ci-dessous sans citation relue, valides par ASHRAE 2021 ch. 2 Table 10 (VA68).
# h(t, X) = Sum A_n X^n + t Sum B_n X^n + t^2 Sum C_n X^n   (t degC, X en % massique).
# Reference : eau liquide a 0 degC = 0 -> COMPATIBLE avec la vapeur d'eau
# refrigerant (h_g = 2501 + 1.88 t) et l'eau liquide (h_f = 4.186 t). Indispensable
# pour un bilan enthalpique COHERENT du generateur et de l'absorbeur (l'enthalpie
# CoolProp INCOMP::LiBr a une autre reference et ne doit PAS etre melangee a l'eau).
_ASHRAE_A = (-2024.33, 163.309, -4.88161, 6.302948e-2, -2.913705e-4)
_ASHRAE_B = (18.2829, -1.169575, 3.248041e-2, -4.034184e-4, 1.8520569e-6)
_ASHRAE_C = (-3.7008214e-2, 2.8877666e-3, -8.1313015e-5, 9.9116628e-7, -4.4441207e-9)


def enthalpy_ashrae(t_sol_degC, X_pct):
    """Enthalpie de la solution LiBr-H2O en kJ/kg (ASHRAE), reference eau liquide 0 degC.
    Valide ~40-70 % LiBr, ~15-165 degC. A utiliser pour les bilans avec la vapeur d'eau."""
    t, X = t_sol_degC, X_pct
    a = sum(_ASHRAE_A[n] * X ** n for n in range(5))
    b = sum(_ASHRAE_B[n] * X ** n for n in range(5))
    c = sum(_ASHRAE_C[n] * X ** n for n in range(5))
    return a + b * t + c * t * t


def water_vapor_enthalpy(t_degC):
    """Enthalpie de la vapeur d'eau surchauffee (kJ/kg), meme reference (eau liq. 0 degC)."""
    return 2501.0 + 1.88 * t_degC


def water_liquid_enthalpy(t_degC):
    """Enthalpie de l'eau liquide (kJ/kg), meme reference (eau liq. 0 degC)."""
    return 4.186 * t_degC


def in_range(t_sol_degC=None, t_refrig_degC=None, X_pct=None):
    """True si (t, t', X) sont dans le domaine de validite des correlations ASHRAE."""
    ok = True
    if X_pct is not None:
        ok = ok and (X_MIN <= X_pct <= X_MAX)
    if t_sol_degC is not None:
        ok = ok and (T_SOL_MIN <= t_sol_degC <= T_SOL_MAX)
    if t_refrig_degC is not None:
        ok = ok and (T_REF_MIN <= t_refrig_degC <= T_REF_MAX)
    return ok
