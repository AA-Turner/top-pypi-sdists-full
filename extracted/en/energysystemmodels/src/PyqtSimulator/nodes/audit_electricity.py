# -*- coding: utf-8 -*-
"""Audit énergétique, électricité : rendement minimal d'un moteur IE2 ou IE3 (exigence de l'Union européenne).

Nœud autonome (sans prise) construit depuis l'``INTERFACE`` de la classe. Son signal « efficiency » se relie au rendement
après remplacement (``efficiency_after``) du nœud « Remplacement d'équipement ».
"""
from PyqtSimulator.calc_conf import register_node, OP_NODE_MOTOR_EFFICIENCY_EU
from PyqtSimulator.interface_node import InterfaceNode

from Electrical import MotorEfficiencyRequirementEU


@register_node(OP_NODE_MOTOR_EFFICIENCY_EU)
class CalcNode_MotorEfficiencyRequirementEU(InterfaceNode):
    MODELE = MotorEfficiencyRequirementEU.Object
    icon = "icons/rendement_moteur_ue.svg"
    op_code = OP_NODE_MOTOR_EFFICIENCY_EU
    op_title = "Rendement minimal d'un moteur (UE)"
    content_label_objname = "calc_node_motor_efficiency_eu"
    INPUTS = []
    OUTPUTS = []
    # Waide et Brunner 2011, table 32 p. PDF 93 : 37 kW, 4 pôles, IE3 : 93,9 %
    EXEMPLE = dict(rated_power=37.0, poles=4, ie_class='IE3')
