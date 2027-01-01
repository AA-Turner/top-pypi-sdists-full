# -*- coding: utf-8 -*-
"""Ventilateur ou pompe à débit variable : énergie annuelle selon le profil de charge et le mode de réglage, gain, retour.

    énergie = P100 × Σ [ heures × puissance relative (débit) ]

P100 : puissance ÉLECTRIQUE au débit nominal, sans organe de réglage. Avec une puissance à l'arbre, donner le rendement
du moteur. Le profil est une liste de débits (% du nominal) et la liste des heures par an de chaque palier.

MODES DE RÉGLAGE (puissance relative pour un débit relatif q) :
* ``débit constant`` : 1, l'appareil débite toujours le nominal ;
* ``étranglement au refoulement`` (registre ou vanne) et ``aubages d'entrée`` (ventilateur seul) : courbe publiée ;
* ``marche/arrêt`` : q, l'appareil tourne à plein débit une part q du temps et déplace le même volume ;
* ``vitesse variable, similitude`` : q × [s + (1 − s) q²] / rendement du variateur ; s = part de la pression nominale qui
  ne dépend pas du débit (consigne de pression en gaine, hauteur géométrique). s = 0 donne la loi du cube ;
* ``vitesse variable, courbe publiée`` : la même source que les autres courbes, variateur compris ;
* ``courbe saisie`` : {débit %: puissance %}, données du constructeur ou mesures.

COURBES PUBLIÉES, en % de P100 (``CURVES``) ; interpolation linéaire, refus hors du tableau :
* ``Kreith 2007`` : ventilateurs et pompes, 30 à 100 % du débit. À 100 % elle dépasse 100 : c'est la perte de l'organe ;
* ``Krarti 2011`` : ventilateurs seuls, 40 à 100 %.
Elles s'écartent (registre à 40 % du débit : 67 contre 77). Ce sont des courbes types : le gain d'un projet se
confirme avec la courbe de l'appareil.

AVANT / APRÈS : ``mode_after`` = « aucun » donne la seule consommation du premier mode.

SOURCES (``references()``), pages du PDF : Krarti 2011, éq. 7.15 à 7.17 p. 186 et Table 7.6 p. 187 ; Kreith et Goswami
2007, p. 414 ; Emadi 2005, p. 277 à 279 ; Beggs 2009, p. 304-305 ; Turner 2005, p. 319.

VALIDATION (test/Reference/test_vb164_debits_et_recuperation.py), calculé / publié :
    Krarti ex. 7.2 p. 187-189, 35 hp, 3 500 h : débit constant 101 539 / 101 539 kWh/an ; registre 92 705 / 92 690 ;
    aubages 71 788 / 71 832 ; variateur 52 394 / 52 394 ; loi du cube 40 372 / 40 587 (le livre arrondit, puis additionne mal) ;
    retours 7,9 ; 5,4 ; 3,7 ; 2,9 ans / 7,9 ; 5,4 ; 3,7 ; 3,0 ;
    Beggs 2009 ex. 14.3 p. 304-305 (= 2002, ex. 12.3 p. 236-237), 2,06 → 1,8 m³/s : registre 1 350 / 1 350 W, vitesse
    réduite 687,2 / 687,2 W, soit −33,3 et −49,1 % ;
    Emadi p. 277-279, pompe de 125 hp, s = 0,186 lu sur la figure 7.59 : 48,3 / 48,0 % de la puissance à 75 % du débit ;
    19,5 / 22,4 % à 50 %, soit −13 % : le rendement de la pompe baisse, le modèle ne le voit pas ;
    Turner p. 319, 100 hp, courbe Kreith contre la sienne : registre 23 454 / 24 600 $ ; aubages 18 240 / 19 600 ;
    variateur 13 316 / 13 900, soit −4 à −7 % entre deux sources.
ERREUR DE LIVRE :
    Krarti ex. 7.1 p. 182 : l'« économie » imprimée, 33 728 kWh/an, est la consommation qui RESTE à 61 % du débit ;
    l'économie vaut 114 867 kWh/an.

Aucune puissance, aucun prix ni aucune part statique n'est supposé : s vaut 0 tant qu'on ne le saisit pas.

LIMITES : similitude à rendement constant de la machine et du moteur (énergie sous-estimée sous 50 % du débit environ) ;
pas de vitesse minimale, d'énergie de démarrage ni de prime de puissance ; heures d'arrêt à ne pas saisir.
"""
import math

