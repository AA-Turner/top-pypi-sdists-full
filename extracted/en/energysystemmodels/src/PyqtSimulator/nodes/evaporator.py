# -*- coding: utf-8 -*-
"""Nœud Évaporateur : évaporation avec surchauffe imposée."""

from PyqtSimulator.calc_conf import register_node, OP_NODE_EVAP
from PyqtSimulator.nodes.esm_node_helpers import CalcNode, make_fluid_port, fluid_out

from ThermodynamicCycles.Evaporator import Evaporator
from ThermodynamicCycles.Connect import Fluid_connect


@register_node(OP_NODE_EVAP)
class CalcNode_Evap(CalcNode):
    LAYOUT_ROLE = "evaporateur"   # « Arranger » : voir scene_cycle_frigo
    icon = "icons/iso_evaporateur.svg"
    op_code = OP_NODE_EVAP
    op_title = "Evaporateur"
    content_label_objname = "calc_node_evap"

    # Emplacement des sockets (editable) : ("side", y%, dx_px, dy_px).
    SOCKET_POS_INPUTS = [("center", 50, -37, -11)]
    SOCKET_POS_OUTPUTS = [("center", 50, 37, -22)]
    SIGNAL_SOCKET_POS = ("center", 50, 0, 0)
    INPUTS = [2]
    OUTPUTS = [1]
    HEIGHT = 290
    CHOICES = [
        ("bp", "Pression d'évaporation", ["Port amont", "T d'évaporation", "Pression saisie"],
         "Port amont"),
    ]
    FIELDS = [
        ("surchauff", "surchauffe", 0.01),
        ("tevset", "T d'évaporation (°C)", 0.0),
        ("lp", "Pression d'évaporation (bar)", 3.0),
    ]
    RESULTS = [
        ("tevap", "Tevap(°C)"),
        ("qevap", "Q_evap (kW)"),
    ]

    def evalOperation(self, input1, input2):
        a = make_fluid_port(input1)
        EVAP = Evaporator.Object()
        Fluid_connect(EVAP.Inlet, a)
        EVAP.surchauff = self.num("surchauff")
        bp = self.choice("bp", "Port amont")
        if bp == "T d'évaporation":
            EVAP.Ti_degC = self.num("tevset")         # P = P_sat(T), liquide saturé
        elif bp == "Pression saisie":
            EVAP.LP_bar = self.num("lp")
        EVAP.calculate()
        # Le modele est CONSERVE sur le noeud : l'etude de pincement releve les
        # flux thermiques de la scene en lisant `_model` de chaque noeud
        # (`PinchAnalysis.stream_inventory`). Un modele jete apres calcul est
        # un flux invisible pour l'integration energetique.
        self._model = EVAP

        self.show_result("qevap", "%.3f" % (EVAP.Q_evap / 1000))
        self.show_result("tevap", "%.2f" % (EVAP.Tl_sat - 273.15))
        self.value = fluid_out(EVAP.Outlet)
        return self.value
