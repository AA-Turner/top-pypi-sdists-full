# -*- coding: utf-8 -*-
"""Flash isotherme multi-constituants : equation de Rachford-Rice.

`FlashTank` fait un flash de CORPS PUR (enthalpies de rosee et de bulle lues
dans CoolProp). Un schema de procede demande autre chose : partager un melange
de C constituants entre une vapeur et un liquide en equilibre. C'est le premier
appareil qui exploite reellement la composition transportee par les ports.

EQUATION
--------
Pour un taux de vaporisation molaire Psi = V/F et des coefficients de partage
K_i = y_i / x_i :

    f(Psi) = somme_i [ z_i (K_i - 1) / (1 + Psi (K_i - 1)) ] = 0
    x_i = z_i / (1 + Psi (K_i - 1))
    y_i = K_i x_i

Source : J.D. Seader, E.J. Henley, D.K. Roper, *Separation Process Principles*,
3e ed., Wiley, 2011, **Table 4.4, eq. (3)** (forme de Rachford-Rice, d'apres
H.H. Rachford & J.D. Rice, *Trans. AIME* 195, 327 (1952)). Les relations
x_i, y_i et les debits de phase sont les eq. (4) a (7) de la meme table.

DOMAINE : LE REFUS PLUTOT QUE LE RESULTAT FAUX
----------------------------------------------
`f` n'a de racine dans ]0,1[ que si le melange est effectivement diphasique.
Seader donne le test (section 4.4, p.140) : si tous les K_i > 1 la phase est une
vapeur surchauffee, si tous les K_i < 1 un liquide sous-refroidi ; sinon on
calcule f(0) et f(1) :

    f(0) <= 0  ->  melange AU-DESSUS du point de bulle deja tout vaporise ?
                   non : f(0) > 0 est la condition d'existence de vapeur ;
                   f(0) <= 0 signifie liquide sous-refroidi ;
    f(1) >= 0  ->  vapeur surchauffee.

Hors de ce domaine, une racine forcee dans ]0,1[ n'existe pas : ce module leve
`SinglePhaseError` au lieu de rendre un Psi borne a 0 ou 1, qui aurait l'air
d'un resultat.

VALIDATION (test/ThermodynamicCycles/test_multicomponent_flash.py ; section
ajoutee le 25/12/2026, VB179)
---------------------------------------------------------------------------
Seader, Henley & Roper 2011 (``seader_2011``), Example 4.1 p. 148-149 :
alimentation a 10, 20, 30 et 40 % molaires de propane, n-butane, n-pentane et
n-hexane, K = 4,2 / 1,75 / 0,74 / 0,34 (100 psia, 200 degF, Figure 2.4).
Publie : Psi = V/F = 0,1219 ; x = 0,0719 / 0,1833 / 0,3098 / 0,4350 ;
y = 0,3021 / 0,3207 / 0,2293 / 0,1479. `solve` retrouve Psi et les debits des
phases a l'arrondi d'impression ; le test de phase de la section 4.4 et les refus
monophasiques sont rejoues par le meme fichier. Les compositions x et y (1e-4),
les bornes f{0} = -0,128 et f{1} = 0,720 (signe du livre, oppose a celui de
`rachford_rice`) et les iteres de Newton imprimes le sont par
test/Reference/test_vb179_flash_compositions_seader.py.
"""

from __future__ import annotations

import math
from typing import Dict, Mapping, Sequence, Tuple


class SinglePhaseError(ValueError):
    """Le melange est monophasique : aucun taux de vaporisation n'existe.

    Ce n'est pas un echec numerique. Borner Psi a 0 ou a 1 rendrait un nombre
    qui ressemble a un resultat de flash alors qu'aucun equilibre a deux phases
    n'a lieu -- exactement le genre de repli silencieux que le depot s'interdit.
    L'attribut `phase` vaut 'liquid', 'vapor', ou None (phase unique que le
    test de stabilite n'a pas pu nommer).
    """

    def __init__(self, message, phase):
        super().__init__(message)
        self.phase = phase


