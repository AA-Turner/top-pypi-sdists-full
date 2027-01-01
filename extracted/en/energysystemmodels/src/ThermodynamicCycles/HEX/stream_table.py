# -*- coding: utf-8 -*-
"""Lignes communes du ``.df`` des échangeurs : fluide, débit, températures, pressions, enthalpies et m·Cp par côté.

Demande de Zoheir du 23/12/2026. Lecture seule : aucun port n'est modifié. Les lignes s'AJOUTENT à la suite du
tableau historique de chaque classe, dont les positions et les libellés ne changent pas.

``m·Cp`` : le débit capacitif de la méthode quand la classe en calcule un (``C``), sinon la moyenne ``|Q| / |ΔT|``.
Un fluide qui échange sans changer de température n'a pas de m·Cp fini : la ligne porte ``CHANGEMENT_D_ETAT``.
"""
import math

import pandas as pd

from ThermodynamicCycles.FluidPort.FluidPort import ThermoPropsSI

CHANGEMENT_D_ETAT = "infini (température constante)"
#: écart de température (K) sous lequel |Q| / |ΔT| ne veut plus rien dire
DT_MINI = 1e-3


def temperature_C(port):
    """Température (°C) relue sur (P, h), à défaut celle du port, à défaut None."""
    try:
        return ThermoPropsSI("T", "P", port.P, "H", port.h, port.fluid) - 273.15
    except Exception:
        T = getattr(port, "T", None)
        return None if T is None else T - 273.15


def _nom_fluide(fluide):
    return str(fluide.get("fluid", "mélange")) if isinstance(fluide, dict) else fluide


def lignes_courant(cote, entree, sortie, Q_W=None, C_W_K=None, T_entree=None, T_sortie=None, temperatures=True):
    """{libellé: valeur} d'un courant. ``cote`` : suffixe des libellés (« côté 1 », « air »…)."""
    lignes = {"Fluide %s" % cote: _nom_fluide(getattr(entree, "fluid", None)),
              "Débit %s (kg/s)" % cote: getattr(entree, "F", None)}
    Te = temperature_C(entree) if T_entree is None else T_entree
    Ts = temperature_C(sortie) if T_sortie is None else T_sortie
    if temperatures:
        lignes["Entrée %s, T (°C)" % cote] = Te
        lignes["Sortie %s, T (°C)" % cote] = Ts
    for nom, port in (("Entrée", entree), ("Sortie", sortie)):
        P, h = getattr(port, "P", None), getattr(port, "h", None)
        lignes["%s %s, P (bar)" % (nom, cote)] = None if P is None else P / 1e5
        lignes["%s %s, h (kJ/kg)" % (nom, cote)] = None if h is None else h / 1e3
    F = lignes["Débit %s (kg/s)" % cote]
    if C_W_K is None and Q_W and None not in (Te, Ts):
        C_W_K = abs(Q_W / (Ts - Te)) if abs(Ts - Te) > DT_MINI else CHANGEMENT_D_ETAT
    lignes["m·Cp %s (W/K)" % cote] = C_W_K
    if F and isinstance(C_W_K, (int, float)):
        lignes["Cp %s (J/(kg·K))" % cote] = C_W_K / F
    return {k: v for k, v in lignes.items() if v is not None}


def dtlm(ecart_1, ecart_2):
    """Écart moyen logarithmique (K), None si les écarts sont nuls ou de signes contraires."""
    if ecart_1 * ecart_2 <= 0:
        return None
    if abs(ecart_1 - ecart_2) < 1e-9 * abs(ecart_1):
        return abs(ecart_1)
    return abs((ecart_1 - ecart_2) / math.log(ecart_1 / ecart_2))


def completer(df, *groupes):
    """``df`` (une colonne) suivi des lignes nouvelles ; un libellé déjà présent garde sa valeur."""
    ajout = {}
    for g in groupes:
        ajout.update({k: v for k, v in g.items() if k not in df.index and v is not None})
    colonne = df.columns[0]
    return pd.DataFrame({colonne: pd.Series(list(df[colonne]) + list(ajout.values()), dtype=object).values},
                        index=list(df.index) + list(ajout))
