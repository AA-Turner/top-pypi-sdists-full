# -*- coding: utf-8 -*-
"""Propriétés solaires d'un vitrage connu par ses seuls ``U`` et ``g``.

Modèle « Simple Window » d'EnergyPlus (d'après Arasteh, Kohler & Griffith,
2009), tel que décrit dans l'Engineering Reference 26.2, § 7.7.4. Il sert à
l'avant-projet, quand la fiche du vitrage ne donne que ``U`` et le facteur
solaire ``g``. Si le fabricant publie la transmission énergétique directe,
c'est elle qu'il faut saisir.

Le facteur solaire se découpe, à incidence normale, en

    g = transmission directe + chaleur du verre restituée à la pièce

(conséquence de l'éq. 7.147).

DOMAINE : ``U`` jusqu'à 7 W/m2.K. Pour la correction d'angle, seules les zones
de la figure 7.18 à courbe UNIQUE sont prises en charge ; les zones
interpolées lèvent :class:`NotImplementedError` (aucune approximation
silencieuse).
"""
import numpy as np

from ThermodynamicCycles.References import cite

CITATION_TRANSMISSION = cite(
    'energyplus_26_2_eng_ref', chapter='7', section='7.7.4.4, eq. 7.141-7.144',
    page='302')
CITATION_ANGLE = cite(
    'energyplus_26_2_eng_ref', chapter='7',
    section='7.7.4.7, eq. 7.150-7.151, figure 7.18', table='7.5',
    page='303-305')

#: Table 7.5 : coefficients (a, b, c, d, e) en puissances de cos(incidence).
_COURBES = {
    'A': (0.00, 3.36, -3.85, 1.49, 0.01),
    'D': (0.00, 2.85, -2.58, 0.40, 0.35),
    'E': (0.00, 1.51, 2.49, -5.87, 2.88),
    'J': (0.00, 0.08, 6.02, -8.84, 3.74),
}
#: Zones a courbe unique de la figure 7.18 :
#: (U min, U max, g min, g max, courbe).
_ZONES = (
    (0.0, 1.42, 0.45, 1.0, 'E'),       # zone 1
    (0.0, 1.42, 0.0, 0.35, 'J'),       # zone 3
    (1.70, 3.41, 0.55, 1.0, 'E'),      # zone 11
    (4.54, 7.0, 0.65, 1.0, 'A'),       # zone 24
    (4.54, 7.0, 0.0, 0.30, 'D'),       # zone 28
)


def _verifier(u_W_m2K, g):
    if not 0 < u_W_m2K <= 7.0:
        raise ValueError("vitrage : U hors du domaine ]0 ; 7] W/m2.K : %r"
                         % u_W_m2K)
    if not 0 < g < 1:
        raise ValueError("vitrage : g hors de ]0 ; 1[ : %r" % g)


def transmission_solaire_normale(u_W_m2K, g):
    """Transmission solaire directe à incidence normale (éq. 7.141 à 7.144,
    interpolation en ``U`` entre 3,4 et 4,5)."""
    _verifier(u_W_m2K, g)

    def haut():                                        # U > 4,5
        if g < 0.7206:
            return 0.939998 * g ** 2 + 0.20332 * g
        return 1.30415 * g - 0.30515

    def bas():                                         # U < 3,4
        if g <= 0.15:
            return 0.41040 * g
        return 0.085775 * g ** 2 + 0.963954 * g - 0.084958

    if u_W_m2K > 4.5:
        return haut()
    if u_W_m2K < 3.4:
        return bas()
    poids = (u_W_m2K - 3.4) / (4.5 - 3.4)
    return poids * haut() + (1 - poids) * bas()


def resistance_vitrage_nu(u_W_m2K):
    """Résistance du vitrage SANS ses échanges de surface, m2.K/W
    (éq. 7.134 à 7.138) : ``1/U`` moins les films d'hiver normalisés."""
    if not 0 < u_W_m2K <= 7.0:
        raise ValueError("vitrage : U hors du domaine ]0 ; 7] W/m2.K : %r"
                         % u_W_m2K)
    if u_W_m2K < 5.85:
        interieur = 1.0 / (0.359073 * np.log(u_W_m2K) + 6.949915)
    else:
        interieur = 1.0 / (1.788041 * u_W_m2K - 2.886625)
    exterieur = 1.0 / (0.025342 * u_W_m2K + 29.163853)
    return float(1.0 / u_W_m2K - interieur - exterieur)


def courbe_angulaire(u_W_m2K, g):
    """Lettre de la courbe (table 7.5) pour une zone à courbe unique."""
    _verifier(u_W_m2K, g)
    for u_min, u_max, g_min, g_max, courbe in _ZONES:
        if u_min <= u_W_m2K <= u_max and g_min <= g <= g_max:
            return courbe
    raise NotImplementedError(
        "vitrage U = %g, g = %g : zone interpolee de la figure 7.18, non prise "
        "en charge ; fournir la table d'angle du fabricant "
        "(Fenetre.modificateur_angle)" % (u_W_m2K, g))


def modificateur_angle_vitrage(u_W_m2K, g):
    """Table ``(angles_deg, facteurs)`` pour ``Fenetre.modificateur_angle``,
    tous les 10 degrés (éq. 7.151, bornée à [0 ; 1])."""
    a, b, c, d, e = _COURBES[courbe_angulaire(u_W_m2K, g)]
    angles = tuple(float(x) for x in range(0, 90, 10))
    mu = np.cos(np.radians(angles))
    facteurs = a + b * mu + c * mu ** 2 + d * mu ** 3 + e * mu ** 4
    return angles, tuple(float(x) for x in np.clip(facteurs, 0.0, 1.0))


def moyenne_hemispherique(modificateur):
    """Moyenne d'un modificateur d'angle pour un rayonnement isotrope :
    ``2 * integrale de f(t) cos t sin t dt`` de 0 à 90 degrés.
    ``modificateur`` : fonction de l'angle en degrés."""
    pas = 0.5
    angles = np.arange(pas / 2, 90.0, pas)
    t = np.radians(angles)
    poids = np.cos(t) * np.sin(t)
    return float(np.sum(modificateur(angles) * poids) / np.sum(poids))
