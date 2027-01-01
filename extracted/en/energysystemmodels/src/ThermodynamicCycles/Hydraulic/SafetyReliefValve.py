# -*- coding: utf-8 -*-
"""Soupape de sûreté existante : débit de décharge d'une section donnée (COMPORTEMENT).

La section nécessaire à un débit donné se calcule avec ``SafetyReliefValveDesign`` (mêmes équations).

    gaz, vapeur   W = A C K P1 Kb/13160 (M/(T Z))^0,5     C = 520 [k (2/(k+1))^((k+1)/(k-1))]^0,5
    vapeur d'eau  W = A K P1 Ksh Kn Kb/190,4              Kn = (0,02763 P1 - 1000)/(0,03324 P1 - 1061), P1 > 10 340 kPa
    liquide       Q = A Kw Kv (dP/G)^0,5/15,9             (soupape pilotée : 12,16)
    liquide       W = A K_liquid Kw Kv (2 rho dP)^0,5     si ``K_liquid`` est donné (coefficient certifié du constructeur)
    (W kg/h ; Q l/min ; A mm2 ; P1 kPa absolus = tarage + surpression + atmosphère ; T K ; dP kPa)

ÉCOULEMENT CRITIQUE : contre-pression absolue <= 55 % de P1, le débit n'en dépend pas (``choked`` vrai, Kb = 1). Au-delà,
Kb est lu table T7-1 (soupape classique ou pilotée). Soupape équilibrée : au-delà de 10 % du tarage, Kb et Kw viennent de la
courbe du constructeur et se saisissent.

ÉTAT D'ENTRÉE : ``Inlet`` porte la pression et l'enthalpie réelles pendant la décharge. Sous le tarage, la soupape est
fermée (débit nul). Entre le tarage et la pleine ouverture (+10 %, au moins 20,7 kPa), la levée est partielle et la source ne
donne pas de débit : refus. ``Outlet.F`` est le débit de décharge à pleine ouverture ; ``Inlet.F``, s'il est donné,
est le débit à évacuer et ne sert qu'à ``coverage``.

SOURCES (``references()``) : Crosby 1997, *Pressure Relief Valve Engineering Handbook* TP-V300, ch. 6 p. 6-3 à 6-10, ch. 7
p. 7-3 à 7-9, 7-26 et 7-30 (formules qu'il déclare conformes à ASME VIII et API RP 520, p. 5-1) ; Smith et Zappe 2004,
*Valve Selection Handbook*, ch. 7 p. 273 à 283 (éq. 7-15 du liquide, table 7-3). API 520 et ISO 4126 ne sont pas détenues.

VALIDATION (test/ThermodynamicCycles/Hydraulic/test_soupape_de_surete.py), Crosby 1997, calculé / publié
    p. 7-10 (gaz naturel, 0,503 in2, 245,7 psia) : 7 503 / 7 502 lb/h.
    Autres exemples (vapeur saturée, surchauffée, > 103 bar ; air ; gaz naturel ; liquides) : ``SafetyReliefValveDesign``.
    Contrôle indépendant par la tuyère isentropique en gaz réel (CoolProp) x 0,975 : air 17 bar -0,3 %, vapeur
    saturée 18 bar +2,3 %. En sous-critique, la table T7-1 donne pour l'air 0,85 à 80 % contre 0,818 par la tuyère (+4 %) :
    écart de la source, déclaré, non corrigé.

LIMITES
    * Mélange liquide-vapeur et liquide qui se vaporise à la contre-pression : refusés (Crosby p. 7-25 : pas de méthode unique).
    * Vapeur surchauffée sous 340 kPa absolus, contre-pression au-delà de 96 % de P1 : hors tables, refusés.
    * Entre la saturation et la première colonne de la table Ksh : interpolation depuis Ksh = 1 (choix ESM, non publié).
      Ksh = 0,852 à 12 760 kPa et 399 °C est repris tel qu'imprimé (voisins : 0,862).
    * Gaz : k du gaz parfait à 15,6 °C, Z de CoolProp ; un gaz dense proche du point critique n'est pas validé.
    * Kv (viscosité) : 1 si Re >= 100 000 ; en dessous il se lit figure F7-5 et se saisit.
    * Pertes de la tuyauterie d'entrée et de décharge, réaction et bruit : non calculés.
"""
import math

