"""ConvectiveDryer -- sécheur convectif de procédé, avec recyclage d'air (BILAN).

    air neuf 1 --(mélange)--> 2 --[réchauffeur]--> 3 --[séchoir]--> 4 --> rejet
                   ^------------------ recyclage r -----------------|

Bilans en régime permanent, par kg d'air SEC (h et w de l'air humide) :

    eau évaporée    E  = Fs (X1 - X2)              X = x/(1 - x), Fs = F (1 - x1)
    eau             w4 = w3 + E/Ga                 w3 = (1-r) w1 + r w4
    énergie         Ga (h3 - h4) = Fs cs (Tp2 - Tp1) + Fs cw (X2 Tp2 - X1 Tp1) + pertes
    réchauffeur     Q  = Ga (h3 - (1-r) h1 - r h4)
    air rejeté      Ga (1 - r)                     (Perry : X/Wa = (w4-w3)/(w4-w1))

Deux modes : ``debit`` (température de sortie d'air imposée -> débit d'air) et
``temperature_sortie`` (débit d'air neuf porté par Inlet -> température de
sortie). Le recyclage est donné par son taux r, ou par l'humidité voulue à
l'entrée du séchoir (r en découle).

Inlet = air neuf, Outlet = air rejeté (AirPort : F air humide kg/s, w g/kg air
sec, h kJ/kg air sec). Psychrométrie : ``AHU.air_humide``, réutilisée.
L'enthalpie de l'eau liquide vient de CoolProp.

NON TRAITÉS (déclarés) : cinétique et durée de séchage, eau liée (chaleur de
sorption), surface ou longueur du séchoir (tambour, bande), puissance des
ventilateurs. Un air sorti au-delà de la saturation est refusé.
``SprayDryer`` reste la classe de l'atomisation.

VALIDATION (test/Reference/test_perry_2008_secheur_convectif.py, 22/12/2026)
---------------------------------------------------------------------------
Perry & Green, *Perry's Chemical Engineers' Handbook*, 8e éd. 2008 :
  Example 15 p. 12-26 à 12-28, sécheur de feuille, 100 kg/h à 20 % d'eau
  séchés à 1 % par 1 000 kg/h d'air à 170 °C (calculé / publié) :
    eau évaporée 19,19 / 19,2 kg/h ; humidité de sortie 0,02938 / 0,0294 ;
    air sorti à 106,5 / 106 °C.
  Example 6 p. 12-12 et 12-13, sécheur à recyclage, 100 lb/h d'eau, air entrant
  à 180 °F (bulbe humide 110 °F), sortant à 140 °F, air neuf 75 °F et 60 % :
    air sec 10 098 / 10 000 lb/h (+1,0 %) ; 2 896 / 2 850 ft3/min (+1,6 %) ;
    part rejetée 0,2452 / 0,247 (-0,7 %) ; réchauffeur 143 980 / 146 000 Btu/h
    (-1,4 %).
  Écarts de l'exemple 6 : la source lit ses humidités et enthalpies sur un
  diagramme (H3 0,0418 pour 0,04161 calculé, H4 0,0518 pour 0,05151). Elle
  néglige la chauffe du produit : rejoué avec un produit entrant et sortant au
  bulbe humide.
"""
import pandas as pd

from AHU.AirPort.AirPort import AirPort
from AHU.air_humide import air_humide
from ThermodynamicCycles.FluidPort.FluidPort import ThermoPropsSI
from ThermodynamicCycles.References import cite
from ThermodynamicCycles.results_frame import vider_si_refus

CITATION = cite('perry_2008', chapter='12', page='12-12 à 12-13 et 12-26 à 12-28')


def _h_eau(T_degC):
    """Enthalpie de l'eau liquide saturée, kJ/kg (0 à 0 °C, comme l'air humide)."""
    return ThermoPropsSI('H', 'T', T_degC + 273.15, 'Q', 0, 'Water') / 1000.0


def _nombre(nom, valeur, mini=None, strict=False):
    if valeur is None:
        raise ValueError("ConvectiveDryer : %s est à renseigner." % nom)
    valeur = float(valeur)
    if mini is not None and (valeur < mini or (strict and valeur == mini)):
        raise ValueError("ConvectiveDryer : %s = %g hors domaine (%s %g attendu)."
                         % (nom, valeur, '>' if strict else '>=', mini))
    return valeur


