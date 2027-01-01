# -*- coding: utf-8 -*-
"""Nœud Détendeur : détente isenthalpique vers une basse pression imposée."""

from PyqtSimulator.calc_conf import register_node, OP_NODE_DET
from PyqtSimulator.nodes.esm_node_helpers import CalcNode, make_fluid_port, fluid_out

from ThermodynamicCycles.Expansion_Valve import Expansion_Valve
from ThermodynamicCycles.Connect import Fluid_connect


@register_node(OP_NODE_DET)
class CalcNode_Det(CalcNode):
    LAYOUT_ROLE = "descend"   # « Arranger » : voir scene_cycle_frigo
    icon = "icons/iso_robinet_pointeau.svg"
    op_code = OP_NODE_DET
    op_title = "Détendeur"
    content_label_objname = "calc_node_det"

    INPUTS = [2]
    OUTPUTS = [1]
    # Entrée et sortie descendues de 10 px vers le bas (dy = +10).
    SOCKET_POS_INPUTS = [("left", 50, 0, 10)]
    SOCKET_POS_OUTPUTS = [("right", 50, 0, 10)]
    HEIGHT = 210
    FIELDS = [
        ("lp", "basse pression (bar)", 2.7),
    ]
    RESULTS = [
        ("tdet", "Tcond(°C)"),
        ("qdet", "Q_exp (kW)"),
    ]

    def evalOperation(self, input1, input2):
        a = make_fluid_port(input1)
        DET = Expansion_Valve.Object()
        Fluid_connect(DET.Inlet, a)
        DET.Outlet.P = self.num("lp") * 100000
        DET.calculate()
        self._signal_model = DET
        self.show_result("qdet", "%.3f" % (DET.Q_exp / 1000))
        self.show_result("tdet", "%.2f" % (DET.Outlet.T - 273.15))
        self.value = fluid_out(DET.Outlet)
        return self.value
