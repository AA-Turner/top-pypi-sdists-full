# -*- coding: utf-8 -*-
"""Report de la COMPOSITION d'un appareil a ses sorties.

Trois regles, et trois seulement, couvrent les appareils du depot :

    carry(entree, sortie)        un appareil qui ne separe pas : meme composition
    split(entree, sorties)       un te, un repartiteur : la MEME composition
                                 sur chaque sortie -- diviser un debit ne trie
                                 pas les especes
    merge(entrees, sortie)       un point de melange : bilan CONSTITUANT PAR
                                 CONSTITUANT, w_o,i = somme(F_k w_k,i) / somme(F_k)

`merge` est la regle du melangeur ; elle vit ici pour que le te convergent, le
collecteur et `Mixer` la partagent au lieu de la reecrire chacun.

Bases de composition
--------------------
Un melange gazeux se donne en mol%, un liquide en wt% (J.D. Seader, E.J. Henley,
D.K. Roper, *Separation Process Principles*, 3e ed., Wiley 2011, section 1.7.2,
p.24). La base voyage donc avec la composition, et `merge` REFUSE de melanger
des bases differentes : la conversion exige les masses molaires de chaque
espece, que ces fonctions n'ont pas.
"""

from __future__ import annotations


def _composition_de(port):
    return getattr(port, "composition", None) if port is not None else None


def carry(entree, sortie):
    """Reporte la composition de `entree` sur `sortie`. Sans effet s'il n'y en
    a pas -- un corps pur ne doit pas se voir attribuer une composition vide."""
    composition = _composition_de(entree)
    if not composition or sortie is None:
        return False
    sortie.composition = dict(composition)
    sortie.composition_basis = getattr(entree, "composition_basis", None)
    backend = getattr(entree, "thermo_backend", None)
    if backend and backend != "coolprop":
        sortie.thermo_backend = backend
    return True


def split(entree, sorties):
    """Meme composition sur toutes les sorties.

    Un te divergent partage un DEBIT, pas des especes : les deux branches ont la
    composition de l'amont. Rendre autre chose reviendrait a inventer une
    separation."""
    reporte = False
    for sortie in sorties:
        reporte = carry(entree, sortie) or reporte
    return reporte


def merge(entrees, sortie):
    """Bilan constituant par constituant des courants entrants.

    Rend la composition obtenue, ou None si aucun courant ne porte de
    composition. Leve plutot que de rendre un melange faux :

    * bases differentes -- la conversion exige les masses molaires ;
    * base non declaree alors qu'une composition est presente ;
    * un courant SANS composition melange a un courant qui en porte une : sa
      composition est INCONNUE, pas vide ; l'ignorer diluerait le melange d'un
      debit fantome de composition nulle.
    """
    actifs = [p for p in entrees
              if p is not None and getattr(p, "F", None) not in (None, 0)]
    if not actifs:
        return None
    porteurs = [p for p in actifs if _composition_de(p)]
    if not porteurs:
        return None
    if len(porteurs) != len(actifs):
        raise ValueError(
            "melange : %d courant(s) sans composition melange(s) a %d courant(s) "
            "multi-constituants. Une composition inconnue n'est pas une "
            "composition vide." % (len(actifs) - len(porteurs), len(porteurs)))

    bases = {getattr(p, "composition_basis", None) for p in porteurs}
    if None in bases:
        raise ValueError(
            "melange : composition sans base declaree (mole ou mass). Un "
            "melange gazeux se donne en mol%, un liquide en wt% "
            "(Seader 2011, section 1.7.2).")
    if len(bases) > 1:
        raise ValueError(
            "melange : bases de composition incompatibles %s. La conversion "
            "exige les masses molaires de chaque espece : les fournir en amont "
            "plutot que de melanger des pourcentages de nature differente."
            % sorted(bases))
    base = bases.pop()
    if base != "mass":
        raise ValueError(
            "melange : le bilan est ecrit sur les DEBITS MASSIQUES des ports ; "
            "une composition en base %r demanderait les masses molaires pour "
            "passer aux debits molaires. Non implemente : le faire sans elles "
            "donnerait un melange faux." % base)

    debit_total = sum(float(p.F) for p in porteurs)
    if debit_total <= 0:
        raise ValueError("melange : debit total nul")
    cumul = {}
    for port in porteurs:
        for espece, fraction in port.composition.items():
            cumul[espece] = cumul.get(espece, 0.0) + float(port.F) * float(fraction)
    composition = {espece: valeur / debit_total for espece, valeur in cumul.items()}

    if sortie is not None:
        sortie.composition = dict(composition)
        sortie.composition_basis = base
        backend = next((getattr(p, "thermo_backend", None) for p in porteurs
                        if getattr(p, "thermo_backend", None)
                        not in (None, "coolprop")), None)
        if backend:
            sortie.thermo_backend = backend
    return composition, base
