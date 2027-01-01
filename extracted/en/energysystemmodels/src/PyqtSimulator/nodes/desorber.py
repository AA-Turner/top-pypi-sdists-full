# -*- coding: utf-8 -*-
"""Noeud Desorber (generateur) d'une machine a absorption -- tout couple.

Entree = solution riche en refrigerant. Sorties : 1 = solution pauvre, 2 = vapeur
de refrigerant (vers le condenseur)."""
from PyqtSimulator.calc_conf import register_node, OP_NODE_DESORBER
from PyqtSimulator.nodes.esm_node_helpers import CalcNode, fluid_out, fmt
from PyqtSimulator.nodes.absorption_helpers import (
    make_solution_port, solution_out, pair_of, PAIR_CHOICES)

from ThermodynamicCycles.Desorber.Desorber import Object as Desorber
from ThermodynamicCycles.FluidPort.FluidPort import FluidPort

# Saturée à T générateur : calcul d'avant le 23/12/2026, convention de Sun 1998 (éq. 17).
ETATS_VAPEUR = {"Surchauffée à P condenseur": "superheated", "Saturée à T générateur": "saturated"}


@register_node(OP_NODE_DESORBER)
class CalcNode_Desorber(CalcNode):
    icon = "icons/iso_desorbeur.svg"
    op_code = OP_NODE_DESORBER
    op_title = "Générateur (désorbeur)"
    content_label_objname = "calc_node_desorber"

    # Emplacement des sockets (editable) : ("side", y%, dx_px, dy_px).
    SOCKET_POS_INPUTS = [("center", 50, -37, -11)]
    SOCKET_POS_OUTPUTS = [("center", 50, 37, -33), ("center", 50, 37, -11)]
    SIGNAL_SOCKET_POS = ("center", 50, 0, 0)
    INPUTS = [2]
    OUTPUTS = [2, 1]           # sortie 1 = solution pauvre, sortie 2 = vapeur refrigerant
    HEIGHT = 320
    WIDTH = 250
    CHOICES = [
        ("pair", "Couple", PAIR_CHOICES, "LiBr-H2O"),
        ("vapeur", "Vapeur produite", list(ETATS_VAPEUR), "Surchauffée à P condenseur"),
    ]
    FIELDS = [
        ("tgen", "T° générateur (°C)", 90.0),
        ("pcond", "Pression condenseur (kPa)", 5.63),
    ]
    RESULTS = [
        ("wpoor", "Fraction réfrigérant pauvre (-)"),
        ("mref", "Débit réfrigérant (kg/s)"),
        ("qg", "Chaleur générateur (kW)"),
    ]

    def evalOperation(self, input1, input2):
        pair, name = pair_of(input1, self.choice("pair", "LiBr-H2O"))
        M = Desorber(); M.pair = pair
        M.T_gen_degC = self.num("tgen")
        M.P_cond_kPa = self.num("pcond")
        M.vapor_state = ETATS_VAPEUR[self.choice("vapeur", "Surchauffée à P condenseur")]
        a = make_solution_port(input1)
        M.Inlet.F = a.F; M.Inlet.T = a.T
        M.Inlet.w_refrig = a.w_refrig
        M.calculate()
        # Publie le modele pour le releve de flux du noeud << Etude de pincement >>
        self._model = M
        self.show_result("wpoor", fmt(M.w_poor, "%.4f"))
        self.show_result("mref", fmt(M.mdot_refrig, "%.5f"))
        self.show_result("qg", fmt(M.Qg_W, "%.3f", 1e-3))
        # Vapeur de refrigerant a la pression du CONDENSEUR (le port n'en avait
        # aucune : le condenseur aval aurait condense a la pression par defaut).
        # h = pair.h_vap(T_gen, P_cond) ou h_vap(T_gen) selon le choix, meme valeur que le bilan Qg du generateur ; pour
        # LiBr-H2O elle s'ecarte de CoolProp (eau, 5,63 kPa, 90 degC) de 1,2 kJ/kg
        # sur 2 669 (mesure le 10/11/2026), references d'enthalpie concordantes.
        # Les couples a l'ammoniac referencent h_vap a leur propre origine.
        # NH3-LiNO3 publie l'ecart a CoolProp (`h_offset_coolprop_kJ`, 345,67
        # kJ/kg) : la vapeur est convertie pour le circuit CoolProp aval
        # (06/12/2026 ; avant, le condenseur de la scene de Sun 1998 rendait
        # 12,49 kW pour 18,46). NH3-H2O ne le publie pas : ECART CONNU, documente.
        vapeur = FluidPort(fluid=M.Vapor_Outlet.fluid)
        vapeur.F = M.Vapor_Outlet.F
        vapeur.P = M.P_cond_kPa * 1000.0
        vapeur.h = M.Vapor_Outlet.h + getattr(pair, 'h_offset_coolprop_kJ', 0.0) * 1000.0
        self.value = [solution_out(M.Solution_Outlet, name, P_kPa=M.P_cond_kPa),
                      fluid_out(vapeur)]
        return self.value
