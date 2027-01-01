"""Séries de diamètres normalisés et vitesses recommandées (conduits circulaires).

Story 80-6 (Epic 80). Données de catalogue : elles se lisent, elles ne se
calculent pas. Chaque valeur porte sa source à côté d'elle.

Source des valeurs
------------------
MFA Ch2 « Distribution de l'air » (M. Pithoud, BTS FED 2 opt GCF, 2019/20) :
  - p.3, §1.3, figure « Dimensions des conduits circulaires » -> les deux séries ;
  - p.24, §2.3.1 « Méthode j constant et vitesse limite w » -> vitesses recommandées.

Recoupement indépendant (arithmétique, sans source externe) : la série principale
est la série de Renard **R10** (raison 10^0,1 = 1,2589) et la complémentaire la
série **R20** (raison 10^0,05 = 1,1220) prise sur les termes intercalaires.
14/14 conformes pour la principale, 12/13 pour la complémentaire.

Source normative NON DÉTENUE : NF EN 1506 « Ventilation des bâtiments — Conduits
aérauliques circulaires en tôle et accessoires — Dimensions ». Elle est déclarée
dans le registre des sources avec ``available=False`` : aucune valeur n'en est
tirée, et elle n'est PAS invoquée pour arbitrer l'écart 225/224 ci-dessous.

Périmètre
---------
Circulaire uniquement. Le cours indique (p.4) que les conduits rectangulaires et
oblongs sont « confectionnés à la demande » : il n'existe pas de série normalisée
pour eux, et il n'en est pas inventé.
"""

import bisect
import math

# Source : MFA Ch2, p.3, §1.3, figure « Dimensions des conduits circulaires ».
# Recoupement : série de Renard R10 (63,1 / 79,4 / 100,0 / 125,9 / 158,5 / 199,5 /
# 251,2 / 316,2 / 398,1 / 501,2 / 631,0 / 794,3 / 1000 / 1258,9) -> 14/14 conformes.
PRINCIPAL_SERIES_MM = (63, 80, 100, 125, 160, 200, 250, 315, 400, 500, 630, 800, 1000, 1250)

# Source : idem, même figure.
# Recoupement : série de Renard R20 -> 12/13 conformes.
# NOTE 225 : le terme R20 normal est 224 (200 x 1,1220 = 224,4). La figure détenue
# imprime 225, soit +0,45 % — écart ISOLÉ (tous les autres termes sont à moins de
# 0,3 %). La valeur est transcrite telle quelle : arbitrer 225 contre 224
# exigerait NF EN 1506, qui n'est pas détenue.
COMPLEMENTARY_SERIES_MM = (71, 90, 112, 140, 180, 225, 280, 355, 450, 560, 710, 900, 1120)

#: Écart documenté entre la valeur imprimée par la source et le terme R20 théorique.
R20_DIVERGENCE = {'printed_mm': 225, 'renard_r20_mm': 224, 'relative_gap': 0.0045}

_SERIES = {
    'principal': PRINCIPAL_SERIES_MM,
    'complementary': COMPLEMENTARY_SERIES_MM,
    'both': tuple(sorted(PRINCIPAL_SERIES_MM + COMPLEMENTARY_SERIES_MM)),
}


def standard_series(series='principal'):
    """Retourne la série demandée, en millimètres, triée.

    `series` vaut 'principal', 'complementary' ou 'both'. Une clé inconnue lève
    une ValueError : pas de repli silencieux sur la série principale.
    """
    try:
        return _SERIES[series]
    except KeyError:
        raise ValueError(
            "series inconnue : {0!r}. Valeurs admises : {1}".format(
                series, ', '.join(sorted(_SERIES))
            )
        )


