# -*- coding: utf-8 -*-
"""Électricité, ventilo-convecteur et calorifuge : nœuds autonomes (VB117).

Champs, choix et résultats viennent de l'``INTERFACE`` de chaque classe
(``PyqtSimulator.interface_node``) ; chaque nœud est pré-rempli avec le cas indiqué.
"""
from PyqtSimulator.calc_conf import (
    register_node, OP_NODE_CABLE,
    OP_NODE_CABLE_DESIGN,
    OP_NODE_CAPACITOR_BANK_DESIGN,
    OP_NODE_STATIONARY_BATTERY_DESIGN,
    OP_NODE_LIGHTING,
    OP_NODE_LIGHTING_DESIGN,
    OP_NODE_MOTOR_PART_LOAD,
    OP_NODE_MOTOR_CIRCUIT,
    OP_NODE_MOTOR_WITH_DRIVE,
    OP_NODE_FAN_COIL_DESIGN,
    OP_NODE_ECONOMIC_INSULATION)
from PyqtSimulator.interface_node import InterfaceNode

from Electrical.Cable import Cable
from Electrical.CableDesign import CableDesign
from Electrical.CapacitorBankDesign import CapacitorBankDesign
from Electrical.StationaryBatteryDesign import StationaryBatteryDesign
from Electrical.Lighting import Lighting
from Electrical.LightingDesign import LightingDesign
from Electrical.InductionMotor import MotorPartLoad
from Electrical.InductionMotor import InductionMotorEquivalentCircuit
from Electrical.VariableSpeedDrive import MotorWithDrive
from AHU.FanCoil import FanCoilDesign
from HeatTransfer import EconomicInsulationThickness


@register_node(OP_NODE_CABLE)
class CalcNode_Cable(InterfaceNode):
    MODELE = Cable
    icon = "icons/iso_jeu_barres.svg"
    op_code = OP_NODE_CABLE
    op_title = "Câble (pertes et chute de tension)"
    content_label_objname = "calc_node_cable"
    INPUTS = []
    OUTPUTS = []
    # Ma et Bai 2018, ex. 7.1 : 1302,9 W
    EXEMPLE = dict(U_V=390.0, I_A=46.6, cos_phi=0.744, R_ohm=0.2, X_ohm=0.15)


@register_node(OP_NODE_CABLE_DESIGN)
class CalcNode_CableDesign(InterfaceNode):
    MODELE = CableDesign
    icon = "icons/iso_jeu_barres_dim.svg"
    op_code = OP_NODE_CABLE_DESIGN
    op_title = "Section de câble"
    content_label_objname = "calc_node_cable_design"
    INPUTS = []
    OUTPUTS = []
    # Abbes 2023 : 48 V continu, 55 A, 10 m, 2 % : 18,33 mm2, retenu 25 mm2
    EXEMPLE = dict(systeme='continu', U_V=48.0, dU_max_pct=2.0, resistivite_ohm_m=1.6e-8, longueur_m=10.0, I_A=55.0)


@register_node(OP_NODE_CAPACITOR_BANK_DESIGN)
class CalcNode_CapacitorBankDesign(InterfaceNode):
    MODELE = CapacitorBankDesign
    icon = "icons/iso_condensateur.svg"
    op_code = OP_NODE_CAPACITOR_BANK_DESIGN
    op_title = "Batterie de condensateurs (répartition)"
    content_label_objname = "calc_node_capacitor_bank_design"
    INPUTS = []
    OUTPUTS = []
    # Sumper et Baggini 2012, ex. 2 : 121,5 kvar répartis sur quatre départs
    EXEMPLE = dict(departs=[dict(P_kW=30, Q_kvar=30, R_ohm=0.170455), dict(P_kW=35, Q_kvar=46.5, R_ohm=0.0218182),
                            dict(P_kW=45, Q_kvar=42, R_ohm=0.0623377), dict(P_kW=70, Q_kvar=75, R_ohm=0.0311688)],
                   tan_phi_vise=0.4, repartition='pertes_minimales')


@register_node(OP_NODE_STATIONARY_BATTERY_DESIGN)
class CalcNode_StationaryBatteryDesign(InterfaceNode):
    MODELE = StationaryBatteryDesign
    icon = "icons/iso_batterie_elec.svg"
    op_code = OP_NODE_STATIONARY_BATTERY_DESIGN
    op_title = "Batterie stationnaire (dimensionnement)"
    content_label_objname = "calc_node_stationary_battery_design"
    INPUTS = []
    OUTPUTS = []
    # Abbes 2023, problème 4 : 623 Ah, 12 blocs
    EXEMPLE = dict(energie_Wh=23910.0, autonomie_h=72.0, U_V=48.0, DoD=0.8, U_bloc_V=12.0, C_bloc_Ah=220.0)


@register_node(OP_NODE_LIGHTING)
class CalcNode_Lighting(InterfaceNode):
    MODELE = Lighting
    icon = "icons/iso_lampe.svg"
    op_code = OP_NODE_LIGHTING
    op_title = "Éclairage (installation existante)"
    content_label_objname = "calc_node_lighting"
    INPUTS = []
    OUTPUTS = []
    # Krarti 2011, 5.3 : 500 luminaires de 4 x 40 W
    EXEMPLE = dict(longueur_m=100.0, largeur_m=50.0, hauteur_utile_m=2.0, n_luminaires=500, flux_luminaire_lm=10000.0,
                   UF=0.6, MF=0.8, P_luminaire_W=160.0, heures_an=2000.0)


