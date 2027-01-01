"""AgitatorDesign -- choix du mobile et de sa vitesse (DESIGN).

Besoin -> matériel, cuve à chicanes en régime turbulent :
  * vitesse qui dissipe une puissance, ou une puissance volumique, donnée ;
  * vitesse qui tient un temps de mélange ;
  * comparaison de mobiles à puissance égale : pompage Qp contre turbulence H* ;
  * extrapolation d'un pilote, à similitude géométrique ou à d/D modifié.
Le calcul d'un agitateur existant est dans ``Agitator``, dont les nombres de
puissance, les domaines et les limites s'appliquent ici.

SOURCES : Roustan, Pharamond et Line 2002, J 3 800 (tableaux 6, 7, 9 et 10) ;
plages de puissance volumique par application : Towler & Sinnott 2022,
Table 15.5 p. 524 (ordres de grandeur, l'ouvrage n'en fait pas une règle).
Aucun coefficient de sécurité moteur : pas de source, il reste à l'utilisateur.

VALIDATION (test/Reference/test_roustan_2002_agitation.py, 22/12/2026)
---------------------------------------------------------------------
  J 3 800 tableau 7 p. 17 : vitesses à 50 W, 23,8 / 24 ; 9,7 / 9,7 ; 4,9 / 4,9
  tr/s (calculé / publié).
  J 3 800 tableau 10 p. 21 : pilote de 1 m à 180 tr/min porté à l'échelle 4,
  sept colonnes : vitesses exactes ou à l'arrondi ; puissances à 0,3 % près.
  (sauf « Re constant » : 0,153 kW pour 0,15 publié, arrondi).
"""
import math

from ThermodynamicCycles.References import cite
from ThermodynamicCycles.Tank.Agitator import (G, _positif, donnees_mobile, reynolds, temps_melange,
                                               verifier_geometrie)

CITATION = cite('roustan_2002_j3800', chapter='5 à 7', page='17-21')
CITATION_PUISSANCE_VOLUMIQUE = cite('towler_sinnott_2022', table='15.5', page='524')

#: puissance volumique usuelle (W/m3), cuve à chicanes ; borne haute None = ouverte
PUISSANCE_VOLUMIQUE = {
    'melange': (40.0, 100.0),
    'reaction_homogene': (10.0, 30.0),
    'transfert_thermique': (30.0, 1000.0),
    'melange_liquide_liquide': (1000.0, 1500.0),
    'suspension': (1500.0, 2000.0),
    'absorption_gaz': (1500.0, 2000.0),
    'emulsion': (1500.0, 2000.0),
    'suspension_fine': (2000.0, None),
}

#: exposant de F = échelle, N2 = N1 F^a (similitude géométrique, régime turbulent ; J 3 800 § 7)
_ECHELLE = {'N': 0.0, 'Vp': -1.0, 'P/V': -2.0 / 3.0, 'Re': -2.0, 'Fr': -0.5}
#: exposant de R = d2/d1 à cuve inchangée, N2 = N1 R^a (J 3 800 tableau 6 p. 17)
_DIAMETRE = {'P/V': -5.0 / 3.0, 'Vp': -1.0, 'Qp': -3.0}


def _exposant(table, invariant):
    if invariant not in table:
        raise ValueError("grandeur conservée %r inconnue (admises : %s)." % (invariant, ', '.join(table)))
    return table[invariant]


def vitesse_pour_puissance(mobile, d, rho, P_W):
    """Vitesse (tr/s) à laquelle le mobile dissipe P_W, éq. 10. Turbulence à vérifier par l'appelant."""
    Np = donnees_mobile(mobile)['Np']
    return (_positif('P_W', P_W) / (Np * _positif('rho', rho) * _positif('d', d) ** 5)) ** (1.0 / 3.0)


