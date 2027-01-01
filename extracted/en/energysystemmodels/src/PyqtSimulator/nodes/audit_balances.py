# -*- coding: utf-8 -*-
"""Audit énergétique, bilans annuels : chauffage par degrés-jours, cogénération contre production séparée.

Deux nœuds autonomes (sans prise) construits depuis l'``INTERFACE`` des classes ; tous les résultats sont émis en signaux.
"""
from PyqtSimulator.calc_conf import register_node, OP_NODE_COGENERATION_BALANCE, OP_NODE_DEGREE_DAY_HEATING
from PyqtSimulator.interface_node import InterfaceNode

from Building import DegreeDayHeating
from Facture import CogenerationBalance


@register_node(OP_NODE_DEGREE_DAY_HEATING)
class CalcNode_DegreeDayHeating(InterfaceNode):
    MODELE = DegreeDayHeating.Object
    icon = "icons/degres_jours.svg"
    op_code = OP_NODE_DEGREE_DAY_HEATING
    op_title = "Chauffage par degrés-jours"
    content_label_objname = "calc_node_degree_day_heating"
    INPUTS = []
    OUTPUTS = []
    # Beggs 2009, ex. 10.4 p. PDF 201-203 : 190 kW à −3 °C, 2 354 degrés-jours, 70 % ; 461 636 kWh/an publiés
    EXEMPLE = dict(design_power_kW=190.0, T_out_design_C=-3.0, T_in_C=21.0, degree_days=2354.0, base_C=15.5,
                   week_factor=0.85, response_factor=0.85, efficiency=0.70, energy_price=0.015)


@register_node(OP_NODE_COGENERATION_BALANCE)
class CalcNode_CogenerationBalance(InterfaceNode):
    MODELE = CogenerationBalance.Object
    icon = "icons/cogeneration.svg"
    op_code = OP_NODE_COGENERATION_BALANCE
    op_title = "Cogénération ou production séparée"
    content_label_objname = "calc_node_cogeneration_balance"
    INPUTS = []
    OUTPUTS = []
    # Beggs 2009, ex. 12.3 (b) p. PDF 256-258 : 130 kW électriques, 53 903,57 £/an et 3,8 ans publiés
    EXEMPLE = dict(P_elec_kW=130.0, engine_efficiency=0.30, generator_efficiency=0.95, heat_recovery=0.70, hours=5130.0,
                   electricity_demand=830000.0, heat_demand=2600000.0, boiler_efficiency=0.70, fuel_price=0.009,
                   electricity_price=0.05, export_price=0.03, maintenance_price=0.009, boiler_maintenance_price=0.001,
                   investment=90500.0)