def rachford_rice(psi, z, K):
    """f(Psi) de Seader Table 4.4 eq. (3). Decroissante sur ]0,1[."""
    return sum(zi * (Ki - 1.0) / (1.0 + psi * (Ki - 1.0))
               for zi, Ki in zip(z, K))


def phase_state(z, K):
    """'two-phase', 'liquid' ou 'vapor' -- procedure de Seader, section 4.4.

    Le test sur les K seuls ne suffit pas : un melange dont certains K_i
    encadrent 1 peut tout de meme etre monophasique. D'ou l'evaluation de f(0)
    et f(1), qui sont les bornes de la fonction de Rachford-Rice.
    """
    if all(Ki > 1.0 for Ki in K):
        return "vapor"
    if all(Ki < 1.0 for Ki in K):
        return "liquid"
    if rachford_rice(0.0, z, K) <= 0.0:
        return "liquid"          # en dessous du point de bulle
    if rachford_rice(1.0, z, K) >= 0.0:
        return "vapor"           # au-dessus du point de rosee
    return "two-phase"


def solve(z, K, tol=1e-12, max_iter=200):
    """Resout le flash isotherme. Rend (Psi, x, y) en fractions molaires.

    `z` et `K` sont des sequences de meme longueur, ou des dictionnaires de
    meme jeu de cles (l'ordre des cles de `z` fait foi).

    Leve `SinglePhaseError` si le melange n'est pas diphasique, `ValueError`
    si les donnees sont incoherentes.
    """
    especes = None
    if isinstance(z, Mapping):
        especes = list(z.keys())
        if not isinstance(K, Mapping):
            raise ValueError("z est un dictionnaire : K doit l'etre aussi")
        manquants = [e for e in especes if e not in K]
        if manquants:
            raise ValueError("K manquant pour %s" % ", ".join(manquants))
        z_vals = [float(z[e]) for e in especes]
        K_vals = [float(K[e]) for e in especes]
    else:
        z_vals = [float(v) for v in z]
        K_vals = [float(v) for v in K]
        if len(z_vals) != len(K_vals):
            raise ValueError("z et K n'ont pas la meme longueur")

    if not z_vals:
        raise ValueError("composition vide")
    somme = math.fsum(z_vals)
    if somme <= 0:
        raise ValueError("composition de somme nulle")
    z_vals = [v / somme for v in z_vals]          # normalisation
    if any(v < 0 for v in z_vals) or any(v <= 0 for v in K_vals):
        raise ValueError("fractions negatives ou K non strictement positifs")

    etat = phase_state(z_vals, K_vals)
    if etat != "two-phase":
        raise SinglePhaseError(
            "melange monophasique (%s) : aucun taux de vaporisation dans ]0,1[. "
            "f(0) = %.6g, f(1) = %.6g"
            % (etat, rachford_rice(0.0, z_vals, K_vals),
               rachford_rice(1.0, z_vals, K_vals)), etat)

    # Bissection : f est strictement decroissante sur ]0,1[ (tous les termes le
    # sont), donc la racine est unique et l'encadrement ne peut pas echouer.
    bas, haut = 0.0, 1.0
    psi = 0.5
    for _ in range(max_iter):
        psi = 0.5 * (bas + haut)
        valeur = rachford_rice(psi, z_vals, K_vals)
        if abs(valeur) < tol or (haut - bas) < tol:
            break
        if valeur > 0.0:
            bas = psi
        else:
            haut = psi

    x = [zi / (1.0 + psi * (Ki - 1.0)) for zi, Ki in zip(z_vals, K_vals)]
    y = [Ki * xi for Ki, xi in zip(K_vals, x)]
    if especes is not None:
        return psi, dict(zip(especes, x)), dict(zip(especes, y))
    return psi, x, y
