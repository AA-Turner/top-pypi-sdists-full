# -*- coding: utf-8 -*-
"""Nœud Désurchauffeur : refroidit la vapeur surchauffée jusqu'à saturation."""

from PyqtSimulator.calc_conf import register_node, OP_NODE_DESU
from PyqtSimulator.nodes.esm_node_helpers import CalcNode, make_fluid_port, fluid_out

from ThermodynamicCycles.Desuperheater import Desuperheater
from ThermodynamicCycles.Connect import Fluid_connect


@register_node(OP_NODE_DESU)
class CalcNode_Desu(CalcNode):
    icon = "icons/iso_serpentin_echangeur.svg"
    op_code = OP_NODE_DESU
    op_title = "Désurchauffeur"
    content_label_objname = "calc_node_desu"

    # Emplacement des sockets (editable) : ("side", y%, dx_px, dy_px).
    SOCKET_POS_INPUTS = [("center", 50, -37, -11)]
    SOCKET_POS_OUTPUTS = [("center", 50, 37, -22)]
    SIGNAL_SOCKET_POS = ("center", 50, 0, 0)
    INPUTS = [2]
    OUTPUTS = [1]
    HEIGHT = 150
    FIELDS = []
    RESULTS = [
        ("tdesu", "Tcond(°C)"),
        ("qdesu", "Qdesu (kW)"),
    ]

    def evalOperation(self, input1, input2):
        a = make_fluid_port(input1)
        DESU = Desuperheater.Object()
        Fluid_connect(DESU.Inlet, a)
        DESU.calculate()
        # Le modele est CONSERVE sur le noeud : l'etude de pincement releve les
        # flux thermiques de la scene en lisant `_model` de chaque noeud
        # (`PinchAnalysis.stream_inventory`). Un modele jete apres calcul est
        # un flux invisible pour l'integration energetique.
        self._model = DESU

        self.show_result("qdesu", "%.3f" % (DESU.Qdesurch / 1000))
        self.show_result("tdesu", "%.2f" % (DESU.Tsv - 273.15))
        self.value = fluid_out(DESU.Outlet)
        return self.value
