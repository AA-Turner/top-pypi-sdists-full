# -*- coding: utf-8 -*-
"""Nœud Échangeur DTLM (DTLM_HEX) : températures de sortie imposées -> UA.

Entrée 1 = flux chaud, Entrée 2 = flux froid.
Sortie 1 = flux chaud refroidi, Sortie 2 = flux froid réchauffé."""

from PyqtSimulator.calc_conf import register_node, OP_NODE_DTLM_HEX
from PyqtSimulator.nodes.esm_node_helpers import CalcNode, make_fluid_port, fluid_out, fmt

from ThermodynamicCycles.HEX import TwoStreamLMTDInverseDesignHEX
from ThermodynamicCycles.Connect import Fluid_connect


@register_node(OP_NODE_DTLM_HEX)
class CalcNode_DTLM_HEX(CalcNode):
    icon = "icons/iso_echangeur_dtlm.svg"
    op_code = OP_NODE_DTLM_HEX
    op_title = "Échangeur DTLM"
    content_label_objname = "calc_node_dtlm_hex"

    # Emplacement des sockets (editable) : ("side", y%, dx_px, dy_px).
    SOCKET_POS_INPUTS = [("center", 50, -37, -22), ("center", 50, -37, 0)]
    SOCKET_POS_OUTPUTS = [("center", 50, 37, -33), ("center", 50, 37, -11)]
    SIGNAL_SOCKET_POS = ("center", 50, 0, 0)
    INPUTS = [2, 2]
    OUTPUTS = [1, 1]
    HEIGHT = 380
    FIELDS = [
        ("t1o", "T° sortie chaud (°C)", 40.0),
        ("t2o", "T° sortie froid (°C)", 30.0),
        ("pdrop", "Perte de charge côté 1 (bar)", 0.0),
        ("pdrop2", "Perte de charge côté 2 (bar)", 0.0),
    ]
    RESULTS = [
        ("q", "Puissance (kW)"),
        ("ua", "Conductance UA (W/K)"),
        ("dtlm", "DTLM (K)"),
    ]

    def evalOperation(self, input1, input2):
        a = make_fluid_port(input1)
        b = make_fluid_port(input2)
        M = TwoStreamLMTDInverseDesignHEX()
        Fluid_connect(M.Inlet1, a)
        Fluid_connect(M.Inlet2, b)
        M.T1o = self.num("t1o")
        M.T2o = self.num("t2o")
        M.P_drop = self.num("pdrop") * 1e5
        M.P_drop_2 = self.num("pdrop2", 0.0) * 1e5
        # Les deux sorties étant imposées, le débit froid est l'inconnue du bilan :
        # le transmettre ferait lever la vérification de bilan (balance_rtol).
        M.Inlet2.F = None
        M.calculate()
        # Pression de sortie du côté 2 : celle du modèle (entrée moins `pdrop2`).
        # Le modèle ne fixe Outlet2.F que si Inlet2.F était None -> conservation de masse.
        if M.Outlet2.F is None:
            M.Outlet2.F = M.Inlet2.F
        # Le modele est CONSERVE sur le noeud : l'etude de pincement releve les
        # flux thermiques de la scene en lisant `_model` de chaque noeud
        # (`PinchAnalysis.stream_inventory`). Un modele jete apres calcul est
        # un flux invisible pour l'integration energetique.
        self._model = M

        self.show_result("q", fmt(M.Qth, "%.3f", 1e-3))
        self.show_result("ua", fmt(M.UA, "%.2f"))
        self.show_result("dtlm", fmt(M.DTLM, "%.2f"))
        self.value = [fluid_out(M.Outlet1), fluid_out(M.Outlet2)]
        return self.value
