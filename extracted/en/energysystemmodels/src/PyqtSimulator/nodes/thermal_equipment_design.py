# -*- coding: utf-8 -*-
"""Cheminée, four, plancher chauffant, ballon d'ECS et vase d'expansion : nœuds autonomes (VB117).

Champs, choix et résultats viennent de l'``INTERFACE`` de chaque classe
(``PyqtSimulator.interface_node``) ; chaque nœud est pré-rempli avec le cas publié indiqué.
"""
from PyqtSimulator.calc_conf import (
    register_node, OP_NODE_CHIMNEY,
    OP_NODE_CHIMNEY_DESIGN,
    OP_NODE_INDUSTRIAL_FURNACE,
    OP_NODE_INDUSTRIAL_FURNACE_DESIGN,
    OP_NODE_RADIANT_FLOOR_DESIGN,
    OP_NODE_DHW_STORAGE_DESIGN,
    OP_NODE_EXPANSION_TANK_DESIGN)
from PyqtSimulator.interface_node import InterfaceNode

from ThermodynamicCycles.Chimney import Chimney
from ThermodynamicCycles.Chimney import ChimneyDesign
from ThermodynamicCycles.IndustrialFurnace import IndustrialFurnace
from ThermodynamicCycles.IndustrialFurnace import IndustrialFurnaceDesign
from ThermodynamicCycles.RadiantPanel import RadiantFloorDesign
from ThermodynamicCycles.Tank import DHWStorageDesign
from ThermodynamicCycles.Tank import ExpansionTankDesign

#: BEE, Energy Efficiency in Thermal Utilities, ch. 4 p. 99 à 104 (6 t/h d'acier à 1340 °C, fioul)
_FOUR = dict(F_charge_kg_s=1.666667, cp_charge=502.416, T_charge_entree_degC=40.0, T_charge_sortie_degC=1340.0,
             PCS_J_kg=41868000.0, air_theorique=14.0, H2=0.1123, humidite=0.15, O2_pct=12.0,
             T_fumees_degC=750.0, T_four_degC=1340.0, T_amb_degC=40.0, ouvertures=[(1.0, 0.71)],
             parois=[(70.18, 122.0, 1456.08), (12.6, 80.0, 860.62)])


@register_node(OP_NODE_CHIMNEY)
class CalcNode_Chimney(InterfaceNode):
    MODELE = Chimney.Object
    icon = "icons/iso_cheminee.svg"
    op_code = OP_NODE_CHIMNEY
    op_title = "Cheminée (tirage)"
    content_label_objname = "calc_node_chimney"
    INPUTS = []
    OUTPUTS = []
    # ASHRAE HVAC S&E 2008, ch. 34, ex. 1 p. 34.12 : tirage 131 Pa, 9,01 m/s
    EXEMPLE = dict(F_fumees_kg_s=1.983, T_fumees_degC=180.0, H_m=30.0, d_m=0.6, kf=2.5)


@register_node(OP_NODE_CHIMNEY_DESIGN)
class CalcNode_ChimneyDesign(InterfaceNode):
    MODELE = ChimneyDesign.Object
    icon = "icons/iso_cheminee_dim.svg"
    op_code = OP_NODE_CHIMNEY_DESIGN
    op_title = "Cheminée (dimensionnement)"
    content_label_objname = "calc_node_chimney_design"
    INPUTS = []
    OUTPUTS = []
    # ASHRAE HVAC S&E 2008, ch. 34, ex. 2 p. 34.15 : hauteur 9,464 m
    EXEMPLE = dict(inconnue='hauteur', F_fumees_kg_s=1.032, T_fumees_degC=760.0, B_Pa=75700.0, d_m=0.61,
                   L_raccordement_m=18.0, kf=2.5, F=0.0226, Da_requis_Pa=-25.0)


@register_node(OP_NODE_INDUSTRIAL_FURNACE)
class CalcNode_IndustrialFurnace(InterfaceNode):
    MODELE = IndustrialFurnace.Object
    icon = "icons/iso_four.svg"
    op_code = OP_NODE_INDUSTRIAL_FURNACE
    op_title = "Four industriel (bilan)"
    content_label_objname = "calc_node_industrial_furnace"
    INPUTS = []
    OUTPUTS = []
    # BEE ch. 4 p. 99-104 : rendement direct 25,43 %
    EXEMPLE = dict(_FOUR, F_combustible_kg_s=0.102222)


@register_node(OP_NODE_INDUSTRIAL_FURNACE_DESIGN)
class CalcNode_IndustrialFurnaceDesign(InterfaceNode):
    MODELE = IndustrialFurnaceDesign.Object
    icon = "icons/iso_four_dim.svg"
    op_code = OP_NODE_INDUSTRIAL_FURNACE_DESIGN
    op_title = "Four industriel (puissance des brûleurs)"
    content_label_objname = "calc_node_industrial_furnace_design"
    INPUTS = []
    OUTPUTS = []
    # mêmes données que BEE p. 99-104 ; 368 kg/h de fioul publiés
    EXEMPLE = _FOUR


@register_node(OP_NODE_RADIANT_FLOOR_DESIGN)
class CalcNode_RadiantFloorDesign(InterfaceNode):
    MODELE = RadiantFloorDesign.Object
    icon = "icons/iso_plancher.svg"
    op_code = OP_NODE_RADIANT_FLOOR_DESIGN
    op_title = "Plancher chauffant (dimensionnement)"
    content_label_objname = "calc_node_radiant_floor_design"
    INPUTS = []
    OUTPUTS = []
    # ASHRAE HVAC S&E 2008, ch. 6, ex. 1 p. 6.9 (surface 32 °C) ; tube et dalle : hypothèses, l'exemple ne les donne pas
    EXEMPLE = dict(q_W_m2=130.0, ta_degC=20.0, AUST_degC=19.0, surface_m2=20.0, M_m=0.3, Do_m=0.020, Di_m=0.016,
                   xp_m=0.07, kp_W_mK=1.0)


@register_node(OP_NODE_DHW_STORAGE_DESIGN)
class CalcNode_DHWStorageDesign(InterfaceNode):
    MODELE = DHWStorageDesign.Object
    icon = "icons/iso_ballon_ecs.svg"
    op_code = OP_NODE_DHW_STORAGE_DESIGN
    op_title = "Ballon ECS (dimensionnement)"
    content_label_objname = "calc_node_dhw_storage_design"
    INPUTS = []
    OUTPUTS = []
    # ASHRAE HVAC Applications 2007, ch. 49, ex. 1 p. 49.15, table 9 : 198 personnes, 5149 L
    EXEMPLE = dict(n_personnes=198, duree_pointe_min=60)


@register_node(OP_NODE_EXPANSION_TANK_DESIGN)
class CalcNode_ExpansionTankDesign(InterfaceNode):
    MODELE = ExpansionTankDesign.Object
    icon = "icons/iso_vase_expansion.svg"
    op_code = OP_NODE_EXPANSION_TANK_DESIGN
    op_title = "Vase d'expansion (dimensionnement)"
    content_label_objname = "calc_node_expansion_tank_design"
    INPUTS = []
    OUTPUTS = []
    # ASHRAE HVAC S&E 2008, ch. 12, ex. 1 p. 12.6 : 1,17 m3 à membrane
    EXEMPLE = dict(type_vase='membrane', Vs_m3=10.0, t1_degC=4.0, t2_degC=104.0, P1_bar=1.70, P2_bar=2.70,
                   Pa_bar=1.01, v1_m3_kg=0.001000, v2_m3_kg=0.001047)
