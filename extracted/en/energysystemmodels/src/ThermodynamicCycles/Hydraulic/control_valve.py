"""control_valve -- Dimensionnement normalise des vannes de regulation.

Fonctions PURES (sans etat) reprenant la procedure ISA/IEC telle qu'elle est
publiee par Fisher, *Control Valve Handbook*, 2001, chapitre 5, et recoupee
avec l'ANSI/ISA-75.01.01-2002 (IEC 60534-2-1 Mod) et Crane TP-410 ed. 2009.

Ce module ne modifie aucun modele existant : il est additif. `GeneralValve`
s'en sert de maniere optionnelle et explicite (story 80-13).

LES TROIS COEFFICIENTS DE DEBIT NE SONT PAS INTERCHANGEABLES
------------------------------------------------------------
L'ANSI/ISA-75.01.01-2002 (p.13, Symbols) definit un symbole GENERIQUE `C`
-- *Flow coefficient (K_v, C_v)* -- dont l'unite est renvoyee a IEC 60534-1.
Autrement dit la norme IMPOSE de declarer laquelle des unites on emploie.
Fisher, ch.5 p.113, donne les relations :

    Kv = 0,865 . Cv                 (Kv : m3/h d'eau sous dp = 1 bar)
    Av = 2,40e-5 . Cv               (Av : unites SI, Q = Av.sqrt(dp/rho))

Consequence directe, verifiee : les constantes numeriques `N` DIFFERENT selon
l'unite du `C` auquel elles se rapportent. Fisher tabule N9 = 21,2 (t = 0 C,
m3/h, kPa) pour un C exprime en Cv ; l'ANSI/ISA emploie N9 = 2,46e1 a la meme
temperature pour un C exprime en Kv -- son Example 3 (p.64) ecrivant
explicitement le resultat << 72,2 m3/h *for K_v* >>. Les deux valeurs sont
CORRECTES ; leur rapport (1,1604) est 1/0,865 (1,1561) a 0,37 % pres, soit
l'arrondi a trois chiffres significatifs des deux tables.

    -> N_CONSTANTS est donc indexe PAR UNITE DU COEFFICIENT.
    -> Ne JAMAIS moyenner deux constantes N, ni en employer une sans avoir
       declare l'unite du C associe.

Sources
-------
- Fisher/Emerson, *Control Valve Handbook*, 2001, ch.5 p.112-119
  (equations, table des constantes N, exemple resolu liquide p.116-117).
- ANSI/ISA-75.01.01-2002 (IEC 60534-2-1 Mod), p.13 (symboles), p.17
  (eq. 9 a 14b, critere de blocage), p.64 (Example 3).
  ATTENTION : cet exemplaire est une image sans couche texte ; seules les
  pages 13, 17, 24 et 64 ont ete lues (par rendu graphique) et sont citables.
- Crane Co., TP-410 ed. 2009, Examples 7-27 et 7-28 (p.7-18 et 7-19).

Convention Python : toutes les fonctions sont pures et sans unite imposee --
c'est l'appelant qui choisit un jeu de constantes N coherent avec ses unites.
"""

import math

# --------------------------------------------------------------------------
# Conversions entre coefficients de debit
# Fisher, Control Valve Handbook, 2001, ch.5, p.113
# --------------------------------------------------------------------------

KV_PER_CV = 0.865
"""Kv = 0,865 . Cv -- Fisher, CVH 2001, ch.5, p.113."""

AV_PER_CV = 2.40e-5
"""Av = 2,40e-5 . Cv -- Fisher, CVH 2001, ch.5, p.113.

Coherent a 0,12 % pres avec la definition SI Q = Av.sqrt(dp/rho). La forme
SANS rho -- telle qu'imprimee par l'eq. (8) du ch.22 de l'ASHRAE Handbook
Fundamentals 2021 SI -- s'en ecarte de 97 % : c'est un erratum de l'ASHRAE,
confirme ici par une source independante et detenue (voir story 80-21a, qui
avait laisse le point ouvert).
"""


def cv_to_kv(cv):
    """Convertit un Cv (US) en Kv (SI). Fisher, CVH 2001, ch.5, p.113."""
    return KV_PER_CV * cv


def kv_to_cv(kv):
    """Convertit un Kv (SI) en Cv (US). Fisher, CVH 2001, ch.5, p.113."""
    return kv / KV_PER_CV


def cv_to_av(cv):
    """Convertit un Cv (US) en Av (SI). Fisher, CVH 2001, ch.5, p.113."""
    return AV_PER_CV * cv


