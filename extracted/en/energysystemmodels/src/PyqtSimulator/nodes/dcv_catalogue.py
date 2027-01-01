# -*- coding: utf-8 -*-
"""Champs communs aux nœuds Distributeur 3/2, 4/2 et 4/3 : option de
catalogue (loi d'orifice Q = Qn sqrt(dp/dpn), Guillon TI B 6 071, 1991).
Débit nominal à 0 = option inactive : le nœud ne fait qu'aiguiller."""

from PyqtSimulator.nodes.esm_node_helpers import fmt

FIELDS = [
    ("qn", "Débit nominal catalogue (cm³/s, 0 = sans)", 0.0),
    ("dpn", "Δp nominal catalogue (bar)", 200.0),
    ("pret", "Pression de retour (bar)", 1.0),
    ("force", "Force antagoniste du vérin (daN)", 0.0),
    ("section", "Section utile du vérin (cm², 0 = sans)", 0.0),
]
RESULTS = [
    ("dpdispo", "Δp disponible (bar)"),
    ("qdispo", "Débit disponible (cm³/s)"),
    ("vverin", "Vitesse du vérin (cm/s)"),
]


def configurer(node, model):
    qn = node.num("qn", 0.0)
    if qn and qn > 0:
        model.Q_nominal = qn * 1e-6
        model.dp_nominal = node.num("dpn", 200.0) * 1e5
        model.p_retour = node.num("pret", 1.0) * 1e5
        model.F_charge = node.num("force", 0.0) * 10.0
        s = node.num("section", 0.0)
        model.S_verin = s * 1e-4 if s and s > 0 else None


def afficher(node, model):
    node.show_result("dpdispo", fmt(model.dp_disponible, "%.3f", 1e-5))
    node.show_result("qdispo", fmt(model.Q_disponible, "%.2f", 1e6))
    node.show_result("vverin", fmt(model.v_verin, "%.3f", 100.0))
