"""Rendement d'une chaudiere a combustible solide (bois, biomasse, charbon) --
methode indirecte (pertes separees) EN 12952-15 / EN 12953-11.

Pendant solide de `NG_Boiler_Efficiency_EN1295X.NG_Boiler_Efficiency` : meme
usage (parametres au constructeur, `calculate()` qui renvoie `df`, resultats
en attributs, ports eau `Inlet` / `Outlet` / `To`, port fumees `FG_Outlet`,
`plot()`).

Source : classeur de calcul « Solid fuel boiler efficiency - EN1295X -
rev20190717 » (registre : `en12952_15_boiler_excel_solid_2019`). Le modele en reprend
le bilan matiere et energie cellule par cellule (feuilles BOILER_HMB, Fuel LHV
HHV, CONSTANTS). Les constantes que le classeur attribue a EN 12952-15 §4.2
sont citees a travers lui : la norme n'est pas detenue (registre
`en_12952_15`, available=False) et AUCUNE valeur n'a ete verifiee sur son texte.

Les PROPRIETES ne viennent pas du classeur mais des briques communes de la
bibliotheque, comme pour la chaudiere gaz :

* fumees et air : `HumidGasMixturePort` (CoolProp par constituant, etendu a
  SO2, HCl, CO ; HF absent de CoolProp, traces sans enthalpie) -- au lieu des
  polynomes VBA H_fg « source CNIM » et de rhoN ;
* air humide et saturation des fumees : `AHU.air_humide.Air_Pv_sat`
  (Hyland-Wexler, ASHRAE Fundamentals 2021 ch.1) -- au lieu du VBA Psv ;
* eau et vapeur (condensation) : CoolProp IAPWS-IF97, la formulation du
  module VBA SteamTable.

ECART MESURE au classeur sur son propre cas (biomasse 30 % d'humidite, fumees
40 °C condensees, 100 MW) : rendements a 1e-5 pres en relatif (PCS 93,970 %,
PCI 107,91 %), debit, condensation et pertes a moins de 0,01 % -- verrouille
par test/Combustion/test_SolidFuel_Boiler_Efficiency_EN1295X.py.

Ce que le modele fait :

* combustible decrit par son analyse elementaire SECHE (C, H, O, N, S, Cl, F,
  cendres) et son humidite sur brut ; PCI sur brut ; PCS deduit selon
  NF ISO 1928 (relation du classeur) ;
* air de combustion humide, reparti en plusieurs entrees a des temperatures differentes (primaire,
  secondaire, tertiaire...) ;
* exces d'air depuis l'O2 mesure (sec ou humide), fumees avec SO2, HCl, HF
  « maximum » ;
* pertes : fumees, CO, cendres (sous foyer, sous echangeurs, volantes :
  chaleur sensible + imbrules), rayonnement-convection, condensat ;
* condensation des fumees (recuperation latente + sous-refroidissement) quand
  la temperature des fumees passe sous leur point de rosee ;
* debit de combustible deduit de la chaleur utile par le bilan en base PCS
  (le classeur itere ; le bilan etant lineaire en debit, il est resolu
  directement -- meme resultat, residu mesure et expose).

ECARTS AU CLASSEUR -- DOCUMENTES, CORRIGES ICI
---------------------------------------------
1. Perte fumees en base PCI (cellule E166) : le classeur multiplie l'enthalpie
   des fumees APRES condensation par le debit AVANT condensation (E132). Le
   modele utilise le debit apres condensation, comme la base PCS (E167). Sans
   condensation, les deux coincident. Effet sur le cas de reference :
   680,0 kW (classeur) contre 583,8 kW (modele) ; rendements, debit et chaleur
   utile inchanges (ils ne dependent pas de cette cellule).
2. Credits de chaleur en base PCS (cellule I293 = Data!O30, cellule VIDE) : le
   classeur les ignore en PCS et les compte en PCI. Le modele les compte dans
   les deux bases. Sans credit (cas de reference), aucun effet.

NON MODELISE (lever plutot que deviner) : souffleurs de suie, rechauffeurs
d'air vapeur, injection de CaCO3 ou d'uree, incertitudes §10. Les puissances
correspondantes s'ajoutent par l'utilisateur a `other_heat_credit_kW` ou a la
chaleur utile.
"""
import warnings

import numpy as np
import pandas as pd

from CoolProp.CoolProp import PropsSI

from AHU.air_humide.air_humide import Air_Pv_sat
from ThermodynamicCycles.Combustion import FlueGasAnalysis as _fumees
from ThermodynamicCycles.Combustion.NG_Boiler_Efficiency_EN1295X import HumidGasMixturePort
from ThermodynamicCycles.FluidPort.FluidPort import FluidPort
from ThermodynamicCycles.References import cite


_CLASSEUR = 'en12952_15_boiler_excel_solid_2019'

# Eau et vapeur : IAPWS-IF97, comme le classeur (module VBA SteamTable).
_EAU = 'IF97::Water'


