# -*- coding: utf-8 -*-
"""Eau d'une tour de refroidissement : évaporation, entraînement, purge, appoint, coût, effet des cycles.

    E = part évaporée × puissance rejetée / chaleur latente      (ou évaporation saisie)
    purge + entraînement = E / (C − 1)     appoint = E + purge + entraînement = E × C / (C − 1)

C, cycles de concentration : teneur en sels de l'eau en circulation / teneur de l'eau d'appoint. L'entraînement
(gouttelettes emportées) sort des sels comme la purge : il vient en déduction de celle-ci. ``cycles_after`` donne la
même tour avec d'autres cycles ; l'évaporation ne change pas.

Bilan de sels repris de ``FlashTank.boiler_blowdown.tds_blowdown`` (même équation que la purge d'une chaudière),
chaleur latente et masse volumique de CoolProp. La thermique de la tour est dans ``CoolingTower`` (Merkel).

SOURCES (``references()``), pages du PDF : Doty 2016, p. 645 à 649, 681, 719-720 ; Ashok Kumar 2023, p. 94-95.

VALIDATION (test/Reference/test_vb164_mesures_audit.py), calculé / publié :
    Doty p. 681, 1,5 MMBtu/h, C = 4 : évaporation 3,00 / 3 gpm, purge 1,00 / 1,0, appoint 4,00 / 4,0 gpm avec les
        1 000 Btu/lb du livre ; avec la chaleur latente à 30 °C (1 045 Btu/lb), 4,3 % d'eau en moins ;
    Doty tableau 22-5 p. 647 (C de 2 à 12) et tableau 22-6 p. 649 (33 couples avant / après) : au dernier chiffre imprimé ;
    Doty p. 719, 1 000 gal/h évaporés : C = 5 et 2,5 depuis 200 et 400 ppm pour 1 000 ; purge 250 et 667 ;
        appoint 1 250 et 1 667 gal/h, soit 33 % de plus ;
    Doty p. 720 : 9 352 kgal évaporés par an, purge 2 338 / 2 338 kgal.
    ERREUR de Ashok Kumar p. 95 : de 2 à 4 cycles, 76 m³/h d'appoint baissent de 25,3 m³/h (33 %), pas de 38 (50 %).
        50 % ne serait juste qu'en partant de 1,6 cycle (le livre dit « entre 1,5 et 2 »).

LIMITES : régime permanent, sels non précipités, sans fuite ni débordement. ``latent_share`` vaut 1 par défaut (toute
la chaleur part en évaporation) : majorant, car l'air froid emporte aussi de la chaleur sensible. Les cycles possibles
dépendent de l'eau et du traitement ; ils ne sont pas calculés ici. Entraînement : donnée du constructeur.
"""
import math

from CoolProp.CoolProp import PropsSI

from ThermodynamicCycles.FlashTank.boiler_blowdown import tds_blowdown
from ThermodynamicCycles.results_frame import build_df, clear_results, vider_si_refus

P_ATM = 101325.0


class CoolingTowerWaterBalanceError(ValueError):
    """Donnée manquante ou incohérente."""


def references():
    """Citations du modèle et de ses cas de validation."""
    from ThermodynamicCycles.References import cite
    return (cite('doty_2016', chapter='22', page='645-649, 681 et 719-720 (PDF)', note='tableaux 22-5 et 22-6'),
            cite('ashok_kumar_ganesan_2023', chapter='2', page='94-95 (PDF)', note='§ 2.10.1, gain publié faux'))


def _nombre(nom, valeur, mini=0.0, maxi=math.inf, strict=True):
    if valeur is None:
        raise CoolingTowerWaterBalanceError('donnée manquante : %s' % nom)
    if not math.isfinite(valeur) or valeur > maxi or valeur < mini or (strict and valeur == mini):
        raise CoolingTowerWaterBalanceError('%s = %r : valeur %s %g%s attendue' % (
            nom, valeur, 'supérieure à' if strict else 'au moins égale à', mini,
            '' if maxi == math.inf else ' et au plus %g' % maxi))
    return float(valeur)


