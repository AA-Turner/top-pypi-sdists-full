"""FlashTank -- detente flash a pression imposee (Modelica FlashTank.FlashTank_pressureFixed).

Principe : un fluide (souvent sous-refroidi/sature) entre a P_a, est detendu
a P_flash < P_a, ce qui produit un melange diphasique. Le ballon flash separe
la vapeur (port_b) du liquide (port_c) saturees a P_flash.

Equations :
    port_a.p = p_port_a (parametre / impose)
    port_b.p = port_c.p = p_flash (= port_a.p ici, sans perte locale)
    Bilan masse :  m_a = m_b + m_c
    Bilan energie : m_a * h_a = m_b * h_b + m_c * h_c
    h_b = dewEnthalpy(p_flash)        (vapeur saturee)
    h_c = bubbleEnthalpy(p_flash)     (liquide sature)
    -> x = (h_a - h_c) / (h_b - h_c)  (fraction vapeur produite)
    Entree hors de la cloche a P_flash : pas de separation. Liquide
    sous-refroidi -> tout sort par port_c a h_a ; vapeur surchauffee -> tout
    sort par port_b a h_a (`phase` = 'liquide' ou 'vapeur').

Convention Python :
    Inlet           -> port_a (haute pression amont, monophasique liquide en general)
    Outlet_vapor    -> port_b (vapeur saturee a P_flash)
    Outlet_liquid   -> port_c (liquide sature a P_flash)

Entree monophasique (corrige le 24/12/2026, bilan d'energie ferme) : avec
       `single_phase='pass'` (defaut) elle traverse a SON enthalpie vers la sortie de sa
       phase, l'autre sortie est a debit nul ; avec `single_phase='refuse'` le ballon leve
       SinglePhaseInletError. Separator_Simple est ce meme modele, sans detente.

VALIDATION (test/ThermodynamicCycles/test_flashtank_gicquel_2021.py, 08/12/2026)
------------------------------------------------------------------------------
Gicquel, *Energy Systems*, 2e ed. (2021), ch. 11, Fig. 11.5 p. 291
(`gicquel_2021`, vue synoptique du cycle a injection totale, relue sur
l'image) : liquide R134a a 12 bar, 36,33 degC, 251,05 kJ/kg, 1,41 kg/s,
detendu a 3,5 bar : x = 0,2271, 5,04 degC (etat 4, HP throttle).
Mesure (entree donnee par l'enthalpie publiee) : x 0,22730 (+9e-4 relatif),
T flash 5,028 degC (-0,012 K) ; entree donnee par (P, T) : x 0,22669
(-1,8e-3) -- tables de Thermoptim contre CoolProp.
Scene PyqtSimulator « Ballon de flash R134a (Gicquel 2021 fig. 11.5) »
(famille « 2 - Froid et cryogenie »), noeud existant.

MODELE UNIQUE DU SEPARATEUR ET DU BALLON DE FLASH (VB167, 24/12/2026)
---------------------------------------------------------------------
Un separateur liquide-vapeur est un ballon de flash sans detente : memes
bilans de masse et d'energie, memes sorties saturees. `Fittings.Separator_Simple`
est donc cette classe avec `P_flash = None` (pression d'entree) et
`single_phase = 'refuse'` ; il garde son nom, ses ports, son `df` et ses
messages. La seule difference de comportement est un parametre :

    single_phase = 'pass'    (defaut du ballon) une entree hors de la cloche
                             traverse sans changer d'enthalpie ;
    single_phase = 'refuse'  (defaut du separateur) elle leve
                             `SinglePhaseInletError` : rien a separer.

Valeurs identiques avant / apres pour les deux classes (252 cas figes :
6 fluides, 7 titres, 2 debits, 3 reglages).
"""

from ThermodynamicCycles.FluidPort.FluidPort import FluidPort, ThermoPropsSI
import pandas as pd


class SinglePhaseInletError(ValueError):
    """Le courant d'entree est monophasique (titre hors de [0, 1]) : aucune
    separation liquide/vapeur n'a de sens, et des sorties saturees violeraient
    le bilan d'energie. Sous-classe de ValueError, mais nomme la cause."""


# Tolerance sur le titre : absorbe l'arrondi d'une enthalpie calculee
# exactement a saturation (x = -1e-15), pas un etat sous-refroidi.
_TOL_TITRE = 1e-9


