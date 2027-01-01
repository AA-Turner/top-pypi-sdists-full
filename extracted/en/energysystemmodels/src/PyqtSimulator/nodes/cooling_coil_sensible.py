# -*- coding: utf-8 -*-
"""Nœud Batterie froide sensible (Cooling Coil Sensible) : refroidissement sec
(sans condensation) jusqu'à une température cible."""

from PyqtSimulator.calc_conf import register_node, OP_NODE_COOLING_COIL_SENSIBLE
from PyqtSimulator.nodes.esm_node_helpers import CalcNode, make_air_port, air_out

from AHU import CoolingCoil_Sensible
from AHU.Connect import Air_connect


@register_node(OP_NODE_COOLING_COIL_SENSIBLE)
class CalcNode_cooling_coil_sensible(CalcNode):
    icon = "icons/cta_batterie_froide_sensible.svg"
    op_code = OP_NODE_COOLING_COIL_SENSIBLE
    op_title = "Cooling Coil Sensible"
    content_label_objname = "calc_node_cooling_coil_sensible"

    SOCKET_POS_INPUTS = [("left", 60, 20)]
    SOCKET_POS_OUTPUTS = [("right", 60, -20)]
    
    INPUTS = [2]
    OUTPUTS = [1]
    HEIGHT = 250
    FIELDS = [
        ("pdrop", "Perte de pression (bar)", 0.001),
        ("ttarget", "Temp. cible (°C)", 20),
    ]
    RESULTS = [
        ("qth", "Qth(kW)"),
    ]

    def evalOperation(self, input1, input2):
        a = make_air_port(input1)
        COOLING_COIL_SENSIBLE = CoolingCoil_Sensible.Object()
        Air_connect(COOLING_COIL_SENSIBLE.Inlet, a)
        COOLING_COIL_SENSIBLE.P_drop = 1e5 * self.num("pdrop")
        COOLING_COIL_SENSIBLE.To_target = self.num("ttarget")
        COOLING_COIL_SENSIBLE.calculate()
        # Publie le modele pour le releve de flux du noeud << Etude de pincement >>
        self._model = COOLING_COIL_SENSIBLE
        self.show_result("qth", "%.3f" % COOLING_COIL_SENSIBLE.Q_th)
        self.value = air_out(COOLING_COIL_SENSIBLE.Outlet)
        return self.value
