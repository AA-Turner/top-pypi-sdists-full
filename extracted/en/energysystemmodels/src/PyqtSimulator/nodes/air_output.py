# -*- coding: utf-8 -*-
"""Nœud AirOutput : puits terminal d'air humide (affiche l'état du flux)."""

from PyqtSimulator.calc_conf import register_node, OP_NODE_AIR_OUTPUT
from PyqtSimulator.nodes.esm_node_helpers import CalcNode

from AHU.air_humide import air_humide


@register_node(OP_NODE_AIR_OUTPUT)
class CalcNode_AirOutput(CalcNode):
    icon = "icons/cta_air_outlet.svg"
    op_code = OP_NODE_AIR_OUTPUT
    op_title = "AirOutput"
    content_label_objname = "calc_node_air_output"


    # Socket d'entrée. Astuce : côté "center" = centre exact (insensible à la
    # rotation) ; sinon "left"/"right" + dx/dy en px écran (+ = droite / bas).
    SOCKET_POS_INPUTS = [("center", 50, 15, 0)]
    
    INPUTS = [1]
    OUTPUTS = []
    # « Simuler » remonte depuis les terminaux : sans ce drapeau, une chaîne d'air
    # finissant par des sorties air n'était jamais calculée (item 2j, 2026-11-23 :
    # récupérateur 470 sans modèle ni signal dès ses deux sorties branchées).
    TERMINAL_EVAL = True
    HEIGHT = 200
    RESULTS = [
        ("w", "Humidité absolue (g/kg-as)"),
        ("fkg", "Débit (kg/h)"),
        ("p", "Pression (bar)"),
        ("h", "Enthalpie (kJ/kg-as)"),
        ("t", "Température (°C)"),
        ("rh", "Humidité relative (%)"),
    ]

    def evalImplementation(self):
        input_node, out_idx = self.getInputWithSocketIndex(0)
        if not input_node:
            self.grNode.setToolTip("Input is not connected")
            self.markInvalid()
            return

        val = input_node.eval(out_idx)
        if val is None:
            self.grNode.setToolTip("Input is NaN")
            self.markInvalid()
            return

        self.T = air_humide.Air_T_db(h=val[3], w=val[0])
        self.RH = air_humide.Air_RH(Pv_sat=air_humide.Air_Pv_sat(self.T), w=val[0], P=val[2] * 100000)

        self.show_result("w", "%.2f g/kg-as" % val[0])
        self.show_result("fkg", "%.1f kg/h" % (val[1] * 3600))
        self.show_result("p", "%.3f bar" % val[2])
        self.show_result("h", "%.3f kJ/kg-as" % val[3])
        self.show_result("t", "%.1f °C" % self.T)
        self.show_result("rh", "%.1f %%" % self.RH)

        self.markInvalid(False)
        self.markDirty(False)
        self.grNode.setToolTip("")
        self.value = val
        return val