# --------------------------------------------------------------------------
# Constantes numeriques N -- Fisher, CVH 2001, ch.5, p.112, table
# << Equation Constants >>, transcrite telle qu'imprimee.
#
# Le premier niveau est L'UNITE DU COEFFICIENT C, parce que la valeur de N en
# depend (voir l'en-tete du module). Le second niveau nomme les unites des
# grandeurs physiques.
# --------------------------------------------------------------------------

N_CONSTANTS = {
    'Cv': {
        # Fisher p.112. C exprime en Cv (usage nord-americain).
        'N1_m3h_kPa': 0.0865,
        'N1_m3h_bar': 0.865,
        'N1_gpm_psia': 1.00,
        'N2_mm': 0.00214,
        'N2_inch': 890.0,
        'N5_mm': 0.00241,
        'N5_inch': 1000.0,
        'N6_kgh_kPa': 2.73,
        'N6_kgh_bar': 27.3,
        'N6_lbh_psia': 63.3,
        'N7_m3h_kPa_0C': 3.94,
        'N7_m3h_bar_0C': 394.0,
        'N7_m3h_kPa_15p5C': 4.17,
        'N7_m3h_bar_15p5C': 417.0,
        'N8_kgh_kPa': 0.948,
        'N8_kgh_bar': 94.8,
        'N8_lbh_psia': 19.3,
        'N9_m3h_kPa_0C': 21.2,
        'N9_m3h_bar_0C': 2120.0,
        'N9_m3h_kPa_15p5C': 22.4,
        'N9_m3h_bar_15p5C': 2240.0,
    },
    'Kv': {
        # ANSI/ISA-75.01.01-2002, employee par l'Example 3 p.64.
        # C exprime en Kv. Seule N9 a 0 C est reprise ici ; les autres sont
        # dans la Table 1 de la norme, p. 25 (N6 = 31,6 en kg/h, bar, kg/m3 :
        # PressureReducingValve.N6_KV_BAR).
        'N9_m3h_kPa_0C': 24.6,
    },
}

_N_SOURCES = {
    'Cv': "Fisher, Control Valve Handbook, 2001, ch.5, p.112, table Equation Constants",
    'Kv': "ANSI/ISA-75.01.01-2002, Example 3, p.64 (valeur employee ; Table 1 p.25)",
}


class UnknownConstantError(KeyError):
    """Constante N inconnue, ou unite de coefficient non declaree."""


class OutOfRangeError(ValueError):
    """Point de fonctionnement hors du domaine de validite d'une equation.

    Herite de ValueError pour ne pas casser un appelant qui l'attrapait deja,
    mais nomme la cause PHYSIQUE au lieu de laisser remonter un
    << math domain error >> de math.sqrt.
    """


def n_constant(name, coefficient_unit):
    """Rend une constante numerique N pour une unite de coefficient donnee.

    `coefficient_unit` vaut 'Cv' ou 'Kv' et n'a PAS de valeur par defaut :
    la meme constante prend des valeurs differentes selon l'unite du C, et
    laisser ce choix implicite est precisement le defaut que la story 80-13
    corrige. Une constante absente leve plutot que de retomber en silence.
    """
    if coefficient_unit not in N_CONSTANTS:
        raise UnknownConstantError(
            "unite de coefficient inconnue : %r (attendu 'Cv' ou 'Kv')"
            % (coefficient_unit,))
    table = N_CONSTANTS[coefficient_unit]
    if name not in table:
        raise UnknownConstantError(
            "constante %r absente de la table %r. Disponibles : %s"
            % (name, coefficient_unit, ', '.join(sorted(table))))
    return table[name]


def n_constant_source(coefficient_unit):
    """Rend la citation de la table de constantes employee."""
    if coefficient_unit not in _N_SOURCES:
        raise UnknownConstantError(
            "unite de coefficient inconnue : %r" % (coefficient_unit,))
    return _N_SOURCES[coefficient_unit]


# --------------------------------------------------------------------------
# Raccords attenants -- Fisher, CVH 2001, ch.5, p.113-114
# --------------------------------------------------------------------------

def inlet_reducer_k(d, D):
    """K1 d'un reducteur concentrique court en amont.

    K1 = 0,5 . (1 - d^2/D^2)^2   -- Fisher, CVH 2001, ch.5, p.113.
    `d` : diametre nominal de la vanne ; `D` : diametre INTERIEUR de la
    tuyauterie. Les deux dans la meme unite.
    """
    return 0.5 * (1.0 - (d ** 2) / (D ** 2)) ** 2


