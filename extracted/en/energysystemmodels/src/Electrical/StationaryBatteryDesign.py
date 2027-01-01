# -*- coding: utf-8 -*-
"""Batterie stationnaire (DESIGN) : capacité et association des éléments.

    E = énergie à fournir à la charge pendant l'autonomie = P t, ou donnée
    C = E / (eta_aval eta_batterie DoD U)                    (Ah)
    série = U / U_bloc ; parallèle = C / C_bloc, arrondi au-dessus

`eta_aval` : onduleur et câbles ; `eta_batterie` : rendement de décharge ; DoD :
profondeur de décharge admise. L'usage pas à pas reste dans
`PV.StockageBatterie.Batterie` (réservoir d'énergie).

SOURCES : Abbes et al. 2023, problèmes 3 et 4, p. 91 et 93 ; Zobaa et Bansal 2011,
chap. 9, Example 9.1 p. 216-217.

HYPOTHÈSES ET LIMITES
* `C_bloc_Ah` doit être la capacité au RÉGIME de décharge du projet
  (`regime_h`, courant `I_decharge_A`) et jusqu'à la tension d'arrêt : une
  batterie rend bien moins que sa capacité nominale en quelques minutes. Pour une
  alimentation sans interruption (minutes), prendre la table à puissance
  constante du fabricant.
* Température et vieillissement non comptés : à inclure dans `C_bloc_Ah`.
* Les exemples publiés trouvés sont des sites isolés de plusieurs heures à
  plusieurs jours. Aucun exemple résolu de batterie de secours n'a été trouvé.

VALIDATION (test/Reference/test_vb110_electrique.py, 22/12/2026)
----------------------------------------------------------------
Calculé / publié :
  Abbes, problème 4 p. 93 (7970 Wh/j, 3 jours, DoD 0,8, 48 V, blocs 12 V 220 Ah) :
    622,7 / 623 Ah ; 4 en série, 3 en parallèle, 12 blocs / 12.
  Abbes, problème 3 p. 91 (3,7 A pendant 5,84 h, DoD 0,16) : 135,05 / 135 Ah.
  Zobaa et Bansal, Example 9.1 (2200 Wh/j, 5 jours, 0,85 et 0,80, 24 V, 12 V 100 Ah) :
    16 176 / 16 175 Wh ; 674,0 / 674 Ah ; 2 x 7 = 14 / 14 blocs. L'exemple ne compte
    aucune profondeur de décharge (DoD = 1).
"""
import math

from Electrical.Cable import _positif
from ThermodynamicCycles.References import cite
from ThermodynamicCycles.results_frame import build_df, vider_si_refus


def references():
    return [cite('abbes_2023', chapter='2', page='91-93', note='problèmes 3 et 4'),
            cite('zobaa_bansal_2011', chapter='9', page='216-217', note='Example 9.1')]


