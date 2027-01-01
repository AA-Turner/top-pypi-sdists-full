# -*- coding: utf-8 -*-
"""Séchoirs (VB105) et séparateurs (VB112) : nœuds construits depuis l'INTERFACE.

Champs, choix et résultats viennent de l'``INTERFACE`` de chaque classe
(``PyqtSimulator.interface_node``) ; chaque nœud est pré-rempli avec le cas publié indiqué.
"""
from PyqtSimulator.calc_conf import (
    register_node, OP_NODE_DRUM_DRYER,
    OP_NODE_DRUM_DRYER_DESIGN,
    OP_NODE_DRYING_KINETICS,
    OP_NODE_CONVEYOR_DRYER_DESIGN,
    OP_NODE_OIL_WATER_SEPARATOR,
    OP_NODE_OIL_WATER_SEPARATOR_DESIGN,
    OP_NODE_CYCLONE_SEPARATOR,
    OP_NODE_CYCLONE_DESIGN,
    OP_NODE_CAKE_FILTRATION,
    OP_NODE_CAKE_FILTRATION_DESIGN)
from PyqtSimulator.interface_node import InterfaceNode

from ThermodynamicCycles.ProcessDryer import DrumDryer
from ThermodynamicCycles.ProcessDryer import DrumDryerDesign
from ThermodynamicCycles.ProcessDryer import DryingKinetics
from ThermodynamicCycles.ProcessDryer import ConveyorDryerDesign
from ThermodynamicCycles.Separation import OilWaterSeparator
from ThermodynamicCycles.Separation import OilWaterSeparatorDesign
from ThermodynamicCycles.Separation import CycloneSeparator
from ThermodynamicCycles.Separation import CycloneDesign
from ThermodynamicCycles.Separation import CakeFiltration
from ThermodynamicCycles.Separation import CakeFiltrationDesign


@register_node(OP_NODE_DRUM_DRYER)
class CalcNode_DrumDryer(InterfaceNode):
    MODELE = DrumDryer.Object
    icon = "icons/iso_secheur_tambour.svg"
    op_code = OP_NODE_DRUM_DRYER
    op_title = "Séchoir à tambour (existant)"
    content_label_objname = "calc_node_drum_dryer"
    INPUTS = []
    OUTPUTS = []
    # AIChE 2006, § 802 p. 35-37 : séjour 5967 s, 1507 kW mesurés
    EXEMPLE = dict(D=3.35, L=18.30, slope=0.026, N_rpm=2.52, m_product=2.924, m_gas=17.79 / 0.880, d_p=250e-6,
                   rho_bulk=640.0, K_ua=350.0, dT_m=51.0, flow='contre-courant')


@register_node(OP_NODE_DRUM_DRYER_DESIGN)
class CalcNode_DrumDryerDesign(InterfaceNode):
    MODELE = DrumDryerDesign.Object
    icon = "icons/iso_secheur_tambour_dim.svg"
    op_code = OP_NODE_DRUM_DRYER_DESIGN
    op_title = "Séchoir à tambour (dimensionnement)"
    content_label_objname = "calc_node_drum_dryer_design"
    INPUTS = []
    OUTPUTS = []
    # Coulson et Richardson vol. 2, ex. 16.5 p. 930 : 1,67 m sur 10,1 m
    EXEMPLE = dict(F_produit_kg_s=0.4025, x_eau_in=0.15 / 1.15, x_eau_out=0.005 / 1.005, cp_solide_J_kgK=2180.0,
                   T_produit_in_degC=26.85, T_produit_out_degC=51.85, T_air_in_degC=126.85, w_air_in_gkg=10.0,
                   G_max=0.95)


@register_node(OP_NODE_DRYING_KINETICS)
class CalcNode_DryingKinetics(InterfaceNode):
    MODELE = DryingKinetics.Object
    icon = "icons/iso_secheur_plateaux.svg"
    op_code = OP_NODE_DRYING_KINETICS
    op_title = "Durée de séchage (cinétique)"
    content_label_objname = "calc_node_drying_kinetics"
    INPUTS = []
    OUTPUTS = []
    # Couper 2010, ex. 9.2 p. 225 : 6,42 h
    EXEMPLE = dict(X_in=0.168, X_out=0.005, X_c=0.04, X_e=0.0, m_s=12.3037, A=0.218322, R_c=0.0005153674)


@register_node(OP_NODE_CONVEYOR_DRYER_DESIGN)
class CalcNode_ConveyorDryerDesign(InterfaceNode):
    MODELE = ConveyorDryerDesign.Object
    icon = "icons/iso_secheur_bande.svg"
    op_code = OP_NODE_CONVEYOR_DRYER_DESIGN
    op_title = "Séchoir à bande (dimensionnement)"
    content_label_objname = "calc_node_conveyor_dryer_design"
    INPUTS = []
    OUTPUTS = []
    # Mujumdar 2006, fig. 5.5 : 25 m2, 12,6 m
    EXEMPLE = dict(F_dry=100.0 / 3600, X_in=10.0, X_out=0.1, X_e=0.05, tau_product=1944.0, Z=0.20, width=2.0,
                   rho_s=1750.0, void=0.40, u_air=1.5)


