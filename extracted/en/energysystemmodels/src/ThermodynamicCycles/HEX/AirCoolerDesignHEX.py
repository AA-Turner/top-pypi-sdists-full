from ThermodynamicCycles.FluidPort.FluidPort import FluidPort
from CoolProp.CoolProp import PropsSI
import pandas as pd

from ThermodynamicCycles.HEX.stream_table import completer, lignes_courant
from datetime import datetime
from scipy.optimize import brentq

import math
from ThermodynamicCycles.results_frame import stamp
from ThermodynamicCycles.recalcul import oublier, publier


#: SOURCE des barèmes (retrouvée le 28/09/2026, lue dans le PDF détenu) :
#: R. Feidt, « Réfrigérants atmosphériques -- Aéroréfrigérants directs secs »,
#: Techniques de l'Ingénieur BE 8 940 v1 (2010), §3.3 « Principe de
#: dimensionnement thermique d'un aéroréfrigérant à contre-courant global »,
#: pp. BE 8 940-14 à -16 ; fichier : Bibliographie/600_Génie des procédés &
#: chimie industrielle/600.11_Techniques de l'ingénieur (collection)/
#: [2010] FEIDT - Refrigerants atmospheriques - Aerorefrigerants directs secs - Article - FR.pdf (PDF p. 15-17).
#: Toute la méthode du module en vient : géométrie de la baie de référence
#: (tableau 3), R1/R2/R3 (éq. 8 à 20), ventilation (éq. 22 à 27).
#: Clé du registre : ``feidt_2010_be8940`` (inscrite le 02/12/2026).
SOURCE_BAREMES = ("Feidt R., Techniques de l'Ingénieur BE 8 940 v1 (2010), "
                  "§3.3, tableaux 4, 5 et 6, pp. BE 8 940-14/-15")

#: Vitesse d'air faciale conseillée (m/s) selon le nombre de rangs :
#: Feidt, BE 8 940, tableau 6 (4 : 3,55 ; 5 : 3,1 ; 6 : 2,75 ; 7 : 2,50).
#: La source la donne « dans les conditions standards (20 °C, 1 atm) » pour
#: une pression statique d'environ 150 Pa (§3.3.6). Pas de valeur à 3 rangs.
VITESSE_AIR_PAR_RANGS = {4: 3.55, 5: 3.1, 6: 2.75, 7: 2.5}

#: Coefficient global U (W/m².K), réfrigérants de liquide : Feidt, BE 8 940,
#: tableau 4 -- plages eau 800/900, hydrocarbure léger 460/620, gasoil léger
#: 340/460. Le module retient le MILIEU de chaque plage (l'exemple §3.3.10 de
#: la source retient 540 pour un hydrocarbure léger). `U` peut être imposé.
U_PAR_FLUIDE = {"water": 850, "hydrocarbure leger": 540, "Gasoil leger": 400}

#: Borne haute de la méthode : « au-delà de 140 K ou de 7 rangs, consulter le
#: fabricant » (Feidt, BE 8 940, §3.3.4, remarque sous le tableau 5).
ECART_MAX_METHODE = 140.0


#: Arrondi de l'écart Ti_fluid - Ti_air avant la règle des rangs (bruit
#: numérique de l'aller-retour CoolProp, voir nombre_de_rangs).
DECIMALES_ECART = 6