class StationaryBatteryDesign:
    """Capacité d'une batterie pour une autonomie donnée."""

    INTERFACE = {
        'titre': 'Batterie stationnaire (dimensionnement)', 'entrees': [], 'sorties': [],
        'parametres': [
            {'k': 'P_W', 'l': 'Puissance de la charge (vide si énergie donnée)', 'u': 'W', 'defaut': None},
            {'k': 'energie_Wh', 'l': "Énergie à fournir pendant l'autonomie", 'u': 'Wh', 'defaut': None},
            {'k': 'autonomie_h', 'l': 'Autonomie', 'u': 'h', 'defaut': None},
            {'k': 'U_V', 'l': 'Tension de la batterie', 'u': 'V', 'defaut': None},
            {'k': 'DoD', 'l': 'Profondeur de décharge admise', 'u': '', 'defaut': None},
            {'k': 'eta_aval', 'l': 'Rendement onduleur et câbles', 'u': '', 'defaut': 1.0},
            {'k': 'eta_batterie', 'l': 'Rendement de la batterie', 'u': '', 'defaut': 1.0},
            {'k': 'U_bloc_V', 'l': "Tension d'un bloc", 'u': 'V', 'defaut': None},
            {'k': 'C_bloc_Ah', 'l': "Capacité d'un bloc au régime du projet", 'u': 'Ah', 'defaut': None},
        ],
        'choix': [],
        'resultats': [
            {'k': 'E_batterie_Wh', 'l': 'Énergie à stocker, hors profondeur de décharge', 'u': 'Wh'},
            {'k': 'C_Ah', 'l': 'Capacité exigée', 'u': 'Ah'},
            {'k': 'I_decharge_A', 'l': 'Courant moyen de décharge', 'u': 'A'},
            {'k': 'regime_h', 'l': 'Régime : capacité installée / courant', 'u': 'h'},
            {'k': 'n_serie', 'l': 'Blocs en série', 'u': ''},
            {'k': 'n_parallele', 'l': 'Branches en parallèle', 'u': ''},
            {'k': 'n_blocs', 'l': 'Nombre de blocs', 'u': ''},
            {'k': 'autonomie_installee_h', 'l': 'Autonomie de la batterie installée', 'u': 'h'},
        ],
    }

    def __init__(self):
        self.Timestamp = None
        self.P_W = self.energie_Wh = self.autonomie_h = self.U_V = self.DoD = None
        self.eta_aval = self.eta_batterie = 1.0
        self.U_bloc_V = self.C_bloc_Ah = None
        self.E_batterie_Wh = self.C_Ah = self.I_decharge_A = self.regime_h = None
        self.n_serie = self.n_parallele = self.n_blocs = self.autonomie_installee_h = None
        self.df = []

    @vider_si_refus
    def calculate(self):
        if (self.P_W is None) == (self.energie_Wh is None):
            raise ValueError("donner P_W ou energie_Wh, pas les deux")
        for nom in ('autonomie_h', 'U_V'):
            _positif(nom, getattr(self, nom))
        for nom in ('DoD', 'eta_aval', 'eta_batterie'):
            v = getattr(self, nom)
            if v is None or not 0.0 < v <= 1.0:
                raise ValueError(f"{nom} dans ]0 ; 1] exigé (reçu {v!r})")
        if self.P_W is not None:
            _positif('P_W', self.P_W)
            E = self.P_W * self.autonomie_h
        else:
            _positif('energie_Wh', self.energie_Wh)
            E = self.energie_Wh
        self.E_batterie_Wh = E / (self.eta_aval * self.eta_batterie)
        self.C_Ah = self.E_batterie_Wh / (self.DoD * self.U_V)
        self.I_decharge_A = E / self.eta_aval / self.autonomie_h / self.U_V
        self.n_serie = self.n_parallele = self.n_blocs = self.autonomie_installee_h = None
        installee = self.C_Ah
        if (self.U_bloc_V is None) != (self.C_bloc_Ah is None):
            raise ValueError("U_bloc_V et C_bloc_Ah sont à donner ensemble")
        if self.U_bloc_V is not None:
            _positif('U_bloc_V', self.U_bloc_V)
            _positif('C_bloc_Ah', self.C_bloc_Ah)
            n = self.U_V / self.U_bloc_V
            if round(n) < 1 or abs(n - round(n)) > 1e-6:
                raise ValueError(f"{self.U_V:g} V n'est pas un multiple de la tension d'un bloc ({self.U_bloc_V:g} V)")
            self.n_serie = round(n)
            self.n_parallele = math.ceil(self.C_Ah / self.C_bloc_Ah - 1e-9)
            self.n_blocs = self.n_serie * self.n_parallele
            installee = self.n_parallele * self.C_bloc_Ah
            self.autonomie_installee_h = self.autonomie_h * installee / self.C_Ah
        self.regime_h = installee / self.I_decharge_A
        self.df = build_df(self, {
            'Énergie à stocker (Wh)': self.E_batterie_Wh, 'Capacité exigée (Ah)': self.C_Ah,
            'Courant de décharge (A)': self.I_decharge_A, 'Régime (h)': self.regime_h,
            'Blocs en série': self.n_serie, 'Branches en parallèle': self.n_parallele, 'Blocs': self.n_blocs,
            'Autonomie installée (h)': self.autonomie_installee_h})
        return self.df