@register_node(OP_NODE_OIL_WATER_SEPARATOR)
class CalcNode_OilWaterSeparator(InterfaceNode):
    MODELE = OilWaterSeparator.Object
    icon = "icons/iso_sep_huile.svg"
    op_code = OP_NODE_OIL_WATER_SEPARATOR
    op_title = "Séparateur huile / eau (existant)"
    content_label_objname = "calc_node_oil_water_separator"
    INPUTS = []
    OUTPUTS = []
    # Towler 2022, ex. 16.4 p. 607 : gouttes d'eau de 120 µm entraînées
    EXEMPLE = dict(m_dot_light=1000.0 / 3600, m_dot_heavy=5000.0 / 3600, rho_light=900.0, rho_heavy=1000.0, mu_light=3e-3,
                   mu_heavy=1e-3,
                   D=1.2153, z_light=2.16, z_interface=1.2)


@register_node(OP_NODE_OIL_WATER_SEPARATOR_DESIGN)
class CalcNode_OilWaterSeparatorDesign(InterfaceNode):
    MODELE = OilWaterSeparatorDesign.Object
    icon = "icons/iso_sep_huile_dim.svg"
    op_code = OP_NODE_OIL_WATER_SEPARATOR_DESIGN
    op_title = "Séparateur huile / eau (dimensionnement)"
    content_label_objname = "calc_node_oil_water_separator_design"
    INPUTS = []
    OUTPUTS = []
    # Towler 2022, ex. 16.4 p. 607 : 1,2 m sur 2,4 m
    EXEMPLE = dict(m_dot_light=1000.0 / 3600, m_dot_heavy=5000.0 / 3600, rho_light=900.0, rho_heavy=1000.0, mu_light=3e-3,
                   mu_heavy=1e-3)


@register_node(OP_NODE_CYCLONE_SEPARATOR)
class CalcNode_CycloneSeparator(InterfaceNode):
    MODELE = CycloneSeparator.Object
    icon = "icons/iso_cyclone.svg"
    op_code = OP_NODE_CYCLONE_SEPARATOR
    op_title = "Cyclone (existant)"
    content_label_objname = "calc_node_cyclone_separator"
    INPUTS = []
    OUTPUTS = []
    # Towler 2022, ex. 18.2 p. 771 : quatre cyclones de 0,42 m
    EXEMPLE = dict(Q=4000.0 / 3600, rho_gas=0.81, mu_gas=0.023e-3, rho_solid=2500.0, sizes_um=[50, 45, 35, 25, 15, 7.5, 3.5, 1],
                   mass_fractions=[0.10, 0.15, 0.10, 0.10, 0.25, 0.20, 0.06, 0.04],
                   D=0.42, n_parallel=4, c_in=0.01)


@register_node(OP_NODE_CYCLONE_DESIGN)
class CalcNode_CycloneDesign(InterfaceNode):
    MODELE = CycloneDesign.Object
    icon = "icons/iso_cyclone_dim.svg"
    op_code = OP_NODE_CYCLONE_DESIGN
    op_title = "Cyclones (dimensionnement)"
    content_label_objname = "calc_node_cyclone_design"
    INPUTS = []
    OUTPUTS = []
    # Towler 2022, ex. 18.2 p. 771 : quatre cyclones de 0,42 m
    EXEMPLE = dict(Q=4000.0 / 3600, rho_gas=0.81, mu_gas=0.023e-3, rho_solid=2500.0, sizes_um=[50, 45, 35, 25, 15, 7.5, 3.5, 1],
                   mass_fractions=[0.10, 0.15, 0.10, 0.10, 0.25, 0.20, 0.06, 0.04],
                   D_max=0.45, efficiency_min=0.80)


@register_node(OP_NODE_CAKE_FILTRATION)
class CalcNode_CakeFiltration(InterfaceNode):
    MODELE = CakeFiltration.Object
    icon = "icons/iso_filtre_presse.svg"
    op_code = OP_NODE_CAKE_FILTRATION
    op_title = "Filtre à gâteau (existant)"
    content_label_objname = "calc_node_cake_filtration"
    INPUTS = []
    OUTPUTS = []
    # Leclerc 1999, § 4.2 p. 14 : 19,2 m3 en une heure
    EXEMPLE = dict(solid_fraction=0.008, rho_filtrate=1000.0, mu=1e-3, alpha=9.5e9, R_medium=4.8e9, porosity=0.39,
                   rho_solid=2300.0, moisture='negligee', dP=7e4,
                   area=7.68, t=3600.0)


@register_node(OP_NODE_CAKE_FILTRATION_DESIGN)
class CalcNode_CakeFiltrationDesign(InterfaceNode):
    MODELE = CakeFiltrationDesign.Object
    icon = "icons/iso_filtre_presse_dim.svg"
    op_code = OP_NODE_CAKE_FILTRATION_DESIGN
    op_title = "Filtre à gâteau (dimensionnement)"
    content_label_objname = "calc_node_cake_filtration_design"
    INPUTS = []
    OUTPUTS = []
    # Leclerc 1999, § 4.2 p. 14 : 7,68 m2, 6 cadres
    EXEMPLE = dict(solid_fraction=0.008, rho_filtrate=1000.0, mu=1e-3, alpha=9.5e9, R_medium=4.8e9, porosity=0.39,
                   rho_solid=2300.0, moisture='negligee', dP=7e4,
                   V=19.1, t_filtration=3600.0, area_per_element=1.28)
