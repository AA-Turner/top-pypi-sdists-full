# -*- coding: utf-8 -*-
"""Pertes de la surface d'un bain d'eau chaude ouvert (évaporation, convection, rayonnement) et gain d'une couverture.

Deux modèles d'évaporation :

* ``convection naturelle`` (air calme) : Nu = 0,15 (Gr Pr)^1/3 et, par analogie, Sh = 0,15 (Gr Sc)^1/3, Grashof écrit
  avec les masses volumiques de l'air humide (0,54 Ra^1/4 sous Ra = 1e7, ``PlateHeatTransfer``) ;
  évaporation = h_masse (ρv surface − ρv air) ;
* ``vitesse d'air`` : flux évaporé = (0,089 + 0,0782 V)(pw − pa), en W/m² et Pa. La convection s'en déduit par
  l'analogie de Chilton et Colburn, h = ρ cp Le^2/3 h_masse : hypothèse ajoutée ici, la source ne donne que l'évaporation.

Rayonnement : ε σ (T bain⁴ − T parois⁴). ``T_makeup_C`` ajoute le chauffage de l'eau qui remplace l'eau évaporée.
Couverture ou boules flottantes : deux réductions SAISIES, l'une sur l'évaporation, l'autre sur la convection et le
rayonnement ; aucune valeur par défaut. Repères publiés : évaporation réduite « jusqu'à la moitié » par des boules (Doty
p. PDF 126) ; pertes réduites de 70 % par une couche de boules de 45 mm sur un liquide à 90 °C (BEE p. PDF 195).

SOURCES (``references()``) : Çengel & Ghajar 2015, Example 14-14, p. 885-888 ; ASHRAE HVAC Applications 2007, éq. 1,
p. 4.6 ; Doty 2016, p. PDF 998-999 ; Desai 2015, tableau 7.10, p. PDF 161.

VALIDATION (test/Reference/test_vb164_mesures_audit.py), calculé / publié :
    Çengel & Ghajar 14-14, bain de 1 × 3,5 m à 50 °C, air 25 °C, 52 %, 92 kPa : rayonnement 664 / 663 W ; convection
        487 / 479 W (+1,8 %) ; évaporation 3 473 / 3 479 W et 5,25 / 5,24 kg/h ; total 4 624 / 4 621 W ;
    facteurs de vitesse d'air de Doty p. 999 (11 valeurs, 0 à 4,5 m/s) : à 0,05 près.
    ÉCART DÉCLARÉ, tableau de Doty p. 998 (air sec et calme, 43 à 88 °C), le même que Desai p. 161 en W/m² : c'est un
        abaque dont la formule n'est pas publiée. L'évaporation seule calculée va de −10 à +21 % du tableau, la somme
        des trois pertes de +2 à +41 % (l'écart le plus fort à 43 °C). Il sert d'ordre de grandeur, pas de validation.
    ERREUR de Doty p. 999 : 822 × 1,8 × 0,91 × 100 = 134 644 Btu/h (39,5 kW), le livre imprime 13 464. Calculé ici avec
        la vitesse d'air : 34,8 kW évaporés, 40,5 kW en tout (+2,7 %).

LIMITES : eau pure (un bain salé ou gras évapore moins), surface à la température du bain, ni fond ni parois (voir
``ParallelepipedicBody``). Bain agité par injection d'air : pertes plus fortes, non calculées. L'analogie suppose peu de
vapeur dans l'air : au-delà de 70 °C environ, l'évaporation réelle dépasse le calcul. Éq. ASHRAE : établie pour des
piscines en activité ; elle majore une eau immobile.
"""
import math

from CoolProp.CoolProp import PropsSI

from AHU.air_humide.air_humide import Air_Pv_sat
from Facture.ProjectEconomics import simple_payback
from HeatTransfer.PlateHeatTransfer import nu_plaque_horizontale_haut
from ThermodynamicCycles.results_frame import build_df, clear_results, vider_si_refus

SIGMA = 5.670374e-8
G = 9.80665
R_VAPEUR, R_AIR = 461.52, 287.05
P_REF = 101325.0


class OpenTankLossError(ValueError):
    """Donnée manquante, incohérente ou hors du domaine."""


