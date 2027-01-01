# -*- coding: utf-8 -*-
"""Degrés-jours de chauffage et de froid à N'IMPORTE QUELLE base, depuis la moyenne et l'écart-type de chaque mois.

Les stations publient des degrés-jours à une ou deux bases. La base utile est la température d'équilibre du bâtiment, qui
change avec l'isolation et les apports. La méthode de Schoenau et Kehrig suppose les températures journalières du mois
réparties selon une loi normale :

    chauffage = N s [Z F(Z) + f(Z)],  Z = (Tb − T) / s          froid = même formule, Z = (T − Tb) / s

T : température moyenne du mois ; s : écart-type des moyennes JOURNALIÈRES ; N : jours ; f et F : densité et fonction de
répartition de la loi normale centrée réduite.

``table`` donne {base °C: degrés-jours de chauffage} pour ``Building.DegreeDayHeating`` (champ ``degree_days_table``), qui
recalcule alors la température d'équilibre avant et après travaux.

SOURCES (``references()``) : ASHRAE Fundamentals 2021, ch. 14, éq. 32 à 37 et Example 10, p. 14.12 et 14.13 ; Krarti 2011,
éq. 6.30 à 6.35 et Example 6.2, p. PDF 152-153.

VALIDATION (test/Reference/test_vb164_etancheite_eau_chaude.py), calculé / publié :
    ASHRAE ex. 10, Atlanta, octobre, base 15 °C : 19,4 / 19,4 K.j de chauffage et 96,9 / 96,9 K.j de froid ;
    Krarti ex. 6.2, Denver, mai, base 60 °F : 156,5 / 156,5 et 69,7 / 69,7 °F.j ;
    identité chauffage − froid = N (Tb − T), à 1e-12 ; 30 ans de mois tirés d'une loi normale : à 1 % de la somme jour par jour.

LIMITES : l'ASHRAE annonce 5 K.j d'écart par mois pour la plupart des stations. Aucun écart-type n'est supposé : le prendre
dans les données de la station, ou le calculer sur les moyennes journalières (``monthly_statistics``), jamais horaires.
"""
import math

from ThermodynamicCycles.results_frame import build_df, clear_results, vider_si_refus

JOURS = (31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31)


class MonthlyDegreeDaysError(ValueError):
    """Donnée manquante ou incohérente."""


def references():
    """Citations du modèle et de ses cas de validation."""
    from ThermodynamicCycles.References import cite
    return (cite('ashrae_fundamentals_2021', chapter='14', page='14.12 et 14.13', note='éq. 32 à 37, Example 10'),
            cite('krarti_2011', chapter='6', page='152-153 (PDF)', note='éq. 6.30 à 6.35, Example 6.2'))


def month_degree_days(T_mean, sd, base, days):
    """(chauffage, froid) d'un mois, en K.jour ; ``sd`` = 0 : tous les jours à la moyenne."""
    if sd == 0:
        return days * max(0.0, base - T_mean), days * max(0.0, T_mean - base)
    z = (base - T_mean) / sd
    f = math.exp(-z * z / 2) / math.sqrt(2 * math.pi)
    F = 0.5 * math.erfc(-z / math.sqrt(2))
    return days * sd * max(0.0, z * F + f), days * sd * max(0.0, -z * (1 - F) + f)


def monthly_statistics(daily_means_C):
    """(moyenne, écart-type) d'une liste de températures moyennes JOURNALIÈRES d'un même mois (plusieurs années admises)."""
    t = [float(v) for v in daily_means_C]
    if len(t) < 2 or not all(math.isfinite(v) for v in t):
        raise MonthlyDegreeDaysError('températures journalières : au moins deux valeurs, sans manque')
    m = sum(t) / len(t)
    return m, math.sqrt(sum((v - m) ** 2 for v in t) / (len(t) - 1))


def _liste(nom, valeur, mini, maxi, taille=None):
    if isinstance(valeur, (int, float)) and not isinstance(valeur, bool):
        valeur = [valeur] * (taille or 1)
    if not isinstance(valeur, (list, tuple)) or not valeur:
        raise MonthlyDegreeDaysError('%s : liste de nombres attendue, un par mois' % nom)
    if taille is not None and len(valeur) != taille:
        raise MonthlyDegreeDaysError('%s : %d valeur(s) pour %d mois' % (nom, len(valeur), taille))
    for i, v in enumerate(valeur):
        if isinstance(v, bool) or not isinstance(v, (int, float)) or not mini <= v <= maxi:
            raise MonthlyDegreeDaysError('%s, mois %d : %r ; %g à %g attendu' % (nom, i + 1, v, mini, maxi))
    return [float(v) for v in valeur]


