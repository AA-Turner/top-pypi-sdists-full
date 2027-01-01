from PyQt5.QtGui import *
from PyQt5.QtCore import *
from PyQt5.QtWidgets import *

from PyqtSimulator.calc_conf import *
from NodeEditor.nodeeditor.utils import dumpException


class QDMDragListbox(QListWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self._sections = {}
        self.initUI()

    def initUI(self):
        # init
        self.setIconSize(QSize(32, 32))
        self.setSelectionMode(QAbstractItemView.SingleSelection)
        self.setDragEnabled(True)
        self.itemClicked.connect(self.onItemClicked)

        self.addMyItems()

    def _build_node_icon_pixmap(self, icon_path):
        """Construit un pixmap utilisable en palette, y compris depuis un SVG."""
        size = self.iconSize()
        icon = QIcon(icon_path)
        pixmap = icon.pixmap(size)
        if not pixmap.isNull():
            return self._eclaircir_symbole_sombre(pixmap)

        # Fallback ultime: lecture directe du fichier (cas raster simple).
        pixmap = QPixmap(icon_path)
        if not pixmap.isNull():
            return pixmap.scaled(size, Qt.KeepAspectRatio, Qt.SmoothTransformation)

        # Evite d'avoir des items sans objet drag pixmap.
        empty = QPixmap(size)
        empty.fill(Qt.transparent)
        return empty

    #: teinte des symboles noirs sur le fond sombre de la palette (#343131, qss rtd)
    TEINTE_SYMBOLE_PALETTE = QColor(232, 232, 232)

    @classmethod
    def _eclaircir_symbole_sombre(cls, pixmap):
        """Éclaircit un symbole monochrome noir pour le fond sombre de la palette.

        Les symboles de procédé (``iso_*``, ``cta_*``) sont tracés en noir pour la
        scène, qui est blanche ; posés tels quels sur le fond #343131 de la
        palette, ils étaient quasi invisibles (constat du 28/09/2026). Seuls les
        symboles sombres ET sans couleur sont repeints : les icônes colorées
        (signaux bleus, chaudière) gardent leurs couleurs.
        """
        img = pixmap.toImage().convertToFormat(QImage.Format_ARGB32)
        opaques = sombres = colores = 0
        for y in range(img.height()):
            for x in range(img.width()):
                c = QColor.fromRgba(img.pixel(x, y))
                if c.alpha() <= 32:
                    continue
                opaques += 1
                if c.lightness() < 110:
                    sombres += 1
                if c.hslSaturation() > 80 and 40 < c.lightness() < 215:
                    colores += 1
        if not opaques or sombres < 0.8 * opaques or colores > 0.05 * opaques:
            return pixmap
        teinte = QPixmap(pixmap.size())
        teinte.fill(Qt.transparent)
        p = QPainter(teinte)
        p.drawPixmap(0, 0, pixmap)
        p.setCompositionMode(QPainter.CompositionMode_SourceIn)
        p.fillRect(teinte.rect(), cls.TEINTE_SYMBOLE_PALETTE)
        p.end()
        return teinte


    def addMyItems(self):
        keys = [op for op in CALC_NODES if op not in OPCODES_HORS_PALETTE]
        keys.sort()
        #: réseau eau : modèles adossés à ``ThermodynamicCycles.Hydraulic``
        hydraulic_opcodes = {
            OP_NODE_TA_VALVE,
            OP_NODE_VALVE3WAY,
            OP_NODE_DCV_3_2,
            OP_NODE_DCV_4_2,
            OP_NODE_DCV_4_3_B,
            OP_NODE_STRAIGHT_PIPE,
            OP_NODE_ECONOMIC_PIPE_DIAMETER,
            OP_NODE_CURVED_BEND,
            OP_NODE_COIL,
            OP_NODE_TANK,
            OP_NODE_EDGED_BEND,
            OP_NODE_SUDDEN_CONTRACTION,
            OP_NODE_SUDDEN_EXPANSION,
            OP_NODE_GRADUAL_EXPANSION,
            OP_NODE_GRADUAL_CONTRACTION,
            OP_NODE_DP_REGULATOR,
            OP_NODE_CONVERGING_TEE,
            OP_NODE_DIVERGING_TEE,
            OP_NODE_MANIFOLD,
            OP_NODE_ENTRANCE_SHAFT,
            OP_NODE_ERGUN_PACKED_BED,
            OP_NODE_FREE_DISCHARGE,
            OP_NODE_MOVABLE_FLAP,
            OP_NODE_RECT_BUTTERFLY_VALVE,
            OP_NODE_SCREEN_GRID,
            OP_NODE_THICK_GRID_PLATE,
            # équipements d'EPANET (2026-11-09), solveur nodal
            OP_NODE_PRV,
            OP_NODE_PSV,
            OP_NODE_FCV,
            OP_NODE_PBV,
            OP_NODE_GPV,
            OP_NODE_EMITTER,
            # charge thermique d'un circuit (12/11/2026), solveur nodal
            OP_NODE_THERMAL_LOAD,
            # TAValveOptim : etude d'equilibrage du reseau resolu (12/11/2026)
            OP_NODE_TA_VALVE_OPTIM,
        }
        #: réseau air : modèles adossés à ``ThermodynamicCycles.Aeraulic``
        aeraulic_opcodes = {
            OP_NODE_AERAULIC_STRAIGHT_PIPE,
            OP_NODE_AERAULIC_BEND,
            OP_NODE_AERAULIC_TEE,
            OP_NODE_AERAULIC_DAMPER,
            OP_NODE_AERAULIC_FILTER,
            OP_NODE_AERAULIC_IRIS_DAMPER,
            OP_NODE_AERAULIC_OBSTRUCTION,
            OP_NODE_FAN_SYSTEM_EFFECT,
        }
        #: composants d'éjecteur : modèles de ``ThermodynamicCycles.Ejector``
        #: (détente/compression de vapeur, pas des organes de chaîne d'air)
        ejector_opcodes = {
            OP_NODE_EJECTOR,
            OP_NODE_NOZZLE,
            OP_NODE_MIXING_CHAMBER,
            OP_NODE_DIFFUSER,
        }
        cta_opcodes = {
            OP_NODE_AIR_INPUT,
            OP_NODE_AIR_OUTPUT,
            OP_NODE_RANDOM_METEO,
            OP_NODE_AIRMIX,
            OP_NODE_HEATING_COIL,
            OP_NODE_HEATING_COIL_NUT,
            OP_NODE_COOLING_COIL,
            OP_NODE_COOLING_COIL_TC,
            OP_NODE_COOLING_COIL_SENSIBLE,
            OP_NODE_COOLING_COIL_EXPERT,
            OP_NODE_HMD,
            OP_NODE_EVAPORATIVE_COOLER,
            OP_NODE_HEAT_PLATE,
            OP_NODE_THERMAL_WHEEL,
            OP_NODE_SPLITTER,
            OP_NODE_AIR_RECYCLING_AHU,
            OP_NODE_AIR_RECOVERY_AHU,
            OP_NODE_AIR_SENSOR,
        }
        math_opcodes = {
            OP_NODE_ADD,
            OP_NODE_SUB,
            OP_NODE_MUL,
            OP_NODE_DIV,
        }
        signal_gen_opcodes = {
            OP_NODE_SIGNAL_CONST,
            OP_NODE_SIGNAL_SINE,
            OP_NODE_SIGNAL_RAMP,
            OP_NODE_SIGNAL_STEP,
            OP_NODE_SIGNAL_SQUARE,
            OP_NODE_SIGNAL_PID,
            OP_NODE_SIGNAL_ADAPTIVE_PID,
            OP_NODE_SIGNAL_ONOFF,
            OP_NODE_SIGNAL_DISPLAY,
            OP_NODE_SIGNAL_MULTI_DISPLAY,
            OP_NODE_TIME_SERIES,
            OP_NODE_TEXT_NOTE,
        }

        groups = {
            "Calculs et signaux": [],
            "Modeles CTA (chaine d'air)": [],
            "Aeraulique (reseau air)": [],
            "Hydraulique (reseau eau)": [],
            "Courants et Mesures": [],
            "Operations de separation": [],
            "Echange thermique": [],
            "Reacteurs": [],
            "Production d'utilite": [],
            "Machines tournantes": [],
            "Ejecteur (tuyere, chambre, diffuseur)": [],
            "Melange et division": [],
            "Equipements de transfert": [],
            "Utilitaires et outils": [],
            "Autres modeles": [],
        }

        for key in keys:
            node = get_class_from_opcode(key)

            if key in signal_gen_opcodes:
                groups["Calculs et signaux"].append(node)
                continue

            if key in math_opcodes:
                groups["Calculs et signaux"].append(node)
                continue

            if key in ejector_opcodes:
                groups["Ejecteur (tuyere, chambre, diffuseur)"].append(node)
                continue

            if key in aeraulic_opcodes:
                groups["Aeraulique (reseau air)"].append(node)
                continue

            if key in hydraulic_opcodes:
                groups["Hydraulique (reseau eau)"].append(node)
                continue

            if key in cta_opcodes:
                groups["Modeles CTA (chaine d'air)"].append(node)
                continue

            mapped_group = self._groupForOpcode(key)
            if mapped_group is not None:
                groups[mapped_group].append(node)
                continue

            group_name = self._groupForNode(node)
            groups[group_name].append(node)

        section_order = [
            "Courants et Mesures",
            "Calculs et signaux",
            "Modeles CTA (chaine d'air)",
            "Aeraulique (reseau air)",
            "Hydraulique (reseau eau)",
            "Operations de separation",
            "Echange thermique",
            "Reacteurs",
            "Production d'utilite",
            "Machines tournantes",
            "Ejecteur (tuyere, chambre, diffuseur)",
            "Melange et division",
            "Equipements de transfert",
            "Utilitaires et outils",
            "Autres modeles",
        ]

        for name in section_order:
            nodes = groups.get(name, [])
            if not nodes:
                continue
            section_key = self.addSectionHeader(name, expanded=(name == "Calculs et signaux"))
            for node in nodes:
                self.addMyItem(node.op_title, node.icon, node.op_code, section_key=section_key)

    def _groupForOpcode(self, opcode):
        """Deterministic grouping for known nodes to avoid keyword misclassification."""
        calculs_signaux = {
            OP_NODE_ADD,
            OP_NODE_SUB,
            OP_NODE_MUL,
            OP_NODE_DIV,
            OP_NODE_SIGNAL_CONST,
            OP_NODE_SIGNAL_SINE,
            OP_NODE_SIGNAL_RAMP,
            OP_NODE_SIGNAL_STEP,
            OP_NODE_SIGNAL_SQUARE,
            OP_NODE_SIGNAL_PID,
            OP_NODE_SIGNAL_ADAPTIVE_PID,
            OP_NODE_SIGNAL_ONOFF,
            OP_NODE_SIGNAL_DISPLAY,
            OP_NODE_SIGNAL_MULTI_DISPLAY,
            OP_NODE_TIME_SERIES,
            OP_NODE_TEXT_NOTE,
        }

        courants = {
            OP_NODE_DP_METER,
            OP_NODE_DP_METER_DESIGN,
            OP_NODE_LOW_REYNOLDS_FLOW_METER,
            OP_NODE_THERMAL_ENERGY_METER,
            OP_NODE_INPUT,
            OP_NODE_INPUT_P_h,
            OP_NODE_RECYCLE,
            OP_NODE_SOLUTION_RECYCLE,
            OP_NODE_OUTPUT,
            OP_NODE_SENSOR,
            OP_NODE_AIR_INPUT,
            OP_NODE_AIR_OUTPUT,
            OP_NODE_AIR_SENSOR,
            OP_NODE_RANDOM_METEO,
        }

        operations_separation = {
            OP_NODE_DRUM_DRYER,
            OP_NODE_DRUM_DRYER_DESIGN,
            OP_NODE_DRYING_KINETICS,
            OP_NODE_CONVEYOR_DRYER_DESIGN,
            OP_NODE_DEEP_BED_DRYER,
            OP_NODE_DIFFUSION_DRYING,
            OP_NODE_ADSORPTION_BED,
            OP_NODE_ADSORPTION_BED_DESIGN,
            OP_NODE_OIL_WATER_SEPARATOR,
            OP_NODE_OIL_WATER_SEPARATOR_DESIGN,
            OP_NODE_CYCLONE_SEPARATOR,
            OP_NODE_CYCLONE_DESIGN,
            OP_NODE_CAKE_FILTRATION,
            OP_NODE_CAKE_FILTRATION_DESIGN,
            OP_NODE_ADSORPTION_DRYER,
            OP_NODE_REFRIGERATED_DRYER,
            OP_NODE_CONVECTIVE_DRYER,
            OP_NODE_MULTICOMPONENT_FLASH,
            OP_NODE_THREE_PHASE_FLASH,
            OP_NODE_KREMSER_CASCADE,
            OP_NODE_GAS_LIQUEFIER,
            OP_NODE_PACKED_COLUMN,
            OP_NODE_PACKED_COLUMN_DESIGN,
            OP_NODE_PACKED_BED_HEIGHT,
            OP_NODE_BATCH_DISTILLATION,
            OP_NODE_SHORTCUT_COLUMN,
            OP_NODE_ACTIVITY_COLUMN,
            OP_NODE_COMPONENT_SEPARATOR,
            OP_NODE_EVAPORATIVE_CRYSTALLIZER,
            OP_NODE_SEPARATOR,
            OP_NODE_FLASHTANK,
            OP_NODE_ABSORBER,
            OP_NODE_DESORBER,
            OP_NODE_SOLUTION_PUMP,
            OP_NODE_SOLUTION_VALVE,
            OP_NODE_REVERSE_OSMOSIS,
            OP_NODE_MSF,
            OP_NODE_WASTEWATER_AERATION,
            OP_NODE_MULTI_EFFECT_EVAPORATOR,
        }

        echange_thermique = {
            OP_NODE_FAN_COIL_DESIGN,
            OP_NODE_ECONOMIC_INSULATION,
            OP_NODE_RADIANT_FLOOR_DESIGN,
            OP_NODE_CONDENSING_ECONOMIZER,
            OP_NODE_SURFACE_CONDENSER,
            OP_NODE_SURFACE_CONDENSER_BEHAVIOR,
            OP_NODE_SURFACE_CONDENSER_DESIGN,
            OP_NODE_BATCH_VESSEL,
            OP_NODE_EVAP,
            OP_NODE_DESU,
            OP_NODE_COND,
            OP_NODE_HEXT,
            OP_NODE_ONECANAL_HEX,
            OP_NODE_NUT_HEX,
            OP_NODE_DTLM_HEX,
            OP_NODE_PINCH_HEX,
            OP_NODE_EVAPOCONDENSER,
            OP_NODE_HEAT_PLATE,
            OP_NODE_THERMAL_WHEEL,
            OP_NODE_DISCRETIZED_HEX,
            OP_NODE_ROTARY_REGENERATOR,
            OP_NODE_SEGMENTED_EVAPORATOR,
            OP_NODE_SEGMENTED_CONDENSER,
            OP_NODE_AIR_COOLER_DESIGN,
            OP_NODE_STEAM_LINE,
            OP_NODE_GAS_PIPELINE,
            OP_NODE_GAS_PIPELINE_DESIGN,
            OP_NODE_FANNO_PIPE,
            OP_NODE_TWO_PHASE_PIPE,
            OP_NODE_REFRIGERANT_LINE,
            OP_NODE_REFRIGERANT_LINE_DESIGN,
            OP_NODE_BURIED_PIPE,
            OP_NODE_BURIED_PIPE_PAIR,
            OP_NODE_BURIED_TRENCH,
            OP_NODE_SOIL_TEMPERATURE,
            OP_NODE_BURIED_PIPE_DESIGN,
            OP_NODE_STEAM_TRAP,
            OP_NODE_STEAM_TRAP_SURVEY,
            OP_NODE_BLOWDOWN_SAVINGS,
            OP_NODE_CONDENSATE_RETURN_SAVINGS,
            OP_NODE_BARE_FITTING_LOSS,
            OP_NODE_BUFFER_TANK_DYN,
            OP_NODE_SOLUTIONHEX,
            OP_NODE_HEATING_COIL,
            OP_NODE_HEATING_COIL_NUT,
            OP_NODE_COOLING_COIL,
            OP_NODE_COOLING_COIL_TC,
            OP_NODE_COOLING_COIL_SENSIBLE,
            OP_NODE_COOLING_COIL_EXPERT,
            OP_NODE_BOREHOLE_HEX,
            OP_NODE_COOLING_TOWER,
            OP_NODE_SOLAR_COLLECTOR,
            OP_NODE_COMPOSITE_WALL,
            OP_NODE_THERMAL_ELEMENT,
            OP_NODE_THERMAL_BOUNDARY,
        }

        reacteurs = {
            OP_NODE_GT_COMBUSTOR,
            OP_NODE_REFORMER,
            OP_NODE_GIBBS_REACTOR,
            OP_NODE_PLUG_FLOW_REACTOR,
            OP_NODE_STIRRED_TANK_REACTOR,
            OP_NODE_ELECTROLYZER,
            OP_NODE_FUEL_CELL,
        }

        production_utilite = {
            OP_NODE_CABLE,
            OP_NODE_CABLE_DESIGN,
            OP_NODE_CAPACITOR_BANK_DESIGN,
            OP_NODE_STATIONARY_BATTERY_DESIGN,
            OP_NODE_LIGHTING,
            OP_NODE_LIGHTING_DESIGN,
            OP_NODE_CHIMNEY,
            OP_NODE_CHIMNEY_DESIGN,
            OP_NODE_INDUSTRIAL_FURNACE,
            OP_NODE_INDUSTRIAL_FURNACE_DESIGN,
            OP_NODE_FLUE_GAS_RADIATION,
            OP_NODE_RADIANT_FURNACE,
            OP_NODE_RADIANT_FURNACE_DESIGN,
            OP_NODE_DEAERATOR,
            OP_NODE_STEAM_BOILER,
            OP_NODE_WASTE_HEAT_BOILER,
            OP_NODE_WASTE_HEAT_BOILER_DESIGN,
            OP_NODE_DHW_STORAGE_DESIGN,
            OP_NODE_ABSORPTION_CHILLER,
            OP_NODE_CHILLER_GORDON_NG,
            OP_NODE_CHILLER_PART_LOAD,
            OP_NODE_SECONDARY_CHILLER,
            OP_NODE_NG_BOILER,
            OP_NODE_NG_HEATING_VALUE,
            OP_NODE_FROST_PLATE,
            OP_NODE_ELECTRIC_BOILER,
            OP_NODE_PV_PRODUCTION,
            OP_NODE_PV_GENERATEUR,
            OP_NODE_PV_ONDULEUR,
            OP_NODE_PV_STOCKAGE,
            OP_NODE_PV_NOEUD,
            OP_NODE_PV_UTILISATION,
            OP_NODE_PV_RESEAU,
            OP_NODE_MOTOR_PF_COMPENSATION,
            OP_NODE_TRANSFORMER_BALANCE,
        }

        machines_tournantes = {
            OP_NODE_PUMP_SELECTION_DESIGN,
            OP_NODE_CONTROLLED_CIRCULATOR,
            OP_NODE_VACUUM_SUCTION_LOAD,
            OP_NODE_LIQUID_RING_VACUUM_PUMP,
            OP_NODE_VACUUM_VESSEL_PUMP_DOWN,
            OP_NODE_MOTOR_PART_LOAD,
            OP_NODE_MOTOR_CIRCUIT,
            OP_NODE_MOTOR_WITH_DRIVE,
            OP_NODE_VOLUMETRIC_PUMP,
            OP_NODE_AGITATOR,
            OP_NODE_PUMP,
            OP_NODE_COMPRESSED_AIR_PLANT,
            OP_NODE_COMPRESSED_AIR_LEAK,
            OP_NODE_COMPRESSED_AIR_LEAK_TEST,
            OP_NODE_SIZE_REDUCTION,
            OP_NODE_EXTRUDER,
            OP_NODE_PNEUMATIC_CONVEYING,
            OP_NODE_PNEUMATIC_CONVEYING_DESIGN,
            OP_NODE_SCREW_CONVEYOR,
            OP_NODE_SCREW_CONVEYOR_DESIGN,
            OP_NODE_BELT_CONVEYOR,
            OP_NODE_BELT_CONVEYOR_DESIGN,
            OP_NODE_BUCKET_ELEVATOR,
            OP_NODE_BUCKET_ELEVATOR_DESIGN,
            OP_NODE_VOL_COMP,
            OP_NODE_RECIP_COMP_WINANDY,
            OP_NODE_FAN_CURVE,
            OP_NODE_FAN_POWER,
            OP_NODE_MVR,
            OP_NODE_CHILLER,
            OP_NODE_COMP,
            OP_NODE_AHRI540_COMPRESSOR,
            OP_NODE_COMP_M,
            OP_NODE_TURB,
            OP_NODE_GASTURBINE,
            OP_NODE_TURBINE_BLADE,
            OP_NODE_STEAM_TURBINE_WILLANS,
            OP_NODE_SYNCHRONOUS_GENERATOR,
            OP_NODE_SPEED_GEAR,
            OP_NODE_JOURNAL_BEARING,
            OP_NODE_DET,
            OP_NODE_STEAM_LETDOWN,
            OP_NODE_SCROLL_EXPANDER,
            OP_NODE_RECIP_ENGINE,
        }

        melange_division = {
            OP_NODE_MIXER,
            OP_NODE_AIRMIX,
            OP_NODE_MIXING_CHAMBER,
            OP_NODE_SPLITTER,
            OP_NODE_CONVERGING_TEE,
            OP_NODE_DIVERGING_TEE,
            OP_NODE_VALVE3WAY,
        }

        equipements_transfert = {
            OP_NODE_SAFETY_RELIEF_VALVE,
            OP_NODE_SAFETY_RELIEF_VALVE_DESIGN,
            OP_NODE_PRESSURE_REDUCING_VALVE,
            OP_NODE_PRESSURE_REDUCING_VALVE_DESIGN,
            OP_NODE_LIQUID_STRAINER,
            OP_NODE_LIQUID_STRAINER_DESIGN,
            OP_NODE_ZINC_OXIDE_BED,
            OP_NODE_ZINC_OXIDE_BED_DESIGN,
            OP_NODE_HYDRAULIC_SEPARATOR,
            OP_NODE_EXPANSION_TANK_DESIGN,
            OP_NODE_TA_VALVE,
            OP_NODE_DCV_3_2,
            OP_NODE_DCV_4_2,
            OP_NODE_DCV_4_3_B,
            OP_NODE_STRAIGHT_PIPE,
            OP_NODE_CURVED_BEND,
            OP_NODE_COIL,
            OP_NODE_TANK,
            OP_NODE_EDGED_BEND,
            OP_NODE_SUDDEN_CONTRACTION,
            OP_NODE_SUDDEN_EXPANSION,
            OP_NODE_GRADUAL_EXPANSION,
            OP_NODE_GRADUAL_CONTRACTION,
            OP_NODE_DP_REGULATOR,
            OP_NODE_AERAULIC_STRAIGHT_PIPE,
            OP_NODE_AERAULIC_BEND,
            OP_NODE_AERAULIC_TEE,
            OP_NODE_AERAULIC_DAMPER,
            OP_NODE_AERAULIC_FILTER,
            OP_NODE_AERAULIC_IRIS_DAMPER,
            OP_NODE_AERAULIC_OBSTRUCTION,
            OP_NODE_FAN_SYSTEM_EFFECT,
            OP_NODE_ENTRANCE_SHAFT,
            OP_NODE_ERGUN_PACKED_BED,
            OP_NODE_FREE_DISCHARGE,
            OP_NODE_MOVABLE_FLAP,
            OP_NODE_RECT_BUTTERFLY_VALVE,
            OP_NODE_SCREEN_GRID,
            OP_NODE_THICK_GRID_PLATE,
        }

        utilitaires_outils = {
            OP_NODE_MIXED_STORAGE,
            OP_NODE_STRATIFIED_STORAGE,
            OP_NODE_COLD_STORAGE_BANG_BANG,
            OP_NODE_FOOD_COOLING_TIME,
            OP_NODE_FOOD_FREEZING_TIME,
            OP_NODE_COLD_ROOM_LOAD,
            OP_NODE_NODULE_STORAGE_DESIGN,
            OP_NODE_AIR_RECYCLING_AHU,
            OP_NODE_AIR_RECOVERY_AHU,
            OP_NODE_HMD,
            OP_NODE_EVAPORATIVE_COOLER,
            OP_NODE_PINCH_STUDY,
            OP_NODE_EXERGY_STUDY,
            OP_NODE_ENERGY_BILL,
            OP_NODE_SONELGAZ_TARIFF_STUDY,
            OP_NODE_SONELGAZ_GAS_TARIFF_STUDY,
            OP_NODE_ENERGY_PRODUCTION_LINE,
            OP_NODE_PROJECT_PROFITABILITY,
            OP_NODE_ACTION_PLAN_SUMMARY,
            OP_NODE_EQUIPMENT_REPLACEMENT,
            OP_NODE_MOTOR_LOAD_ESTIMATE,
            OP_NODE_COOLING_TOWER_WATER,
            OP_NODE_STACK_INFILTRATION,
            OP_NODE_OPEN_TANK_LOSS,
            OP_NODE_DEGREE_DAY_HEATING,
            OP_NODE_COGENERATION_BALANCE,
            OP_NODE_AIR_LEAKAGE_TEST,
            OP_NODE_MONTHLY_DEGREE_DAYS,
            OP_NODE_HOT_WATER_SAVINGS,
            OP_NODE_GENERIC_TARIFF,
            OP_NODE_ICE_STORAGE_STRATEGY,
            OP_NODE_VARIABLE_FLOW_PROFILE,
            OP_NODE_WATERSIDE_ECONOMIZER,
            OP_NODE_MOTOR_EFFICIENCY_EU,
            OP_NODE_HYBRID_HEAT_DISPATCH,
            OP_NODE_SPOT_PRICE_FR,
        }

        if opcode in calculs_signaux:
            return "Calculs et signaux"
        if opcode in courants:
            return "Courants et Mesures"
        if opcode in operations_separation:
            return "Operations de separation"
        if opcode in echange_thermique:
            return "Echange thermique"
        if opcode in reacteurs:
            return "Reacteurs"
        if opcode in production_utilite:
            return "Production d'utilite"
        if opcode in machines_tournantes:
            return "Machines tournantes"
        if opcode in melange_division:
            return "Melange et division"
        if opcode in equipements_transfert:
            return "Equipements de transfert"
        if opcode in utilitaires_outils:
            return "Utilitaires et outils"
        return None

    def _groupForNode(self, node):
        title = str(getattr(node, "op_title", "") or "").lower()
        icon = str(getattr(node, "icon", "") or "").lower()
        text = f"{title} {icon}"

        if any(k in text for k in ("air", "ahu", "humid", "humide", "cta", "meteo", "roue enthalpique")):
            return "Modeles CTA (chaine d'air)"

        if any(k in text for k in ("source", "sortie", "output", "entree", "entrée", "stream", "courant", "meteo", "capteur", "sensor")):
            return "Courants et Mesures"

        if any(k in text for k in ("separator", "separateur", "flash", "absorb", "desorb", "osmos", "membrane")):
            return "Operations de separation"

        if any(k in text for k in (
            "echangeur", "exchanger", "hex", "coil", "batterie", "condenseur", "evapor",
            "desuperheater", "plate", "wheel", "rechauff", "refroid"
        )):
            return "Echange thermique"

        if any(k in text for k in ("react", "combust", "reformer", "electroly", "fuel cell", "chaudi")):
            return "Reacteurs"

        if any(k in text for k in (
            "turbine", "compresseur", "compressor", "pompe", "pump", "detendeur", "détendeur",
            "ejector", "ejecteur", "mvr", "engine", "moteur"
        )):
            return "Machines tournantes"

        if any(k in text for k in (
            "mix", "mélange", "melange", "split", "diviseur", "tee", "recycle"
        )):
            return "Melange et division"

        if any(k in text for k in (
            "pipe", "conduit", "tee", "coude", "bend", "valve", "vanne", "diffuseur",
            "diffuser", "nozzle", "perte de charge", "robinet"
        )):
            return "Equipements de transfert"

        if any(k in text for k in ("signal", "constante", "sinus", "rampe", "echelon", "créneau", "calcul", "outil", "storage", "tank", "reservoir")):
            return "Utilitaires et outils"

        return "Autres modeles"


    def addSectionHeader(self, title, expanded=True):
        section_key = title
        item = QListWidgetItem(self)
        item.setData(Qt.UserRole + 10, "section")
        item.setData(Qt.UserRole + 11, section_key)
        font = item.font()
        font.setBold(True)
        item.setFont(font)
        item.setFlags(Qt.ItemIsEnabled | Qt.ItemIsSelectable)

        self._sections[section_key] = {
            "title": title,
            "expanded": bool(expanded),
            "header": item,
            "children": [],
        }
        self._refreshSectionHeader(section_key)
        return section_key

    def _refreshSectionHeader(self, section_key):
        section = self._sections.get(section_key)
        if section is None:
            return
        marker = "▼" if section["expanded"] else "▶"
        count = len(section["children"])
        section["header"].setText(f"{marker} {section['title']} ({count})")

    def _setSectionExpanded(self, section_key, expanded):
        section = self._sections.get(section_key)
        if section is None:
            return
        section["expanded"] = bool(expanded)
        for child in section["children"]:
            child.setHidden(not section["expanded"])
        self._refreshSectionHeader(section_key)

    def onItemClicked(self, item):
        if item is None:
            return
        if item.data(Qt.UserRole + 10) != "section":
            return
        section_key = item.data(Qt.UserRole + 11)
        section = self._sections.get(section_key)
        if section is None:
            return
        self._setSectionExpanded(section_key, not section["expanded"])
        self.clearSelection()


    def addMyItem(self, name, icon=None, op_code=0, section_key=None):
        item = QListWidgetItem(name, self) # can be (icon, text, parent, <int>type)
        pixmap = self._build_node_icon_pixmap(resolve_node_icon(icon))
        item.setIcon(QIcon(pixmap))
        item.setSizeHint(QSize(32, 32))

        item.setFlags(Qt.ItemIsEnabled | Qt.ItemIsSelectable | Qt.ItemIsDragEnabled)

        # setup data
        item.setData(Qt.UserRole, pixmap)
        item.setData(Qt.UserRole + 1, op_code)
        item.setToolTip(getattr(CALC_NODES.get(op_code), "HELP_TEXT", ""))

        if section_key in self._sections:
            section = self._sections[section_key]
            section["children"].append(item)
            item.setHidden(not section["expanded"])
            self._refreshSectionHeader(section_key)


    def startDrag(self, *args, **kwargs):
        try:
            item = self.currentItem()
            if item is None:
                return

            op_code = item.data(Qt.UserRole + 1)
            if op_code is None:
                return

            pixmap = QPixmap(item.data(Qt.UserRole))


            itemData = QByteArray()
            dataStream = QDataStream(itemData, QIODevice.WriteOnly)
            dataStream << pixmap
            dataStream.writeInt(op_code)
            dataStream.writeQString(item.text())

            mimeData = QMimeData()
            mimeData.setData(LISTBOX_MIMETYPE, itemData)

            drag = QDrag(self)
            drag.setMimeData(mimeData)
            #drag.setHotSpot(QPoint(pixmap.width() / 2, pixmap.height() / 2))
            drag.setHotSpot(QPoint(int(pixmap.width() / 2), int(pixmap.height() / 2)))

            drag.setPixmap(pixmap)

            drag.exec_(Qt.MoveAction)

        except Exception as e: dumpException(e)