def outlet_reducer_k(d, D):
    """K2 d'un divergent concentrique court en aval.

    K2 = 1,0 . (1 - d^2/D^2)^2   -- Fisher, CVH 2001, ch.5, p.114.
    """
    return 1.0 * (1.0 - (d ** 2) / (D ** 2)) ** 2


def identical_reducers_k(d, D):
    """K1 + K2 pour une vanne montee entre deux reducteurs identiques.

    K1 + K2 = 1,5 . (1 - d^2/D^2)^2   -- Fisher, CVH 2001, ch.5, p.114.
    """
    return 1.5 * (1.0 - (d ** 2) / (D ** 2)) ** 2


def bernoulli_k(d, D):
    """Coefficient de Bernoulli KB = 1 - (d/D)^4.

    Fisher, CVH 2001, ch.5, p.113. N'intervient QUE si les diametres amont et
    aval different : sinon KB1 = KB2 et ils s'annulent dans la somme.
    """
    return 1.0 - (d / D) ** 4


def fp_factor(sum_k, cv, d, n2):
    """Facteur de geometrie de tuyauterie Fp.

    Fp = 1 / sqrt( 1 + (sum_K / N2) . (Cv/d^2)^2 )
    Fisher, CVH 2001, ch.5, p.113.

    `sum_k` : somme algebrique K1 + K2 + KB1 - KB2 des raccords attenants.
    `cv`    : coefficient de debit de la vanne supposee, EN Cv.
    `d`     : diametre nominal de la vanne.
    `n2`    : constante N2 coherente avec l'unite de `d` (890 pour des pouces,
              0,00214 pour des millimetres -- voir N_CONSTANTS['Cv']).

    ATTENTION : `d` est le diametre NOMINAL de la vanne, tandis que le `D` des
    fonctions de raccords est l'ALESAGE REEL de la tuyauterie. Crane emploie
    ainsi 4,026 pouces pour un tube 4 pouces schedule 40 (Example 7-28) : les
    confondre fausse sum_K, donc Fp et FLP.
    """
    return 1.0 / math.sqrt(1.0 + (sum_k / n2) * (cv / d ** 2) ** 2)


# --------------------------------------------------------------------------
# Liquides : cavitation et ecoulement bloque
# Fisher, CVH 2001, ch.5, p.114-115
# --------------------------------------------------------------------------

def ff_factor(pv, pc):
    """Rapport critique des pressions du liquide FF.

    FF = 0,96 - 0,28 . sqrt(pv/pc)   -- Fisher, CVH 2001, ch.5, p.114.
    `pv` : pression de vapeur absolue a la temperature d'entree.
    `pc` : pression critique absolue du fluide. Meme unite.
    """
    if not 0 <= pv <= pc or not pc > 0:          # VB49
        raise ValueError("ff_factor : 0 <= pv <= pc attendu, recu pv = %r et pc = %r ; au-dela "
                         "du point critique il n'y a plus de liquide" % (pv, pc))
    return 0.96 - 0.28 * math.sqrt(pv / pc)


def flp_factor(fl, sum_k1, cv, d, n2):
    """Facteur combine FLP -- recuperation de pression AVEC raccords.

    FLP = FL / sqrt( 1 + FL^2 . (sum_K1 / N2) . (Cv/d^2)^2 )
    Fisher, CVH 2001, ch.5, p.114.

    `sum_k1` = K1 + KB1, c'est-a-dire les raccords AMONT seuls.
    """
    return fl / math.sqrt(1.0 + fl ** 2 * (sum_k1 / n2) * (cv / d ** 2) ** 2)


def q_max_liquid(cv, p1, pv, pc, gf, n1=1.0, fl=None, flp=None, fp=None):
    """Debit maximal (bloque) d'un liquide.

    Sans raccords :  q_max = N1 . FL      . Cv . sqrt((p1 - FF.pv)/Gf)
    Avec raccords :  q_max = N1 . FLP/Fp  . Cv . sqrt((p1 - FF.pv)/Gf)
    Fisher, CVH 2001, ch.5, p.114.

    Fournir SOIT `fl` (sans raccords), SOIT le couple `flp`/`fp`.
    """
    ff = ff_factor(pv, pc)
    if flp is not None:
        if fp is None:
            raise ValueError("flp fourni sans fp : les deux vont ensemble")
        recovery = flp / fp
    elif fl is not None:
        recovery = fl
    else:
        raise ValueError("fournir fl, ou le couple flp/fp")
    head = (p1 - ff * pv) / gf
    if head <= 0.0:
        # p1 <= FF.pv : l'entree de la vanne est deja sous la pression de
        # vapeur du fluide. L'equation de Fisher (CVH 2001, ch.5, p.114) n'a
        # plus de sens dans ce domaine. Sans ce controle, math.sqrt leve un
        # << math domain error >> qui ne dit rien de la cause physique.
        raise OutOfRangeError(
            "p1 (%r) n'excede pas FF.pv (%r) : hors du domaine de l'equation "
            "de debit bloque. La vanne est deja entierement en vapeur."
            % (p1, ff * pv))
    return n1 * recovery * cv * math.sqrt(head)