class Object:
    INTERFACE = {
        'titre': 'Degrés-jours mensuels', 'entrees': [], 'sorties': [],
        'parametres': [
            {'k': 'T_mean_C', 'l': 'Température moyenne de chaque mois (liste)', 'u': '°C', 'defaut': None},
            {'k': 'sd_C', 'l': 'Écart-type des moyennes journalières (liste ou valeur)', 'u': 'K', 'defaut': None},
            {'k': 'days', 'l': 'Jours de chaque mois (vide = calendrier, 12 mois)', 'u': 'j', 'defaut': None},
            {'k': 'base_heating_C', 'l': 'Base de chauffage', 'u': '°C', 'defaut': 18.0},
            {'k': 'base_cooling_C', 'l': 'Base de froid (vide = la même)', 'u': '°C', 'defaut': None},
            {'k': 'bases_C', 'l': 'Bases de la table (liste, vide = aucune)', 'u': '°C', 'defaut': None}],
        'choix': [],
        'resultats': [
            {'k': 'hdd', 'l': 'Degrés-jours de chauffage', 'u': 'K.j'},
            {'k': 'cdd', 'l': 'Degrés-jours de froid', 'u': 'K.j'},
            {'k': 'hdd_months', 'l': 'Chauffage, par mois', 'u': 'K.j'},
            {'k': 'cdd_months', 'l': 'Froid, par mois', 'u': 'K.j'},
            {'k': 'T_year_C', 'l': 'Température moyenne de la période', 'u': '°C'},
            {'k': 'total_days', 'l': 'Durée de la période', 'u': 'j'},
            {'k': 'table', 'l': 'Table {base °C: degrés-jours de chauffage}', 'u': 'K.j'},
            {'k': 'message', 'l': 'À retenir', 'u': ''}]}

    def __init__(self):
        self.Timestamp = None
        for p in self.INTERFACE['parametres']:
            setattr(self, p['k'], p['defaut'])
        self.df = []

    @vider_si_refus
    def calculate(self):
        clear_results(self)
        T = _liste('température moyenne', self.T_mean_C, -60, 60)
        if len(T) > 12:
            raise MonthlyDegreeDaysError('%d mois : 12 au plus' % len(T))
        if self.sd_C is None:
            raise MonthlyDegreeDaysError('donnée manquante : écart-type des températures moyennes journalières')
        s = _liste('écart-type', self.sd_C, 0, 20, len(T))
        if self.days is None:
            if len(T) != 12:
                raise MonthlyDegreeDaysError('moins de 12 mois : saisir les jours de chaque mois')
            jours = [float(j) for j in JOURS]
        else:
            jours = _liste('jours', self.days, 1, 31, len(T))
        chaud = _liste('base de chauffage', self.base_heating_C, -30, 40)[0]
        froid = chaud if self.base_cooling_C is None else _liste('base de froid', self.base_cooling_C, -30, 40)[0]
        mois = list(zip(T, s, jours))
        h = [month_degree_days(t, e, chaud, j)[0] for t, e, j in mois]
        c = [month_degree_days(t, e, froid, j)[1] for t, e, j in mois]
        self.hdd, self.cdd = sum(h), sum(c)
        self.hdd_months, self.cdd_months = [round(v, 1) for v in h], [round(v, 1) for v in c]
        self.total_days = sum(jours)
        self.T_year_C = sum(t * j for t, _, j in mois) / self.total_days
        if self.bases_C is not None:
            bases = _liste('bases de la table', self.bases_C, -30, 40)
            self.table = {b: round(sum(month_degree_days(t, e, b, j)[0] for t, e, j in mois), 1) for b in sorted(set(bases))}
        self.message = '1 K de moins sur la base : %s K.j de chauffage en moins.' % ('%.0f' % (
            self.hdd - sum(month_degree_days(t, e, chaud - 1, j)[0] for t, e, j in mois)))
        self.df = build_df(self, {'%s (%s)' % (r['l'], r['u']) if r['u'] else r['l']: getattr(self, r['k'])
                                  for g in ('parametres', 'resultats') for r in self.INTERFACE[g]})
        return self.df