from ThermodynamicCycles.FluidPort.FluidPort import FluidPort, ThermoPropsSI
from ThermodynamicCycles.Hydraulic.fluid_regime import detect_regime
from ThermodynamicCycles.results_frame import build_df, clear_results, vider_si_refus

VALVE_TYPES = ('conventionnelle', 'equilibree', 'pilotee')
#: Rapport critique usuel, p. 7-3 : « Critical pressure is generally taken as 55% »
CRITICAL_RATIO = 0.55
#: Table T7-1, p. 7-3 : 100 Pb/P1 (absolus) -> Kb
KB_TABLE = ((55, 1.0), (60, 0.995), (62, 0.99), (64, 0.98), (66, 0.97), (68, 0.96), (70, 0.95), (72, 0.93), (74, 0.91),
            (76, 0.89), (78, 0.87), (80, 0.85), (82, 0.81), (84, 0.78), (86, 0.75), (88, 0.70), (90, 0.65), (92, 0.58),
            (94, 0.49), (96, 0.39))
#: Table T7-2, p. 7-8 : colonnes 400 à 1050 °F, puis (kPa absolus, 1000 Ksh calés à droite)
KSH_T_F = tuple(range(400, 1051, 50))
KSH_TABLE = (
    (340, 987, 957, 930, 905, 882, 861, 841, 823, 805, 789, 774, 759, 745, 732),
    (690, 998, 963, 935, 909, 885, 864, 843, 825, 807, 790, 775, 760, 746, 733),
    (1030, 984, 970, 940, 913, 888, 866, 846, 826, 808, 792, 776, 761, 747, 733),
    (1380, 979, 977, 945, 917, 892, 869, 848, 828, 810, 793, 777, 762, 748, 734),
    (1720, 972, 951, 921, 895, 871, 850, 830, 812, 794, 778, 763, 749, 735),
    (2070, 968, 957, 926, 898, 874, 852, 832, 813, 796, 780, 764, 750, 736),
    (2410, 968, 963, 930, 902, 877, 854, 834, 815, 797, 781, 765, 750, 736),
    (2760, 963, 935, 906, 880, 857, 836, 816, 798, 782, 766, 751, 737),
    (3100, 961, 940, 909, 883, 859, 838, 818, 800, 783, 767, 752, 738),
    (3450, 961, 946, 914, 886, 862, 840, 820, 801, 784, 768, 753, 739),
    (3790, 962, 952, 918, 889, 864, 842, 822, 803, 785, 769, 754, 740),
    (4140, 964, 958, 922, 892, 867, 844, 823, 804, 787, 770, 755, 740),
    (4480, 968, 958, 927, 896, 869, 846, 825, 806, 788, 771, 756, 741),
    (4830, 958, 931, 899, 872, 848, 827, 807, 789, 772, 757, 742),
    (5170, 958, 936, 903, 875, 850, 828, 809, 790, 774, 758, 743),
    (5520, 960, 942, 906, 878, 852, 830, 810, 792, 774, 759, 744),
    (5860, 962, 947, 910, 880, 855, 832, 812, 793, 776, 760, 744),
    (6210, 965, 953, 914, 883, 857, 834, 813, 794, 777, 760, 745),
    (6550, 969, 958, 918, 886, 860, 836, 815, 796, 778, 761, 746),
    (6900, 974, 959, 923, 890, 862, 838, 816, 797, 779, 762, 747),
    (7240, 960, 927, 893, 864, 840, 818, 798, 780, 763, 748),
    (7580, 962, 931, 896, 867, 842, 820, 800, 781, 764, 749),
    (7930, 964, 936, 899, 870, 844, 821, 801, 782, 765, 749),
    (8270, 966, 941, 903, 872, 846, 823, 802, 784, 766, 750),
    (8620, 969, 946, 906, 875, 848, 825, 804, 785, 767, 751),
    (8960, 973, 952, 910, 878, 850, 826, 805, 786, 768, 752),
    (9310, 977, 958, 914, 880, 852, 828, 807, 787, 769, 753),
    (9650, 982, 963, 918, 883, 854, 830, 808, 788, 770, 754),
    (10000, 987, 968, 922, 886, 857, 832, 809, 790, 771, 754),
    (10340, 993, 970, 926, 889, 859, 833, 811, 791, 772, 755),
    (10690, 972, 930, 892, 861, 835, 812, 792, 773, 756),
    (11030, 973, 934, 894, 863, 836, 813, 792, 774, 756),
    (11380, 973, 936, 895, 863, 836, 812, 791, 772, 755),
    (11720, 973, 938, 895, 863, 835, 811, 790, 771, 754),
    (12070, 974, 940, 896, 862, 835, 810, 789, 770, 752),
    (12410, 975, 942, 897, 862, 834, 810, 788, 768, 751),
    (12760, 976, 944, 897, 852, 833, 809, 787, 767, 749),
    (13100, 977, 946, 898, 862, 832, 807, 785, 766, 748),
    (13450, 979, 949, 898, 861, 832, 806, 784, 764, 746),
    (13790, 982, 952, 899, 861, 831, 805, 782, 762, 744),
    (14130, 985, 954, 899, 860, 830, 804, 781, 761, 742),
    (14480, 988, 956, 900, 860, 828, 802, 779, 759, 740),
    (14820, 956, 900, 859, 827, 801, 778, 757, 738),
    (15170, 955, 901, 859, 826, 799, 776, 755, 736),
    (15510, 954, 901, 858, 825, 797, 774, 753, 734),
    (15860, 953, 901, 857, 823, 795, 772, 751, 732),
    (16200, 952, 902, 856, 822, 794, 769, 748, 729),
    (16550, 952, 902, 855, 820, 791, 767, 746, 727),
    (16890, 951, 902, 854, 818, 789, 765, 743, 724),
    (17240, 951, 902, 852, 816, 787, 762, 740, 721),
    (17580, 951, 902, 851, 814, 784, 759, 738, 718),
    (17930, 951, 903, 849, 812, 782, 756, 735, 715),
    (18270, 952, 903, 848, 809, 779, 754, 731, 712),
    (18620, 952, 903, 846, 807, 776, 750, 728, 708),
    (18960, 953, 903, 844, 804, 773, 747, 724, 705),
    (19310, 956, 903, 842, 801, 769, 743, 721, 701),
    (19650, 959, 902, 839, 798, 766, 739, 717, 697),
    (20000, 963, 902, 836, 794, 762, 735, 713, 693),
    (20340, 902, 834, 790, 758, 731, 708, 688),
    (20690, 901, 831, 786, 753, 726, 704, 684))
