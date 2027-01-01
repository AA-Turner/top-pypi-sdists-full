"""Equation d'etat de Peng-Robinson (1976) pour fluides purs et MELANGES.

Reference : R.C. Reid, J.M. Prausnitz, B.E. Poling / Poling, Prausnitz, O'Connell,
"The Properties of Gases and Liquids", 5e ed., McGraw-Hill (chap. 4 : equations
d'etat cubiques ; chap. 5 : proprietes des melanges ; chap. 6 : fonctions de
depart / enthalpie & entropie residuelles). Copie de reference (hors git) :
soberway-bmad/_bmad-output/planning-artifacts/esm-references/.

Objectif : fournir a FluidPort un backend 'mixture' PHYSIQUE unique (EOS cubique
+ regles de melange de van der Waals) qui generalise les corrélations ad-hoc
(humid_gas_mixture, NH3-H2O...). Additif, non regressif.

Peng-Robinson :
    P = RT/(v-b) - a(T) / (v^2 + 2 b v - b^2)
Composant pur i :
    a_i = 0.45724 R^2 Tc_i^2 / Pc_i ;  b_i = 0.07780 R Tc_i / Pc_i
    alpha_i(T) = [1 + k_i (1 - sqrt(T/Tc_i))]^2 ; k_i = 0.37464 + 1.54226 w_i - 0.26992 w_i^2
Melange (van der Waals 1 fluide) :
    a = SumSum y_i y_j (1-kij) sqrt(a_i alpha_i a_j alpha_j) ; b = Sum y_i b_i
Forme adimensionnelle -> cubique en Z :
    Z^3 - (1-B) Z^2 + (A - 3B^2 - 2B) Z - (AB - B^2 - B^3) = 0
    A = aP/(RT)^2 , B = bP/(RT)
"""

import math

R = 8.314462618          # J/mol/K
_S2 = math.sqrt(2.0)

# Base de composants : Tc [K], Pc [Pa], omega [-], M [kg/mol].
#
# SOURCE VERIFIEE (2026-09-15) : B.E. Poling, J.M. Prausnitz, J.P. O'Connell,
# *The Properties of Gases and Liquids*, 5e ed., McGraw-Hill, 2001, ANNEXE A
# (<< Property Data Bank >>), pages **A.5 a A.19** -- colonnes M, Tfp, Tb, Tc,
# Pc, Vc, Zc, omega. Les pages exactes : Ar / CH4 / CO p.A.5, CO2 p.A.6,
# C2H6 p.A.7, C3H8 p.A.8, n-C4H10 p.A.9, H2 / H2O / N2 / NH3 / O2 p.A.19.
#
# ECART MESURE, ECRIT PLUTOT QUE MASQUE. Neuf des douze corps reprennent
# EXACTEMENT les valeurs de l'annexe (Ar, CH4, CO, CO2, C2H6, C3H8, n-C4H10,
# H2O, O2). Trois ne les reprennent pas, et ce sont des valeurs de CoolProp /
# NIST, plus recentes :
#     N2   Pc = 33,90 bar ici, 33,98 bar dans Poling
#     NH3  Tc = 405,50 K et Pc = 113,50 bar ici, 405,40 K et 113,53 bar dans Poling
#     H2   Tc = 33,19 K et Pc = 13,13 bar ici ; Poling donne 32,98 K / 12,93 bar
#          (hydrogene d'equilibre) et 33,25 K / 12,97 bar (hydrogene normal) --
#          la valeur retenue ici ne correspond a aucune des deux.
# Ces trois ecarts sont conserves tels quels : les changer deplacerait des
# resultats sans qu'aucune source ne l'exige. Ils sont verrouilles par
# `test/ThermodynamicCycles/test_constantes_poling.py`, qui les REDIT.
COMPONENTS = {
    'N2':       dict(Tc=126.20, Pc=3.390e6,  w=0.0370, M=0.0280134),
    'O2':       dict(Tc=154.58, Pc=5.043e6,  w=0.0222, M=0.0319988),
    'Ar':       dict(Tc=150.86, Pc=4.898e6,  w=-0.0020, M=0.0399480),
    'CO2':      dict(Tc=304.12, Pc=7.374e6,  w=0.2250, M=0.0440095),
    'H2O':      dict(Tc=647.14, Pc=22.064e6, w=0.3440, M=0.0180153),
    'CH4':      dict(Tc=190.56, Pc=4.599e6,  w=0.0110, M=0.0160428),
    'NH3':      dict(Tc=405.50, Pc=11.350e6, w=0.2500, M=0.0170305),
    'H2':       dict(Tc=33.190, Pc=1.313e6,  w=-0.2160, M=0.0020159),
    'CO':       dict(Tc=132.85, Pc=3.494e6,  w=0.0450, M=0.0280101),
    'C2H6':     dict(Tc=305.32, Pc=4.872e6,  w=0.0995, M=0.0300690),
    'C3H8':     dict(Tc=369.83, Pc=4.248e6,  w=0.1523, M=0.0440956),
    'n-Butane': dict(Tc=425.12, Pc=3.796e6,  w=0.2000, M=0.0581222),
}

