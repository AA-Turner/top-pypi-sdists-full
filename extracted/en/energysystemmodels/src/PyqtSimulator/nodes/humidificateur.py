# -*- coding: utf-8 -*-
"""Nœud Humidificateur (Humidifier) : humidification adiabatique ou vapeur
jusqu'à un poids d'eau cible."""

from PyqtSimulator.calc_conf import register_node, OP_NODE_HMD
from PyqtSimulator.nodes.esm_node_helpers import CalcNode, make_air_port, air_out

from AHU.Humidification import Humidifier
from AHU.Connect import Air_connect


@register_node(OP_NODE_HMD)
class CalcNode_HMD(CalcNode):
    icon = "icons/cta_humidificateur.svg"
    op_code = OP_NODE_HMD
    op_title = "Humidifier"
    content_label_objname = "calc_node_HMD"

    # Emplacement des sockets (editable) : ("side", y%, dx_px, dy_px).
    SOCKET_POS_INPUTS = [("center", 50, -37, -11)]
    SOCKET_POS_OUTPUTS = [("center", 50, 37, -22)]
    SIGNAL_SOCKET_POS = ("center", 50, 0, 0)
    INPUTS = [2]
    OUTPUTS = [1]
    HEIGHT = 250
    CHOICES = [
        ("humidtype", "Type d'humidification", ["adiabatique", "vapeur"], "adiabatique"),
    ]
    FIELDS = [
        ("pdrop", "Perte de pression (bar)", 0.001),
        ("wtarget", "w cible (g/kgas)", 12),
    ]
    RESULTS = [
        ("mwater", "débit d'eau g/s"),
    ]

    def evalOperation(self, input1, input2):
        a = make_air_port(input1)
        HMD = Humidifier.Object()
        Air_connect(HMD.Inlet, a)
        HMD.wo_target = self.num("wtarget")
        HMD.HumidType = self.choice("humidtype")
        HMD.calculate()
        HMD.P_drop = 1e5 * self.num("pdrop")
        HMD.calculate()
        self._signal_model = HMD
        self.show_result("mwater", "%.2f" % (HMD.F_water * 1000))
        self.value = air_out(HMD.Outlet)
        return self.value