class Object:
    INTERFACE = {
        'titre': "Eau d'une tour de refroidissement", 'entrees': [], 'sorties': [],
        'parametres': [
            {'k': 'heat_rejected_kW', 'l': 'Puissance rejetée', 'u': 'kW', 'defaut': None},
            {'k': 'latent_share', 'l': 'Part rejetée par évaporation (0 à 1)', 'u': '', 'defaut': 1.0},
            {'k': 'T_water_C', 'l': "Température de l'eau", 'u': '°C', 'defaut': 30.0},
            {'k': 'evaporation_input', 'l': 'Ou évaporation mesurée', 'u': 'm³/h', 'defaut': None},
            {'k': 'cycles', 'l': 'Cycles de concentration', 'u': '', 'defaut': None},
            {'k': 'tds_makeup', 'l': "Ou sels de l'eau d'appoint", 'u': 'mg/L', 'defaut': None},
            {'k': 'tds_limit', 'l': "et sels admis dans l'eau en circulation", 'u': 'mg/L', 'defaut': None},
            {'k': 'cycles_after', 'l': "Cycles après l'action (vide = aucune)", 'u': '', 'defaut': None},
            {'k': 'circulation', 'l': "Débit d'eau en circulation", 'u': 'm³/h', 'defaut': None},
            {'k': 'drift_pct', 'l': 'Entraînement, part du débit en circulation', 'u': '%', 'defaut': 0.0},
            {'k': 'hours', 'l': 'Heures de marche par an', 'u': 'h', 'defaut': None},
            {'k': 'water_price', 'l': "Prix de l'eau d'appoint", 'u': 'monnaie/m³', 'defaut': None},
            {'k': 'sewer_price', 'l': 'Prix du rejet de la purge', 'u': 'monnaie/m³', 'defaut': None},
            {'k': 'treatment_price', 'l': "Traitement, par m³ d'appoint", 'u': 'monnaie/m³', 'defaut': None},
            {'k': 'treatment_price_after', 'l': "Traitement après l'action (vide = inchangé)", 'u': 'monnaie/m³', 'defaut': None},
            {'k': 'currency', 'l': 'Monnaie (libellé)', 'u': '', 'defaut': ''}],
        'choix': [],
        'resultats': [
            {'k': 'evaporation', 'l': 'Évaporation', 'u': 'm³/h'},
            {'k': 'drift', 'l': 'Entraînement', 'u': 'm³/h'},
            {'k': 'cycles_used', 'l': 'Cycles retenus', 'u': ''},
            {'k': 'blowdown', 'l': 'Purge', 'u': 'm³/h'},
            {'k': 'makeup', 'l': 'Appoint', 'u': 'm³/h'},
            {'k': 'blowdown_after', 'l': 'Purge après', 'u': 'm³/h'},
            {'k': 'makeup_after', 'l': 'Appoint après', 'u': 'm³/h'},
            {'k': 'water_saved', 'l': 'Eau économisée', 'u': 'm³/h'},
            {'k': 'water_saved_pct', 'l': "Économie sur l'appoint", 'u': '%'},
            {'k': 'annual_makeup', 'l': 'Appoint annuel', 'u': 'm³/an'},
            {'k': 'annual_water_saved', 'l': 'Eau économisée par an', 'u': 'm³/an'},
            {'k': 'annual_cost', 'l': 'Coût annuel', 'u': 'monnaie/an'},
            {'k': 'annual_gain', 'l': 'Gain annuel', 'u': 'monnaie/an'},
            {'k': 'message', 'l': 'À retenir', 'u': ''}]}

    def __init__(self):
        self.Timestamp = None
        for p in self.INTERFACE['parametres']:
            setattr(self, p['k'], p['defaut'])
        self.df = []

    def _evaporation(self):
        if self.evaporation_input is not None:
            if self.heat_rejected_kW is not None:
                raise CoolingTowerWaterBalanceError(
                    'puissance rejetée et évaporation mesurée saisies ensemble : en garder une seule')
            return _nombre('évaporation mesurée', self.evaporation_input)
        q = 1000 * _nombre('puissance rejetée', self.heat_rejected_kW)
        part = _nombre('part rejetée par évaporation', self.latent_share, maxi=1.0)
        T = 273.15 + _nombre("température de l'eau", self.T_water_C, maxi=95.0)
        latente = PropsSI('H', 'T', T, 'Q', 1, 'Water') - PropsSI('H', 'T', T, 'Q', 0, 'Water')
        return part * q / latente * 3600 / PropsSI('D', 'T', T, 'P', P_ATM, 'Water')

    def _cycles(self):
        if self.tds_makeup is None and self.tds_limit is None:
            return _nombre('cycles de concentration', self.cycles, mini=1.0)
        if self.cycles is not None:
            raise CoolingTowerWaterBalanceError('cycles et teneurs en sels saisis ensemble : en garder un seul')
        appoint = _nombre("sels de l'eau d'appoint", self.tds_makeup)
        return _nombre("sels admis dans l'eau en circulation", self.tds_limit, mini=appoint) / appoint

    def _purge(self, cycles):
        """Purge (m³/h) aux cycles demandés, entraînement déduit."""
        # tds_blowdown est linéaire en débit : l'unité du débit d'entrée est celle du résultat
        rejet = tds_blowdown(self.evaporation, 1.0, cycles)['blowdown_kg_h']
        if self.drift > rejet * (1 + 1e-9):
            raise CoolingTowerWaterBalanceError(
                "l'entraînement (%.4g m³/h) évacue déjà plus de sels que la purge : %.4g cycles au plus"
                % (self.drift, 1 + self.evaporation / self.drift))
        return max(rejet - self.drift, 0.0)

    def _cout(self, purge, appoint, heures, prix):
        eau, rejet, traitement = prix
        return heures * (appoint * (eau + traitement) + purge * rejet)

    @vider_si_refus
    def calculate(self):
        clear_results(self)
        self.evaporation = self._evaporation()
        part = _nombre('entraînement', self.drift_pct, maxi=5.0, strict=False)
        self.drift = part / 100 * _nombre('débit en circulation', self.circulation) if part else 0.0
        self.cycles_used = self._cycles()
        self.blowdown = self._purge(self.cycles_used)
        self.makeup = self.evaporation + self.drift + self.blowdown
        messages = []
        if self.cycles_after is not None:
            apres = _nombre("cycles après l'action", self.cycles_after, mini=1.0)
            self.blowdown_after = self._purge(apres)
            self.makeup_after = self.evaporation + self.drift + self.blowdown_after
            self.water_saved = self.makeup - self.makeup_after
            self.water_saved_pct = 100 * self.water_saved / self.makeup
            messages.append("%s %% d'appoint en %s." % (
                ('%.1f' % abs(self.water_saved_pct)).replace('.', ','), 'moins' if self.water_saved >= 0 else 'plus'))
        saisis = (self.water_price, self.sewer_price, self.treatment_price)
        prix = [0.0 if p is None else _nombre('prix', p, strict=False) for p in saisis]
        if self.hours is not None:
            heures = _nombre('heures par an', self.hours, maxi=8784)
            self.annual_makeup = heures * self.makeup
            chiffre = any(p is not None for p in saisis)
            if chiffre:
                self.annual_cost = self._cout(self.blowdown, self.makeup, heures, prix)
            if self.water_saved is not None:
                self.annual_water_saved = heures * self.water_saved
                if chiffre:
                    if self.treatment_price_after is not None:
                        prix = prix[:2] + [_nombre('prix du traitement après', self.treatment_price_after, strict=False)]
                    self.annual_gain = self.annual_cost - self._cout(self.blowdown_after, self.makeup_after, heures, prix)
        elif any(p is not None for p in saisis):
            messages.append('Coût non calculé : heures de marche manquantes.')
        self.message = ' '.join(messages) or "La purge représente %s %% de l'appoint." % (
            ('%.0f' % (100 * self.blowdown / self.makeup)))
        self.df = build_df(self, {'%s (%s)' % (r['l'], r['u']) if r['u'] else r['l']: getattr(self, r['k'])
                                  for g in ('parametres', 'resultats') for r in self.INTERFACE[g]})
        return self.df
