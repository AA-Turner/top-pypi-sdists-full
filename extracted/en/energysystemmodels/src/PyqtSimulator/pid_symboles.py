"""Symbole P&ID normalisé de chaque nœud de la palette (VB116, étape 2).

Référence unique : la bibliothèque de la plateforme (``soberway-frontend``,
``pidLibrary.ts``), importée dans ``nodes/icons/pid/`` par
``tools/importer_symboles_pid.py``. Un même équipement porte le même symbole dans
PyqtSimulator et dans le P&ID de sie.soberwayenergy.com : la table suit la table IFC
du catalogue ``api_esm`` (``backend/api_esm/catalogue.py``).

``NOEUD_PID`` : module du nœud (``nodes/<module>.py``) → identifiant du symbole ; pour un
module qui enregistre plusieurs nœuds, la clé est ``module.Classe``.
``SANS_SYMBOLE`` : nœuds qui ne sont pas un équipement de procédé (signaux, études,
notes, conditions aux limites thermiques, calculs) — ils gardent leur icône propre,
avec la raison écrite. Un nœud de la palette qui n'est dans aucune des deux tables
fait échouer ``test/PyqtSimulator/test_symboles_pid_noeuds.py``.

Ce module ne change encore aucune icône : l'étape 3 de VB116 s'en servira.
"""

