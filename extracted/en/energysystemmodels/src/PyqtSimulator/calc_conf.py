import os

# Définition d'un type MIME pour la boîte de liste
LISTBOX_MIMETYPE = "application/x-item"

# Codes d'opération pour différents types de nœuds
OP_NODE_INPUT = 10
OP_NODE_INPUT_P_h = 20
OP_NODE_OUTPUT = 30
OP_NODE_MIX = 40
OP_NODE_ADD = 50
OP_NODE_SUB = 60
OP_NODE_MUL = 70
OP_NODE_DIV = 80
OP_NODE_COMP = 90
OP_NODE_COMP_M = 100

OP_NODE_EVAP = 110
OP_NODE_DESU = 120
OP_NODE_COND = 130
OP_NODE_DET = 140
OP_NODE_TURB = 150
OP_NODE_HEXT = 160

OP_NODE_AIR_INPUT = 170
OP_NODE_RANDOM_METEO = 180
OP_NODE_AIR_OUTPUT = 190
OP_NODE_HEATING_COIL = 200
OP_NODE_COOLING_COIL = 210
OP_NODE_HMD = 220
OP_NODE_AIRMIX = 230
OP_NODE_COOLING_COIL_SENSIBLE = 240
OP_NODE_COOLING_COIL_EXPERT = 250

# --- Nœuds ajoutés (modèles EnergySystemModels non encore exposés) ---
# Thermodynamique mono-port (1 entrée / 1 sortie)
OP_NODE_PUMP = 260
# 270 : ancien OP_NODE_PUMP_M (pompe volumétrique) — SUPPRIMÉ, modèle de pompe
# unifié dans OP_NODE_PUMP (option débit imposé). Code libre, ne pas réutiliser.
OP_NODE_HEATER = 280
OP_NODE_VOL_COMP = 290
OP_NODE_RECIP_COMP_WINANDY = 291  # 1 entrée / 1 sortie (compresseur à pistons semi-empirique, Winandy 2002)
OP_NODE_ONECANAL_HEX = 300
OP_NODE_NOZZLE = 310
OP_NODE_DIFFUSER = 320

# Thermodynamique multi-entrées (2 entrées / 1 sortie)
OP_NODE_MIXER = 330
OP_NODE_MIXING_CHAMBER = 340
OP_NODE_EJECTOR = 350

# Thermodynamique multi-sorties
OP_NODE_SPLITTER = 360        # 1 entrée / 2 sorties
OP_NODE_SEPARATOR = 370       # 1 entrée / 2 sorties (liquide/vapeur)
OP_NODE_FLASHTANK = 380       # 1 entrée / 2 sorties (vapeur/liquide)
OP_NODE_NUT_HEX = 390         # 2 entrées / 2 sorties
OP_NODE_DTLM_HEX = 400        # 2 entrées / 2 sorties
OP_NODE_PINCH_HEX = 410       # 2 entrées / 2 sorties

# Vannes directionnelles
OP_NODE_DCV_3_2 = 420
OP_NODE_VALVE3WAY = 430

# Cycles composites
OP_NODE_GASTURBINE = 440
OP_NODE_CHILLER = 450         # 0 entrée / 0 sortie (paramètres seuls)

# Air humide (AHU)
OP_NODE_COOLING_COIL_TC = 460
OP_NODE_HEAT_PLATE = 470      # 2 entrées / 2 sorties
OP_NODE_THERMAL_WHEEL = 480   # 2 entrées / 2 sorties
OP_NODE_DISCRETIZED_HEX = 495 # 2 entrées / 2 sorties (HEX contre-courant discrétisé)
OP_NODE_HEATING_COIL_NUT = 500  # batterie chaude à eau (air + eau)
OP_NODE_SHELLTUBE_HEX = 505   # 2 entrées / 2 sorties (calandre : la GEOMETRIE donne UA et les 2 dP)

# Stockage (pas-à-pas)
OP_NODE_MIXED_STORAGE = 490

# Combustion
OP_NODE_NG_BOILER = 510       # 1 entrée / 1 sortie (eau) + bilan chaudière
OP_NODE_ELECTRIC_BOILER = 511 # 1 entrée / 1 sortie (eau) : chaudière électrique (résistances / électrodes)