def dp_max_liquid(p1, pv, pc, fl=None, flp=None, fp=None):
    """Perte de charge maximale admissible avant blocage.

    Sans raccords :  dp_max = FL^2        . (p1 - FF.pv)
    Avec raccords :  dp_max = (FLP/Fp)^2  . (p1 - FF.pv)
    Fisher, CVH 2001, ch.5, p.114-115.
    """
    ff = ff_factor(pv, pc)
    if flp is not None:
        if fp is None:
            raise ValueError("flp fourni sans fp : les deux vont ensemble")
        recovery = flp / fp
    elif fl is not None:
        recovery = fl
    else:
        raise ValueError("fournir fl, ou le couple flp/fp")
    return recovery ** 2 * (p1 - ff * pv)


def cavitation_state(dp, dp_max, p2, pv):
    """Qualifie l'etat d'un liquide dans la vanne.

    Rend 'aucune' si l'ecoulement n'est pas bloque (dp < dp_max).
    Une fois le blocage etabli, Fisher (CVH 2001, ch.5, p.115) distingue :
      - 'flashing'   si la pression de SORTIE est INFERIEURE a la pression de
                     vapeur (le liquide reste vaporise en aval) ;
      - 'cavitation' si elle lui est SUPERIEURE (les bulles reimplosent).
    """
    if dp < dp_max:
        return 'aucune'
    return 'flashing' if p2 < pv else 'cavitation'


# --------------------------------------------------------------------------
# Fluides compressibles
# Fisher, CVH 2001, ch.5, p.118-119 ; ANSI/ISA-75.01.01-2002, p.17
# --------------------------------------------------------------------------

Y_FLOOR = 2.0 / 3.0
"""Plancher du facteur d'expansion Y.

Y ne peut jamais descendre sous 0,667 : en substituant x = Fk.xT dans
Y = 1 - x/(3.Fk.xT) on obtient exactement 1 - 1/3. C'est le critere de
blocage vu du cote du facteur d'expansion. Fisher CVH 2001 p.119 ;
ANSI/ISA-75.01.01-2002 p.17 (le facteur 0,667 des eq. 12 a 14b).
"""


def fk_factor(k):
    """Facteur de rapport des chaleurs specifiques Fk = k/1,4.

    Fisher, CVH 2001, ch.5, p.119. Note comme F_gamma par l'ANSI/ISA (p.13).
    """
    return k / 1.4


def is_choked(x, fk, xt):
    """Vrai si l'ecoulement compressible est bloque.

    Critere : x >= Fk . xT   (ou Fk . xTP en presence de raccords).
    ANSI/ISA-75.01.01-2002, p.17 ; Fisher, CVH 2001, ch.5, p.119.
    """
    return x >= fk * xt


def expansion_factor_y(x, fk, xt):
    """Facteur d'expansion Y = 1 - x / (3.Fk.xT), borne a 0,667.

    Fisher, CVH 2001, ch.5, p.119. Le bornage n'est pas une precaution
    numerique mais la regle enoncee par la source : << Values of x greater
    than the product of either FkxT or FkxTP must never be substituted in the
    expression for Y >>. Un x superieur est donc ECRETE au point critique.
    """
    x_eff = min(x, fk * xt)
    return 1.0 - x_eff / (3.0 * fk * xt)


def c_compressible_molar(q, n9, fp, p1, y, m, t1, z, x):
    """Coefficient de debit C d'un gaz, masse molaire connue.

    C = q / (N9 . Fp . p1 . Y) . sqrt(M . T1 . Z / x)
    Fisher, CVH 2001, ch.5, p.119 (eq. en Cv) ;
    ANSI/ISA-75.01.01-2002, p.17 eq. 11 (eq. en C generique).

    L'UNITE DU RESULTAT est celle de la constante `n9` fournie : passer
    N_CONSTANTS['Cv']['N9_m3h_kPa_0C'] rend un Cv, passer
    N_CONSTANTS['Kv']['N9_m3h_kPa_0C'] rend un Kv. C'est exactement la
    distinction que l'ANSI/ISA marque en ecrivant << 72,2 m3/h for K_v >>.
    """
    return q / (n9 * fp * p1 * y) * math.sqrt(m * t1 * z / x)