def nombre_de_rangs(ecart):
    """Nombre de rangs selon l'écart Ti_fluid - Ti_air (K) : Feidt, BE 8 940,
    tableau 5 (« nombre de rangs maximal conseillé » : minimum 10 K ->
    minimum 3 rangs ; < 50 K -> 4 ; < 90 K -> 6 ; < 140 K -> 7). Aux bornes
    exactes (50, 90 K), le module retient la classe inférieure (<=) ; la
    source imprime « < » sans trancher le cas d'égalité. Au-delà de 140 K :
    ValueError (la source renvoie au fabricant ; avant le 28/09/2026 le
    module rendait 7 rangs). Corrige aussi la cascade d'origine, dont le
    `else` mal accroché ramenait tout à 3 rangs hors de ]90 ; 140].

    Corrigé le 28/09/2026 : l'écart est relu sur les ports (T -> h -> T par
    CoolProp) et porte un bruit d'aller-retour (eau 80 °C / air 30 °C donnait
    50,00000000002251 K, donc 6 rangs au lieu de 4). Il est arrondi à
    ``DECIMALES_ECART`` décimales (1e-6 K, tolérance NUMÉRIQUE, sans portée
    physique) avant d'être comparé aux bornes."""
    ecart = round(float(ecart), DECIMALES_ECART)
    if ecart <= 0:
        raise ValueError("AirCoolerDesignHEX : Ti_fluid (%r K d'écart) doit "
                         "dépasser Ti_air." % (ecart,))
    if ecart <= 10:
        return 3
    if ecart <= 50:
        return 4
    if ecart <= 90:
        return 6
    if ecart <= ECART_MAX_METHODE:
        return 7
    raise ValueError(
        "AirCoolerDesignHEX : écart Ti_fluid - Ti_air = %.2f K > %.0f K, hors "
        "de la méthode (Feidt, BE 8 940, §3.3.4 : « au-delà de 140 K ou de "
        "7 rangs, consulter le fabricant »). Imposer nb_rangs pour forcer."
        % (ecart, ECART_MAX_METHODE))


def resoudre_R2(R1, R3):
    """Racine R2 de  R1 = ln((1 - R2) / (1 - R3)) / (R3 / R2 - 1)  dans
    ]0 ; 1[. Aucune racine : ValueError (jamais une valeur retombée)."""
    if not 0 < R3 < 1:
        raise ValueError("AirCoolerDesignHEX : R3 = %r hors de ]0 ; 1[ "
                         "(To_fluid doit être entre Ti_air et Ti_fluid)."
                         % (R3,))

    def f(R2):
        if abs(R2 - R3) < 1e-12:          # limite finie : R1 = 1 / (1 - R3)
            return R1 - 1 / (1 - R3)
        return R1 - math.log((1 - R2) / (1 - R3)) / (R3 / R2 - 1)

    bas, haut = 1e-9, 1 - 1e-9
    if f(bas) * f(haut) > 0:
        raise ValueError("AirCoolerDesignHEX : aucune racine R2 dans ]0 ; 1[ "
                         "pour R1 = %.4g, R3 = %.4g : géométrie ou débit d'air "
                         "incompatibles avec l'échange demandé." % (R1, R3))
    return brentq(f, bas, haut, xtol=1e-12)