class SolidFuel_Boiler_Efficiency:
    """
    EN12952-15 / EN12953-11 indirect method efficiency of a solid fuel boiler
    (wood, biomass, coal). Same calling convention as `NG_Boiler_Efficiency`.

    Exemple ::

        boiler = SolidFuel_Boiler_Efficiency(
            fuel_composition_dry={'C': 0.461985, 'H': 0.06175, 'O': 0.4184275,
                                  'N': 0.00665, 'S': 0.00076, 'Cl': 0.00038,
                                  'F': 4.75e-05, 'ash': 0.05},
            fuel_moisture=0.30, fuel_LHV_ar_kJ_kg=12000,
            flue_gas_temperature_C=40, O2_measured=0.03415, CO_mg_Nm3_dry=100,
            radiation_constant='water_tube_brown_coal_fluidized_bed',
            design_useful_heat_kW=100000, useful_heat_kW=87362.88)
        boiler.calculate()
        print(boiler.df)

    ANALYSE DES FUMEES, en option : ``CO2_measured``, ``siegert_fuel``, ``CO_in_excess_air``, ``excess_air_entered_pct``,
    comme ``NG_Boiler_Efficiency`` (formules, sources et cas publies : ``FlueGasAnalysis``). ``efficiency_fuel_LHV``
    divise la chaleur utile par le PCI du combustible seul, sans la chaleur de l'air.
    """

    # --- Constantes du classeur (feuille CONSTANTS, « §4.2 - EN12952-15 ») ---
    CP_ASH = 0.84                 # kJ/kg/K, cendres volantes et sous foyer
    LATENT_HEAT_WATER = 2442.5    # kJ/kg a 25 °C
    CP_WATER_FUEL = 4.21          # kJ/kg/K, eau du combustible (Cp combustible seul)
    LHV_UNBURNED_C = 33000.0      # kJ/kg (27000 pour le lignite selon le classeur)
    NCV_CO = 12633.0              # kJ/Nm3
    # Relation PCS/PCI NF ISO 1928 telle que l'ecrit la feuille « Fuel LHV HHV »
    HHV_LHV_H_COEF = 21832.0      # kJ/kg d'hydrogene
    # Marge du refus de rendement au PCS : 1e-9 absorbe le bruit flottant d'un
    # cas exactement a 100 %, sans laisser passer un 100,0000001 % reel.
    TOLERANCE_PCS = 1e-9

    # Masses atomiques des elements du combustible (g/mol), feuille CONSTANTS
    M = {'C': 12.011, 'H': 1.00794, 'O': 15.9994, 'N': 14.00674, 'S': 32.066,
         'Cl': 35.45, 'F': 19.0, 'Ar': 39.948}
    # Volume molaire normal : celui des fumees (HumidGasMixturePort), pour que
    # stoechiometrie et proprietes partagent la meme definition du Nm3.
    VMOL = HumidGasMixturePort.VMOL_L

    # Air sec (fractions volumiques), feuille CONSTANTS
    DRY_AIR = {'CO2': 0.00033, 'O2': 0.20946, 'N2': 0.78102, 'Ar': 0.00919}

    # Constante de pertes par rayonnement (Data, note (6)), Q en MW
    RADIATION_CONSTANT = {
        'water_tube_brown_coal_fluidized_bed': 0.0315,   # EN 12952-15
        'water_tube_hard_coal': 0.0220,                  # EN 12952-15
        'water_tube_oil_gas': 0.0113,                    # EN 12952-15
        'fire_tube_solid_fuel': 0.0144,                  # EN 12953-11
        'fire_tube_gas_oil': 0.0072,                     # EN 12953-11
    }

    #: Exposant de `Q_RC = C * Q^n`, PAR NORME -- les deux ne se melangent pas.
    #:
    #: EN 12952-15 (tubes d'eau) eq. (8.3-42) p. 40, lu sur le texte le
    #: 2026-12-05 : `Q_RC = C * Q_N^0,7`, `Q_N` etant la puissance thermique
    #: utile MAXIMALE en MW ; C = 0,0113 (fioul et gaz naturel), 0,0220
    #: (houille), 0,0315 (lignite et lit fluidise).
    #:
    #: EN 12953-11 (tubes de fumee) eq. (8.5-4) p. 20, lu sur le texte le
    #: 2026-12-05 : `Q_RC = C * Q_E^0,6`, `Q_E` etant la puissance thermique
    #: NOMINALE en MW ; C = 0,0072 (fioul et gaz naturel), 0,0144
    #: (combustibles solides).
    #:
    #: Appliquer 0,7 aux tubes de fumee surestime la perte : +17,5 % a 5 MW,
    #: +25,9 % a 10 MW, +47,9 % a 50 MW (mesure du 2026-12-05). L'erreur etait
    #: presente ici -- les classes gaz et fioul appliquaient deja le bon
    #: exposant par leur propre table.
    RADIATION_EXPONENT = {
        'water_tube_brown_coal_fluidized_bed': 0.7,      # EN 12952-15 eq. 8.3-42
        'water_tube_hard_coal': 0.7,                     # EN 12952-15 eq. 8.3-42
        'water_tube_oil_gas': 0.7,                       # EN 12952-15 eq. 8.3-42
        'fire_tube_solid_fuel': 0.6,                     # EN 12953-11 eq. 8.5-4
        'fire_tube_gas_oil': 0.6,                        # EN 12953-11 eq. 8.5-4
    }

    FUEL_KEYS = ('C', 'H', 'O', 'N', 'S', 'Cl', 'F', 'ash')

    citations = {
        'methode': cite(_CLASSEUR, section='BOILER_HMB', note='methode indirecte EN 12952-15'),
        'constantes': cite(_CLASSEUR, section='CONSTANTS',
                           note='valeurs attribuees par le classeur a EN 12952-15 §4.2'),
        'pcs_pci': cite(_CLASSEUR, section='Fuel LHV HHV', note='selon NF ISO 1928'),
        # Rayonnement : la NORME elle-meme, detenue depuis le 2026-12-05 et lue
        # sur le texte (l'equation est une image dans le PDF, rendue en image
        # pour etre lue). Les deux normes ne donnent pas le meme exposant.
        'rayonnement_tube_eau': cite(
            'en_12952_15', page='40', note='eq. (8.3-42) : Q_RC = C.Q_N^0,7, '
            'Q_N puissance utile MAXIMALE (MW) ; C = 0,0113 fioul et gaz, '
            '0,0220 houille, 0,0315 lignite et lit fluidise'),
        'rayonnement_tube_fumee': cite(
            'en12953_11', page='20', note='eq. (8.5-4) : Q_RC = C.Q_E^0,6, '
            'Q_E puissance thermique NOMINALE (MW) ; C = 0,0072 fioul et gaz, '
            '0,0144 combustibles solides -- exposant DIFFERENT de EN 12952-15'),
        'credits_tubes_fumee': cite(
            'en12953_11', page='20', note='§ 8.4.3 : les credits thermiques '
            'doivent etre negliges en tubes de fumee (EN 12952-15 les admet)'),
        'air_humide': cite('ashrae_fundamentals_2021', chapter=1, page='1.5',
                           note='eq. (5) et (6), Hyland & Wexler 1983 -- via AHU.air_humide.Air_Pv_sat'),
    }

    # ------------------------------------------------------------------ #
    # Proprietes : briques communes de la bibliotheque
    # ------------------------------------------------------------------ #
    #: Fumees et air : HumidGasMixturePort (CoolProp par constituant), comme
    #: la chaudiere gaz. HF n'existe pas dans CoolProp : sa fraction (traces,
    #: ~1e-5) ne porte pas d'enthalpie -- le classeur fait de meme pour HCl et HF.
    _GAS = HumidGasMixturePort
    _SANS_ENTHALPIE = ('HF',)

    @classmethod
    def _M(cls, sp):
        """Masse molaire d'une espece gazeuse (g/mol) : CoolProp, HF par ses elements."""
        return cls._GAS.molar_mass_g_mol(sp, extra={'HF': cls.M['H'] + cls.M['F']})

    @classmethod
    def _H(cls, comp, T_C, T_ref_C):
        """Enthalpie (kWh/Nm3) du melange a T_C, rapportee a T_ref_C."""
        return cls._GAS.mixture_enthalpy_kWh_Nm3(comp, T_C, T_ref_C, ignore=cls._SANS_ENTHALPIE)

    @staticmethod
    def x_H2O_humid_air(T_C, RH, P_Pa):
        """Fraction molaire d'eau d'un air humide : Pv / P, Pv par Air_Pv_sat (Hyland-Wexler)."""
        return RH * Air_Pv_sat(T_C) / P_Pa

    # ------------------------------------------------------------------ #
    # PCS / PCI (feuille « Fuel LHV HHV »)
    # ------------------------------------------------------------------ #
    @classmethod
    def heating_values(cls, LHV_ar_kJ_kg, moisture, H_dry, ash_dry):
        """PCI / PCS sur brut, sec et sec sans cendres (kJ/kg), relation NF ISO 1928 du classeur.

        HHV_ar = LHV_ar + 21832 * H_ar + 2442,5 * humidite ; HHV_sec = HHV_ar / (1 - humidite) ;
        HHV_daf = HHV_sec / (1 - cendres_sec) ; LHV = HHV - 21832 * H sur la base consideree.
        """
        H_ar = H_dry * (1 - moisture)
        HHV_ar = LHV_ar_kJ_kg + cls.HHV_LHV_H_COEF * H_ar + cls.LATENT_HEAT_WATER * moisture
        HHV_dry = HHV_ar / (1 - moisture)
        HHV_daf = HHV_dry / (1 - ash_dry)
        H_daf = H_dry / (1 - ash_dry)
        return {
            'LHV_ar': LHV_ar_kJ_kg, 'HHV_ar': HHV_ar,
            'LHV_dry': HHV_dry - cls.HHV_LHV_H_COEF * H_dry, 'HHV_dry': HHV_dry,
            'LHV_daf': HHV_daf - cls.HHV_LHV_H_COEF * H_daf, 'HHV_daf': HHV_daf,
        }

    # Interface déclarée (22/12/2026, descriptive : aucune incidence sur le calcul). Exemple du constructeur : bois
    # de l'exemple de la docstring, au débit de 1000 kg/h (calcul seul) ; raccordée, avec ``To``, la chaleur
    # demandée côté eau prime sur le débit (ordre de `calculate`).
    INTERFACE = {
        'titre': 'Rendement d’une chaudière à combustible solide (EN 12952-15 / EN 12953-11)',
        'entrees': ['Inlet'], 'sorties': ['Outlet'],
        'exemple_entrees': [{'fluide': 'water', 'debit_kg_s': 10.0, 't_c': 70.0, 'p_bar': 5.0}],
        'constructeur': {'fuel_composition_dry': {'C': 0.461985, 'H': 0.06175, 'O': 0.4184275, 'N': 0.00665,
                                                  'S': 0.00076, 'Cl': 0.00038, 'F': 4.75e-05, 'ash': 0.05},
                         'fuel_moisture': 0.30, 'fuel_LHV_ar_kJ_kg': 12000.0, 'fuel_flow_kg_h': 1000.0},
        'parametres': [
            {'k': 'fuel_composition_dry', 'l': 'Analyse élémentaire sur sec C, H, O, N, S, Cl, F, ash', 'u': '',
             'defaut': None},
            {'k': 'fuel_moisture', 'l': 'Humidité du combustible (sur brut)', 'u': '', 'defaut': 0.30},
            {'k': 'fuel_LHV_ar_kJ_kg', 'l': 'PCI sur brut', 'u': 'kJ/kg', 'defaut': 12000.0},
            {'k': 'fuel_flow_kg_h', 'l': 'Débit de combustible (si ni chaleur utile ni côté eau)', 'u': 'kg/h',
             'defaut': 1000.0},
            {'k': 'useful_heat_kW', 'l': 'Chaleur utile imposée', 'u': 'kW', 'defaut': None},
            {'k': 'To', 'l': 'Température de sortie d’eau (vide : côté eau non calculé)', 'u': '°C',
             'defaut': 90.0},
            {'k': 'flue_gas_temperature_C', 'l': 'Température des fumées', 'u': '°C', 'defaut': 180.0},
            {'k': 'O2_measured', 'l': 'O2 mesuré dans les fumées', 'u': '', 'defaut': 0.06},
            {'k': 'CO_mg_Nm3_dry', 'l': 'CO des fumées sèches', 'u': 'mg/Nm3', 'defaut': 0.0},
            {'k': 'ambient_temperature_C', 'l': 'Température ambiante', 'u': '°C', 'defaut': 25.0},
            {'k': 'ambient_RH', 'l': 'Humidité relative ambiante', 'u': '', 'defaut': 0.5},
            {'k': 'design_useful_heat_kW', 'l': 'Puissance utile nominale (pertes par rayonnement)', 'u': 'kW',
             'defaut': 1000.0},
            {'k': 'CO2_measured', 'l': 'CO2 mesuré dans les fumées sèches (vide : non mesuré)', 'u': '', 'defaut': None},
            {'k': 'CO2_tolerance', 'l': 'Écart de CO2 signalé (fraction ; seuil au choix)', 'u': '', 'defaut': 0.005},
            {'k': 'excess_air_entered_pct', 'l': 'Excès d’air relevé par ailleurs, à contrôler', 'u': '%',
             'defaut': None},
            {'k': 'siegert_coefficient', 'l': 'Coefficient de Siegert saisi', 'u': '', 'defaut': None},
        ],
        'choix': [
            {'k': 'radiation_constant', 'l': 'Constante de rayonnement (type de chaudière, combustible)',
             'options': ['water_tube_brown_coal_fluidized_bed', 'water_tube_hard_coal', 'water_tube_oil_gas',
                         'fire_tube_solid_fuel', 'fire_tube_gas_oil'],
             'defaut': 'water_tube_brown_coal_fluidized_bed'},
            {'k': 'O2_basis', 'l': 'Base de la mesure d’O2', 'options': ['dry', 'wet'], 'defaut': 'dry'},
            {'k': 'siegert_fuel', 'l': 'Pertes de Siegert', 'options': [
                'Aucun', 'Anthracite', 'Coefficient saisi'], 'defaut': 'Aucun'},
            {'k': 'CO_in_excess_air', 'l': 'Excès d’air tenant compte du CO', 'options': [False, True], 'defaut': False},
        ],
        'resultats': [
            {'k': 'fuel_flow_kg_h_calc', 'l': 'Débit de combustible retenu', 'u': 'kg/h'},
            {'k': 'Qth', 'l': 'Chaleur demandée côté eau', 'u': 'kW'},
            {'k': 'efficiency_LHV', 'l': 'Rendement sur PCI', 'u': '-'},
            {'k': 'efficiency_HHV', 'l': 'Rendement sur PCS', 'u': '-'},
            {'k': 'Q_fuel_LHV', 'l': 'Puissance du combustible sur PCI', 'u': 'kW'},
            {'k': 'useful_heat_LHV', 'l': 'Chaleur utile', 'u': 'kW'},
            {'k': 'flue_gas_loss', 'l': 'Pertes par les fumées (PCI)', 'u': 'kW'},
            {'k': 'radiation_loss', 'l': 'Pertes par rayonnement', 'u': 'kW'},
            {'k': 'CO_loss', 'l': 'Pertes par imbrûlés gazeux (CO)', 'u': 'kW'},
            {'k': 'ash_loss', 'l': 'Pertes par les cendres', 'u': 'kW'},
            {'k': 'total_losses_LHV', 'l': 'Pertes totales (PCI)', 'u': 'kW'},
            {'k': 'excess_air_pct', 'l': 'Excès d’air', 'u': '%'},
            {'k': 'T_condensation', 'l': 'Point de rosée des fumées', 'u': '°C'},
            {'k': 'condensate_kg_h', 'l': 'Condensats des fumées', 'u': 'kg/h'},
            {'k': 'efficiency_fuel_LHV', 'l': 'Rendement sur le PCI du combustible seul', 'u': '-'},
            {'k': 'efficiency_fuel_HHV', 'l': 'Rendement sur le PCS du combustible seul', 'u': '-'},
            {'k': 'CO2_dry_pct', 'l': 'CO2 des fumées sèches, calculé', 'u': '%'},
            {'k': 'CO2_max_pct', 'l': 'CO2 maximal du combustible', 'u': '%'},
            {'k': 'excess_air_from_CO2_pct', 'l': 'Excès d’air d’après le CO2 mesuré', 'u': '%'},
            {'k': 'siegert_c', 'l': 'Coefficient de Siegert retenu', 'u': ''},
            {'k': 'siegert_loss_pct', 'l': 'Pertes par les fumées selon Siegert', 'u': '% du PCI'},
            {'k': 'siegert_efficiency_pct', 'l': 'Rendement de combustion selon Siegert', 'u': '%'},
            {'k': 'message', 'l': 'À retenir', 'u': ''},
        ],
    }

    # ------------------------------------------------------------------ #
    def __init__(
        self,
        fuel_composition_dry: dict,
        fuel_moisture: float,
        fuel_LHV_ar_kJ_kg: float,
        fuel_temperature_C: float = 25.0,
        fuel_cp_daf_kJ_kgK: float = None,
        flue_gas_temperature_C: float = 180.0,
        O2_measured: float = 0.06,
        O2_basis: str = 'dry',
        CO_mg_Nm3_dry: float = 0.0,
        ambient_temperature_C: float = 25.0,
        ambient_RH: float = 0.5,
        ambient_pressure_mbar: float = 1013.25,
        air_streams: list = None,
        air_temperature_C: float = None,
        ash_split: dict = None,
        ash_unburned: dict = None,
        ash_temperature_C: dict = None,
        radiation_constant='water_tube_brown_coal_fluidized_bed',
        design_useful_heat_kW: float = 1000.0,
        useful_heat_kW: float = None,
        blowdown_heat_kW: float = 0.0,
        fuel_flow_kg_h: float = None,
        electrical_credit_kW: float = 0.0,
        other_heat_credit_kW: float = 0.0,
        T_ref: float = 25.0,
        # --- OPTION : pertes de cycle (balayages et arrets) -------------
        # Defauts = regime permanent strictement inchange : rien n'est ajoute
        # tant que pertes_cycle n'est pas demande.
        pertes_cycle: bool = False,
        cycles_par_heure: float = None,
        profil_demande: list = None,
        pas_profil_s: float = 60.0,
        regulation_pid: bool = True,
        Kp_pid: float = None,
        Ki_pid: float = None,
        duree_balayage_s: float = None,
        volume_foyer_m3: float = None,
        debit_air_balayage_m3s: float = None,
        tau_refroidissement_s: float = 60.0,
        q1_fraction: float = 0.045,
        qs_fraction: float = 0.015,
        # --- OPTION : analyse des fumees (FlueGasAnalysis) ---------------
        CO2_measured: float = None,
        CO2_tolerance: float = 0.005,
        excess_air_entered_pct: float = None,
        CO_in_excess_air: bool = False,
        siegert_fuel: str = 'Aucun',
        siegert_coefficient: float = None,
    ):
        """
        Parameters
        ----------
        fuel_composition_dry : dict
            Analyse elementaire SECHE (fractions massiques) : C, H, O, N, S, Cl, F, ash. Somme = 1.
        fuel_moisture : float
            Humidite sur brut (fraction massique).
        fuel_LHV_ar_kJ_kg : float
            PCI sur brut (avec humidite et cendres), kJ/kg.
        fuel_cp_daf_kJ_kgK : float, optional
            Cp du combustible sec sans cendres ; requis seulement si la temperature du combustible
            differe de T_ref (aucune valeur supposee).
        O2_measured, O2_basis : O2 des fumees en sortie (fraction), 'dry' ou 'wet'.
        CO_mg_Nm3_dry : CO des fumees, mg/Nm3 sur sec.
        air_streams : list of (fraction, T_C), optional
            Repartition de l'air de combustion a la limite de l'enveloppe (primaire, secondaire,
            tertiaire...). Par defaut : un seul flux a `air_temperature_C` (ou ambiante).
        ash_split : dict {'bottom', 'under_exchanger', 'fly'} -- repartition des cendres (somme 1).
            Par defaut tout en cendres volantes.
        ash_unburned : dict, meme cles -- imbrules (fraction massique dans les cendres recueillies).
        ash_temperature_C : dict, meme cles -- temperatures ; cendres volantes a la temperature
            des fumees par defaut.
        radiation_constant : str (cle de RADIATION_CONSTANT) ou float.
        design_useful_heat_kW : chaleur utile maximale (conception), pour les pertes par rayonnement.
        useful_heat_kW : chaleur utile hors condensation des fumees (vapeur/eau + purges + autres).
            A defaut : ports eau (`Inlet`, `To`), sinon `fuel_flow_kg_h`.
        blowdown_heat_kW : part des purges dans la chaleur utile (rendement « purges en perte »).
        fuel_flow_kg_h : debit de combustible, si la chaleur utile n'est pas connue.
        """
        self.fuel_composition_dry = dict(fuel_composition_dry)
        self.fuel_moisture = fuel_moisture
        self.fuel_LHV_ar = fuel_LHV_ar_kJ_kg
        self.fuel_temperature = fuel_temperature_C
        self.fuel_cp_daf = fuel_cp_daf_kJ_kgK
        self.T_fg = flue_gas_temperature_C
        self.O2_measured = O2_measured
        self.O2_basis = O2_basis
        self.CO_mg_Nm3_dry = CO_mg_Nm3_dry
        self.T_amb = ambient_temperature_C
        self.RH = ambient_RH
        self.P_atm = ambient_pressure_mbar * 100.0  # Pa
        self.T_air = air_temperature_C if air_temperature_C is not None else ambient_temperature_C
        self.air_streams = air_streams
        self.ash_split = ash_split
        self.ash_unburned = ash_unburned
        self.ash_temperature_C = ash_temperature_C
        self.radiation_constant = radiation_constant
        self.design_useful_heat_kW = design_useful_heat_kW
        self.useful_heat_kW = useful_heat_kW
        self.blowdown_heat_kW = blowdown_heat_kW
        self.fuel_flow_kg_h = fuel_flow_kg_h
        self.electrical_credit = electrical_credit_kW
        self.other_heat_credit = other_heat_credit_kW
        self.T_ref = T_ref
        # Option pertes de cycle : stockee sans effet tant que non demandee.
        self.pertes_cycle = bool(pertes_cycle)
        self.cycles_par_heure = (None if cycles_par_heure is None
                                 else float(cycles_par_heure))
        # Mode simulation de profil (Tognoli 2018) : profil a pas constant, en
        # FRACTION du nominal. Il n'a d'effet que si `pertes_cycle` est demande
        # ET qu'aucune frequence n'est imposee (une valeur, meme 0, fait foi).
        self.profil_demande = (None if profil_demande is None
                               else [float(x) for x in profil_demande])
        self.pas_profil_s = float(pas_profil_s)
        self.regulation_pid = bool(regulation_pid)
        self.Kp_pid = None if Kp_pid is None else float(Kp_pid)
        self.Ki_pid = None if Ki_pid is None else float(Ki_pid)
        self.duree_balayage_s_opt = duree_balayage_s
        self.volume_foyer_m3 = volume_foyer_m3
        self.debit_air_balayage_m3s = debit_air_balayage_m3s
        self.tau_refroidissement_s = float(tau_refroidissement_s or 60.0)
        self.q1_fraction = float(q1_fraction)
        self.qs_fraction = float(qs_fraction)
        self.pertes_cycle_resume = None
        self.CO2_measured, self.CO2_tolerance = CO2_measured, CO2_tolerance
        self.excess_air_entered_pct = excess_air_entered_pct
        self.CO_in_excess_air = CO_in_excess_air
        self.siegert_fuel, self.siegert_coefficient = siegert_fuel, siegert_coefficient
        for nom in _fumees.RESULTATS:
            setattr(self, nom, None)
        self.df = None

        # Water side (like NG_Boiler_Efficiency)
        self.Inlet = FluidPort()
        self.Inlet.fluid = "water"
        self.Outlet = FluidPort()
        self.Outlet.fluid = "water"
        self.To = None  # Target outlet water temperature (°C)

        # Flue gas outlet port
        self.FG_Outlet = HumidGasMixturePort()

    # ------------------------------------------------------------------ #
    def _check_inputs(self):
        manquants = [k for k in self.FUEL_KEYS if k not in self.fuel_composition_dry]
        inconnus = [k for k in self.fuel_composition_dry if k not in self.FUEL_KEYS]
        if manquants or inconnus:
            raise ValueError(f"Analyse elementaire : cles attendues {self.FUEL_KEYS} "
                             f"(manquantes {manquants}, inconnues {inconnus})")
        total = sum(self.fuel_composition_dry.values())
        if abs(total - 1.0) > 5e-6:
            raise ValueError(f"Analyse elementaire seche : somme = {total:.6f}, attendu 1")
        if not 0 <= self.fuel_moisture < 0.995:
            raise ValueError("Humidite du combustible hors [0 ; 0,995[")
        if self.O2_basis not in ('dry', 'wet'):
            raise ValueError("O2_basis doit valoir 'dry' ou 'wet'")
        for nom in _fumees.RESULTATS:
            setattr(self, nom, None)
        _fumees.controler_saisies(self)
        if self.O2_measured is not None and self.O2_measured >= self.DRY_AIR['O2']:
            raise ValueError("O2 des fumees superieur ou egal a celui de l'air")
        if self.fuel_temperature != self.T_ref and self.fuel_cp_daf is None:
            raise ValueError("Cp du combustible requis (fuel_cp_daf_kJ_kgK, fioul : fuel_cp_kJ_kgK) : "
                             "temperature du combustible differente de T_ref")

    def _radiation_C(self):
        if isinstance(self.radiation_constant, (int, float)):
            return float(self.radiation_constant)
        try:
            return self.RADIATION_CONSTANT[self.radiation_constant]
        except KeyError:
            raise ValueError(f"radiation_constant inconnue : {self.radiation_constant!r} "
                             f"(choix : {sorted(self.RADIATION_CONSTANT)})") from None

    def _radiation_exponent(self):
        """Exposant de la loi de rayonnement, selon la NORME de la cle.

        Un nombre impose par l'appelant (`radiation_constant` numerique) garde
        l'exposant de tube d'eau, 0,7 : c'est la voie historique, utilisee pour
        une valeur hors table, et la changer en silence modifierait des
        resultats sans que personne l'ait demande.

        Les deux normes sont citees ici, dans la branche qui les emploie :
        EN 12952-15 eq. (8.3-42) pour les tubes d'eau, EN 12953-11 eq.
        (8.5-4) pour les tubes de fumee. Une valeur sans citation est un bug
        (invariant n°1).
        """
        if isinstance(self.radiation_constant, (int, float)):
            return 0.7
        try:
            n = self.RADIATION_EXPONENT[self.radiation_constant]
        except KeyError:
            raise ValueError(
                f"radiation_constant inconnue : {self.radiation_constant!r} "
                f"(choix : {sorted(self.RADIATION_EXPONENT)})") from None
        cle = ('rayonnement_tube_fumee'
               if str(self.radiation_constant).startswith('fire_tube')
               else 'rayonnement_tube_eau')
        self.citation_rayonnement = self.citations[cle]
        return n

    def _radiation_loss_kW(self):
        """Pertes par rayonnement-convection (kW), constantes quelle que soit la charge.

        Q_RC = C * Q^n, Q puissance de conception en MW (classeur, Data!F64).

        L'exposant depend de la norme : 0,7 pour les tubes d'eau (EN 12952-15
        eq. 8.3-42), **0,6 pour les tubes de fumee** (EN 12953-11 eq. 8.5-4).
        Le code appliquait 0,7 partout jusqu'au 2026-12-05, ce qui surestimait
        la perte des tubes de fumee de 17,5 % a 5 MW et 25,9 % a 10 MW.
        """
        return (self._radiation_C()
                * (self.design_useful_heat_kW / 1000.0) ** self._radiation_exponent()
                * 1000.0)

    def _ash_streams(self):
        split = self.ash_split or {'bottom': 0.0, 'under_exchanger': 0.0, 'fly': 1.0}
        if abs(sum(split.values()) - 1.0) > 1e-6:
            raise ValueError("Repartition des cendres : somme differente de 1")
        unburned = self.ash_unburned or {}
        temps = dict(self.ash_temperature_C or {})
        temps.setdefault('fly', self.T_fg)
        streams = []
        for k, frac in split.items():
            u = unburned.get(k, 0.0)
            if not 0 <= u < 0.99:
                raise ValueError(f"Imbrules des cendres '{k}' hors [0 ; 0,99[")
            if frac > 0 and k not in temps:
                raise ValueError(f"Temperature des cendres '{k}' requise")
            streams.append((k, frac, u, temps.get(k, self.T_ref)))
        return streams

    def _air_streams(self):
        streams = self.air_streams or [(1.0, self.T_air)]
        if abs(sum(f for f, _ in streams) - 1.0) > 1e-6:
            raise ValueError("Repartition de l'air de combustion : somme differente de 1")
        return streams

    # ------------------------------------------------------------------ #
    def calculate(self):
        self._check_inputs()
        Tref, VM = self.T_ref, self.VMOL
        w = self.fuel_moisture
        dry = self.fuel_composition_dry
        ar = {k: v * (1 - w) for k, v in dry.items()}  # fractions sur brut

        # --- 0. Water side: Qth if To is set ---
        self.Qth = None
        if self.To is not None and self.Inlet.F is not None and self.Inlet.h is not None:
            self.Outlet.P = self.Inlet.P
            self.Outlet.F = self.Inlet.F
            self.Outlet.fluid = self.Inlet.fluid
            self.Outlet.T = self.To + 273.15
            self.Outlet.h = PropsSI('H', 'P', self.Outlet.P, 'T', self.Outlet.T, self.Outlet.fluid)
            self.Outlet.S = PropsSI('S', 'P', self.Outlet.P, 'T', self.Outlet.T, self.Outlet.fluid)
            self.Qth = self.Inlet.F * (self.Outlet.h - self.Inlet.h) / 1000.0  # kW
        useful_fixed = self.useful_heat_kW if self.useful_heat_kW is not None else self.Qth
        if useful_fixed is None and self.fuel_flow_kg_h is None:
            raise ValueError("Donner useful_heat_kW, les ports eau (Inlet + To) ou fuel_flow_kg_h")

        # --- 1. Combustible : PCI/PCS, chaleur sensible (kW par kg/h) ---
        hv = self.heating_values(self.fuel_LHV_ar, w, dry['H'], dry['ash'])
        LHV_ar, HHV_ar = hv['LHV_ar'], hv['HHV_ar']
        if self.fuel_cp_daf is not None:
            cp_fuel = (self.fuel_cp_daf * (1 - ar['ash'] - w) + ar['ash'] * self.CP_ASH
                       + w * self.CP_WATER_FUEL)
        else:
            cp_fuel = 0.0
        sensible = cp_fuel * (self.fuel_temperature - Tref) / 3600.0
        fuel_in_LHV = sensible + LHV_ar / 3600.0
        fuel_in_HHV = sensible + HHV_ar / 3600.0

        # --- 2. Air humide ---
        x_air = self.x_H2O_humid_air(self.T_amb, self.RH, self.P_atm)
        air = {sp: x * (1 - x_air) for sp, x in self.DRY_AIR.items()}
        air['H2O'] = x_air

        # --- 3. Cendres et imbrules (kg/kg combustible) ---
        ashes = []
        unburned_C = 0.0
        for k, frac, u, T in self._ash_streams():
            ash = ar['ash'] * frac
            total = ash / (1 - u)
            unburned_C += total * u
            ashes.append({'stream': k, 'ash': ash, 'total': total, 'unburned': u, 'T': T})

        # --- 4. Combustion stoechiometrique (Nm3/kg) ---
        n = {k: ar[k] / (self.M[k] / VM) for k in ('H', 'O', 'N', 'S', 'Cl', 'F')}
        n['C'] = (ar['C'] - unburned_C) / (self.M['C'] / VM)
        n_H2O = w / (self._M('H2O') / VM)
        V_CO2c = n['C']
        V_H2Oc = n['H'] / 2 - n['Cl'] / 2 - n['F'] / 2 + n_H2O
        V_O2c = n['C'] + (n['H'] - n['Cl'] - n['F']) / 4 + n['S'] - n['O'] / 2
        V_N2c = n['N'] / 2

        Vpa0 = V_O2c / air['O2']              # air humide stoechiometrique
        Va0 = Vpa0 * (1 - x_air)              # air sec
        V0 = {
            'CO2': air['CO2'] * Vpa0 + V_CO2c, 'H2O': x_air * Vpa0 + V_H2Oc,
            'N2': air['N2'] * Vpa0 + V_N2c, 'Ar': air['Ar'] * Vpa0,
            'SO2': n['S'], 'HCl': n['Cl'], 'HF': n['F'],
        }
        Vf0 = sum(v for sp, v in V0.items() if sp != 'H2O')
        Vpf0 = Vf0 + V0['H2O']

        # --- 5. Exces d'air depuis l'O2 mesure ---
        O2 = self.O2_measured
        fumees_seches = _fumees.DryFlueGas(V0['CO2'], Vf0, air['CO2'] * Vpa0, Va0)
        CO = self.CO_mg_Nm3_dry / (self._M('CO') / VM) / 1e6
        if self.CO_in_excess_air and O2 is not None:
            O2 = _fumees.oxygene_sans_CO(O2, CO)
        if O2 is None:                        # option : exces d'air par le CO2
            ea = fumees_seches.excess_air(_fumees.CO2_sans_CO(self.CO2_measured, CO) if self.CO_in_excess_air
                                          else self.CO2_measured)
        elif self.O2_basis == 'dry':
            ea = O2 / (self.DRY_AIR['O2'] - O2) * Vf0 / Va0
        else:
            ea = O2 / (air['O2'] - O2) * Vpf0 / Vpa0
        Vpa = (1 + ea) * Vpa0                 # Nm3 air humide / kg
        Vpf = Vpf0 + ea * Vpa0                # Nm3 fumees humides / kg
        fg = {
            'CO2': (V0['CO2'] + ea * air['CO2'] * Vpa0) / Vpf,
            'H2O': (V0['H2O'] + ea * x_air * Vpa0) / Vpf,
            'O2': ea * V_O2c / Vpf,
            'N2': (V0['N2'] + ea * air['N2'] * Vpa0) / Vpf,
            'Ar': (V0['Ar'] + ea * air['Ar'] * Vpa0) / Vpf,
            'SO2': V0['SO2'] / Vpf, 'HCl': V0['HCl'] / Vpf, 'HF': V0['HF'] / Vpf,
        }
        O2_dry = fg['O2'] / (1 - fg['H2O'])

        # --- 6. Air entrant : chaleur par rapport a T_ref (kW par kg/h) ---
        air_LHV = air_HHV = 0.0
        water_air_kg = x_air * Vpa * self._M('H2O') / VM
        for frac, T in self._air_streams():
            q = self._H(air, T, Tref) * frac * Vpa
            air_LHV += q
            air_HHV += q + water_air_kg * frac * self.LATENT_HEAT_WATER / 3600.0

        # --- 7. Condensation des fumees ---
        T_condensation = PropsSI('T', 'P', fg['H2O'] * self.P_atm, 'Q', 1, _EAU) - 273.15
        dry_Nm3 = Vpf * (1 - fg['H2O'])
        if self.T_fg < T_condensation:
            x_after = self.x_H2O_humid_air(self.T_fg, 1.0, self.P_atm)
        else:
            x_after = fg['H2O']
        if self.T_fg < T_condensation:
            vapor_Nm3 = dry_Nm3 * x_after / (1 - x_after)
            condensate_kg = (fg['H2O'] * Vpf - vapor_Nm3) * self._M('H2O') / VM
        else:  # pas de condensation : exactement zero, sans residu d'arrondi
            vapor_Nm3 = fg['H2O'] * Vpf
            condensate_kg = 0.0
        vapor_kg = vapor_Nm3 * self._M('H2O') / VM
        Vpf_after = dry_Nm3 + vapor_Nm3
        fg_after = {sp: (v * Vpf / Vpf_after) for sp, v in fg.items() if sp != 'H2O'}
        fg_after['H2O'] = x_after

        if condensate_kg > 0:
            Tc_K = T_condensation + 273.15
            latent = PropsSI('H', 'T', Tc_K, 'Q', 1, _EAU) - PropsSI('H', 'T', Tc_K, 'Q', 0, _EAU)
            subcool = (PropsSI('H', 'P', self.P_atm, 'T', Tc_K, _EAU)
                       - PropsSI('H', 'P', self.P_atm, 'T', self.T_fg + 273.15, _EAU))
            condensation_recovery = condensate_kg * (latent + subcool) / 1000.0 / 3600.0
            condensate_loss = condensate_kg * (
                PropsSI('H', 'P', self.P_atm, 'T', self.T_fg + 273.15, _EAU)
                - PropsSI('H', 'P', self.P_atm, 'T', Tref + 273.15, _EAU)) / 1000.0 / 3600.0
        else:
            condensation_recovery = condensate_loss = 0.0

        # --- 8. Pertes variables (kW par kg/h) ---
        flue_gas_loss = Vpf_after * self._H(fg_after, self.T_fg, Tref)
        latent_vapor = vapor_kg * self.LATENT_HEAT_WATER / 3600.0
        flue_gas_loss_HHV = flue_gas_loss + latent_vapor
        CO_Nm3 = self.CO_mg_Nm3_dry / (self._M('CO') / VM) / 1e6
        CO_loss = self.NCV_CO * CO_Nm3 * dry_Nm3 / 3600.0
        for a in ashes:
            a['sensible'] = a['total'] * self.CP_ASH * (a['T'] - Tref) / 3600.0
            a['unburned_loss'] = a['total'] * a['unburned'] * self.LHV_UNBURNED_C / 3600.0
        ash_loss = sum(a['sensible'] + a['unburned_loss'] for a in ashes)

        # --- 9. Pertes fixes, credits, debit de combustible ---
        radiation_loss = self._radiation_loss_kW()
        heat_credits = self.electrical_credit + self.other_heat_credit
        # EN 12953-11 § 8.4.3 (lu sur le texte le 2026-12-05) : en TUBES DE
        # FUMEE, « les credits thermiques ... doivent etre negliges ». En tubes
        # d'eau, EN 12952-15 § 8.3.2.3 les ADMET. On avertit sans refuser : un
        # utilisateur peut avoir une raison, mais il doit savoir que le
        # rendement publie n'est plus « au sens EN 12953-11 ».
        if heat_credits and str(self.radiation_constant).startswith('fire_tube'):
            from ThermodynamicCycles.Combustion.CyclingLosses import (
                CreditThermiqueHorsNormeWarning)
            warnings.warn(
                "credits thermiques (%.1f kW) sur une chaudiere a tubes de "
                "fumee : EN 12953-11 § 8.4.3 demande de les NEGLIGER. Le "
                "rendement publie les inclut donc, et n'est pas au sens de "
                "cette norme (EN 12952-15, tubes d'eau, les admet)."
                % heat_credits, CreditThermiqueHorsNormeWarning, stacklevel=2)
        in_HHV = fuel_in_HHV + air_HHV
        in_LHV = fuel_in_LHV + air_LHV
        var_losses_HHV = flue_gas_loss_HHV + CO_loss + ash_loss + condensate_loss
        net_HHV = in_HHV - var_losses_HHV  # chaleur utile hors condensation, par kg/h
        if useful_fixed is not None:
            # Bilan PCS : m*in + credits = utile_fixe + m*recuperation + m*pertes + rayonnement
            per_kg = net_HHV - condensation_recovery
            if per_kg <= 0:
                raise ValueError("Le bilan chaudiere ne permet pas de fournir de chaleur utile")
            fuel_flow = (useful_fixed + radiation_loss - heat_credits) / per_kg
        else:
            fuel_flow = self.fuel_flow_kg_h
            useful_fixed = fuel_flow * (net_HHV - condensation_recovery) + heat_credits - radiation_loss
        useful_heat = useful_fixed + fuel_flow * condensation_recovery

        Q_fuel_LHV = fuel_flow * fuel_in_LHV
        Q_fuel_HHV = fuel_flow * fuel_in_HHV
        Q_in_LHV = fuel_flow * in_LHV + heat_credits
        Q_in_HHV = fuel_flow * in_HHV + heat_credits
        total_losses_HHV = fuel_flow * var_losses_HHV + radiation_loss
        total_losses_LHV = fuel_flow * (flue_gas_loss + CO_loss + ash_loss + condensate_loss) + radiation_loss
        # Residu MESURE du bilan PCS (le classeur itere jusqu'a |ecart| < 1e-6)
        self.balance_residual_kW = (useful_heat + total_losses_HHV) - Q_in_HHV
        efficiency_LHV = useful_heat / Q_in_LHV
        efficiency_HHV = useful_heat / Q_in_HHV
        eff_LHV_blowdown_loss = (useful_heat - self.blowdown_heat_kW) / Q_in_LHV
        eff_HHV_blowdown_loss = (useful_heat - self.blowdown_heat_kW) / Q_in_HHV

        efficiency_LHV = useful_heat / Q_in_LHV
        efficiency_HHV = useful_heat / Q_in_HHV
        eff_LHV_blowdown_loss = (useful_heat - self.blowdown_heat_kW) / Q_in_LHV
        eff_HHV_blowdown_loss = (useful_heat - self.blowdown_heat_kW) / Q_in_HHV


        # --- Attributs (memes noms que NG_Boiler_Efficiency quand le sens est le meme) ---
        self.heating_values_kJ_kg = hv
        self.fuel_flow_kg_h_calc = fuel_flow
        self.Q_fuel_LHV, self.Q_fuel_HHV = Q_fuel_LHV, Q_fuel_HHV
        self.Q_in_LHV, self.Q_in_HHV = Q_in_LHV, Q_in_HHV
        self.air_heat_LHV = fuel_flow * air_LHV
        self.air_heat_HHV = fuel_flow * air_HHV
        self.efficiency_LHV, self.efficiency_HHV = efficiency_LHV, efficiency_HHV
        self.efficiency_LHV_blowdown_as_loss = eff_LHV_blowdown_loss
        self.efficiency_HHV_blowdown_as_loss = eff_HHV_blowdown_loss
        self.useful_heat_LHV = self.useful_heat_HHV = useful_heat
        self.useful_heat_without_condensation = useful_fixed
        self.excess_air_pct = ea * 100.0
        self.air_fuel_ratio = Vpa
        self.air_flow_Nm3h = Vpa * fuel_flow
        self.fg_flow_Nm3h = Vpf * fuel_flow
        self.fg_flow_dry_Nm3h = dry_Nm3 * fuel_flow
        self.fg_flow_after_condensation_Nm3h = Vpf_after * fuel_flow
        self.fg_composition_wet = fg
        self.O2_dry = O2_dry
        self.T_condensation = T_condensation
        self.condensate_kg_h = condensate_kg * fuel_flow
        self.condensation_recovery = condensation_recovery * fuel_flow
        self.condensate_loss = condensate_loss * fuel_flow
        self.flue_gas_loss = flue_gas_loss * fuel_flow
        self.flue_gas_loss_HHV = flue_gas_loss_HHV * fuel_flow
        self.latent_vapor_HHV = latent_vapor * fuel_flow
        self.H2O_vapor_kg_h = vapor_kg * fuel_flow
        self.CO_loss = CO_loss * fuel_flow
        self.ash_losses = {a['stream']: {
            'flow_kg_h': a['total'] * fuel_flow,
            'sensible_kW': a['sensible'] * fuel_flow,
            'unburned_kW': a['unburned_loss'] * fuel_flow,
        } for a in ashes}
        self.ash_loss = ash_loss * fuel_flow
        self.radiation_loss = radiation_loss
        self.heat_credits = heat_credits
        self.total_losses_LHV = total_losses_LHV
        self.total_losses_HHV = total_losses_HHV

        # --- Build output DataFrame ---
        rows = [
            ('--- INPUTS ---', ''),
            ('Fuel LHV as received (kJ/kg)', round(LHV_ar, 1)),
            ('Fuel HHV as received (kJ/kg)', round(HHV_ar, 1)),
            ('Fuel moisture (%)', round(w * 100, 2)),
            ('T flue gas (C)', round(self.T_fg, 1)),
            ('O2 dry (%)', round(O2_dry * 100, 3)),
            ('Radiation constant (-)', self._radiation_C()),
            ('--- COMBUSTION ---', ''),
            ('Fuel flow (kg/h)', round(fuel_flow, 2)),
            ('Air/fuel ratio (Nm3/kg)', round(Vpa, 4)),
            ('Excess air (%)', round(ea * 100, 2)),
            ('Air flow (Nm3/h)', round(self.air_flow_Nm3h, 1)),
            ('Flue gas flow (Nm3/h)', round(self.fg_flow_Nm3h, 1)),
            ('Flue gas H2O (% vol)', round(fg['H2O'] * 100, 2)),
            ('Condensation T (C)', round(T_condensation, 2)),
            ('Condensate (kg/h)', round(self.condensate_kg_h, 1)),
            ('--- HEAT BALANCE (HHV) ---', ''),
            ('Fuel heat input HHV (kW)', round(Q_fuel_HHV, 1)),
            ('Air heat input HHV (kW)', round(self.air_heat_HHV, 1)),
            ('Heat credits (kW)', round(heat_credits, 1)),
            ('Flue gas loss HHV (kW)', round(self.flue_gas_loss_HHV, 1)),
            ('CO loss (kW)', round(self.CO_loss, 2)),
        ]
        for k, v in self.ash_losses.items():
            rows.append((f'Ash loss {k} (kW)', round(v['sensible_kW'] + v['unburned_kW'], 2)))
        rows += [
            ('Radiation loss (kW)', round(radiation_loss, 2)),
            ('Condensate loss (kW)', round(self.condensate_loss, 2)),
            ('Condensation recovery (kW)', round(self.condensation_recovery, 2)),
            ('Total losses HHV (kW)', round(total_losses_HHV, 1)),
            ('Useful heat (kW)', round(useful_heat, 1)),
            ('Balance residual (kW)', self.balance_residual_kW),
            ('Efficiency HHV (%)', round(efficiency_HHV * 100, 3)),
            ('Efficiency HHV, blowdown as loss (%)', round(eff_HHV_blowdown_loss * 100, 3)),
            ('--- HEAT BALANCE (LHV) ---', ''),
            ('Fuel heat input LHV (kW)', round(Q_fuel_LHV, 1)),
            ('Flue gas loss LHV (kW)', round(self.flue_gas_loss, 1)),
            ('Efficiency LHV (%)', round(efficiency_LHV * 100, 3)),
            ('Efficiency LHV, blowdown as loss (%)', round(eff_LHV_blowdown_loss * 100, 3)),
        ]

        # ---- ECART DECLARE : le rendement peut depasser 100 % -------------
        # Mesure du 2026-12-05, source lue (.xlsm : feuilles Data, « Fuel LHV
        # HHV » et BOILER_HMB) : le classeur publie 107,91 % pour le cas de
        # reference, et la classe le reproduit. Ce n'est donc PAS un defaut de
        # portage.
        #
        # Ce que montre le classeur, cellule par cellule :
        #   F313 = E254 / F294        rendement au PCI
        #   E254 = SUM(E249:E253)     chaleur utile, dont E252 = E181, la
        #                             chaleur de condensation
        #   F294 = SUM(F288:F293)     energie d'entree = PCI du combustible,
        #                             SANS la condensation
        # et sa note (16) est explicite : « Useful heat transferred from flue
        # gas condensation. CAREFUL : ... considered to be transferred to a
        # SEPARATE circuit ». La note (7) confirme : la chaleur utile design
        # « includes condenser heat power if a condenser is present ».
        #
        # Consequence : des que la condensation n'est pas nulle, F313 ajoute
        # une recuperation qui ne vient pas du combustible sans l'ajouter a
        # l'energie d'entree. Le chiffre n'est pas un rendement du combustible
        # mais un rapport chaleur utile / PCI ; il depasse 1 des que la
        # condensation excede les pertes (ici 9 221 kW sur 89 504 kW).
        #
        # On ne corrige PAS le bilan : il reproduit la source, cas publies
        # compris. On publie a cote la part de condensation et le rendement
        # HORS condensation, qui est un vrai rendement du combustible.
        #
        # NOTE (corrigee le 2026-12-05 apres remarque de Zoheir) : un rendement
        # au PCI SUPERIEUR a 100 % n'est PAS une anomalie pour une chaudiere a
        # condensation -- le PCI ignore la chaleur latente des fumees, que le
        # condenseur recupere, et c'est ainsi que se presentent les chaudieres
        # « 109 % PCI ». Ce chiffre ne declenche donc plus d'avertissement.
        # Seul le rendement au PCS est borne par le premier principe : le PCS
        # contient deja toute la chaleur recuperable.
        _cond_kW = condensation_recovery * fuel_flow
        from ThermodynamicCycles.Combustion.CyclingLosses import (
            RendementPCSImpossibleError)
        self.rendement_inclut_condensation = _cond_kW > 0.0
        self.efficiency_LHV_hors_condensation = (
            (useful_heat - _cond_kW) / Q_in_LHV if Q_in_LHV > 0 else 0.0)
        rows += [
            ('--- CONDENSATION (detail) ---', ''),
            ('Condensation heat (kW)', round(_cond_kW, 1)),
            ('Efficiency LHV incl. condensation (%)',
             round(efficiency_LHV * 100, 3)),
            ('Efficiency LHV excl. condensation (%)',
             round(self.efficiency_LHV_hors_condensation * 100, 3)),
        ]
        if efficiency_HHV > 1.0 + self.TOLERANCE_PCS:
            # Filet, non declenche par les entrees du modele en pratique :
            # mesure du 2026-12-05, le PCS reste sous 1 pour un PCI de 1000 a
            # 3000 kJ/kg, une humidite de 5 a 30 % et des credits jusqu'a
            # 100 kW. La structure du bilan l'explique -- les pertes par les
            # fumees croissent avec la chaleur utile, donc pousser les entrees
            # fait DECROITRE le PCS. La garde reste parce qu'elle dit
            # clairement ce qui est interdit, si un futur calcul le franchit.
            raise RendementPCSImpossibleError(
                "rendement au PCS de %.4f %% > 100 %% : la chaleur utile "
                "(%.1f kW) depasse l'energie d'entree au PCS (%.1f kW). Le "
                "PCS contient deja toute la chaleur recuperable du "
                "combustible, condensation comprise : depasser 100 %% n'a pas "
                "de sens physique, c'est une erreur d'entree (PCI, analyse "
                "elementaire ou debit). A noter : un rendement au PCI "
                "superieur a 100 %% est, lui, normal pour une chaudiere a "
                "condensation."
                % (efficiency_HHV * 100.0, useful_heat, Q_in_HHV))

        if self.To is not None:
            rows += [
                ('--- WATER SIDE ---', ''),
                ('Water outlet T (C)', round(self.To, 1)),
                ('Water flow (kg/s)', round(self.Inlet.F, 3) if self.Inlet.F else 'N/A'),
                ('Qth demand (kW)', round(self.Qth, 1) if self.Qth else 'N/A'),
            ]
        rows.append(('Source', f"{_CLASSEUR} (BOILER_HMB)"))

        # ---- OPTION : pertes de cycle (balayages et arrets) --------------
        # Bloc purement ADDITIF : tant que `pertes_cycle` est faux (defaut),
        # aucune ligne n'est ajoutee et le regime permanent est inchange.
        if self.pertes_cycle:
            from ThermodynamicCycles.Combustion.CyclingLosses import (
                Object as _Cycle)
            _c = _Cycle()
            # Puissance nominale = ENERGIE D'ENTREE (Q_in_LHV), pas le seul
            # PCI du combustible : c'est le denominateur du rendement etabli.
            # Les credit et le rayonnement en font partie, et les ignorer
            # faisait depasser 100 % a la charge relative (rendement corrige
            # publie a 108 % sur la biomasse, teste en C9).
            _c.puissance_nominale_kW = max(self.Q_in_LHV, 1e-9)
            _c.charge_moyenne_kW = max(useful_heat, 0.0)
            _c.rendement_etabli = efficiency_LHV if efficiency_LHV > 0 else 0.8
            _c.cycles_par_heure = self.cycles_par_heure
            if _c.cycles_par_heure is None:
                # Mode simulation de profil (Tognoli 2018) : le nombre de cycles
                # se MESURE sur le profil au lieu de se deduire de la moyenne.
                # Sans profil, `calculate()` refuse (aucune frequence connue).
                # La regulation est alors un tout-ou-rien : la premiere allure
                # est le seuil tenable, que le profil doit connaitre.
                _c.type_bruteur = '2_allures'
                _c.p_min_fraction = 0.6
                _c.profil_demande = self.profil_demande
                _c.pas_profil_s = self.pas_profil_s
                _c.regulation_pid = self.regulation_pid
                _c.Kp_pid = self.Kp_pid
                _c.Ki_pid = self.Ki_pid
            if self.duree_balayage_s_opt is not None:
                _c.t_purge_s = self.duree_balayage_s_opt
            _c.volume_foyer_m3 = self.volume_foyer_m3
            _c.debit_air_balayage_m3s = self.debit_air_balayage_m3s
            _c.tau_refroidissement_s = self.tau_refroidissement_s
            _c.q1_fraction = self.q1_fraction
            _c.qs_fraction = self.qs_fraction
            if _c.cycles_par_heure is not None and _c.cycles_par_heure > 0:
                _c.duree_cycle_s = 3600.0 / _c.cycles_par_heure
            _c.calculate()
            _r = _c.df
            _res = {
                'cycles_par_heure': float(_r.loc['cycles / h', 'Pertes de cycle']),
                'cycles_par_jour': float(_r.loc['cycles / jour', 'Pertes de cycle']),
                'duree_balayage_min': float(_r.loc['duree balayage (min)', 'Pertes de cycle']),
                'perte_balayages_kWh_j': float(_r.loc['perte balayages (kWh/j)', 'Pertes de cycle']),
                'perte_refroidissement_kWh_j': float(_r.loc['perte refroidissement (kWh/j)', 'Pertes de cycle']),
                'rendement_corrige': float(_r.loc['rendement corrige (%)', 'Pertes de cycle']) / 100.0,
            }
            self.pertes_cycle_resume = _res
            rows += [
                ('--- CYCLE (option) ---', ''),
                ('Cycles / h', round(_res['cycles_par_heure'], 3)),
                ('Cycles / jour', round(_res['cycles_par_jour'], 1)),
                ('Duree balayage (min)', round(_res['duree_balayage_min'], 1)),
                ('Perte balayages (kWh/j)', round(_res['perte_balayages_kWh_j'], 1)),
                ('Perte refroidissement (kWh/j)',
                 round(_res['perte_refroidissement_kWh_j'], 1)),
                ('Pertes cycle totales (kWh/j)',
                 round(_res['perte_balayages_kWh_j']
                       + _res['perte_refroidissement_kWh_j'], 1)),
                ('Rendement corrige cycle (%)',
                 round(_res['rendement_corrige'] * 100, 3)),
            ]

        rows += _fumees.publier_analyse(self, fumees_seches, ea, CO, sum(f * T for f, T in self._air_streams()), useful_heat,
                                        useful_heat, fuel_flow * LHV_ar / 3600.0, fuel_flow * HHV_ar / 3600.0)

        self.df = pd.DataFrame(rows, columns=['Parameter', 'Value']).set_index('Parameter')

        # --- Populate flue gas outlet port (CO2, H2O, N2, O2, Ar ; traces SO2/HCl/HF exclues) ---
        main = {sp: fg_after[sp] for sp in ('CO2', 'H2O', 'N2', 'O2', 'Ar')}
        s = sum(main.values())
        self.FG_Outlet.set_composition({sp: v / s for sp, v in main.items()})
        self.FG_Outlet.T = self.T_fg + 273.15
        self.FG_Outlet.P = self.P_atm
        self.FG_Outlet.F_Nm3h = self.fg_flow_after_condensation_Nm3h
        self.FG_Outlet.F = None
        self.FG_Outlet.calculate_properties(T_ref_C=self.T_ref)

        return self.df

    # ------------------------------------------------------------------ #
    def plot(self, basis='HHV', ax=None, show=True):
        """Bilan energetique en barres (entrees, pertes, chaleur utile).

        basis : 'HHV'/'PCS' (defaut) ou 'LHV'/'PCI'. Renvoie (fig, ax).
        """
        if self.df is None:
            self.calculate()
        try:
            import matplotlib.pyplot as plt
        except ImportError as exc:
            raise ImportError("matplotlib est requis pour boiler.plot(). Installez-le avec: pip install matplotlib") from exc

        basis_u = {'PCS': 'HHV', 'PCI': 'LHV'}.get(str(basis).upper(), str(basis).upper())
        if basis_u not in ('LHV', 'HHV'):
            raise ValueError("basis must be 'HHV'/'PCS' or 'LHV'/'PCI'")
        flue = self.flue_gas_loss_HHV if basis_u == 'HHV' else self.flue_gas_loss
        labels = ['Entrée ' + ('PCS' if basis_u == 'HHV' else 'PCI'), 'Pertes fumées', 'Perte CO',
                  'Pertes cendres', 'Perte paroi', 'Perte condensat', 'Chaleur utile']
        values = [self.Q_in_HHV if basis_u == 'HHV' else self.Q_in_LHV, flue, self.CO_loss,
                  self.ash_loss, self.radiation_loss, self.condensate_loss, self.useful_heat_HHV]
        if ax is None:
            fig, ax = plt.subplots(figsize=(10, 5))
        else:
            fig = ax.figure
        colors = ['#4d7c0f'] + ['#b45309'] * 5 + ['#1d4ed8']
        ax.bar(labels, values, color=colors)
        for i, v in enumerate(values):
            ax.text(i, v, f'{v:,.0f}'.replace(',', ' '), ha='center', va='bottom', fontsize=8)
        eff = self.efficiency_HHV if basis_u == 'HHV' else self.efficiency_LHV
        ax.set_ylabel('kW')
        ax.set_title(f'Chaudière combustible solide — rendement {basis_u} {eff * 100:.2f} %')
        ax.tick_params(axis='x', rotation=20)
        fig.tight_layout()
        if show:
            plt.show()
        return fig, ax