NOEUD_PID = {
    # --- Pompes, compresseurs, ventilateurs, turbines, moteurs (ISO 14617-9, ISO 10628-2)
    "pump": "pompe",
    # module à plusieurs nœuds : clé « module.Classe »
    "absorption_solution.CalcNode_SolutionPump": "pompe",
    "absorption_solution.CalcNode_SolutionValve": "detendeur",
    "compressor": "compresseur",
    "compressor_m": "comp-piston",
    "recip_compressor_winandy": "comp-piston",
    "volumetric_compressor": "comp-vis",
    "ahri540_compressor": "compresseur",
    "compressed_air_plant": "compresseur",
    "pump_vacuum.CalcNode_PumpSelectionDesign": "pompe",
    "pump_vacuum.CalcNode_ControlledCirculator": "circulateur",
    "pump_vacuum.CalcNode_VacuumSuctionLoad": "pompe-vide",
    "pump_vacuum.CalcNode_LiquidRingVacuumPump": "pompe-anneau",
    "pump_vacuum.CalcNode_VacuumVesselPumpDown": "pompe-vide",
    "drying_separation.CalcNode_DrumDryer": "secheur-tambour",
    "drying_separation.CalcNode_DrumDryerDesign": "secheur-tambour",
    "drying_separation.CalcNode_DryingKinetics": "secheur-plateaux",
    "drying_separation.CalcNode_ConveyorDryerDesign": "secheur-bande",
    "drying_separation.CalcNode_OilWaterSeparator": "sep-huile",
    "drying_separation.CalcNode_OilWaterSeparatorDesign": "sep-huile",
    "drying_separation.CalcNode_CycloneSeparator": "cyclone",
    "drying_separation.CalcNode_CycloneDesign": "cyclone",
    "drying_separation.CalcNode_CakeFiltration": "filtre-presse",
    "drying_separation.CalcNode_CakeFiltrationDesign": "filtre-presse",
    "electrical_design.CalcNode_CapacitorBankDesign": "condensateur",
    "electrical_design.CalcNode_StationaryBatteryDesign": "batterie-elec",
    "electrical_design.CalcNode_Lighting": "lampe",
    "electrical_design.CalcNode_LightingDesign": "lampe",
    "electrical_design.CalcNode_MotorPartLoad": "moteur",
    "electrical_design.CalcNode_MotorCircuit": "moteur",
    "electrical_design.CalcNode_MotorWithDrive": "variateur",
    "electrical_design.CalcNode_FanCoilDesign": "ventilo",
    "electrical_design.CalcNode_EconomicInsulation": "calorifuge",
    "thermal_equipment_design.CalcNode_Chimney": "cheminee",
    "thermal_equipment_design.CalcNode_ChimneyDesign": "cheminee",
    "thermal_equipment_design.CalcNode_IndustrialFurnace": "four",
    "thermal_equipment_design.CalcNode_IndustrialFurnaceDesign": "four",
    "radiant_furnace.CalcNode_RadiantFurnace": "four",
    "radiant_furnace.CalcNode_RadiantFurnaceDesign": "four",
    "thermal_equipment_design.CalcNode_RadiantFloorDesign": "plancher",
    "thermal_equipment_design.CalcNode_DHWStorageDesign": "ballon-ecs",
    "thermal_equipment_design.CalcNode_ExpansionTankDesign": "vase-expansion",
    "process_utilities.CalcNode_HydraulicSeparator": "bouteille-decouplage",
    "process_utilities.CalcNode_CondensingEconomizer": "economiseur",
    "process_utilities.CalcNode_DifferentialPressureMeter": "diaphragme",
    "process_utilities.CalcNode_DifferentialPressureMeterDesign": "diaphragme",
    "process_utilities.CalcNode_ThermalEnergyMeter": "cpt-thermique",
    "process_utilities.CalcNode_ConvectiveDryer": "secheur",
    "process_utilities.CalcNode_VolumetricPump": "pompe-vol",
    "process_utilities.CalcNode_SurfaceCondenser": "condenseur",
    "process_utilities.CalcNode_SurfaceCondenserBehavior": "condenseur",
    "process_utilities.CalcNode_SurfaceCondenserDesign": "condenseur",
    "process_utilities.CalcNode_BatchVessel": "double-enveloppe",
    "solids_handling.CalcNode_SizeReduction": "broyeur",
    "solids_handling.CalcNode_Extruder": "extrudeuse",
    "solids_handling.CalcNode_PneumaticConveying": "transport-pneu",
    "solids_handling.CalcNode_PneumaticConveyingDesign": "transport-pneu",
    "solids_handling.CalcNode_ScrewConveyor": "convoyeur-vis",
    "solids_handling.CalcNode_ScrewConveyorDesign": "convoyeur-vis",
    "solids_handling.CalcNode_BeltConveyor": "convoyeur-bande",
    "solids_handling.CalcNode_BeltConveyorDesign": "convoyeur-bande",
    "solids_handling.CalcNode_BucketElevator": "elevateur-godets",
    "solids_handling.CalcNode_BucketElevatorDesign": "elevateur-godets",
    "fan_curve": "ventilateur",
    "fan_power": "ventilateur",
    "turbine": "detente",
    "turbine_blade": "turbine-vapeur",
    "steam_turbine_willans": "turbine-vapeur",
    "gas_turbine": "turbine-gaz",
    "scroll_expander_lemort": "detente",
    "recip_engine": "moteur-thermique",
    "motor_pf_compensation": "moteur",
    # --- Échangeurs (ISO 14617-10)
    "Simple_HEX": "echangeur",
    "nut_hex": "echangeur",
    "dtlm_hex": "echangeur",
    "discretized_hex": "echangeur",
    "onecanal_hex": "double-tube",
    "shell_tube_hex": "tubes-calandre",
    "heat_plate_exchanger": "plaques-air",
    "solution_hex": "plaques",
    "borehole_hex": "echangeur",
    "coil": "serpentin",
    "desuperheater": "desurchauffeur",
    "condenser": "condenseur",
    "segmented_condenser": "condenseur",
    "evaporator": "evaporateur",
    "segmented_evaporator": "evaporateur",
    "evapocondenser": "cond-evaporatif",
    "air_cooler_design": "aerorefrigerant",
    "cooling_tower": "tour-forcee",
    "thermal_wheel_exchanger": "roue",
    "frost_plate": "evap-air",
    # --- Froid, CVC (EN 1861, EN 12792)
    "chiller": "groupe-froid",
    "chiller_part_load": "groupe-froid",
    "chiller_gordon_ng": "groupe-froid",
    "secondary_chiller": "groupe-froid",
    "absorption_chiller": "groupe-froid",
    "expansion_valve": "detendeur-thermo",
    "air_recovery_ahu": "cta",
    "air_recycling_ahu": "cta",
    "heating_coil": "batterie-chaude",
    "heating_coil_nut": "batterie-chaude",
    "cooling_coil": "batterie-froide",
    "cooling_coil_expert": "batterie-froide",
    "cooling_coil_sensible": "batterie-froide",
    "cooling_coil_tc": "batterie-froide",
    "humidificateur": "humidificateur",
    "aeraulic_filter": "filtre-air",
    "evaporative_cooler": "cond-evaporatif",
    "heating_terminal": "radiateur",
    "diffuser": "bouche-soufflage",
    "cold_storage_bang_bang": "groupe-froid",
    # --- Fours, chaudières, combustion
    "ng_boiler": "chaudiere-tf",
    "electric_boiler": "chaudiere-elec",
    "combustor": "bruleur",
    "oxy_combustion": "bruleur",
    # --- Réservoirs et capacités
    "tank": "reservoir",
    "mixed_storage": "ballon-v",
    "stratified_storage": "ballon-v",
    "buffer_tank_dyn": "ballon-v",
    "flash_tank": "ballon-v",
    # --- Colonnes, réacteurs, séparation
    "shortcut_column": "colonne",
    "activity_column": "colonne",
    "kremser_cascade": "colonne-garnie",
    "cold_drying_adsorption.CalcNode_DeepBedDryer": "secheur",
    "cold_drying_adsorption.CalcNode_AdsorptionBed": "lit-fixe",
    "cold_drying_adsorption.CalcNode_AdsorptionBedDesign": "lit-fixe",
    "cold_drying_adsorption.CalcNode_RotaryRegenerator": "roue",
    "liquefaction_and_packing.CalcNode_PackedColumn": "colonne-garnie",
    "liquefaction_and_packing.CalcNode_PackedColumnDesign": "colonne-garnie",
    "absorber": "colonne-garnie",
    "desorber": "colonne-plateaux",
    "stirred_tank_reactor": "reacteur",
    "plug_flow_reactor": "reacteur-tubulaire",
    "gibbs_reactor": "reacteur",
    "ergun_packed_bed": "lit-fixe",
    "reformer": "four-tubulaire",
    "gasifier": "reacteur",
    "separator": "ballon-v",
    "three_phase_flash": "ballon-h",
    "multicomponent_flash": "ballon-v",
    "component_separator": "membrane",
    "reverse_osmosis": "membrane",
    "evaporative_crystallizer": "cristalliseur",
    "multi_effect_evaporator": "evaporateur-conc",
    "msf": "evaporateur-conc",
    "mvr": "evaporateur-conc",
    "spray_dryer": "atomiseur",
    "wastewater_aeration": "bassin",
    # --- Tuyauterie, robinetterie (ISO 14617-8, ISO 10628-2)
    "straight_pipe": "l-principal",
    "general_valve": "vanne",
    "gate_valve": "vanne-opercule",
    "globe_valve": "vanne-soupape",
    "ball_valve": "vanne-sphere",
    "butterfly_valve": "vanne-papillon",
    "rect_butterfly_valve": "registre",
    "check_valve": "clapet",
    "movable_flap": "clapet-battant",
    "ta_valve": "vanne-equilibrage",
    "valve3way": "vanne-3v-reg",
    "prv": "detendeur",
    "psv": "soupape",
    "pbv": "vanne-reg",
    "fcv": "vanne-reg",
    "gpv": "vanne-reg",
    "dp_regulator": "detendeur",
    "steam_letdown_station": "detendeur",
    "safety_valves.CalcNode_SafetyReliefValve": "soupape",
    "safety_valves.CalcNode_SafetyReliefValveDesign": "soupape",
    "safety_valves.CalcNode_PressureReducingValve": "detendeur",
    "safety_valves.CalcNode_PressureReducingValveDesign": "detendeur",
    "strainers_and_beds.CalcNode_LiquidStrainer": "filtre-y",
    "strainers_and_beds.CalcNode_LiquidStrainerDesign": "filtre-y",
    "strainers_and_beds.CalcNode_LowReynoldsFlowMeter": "venturi",
    "strainers_and_beds.CalcNode_ZincOxideBed": "lit-fixe",
    "strainers_and_beds.CalcNode_ZincOxideBedDesign": "lit-fixe",
    "steam_trap": "purgeur",
    "ejector": "pompe-jet",
    "mixing_chamber": "pompe-jet",
    "orifice": "diaphragme",
    "nozzle": "venturi",
    "gradual_contraction": "reduc-conc",
    "sudden_contraction": "reduc-conc",
    "gradual_expansion": "reduc-conc",
    "sudden_expansion": "reduc-conc",
    "splitter": "jonction",
    "aeraulic_damper": "registre",
    "aeraulic_iris_damper": "registre",
    # --- Électrique (IEC 60617)
    "transformer_balance": "transfo",
    "pv_generateur": "pv",
    "pv_onduleur": "onduleur",
    "pv_stockage": "batterie-elec",
    "solar_collector": "pv",
    "electrolyzer": "equip-generique",
    "fuel_cell": "equip-generique",
    "waste_heat_and_drives.CalcNode_SynchronousGenerator": "generateur",
    "waste_heat_and_drives.CalcNode_SpeedGear": "equip-generique",
    "waste_heat_and_drives.CalcNode_JournalBearing": "equip-generique",
    # --- Instrumentation, comptage, limites de fluide
    "input": "source-entree",
    "source_P_h": "source-entree",
    "air_input": "source-entree",
    "output": "sortie-puits",
    "air_output": "sortie-puits",
    "emitter": "sortie-puits",
    "free_discharge": "sortie-puits",
    # --- Hydraulique de puissance (ISO 1219-1)
}

