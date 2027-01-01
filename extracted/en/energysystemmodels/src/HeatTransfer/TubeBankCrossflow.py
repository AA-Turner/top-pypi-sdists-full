# -*- coding: utf-8 -*-
"""Echange de chaleur d'un faisceau de tubes lisses en courant croise.

SOURCE : A. Zukauskas, *Heat transfer from tubes in crossflow*, Advances in
Heat Transfer 8 (1972) 93-160 (`zukauskas_1972`), Section VI.B, p. 142-147 :

    Nu_f = c Re_f^m Pr_f^0,36 (Pr_f / Pr_w)^0,25        (eq. 36)

proprietes a la temperature moyenne du fluide (f) et de paroi (w), Re et Nu
rapportes au diametre du tube et a la vitesse dans la section libre minimale
(eq. 7). Tube d'un rang INTERIEUR ; a = s1/D (pas transversal), b = s2/D (pas
longitudinal).

=========================  ===================  ==============================
regime (Re_f)              en ligne             quinconce
=========================  ===================  ==============================
10 - 100 (eq. 38)          c = 0,8, m = 0,4     c = 0,9, m = 0,4
1e3 - 2e5 (eq. 39-41)      0,27 Re^0,63         0,35 (a/b)^0,2 Re^0,60 (a/b<2)
                                                0,40 Re^0,60          (a/b>=2)
2e5 - 2e6 (eq. 42-43)      0,021 Re^0,84        0,022 Re^0,84
=========================  ===================  ==============================

L'eq. (44) (gaz, Pr = 0,7 : 0,019 Re^0,84) est l'eq. (43) evaluee a Pr = 0,7
(0,022 x 0,7^0,36 = 0,0193) : elle n'est pas codee a part.

Correction des premiers rangs (eq. 49, Fig. 65 du meme article) : DELEGUEE a
``ht.conv_tube_bank.Zukauskas_tube_row_correction``, numerisee sur cette figure
(reference [1] de ``ht``).

POURQUOI LA CORRELATION N'EST PAS DELEGUEE A ``ht`` (mesure du 2026-12-01,
``ht`` 1.2.0) : ``ht.conv_tube_bank.Nu_Zukauskas_Bejan`` (i) DEVINE la
disposition par le rapport des pas -- un quinconce a pas carre (a = b) y est
calcule comme un faisceau en ligne ; (ii) prend m = 0,05 au lieu de 0,5 pour
un faisceau en ligne a 100 < Re < 1000 (sa propre docstring ecrit 0,5) ;
(iii) n'applique ni le plafond c = 0,40 de l'eq. (41) ni les coefficients
critiques de 1972 (0,033 Re^0,8 / 0,031 Re^0,8 (a/b)^0,2, d'une edition
posterieure). Verrouille par ``test/HeatTransfer/test_faisceau_zukauskas_1972.py``.

REFUSES (exceptions nommees, jamais d'approximation) : disposition non
precisee ; 100 < Re < 1000 (l'article ne donne aucune formule) ; faisceau en
ligne a a/b < 0,7 en regime mixte (« experimental heat transfer measurements
are much lower than those calculated according to Eq. (39) », p. 144) ; Re ou
Pr hors du domaine des 49 faisceaux (Re 10 a 2e6 ; Pr 0,7 a 500, p. 147).

VALIDATION (test/HeatTransfer/test_faisceau_zukauskas_1972.py, 2026-12-01)
-----------------------------------------------------------------------
* Zukauskas 1972 (`zukauskas_1972`) : eq. 38 (p. 142), 39-41 (p. 144),
  42-43 (p. 146-147) reproduites exactement ; eq. 44 (gaz) retrouvee comme
  eq. 43 a Pr = 0,7 a 2 % ; raccord eq. 40 / 41 a a/b = 2 a 0,5 % ;
* correction des premiers rangs (Fig. 65, p. 156) via ``ht`` : Nu(1 rang) <
  Nu(rang interieur), egal a 20 rangs ;
* defauts de ``ht.Nu_Zukauskas_Bejan`` (1.2.0) verrouilles par test.

VALIDATION (test/Reference/test_vb178_faisceau_tubes_cengel.py, 25/12/2026, VB178)
----------------------------------------------------------------------------------
Y. A. Çengel et A. J. Ghajar, Heat and Mass Transfer, 5e éd. SI, McGraw-Hill, 2015, Example 7-7
p. 451-452 (``cengel_2015``) : air à 20 °C et 4,5 m/s sur un faisceau EN LIGNE de tubes de 1,5 cm à
120 °C, pas SL = ST = 5 cm, 6 rangs de 10 tubes, Re = 5 086, propriétés de l'air du livre (60 °C) :
Nu d'un rang intérieur 52,12 pour 52,1 ; correction de 6 rangs 0,9465 (``ht``, figure 65 de Zukauskas)
pour 0,945 (Table 7-3 du livre) ; Nu 49,33 pour 49,3 ; h 92,35 W/m2.K pour 92,2 (+0,16 %) ; sortie de
l'air 29,13 °C pour 29,11 et 2,490e4 W par mètre de tube pour 2,49e4. Tolérances : 1e-3 sur Nu, 2e-3 sur
la correction et sur h, 3e-3 sur la puissance. NON REJOUÉ : la perte de charge de l'exemple (21 Pa,
f lu sur la Fig. 7-27a), que le module ne calcule pas.
"""
from __future__ import annotations

