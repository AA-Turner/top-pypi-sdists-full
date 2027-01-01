# -*- coding: utf-8 -*-
"""Nœud Vanne à courbe de perte (GPV).

Calculé par le solveur nodal seulement (voir `epanet_equipment.py`), modèle
``ThermodynamicCycles.Hydraulic.network.HeadLossCurveElement`` validé contre EPANET 2.2.
"""

from PyqtSimulator.calc_conf import register_node, OP_NODE_GPV
from PyqtSimulator.nodes.epanet_equipment import _NodalOnlyNode, parse_floats
from ThermodynamicCycles.Hydraulic.network import HeadLossCurveElement  # noqa: F401 (modèle enveloppé)


@register_node(OP_NODE_GPV)
class CalcNode_GPV(_NodalOnlyNode):
    icon = "icons/iso_vanne_courbe_perte.svg"
    op_code = OP_NODE_GPV
    op_title = "Vanne à courbe de perte (GPV)"
    content_label_objname = "calc_node_gpv"
    # declares ICI (pas herites) : `_is_declarative_node_class` lit cls.__dict__
    INPUTS = [2]
    OUTPUTS = [1]
    FIELDS = [
        ("xq", "Débits de la courbe (m³/h)", "0, 10, 20, 30"),
        ("yh", "Pertes de charge de la courbe (m)", "0, 2, 7, 15"),
    ]
    RESULTS = [
        ("qv", "Débit (m³/h)"),
        ("dp", "Perte de charge (Pa)"),
        ("pin", "P entrée (bar)"),
        ("pout", "P sortie (bar)"),
    ]

    def check_parameters(self):
        HeadLossCurveElement(parse_floats(self.get_param_text("xq", "")),
                             parse_floats(self.get_param_text("yh", "")))
