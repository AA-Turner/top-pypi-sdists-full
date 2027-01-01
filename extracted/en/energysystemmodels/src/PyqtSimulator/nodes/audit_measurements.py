# -*- coding: utf-8 -*-
"""Audit énergétique, estimations de terrain : charge d'un moteur, eau d'une tour, tirage thermique, bain ouvert.

Quatre nœuds autonomes (sans prise) construits depuis l'``INTERFACE`` des classes ; tous les résultats sont émis en signaux.
"""
from PyqtSimulator.calc_conf import (
    register_node, OP_NODE_COOLING_TOWER_WATER, OP_NODE_MOTOR_LOAD_ESTIMATE, OP_NODE_OPEN_TANK_LOSS,
    OP_NODE_STACK_INFILTRATION)
from PyqtSimulator.interface_node import InterfaceNode

from Building import StackInfiltration
from Electrical import MotorLoadEstimate
from HeatTransfer import OpenTankLoss
from ThermodynamicCycles.CoolingTower import CoolingTowerWaterBalance


@register_node(OP_NODE_MOTOR_LOAD_ESTIMATE)
class CalcNode_MotorLoadEstimate(InterfaceNode):
    MODELE = MotorLoadEstimate.Object
    icon = "icons/charge_moteur.svg"
    op_code = OP_NODE_MOTOR_LOAD_ESTIMATE
    op_title = "Charge d'un moteur (audit)"
    content_label_objname = "calc_node_motor_load_estimate"
    INPUTS = []
    OUTPUTS = []
    # Desai 2015, ex. 11.1 p. PDF 241 : 25 hp (18,65 kW), charge 0,8 et rendement 82,88 % publiés
    EXEMPLE = dict(P_nominal_kW=18.65, P_absorbee_kW=18.0, N_tr_min=1480.0, N_nominal_tr_min=1475.0, N_sync_tr_min=1500.0)


@register_node(OP_NODE_COOLING_TOWER_WATER)
class CalcNode_CoolingTowerWaterBalance(InterfaceNode):
    MODELE = CoolingTowerWaterBalance.Object
    icon = "icons/eau_tour_refroidissement.svg"
    op_code = OP_NODE_COOLING_TOWER_WATER
    op_title = "Eau d'une tour de refroidissement"
    content_label_objname = "calc_node_cooling_tower_water"
    INPUTS = []
    OUTPUTS = []
    # Ashok Kumar 2023 p. PDF 95 : 76 m³/h d'appoint à 2 cycles ; à 4 cycles, 25,3 m³/h de moins (38 imprimés : faux)
    EXEMPLE = dict(evaporation_input=38.0, cycles=2.0, cycles_after=4.0)


@register_node(OP_NODE_STACK_INFILTRATION)
class CalcNode_StackInfiltration(InterfaceNode):
    MODELE = StackInfiltration.Object
    icon = "icons/tirage_thermique.svg"
    op_code = OP_NODE_STACK_INFILTRATION
    op_title = "Infiltration par tirage thermique"
    content_label_objname = "calc_node_stack_infiltration"
    INPUTS = []
    OUTPUTS = []
    # Doty 2016 p. PDF 575 : 4 ft², 30 ft, 30 et 70 °F ; 1 884 cfm (3 201 m³/h) publiés
    EXEMPLE = dict(T_in_C=21.1111, T_out_C=-1.1111, area=0.371612, height=9.144)


@register_node(OP_NODE_OPEN_TANK_LOSS)
class CalcNode_OpenTankLoss(InterfaceNode):
    MODELE = OpenTankLoss.Object
    icon = "icons/bain_ouvert.svg"
    op_code = OP_NODE_OPEN_TANK_LOSS
    op_title = "Pertes d'un bain chaud ouvert"
    content_label_objname = "calc_node_open_tank_loss"
    INPUTS = []
    OUTPUTS = []
    # Çengel & Ghajar 2015, Example 14-14 p. 885-888 : 663 + 479 + 3 479 = 4 621 W publiés
    EXEMPLE = dict(T_bath_C=50.0, length=3.5, width=1.0, T_air_C=25.0, RH=0.52, T_walls_C=20.0, P_Pa=92000.0)
