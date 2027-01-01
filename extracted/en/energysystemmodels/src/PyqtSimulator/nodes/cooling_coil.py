# -*- coding: utf-8 -*-
"""Nœud Batterie froide (Cooling Coil) : refroidissement + déshumidification
d'air humide jusqu'à un poids d'eau cible."""

from PyqtSimulator.calc_conf import register_node, OP_NODE_COOLING_COIL
from PyqtSimulator.nodes.esm_node_helpers import CalcNode, make_air_port, air_out

from AHU.Coil import CoolingCoil
from AHU.Connect import Air_connect


@register_node(OP_NODE_COOLING_COIL)
class CalcNode_cooling_coil(CalcNode):
    icon = "icons/cta_batterie_froide.svg"
    op_code = OP_NODE_COOLING_COIL
    op_title = "Cooling Coil"
    content_label_objname = "calc_node_cooling_coil"

    SOCKET_POS_INPUTS = [("left", 60, 20)]
    SOCKET_POS_OUTPUTS = [("right", 60, -20)]
    
    INPUTS = [2]
    OUTPUTS = [1]
    HEIGHT = 300
    FIELDS = [
        ("pdrop", "Perte de pression (bar)", 0.001),
        ("tsat", "Temp Eau glacée ou évap (°C)", 8.0),
        ("wtarget", "poid d'eau (g/kgas)", 5),
        # lue seulement si l'air entrant est déjà plus sec que la consigne d'humidité ; 0 = valeur d'avant le 23/12/2026
        ("ttarget", "T° de sortie si air déjà sec (°C)", 0.0),
    ]
    RESULTS = [
        ("qth", "Qth(kW)"),
        ("eff", "Efficacité"),
        ("fb", "Facteur bypass"),
    ]

    def evalOperation(self, input1, input2):
        a = make_air_port(input1)
        COOLING_COIL = CoolingCoil.Object()
        Air_connect(COOLING_COIL.Inlet, a)
        COOLING_COIL.P_drop = 1e5 * self.num("pdrop")
        COOLING_COIL.w_target = self.num("wtarget")
        COOLING_COIL.T_target = self.num("ttarget")
        COOLING_COIL.T_sat = self.num("tsat")
        COOLING_COIL.calculate()
        # Publie le modele pour le releve de flux du noeud << Etude de pincement >>
        self._model = COOLING_COIL
        self.show_result("qth", "%.3f" % COOLING_COIL.Q_th)
        self.show_result("eff", "%.4f" % COOLING_COIL.Eff)
        self.show_result("fb", "%.4f" % COOLING_COIL.FB)
        self.value = air_out(COOLING_COIL.Outlet)
        return self.value
