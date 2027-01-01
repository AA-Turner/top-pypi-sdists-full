# -*- coding: utf-8 -*-
"""Air qui traverse un bâtiment par tirage thermique, et chaleur perdue : deux ouvertures, ou une grande porte.

    Q = Cd × A × √(2 g Δh |Ti − Te| / T)

QUELLE TEMPÉRATURE AU DÉNOMINATEUR. La pression motrice est g Δh (ρ froid − ρ chaud). Rapportée à l'air FROID, elle
donne |Ti − Te| / T CHAUDE et un débit d'air froid ; rapportée à l'air chaud, |Ti − Te| / T FROIDE et un débit d'air
chaud. Doty (p. 574) et l'ASHRAE (éq. 38) prennent la première écriture : en hiver, T est la température intérieure
et Q l'air EXTÉRIEUR qui entre. C'est le défaut, ``denominator = 'T chaude'``. ``'T froide'`` convient quand la
section qui freine est traversée par l'air chaud (souche de cheminée) : débit × √(T chaude / T froide), soit +4 %
entre −1 et 21 °C ; c'est l'écart entre Doty et le bilan de ``Chimney``, qui n'est pas une erreur de calcul.

CONFIGURATIONS
* ``deux ouvertures`` : ``area`` est la section qui freine. ``area_other`` vide = autre ouverture bien plus grande,
  tout Δh agit sur ``area`` (cheminée ouverte, Doty). Si elle est donnée, les deux pertes de charge s'ajoutent :
  débit × 1 / √(1 + (A / A autre)²), soit 0,707 pour deux ouvertures ÉGALES.
* ``grande porte`` : air chaud sortant en haut, air froid entrant en bas. Section efficace 40 % et hauteur efficace
  50 % de la porte (Doty p. 578). L'intégrale du profil de vitesse donne 1/3 de la section au lieu de 0,40.

Cd : 0,65 à sens unique ; 0,40 + 0,0045 |Ti − Te| à double sens (ASHRAE éq. 39 ; Doty : 0,0025 par °F).

SOURCES (``references()``) : Doty 2016, p. PDF 574 à 579 ; ASHRAE Fundamentals 2021, ch. 16, p. 16.14, éq. 38-39, fig. 8.

VALIDATION (test/Reference/test_vb164_mesures_audit.py), calculé / publié :
    Doty p. 575, cheminée de 4 ft², 30 ft, 30 / 70 °F : 1 883,6 / 1 884 cfm ;
    Doty p. 579, porte de 8 × 10 ft, 20 °F dehors : 4 777 / 4 780 cfm à 60 °F dedans ; 3 101 / 3 100 cfm à 40 °F ;
    Doty fig. 17-5 à 17-7 p. 576-577, 10, 20 et 30 ft (18 valeurs) : à 1 cfm/ft² près ;
    ASHRAE fig. 8 : +26,5 % de débit si une ouverture double (environ 26 % lus).
    ÉCART DÉCLARÉ : Doty dit sa formule valable pour deux ouvertures égales (p. 574) avec TOUTE la hauteur. L'ASHRAE
    ne compte que la hauteur jusqu'au plan neutre, soit la moitié : le débit de Doty est alors 41 % trop fort.

LIMITES : ni vent, ni ventilation mécanique, ni cloisonnement ; air sec, chaleur SENSIBLE seule. Débit initial : la
température intérieure est imposée, alors qu'une porte laissée ouverte refroidit le local.
"""
import math

from CoolProp.CoolProp import PropsSI

from ThermodynamicCycles.results_frame import build_df, clear_results, vider_si_refus

G = 9.80665
CD_SENS_UNIQUE = 0.65


class StackInfiltrationError(ValueError):
    """Donnée manquante ou incohérente."""


def references():
    """Citations du modèle et de ses cas de validation."""
    from ThermodynamicCycles.References import cite
    return (cite('doty_2016', chapter='17', page='574-579 (PDF)', note='tirage thermique, porte de quai, fig. 17-5 à 17-8'),
            cite('ashrae_fundamentals_2021', chapter='16', page='16.14', note='éq. 38 et 39, fig. 8'))


