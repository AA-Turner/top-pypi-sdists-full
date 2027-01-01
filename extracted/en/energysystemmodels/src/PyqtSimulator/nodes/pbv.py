# -*- coding: utf-8 -*-
"""Nœud Brise-charge (PBV) : perte de charge imposée.

Calculé par le solveur nodal seulement (voir `epanet_equipment.py`), modèle
``ThermodynamicCycles.Hydraulic.network.PressureBreakerElement`` validé contre EPANET 2.2.
"""

from PyqtSimulator.calc_conf import register_node, OP_NODE_PBV
from PyqtSimulator.nodes.epanet_equipment import _NodalOnlyNode
from ThermodynamicCycles.Hydraulic.network import PressureBreakerElement  # noqa: F401 (modèle enveloppé)


@register_node(OP_NODE_PBV)
class CalcNode_PBV(_NodalOnlyNode):
    icon = "icons/iso_brise_charge.svg"
    op_code = OP_NODE_PBV
    op_title = "Brise-charge (PBV)"
    content_label_objname = "calc_node_pbv"
    # declares ICI (pas herites) : `_is_declarative_node_class` lit cls.__dict__
    INPUTS = [2]
    OUTPUTS = [1]
    FIELDS = [
        ("setting", "Perte de charge imposée (kPa)", 50.0),
        ("kvmax", "Kv grand ouvert (m³/h)", 40.0),
    ]
    RESULTS = [
        ("qv", "Débit (m³/h)"),
        ("dp", "Perte de charge (Pa)"),
        ("pin", "P entrée (bar)"),
        ("pout", "P sortie (bar)"),
    ]

    def check_parameters(self):
        if self.num("setting", 0.0) < 0:
            raise ValueError("%s : perte imposée négative" % self.op_title)
        self._positive("kvmax", "le Kv grand ouvert")
