# -*- coding: utf-8 -*-
"""Nœud Échangeur mono-canal (OneCanal_HEX) contre une paroi à T° imposée."""

from PyqtSimulator.calc_conf import register_node, OP_NODE_ONECANAL_HEX
from PyqtSimulator.nodes.esm_node_helpers import CalcNode, make_fluid_port, fluid_out

from ThermodynamicCycles.HEX import SingleStreamSurfaceDesignHEX
from ThermodynamicCycles.Connect import Fluid_connect


@register_node(OP_NODE_ONECANAL_HEX)
class CalcNode_OneCanalHEX(CalcNode):
    icon = "icons/iso_echangeur_monocanal.svg"
    op_code = OP_NODE_ONECANAL_HEX
    op_title = "Échangeur mono-canal"
    content_label_objname = "calc_node_onecanal_hex"
    # Emplacement des sockets (editable) : ("side", y%, dx_px, dy_px).
    SOCKET_POS_INPUTS = [("center", 50, -37, -11)]
    SOCKET_POS_OUTPUTS = [("center", 50, 37, -22)]
    SIGNAL_SOCKET_POS = ("center", 50, 0, 0)
    INPUTS = [2]
    OUTPUTS = [1]
    HEIGHT = 360
    FIELDS = [
        ("u", "Coeff global U (W/m²K)", 100.0),
        ("a", "Surface A (m²)", 1.0),
        ("twall", "T° paroi (°C)", 100.0),
        ("max_iter", "Itérations maximales", 50),
        ("tol", "Tolérance température (K)", 0.001),
    ]
    RESULTS = [
        ("q", "Puissance échangée (kW)"),
        ("to", "T° sortie (°C)"),
    ]

    def evalOperation(self, input1, input2):
        a = make_fluid_port(input1)
        M = SingleStreamSurfaceDesignHEX()
        Fluid_connect(M.Inlet, a)
        M.U = self.num("u")
        M.A = self.num("a")
        M.T_wall_degC = self.num("twall")
        M.max_iter = max(1, int(round(self.num("max_iter", 50))))
        M.tol = max(1e-12, self.num("tol", 0.001))
        M.calculate()
        # Le modele est CONSERVE sur le noeud : l'etude de pincement releve les
        # flux thermiques de la scene en lisant `_model` de chaque noeud
        # (`PinchAnalysis.stream_inventory`). Un modele jete apres calcul est
        # un flux invisible pour l'integration energetique.
        self._model = M

        self.show_result("q", "%.3f" % (M.Q_flow_W / 1000.0))
        self.show_result("to", "%.2f" % M.To_degC)
        self.value = fluid_out(M.Outlet)
        return self.value


