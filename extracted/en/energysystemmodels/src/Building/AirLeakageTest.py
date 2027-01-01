# -*- coding: utf-8 -*-
"""Test d'étanchéité à l'air (infiltrométrie, « blower door ») : perméabilité, surface de fuite, chaleur perdue, avant et après.

    débit = C × ΔP^n                    (C et n : droite des moindres carrés sur les logarithmes des points mesurés)
    surface de fuite = débit(ΔPr) / Cd × √(ρ / (2 ΔPr))
    infiltration = surface(4 Pa) / 1000 × √(Cs |Ti − Te| + Cw v²)      (m³/s, cm² ; modèle de Sherman et Grimsrud)

UN SEUL POINT mesuré : n ne se déduit pas, l'exposant saisi est pris (0,65, valeur courante de l'ASHRAE).

DEUX SURFACES, à ne pas confondre : ``ela_4Pa`` (4 Pa, Cd = 1, « effective leakage area »), seule admise dans le modèle
d'infiltration ; ``eqla_10Pa`` (10 Pa, Cd = 0,611, « equivalent leakage area »), proche de la taille réelle des trous.

``infiltration`` est l'air qui passe SANS ventilateur de test, au vent et à l'écart de température moyens saisis. La règle
rapide n50 / 20 est rendue à côté (``ach_rule_20``) : elle ignore le climat, la hauteur et l'abri.

Cs dépend de la hauteur (1 à 3 niveaux), Cw de la hauteur et de la classe d'abri : 1 sans obstacle, 2 maison isolée à la
campagne, 3 bâtiments de l'autre côté de la rue, 4 urbain, obstacles à plus d'une hauteur, 5 bâtiments accolés ou presque.

SOURCES (``references()``) : Krarti 2011, éq. 6.7 à 6.9 et Example 6.1, p. PDF 142 à 145 ; ASHRAE Fundamentals 2021,
ch. 16, éq. 40, 41 et 48, tables 4 à 6, p. 16.15 et 16.24 ; Shapiro 2016, p. PDF 75.

VALIDATION (test/Reference/test_vb164_etancheite_eau_chaude.py), calculé / publié :
    Krarti ex. 6.1, 14 points par essai : n = 0,679 / 0,679 et 0,694 / 0,694 ; surfaces 2 373 et 2 440 cm² / 2 385 et
    2 450 (−0,5 %, constante arrondie du livre) ; infiltration 0,70 / 0,70 vol/h avec sa surface moyenne ;
    ASHRAE 2021 ch. 16, ex. 2, 3 et 4 : 0,78 ; 0,55 ; 0,89 / 0,78 ; 0,55 ; 0,89 vol/h ;
    ASHRAE ex. 5, 6 et 7 : (C, n) → 500, 694 et 1 000 cm² / 500, 690 et 1 000 ;
    Shapiro p. 75 : règle « surface équivalente en in² = débit à 50 Pa en cfm / 10 » : 103 / 100 pour 1 000 cfm, n = 0,65.
ERREURS DE LIVRE, Krarti ex. 6.1 : les débits à 4 Pa des deux essais sont intervertis dans le texte ; le coefficient Cs
    imprimé, 0,0266, ne redonne pas ses 331 cfm : c'est 0,0299, la valeur de sa table 6.1.

LIMITES : maison ou petit bâtiment d'un seul volume, 1 à 3 niveaux. Infiltration seule : ni ventilation mécanique, ni
conduit de cheminée. Modèle simplifié : bon pour une moyenne de saison, pas pour une heure donnée. Il majore : pour la même
maison de 500 cm², le modèle détaillé de l'ASHRAE (éq. 49 et 50, ex. 5, avec conduit) donne 0,63 vol/h au lieu de 0,78.
Chaleur sensible seulement.
"""
import math

from Facture.ProjectEconomics import simple_payback
from ThermodynamicCycles.results_frame import build_df, clear_results, vider_si_refus

CP_AIR = 1006.0                                         # J/kg.K
CD_EQUIVALENT = 0.611
#: ASHRAE 2021, ch. 16, table 4 : (L/s)²/(cm⁴·K), par nombre de niveaux
STACK = {1: 0.000145, 2: 0.000290, 3: 0.000435}
#: table 6 : (L/s)²/(cm⁴·(m/s)²), {classe d'abri: (1, 2, 3 niveaux)}
WIND = {1: (0.000319, 0.000420, 0.000494), 2: (0.000246, 0.000325, 0.000382), 3: (0.000174, 0.000231, 0.000271),
        4: (0.000104, 0.000137, 0.000161), 5: (0.000032, 0.000042, 0.000049)}


