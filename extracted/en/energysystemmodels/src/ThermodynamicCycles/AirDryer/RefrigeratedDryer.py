"""Sécheur d'air comprimé frigorifique (modèle de CONSIGNE : point de rosée sous pression imposé).

Trajet de l'air (Atlas Copco, *Compressed Air Manual*, 8e éd. 2015, § 2.4.1.2 p. 46) :

    Inlet ─► récupérateur air/air, côté chaud (pré-refroidissement, condensation éventuelle)
          ─► évaporateur du groupe froid (refroidissement à la PDP, condensation)
          ─► séparateur (Condensate_Outlet)
          ─► récupérateur air/air, côté froid (réchauffage de l'air sec) ─► Outlet

Briques réutilisées : `AHU.AirPort` (air humide, pression portée par le port), `AHU.Connect.Air_connect`,
`AHU.Coil.CoolingCoil` (évaporateur, et côté chaud du récupérateur : refroidissement à une température de
surface avec condensation jusqu'à saturation), `AHU.Coil.HeatingCoil` (côté froid du récupérateur),
psychrométrie `AHU.air_humide` (Air_w, Air_h, Air_T_dp à la pression du port), `FluidPort` + CoolProp pour les
condensats. Aucune psychrométrie recodée.

Hypothèses déclarées
--------------------
* Consigne : la PDP est imposée (le groupe froid est supposé la tenir) ; la classe ne dimensionne ni
  l'évaporateur ni le récupérateur (séparation design / consigne).
* Propriétés évaluées à la pression d'entrée ; la perte de charge ``dP_bar`` est appliquée à la sortie.
* Gaz parfaits (ASHRAE) : le facteur d'augmentation f de la vapeur sous pression (≈ 1,03 à 8 bar) est négligé.
* Récupérateur : l'air sec côté froid (sans condensation) a la plus petite capacité ; il est réchauffé à
  ``T_out_C`` (consigne, « reheated to around room temperature », p. 46) ou selon l'efficacité ``eps_recup``
  si elle est donnée ; jamais au-delà de la température d'entrée (efficacité 1 au plus). Le côté chaud cède
  la même puissance, condensation comprise.
* Puissance électrique : ``Q_evap / COP`` si ``COP`` est donné ; sinon puissance spécifique du sécheur de
  l'exemple Atlas Copco § 5.3.5 p. 117 (5,1 kW pour 450 l/s FAD), au prorata du débit d'air libre, sans
  modulation à charge partielle.

VALIDATION (test/ThermodynamicCycles/AirDryer/test_air_dryer_atlas_copco.py, 22/12/2026)
-----------------------------------------------------------------------------------------
Source : Atlas Copco, *Compressed Air Manual*, 8e éd. 2015 (registre ``atlas_copco_2015``).
* § 5.4.1 p. 118 (condensats de l'installation) : 445 l/s FAD aspirés à 30 °C, 60 %, 1 bar(a), séchés à
  saturation à +6 °C sous 8 bar(a) -> 7,6 g/s publiés (8,0 - 0,4) ; la classe rend 7,74 g/s (+1,9 %) ;
  l'entrée, sursaturée à 40 °C, porte l'eau liquide entraînée (bilan matière seul).
  L'écart vient de f2, que le livre calcule avec la concentration de vapeur à +6 °C appliquée au volume
  445/8 l/s sans le ramener de 30 à 6 °C (0,40 g/s contre 0,363 g/s ici).
* § 2.4.1 p. 44 : PDP +2 °C sous 7 bar(e) = -23 °C à la pression atmosphérique ; la classe rend
  -21,5 °C (point de givre, Hyland-Wexler sur glace) : écart de 1,5 K DOCUMENTÉ, NON CORRIGÉ (lecture
  d'abaque du livre, fig. 2:24, convention glace/eau surfondue non précisée).
* ISO 8573-1:2010, classes de PDP lues fig. 3:10 p. 73 : +3 °C -> classe 4 (défaut de la consigne).
* Ordre de grandeur, ÉCART DOCUMENTÉ : sécheur de l'exemple § 5.3.5 p. 117 (450 l/s, 5,1 kW, 14,1 kW rejetés)
  dans les conditions du § 5.3.4 (entrée 40 °C saturée, PDP +5 °C, 8 bar(a)) et sortie à 20 °C : la classe
  rend 22,9 kW rejetés (+62 %) ; le livre ne donne ni l'efficacité du récupérateur ni les conditions de
  référence des 14,1 kW (ISO 7183, non détenue) — voir le test.
"""
import pandas as pd
from scipy.optimize import brentq
from CoolProp.CoolProp import PropsSI

