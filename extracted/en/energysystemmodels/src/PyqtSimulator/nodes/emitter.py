# -*- coding: utf-8 -*-
"""Nœud Émetteur : buse, sprinkler ou fuite (Q = K·p^γ).

Calculé par le solveur nodal seulement (voir `epanet_equipment.py`), modèle
``ThermodynamicCycles.Hydraulic.network.EmitterElement`` validé contre EPANET 2.2.
"""

from PyqtSimulator.calc_conf import register_node, OP_NODE_EMITTER
from PyqtSimulator.nodes.epanet_equipment import _NodalOnlyNode, EMITTER_LAWS
from ThermodynamicCycles.Hydraulic.network import EmitterElement  # noqa: F401 (modèle enveloppé)


@register_node(OP_NODE_EMITTER)
class CalcNode_Emitter(_NodalOnlyNode):
    icon = "icons/iso_emetteur_buse.svg"
    op_code = OP_NODE_EMITTER
    op_title = "Émetteur (buse, sprinkler, fuite)"
    content_label_objname = "calc_node_emitter"
    SOCKET_POS_OUTPUTS = []
    INPUTS = [2]
    OUTPUTS = []
    HEIGHT = 380
    #: terminal : evalue par `doEvalOutputs` comme un capteur, pour que le
    #: moteur historique affiche son refus au lieu de rester muet
    TERMINAL_EVAL = True
    CHOICES = [
        ("law", "Loi de débit", EMITTER_LAWS, EMITTER_LAWS[0]),
    ]
    # Pas de valeur par défaut pour K, A et Cd : ce sont des données
    # constructeur ou de forme d'orifice, à saisir avec leur source.
    FIELDS = [
        ("k", "Facteur K (L/min/bar^γ, catalogue)", 0.0),
        ("gamma", "Exposant γ (0,5 = orifice)", 0.5),
        ("area", "Aire de l'orifice (mm²)", 0.0),
        ("cd", "Coefficient de débit Cd (-)", 0.0),
        ("ptop", "Pression de rejet (bar abs)", 1.01325),
    ]
    FIELD_VISIBILITY = {
        "k": ("law", EMITTER_LAWS[0]),
        "gamma": ("law", EMITTER_LAWS[0]),
        "area": ("law", EMITTER_LAWS[1]),
        "cd": ("law", EMITTER_LAWS[1]),
    }
    RESULTS = [
        ("qv", "Débit rejeté (m³/h)"),
        ("pin", "Pression à la buse (bar)"),
    ]

    def check_parameters(self):
        if self.choice("law", EMITTER_LAWS[0]) == EMITTER_LAWS[1]:
            self._positive("area", "l'aire de l'orifice (à renseigner)")
            cd = self._positive("cd", "le coefficient de débit Cd (à renseigner)")
            if cd > 1.0:
                raise ValueError("%s : Cd > 1 (reçu %g)" % (self.op_title, cd))
        else:
            self._positive("k", "le facteur K (à renseigner, catalogue)")
            g = self.num("gamma", 0.5)
            if not 0.0 < g <= 1.0:
                raise ValueError("%s : exposant γ hors de ]0 ; 1] (reçu %g)" % (self.op_title, g))
        self._positive("ptop", "la pression de rejet")
