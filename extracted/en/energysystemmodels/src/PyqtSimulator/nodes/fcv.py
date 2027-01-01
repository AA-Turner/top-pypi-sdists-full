# -*- coding: utf-8 -*-
"""Nœud Limiteur de débit (FCV).

Calculé par le solveur nodal seulement (voir `epanet_equipment.py`), modèle
``ThermodynamicCycles.Hydraulic.network.ControlledValveElement`` validé contre EPANET 2.2.
"""

from PyqtSimulator.calc_conf import register_node, OP_NODE_FCV
from PyqtSimulator.nodes.epanet_equipment import _ControlledValveNode
from ThermodynamicCycles.Hydraulic.network import ControlledValveElement  # noqa: F401 (modèle enveloppé)


@register_node(OP_NODE_FCV)
class CalcNode_FCV(_ControlledValveNode):
    icon = "icons/iso_limiteur_debit.svg"
    op_code = OP_NODE_FCV
    op_title = "Limiteur de débit (FCV)"
    content_label_objname = "calc_node_fcv"
    # declares ICI (pas herites) : `_is_declarative_node_class` lit cls.__dict__
    INPUTS = [2]
    OUTPUTS = [1]
    FIELDS = [
        ("setpoint", "Consigne : débit maximal (m³/h)", 10.0),
        ("kvmax", "Kv grand ouvert (m³/h)", 40.0),
    ]
