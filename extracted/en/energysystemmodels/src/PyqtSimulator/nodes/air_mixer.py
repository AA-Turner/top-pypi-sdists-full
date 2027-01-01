# -*- coding: utf-8 -*-
"""Nœud Mélangeur d'air : mélange adiabatique de deux flux d'air humide
(bilan sur l'air sec)."""

from PyqtSimulator.calc_conf import register_node, OP_NODE_AIRMIX
from PyqtSimulator.nodes.esm_node_helpers import CalcNode


@register_node(OP_NODE_AIRMIX)
class CalcNode_AIRMIX(CalcNode):
    icon = "icons/cta_melange_air.svg"
    op_code = OP_NODE_AIRMIX
    op_title = "Mélangeur d'air"
    content_label_objname = "calc_node_airmix"

    # Emplacement des sockets (editable) : ("side", y%, dx_px, dy_px).
    # Alignes sur les branches du symbole en Y (icons/cta_melange_air.svg).
    SOCKET_POS_INPUTS = [("center", 50, -37, -20), ("center", 50, -37, 20)]
    SOCKET_POS_OUTPUTS = [("center", 50, 37, 0)]
    SIGNAL_SOCKET_POS = ("center", 50, 0, 0)
    INPUTS = [2, 2]
    OUTPUTS = [1]
    HEIGHT = 120
    FIELDS = []
    RESULTS = []

    def evalOperation(self, input1, input2):
        # Débits d'air sec (kg_as/s) déduits de l'humidité absolue w (g/kg_as).
        m_as1 = input1[1] / (1 + (input1[0] / 1000))
        if input2 is None:            # une seule entrée reliée : l'air passe
            self.value = list(input1)
            return self.value
        m_as2 = input2[1] / (1 + (input2[0] / 1000))
        self.value = [
            (m_as1 * input1[0] + m_as2 * input2[0]) / (m_as1 + m_as2),  # w mélange
            input1[1] + input2[1],                                       # débit total kg/s
            min(input1[2], input2[2]),                                   # pression min
            (m_as1 * input1[3] + m_as2 * input2[3]) / (m_as1 + m_as2),   # enthalpie kJ/kg_as
        ]
        return self.value
