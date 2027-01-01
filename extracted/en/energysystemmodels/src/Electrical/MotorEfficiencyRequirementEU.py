# -*- coding: utf-8 -*-
"""UNION EUROPÉENNE : rendement minimal des moteurs IE2 et IE3 exigé par le règlement (CE) n° 640/2009, à 50 Hz.

Exigence de l'Union européenne, pas une loi physique : un autre pays a ses propres seuils et ses propres dates. Le rendement
rendu est un MINIMUM à la puissance nominale ; celui de la plaque ou du catalogue du moteur choisi le remplace dès qu'il est connu.

DOMAINE : moteurs à induction triphasés à une vitesse, 2, 4 ou 6 pôles, 0,75 à 375 kW à l'arbre, 50 Hz.
* puissance du tableau : valeur du tableau ; de 200 à 375 kW, une seule valeur ;
* autre puissance : interpolation entre les deux lignes voisines, linéaire en log10(P). C'est un choix de la librairie, le
  tableau du règlement ne donne que les puissances normalisées ; un message le rappelle.

DATES du règlement 640/2009 : IE2 depuis le 16/06/2011 ; IE3, ou IE2 avec variateur, depuis le 01/01/2015 de 7,5 à 375 kW et
depuis le 01/01/2017 de 0,75 à 375 kW.

IE4, 8 PÔLES ET AUTRES PUISSANCES : REFUSÉS. Le règlement (UE) 2019/1781, en vigueur depuis le 01/07/2021 (Energie Plus n° 672,
p. 33), et la norme CEI 60034-30-1 ne sont pas dans la bibliothèque. Ma et Bai p. 53 n'annoncent pour IE4 qu'un objectif,
15 % de pertes de moins qu'IE3 : ce n'est pas un seuil.

USAGE : ``efficiency`` est le rendement après remplacement de ``Facture.EquipmentReplacement`` (``efficiency_after``) :
    neuf = MotorEfficiencyRequirementEU.Object(); neuf.rated_power, neuf.poles, neuf.ie_class = 37, 4, 'IE3'; neuf.calculate()
    r = EquipmentReplacement.Object(); r.efficiency_after = neuf.efficiency

SOURCES (``references()``), pages du PDF : Waide et Brunner 2011 (AIE), table 32 p. 93, qui reproduit le règlement 640/2009 ;
Ma et Bai 2018, tables 2.4 et 2.5 p. 55-56 (norme CEI 60034-30:2008).

VALIDATION (test/Reference/test_vb164_transformateurs_moteurs.py), calculé / publié :
    les 132 seuils IE2 et IE3 de Waide p. 93 et de Ma p. 55-56 sont identiques ; Waide va jusqu'à 375 kW, Ma jusqu'à 370 ;
    37 kW, 4 pôles, 6 000 h, 92 % remplacé par IE3 : 4 883 / 4 883 kWh/an (calcul d'une formation d'audit, pas une publication).
ÉCART DE LIVRE :
    Ma et Bai p. 54 et table 2.6 p. 56 : la formule d'interpolation de la norme, avec les coefficients imprimés, s'écarte des
    tableaux du même livre : 0,24 point (IE2, 2 pôles), 0,3 (4 pôles) et 0,8 (IE3, 6 pôles, 0,75 kW). Elle n'est pas employée.

LIMITES : rendement à pleine charge seulement (charge partielle : ``Electrical.InductionMotor``) ; ni moteur à 60 Hz, ni moteur
monophasé, ni vitesse variable ; les exclusions du règlement (moteurs immergés, moteurs-freins...) ne sont pas contrôlées.
"""
import math

from ThermodynamicCycles.results_frame import build_df, clear_results, vider_si_refus

IE2, IE3 = 'IE2', 'IE3'
POLES = (2, 4, 6)
#: kW ; la dernière ligne vaut de 200 à 375 kW
POWERS = (0.75, 1.1, 1.5, 2.2, 3, 4, 5.5, 7.5, 11, 15, 18.5, 22, 30, 37, 45, 55, 75, 90, 110, 132, 160, 200)
P_MAX = 375.0
#: Waide et Brunner 2011, table 32 p. PDF 93 (règlement 640/2009) : {(classe, pôles): % à chaque puissance de ``POWERS``}
TABLE = {
    (IE2, 2): (77.4, 79.6, 81.3, 83.2, 84.6, 85.8, 87.0, 88.1, 89.4, 90.3, 90.9, 91.3, 92.0, 92.5, 92.9, 93.2, 93.8, 94.1, 94.3,
               94.6, 94.8, 95.0),
    (IE2, 4): (79.6, 81.4, 82.8, 84.3, 85.5, 86.6, 87.7, 88.7, 89.8, 90.6, 91.2, 91.6, 92.3, 92.7, 93.1, 93.5, 94.0, 94.2, 94.5,
               94.7, 94.9, 95.1),
    (IE2, 6): (75.9, 78.1, 79.8, 81.8, 83.3, 84.6, 86.0, 87.2, 88.7, 89.7, 90.4, 90.9, 91.7, 92.2, 92.7, 93.1, 93.7, 94.0, 94.3,
               94.6, 94.8, 95.0),
    (IE3, 2): (80.7, 82.7, 84.2, 85.9, 87.1, 88.1, 89.2, 90.1, 91.2, 91.9, 92.4, 92.7, 93.3, 93.7, 94.0, 94.3, 94.7, 95.0, 95.2,
               95.4, 95.6, 95.8),
    (IE3, 4): (82.5, 84.1, 85.3, 86.7, 87.7, 88.6, 89.6, 90.4, 91.4, 92.1, 92.6, 93.0, 93.6, 93.9, 94.2, 94.6, 95.0, 95.2, 95.4,
               95.6, 95.8, 96.0),
    (IE3, 6): (78.9, 81.0, 82.5, 84.3, 85.6, 86.8, 88.0, 89.1, 90.3, 91.2, 91.7, 92.2, 92.9, 93.3, 93.7, 94.1, 94.6, 94.9, 95.1,
               95.4, 95.6, 95.8),
}


