# -*- coding: utf-8 -*-
"""Section de câble (DESIGN) : chute de tension admise et intensité admissible.

    S = k rho L I cos phi / (dU_max - k X I sin phi)      k = racine(3) ou 2

I est le courant d'emploi multiplié par `coefficient_I`. La section retenue est
la première section normalisée qui tient la chute de tension (relue par
`Electrical.Cable`) et, si le tableau `I_admissibles_A` est donné, l'intensité.

SOURCES : Abbes et al. 2023, problèmes 4 et 5, p. 95-99 (S = rho L I / dU) ; Pays
1994, D 4 520, tableau 13 p. 23 ; critères de choix : Pays et al. 2000, D 4 521,
§ 4.2.2.1 p. 15.

HYPOTHÈSES ET LIMITES
* Intensité admissible : DONNÉE {section: A}, `Electrical.AdmissibleCurrent` (NF C
  15-100) ou table du fabricant. Sans elle, `critere_intensite` vaut
  'non vérifié' et la section ne tient QUE la chute de tension.
* Court-circuit et chute de tension au démarrage d'un moteur non vérifiés.
* La section économique (Pays et al. 2000, § 4.2.2.2) n'est pas codée : la source
  n'en donne aucun exemple chiffré.

VALIDATION (test/Reference/test_vb110_electrique.py, 22/12/2026)
----------------------------------------------------------------
Abbes et al. 2023, continu 48 V et 57,6 V, calculé / publié (mm², puis retenu) :
  problème 4 p. 95-96 (rho 1,6e-8, dU 2 %) :
    panneaux 1,60 / 1,60 ; avec coefficient 1,25 : 2,01 / 2 ; retenu 2,5 / 2,5
    boîtier-onduleur 18,33 / 18,33 -> 25 / 25 ; batterie-onduleur 6,67 / 6,67 -> 10 / 10
  problème 5 p. 99 (rho 1,7e-8, dU 3 %, coefficient 1,25) :
    8,57 / 8,6 -> 10 / 10 ; 2,21 / 2,2 -> 2,5 / 2,5 ; 1,52 / 1,52 -> 2,5 / 2,5
  Dans le problème 5, la longueur imprimée est la longueur totale de conducteur.
Le cas alternatif avec réactance n'a pas d'exemple publié : il est relu par
`Electrical.Cable` (dU de la section calculée = dU admise).
"""
import math

from Electrical.Cable import (_positif, METAUX, R20_OHM_KM, SECTION_EFFET_PEAU, SYSTEMES, Cable,
                              controler_systeme, courant)
from ThermodynamicCycles.References import cite
from ThermodynamicCycles.results_frame import build_df, vider_si_refus


def references():
    return [cite('abbes_2023', chapter='2', page='95-99', note='problèmes 4 et 5'),
            cite('pays_1994_d4520', table='13', page='23')]


