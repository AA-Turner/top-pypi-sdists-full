# -*- coding: utf-8 -*-
"""Free-cooling à eau : la tour refroidit l'eau glacée à travers un échangeur, groupe froid arrêté ou soulagé.

    T humide limite = départ d'eau glacée − pincement de l'échangeur − échauffement des pompes − approche de la tour
    part couverte   = (retour − départ possible) / (retour − départ), avec départ possible = T humide + les trois écarts

Sous la limite, la part couverte vaut 1. Au-dessus, deux conduites :
* ``tout ou rien`` : le groupe reprend toute la charge ;
* ``prérefroidissement`` : l'échangeur, en série avant le groupe, refroidit le retour tant qu'il est plus froid que lui.

CLIMAT, une saisie parmi trois : ``wet_bulb_table`` {T humide °C: heures} ; ``wet_bulb_series`` ; ``dry_bulb_series`` avec
``humidity_series``, dont la température humide vient de ``AHU.air_humide.Air_T_wb``. ``load_kW`` : un nombre, ou une
liste dans l'ordre des lignes du climat.

APPROCHE DE LA TOUR, une saisie parmi deux : ``tower_approach_K``, constante ; ou ``tower_KaV_L``, ``tower_LG`` et
``tower_range_K`` : l'approche est alors calculée par ``CoolingTower.merkel_demand``. Une même tour a une approche plus
large par temps froid : garder l'approche nominale d'été surestime les heures de free-cooling.

ÉLECTRICITÉ : groupe = charge restante / COP ; ventilateur de tour, par kW de froid, = valeur nominale × approche nominale
/ approche disponible (consigne d'eau de tour − T humide). Une eau de tour plus froide coûte donc plus de ventilateur en
free-cooling que pour le condenseur. Si la consigne du condenseur n'est plus tenue, la tour marche à son approche nominale.
Avec ``tower_KaV_L``, l'approche nominale est celle calculée à la température humide de la ligne : le ventilateur est à sa
puissance nominale quand la tour est à sa limite, et ``tower_design_approach_K`` ne sert pas.
``extra_pump_kW`` : pompes ajoutées, comptées dès que l'échangeur sert.

SOURCES (``references()``), pages du PDF : Doty 2016, p. 141 à 143, 300 à 308, 342-343 et 797 ; Jayamaha 2007 p. 157-158
(montage de l'échangeur, eau glacée refroidie en tout ou en partie).

VALIDATION (test/Reference/test_vb164_free_cooling.py), calculé / publié, Doty 2016 :
    fig. 9-15 p. 306-308, 400 tons, charge presque constante : 413 104 / 413 104 kWh/an, et les 12 lignes à 1 kWh près ;
    fig. 9-14 p. 303-305, charge liée au climat : 21 160 / 21 160 kWh/an ;
    ex. B p. 342-343, 250 tons : 231,25 / 231,25 kW évités, ventilateur de tour de 6,25 à 25 kW ;
    ex. p. 141 : limite 35 / 35 °F et 1 042 / 1 042 h ; ex. 1 p. 797 : 2 606 puis 4 792 h, à l'identique ;
    fig. 5-2 p. 143, prérefroidissement : 100, 50 et 0 % de la charge à 35, 40 et 45 °F humides, à l'identique.
    Approche calculée : Jaber et Webb 1989, 35 °C, 20 °C humides : 5,07 / 5,0 K.
INCOHÉRENCE DU LIVRE, fig. 9-14 et 9-15 : la limite annoncée est 37 °F, mais la classe à 37,3 °F est comptée. Avec 37 °F, il
    reste 340 000 kWh/an (−18 %) et 6 554 kWh/an (−69 %).

LIMITES : COP constant (en réalité meilleur par temps froid : l'économie est alors surestimée) ; échangeur capable de
toute la charge au pincement saisi ; ni protection contre le gel, ni eau d'appoint (``CoolingTowerWaterBalance``), ni durée
minimale de marche : des heures isolées ne sont pas toutes utilisables. Pression atmosphérique normale.
"""
import math

import pandas as pd

from Facture.ProjectEconomics import simple_payback
from ThermodynamicCycles.CoolingTower.CoolingTower import merkel_demand, saturated_air_enthalpy
from ThermodynamicCycles.results_frame import build_df, clear_results, vider_si_refus

MODES = ('tout ou rien', 'prérefroidissement')
CP_EAU = 4.19                           # kJ/kg.K, eau entre 5 et 35 °C (CoolProp : 4,18 à 4,20)
TOL = 1e-9


class WatersideEconomizerError(ValueError):
    """Donnée manquante ou incohérente."""


