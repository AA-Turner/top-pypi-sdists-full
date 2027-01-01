# -*- coding: utf-8 -*-
"""Régulateur TOUT-OU-RIEN à hystérésis (relais bistable), générique.

Action INVERSE (défaut ; ex. compresseur sur pression, chauffage sur
température) : MARCHE quand la mesure descend à ``on_threshold`` ou en
dessous, ARRÊT quand elle remonte à ``off_threshold`` ou au-dessus
(on_threshold < off_threshold) ; entre les deux, l'état est CONSERVÉ.
Action DIRECTE (ex. groupe froid sur température, pompe de vidange sur
niveau) : marche au-dessus de ``on_threshold``, arrêt en dessous de
``off_threshold`` (on_threshold > off_threshold).

Sortie : ``output_on`` en marche, ``output_off`` à l'arrêt (ex. débit du
compresseur à pleine charge / 0). Compteur de démarrages et temps de
marche cumulés quand ``Timestamp`` (s) est fourni -- base des scènes
d'arrêt/démarrage (fréquence de cycles, usure).

Même logique que ``Refrigeration.RefrigerationBangBang`` (relais du groupe
froid, Modelica VolBal.GroupeFrig), rendue générique ; celui-ci est
inchangé.

OPTION CHARGE / DÉCHARGE (marche à vide, 03/12/2026 ; défaut : arrêt/démarrage
pur, inchangé). ``idle_time_s`` donné : au seuil d'arrêt le compresseur passe
À VIDE (débit nul, moteur tournant) au lieu de s'arrêter ; il s'arrête si la
marche à vide dépasse ``idle_time_s`` ; au seuil de marche il repasse EN
CHARGE (démarrage moteur compté seulement depuis l'arrêt). Puissance
relative ``power_fraction`` : 1 en charge, ``idle_power_fraction`` à vide,
0 à l'arrêt ; énergie intégrée si ``full_load_power_W`` est donné.
SOURCE de la fraction à vide (DONNÉE, sans défaut) : Atlas Copco,
*Compressed Air Manual* 2015, p. 56 : « only 15-30 % of full load power with
an off-loaded compressor (zero flow) » (compresseurs à vis) ; < 10 % pour un
compresseur à pistons à clapets déchargés (§ 2.5.2.8, p. 55) ; ~20 % pour un
compresseur dynamique (§ 2.5.3.3, p. 56). La temporisation à vide dépend du
nombre de démarrages admissibles du moteur (p. 58) : donnée constructeur.
"""


class OnOffConfigError(ValueError):
    """Seuils incohérents avec le sens d'action."""


class Object:
    INTERFACE = {'titre': 'Régulateur tout-ou-rien à hystérésis (charge / décharge)', 'entrees': [], 'sorties': [], 'parametres': [{'k': 'on_threshold', 'l': 'Seuil de marche', 'u': '', 'defaut': 19.0}, {'k': 'off_threshold', 'l': "Seuil d'arrêt", 'u': '', 'defaut': 21.0}, {'k': 'measurement', 'l': 'Mesure', 'u': '', 'defaut': 18.0}, {'k': 'output_on', 'l': 'Sortie en marche', 'u': '', 'defaut': 1.0}, {'k': 'output_off', 'l': "Sortie à l'arrêt", 'u': '', 'defaut': 0.0}, {'k': 'idle_time_s', 'l': 'Temporisation de marche à vide', 'u': 's', 'defaut': None}, {'k': 'idle_power_fraction', 'l': 'Puissance à vide (fraction)', 'u': '', 'defaut': None}, {'k': 'full_load_power_W', 'l': 'Puissance en charge', 'u': 'W', 'defaut': None}], 'choix': [{'k': 'reverse_action', 'l': 'Action inverse (marche sous le seuil bas)', 'options': [True, False], 'defaut': True}], 'resultats': [{'k': 'output', 'l': 'Sortie', 'u': ''}, {'k': 'state', 'l': 'État (charge, vide, arrêt)', 'u': ''}, {'k': 'power_fraction', 'l': 'Fraction de puissance', 'u': ''}, {'k': 'energy_J', 'l': 'Énergie consommée', 'u': 'J'}, {'k': 'starts', 'l': 'Nombre de démarrages', 'u': ''}, {'k': 'run_time_s', 'l': 'Temps de marche', 'u': 's'}]}

    def __init__(self):
        self.Timestamp = None
        self.on_threshold = None
        self.off_threshold = None
        self.reverse_action = True        # True : marche sous le seuil bas
        self.output_on = 1.0
        self.output_off = 0.0
        self.measurement = None
        # charge / décharge (option)
        self.idle_time_s = None           # None : arrêt/démarrage pur
        self.idle_power_fraction = None   # donnée (Atlas Copco p. 56 : 0,15-0,30 à vis)
        self.full_load_power_W = None
        # état
        self.is_on = False                # EN CHARGE (débit fourni)
        self.state = 'arrêt'              # 'charge' | 'vide' | 'arrêt'
        self.motor_starts = 0
        self.idle_since_s = None
        self.load_time_s = 0.0
        self.idle_time_total_s = 0.0
        self.energy_J = 0.0
        self.power_fraction = 0.0
        self.starts = 0
        self.run_time_s = 0.0
        self._t_prev = None
        # sortie
        self.output = None

    def calculate(self):
        if None in (self.on_threshold, self.off_threshold, self.measurement):
            raise OnOffConfigError("OnOffController : seuils et mesure requis")
        lo_hi = self.on_threshold < self.off_threshold
        if self.reverse_action != lo_hi:
            raise OnOffConfigError(
                "OnOffController : action %s -> seuil de marche %s seuil d'arret"
                % ("inverse" if self.reverse_action else "directe",
                   "<" if self.reverse_action else ">"))
        charge_decharge = self.idle_time_s is not None
        if charge_decharge and self.idle_power_fraction is None:
            raise OnOffConfigError("OnOffController : idle_power_fraction requise en "
                                   "charge/décharge (Atlas Copco 2015 p. 56 : 0,15-0,30 "
                                   "pour un compresseur à vis)")
        t = self.Timestamp
        if t is not None and self._t_prev is not None and t > self._t_prev:
            dt = t - self._t_prev                    # état tenu sur l'intervalle
            if self.is_on:
                self.run_time_s += dt
                self.load_time_s += dt
            elif self.state == 'vide':
                self.idle_time_total_s += dt
            if self.full_load_power_W is not None:
                self.energy_J += self.power_fraction * self.full_load_power_W * dt
        m = self.measurement
        if self.reverse_action:
            demarre, arrete = m <= self.on_threshold, m >= self.off_threshold
        else:
            demarre, arrete = m >= self.on_threshold, m <= self.off_threshold
        if not self.is_on and demarre:
            self.is_on = True
            self.starts += 1
            if self.state == 'arrêt':
                self.motor_starts += 1
            self.state, self.idle_since_s = 'charge', None
        elif self.is_on and arrete:
            self.is_on = False
            if charge_decharge:
                self.state, self.idle_since_s = 'vide', t
            else:
                self.state = 'arrêt'
        elif (charge_decharge and self.state == 'vide' and t is not None
              and self.idle_since_s is not None and t - self.idle_since_s >= self.idle_time_s):
            self.state, self.idle_since_s = 'arrêt', None     # temporisation écoulée
        if t is not None:
            self._t_prev = t
        self.power_fraction = (1.0 if self.state == 'charge' else
                               (self.idle_power_fraction if self.state == 'vide' else 0.0))
        self.output = self.output_on if self.is_on else self.output_off
        return self.output


OnOffController = Object
