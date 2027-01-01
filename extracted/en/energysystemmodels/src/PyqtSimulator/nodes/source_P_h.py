# -*- coding: utf-8 -*-
"""Nœud Source_P_h : source de fluide thermodynamique paramétrée en (P, h)
(fluide, débit, enthalpie, pression imposés directement)."""

from PyqtSimulator.calc_conf import register_node, OP_NODE_INPUT_P_h
from PyqtSimulator.nodes.esm_node_helpers import CalcNode, COOLPROP_FLUIDS


@register_node(OP_NODE_INPUT_P_h)
class CalcNode_Input(CalcNode):
    icon = "icons/iso_source_p_h.svg"
    op_code = OP_NODE_INPUT_P_h
    op_title = "Source_P_h"
    content_label_objname = "calc_node_input_p_h"

    
    STATUS_ICON_POS = (-10, -10)
    STATUS_ICON_SIZE = 24
    SYMBOL_CLICK_FULL_SURFACE = False

    SOCKET_POS_OUTPUTS = [("right", 50, 50)]

    INPUTS = []
    OUTPUTS = [3]
    HEIGHT = 300
    CHOICES = [
        ("fluid", "Type de fluide", COOLPROP_FLUIDS, "water"),
    ]
    FIELDS = [
        ("f", "débit (kg/s)", 0.27777777),
        ("h", "enthalpie (kJ/kg)", 500),
        ("p", "Pression (bar)", 1.01325),
    ]

    # Libellés métier des signaux lus par l'afficheur multi-signaux (item 2f).
    SIGNAL_LABELS = {
        "F_kgs": "Débit (kg/s)",
        "P_bar": "Pression (bar)",
        "h_kJ_kg": "Enthalpie (kJ/kg)",
        "T_degC": "Température (°C)",
    }

    @property
    def _signal_model(self):
        """État publié de la source : (F, P, h) saisis et T déduite par CoolProp
        à (P, h). T vaut None si CoolProp ne peut pas la calculer (état hors
        domaine) : jamais de valeur inventée."""
        from types import SimpleNamespace
        try:
            F, P, h = self.num("f"), self.num("p"), self.num("h")
        except Exception:
            return None
        T = None
        try:
            from ThermodynamicCycles.FluidPort.FluidPort import ThermoPropsSI
            T = float(ThermoPropsSI("T", "P", P * 1e5, "H", h * 1e3, self.choice("fluid"))) - 273.15
        except Exception:
            T = None
        return SimpleNamespace(F_kgs=float(F), P_bar=float(P), h_kJ_kg=float(h), T_degC=T)

    def evalImplementation(self):
        s_h = self.num("h")
        s_P = self.num("p")
        s_F_kgs = self.num("f")
        s_fluid = self.choice("fluid")

        self.h = s_h
        self.value = [s_fluid, s_F_kgs, s_P, self.h]

        self.markDirty(False)
        self.markInvalid(False)
        self.markDescendantsInvalid(False)
        self.markDescendantsDirty()
        self.grNode.setToolTip("")
        self.evalChildren()
        return self.value
