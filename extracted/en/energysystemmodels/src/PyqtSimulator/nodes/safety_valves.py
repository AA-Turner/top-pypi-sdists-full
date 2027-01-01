# -*- coding: utf-8 -*-
"""Soupape de sûreté et détendeur autonome : quatre nœuds à raccords construits depuis l'``INTERFACE`` des classes.

Pré-remplis avec un cas publié : Crosby 1997 (TP-V300), ANSI/ISA-75.01.01-2002, BREF Efficacité énergétique 2009.
"""
from PyqtSimulator.calc_conf import (
    register_node, OP_NODE_PRESSURE_REDUCING_VALVE, OP_NODE_PRESSURE_REDUCING_VALVE_DESIGN,
    OP_NODE_SAFETY_RELIEF_VALVE, OP_NODE_SAFETY_RELIEF_VALVE_DESIGN)
from PyqtSimulator.interface_node import InterfaceNode

from ThermodynamicCycles.Hydraulic import PressureReducingValve
from ThermodynamicCycles.Hydraulic import PressureReducingValveDesign
from ThermodynamicCycles.Hydraulic import SafetyReliefValve
from ThermodynamicCycles.Hydraulic import SafetyReliefValveDesign


@register_node(OP_NODE_SAFETY_RELIEF_VALVE)
class CalcNode_SafetyReliefValve(InterfaceNode):
    MODELE = SafetyReliefValve.Object
    icon = "icons/iso_soupape_surete.svg"
    op_code = OP_NODE_SAFETY_RELIEF_VALVE
    op_title = "Soupape de sûreté (existante)"
    content_label_objname = "calc_node_safety_relief_valve"
    SOCKET_POS_INPUTS = [("left", 50, 0, 0)]
    SOCKET_POS_OUTPUTS = [("right", 50, 0, 0)]
    INPUTS = [2]
    OUTPUTS = [1]
    # Crosby 1997, p. 6-6 ex. 1 : orifice K retenu pour 9 750 kg/h de vapeur saturée à 1 550 kPa
    EXEMPLE = dict(A_mm2=1186.0, P_set=1550e3, P_atm=101e3)


@register_node(OP_NODE_SAFETY_RELIEF_VALVE_DESIGN)
class CalcNode_SafetyReliefValveDesign(InterfaceNode):
    MODELE = SafetyReliefValveDesign.Object
    icon = "icons/iso_soupape_surete_dim.svg"
    op_code = OP_NODE_SAFETY_RELIEF_VALVE_DESIGN
    op_title = "Soupape de sûreté (dimensionnement)"
    content_label_objname = "calc_node_safety_relief_valve_design"
    SOCKET_POS_INPUTS = [("left", 50, 0, 0)]
    SOCKET_POS_OUTPUTS = [("right", 50, 0, 0)]
    INPUTS = [2]
    OUTPUTS = [1]
    # Crosby 1997, p. 6-6 ex. 1 : 9 750 kg/h de vapeur saturée, 1 054 mm2, orifice K
    EXEMPLE = dict(P_set=1550e3, P_atm=101e3)


@register_node(OP_NODE_PRESSURE_REDUCING_VALVE)
class CalcNode_PressureReducingValve(InterfaceNode):
    MODELE = PressureReducingValve.Object
    icon = "icons/iso_detendeur_autonome.svg"
    op_code = OP_NODE_PRESSURE_REDUCING_VALVE
    op_title = "Détendeur autonome (existant)"
    content_label_objname = "calc_node_pressure_reducing_valve"
    SOCKET_POS_INPUTS = [("left", 50, 0, 0)]
    SOCKET_POS_OUTPUTS = [("right", 50, 0, 0)]
    INPUTS = [2]
    OUTPUTS = [1]
    # BREF 2009, p. 339 : vapeur de 40 à 8 kg/cm2, 45 000 kg/h ; Kvs et xT (ISA table 2) ajoutés
    EXEMPLE = dict(P_out_set=784532.0, Kvs=160.0, x_T=0.72)


@register_node(OP_NODE_PRESSURE_REDUCING_VALVE_DESIGN)
class CalcNode_PressureReducingValveDesign(InterfaceNode):
    MODELE = PressureReducingValveDesign.Object
    icon = "icons/iso_detendeur_autonome_dim.svg"
    op_code = OP_NODE_PRESSURE_REDUCING_VALVE_DESIGN
    op_title = "Détendeur autonome (dimensionnement)"
    content_label_objname = "calc_node_pressure_reducing_valve_design"
    SOCKET_POS_INPUTS = [("left", 50, 0, 0)]
    SOCKET_POS_OUTPUTS = [("right", 50, 0, 0)]
    INPUTS = [2]
    OUTPUTS = [1]
    # ANSI/ISA-75.01.01-2002, exemple 3 p. 59-60 : CO2, 680 -> 310 kPa, Kv 62,7 m3/h
    EXEMPLE = dict(P_out_set=310e3, x_T=0.60, k_gas=1.30)
