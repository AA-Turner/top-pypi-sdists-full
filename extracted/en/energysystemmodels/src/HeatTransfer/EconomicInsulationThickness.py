# -*- coding: utf-8 -*-
"""EconomicInsulationThickness -- épaisseur économique de calorifuge d'une tuyauterie (DESIGN).

L'épaisseur économique rend minimale la somme, sur la durée d'évaluation, du
coût de la chaleur perdue et du coût du calorifuge posé. Deux méthodes :

    tabulation   coût total calculé pour chaque épaisseur du devis, minimum
                 retenu. Seule méthode juste si le prix ne suit pas le volume
                 (passage de une à deux couches).
    algebrique   coût du calorifuge proportionnel à son volume, C par m3 :
                 x = 5,76 [H Y lambda (T1 - Tm) / C]^0,5        (éq. 1.35)
                 x = 0,5 (do + 2L) ln(1 + 2L/do)  -> L          (éq. 1.37)
                 x épaisseur en surface plane, L épaisseur sur tube (mm),
                 Y en centimes par MJ utile, C en unité monétaire par m3.

Perte linéique de la tabulation (conduction et film extérieur, paroi et film
intérieur négligés) :
    q1 = 2 pi lambda (T1 - Tm) / [ln(D/do) + 2 lambda/(h D)],  D = do + 2L
h = 10 W/(m2.K) par défaut (p. 54).

SOURCE : A. Bahadori, Thermal Insulation Handbook for the Oil, Gas, and
Petrochemical Industries (2014), § 1.6 à 1.7.4, p. 54-64 (méthode BS 5422).

HYPOTHÈSES ET LIMITES
* Prix CONSTANTS sur la durée : ni actualisation, ni inflation de l'énergie.
* Tube droit : vannes, brides et coudes ignorés (p. 54).
* Prix de la chaleur UTILE : rendement du générateur à inclure dans le prix.
* Conduite chaude seulement. En froid, l'épaisseur se fixe sur la condensation.
* Aucun prix par défaut n'est une donnée de marché : l'exemple publié sert
  d'exemple, le devis est à saisir.
* `depuis_conduite` reprend do, lambda, T et h d'un calcul
  PipeInsulationAnalysis ; h est alors figé à sa valeur pour cette épaisseur.

VALIDATION (test/Reference/test_bahadori_epaisseur_economique.py, 22/12/2026)
----------------------------------------------------------------------------
Calculé / publié, tube de 219,1 mm, 500 °C / 20 °C, lambda 0,09, 40 000 h :
  Tableau 1.16 p. 55, 12 épaisseurs de 50 à 250 mm : pertes à 1,2 % près
    (50 mm 627,8 / 624 W/m ; 210 mm 247,1 / 245) ; minimum à 210 / 210 mm ;
    coût total 600,95 / 597,59 par mètre (+0,6 %).
  Exemple p. 60 : x = 306,1 / 306,1 mm ; L = 192,4 / 192,4 mm ; seconde passe
    (C = 450) x = 311,2 / 311,7 mm et, pour 311,7, L = 195,2 / 194,9 mm.
  Tableau 1.18 p. 62-63, 15 valeurs (400, 500, 600 °C) : 1,7 mm près, C = 450.
Contrôle interne : C tiré du devis (éq. 1.33, 545 par m3) -> 212 mm contre 210
par tabulation. `depuis_conduite` n'a pas de valeur publiée.

ERREURS DE LA SOURCE, ÉCARTÉES
* Éq. 1.28-1.29 : facteur imprimé 5400. Le tableau 1.16 correspond à 3600 s/h
  avec Y = 1,14 (624 W/m -> 102 437 cent/m). 3600 est retenu.
* Éq. 1.36 : calculée avec Y = 0,76 alors que l'énoncé donne 1,14 ; et avec
  C = 465, alors que le texte dit 698, puis 675. Le test prend 0,76 et 465,
  seules valeurs qui redonnent le résultat imprimé.
* p. 59 : « do = 210 mm » et « épaisseur économique 100 mm ». Le tableau 1.16
  correspond à do = 219,1 mm et son minimum est à 210 mm.
* Éq. 1.37 : parenthèses mal placées, forme juste ci-dessus.
* Tableau 1.16, ligne 0 mm : 15 018 W/m non reproductible (3 304 W/m avec
  h = 10). La ligne n'est pas utilisée.
"""
import math

