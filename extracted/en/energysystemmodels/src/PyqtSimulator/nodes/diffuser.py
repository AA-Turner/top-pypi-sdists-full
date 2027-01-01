# -*- coding: utf-8 -*-
"""Nœud Diffuseur (Diffuser) : recompression par ralentissement (composant d'éjecteur)."""

from PyqtSimulator.calc_conf import register_node, OP_NODE_DIFFUSER
from PyqtSimulator.nodes.esm_node_helpers import CalcNode, make_fluid_port, fluid_out

from ThermodynamicCycles.Ejector import Diffuser
from ThermodynamicCycles.Connect import Fluid_connect


@register_node(OP_NODE_DIFFUSER)
class CalcNode_Diffuser(CalcNode):
    icon = "icons/cta_diffuseur.svg"
    op_code = OP_NODE_DIFFUSER
    op_title = "Diffuseur"
    content_label_objname = "calc_node_diffuser"

    # Emplacement des sockets (editable) : ("side", y%, dx_px, dy_px).
    SOCKET_POS_INPUTS = [("center", 50, -37, -11)]
    SOCKET_POS_OUTPUTS = [("center", 50, 37, -22)]
    SIGNAL_SOCKET_POS = ("center", 50, 0, 0)
    INPUTS = [2]
    OUTPUTS = [1]
    HEIGHT = 320
    FIELDS = [
        ("ed", "Rendement diffuseur", 0.7),
        ("v3", "Vitesse entrée (m/s)", 100.0),
    ]
    RESULTS = [
        ("pout", "Pression sortie (bar)"),
        ("hes", "Enthalpie isentr. sortie (kJ/kg)"),
    ]

    def evalOperation(self, input1, input2):
        a = make_fluid_port(input1)
        M = Diffuser.Object()
        Fluid_connect(M.Inlet, a)
        M.epsilon_d = self.num("ed")
        M.v_3 = self.num("v3")
        M.calculate()
        self._signal_model = M
        self.show_result("pout", "%.4f" % (M.P_out / 1e5))
        self.show_result("hes", "%.2f" % (M.h_es / 1000.0))
        self.value = fluid_out(M.Outlet)
        return self.value