# Hydraulique (réseau eau)
OP_NODE_TA_VALVE = 520        # 1 entrée / 1 sortie (vanne TA équilibrage)
OP_NODE_STRAIGHT_PIPE = 530   # 1 entrée / 1 sortie (perte de charge linéaire)
OP_NODE_ECONOMIC_PIPE_DIAMETER = 531  # autonome (diamètre économique, Genić et al.)
OP_NODE_CURVED_BEND = 540     # 1 entrée / 1 sortie (coude courbe)
OP_NODE_EDGED_BEND = 550      # 1 entrée / 1 sortie (coude vif)
OP_NODE_SUDDEN_CONTRACTION = 560  # 1 entrée / 1 sortie (retrecissement)
OP_NODE_SUDDEN_EXPANSION = 570    # 1 entrée / 1 sortie (elargissement)
OP_NODE_CONVERGING_TEE = 580  # 2 entrées / 1 sortie (te convergent)
OP_NODE_DIVERGING_TEE = 590   # 1 entrée / 2 sorties (te divergent)
OP_NODE_AERAULIC_STRAIGHT_PIPE = 600  # 1 entrée / 1 sortie (conduit aeraulique)
OP_NODE_GT_COMBUSTOR = 610     # 1 entrée / 1 sortie (chambre combustion)
OP_NODE_TURBINE_BLADE = 620    # 1 entrée / 1 sortie (turbine à aubes, Stodola)
OP_NODE_STEAM_TURBINE_WILLANS = 621  # 1 entrée / 1 sortie (turbine vapeur à charge partielle, Willans / Varbanov 2004)
OP_NODE_STEAM_LETDOWN = 622          # 2 entrées / 1 sortie (station de détente vapeur + désurchauffe par injection, Varbanov 2004)
OP_NODE_SCROLL_EXPANDER = 623        # 1 entrée / 1 sortie (détendeur spiro ORC semi-empirique, Lemort 2009)
OP_NODE_STRATIFIED_STORAGE = 630  # 2 entrées / 2 sorties (ballon stratifié)
OP_NODE_DCV_4_2 = 640             # 2 entrées / 2 sorties (distributeur 4/2)
OP_NODE_DCV_4_3_B = 650           # 2 entrées / 2 sorties (distributeur 4/3 centre ferme)
OP_NODE_COLD_STORAGE_BANG_BANG = 660  # autonome (chambre froide + regulation)
OP_NODE_SENSOR = 670                  # 1 entrée / 0 sortie (capteur terminal)
OP_NODE_AIR_RECYCLING_AHU = 680       # 2 entrées / 1 sortie
OP_NODE_AIR_RECOVERY_AHU = 690        # 2 entrées / 2 sorties
OP_NODE_AIR_SENSOR = 700              # 1 entrée air / 0 sortie

# --- Nœuds ajoutés (modèles ESM développés, non encore exposés) ---
OP_NODE_ABSORPTION_CHILLER = 710      # autonome (paramètres seuls) — machine à absorption
OP_NODE_BOREHOLE_HEX = 720            # 1 entrée / 1 sortie (sonde géothermique)
OP_NODE_COOLING_TOWER = 730           # 1 entrée / 1 sortie (tour de refroidissement, air en paramètres)
OP_NODE_ELECTROLYZER = 740            # autonome (source H2) — électrolyseur
OP_NODE_FUEL_CELL = 750               # autonome (pile à combustible)
OP_NODE_RECIP_ENGINE = 760           # autonome (moteur alternatif Otto/Diesel)
OP_NODE_SOLAR_COLLECTOR = 770         # 1 entrée / 1 sortie (capteur solaire thermique)

