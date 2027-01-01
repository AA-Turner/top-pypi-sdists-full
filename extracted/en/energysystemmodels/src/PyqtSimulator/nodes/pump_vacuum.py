# -*- coding: utf-8 -*-
"""Adaptation de pompe, circulateur régulé et vide (VB103) : nœuds construits depuis l'INTERFACE.

Champs, choix et résultats viennent de l'``INTERFACE`` de chaque classe
(``PyqtSimulator.interface_node``) ; chaque nœud est pré-rempli avec le cas publié indiqué.
"""
from PyqtSimulator.calc_conf import (
    register_node, OP_NODE_PUMP_SELECTION_DESIGN,
    OP_NODE_CONTROLLED_CIRCULATOR,
    OP_NODE_VACUUM_SUCTION_LOAD,
    OP_NODE_LIQUID_RING_VACUUM_PUMP,
    OP_NODE_VACUUM_VESSEL_PUMP_DOWN)
from PyqtSimulator.interface_node import InterfaceNode

from ThermodynamicCycles.Pump import PumpSelectionDesign
from ThermodynamicCycles.Pump import ControlledCirculator
from ThermodynamicCycles.Pump import VacuumSuctionLoad
from ThermodynamicCycles.Pump import LiquidRingVacuumPump
from ThermodynamicCycles.Pump import VacuumVesselPumpDown


@register_node(OP_NODE_PUMP_SELECTION_DESIGN)
class CalcNode_PumpSelectionDesign(InterfaceNode):
    MODELE = PumpSelectionDesign.Object
    icon = "icons/iso_pompe_dim.svg"
    op_code = OP_NODE_PUMP_SELECTION_DESIGN
    op_title = "Adaptation de pompe (vitesse ou rognage)"
    content_label_objname = "calc_node_pump_selection_design"
    INPUTS = []
    OUTPUTS = []
    # Rishel 2006, p. 602-604 : 800 gal/min à 85 ft, vitesse 1593 tr/min
    EXEMPLE = dict(X_F=[0, 22.712, 45.425, 68.137, 90.85, 113.562,
                        136.275, 158.987, 181.7, 204.412, 227.125, 249.837],
                   Y_hmt=[36.576, 36.515, 36.3322, 36.0274, 35.6006, 35.052,
                        34.3814, 33.589, 32.6746, 31.6382, 30.48, 29.1998],
                   N_ref=1770.0, D_ref=0.254, Q_req=181.7, H_req=25.908, H_static=6.096, exponent=1.9, rho=998.0,
                   correction='aucune')


@register_node(OP_NODE_CONTROLLED_CIRCULATOR)
class CalcNode_ControlledCirculator(InterfaceNode):
    MODELE = ControlledCirculator.Object
    #: modèle neuf à chaque calcul, sans lecture d'un autre nœud : épargné à lectures identiques
    MEMO_EVAL = True
    icon = "icons/iso_circulateur.svg"
    op_code = OP_NODE_CONTROLLED_CIRCULATOR
    op_title = "Circulateur à pression régulée"
    content_label_objname = "calc_node_controlled_circulator"
    SOCKET_POS_INPUTS = [("left", 50, 0, 0)]
    SOCKET_POS_OUTPUTS = [("right", 50, 0, 0)]
    INPUTS = [2]
    OUTPUTS = [1]
    # Rishel 2006, table 10.1 p. 285 : 900 gal/min, 30,7 ft, 8,2 hp
    EXEMPLE = dict(X_F=[0, 164.438, 210.317, 253.13, 281.408,
                        301.508, 317.407, 327.06, 335.009, 340.687, 427.903],
                   Y_hmt=[42.9768, 37.7952, 37.1856, 35.6616, 34.4424,
                        33.2232, 32.6136, 31.6992, 31.0896, 30.48, 23.4696],
                   Y_eta=[0, 0.7, 0.775, 0.825, 0.855,
                        0.863, 0.871, 0.872, 0.871, 0.87, 0.74],
                   N_ref=1760.0, mode='quadratique', Q_set=340.687, H_set=14.8742, H_zero=6.096, exponent=1.9347)


@register_node(OP_NODE_VACUUM_SUCTION_LOAD)
class CalcNode_VacuumSuctionLoad(InterfaceNode):
    MODELE = VacuumSuctionLoad.Object
    icon = "icons/iso_pompe_vide_consigne.svg"
    op_code = OP_NODE_VACUUM_SUCTION_LOAD
    op_title = "Débit à aspirer sous vide"
    content_label_objname = "calc_node_vacuum_suction_load"
    INPUTS = []
    OUTPUTS = []
    # Bannwarth 2005, ex. 1.18 : 12 kg/h d'air saturé à 35 °C et 100 mbar, 241,84 m3/h
    EXEMPLE = dict(m_dot=[12.0 / 3600], M=[29.0], P_suction=1e4, T_suction=35.0, saturation='sature')


@register_node(OP_NODE_LIQUID_RING_VACUUM_PUMP)
class CalcNode_LiquidRingVacuumPump(InterfaceNode):
    MODELE = LiquidRingVacuumPump.Object
    icon = "icons/iso_pompe_anneau.svg"
    op_code = OP_NODE_LIQUID_RING_VACUUM_PUMP
    op_title = "Pompe à vide à anneau liquide"
    content_label_objname = "calc_node_liquid_ring_vacuum_pump"
    INPUTS = []
    OUTPUTS = []
    # Bannwarth 2005, fig. 3-38 p. 193 : 3,6 kW isotherme à 0,4 fois la pression de refoulement
    EXEMPLE = dict(X_P=[20260.0, 40520.0, 60780.0], Y_S=[288.0, 342.0, 350.0], Y_W=[9280.0, 8840.0, 8360.0],
                   P_suction=40520.0, P_discharge=101300.0)


@register_node(OP_NODE_VACUUM_VESSEL_PUMP_DOWN)
class CalcNode_VacuumVesselPumpDown(InterfaceNode):
    MODELE = VacuumVesselPumpDown.Object
    icon = "icons/iso_pompe_vide_mesure.svg"
    op_code = OP_NODE_VACUUM_VESSEL_PUMP_DOWN
    op_title = "Vidage d'une enceinte sous vide"
    content_label_objname = "calc_node_vacuum_vessel_pump_down"
    INPUTS = []
    OUTPUTS = []
    # Bannwarth 2005, ex. 6.1 p. 333 : 0,5 m3 en 9,86 min
    EXEMPLE = dict(V=0.5, P_end=1.333224, X_P=[0.0, 6666.12], Y_S=[150.0, 10.0])
