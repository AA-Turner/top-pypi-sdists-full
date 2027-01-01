# -*- coding: utf-8 -*-
"""Nœud Maintien de pression amont (PSV).

Calculé par le solveur nodal seulement (voir `epanet_equipment.py`), modèle
``ThermodynamicCycles.Hydraulic.network.ControlledValveElement`` validé contre EPANET 2.2.
"""

from PyqtSimulator.calc_conf import register_node, OP_NODE_PSV
from PyqtSimulator.nodes.epanet_equipment import _ControlledValveNode
from ThermodynamicCycles.Hydraulic.network import ControlledValveElement  # noqa: F401 (modèle enveloppé)


@register_node(OP_NODE_PSV)
class CalcNode_PSV(_ControlledValveNode):
    icon = "icons/iso_maintien_pression_amont.svg"
    op_code = OP_NODE_PSV
    op_title = "Maintien de pression amont (PSV)"
    content_label_objname = "calc_node_psv"
    # declares ICI (pas herites) : `_is_declarative_node_class` lit cls.__dict__
    INPUTS = [2]
    OUTPUTS = [1]
    FIELDS = [
        ("setpoint", "Consigne : pression amont (bar abs)", 4.0),
        ("kvmax", "Kv grand ouvert (m³/h)", 40.0),
    ]
