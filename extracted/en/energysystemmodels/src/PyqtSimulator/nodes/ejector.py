# -*- coding: utf-8 -*-
"""Nœud Éjecteur (Ejector) : tuyère + mélange + diffuseur.

Entrée 1 = flux primaire (HP), Entrée 2 = flux secondaire entraîné (BP).

« Modèle de mélange » (24/12/2026) : « Pression constante (historique) » est le
calcul d'avant, inchangé ; « Section constante (Gicquel 2011) » est le modèle de
Li et Groll (Gicquel, Energy Systems, 2011, § 7.9.3, éq. 7.9.9 à 7.9.16), qui lit
en plus « P entrée mélange / P aspiration »."""

from PyqtSimulator.calc_conf import register_node, OP_NODE_EJECTOR
from PyqtSimulator.nodes.esm_node_helpers import CalcNode, make_fluid_port, fluid_out

from ThermodynamicCycles.Ejector import Ejector
from ThermodynamicCycles.Connect import Fluid_connect

# Libellé affiché -> valeur de `Ejector.Object.mixing_model`.
MODELES_MELANGE = {"Pression constante (historique)": "constant_pressure",
                   "Section constante (Gicquel 2011)": "constant_area"}


@register_node(OP_NODE_EJECTOR)
class CalcNode_Ejector(CalcNode):
    icon = "icons/iso_ejecteur_gaz.svg"
    op_code = OP_NODE_EJECTOR
    op_title = "Éjecteur"
    content_label_objname = "calc_node_ejector"

    # Emplacement des sockets (editable) : ("side", y%, dx_px, dy_px).
    SOCKET_POS_INPUTS = [("center", 50, -37, -22), ("center", 50, -37, 0)]
    SOCKET_POS_OUTPUTS = [("center", 50, 37, -22)]
    SIGNAL_SOCKET_POS = ("center", 50, 0, 0)
    INPUTS = [2, 2]
    OUTPUTS = [1]
    HEIGHT = 470
    CHOICES = [
        ("melange", "Modèle de mélange", list(MODELES_MELANGE), "Pression constante (historique)"),
    ]
    FIELDS = [
        ("es", "Rendement tuyère", 0.7),
        ("em", "Rendement mélange", 0.8),
        ("ed", "Rendement diffuseur", 0.7),
        ("area", "Section tuyère (m²)", 1e-3),
        ("fpb", "P entrée mélange / P aspiration (section constante)", 0.98),
    ]
    RESULTS = [
        ("er", "Taux d'entraînement (-)"),
        ("cr", "Taux de compression (-)"),
        ("pmix", "Pression de mélange (bar)"),
    ]

    def evalOperation(self, input1, input2):
        a = make_fluid_port(input1)
        b = make_fluid_port(input2)
        M = Ejector.Object()
        Fluid_connect(M.Inlet_primary, a)
        Fluid_connect(M.Inlet_secondary, b)
        M.epsilon_s = self.num("es")
        M.epsilon_m = self.num("em")
        M.epsilon_d = self.num("ed")
        M.A_nozzle = self.num("area")
        M.mixing_model = MODELES_MELANGE[self.choice("melange", "Pression constante (historique)")]
        M.suction_pressure_factor = self.num("fpb", 0.98)
        M.calculate()
        self._signal_model = M
        self.show_result("er", "%.3f" % M.entrainment_ratio)
        self.show_result("cr", "%.3f" % M.compression_ratio)
        self.show_result("pmix", "%.4f" % (M.P_mix / 1e5))
        self.value = fluid_out(M.Outlet)
        return self.value
