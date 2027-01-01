# -*- coding: utf-8 -*-
"""Débits par espèce d'un courant (``FluidPort``) : lecture et écriture, en masse ou en moles.

Un procédé (réacteur, flash, absorbeur, cristalliseur) raisonne espèce par espèce, un port
porte un débit massique TOTAL et des fractions. Ce module fait le passage dans les deux sens,
une seule fois pour toute la librairie :

    kg_s  = debits_massiques(port)            # {'water': 0.5, 'ethanol': 0.1}
    mol_s = debits_molaires(port, especes)    # noms rangés sur ceux du modèle
    porter_debits_molaires(sortie, mol_s, P=1e5, T=350.0)

Les masses molaires viennent de ``chemicals``. Une espèce inconnue lève ``ValueError`` : elle
n'est ni ignorée ni remplacée. Deux écritures d'un même corps (« Water », « water », « H2O »)
sont reconnues par leur numéro CAS.
"""
import functools


@functools.lru_cache(maxsize=512)
def _cas(nom):
    from chemicals import CAS_from_any
    try:
        return CAS_from_any(str(nom))
    except Exception:
        return None


def masse_molaire(espece):
    """Masse molaire (kg/mol) ; ``ValueError`` si l'espèce est inconnue de ``chemicals``."""
    from chemicals import MW
    cas = _cas(espece)
    m = MW(cas) if cas else None
    if not m:
        raise ValueError("espèce %r : masse molaire inconnue (employer un nom ou une formule "
                         "reconnus par chemicals)." % (espece,))
    return m / 1000.0


def composition(port):
    """``(fractions, base)`` du port ; un corps pur vaut une composition d'une seule espèce."""
    comp = getattr(port, 'composition', None)
    if comp:
        return dict(comp), getattr(port, 'composition_basis', None) or 'mole'
    fluide = getattr(port, 'fluid', None)
    if not isinstance(fluide, str) or not fluide or '&' in fluide or fluide == 'composition':
        raise ValueError("le courant ne porte aucune composition : la saisir sur la source.")
    if _cas(fluide) is None:
        raise ValueError("fluide %r : ce n'est pas un corps pur reconnu, saisir une composition "
                         "sur la source." % fluide)
    return {fluide: 1.0}, 'mass'


def _ranger(debits, especes):
    """Range les débits sous les noms ``especes`` (même CAS = même espèce)."""
    if especes is None:
        return debits
    par_cas = {}
    for e in especes:
        par_cas[e.lower()] = e
        if _cas(e):
            par_cas[_cas(e)] = e
    out = {e: 0.0 for e in especes}
    for nom, v in debits.items():
        cible = par_cas.get(nom.lower()) or par_cas.get(_cas(nom))
        if cible is None:
            raise ValueError("le courant apporte %r, absent des constituants du modèle (%s)."
                             % (nom, ", ".join(especes)))
        out[cible] += v
    return out


def _debit(port):
    F = getattr(port, 'F', None)
    if F is None or F < 0:
        raise ValueError("débit du courant absent ou négatif.")
    return float(F)


def debits_massiques(port, especes=None):
    """{espèce: kg/s} du courant."""
    comp, base = composition(port)
    if base == 'mole':
        comp = {e: x * masse_molaire(e) for e, x in comp.items() if x}
    total = sum(comp.values())
    if not total > 0:
        raise ValueError("composition de somme nulle.")
    F = _debit(port)
    return _ranger({e: F * w / total for e, w in comp.items()}, especes)


def debits_molaires(port, especes=None):
    """{espèce: mol/s} du courant."""
    return _ranger({e: m / masse_molaire(e) if m else 0.0
                    for e, m in debits_massiques(port).items()}, especes)


def porter_debits_massiques(port, debits, P=None, T=None):
    """Écrit {espèce: kg/s} sur le port (base massique) et le rend."""
    F = sum(debits.values())
    port.set_composition({e: m / F for e, m in debits.items() if m} if F > 0 else {},
                         basis='mass', P=P, F=F)
    port.T, port.h = T, None
    return port


def porter_debits_molaires(port, debits, P=None, T=None):
    """Écrit {espèce: mol/s} sur le port (base molaire) et le rend."""
    N = sum(debits.values())
    port.set_composition({e: n / N for e, n in debits.items() if n} if N > 0 else {}, basis='mole', P=P,
                         F=sum(n * masse_molaire(e) for e, n in debits.items() if n))
    port.T, port.h = T, None
    return port
