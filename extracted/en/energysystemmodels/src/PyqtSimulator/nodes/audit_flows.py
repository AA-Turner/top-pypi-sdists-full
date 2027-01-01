# -*- coding: utf-8 -*-
"""Audit énergétique, débits : ventilateur ou pompe à débit variable, deux réglages comparés.

Nœud autonome (sans prise) construit depuis l'``INTERFACE`` de la classe ; tous les résultats sont émis en signaux.
"""
from PyqtSimulator.calc_conf import register_node, OP_NODE_VARIABLE_FLOW_PROFILE
from PyqtSimulator.interface_node import InterfaceNode

from Electrical import VariableFlowProfile


@register_node(OP_NODE_VARIABLE_FLOW_PROFILE)
class CalcNode_VariableFlowProfile(InterfaceNode):
    MODELE = VariableFlowProfile.Object
    icon = "icons/debit_variable.svg"
    op_code = OP_NODE_VARIABLE_FLOW_PROFILE
    op_title = "Débit variable (ventilateur, pompe)"
    content_label_objname = "calc_node_variable_flow_profile"
    INPUTS = []
    OUTPUTS = []
    # Krarti 2011, ex. 7.2 p. PDF 187 : 35 hp à l'arbre, 3 500 h ; 101 539 puis 52 394 kWh/an publiés, retour 3,7 ans
    EXEMPLE = dict(power_full_kW=26.11, motor_efficiency=0.90, flow_pct=[100, 80, 60, 40], hours=[350, 1400, 1400, 350],
                   mode_before=VariableFlowProfile.CONSTANT, mode_after=VariableFlowProfile.VITESSE_PUBLIEE,
                   curve_source=VariableFlowProfile.KRARTI, energy_price=0.05, investment=9000.0, currency='$')
