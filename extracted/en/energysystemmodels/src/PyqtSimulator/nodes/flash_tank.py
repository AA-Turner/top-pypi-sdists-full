# -*- coding: utf-8 -*-
"""Nœud Ballon de flash et séparateur liquide-vapeur (FlashTank) : vapeur + liquide.

Sortie 1 = vapeur saturée, Sortie 2 = liquide saturé (à la pression du ballon).

Nœud unique depuis le 24/12/2026 (VB167) : un séparateur est un ballon de flash sans
détente. Choisir « Pression d'entrée (séparateur) » ; « La refuser » rend le refus
d'une entrée monophasique de l'ancien nœud 370, gardé pour les scènes enregistrées."""

from PyqtSimulator.calc_conf import register_node, OP_NODE_FLASHTANK
from PyqtSimulator.nodes.esm_node_helpers import CalcNode, make_fluid_port, fluid_out, fmt

from ThermodynamicCycles.FlashTank import FlashTank
from ThermodynamicCycles.Connect import Fluid_connect


@register_node(OP_NODE_FLASHTANK)
class CalcNode_FlashTank(CalcNode):
    icon = "icons/iso_ballon_flash.svg"
    op_code = OP_NODE_FLASHTANK
    op_title = "Ballon de flash / séparateur"
    HELP_TEXT = ("Sépare la vapeur et le liquide saturés. Ballon de flash : détente à la pression saisie. "
                 "Séparateur : à la pression d'entrée, sans détente.")
    content_label_objname = "calc_node_flash_tank"

    # Emplacement des sockets (editable) : ("side", y%, dx_px, dy_px).
    SOCKET_POS_INPUTS = [("center", 50, -37, -11)]
    SOCKET_POS_OUTPUTS = [("center", 50, 37, -33), ("center", 50, 37, -11)]
    SIGNAL_SOCKET_POS = ("center", 50, 0, 0)
    INPUTS = [2]
    OUTPUTS = [1, 1]
    HEIGHT = 320
    P_SAISIE, P_ENTREE = "Pression de flash saisie", "Pression d'entrée (séparateur)"
    PASSER, REFUSER = "La laisser passer", "La refuser"
    CHOICES = [
        ("pression", "Pression du ballon", [P_SAISIE, P_ENTREE], P_SAISIE),
        ("monophasique", "Entrée monophasique (rien à séparer)", [PASSER, REFUSER], PASSER),
    ]
    FIELDS = [
        ("pflash", "Pression de flash (bar)", 1.0),
    ]
    RESULTS = [
        ("x", "Fraction vapeur (-)"),
        ("tflash", "T° flash (°C)"),
        ("tsat", "T° saturation (°C)"),
        ("q", "Chaleur latente (kW)"),
    ]
    SIGNAL_LABELS = {
        "vapor_fraction": "Fraction vapeur (-)",
        "F_vapor_kg_s": "Débit vapeur (kg/s)",
        "F_liquid_kg_s": "Débit liquide (kg/s)",
        "T_degC": "Température de flash (°C)",
        "P_flash_bar": "Pression de flash (bar)",
        "Q_flash_kW": "Chaleur latente (kW)",
    }

    def evalOperation(self, input1, input2):
        self._model = None        # pas de modèle périmé publié si le calcul échoue
        a = make_fluid_port(input1)
        M = FlashTank.Object()
        Fluid_connect(M.Inlet, a)
        if self.choice("pression", self.P_SAISIE) == self.P_ENTREE:
            M.P_flash = None                       # séparateur : pas de détente
        else:
            M.P_flash = self.num("pflash") * 1e5   # le modèle attend des Pascals
        M.single_phase = "refuse" if self.choice("monophasique", self.PASSER) == self.REFUSER else "pass"
        M.calculate()
        self.show_result("tsat", fmt(M.T_sat_degC, "%.2f"))
        self.show_result("x", fmt(M.x, "%.4f"))
        self.show_result("tflash", fmt(M.T_flash_degC, "%.2f"))
        self.show_result("q", fmt(M.Q_flash_W, "%.3f", 1e-3))
        # signaux aux noms explicites (afficheur 921), lus sur le modèle calculé
        M.vapor_fraction = M.x
        M.F_vapor_kg_s = getattr(M.Outlet_vapor, "F", None)
        M.F_liquid_kg_s = getattr(M.Outlet_liquid, "F", None)
        M.T_degC = M.T_flash_degC
        p_ballon = M.P_flash if M.P_flash is not None else getattr(M.Outlet_vapor, "P", None)
        M.P_flash_bar = None if p_ballon is None else p_ballon / 1e5
        M.Q_flash_kW = None if M.Q_flash_W is None else M.Q_flash_W / 1000.0
        self._model = M
        self.value = [fluid_out(M.Outlet_vapor), fluid_out(M.Outlet_liquid)]
        return self.value
