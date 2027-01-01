"""FanCoilDesign -- ventilo-convecteur : débit d'air et puissance de batterie (DESIGN).

De la charge du local au matériel, par bilans sur l'air sec (débit ma) :

    débit d'air            Qs = ma [h(Ta, Ws) - h(Ts, Ws)]
    vapeur du local        ml = Ql / L(Ta)
    mélange                hm, Wm : air neuf + reprise
    ventilateur            P = V dp / eta, entièrement cédée à l'air, avant la batterie
    batterie froide        Q = ma [(hf - hs) - (Wf - Ws) hc]     condensats à Tc
    batterie chaude        Q = ma [(hs - hf) - (Ws - Wf) he]     eau d'humidification à Tc

En froid, l'humidité du local est un RÉSULTAT (Wa = Ws + ml/ma) ; en chaud elle
est une consigne, tenue par un humidificateur (Ws = Wa - ml/ma). Le débit d'air
se déduit de la température de soufflage, ou s'impose (même ventilateur l'hiver)
et la température de soufflage devient le résultat.

SOURCE : Vedavarz, Kumar et Hussain, HVAC Handbook of Heating, Ventilation and
Air Conditioning for Design and Implementation, Industrial Press 2007, ch. 3,
Example 9 D (« 4-pipe fan coil units ») p. 3-10 à 3-14. Psychrométrie :
AHU.air_humide.

HYPOTHÈSES ET LIMITES
* Pression atmosphérique normale (101 325 Pa) ; air neuf introduit au ventilo.
* La batterie n'est pas dimensionnée en surface : ce module donne la puissance
  et les états d'air. AHU.Coil traite l'échange.
* Volume du ventilateur pris à l'état du local, comme la source.

VALIDATION (test/Reference/test_vedavarz_2007_ventilo_convecteur.py, 22/12/2026)
-------------------------------------------------------------------------------
FROID, air 95 °F / 37,5 %, local 75 °F, soufflage saturé à 55 °F, calculé / publié :
                          local A                local B
  débit d'air (cfm)       2799 / 2727  +2,6 %    2240 / 2182  +2,7 %
  humidité du local (%)   50,6 / 50              51,0 / 50,85
  ventilateur (kW)        0,82 / 0,80            0,66 / 0,64
  batterie (Btu/h)        87562 / 83468  +4,9 %  71423 / 68580  +4,1 %
Causes de l'écart, toutes dans la source : facteur 1,10 Btu/(h.cfm.°F) arrondi ;
hs = 23,30 dans le calcul pour 23,20 dans sa propre table ; ventilateur en kW
multiplié par 2545, facteur des hp. Le bilan des charges publiées du local A
(60000 + 2000 + air neuf + ventilateur - condensats) donne 87,9e3 Btu/h : le
module referme ce bilan, le résultat imprimé non.

CHAUD, air 7 °F, débit d'air et masse d'air neuf de la source imposés :
  soufflage (°F)          91,4 / 91              90,4 / 90
  humidification (lb/h)   18,6 / 19,17  -2,8 %   14,9 / 15,33  -3,0 %
  batterie (MBH)          106 / 124              84 / 97         NON REPRODUIT
La source prend 26,42 Btu/lb pour l'air du local à 75 °F et 50 %, contre 28,15
en été au même état, et AJOUTE l'enthalpie de l'eau d'humidification au lieu de
la retrancher. Ces deux erreurs rejouées, on retrouve 124 et 97 MBH à 1 % près.
"""
import pandas as pd

from AHU.air_humide import air_humide as ah
from ThermodynamicCycles.FluidPort.FluidPort import ThermoPropsSI
from ThermodynamicCycles.References import cite
from ThermodynamicCycles.results_frame import vider_si_refus

CITATION = cite('vedavarz_2007', chapter='3', page='3-10 à 3-14', note='Example 9 D')

MODES = ('froid', 'chaud')


def _cp_kJ(w):
    """Capacité thermique de l'air humide, kJ/(K.kg d'air sec), lue dans air_humide.Air_h."""
    return (ah.Air_h(T_db=100.0, w=w) - ah.Air_h(T_db=0.0, w=w)) / 100.0


def _h_vapeur_kJ(T):
    """Enthalpie de la vapeur d'eau à T (°C), kJ/kg, lue dans air_humide.Air_h."""
    return ah.Air_h(T_db=T, w=1000.0) - ah.Air_h(T_db=T, w=0.0)