def references():
    """Citations du modèle et de ses cas de validation."""
    from ThermodynamicCycles.References import cite
    return (cite('doty_2016', chapter='5', page='141-143 (PDF)', note='température humide limite, fig. 5-2'),
            cite('doty_2016', chapter='9', page='300-308 et 342-343 (PDF)', note='fig. 9-14 et 9-15, Example B'),
            cite('doty_2016', chapter='24', page='797 (PDF)', note='Example 1, heures de free-cooling'),
            cite('jayamaha_2007', chapter='5', page='157-158 (PDF)', note='échangeur entre tour et eau glacée'))


def _nombre(nom, valeur, mini=0.0, maxi=math.inf, strict=False):
    if valeur is None:
        raise WatersideEconomizerError('donnée manquante : %s' % nom)
    if isinstance(valeur, (str, list, tuple, dict)):
        raise WatersideEconomizerError('%s = %r : un seul nombre attendu' % (nom, valeur))
    if not math.isfinite(valeur) or valeur > maxi or valeur < mini or (strict and valeur == mini):
        raise WatersideEconomizerError('%s = %r : valeur %s %g%s attendue' % (
            nom, valeur, 'supérieure à' if strict else 'au moins égale à', mini,
            '' if maxi == math.inf else ' et au plus %g' % maxi))
    return float(valeur)


def _fr(valeur, forme='%.4g'):
    return (forme % valeur).replace('.', ',')


def _liste(valeur):
    """Tableau NumPy ou colonne pandas -> liste ; le reste est inchangé."""
    return valeur.tolist() if hasattr(valeur, 'tolist') else valeur


def _serie(nom, valeurs, mini, maxi):
    valeurs = _liste(valeurs)
    if not isinstance(valeurs, (list, tuple)) or not valeurs:
        raise WatersideEconomizerError('%s : liste de valeurs attendue' % nom)
    return [_nombre('%s, valeur %d' % (nom, i + 1), v, mini, maxi) for i, v in enumerate(valeurs)]


def tower_approach(T_wet_bulb_C, range_K, KaV_L, LG):
    """Approche (K) d'une tour de caractéristique ``KaV_L`` : eau froide telle que la demande de Merkel l'égale."""
    h_air = saturated_air_enthalpy(T_wet_bulb_C)
    bas, haut = 0.0, 100.0
    for _ in range(50):
        a = 0.5 * (bas + haut)
        froid = T_wet_bulb_C + a
        if merkel_demand(froid + range_K, froid, h_air, LG, CP_EAU) > KaV_L:
            bas = a
        else:
            haut = a
    if haut > 99.9:
        raise WatersideEconomizerError("tour trop petite : aucune approche sous 100 K avec KaV/L = %s" % _fr(KaV_L))
    return 0.5 * (bas + haut)