def dimensionner(mobile, D, H, d_sur_D, rho, mu, P_W=None, P_V=None, temps_melange_s=None, degre=None):
    """Vitesse et grandeurs d'un mobile du catalogue pour UN besoin.

    Besoin : ``P_W`` (W), ``P_V`` (W/m3) ou ``temps_melange_s`` (s, avec
    ``degre`` facultatif). Rend un dictionnaire SI ; N en tr/s.
    """
    if sum(x is not None for x in (P_W, P_V, temps_melange_s)) != 1:
        raise ValueError("donner un seul besoin : P_W, P_V ou temps_melange_s.")
    D, H, rho, mu = (_positif(n, v) for n, v in (('D', D), ('H', H), ('rho', rho), ('mu', mu)))
    d = _positif('d_sur_D', d_sur_D) * D
    verifier_geometrie(d, D, H)
    m = donnees_mobile(mobile)
    V = math.pi / 4.0 * D * D * H
    if temps_melange_s is not None:
        # N tM est constant : la vitesse s'en déduit (Re contrôlé plus bas)
        N = temps_melange(mobile, 1.0, d, D, math.inf, degre) / _positif('temps_melange_s', temps_melange_s)
    else:
        N = vitesse_pour_puissance(mobile, d, rho, P_W if P_W is not None else _positif('P_V', P_V) * V)
    Re = reynolds(N, d, rho, mu)
    if Re <= 1e4:
        raise ValueError("Re = %.4g à %.3g tr/s : régime non turbulent, Np0 ne s'applique pas." % (Re, N))
    P = m['Np'] * rho * N ** 3 * d ** 5
    Qp = m['NQp'] * N * d ** 3
    Hth = P / (Qp * rho * G)
    return {'mobile': mobile, 'd_m': d, 'N_tr_s': N, 'N_tr_min': 60.0 * N, 'Re': Re, 'palier_incertain': Re < 1e5,
            'P_W': P, 'P_V_W_m3': P / V, 'couple_Nm': P / (2.0 * math.pi * N), 'Vp_m_s': math.pi * N * d,
            'Qp_m3_s': Qp, 'H_theorique_m': Hth, 'Qp_sur_H_m2_s': Qp / Hth}


def comparer_mobiles(candidats, D, H, rho, mu, P_W):
    """Candidats [(mobile, d/D), ...] à puissance égale, du plus pompant au plus turbulent (Qp/H*).

    Même puissance ne veut pas dire même effet : Qp/H* élevé favorise la
    circulation, faible la turbulence (J 3 800 § 5.4 et 5.6).
    """
    lignes = [dimensionner(m, D, H, r, rho, mu, P_W=P_W) for m, r in candidats]
    return sorted(lignes, key=lambda x: -x['Qp_sur_H_m2_s'])


def extrapoler(N, P_W, F, invariant, R_dD=1.0):
    """Pilote -> cuve F fois plus grande. Rend (N2, P2), régime turbulent.

    ``invariant`` : 'N', 'Vp', 'P/V', 'Re' ou 'Fr', à similitude géométrique.
    ``R_dD`` : rapport d/D final sur initial, appliqué ensuite à cuve et
    invariant conservés ('Vp' ou 'P/V' seulement, tableau 6).
    """
    N, P_W, F, R = (_positif(n, v) for n, v in (('N', N), ('P_W', P_W), ('F', F), ('R_dD', R_dD)))
    ratio = F ** _exposant(_ECHELLE, invariant)
    if R != 1.0:
        ratio *= R ** _exposant(_DIAMETRE, invariant)
    return N * ratio, P_W * ratio ** 3 * (F * R) ** 5


def changer_diametre(N, P_W, R, invariant):
    """Mobile R fois plus grand dans la MÊME cuve, 'P/V', 'Vp' ou 'Qp' conservé (tableau 6 p. 17)."""
    ratio = _positif('R', R) ** _exposant(_DIAMETRE, invariant)
    return _positif('N', N) * ratio, _positif('P_W', P_W) * ratio ** 3 * R ** 5