class MotorEfficiencyRequirementError(ValueError):
    """Moteur hors du règlement ou des sources détenues."""


def references():
    """Citations du tableau et de sa seconde source."""
    from ThermodynamicCycles.References import cite
    return (cite('waide_brunner_2011', table='32', page='93 (PDF)', note='règlement (CE) n° 640/2009, 50 Hz'),
            cite('ma_bai_2018', chapter='2', table='2.4 et 2.5', page='55-56 (PDF)', note='CEI 60034-30:2008, mêmes seuils'))


def minimum_efficiency(rated_power, poles=4, ie_class=IE3):
    """(rendement minimal en %, vrai s'il vient du tableau) pour une puissance à l'arbre en kW."""
    if ie_class == 'IE4':
        raise MotorEfficiencyRequirementError(
            'IE4 : seuils non détenus (règlement UE 2019/1781, CEI 60034-30-1) ; saisir le rendement de la plaque')
    if ie_class not in (IE2, IE3):
        raise MotorEfficiencyRequirementError('classe de rendement %r inconnue (IE2 ; IE3)' % (ie_class,))
    if poles not in POLES:
        raise MotorEfficiencyRequirementError('%r pôles : le règlement 640/2009 couvre 2, 4 et 6 pôles' % (poles,))
    if rated_power is None:
        raise MotorEfficiencyRequirementError("donnée manquante : puissance nominale à l'arbre")
    if isinstance(rated_power, (str, bool)) or not math.isfinite(rated_power):
        raise MotorEfficiencyRequirementError('puissance nominale %r : nombre attendu, en kW' % (rated_power,))
    if not POWERS[0] <= rated_power <= P_MAX:
        raise MotorEfficiencyRequirementError('puissance nominale %g kW : le règlement 640/2009 va de 0,75 à 375 kW' % rated_power)
    ligne = TABLE[ie_class, poles]
    if rated_power >= POWERS[-1]:
        return ligne[-1], True
    for puissance, rendement in zip(POWERS, ligne):
        if math.isclose(puissance, rated_power, rel_tol=1e-6):
            return rendement, True
    i = next(i for i, p in enumerate(POWERS) if p > rated_power)
    part = math.log(rated_power / POWERS[i - 1]) / math.log(POWERS[i] / POWERS[i - 1])
    return round(ligne[i - 1] + part * (ligne[i] - ligne[i - 1]), 2), False


class Object:
    INTERFACE = {
        'titre': 'Moteur : rendement minimal IE2 ou IE3 (Union européenne)', 'entrees': [], 'sorties': [],
        'parametres': [
            {'k': 'rated_power', 'l': "Puissance nominale à l'arbre", 'u': 'kW', 'defaut': None}],
        'choix': [
            {'k': 'poles', 'l': 'Nombre de pôles', 'options': [2, 4, 6], 'defaut': 4},
            {'k': 'ie_class', 'l': 'Classe de rendement', 'options': ['IE2', 'IE3'], 'defaut': 'IE3'}],
        'resultats': [
            {'k': 'efficiency_pct', 'l': 'Rendement minimal à pleine charge', 'u': '%'},
            {'k': 'efficiency', 'l': 'Rendement minimal (fraction)', 'u': ''},
            {'k': 'input_power', 'l': 'Puissance électrique à pleine charge', 'u': 'kW'},
            {'k': 'losses', 'l': 'Pertes maximales à pleine charge', 'u': 'kW'},
            {'k': 'message', 'l': 'À retenir', 'u': ''}]}

    def __init__(self):
        self.Timestamp = None
        self.rated_power = None
        self.poles, self.ie_class = 4, 'IE3'
        self.df = []

    @vider_si_refus
    def calculate(self):
        clear_results(self)
        self.efficiency_pct, du_tableau = minimum_efficiency(self.rated_power, self.poles, self.ie_class)
        self.efficiency = self.efficiency_pct / 100
        self.input_power = self.rated_power / self.efficiency
        self.losses = self.input_power - self.rated_power
        self.message = ('Minimum du règlement (CE) 640/2009, remplacé en 2021 ; prendre le rendement de la plaque dès qu\'il est connu.' if du_tableau
                        else 'Puissance hors du tableau du règlement (CE) 640/2009, remplacé en 2021 : interpolation entre les deux puissances voisines.')
        self.df = build_df(self, {'%s (%s)' % (r['l'], r['u']) if r['u'] else r['l']: getattr(self, r['k'])
                                  for g in ('parametres', 'choix', 'resultats')
                                  for r in ({'u': '', **c} for c in self.INTERFACE[g])})
        return self.df
