# -*- coding: utf-8 -*-
"""Nœud Diffuseur conique (élargissement progressif) hydraulique.

Modèle : ``ThermodynamicCycles.Hydraulic.GradualExpansion`` (Idel'chik 2008,
Diagramme 5.2 par défaut ; eq. 5.8-5.9 ; Hooper 1988). Ajouté en 2026-09 avec
le modèle, pour que la palette expose ce que la bibliothèque valide.
"""

from PyqtSimulator.calc_conf import register_node, OP_NODE_GRADUAL_EXPANSION
from PyqtSimulator.nodes.esm_node_helpers import CalcNode, make_fluid_port, fluid_out

from ThermodynamicCycles.Hydraulic import GradualExpansion
from ThermodynamicCycles.Connect import Fluid_connect


CORRELATION_LABELS = [
    ("Idel'chik table 5.2", "idelchik"),
    ("Idel'chik formule 5.8-5.9", "idelchik_formula"),
    ("Hooper 1988", "hooper"),
]


def correlation_key(label):
    for text, key in CORRELATION_LABELS:
        if label in (text, key):
            return key
    return "idelchik"


@register_node(OP_NODE_GRADUAL_EXPANSION)
class CalcNode_GradualExpansion(CalcNode):
    icon = "icons/iso_elargissement.svg"
    op_code = OP_NODE_GRADUAL_EXPANSION
    op_title = "Diffuseur conique"
    content_label_objname = "calc_node_gradual_expansion"

    SOCKET_POS_INPUTS = [("center", 50, -35, 0)]
    SOCKET_POS_OUTPUTS = [("center", 50, 35, 0)]
    SIGNAL_SOCKET_POS = ("center", 50, 0, 0)
    INPUTS = [2]
    OUTPUTS = [1]
    HEIGHT = 400

    FIELDS = [
        ("dsmall", "Diamètre amont (mm)", 40.0),
        ("dlarge", "Diamètre aval (mm)", 100.0),
        ("angle", "Angle total du cône (deg)", 10.0),
        ("rough", "Rugosité (mm)", 0.0015),
    ]
    CHOICES = [
        ("correlation", "Corrélation", [t for t, _ in CORRELATION_LABELS],
         CORRELATION_LABELS[0][0]),
    ]
    RESULTS = [
        ("vsmall", "Vitesse amont (m/s)"),
        ("vlarge", "Vitesse aval (m/s)"),
        ("length", "Longueur du cône (m)"),
        ("ksi", "Ksi (réf. amont) (-)"),
        ("dpf", "Perte de charge par frottement (Pa)"),
        ("dps", "Variation de pression statique (Pa)"),
        ("pout", "Pression sortie (bar)"),
        ("note", "Domaine"),
    ]

    def evalOperation(self, input1, input2):
        a = make_fluid_port(input1)
        m = GradualExpansion.Object()
        Fluid_connect(m.Inlet, a)

        m.d_hyd_small = self.num("dsmall") / 1000.0
        m.d_hyd_large = self.num("dlarge") / 1000.0
        m.angle_deg = self.num("angle")
        m.roughness = self.num("rough") / 1000.0
        m.correlation = correlation_key(self.choice("correlation", CORRELATION_LABELS[0][0]))
        m.calculate()
        self._model = m

        self.show_result("vsmall", "%.4f" % (m.V_small or 0.0))
        self.show_result("vlarge", "%.4f" % (m.V_large or 0.0))
        self.show_result("length", "%.3f" % (m.length or 0.0))
        self.show_result("ksi", "%.4f" % (m.ksi_loc or 0.0))
        self.show_result("dpf", "%.2f" % (m.delta_P_friction or 0.0))
        self.show_result("dps", "%.2f" % (m.delta_P_static or 0.0))
        self.show_result("pout", "%.5f" % ((m.Outlet.P or 0.0) / 1e5))
        self.show_result("note", m.domain_note or "ok")

        self.value = fluid_out(m.Outlet)
        return self.value