from AHU.AirPort.AirPort import AirPort
from AHU.Connect import Air_connect
from AHU.Coil import CoolingCoil, HeatingCoil
from AHU.air_humide import air_humide
from ThermodynamicCycles.FluidPort.FluidPort import FluidPort
from ThermodynamicCycles.References import cite
from ThermodynamicCycles.AirDryer.iso8573 import classe_point_de_rosee
from ThermodynamicCycles.results_frame import vider_si_refus

P_ATM = 101325.0  # Pa, pression atmosphérique normale (point de rosée « atmosphérique » équivalent)

#: Puissance électrique spécifique du sécheur frigorifique de l'exemple (kW par l/s FAD) : 5,1 kW / 450 l/s.
PUISSANCE_SPECIFIQUE_KW_PAR_LS = 5.1 / 450.0
#: Conditions d'air libre (FAD) : 1,00 bar(a) (p. 115, « standard inlet pressure »), 20 °C (ambiante normale p. 114).
P_FAD_PA, T_FAD_C = 1.0e5, 20.0


def etat_air(T_C, w_gkg, P, F_dry):
    """AirPort à (T, w, P) pour un débit d'air sec ``F_dry`` (kg/s)."""
    port = AirPort()
    port.P, port.w = P, w_gkg
    port.h = air_humide.Air_h(T_db=T_C, w=w_gkg)
    port.F_dry = F_dry
    port.F = F_dry * (1.0 + w_gkg / 1000.0)
    port.update_properties()
    return port


def refroidir(amont, T_C):
    """Refroidissement de ``amont`` à ``T_C`` par une batterie froide `AHU.Coil.CoolingCoil` dont la surface
    est à ``T_C`` : sortie saturée à ``T_C`` si l'air y condense, sinon refroidissement sensible.

    Rend (port de sortie, puissance en kW, négative en froid). Deux cas sans échange sont traités avant la
    batterie, qui les rend par une division par zéro : ``T_C`` au-dessus de l'air amont, et air amont saturé
    exactement à ``T_C``.
    """
    w_sat = air_humide.Air_w(T_db=T_C, RH=100, P=amont.P)
    if T_C >= amont.T:
        return amont, 0.0
    if amont.w == w_sat:
        sortie = etat_air(T_C, amont.w, amont.P, amont.F_dry)
        return sortie, (sortie.h - amont.h) * amont.F_dry
    bf = CoolingCoil.Object()
    Air_connect(bf.Inlet, amont)
    bf.T_sat = T_C
    bf.T_target = T_C
    bf.w_target = w_sat
    bf.calculate()
    bf.Outlet.update_properties()
    return bf.Outlet, float(bf.Q_th)


def debit_FAD_ls(F_dry):
    """Débit d'air libre (l/s) d'un débit d'air sec (kg/s), aux conditions FAD (1,00 bar(a), 20 °C, sec)."""
    return F_dry / air_humide.Air_rho_hum(T_db=T_FAD_C, w=0.0, P=P_FAD_PA) * 1000.0


