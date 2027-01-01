# -*- coding: utf-8 -*-
"""Loi d'orifice d'un distributeur (débit de catalogue ramené au Δp réel).

Le débit d'un tiroir de section de passage s vaut Q = ξ s sqrt(2 Δp / ρ)
(Guillon, TI B 6 071, 1991, § 1.1.1 p. 3) : à ouverture donnée, Q varie
comme sqrt(Δp). Un catalogue donne le débit nominal Qn sous Δpn (servovalve
« sans charge », pression d'alimentation nominale) ; sous le Δp réellement
disponible aux arêtes du tiroir :

    Q = Qn sqrt(Δp / Δpn)

Pour un distributeur 4 voies alimentant un vérin de section S contre une
force F : Δp = p_alim - p_retour - F / S (Guillon, § 3.4 p. 20, exemple :
vérin 10 cm², 900 daN, 150 / 10 bar, catalogue à 200 bar -> Δp = 50 bar,
150 cm³/s demandés -> Qn = 300 cm³/s). Pour un 3 voies (vérin simple effet,
sortie de tige), p_retour est la pression de l'échappement du vérin.

Unités SI : Pa, m³/s, N, m². p_retour dans la MÊME référence que la
pression du port P (absolue dans ESM).
"""
import math

from ThermodynamicCycles.References import cite

CITATION = cite("guillon_1991_b6071", page="3, 20", section="1.1.1, 3.4",
                note="Q ~ sqrt(dp) ; exemple de choix de servovalve")


def dp_disponible_verin(p_alim, p_retour, force, section):
    """Δp aux arêtes du tiroir (Pa) : p_alim - p_retour - F/S (Guillon p. 20)."""
    if section is None or section <= 0:
        raise ValueError("section du vérin non renseignée ou nulle : %r" % (section,))
    return p_alim - p_retour - force / section


def debit_disponible(Q_nominal, dp_nominal, dp):
    """Débit (m³/s) d'un distributeur de catalogue (Qn sous Δpn) sous Δp."""
    if Q_nominal is None or dp_nominal is None or dp_nominal <= 0:
        raise ValueError("débit nominal et Δp nominal du catalogue requis")
    if dp < 0:
        raise ValueError("Δp disponible négatif (%.4g Pa) : la charge dépasse "
                         "l'effort que la pression d'alimentation peut fournir" % dp)
    return Q_nominal * math.sqrt(dp / dp_nominal)


def debit_nominal_requis(Q, dp, dp_nominal):
    """Débit nominal de catalogue (m³/s) à choisir pour obtenir Q sous Δp."""
    if dp <= 0:
        raise ValueError("Δp disponible nul ou négatif (%.4g Pa)" % dp)
    return Q * math.sqrt(dp_nominal / dp)


def appliquer(model):
    """Option de catalogue d'un distributeur ESM : si ``model.Q_nominal`` est
    renseigné, calcule ``dp_disponible``, ``Q_disponible`` (m³/s) et, si une
    section de vérin est donnée, ``v_verin`` (m/s). Sinon ne fait rien."""
    if model.Q_nominal is None:
        return
    p_retour = model.p_retour
    if p_retour is None:
        raise ValueError("option de catalogue : pression de retour p_retour requise")
    p_alim = model.Inlet_P.P
    if model.S_verin:
        model.dp_disponible = dp_disponible_verin(p_alim, p_retour, model.F_charge, model.S_verin)
    else:
        model.dp_disponible = p_alim - p_retour
    model.Q_disponible = debit_disponible(model.Q_nominal, model.dp_nominal, model.dp_disponible)
    model.v_verin = model.Q_disponible / model.S_verin if model.S_verin else None
