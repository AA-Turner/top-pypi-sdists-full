# -*- coding: utf-8 -*-
"""Degrés-jours d'une journée à partir de ses températures extrêmes."""


def references():
    """Citation de la formule (validée à l'appel, pas à l'import)."""
    from ThermodynamicCycles.References import cite
    return (cite('meteo_france_2005_dju', page='2',
                 note="méthode « Professionnels de l'énergie », déficits et "
                      "excédents"),)


def DJU_costic(Tmin, Tmax, base_chauffage=18, base_refroidissement=23,
               ponderation_froid='meteo_france'):
    """Degrés-jours ``(chauffage, rafraîchissement)`` d'une journée, en K·j.

    SOURCE : Météo-France, Direction de la Climatologie, *Fiche méthode Degrés
    Jours*, version 1.1 du 30/03/2005, p. 2, méthode « Professionnels de
    l'énergie » (TN, TX : extrêmes du jour ; S : seuil ; Moy = (TN + TX)/2) ::

        déficit   S > TX        S - Moy
                  TN < S <= TX  (S - TN)·(0,08 + 0,42·(S - TN)/(TX - TN))
                  S <= TN       0
        excédent  S <= TN       Moy - S
                  TN < S <= TX  (TX - S)·(0,08 + 0,42·(TX - S)/(TX - TN))
                  S > TX        0

    ``ponderation_froid`` : ``'meteo_france'`` (défaut) ou ``'historique'``,
    calcul d'avant le 23/12/2026, qui multipliait l'excédent pondéré une fois
    de trop par (TX - S)/(TX - TN) : 20/26 °C en base 23 rendait 0,435 au lieu
    de 0,870. Le chauffage est identique dans les deux cas.

    VALIDATION : test/Reference/test_vb15_18_28_38_corrections.py, formules de
    la p. 2 recalculées sur une grille de journées. La fiche ne publie aucun
    exemple chiffré.

    LIMITES : le seuil de chauffage est supposé inférieur ou égal au seuil de
    rafraîchissement.
    """
    if ponderation_froid not in ('meteo_france', 'historique'):
        raise ValueError("ponderation_froid %r inconnue : 'meteo_france' ou "
                         "'historique'" % (ponderation_froid,))
    dju_chauffage = 0
    dju_rafraichissement = 0
    
    if Tmax <= base_chauffage:
        dju_chauffage = base_chauffage - (Tmin + Tmax) / 2
        
    elif Tmin >= base_refroidissement:
        dju_rafraichissement = (Tmin + Tmax) / 2 - base_refroidissement
        
    else:
        if Tmin < base_chauffage and Tmax > base_chauffage:
            a = Tmax - Tmin
            b = (base_chauffage - Tmin) / a
            dju_chauffage = a * b * (0.08 + 0.42 * b)
        
        if Tmax > base_refroidissement and Tmin < base_refroidissement:
            a = Tmax - base_refroidissement
            b = a / (Tmax - Tmin)
            if ponderation_froid == 'historique':
                dju_rafraichissement = a * b * (0.08 + 0.42 * b)
            else:
                dju_rafraichissement = a * (0.08 + 0.42 * b)
        
    return dju_chauffage, dju_rafraichissement