#: Reynolds au-delà duquel Kv = 1 (figure F7-5, p. 7-7)
RE_INVISCID = 1.0e5
R_MOLAR = 8.314462618


class ReliefValveError(ValueError):
    """Donnée impossible ou cas que la source ne traite pas."""


# ------------------------------------------------------------------ équations publiées
def gas_coefficient(k):
    """C de l'éq. p. 7-9 (344 pour k = 1,27 ; 356 pour l'air)."""
    if not k > 1:
        raise ReliefValveError("rapport des chaleurs massiques k = %r : valeur > 1 exigée" % (k,))
    return 520.0 * math.sqrt(k * (2.0 / (k + 1.0)) ** ((k + 1.0) / (k - 1.0)))


def kb_conventional(ratio):
    """Kb selon la contre-pression rapportée à P1 (absolues), table T7-1 p. 7-3."""
    p = 100.0 * ratio
    if p <= KB_TABLE[0][0]:
        return 1.0
    for (a, ka), (b, kb) in zip(KB_TABLE, KB_TABLE[1:]):
        if p <= b:
            return ka + (kb - ka) * (p - a) / (b - a)
    raise ReliefValveError("contre-pression à %.0f %% de la pression de décharge : au-delà de 96 %%, hors table T7-1" % p)


def kn_factor(P1):
    """Kn de la vapeur à haute pression, p. 7-6 ; P1 en Pa absolus."""
    p = P1 / 1e3
    if p <= 10340.0:
        return 1.0
    if p > 22060.0:
        raise ReliefValveError("vapeur d'eau à %.0f kPa : au-delà de 22 060 kPa, hors du domaine de Kn" % p)
    return (0.02763 * p - 1000.0) / (0.03324 * p - 1061.0)