# --- Procédés (blocs autonomes : paramètres seuls + indicateurs) ---
OP_NODE_MVR = 780                     # recompression mécanique de vapeur
OP_NODE_MULTI_EFFECT_EVAPORATOR = 790 # évaporateur multi-effet
# à raccords, construits depuis INTERFACE (nodes/waste_heat_and_drives.py)
OP_NODE_WASTE_HEAT_BOILER = 791
OP_NODE_WASTE_HEAT_BOILER_DESIGN = 792
OP_NODE_SYNCHRONOUS_GENERATOR = 793
OP_NODE_SPEED_GEAR = 794
OP_NODE_JOURNAL_BEARING = 795
# conduites enterrées, construites depuis INTERFACE (nodes/buried_pipes.py)
OP_NODE_BURIED_PIPE = 796
OP_NODE_BURIED_PIPE_PAIR = 797
OP_NODE_BURIED_TRENCH = 798
OP_NODE_SOIL_TEMPERATURE = 799
OP_NODE_BURIED_PIPE_DESIGN = 801
OP_NODE_REVERSE_OSMOSIS = 800         # osmose inverse (dessalement)
# études tarifaires Sonelgaz (Algérie), construites depuis INTERFACE (nodes/sonelgaz_studies.py)
OP_NODE_SONELGAZ_TARIFF_STUDY = 802
OP_NODE_SONELGAZ_GAS_TARIFF_STUDY = 803
# audit énergétique, construits depuis INTERFACE (nodes/energy_audit.py)
OP_NODE_ENERGY_PRODUCTION_LINE = 804  # autonome (droite énergie-production, CUSUM)
OP_NODE_PROJECT_PROFITABILITY = 805   # autonome (retour simple, VAN, TRI)
OP_NODE_ACTION_PLAN_SUMMARY = 806     # autonome (synthèse des actions d'audit)
OP_NODE_EQUIPMENT_REPLACEMENT = 829   # autonome (économie due à un meilleur rendement)
# estimations de terrain d'un audit, construites depuis INTERFACE (nodes/audit_measurements.py)
OP_NODE_MOTOR_LOAD_ESTIMATE = 841     # autonome (charge d'un moteur par le glissement ou le courant)
OP_NODE_COOLING_TOWER_WATER = 842     # autonome (évaporation, purge et appoint d'une tour)
OP_NODE_STACK_INFILTRATION = 843      # autonome (tirage thermique, grande porte ouverte)
OP_NODE_OPEN_TANK_LOSS = 844          # autonome (pertes d'un bain chaud ouvert, couverture)
# bilans annuels d'un audit, construits depuis INTERFACE (nodes/audit_balances.py)
OP_NODE_DEGREE_DAY_HEATING = 845      # autonome (chauffage par degrés-jours, avant et après)
OP_NODE_COGENERATION_BALANCE = 846    # autonome (cogénération contre production séparée)
# bâtiment et eau chaude d'un audit, construits depuis INTERFACE (nodes/audit_envelope.py)
OP_NODE_AIR_LEAKAGE_TEST = 854        # autonome (test d'étanchéité : n50, surface de fuite, infiltration)
OP_NODE_MONTHLY_DEGREE_DAYS = 855     # autonome (degrés-jours à toute base, moyenne et écart-type du mois)
OP_NODE_HOT_WATER_SAVINGS = 856       # autonome (eau chaude puisée, avant et après)
# coût de l'électricité, construits depuis INTERFACE (nodes/audit_tariffs.py)
OP_NODE_GENERIC_TARIFF = 847          # autonome (facture générique, facteur de charge, économie)
OP_NODE_ICE_STORAGE_STRATEGY = 848    # autonome (stockage de glace : groupe, stock, coût)
# débits d'un audit, construits depuis INTERFACE (nodes/audit_flows.py)
OP_NODE_VARIABLE_FLOW_PROFILE = 851   # autonome (ventilateur ou pompe à débit variable, deux réglages comparés)
# électricité d'un audit, construit depuis INTERFACE (nodes/audit_electricity.py)
OP_NODE_MOTOR_EFFICIENCY_EU = 853     # autonome (rendement minimal IE2 ou IE3 d'un moteur, Union européenne)
# production de froid, construit depuis INTERFACE (nodes/audit_cooling.py)
OP_NODE_WATERSIDE_ECONOMIZER = 852    # autonome (free-cooling à eau : heures, part couverte, économie)
# rayonnement des fumées et foyer, construits depuis INTERFACE (nodes/radiant_furnace.py) ; 810 est déjà pris (MSF)
OP_NODE_FLUE_GAS_RADIATION = 807      # autonome (émissivité CO2-H2O, flux vers une paroi)
OP_NODE_RADIANT_FURNACE = 808         # 0 entrée / 1 sortie (fumées en sortie de foyer)
OP_NODE_RADIANT_FURNACE_DESIGN = 809  # 0 entrée / 1 sortie (dimensionnement du foyer)
OP_NODE_MSF = 810                     # dessalement flash multi-étagé
OP_NODE_GAS_LIQUEFIER = 812            # liquéfacteur Linde-Hampson ou Claude
OP_NODE_PACKED_COLUMN = 813            # colonne à garnissage donnée
OP_NODE_PACKED_COLUMN_DESIGN = 814     # diamètre d'une colonne à garnissage
OP_NODE_PACKED_BED_HEIGHT = 815        # hauteur de garnissage (autonome)
OP_NODE_BATCH_DISTILLATION = 816       # distillation discontinue (autonome)
OP_NODE_GAS_PIPELINE = 481             # longue conduite de gaz (Weymouth, Panhandle, isotherme)
OP_NODE_GAS_PIPELINE_DESIGN = 482      # diamètre d'une conduite de gaz
OP_NODE_FANNO_PIPE = 483               # conduite adiabatique avec frottement (Fanno)
OP_NODE_TWO_PHASE_PIPE = 484           # conduite gaz-liquide sans changement de phase
OP_NODE_REFRIGERANT_LINE = 485         # tuyauterie frigorifique (chute de température de saturation)
OP_NODE_REFRIGERANT_LINE_DESIGN = 486  # diamètre d'une tuyauterie frigorifique en cuivre
OP_NODE_COMPRESSED_AIR_LEAK = 487      # fuite d'air comprimé par orifice
OP_NODE_COMPRESSED_AIR_LEAK_TEST = 488 # essai de fuites d'un réseau d'air comprimé (autonome)
OP_NODE_BLOWDOWN_SAVINGS = 489         # économie sur la purge d'une chaudière
OP_NODE_CONDENSATE_RETURN_SAVINGS = 491# économie par retour de condensats et vapeur de détente
OP_NODE_STEAM_TRAP_SURVEY = 492        # relevé de purgeurs, un par un (autonome)
OP_NODE_BARE_FITTING_LOSS = 493        # chaleur économisée sur les vannes et brides nues
OP_NODE_REFORMER = 820                # reformage vapeur du méthane (H2)
OP_NODE_GIBBS_REACTOR = 821           # autonome (equilibre chimique par minimisation de Gibbs, Cantera)
OP_NODE_THREE_PHASE_FLASH = 822       # autonome (Flash3 liquide-liquide-vapeur NRTL, thermo)
OP_NODE_PLUG_FLOW_REACTOR = 823       # autonome (réacteur piston gaz, loi de puissance)
OP_NODE_KREMSER_CASCADE = 824         # autonome (absorbeur/stripper de Kremser, méthode de groupe)
OP_NODE_STIRRED_TANK_REACTOR = 825    # autonome (réacteur agité continu liquide, RCSTR)
OP_NODE_ACTIVITY_COLUMN = 826         # autonome (colonne rigoureuse gamma-phi NRTL, RadFrac, condenseur total)
OP_NODE_COMPONENT_SEPARATOR = 827     # autonome (séparateur spécifié par split fractions, Seader §1.7)
OP_NODE_EVAPORATIVE_CRYSTALLIZER = 828  # autonome (cristalliseur évaporatif, sel hydraté, Seader §4.10.1)