# alias pratiques
_ALIASES = {'nitrogen': 'N2', 'oxygen': 'O2', 'argon': 'Ar', 'water': 'H2O',
            'methane': 'CH4', 'ammonia': 'NH3', 'hydrogen': 'H2',
            'carbondioxide': 'CO2', 'co2': 'CO2', 'ethane': 'C2H6', 'propane': 'C3H8'}


def _resolve(name):
    if name in COMPONENTS:
        return name
    key = _ALIASES.get(str(name).lower())
    if key:
        return key
    raise KeyError(f"peng_robinson: composant inconnu '{name}' "
                   f"(connus : {sorted(COMPONENTS)})")


# Nom sous lequel CoolProp connait chaque symbole interne de COMPONENTS.
# Les symboles internes servent de cles a la table de Poling ; CoolProp les
# accepte presque tous comme alias (N2, CH4, C3H8...), SAUF 'C2H6' : son
# dictionnaire d'alias ne contient que 'Ethane' / 'ethane' / 'R170'. Le passer
# tel quel faisait echouer set_mixture() des qu'un gaz naturel contenait de
# l'ethane (defaut releve par le guide, corrige le 28/09/2026). Les noms
# ci-dessous sont les noms canoniques de CoolProp (get_fluid_param_string
# (n, 'name')), verifies un par un.
_COOLPROP_NAMES = {
    'N2': 'Nitrogen', 'O2': 'Oxygen', 'Ar': 'Argon', 'CO2': 'CarbonDioxide',
    'H2O': 'Water', 'CH4': 'Methane', 'NH3': 'Ammonia', 'H2': 'Hydrogen',
    'CO': 'CarbonMonoxide', 'C2H6': 'Ethane', 'C3H8': 'n-Propane',
    'n-Butane': 'n-Butane',
}


def _coolprop_name(name):
    """Nom CoolProp d'un composant (symbole interne, alias ou nom CoolProp)."""
    return _COOLPROP_NAMES[_resolve(name)]


def _ab_pure(name, T):
    """a_i(T)=a*alpha, b_i pour un composant pur a T."""
    c = COMPONENTS[_resolve(name)]
    Tc, Pc, w = c['Tc'], c['Pc'], c['w']
    a0 = 0.45724 * R * R * Tc * Tc / Pc
    b = 0.07780 * R * Tc / Pc
    kappa = 0.37464 + 1.54226 * w - 0.26992 * w * w
    sq = 1.0 + kappa * (1.0 - math.sqrt(T / Tc))
    alpha = sq * sq
    # d(a*alpha)/dT = a0 * 2 * sq * (-kappa) / (2 sqrt(T Tc)) = -a0 kappa sq / sqrt(T Tc)
    dadT = -a0 * kappa * sq / math.sqrt(T * Tc)
    return a0 * alpha, b, dadT


