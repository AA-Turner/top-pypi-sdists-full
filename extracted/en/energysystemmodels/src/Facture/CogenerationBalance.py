# -*- coding: utf-8 -*-
"""Cogénération comparée à la production séparée (chaudière et réseau) : énergie, énergie primaire, gain, retour.

MACHINE. Rendement électrique = ``engine_efficiency`` × ``generator_efficiency`` (1 si le premier est déjà le
rendement électrique). La chaleur récupérée se donne d'UNE des trois façons :
* ``heat_recovery`` : part récupérée de la chaleur perdue par le moteur, (1 − rendement mécanique) × combustible ;
* ``overall_efficiency_input`` : rendement global (électricité + chaleur) / combustible ;
* ``P_heat_kW`` seule avec ``P_elec_kW`` : les deux puissances du constructeur.
``P_elec_kW`` vide et ``P_heat_kW`` saisie : la machine est dimensionnée sur la chaleur.

ANNÉE. L'électricité produite va d'abord au site, l'excédent est revendu ; la chaleur au-delà du besoin est PERDUE ; la
chaudière et le réseau complètent. Besoin vide = toute la production est utilisée.

    gain = coût séparé − coût avec cogénération, entretien compris
    énergie primaire économisée = électricité produite / rendement du réseau + chaleur utilisée / rendement de la
    chaudière − combustible de la cogénération ;  en % de la production séparée des mêmes énergies.

ENTRETIEN. ``maintenance_price`` (par kWh électrique) couvre toute l'installation avec cogénération, chaudière d'appoint
comprise ; ``boiler_maintenance_price`` (par kWh de chaleur) ne compte que dans la solution séparée.

SOURCES (``references()``), pages du PDF : Beggs 2009, § 12.2 et 12.9 ; Krarti 2011, éq. 13.1, 13.3 et 13.4 p. 301 à 305.

VALIDATION (test/Reference/test_vb164_bilans_audit.py), calculé / publié :
    Beggs ex. 12.1 p. 245-247 : séparé 402,8 / 402,9 kW et 50,1 / 50,1 % ; cogénération 263,2 / 263,2 kW, 121,97 /
    122,0 kW de chaleur, 76,7 / 76,7 % ; 5,57 / 5,57 et 2,37 / 2,37 £ par heure ;
    Beggs ex. 12.2 p. 255-256 : 42 484,86 / 42 484,86 et 25 627,9 / 25 627,92 £/an ; retour 4,51 / 4,51 ans ;
    Beggs ex. 12.3 p. 256-260 : 130 kW, 53 903,6 / 53 903,57 £/an et 3,83 / 3,8 ans ; calée sur 350 kW de chaleur,
    203,57 / 203,61 kW, 46 291 / 46 292,91 £/an et 5,02 / 5,02 ans. Le livre imprime 454,14 kW pour 456,14 (coquille :
    son coût utilise 456,14). Il compare aussi au prix de TOUTE la chaufferie évitée, alors que l'appoint reste
    nécessaire : avec une chaudière d'appoint pour la pointe de 1 000 kW, 4,70 et 5,57 ans ;
    Krarti ex. 13.2 p. 303-304 : 21 550 / 21 580 $/an et 6,96 / 7,0 ans AVEC la chaudière à 65 % du corrigé ; l'énoncé
    donne 70 % : 19 947 $/an et 7,52 ans ;
    Krarti ex. 13.3 p. 305-306, janvier, 200 kW : 148 800 / 148 808 kWh, 77 600 / 77 600 kWh achetés, 10 629 / 10 628
    gal. FAUX : l'appoint de chaleur (8 614 gal) oublie le rendement de chaudière de 70 % ; il faut 12 304 gal,
    et le gain du mois tombe de 15 804 à 13 146 $.

Aucun rendement de référence ni prix n'a de valeur par défaut.

LIMITES : marche à puissance constante ; production et besoin comparés sur le TOTAL de la période, pas heure par heure :
l'autoconsommation et la chaleur utile sont des maximums. Pour resserrer, calculer mois par mois. Énergie primaire du
combustible = son contenu (ni extraction ni transport) ; rendements et combustible sur le même pouvoir calorifique.
"""
import math

from Facture.ProjectEconomics import simple_payback
from ThermodynamicCycles.results_frame import build_df, clear_results, vider_si_refus


class CogenerationBalanceError(ValueError):
    """Donnée manquante ou incohérente."""