# --- Générateurs de signaux (sources scalaires, socket de sortie scalaire) ---
OP_NODE_SIGNAL_CONST = 830            # constante scalaire
OP_NODE_FOOD_COOLING_TIME = 831       # durée de refroidissement d'un aliment
OP_NODE_FOOD_FREEZING_TIME = 832      # durée de congélation d'un aliment
OP_NODE_COLD_ROOM_LOAD = 833          # bilan frigorifique d'une chambre froide
OP_NODE_DEEP_BED_DRYER = 834          # séchage en lit épais (grains)
OP_NODE_DIFFUSION_DRYING = 835        # séchage par diffusion interne (autonome)
OP_NODE_ADSORPTION_BED = 836          # lit d'adsorption donné, percée
OP_NODE_ADSORPTION_BED_DESIGN = 837   # longueur et masse d'un lit d'adsorption
OP_NODE_NODULE_STORAGE_DESIGN = 838   # stockage par nodules à changement de phase (autonome)
OP_NODE_ROTARY_REGENERATOR = 839      # roue thermique, efficacité-NTU
OP_NODE_SIGNAL_SINE = 840            # signal sinusoïdal A·sin(2πft+φ)+offset
OP_NODE_SIGNAL_RAMP = 850            # rampe y0 + pente·t
OP_NODE_SIGNAL_STEP = 860            # échelon (avant/après un instant de bascule)
OP_NODE_SIGNAL_SQUARE = 870          # créneau (haut/bas, période, rapport cyclique)
OP_NODE_DESORBER = 880               # générateur (desorbeur) machine à absorption (tout couple)
OP_NODE_ABSORBER = 890               # absorbeur machine à absorption (tout couple)
OP_NODE_SOLUTIONHEX = 900            # échangeur de solution (SHE) machine à absorption
OP_NODE_SIGNAL_PID = 910             # regulateur PID scalaire (consigne/mesure -> commande)
OP_NODE_SIGNAL_ADAPTIVE_PID = 911    # regulateur PID adaptatif (gain du procede estime ou recu)
OP_NODE_SIGNAL_DISPLAY = 920         # afficheur : lit une grandeur (bus signal ou scalaire) et l'affiche
OP_NODE_COMPOSITE_WALL = 981          # autonome (paroi composite : resistances en serie, deperdition, T de peau)
OP_NODE_ENERGY_BILL = 982             # autonome (facture d'energie : bareme fournisseur -> montants uniformes)
OP_NODE_MOTOR_PF_COMPENSATION = 701  # autonome (compensation d'energie reactive d'un moteur : Electrical.MotorPFCompensation)
OP_NODE_TRANSFORMER_BALANCE = 702    # autonome (pertes et energie d'un poste de transformation : Electrical.TransformerEnergyBalance)
OP_NODE_FAN_CURVE = 703             # 1 entrée / 1 sortie (ventilateur à courbe caractéristique et similitude, Mérigoux BM 4 500)
OP_NODE_SEGMENTED_EVAPORATOR = 704  # 2 entrées / 2 sorties (évaporateur à tubes dimensionné par segments : coefficient local d'ébullition, contre-courant)
OP_NODE_SEGMENTED_CONDENSER = 705   # 2 entrées / 2 sorties (condenseur à tubes dimensionné par segments : coefficient local de condensation, contre-courant)
OP_NODE_AIR_COOLER_DESIGN = 706     # 2 entrées / 2 sorties (aéroréfrigérant sec : dimensionnement des baies, Feidt BE 8 940 §3.3)
OP_NODE_STEAM_LINE = 707            # 1 entrée / 2 sorties (ligne de vapeur calorifugée : ΔP, déperditions, condensat aux purgeurs)
OP_NODE_AHRI540_COMPRESSOR = 708   # 1 entrée / 1 sortie (compresseur frigorigène à cartes AHRI 540, polynôme à dix coefficients)
OP_NODE_STEAM_TRAP = 709          # 1 entrée / 2 sorties (purgeur de vapeur en ligne : vapeur qui continue, purge condensat + fuite)
OP_NODE_BUFFER_TANK_DYN = 711     # 1 entrée / 2 sorties (ballon tampon DYNAMIQUE : états M, U ; air humide ; soutirage haut + purge)
OP_NODE_SIGNAL_ONOFF = 712         # regulateur TOUT-OU-RIEN a hysteresis (mesure -> commande marche/arret)
OP_NODE_FAN_POWER = 713            # autonome (ventilateur de CTA : P = Qv dP / eta, SFP, energie annuelle : Aeraulic.FanPower)
OP_NODE_CHILLER_PART_LOAD = 714    # autonome (groupe froid a charge partielle : courbe PLR constructeur, ChillerPerf.part_load)
OP_NODE_NG_HEATING_VALUE = 715     # autonome (pouvoir calorifique d'un gaz naturel : Combustion.NG_Heating_Value)
OP_NODE_FROST_PLATE = 716          # autonome (givrage d'une plaque froide : Frost.CroissanceDuGivre + Frost.Air)
OP_NODE_SPOT_PRICE_FR = 717        # autonome (prix spot de l'electricite en FRANCE, prevu, en SIGNAL : annee horaire ou lendemain, Facture.SpotPriceFR)
OP_NODE_COMPRESSED_AIR_PLANT = 718  # autonome (centrale d'air comprimé : air libre, condensats, ventilation, récupération : Compressor.compressed_air_plant)
# autonomes, construits depuis INTERFACE : broyage, extrusion, manutention (nodes/solids_handling.py)
OP_NODE_SIZE_REDUCTION = 719
OP_NODE_EXTRUDER = 721
OP_NODE_PNEUMATIC_CONVEYING = 722
OP_NODE_PNEUMATIC_CONVEYING_DESIGN = 723
OP_NODE_SCREW_CONVEYOR = 724
OP_NODE_SCREW_CONVEYOR_DESIGN = 725
OP_NODE_BELT_CONVEYOR = 726
OP_NODE_BELT_CONVEYOR_DESIGN = 727
OP_NODE_BUCKET_ELEVATOR = 728
OP_NODE_BUCKET_ELEVATOR_DESIGN = 729
# autonomes, construits depuis INTERFACE (nodes/thermal_equipment_design.py)
OP_NODE_CHIMNEY = 731
OP_NODE_CHIMNEY_DESIGN = 732
OP_NODE_INDUSTRIAL_FURNACE = 733
OP_NODE_INDUSTRIAL_FURNACE_DESIGN = 734
OP_NODE_RADIANT_FLOOR_DESIGN = 735
OP_NODE_DHW_STORAGE_DESIGN = 736
OP_NODE_EXPANSION_TANK_DESIGN = 737
# à raccords, construits depuis INTERFACE (nodes/process_utilities.py)
OP_NODE_ADSORPTION_DRYER = 741
OP_NODE_REFRIGERATED_DRYER = 742
OP_NODE_DEAERATOR = 743
OP_NODE_HYDRAULIC_SEPARATOR = 744
OP_NODE_CONDENSING_ECONOMIZER = 745
OP_NODE_DP_METER = 746
OP_NODE_DP_METER_DESIGN = 747
OP_NODE_THERMAL_ENERGY_METER = 748
OP_NODE_CONVECTIVE_DRYER = 749
OP_NODE_VOLUMETRIC_PUMP = 751
OP_NODE_STEAM_BOILER = 752
OP_NODE_SURFACE_CONDENSER = 753
OP_NODE_SURFACE_CONDENSER_BEHAVIOR = 754
OP_NODE_SURFACE_CONDENSER_DESIGN = 755
OP_NODE_AGITATOR = 756
OP_NODE_BATCH_VESSEL = 757
# autonomes, construits depuis INTERFACE (nodes/electrical_design.py)
OP_NODE_CABLE = 761
OP_NODE_CABLE_DESIGN = 762
OP_NODE_CAPACITOR_BANK_DESIGN = 763
OP_NODE_STATIONARY_BATTERY_DESIGN = 764
OP_NODE_LIGHTING = 765
OP_NODE_LIGHTING_DESIGN = 766
OP_NODE_MOTOR_PART_LOAD = 767
OP_NODE_MOTOR_CIRCUIT = 768
OP_NODE_MOTOR_WITH_DRIVE = 769
OP_NODE_FAN_COIL_DESIGN = 771
OP_NODE_ECONOMIC_INSULATION = 772
# construits depuis INTERFACE (nodes/pump_vacuum.py et drying_separation.py)
OP_NODE_PUMP_SELECTION_DESIGN = 773
OP_NODE_CONTROLLED_CIRCULATOR = 774
OP_NODE_VACUUM_SUCTION_LOAD = 775
OP_NODE_LIQUID_RING_VACUUM_PUMP = 776
OP_NODE_VACUUM_VESSEL_PUMP_DOWN = 777
OP_NODE_DRUM_DRYER = 778
OP_NODE_DRUM_DRYER_DESIGN = 779
OP_NODE_DRYING_KINETICS = 738
OP_NODE_CONVEYOR_DRYER_DESIGN = 739
OP_NODE_OIL_WATER_SEPARATOR = 624
OP_NODE_OIL_WATER_SEPARATOR_DESIGN = 625
OP_NODE_CYCLONE_SEPARATOR = 626
OP_NODE_CYCLONE_DESIGN = 627
OP_NODE_CAKE_FILTRATION = 628
OP_NODE_CAKE_FILTRATION_DESIGN = 629
# à raccords, construits depuis INTERFACE (nodes/safety_valves.py)
OP_NODE_SAFETY_RELIEF_VALVE = 781
OP_NODE_SAFETY_RELIEF_VALVE_DESIGN = 782
OP_NODE_PRESSURE_REDUCING_VALVE = 783
OP_NODE_PRESSURE_REDUCING_VALVE_DESIGN = 784
# à raccords, construits depuis INTERFACE (nodes/strainers_and_beds.py)
OP_NODE_LIQUID_STRAINER = 785
OP_NODE_LIQUID_STRAINER_DESIGN = 786
OP_NODE_LOW_REYNOLDS_FLOW_METER = 787
OP_NODE_ZINC_OXIDE_BED = 788
OP_NODE_ZINC_OXIDE_BED_DESIGN = 789
OP_NODE_PV_PRODUCTION = 983           # autonome (production photovoltaique annuelle : PV.SolarSystem, pvlib)
OP_NODE_PV_GENERATEUR = 989           # 0 entree / 1 sortie (generateur PV cable : PV.Electrique.GenerateurPV)
OP_NODE_PV_ONDULEUR = 990             # 1 entree / 1 sortie (onduleur a rendement : PV.Electrique.Onduleur)
OP_NODE_PV_STOCKAGE = 991             # 1 entree / 1 sortie (stockage electrique : PV.Electrique.StockageBatterie)
OP_NODE_PV_NOEUD = 992                # 2 entrees / 1 sortie (noeud electrique : PV.Electrique.NoeudElectrique)
OP_NODE_PV_UTILISATION = 993          # 1 entree / 0 sortie (charges du site : PV.Electrique.Utilisation)
OP_NODE_PV_RESEAU = 994               # 1 entree / 1 sortie (reseau : PV.Electrique.Reseau)
OP_NODE_BUILDING_VOLUME = 995        # autonome (volume de batiment : bilan thermique dynamique, besoin de chauffage publie en signal)
OP_NODE_OUTDOOR_TEMPERATURE = 996    # autonome (temperature exterieure en SIGNAL : profil fictif, historique Meteociel ou temps reel ; annee horaire 8 760 h)
OP_NODE_HEATING_TERMINAL = 997       # autonome (emetteur de chauffage : resistance electrique ou radiateur a eau chaude ; puissance transmise par SIGNAL au batiment 995)
OP_NODE_CHILLER_GORDON_NG = 998     # autonome (groupe froid : COP par le modele de Gordon & Ng 1994, charge recue par SIGNAL)
OP_NODE_SECONDARY_CHILLER = 999     # 2 entrées / 2 sorties (groupe froid raccordé à ses fluides secondaires eau/air, cycle Chiller)
OP_NODE_WASTEWATER_AERATION = 985     # autonome (aeration biologique de STEP : besoin en O2 -> surpresseur)
OP_NODE_HYBRID_HEAT_DISPATCH = 986    # autonome (appoint electrique d'une chaufferie gaz, FRANCE : spot, aFRR RTE, PS TURPE)
OP_NODE_THERMAL_ELEMENT = 987         # reseau thermique : element a deux ports de CHALEUR (couche, convection, rayonnement...)
OP_NODE_THERMAL_BOUNDARY = 988        # reseau thermique : temperature ou flux impose (un port de CHALEUR)
OP_NODE_SIGNAL_MULTI_DISPLAY = 921   # afficheur multi-signaux : plusieurs grandeurs d'un equipement, une par ligne