def mixture_ab(composition_mole, T, kij=None, kij_policy='zero'):
    """Parametres a, b, da/dT du melange (regles van der Waals). composition_mole =
    {espece: fraction MOLAIRE}. kij = dict {(i,j): valeur}.

    `kij_policy` decide du sort d'un couple ABSENT de `kij` :

    * ``'zero'`` (defaut, comportement historique) -- kij = 0. Ce n'est PAS une
      absence de donnee, c'est une HYPOTHESE : melange ideal au sens de van der
      Waals. Elle est conservee par defaut pour ne rien deplacer, mais elle est
      desormais nommee ;
    * ``'strict'`` -- leve `kij.MissingKijError` en nommant le couple et les
      voies possibles (valeur publiee a acquerir, ou voie predictive par
      contribution de groupes).

    Pour obtenir les kij PUBLIES que le depot porte deja, passer par
    `ThermodynamicCycles.FluidPort.kij.matrix(especes)` : la table de
    `kij_peng_robinson` nomme les corps `C1, C2, C3, nC4` la ou ce backend les
    nomme `CH4, C2H6, C3H8, n-Butane`, et sans ce pont 15 couples publies
    restent inatteignables.
    """
    from ThermodynamicCycles.FluidPort.kij import MissingKijError, POLITIQUES
    if kij_policy not in POLITIQUES:
        raise ValueError("kij_policy inconnue %r ; attendu %s"
                         % (kij_policy, ' | '.join(POLITIQUES)))
    kij = kij or {}
    names = list(composition_mole.keys())
    ys = list(composition_mole.values())
    tot = sum(ys)
    if tot <= 0:
        raise ValueError("peng_robinson: composition molaire vide")
    ys = [y / tot for y in ys]

    ai, bi, dai = {}, {}, {}
    for n in names:
        ai[n], bi[n], dai[n] = _ab_pure(n, T)

    a = 0.0
    dadT = 0.0
    for i, ni in enumerate(names):
        for j, nj in enumerate(names):
            if (ni, nj) in kij:
                k = kij[(ni, nj)]
            elif (nj, ni) in kij:
                k = kij[(nj, ni)]
            elif ni == nj:
                k = 0.0
            elif kij_policy == 'strict':
                raise MissingKijError(
                    "kij absent pour le couple (%s, %s) et kij_policy = "
                    "'strict'. Voir ThermodynamicCycles.FluidPort.kij.resolve "
                    "pour les voies disponibles." % (ni, nj))
            else:
                k = 0.0
            aij = (1.0 - k) * math.sqrt(ai[ni] * ai[nj])
            a += ys[i] * ys[j] * aij
            # d(aij)/dT = (1-k)/2 * (dai_i*aj + ai*dai_j)/sqrt(ai aj)
            daij = (1.0 - k) * 0.5 * (dai[ni] * ai[nj] + ai[ni] * dai[nj]) / math.sqrt(ai[ni] * ai[nj])
            dadT += ys[i] * ys[j] * daij
    b = sum(ys[i] * bi[names[i]] for i in range(len(names)))
    M = sum(ys[i] * COMPONENTS[_resolve(names[i])]['M'] for i in range(len(names)))
    return a, b, dadT, M, dict(zip(names, ys))


def _solve_cubic_Z(A, B):
    """Racines reelles de Z^3 + p2 Z^2 + p1 Z + p0 (forme PR). Renvoie triees."""
    p2 = -(1.0 - B)
    p1 = A - 3.0 * B * B - 2.0 * B
    p0 = -(A * B - B * B - B * B * B)
    # Cardan
    a1, a2, a3 = p2, p1, p0
    q = (3 * a2 - a1 * a1) / 9.0
    r = (9 * a1 * a2 - 27 * a3 - 2 * a1 ** 3) / 54.0
    disc = q ** 3 + r ** 2
    roots = []
    if disc >= 0:
        s = math.copysign(abs(r + math.sqrt(disc)) ** (1 / 3.0), r + math.sqrt(disc))
        t = math.copysign(abs(r - math.sqrt(disc)) ** (1 / 3.0), r - math.sqrt(disc))
        roots.append(-a1 / 3.0 + (s + t))
    else:
        theta = math.acos(r / math.sqrt(-q ** 3))
        sq = 2.0 * math.sqrt(-q)
        for k in range(3):
            roots.append(sq * math.cos((theta + 2 * math.pi * k) / 3.0) - a1 / 3.0)
    return sorted(z for z in roots if z > B)


def Z_factor(P, T, composition_mole, phase='auto', kij=None):
    """Facteur de compressibilite Z. phase : 'vapor' (racine max), 'liquid' (min),
    'auto' (max = vapeur, defaut le plus stable pour un gaz)."""
    a, b, _, _, _ = mixture_ab(composition_mole, T, kij)
    A = a * P / (R * T) ** 2
    B = b * P / (R * T)
    roots = _solve_cubic_Z(A, B)
    if not roots:
        raise ValueError("peng_robinson: pas de racine Z reelle (etat non physique)")
    if phase == 'liquid':
        return roots[0]
    return roots[-1]     # vapor / auto


def molar_volume(P, T, composition_mole, phase='auto', kij=None):
    return Z_factor(P, T, composition_mole, phase, kij) * R * T / P


def density(P, T, composition_mole, phase='auto', kij=None):
    """Masse volumique (kg/m3) : rho = P M / (Z R T)."""
    a, b, _, M, _ = mixture_ab(composition_mole, T, kij)
    Z = Z_factor(P, T, composition_mole, phase, kij)
    return P * M / (Z * R * T)