class AirLeakageTestError(ValueError):
    """Donnée manquante ou incohérente."""


def references():
    """Citations du modèle et de ses cas de validation."""
    from ThermodynamicCycles.References import cite
    return (cite('krarti_2011', chapter='6', page='142-145 (PDF)', note='éq. 6.7 à 6.9, Example 6.1'),
            cite('ashrae_fundamentals_2021', chapter='16', page='16.15 et 16.24', note='éq. 40, 41 et 48, Examples 2 à 7'),
            cite('shapiro_2016', chapter='4', page='75 (PDF)', note='taux à 50 Pa, surface équivalente'))


def _fr(valeur, forme='%.4g'):
    return (forme % valeur).replace('.', ',')


def _nombre(nom, valeur, mini=0.0, maxi=math.inf, strict=True):
    if valeur is None:
        raise AirLeakageTestError('donnée manquante : %s' % nom)
    if isinstance(valeur, bool) or not isinstance(valeur, (int, float)) or not math.isfinite(valeur) \
            or valeur > maxi or not (valeur > mini if strict else valeur >= mini):
        raise AirLeakageTestError('%s = %r : valeur %s %s%s attendue' % (
            nom, valeur, 'supérieure à' if strict else "d'au moins", _fr(mini), '' if maxi == math.inf else ', au plus ' + _fr(maxi)))
    return float(valeur)


def _suite(nom, valeur):
    if isinstance(valeur, (int, float)) and not isinstance(valeur, bool):
        valeur = [valeur]
    if not isinstance(valeur, (list, tuple)) or not valeur:
        raise AirLeakageTestError('%s : liste de nombres attendue, un par point de mesure' % nom)
    return [_nombre('%s, point %d' % (nom, i + 1), v) for i, v in enumerate(valeur)]


def fit_power_law(pressures_Pa, flows, exponent=0.65):
    """(C, n, r²) de débit = C ΔP^n, dans l'unité de débit donnée ; un seul point : n = ``exponent`` et r² = None."""
    p, q = _suite('écart de pression', pressures_Pa), _suite('débit', flows)
    if len(p) != len(q):
        raise AirLeakageTestError('%d écart(s) de pression pour %d débit(s)' % (len(p), len(q)))
    if len(set(p)) == 1:
        if len(p) > 1:
            raise AirLeakageTestError('tous les points sont au même écart de pression')
        n = _nombre('exposant', exponent, 0.5, 1, strict=False)
        return q[0] / p[0] ** n, n, None
    x, y = [math.log(v) for v in p], [math.log(v) for v in q]
    mx, my = sum(x) / len(x), sum(y) / len(y)
    sxx, syy = sum((a - mx) ** 2 for a in x), sum((b - my) ** 2 for b in y)
    sxy = sum((a - mx) * (b - my) for a, b in zip(x, y))
    n = sxy / sxx
    if n <= 0:
        raise AirLeakageTestError('le débit mesuré ne croît pas avec la pression : points à revoir')
    return math.exp(my - n * mx), n, sxy ** 2 / (sxx * syy)


def leakage_area_cm2(flow_m3_h, pressure_Pa, air_density=1.204, discharge_coefficient=1.0):
    """Surface de fuite (cm²) qui laisse passer ``flow_m3_h`` sous ``pressure_Pa`` (ASHRAE éq. 41)."""
    return 1e4 * flow_m3_h / 3600 * math.sqrt(air_density / (2 * pressure_Pa)) / discharge_coefficient


def infiltration_m3_h(ela_cm2, dT_K, wind_m_s, stories, shelter_class):
    """Débit d'infiltration moyen (m³/h) d'une surface de fuite à 4 Pa (ASHRAE éq. 48)."""
    if stories not in STACK or shelter_class not in WIND:
        raise AirLeakageTestError("1 à 3 niveaux et classe d'abri de 1 à 5 attendus (reçu %r et %r)" % (stories, shelter_class))
    return 3.6 * ela_cm2 * math.sqrt(STACK[stories] * abs(dT_K) + WIND[shelter_class][stories - 1] * wind_m_s ** 2)