# --- Hydraulique (nouveaux modèles 2026) ---
OP_NODE_HOOPER_METHOD_2K = 930       # 1 entrée / 1 sortie (singularité formule 2K)
OP_NODE_DARBY_METHOD_3K = 931        # 1 entrée / 1 sortie (singularité formule 3K)
OP_NODE_ORIFICE = 932                # 1 entrée / 1 sortie (orifice mince/épais)
OP_NODE_GENERAL_VALVE = 933          # 1 entrée / 1 sortie (vanne générique avec Kv)
OP_NODE_CHECK_VALVE = 934            # 1 entrée / 1 sortie (clapet anti-retour)
OP_NODE_GLOBE_VALVE = 935            # 1 entrée / 1 sortie (vanne d'arrêt/régulation)
OP_NODE_GATE_VALVE = 936             # 1 entrée / 1 sortie (vanne d'isolement)
OP_NODE_BALL_VALVE = 937             # 1 entrée / 1 sortie (vanne à boule)
OP_NODE_BUTTERFLY_VALVE = 938        # 1 entrée / 1 sortie (vanne papillon)
OP_NODE_TEXT_NOTE = 939              # annotation visuelle (libellé/commentaire)

# Procédés thermiques livrés dans ThermodynamicCycles sans nœud correspondant :
# le modèle existait et était testé, mais restait hors d'atteinte depuis le
# simulateur. Un module sans nœud n'est utilisable qu'en écrivant du code.
OP_NODE_GASIFIER = 940               # gazéifieur biomasse (ch.16)
OP_NODE_OXY_COMBUSTION = 941         # oxy-combustion (ch.15)
OP_NODE_SPRAY_DRYER = 942            # séchage par atomisation (ch.17)

