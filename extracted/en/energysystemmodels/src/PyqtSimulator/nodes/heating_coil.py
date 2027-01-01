# -*- coding: utf-8 -*-
"""Nœud Batterie chaude (Heating Coil) : réchauffage sensible d'air humide
jusqu'à une température cible."""

from PyqtSimulator.calc_conf import register_node, OP_NODE_HEATING_COIL
from PyqtSimulator.nodes.esm_node_helpers import CalcNode, make_air_port, air_out

from AHU import HeatingCoil
from AHU.Connect import Air_connect


@register_node(OP_NODE_HEATING_COIL)
class CalcNode_heating_coil(CalcNode):
    icon = "icons/cta_batterie_chaude.svg"
    op_code = OP_NODE_HEATING_COIL
    op_title = "Heating Coil"
    content_label_objname = "calc_node_heating_coil"

    # Entrée et sortie rapprochées un peu du centre (dx en px écran : +13 pousse
    # l'entrée vers la droite, −13 pousse la sortie vers la gauche).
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
        HEATING_COIL = HeatingCoil.Object()
        Air_connect(HEATING_COIL.Inlet, a)
        HEATING_COIL.P_drop = 1e5 * self.num("pdrop")
        HEATING_COIL.To_target = self.num("ttarget")
        HEATING_COIL.calculate()
        # Publie le modele pour le releve de flux du noeud << Etude de pincement >>
        self._model = HEATING_COIL
        self.show_result("qth", "%.3f" % HEATING_COIL.Q_th)
        self.value = air_out(HEATING_COIL.Outlet)
        return self.value
