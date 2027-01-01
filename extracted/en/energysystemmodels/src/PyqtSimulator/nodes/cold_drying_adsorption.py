# -*- coding: utf-8 -*-
"""Froid alimentaire, séchage, adsorption, stockage par nodules et roue thermique.

Neuf nœuds construits depuis l'``INTERFACE`` des classes, pré-remplis avec un cas publié : ASHRAE Refrigeration 2018, Smith
2011, Dincer 2003, Bala 2017, Seader 2011, Tan 2014, Desmons 2009, Shah et Sekulic 2003.
"""
from PyqtSimulator.calc_conf import (
    register_node, OP_NODE_ADSORPTION_BED, OP_NODE_ADSORPTION_BED_DESIGN, OP_NODE_COLD_ROOM_LOAD, OP_NODE_DEEP_BED_DRYER,
    OP_NODE_DIFFUSION_DRYING, OP_NODE_FOOD_COOLING_TIME, OP_NODE_FOOD_FREEZING_TIME, OP_NODE_NODULE_STORAGE_DESIGN,
    OP_NODE_ROTARY_REGENERATOR)
from PyqtSimulator.interface_node import InterfaceNode

from ThermodynamicCycles.HEX import RotaryRegenerator
from ThermodynamicCycles.ProcessDryer import DeepBedDryer, DiffusionDrying
from ThermodynamicCycles.Refrigeration import ColdRoomLoad, FoodCoolingTime, FoodFreezingTime
from ThermodynamicCycles.Separation import AdsorptionBed, AdsorptionBedDesign
from ThermodynamicCycles.Tank import NoduleStorageDesign


@register_node(OP_NODE_FOOD_COOLING_TIME)
class CalcNode_FoodCoolingTime(InterfaceNode):
    MODELE = FoodCoolingTime.Object
    icon = "icons/iso_refroidissement_aliment.svg"
    op_code = OP_NODE_FOOD_COOLING_TIME
    op_title = "Refroidissement d'un aliment (durée)"
    content_label_objname = "calc_node_food_cooling_time"
    SOCKET_POS_INPUTS = [("left", 50, 0, 0)]
    SOCKET_POS_OUTPUTS = [("right", 50, 0, 0)]
    INPUTS = [1]
    OUTPUTS = [1]
    ENTREES_FACULTATIVES = ('Medium_Inlet',)
    # ASHRAE Refrigeration 2018, Example 1 p. 20.5 : jambon de 70 à 10 °C en moyenne, air à -1 °C
    EXEMPLE = dict(shape='ellipsoide', where='moyenne', method='lin', D=0.102, D2=0.165, D3=0.279, T_initial=70.0, T_final=10.0,
                   T_medium=-1.0, h=48.0, rho=1080.0, c=3740.0, k=0.379)


@register_node(OP_NODE_FOOD_FREEZING_TIME)
class CalcNode_FoodFreezingTime(InterfaceNode):
    MODELE = FoodFreezingTime.Object
    icon = "icons/iso_congelation_aliment.svg"
    op_code = OP_NODE_FOOD_FREEZING_TIME
    op_title = "Congélation d'un aliment (durée)"
    content_label_objname = "calc_node_food_freezing_time"
    SOCKET_POS_INPUTS = [("left", 50, 0, 0)]
    SOCKET_POS_OUTPUTS = [("right", 50, 0, 0)]
    INPUTS = [1]
    OUTPUTS = [1]
    ENTREES_FACULTATIVES = ('Medium_Inlet',)
    # Smith 2011, Example 11.4 p. 289 : steaks hachés de 20 mm, 5 t en 16 h, air à -32 °C
    EXEMPLE = dict(shape='plaque', method='levy', D=0.02, T_initial=18.0, T_freeze=-2.0, T_center=-15.0, T_medium=-32.0, h=200.0,
                   rho_s=950.0, L_f=200e3, c_l=2700.0, c_s=1500.0, k_s=1.1, m_dot_product=0.0868056)


@register_node(OP_NODE_COLD_ROOM_LOAD)
class CalcNode_ColdRoomLoad(InterfaceNode):
    MODELE = ColdRoomLoad.Object
    icon = "icons/iso_chambre_froide.svg"
    op_code = OP_NODE_COLD_ROOM_LOAD
    op_title = "Chambre froide (bilan frigorifique)"
    content_label_objname = "calc_node_cold_room_load"
    SOCKET_POS_INPUTS = [("left", 50, 0, 0)]
    SOCKET_POS_OUTPUTS = [("right", 50, 0, 0)]
    INPUTS = [1]
    OUTPUTS = [1]
    ENTREES_FACULTATIVES = ('Coolant_Inlet',)
    # Dincer 2003, Example 6.1 p. 405 : 20 x 10 x 10 m à -18 °C, 50 t par jour ; kcal/h convertis en W
    EXEMPLE = dict(length=20.0, width=10.0, height=10.0, A_env=1050.0, T_in=-18.0, T_out=45.0, U=0.17445, m_product=50000.0,
                   T_product_in=45.0, c_1=332.286, air_changes=2.7, q_air=167472.0, P_light=1000.0, n_people=5.0, q_person=439.614,
                   P_fan=1250.0, P_defrost=33760.0, h_defrost=1.0, hours_run=18.0)


