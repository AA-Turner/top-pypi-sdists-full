# -*- coding: utf-8 -*-
"""Audit énergétique, production de froid : free-cooling à eau par la tour de refroidissement.

Nœud autonome (sans prise) construit depuis l'``INTERFACE`` de la classe ; tous les résultats sont émis en signaux.
"""
from PyqtSimulator.calc_conf import register_node, OP_NODE_WATERSIDE_ECONOMIZER
from PyqtSimulator.interface_node import InterfaceNode

from ThermodynamicCycles.CoolingTower import WatersideEconomizer


@register_node(OP_NODE_WATERSIDE_ECONOMIZER)
class CalcNode_WatersideEconomizer(InterfaceNode):
    MODELE = WatersideEconomizer.Object
    icon = "icons/free_cooling_eau.svg"
    op_code = OP_NODE_WATERSIDE_ECONOMIZER
    op_title = "Free-cooling à eau"
    content_label_objname = "calc_node_waterside_economizer"
    INPUTS = []
    OUTPUTS = []
    # Doty 2016, fig. 9-14 p. PDF 303-305 : 21 160 kWh/an publiés ; 0,6 et 0,08 kW/ton, 72,7 et 36,4 tons
    EXEMPLE = dict(wet_bulb_table={2.9444: 380, 1.1111: 325}, load_kW=[255.77, 127.89], T_supply_C=8.8889,
                   hx_pinch_K=1.1111, pump_heat_K=0.5556, tower_approach_K=4.2, chiller_COP=5.8614,
                   tower_fan_ratio=0.022748, tower_design_approach_K=5.0, T_condenser_C=21.1111)