class Object:
    INTERFACE = {
        'titre': 'Free-cooling à eau', 'entrees': [], 'sorties': [],
        'parametres': [
            {'k': 'wet_bulb_table', 'l': 'Climat : table {T humide °C: heures}', 'u': '', 'defaut': None},
            {'k': 'wet_bulb_series', 'l': 'Ou série de T humides', 'u': '°C', 'defaut': None},
            {'k': 'dry_bulb_series', 'l': 'Ou série de T sèches', 'u': '°C', 'defaut': None},
            {'k': 'humidity_series', 'l': 'et série des humidités relatives', 'u': '%', 'defaut': None},
            {'k': 'step_hours', 'l': "Pas d'une série (vide = 1 h)", 'u': 'h', 'defaut': None},
            {'k': 'load_kW', 'l': 'Charge de froid (nombre, ou liste par ligne)', 'u': 'kW', 'defaut': None},
            {'k': 'T_supply_C', 'l': "Départ d'eau glacée", 'u': '°C', 'defaut': None},
            {'k': 'T_return_C', 'l': "Retour d'eau glacée (prérefroidissement)", 'u': '°C', 'defaut': None},
            {'k': 'hx_pinch_K', 'l': "Pincement de l'échangeur", 'u': 'K', 'defaut': None},
            {'k': 'pump_heat_K', 'l': 'Échauffement par les pompes', 'u': 'K', 'defaut': 0.0},
            {'k': 'tower_approach_K', 'l': 'Approche de la tour, constante', 'u': 'K', 'defaut': None},
            {'k': 'tower_KaV_L', 'l': 'Ou caractéristique KaV/L de la tour', 'u': '', 'defaut': None},
            {'k': 'tower_LG', 'l': 'avec rapport eau/air L/G', 'u': '', 'defaut': None},
            {'k': 'tower_range_K', 'l': "et écart de l'eau dans la tour", 'u': 'K', 'defaut': None},
            {'k': 'chiller_COP', 'l': 'COP du groupe froid', 'u': '', 'defaut': None},
            {'k': 'tower_fan_ratio', 'l': 'Ventilateur de tour, par kW de froid', 'u': 'kW/kW', 'defaut': None},
            {'k': 'tower_design_approach_K', 'l': 'Approche nominale de ce ventilateur (inutile avec KaV/L)', 'u': 'K', 'defaut': None},
            {'k': 'T_condenser_C', 'l': 'Eau de tour quand le groupe marche', 'u': '°C', 'defaut': None},
            {'k': 'extra_pump_kW', 'l': 'Pompes ajoutées en free-cooling', 'u': 'kW', 'defaut': 0.0},
            {'k': 'energy_price', 'l': "Prix de l'électricité (vide = non chiffré)", 'u': 'monnaie/kWh', 'defaut': None},
            {'k': 'investment', 'l': 'Investissement (vide = non chiffré)', 'u': 'monnaie', 'defaut': None}],
        # textes en clair, pas les constantes : INTERFACE se lit sans importer le module
        'choix': [{'k': 'mode', 'l': 'Au-dessus de la limite', 'options': ['tout ou rien', 'prérefroidissement'],
                   'defaut': 'tout ou rien'}],
        'resultats': [
            {'k': 'wet_bulb_limit', 'l': 'Température humide limite', 'u': '°C'},
            {'k': 'approach_at_limit', 'l': 'Approche de la tour à cette limite', 'u': 'K'},
            {'k': 'hours_full', 'l': 'Heures, groupe arrêté', 'u': 'h/an'},
            {'k': 'hours_partial', 'l': 'Heures de prérefroidissement', 'u': 'h/an'},
            {'k': 'hours_total', 'l': 'Heures du climat saisi', 'u': 'h/an'},
            {'k': 'cooling_demand', 'l': 'Besoin de froid', 'u': 'kWh/an'},
            {'k': 'free_cooling', 'l': 'Froid fourni par la tour', 'u': 'kWh/an'},
            {'k': 'coverage_pct', 'l': 'Part du besoin couverte', 'u': '%'},
            {'k': 'chiller_avoided', 'l': 'Électricité évitée du groupe', 'u': 'kWh/an'},
            {'k': 'tower_extra', 'l': 'Ventilateur de tour en plus', 'u': 'kWh/an'},
            {'k': 'pump_extra', 'l': 'Pompes ajoutées', 'u': 'kWh/an'},
            {'k': 'electricity_before', 'l': 'Électricité avant, groupe et tour', 'u': 'kWh/an'},
            {'k': 'savings', 'l': "Économie d'électricité", 'u': 'kWh/an'},
            {'k': 'savings_pct', 'l': 'Économie', 'u': '%'},
            {'k': 'annual_gain', 'l': 'Gain annuel', 'u': 'monnaie/an'},
            {'k': 'payback', 'l': 'Temps de retour simple', 'u': 'ans'},
            {'k': 'message', 'l': 'À retenir', 'u': ''}]}

    def __init__(self):
        self.Timestamp = None
        for p in self.INTERFACE['parametres'] + self.INTERFACE['choix']:
            setattr(self, p['k'], p['defaut'])
        self.detail = None                # DataFrame : une ligne par classe ou pas de temps
        self.df = []

    # ------------------------------------------------------------ saisies
    def _climat(self, messages):
        """[(température humide, heures)] dans l'ordre de la saisie."""
        saisies = [n for n, v in (('table', self.wet_bulb_table), ('série de T humides', self.wet_bulb_series),
                                  ('série de T sèches', self.dry_bulb_series)) if v is not None]
        if len(saisies) != 1:
            raise WatersideEconomizerError('climat : une seule saisie parmi table, T humides ou T sèches (reçu : %s)'
                                           % (', '.join(saisies) or 'aucune'))
        if self.humidity_series is not None and self.dry_bulb_series is None:
            messages.append('Humidités relatives ignorées : elles vont avec une série de T sèches.')
        if self.wet_bulb_table is not None:
            if not isinstance(self.wet_bulb_table, dict) or not self.wet_bulb_table:
                raise WatersideEconomizerError('table du climat : {température humide °C: heures, …} attendu')
            if self.step_hours is not None:
                messages.append('Pas de temps ignoré : la table donne déjà les heures.')
            lignes = [(_nombre('température humide', t, -60, 60), _nombre('heures à %s °C' % t, h, 0, 8784))
                      for t, h in self.wet_bulb_table.items()]
        else:
            pas = 1.0 if self.step_hours is None else _nombre("pas d'une série", self.step_hours, 0, 24, True)
            if self.wet_bulb_series is not None:
                humides = _serie('T humides', self.wet_bulb_series, -60, 60)
            else:
                from AHU.air_humide.air_humide import Air_T_wb
                seches = _serie('T sèches', self.dry_bulb_series, -60, 60)
                hr = _serie('humidités relatives', self.humidity_series, 0.1, 100)
                if len(hr) != len(seches):
                    raise WatersideEconomizerError('T sèches et humidités : %d et %d valeurs' % (len(seches), len(hr)))
                humides = [Air_T_wb(T_db=t, RH=r) for t, r in zip(seches, hr)]
            lignes = [(t, pas) for t in humides]
        total = sum(h for _, h in lignes)
        if not 0 < total <= 8784:
            raise WatersideEconomizerError('climat : %s heures, attendu entre 0 et 8 784' % _fr(total))
        return lignes

    def _charges(self, n):
        saisie = _liste(self.load_kW)
        if isinstance(saisie, (list, tuple)):
            charges = _serie('charge de froid', saisie, 0, math.inf)
            if len(charges) != n:
                raise WatersideEconomizerError('charge de froid : %d valeurs pour %d lignes de climat' % (len(charges), n))
        else:
            charges = [_nombre('charge de froid', saisie, strict=True)] * n
        return charges

    def _approche(self):
        """Fonction approche(température humide)."""
        merkel = (self.tower_KaV_L, self.tower_LG, self.tower_range_K)
        if self.tower_approach_K is not None:
            if any(v is not None for v in merkel):
                raise WatersideEconomizerError("approche constante ET caractéristique de tour : garder une seule saisie")
            constante = _nombre('approche de la tour', self.tower_approach_K, strict=True, maxi=60)
            return lambda T: constante
        if all(v is None for v in merkel):
            raise WatersideEconomizerError('donnée manquante : approche de la tour, ou sa caractéristique KaV/L')
        KaV_L = _nombre('caractéristique KaV/L', self.tower_KaV_L, strict=True, maxi=20)
        LG = _nombre('rapport L/G', self.tower_LG, strict=True, maxi=10)
        ecart = _nombre("écart de l'eau dans la tour", self.tower_range_K, strict=True, maxi=40)
        connues = {}

        def approche(T):
            # calculée tous les degrés puis interpolée : une série de 8 760 h ne résout qu'une trentaine de tours
            bas = math.floor(T)
            for t in (bas, bas + 1):
                if t not in connues:
                    connues[t] = tower_approach(t, ecart, KaV_L, LG)
            return connues[bas] + (connues[bas + 1] - connues[bas]) * (T - bas)
        return approche

    def _limite(self, eau_de_tour, approche):
        """Température humide au-dessous de laquelle la tour tient ``eau_de_tour``."""
        bas, haut = -60.0, eau_de_tour
        for _ in range(60):
            T = 0.5 * (bas + haut)
            if T + approche(T) > eau_de_tour:
                haut = T
            else:
                bas = T
        return 0.5 * (bas + haut)

    def _ventilateur(self, messages, approche):
        """(T humide, approche disponible) -> kW de ventilateur par kW de froid ; approche nominale(T) ; eau du condenseur."""
        nominale, consigne = self.tower_design_approach_K, self.T_condenser_C
        if self.tower_fan_ratio is None:
            if nominale is not None or consigne is not None:
                messages.append('Approche nominale et eau de tour du groupe ignorées : puissance du ventilateur manquante.')
            else:
                messages.append('Ventilateur de tour non compté : économie surestimée.')
            return (lambda T, ecart: 0.0), None, None
        ratio = _nombre('ventilateur de tour', self.tower_fan_ratio, maxi=1)
        if self.tower_KaV_L is not None:
            if nominale is not None:
                messages.append("Approche nominale du ventilateur ignorée : elle est calculée avec KaV/L.")
            plein_debit = approche
        else:
            constante = _nombre('approche nominale de la tour', nominale, strict=True, maxi=60)

            def plein_debit(T):
                return constante
        consigne = _nombre('eau de tour quand le groupe marche', consigne, maxi=60)
        return (lambda T, ecart: ratio * plein_debit(T) / ecart), plein_debit, consigne

    @vider_si_refus
    def calculate(self):
        clear_results(self)
        self.detail = None
        if self.mode not in MODES:
            raise WatersideEconomizerError('conduite %r inconnue (%s)' % (self.mode, ', '.join(MODES)))
        messages = []
        climat = self._climat(messages)
        charges = self._charges(len(climat))
        depart = _nombre("départ d'eau glacée", self.T_supply_C, -20, 40)
        ecarts = _nombre("pincement de l'échangeur", self.hx_pinch_K, maxi=30) \
            + _nombre('échauffement par les pompes', self.pump_heat_K, maxi=10)
        COP = _nombre('COP du groupe froid', self.chiller_COP, strict=True, maxi=30)
        pompes = _nombre('pompes ajoutées', self.extra_pump_kW)
        approche = self._approche()
        ventilateur, nominale, consigne = self._ventilateur(messages, approche)
        partiel = self.mode == MODES[1]
        if partiel:
            retour = _nombre("retour d'eau glacée", self.T_return_C, mini=depart, maxi=60, strict=True)
        elif self.T_return_C is not None:
            messages.append("Retour d'eau glacée ignoré : il ne sert qu'au prérefroidissement.")

        eau_de_tour = depart - ecarts                       # eau de tour qui tient le départ d'eau glacée
        limite = self._limite(eau_de_tour, approche)
        lignes = []
        for (T, heures), charge in zip(climat, charges):
            if T <= limite + TOL:
                part, ecart = 1.0, eau_de_tour - T
            elif partiel:
                ecart = approche(T)
                part = min(1.0, max(0.0, (retour - (T + ecart + ecarts)) / (retour - depart)))
            else:
                part, ecart = 0.0, None
            if charge == 0:
                part = 0.0                                  # rien à refroidir : ni heure utile, ni pompe
            v_groupe = ventilateur(T, max(consigne - T, nominale(T))) if consigne is not None else 0.0
            v_tour = ventilateur(T, ecart) if part else 0.0
            avant = charge * (1 / COP + v_groupe)
            evite, en_plus = part * charge / COP, part * charge * (v_tour - v_groupe)
            lignes.append((T, heures, charge, part, avant, evite, en_plus, pompes if part else 0.0))
        d = self.detail = pd.DataFrame(lignes, columns=['T_humide_C', 'heures', 'charge_kW', 'part_couverte', 'avant_kW',
                                                        'groupe_evite_kW', 'tour_en_plus_kW', 'pompes_kW'])
        d['economie_kWh'] = d.heures * (d.groupe_evite_kW - d.tour_en_plus_kW - d.pompes_kW)

        def an(colonne):
            return float((d.heures * colonne).sum())
        froid = an(d.charge_kW)
        if not froid > 0:
            raise WatersideEconomizerError('besoin de froid nul sur tout le climat saisi')
        self.wet_bulb_limit, self.approach_at_limit = limite, eau_de_tour - limite
        self.hours_full = float(d.heures[d.part_couverte == 1].sum())
        self.hours_partial = float(d.heures[(d.part_couverte > 0) & (d.part_couverte < 1)].sum())
        self.hours_total = float(d.heures.sum())
        self.cooling_demand, self.free_cooling = froid, an(d.part_couverte * d.charge_kW)
        self.coverage_pct = 100 * self.free_cooling / froid
        self.chiller_avoided, self.tower_extra, self.pump_extra = (
            an(d.groupe_evite_kW), an(d.tour_en_plus_kW), an(d.pompes_kW))
        self.electricity_before = an(d.avant_kW)
        gain_kWh = float(d.economie_kWh.sum())
        self.savings, self.savings_pct = gain_kWh, 100 * gain_kWh / self.electricity_before
        if not self.free_cooling:
            messages.append("Aucune heure de free-cooling : relever le départ d'eau glacée ou réduire les approches.")
        elif gain_kWh <= 0:
            messages.append("Les auxiliaires consomment plus que le groupe n'économise.")
        gain = None
        if self.energy_price is not None:
            gain = self.annual_gain = gain_kWh * _nombre("prix de l'électricité", self.energy_price, strict=True)
        if self.investment is not None:
            investissement = _nombre('investissement', self.investment, strict=True)
            if gain is None:
                messages.append("Temps de retour non calculé : prix de l'électricité manquant.")
            elif gain > 0:
                self.payback = simple_payback(investissement, gain)
        self.message = ' '.join(messages) or "Groupe arrêté sous %s °C humides." % _fr(limite, '%.1f')
        self.df = build_df(self, {'%s (%s)' % (r['l'], r['u']) if r['u'] else r['l']: getattr(self, r['k'])
                                  for g in ('parametres', 'choix', 'resultats')
                                  for r in ({'u': '', **c} for c in self.INTERFACE[g])})
        return self.df