from ht.conv_tube_bank import Zukauskas_tube_row_correction

from ThermodynamicCycles.References import cite

CITATION = cite('zukauskas_1972', page='142-147')
CITATION_RANGS = cite('zukauskas_1972', page='156')

ARRANGEMENTS = ('inline', 'staggered')


class TubeBankRangeError(ValueError):
    """Etat ou geometrie que l'article ne couvre pas."""


def _coefficients(Re, arrangement, a, b):
    if 10.0 <= Re <= 100.0:
        return (0.8 if arrangement == 'inline' else 0.9), 0.4, 1.0
    if 100.0 < Re < 1.0e3:
        raise TubeBankRangeError(
            "faisceau : 100 < Re = %.4g < 1000 -- Zukauskas (1972) ne donne "
            "pas de formule entre l'eq. 38 et le regime mixte" % Re)
    if 1.0e3 <= Re <= 2.0e5:
        if arrangement == 'inline':
            if a / b < 0.7:
                raise TubeBankRangeError(
                    "faisceau en ligne a/b = %.3g < 0,7 : l'eq. 39 surestime "
                    "l'echange (Zukauskas 1972, p. 144)" % (a / b))
            return 0.27, 0.63, 1.0
        if a / b < 2.0:
            return 0.35, 0.60, (a / b) ** 0.2
        return 0.40, 0.60, 1.0
    if 2.0e5 < Re <= 2.0e6:
        return (0.021 if arrangement == 'inline' else 0.022), 0.84, 1.0
    raise TubeBankRangeError(
        "faisceau : Re = %.4g hors du domaine 10 a 2e6 (Zukauskas 1972, p. 147)"
        % Re)


def nusselt(Re, Pr, arrangement, a, b, Pr_wall=None, rows=None):
    """Nusselt moyen d'un faisceau de tubes en courant croise.

    ``arrangement`` : 'inline' ou 'staggered' (OBLIGATOIRE, jamais devine) ;
    ``a``, ``b`` : pas transversal et longitudinal rapportes au diametre ;
    ``Pr_wall`` : Pr a la paroi (``None`` -> facteur (Pr/Pr_w)^0,25 = 1, cas
    d'un gaz ou d'un faible ecart de temperature, declare) ; ``rows`` : nombre
    de rangs (``None`` ou >= 20 -> rang interieur, sans correction).
    """
    if arrangement not in ARRANGEMENTS:
        raise TubeBankRangeError(
            "faisceau : disposition %r ; preciser 'inline' ou 'staggered' "
            "(la deviner par les pas est l'erreur de ht)" % (arrangement,))
    if a <= 1.0 or b <= 0.0:
        raise TubeBankRangeError("faisceau : pas relatifs a > 1 et b > 0 requis")
    if not 0.7 <= Pr <= 500.0:
        raise TubeBankRangeError(
            "faisceau : Pr = %.4g hors du domaine 0,7 a 500 (p. 147)" % Pr)
    c, m, f = _coefficients(float(Re), arrangement, float(a), float(b))
    Nu = c * f * Re ** m * Pr ** 0.36
    if Pr_wall is not None:
        Nu *= (Pr / Pr_wall) ** 0.25
    if rows is not None and rows < 20:
        Nu *= Zukauskas_tube_row_correction(
            int(rows), staggered=(arrangement == 'staggered'), Re=Re)
    return Nu


def heat_transfer_coefficient(Re, Pr, k, D, arrangement, a, b, Pr_wall=None,
                              rows=None):
    """h = Nu k / D (W/m2.K), k conductivite du fluide (W/m.K), D diametre (m)."""
    if k <= 0 or D <= 0:
        raise ValueError("faisceau : conductivite et diametre > 0 requis")
    return nusselt(Re, Pr, arrangement, a, b, Pr_wall, rows) * k / D