class Object:
    """Sécheur frigorifique d'air comprimé : PDP imposée, récupérateur air/air, condensats.

    Voir la docstring du module (hypothèses et VALIDATION).
    """

    INTERFACE = {
        'titre': 'Sécheur d’air comprimé frigorifique',
        'entrees': ['Inlet'], 'sorties': ['Outlet', 'Condensate_Outlet'],
        'exemple_entrees': [{'fluide': 'air', 'debit_kg_s': 0.5, 't_c': 35.0, 'p_bar': 8.0, 'hr_pct': 100.0}],
        'parametres': [
            {'k': 'PDP_C', 'l': 'Point de rosée sous pression visé (classe 4 ISO 8573-1 : +3 °C)', 'u': '°C',
             'defaut': 3.0},
            {'k': 'T_out_C', 'l': 'Température de sortie d’air sec (réchauffage par le récupérateur)', 'u': '°C',
             'defaut': 20.0},
            {'k': 'eps_recup', 'l': 'Efficacité du récupérateur air/air (vide : sortie à T_out_C)', 'u': '-',
             'defaut': None},
            {'k': 'COP', 'l': 'COP du groupe froid (vide : 5,1 kW pour 450 l/s, Atlas Copco)', 'u': '-',
             'defaut': None},
            {'k': 'dP_bar', 'l': 'Perte de charge du sécheur', 'u': 'bar', 'defaut': 0.09},
        ],
        'choix': [],
        'resultats': [
            {'k': 'Q_evap_kW', 'l': 'Puissance frigorifique à l’évaporateur', 'u': 'kW'},
            {'k': 'Q_recup_kW', 'l': 'Puissance échangée par le récupérateur air/air', 'u': 'kW'},
            {'k': 'P_el_kW', 'l': 'Puissance électrique du groupe froid', 'u': 'kW'},
            {'k': 'Q_rejet_kW', 'l': 'Chaleur rejetée au condenseur', 'u': 'kW'},
            {'k': 'condensate_kg_h', 'l': 'Condensats évacués', 'u': 'kg/h'},
            {'k': 'T_out', 'l': 'Température de sortie d’air sec', 'u': '°C'},
            {'k': 'T_hot_out', 'l': 'Température après pré-refroidissement', 'u': '°C'},
            {'k': 'w_out', 'l': 'Humidité absolue en sortie', 'u': 'g/kg'},
            {'k': 'RH_out', 'l': 'Humidité relative en sortie', 'u': '%'},
            {'k': 'T_dp_atm', 'l': 'Point de rosée équivalent à pression atmosphérique', 'u': '°C'},
            {'k': 'classe_iso8573', 'l': 'Classe ISO 8573-1 (eau) atteinte', 'u': ''},
            {'k': 'F_FAD_ls', 'l': 'Débit d’air libre traité', 'u': 'l/s'},
        ],
    }

    citations = {
        'principe': cite('atlas_copco_2015', section='2.4.1.2', page='46',
                         note='refroidissement, separation, rechauffage par echange entrant/sortant'),
        'puissance': cite('atlas_copco_2015', section='5.3.5', page='117',
                          note='secheur 450 l/s : 5,1 kW, 14,1 kW rejetes, 0,09 bar'),
        'fad': cite('atlas_copco_2015', section='5.2.2-5.3', page='114-115',
                    note='p_FAD = 1,00 bar(a) ; ambiante normale 20 C'),
    }

    def __init__(self):
        self.Timestamp = None  # horloge de la simulation (convention df/Timestamp)
        self.Inlet = AirPort()
        self.Outlet = AirPort()
        self.Condensate_Outlet = FluidPort(fluid='water')
        # consigne et paramètres
        self.PDP_C = 3.0
        self.T_out_C = 20.0
        self.eps_recup = None
        self.COP = None
        self.dP_bar = 0.09
        # résultats
        self.Q_evap_kW = None
        self.Q_recup_kW = None
        self.P_el_kW = None
        self.Q_rejet_kW = None
        self.condensate_kg_h = None
        self.T_out = None
        self.T_hot_out = None
        self.w_out = None
        self.RH_out = None
        self.T_dp_atm = None
        self.classe_iso8573 = None
        self.F_FAD_ls = None
        self.eps_effectif = None
        self.df = None

    @vider_si_refus
    def calculate(self):
        if self.Inlet.h is None or self.Inlet.w is None or (self.Inlet.F is None and self.Inlet.F_dry is None):
            raise ValueError("Sécheur frigorifique : air d'entrée (Inlet : h, w, F) non renseigné")
        P = self.Inlet.P
        F_dry = self.Inlet.F_dry if self.Inlet.F_dry is not None else self.Inlet.F / (1 + self.Inlet.w / 1000.0)
        amont = etat_air(self.Inlet.T, self.Inlet.w, P, F_dry)
        T_in, w_in = amont.T, amont.w
        pdp = float(self.PDP_C)
        if pdp <= 0:
            raise ValueError(f"Sécheur frigorifique : PDP_C = {pdp} °C, l'eau gèlerait dans l'évaporateur ; "
                             "au-dessous de 0 °C, prendre un sécheur par adsorption (AdsorptionDryer)")
        if self.eps_recup is not None and not 0 <= float(self.eps_recup) <= 1:
            raise ValueError(f"Sécheur frigorifique : eps_recup = {self.eps_recup}, attendu entre 0 et 1")
        if self.COP is not None and not float(self.COP) > 0:
            raise ValueError(f"Sécheur frigorifique : COP = {self.COP}, attendu strictement positif")
        if T_in < pdp:
            raise ValueError(f"Sécheur frigorifique : air d'entrée à {T_in} °C, sous la PDP visée {pdp} °C")

        # air sec en sortie d'évaporateur : saturé à la PDP (ou inchangé s'il est déjà plus sec)
        w_c = min(w_in, air_humide.Air_w(T_db=pdp, RH=100, P=P))
        froid = etat_air(pdp, w_c, P, F_dry)

        # récupérateur, côté froid (réchauffage sensible) : consigne T_out_C ou efficacité
        if self.eps_recup is not None:
            T_co = pdp + float(self.eps_recup) * (T_in - pdp)
        else:
            T_co = min(float(self.T_out_C), T_in)
        T_co = max(T_co, pdp)
        self.eps_effectif = (T_co - pdp) / (T_in - pdp) if T_in > pdp else 0.0
        bc = HeatingCoil.Object()
        Air_connect(bc.Inlet, froid)
        bc.To_target = T_co
        bc.calculate()
        self.Q_recup_kW = float(bc.Q_th)

        # récupérateur, côté chaud : même puissance cédée, condensation comprise
        def ecart(T):
            return F_dry * (amont.h - refroidir(amont, T)[0].h) - self.Q_recup_kW
        if self.Q_recup_kW > 0:
            T_ho = brentq(ecart, pdp, T_in, xtol=1e-6)
        else:
            T_ho = T_in
        chaud = refroidir(amont, T_ho)[0]
        self.T_hot_out = T_ho

        # évaporateur : refroidissement à la PDP
        self.Q_evap_kW = -refroidir(chaud, pdp)[1]

        # condensats (récupérateur + évaporateur), à la PDP sous la pression de ligne
        m_cond = F_dry * (w_in - w_c) / 1000.0
        self.condensate_kg_h = m_cond * 3600.0
        c = self.Condensate_Outlet
        c.fluid = 'water'
        c.P = P
        c.T = pdp + 273.15
        c.h = PropsSI('H', 'P', P, 'T', pdp + 273.15, 'water')
        c.F = m_cond

        # sortie d'air sec
        sortie = bc.Outlet
        self.Outlet.P = P - float(self.dP_bar) * 1e5
        self.Outlet.w = sortie.w
        self.Outlet.h = sortie.h
        self.Outlet.F_dry = F_dry
        self.Outlet.F = F_dry * (1 + sortie.w / 1000.0)
        self.Outlet.update_properties()
        self.T_out = self.Outlet.T
        self.w_out = self.Outlet.w
        self.RH_out = self.Outlet.RH
        self.T_dp_atm = air_humide.Air_T_dp(w=self.w_out, P=P_ATM) if self.w_out > 0 else None
        self.classe_iso8573 = classe_point_de_rosee(pdp)

        # groupe froid
        self.F_FAD_ls = debit_FAD_ls(F_dry)
        if self.COP is not None:
            self.P_el_kW = self.Q_evap_kW / float(self.COP)
        else:
            self.P_el_kW = PUISSANCE_SPECIFIQUE_KW_PAR_LS * self.F_FAD_ls
        self.Q_rejet_kW = self.Q_evap_kW + self.P_el_kW

        self.df = pd.DataFrame({'Sécheur frigorifique': [
            self.Timestamp, T_in, w_in, P, pdp, self.T_hot_out, self.T_out, self.w_out, self.RH_out, self.T_dp_atm,
            self.classe_iso8573, self.eps_effectif, self.Q_recup_kW, self.Q_evap_kW, self.P_el_kW,
            self.Q_rejet_kW, self.condensate_kg_h, self.F_FAD_ls, self.Outlet.P]},
            index=['Timestamp', 'T entrée (°C)', 'w entrée (g/kg)', 'P entrée (Pa)', 'PDP (°C)', 'T après récupérateur (°C)',
                   'T sortie (°C)', 'w sortie (g/kg)', 'HR sortie (%)', 'Point de rosée atmosphérique (°C)',
                   'Classe ISO 8573-1', 'Efficacité du récupérateur', 'Q récupérateur (kW)',
                   'Q évaporateur (kW)', 'P électrique (kW)', 'Q rejetée (kW)', 'Condensats (kg/h)',
                   'Débit FAD (l/s)', 'P sortie (Pa)'])
        return self.df
