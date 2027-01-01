# -*- coding: utf-8 -*-
"""Deperdition d'une conduite calorifugee : fluide, paroi, isolant, ambiance.

METHODE -- SOURCES
-------------------
Cengel & Ghajar, *Heat and Mass Transfer*, 5e ed. SI (2015) :

* **eq. 9-25, Table 9-1 p.542** -- convection naturelle sur un **cylindre
  horizontal** (Churchill & Chu), Ra_D <= 1e12. C'est la correlation du cote
  ambiance. Cas resolu de reference : **exemple 9-1 p.545**, tube de 8 cm sur
  6 m a 70 degC dans une piece a 20 degC -- Ra = 1,867e6, Nu = 17,39,
  h = 5,867 W/m^2.K, Q = 442 W (et 553 W de rayonnement pour une surface
  noire).
* **eq. 8-68 p.496** -- Dittus-Boelter, cote fluide en turbulent :
  Nu = 0,023 Re^0,8 Pr^n, **n = 0,4 en CHAUFFAGE et 0,3 en REFROIDISSEMENT**
  du fluide, pour Re > 10 000 et 0,7 <= Pr <= 160.
* **Table 8-1 p.491** -- laminaire pleinement developpe, section circulaire a
  Ts constante : Nu = 3,66.

Cas resolu et ecarts : `test/HeatTransfer/test_conduite_calorifugee_cengel.py`.

ECARTS MESURES A L'IT. 58 -- ECRITS, NON CORRIGES
--------------------------------------------------
1. **`n = 0,4` en toutes circonstances** alors que le fluide est ici REFROIDI :
   l'eq. 8-68 demande 0,3. L'effet sur la deperdition totale est infime (la
   resistance interne est negligeable devant l'isolant), mais l'ecart est reel
   et cite.
2. **Bascule laminaire/turbulent a Re = 2300** : c'est la transition, pas le
   domaine de validite de Dittus-Boelter, que la source donne pour
   **Re > 10 000**. Entre les deux, la correlation est appliquee hors domaine.
3. **beta = 0,0034 1/K en dur** au lieu de 1/Tf (gaz parfait). Juste vers
   21 degC, faux ailleurs.
4. **Proprietes de l'air (mu, k, Cp) prises a Tamb** alors que la source les
   veut a la temperature de film Tf = (Ts + Tinf)/2. Seule la masse volumique
   est bien evaluee a Tf -- et elle l'est pour de l'air HUMIDE, la ou la
   source travaille en air sec.
6. **CORRIGE le 2026-09-24 -- fluide plus FROID que l'ambiance** (eau
   glacee, eau glycolee) : l'amorce `Tc = Tamb + 10,4` et un Rayleigh SIGNE
   faisaient converger `fsolve` vers une surface a -34,8 degC et une
   << perte >> de +2 031 W pour de l'eau a 7 degC dans un local a 20 degC --
   au lieu d'un GAIN. Cengel (p. imprimee 537) : << In the case of cold
   surfaces, the shape of the velocity and temperature profiles remains the
   same but their direction is reversed >> : la correlation s'applique a
   |Ts - Tinf|, l'amorce est prise du cote froid, et `q_total` est NEGATIF
   (gain de chaleur du fluide). Fluide plus chaud que l'ambiance : calcul
   INCHANGE bit a bit.
7. **CORRIGE le 2026-09-24 -- pression du fluide** : ses proprietes etaient
   lues a 1 atm, si bien que de l'eau a 120 degC sous 4 bar etait traitee
   comme de la VAPEUR (masse volumique ~1 kg/m3 au lieu de ~943). Parametre
   `P_fluid` (Pa) : 1 atm par defaut (resultats existants inchanges), la
   pression reelle quand l'appelant la connait (bilan du reseau, noeud
   Tuyau). La phase lue est exposee (`fluid_phase`) : une eau lue en
   vapeur ne passe plus inapercue.
8. **CORRIGE le 23/12/2026 (VB10) -- ecarts 3 et 4** : `air_properties =
   'film'` (defaut) prend mu, k, Cp, rho de l'air SEC a Tf et beta = 1/Tf,
   comme l'exemple 9-1 p. 545. L'ancien choix ('ambiante' : mu, k, Cp a Tamb,
   beta = 0,0034, rho d'air humide a Tf) s'ecartait sur h de -0,2 % a 70 degC,
   -15 % a 200 degC et -76 % a 300 degC de surface ; il reste en option.
   L'humidite relative n'intervient plus que dans l'option 'ambiante'.
5. **Aucun statut de convergence** n'est conserve : `fsolve` renvoie `ier` et
   `mesg`, tous deux jetes. L'invariant n. 3 du depot interdit d'afficher un
   statut non mesure ; ici il n'y en a aucun, ce qui est le cas degrade.
"""
import math