def references():
    """Citations du modèle et de ses cas de validation."""
    from ThermodynamicCycles.References import cite
    return (cite('cengel_2015', chapter='14', page='885-888', note='Example 14-14, éq. 14-15'),
            cite('ashrae_hvac_applications_2007', chapter='4', page='4.6', note='éq. 1'),
            cite('doty_2016', chapter='Appendix', page='998-999 (PDF)', note='tableau et facteurs ; résultat imprimé 10 fois trop faible'),
            cite('desai_audit', chapter='7', page='161', note='tableau 7.10'),
            cite('bee_thermal_utilities_2016', page='195 (PDF)', note='boules flottantes, 70 %'))


def diffusivite_vapeur(T_K, P_Pa):
    """Diffusivité de la vapeur d'eau dans l'air (m²/s), Çengel & Ghajar éq. 14-15 (280 à 450 K)."""
    return 1.87e-10 * T_K ** 2.072 / (P_Pa / P_REF)


def _nombre(nom, valeur, mini=0.0, maxi=math.inf, strict=True):
    if valeur is None:
        raise OpenTankLossError('donnée manquante : %s' % nom)
    if not math.isfinite(valeur) or valeur > maxi or valeur < mini or (strict and valeur == mini):
        raise OpenTankLossError('%s = %r : valeur %s %g%s attendue' % (
            nom, valeur, 'supérieure à' if strict else 'au moins égale à', mini,
            '' if maxi == math.inf else ' et au plus %g' % maxi))
    return float(valeur)


def _nusselt(gr, nombre):
    """Nusselt (Prandtl) ou Sherwood (Schmidt), face chaude vers le haut ; 0,15 Ra^1/3 confirmé par l'Example 14-14."""
    ra = gr * nombre
    if not 1e4 <= ra <= 1e11:
        raise OpenTankLossError('Rayleigh = %.3g hors du domaine 1e4 à 1e11 de la convection naturelle' % ra)
    return nu_plaque_horizontale_haut(ra) if ra < 1e7 else 0.15 * ra ** (1 / 3)