def departure_enthalpy_entropy(P, T, composition_mole, phase='auto', kij=None):
    """Enthalpie et entropie RESIDUELLES molaires (reel - gaz parfait) [J/mol, J/mol/K].
    PR (Poling ch.6) :
      H_res = RT(Z-1) + (T da/dT - a)/(2 sqrt2 b) * ln[(Z+(1+sqrt2)B)/(Z+(1-sqrt2)B)]
      S_res = R ln(Z-B) + (da/dT)/(2 sqrt2 b) * ln[(Z+(1+sqrt2)B)/(Z+(1-sqrt2)B)]
    """
    a, b, dadT, _, _ = mixture_ab(composition_mole, T, kij)
    Z = Z_factor(P, T, composition_mole, phase, kij)
    B = b * P / (R * T)
    ln_term = math.log((Z + (1 + _S2) * B) / (Z + (1 - _S2) * B))
    H_res = R * T * (Z - 1.0) + (T * dadT - a) / (2.0 * _S2 * b) * ln_term
    S_res = R * math.log(Z - B) + dadT / (2.0 * _S2 * b) * ln_term
    return H_res, S_res


# --- Partie GAZ PARFAIT (reference commune) via CoolProp Cp0molar --------------
_T_REF = 298.15          # K, reference commune h=0 pour tous les composants


def _ideal_gas_molar_enthalpy(name, T):
    """h_ig molaire (J/mol) d'un composant a T, reference h=0 a 298.15 K.
    Integrale de Cp0molar (CoolProp) par la regle de Simpson (robuste, cp(T) non lineaire)."""
    from CoolProp.CoolProp import PropsSI
    cp_name = _coolprop_name(name)
    lo, hi = (_T_REF, T) if T >= _T_REF else (T, _T_REF)
    n = 8
    step = (hi - lo) / n
    s = 0.0
    for k in range(n + 1):
        Tk = lo + k * step
        w = 1 if k in (0, n) else (4 if k % 2 else 2)
        s += w * PropsSI('Cp0molar', 'T', Tk, 'P', 101325.0, cp_name)
    integral = s * step / 3.0
    return integral if T >= _T_REF else -integral


def mixture_state(P, T, composition_mole, phase='auto', kij=None):
    """Etat complet d'un melange a (P,T) : renvoie un dict avec densite (kg/m3),
    enthalpie et entropie MASSIQUES (J/kg, J/kg/K), cp (J/kg/K), M (kg/mol), Z.
    Enthalpie = gaz parfait (ref commune 298.15 K, CoolProp Cp0) + residuel PR."""
    a, b, dadT, M, ys = mixture_ab(composition_mole, T, kij)
    Z = Z_factor(P, T, composition_mole, phase, kij)
    H_res, S_res = departure_enthalpy_entropy(P, T, composition_mole, phase, kij)
    h_ig = sum(y * _ideal_gas_molar_enthalpy(n, T) for n, y in ys.items())
    from CoolProp.CoolProp import PropsSI
    cp_ig = sum(y * PropsSI('Cp0molar', 'T', T, 'P', 101325.0, _coolprop_name(n)) for n, y in ys.items())
    h_molar = h_ig + H_res
    rho = P * M / (Z * R * T)
    # cp massique : cp_ig + d(H_res)/dT (derivee numerique), le tout / M
    dT = 0.01
    Hres_p, _ = departure_enthalpy_entropy(P, T + dT, composition_mole, phase, kij)
    Hres_m, _ = departure_enthalpy_entropy(P, T - dT, composition_mole, phase, kij)
    cp_molar = cp_ig + (Hres_p - Hres_m) / (2 * dT)
    return dict(rho=rho, h=h_molar / M, cp=cp_molar / M, M=M, Z=Z,
                h_res=H_res, s=(S_res) / M)


def fugacity_coefficients(P, T, composition_mole, phase, kij=None):
    """Coefficients de fugacite phi_i de chaque composant dans un melange (PR).
    Poling ch.5 :  ln phi_i = (b_i/b)(Z-1) - ln(Z-B)
                   - A/(2 sqrt2 B) [ (2/a) Sum_j y_j a_ij - b_i/b ] ln[(Z+(1+sqrt2)B)/(Z+(1-sqrt2)B)]
    Renvoie {espece: phi_i}."""
    kij = kij or {}
    names = list(composition_mole.keys())
    ys = list(composition_mole.values())
    tot = sum(ys)
    ys = [y / tot for y in ys]

    ai, bi = {}, {}
    for n in names:
        ai[n], bi[n], _ = _ab_pure(n, T)
    # matrice a_ij et a, b du melange
    a = 0.0
    aij = {}
    for i, ni in enumerate(names):
        for j, nj in enumerate(names):
            k = kij.get((ni, nj), kij.get((nj, ni), 0.0))
            aij[(ni, nj)] = (1.0 - k) * math.sqrt(ai[ni] * ai[nj])
            a += ys[i] * ys[j] * aij[(ni, nj)]
    b = sum(ys[i] * bi[names[i]] for i in range(len(names)))

    A = a * P / (R * T) ** 2
    B = b * P / (R * T)
    Z = Z_factor(P, T, composition_mole, phase, kij)
    ln_term = math.log((Z + (1 + _S2) * B) / (Z + (1 - _S2) * B))

    phis = {}
    for i, ni in enumerate(names):
        sum_j = sum(ys[j] * aij[(ni, names[j])] for j in range(len(names)))
        ln_phi = (bi[ni] / b) * (Z - 1.0) - math.log(Z - B) \
            - A / (2.0 * _S2 * B) * (2.0 * sum_j / a - bi[ni] / b) * ln_term
        phis[ni] = math.exp(ln_phi)
    return phis


