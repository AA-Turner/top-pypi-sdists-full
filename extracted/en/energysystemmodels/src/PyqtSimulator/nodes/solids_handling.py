# -*- coding: utf-8 -*-
"""Broyage, extrusion et manutention des solides (VB113, VB114) : dix nœuds autonomes.

Champs, choix et résultats viennent de l'``INTERFACE`` de chaque classe
(``PyqtSimulator.interface_node``). Pré-remplis avec le cas publié rejoué par
``test/Reference/test_vb113_solids.py`` : Couper et al. 2010 (ex. 5.2, 5.3, 5.4, 12.1),
Saudemont 2002 (tab. 2), Vergnes et Puissant 2002 (p. 11). Les cotes de Couper sont en
unités américaines : elles apparaissent ici converties en SI.
"""
import math

from PyqtSimulator.calc_conf import (
    register_node, OP_NODE_BELT_CONVEYOR, OP_NODE_BELT_CONVEYOR_DESIGN, OP_NODE_BUCKET_ELEVATOR,
    OP_NODE_BUCKET_ELEVATOR_DESIGN, OP_NODE_EXTRUDER, OP_NODE_PNEUMATIC_CONVEYING,
    OP_NODE_PNEUMATIC_CONVEYING_DESIGN, OP_NODE_SCREW_CONVEYOR, OP_NODE_SCREW_CONVEYOR_DESIGN,
    OP_NODE_SIZE_REDUCTION)
from PyqtSimulator.interface_node import InterfaceNode

from ThermodynamicCycles.SolidsHandling import SizeReduction
from ThermodynamicCycles.SolidsHandling import ExtruderEnergy
from ThermodynamicCycles.SolidsHandling import PneumaticConveying
from ThermodynamicCycles.SolidsHandling import PneumaticConveyingDesign
from ThermodynamicCycles.SolidsHandling import ScrewConveyor
from ThermodynamicCycles.SolidsHandling import ScrewConveyorDesign
from ThermodynamicCycles.SolidsHandling import BeltConveyor
from ThermodynamicCycles.SolidsHandling import BeltConveyorDesign
from ThermodynamicCycles.SolidsHandling import BucketElevator
from ThermodynamicCycles.SolidsHandling import BucketElevatorDesign
from ThermodynamicCycles.SolidsHandling._units import FT, IN, LB, SHORT_TON

_T_H = SHORT_TON / 3600                       # short ton par heure -> kg/s
_PCF = LB / FT ** 3
_PSI = LB * 9.80665 / IN ** 2


def _arrondi(**kw):
    """Six chiffres significatifs : lisible dans le champ, sans effet sur le cas publié."""
    return {k: float('%.6g' % v) if isinstance(v, float) else v for k, v in kw.items()}


#: Couper ex. 5.2 p. 66 à 68 (10 short ton/h, 300 ft, deux coudes, deux cyclones)
_LIGNE = _arrondi(m_solid=10 * _T_H, L=300 * FT, dz=50 * FT, n_elbows=2, n_cyclones=2, V_free=5000 * FT / 60,
                  P1=14.7 * _PSI, P2=27 * _PSI, T1=(100 - 32) / 1.8, rho_solid=125 * _PCF, f_solid=1.0,
                  efficiency=0.5)
#: Couper ex. 5.3 p. 72 (15 short ton/h, 100 ft, levée 12 ft)
_VIS = _arrondi(m_dot=15 * _T_H, rho_bulk=60 * _PCF, L=100 * FT, H=12 * FT, F_material=0.7, speed_rpm=40.0,
                material_class='IIX')
#: Couper ex. 5.4 p. 76 (400 short ton/h, 1200 ft, pente 5°)
_BANDE = _arrondi(m_dot=400 * _T_H, rho_bulk=100 * _PCF, L=1200 * FT, H=1200 * FT * math.tan(math.radians(5)),
                  surcharge_angle=20.0)
#: Saudemont 2002, tableau 2
_GODETS = dict(bucket_load=15.0, buckets_per_m=2.0, speed=1.55, H=28.5)


@register_node(OP_NODE_SIZE_REDUCTION)
class CalcNode_SizeReduction(InterfaceNode):
    MODELE = SizeReduction.Object
    icon = "icons/iso_broyeur.svg"
    op_code = OP_NODE_SIZE_REDUCTION
    op_title = "Broyeur (énergie de fragmentation)"
    content_label_objname = "calc_node_size_reduction"
    INPUTS = []
    OUTPUTS = []
    # Couper ex. 12.1 : clinker, 1500 -> 75 µm, 12,1 kWh/tonne courte ; débit de 1 kg/s ajouté
    EXEMPLE = dict(m_dot=1.0, work_index=SizeReduction.WORK_INDEX['clinker'], d1_um=1500.0, d2_um=75.0)


@register_node(OP_NODE_EXTRUDER)
class CalcNode_Extruder(InterfaceNode):
    MODELE = ExtruderEnergy.Object
    icon = "icons/iso_extrudeuse.svg"
    op_code = OP_NODE_EXTRUDER
    op_title = "Extrudeuse (bilan d'énergie)"
    content_label_objname = "calc_node_extruder"
    INPUTS = []
    OUTPUTS = []
    # Vergnes et Puissant p. 11 : 100 kg/h, 600 kJ/kg ; terme de paroi du texte (−109 K)
    EXEMPLE = _arrondi(m_dot=100 / 3600, EMS=600e3, T0=20.0, T_barrel=150.0, cp_solid=2e3, cp_liquid=2e3,
                       dH_melt=80e3, Q_barrel=-109 * 2e3 * 100 / 3600)