class Object:
    INTERFACE = {
        'titre': "Pertes d'un bain chaud ouvert", 'entrees': [], 'sorties': [],
        'parametres': [
            {'k': 'T_bath_C', 'l': 'Température du bain', 'u': '°C', 'defaut': None},
            {'k': 'length', 'l': 'Longueur de la surface', 'u': 'm', 'defaut': None},
            {'k': 'width', 'l': 'Largeur de la surface', 'u': 'm', 'defaut': None},
            {'k': 'T_air_C', 'l': "Température de l'air", 'u': '°C', 'defaut': None},
            {'k': 'RH', 'l': "Humidité relative de l'air (0 à 1)", 'u': '', 'defaut': None},
            {'k': 'T_walls_C', 'l': "Température des parois (vide = celle de l'air)", 'u': '°C', 'defaut': None},
            {'k': 'air_velocity', 'l': "Vitesse d'air sur le bain (modèle vitesse d'air)", 'u': 'm/s', 'defaut': 0.0},
            {'k': 'emissivity', 'l': "Émissivité de l'eau", 'u': '', 'defaut': 0.95},
            {'k': 'P_Pa', 'l': 'Pression atmosphérique', 'u': 'Pa', 'defaut': 101325.0},
            {'k': 'T_makeup_C', 'l': "Température de l'eau d'appoint (vide = non comptée)", 'u': '°C', 'defaut': None},
            {'k': 'cover_evaporation_cut', 'l': "Couverture : évaporation évitée (0 à 1)", 'u': '', 'defaut': 0.0},
            {'k': 'cover_dry_cut', 'l': 'Couverture : convection et rayonnement évités (0 à 1)', 'u': '', 'defaut': 0.0},
            {'k': 'hours', 'l': 'Heures par an à cette température', 'u': 'h', 'defaut': None},
            {'k': 'heating_efficiency', 'l': 'Rendement ou COP du chauffage', 'u': '', 'defaut': 1.0},
            {'k': 'energy_price', 'l': "Prix de l'énergie (vide = non chiffré)", 'u': 'monnaie/kWh', 'defaut': None},
            {'k': 'investment', 'l': 'Investissement (vide = non chiffré)', 'u': 'monnaie', 'defaut': None}],
        'choix': [{'k': 'model', 'l': "Modèle d'évaporation", 'options': ['convection naturelle', "vitesse d'air"],
                   'defaut': 'convection naturelle'}],
        'resultats': [
            {'k': 'Q_total_W', 'l': 'Perte totale sans couverture', 'u': 'W'},
            {'k': 'Q_evaporation_W', 'l': 'Évaporation', 'u': 'W'},
            {'k': 'Q_convection_W', 'l': 'Convection', 'u': 'W'},
            {'k': 'Q_radiation_W', 'l': 'Rayonnement', 'u': 'W'},
            {'k': 'Q_makeup_W', 'l': "Chauffage de l'appoint", 'u': 'W'},
            {'k': 'q_W_m2', 'l': 'Perte par unité de surface', 'u': 'W/m²'},
            {'k': 'evaporation_kg_h', 'l': 'Eau évaporée', 'u': 'kg/h'},
            {'k': 'h_convection', 'l': 'Coefficient de convection', 'u': 'W/(m²·K)'},
            {'k': 'h_mass', 'l': 'Coefficient de transfert de masse', 'u': 'm/s'},
            {'k': 'Q_covered_W', 'l': 'Perte avec couverture', 'u': 'W'},
            {'k': 'savings_W', 'l': 'Puissance économisée', 'u': 'W'},
            {'k': 'savings_pct', 'l': 'Économie', 'u': '%'},
            {'k': 'water_saved_kg_h', 'l': 'Eau économisée', 'u': 'kg/h'},
            {'k': 'annual_energy', 'l': 'Énergie consommée sans couverture', 'u': 'kWh/an'},
            {'k': 'annual_savings', 'l': 'Énergie économisée', 'u': 'kWh/an'},
            {'k': 'annual_gain', 'l': 'Gain annuel', 'u': 'monnaie/an'},
            {'k': 'payback', 'l': 'Temps de retour simple', 'u': 'ans'},
            {'k': 'message', 'l': 'À retenir', 'u': ''}]}

    def __init__(self):
        self.Timestamp = None
        for p in self.INTERFACE['parametres'] + self.INTERFACE['choix']:
            setattr(self, p['k'], p['defaut'])
        self.df = []

    def _coefficients(self, Ts, Ta, P, pvs, pva, lc, latente):
        """(h convection, h masse, eau évaporée par m²) pour le modèle choisi."""
        film = (Ts + Ta) / 2
        k, cp, mu, rho = (PropsSI(x, 'T', film, 'P', P, 'Air') for x in 'LCVD')
        nu, alpha, D = mu / rho, k / rho / cp, diffusivite_vapeur(film, P)
        if self.model == 'convection naturelle':
            masse_vol = lambda T, pv: pv / (R_VAPEUR * T) + (P - pv) / (R_AIR * T)
            rs, ra = masse_vol(Ts, pvs), masse_vol(Ta, pva)
            if rs >= ra:
                raise OpenTankLossError("l'air au contact du bain est plus lourd que l'air ambiant : pas de convection "
                                        "naturelle vers le haut, prendre le modèle « vitesse d'air »")
            gr = G * (ra - rs) * lc ** 3 / ((rs + ra) / 2 * nu ** 2)
            h, hm = _nusselt(gr, nu / alpha) * k / lc, _nusselt(gr, nu / D) * D / lc
            return h, hm, hm * (pvs / (R_VAPEUR * Ts) - pva / (R_VAPEUR * Ta))
        V = _nombre("vitesse d'air", self.air_velocity, maxi=10.0, strict=False)
        par_pascal = 0.089 + 0.0782 * V                       # W/(m²·Pa), ASHRAE éq. 1
        hm = par_pascal * R_VAPEUR * film / latente
        return rho * cp * (alpha / D) ** (2 / 3) * hm, hm, par_pascal * (pvs - pva) / latente

    @vider_si_refus
    def calculate(self):
        clear_results(self)
        if self.model not in self.INTERFACE['choix'][0]['options']:
            raise OpenTankLossError("modèle %r inconnu : convection naturelle ou vitesse d'air" % (self.model,))
        Ts = 273.15 + _nombre('température du bain', self.T_bath_C, maxi=99.0)
        Ta = 273.15 + _nombre("température de l'air", self.T_air_C, mini=-40.0, maxi=60.0)
        Tp = Ta if self.T_walls_C is None else 273.15 + _nombre('température des parois', self.T_walls_C, mini=-60.0, maxi=100.0)
        L, w = _nombre('longueur', self.length, maxi=1000.0), _nombre('largeur', self.width, maxi=1000.0)
        P = _nombre('pression atmosphérique', self.P_Pa, mini=5e4, maxi=1.2e5)
        emissivite = _nombre('émissivité', self.emissivity, maxi=1.0)
        humidite = _nombre('humidité relative', self.RH, maxi=1.0, strict=False)
        pvs = PropsSI('P', 'T', Ts, 'Q', 1, 'Water')
        pva = humidite * Air_Pv_sat(Ta - 273.15)
        if pvs >= 0.98 * P:
            raise OpenTankLossError("le bain bout à cette pression : l'évaporation n'est plus une diffusion dans l'air")
        if pvs <= pva:
            raise OpenTankLossError("l'air est plus humide que la surface du bain : condensation, hors du modèle")
        latente = PropsSI('H', 'T', Ts, 'Q', 1, 'Water') - PropsSI('H', 'T', Ts, 'Q', 0, 'Water')
        surface = L * w
        self.h_convection, self.h_mass, flux = self._coefficients(Ts, Ta, P, pvs, pva, surface / (2 * (L + w)), latente)
        debit = flux * surface
        self.evaporation_kg_h = 3600 * debit
        self.Q_evaporation_W = debit * latente
        self.Q_convection_W = self.h_convection * surface * (Ts - Ta)
        self.Q_radiation_W = emissivite * SIGMA * surface * (Ts ** 4 - Tp ** 4)
        appoint = 0.0
        if self.T_makeup_C is not None:
            T_app = 273.15 + _nombre("température de l'appoint", self.T_makeup_C, maxi=99.0)
            appoint = debit * (PropsSI('H', 'T', Ts, 'Q', 0, 'Water') - PropsSI('H', 'T', T_app, 'Q', 0, 'Water'))
        self.Q_makeup_W = appoint
        humide, sec = self.Q_evaporation_W + appoint, self.Q_convection_W + self.Q_radiation_W
        self.Q_total_W = humide + sec
        if self.Q_total_W <= 0:
            raise OpenTankLossError("le bain reçoit plus de chaleur de l'air et des parois qu'il n'en perd : hors du modèle")
        self.q_W_m2 = self.Q_total_W / surface
        coupe_e = _nombre('évaporation évitée', self.cover_evaporation_cut, maxi=1.0, strict=False)
        coupe_s = _nombre('convection et rayonnement évités', self.cover_dry_cut, maxi=1.0, strict=False)
        self.savings_W = coupe_e * humide + coupe_s * sec
        self.Q_covered_W = self.Q_total_W - self.savings_W
        self.savings_pct = 100 * self.savings_W / self.Q_total_W
        self.water_saved_kg_h = coupe_e * self.evaporation_kg_h
        rendement = _nombre('rendement du chauffage', self.heating_efficiency, maxi=30.0)
        prix = None if self.energy_price is None else _nombre("prix de l'énergie", self.energy_price)
        invest = None if self.investment is None else _nombre('investissement', self.investment)
        if self.hours is not None:
            h_an = _nombre('heures par an', self.hours, maxi=8784) / rendement / 1000
            self.annual_energy, self.annual_savings = h_an * self.Q_total_W, h_an * self.savings_W
            if prix is not None:
                self.annual_gain = prix * self.annual_savings
                if invest is not None and self.annual_gain > 0:
                    self.payback = simple_payback(invest, self.annual_gain)
        messages = ['Évaporation : %.0f %% de la perte.' % (100 * self.Q_evaporation_W / self.Q_total_W)]
        if pvs > 0.3 * P:
            messages.append("Bain très chaud : l'évaporation réelle peut dépasser ce calcul.")
        if self.model == 'convection naturelle' and self.air_velocity:
            messages.append("Vitesse d'air ignorée par ce modèle : choisir « vitesse d'air ».")
        self.message = ' '.join(messages)
        self.df = build_df(self, {'%s (%s)' % (r['l'], r['u']) if r['u'] else r['l']: getattr(self, r['k'])
                                  for g in ('parametres', 'choix', 'resultats')
                                  for r in ({'u': '', **c} for c in self.INTERFACE[g])})
        return self.df