@register_node(OP_NODE_DEEP_BED_DRYER)
class CalcNode_DeepBedDryer(InterfaceNode):
    MODELE = DeepBedDryer.Object
    icon = "icons/iso_sechoir_lit_epais.svg"
    op_code = OP_NODE_DEEP_BED_DRYER
    op_title = "Séchage en lit épais (grains)"
    content_label_objname = "calc_node_deep_bed_dryer"
    SOCKET_POS_INPUTS = [("left", 50, 0, 0)]
    SOCKET_POS_OUTPUTS = [("right", 50, 0, 0)]
    INPUTS = [1]
    OUTPUTS = [1]
    ENTREES_FACULTATIVES = ('Inlet',)
    # Bala 2017, Example 7.1 p. 153 : riz, 0,27 m, air à 43 °C, après 5 h ; humidité de l'air sans effet sur la teneur
    EXEMPLE = dict(depth=0.27, rho_d=600.0, M_0=0.25, M_e=0.0823, k_dry=1.183333e-4, L_g=2758e3, T_e=25.0, T_air=43.0,
                   G_air=0.28, c_pa=1004.8, t_drying=18000.0)


@register_node(OP_NODE_DIFFUSION_DRYING)
class CalcNode_DiffusionDrying(InterfaceNode):
    MODELE = DiffusionDrying.Object
    icon = "icons/iso_sechage_diffusion.svg"
    op_code = OP_NODE_DIFFUSION_DRYING
    op_title = "Séchage par diffusion interne"
    content_label_objname = "calc_node_diffusion_drying"
    INPUTS = []
    OUTPUTS = []
    # Seader 2011, Example 18.13 p. 758 : plaque de bois de 25,4 mm, 45 à 10 %
    EXEMPLE = dict(shape='plaque', L_1=0.0254, D_1=9e-10, X_0=0.45, X_eq=0.06, X_target=0.10)


@register_node(OP_NODE_ADSORPTION_BED)
class CalcNode_AdsorptionBed(InterfaceNode):
    MODELE = AdsorptionBed.Object
    icon = "icons/iso_lit_adsorption.svg"
    op_code = OP_NODE_ADSORPTION_BED
    op_title = "Lit d'adsorption (existant)"
    content_label_objname = "calc_node_adsorption_bed"
    SOCKET_POS_INPUTS = [("left", 50, 0, 0)]
    SOCKET_POS_OUTPUTS = [("right", 50, 0, 0)]
    INPUTS = [1]
    OUTPUTS = [1]
    ENTREES_FACULTATIVES = ('Inlet',)
    # Seader 2011, Example 15.13 p. 603 : benzène 0,9 % dans l'air, gel de silice, 2 ft x 6 ft, percée à 5 %
    EXEMPLE = dict(method='exacte', D_bed=0.6096, L_bed=1.8288, void_fraction=0.5, rho_b=624.4738, Q_vol=0.1460412,
                   c_in=0.02913345, q_e=0.1194318, k_ads=0.00343333)


@register_node(OP_NODE_ADSORPTION_BED_DESIGN)
class CalcNode_AdsorptionBedDesign(InterfaceNode):
    MODELE = AdsorptionBedDesign.Object
    icon = "icons/iso_lit_adsorption_dim.svg"
    op_code = OP_NODE_ADSORPTION_BED_DESIGN
    op_title = "Lit d'adsorption (dimensionnement)"
    content_label_objname = "calc_node_adsorption_bed_design"
    SOCKET_POS_INPUTS = [("left", 50, 0, 0)]
    SOCKET_POS_OUTPUTS = [("right", 50, 0, 0)]
    INPUTS = [1]
    OUTPUTS = [1]
    ENTREES_FACULTATIVES = ('Inlet',)
    # Tan 2014, Example 5.3 p. 130 : charbon actif, 0,1 m3/s, 60 jours, efficacité 90 %
    EXEMPLE = dict(method='wheeler', t_service=5184000.0, w_max=1.0, rho_b=400.0, Q_vol=0.1, c_in=1.53e-5, c_ratio=0.1, q_e=0.128,
                   K_v=20.0)


@register_node(OP_NODE_NODULE_STORAGE_DESIGN)
class CalcNode_NoduleStorageDesign(InterfaceNode):
    MODELE = NoduleStorageDesign.Object
    icon = "icons/iso_stockage_nodules.svg"
    op_code = OP_NODE_NODULE_STORAGE_DESIGN
    op_title = "Stockage par nodules (dimensionnement)"
    content_label_objname = "calc_node_nodule_storage_design"
    INPUTS = []
    OUTPUTS = []
    # Desmons 2009, § 11.6 p. 357 : climatisation, 2 200 kWh par jour, glycol 5/10 °C et -6 °C en charge
    EXEMPLE = dict(load=[0] * 8 + [50, 150, 250, 350, 400, 400, 300, 200, 100] + [0] * 7, T_direct=5.0, T_return=10.0,
                   T_charge=-6.0, nodule='AC.00')


@register_node(OP_NODE_ROTARY_REGENERATOR)
class CalcNode_RotaryRegenerator(InterfaceNode):
    MODELE = RotaryRegenerator.Object
    icon = "icons/iso_roue_regenerateur.svg"
    op_code = OP_NODE_ROTARY_REGENERATOR
    op_title = "Roue thermique (efficacité-NTU)"
    content_label_objname = "calc_node_rotary_regenerator"
    SOCKET_POS_INPUTS = [("left", 25, 0, 0), ("left", 75, 0, 0)]
    SOCKET_POS_OUTPUTS = [("right", 25, 0, 0), ("right", 75, 0, 0)]
    INPUTS = [1, 2]
    OUTPUTS = [1, 2]
    # Shah et Sekulic 2003, Example 5.1 p. 327 : roue de 2 m, gaz 8,3 kg/s à 320 °C, air 6,9 kg/s à 26 °C
    EXEMPLE = dict(D=2.0, D_hub=0.2, L=0.4, rpm=4.0, beta=1200.0, porosity=0.76, rho_w=7800.0, c_w=440.0, frac_seal=0.1,
                   frac_hot=0.5416667, h_hot=60.0, h_cold=50.0, cp_hot=1110.0, cp_cold=1005.0)