SANS_SYMBOLE = {
    # Signaux, régulation, affichage : lignes de signal ISA, pas d'équipement.
    "signal_adaptive_pid": "régulateur (signal)",
    "signal_display": "afficheur (signal)",
    "signal_display_multi": "afficheur (signal)",
    "signal_generators": "générateur de signal",
    "signal_onoff": "régulateur tout ou rien (signal)",
    "time_series": "série chronologique (signal)",
    "spot_price_fr": "prix de marché (donnée)",
    "outdoor_temperature": "météo (donnée)",
    "random_meteo": "météo (donnée)",
    "cold_drying_adsorption.CalcNode_FoodCoolingTime": "durée de refroidissement d'un produit (calcul)",
    "cold_drying_adsorption.CalcNode_FoodFreezingTime": "durée de congélation d'un produit (calcul)",
    "cold_drying_adsorption.CalcNode_ColdRoomLoad": "local (bilan), pas un appareil",
    "cold_drying_adsorption.CalcNode_DiffusionDrying": "durée de séchage d'un produit (calcul)",
    "cold_drying_adsorption.CalcNode_NoduleStorageDesign": "dimensionnement d'une cuve, sans raccord",
    "gas_and_refrigerant_lines.CalcNode_GasPipeline": "longue conduite de gaz : garde une icône distincte de la ligne de StraightPipe",
    "gas_and_refrigerant_lines.CalcNode_GasPipelineDesign": "diamètre de conduite (calcul)",
    "gas_and_refrigerant_lines.CalcNode_FannoPipe": "écoulement compressible depuis un réservoir : garde une icône distincte de la ligne de StraightPipe",
    "gas_and_refrigerant_lines.CalcNode_TwoPhasePipe": "quatre raccords (gaz, liquide) ; le symbole de ligne de la plateforme n'a que 2 ports",
    "gas_and_refrigerant_lines.CalcNode_RefrigerantLine": "chute de température de saturation : garde une icône distincte de la ligne de StraightPipe",
    "gas_and_refrigerant_lines.CalcNode_RefrigerantLineDesign": "diamètre de tube en cuivre (calcul)",
    "utility_savings.CalcNode_CompressedAirLeak": "fuite (bilan de perte), pas un équipement",
    "utility_savings.CalcNode_CompressedAirLeakTest": "essai de fuites (mesure)",
    "utility_savings.CalcNode_BlowdownSavings": "économie avant/après (bilan)",
    "utility_savings.CalcNode_CondensateReturnSavings": "économie avant/après (bilan)",
    "utility_savings.CalcNode_SteamTrapSurvey": "relevé d'un parc de purgeurs (liste)",
    "utility_savings.CalcNode_BareFittingLoss": "économie de calorifugeage (bilan)",
    "liquefaction_and_packing.CalcNode_GasLiquefier": "cycle complet (compresseur, échangeurs, turbine, vanne, séparateur)",
    "liquefaction_and_packing.CalcNode_PackedBedHeight": "hauteur de garnissage (calcul)",
    "liquefaction_and_packing.CalcNode_BatchDistillation": "bilan d'une charge, sans raccord",
    "text_note": "note de dessin",
    "electrical_design.CalcNode_Cable": "câble (ligne) : le symbole de ligne de la plateforme n'a pas de hauteur",
    "electrical_design.CalcNode_CableDesign": "câble (ligne) : le symbole de ligne de la plateforme n'a pas de hauteur",
    "process_utilities.CalcNode_Agitator": "deux raccords (cuve traversée) ; le symbole de la plateforme n'a qu'un port (arbre)",
    "process_utilities.CalcNode_SteamBoiler": "quatre raccords (eau, vapeur, purge, fumées) ; le symbole de la plateforme n'a que 3 ports",
    "waste_heat_and_drives.CalcNode_WasteHeatBoiler": "cinq raccords (gaz, eau, vapeur, purge) ; le symbole de la plateforme n'a que 3 ports",
    "waste_heat_and_drives.CalcNode_WasteHeatBoilerDesign": "cinq raccords (gaz, eau, vapeur, purge) ; le symbole de la plateforme n'a que 3 ports",
    "process_utilities.CalcNode_Deaerator": "cinq raccords (vapeur, appoint, retours, eau alimentaire, évent) ; le symbole de la plateforme n'a que 4 ports",
    "process_utilities.CalcNode_RefrigeratedDryer": "trois raccords (entrée, air sec, condensats) ; le symbole de la plateforme n'a que 2 ports",
    "process_utilities.CalcNode_AdsorptionDryer": "trois raccords (entrée, air sec, purge) ; le symbole de la plateforme n'a que 2 ports",
    # Études et calculs sans équipement physique.
    "pinch_study": "étude de pincement",
    "exergy_study": "étude exergétique",
    "energy_bill": "facture (calcul)",
    "sonelgaz_studies": "étude tarifaire Sonelgaz, Algérie (calcul)",
    "energy_audit": "audit énergétique : droite, rentabilité, actions (calcul)",
    "audit_measurements": "audit énergétique : charge d'un moteur, eau de tour, tirage thermique, bain ouvert (calcul)",
    "audit_balances": "audit énergétique : chauffage par degrés-jours, cogénération (calcul)",
    "audit_envelope": "test d'étanchéité, degrés-jours mensuels, économies d'eau chaude (calcul)",
    "audit_tariffs": "facture d'électricité générique, stratégie de stockage de glace (calcul)",
    "audit_flows": "ventilateur ou pompe à débit variable, réglages comparés (calcul)",
    "audit_electricity": "rendement minimal d'un moteur, Union européenne (calcul)",
    "audit_cooling": "free-cooling à eau par la tour (calcul)",
    "radiant_furnace.CalcNode_FlueGasRadiation": "rayonnement des fumées (calcul)",
    "ng_heating_value": "pouvoir calorifique (calcul)",
    "economic_pipe_diameter": "diamètre économique (calcul)",
    "hybrid_heat_dispatch": "répartition de production (calcul)",
    "ta_valve_optim": "réglage de vannes (calcul)",
    "pv_production": "productible PV (calcul)",
    "pv_noeud": "nœud de bilan électrique",
    "pv_reseau": "raccordement réseau (limite)",
    "pv_utilisation": "consommation électrique (limite)",
    "recycle_tear": "coupure de recyclage (numérique)",
    "pinch_hex": "échangeur à raccords en diagonale (4 coins, placement propre getSocketPosition) ; les ports de l'échangeur de la plateforme sont au milieu des côtés",
    "dcv_3_2": "icône actuelle = distributeur ISO 1219-1 à 3 orifices ; le distributeur de la plateforme n'a que 2 ports",
    "dcv_4_2": "icône actuelle = distributeur ISO 1219-1 à 4 orifices ; le distributeur de la plateforme n'a que 2 ports",
    "dcv_4_3_b": "icône actuelle = distributeur ISO 1219-1 à 4 orifices ; le distributeur de la plateforme n'a que 2 ports",
    "manifold": "collecteur à piquages multiples ; la plateforme n'a qu'une jonction à 1 port",
    "mixer": "mélangeur à nombre d'entrées réglable (2 à 8), dessiné en triangle : entrées sur la base, sortie à la pointe (icons/melangeur_triangle.svg) ; la plateforme n'a qu'une jonction à 1 port",
    "sensor": "icône déjà au symbole ISA 5.1 (bulle d'instrument), prise sous la bulle ; les ports de la bulle de la plateforme sont à l'intérieur du cercle",
    "air_sensor": "icône déjà au symbole ISA 5.1 (bulle d'instrument), prise sous la bulle ; les ports de la bulle de la plateforme sont à l'intérieur du cercle",
    "steam_line": "conduite vapeur à deux sorties (vapeur, condensats) : le symbole de ligne de la plateforme n'a pas de hauteur, les deux raccords s'y superposeraient (mesuré par tools/audit_raccords_pid.py)",
    "absorption_solution.CalcNode_SolutionRecycle": "coupure de recyclage de solution (numérique)",
    "operations": "opérations arithmétiques (signal)",
    # Bâtiment et conditions aux limites thermiques.
    "building_volume": "volume de bâtiment",
    "composite_wall": "paroi (thermique du bâtiment)",
    "thermal_network": "réseau thermique RC",
    "thermal_load": "charge thermique (limite)",
    # Singularités aérauliques et hydrauliques : coefficients de perte, pas de symbole
    # P&ID propre (portées par la ligne, comme dans le P&ID de la plateforme).
    "aeraulic_bend": "coude de gaine (perte de charge)",
    "aeraulic_obstruction": "obstruction de gaine (perte de charge)",
    "aeraulic_straight_pipe": "gaine (ligne)",
    "buried_pipes.CalcNode_BuriedPipe": "conduite sous le sol : la plateforme n'a que la ligne calorifugée, sans repère d'enfouissement",
    "buried_pipes.CalcNode_BuriedPipePair": "quatre raccords (aller, retour) ; le symbole de ligne de la plateforme n'a que 2 ports",
    "buried_pipes.CalcNode_BuriedTrench": "quatre raccords (aller, retour) ; le symbole de ligne de la plateforme n'a que 2 ports",
    "buried_pipes.CalcNode_SoilTemperature": "température du sol (donnée)",
    "buried_pipes.CalcNode_BuriedPipeDesign": "épaisseur d'isolant (calcul)",
    "aeraulic_tee": "té de gaine (perte de charge)",
    "converging_tee": "té (perte de charge)",
    "diverging_tee": "té (perte de charge)",
    "curved_bend": "coude (perte de charge)",
    "edged_bend": "coude (perte de charge)",
    "darby_method_3k": "singularité 3-K (perte de charge)",
    "hooper_method_2k": "singularité 2-K (perte de charge)",
    "screen_grid": "grille (perte de charge)",
    "thick_grid_plate": "plaque perforée (perte de charge)",
    "entrance_shaft": "entrée de gaine (perte de charge)",
    "fan_system_effect": "effet système (perte de charge)",
    "air_mixer": "mélange d'air (bilan)",
}