@register_node(OP_NODE_PNEUMATIC_CONVEYING)
class CalcNode_PneumaticConveying(InterfaceNode):
    MODELE = PneumaticConveying.Object
    icon = "icons/iso_transport_pneu.svg"
    op_code = OP_NODE_PNEUMATIC_CONVEYING
    op_title = "Transport pneumatique (ligne existante)"
    content_label_objname = "calc_node_pneumatic_conveying"
    INPUTS = []
    OUTPUTS = []
    EXEMPLE = dict(_LIGNE, D=float('%.6g' % (0.3356 * FT)))


@register_node(OP_NODE_PNEUMATIC_CONVEYING_DESIGN)
class CalcNode_PneumaticConveyingDesign(InterfaceNode):
    MODELE = PneumaticConveyingDesign.Object
    icon = "icons/iso_transport_pneu_dim.svg"
    op_code = OP_NODE_PNEUMATIC_CONVEYING_DESIGN
    op_title = "Transport pneumatique (choix du diamètre)"
    content_label_objname = "calc_node_pneumatic_conveying_design"
    INPUTS = []
    OUTPUTS = []
    EXEMPLE = dict(_LIGNE, diameters=[round(d * FT, 5) for d in (0.2557, 0.3356, 0.4206, 0.5054)],
                   dP_max=float('%.6g' % (8 * _PSI)))


@register_node(OP_NODE_SCREW_CONVEYOR)
class CalcNode_ScrewConveyor(InterfaceNode):
    MODELE = ScrewConveyor.Object
    icon = "icons/iso_convoyeur_vis.svg"
    op_code = OP_NODE_SCREW_CONVEYOR
    op_title = "Convoyeur à vis (existant)"
    content_label_objname = "calc_node_screw_conveyor"
    INPUTS = []
    OUTPUTS = []
    EXEMPLE = dict(_VIS, D=12 * IN, motor_factor=1.25, efficiency=0.93)


@register_node(OP_NODE_SCREW_CONVEYOR_DESIGN)
class CalcNode_ScrewConveyorDesign(InterfaceNode):
    MODELE = ScrewConveyorDesign.Object
    icon = "icons/iso_convoyeur_vis_dim.svg"
    op_code = OP_NODE_SCREW_CONVEYOR_DESIGN
    op_title = "Convoyeur à vis (dimensionnement)"
    content_label_objname = "calc_node_screw_conveyor_design"
    INPUTS = []
    OUTPUTS = []
    EXEMPLE = _VIS


@register_node(OP_NODE_BELT_CONVEYOR)
class CalcNode_BeltConveyor(InterfaceNode):
    MODELE = BeltConveyor.Object
    icon = "icons/iso_convoyeur_bande.svg"
    op_code = OP_NODE_BELT_CONVEYOR
    op_title = "Convoyeur à bande (existant)"
    content_label_objname = "calc_node_belt_conveyor"
    INPUTS = []
    OUTPUTS = []
    # largeur et vitesse trouvées par l'exemple 5.4 : 24 in, 303 ft/min
    EXEMPLE = dict(_BANDE, width=24 * IN, speed=float('%.6g' % (304 * FT / 60)))


@register_node(OP_NODE_BELT_CONVEYOR_DESIGN)
class CalcNode_BeltConveyorDesign(InterfaceNode):
    MODELE = BeltConveyorDesign.Object
    icon = "icons/iso_convoyeur_bande_dim.svg"
    op_code = OP_NODE_BELT_CONVEYOR_DESIGN
    op_title = "Convoyeur à bande (dimensionnement)"
    content_label_objname = "calc_node_belt_conveyor_design"
    INPUTS = []
    OUTPUTS = []
    EXEMPLE = _BANDE


@register_node(OP_NODE_BUCKET_ELEVATOR)
class CalcNode_BucketElevator(InterfaceNode):
    MODELE = BucketElevator.Object
    icon = "icons/iso_elevateur_godets.svg"
    op_code = OP_NODE_BUCKET_ELEVATOR
    op_title = "Élévateur à godets (existant)"
    content_label_objname = "calc_node_bucket_elevator"
    INPUTS = []
    OUTPUTS = []
    EXEMPLE = _GODETS


@register_node(OP_NODE_BUCKET_ELEVATOR_DESIGN)
class CalcNode_BucketElevatorDesign(InterfaceNode):
    MODELE = BucketElevatorDesign.Object
    icon = "icons/iso_elevateur_godets_dim.svg"
    op_code = OP_NODE_BUCKET_ELEVATOR_DESIGN
    op_title = "Élévateur à godets (tension de bande)"
    content_label_objname = "calc_node_bucket_elevator_design"
    INPUTS = []
    OUTPUTS = []
    EXEMPLE = dict(_GODETS, W_installed=18500.0, bucket_mass=13.0, belt_mass_per_m=8.0, belt_width_mm=600.0,
                   bolt_diameter_mm=7.0, bolts_per_row=4, state='humide_sale', drum='garni_rainure',
                   takeup='contrepoids', fill=round(125 / 167.4, 6))