from Facture.ProjectEconomics import simple_payback
from ThermodynamicCycles.results_frame import build_df, clear_results, vider_si_refus

VENTILATEUR, POMPE = 'ventilateur', 'pompe'
CONSTANT, ETRANGLEMENT, AUBAGES = 'débit constant', 'étranglement au refoulement', "aubages d'entrée"
MARCHE_ARRET, SIMILITUDE = 'marche/arrêt', 'vitesse variable, similitude'
VITESSE_PUBLIEE, SAISIE = 'vitesse variable, courbe publiée', 'courbe saisie'
MODES = [CONSTANT, ETRANGLEMENT, AUBAGES, MARCHE_ARRET, SIMILITUDE, VITESSE_PUBLIEE, SAISIE]
AUCUN = 'aucun'
KREITH, KRARTI = 'Kreith 2007', 'Krarti 2011'

_DEBITS_KREITH = (30, 40, 50, 60, 70, 80, 90, 100)


def _kreith(*puissances):
    return tuple(zip(_DEBITS_KREITH, puissances))


#: {(source, machine, mode): ((débit %, puissance %), …)}
CURVES = {
    # Kreith et Goswami 2007, p. PDF 414 (10-17) ; rang 30 % en tête
    (KREITH, VENTILATEUR, AUBAGES): _kreith(41, 46, 50, 56, 64, 73, 86, 102),
    (KREITH, VENTILATEUR, ETRANGLEMENT): _kreith(59, 67, 74, 81, 88, 94, 98, 103),
    (KREITH, VENTILATEUR, VITESSE_PUBLIEE): _kreith(9, 15, 22, 31, 43, 58, 76, 102),
    (KREITH, POMPE, ETRANGLEMENT): _kreith(59, 65, 71, 77, 83, 89, 96, 101),
    (KREITH, POMPE, VITESSE_PUBLIEE): _kreith(8, 13, 19, 30, 41, 58, 77, 103),
    # Krarti 2011, Table 7.6 p. PDF 187 ; « actual performance » pour le variateur
    (KRARTI, VENTILATEUR, ETRANGLEMENT): ((40, 77), (60, 88), (80, 96), (100, 100)),
    (KRARTI, VENTILATEUR, AUBAGES): ((40, 51), (60, 61), (80, 78), (100, 100)),
    (KRARTI, VENTILATEUR, VITESSE_PUBLIEE): ((40, 16), (60, 36), (80, 64), (100, 100)),
}


class VariableFlowProfileError(ValueError):
    """Donnée manquante ou incohérente."""


def references():
    """Citations du modèle et de ses cas de validation."""
    from ThermodynamicCycles.References import cite
    return (cite('krarti_2011', chapter='7', table='7.6', page='182 et 186-189 (PDF)',
                 note='éq. 7.15 à 7.17, Examples 7.1 et 7.2'),
            cite('kreith_goswami_2007', chapter='10', page='414 (PDF)', note='puissance relative, ventilateurs et pompes'),
            cite('emadi_2005', chapter='7', table='7.4', page='277-279 (PDF)', note='pompe de 125 hp, hauteur géométrique'),
            cite('beggs_2009', chapter='14', page='304-305 (PDF)', note='Example 14.3'),
            cite('beggs_2002', chapter='12', page='236-237 (PDF)', note='Example 12.3, même énoncé'),
            cite('turner_2005', chapter='11', page='319 (PDF)', note='ventilateur de 100 hp, quatre réglages'))


def _fr(valeur, forme='%.4g'):
    return (forme % valeur).replace('.', ',')