# ---------------------------------------------------------------------------
# Branchement (étape 3), actif par défaut depuis l'étape 6 (2026-12-20) après
# l'audit des raccords (tools/audit_raccords_pid.py) et la relecture des scènes ;
# ESM_SYMBOLES_PID=0 rend l'ancien rendu.
# ---------------------------------------------------------------------------
import os as _os

VARIABLE_OPTION = "ESM_SYMBOLES_PID"


def symboles_pid_actifs():
    """Vrai par défaut (étape 6 de VB116, 2026-12-20) ; ``ESM_SYMBOLES_PID`` à 0, non,
    false ou no rend les icônes d'origine."""
    return _os.environ.get(VARIABLE_OPTION, "").strip().lower() not in ("0", "non", "false", "no")


def cle_noeud(classe):
    """Clé de la table pour une classe de nœud : ``module.Classe`` si elle y est,
    sinon ``module``."""
    module = str(getattr(classe, "__module__", "")).rsplit(".", 1)[-1]
    fine = "%s.%s" % (module, getattr(classe, "__name__", ""))
    return fine if fine in NOEUD_PID or fine in SANS_SYMBOLE else module


def icone_pid(classe):
    """Chemin (relatif à ``nodes/``) du symbole P&ID de la classe de nœud, ou None."""
    ident = NOEUD_PID.get(cle_noeud(classe))
    return "icons/pid/%s.svg" % ident if ident else None


def appliquer(classe):
    """Remplace l'icône de la classe de nœud par son symbole P&ID si l'option est
    active ; l'icône d'origine reste dans ``icon_historique``. Renvoie la classe."""
    if not symboles_pid_actifs():
        return classe
    chemin = icone_pid(classe)
    if chemin and "icon" in vars(classe):
        classe.icon_historique = classe.icon
        classe.icon = chemin
    return classe


_PORTS = None


def ports_symbole(icone):
    """((w, h), [(x, y), …]) des ports du symbole ``icons/pid/<id>.svg`` d'après
    ``icons/pid/catalogue.json`` (bibliothèque de la plateforme), ou None."""
    global _PORTS
    icone = str(icone or "")
    if not icone.startswith("icons/pid/"):
        return None
    if _PORTS is None:
        import json
        chemin = _os.path.join(_os.path.dirname(__file__), "nodes", "icons", "pid", "catalogue.json")
        with open(chemin, encoding="utf-8") as f:
            _PORTS = {s["id"]: ((float(s["w"]), float(s["h"])), [tuple(map(float, p)) for p in s.get("ports") or []])
                      for s in json.load(f)["symboles"]}
    return _PORTS.get(icone[len("icons/pid/"):-len(".svg")])