class Object:
    """Aéroréfrigérant sec : dimensionnement des baies (Feidt, BE 8 940, §3.3).

    OPTIONS (02/12/2026, défaut None) pour rejouer les DONNÉES d'une source :
    ``Cp_fluid_override``, ``Cp_air_override``, ``rho_air_override`` (sinon
    propriétés CoolProp des ports, à la température d'entrée).

    VENTILATION (VB68, 23/12/2026) : ``airflow_reference_degC`` est la
    température de référence du débit d'air par ventilateur. Défaut 20 °C,
    conditions standard de la source (éq. 23, tirage forcé). ``None`` rend
    l'ancien calcul (référence ``TminAmb``), où l'hiver est compté DEUX fois :
    dans le débit, puis dans la puissance (éq. 27) ; sur l'exemple 99,7 m³/s
    au lieu de 94,6. Résultats :
    * ``P_vent_design_W`` : puissance moteur d'un ventilateur à t1 (éq. 25-26) ;
    * ``P_vent_winter_W`` : la même à ``TminAmb`` (éq. 27) ;
    * ``P_elec_design_W`` : ``P_vent_design_W`` pour tous les ventilateurs ;
    * ``P_vent``, ``P_elec`` : TAILLE des moteurs, ``P_vent_winter_W`` arrondie
      aux 5 kW supérieurs. Ce n'est pas une consommation.

    ÉCART À LA SOURCE, DOCUMENTÉ, CONSERVÉ PAR DÉFAUT : Feidt évalue ρ et cp de
    l'air à 20 °C, 1 atm (éq. 16-17) ; le modèle les lit sur le port d'entrée
    (à t1). Imposer ``rho_air_override`` et ``Cp_air_override`` pour suivre
    la source.

    VALIDATION (test/ThermodynamicCycles/HEX/test_aerorefrigerant_feidt.py, 2026-12-02)
    ---------------------------------------------------------------------------------
    Feidt, Techniques de l'Ingénieur BE 8 940 (2010), §3.3.10, tableaux 7 et 8,
    pp. BE 8 940-16/-17 (hydrocarbure léger 180 kg/s, 165 -> 95 °C, air 25 °C,
    U 540, 5 rangs, tubes 10 m) avec les données de la source (options) :
    Q 29 005 200 W (exact), R1 0,9066 (0,906), R2 0,4678 (0,468), t2 90,5 °C,
    q 14 631 783 W (exact), Nb 1,98 -> 2 baies, 120 m² au sol, 750 m² nus,
    15 377 m² ailetés (15 375 : la source arrondit Stn à 375), ventilateur
    94,6 m³/s, 4 moteurs de 30 kW, 940 tubes. Avant arrondi (p. 17,
    test/Reference/test_vb68_76_77_79_corrections.py) : 24 894,7 W pour
    24 895 à t1 ; 26 684,8 W pour 26 685 à 5 °C.
    """
    INTERFACE = {'exemple_entrees': [{'fluide': 'air', 'debit_kg_s': 20, 't_c': 25, 'p_bar': 1.01325}, {'fluide': 'water', 'debit_kg_s': 2, 't_c': 120, 'p_bar': 5}], 'titre': 'Aéroréfrigérant (dimensionnement)', 'entrees': ['Air_Inlet', 'Fluid_Inlet'], 'sorties': ['Air_Outlet', 'Fluid_Outlet'], 'parametres': [{'k': 'Ti_fluid', 'l': "Température d'entrée du fluide de procédé", 'u': '°C', 'defaut': 165}, {'k': 'To_fluid', 'l': 'Température de sortie du fluide de procédé', 'u': '°C', 'defaut': 80}, {'k': 'Ti_air', 'l': "Température d'entrée de l'air ambiant", 'u': '°C', 'defaut': 25}, {'k': 'TminAmb', 'l': 'Température ambiante minimale', 'u': '°C', 'defaut': 5}, {'k': 'airflow_reference_degC', 'l': "Température de référence du débit d'air par ventilateur", 'u': '°C', 'defaut': 20}, {'k': 'largeur_baie', 'l': 'Largeur de baie', 'u': 'm', 'defaut': 6}, {'k': 'L_tube_max', 'l': 'Longueur de tube maximale', 'u': 'm', 'defaut': 18}, {'k': 'diametre_ext_tube', 'l': 'Diamètre extérieur des tubes', 'u': 'mm', 'defaut': 25.4}, {'k': 'nb_faisceaux', 'l': 'Nombre de faisceaux', 'u': '-', 'defaut': 2}, {'k': 'rendement_statique_ventilateur', 'l': 'Rendement statique du ventilateur', 'u': '-', 'defaut': 0.6}, {'k': 'Pression_statique_ventilateur', 'l': 'Pression statique du ventilateur', 'u': 'Pa', 'defaut': 150}], 'choix': [{'k': 'fluid', 'l': 'Fluide de procédé', 'options': ['water', 'hydrocarbure leger', 'Gasoil leger'], 'defaut': 'water'}], 'resultats': [{'k': 'Qth', 'l': 'Puissance échangée', 'u': 'W'}, {'k': 'To_air', 'l': "Température de sortie de l'air", 'u': '°C'}, {'k': 'UA', 'l': 'Conductance UA', 'u': 'W/K'}, {'k': 'DTLM', 'l': 'Écart de température logarithmique moyen', 'u': 'K'}, {'k': 'nb_baie', 'l': 'Nombre de baies', 'u': '-'}, {'k': 'nb_tube', 'l': 'Nombre de tubes', 'u': '-'}, {'k': 'P_elec', 'l': 'Puissance électrique des ventilateurs', 'u': 'W'}, {'k': 'P_elec_design_W', 'l': 'Puissance des ventilateurs avant arrondi', 'u': 'W'}, {'k': 'P_vent_winter_W', 'l': "Puissance d'un ventilateur à la température ambiante minimale", 'u': 'W'}]}

    def __init__(self):
        self.Timestamp = None

        # Aucune pression préchargée : un port préchargé ne reçoit pas celle
        # de la source par Fluid_connect (eau à 165 °C lue à 1 atm = vapeur).
        self.Air_Inlet = FluidPort(fluid='air', F=15 / 3.6)
        self.Air_Outlet = FluidPort(fluid='air', F=15 / 3.6)
        self.Fluid_Inlet = FluidPort(fluid='water')
        self.Fluid_Outlet = FluidPort(fluid='water')

        #########parametre de design
        self.fluid = "water"  # "hydrocarbure leger" , "water"
        self.Ti_fluid = 165  # Temperature d'entree du fluide de procede
        self.To_fluid = None  # Temperature de sortie Fluide de Procede
        self.Cp_fluid = None  # Capacite thermique massique J/ Kg K
        self.F_fluid = None  # debit du fluide procede
        self.Ti_air = 25  # temperature d'entree de l'air ambiant
        self.rho_air = None  # 1.201
        self.Cp_air = None
        self.TminAmb = 5  # temperature minimale ambiante

        self.largeur_baie = 6  # Largeur (m)
        self.L_tube = 10
        self.L_tube_max = 18  # Tube Longueur max (m)

        self.U = None
        self.DTLM = None
        self.UA = None

        ###################geometrie de reference
        self.L_tube = 3
        self.diametre_ext_tube = 25.4  # Diametre exterieur (mm)
        self.rapport_ailetage = 20.5  # Rapport d'ailetage (m2 ailete/m2 nu)
        self.pas_triangulaire = 63.5  # Baie pas triangulaire (mm)

        self.nb_faisceaux = 2  # Nombre de faisceau

        self.rendement_statique_ventilateur = 0.6  # Rendement statique
        self.Pression_statique_ventilateur = 150  # Pression statique
        self.rendement_transmission_ventilateur = 0.95  # Rendement de trasmission

        # result
        self.Qth_fluid = None
        self.nb_rangs = None
        self.Ntr = None  # nombre de tube par rang
        self.Ntf = None  # nombre de tube par faisceau
        self.Sf = None  # Surface faciale Sf m2
        self.Stn = None  # Surface de tube Nus
        self.surface_ailetee = None  # Surface Ailetee
        self.V_air = None  # m/s
        self.Qth_air = None

        self.nb_baie_design = None
        self.S_sol_design = None
        self.Stn_design = None
        self.surface_ailetee_design = None
        self.dmin_vent = None
        self.d_vent = None

        # Nombres Adim
        self.R1 = None
        self.R2 = None
        self.R3 = None

        # Determination de la ventilation
        self.nb_vent_baie = 2
        # Options (02/12/2026, defaut None = comportement inchange) : rejouer
        # les DONNEES de la source au lieu des proprietes CoolProp des ports.
        self.Cp_fluid_override = None   # J/kg.K (Feidt, tableau 7 : 2 302)
        self.Cp_air_override = None     # J/kg.K a 20 C (Feidt, eq. 17 : 1 000)
        self.rho_air_override = None    # kg/m3 a 20 C, 1 atm (Feidt : 1,201)
        # Temperature de reference du debit d'air par ventilateur : 20 C,
        # conditions standard (Feidt, eq. 23). None : TminAmb (defaut
        # historique jusqu'au 23/12/2026, hiver compte deux fois).
        self.airflow_reference_degC = 20.0
        self.P_vent_design_W = None
        self.P_vent_winter_W = None
        self.P_elec_design_W = None
        self.S_vent = None

        self.F_vent_m3h = None
        self.F_air_m3h = None

        # Nombre de rangs : None = déduit de l'écart Ti_fluid - Ti_air dans
        # calculate() (nombre_de_rangs) ; une valeur posée par l'appelant est
        # respectée.
        self.nb_rangs = None
        self._nb_rangs_deduit = False

        self.df = pd.DataFrame()

    def calculate(self):

        stamp(self)
        if self.To_fluid is None:
            raise ValueError("AirCoolerDesignHEX : To_fluid (°C), température "
                             "de sortie du fluide procédé, est requise.")
        self.Ti_fluid = self.Fluid_Inlet.T - 273.15
        self.Cp_fluid = self.Fluid_Inlet.cp
        self.F_fluid = self.Fluid_Inlet.F
        self.fluid = self.Fluid_Inlet.fluid
        oublier(self)           # U et d_vent deduits au tour precedent (VB61)

        self.Ti_air = self.Air_Inlet.T - 273.15
        self.Cp_air = self.Air_Inlet.cp
        self.rho_air = self.Air_Inlet.rho
        if self.Cp_fluid_override is not None:
            self.Cp_fluid = float(self.Cp_fluid_override)
        if self.Cp_air_override is not None:
            self.Cp_air = float(self.Cp_air_override)
        if self.rho_air_override is not None:
            self.rho_air = float(self.rho_air_override)

        if self.nb_rangs is None or self._nb_rangs_deduit:
            self.nb_rangs = nombre_de_rangs(self.Ti_fluid - self.Ti_air)
            self._nb_rangs_deduit = True

        # Determination de la quantite de chaleur a evacuer:
        self.Qth_fluid = self.F_fluid * self.Cp_fluid * (self.Ti_fluid - self.To_fluid)

        # Determination du coefficient de transmission thermique globale
        # (Feidt, BE 8 940, tableau 4 -- milieu de plage, voir U_PAR_FLUIDE)
        if self.U is None:
            if self.fluid not in U_PAR_FLUIDE:
                raise ValueError(
                    "AirCoolerDesignHEX : aucun U tabulé pour le fluide %r "
                    "(tableau 4 porté : %s). Imposer U (W/m².K)."
                    % (self.fluid, sorted(U_PAR_FLUIDE)))
            publier(self, 'U', U_PAR_FLUIDE[self.fluid])

        # Determination de la geometrie de la baie

        # le nombre de tubes par rang
        self.Ntr = int((self.largeur_baie) / 2 / (self.pas_triangulaire * 10 ** (-3)))

        self.Ntf = self.nb_rangs * self.Ntr

        if self.L_tube >= self.L_tube_max:
            self.L_tube = self.L_tube_max

        self.Sf = self.largeur_baie * self.L_tube

        self.Stn = round(self.Ntf * math.pi * self.diametre_ext_tube * 10 ** (-3) * self.L_tube * self.nb_faisceaux, 2)
        self.surface_ailetee = self.Stn * self.rapport_ailetage

        if self.nb_rangs not in VITESSE_AIR_PAR_RANGS:
            raise ValueError(
                "AirCoolerDesignHEX : aucune vitesse d'air frontale pour "
                "nb_rangs = %r (barème du module : %s rangs). Imposer "
                "nb_rangs parmi ces valeurs." % (
                    self.nb_rangs, sorted(VITESSE_AIR_PAR_RANGS)))
        self.V_air = VITESSE_AIR_PAR_RANGS[self.nb_rangs]

        self.R3 = (self.Ti_fluid - self.To_fluid) / (self.Ti_fluid - self.Ti_air)
        self.R1 = (self.U * self.Stn) / (self.V_air * self.Sf * self.rho_air * self.Cp_air)
        # R2 (échauffement relatif de l'air) : racine dans ]0 ; 1[, domaine du
        # logarithme. fsolve non borné en sortait (math domain error) et, sous
        # NumPy >= 2, passait un tableau à math.log (TypeError).
        self.R2 = resoudre_R2(self.R1, self.R3)

        # calcul de self.To_air
        self.To_air = round(self.Ti_air + self.R2 * (self.Ti_fluid - self.Ti_air), 1)
        self.DTLM = ((self.Ti_fluid - self.To_air) - (self.To_fluid - self.Ti_air)) / math.log((self.Ti_fluid - self.To_air) / (self.To_fluid - self.Ti_air))

        self.Qth_air = self.V_air * self.Sf * self.rho_air * self.Cp_air * (self.To_air - self.Ti_air)

        self.nb_baie = self.Qth_fluid / self.Qth_air
        # Entier SUPÉRIEUR : une baie de moins ne couvre pas la charge
        # (round() rendait 0 baie pour nb_baie < 0,5).
        self.nb_baie_design = max(1, math.ceil(self.nb_baie))
        self.S_sol_design = self.nb_baie_design * self.largeur_baie * self.L_tube
        self.Stn_design = self.nb_baie_design * self.Stn
        self.surface_ailetee_design = self.nb_baie_design * self.surface_ailetee
        self.UA = self.Qth_fluid / self.DTLM
        self.Qth = self.UA * self.DTLM

        # design

        self.dmin_vent = (4 * 0.4 * self.Sf / math.pi / self.nb_vent_baie) ** (0.5)
        if self.d_vent is None or self.d_vent <= self.dmin_vent:
            publier(self, 'd_vent', self.dmin_vent)

        t_ref = self.TminAmb if self.airflow_reference_degC is None else self.airflow_reference_degC
        self.F_vent_m3s = round(self.V_air * self.Sf * (273.15 + self.Ti_air) / ((273.15 + t_ref) * self.nb_vent_baie), 1)
        self.F_vent_m3h = self.F_vent_m3s * 3600

        # éq. 25-26 (à t1), puis éq. 27 (à TminAmb), avant arrondi
        self.P_vent_design_W = self.F_vent_m3h / 3600 * self.Pression_statique_ventilateur / (self.rendement_statique_ventilateur * self.rendement_transmission_ventilateur)
        self.P_vent_winter_W = self.P_vent_design_W * (273.15 + self.Ti_air) / (273.15 + self.TminAmb)
        # taille du moteur : pas de 5 kW
        self.P_vent = math.ceil(self.P_vent_winter_W / 5000) * 5000

        self.nb_vent = self.nb_vent_baie * self.nb_baie_design
        self.F_air_m3h = self.nb_vent * self.F_vent_m3h
        self.nb_tube = self.Ntf * self.nb_vent
        self.P_elec = self.P_vent * self.nb_vent
        self.P_elec_design_W = self.P_vent_design_W * self.nb_vent

        self.Fluid_Outlet.T = self.To_fluid + 273.15
        self.Fluid_Outlet.F = self.Fluid_Inlet.F
        self.Fluid_Outlet.P = self.Fluid_Inlet.P
        self.Fluid_Outlet.calculate_properties()

        self.Air_Outlet.T = self.To_air + 273.15
        # débit d'air réellement soufflé par l'ensemble des baies
        self.Air_Outlet.F = self.rho_air * self.V_air * self.Sf * self.nb_baie_design
        self.Air_Outlet.P = self.Air_Inlet.P - self.Pression_statique_ventilateur
        self.Air_Outlet.calculate_properties()

        self.df = pd.DataFrame(
            {'DTLM_HEX': [
                self.Timestamp, self.Qth_fluid / 1000, self.U, self.nb_rangs, self.Ntr, self.Ntf, self.Sf,
                self.Stn, self.surface_ailetee, self.V_air, self.To_air, self.Qth_air / 1000, self.nb_baie,
                self.nb_baie_design, self.S_sol_design, self.Stn_design, self.surface_ailetee_design,
                self.dmin_vent, self.d_vent, self.F_vent_m3h, self.F_vent_m3s,
                self.P_vent / 1000, self.F_air_m3h, self.nb_tube, self.P_elec / 1000, self.nb_vent,
                self.P_vent_design_W / 1000, self.P_vent_winter_W / 1000, self.P_elec_design_W / 1000
            ]},
            index=[
                'Timestamp', 'quantite de chaleur a evacuer : Qth_fluid (kW)',
                'coefficient de transmission thermique globale :U ((W/m2-K))', 'self.nb_rangs',
                'nb tubes par rangee', 'nb tubes par faisceaux', 'Surface faciale Sf',
                'Surface des tubes nus Stn', 'self.surface_ailetee', 'self.V_air', 'self.To_air',
                'Qth_air(kW)', 'self.nb_baie', 'self.nb_baie_design', "Surface au sol de l'equipement",
                "Surface d'echange nue (m2)", "Surface Ailete totale", "diametre min d'un ventilateur",
                "diametre d'un ventilateur retenu", "self.F_vent_m3h", "self.F_vent_m3s", "P_vent (kW)",
                "self.F_air_m3h", "self.nb_tube", 'P_elec (kW)', 'self.nb_vent',
                'P_vent_design (kW)', 'P_vent_winter (kW)', 'P_elec_design (kW)'
            ]
        )
        self.df = completer(
            self.df,
            lignes_courant("fluide", self.Fluid_Inlet, self.Fluid_Outlet, self.Qth_fluid, T_entree=self.Ti_fluid,
                           T_sortie=self.To_fluid),
            # air : débit des baies retenues, donc plus que la charge quand le nombre de baies est arrondi
            lignes_courant("air", self.Air_Inlet, self.Air_Outlet, None, self.Air_Outlet.F * self.Cp_air,
                           T_entree=self.Ti_air, T_sortie=self.To_air),
            {"UA (W/K)": self.UA, "DTLM (K)": self.DTLM})


# Alias canonique : aerorefrigerant (air cooler) de dimensionnement.
AirCoolerDesignHEX = Object

# Alias de compatibilite historique/typo.
AirCollerDesignHEX = Object