# --- Hydraulique : changements de section progressifs (Idel'chik 5.2 / 5.23, 2026-09) ---
OP_NODE_GRADUAL_EXPANSION = 943     # 1 entrée / 1 sortie (diffuseur conique)
OP_NODE_GRADUAL_CONTRACTION = 944   # 1 entrée / 1 sortie (confuseur conique)
OP_NODE_DP_REGULATOR = 945          # 1 entrée / 1 sortie (régulateur de Δp STAP/STAM)

# --- Aeraulique : singularites du catalogue ASHRAE ch.34 (boucle 2026-09-14) ---
OP_NODE_AERAULIC_BEND = 946         # 1 entrée / 1 sortie (coude aéraulique)
OP_NODE_AERAULIC_TEE = 947          # 1 entrée / 1 sortie (té aéraulique, une voie)
OP_NODE_AERAULIC_DAMPER = 948       # 1 entrée / 1 sortie (registre à lames)
OP_NODE_AERAULIC_FILTER = 949       # 1 entrée / 1 sortie (filtre CTA, loi quadratique)

# --- Singularites Idel'chik sans noeud jusqu'ici (audit de parite, boucle 2026-09-14) ---
OP_NODE_ENTRANCE_SHAFT = 950         # 1 entrée / 1 sortie (prise d'entrée en puits)
OP_NODE_ERGUN_PACKED_BED = 951       # 1 entrée / 1 sortie (lit de grains, Ergun)
OP_NODE_FREE_DISCHARGE = 952         # 1 entrée / 1 sortie (décharge libre)
OP_NODE_MOVABLE_FLAP = 953           # 1 entrée / 1 sortie (clapet à volet mobile)
OP_NODE_RECT_BUTTERFLY_VALVE = 954   # 1 entrée / 1 sortie (papillon rectangulaire)
OP_NODE_SCREEN_GRID = 955            # 1 entrée / 1 sortie (grille/tamis)
OP_NODE_THICK_GRID_PLATE = 956       # 1 entrée / 1 sortie (plaque perforée épaisse)
OP_NODE_AERAULIC_IRIS_DAMPER = 957   # 1 entrée / 1 sortie (registre iris, loi Kt)
OP_NODE_AERAULIC_OBSTRUCTION = 958   # 1 entrée / 1 sortie (obstruction en gaine)
OP_NODE_FAN_SYSTEM_EFFECT = 959      # autonome (effet de système ventilateur)

