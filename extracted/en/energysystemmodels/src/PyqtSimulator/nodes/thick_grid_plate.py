# -*- coding: utf-8 -*-
"""Nœud Plaque perforée épaisse.

Modèle : ``ThermodynamicCycles.Hydraulic.ThickGridPlate`` (tau lu dans la colonne imprimée du Diagr. 8.3 depuis le 08/12/2026). Le coefficient tau
dépend de l'épaisseur relative l/dh : une plaque épaisse ne se comporte pas
comme un diaphragme mince. Le frottement dans les perçages est compté par
``lambda_fric``, il n'est pas négligé.
"""

from PyqtSimulator.calc_conf import register_node, OP_NODE_THICK_GRID_PLATE
from PyqtSimulator.nodes.esm_node_helpers import CalcNode, make_fluid_port, fluid_out

from ThermodynamicCycles.Hydraulic import ThickGridPlate
from ThermodynamicCycles.Connect import Fluid_connect


@register_node(OP_NODE_THICK_GRID_PLATE)
class CalcNode_ThickGridPlate(CalcNode):
    icon = "icons/iso_plaque_perforee.svg"
    op_code = OP_NODE_THICK_GRID_PLATE
    op_title = "Plaque perforée épaisse"
    content_label_objname = "calc_node_thick_grid_plate"

    SOCKET_POS_INPUTS = [("center", 50, -35, 0)]
    SOCKET_POS_OUTPUTS = [("center", 50, 35, 0)]
    SIGNAL_SOCKET_POS = ("center", 50, 0, 0)
    INPUTS = [2]
    OUTPUTS = [1]
    HEIGHT = 540

    FIELDS = [
        ("dmm", "Diamètre (mm)", 100.0),
        ("far", "Taux de vide f = F0/F1 (-)", 0.60),
        ("lsurdh", "Épaisseur relative l/dh (-)", 0.20),
        ("lamfric", "lambda de frottement des perçages (-)", 0.02),
        ("hbcorr", "Corrections handbook (0 = non, 1 = oui)", 0.0),
        ("hbrough", "Multiplicateur de rugosité (0 = auto)", 0.0),
        ("hbaspect", "Rapport de section a/b (0 = sans objet)", 0.0),
        ("tauover", "tau imposé (0 = calculé par le modèle)", 0.0),
    ]
    RESULTS = [
        ("v", "Vitesse (m/s)"),
        ("tau", "Coefficient tau (-)"),
        ("xi", "Coefficient zeta (-)"),
        ("dp", "Perte de charge (Pa)"),
        ("pout", "Pression sortie (bar)"),
    ]

    def evalOperation(self, input1, input2):
        a = make_fluid_port(input1)
        m = ThickGridPlate.Object()
        Fluid_connect(m.Inlet, a)
        m.d_hyd = self.num("dmm") / 1000.0
        m.free_area_ratio = self.num("far")
        m.l_over_dh = self.num("lsurdh")
        m.lambda_fric = self.num("lamfric")
        m.apply_handbook_corrections = self.num("hbcorr") >= 0.5
        hb_rough = self.num("hbrough")
        m.handbook_roughness_multiplier = hb_rough if hb_rough > 0 else None
        hb_aspect = self.num("hbaspect")
        m.handbook_aspect_ratio = hb_aspect if hb_aspect > 0 else None
        tau_over = self.num("tauover")
        m.tau_override = tau_over if tau_over > 0 else None
        m.calculate()
        self._model = m

        self.show_result("v", "%.3f" % (m.V or 0.0))
        self.show_result("tau", "%.4f" % (m.tau or 0.0))
        self.show_result("xi", "%.4f" % (m.ksi_loc or 0.0))
        self.show_result("dp", "%.2f" % (m.delta_P or 0.0))
        self.show_result("pout", "%.5f" % ((m.Outlet.P or 0.0) / 1e5))
        self.value = fluid_out(m.Outlet)
        return self.value