def _ksh_row(row, T1):
    values = [v / 1000.0 for v in row[1:]]
    temps = [(f - 32.0) / 1.8 + 273.15 for f in KSH_T_F[-len(values):]]
    T_sat = ThermoPropsSI('T', 'P', row[0] * 1e3, 'Q', 1, 'Water')
    if T1 <= T_sat:
        return 1.0
    if temps[0] > T_sat:
        temps, values = [T_sat] + temps, [1.0] + values
    for (a, ka), (b, kb) in zip(zip(temps, values), zip(temps[1:], values[1:])):
        if T1 <= b:
            return ka + (kb - ka) * (max(T1, a) - a) / (b - a)
    raise ReliefValveError("vapeur à %.0f °C : au-delà de 566 °C, hors table T7-2 (saisir Ksh)" % (T1 - 273.15))


def ksh_factor(P1, T1):
    """Ksh de la vapeur surchauffée, table T7-2 p. 7-8, interpolée ; P1 Pa absolus, T1 K."""
    p = P1 / 1e3
    if T1 <= ThermoPropsSI('T', 'P', P1, 'Q', 1, 'Water') + 0.01:
        return 1.0
    if not KSH_TABLE[0][0] <= p <= KSH_TABLE[-1][0]:
        raise ReliefValveError("vapeur surchauffée à %.0f kPa absolus : table T7-2 de 340 à 20 690 kPa (saisir Ksh)" % p)
    for lo, hi in zip(KSH_TABLE, KSH_TABLE[1:]):
        if p <= hi[0]:
            a, b = _ksh_row(lo, T1), _ksh_row(hi, T1)
            return a + (b - a) * (p - lo[0]) / (hi[0] - lo[0])


def gas_flux(P1, T1, k, M, Z, K, Kb):
    """Débit par mm2 (kg/s) d'un gaz, p. 6-3 ; P1 Pa absolus, T1 K, M g/mol."""
    return gas_coefficient(k) * K * P1 / 1e3 * Kb * math.sqrt(M / (T1 * Z)) / 13160.0 / 3600.0


def steam_flux(P1, K, Ksh, Kn, Kb):
    """Débit par mm2 (kg/s) de vapeur d'eau, formule de Napier p. 6-6."""
    return K * P1 / 1e3 * Ksh * Kn * Kb / 190.4 / 3600.0


def liquid_flux(dP, G, rho, Kw, Kv, pilot=False, K_liquid=None):
    """Débit par mm2 (kg/s) de liquide : p. 6-7 (ressort), p. 6-8 (pilotée), ou éq. 7-15 de Smith et Zappe si K_liquid."""
    if K_liquid is not None:
        return 1e-6 * K_liquid * Kw * Kv * math.sqrt(2.0 * rho * dP)
    return Kw * Kv * math.sqrt(dP / 1e3 / G) / (12.16 if pilot else 15.9) / 60000.0 * rho


def reynolds(W, rho, G, mu, A_mm2):
    """R de la p. 7-7 : 18800 Q G/(mu A^0,5), Q en l/min, mu en cP."""
    return 18800.0 * (W / rho * 60000.0) * G / (mu * 1e3 * math.sqrt(A_mm2))


# ------------------------------------------------------------------ aides communes aux deux classes
def check_positive(**values):
    for name, v in values.items():
        if v is None or not v > 0:
            raise ReliefValveError("%s : valeur > 0 exigée (reçu %r)" % (name, v))


def check_common(m):
    """Contrôle des champs communs ; rend la contre-pression manométrique totale (Pa)."""
    check_positive(P_set=m.P_set, P_atm=m.P_atm, K=m.K)
    for name in ('K_liquid', 'Kb', 'Kw', 'Kv', 'Ksh', 'k_gas', 'M_gas', 'Z', 'G_liquid', 'F_comb'):
        v = getattr(m, name)
        if v is not None:
            check_positive(**{name: v})
    for name in ('K', 'K_liquid', 'Kb', 'Kw', 'Kv', 'F_comb'):
        v = getattr(m, name)
        if v is not None and v > 1:
            raise ReliefValveError("%s = %g : un coefficient de décharge ou de réduction ne dépasse pas 1" % (name, v))
    if m.valve_type not in VALVE_TYPES:
        raise ReliefValveError("type de soupape %r : %s" % (m.valve_type, ', '.join(VALVE_TYPES)))
    for name in ('P_back_superimposed', 'P_back_built_up'):
        v = getattr(m, name)
        if v is None or not v >= 0:
            raise ReliefValveError("%s : valeur >= 0 exigée (reçu %r)" % (name, v))
    if m.valve_type == 'conventionnelle' and m.P_back_built_up > 0.10 * m.P_set * (1 + 1e-9):
        raise ReliefValveError("contre-pression créée par la décharge à %.0f %% du tarage : au-delà de 10 %%, une soupape "
                               "équilibrée ou pilotée est exigée (p. 7-3)" % (100 * m.P_back_built_up / m.P_set))
    return m.P_back_superimposed + m.P_back_built_up


