"""Separator_Simple -- separateur liquide/vapeur statique (Modelica Fittings.Separator_Simple).

Equations :
    x = vapourQuality(state_a)            (titre vapeur a l'entree)
    port_c.m_flow = -x * port_a.m_flow    (vapeur sort en c)
    port_b.m_flow = -(1-x) * port_a.m_flow (liquide sort en b)
    port_a.p = port_b.p = port_c.p
    port_b.h_outflow = bubbleEnthalpy(p)  (liquide sature)
    port_c.h_outflow = dewEnthalpy(p)     (vapeur saturee)

Convention Python :
    Inlet           -> port_a (entree diphasique)
    Outlet_liquid   -> port_b (liquide sature)
    Outlet_vapor    -> port_c (vapeur saturee)

ENTREE MONOPHASIQUE : REFUSEE (corrige le 28/09/2026)
----------------------------------------------------
Le titre etait ecrete en silence, `x = max(0, min(1, x))` : un liquide sous-
refroidi ressortait en liquide SATURE (R134a 3 bar, -20 degC, 0,5 kg/s :
200,9 kJ/kg en sortie contre 173,7 en entree, soit -13,6 kW de bilan), une
vapeur surchauffee en vapeur saturee. L'energie n'etait plus conservee.
Desormais un titre hors de [0, 1] (au-dela d'une tolerance numerique de 1e-9)
leve `SinglePhaseInletError`, comme `rachford_rice.SinglePhaseError` pour le
flash multi-constituants : un separateur n'a rien a separer, et ses sorties
saturees n'existeraient pas.

VALIDATION (test/ThermodynamicCycles/test_separator_gicquel_2021.py, 08/12/2026)
------------------------------------------------------------------------------
Gicquel, *Energy Systems*, 2e ed. (2021), ch. 11, Fig. 11.5 p. 291
(`gicquel_2021`, vue synoptique Thermoptim du cycle a injection totale, relue
sur l'image) : separateur R134a a 3,5 bar, entree 320,75 kJ/kg, x = 0,5854 ;
vapeur saturee 401,41 kJ/kg ; liquide 206,87 kJ/kg ; 5,04 degC.
Mesure (entree donnee par l'enthalpie publiee) : x 0,58526 (-2,5e-4 relatif),
T sat 5,028 degC (-0,012 K), h liquide 206,79 (-0,04 %), h vapeur 401,51
(+0,02 %) : ecarts de tables de proprietes (Thermoptim contre CoolProp).
Scene PyqtSimulator « Separateur R134a (Gicquel 2021 fig. 11.5) »
(famille « 2 - Froid et cryogenie »), noeud existant.

MEME MODELE QUE LE BALLON DE FLASH (VB167, 24/12/2026)
------------------------------------------------------
Memes bilans, meme comportement physique : cette classe EST
`FlashTank.FlashTank.Object`, reglee sur `P_flash = None` (pression d'entree)
et `single_phase = 'refuse'`. Nom, ports, `df`, resultats et messages
inchanges ; valeurs identiques au bit pres (252 cas figes avant / apres).
"""

import pandas as pd

from ThermodynamicCycles.FlashTank import FlashTank
from ThermodynamicCycles.FlashTank.FlashTank import SinglePhaseInletError, _TOL_TITRE  # noqa: F401 (noms publics conserves)


class Object(FlashTank.Object):
    _NOM = 'Separator_Simple'
    INTERFACE = {
        'titre': 'Séparateur liquide-vapeur',
        'entrees': ['Inlet'], 'sorties': ['Outlet_liquid', 'Outlet_vapor'],
        'parametres': [],
        'choix': [],
        'resultats': [
            {'k': 'x', 'l': "Titre vapeur à l'entrée", 'u': '-'},
            {'k': 'T_sat_degC', 'l': 'Température de saturation', 'u': '°C'},
            {'k': 'h_liquid', 'l': 'Enthalpie du liquide saturé', 'u': 'J/kg'},
            {'k': 'h_vapor', 'l': 'Enthalpie de la vapeur saturée', 'u': 'J/kg'},
        ],
    }

    def __init__(self):
        super().__init__()
        self.P_flash = None            # pas de detente : pression d'entree
        self.single_phase = 'refuse'   # une entree monophasique est refusee

    def calculate(self):
        super().calculate()
        self.df = pd.DataFrame(
            {'Separator_Simple': [self.Timestamp, self.Inlet.fluid,
                                  self.Inlet.F if self.Inlet.F is not None else 0.0,
                                  self.x, self.Outlet_liquid.F, self.Outlet_vapor.F,
                                  self.T_sat_degC, self.Inlet.P / 1e5]},
            index=['Timestamp', 'fluid', 'F_in_kgs', 'x_in', 'F_liquid_kgs',
                   'F_vapor_kgs', 'Tsat_degC', 'P_bar'])
