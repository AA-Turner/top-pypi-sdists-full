# -*- coding: utf-8 -*-
"""Échangeur à plaques à chevrons : frottement et perte de charge, Martin (1996).

SOURCE : H. Martin, « A theoretical approach to predict the performance of
chevron-type plate heat exchangers », Chem. Eng. Process. 35 (1996) 301-310
(``martin_1996``).

Le canal entre deux plaques est vu comme deux écoulements en parallèle : l'un
suit les sillons obliques (fraction cos φ), l'autre est ondulé et longitudinal
(fraction 1 - cos φ). φ est compté depuis la direction de l'écoulement :

* ξ = 2 Δp d_h / (ρ u² L_p) (éq. 1) ; c'est 4 fois le facteur de Fanning ;
* d_h = 4 â / Φ (éq. 2), avec 2â le pas entre plaques et Φ le rapport de la
  surface développée à la surface projetée ;
* ξ0 = 64/Re, ou (1,8 lg Re - 1,5)^-2 à partir de Re = 2 000 (éq. 6 à 8) ;
* ξ1,0 = 597/Re + 3,85, ou 39/Re^0,289 à partir de Re = 2 000 (éq. 9 et 10) ;
* ξ1 = a ξ1,0 ;
* 1/√ξ = cos φ / √(b tan φ + c sin φ + ξ0/cos φ) + (1 - cos φ)/√ξ1 (éq. 18).

Jeu standard (a, b, c) = (3,8 ; 0,18 ; 0,36), légende de la figure 3. Il dépend
du motif réel : les mesures de sept auteurs se placent entre la moitié et le
double de la courbe. Pour une plaque de catalogue, prendre le jeu du
constructeur.

Les équations sont calculées par ``HeatTransfer.PlateVDI.friction_terms`` (VDI
Heat Atlas N6, même auteur), qui donne aussi le Nusselt et UA.

CORRIGÉ le 10/12/2026 (VB53) : le module rendait √ξ au lieu de ξ, avec des lois
ξ0 et ξ1 absentes de l'article. À Re = 2 000 et 60° : 0,32 au lieu de 1,98.

VALIDATION (test/ThermodynamicCycles/HEX/test_plate_heat_exchanger.py)
---------------------------------------------------------------------
* Mesures de Heavner et al. (1993), tableau 1 et valeurs corrigées de la note
  ajoutée, p. 305 : ξ = 4 K/Re^n à 23, 34, 45, 56,5 et 67,5°, pour
  Re de 1 000 à 10 000. Jeu standard : -41 à +8 % (bande de l'article : -50 à
  +100 %). Jeu (1,6 ; 0,40 ; 0,36) de la figure 4 : -23 à +37 %.
* Figure 3 p. 304 : ξ croît avec φ. Entre 0 et 80°, l'article annonce un
  facteur 300 environ ; le modèle donne 259 juste sous Re = 2 000 et 173 à
  Re = 2 000, car ξ0 saute à la transition.
"""

from __future__ import annotations

import math

from HeatTransfer.PlateVDI import friction_terms
from ThermodynamicCycles.References import cite

CITATION_MARTIN = cite(
    'martin_1996', page='p. 302-305',
    note="eq. (1)-(10) et (18) : facteur de frottement des plaques a chevrons ; "
         "jeu standard (a, b, c) = (3,8 ; 0,18 ; 0,36)")

#: Jeu standard de constantes de corrugation (Martin 1996, fig. 3 p. 304).
A_STANDARD = 3.8
B_STANDARD = 0.18
C_STANDARD = 0.36

#: Loi turbulente ξ1,0 = K / Re^n (Martin 1996, éq. 10 p. 303, d'après Focke).
K_LONGITUDINAL = 39.0
N_LONGITUDINAL = 0.289

#: Angles ajustés par l'article (p. 304) ; le modèle ne décrit pas la baisse
#: mesurée à 90 degrés.
PHI_MIN = 0.0
PHI_MAX = 80.0

#: Reynolds tracés par l'article (fig. 4 p. 304).
RE_MIN_TRACE = 200.0
RE_MAX_TRACE = 10000.0


def frottement_longitudinal(Re):
    """ξ1,0 de l'écoulement ondulé longitudinal, éq. (9) et (10)."""
    if Re <= 0:
        raise ValueError("Reynolds nul ou negatif")
    return friction_terms(Re, 0.0)['xi10']