def inlet_phase(m):
    """Phase à l'entrée : 'vapeur', 'gaz' ou 'liquide' ; refuse le diphasique."""
    p = m.Inlet
    if p.fluid is None or p.P is None or p.h is None:
        raise ReliefValveError("Inlet : fluide, pression et enthalpie exigés")
    r = detect_regime(p.fluid, p.P, p.h)
    if r.regime == 'two_phase' and r.quality < 0.9999:
        raise ReliefValveError("mélange liquide-vapeur à l'entrée (titre %.3f) : décharge diphasique non traitée (p. 7-25)"
                               % r.quality)
    if r.regime == 'liquid':
        return 'liquide'
    if r.regime == 'undetermined' and None in (m.k_gas, m.M_gas):
        raise ReliefValveError("phase non calculable (%s) : saisir k_gas et M_gas pour la traiter comme un gaz" % r.reason)
    return 'vapeur' if is_water(p.fluid) else 'gaz'


def is_water(fluid):
    return isinstance(fluid, str) and fluid.split('::')[-1].lower() in ('water', 'h2o')


def ideal_gas_k(fluid, T=288.71):
    """k du gaz parfait (Cp0 de CoolProp), à 60 °F par défaut."""
    cp = ThermoPropsSI('CP0MOLAR', 'T', T, 'P', 100.0, fluid)
    return cp / (cp - R_MOLAR)


def set_discharge(m, phase, P1, T1, h1, P_back, A_mm2=None):
    """Débit par mm2 (kg/s) à pleine ouverture ; pose les facteurs retenus sur ``m``. P_back manométrique."""
    P2 = P_back + m.P_atm
    if P2 >= P1:
        raise ReliefValveError("contre-pression %.0f kPa >= pression de décharge %.0f kPa (absolues)" % (P2 / 1e3, P1 / 1e3))
    fluid, share = m.Inlet.fluid, P_back / m.P_set
    m.phase, m.P_relief, m.T_relief = phase, P1, T1
    if phase == 'liquide':
        if isinstance(fluid, str) and not fluid.upper().startswith('INCOMP::') and detect_regime(fluid, P2, h1).regime != 'liquid':
            raise ReliefValveError("le liquide se vaporise à la contre-pression (%.0f kPa) : décharge diphasique non traitée "
                                   "(p. 7-25)" % (P2 / 1e3))
        rho_w = ThermoPropsSI('D', 'T', 294.26, 'P', 101325.0, 'Water')       # 70 °F, p. 7-7
        rho = m.G_liquid * rho_w if m.G_liquid else ThermoPropsSI('D', 'P', P1, 'H', h1, fluid)
        Kw = m.Kw
        if Kw is None:
            if m.valve_type == 'equilibree' and share > 0.10:
                raise ReliefValveError("soupape équilibrée, contre-pression à %.0f %% du tarage : lire Kw sur la courbe du "
                                       "constructeur (Crosby : figure F7-3) et le saisir" % (100 * share))
            Kw = 1.0
        Kv = 1.0 if m.Kv is None else m.Kv
        flux = m.F_comb * liquid_flux(P1 - P2, rho / rho_w, rho, Kw, Kv, m.valve_type == 'pilotee', m.K_liquid)
        m.Kb_used, m.choked = Kw, None
        if A_mm2 is not None and m.G_liquid is None:
            m.Re = reynolds(flux * A_mm2, rho, rho / rho_w, ThermoPropsSI('V', 'P', P1, 'H', h1, fluid), A_mm2)
        if m.Kv is None and A_mm2 is not None and not (m.Re or 0) >= RE_INVISCID:
            raise ReliefValveError("Kv à saisir : %s, Kv = 1 n'est acquis qu'à partir de Re = 100 000 (figure F7-5, p. 7-7)"
                                   % ("Re = %.0f" % m.Re if m.Re else "viscosité inconnue quand G_liquid est imposée"))
        return flux
    ratio = P2 / P1
    m.choked = ratio <= CRITICAL_RATIO
    m.Kb_used = m.Kb
    if m.Kb is None:
        if m.valve_type == 'equilibree' and share > 0.10:
            raise ReliefValveError("soupape équilibrée, contre-pression à %.0f %% du tarage : lire Kb sur la courbe du "
                                   "constructeur (Crosby : figure F7-2) et le saisir" % (100 * share))
        m.Kb_used = kb_conventional(ratio)
    if phase == 'vapeur':
        m.Kn = kn_factor(P1)
        m.Ksh_used = ksh_factor(P1, T1) if m.Ksh is None else m.Ksh
        return m.F_comb * steam_flux(P1, m.K, m.Ksh_used, m.Kn, m.Kb_used)
    M = m.M_gas if m.M_gas is not None else 1e3 * ThermoPropsSI('M', 'P', P1, 'T', T1, fluid)
    k = m.k_gas if m.k_gas is not None else ideal_gas_k(fluid)
    Z = m.Z if m.Z is not None else P1 * M / 1e3 / (ThermoPropsSI('D', 'P', P1, 'H', h1, fluid) * R_MOLAR * T1)
    m.C_used = gas_coefficient(k)
    return m.F_comb * gas_flux(P1, T1, k, M, Z, m.K, m.Kb_used)


