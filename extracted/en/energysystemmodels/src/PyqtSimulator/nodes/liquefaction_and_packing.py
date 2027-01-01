# -*- coding: utf-8 -*-
"""Liquéfacteur de gaz, colonne à garnissage (état, diamètre, hauteur) et distillation discontinue.

Cinq nœuds construits depuis l'``INTERFACE`` des classes, pré-remplis avec un cas publié : Venkatarathnam 2008,
Stichlmair 1989, Trambouze 1999, Korovessi et Linninger 2006.
"""
from PyqtSimulator.calc_conf import (
    register_node, OP_NODE_BATCH_DISTILLATION, OP_NODE_GAS_LIQUEFIER, OP_NODE_PACKED_BED_HEIGHT, OP_NODE_PACKED_COLUMN,
    OP_NODE_PACKED_COLUMN_DESIGN)
from PyqtSimulator.interface_node import InterfaceNode

from Distillation import BatchDistillation
from Separation import PackedBedHeight, PackedColumn, PackedColumnDesign
from ThermodynamicCycles.Liquefaction import GasLiquefier


@register_node(OP_NODE_GAS_LIQUEFIER)
class CalcNode_GasLiquefier(InterfaceNode):
    MODELE = GasLiquefier.Object
    icon = "icons/iso_liquefacteur_gaz.svg"
    op_code = OP_NODE_GAS_LIQUEFIER
    op_title = "Liquéfacteur de gaz (Linde, Claude)"
    content_label_objname = "calc_node_gas_liquefier"
    SOCKET_POS_INPUTS = [("left", 50, 0, 0)]
    SOCKET_POS_OUTPUTS = [("right", 50, 0, 0)]
    INPUTS = [1]
    OUTPUTS = [1]
    # Venkatarathnam 2008, tableau 1.4 p. 42 : azote, 40 bar, bout chaud 10 K, turbine 184,2 K et 80 %
    EXEMPLE = dict(P_high=40e5, dT_warm=10.0, x_expander=0.795, T_expander=184.2, eta_expander=0.8, cycle='claude')


@register_node(OP_NODE_PACKED_COLUMN)
class CalcNode_PackedColumn(InterfaceNode):
    MODELE = PackedColumn.Object
    icon = "icons/iso_colonne_garnissage.svg"
    op_code = OP_NODE_PACKED_COLUMN
    op_title = "Colonne à garnissage (existante)"
    content_label_objname = "calc_node_packed_column"
    SOCKET_POS_INPUTS = [("left", 75, 0, 0), ("left", 25, 0, 0)]
    SOCKET_POS_OUTPUTS = [("right", 25, 0, 0), ("right", 75, 0, 0)]
    INPUTS = [2, 1]
    OUTPUTS = [2, 1]
    ENTREES_FACULTATIVES = ('Gas_Inlet', 'Liquid_Inlet')
    # Stichlmair 1989, annexe A p. 27 : gaz 0,4 m/s, liquide 5e-3 m/s, ramenés à une colonne de 1 m
    EXEMPLE = dict(packing='Selle de Berl 25 mm', D=1.0, H=1.0, m_gas=1.570796, rho_gas=5.0, mu_gas=5e-5,
                   m_liquid=4.712389, rho_liquid=1200.0)


@register_node(OP_NODE_PACKED_COLUMN_DESIGN)
class CalcNode_PackedColumnDesign(InterfaceNode):
    MODELE = PackedColumnDesign.Object
    icon = "icons/iso_colonne_garnissage_dim.svg"
    op_code = OP_NODE_PACKED_COLUMN_DESIGN
    op_title = "Colonne à garnissage (diamètre)"
    content_label_objname = "calc_node_packed_column_design"
    SOCKET_POS_INPUTS = [("left", 75, 0, 0), ("left", 25, 0, 0)]
    SOCKET_POS_OUTPUTS = [("right", 25, 0, 0), ("right", 75, 0, 0)]
    INPUTS = [2, 1]
    OUTPUTS = [2, 1]
    ENTREES_FACULTATIVES = ('Gas_Inlet', 'Liquid_Inlet')
    # Trambouze 1999, § 2.5.2 p. 79 : IMTP 25 mm, 75 % de l'engorgement, facteur de système 0,9
    EXEMPLE = dict(method='intalox', intalox_size=25, flood_fraction=0.75, system_factor=0.9, m_gas=16.26778,
                   rho_gas=57.9, m_liquid=23.36417, rho_liquid=435.6, mu_liquid=0.113e-3, sigma=2.84e-3)


@register_node(OP_NODE_PACKED_BED_HEIGHT)
class CalcNode_PackedBedHeight(InterfaceNode):
    MODELE = PackedBedHeight.Object
    icon = "icons/iso_hauteur_garnissage.svg"
    op_code = OP_NODE_PACKED_BED_HEIGHT
    op_title = "Hauteur de garnissage (HETP, NUT)"
    content_label_objname = "calc_node_packed_bed_height"
    INPUTS = []
    OUTPUTS = []
    # Trambouze 1999, § 2.5.2 p. 80 : 11 étages, coefficient 1,13
    EXEMPLE = dict(method='HETP', intalox_size=25, N_stages=11, sigma=2.84e-3, mu_liquid=0.113e-3, safety_factor=1.13)


@register_node(OP_NODE_BATCH_DISTILLATION)
class CalcNode_BatchDistillation(InterfaceNode):
    MODELE = BatchDistillation.Object
    icon = "icons/iso_distillation_discontinue.svg"
    op_code = OP_NODE_BATCH_DISTILLATION
    op_title = "Distillation discontinue"
    content_label_objname = "calc_node_batch_distillation"
    INPUTS = []
    OUTPUTS = []
    # Korovessi et Linninger 2006, Example 5.2 p. 115 : 4 étages et bouilleur, 29,3 % distillés, 110 mol/h
    EXEMPLE = dict(mode='reflux_constant', stop='part_distillee', W0=133.0, x0=0.6, stop_value=0.293, N_stages=5,
                   R=1.82, V=0.0305556, alpha=2.0)