import pandas as pd
from scipy.optimize import brentq

from ThermodynamicCycles.References import cite
from ThermodynamicCycles.results_frame import vider_si_refus

CITATION = cite('bahadori_insulation_2014', chapter='1', section='1.6-1.7.4', page='54-64')

METHODES = ('tabulation', 'algebrique')
#: Coefficient de l'éq. 1.35 (x en mm, Y en centimes/MJ, C en unité monétaire/m3)
COEFFICIENT_ALGEBRIQUE = 5.76
#: Coefficient d'échange extérieur conventionnel, W/(m2.K), p. 54
H_EXTERIEUR = 10.0


def _positif(**valeurs):
    for nom, v in valeurs.items():
        if v is None or not v > 0.0:
            raise ValueError("%s strictement positif attendu (reçu %r)." % (nom, v))


def _ecart(T_chaud, T_amb):
    if not T_chaud > T_amb:
        raise ValueError("conduite à %.1f °C dans une ambiance à %.1f °C : l'épaisseur économique ne traite que "
                         "les conduites chaudes ; en froid, dimensionner contre la condensation." % (T_chaud, T_amb))
    return T_chaud - T_amb


def perte_lineique(do_mm, epaisseur_mm, k_isolant, T_chaud, T_amb, h_ext=H_EXTERIEUR):
    """Perte par mètre de tube (W/m) : isolant et film extérieur, face chaude à T_chaud (°C)."""
    _positif(do_mm=do_mm, k_isolant=k_isolant, h_ext=h_ext)
    if not epaisseur_mm >= 0.0:
        raise ValueError("épaisseur positive ou nulle attendue (reçu %r mm)." % (epaisseur_mm,))
    D_mm = do_mm + 2.0 * epaisseur_mm
    return (2.0 * math.pi * k_isolant * _ecart(T_chaud, T_amb)
            / (math.log(D_mm / do_mm) + 2.0 * k_isolant / (h_ext * D_mm / 1000.0)))


def cout_chaleur(q_W_m, duree_h, prix_chaleur_MWh):
    """Coût de la chaleur perdue par mètre sur la durée d'évaluation (unité monétaire/m)."""
    return q_W_m * duree_h * prix_chaleur_MWh / 1e6


def cout_incremental(cout_a, cout_b, La_mm, Lb_mm, do_mm):
    """C (unité monétaire/m3) entre deux épaisseurs successives, éq. 1.33 ; coûts posés par mètre de tube."""
    _positif(do_mm=do_mm)
    if not Lb_mm > La_mm >= 0.0:
        raise ValueError("épaisseurs croissantes attendues (reçu %r puis %r mm)." % (La_mm, Lb_mm))
    return (cout_b - cout_a) * 1e6 / (math.pi * (do_mm + Lb_mm + La_mm) * (Lb_mm - La_mm))


def epaisseur_plane(duree_h, prix_chaleur_MWh, k_isolant, T_chaud, T_amb, C_m3):
    """Épaisseur économique x (mm) d'une surface plane, éq. 1.35."""
    _positif(duree_h=duree_h, prix_chaleur_MWh=prix_chaleur_MWh, k_isolant=k_isolant, C_m3=C_m3)
    Y = prix_chaleur_MWh / 36.0  # centimes par MJ
    return COEFFICIENT_ALGEBRIQUE * math.sqrt(duree_h * Y * k_isolant * _ecart(T_chaud, T_amb) / C_m3)