def set_outlet(m, F, P_back):
    """Sortie isenthalpe à la contre-pression."""
    m.Outlet.fluid = m.Inlet.fluid
    m.Outlet.h, m.Outlet.F, m.Outlet.P = m.h_relief, F, P_back + m.P_atm
    m.T_out = ThermoPropsSI('T', 'P', m.Outlet.P, 'H', m.h_relief, m.Inlet.fluid)


class Object:
    INTERFACE = {
        'titre': 'Soupape de sûreté (existante)', 'entrees': ['Inlet'], 'sorties': ['Outlet'],
        'parametres': [
            {'k': 'A_mm2', 'l': 'Section effective de décharge', 'u': 'mm2', 'defaut': None},
            {'k': 'P_set', 'l': 'Pression de tarage (manométrique)', 'u': 'Pa', 'defaut': None},
            {'k': 'P_back_superimposed', 'l': 'Contre-pression permanente constante (manométrique)', 'u': 'Pa', 'defaut': 0.0},
            {'k': 'P_back_built_up', 'l': 'Contre-pression créée par la décharge (manométrique)', 'u': 'Pa', 'defaut': 0.0},
            {'k': 'P_atm', 'l': 'Pression atmosphérique', 'u': 'Pa', 'defaut': 101325.0},
            {'k': 'K', 'l': 'Coefficient de décharge (gaz, vapeur)', 'u': '', 'defaut': 0.975},
            {'k': 'K_liquid', 'l': 'Coefficient de décharge (liquide ; vide = formule Crosby)', 'u': '', 'defaut': None},
            {'k': 'F_comb', 'l': 'Facteur du disque de rupture en amont (1 = sans disque)', 'u': '', 'defaut': 1.0},
            {'k': 'Kb', 'l': 'Correction de contre-pression, gaz (vide = table)', 'u': '', 'defaut': None},
            {'k': 'Kw', 'l': 'Correction de contre-pression, liquide (vide = 1)', 'u': '', 'defaut': None},
            {'k': 'Kv', 'l': 'Correction de viscosité (vide = 1 si Re suffit)', 'u': '', 'defaut': None},
            {'k': 'Ksh', 'l': 'Correction de surchauffe (vide = table)', 'u': '', 'defaut': None},
            {'k': 'k_gas', 'l': 'Rapport des chaleurs massiques (vide = CoolProp)', 'u': '', 'defaut': None},
            {'k': 'M_gas', 'l': 'Masse molaire du gaz (vide = CoolProp)', 'u': 'g/mol', 'defaut': None},
            {'k': 'Z', 'l': 'Facteur de compressibilité (vide = CoolProp)', 'u': '', 'defaut': None},
            {'k': 'G_liquid', 'l': 'Densité du liquide (vide = CoolProp)', 'u': '', 'defaut': None}],
        'choix': [{'k': 'valve_type', 'l': 'Type de soupape', 'options': ['conventionnelle', 'equilibree', 'pilotee'],
                   'defaut': 'conventionnelle'}],
        'resultats': [
            {'k': 'capacity', 'l': 'Débit de décharge', 'u': 'kg/s'},
            {'k': 'coverage', 'l': 'Débit de décharge / débit à évacuer', 'u': ''},
            {'k': 'state', 'l': 'État de la soupape', 'u': ''},
            {'k': 'phase', 'l': 'Phase', 'u': ''},
            {'k': 'choked', 'l': 'Écoulement critique', 'u': ''},
            {'k': 'P_relief', 'l': 'Pression de décharge (absolue)', 'u': 'Pa'},
            {'k': 'T_relief', 'l': 'Température de décharge', 'u': 'K'},
            {'k': 'Kb_used', 'l': 'Correction de contre-pression retenue', 'u': ''},
            {'k': 'Ksh_used', 'l': 'Correction de surchauffe retenue', 'u': ''},
            {'k': 'Kn', 'l': 'Correction de haute pression (vapeur)', 'u': ''},
            {'k': 'C_used', 'l': 'Coefficient C du gaz', 'u': ''},
            {'k': 'Re', 'l': 'Nombre de Reynolds (liquide)', 'u': ''},
            {'k': 'T_out', 'l': 'Température après la soupape', 'u': 'K'}],
        'exemple_entrees': [{'fluide': 'Water', 'debit_kg_s': 2.7, 't_c': 210.0, 'p_bar': 18.06}]}

    def __init__(self):
        self.Timestamp = None
        self.Inlet, self.Outlet = FluidPort(), FluidPort()
        self.A_mm2 = self.P_set = None
        self.P_back_superimposed = self.P_back_built_up = 0.0
        self.P_atm = 101325.0
        self.K, self.F_comb = 0.975, 1.0
        self.K_liquid = self.Kb = self.Kw = self.Kv = self.Ksh = None
        self.k_gas = self.M_gas = self.Z = self.G_liquid = None
        self.valve_type = 'conventionnelle'
        clear_results(self)

    @vider_si_refus
    def calculate(self):
        clear_results(self)
        check_positive(A_mm2=self.A_mm2)
        P_back = check_common(self)
        phase = inlet_phase(self)
        P1, self.h_relief = self.Inlet.P, self.Inlet.h
        T1 = ThermoPropsSI('T', 'P', P1, 'H', self.h_relief, self.Inlet.fluid)
        opening = P1 - self.P_atm
        full = self.P_set + max(0.10 * self.P_set, 20.7e3)
        if opening < self.P_set * (1 - 1e-9):
            self.state, self.phase, self.capacity = 'fermée', phase, 0.0
            self.P_relief, self.T_relief = P1, T1
        elif opening < full - 500.0:                    # 0,5 kPa : arrondi de l'atmosphère (101 kPa dans la source)
            raise ReliefValveError(
                "entrée à %.0f kPa au-dessus de l'atmosphère, entre le tarage (%.0f) et la pleine ouverture (%.0f) : levée "
                "partielle, débit non donné par la source" % (opening / 1e3, self.P_set / 1e3, full / 1e3))
        else:
            self.state = 'ouverte'
            self.capacity = self.A_mm2 * set_discharge(self, phase, P1, T1, self.h_relief, P_back, self.A_mm2)
        if self.Inlet.F:
            self.coverage = self.capacity / self.Inlet.F
        set_outlet(self, self.capacity, P_back)
        self.df = build_df(self, {
            'État': self.state, 'Phase': self.phase, 'Débit de décharge (kg/h)': 3600 * self.capacity,
            'Écoulement critique': self.choked, 'Pression de décharge (kPa abs)': P1 / 1e3,
            'Contre-pression (kPa abs)': self.Outlet.P / 1e3, 'Correction de contre-pression': self.Kb_used,
            'Température après la soupape (°C)': self.T_out - 273.15})


def references():
    from ThermodynamicCycles.References import cite
    return [cite('crosby_tp_v300_1997', chapter='6 et 7', page='6-3 à 6-10, 7-3 à 7-10, 7-26, 7-30'),
            cite('smith_zappe_2004', chapter='7', page='273 à 283', note='éq. 7-1 à 7-18, table 7-3')]