class Object:
    #: nom repris dans les messages d'erreur (le separateur garde le sien)
    _NOM = 'FlashTank'
    INTERFACE = {'titre': 'Ballon de flash', 'entrees': ['Inlet'], 'sorties': ['Outlet_vapor', 'Outlet_liquid'], 'parametres': [{'k': 'P_flash', 'l': "Pression de flash (None = pression d'entrée)", 'u': 'Pa', 'defaut': None}], 'choix': [{'k': 'single_phase', 'l': 'Entrée monophasique', 'options': [('pass', 'La laisser passer'), ('refuse', 'La refuser (séparateur)')], 'defaut': 'pass'}], 'resultats': [{'k': 'x', 'l': 'Fraction vapeur produite', 'u': ''}, {'k': 'T_flash_degC', 'l': 'Température dans le ballon', 'u': '°C'}, {'k': 'T_sat_degC', 'l': 'Température de saturation', 'u': '°C'}, {'k': 'phase', 'l': 'État dans le ballon', 'u': ''}, {'k': 'Q_flash_W', 'l': 'Chaleur latente libérée', 'u': 'W'}, {'k': 'h_vapor', 'l': 'Enthalpie de la vapeur', 'u': 'J/kg'}, {'k': 'h_liquid', 'l': 'Enthalpie du liquide', 'u': 'J/kg'}]}

    def __init__(self):
        self.Timestamp = None

        self.Inlet = FluidPort()
        self.Outlet_vapor = FluidPort()
        self.Outlet_liquid = FluidPort()

        # Pression de flash (Pa). Si None, on prend Inlet.P (pas de detente).
        self.P_flash = None
        # Entree hors de la cloche : 'pass' (elle traverse) ou 'refuse' (erreur)
        self.single_phase = 'pass'

        # Sorties
        self.x = None               # fraction vapeur produite
        self.h_vapor = None
        self.h_liquid = None
        self.T_flash_degC = None    # température du contenu
        self.T_sat_degC = None      # saturation à P_flash
        self.phase = None           # 'diphasique' | 'liquide' | 'vapeur'
        self.Q_flash_W = None       # chaleur latente liberee = m_b * (h_b - h_c)
        self.df = []

    def calculate(self):
        fluid = self.Inlet.fluid
        P_a = self.Inlet.P
        h_a = self.Inlet.h
        F_a = self.Inlet.F if self.Inlet.F is not None else 0.0

        P_flash = self.P_flash if self.P_flash is not None else P_a

        # Enthalpies de saturation a P_flash
        self.h_liquid = ThermoPropsSI('H', 'P', P_flash, 'Q', 0, fluid)
        self.h_vapor = ThermoPropsSI('H', 'P', P_flash, 'Q', 1, fluid)
        T_sat = ThermoPropsSI('T', 'P', P_flash, 'Q', 0, fluid)
        self.T_sat_degC = self.T_flash_degC = T_sat - 273.15

        # Fraction vapeur produite : conservation enthalpie h_a = x*h_v + (1-x)*h_l
        # -> x = (h_a - h_l)/(h_v - h_l), borne dans [0,1]
        if self.single_phase not in ('pass', 'refuse'):
            raise ValueError("%s : single_phase = %r inconnu ('pass' ou 'refuse')"
                             % (self._NOM, self.single_phase))
        refuse = self.single_phase == 'refuse'
        if self.h_vapor > self.h_liquid:
            x_raw = (h_a - self.h_liquid) / (self.h_vapor - self.h_liquid)
        elif refuse:
            raise SinglePhaseInletError(
                "%s : h_vapeur <= h_liquide a %.6g Pa (fluide %r) "
                "-- pression critique atteinte ?" % (self._NOM, P_flash, fluid))
        else:
            x_raw = 0.0
        if refuse and (x_raw < -_TOL_TITRE or x_raw > 1.0 + _TOL_TITRE):
            etat = "liquide sous-refroidi" if x_raw < 0 else "vapeur surchauffee"
            raise SinglePhaseInletError(
                "%s : entree %s (titre %.4f hors de [0, 1] ; "
                "h = %.1f J/kg, saturation %.1f / %.1f J/kg a %.4g bar). Rien a "
                "separer : ecreter le titre renverrait un etat sature et "
                "fausserait le bilan d'energie de %+.4g W."
                % (self._NOM, etat, x_raw, h_a, self.h_liquid, self.h_vapor, P_flash / 1e5,
                   F_a * ((self.h_liquid if x_raw < 0 else self.h_vapor) - h_a)))
        x = max(0.0, min(1.0, x_raw))
        self.x = x
        # Hors de la cloche rien ne se sépare : la seule phase présente garde
        # l'enthalpie d'entrée. La rendre saturée créait de l'énergie (eau à
        # 20 °C, 3 bar : 477 kW par kg/s ; demande Soberway du 24/12/2026).
        # Tolérance : arrondi d'une enthalpie calculée à saturation.
        self.phase = 'diphasique'
        if x_raw < -1e-9:
            self.phase, self.h_liquid = 'liquide', h_a
        elif x_raw > 1.0 + 1e-9:
            self.phase, self.h_vapor = 'vapeur', h_a
        if self.phase != 'diphasique':
            self.T_flash_degC = ThermoPropsSI('T', 'P', P_flash, 'H', h_a, fluid) - 273.15

        F_vapor = x * F_a
        F_liquid = (1.0 - x) * F_a

        # Outlet vapeur (port_b)
        self.Outlet_vapor.fluid = fluid
        self.Outlet_vapor.P = P_flash
        self.Outlet_vapor.h = self.h_vapor
        self.Outlet_vapor.F = F_vapor

        # Outlet liquide (port_c)
        self.Outlet_liquid.fluid = fluid
        self.Outlet_liquid.P = P_flash
        self.Outlet_liquid.h = self.h_liquid
        self.Outlet_liquid.F = F_liquid

        # Chaleur latente extraite par la vapeur produite
        self.Q_flash_W = (F_vapor * (self.h_vapor - self.h_liquid)
                          if self.phase == 'diphasique' else 0.0)

        self.df = pd.DataFrame(
            {'FlashTank': [self.Timestamp, fluid, F_a, P_a / 1e5,
                           P_flash / 1e5, self.T_flash_degC, x,
                           F_vapor, F_liquid, self.Q_flash_W / 1000.0]},
            index=['Timestamp', 'fluid', 'F_in_kgs', 'P_in_bar', 'P_flash_bar',
                   'T_flash_degC', 'x', 'F_vapor_kgs', 'F_liquid_kgs',
                   'Q_flash_kW'])