def epaisseur_tube(x_mm, do_mm):
    """Épaisseur L (mm) sur un tube de diamètre do équivalente à x en surface plane, éq. 1.37 inversée."""
    _positif(x_mm=x_mm, do_mm=do_mm)
    # (do + 2L)/2 ln(1 + 2L/do) >= L : la racine est dans [0, x]
    return brentq(lambda L: 0.5 * (do_mm + 2.0 * L) * math.log1p(2.0 * L / do_mm) - x_mm, 0.0, x_mm, xtol=1e-9)


class Object:
    """Épaisseur économique d'un calorifuge (sans port : ce n'est pas un composant traversé)."""
    # Interface déclarée (energysystemmodels.interface) : purement descriptive, sans effet sur le calcul.
    INTERFACE = {
        'titre': 'Épaisseur économique de calorifuge',
        'entrees': [], 'sorties': [],
        'parametres': [
            {'k': 'do_mm', 'l': 'Diamètre extérieur du tube', 'u': 'mm', 'defaut': 219.1},
            {'k': 'k_isolant', 'l': "Conductivité de l'isolant à sa température moyenne", 'u': 'W/(m.K)',
             'defaut': 0.09},
            {'k': 'T_chaud', 'l': 'Température de la face chaude', 'u': '°C', 'defaut': 500.0},
            {'k': 'T_amb', 'l': 'Température ambiante', 'u': '°C', 'defaut': 20.0},
            {'k': 'h_ext', 'l': "Coefficient d'échange extérieur (tabulation)", 'u': 'W/(m2.K)', 'defaut': 10.0},
            {'k': 'duree_h', 'l': "Durée d'évaluation (heures de fonctionnement)", 'u': 'h', 'defaut': 40000.0},
            {'k': 'prix_chaleur_MWh', 'l': 'Prix de la chaleur utile', 'u': '€/MWh', 'defaut': 41.04},
            {'k': 'epaisseurs_mm', 'l': 'Épaisseurs du devis (tabulation)', 'u': 'mm',
             'defaut': [160, 170, 180, 190, 200, 210, 220, 230, 240, 250]},
            {'k': 'couts_poses_m', 'l': 'Coûts posés du devis (tabulation)', 'u': '€/m',
             'defaut': [148.5, 153.72, 165.06, 176.6, 184.44, 195.39, 206.33, 216.44, 225.32, 234.69]},
            {'k': 'C_m3', 'l': 'Coût incrémental du calorifuge (algébrique)', 'u': '€/m3', 'defaut': 450.0},
        ],
        'choix': [
            {'k': 'methode', 'l': 'Méthode', 'options': ['tabulation', 'algebrique'], 'defaut': 'tabulation'},
        ],
        'resultats': [
            {'k': 'epaisseur_mm', 'l': 'Épaisseur économique', 'u': 'mm'},
            {'k': 'q_W_m', 'l': 'Perte linéique à cette épaisseur', 'u': 'W/m'},
            {'k': 'cout_chaleur_m', 'l': 'Coût de la chaleur perdue sur la durée', 'u': '€/m'},
            {'k': 'cout_total_m', 'l': 'Coût total sur la durée (tabulation)', 'u': '€/m'},
            {'k': 'x_plan_mm', 'l': 'Épaisseur équivalente en surface plane (algébrique)', 'u': 'mm'},
        ],
    }

    def __init__(self):
        self.Timestamp = None
        self.methode = 'tabulation'
        self.do_mm = 219.1
        self.k_isolant = 0.09
        self.T_chaud = 500.0
        self.T_amb = 20.0
        self.h_ext = H_EXTERIEUR
        self.duree_h = 40000.0
        self.prix_chaleur_MWh = 41.04  # 1,14 centime/MJ
        self.epaisseurs_mm = [160, 170, 180, 190, 200, 210, 220, 230, 240, 250]
        self.couts_poses_m = [148.5, 153.72, 165.06, 176.6, 184.44, 195.39, 206.33, 216.44, 225.32, 234.69]
        self.C_m3 = 450.0
        self.epaisseur_mm = None
        self.q_W_m = None
        self.cout_chaleur_m = None
        self.cout_total_m = None
        self.x_plan_mm = None
        self.tableau = None
        self.df = []

    @classmethod
    def depuis_conduite(cls, conduite):
        """Reprend diamètre, isolant, températures et h d'un PipeInsulationAnalysis.Object déjà calculé."""
        if getattr(conduite, 'q_total', None) is None:
            raise ValueError("conduite non calculée : appeler calculate() sur PipeInsulationAnalysis d'abord.")
        if not conduite.k_insulation > 0.0:
            raise ValueError("conduite sans isolant : choisir un isolant dans PipeInsulationAnalysis.")
        _ecart(conduite.Tfluid, conduite.Tamb)
        obj = cls()
        obj.do_mm = conduite.de * 1000.0
        obj.k_isolant = conduite.k_insulation
        # face chaude = paroi extérieure du tube, résistances interne et du métal déjà déduites
        obj.T_chaud = conduite.T_wall_e
        obj.T_amb = conduite.Tamb
        obj.h_ext = conduite.q_total / (conduite.A_e_insulated * (conduite.Tc - conduite.Tamb))
        return obj

    def _tabuler(self):
        ep, couts = list(self.epaisseurs_mm), list(self.couts_poses_m)
        if len(ep) != len(couts) or len(ep) < 3:
            raise ValueError("tabulation : autant de coûts que d'épaisseurs, et au moins trois (reçu %d et %d)."
                             % (len(ep), len(couts)))
        if any(b <= a for a, b in zip(ep, ep[1:])):
            raise ValueError("tabulation : épaisseurs strictement croissantes attendues (reçu %r)." % (ep,))
        lignes = []
        for e, c in zip(ep, couts):
            q = perte_lineique(self.do_mm, e, self.k_isolant, self.T_chaud, self.T_amb, self.h_ext)
            chaleur = cout_chaleur(q, self.duree_h, self.prix_chaleur_MWh)
            lignes.append((e, q, chaleur, c, chaleur + c))
        self.tableau = pd.DataFrame(lignes, columns=['epaisseur_mm', 'q_W_m', 'cout_chaleur_m', 'cout_pose_m',
                                                     'cout_total_m'])
        i = min(range(len(lignes)), key=lambda n: lignes[n][4])
        if i == len(lignes) - 1 or (i == 0 and ep[0] > 0):
            raise ValueError("coût total minimal au bord du devis (%g mm) : l'optimum est hors de la plage, "
                             "ajouter des épaisseurs." % ep[i])
        self.epaisseur_mm, self.q_W_m, self.cout_chaleur_m, _, self.cout_total_m = lignes[i]

    @vider_si_refus
    def calculate(self):
        if self.methode not in METHODES:
            raise ValueError("méthode %r inconnue (admises : %s)." % (self.methode, ', '.join(METHODES)))
        _positif(duree_h=self.duree_h, prix_chaleur_MWh=self.prix_chaleur_MWh)
        self.x_plan_mm = self.cout_total_m = self.tableau = None
        if self.methode == 'tabulation':
            self._tabuler()
        else:
            self.x_plan_mm = epaisseur_plane(self.duree_h, self.prix_chaleur_MWh, self.k_isolant, self.T_chaud,
                                             self.T_amb, self.C_m3)
            self.epaisseur_mm = epaisseur_tube(self.x_plan_mm, self.do_mm)
            self.q_W_m = perte_lineique(self.do_mm, self.epaisseur_mm, self.k_isolant, self.T_chaud, self.T_amb,
                                        self.h_ext)
            self.cout_chaleur_m = cout_chaleur(self.q_W_m, self.duree_h, self.prix_chaleur_MWh)
        self.df = pd.DataFrame({'EconomicInsulationThickness': [
            self.Timestamp, self.methode, self.do_mm, self.epaisseur_mm, self.x_plan_mm, self.q_W_m,
            self.cout_chaleur_m, self.cout_total_m]},
            index=['Timestamp', 'methode', 'do_mm', 'epaisseur_mm', 'x_plan_mm', 'q_W_m', 'cout_chaleur_m',
                   'cout_total_m'])
