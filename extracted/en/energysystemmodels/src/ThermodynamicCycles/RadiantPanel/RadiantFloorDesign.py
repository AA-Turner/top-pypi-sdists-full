"""RadiantFloorDesign -- plancher chauffant ou rafraîchissant à eau (DESIGN).

Du flux demandé à la température d'eau :

    q = qr + qc
    qr = 5e-8 [(tp + 273,15)^4 - (AUST + 273,15)^4]                  (éq. 5)
    qc = 2,13 |tp - ta|^0,31 (tp - ta)      plancher chauffant       (éq. 10)
    qc = 0,87 |tp - ta|^0,25 (tp - ta)      plancher rafraîchissant  (éq. 9b)

    td = ta + (tp - ta) M / (2 W eta + Do) + q (rp + rc)             (éq. 19)
    eta = tanh(f W) / (f W) ; f = [q / (m (tp - ta) somme(ki xi))]^0,5   (éq. 20a, 21)
    m = 2 + rc / (2 rp) ; 2 W = M - Do ; rp = (xp - Do/2) / kp       (éq. 15a)
    tw = (q + qb) M rt + td ; rt = ln(Do/Di) / (2 pi kt)             (éq. 16a, 22)

q flux utile vers la pièce (> 0 chauffage) ; qb pertes arrière ; tp température
de surface ; tw température MOYENNE de l'eau ; ta air ; AUST moyenne surfacique
des autres parois ; M pas des tubes ; xp profondeur de l'axe des tubes.

SOURCE : ASHRAE Handbook, HVAC Systems and Equipment 2008 (SI), ch. 6,
p. 6.3 à 6.10 ; écarts d'eau usuels de 10 K en chauffage et 3 K en
rafraîchissement p. 6.11.

HYPOTHÈSES ET LIMITES
* Tubes noyés dans la dalle : rs négligée (p. 6.6). Émissivités voisines de 0,9
  (constante 5e-8 de l'éq. 5).
* Convection établie pour De = 4,91 m (p. 6.4) ; très grandes salles exclues.
* Résistance de film de l'eau non comptée dans rt (éq. 16a, tube non métallique).
* Aucun contrôle de condensation ni de température maximale de surface : à faire
  par l'utilisateur en comparant tp au point de rosée et à la limite de confort.

VALIDATION (test/Reference/test_ashrae_2008_plancher_chauffant.py, 22/12/2026)
-----------------------------------------------------------------------------
Example 1 p. 6.9-6.10 (lecture d'abaque, Fig. 9) : M = 300 mm, ru = 0,09.
Température de surface, calculé / publié :
  chauffage 130 W/m2, air 20 °C, AUST 19 °C            32,47 / 32 °C
  rafraîchissement 50 W/m2, air 24,5 °C, AUST 25 °C
      convection = 'eq10'                              19,08 / 19,5 °C
      convection = 'ashrae' (éq. 9b, défaut)           17,23 / 19,5 °C
Écart déclaré de -2,3 K en rafraîchissement : le texte p. 6.4 et la Fig. 9
prescrivent l'éq. 9b pour un plancher froid, mais l'exemple lit la courbe de
l'éq. 10. Le défaut suit le texte ; il est aussi le plus prudent (surface plus
froide, donc risque de condensation plus grand).

NON VALIDÉ : la température d'eau (éq. 19 à 22). L'exemple publie 50 °C (chaud)
et 13,5 °C (froid) sans donner la conductivité de la dalle ni le tube. Avec un
tube PEX 20/16 et ru = 0,09, le modèle rend 52,8 à 45,9 °C pour une dalle de 0,7
à 1,8 W/(m.K) : l'ordre de grandeur est cohérent, ce n'est pas une validation.
"""
import math

import pandas as pd
from scipy.optimize import brentq

from ThermodynamicCycles.FluidPort.FluidPort import ThermoPropsSI
from ThermodynamicCycles.References import cite
from ThermodynamicCycles.results_frame import vider_si_refus

CITATION = cite('ashrae_hvac_systems_equipment_2008', chapter='6', page='6.3-6.11', note='éq. 5, 9b, 10, 14 à 22')

CONVECTIONS = ('ashrae', 'eq10')
#: encadrement de recherche de la température de surface, °C (limite numérique, pas une limite d'emploi)
TP_MIN, TP_MAX = -50.0, 150.0


def flux_surface(tp, ta, aust, convection='ashrae'):
    """(qr, qc) en W/m2 au plancher ; 'eq10' applique l'éq. 10 aussi en rafraîchissement."""
    if convection not in CONVECTIONS:
        raise ValueError("convection %r inconnue (admis : %s)." % (convection, ', '.join(CONVECTIONS)))
    qr = 5e-8 * ((tp + 273.15) ** 4 - (aust + 273.15) ** 4)
    dt = tp - ta
    if dt >= 0.0 or convection == 'eq10':
        return qr, 2.13 * abs(dt) ** 0.31 * dt
    return qr, 0.87 * abs(dt) ** 0.25 * dt