class Object:
    INTERFACE = {
        'titre': "Test d'étanchéité à l'air", 'entrees': [], 'sorties': [],
        'parametres': [
            {'k': 'pressure_Pa', 'l': 'Écarts de pression mesurés (liste)', 'u': 'Pa', 'defaut': None},
            {'k': 'flow_m3_h', 'l': 'Débits mesurés (liste)', 'u': 'm³/h', 'defaut': None},
            {'k': 'exponent', 'l': "Exposant n, si un seul point", 'u': '', 'defaut': 0.65},
            {'k': 'volume_m3', 'l': 'Volume chauffé', 'u': 'm³', 'defaut': None},
            {'k': 'air_density', 'l': "Masse volumique de l'air", 'u': 'kg/m³', 'defaut': 1.204},
            {'k': 'dT_K', 'l': 'Écart moyen intérieur-extérieur', 'u': 'K', 'defaut': None},
            {'k': 'wind_m_s', 'l': 'Vent moyen à la station météo', 'u': 'm/s', 'defaut': None},
            {'k': 'hours', 'l': 'Durée de chauffage (vide = non chiffré)', 'u': 'h/an', 'defaut': None},
            {'k': 'efficiency', 'l': 'Rendement du chauffage ou COP', 'u': '', 'defaut': None},
            {'k': 'pressure_after_Pa', 'l': 'Après : écarts de pression (vide = les mêmes)', 'u': 'Pa', 'defaut': None},
            {'k': 'flow_after_m3_h', 'l': 'Après travaux : débits mesurés ou visés', 'u': 'm³/h', 'defaut': None},
            {'k': 'energy_price', 'l': "Prix de l'énergie (vide = non chiffré)", 'u': 'monnaie/kWh', 'defaut': None},
            {'k': 'investment', 'l': 'Investissement (vide = non chiffré)', 'u': 'monnaie', 'defaut': None}],
        'choix': [
            {'k': 'stories', 'l': 'Nombre de niveaux', 'options': [1, 2, 3], 'defaut': 1},
            {'k': 'shelter_class', 'l': "Classe d'abri au vent (1 dégagé, 5 accolé)", 'options': [1, 2, 3, 4, 5], 'defaut': 3}],
        'resultats': [
            {'k': 'n50', 'l': 'Taux n50', 'u': 'vol/h'},
            {'k': 'flow_50Pa', 'l': 'Débit de fuite à 50 Pa', 'u': 'm³/h'},
            {'k': 'coefficient', 'l': 'Coefficient C', 'u': 'm³/(h.Paⁿ)'},
            {'k': 'exponent_fit', 'l': 'Exposant n', 'u': ''},
            {'k': 'R2', 'l': "R² de l'ajustement", 'u': ''},
            {'k': 'ela_4Pa', 'l': 'Surface de fuite effective (4 Pa)', 'u': 'cm²'},
            {'k': 'eqla_10Pa', 'l': 'Surface de fuite équivalente (10 Pa)', 'u': 'cm²'},
            {'k': 'infiltration', 'l': 'Infiltration moyenne', 'u': 'm³/h'},
            {'k': 'ach', 'l': "Renouvellement d'air par infiltration", 'u': 'vol/h'},
            {'k': 'ach_rule_20', 'l': 'Règle rapide n50 / 20', 'u': 'vol/h'},
            {'k': 'loss_W_K', 'l': "Pertes par l'air infiltré", 'u': 'W/K'},
            {'k': 'heat_loss', 'l': 'Chaleur perdue, énergie consommée', 'u': 'kWh/an'},
            {'k': 'n50_after', 'l': 'Après : taux n50', 'u': 'vol/h'},
            {'k': 'ela_after', 'l': 'Après : surface de fuite effective', 'u': 'cm²'},
            {'k': 'infiltration_after', 'l': 'Après : infiltration moyenne', 'u': 'm³/h'},
            {'k': 'loss_after_W_K', 'l': "Après : pertes par l'air infiltré", 'u': 'W/K'},
            {'k': 'heat_loss_after', 'l': 'Après : énergie consommée', 'u': 'kWh/an'},
            {'k': 'savings', 'l': 'Économie', 'u': 'kWh/an'},
            {'k': 'annual_gain', 'l': 'Gain annuel', 'u': 'monnaie/an'},
            {'k': 'payback', 'l': 'Temps de retour simple', 'u': 'ans'},
            {'k': 'message', 'l': 'À retenir', 'u': ''}]}

    def __init__(self):
        self.Timestamp = None
        for p in self.INTERFACE['parametres'] + self.INTERFACE['choix']:
            setattr(self, p['k'], p['defaut'])
        self.df = []

    def _etat(self, pressions, debits, climat):
        """(C, n, r², débit à 50 Pa, surface à 4 Pa, infiltration, pertes W/K) d'un essai."""
        C, n, r2 = fit_power_law(pressions, debits, self.exponent)
        surface = leakage_area_cm2(C * 4 ** n, 4, self.air_density)
        air = None if climat is None else infiltration_m3_h(surface, *climat, self.stories, self.shelter_class)
        return C, n, r2, C * 50 ** n, surface, air, None if air is None else air / 3600 * self.air_density * CP_AIR

    @vider_si_refus
    def calculate(self):
        clear_results(self)
        _nombre("masse volumique de l'air", self.air_density, 0.5, 2)
        volume = None if self.volume_m3 is None else _nombre('volume chauffé', self.volume_m3)
        climat, messages = None, []
        if (self.dT_K is None) != (self.wind_m_s is None):
            raise AirLeakageTestError("infiltration : écart de température ET vent moyen, les deux ou aucun")
        if self.dT_K is not None:
            climat = (_nombre('écart de température', self.dT_K, 0, 80, strict=False),
                      _nombre('vent moyen', self.wind_m_s, 0, 40, strict=False))
        (self.coefficient, self.exponent_fit, self.R2, self.flow_50Pa, self.ela_4Pa, self.infiltration,
         self.loss_W_K) = self._etat(self.pressure_Pa, self.flow_m3_h, climat)
        self.eqla_10Pa = leakage_area_cm2(self.coefficient * 10 ** self.exponent_fit, 10, self.air_density, CD_EQUIVALENT)
        if not 0.5 <= self.exponent_fit <= 1:
            messages.append('Exposant hors de 0,5 à 1 : mesure douteuse, refaire le test.')
        if max(_suite('écart de pression', self.pressure_Pa)) < 50:
            messages.append('Débit à 50 Pa extrapolé : %s Pa au plus mesurés.' % _fr(max(_suite('', self.pressure_Pa))))
        if volume is not None:
            self.n50 = self.flow_50Pa / volume
            self.ach_rule_20 = self.n50 / 20
            if self.infiltration is not None:
                self.ach = self.infiltration / volume
        facteur = gain = None
        if self.hours is not None:
            if climat is None:
                raise AirLeakageTestError("chaleur perdue : saisir l'écart de température et le vent moyens de la saison")
            facteur = _nombre('durée de chauffage', self.hours, 0, 8784) * climat[0] / 1000 / _nombre(
                'rendement', self.efficiency, 0, 30)
            self.heat_loss = self.loss_W_K * facteur
        if self.flow_after_m3_h is not None:
            pressions = self.pressure_Pa if self.pressure_after_Pa is None else self.pressure_after_Pa
            _, _, _, q50, self.ela_after, self.infiltration_after, self.loss_after_W_K = self._etat(
                pressions, self.flow_after_m3_h, climat)
            if volume is not None:
                self.n50_after = q50 / volume
            if q50 >= self.flow_50Pa:
                messages.append('Aucune amélioration à 50 Pa.')
            if facteur is not None:
                self.heat_loss_after = self.loss_after_W_K * facteur
                self.savings = self.heat_loss - self.heat_loss_after
                if self.energy_price is not None:
                    gain = self.annual_gain = self.savings * _nombre("prix de l'énergie", self.energy_price)
        elif self.pressure_after_Pa is not None:
            raise AirLeakageTestError('après travaux : écarts de pression saisis sans débits')
        if self.investment is not None:
            investissement = _nombre('investissement', self.investment)
            if gain is None:
                messages.append("Temps de retour non calculé : il faut les débits après, la durée de chauffage et le prix.")
            elif gain > 0:
                self.payback = simple_payback(investissement, gain)
        self.message = ' '.join(messages) or 'Fuites réunies : un trou de %s cm².' % _fr(self.eqla_10Pa, '%.0f')
        self.df = build_df(self, {'%s (%s)' % (r['l'], r['u']) if r['u'] else r['l']: getattr(self, r['k'])
                                  for g in ('parametres', 'choix', 'resultats')
                                  for r in ({'u': '', **c} for c in self.INTERFACE[g])})
        return self.df
