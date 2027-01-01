# -*- coding: utf-8 -*-
"""Nœud Chambre de mélange (Mixing_Chamber) : composant d'éjecteur.

Entrée 1 = flux primaire (issu de la tuyère), Entrée 2 = flux secondaire."""

from PyqtSimulator.calc_conf import register_node, OP_NODE_MIXING_CHAMBER
from PyqtSimulator.nodes.esm_node_helpers import CalcNode, make_fluid_port, fluid_out

from ThermodynamicCycles.Ejector import Mixing_Chamber
from ThermodynamicCycles.Connect import Fluid_connect

# Libellé affiché -> valeur de `Mixing_Chamber.Object.mixing_model` (mêmes libellés que le nœud Éjecteur).
MODELES_MELANGE = {"Pression constante (historique)": "constant_pressure",
                   "Section constante (Gicquel 2011)": "constant_area"}


@register_node(OP_NODE_MIXING_CHAMBER)
class CalcNode_MixingChamber(CalcNode):
    icon = "icons/iso_chambre_melange_ejecteur.svg"
    op_code = OP_NODE_MIXING_CHAMBER
    op_title = "Chambre de mélange"
    content_label_objname = "calc_node_mixing_chamber"

    # Emplacement des sockets (editable) : ("side", y%, dx_px, dy_px).
    # Alignes sur les branches du symbole en Y (icons/cta_melange_air.svg).
    SOCKET_POS_INPUTS = [("center", 50, -37, -20), ("center", 50, -37, 20)]
    SOCKET_POS_OUTPUTS = [("center", 50, 37, 0)]
    SIGNAL_SOCKET_POS = ("center", 50, 0, 0)
    INPUTS = [2, 2]
    OUTPUTS = [1]
    HEIGHT = 420
    CHOICES = [
        ("melange", "Modèle de mélange", list(MODELES_MELANGE), "Pression constante (historique)"),
    ]
    FIELDS = [
        ("em", "Rendement de mélange", 0.8),
        ("v1", "Vitesse primaire (m/s)", 100.0),
        ("v2e", "Vitesse du flux entraîné (m/s), section constante", 50.0),
    ]
    FIELD_VISIBILITY = {"v2e": [("melange", "!Pression constante (historique)")]}
    RESULTS = [
        ("v3", "Vitesse post-choc (m/s)"),
        ("mtot", "Débit total (kg/s)"),
        ("amel", "Section de mélange (mm²)"),
    ]

    def evalOperation(self, input1, input2):
        a = make_fluid_port(input1)
        b = make_fluid_port(input2)
        M = Mixing_Chamber.Object()
        Fluid_connect(M.Inlet_primary, a)
        Fluid_connect(M.Inlet_secondary, b)
        M.epsilon_m = self.num("em")
        M.v_1 = self.num("v1")
        M.mixing_model = MODELES_MELANGE[self.choice("melange", "Pression constante (historique)")]
        if M.mixing_model == "constant_area":
            # les deux flux entrent à la pression de mélange, chacun avec sa vitesse
            M.v_secondary = self.num("v2e")
        M.calculate()
        self._signal_model = M
        self.show_result("v3", "%.2f" % M.v_3)
        self.show_result("mtot", "%.4f" % M.m_total)
        self.show_result("amel", "" if M.A_mix is None else "%.1f" % (M.A_mix * 1e6))
        self.value = fluid_out(M.Outlet)
        return self.value