def _nombre(nom, valeur, maxi=math.inf, strict=True):
    if valeur is None:
        raise VariableFlowProfileError('donnée manquante : %s' % nom)
    if isinstance(valeur, (str, bool, list, tuple, dict)):
        raise VariableFlowProfileError('%s = %r : un seul nombre attendu' % (nom, valeur))
    if not (math.isfinite(valeur) and valeur <= maxi and (valeur > 0 if strict else valeur >= 0)):
        raise VariableFlowProfileError('%s = %r : valeur %s%s attendue' % (
            nom, valeur, 'positive' if strict else 'positive ou nulle', '' if maxi == math.inf else ', au plus %g,' % maxi))
    return float(valeur)


def _suite(nom, valeur, maxi):
    """Liste de nombres positifs ; un nombre seul est un profil à un palier."""
    if valeur is None:
        raise VariableFlowProfileError('donnée manquante : %s' % nom)
    if isinstance(valeur, (int, float)):
        valeur = [valeur]
    if not isinstance(valeur, (list, tuple)) or not valeur:
        raise VariableFlowProfileError('%s : liste de nombres attendue, un par palier' % nom)
    return [_nombre('%s, palier %d' % (nom, i + 1), v, maxi) for i, v in enumerate(valeur)]


def _points(nom, courbe):
    """[(débit %, puissance %)] triés d'une courbe saisie."""
    if not isinstance(courbe, dict) or not courbe:
        raise VariableFlowProfileError('%s : {débit %%: puissance %%, …} attendu' % nom)
    try:
        points = sorted((float(q), float(p)) for q, p in courbe.items())
    except (TypeError, ValueError):
        raise VariableFlowProfileError('%s : débit ou puissance non numérique' % nom) from None
    for q, p in points:
        _nombre('%s, débit' % nom, q, 100)
        _nombre('%s, puissance à %s %%' % (nom, _fr(q)), p)
    return points


def _interpoler(nom, points, q):
    if not points[0][0] <= q <= points[-1][0]:
        raise VariableFlowProfileError('%s : débit de %s %% hors de la courbe (%s à %s %%)' % (
            nom, _fr(q), _fr(points[0][0]), _fr(points[-1][0])))
    for (q1, p1), (q2, p2) in zip(points, points[1:]):
        if q <= q2:
            return p1 + (p2 - p1) * (q - q1) / (q2 - q1)
    return points[0][1]


def power_ratio(mode, flow_pct, machine=VENTILATEUR, source=KREITH, static_fraction=0.0, drive_efficiency=1.0, curve=None):
    """Puissance électrique relative (% du nominal) d'un mode de réglage au débit ``flow_pct`` (% du nominal)."""
    if mode not in MODES:
        raise VariableFlowProfileError('mode de réglage : %r inconnu (%s)' % (mode, ' ; '.join(MODES)))
    q = _nombre('débit', flow_pct, 100)
    if mode == CONSTANT:
        return 100.0
    if mode == MARCHE_ARRET:
        return q
    if mode == SIMILITUDE:
        s = _nombre('part de pression statique', static_fraction, 1, strict=False)
        return q * (s + (1 - s) * (q / 100) ** 2) / _nombre('rendement du variateur', drive_efficiency, 1)
    if mode == SAISIE:
        return _interpoler(SAISIE, _points(SAISIE, curve), q)
    if (source, machine, mode) not in CURVES:
        raise VariableFlowProfileError("« %s » pour %s : pas de courbe dans %s ; changer de source ou choisir « %s »" % (
            mode, 'une pompe' if machine == POMPE else 'un ventilateur', source, SAISIE))
    return _interpoler('%s, %s' % (mode, source), CURVES[source, machine, mode], q)