def temperature_surface(q, ta, aust, convection='ashrae'):
    """Température de surface tp (°C) qui donne le flux q."""
    ecart = lambda tp: sum(flux_surface(tp, ta, aust, convection)) - q
    if ecart(TP_MIN) * ecart(TP_MAX) > 0.0:
        raise ValueError("flux %.0f W/m2 hors de portée d'un plancher (surface hors de %.0f à %.0f °C)."
                         % (q, TP_MIN, TP_MAX))
    return brentq(ecart, TP_MIN, TP_MAX, xtol=1e-10)


class Object:
    """Dimensionnement d'un plancher à eau (sans port : débit et températures sont des résultats)."""
    # Interface déclarée (energysystemmodels.interface) : purement descriptive, sans effet sur le calcul.
    INTERFACE = {
        'titre': 'Plancher chauffant / rafraîchissant (dimensionnement)',
        'entrees': [], 'sorties': [],
        'parametres': [
            {'k': 'q_W_m2', 'l': 'Flux utile vers la pièce (négatif = rafraîchissement)', 'u': 'W/m2', 'defaut': None},
            {'k': 'ta_degC', 'l': "Température d'air", 'u': '°C', 'defaut': 20.0},
            {'k': 'AUST_degC', 'l': 'Température moyenne des autres parois (vide = air)', 'u': '°C', 'defaut': None},
            {'k': 'surface_m2', 'l': 'Surface active', 'u': 'm2', 'defaut': None},
            {'k': 'M_m', 'l': 'Pas des tubes', 'u': 'm', 'defaut': None},
            {'k': 'Do_m', 'l': 'Diamètre extérieur du tube', 'u': 'm', 'defaut': None},
            {'k': 'Di_m', 'l': 'Diamètre intérieur du tube', 'u': 'm', 'defaut': None},
            {'k': 'kt_W_mK', 'l': 'Conductivité du tube (0,38 : PEX, Table 2)', 'u': 'W/(m.K)', 'defaut': 0.38},
            {'k': 'xp_m', 'l': "Profondeur de l'axe des tubes", 'u': 'm', 'defaut': None},
            {'k': 'kp_W_mK', 'l': 'Conductivité de la dalle', 'u': 'W/(m.K)', 'defaut': None},
            {'k': 'xc_m', 'l': 'Épaisseur du revêtement', 'u': 'm', 'defaut': 0.0},
            {'k': 'kc_W_mK', 'l': 'Conductivité du revêtement', 'u': 'W/(m.K)', 'defaut': None},
            {'k': 'qb_W_m2', 'l': 'Pertes arrière et de rive (signe de q)', 'u': 'W/m2', 'defaut': 0.0},
            {'k': 'delta_T_eau_K', 'l': "Écart départ/retour d'eau (vide = 10 K chaud, 3 K froid)", 'u': 'K',
             'defaut': None},
            {'k': 'P_bar', 'l': "Pression absolue de l'eau", 'u': 'bar', 'defaut': 2.0},
        ],
        'choix': [
            {'k': 'convection', 'l': 'Convection en rafraîchissement (ashrae = éq. 9b)', 'options': ['ashrae', 'eq10'],
             'defaut': 'ashrae'},
        ],
        'resultats': [
            {'k': 'tp_degC', 'l': 'Température de surface', 'u': '°C'},
            {'k': 'tw_degC', 'l': "Température moyenne de l'eau", 'u': '°C'},
            {'k': 'T_depart_degC', 'l': 'Température de départ', 'u': '°C'},
            {'k': 'T_retour_degC', 'l': 'Température de retour', 'u': '°C'},
            {'k': 'F_kg_s', 'l': "Débit d'eau", 'u': 'kg/s'},
            {'k': 'Q_utile_W', 'l': 'Puissance utile', 'u': 'W'},
            {'k': 'ru_m2K_W', 'l': 'Résistance caractéristique du panneau', 'u': 'm2.K/W'},
            {'k': 'rendement_ailette', 'l': "Efficacité d'ailette", 'u': '-'},
        ],
    }

    def __init__(self):
        self.Timestamp = None
        self.q_W_m2 = None
        self.ta_degC = 20.0
        self.AUST_degC = None
        self.surface_m2 = None
        self.M_m = None
        self.Do_m = None
        self.Di_m = None
        self.kt_W_mK = 0.38
        self.xp_m = None
        self.kp_W_mK = None
        self.xc_m = 0.0
        self.kc_W_mK = None
        self.qb_W_m2 = 0.0
        self.delta_T_eau_K = None
        self.P_bar = 2.0
        self.convection = 'ashrae'
        self.qr_W_m2 = None
        self.qc_W_m2 = None
        self.tp_degC = None
        self.td_degC = None
        self.tw_degC = None
        self.T_depart_degC = None
        self.T_retour_degC = None
        self.F_kg_s = None
        self.Q_utile_W = None
        self.ru_m2K_W = None
        self.rendement_ailette = None
        self.df = []

    def _controler(self):
        for k in ('surface_m2', 'M_m', 'Do_m', 'Di_m', 'kt_W_mK', 'xp_m', 'kp_W_mK', 'P_bar'):
            v = getattr(self, k)
            if v is None or not v > 0.0:
                raise ValueError("plancher : %s strictement positif attendu (reçu %r)." % (k, v))
        if not self.q_W_m2:
            raise ValueError("plancher : flux q_W_m2 non nul attendu (reçu %r)." % (self.q_W_m2,))
        if self.qb_W_m2 * self.q_W_m2 < 0.0:
            raise ValueError("plancher : qb_W_m2 doit porter le signe de q_W_m2 (pertes en chauffage > 0, "
                             "gains en rafraîchissement < 0).")
        if not self.Di_m < self.Do_m < self.M_m:
            raise ValueError("plancher : Di < Do < M attendu (reçu %g, %g, %g m)." % (self.Di_m, self.Do_m, self.M_m))
        if not self.xp_m > self.Do_m / 2.0:
            raise ValueError("plancher : profondeur xp (%g m) supérieure au rayon du tube attendue (éq. 15a)."
                             % self.xp_m)
        if self.xc_m < 0.0 or (self.xc_m > 0.0 and not (self.kc_W_mK and self.kc_W_mK > 0.0)):
            raise ValueError("plancher : revêtement d'épaisseur positive et de conductivité kc_W_mK connue attendu.")
        if self.delta_T_eau_K is not None and not self.delta_T_eau_K > 0.0:
            raise ValueError("plancher : delta_T_eau_K strictement positif attendu (reçu %r)." % self.delta_T_eau_K)

    @vider_si_refus
    def calculate(self):
        self._controler()
        q, ta, M, Do = self.q_W_m2, self.ta_degC, self.M_m, self.Do_m
        aust = ta if self.AUST_degC is None else self.AUST_degC
        self.tp_degC = tp = temperature_surface(q, ta, aust, self.convection)
        if (tp - ta) * q <= 0.0:
            raise ValueError("plancher : surface à %.1f °C pour un flux de %.0f W/m2 et un air à %.1f °C ; l'écart "
                             "surface-air s'oppose au flux et l'éq. 21 ne s'applique pas." % (tp, q, ta))
        self.qr_W_m2, self.qc_W_m2 = flux_surface(tp, ta, aust, self.convection)
        rp = (self.xp_m - Do / 2.0) / self.kp_W_mK
        rc = self.xc_m / self.kc_W_mK if self.xc_m else 0.0
        rt = math.log(Do / self.Di_m) / (2.0 * math.pi * self.kt_W_mK)
        self.ru_m2K_W = rt * M + rp + rc                                                       # éq. 14
        W = (M - Do) / 2.0
        kx = self.kp_W_mK * self.xp_m + (self.kc_W_mK * self.xc_m if self.xc_m else 0.0)
        fW = W * math.sqrt(q / ((2.0 + rc / (2.0 * rp)) * (tp - ta) * kx))
        self.rendement_ailette = eta = math.tanh(fW) / fW
        self.td_degC = ta + (tp - ta) * M / (2.0 * W * eta + Do) + q * (rp + rc)
        self.tw_degC = (q + self.qb_W_m2) * M * rt + self.td_degC
        dT = self.delta_T_eau_K or (10.0 if q > 0.0 else 3.0)                                  # p. 6.11
        signe = 1.0 if q > 0.0 else -1.0
        self.T_depart_degC = self.tw_degC + signe * dT / 2.0
        self.T_retour_degC = self.tw_degC - signe * dT / 2.0
        if self.T_depart_degC <= 0.0:
            raise ValueError("plancher : départ d'eau à %.1f °C, l'eau gèle ; réduire le flux, le pas ou la "
                             "résistance." % self.T_depart_degC)
        h = [ThermoPropsSI('H', 'P', self.P_bar * 1e5, 'T', t + 273.15, 'Water')
             for t in (self.T_depart_degC, self.T_retour_degC)]
        self.Q_utile_W = q * self.surface_m2
        self.F_kg_s = (q + self.qb_W_m2) * self.surface_m2 / (h[0] - h[1])
        self.df = pd.DataFrame({'RadiantFloorDesign': [
            self.Timestamp, q, self.qr_W_m2, self.qc_W_m2, tp, self.ru_m2K_W, eta, self.td_degC, self.tw_degC,
            self.T_depart_degC, self.T_retour_degC, self.F_kg_s, self.Q_utile_W]},
            index=['Timestamp', 'q_W_m2', 'qr_W_m2', 'qc_W_m2', 'tp_degC', 'ru_m2K_W', 'rendement_ailette',
                   'td_degC', 'tw_degC', 'T_depart_degC', 'T_retour_degC', 'F_kg_s', 'Q_utile_W'])
