# -*- coding: utf-8 -*-
"""Nœud Réducteur de pression aval (PRV).

Calculé par le solveur nodal seulement (voir `epanet_equipment.py`), modèle
``ThermodynamicCycles.Hydraulic.network.ControlledValveElement`` validé contre EPANET 2.2.
"""

from PyqtSimulator.calc_conf import register_node, OP_NODE_PRV
from PyqtSimulator.nodes.epanet_equipment import _ControlledValveNode
from ThermodynamicCycles.Hydraulic.network import ControlledValveElement  # noqa: F401 (modèle enveloppé)


@register_node(OP_NODE_PRV)
class CalcNode_PRV(_ControlledValveNode):
    icon = "icons/iso_reducteur_pression.svg"
    op_code = OP_NODE_PRV
    op_title = "Réducteur de pression aval (PRV)"
    content_label_objname = "calc_node_prv"
    # declares ICI (pas herites) : `_is_declarative_node_class` lit cls.__dict__
    INPUTS = [2]
    OUTPUTS = [1]
    FIELDS = [
        ("setpoint", "Consigne : pression aval (bar abs)", 3.0),
        ("kvmax", "Kv grand ouvert (m³/h)", 40.0),
    ]