class Object:
    """Dimensionnement d'un ventilo-convecteur (sans port : débits et états sont des résultats)."""
    # Interface déclarée (energysystemmodels.interface) : purement descriptive, sans effet sur le calcul.
    INTERFACE = {
        'titre': 'Ventilo-convecteur (dimensionnement)',
        'entrees': [], 'sorties': [],
        'parametres': [
            {'k': 'Q_sensible_W', 'l': 'Charge sensible du local (valeur positive)', 'u': 'W', 'defaut': None},
            {'k': 'Q_latent_W', 'l': 'Apport latent du local', 'u': 'W', 'defaut': 0.0},
            {'k': 'T_local_degC', 'l': 'Température du local', 'u': '°C', 'defaut': None},
            {'k': 'HR_local_pct', 'l': 'Humidité relative du local (consigne, en chaud)', 'u': '%', 'defaut': None},
            {'k': 'T_soufflage_degC', 'l': 'Température de soufflage (vide si débit imposé)', 'u': '°C',
             'defaut': None},
            {'k': 'HR_soufflage_pct', 'l': 'Humidité relative au soufflage (en froid)', 'u': '%', 'defaut': 100.0},
            {'k': 'debit_air_sec_kg_s', 'l': "Débit d'air sec imposé (vide = calculé)", 'u': 'kg/s', 'defaut': None},
            {'k': 'air_neuf_m3_h', 'l': 'Air neuf, à son état extérieur', 'u': 'm3/h', 'defaut': 0.0},
            {'k': 'T_ext_degC', 'l': 'Température extérieure', 'u': '°C', 'defaut': None},
            {'k': 'HR_ext_pct', 'l': 'Humidité relative extérieure', 'u': '%', 'defaut': None},
            {'k': 'dp_ventilateur_Pa', 'l': 'Pression totale du ventilateur', 'u': 'Pa', 'defaut': 0.0},
            {'k': 'rendement_ventilateur', 'l': 'Rendement du ventilateur', 'u': '-', 'defaut': None},
            {'k': 'T_eau_liquide_degC', 'l': "Condensats ou eau d'humidification", 'u': '°C', 'defaut': None},
            {'k': 'delta_T_eau_K', 'l': "Écart d'eau de la batterie (vide = débit non calculé)", 'u': 'K',
             'defaut': None},
        ],
        'choix': [{'k': 'mode', 'l': 'Mode', 'options': ['froid', 'chaud'], 'defaut': 'froid'}],
        'resultats': [
            {'k': 'Q_batterie_W', 'l': 'Puissance de la batterie', 'u': 'W'},
            {'k': 'ma_kg_s', 'l': "Débit d'air sec soufflé", 'u': 'kg/s'},
            {'k': 'debit_air_m3_h', 'l': "Débit d'air au ventilateur", 'u': 'm3/h'},
            {'k': 'Ts_degC', 'l': 'Température de soufflage', 'u': '°C'},
            {'k': 'HR_local_calculee_pct', 'l': 'Humidité relative du local', 'u': '%'},
            {'k': 'P_ventilateur_W', 'l': 'Puissance du ventilateur', 'u': 'W'},
            {'k': 'debit_eau_liquide_kg_h', 'l': "Condensats (froid) ou eau d'humidification (chaud)", 'u': 'kg/h'},
            {'k': 'F_eau_kg_s', 'l': "Débit d'eau de la batterie", 'u': 'kg/s'},
        ],
    }

    def __init__(self):
        self.Timestamp = None
        self.mode = 'froid'
        self.Q_sensible_W = None
        self.Q_latent_W = 0.0
        self.T_local_degC = None
        self.HR_local_pct = None
        self.T_soufflage_degC = None
        self.HR_soufflage_pct = 100.0
        self.debit_air_sec_kg_s = None
        self.air_neuf_m3_h = 0.0
        self.T_ext_degC = None
        self.HR_ext_pct = None
        self.dp_ventilateur_Pa = 0.0
        self.rendement_ventilateur = None
        self.T_eau_liquide_degC = None
        self.delta_T_eau_K = None
        self.Q_batterie_W = None
        self.ma_kg_s = None
        self.debit_air_m3_h = None
        self.Ts_degC = None
        self.HR_local_calculee_pct = None
        self.P_ventilateur_W = None
        self.debit_eau_liquide_kg_h = None
        self.F_eau_kg_s = None
        self.etats = None
        self.df = []

    def _controler(self):
        if self.mode not in MODES:
            raise ValueError("ventilo-convecteur : mode %r inconnu (admis : %s)." % (self.mode, ', '.join(MODES)))
        if self.Q_sensible_W is None or not self.Q_sensible_W > 0.0:
            raise ValueError("ventilo-convecteur : Q_sensible_W strictement positif attendu dans les deux modes "
                             "(reçu %r)." % (self.Q_sensible_W,))
        if self.Q_latent_W < 0.0:
            raise ValueError("ventilo-convecteur : Q_latent_W positif ou nul attendu.")
        if self.T_local_degC is None or self.T_eau_liquide_degC is None:
            raise ValueError("ventilo-convecteur : T_local_degC et T_eau_liquide_degC sont obligatoires.")
        if (self.T_soufflage_degC is None) == (self.debit_air_sec_kg_s is None):
            raise ValueError("ventilo-convecteur : donner T_soufflage_degC OU debit_air_sec_kg_s, pas les deux.")
        if self.debit_air_sec_kg_s is not None and not self.debit_air_sec_kg_s > 0.0:
            raise ValueError("ventilo-convecteur : débit d'air strictement positif attendu.")
        if self.mode == 'chaud' and self.HR_local_pct is None:
            raise ValueError("ventilo-convecteur : HR_local_pct (consigne d'humidité) obligatoire en chaud.")
        if self.mode == 'froid' and self.HR_local_pct is not None:
            raise ValueError("ventilo-convecteur : en froid l'humidité du local est un résultat ; laisser "
                             "HR_local_pct vide.")
        if self.HR_soufflage_pct is None or not 0.0 < self.HR_soufflage_pct <= 100.0:
            raise ValueError("ventilo-convecteur : HR_soufflage_pct dans ]0 ; 100] attendu (reçu %r)."
                             % (self.HR_soufflage_pct,))
        if self.air_neuf_m3_h < 0.0 or (self.air_neuf_m3_h > 0.0 and None in (self.T_ext_degC, self.HR_ext_pct)):
            raise ValueError("ventilo-convecteur : air neuf positif, avec T_ext_degC et HR_ext_pct, attendu.")
        if self.dp_ventilateur_Pa < 0.0 or (self.dp_ventilateur_Pa > 0.0 and not (
                self.rendement_ventilateur and 0.0 < self.rendement_ventilateur <= 1.0)):
            raise ValueError("ventilo-convecteur : dp_ventilateur_Pa positif et rendement dans ]0 ; 1] attendus.")

    @vider_si_refus
    def calculate(self):
        self._controler()
        froid, Ta = self.mode == 'froid', self.T_local_degC
        signe = 1.0 if froid else -1.0
        Qs, ml = self.Q_sensible_W / 1000.0, self.Q_latent_W / 1000.0 / _h_vapeur_kJ(Ta)        # kW, kg/s
        Ts, ma = self.T_soufflage_degC, self.debit_air_sec_kg_s
        if Ts is not None and not signe * (Ta - Ts) > 0.0:
            raise ValueError("ventilo-convecteur : soufflage à %.1f °C pour un local à %.1f °C, incompatible avec le "
                             "mode %s." % (Ts, Ta, self.mode))
        Wa = None if froid else ah.Air_w(T_db=Ta, RH=self.HR_local_pct)                         # g/kg
        # Ws, Ts et ma dépendent faiblement l'un de l'autre : point fixe
        Ws = Wa or 0.0
        for _ in range(100):
            if self.debit_air_sec_kg_s is None:
                ma = Qs / (_cp_kJ(Ws) * signe * (Ta - Ts))
            else:
                Ts = Ta - signe * Qs / (_cp_kJ(Ws) * ma)
            nouveau = ah.Air_w(T_db=Ts, RH=self.HR_soufflage_pct) if froid else Wa - 1000.0 * ml / ma
            ecart, Ws = abs(nouveau - Ws), nouveau
            if ecart < 1e-6:
                break
        else:
            raise RuntimeError("ventilo-convecteur : état de soufflage non convergé (dernier écart %.2g g/kg)." % ecart)
        if Ws < 0.0:
            raise ValueError("ventilo-convecteur : l'apport latent dépasse ce que le débit d'air évacue à %.0f %% HR."
                             % self.HR_local_pct)
        if froid:
            Wa = Ws + 1000.0 * ml / ma
            Wsat = ah.Air_w(T_db=Ta, RH=100.0)
            if Wa > Wsat:
                raise ValueError("ventilo-convecteur : l'apport latent porterait le local au-delà de la saturation "
                                 "(%.1f g/kg pour %.1f au plus) ; augmenter le débit d'air ou baisser "
                                 "HR_soufflage_pct." % (Wa, Wsat))
        ha = ah.Air_h(T_db=Ta, w=Wa)
        moa = 0.0
        hoa = Woa = None
        if self.air_neuf_m3_h:
            Woa = ah.Air_w(T_db=self.T_ext_degC, RH=self.HR_ext_pct)
            hoa = ah.Air_h(T_db=self.T_ext_degC, w=Woa)
            moa = self.air_neuf_m3_h / 3600.0 / ah.Air_v_dry(T_db=self.T_ext_degC, w=Woa)
            if moa > ma:
                raise ValueError("ventilo-convecteur : air neuf (%.3f kg/s) supérieur au débit soufflé (%.3f kg/s)."
                                 % (moa, ma))
        hm = ha + (moa / ma) * (hoa - ha) if moa else ha
        Wm = Wa + (moa / ma) * (Woa - Wa) if moa else Wa
        V = ma * ah.Air_v_dry(T_db=Ta, w=Wa)
        self.P_ventilateur_W = V * self.dp_ventilateur_Pa / self.rendement_ventilateur if self.dp_ventilateur_Pa else 0.0
        hf = hm + self.P_ventilateur_W / 1000.0 / ma
        hs = ah.Air_h(T_db=Ts, w=Ws)
        dW = signe * (Wm - Ws) / 1000.0
        if dW < 0.0:
            raise ValueError(
                "ventilo-convecteur : air mélangé (%.2f g/kg) plus sec que le soufflage (%.2f g/kg), la batterie "
                "froide ne condense pas ; baisser HR_soufflage_pct." % (Wm, Ws) if froid else
                "ventilo-convecteur : air mélangé (%.2f g/kg) plus humide que le soufflage requis (%.2f g/kg) ; une "
                "batterie chaude ne déshumidifie pas, relever HR_local_pct." % (Wm, Ws))
        h_liq = ThermoPropsSI('H', 'P', 101325.0, 'T', self.T_eau_liquide_degC + 273.15, 'Water') / 1000.0
        self.Q_batterie_W = 1000.0 * ma * (signe * (hf - hs) - dW * h_liq)
        if self.Q_batterie_W <= 0.0:
            raise ValueError("ventilo-convecteur : la batterie n'a rien à fournir en mode %s (bilan %.0f W)."
                             % (self.mode, self.Q_batterie_W))
        self.F_eau_kg_s = None
        if self.delta_T_eau_K is not None:
            if not self.delta_T_eau_K > 0.0:
                raise ValueError("ventilo-convecteur : delta_T_eau_K strictement positif attendu.")
            cp = ThermoPropsSI('C', 'P', 101325.0, 'T', self.T_eau_liquide_degC + 273.15, 'Water')
            self.F_eau_kg_s = self.Q_batterie_W / (cp * self.delta_T_eau_K)
        self.ma_kg_s, self.Ts_degC, self.debit_air_m3_h = ma, Ts, V * 3600.0
        self.HR_local_calculee_pct = ah.Air_RH(w=Wa, T_db=Ta)
        self.debit_eau_liquide_kg_h = ma * dW * 3600.0
        self.etats = pd.DataFrame(
            {'h_kJ_kg': [hoa, ha, hm, hf, hs], 'w_g_kg': [Woa, Wa, Wm, Wm, Ws]},
            index=['air_neuf', 'local', 'melange', 'apres_ventilateur', 'soufflage'])
        self.df = pd.DataFrame({'FanCoilDesign': [
            self.Timestamp, self.mode, self.Q_batterie_W, ma, moa, self.debit_air_m3_h, Ts,
            self.HR_local_calculee_pct, self.P_ventilateur_W, self.debit_eau_liquide_kg_h, self.F_eau_kg_s]},
            index=['Timestamp', 'mode', 'Q_batterie_W', 'ma_kg_s', 'm_air_neuf_kg_s', 'debit_air_m3_h',
                   'T_soufflage_degC', 'HR_local_pct', 'P_ventilateur_W', 'debit_eau_liquide_kg_h', 'F_eau_kg_s'])