def next_standard_diameter(d_m, series='principal'):
    """Premier diamètre normalisé **supérieur ou égal** à `d_m`.

    Entrée et sortie en **mètres**, comme le reste des modules Aeraulic ; les
    séries elles-mêmes sont exprimées en millimètres (unité de la source).

    Au-delà du dernier terme de la série, une ValueError est levée plutôt qu'un
    bornage : la série s'arrête, elle ne plafonne pas. Renvoyer 1250 mm pour un
    conduit de 1,4 m produirait un dimensionnement faux en silence.

    Source des séries : MFA Ch2, p.3, §1.3.
    """
    values = standard_series(series)

    # `not (d_m > 0)` et non `d_m <= 0` : NaN est faux dans les DEUX comparaisons.
    # Sans cela un NaN venu d'un calcul amont raté ressortirait en 63 mm — le plus
    # petit terme de la serie — sans le moindre signal.
    if d_m is None:
        raise ValueError('d_m doit être > 0')
    d_m = float(d_m)
    if not (d_m > 0) or math.isinf(d_m):
        raise ValueError('d_m doit être un nombre fini > 0 (recu : {0!r})'.format(d_m))

    d_mm = d_m * 1000.0
    # Marge de 1e-9 en relatif AVANT la recherche : un diametre CALCULE (d_iso =
    # sqrt(4*S/pi), qui est le cas d'usage de cette fonction) retombe couramment
    # a 1 ulp au-dessus du terme vise. Sans marge, 90 mm calcule devient 100 mm
    # (+11 % en diametre, +23 % en section) en silence. La marge est cent fois
    # plus fine que le dernier chiffre significatif d'un diametre en mm.
    index = bisect.bisect_left(values, d_mm * (1.0 - 1e-9))
    if index >= len(values):
        raise ValueError(
            "aucun diametre normalise >= {0:.1f} mm dans la serie {1!r} "
            "(dernier terme : {2} mm)".format(d_mm, series, values[-1])
        )
    return values[index] / 1000.0


# Source : MFA Ch2, p.24, §2.3.1 « Méthode j constant et vitesse limite w ».
# Vitesses en m/s : (mini, maxi) pour le conduit principal et pour le secondaire.
# INDICATIF, jamais bloquant (garde-fou n.2 de la story 80-6).
RECOMMENDED_VELOCITIES_M_S = {
    # Basse pression
    'individual_air_conditioning': {'main': (3.0, 5.0), 'branch': (2.0, 4.0)},
    'residential': {'main': (3.0, 6.0), 'branch': (2.0, 4.0)},
    'public': {'main': (5.0, 8.0), 'branch': (2.0, 4.0)},
    'industrial': {'main': (6.0, 12.0), 'branch': (3.0, 5.0)},
    # Moyenne pression (2 conduits / inducteurs)
    'medium_pressure': {'main': (10.0, 25.0), 'branch': (5.0, 15.0)},
}


def velocity_range(installation, duct_role='main'):
    """Bornes (mini, maxi) de vitesse recommandée, en m/s.

    `installation` : clé de RECOMMENDED_VELOCITIES_M_S.
    `duct_role` : 'main' (conduit principal) ou 'branch' (secondaire).

    Une clé inconnue lève une ValueError — c'est une erreur d'appel, pas une
    vitesse hors domaine.
    """
    try:
        roles = RECOMMENDED_VELOCITIES_M_S[installation]
    except KeyError:
        raise ValueError(
            "installation inconnue : {0!r}. Valeurs admises : {1}".format(
                installation, ', '.join(sorted(RECOMMENDED_VELOCITIES_M_S))
            )
        )
    try:
        return roles[duct_role]
    except KeyError:
        raise ValueError(
            "duct_role inconnu : {0!r}. Valeurs admises : {1}".format(
                duct_role, ', '.join(sorted(roles))
            )
        )


def velocity_status(velocity, installation, duct_role='main'):
    """Situe une vitesse par rapport au domaine recommandé — sans jamais bloquer.

    Retourne un dict ``{'velocity', 'min', 'max', 'in_range', 'position',
    'installation', 'duct_role', 'source'}`` où `position` vaut 'below',
    'within', 'above' ou 'unknown'.

    Aucune exception n'est levée sur la valeur de la vitesse, quelle qu'elle
    soit : le tableau du cours est une aide au dimensionnement, pas une
    exigence normative (garde-fou n.2 de la story 80-6). Ne pas bloquer ne veut
    pas dire valider : une vitesse NaN est rapportee 'unknown', jamais 'within'.

    Source : MFA Ch2, p.24, §2.3.1.
    """
    v_min, v_max = velocity_range(installation, duct_role)
    velocity = float(velocity)

    if math.isnan(velocity):
        position = 'unknown'
    elif velocity < v_min:
        position = 'below'
    elif velocity > v_max:
        position = 'above'
    else:
        position = 'within'

    return {
        'velocity': velocity,
        'min': v_min,
        'max': v_max,
        'in_range': position == 'within',
        'position': position,
        'installation': installation,
        'duct_role': duct_role,
        'source': "MFA Ch2 « Distribution de l'air » (2019/20), p.24, §2.3.1",
    }
