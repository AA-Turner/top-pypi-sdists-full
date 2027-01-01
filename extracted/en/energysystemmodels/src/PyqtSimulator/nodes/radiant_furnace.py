# -*- coding: utf-8 -*-
"""Rayonnement des fumées et foyer bien mélangé : trois nœuds construits depuis l'``INTERFACE`` des classes.

Pré-remplis avec un cas publié : Cengel et Ghajar 2015 (exemples 13-14 et 13-15), VDI Heat Atlas 2010 (K5 § 3.2).
"""
from PyqtSimulator.calc_conf import (
    register_node, OP_NODE_FLUE_GAS_RADIATION, OP_NODE_RADIANT_FURNACE, OP_NODE_RADIANT_FURNACE_DESIGN)
from PyqtSimulator.interface_node import InterfaceNode

from ThermodynamicCycles.FlueGasRadiation import FlueGasRadiation
from ThermodynamicCycles.RadiantFurnace import RadiantFurnace
from ThermodynamicCycles.RadiantFurnace import RadiantFurnaceDesign

#: VDI Heat Atlas 2010, K5 § 3.2 p. 1010-1011 : méthane 117 MW, 30 % d'excès d'air, parois à 700 K
_VDI = dict(Q_fuel_W=117e6, F_gas_kg_s=54.319, cp_gas=1260.3, T_wall_degC=426.85, eps_wall=0.8, h_conv=5.8, P_gas=1e5,
            y_CO2=0.074, y_H2O=0.158, y_O2=0.044, radiation='émissivité donnée', eps_gas_given=0.291, alpha_gas_given=0.543)


@register_node(OP_NODE_FLUE_GAS_RADIATION)
class CalcNode_FlueGasRadiation(InterfaceNode):
    MODELE = FlueGasRadiation.Object
    icon = "icons/iso_rayonnement_fumees.svg"
    op_code = OP_NODE_FLUE_GAS_RADIATION
    op_title = "Rayonnement des fumées (CO2, H2O)"
    content_label_objname = "calc_node_flue_gas_radiation"
    INPUTS = []
    OUTPUTS = []
    # Cengel 2015, exemples 13-14 et 13-15 p. 807-809 : cylindre 5 x 5 m, 1 200 K, 2 atm, paroi noire à 600 K
    EXEMPLE = dict(y_CO2=0.05, y_H2O=0.08, P_gas=202650.0, T_gas_degC=926.85, T_wall_degC=326.85, eps_wall=1.0,
                   dimension=5.0, A_wall=118.0, shape='cylindre H = D (diamètre)')


@register_node(OP_NODE_RADIANT_FURNACE)
class CalcNode_RadiantFurnace(InterfaceNode):
    MODELE = RadiantFurnace.Object
    icon = "icons/iso_foyer_rayonnant.svg"
    op_code = OP_NODE_RADIANT_FURNACE
    op_title = "Foyer de four ou de chaudière (existant)"
    content_label_objname = "calc_node_radiant_furnace"
    SOCKET_POS_OUTPUTS = [("right", 50, 0, 0)]
    INPUTS = []
    OUTPUTS = [2]
    ENTREES_FACULTATIVES = ('Outlet',)               # fumées sans composition : prise vide, pas d'erreur
    EXEMPLE = dict(_VDI, A_cooled=350.0)


@register_node(OP_NODE_RADIANT_FURNACE_DESIGN)
class CalcNode_RadiantFurnaceDesign(InterfaceNode):
    MODELE = RadiantFurnaceDesign.Object
    icon = "icons/iso_foyer_rayonnant_dim.svg"
    op_code = OP_NODE_RADIANT_FURNACE_DESIGN
    op_title = "Foyer de four ou de chaudière (dimensionnement)"
    content_label_objname = "calc_node_radiant_furnace_design"
    SOCKET_POS_OUTPUTS = [("right", 50, 0, 0)]
    INPUTS = []
    OUTPUTS = [2]
    ENTREES_FACULTATIVES = ('Outlet',)
    EXEMPLE = dict(_VDI, T_out_design_degC=1293.85, height_ratio=3.0)