# --- Etudes (observent la scene, ne s'y branchent pas) ---
OP_NODE_PINCH_STUDY = 960            # autonome (etude de pincement sur la scene)
OP_NODE_MULTICOMPONENT_FLASH = 961   # 1 entree / 2 sorties (flash multi-constituants)
OP_NODE_SHORTCUT_COLUMN = 984        # autonome (colonne de distillation, methode courte Fenske-Underwood-Gilliland)

# --- Serpentins : au-dela de R0/D0 = 3 le coude n'est plus une singularite ---
OP_NODE_COIL = 962                   # 1 entree / 1 sortie (serpentin, Diag. 6.2)
# --- Bache a niveau variable (simulation temporelle, 2026-09-24) ---
OP_NODE_TANK = 963                   # 1 entree / 1 sortie (multi-liaisons), niveau variable
# --- Froid : evapocondenseur, bilan enthalpique sous pincement (2026-10-18) ---
OP_NODE_EVAPOCONDENSER = 964         # 2 entrees / 2 sorties (chaud, froid)
# --- Boucles fermees : flux de coupure itere jusqu'au point fixe (2026-10-18) ---
OP_NODE_RECYCLE = 965                # 1 entree / 1 sortie (bouclage, recyclage)
# --- Equipements d'EPANET calcules par le solveur nodal (2026-11-09) ---
OP_NODE_PRV = 966                    # 1 entree / 1 sortie (reducteur de pression aval)
OP_NODE_PSV = 967                    # 1 entree / 1 sortie (maintien de pression amont)
OP_NODE_FCV = 968                    # 1 entree / 1 sortie (limiteur de debit)
OP_NODE_PBV = 969                    # 1 entree / 1 sortie (brise-charge, perte imposee)
OP_NODE_GPV = 970                    # 1 entree / 1 sortie (vanne a courbe de perte)
OP_NODE_EMITTER = 971                # 1 entree / 0 sortie (buse, sprinkler, fuite)
# --- Air humide (2026-11-09) ---
OP_NODE_EVAPORATIVE_COOLER = 972    # 1 entree / 1 sortie (refroidisseur evaporatif)
OP_NODE_SOLUTION_PUMP = 973          # 1 entree / 1 sortie (pompe de solution, machine a absorption)
OP_NODE_SOLUTION_VALVE = 974         # 1 entree / 1 sortie (detendeur de solution, machine a absorption)
OP_NODE_SOLUTION_RECYCLE = 975       # 1 entree / 1 sortie (bouclage d'une boucle de SOLUTION)
# --- Analyse (2026-11-10) ---
OP_NODE_MANIFOLD = 977               # distributeur / collecteur a N piquages (solveur nodal)
OP_NODE_THERMAL_LOAD = 978           # 1 entree / 1 sortie (charge thermique : Kv + chaleur echangee, solveur nodal)
OP_NODE_TA_VALVE_OPTIM = 979         # autonome (TAValveOptim : reglage conseille des vannes TA)
OP_NODE_TIME_SERIES = 980            # source de séries chronologiques (fichier xlsx/csv, agrégation, rejeu)
OP_NODE_EXERGY_STUDY = 976           # autonome (analyse exergetique de la scene)

# Dictionnaire des nœuds de calcul
CALC_NODES = {}

#: Nœuds gardés pour ouvrir les scènes enregistrées, mais retirés des menus d'ajout
#: (palette, menu contextuel, import de schéma) : {ancien: nœud qui le remplace}.
OPCODES_HORS_PALETTE = {OP_NODE_MIX: OP_NODE_MIXER, OP_NODE_SEPARATOR: OP_NODE_FLASHTANK,
                       OP_NODE_DESU: OP_NODE_HEXT}