def bubble_pressure(T, x_liquid_mole, kij=None, P_init=None, tol=1e-6, max_iter=200):
    """Point de BULLE : a T et composition liquide x donnees, renvoie (P_bulle, y_vapeur).
    Iteration successive-substitution sur K_i = phi_i^L / phi_i^V, ajustement de P
    pour que Sum(y_i) = 1."""
    from CoolProp.CoolProp import PropsSI
    names = list(x_liquid_mole.keys())
    xs = list(x_liquid_mole.values())
    tot = sum(xs)
    x = {n: v / tot for n, v in zip(names, xs)}

    # estimation initiale : P = Sum x_i Psat_i (Raoult) ; y_i = x_i Psat_i / P
    Psat = {}
    for n in names:
        try:
            Psat[n] = PropsSI('P', 'T', T, 'Q', 1, _coolprop_name(n))
        except Exception:
            c = COMPONENTS[_resolve(n)]
            Psat[n] = c['Pc'] * 10 ** (7 / 3.0 * (1 + c['w']) * (1 - c['Tc'] / T))  # Lee-Kesler approx
    P = P_init or sum(x[n] * Psat[n] for n in names)
    y = {n: x[n] * Psat[n] / P for n in names}

    for _ in range(max_iter):
        phiL = fugacity_coefficients(P, T, x, 'liquid', kij)
        phiV = fugacity_coefficients(P, T, y, 'vapor', kij)
        K = {n: phiL[n] / phiV[n] for n in names}
        y_new = {n: K[n] * x[n] for n in names}
        S = sum(y_new.values())
        y = {n: v / S for n, v in y_new.items()}
        P *= S                      # si Sum(Kx)>1 -> augmenter P
        if abs(S - 1.0) < tol:
            break
    return P, y


def dew_pressure(T, y_vapor_mole, kij=None, P_init=None, tol=1e-6, max_iter=200):
    """Point de ROSEE : a T et composition vapeur y, renvoie (P_rosee, x_liquide)."""
    from CoolProp.CoolProp import PropsSI
    names = list(y_vapor_mole.keys())
    ys = list(y_vapor_mole.values())
    tot = sum(ys)
    y = {n: v / tot for n, v in zip(names, ys)}
    Psat = {}
    for n in names:
        try:
            Psat[n] = PropsSI('P', 'T', T, 'Q', 1, _coolprop_name(n))
        except Exception:
            c = COMPONENTS[_resolve(n)]
            Psat[n] = c['Pc'] * 10 ** (7 / 3.0 * (1 + c['w']) * (1 - c['Tc'] / T))
    P = P_init or 1.0 / sum(y[n] / Psat[n] for n in names)
    x = {n: y[n] * P / Psat[n] for n in names}
    for _ in range(max_iter):
        phiL = fugacity_coefficients(P, T, x, 'liquid', kij)
        phiV = fugacity_coefficients(P, T, y, 'vapor', kij)
        K = {n: phiL[n] / phiV[n] for n in names}
        x_new = {n: y[n] / K[n] for n in names}
        S = sum(x_new.values())
        x = {n: v / S for n, v in x_new.items()}
        P /= S                      # si Sum(y/K)>1 -> diminuer P
        if abs(S - 1.0) < tol:
            break
    return P, x


def temperature_from_mass_enthalpy(P, h_mass, composition_mole, phase='auto',
                                   kij=None, T_lo=150.0, T_hi=1500.0):
    """Inverse h(T) massique -> T (K) par bissection (h croissant en T)."""
    lo, hi = T_lo, T_hi
    for _ in range(80):
        mid = 0.5 * (lo + hi)
        if mixture_state(P, mid, composition_mole, phase, kij)['h'] < h_mass:
            lo = mid
        else:
            hi = mid
        if hi - lo < 1e-4:
            break
    return 0.5 * (lo + hi)