class CableDesign:
    """Choix de la section d'un câble."""

    INTERFACE = {
        'titre': 'Section de câble (dimensionnement)', 'entrees': [], 'sorties': [],
        'parametres': [
            {'k': 'U_V', 'l': 'Tension (entre phases en triphasé)', 'u': 'V', 'defaut': 400.0},
            {'k': 'P_kW', 'l': 'Puissance active (vide si courant donné)', 'u': 'kW', 'defaut': None},
            {'k': 'I_A', 'l': "Courant d'emploi (vide si puissance donnée)", 'u': 'A', 'defaut': None},
            {'k': 'cos_phi', 'l': 'Facteur de puissance', 'u': '', 'defaut': 1.0},
            {'k': 'coefficient_I', 'l': 'Majoration du courant', 'u': '', 'defaut': 1.0},
            {'k': 'longueur_m', 'l': 'Longueur de la liaison (aller seul)', 'u': 'm', 'defaut': None},
            {'k': 'dU_max_pct', 'l': 'Chute de tension admise', 'u': '%', 'defaut': None},
            {'k': 'T_ame_degC', 'l': "Température de l'âme", 'u': '°C', 'defaut': None},
            {'k': 'X_ohm_km', 'l': 'Réactance linéique (0 pour la négliger)', 'u': 'ohm/km', 'defaut': None},
            {'k': 'resistivite_ohm_m', 'l': 'Résistivité imposée, à chaud', 'u': 'ohm.m', 'defaut': None},
            {'k': 'I_admissibles_A', 'l': 'Intensités admissibles {section: A}', 'u': 'A', 'defaut': None},
        ],
        'choix': [
            {'k': 'systeme', 'l': 'Réseau', 'options': ['triphase', 'monophase', 'continu'], 'defaut': 'triphase'},
            {'k': 'metal', 'l': 'Métal', 'options': ['cuivre', 'aluminium'], 'defaut': 'cuivre'},
        ],
        'resultats': [
            {'k': 'courant_A', 'l': 'Courant de calcul', 'u': 'A'},
            {'k': 'section_calculee_mm2', 'l': 'Section calculée (chute de tension)', 'u': 'mm2'},
            {'k': 'section_mm2', 'l': 'Section normalisée retenue', 'u': 'mm2'},
            {'k': 'dU_pct', 'l': 'Chute de tension de la section retenue', 'u': '%'},
            {'k': 'pertes_W', 'l': 'Pertes Joule de la section retenue', 'u': 'W'},
            {'k': 'critere_intensite', 'l': "Critère d'intensité admissible", 'u': ''},
        ],
    }

    def __init__(self):
        self.Timestamp = None
        self.systeme, self.metal = 'triphase', 'cuivre'
        self.U_V, self.cos_phi, self.coefficient_I = 400.0, 1.0, 1.0
        self.P_kW = self.I_A = self.longueur_m = self.dU_max_pct = None
        self.T_ame_degC = self.X_ohm_km = self.resistivite_ohm_m = self.I_admissibles_A = None
        self.courant_A = self.section_calculee_mm2 = self.section_mm2 = None
        self.dU_pct = self.pertes_W = self.critere_intensite = self.cable = None
        self.df = []

    def _cable(self, section):
        c = Cable()
        c.systeme, c.metal, c.U_V, c.cos_phi = self.systeme, self.metal, self.U_V, self.cos_phi
        c.I_A, c.longueur_m, c.section_mm2 = self.courant_A, self.longueur_m, section
        c.T_ame_degC, c.X_ohm_km, c.resistivite_ohm_m = self.T_ame_degC, self.X_ohm_km, self.resistivite_ohm_m
        c.calculate()
        return c

    @vider_si_refus
    def calculate(self):
        controler_systeme(self.systeme, self.cos_phi)
        for nom in ('U_V', 'longueur_m', 'dU_max_pct', 'coefficient_I'):
            _positif(nom, getattr(self, nom))
        if self.metal not in METAUX:
            raise ValueError(f"métal {self.metal!r} inconnu ({', '.join(METAUX)})")
        if (self.P_kW is None) == (self.I_A is None):
            raise ValueError("donner la puissance P_kW ou le courant I_A, pas les deux")
        if self.I_A is None:
            _positif('P_kW', self.P_kW)
        else:
            _positif('I_A', self.I_A)
        base = self.I_A if self.I_A is not None else courant(self.systeme, self.P_kW, self.U_V, self.cos_phi)
        self.courant_A = I = base * self.coefficient_I
        if self.resistivite_ohm_m is not None:
            _positif('resistivite_ohm_m', self.resistivite_ohm_m)
            rho = self.resistivite_ohm_m
        elif self.T_ame_degC is None:
            raise ValueError("T_ame_degC exigée : la résistance dépend de la température de l'âme")
        else:
            rho = METAUX[self.metal][0] * (1.0 + METAUX[self.metal][1] * (self.T_ame_degC - 20.0))
        X = 0.0
        if self.systeme != 'continu':
            if self.X_ohm_km is None:
                raise ValueError("réactance exigée en alternatif : donner X_ohm_km (0 pour la négliger)")
            _positif('X_ohm_km', self.X_ohm_km, zero_admis=True)
            X = self.X_ohm_km * self.longueur_m / 1000.0
        k = SYSTEMES[self.systeme][1]
        reste = self.dU_max_pct / 100.0 * self.U_V - k * X * I * math.sqrt(1.0 - self.cos_phi ** 2)
        if reste <= 0.0:
            raise ValueError("la réactance consomme à elle seule la chute de tension admise : aucune section ne "
                             "convient, mettre des câbles en parallèle ou relever la tension")
        self.section_calculee_mm2 = k * rho * self.longueur_m * I * self.cos_phi / reste * 1e6
        self.critere_intensite = 'non vérifié'
        table = None
        if self.I_admissibles_A is not None:
            table = {float(s): float(v) for s, v in self.I_admissibles_A.items()}
            self.critere_intensite = 'vérifié'
        # effet de peau non traité ici : le choix s'arrête avant 630 mm² en alternatif
        sections = [s for s in sorted(R20_OHM_KM[self.metal])
                    if self.systeme == 'continu' or s < SECTION_EFFET_PEAU]
        self.cable = None
        for s in sections:
            if s < self.section_calculee_mm2 * (1.0 - 1e-9):
                continue
            if table is not None and not table.get(float(s), 0.0) >= I:
                continue
            c = self._cable(s)
            if c.dU_pct <= self.dU_max_pct * (1.0 + 1e-9):
                self.cable = c
                break
        if self.cable is None:
            raise ValueError(f"aucune section jusqu'à {sections[-1]:g} mm² ne convient (calcul "
                             f"{self.section_calculee_mm2:.0f} mm², {I:.0f} A) : mettre des câbles en parallèle, ou "
                             "compléter I_admissibles_A")
        self.section_mm2 = self.cable.section_mm2
        self.dU_pct, self.pertes_W = self.cable.dU_pct, self.cable.pertes_W
        self.df = build_df(self, {
            'Courant de calcul (A)': I, 'Section calculée (mm2)': self.section_calculee_mm2,
            'Section retenue (mm2)': self.section_mm2, 'Chute de tension (%)': self.dU_pct,
            'Pertes Joule (W)': self.pertes_W, "Critère d'intensité": self.critere_intensite})
        return self.df