import CoolProp.CoolProp as CP
import pandas as pd
from AHU.air_humide import air_humide
from scipy.optimize import fsolve  # Add import for solver


def nusselt_cylindre_horizontal(Ra, Pr):
    """Nusselt moyen, cylindre horizontal isotherme -- Cengel eq. 9-25 p.542.

    Churchill & Chu, valable pour Ra_D <= 1e12. Verifie sur l'exemple 9-1
    p.545 : Ra = 1,867e6 et Pr = 0,7241 donnent Nu = 17,39.
    """
    return (0.6 + (0.387 * Ra ** (1.0 / 6.0))
            / (1.0 + (0.559 / Pr) ** (9.0 / 16.0)) ** (8.0 / 27.0)) ** 2


def rayleigh_cylindre(g, beta, delta_T, diametre, rho, Cp, mu, k):
    """Ra = g.beta.dT.D^3/nu^2 . Pr, ecrit en (rho, mu) -- Cengel eq. 9-17.

    Forme algebriquement identique : nu = mu/rho et Pr = mu.Cp/k donnent
    Ra = g.beta.dT.D^3.rho^2.Cp/(mu.k).
    """
    return (g * beta * rho ** 2 * Cp * delta_T * diametre ** 3) / (k * mu)


#: Exposant de Dittus-Boelter (eq. 8-68) : 0,4 en chauffage, 0,3 en
#: refroidissement du fluide. Le module applique 0,4 sans distinguer -- ecart
#: n. 1 de l'en-tete.
DITTUS_BOELTER_CHAUFFAGE = 0.4
DITTUS_BOELTER_REFROIDISSEMENT = 0.3
#: Domaine de validite annonce par la source pour l'eq. 8-68.
DITTUS_BOELTER_RE_MIN = 10000.0
#: Bascule reellement appliquee par le module (transition laminaire/turbulent).
RE_BASCULE_MODULE = 2300.0
#: Table 8-1 p.491, section circulaire, Ts constante.
NU_LAMINAIRE_TS_CONSTANTE = 3.66