class Object:
    INTERFACE = {
        'titre': 'Débit variable : ventilateur ou pompe', 'entrees': [], 'sorties': [],
        'parametres': [
            {'k': 'power_full_kW', 'l': 'Puissance au débit nominal, sans réglage', 'u': 'kW', 'defaut': None},
            {'k': 'motor_efficiency', 'l': 'Rendement du moteur (1 = puissance électrique)', 'u': '', 'defaut': 1.0},
            {'k': 'flow_pct', 'l': 'Débit de chaque palier (liste)', 'u': '% du nominal', 'defaut': None},
            {'k': 'hours', 'l': 'Heures de chaque palier (liste)', 'u': 'h/an', 'defaut': None},
            {'k': 'static_fraction', 'l': 'Similitude : part de pression fixe (0 à 1)', 'u': '', 'defaut': 0.0},
            {'k': 'drive_efficiency', 'l': 'Similitude : rendement du variateur', 'u': '', 'defaut': 1.0},
            {'k': 'curve_before', 'l': 'Avant : courbe {débit %: puissance %}', 'u': '', 'defaut': None},
            {'k': 'curve_after', 'l': 'Après : courbe {débit %: puissance %}', 'u': '', 'defaut': None},
            {'k': 'energy_price', 'l': "Prix de l'électricité (vide = non chiffré)", 'u': 'monnaie/kWh', 'defaut': None},
            {'k': 'investment', 'l': 'Investissement (vide = non chiffré)', 'u': 'monnaie', 'defaut': None},
            {'k': 'currency', 'l': 'Monnaie (libellé)', 'u': '', 'defaut': ''}],
        # textes en clair, pas les constantes : INTERFACE se lit sans importer le module
        'choix': [
            {'k': 'machine', 'l': 'Machine', 'options': ['ventilateur', 'pompe'], 'defaut': 'ventilateur'},
            {'k': 'mode_before', 'l': 'Réglage avant',
             'options': ['débit constant', 'étranglement au refoulement', "aubages d'entrée", 'marche/arrêt',
                         'vitesse variable, similitude', 'vitesse variable, courbe publiée', 'courbe saisie'], 'defaut': 'étranglement au refoulement'},
            {'k': 'mode_after', 'l': 'Réglage après',
             'options': ['aucun', 'débit constant', 'étranglement au refoulement', "aubages d'entrée", 'marche/arrêt',
                         'vitesse variable, similitude', 'vitesse variable, courbe publiée', 'courbe saisie'], 'defaut': 'aucun'},
            {'k': 'curve_source', 'l': 'Source des courbes publiées', 'options': ['Kreith 2007', 'Krarti 2011'],
             'defaut': 'Kreith 2007'}],
        'resultats': [
            {'k': 'energy_before', 'l': 'Consommation avant', 'u': 'kWh/an'},
            {'k': 'energy_after', 'l': 'Consommation après', 'u': 'kWh/an'},
            {'k': 'savings', 'l': 'Économie', 'u': 'kWh/an'},
            {'k': 'savings_pct', 'l': 'Économie', 'u': '%'},
            {'k': 'cost_before', 'l': 'Coût avant', 'u': 'monnaie/an'},
            {'k': 'annual_gain', 'l': 'Gain annuel', 'u': 'monnaie/an'},
            {'k': 'payback', 'l': 'Temps de retour simple', 'u': 'ans'},
            {'k': 'total_hours', 'l': 'Heures de marche', 'u': 'h/an'},
            {'k': 'mean_flow_pct', 'l': 'Débit moyen', 'u': '% du nominal'},
            {'k': 'mean_power_before', 'l': 'Puissance électrique moyenne avant', 'u': 'kW'},
            {'k': 'mean_power_after', 'l': 'Puissance électrique moyenne après', 'u': 'kW'},
            {'k': 'power_steps_before', 'l': 'Avant : puissance des paliers', 'u': '% du nominal'},
            {'k': 'power_steps_after', 'l': 'Après : puissance des paliers', 'u': '% du nominal'},
            {'k': 'message', 'l': 'À retenir', 'u': ''}]}

    def __init__(self):
        self.Timestamp = None
        for p in self.INTERFACE['parametres'] + self.INTERFACE['choix']:
            setattr(self, p['k'], p['defaut'])
        self.df = []

    def _paliers(self, mode, courbe, debits):
        return [power_ratio(mode, q, self.machine, self.curve_source, self.static_fraction, self.drive_efficiency, courbe)
                for q in debits]

    def _saisies_ignorees(self):
        modes = (self.mode_before, self.mode_after)
        messages = []
        if SIMILITUDE not in modes and (self.static_fraction != 0 or self.drive_efficiency != 1):
            messages.append('Part de pression fixe ou rendement du variateur non utilisés : aucun réglage par similitude.')
        for quand, mode, courbe in (('avant', self.mode_before, self.curve_before), ('après', self.mode_after, self.curve_after)):
            if courbe is not None and mode != SAISIE:
                messages.append('Courbe %s non utilisée : choisir « %s ».' % (quand, SAISIE))
        if self.investment is not None and (self.mode_after == AUCUN or self.energy_price is None):
            messages.append("Temps de retour non calculé : il faut un réglage après et le prix de l'électricité.")
        return messages

    @vider_si_refus
    def calculate(self):
        clear_results(self)
        for c in self.INTERFACE['choix']:
            if getattr(self, c['k']) not in c['options']:
                raise VariableFlowProfileError('%s : %r inconnu (%s)' % (c['l'], getattr(self, c['k']), ' ; '.join(c['options'])))
        P = _nombre('puissance au débit nominal', self.power_full_kW) / _nombre('rendement du moteur', self.motor_efficiency, 1)
        debits, heures = _suite('débit', self.flow_pct, 100), _suite('heures', self.hours, 8784)
        if len(debits) != len(heures):
            raise VariableFlowProfileError('%d débit(s) pour %d durée(s) : une durée par palier' % (len(debits), len(heures)))
        total = sum(heures)
        if total > 8784 + 1e-6:
            raise VariableFlowProfileError("%s h au total : plus que les heures d'une année" % _fr(total, '%.0f'))
        prix = None if self.energy_price is None else _nombre("prix de l'électricité", self.energy_price)
        investissement = None if self.investment is None else _nombre('investissement', self.investment)
        messages = self._saisies_ignorees()

        def energie(paliers):
            return P * sum(h * p for h, p in zip(heures, paliers)) / 100

        avant = self._paliers(self.mode_before, self.curve_before, debits)
        self.energy_before = energie(avant)
        self.total_hours, self.mean_flow_pct = total, sum(h * q for h, q in zip(heures, debits)) / total
        self.mean_power_before = self.energy_before / total
        self.power_steps_before = [round(p, 2) for p in avant]
        if prix is not None:
            self.cost_before = self.energy_before * prix
        if self.mode_after != AUCUN:
            apres = self._paliers(self.mode_after, self.curve_after, debits)
            self.energy_after = energie(apres)
            self.mean_power_after = self.energy_after / total
            self.power_steps_after = [round(p, 2) for p in apres]
            self.savings = self.energy_before - self.energy_after
            self.savings_pct = 100 * self.savings / self.energy_before
            if self.savings <= 0:
                messages.append('Aucune économie.')
            if prix is not None:
                self.annual_gain = self.savings * prix
                if investissement is not None and self.annual_gain > 0:
                    self.payback = simple_payback(investissement, self.annual_gain)
        if SIMILITUDE in (self.mode_before, self.mode_after):
            gagne = self.mode_after == SIMILITUDE
            if self.static_fraction == 0:
                messages.append('Loi du cube : %s, sans pression fixe.' % (
                    'gain maximal' if gagne else 'consommation minimale'))
            if min(debits) < 50:
                messages.append('Sous 50 %% du débit, le rendement baisse : %s.' % (
                    'gain surestimé' if gagne else 'consommation sous-estimée'))
        self.message = ' '.join(messages) or 'Débit moyen de %s %% pendant %s h.' % (
            _fr(self.mean_flow_pct, '%.0f'), _fr(total, '%.0f'))
        self.df = build_df(self, {'%s (%s)' % (r['l'], r['u']) if r['u'] else r['l']: getattr(self, r['k'])
                                  for g in ('parametres', 'choix', 'resultats')
                                  for r in ({'u': '', **c} for c in self.INTERFACE[g])})
        return self.df