def diametre_hydraulique(pas_mm, facteur_surface=1.0):
    """Diamètre hydraulique ``d_h = 2 pas / Φ`` en m (éq. 2, pas = 2â).

    ``facteur_surface`` : Φ, surface développée / surface projetée ; 1 pour des
    plaques planes, environ 1,22 pour une corrugation courante (p. 302).
    ``HeatTransfer.PlateVDI.surface_factor`` le calcule depuis la géométrie.
    """
    if pas_mm <= 0:
        raise ValueError("pas de plaque nul ou negatif")
    if not facteur_surface >= 1.0:
        raise ValueError("facteur de surface %r < 1 : la surface developpee ne "
                         "peut pas etre inferieure a la surface projetee"
                         % (facteur_surface,))
    return 2.0 * pas_mm * 1e-3 / facteur_surface


def perte_de_charge(rho, mu, vitesse, pas_mm, phi_deg, longueur_m,
                    a=A_STANDARD, b=B_STANDARD, c=C_STANDARD,
                    facteur_surface=None):
    """Perte de charge d'un canal à chevrons : ``dp = ξ (L/d_h) ρ u²/2`` (Pa).

    ``vitesse`` : débit volumique / (nombre de canaux x largeur x pas).
    ``facteur_surface`` : Φ ; s'il n'est pas donné, Φ = 1 et c'est signalé.
    Distributeurs et collecteurs non compris.
    """
    if rho <= 0 or mu <= 0:
        raise ValueError("masse volumique ou viscosite nulle : fluide absent")
    if vitesse <= 0:
        raise ValueError("vitesse nulle ou negative")
    if longueur_m <= 0:
        raise ValueError("longueur nulle ou negative")
    d_h = diametre_hydraulique(
        pas_mm, 1.0 if facteur_surface is None else facteur_surface)
    re = rho * vitesse * d_h / mu
    res = facteur_frottement(re, phi_deg, a, b, c)
    if facteur_surface is None and phi_deg > 0:
        res['avertissements'].append(
            "facteur_surface non donne : d_h calcule avec Phi = 1 (plaque plane) ; "
            "avec Phi = 1,22, valeur courante (Martin 1996, p. 302), la perte de "
            "charge est plus elevee, de 10 a 40 % selon le Reynolds")
    dp = res['f'] * (longueur_m / d_h) * rho * vitesse ** 2 / 2.0
    res.update({'dp': dp, 'Re': re, 'd_h': d_h})
    return res


def facteur_frottement(Re, phi_deg, a=A_STANDARD, b=B_STANDARD,
                       c=C_STANDARD):
    """Facteur de frottement ξ d'un canal à chevrons, éq. (18).

    Re : Reynolds du canal, sur le diamètre hydraulique.
    phi_deg : angle de chevron en degrés (0 à 80).
    a, b, c : constantes de corrugation ; défaut = jeu standard.

    Rend un dict : ``f`` (= ξ), ``f0`` (ξ0), ``f1`` (ξ1 = a ξ1,0),
    ``terme_croise`` et ``terme_longitudinal`` (1/√ de chaque trajet),
    ``avertissements``, ``citations``.
    """
    if Re <= 0:
        raise ValueError("Reynolds nul ou negatif")
    if not PHI_MIN <= phi_deg <= PHI_MAX:
        raise ValueError(
            "phi = %r deg hors de [0 ; 80], plage ajustee par Martin (1996, "
            "p. 304)" % (phi_deg,))
    avertissements = []
    if phi_deg < 1.0:
        avertissements.append(
            "phi = %.1f deg : plaque quasi lisse, le modele se reduit a "
            "l'ecoulement droit (xi0)" % phi_deg)
    if not RE_MIN_TRACE <= Re <= RE_MAX_TRACE:
        avertissements.append(
            "Re = %.0f hors de 200 - 10 000, plage tracee par Martin (1996, "
            "fig. 4)" % Re)
    t = friction_terms(Re, phi_deg, (a, b, c))
    return {
        'f': t['xi'], 'terme_croise': 1.0 / math.sqrt(t['xi_crossing']),
        'terme_longitudinal': 1.0 / math.sqrt(t['xi1']),
        'f0': t['xi0'], 'f1': t['xi1'],
        'avertissements': avertissements,
        'citations': [CITATION_MARTIN],
    }