class Object:
    """Sécheur convectif (voir la docstring du module)."""

    # Interface déclarée (energysystemmodels.interface) : purement descriptive, sans effet sur le calcul.
    # Valeurs proposées : Perry 2008, Example 15 p. 12-26.
    INTERFACE = {
        'titre': 'Sécheur convectif de procédé (bilan, recyclage d\'air)',
        'entrees': ['Inlet'], 'sorties': ['Outlet'],
        'parametres': [
            {'k': 'F_produit_kg_s', 'l': 'Débit de produit humide en entrée', 'u': 'kg/s', 'defaut': 0.0278},
            {'k': 'x_eau_in', 'l': "Teneur en eau du produit en entrée (base humide)", 'u': '-', 'defaut': 0.20},
            {'k': 'x_eau_out', 'l': "Teneur en eau du produit en sortie (base humide)", 'u': '-', 'defaut': 0.01},
            {'k': 'cp_solide_J_kgK', 'l': 'Chaleur massique du solide sec', 'u': 'J/kg/K', 'defaut': 2500.0},
            {'k': 'T_produit_in_degC', 'l': 'Température du produit en entrée', 'u': '°C', 'defaut': 20.0},
            {'k': 'T_produit_out_degC', 'l': 'Température du produit en sortie', 'u': '°C', 'defaut': 90.0},
            {'k': 'T_air_sechoir_degC', 'l': "Température de l'air à l'entrée du séchoir", 'u': '°C', 'defaut': 170.0},
            {'k': 'T_air_sortie_degC', 'l': "Température de l'air en sortie (mode débit)", 'u': '°C', 'defaut': 106.0},
            {'k': 'taux_recyclage', 'l': "Part d'air recyclée", 'u': '-', 'defaut': 0.0},
            {'k': 'w_air_sechoir_gkg', 'l': "Humidité visée à l'entrée du séchoir (recyclage par l'humidité)",
             'u': 'g/kg air sec', 'defaut': None},
            {'k': 'Q_pertes_W', 'l': 'Pertes thermiques du séchoir', 'u': 'W', 'defaut': 0.0},
        ],
        'choix': [
            {'k': 'mode', 'l': 'Grandeur cherchée', 'options': ['debit', 'temperature_sortie'], 'defaut': 'debit'},
            {'k': 'recyclage', 'l': 'Recyclage donné par', 'options': ['taux', 'humidite'], 'defaut': 'taux'},
        ],
        'resultats': [
            {'k': 'E_kg_s', 'l': 'Eau évaporée', 'u': 'kg/s'},
            {'k': 'F_produit_sec_kg_s', 'l': 'Débit de produit séché', 'u': 'kg/s'},
            {'k': 'Ga_kg_s', 'l': "Débit d'air sec dans le séchoir", 'u': 'kg/s'},
            {'k': 'Ga_neuf_kg_s', 'l': "Débit d'air neuf (air sec)", 'u': 'kg/s'},
            {'k': 'V_sechoir_m3_s', 'l': "Débit volumique à l'entrée du séchoir", 'u': 'm3/s'},
            {'k': 'r_recyclage', 'l': "Part d'air recyclée", 'u': '-'},
            {'k': 'T_air_out_degC', 'l': "Température de l'air en sortie", 'u': '°C'},
            {'k': 'w_air_out_gkg', 'l': "Humidité absolue de l'air en sortie", 'u': 'g/kg air sec'},
            {'k': 'RH_out_pct', 'l': "Humidité relative de l'air en sortie", 'u': '%'},
            {'k': 'Q_rechauffeur_kW', 'l': 'Puissance du réchauffeur', 'u': 'kW'},
            {'k': 'consommation_kJ_kg', 'l': "Consommation spécifique (chaleur / eau évaporée)", 'u': 'kJ/kg'},
        ],
    }

    def __init__(self):
        self.Timestamp = None
        self.Inlet = AirPort()
        self.Outlet = AirPort()
        self.mode = 'debit'
        self.recyclage = 'taux'
        self.F_produit_kg_s = None
        self.x_eau_in = None
        self.x_eau_out = None
        self.cp_solide_J_kgK = None
        self.T_produit_in_degC = None
        self.T_produit_out_degC = None
        self.T_air_sechoir_degC = None
        self.T_air_sortie_degC = None
        self.taux_recyclage = 0.0
        self.w_air_sechoir_gkg = None
        self.Q_pertes_W = 0.0

        self.E_kg_s = None
        self.F_produit_sec_kg_s = None
        self.Ga_kg_s = None
        self.Ga_neuf_kg_s = None
        self.V_sechoir_m3_s = None
        self.r_recyclage = None
        self.w_air_in_gkg = None
        self.T_air_out_degC = None
        self.w_air_out_gkg = None
        self.RH_out_pct = None
        self.Q_rechauffeur_kW = None
        self.consommation_kJ_kg = None
        self.df = []

    def _produit(self):
        """(E, Fs, demande de chaleur du produit et pertes en kW, eau liquide comprise)."""
        F = _nombre('F_produit_kg_s', self.F_produit_kg_s, 0.0, True)
        x1, x2 = _nombre('x_eau_in', self.x_eau_in, 0.0), _nombre('x_eau_out', self.x_eau_out, 0.0)
        if not x2 < x1 < 1.0:
            raise ValueError("ConvectiveDryer : il faut 0 <= x_eau_out < x_eau_in < 1 (reçu %g et %g)." % (x2, x1))
        cs = _nombre('cp_solide_J_kgK', self.cp_solide_J_kgK, 0.0) / 1000.0
        T1, T2 = _nombre('T_produit_in_degC', self.T_produit_in_degC), _nombre('T_produit_out_degC', self.T_produit_out_degC)
        Fs = F * (1.0 - x1)
        X1, X2 = x1 / (1.0 - x1), x2 / (1.0 - x2)
        demande = (Fs * cs * (T2 - T1) + Fs * (X2 * _h_eau(T2) - X1 * _h_eau(T1))
                   + _nombre('Q_pertes_W', self.Q_pertes_W, 0.0) / 1000.0)
        self.F_produit_sec_kg_s = Fs * (1.0 + X2)
        return Fs * (X1 - X2), demande

    @vider_si_refus
    def calculate(self):
        if self.mode not in ('debit', 'temperature_sortie'):
            raise ValueError("ConvectiveDryer : mode %r inconnu (debit, temperature_sortie)." % (self.mode,))
        if self.recyclage not in ('taux', 'humidite'):
            raise ValueError("ConvectiveDryer : recyclage %r inconnu (taux, humidite)." % (self.recyclage,))
        E, demande = self._produit()
        P = self.Inlet.P
        w1 = _nombre('Inlet.w', self.Inlet.w, 0.0) / 1000.0
        h1 = _nombre('Inlet.h', self.Inlet.h)
        T3 = _nombre('T_air_sechoir_degC', self.T_air_sechoir_degC)
        r = w3 = None
        if self.recyclage == 'taux':
            r = _nombre('taux_recyclage', self.taux_recyclage, 0.0)
            if r >= 1.0:
                raise ValueError("ConvectiveDryer : taux_recyclage = %g ; sans air neuf (>= 1), l'eau évaporée "
                                 "ne sort pas." % r)
        else:
            w3 = _nombre('w_air_sechoir_gkg', self.w_air_sechoir_gkg, 0.0) / 1000.0
            if w3 < w1:
                raise ValueError("ConvectiveDryer : humidité visée %.2f g/kg inférieure à celle de l'air neuf "
                                 "(%.2f g/kg), le recyclage ne peut qu'humidifier." % (w3 * 1e3, w1 * 1e3))

        def h(T, w):
            return air_humide.Air_h(T_db=T, w=w * 1000.0)

        if self.mode == 'debit':
            T4 = _nombre('T_air_sortie_degC', self.T_air_sortie_degC)
            # y = 1/Ga : h(T, w) est affine en w, donc le bilan d'énergie est affine en y
            k = 0.0 if r is None else r / (1.0 - r)
            base = w1 if w3 is None else w3
            v3, v4 = 2501.0 + 1.86 * T3, 2501.0 + 1.86 * T4        # dh/dw de Air_h
            pente = E * (k * v3 - (k + 1.0) * v4) - demande
            ecart = h(T3, base) - h(T4, base)
            if ecart <= 0.0 or pente >= 0.0:
                raise ValueError("ConvectiveDryer : aucun débit d'air ne ferme le bilan entre %.1f et %.1f °C ; "
                                 "l'air doit se refroidir en cédant la chaleur du séchage." % (T3, T4))
            Ga = -pente / ecart
            w3 = base + k * E / Ga
            w4 = w3 + E / Ga
            r = (w3 - w1) / (w4 - w1)
        else:
            F_neuf = _nombre('Inlet.F', self.Inlet.F, 0.0, True) / (1.0 + w1)
            w4 = w1 + E / F_neuf
            if r is None:
                if w3 >= w4:
                    raise ValueError("ConvectiveDryer : humidité visée %.2f g/kg inatteignable, l'air neuf donné "
                                     "limite la sortie à %.2f g/kg." % (w3 * 1e3, w4 * 1e3))
                r = (w3 - w1) / (w4 - w1)
            w3 = (1.0 - r) * w1 + r * w4
            Ga = F_neuf / (1.0 - r)
            T4 = air_humide.Air_T_db(h=h(T3, w3) - demande / Ga, w=w4 * 1000.0)
        h3, h4 = h(T3, w3), h(T4, w4)
        RH4 = air_humide.Air_RH(T_db=T4, w=w4 * 1000.0, P=P) if T4 > -100.0 else float('inf')
        if RH4 > 100.0:
            raise ValueError("ConvectiveDryer : air de sortie au-delà de la saturation (%.1f °C, %.1f g/kg) : "
                             "augmenter le débit ou la température d'air, ou réduire le recyclage." % (T4, w4 * 1e3))
        self.E_kg_s = E
        self.Ga_kg_s, self.r_recyclage = Ga, r
        self.Ga_neuf_kg_s = Ga * (1.0 - r)
        # ASHRAE Fundamentals 2021 ch. 1 éq. (28), constantes du module air_humide
        Ra, Rv = air_humide.R_AIR_SEC_ASHRAE, air_humide.R_VAPEUR_ASHRAE
        self.V_sechoir_m3_s = Ga * Ra * (T3 + 273.15) * (1.0 + Rv / Ra * w3) / P
        self.w_air_in_gkg, self.w_air_out_gkg = w3 * 1000.0, w4 * 1000.0
        self.T_air_out_degC, self.RH_out_pct = T4, RH4
        self.Q_rechauffeur_kW = Ga * (h3 - (1.0 - r) * h1 - r * h4)
        if self.Q_rechauffeur_kW < 0.0:
            raise ValueError("ConvectiveDryer : l'air mélangé est plus chaud que l'entrée du séchoir demandée "
                             "(%.1f °C) ; un refroidissement serait nécessaire." % T3)
        self.consommation_kJ_kg = self.Q_rechauffeur_kW / E

        if self.mode == 'debit':
            self.Inlet.F = self.Ga_neuf_kg_s * (1.0 + w1)
        self.Inlet.F_dry = self.Ga_neuf_kg_s
        self.Outlet.P, self.Outlet.w, self.Outlet.h = P, self.w_air_out_gkg, h4
        self.Outlet.F_dry = self.Ga_neuf_kg_s
        self.Outlet.F = self.Ga_neuf_kg_s * (1.0 + w4)
        self.Outlet.update_properties()
        self.df = pd.DataFrame({'ConvectiveDryer': [
            self.Timestamp, E, self.F_produit_sec_kg_s, Ga, self.Ga_neuf_kg_s, r, T3, self.w_air_in_gkg, T4,
            self.w_air_out_gkg, RH4, self.V_sechoir_m3_s, self.Q_rechauffeur_kW, self.consommation_kJ_kg]},
            index=['Timestamp', 'E_kg_s', 'F_produit_sec_kg_s', 'Ga_kg_s', 'Ga_neuf_kg_s', 'r_recyclage',
                   'T_air_in_degC', 'w_air_in_gkg', 'T_air_out_degC', 'w_air_out_gkg', 'RH_out_pct',
                   'V_sechoir_m3_s', 'Q_rechauffeur_kW', 'consommation_kJ_kg'])