def references():
    """Citations du modèle et de ses cas de validation."""
    from ThermodynamicCycles.References import cite
    return (cite('beggs_2009', chapter='12', page='245-247 et 255-260 (PDF)', note='Examples 12.1 à 12.3'),
            cite('krarti_2011', chapter='13', page='301-306 (PDF)', note='éq. 13.1, 13.3 et 13.4, Examples 13.2 et 13.3'))


def _fr(valeur, forme='%.4g'):
    return (forme % valeur).replace('.', ',')


def _nombre(nom, valeur, maxi=math.inf, strict=True):
    if valeur is None:
        raise CogenerationBalanceError('donnée manquante : %s' % nom)
    if not (math.isfinite(valeur) and valeur <= maxi and (valeur > 0 if strict else valeur >= 0)):
        raise CogenerationBalanceError('%s = %r : valeur %s%s attendue' % (
            nom, valeur, 'positive' if strict else 'positive ou nulle', '' if maxi == math.inf else ', au plus %g,' % maxi))
    return float(valeur)


class Object:
    INTERFACE = {
        'titre': 'Cogénération contre production séparée', 'entrees': [], 'sorties': [],
        'parametres': [
            {'k': 'P_elec_kW', 'l': 'Puissance électrique', 'u': 'kW', 'defaut': None},
            {'k': 'P_heat_kW', 'l': 'Puissance de chaleur récupérée', 'u': 'kW', 'defaut': None},
            {'k': 'engine_efficiency', 'l': 'Rendement du moteur (ou électrique)', 'u': '', 'defaut': None},
            {'k': 'generator_efficiency', 'l': "Rendement de l'alternateur (1 = déjà compris)", 'u': '', 'defaut': 1.0},
            {'k': 'heat_recovery', 'l': 'Part récupérée de la chaleur perdue', 'u': '', 'defaut': None},
            {'k': 'overall_efficiency_input', 'l': 'Ou rendement global', 'u': '', 'defaut': None},
            {'k': 'hours', 'l': 'Heures de marche', 'u': 'h/an', 'defaut': None},
            {'k': 'electricity_demand', 'l': "Besoin d'électricité (vide = tout consommé)", 'u': 'kWh/an', 'defaut': None},
            {'k': 'heat_demand', 'l': 'Besoin de chaleur (vide = tout utilisé)', 'u': 'kWh/an', 'defaut': None},
            {'k': 'boiler_efficiency', 'l': 'Rendement de la chaudière', 'u': '', 'defaut': None},
            {'k': 'grid_efficiency', 'l': "Rendement de l'électricité du réseau", 'u': '', 'defaut': None},
            {'k': 'fuel_price', 'l': 'Prix du combustible', 'u': 'monnaie/kWh', 'defaut': None},
            {'k': 'electricity_price', 'l': "Prix d'achat de l'électricité", 'u': 'monnaie/kWh', 'defaut': None},
            {'k': 'export_price', 'l': "Prix de revente de l'électricité", 'u': 'monnaie/kWh', 'defaut': None},
            {'k': 'maintenance_price', 'l': 'Entretien avec cogénération', 'u': 'monnaie/kWh élec.', 'defaut': 0.0},
            {'k': 'boiler_maintenance_price', 'l': 'Entretien de la solution séparée', 'u': 'monnaie/kWh chaleur',
             'defaut': 0.0},
            {'k': 'investment', 'l': 'Surcoût ou investissement', 'u': 'monnaie', 'defaut': None}],
        'choix': [],
        'resultats': [
            {'k': 'P_fuel_kW', 'l': 'Combustible consommé', 'u': 'kW'},
            {'k': 'P_elec_used_kW', 'l': 'Puissance électrique retenue', 'u': 'kW'},
            {'k': 'P_heat_used_kW', 'l': 'Chaleur récupérée', 'u': 'kW'},
            {'k': 'heat_to_power', 'l': 'Rapport chaleur / électricité', 'u': ''},
            {'k': 'electrical_efficiency_pct', 'l': 'Rendement électrique', 'u': '%'},
            {'k': 'overall_efficiency_pct', 'l': 'Rendement global de la machine', 'u': '%'},
            {'k': 'annual_efficiency_pct', 'l': "Rendement global sur l'énergie utilisée", 'u': '%'},
            {'k': 'separate_fuel_kW', 'l': 'Production séparée équivalente', 'u': 'kW'},
            {'k': 'separate_efficiency_pct', 'l': 'Rendement de la production séparée', 'u': '%'},
            {'k': 'primary_saving_pct', 'l': "Énergie primaire économisée", 'u': '%'},
            {'k': 'primary_saving', 'l': 'Énergie primaire économisée', 'u': 'kWh/an'},
            {'k': 'annual_fuel', 'l': 'Combustible de la cogénération', 'u': 'kWh/an'},
            {'k': 'electricity_produced', 'l': 'Électricité produite', 'u': 'kWh/an'},
            {'k': 'electricity_self_used', 'l': 'Électricité autoconsommée', 'u': 'kWh/an'},
            {'k': 'electricity_exported', 'l': 'Électricité revendue', 'u': 'kWh/an'},
            {'k': 'electricity_purchased', 'l': 'Électricité encore achetée', 'u': 'kWh/an'},
            {'k': 'heat_used', 'l': 'Chaleur utilisée', 'u': 'kWh/an'},
            {'k': 'heat_wasted', 'l': 'Chaleur perdue, sans besoin', 'u': 'kWh/an'},
            {'k': 'heat_backup', 'l': "Chaleur de la chaudière d'appoint", 'u': 'kWh/an'},
            {'k': 'backup_fuel', 'l': "Combustible d'appoint", 'u': 'kWh/an'},
            {'k': 'separate_cost', 'l': 'Coût de la solution séparée', 'u': 'monnaie/an'},
            {'k': 'cogeneration_cost', 'l': 'Coût avec cogénération', 'u': 'monnaie/an'},
            {'k': 'annual_gain', 'l': 'Gain annuel', 'u': 'monnaie/an'},
            {'k': 'payback', 'l': 'Temps de retour simple', 'u': 'ans'},
            {'k': 'message', 'l': 'À retenir', 'u': ''}]}

    def __init__(self):
        self.Timestamp = None
        for p in self.INTERFACE['parametres']:
            setattr(self, p['k'], p['defaut'])
        self.df = []

    def _machine(self):
        """(combustible, électricité, chaleur) en kW."""
        moteur = _nombre('rendement du moteur', self.engine_efficiency, maxi=1)
        electrique = moteur * _nombre("rendement de l'alternateur", self.generator_efficiency, maxi=1)
        if self.heat_recovery is not None and self.overall_efficiency_input is not None:
            raise CogenerationBalanceError('part récupérée ET rendement global : une seule saisie est lue')
        if self.heat_recovery is not None:
            thermique = (1 - moteur) * _nombre('part récupérée', self.heat_recovery, maxi=1, strict=False)
        elif self.overall_efficiency_input is not None:
            thermique = _nombre('rendement global', self.overall_efficiency_input, maxi=1.2) - electrique
            if thermique < 0:
                raise CogenerationBalanceError('rendement global inférieur au rendement électrique (%s)' % _fr(electrique))
        else:
            P = _nombre('puissance électrique', self.P_elec_kW)
            return P / electrique, P, _nombre('chaleur : part récupérée, rendement global ou puissance', self.P_heat_kW,
                                              strict=False)
        if self.P_elec_kW is not None:
            if self.P_heat_kW is not None:
                raise CogenerationBalanceError('puissances électrique ET de chaleur saisies avec un rendement de chaleur : '
                                               "en vider une")
            combustible = _nombre('puissance électrique', self.P_elec_kW) / electrique
        else:
            if thermique == 0:
                raise CogenerationBalanceError('aucune chaleur récupérée : dimensionnement sur la chaleur impossible')
            combustible = _nombre('puissance électrique, ou de chaleur', self.P_heat_kW) / thermique
        return combustible, combustible * electrique, combustible * thermique

    @staticmethod
    def _partage(nom, production, besoin):
        """(part utilisée, excédent, complément) d'une production face à un besoin."""
        if besoin is None:
            return production, 0.0, 0.0
        besoin = _nombre(nom, besoin, strict=False)
        utilise = min(production, besoin)
        return utilise, production - utilise, besoin - utilise

    def _couts(self, chaudiere, achat_evite):
        """Calcule les coûts annuels des deux solutions ; False si un prix manque."""
        if self.fuel_price is None or self.electricity_price is None:
            return False
        gaz, elec = _nombre('prix du combustible', self.fuel_price), _nombre("prix de l'électricité", self.electricity_price)
        revente = 0.0
        if self.electricity_exported > 0:
            if self.export_price is None:
                raise CogenerationBalanceError("électricité revendue : saisir le prix de revente (0 si elle n'est pas payée)")
            revente = self.electricity_exported * _nombre('prix de revente', self.export_price, strict=False)
        besoin_chaleur = self.heat_used + self.heat_backup
        self.separate_cost = (achat_evite + self.electricity_purchased) * elec + besoin_chaleur * (
            gaz / chaudiere + _nombre('entretien de la solution séparée', self.boiler_maintenance_price, strict=False))
        self.cogeneration_cost = (self.annual_fuel + self.backup_fuel) * gaz + self.electricity_purchased * elec - revente \
            + self.electricity_produced * _nombre('entretien avec cogénération', self.maintenance_price, strict=False)
        self.annual_gain = self.separate_cost - self.cogeneration_cost
        return True

    @vider_si_refus
    def calculate(self):
        clear_results(self)
        combustible, P, Q = self._machine()
        if P + Q > 1.2 * combustible:
            raise CogenerationBalanceError('la machine rend plus que son combustible : vérifier puissances et rendements')
        chaudiere = _nombre('rendement de la chaudière', self.boiler_efficiency, maxi=1.2)
        self.P_fuel_kW, self.P_elec_used_kW, self.P_heat_used_kW = combustible, P, Q
        self.heat_to_power = Q / P
        self.electrical_efficiency_pct = 100 * P / combustible
        self.overall_efficiency_pct = 100 * (P + Q) / combustible
        reseau = None if self.grid_efficiency is None else _nombre("rendement de l'électricité du réseau",
                                                                   self.grid_efficiency, maxi=1)
        if reseau is not None:
            self.separate_fuel_kW = P / reseau + Q / chaudiere
            self.separate_efficiency_pct = 100 * (P + Q) / self.separate_fuel_kW
        messages = []
        if self.hours is None:
            if any(v is not None for v in (self.electricity_demand, self.heat_demand, self.investment)):
                raise CogenerationBalanceError('donnée manquante : heures de marche')
            if reseau is not None:
                self.primary_saving_pct = 100 * (1 - combustible / self.separate_fuel_kW)
            messages.append('Bilan en puissance ; saisir les heures pour le bilan annuel.')
        else:
            heures = _nombre('heures de marche', self.hours, maxi=8784)
            self.annual_fuel = combustible * heures
            self.electricity_produced = P * heures
            self.electricity_self_used, self.electricity_exported, self.electricity_purchased = self._partage(
                "besoin d'électricité", self.electricity_produced, self.electricity_demand)
            self.heat_used, self.heat_wasted, self.heat_backup = self._partage(
                'besoin de chaleur', Q * heures, self.heat_demand)
            self.backup_fuel = self.heat_backup / chaudiere
            self.annual_efficiency_pct = 100 * (self.electricity_produced + self.heat_used) / self.annual_fuel
            if reseau is not None:
                separee = self.electricity_produced / reseau + self.heat_used / chaudiere
                self.primary_saving = separee - self.annual_fuel
                self.primary_saving_pct = 100 * self.primary_saving / separee
            if not self._couts(chaudiere, self.electricity_self_used):
                messages.append("Gain non calculé : prix du combustible ou de l'électricité manquant.")
            if self.heat_wasted > 0:
                messages.append('%s %% de la chaleur est perdue.' % _fr(100 * self.heat_wasted / (Q * heures), '%.0f'))
            if self.electricity_exported > 0:
                messages.append("%s %% de l'électricité est revendue." % _fr(
                    100 * self.electricity_exported / self.electricity_produced, '%.0f'))
            if self.annual_gain is not None and self.annual_gain <= 0:
                messages.append('Aucun gain annuel.')
            if self.investment is not None:
                investissement = _nombre('investissement', self.investment)
                if self.annual_gain is not None and self.annual_gain > 0:
                    self.payback = simple_payback(investissement, self.annual_gain)
        if self.primary_saving_pct is not None and self.primary_saving_pct <= 0:
            messages.append("Aucune économie d'énergie primaire.")
        self.message = ' '.join(messages) or "Toute l'énergie produite est utilisée."
        self.df = build_df(self, {'%s (%s)' % (r['l'], r['u']) if r['u'] else r['l']: getattr(self, r['k'])
                                  for g in ('parametres', 'resultats') for r in self.INTERFACE[g]})
        return self.df
