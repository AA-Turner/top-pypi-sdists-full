# -*- coding: utf-8 -*-
"""Nœud Air Supply : source d'air humide (débit volumique, T, RH, P imposés)."""

from PyqtSimulator.calc_conf import register_node, OP_NODE_AIR_INPUT
from PyqtSimulator.nodes.esm_node_helpers import CalcNode

from AHU import FreshAir
from AHU.air_humide import air_humide


@register_node(OP_NODE_AIR_INPUT)
class CalcNode_AirInput(CalcNode):
    icon = "icons/cta_air_inlet.svg"
    op_code = OP_NODE_AIR_INPUT
    op_title = "Air Supply"
    content_label_objname = "calc_node_air_input"

    
    # Socket de sortie place sur le bord gauche de l'icone, a mi-hauteur.
    SOCKET_POS_OUTPUTS = [("left", 50, 0, 0)]

    INPUTS = []
    OUTPUTS = [3]
    HEIGHT = 300
    FIELDS = [
        ("vflow", "Air humide (m3/h)", 3000),
        ("t", "Température (°C)", 15),
        ("rh", "RH (%)", 100),
        ("p", "Pression (bar)", 1.01325),
    ]
    # Affichage seul (VA42) : état calculé par FreshAir, aucun calcul modifié.
    RESULTS = [
        ("w", "Teneur en eau (g/kg as)"),
        ("h", "Enthalpie (kJ/kg as)"),
        ("fdry", "Débit d'air sec (kg/s)"),
    ]

    def evalImplementation(self):
        s_T = self.num("t")
        s_P = self.num("p")
        s_RH = self.num("rh")
        s_F_kgs = self.num("vflow") * air_humide.Air_rho_hum(s_T, s_RH, s_P * 1e5) / 3600  # kg/s

        self.AN = FreshAir.Object()
        self.AN.F_m3h = self.num("vflow")
        self.AN.P = s_P * 1e5
        self.AN.T = s_T
        self.AN.RH = s_RH
        self.AN.calculate()
        self._signal_model = self.AN

        self.value = [self.AN.w, s_F_kgs, s_P, self.AN.h]
        self.show_result("w", "%.4f" % self.AN.w)
        self.show_result("h", "%.4f" % self.AN.h)
        self.show_result("fdry", "%.5f" % (s_F_kgs / (1.0 + self.AN.w / 1000.0)))

        self.markDirty(False)
        self.markInvalid(False)
        self.markDescendantsInvalid(False)
        self.markDescendantsDirty()
        self.grNode.setToolTip("")
        self.evalChildren()
        return self.value