def resolve_node_icon(icon):
    '''Résout un chemin d'icône de nœud indépendamment du cwd de l'application.'''
    raw = str(icon or '')
    if not raw:
        return ''
    normalized = raw.replace('\\', os.sep).replace('/', os.sep)

    def _candidate_paths(path_value):
        module_dir = os.path.dirname(__file__)
        if os.path.isabs(path_value):
            return [path_value]
        return [
            os.path.normpath(os.path.join(module_dir, 'nodes', path_value)),
            os.path.normpath(os.path.join(module_dir, path_value)),
        ]

    candidates = _candidate_paths(normalized)
    for path in candidates:
        if os.path.exists(path):
            return path

    # Fallback robuste pour les environnements sans rendu SVG: essaie .png.
    root, ext = os.path.splitext(normalized)
    if ext.lower() in ('.svg', '.svgz'):
        png_candidates = _candidate_paths(root + '.png')
        for path in png_candidates:
            if os.path.exists(path):
                return path

    # Retourne le chemin le plus probable (diagnostic plus lisible en cas d'erreur).
    return candidates[0]

# Définition des exceptions pour la configuration
class ConfException(Exception): pass
class InvalidNodeRegistration(ConfException): pass
class OpCodeNotRegistered(ConfException): pass

# Fonction pour enregistrer un nœud maintenant
def register_node_now(op_code, class_reference):
    # Vérification des doublons lors de l'enregistrement d'un nœud
    if op_code in CALC_NODES:
        raise InvalidNodeRegistration("Duplicate node registration of '%s'. There is already %s" % (
            op_code, CALC_NODES[op_code]
        ))
    # VB116 : symbole P&ID de la plateforme si l'option ESM_SYMBOLES_PID est posée
    # (désactivée par défaut : icône d'origine inchangée).
    from PyqtSimulator.pid_symboles import appliquer
    CALC_NODES[op_code] = appliquer(class_reference)

# Fonction décorateur pour enregistrer un nœud
def register_node(op_code):
    def decorator(original_class):
        register_node_now(op_code, original_class)
        return original_class
    return decorator

# Fonction pour obtenir la classe associée à un code d'opération
def get_class_from_opcode(op_code):
    # Vérification si le code d'opération est enregistré
    if op_code not in CALC_NODES:
        raise OpCodeNotRegistered("OpCode '%d' is not registered" % op_code)
    return CALC_NODES[op_code]

# Importation de tous les nœuds et enregistrement
from PyqtSimulator.nodes import *


#: Éléments hydrauliques PASSIFS à une entrée et une sortie (2026-11-09).
#: Pour le moteur historique, chacun remonte la pression imposée en aval
#: AUGMENTÉE de sa propre perte de charge (`CalcNode.imposed_pressure_bar`).
#: Avant, seuls le tuyau et la vanne d'équilibrage le faisaient : derrière un
#: coude, un clapet ou une vanne, la source lisait la pression du puits SANS
#: la perte de l'élément (Δp = 0 dans le tableau des courants, « pout »
#: affiché contredisant le courant de sortie). Exclus : pompe (élève la
#: pression), bâche (surface libre), tés et vanne 3 voies (plusieurs ports).
PASSIVE_HYDRAULIC_OPS = frozenset({
    OP_NODE_TA_VALVE, OP_NODE_STRAIGHT_PIPE, OP_NODE_CURVED_BEND,
    OP_NODE_EDGED_BEND, OP_NODE_SUDDEN_CONTRACTION, OP_NODE_SUDDEN_EXPANSION,
    OP_NODE_ORIFICE, OP_NODE_GENERAL_VALVE, OP_NODE_CHECK_VALVE,
    OP_NODE_GLOBE_VALVE, OP_NODE_GATE_VALVE, OP_NODE_BALL_VALVE,
    OP_NODE_BUTTERFLY_VALVE, OP_NODE_GRADUAL_EXPANSION,
    OP_NODE_GRADUAL_CONTRACTION, OP_NODE_DP_REGULATOR, OP_NODE_ENTRANCE_SHAFT,
    OP_NODE_ERGUN_PACKED_BED, OP_NODE_FREE_DISCHARGE, OP_NODE_MOVABLE_FLAP,
    OP_NODE_RECT_BUTTERFLY_VALVE, OP_NODE_SCREEN_GRID,
    OP_NODE_THICK_GRID_PLATE, OP_NODE_COIL,
})


#: Equipements hydrauliques que SEUL le solveur nodal calcule (2026-11-09) :
#: une vanne de consigne ou un emetteur n'a de sens que reseau resolu (la
#: pression aval d'une PRV, le debit d'une buse dependent de tout le reseau).
#: Le moteur historique, a passe unique, les REFUSE explicitement (noeud
#: invalide, message) plutot que de les traverser sans effet.
NODAL_ONLY_HYDRAULIC_OPS = frozenset({
    OP_NODE_PRV, OP_NODE_PSV, OP_NODE_FCV, OP_NODE_PBV, OP_NODE_GPV,
    OP_NODE_EMITTER, OP_NODE_THERMAL_LOAD,
})