@register_node(OP_NODE_LIGHTING_DESIGN)
class CalcNode_LightingDesign(InterfaceNode):
    MODELE = LightingDesign
    icon = "icons/iso_lampe_dim.svg"
    op_code = OP_NODE_LIGHTING_DESIGN
    op_title = "Éclairage (nombre de luminaires)"
    content_label_objname = "calc_node_lighting_design"
    INPUTS = []
    OUTPUTS = []
    # Beggs 2009, ex. 14.6 : 20 luminaires
    EXEMPLE = dict(longueur_m=15.0, largeur_m=9.0, hauteur_utile_m=2.2, E_vise_lx=500.0, flux_luminaire_lm=8000.0, MF=0.75,
                   table_UF={1.0: 0.50, 1.25: 0.54, 1.5: 0.57, 2.0: 0.61, 2.5: 0.63, 3.0: 0.65},
                   rapport_ecartement_max=1.2)


@register_node(OP_NODE_MOTOR_PART_LOAD)
class CalcNode_MotorPartLoad(InterfaceNode):
    MODELE = MotorPartLoad
    icon = "icons/iso_moteur.svg"
    op_code = OP_NODE_MOTOR_PART_LOAD
    op_title = "Moteur à charge partielle"
    content_label_objname = "calc_node_motor_part_load"
    INPUTS = []
    OUTPUTS = []
    # Emadi 2005, table 4.3 p. 104 : 50 hp aux trois quarts de charge, 92,2 %
    EXEMPLE = dict(P_nominal_kW=37.3, eta_nominal=0.915, P_vide_kW=1.0, P_arbre_kW=27.975, cos_phi_nominal=0.862,
                   Q_vide_kvar=13.7, U_V=230.0)


@register_node(OP_NODE_MOTOR_CIRCUIT)
class CalcNode_MotorCircuit(InterfaceNode):
    MODELE = InductionMotorEquivalentCircuit
    icon = "icons/iso_moteur_circuit.svg"
    op_code = OP_NODE_MOTOR_CIRCUIT
    op_title = "Moteur (circuit équivalent)"
    content_label_objname = "calc_node_motor_circuit"
    INPUTS = []
    OUTPUTS = []
    # Hughes et Drury 2013, ex. A2.6 p. 401-404 : 57,82 A, 60,46 kW
    EXEMPLE = dict(U_V=440.0, f_Hz=60.0, paires_poles=2, R1=0.2, X1=1.0, R2=0.3, X2=1.0, Xm=40.0, Rc=250.0,
                   P_mecaniques_kW=2.5, glissement=0.04)


@register_node(OP_NODE_MOTOR_WITH_DRIVE)
class CalcNode_MotorWithDrive(InterfaceNode):
    MODELE = MotorWithDrive
    icon = "icons/iso_variateur.svg"
    op_code = OP_NODE_MOTOR_WITH_DRIVE
    op_title = "Moteur avec variateur"
    content_label_objname = "calc_node_motor_with_drive"
    INPUTS = []
    OUTPUTS = []
    # données d'exemple de la documentation ; seul le plein débit est validé (Emadi 2005, table 7.4)
    EXEMPLE = dict(P_nominal_kW=93.25, eta_nominal=0.925, P_vide_kW=2.0, P_arbre_kW=40.0, rapport_vitesse=0.8,
                   P_vide_vitesse_kW=1.5, eta_variateur=0.96)


@register_node(OP_NODE_FAN_COIL_DESIGN)
class CalcNode_FanCoilDesign(InterfaceNode):
    MODELE = FanCoilDesign.Object
    icon = "icons/iso_ventilo.svg"
    op_code = OP_NODE_FAN_COIL_DESIGN
    op_title = "Ventilo-convecteur (dimensionnement)"
    content_label_objname = "calc_node_fan_coil_design"
    INPUTS = []
    OUTPUTS = []
    # Vedavarz 2007, ex. 9 D p. 3-10 : local de 60 000 Btu/h
    EXEMPLE = dict(mode='froid', Q_sensible_W=17584.26, Q_latent_W=586.142, T_local_degC=23.88889, T_soufflage_degC=12.77778,
                   air_neuf_m3_h=1019.406, T_ext_degC=35.0, HR_ext_pct=37.5, dp_ventilateur_Pa=498.178,
                   rendement_ventilateur=0.80, T_eau_liquide_degC=17.77778)


@register_node(OP_NODE_ECONOMIC_INSULATION)
class CalcNode_EconomicInsulation(InterfaceNode):
    MODELE = EconomicInsulationThickness.Object
    icon = "icons/iso_calorifuge.svg"
    op_code = OP_NODE_ECONOMIC_INSULATION
    op_title = "Épaisseur économique de calorifuge"
    content_label_objname = "calc_node_economic_insulation"
    INPUTS = []
    OUTPUTS = []
    # Bahadori 2014, tab. 1.16 p. 55 (défauts de la classe) : 210 mm
    EXEMPLE = {}