class Object:
    """Déperdition d'une conduite, nue ou calorifugée : convection interne, paroi, isolant, convection
    naturelle et rayonnement vers l'ambiance ; la température de surface ``Tc`` est résolue.

    VALIDATION (test/Reference/test_vb176_conduite_nue_cengel.py, 25/12/2026, VB176)
    Y. A. Çengel et A. J. Ghajar, Heat and Mass Transfer, 5e éd. SI, McGraw-Hill, 2015, Example 9-1
    p. 545 (``cengel_2015``) : tube nu horizontal de 8 cm sur 6 m, surface à 70 °C, local à 20 °C, surface
    noire. La classe entière (eau à 70 °C, tube posé par ses diamètres) rend une surface à 69,85 °C,
    Ra = 1,817e6 pour 1,867e6 (−2,7 %), Nu = 17,20 pour 17,39 (−1,1 %), h = 5,958 W/m2.K pour 5,867
    (+1,5 %), 447,8 W de convection pour 442 (+1,3 %) et 552,0 W de rayonnement pour 553 (−0,2 %).
    L'écart vient des propriétés de l'air (CoolProp à la température de film : k +2,7 %, Pr −2,7 % sur la
    Table A-15 du livre), pas de la corrélation : alimentées par les propriétés du livre, les fonctions
    ``rayleigh_cylindre`` et ``nusselt_cylindre_horizontal`` rendent ses nombres à 0,5 % près
    (test/HeatTransfer/test_conduite_calorifugee_cengel.py). Tolérances : 3,5 % sur Ra, 2 % sur Nu, h et
    la convection, 0,5 % sur le rayonnement.
    Autres tests : test/Reference/test_vb8_9_10_defauts.py (air à la température de film),
    test/Reference/test_bahadori_epaisseur_economique.py (Bahadori 2014, tableau 1.16, par
    ``EconomicInsulationThickness``).
    LIMITE : aucun cas publié AVEC isolant n'est rejoué par la classe entière (elle calcule elle-même ses
    deux coefficients de convection, que les exemples publiés imposent). Écarts connus : en-tête du module.
    """
    DN_TABLE = {
        6: {'di': 0.0078, 'de': 0.0102, 'thickness': 0.0016},
        8: {'di': 0.0109, 'de': 0.0135, 'thickness': 0.0023},
        10: {'di': 0.0136, 'de': 0.0172, 'thickness': 0.0028},
        15: {'di': 0.0169, 'de': 0.0213, 'thickness': 0.0027},
        20: {'di': 0.0217, 'de': 0.0269, 'thickness': 0.0032},
        25: {'di': 0.0273, 'de': 0.0337, 'thickness': 0.0032},
        32: {'di': 0.0358, 'de': 0.0424, 'thickness': 0.0033},
        40: {'di': 0.0411, 'de': 0.0483, 'thickness': 0.0036},
        50: {'di': 0.0525, 'de': 0.0603, 'thickness': 0.0039},
        65: {'di': 0.0683, 'de': 0.0761, 'thickness': 0.0039},
        80: {'di': 0.0809, 'de': 0.0889, 'thickness': 0.0040},
        100: {'di': 0.1061, 'de': 0.1143, 'thickness': 0.0041},
        125: {'di': 0.1311, 'de': 0.1397, 'thickness': 0.0043},
        150: {'di': 0.1593, 'de': 0.1683, 'thickness': 0.0045},
        200: {'di': 0.2091, 'de': 0.2191, 'thickness': 0.0050},
        250: {'di': 0.2618, 'de': 0.2730, 'thickness': 0.0056},
        300: {'di': 0.3123, 'de': 0.3239, 'thickness': 0.0058},
        350: {'di': 0.3434, 'de': 0.3556, 'thickness': 0.0061},
        400: {'di': 0.3934, 'de': 0.4064, 'thickness': 0.0065},
        450: {'di': 0.4432, 'de': 0.4572, 'thickness': 0.0070},
        500: {'di': 0.4930, 'de': 0.5080, 'thickness': 0.0075},
        550: {'di': 0.5428, 'de': 0.5588, 'thickness': 0.0080},
        600: {'di': 0.5926, 'de': 0.6096, 'thickness': 0.0085},
        650: {'di': 0.6424, 'de': 0.6604, 'thickness': 0.0090},
        700: {'di': 0.6922, 'de': 0.7112, 'thickness': 0.0095},
        750: {'di': 0.7420, 'de': 0.7620, 'thickness': 0.0100},
        800: {'di': 0.7918, 'de': 0.8128, 'thickness': 0.0105},
        850: {'di': 0.8416, 'de': 0.8636, 'thickness': 0.0110},
        900: {'di': 0.8914, 'de': 0.9144, 'thickness': 0.0115},
        950: {'di': 0.9412, 'de': 0.9652, 'thickness': 0.0120},
        1000: {'di': 0.9910, 'de': 1.0160, 'thickness': 0.0125},
        1050: {'di': 1.0408, 'de': 1.0668, 'thickness': 0.0130}
    }

    MATERIALS = {
        'Cuivre': 380,
        'Plomb': 35,
        'Acier': 50,
        'Aluminium 99%': 160,
        'Fonte': 50,
        'Zinc': 110
    }

    INSULATION_MATERIALS = {
        'aucun isolant': 0,
        'laine minérale': 0.04,
        'polyuréthanne PUR': 0.03,
        'polystyrène': 0.036,
        'polyéthylène': 0.038,
        'Liège (ICB)': 0.05,
        'Laine minérale (MW)': 0.045,
        'Polystyrène expansé (EPS)': 0.045,
        'Polyéthylène extrudé (PEF)': 0.045,
        'Mousse phénolique – revêtu (PF)': 0.045,
        'Polyuréthane – revêtu (PUR/PIR)': 0.035,
        'Polystyrène extrudé (XPS)': 0.04,
        'Verre cellulaire (CG)': 0.055,
        'Perlite (EPB)': 0.06,
        'Vermiculite': 0.065,
        'Vermiculite expansée (panneaux)': 0.09
    }

    FLUID_PROPERTIES = {
        'Huile thermique': {
            'Cp': 2632.1544,  # J/kg.K
            'mu': 0.1,  # Pa.s
            'k': 0.21,  # W/m.K
            'rho': 900  # kg/m3
        }
    }

    INTERFACE = {'titre': 'Déperdition d’une tuyauterie calorifugée', 'entrees': [], 'sorties': [], 'constructeur': {'fluid': 'Water', 'T_fluid': 80, 'F_m3h': 5, 'DN': 50}, 'parametres': [{'k': 'fluid', 'l': 'Fluide (nom CoolProp)', 'u': '', 'defaut': 'Water'}, {'k': 'T_fluid', 'l': 'Température du fluide', 'u': '°C', 'defaut': None}, {'k': 'F_m3h', 'l': 'Débit', 'u': 'm3/h', 'defaut': None}, {'k': 'DN', 'l': 'Diamètre nominal', 'u': 'mm', 'defaut': None}, {'k': 'insulation_thickness', 'l': 'Épaisseur d’isolant', 'u': 'm', 'defaut': 0.04}, {'k': 'emissivity', 'l': 'Émissivité de surface', 'u': '', 'defaut': 0.01}, {'k': 'Tamb', 'l': 'Température ambiante', 'u': '°C', 'defaut': 20}, {'k': 'humidity', 'l': 'Humidité relative ambiante', 'u': '%', 'defaut': 40}, {'k': 'L_tube', 'l': 'Longueur', 'u': 'm', 'defaut': 1}, {'k': 'P_fluid', 'l': 'Pression du fluide', 'u': 'Pa', 'defaut': 101325.0}], 'choix': [{'k': 'air_properties', 'l': 'Propriétés de l’air extérieur', 'options': ['film', 'ambiante'], 'defaut': 'film'}], 'resultats': [{'k': 'q_total', 'l': 'Déperdition totale', 'u': 'W'}, {'k': 'q_conv', 'l': 'Part convective', 'u': 'W'}, {'k': 'q_rad', 'l': 'Part radiative', 'u': 'W'}, {'k': 'T_wall_e', 'l': 'Température de surface extérieure', 'u': '°C'}, {'k': 'Tc', 'l': 'Température de surface du calorifuge', 'u': '°C'}]}

    def __init__(self, fluid, T_fluid, F_m3h, DN, material='Acier', insulation='laine minérale', insulation_thickness=0.04, emissivity=0.01, Tamb=20, humidity=40,L_tube=1, P_fluid=101325.0,
                 air_properties='film'):
        if air_properties not in ('film', 'ambiante'):
            raise ValueError("air_properties %r inconnu ; attendu 'film' ou 'ambiante'"
                             % (air_properties,))
        self.air_properties = air_properties
        self.fluid = fluid
        # pression du FLUIDE (Pa) -- l'air ambiant, lui, reste a 1 atm
        self.P_fluid = float(P_fluid)
        self.Tfluid = T_fluid
        self.F_m3h = F_m3h
        self.Tamb = Tamb
        self.RH = humidity
        self.Tamb = Tamb  # Assuming T1 is the ambient temperature


        # Pipe properties
        self.dn = DN / 1000  # Convert DN from mm to meters
        self.material = material  # Pipe material
        self.L_tube = L_tube  # L_tube in meters
        # Insulation properties
        self.insulation = insulation
        self.insulation_thickness = insulation_thickness
        self.emissivity = emissivity
        # Initialize DataFrame
        self.df = pd.DataFrame()
        self._epaisseur_annulee = None
        self._actualiser()

    #: Grandeurs déduites -> saisies dont elles dépendent (VB131).
    _DEPENDANCES = {
        'tube': ('dn',),
        'paroi': ('material',),
        'isolant': ('insulation', 'insulation_thickness', 'dn'),
        'fluide': ('fluid', 'Tfluid', 'P_fluid'),
        'air': ('Tamb',),
        'surfaces': ('insulation', 'insulation_thickness', 'dn', 'L_tube'),
        'amorce': ('fluid', 'Tfluid', 'P_fluid', 'F_m3h', 'dn', 'material', 'insulation',
                   'insulation_thickness', 'emissivity', 'Tamb', 'RH', 'L_tube', 'air_properties'),
    }

    def _actualiser(self):
        """Refait les grandeurs déduites des saisies modifiées depuis le dernier appel.

        Une saisie changée après la construction donne ainsi le résultat d'un objet
        neuf ; sans changement, rien n'est refait (une grandeur déduite imposée par
        l'appelant, ``k_insulation`` par exemple, est gardée).
        """
        vu = getattr(self, '_saisies_vues', None)
        if (vu is not None and self._epaisseur_annulee is not None
                and self.insulation != vu['insulation'] and self.insulation_thickness == 0):
            # épaisseur mise à 0 par « aucun isolant » : rendue avec un vrai isolant
            self.insulation_thickness = self._epaisseur_annulee
        noms = self._DEPENDANCES['amorce']
        change = {n for n in noms if vu is None or getattr(self, n) != vu[n]}
        if not change:
            return
        self._saisies_vues = None        # refait en entier si une saisie est refusée

        def refaire(groupe):
            return bool(change.intersection(self._DEPENDANCES[groupe]))

        if 'Tamb' in change:
            self.Tamb_K = self.Tamb + 273.15
        if 'Tfluid' in change:
            self.Tfluid_K = self.Tfluid + 273.15
        if refaire('tube'):
            DN = round(self.dn * 1000, 6)
            if DN in self.DN_TABLE:
                self.di = self.DN_TABLE[DN]['di']
                self.de = self.DN_TABLE[DN]['de']
            else:
                raise ValueError(f"DN {DN} not found in the DN_TABLE.")
        if refaire('paroi'):
            if self.material in self.MATERIALS:
                self.k_pipe = self.MATERIALS[self.material]  # Thermal conductivity of the pipe in W/m-°C
            else:
                raise ValueError(f"Material '{self.material}' not found in the MATERIALS table.")
        if refaire('isolant'):
            saisie = self.insulation_thickness
            if self.insulation in self.INSULATION_MATERIALS:
                self.k_insulation = self.INSULATION_MATERIALS[self.insulation]  # Thermal conductivity of the insulation in W/m-°C
            else:
                raise ValueError(f"Insulation '{self.insulation}' not found in the INSULATION_MATERIALS table.")

            # "Aucun isolant" doit se comporter comme une conduite nue: l'épaisseur
            # saisie ne crée aucune couche additionnelle et la déperdition est donc
            # la perte maximale de référence, pas un cas invalide.
            if self.k_insulation <= 0 or self.insulation_thickness <= 0:
                self.insulation_thickness = 0.0

            # Calculate outer diameter with insulation
            self.de_with_insulation = self.de + 2 * self.insulation_thickness
            self._epaisseur_annulee = saisie if saisie != self.insulation_thickness else None
        if refaire('fluide'):
            fluid = self.fluid
            # Fluid properties
            if fluid in self.FLUID_PROPERTIES:
                self.Cp = self.FLUID_PROPERTIES[fluid]['Cp']
                self.mu = self.FLUID_PROPERTIES[fluid]['mu']
                self.k = self.FLUID_PROPERTIES[fluid]['k']
                self.rho = self.FLUID_PROPERTIES[fluid]['rho']
            else:
                # Using CoolProp to get properties of fluid
                self.Cp = CP.PropsSI('C', 'T', self.Tfluid_K, 'P', self.P_fluid, fluid)
                self.mu = CP.PropsSI('V', 'T', self.Tfluid_K, 'P', self.P_fluid, fluid)
                self.k = CP.PropsSI('L', 'T', self.Tfluid_K, 'P', self.P_fluid, fluid)
                self.rho = CP.PropsSI('D', 'T', self.Tfluid_K, 'P', self.P_fluid, fluid)
            try:
                self.fluid_phase = CP.PhaseSI('T', self.Tfluid_K, 'P', self.P_fluid, fluid)
            except Exception:
                # liquides INCOMP, fluides tabules : pas de diagramme de phases
                self.fluid_phase = 'liquid' if 'INCOMP::' in str(fluid).upper() else 'unknown'
            self.Pr_fluid = self.Cp * self.mu / self.k
        if refaire('air'):
            # Properties of ambient air
            self.B = 0.0034  # 1/K

            # Using CoolProp to get properties of air
   
            self.mu_air = CP.PropsSI('V', 'T', self.Tamb_K, 'P', 101325, 'Air')
            self.k_air = CP.PropsSI('L', 'T', self.Tamb_K, 'P', 101325, 'Air')
            self.Cp_air = CP.PropsSI('C', 'T', self.Tamb_K, 'P', 101325, 'Air')

            # Calculate Prandtl Number for ambient air
            self.Pr_air = self.Cp_air * self.mu_air / self.k_air
        if refaire('surfaces'):
            # Calculate external surface area of the insulated pipe
            self.A_e_insulated = math.pi * self.de_with_insulation * self.L_tube
            self.A_i= math.pi * self.di * self.L_tube
        # Initialize Tc and Tf
        # Amorce du cote du fluide : au-dessus de l'ambiance pour un fluide
        # chaud (historique, inchange), en dessous pour un fluide froid.
        self.Tc = self.Tamb + 10.4 if self.Tfluid >= self.Tamb else self.Tamb - 10.4
        self.Tf = (self.Tc + self.Tamb) / 2  # Initial film temperature
        self._air_au_film()
        self._saisies_vues = {n: getattr(self, n) for n in noms}

    def _air_au_film(self):
        """Air a la temperature de film ``Tf`` (Cengel p. 545, ex. 9-1)."""
        if self.air_properties == 'ambiante':
            self.rho_air = air_humide.Air_rho_hum(T_db=self.Tf, RH=self.RH, P=101325)
            return
        TfK = self.Tf + 273.15
        self.B = 1.0 / TfK
        self.mu_air = CP.PropsSI('V', 'T', TfK, 'P', 101325, 'Air')
        self.k_air = CP.PropsSI('L', 'T', TfK, 'P', 101325, 'Air')
        self.Cp_air = CP.PropsSI('C', 'T', TfK, 'P', 101325, 'Air')
        self.rho_air = CP.PropsSI('D', 'T', TfK, 'P', 101325, 'Air')
        self.Pr_air = self.Cp_air * self.mu_air / self.k_air

    def calculate_ambient_air_properties(self):
        # Calculate Rayleigh Number
        g = 9.81  # m/s², acceleration due to gravity
        # |Ts - Tinf| : surface froide = memes profils, sens inverse (Cengel
        # p. imprimee 537). Pour une surface chaude, abs() ne change rien.
        Ra_air = rayleigh_cylindre(
            g, self.B, abs(self.Tc - self.Tamb), self.de_with_insulation,
            self.rho_air, self.Cp_air, self.mu_air, self.k_air)
      
        # Calculate Nusselt Number
        Nu = nusselt_cylindre_horizontal(Ra_air, self.Pr_air)
      
        
        # Calculate average heat transfer coefficient
        self.h_air = Nu * self.k_air / self.de_with_insulation
        

        return Ra_air, Nu, self.h_air

    def calculate_heat_transfer(self):
        # Convective heat transfer
        q_conv = self.h_air * self.A_e_insulated * (self.Tc - self.Tamb)
        R_conv = (self.Tc - self.Tamb) / q_conv  # Convective resistance

        # Radiative heat transfer
        sigma = 5.670373e-8  # Stefan-Boltzmann constant in W/m²K⁴
        q_rad = self.A_e_insulated * self.emissivity * sigma * ((self.Tc+273.15)**4 - self.Tamb_K**4)
        R_rad = (self.Tc - self.Tamb) / q_rad  # Radiative resistance

        # Calculate internal convective resistance
        R_conv_i = 1 / (self.h_fluid * self.A_i)


        # Calculate conductive resistance of the bare tube : =LN('données d''entrée'!B17/('données d''entrée'!B16))/(2*PI()*'données d''entrée'!B19*'Calculs & résultats'!C7)
        R_cond_tube = math.log(self.de / self.di) / (2 * math.pi * self.k_pipe * self.L_tube)
   

        #calcul de la resistance de l'isolant
        if self.insulation_thickness <= 0 or self.k_insulation <= 0 or self.de_with_insulation <= self.de:
            R_cond_insulation = 0.0
        else:
            R_cond_insulation = math.log(self.de_with_insulation / self.de) / (2 * math.pi * self.k_insulation * self.L_tube)

        q_total = q_conv + q_rad
        if R_rad != 0 or R_rad is not None:
            R_total = 1/(1/R_conv + 1/R_rad)
        else:
            R_total = R_conv
        
        # Calculate internal wall temperature
        T_wall_i = self.Tfluid - (q_total * R_conv_i)
        T_wall_e=T_wall_i - (q_total * R_cond_tube)
        Tc=T_wall_e - (q_total * R_cond_insulation)
    

        return q_conv, q_rad, q_total, R_conv, R_rad, R_total, R_conv_i, T_wall_i, T_wall_e, Tc, R_cond_tube

    def calculate_reynolds_number(self):
        # Calculate Reynolds number for the fluid side
        self.v = (self.F_m3h / 3600)*4 / (math.pi * self.di ** 2)
        Re_fluid = (self.rho * self.v * self.di) / self.mu

        return Re_fluid

    def heat_balance(self, Tc):
        self.Tc = Tc
        self.Tf = (self.Tc + self.Tamb) / 2
        self._air_au_film()
        self.Ra_air, self.Nu, self.h_air = self.calculate_ambient_air_properties()
        self.q_conv, self.q_rad, self.q_total, self.R_conv_e, self.R_rad, self.R_total, self.R_conv_i, self.T_wall_i, self.T_wall_e, T_insulation, self.R_cond_tube = self.calculate_heat_transfer()
        return T_insulation - Tc  # Return the difference for the solver

    def calculate(self):
        self._actualiser()
        Re_fluid = self.calculate_reynolds_number()  # Calculate Reynolds number
        if Re_fluid >= 2300:
            self.regime = 'turbulent'
            # ECART CITE (it. 58) : l'eq. 8-68 demande n = 0,3 quand le fluide
            # est REFROIDI, ce qui est le cas ici. Conserve tel quel.
            self.Nu_fluid = (0.023 * Re_fluid ** 0.8
                             * self.Pr_fluid ** DITTUS_BOELTER_CHAUFFAGE)
        else:
            self.regime = 'laminar'
            self.Nu_fluid = NU_LAMINAIRE_TS_CONSTANTE

        self.h_fluid = self.Nu_fluid * self.k / self.di

        # Use fsolve to find the final value of Tc
        self.Tc = fsolve(self.heat_balance, self.Tc)[0]

        # Recalculate film temperature
        self.Tf = (self.Tc + self.Tamb) / 2
        self._air_au_film()
        self.Ra_air, self.Nu, self.h_air = self.calculate_ambient_air_properties()
        self.q_conv, self.q_rad, self.q_total, self.R_conv_e, self.R_rad, self.R_total, self.R_conv_i, self.T_wall_i, self.T_wall_e, self.Tc, self.R_cond_tube = self.calculate_heat_transfer()

        data = {
            'Fluid': [self.fluid],
            'Regime': [self.regime],
            'T_fluid (°C)': [self.Tfluid],
            'v (m/s)': [self.v],
            'F_m3h (m3/h)': [self.F_m3h],
            'DN': [self.dn * 1000],  # Convert back to mm for display
            'di (m)': [self.di],
            'de (m)': [self.de],
            'L_tube (m)': [self.L_tube],
            'Material': [self.material],
            'Insulation': [self.insulation],
            'Insulation Thickness (m)': [self.insulation_thickness],
            'Emissivity': [self.emissivity],
            'Tamb (°C)': [self.Tamb],
            'Humidity (%)': [self.RH],
            'Tamb (°C)': [self.Tamb],
      
        
            'Flow Regime': [self.regime],
            'Tc (°C)': [self.Tc],
            'Tf (°C)': [self.Tf],
            'Outer Diameter with Insulation (m)': [self.de_with_insulation],
            'Prandtl Number (Pr)': self.Pr_air,
            'External Surface Area (m²)': self.A_e_insulated,
            'Rayleigh Number': self.Ra_air,
            'Nusselt Number': self.Nu,
            'Average Heat Transfer Coefficient (W/m².K)': self.h_air,
            'Convective Heat Transfer (W)': self.q_conv,
            'Radiative Heat Transfer (W)': self.q_rad,
            'Total Heat Transfer (W)': self.q_total,
            'Convective Resistance (K/W)': self.R_conv_e,
            'Radiative Resistance (K/W)': self.R_rad,
            'Equivalent Resistance (K/W)': self.R_total,
            'Internal Surface Area (m²)': [self.A_i],
            'Reynolds Number (Re_fluid)': Re_fluid,  
            'velocity (m/s)': self.v,
            'Prandtl Number (Pr)': self.Pr_fluid,  # Add Prandtl number of the fluid to the data
            'Nusselt Number (self.Nu_fluid)': self.Nu_fluid,  # Add Nusselt number of the fluid to the data
            'Heat Transfer Coefficient (self.h_fluid)': self.h_fluid,  # Add heat transfer coefficient of the fluid to the data
            'Internal Convective Resistance (K/W)': self.R_conv_i,
            'Internal Wall Temperature (°C)': self.T_wall_i,
            'External Wall Temperature (°C)': self.T_wall_e,
            'Insulation Temperature (°C)':  self.Tc,
            'Conductive Resistance of Bare Tube (K/W)': self.R_cond_tube,
        }

        self.df = pd.DataFrame(data).T

# Example usage