def cd_double_sens(dT):
    """Coefficient de débit d'une ouverture à double sens, |Ti − Te| en K (ASHRAE éq. 39)."""
    return 0.40 + 0.0045 * abs(dT)


def _nombre(nom, valeur, maxi=math.inf):
    if valeur is None:
        raise StackInfiltrationError('donnée manquante : %s' % nom)
    if not (math.isfinite(valeur) and 0 < valeur <= maxi):
        raise StackInfiltrationError('%s = %r : valeur positive%s attendue' % (
            nom, valeur, '' if maxi == math.inf else ', au plus %g,' % maxi))
    return float(valeur)


def _temperature(nom, valeur):
    if valeur is None:
        raise StackInfiltrationError('donnée manquante : %s' % nom)
    if not -60 <= valeur <= 100:
        raise StackInfiltrationError('%s = %r °C : −60 à 100 °C attendus' % (nom, valeur))
    return valeur + 273.15


class Object:
    INTERFACE = {
        'titre': 'Infiltration par tirage thermique', 'entrees': [], 'sorties': [],
        'parametres': [
            {'k': 'T_in_C', 'l': 'Température intérieure', 'u': '°C', 'defaut': None},
            {'k': 'T_out_C', 'l': 'Température extérieure', 'u': '°C', 'defaut': None},
            {'k': 'area', 'l': "Section de l'ouverture (ou de la porte)", 'u': 'm²', 'defaut': None},
            {'k': 'height', 'l': 'Hauteur entre ouvertures (ou de la porte)', 'u': 'm', 'defaut': None},
            {'k': 'area_other', 'l': 'Section de la seconde ouverture (vide = bien plus grande)', 'u': 'm²', 'defaut': None},
            {'k': 'Cd', 'l': 'Coefficient de débit (vide = calculé)', 'u': '', 'defaut': None},
            {'k': 'door_area_fraction', 'l': 'Porte : part efficace de la section', 'u': '', 'defaut': 0.40},
            {'k': 'door_height_fraction', 'l': 'Porte : part efficace de la hauteur', 'u': '', 'defaut': 0.50},
            {'k': 'P_Pa', 'l': 'Pression atmosphérique', 'u': 'Pa', 'defaut': 101325.0},
            {'k': 'hours', 'l': "Heures d'ouverture par an", 'u': 'h', 'defaut': None},
            {'k': 'heating_efficiency', 'l': 'Rendement ou COP du générateur', 'u': '', 'defaut': 1.0},
            {'k': 'energy_price', 'l': "Prix de l'énergie (vide = non chiffré)", 'u': 'monnaie/kWh', 'defaut': None}],
        'choix': [
            {'k': 'configuration', 'l': 'Configuration', 'options': ['deux ouvertures', 'grande porte'],
             'defaut': 'deux ouvertures'},
            {'k': 'denominator', 'l': 'Température au dénominateur', 'options': ['T chaude', 'T froide'],
             'defaut': 'T chaude'}],
        'resultats': [
            {'k': 'Q_m3_h', 'l': "Débit d'air", 'u': 'm³/h'},
            {'k': 'm_kg_s', 'l': "Débit massique d'air", 'u': 'kg/s'},
            {'k': 'P_loss_kW', 'l': 'Puissance perdue', 'u': 'kW'},
            {'k': 'dp_Pa', 'l': 'Pression motrice', 'u': 'Pa'},
            {'k': 'velocity', 'l': "Vitesse moyenne dans la section efficace", 'u': 'm/s'},
            {'k': 'Cd_used', 'l': 'Coefficient de débit retenu', 'u': ''},
            {'k': 'annual_energy', 'l': 'Énergie consommée par an', 'u': 'kWh/an'},
            {'k': 'annual_cost', 'l': 'Coût annuel', 'u': 'monnaie/an'},
            {'k': 'message', 'l': 'À retenir', 'u': ''}]}

    def __init__(self):
        self.Timestamp = None
        for p in self.INTERFACE['parametres'] + self.INTERFACE['choix']:
            setattr(self, p['k'], p['defaut'])
        self.df = []

    @vider_si_refus
    def calculate(self):
        clear_results(self)
        for c in self.INTERFACE['choix']:
            if getattr(self, c['k']) not in c['options']:
                raise StackInfiltrationError('%s : %r inconnu (%s)' % (c['l'], getattr(self, c['k']), ', '.join(c['options'])))
        Ti, Te = _temperature('température intérieure', self.T_in_C), _temperature('température extérieure', self.T_out_C)
        chaud, froid = max(Ti, Te), min(Ti, Te)
        section = _nombre("section de l'ouverture", self.area)
        hauteur = _nombre('hauteur', self.height, maxi=1000.0)
        pression = _nombre('pression atmosphérique', self.P_Pa, maxi=2e5)
        porte = self.configuration == 'grande porte'
        if porte:
            if self.area_other is not None:
                raise StackInfiltrationError('grande porte seule : laisser vide la seconde ouverture')
            section *= _nombre('part efficace de la section', self.door_area_fraction, maxi=1.0)
            hauteur *= _nombre('part efficace de la hauteur', self.door_height_fraction, maxi=1.0)
        cd = (cd_double_sens(chaud - froid) if porte else CD_SENS_UNIQUE) if self.Cd is None \
            else _nombre('coefficient de débit', self.Cd, maxi=1.0)
        if cd > 1:
            raise StackInfiltrationError("écart de température trop grand pour l'éq. 39 : saisir le coefficient de débit")
        serie = 1.0 if self.area_other is None else \
            1 / math.sqrt(1 + (section / _nombre('section de la seconde ouverture', self.area_other)) ** 2)
        reference, traversant = (chaud, froid) if self.denominator == 'T chaude' else (froid, chaud)
        debit = cd * section * serie * math.sqrt(2 * G * hauteur * (chaud - froid) / reference)
        rho = PropsSI('D', 'T', traversant, 'P', pression, 'Air')
        cp = PropsSI('C', 'T', (chaud + froid) / 2, 'P', pression, 'Air')
        self.Cd_used = cd
        self.velocity = debit / section
        self.Q_m3_h = 3600 * debit
        self.m_kg_s = rho * debit
        self.P_loss_kW = self.m_kg_s * cp * (Ti - Te) / 1000
        self.dp_Pa = G * hauteur * (PropsSI('D', 'T', froid, 'P', pression, 'Air')
                                    - PropsSI('D', 'T', chaud, 'P', pression, 'Air'))
        rendement = _nombre('rendement du générateur', self.heating_efficiency, maxi=30.0)
        if self.hours is not None:
            self.annual_energy = abs(self.P_loss_kW) * _nombre('heures par an', self.hours, maxi=8784) / rendement
            if self.energy_price is not None:
                self.annual_cost = self.annual_energy * _nombre("prix de l'énergie", self.energy_price)
        elif self.energy_price is not None:
            _nombre("prix de l'énergie", self.energy_price)
        if Ti == Te:
            self.message = 'Même température des deux côtés : aucun tirage.'
        elif Ti < Te:
            self.message = "Il fait plus chaud dehors : apport de chaleur sensible (puissance négative), l'air descend."
        elif porte:
            self.message = "Débit au moment de l'ouverture ; il baisse si le local refroidit."
        elif self.area_other is None:
            self.message = 'Seconde ouverture supposée bien plus grande ; sinon la saisir, le débit baisse.'
        else:
            self.message = "Débit d'air %s." % ('extérieur entrant' if self.denominator == 'T chaude' else 'intérieur sortant')
        self.df = build_df(self, {'%s (%s)' % (r['l'], r['u']) if r['u'] else r['l']: getattr(self, r['k'])
                                  for g in ('parametres', 'choix', 'resultats')
                                  for r in ({'u': '', **c} for c in self.INTERFACE[g])})
        return self.df
