# -*- coding: utf-8 -*-
"""Four industriel à combustible (COMPORTEMENT) : rendements direct et indirect d'après des mesures.

    direct    eta = m_charge cp (Tc - T0) / (m_c PCS)
    indirect  eta = 1 - pertes / (m_c PCS), pertes :
      fumées        m_f cp_f (Tf - Ta),  m_f = 1 + A0 (1 + e),  e = O2 / (21 - O2)
      eau           (M + 9 H2) [L + cp_v (Tf - Ta)]     humidité du combustible, eau de l'hydrogène
      ouvertures    F eps sigma (T_four^4 - Ta^4) A
      parois        somme S A,  S imposé ou S = [10 + (Ts - Ta)/20] (Ts - Ta) kcal/(h.m2)

L'écart entre les deux rendements (``ecart_bilan``) mesure les pertes non comptées et les erreurs
de mesure. Tf se prend APRÈS le récupérateur : l'air préchauffé recycle sa chaleur dans le four.

OPTIONS, sans effet tant qu'elles ne sont pas renseignées
    T_air_degC        air préchauffé : apport A0 (1 + e) [h_air(T_air) - h_air(Ta)] / PCS ajouté au rendement indirect. Tf se
                      prend alors AVANT le récupérateur (sortie du four), sinon la chaleur de l'air serait comptée deux fois.
    dH_charge_J_kg    chaleur de fusion ou de réaction de la charge, ajoutée à m cp (Tc - T0) ; > 0 si elle est absorbée.
    relation_parois   'convection et rayonnement' : S = h (Ts - Ta) + eps sigma (Ts^4 - Ta^4), sans limite à 200 °C ; h par
                      Churchill et Chu, paroi verticale ou cylindre horizontal, air à la température de film.

SOURCES : Bureau of Energy Efficiency, Energy Efficiency in Thermal Utilities, ch. 4,
p. 99 à 104 ; parois : ch. 5, § 5.5 p. 127 ; Çengel et Ghajar 2015, Table 9-1 p. 542 (éq. 9-21 et 9-25) ;
Trinks et al. 2004, Industrial Furnaces, § 5.9 (chaleur disponible avec air préchauffé).

HYPOTHÈSES ET LIMITES
* Régime permanent, base PCS. Calamine, supports et stockage dans la maçonnerie non comptés ; imbrûlés
  non comptés (« unaccounted loss » de la source).
* cp des fumées de la source, 0,24 kcal/(kg.K), quelle que soit la température.
* La source compte deux fois le sensible de la vapeur d'eau (dans m_f et dans cp_v) : repris tel quel.
* La formule de paroi du BEE vaut jusqu'à 200 °C de surface. Les deux relations de paroi sont sans vent.

VALIDATION (test/Reference/test_bee_four_rechauffage.py) : calculé / publié
    Four de réchauffage 6 t/h à 1340 °C, fioul 368 kg/h, p. 99 à 104, en % du PCS :
        fumées 57,37 / 57,29 ; humidité 1,36 / 1,36 ; eau de l'hydrogène 9,13 / 9,13 ;
        parois (flux de la Fig. 4.26) 2,64 / 2,64 ; ouvertures 5,09 / 5,56 ;
        rendement direct 25,43 / 25,43 ; indirect 24,42 / 24,02.
    ÉCART DÉCLARÉ, ouvertures (-8,5 %) : la source lit 36 kcal/(cm2.h) sur un abaque, le corps noir en
        émet 33,0 à 1340 °C (Stefan-Boltzmann). Avec 36, on retrouve 5,56.
    Formule de paroi, p. 127 et 128 : 2501 / 2500 et 480 / 480 kcal/(h.m2). Elle donne 1156 et 480 là où
        l'exemple du four lit 1252 et 740 sur la Fig. 4.26 (-8 et -35 %) : préférer un flux mesuré.
VALIDATION des options (test/Reference/test_four_options.py) : calculé / publié
    Paroi à 232 °C : Bergman et al. 2011, exemple 9.2 p. 606 et 607 (plaque verticale 0,71 x 1,02 m, air à 23 °C) :
        convection 1062 / 1060 W ; rayonnement 2358 / 2355 W.
    Air préchauffé : Trinks 2004, exemple 5.1 p. 201 et 202 (gaz naturel, fumées 2060 °F, air 400 °F, 5 % d'excès) : chaleur
        disponible 49,4 / 49 % du PCS ; combustible 85,6 / 86,3 MBtu/h. Sans préchauffage, exemple 7.1 p. 316 et 317 (2200 °F,
        10 % d'excès) : 38,1 / 37 % ; 10,3 / 10,6 MBtu/h. Gaz pris comme du méthane, la source ne donne pas la composition.
    Réaction de la charge : Mullinger 2014, exemple 6.1 p. 225, clinker de 750 à 1450 °C : 1,727 / 1,727 MJ/kg et
        24,18 / 24,18 MW pour 14,00 kg/s.
    À 170 °C, paroi verticale de 2 m et émissivité 0,9, air à 25 °C : la nouvelle relation donne 2464 W/m2, la formule du BEE 2908.
"""
from ThermodynamicCycles.results_frame import build_df, vider_si_refus

KCAL = 4186.8                   # J, calorie internationale
SIGMA = 5.670374419e-8          # W/(m2.K4)
#: valeurs de l'exemple de la source, p. 100 à 101, en J/kg et J/(kg.K)
CP_FUMEES, LATENT_EAU, CP_VAPEUR = 0.24 * KCAL, 584 * KCAL, 0.45 * KCAL
T_PAROI_MAX = 200.0
PAROI_BEE, PAROI_CONV_RAY = 'BEE (200 °C au plus)', 'convection et rayonnement'
VERTICALE, CYLINDRE = 'paroi verticale', 'cylindre horizontal'
#: données facultatives : vides, elles ne changent rien au bilan
FACULTATIFS = ('F_combustible_kg_s', 'T_air_degC', 'emissivite_paroi', 'dimension_paroi_m')


class FurnaceBalanceError(ValueError):
    """Donnée impossible, ou bilan de four sans solution."""


def exces_air(O2_pct):
    """Excès d'air (fraction) d'après l'oxygène des fumées, p. 100."""
    if not 0 <= O2_pct < 21:
        raise FurnaceBalanceError('O2 entre 0 et 21 %% exigé (reçu %r)' % (O2_pct,))
    return O2_pct / (21.0 - O2_pct)


def flux_paroi(Ts, Ta):
    """Perte d'une paroi (W/m2), relation simplifiée du § 5.5 p. 127."""
    if not Ta <= Ts <= T_PAROI_MAX:
        raise FurnaceBalanceError('paroi entre ambiance et %.0f °C exigée (reçu %r)' % (T_PAROI_MAX, Ts))
    return (10 + (Ts - Ta) / 20) * (Ts - Ta) * KCAL / 3600


def flux_paroi_convection_rayonnement(Ts, Ta, emissivite, dimension, forme=VERTICALE):
    """(convection, rayonnement) d'une paroi (W/m2) ; dimension : hauteur ou diamètre (m)."""
    from CoolProp.CoolProp import PropsSI
    from HeatTransfer.PipeInsulationAnalysis import nusselt_cylindre_horizontal
    from HeatTransfer.PlateHeatTransfer import nu_plaque_verticale
    if emissivite is None or dimension is None or not (0 < emissivite <= 1 and dimension > 0):
        raise FurnaceBalanceError("émissivité de paroi dans ]0 ; 1] et hauteur ou diamètre > 0 exigés")
    if not Ts >= Ta:
        raise FurnaceBalanceError("paroi au moins à la température d'ambiance exigée (reçu %r)" % Ts)
    if forme not in (VERTICALE, CYLINDRE):
        raise FurnaceBalanceError('forme de paroi inconnue : %r' % (forme,))
    T, Ts, Ta = (Ts + Ta) / 2 + 273.15, Ts + 273.15, Ta + 273.15
    rho, cp, mu, k = (PropsSI(p, 'T', T, 'P', 101325.0, 'Air') for p in 'DCVL')
    Ra = 9.81 / T * (Ts - Ta) * dimension ** 3 * rho ** 2 * cp / (mu * k)
    if forme == CYLINDRE and Ra > 1e12:
        raise FurnaceBalanceError('cylindre : Ra = %.2g, relation établie jusqu\'à 1e12' % Ra)
    Nu = (nu_plaque_verticale if forme == VERTICALE else nusselt_cylindre_horizontal)(Ra, mu * cp / k)
    return Nu * k / dimension * (Ts - Ta), emissivite * SIGMA * (Ts ** 4 - Ta ** 4)


def apport_air_par_kg(O2_pct, T_air, Ta, air_theorique):
    """Chaleur sensible de l'air préchauffé, J par kg de combustible."""
    from CoolProp.CoolProp import PropsSI
    if not T_air >= Ta:
        raise FurnaceBalanceError("air de combustion au moins à la température d'ambiance exigé (reçu %r)" % T_air)
    dh = (PropsSI('H', 'T', T_air + 273.15, 'P', 101325.0, 'Air') - PropsSI('H', 'T', Ta + 273.15, 'P', 101325.0, 'Air'))
    return air_theorique * (1 + exces_air(O2_pct)) * dh


def pertes_par_kg(O2_pct, Tf, Ta, air_theorique, H2, humidite):
    """(fumées, humidité du combustible, eau de l'hydrogène) en J par kg de combustible."""
    if not Tf > Ta:
        raise FurnaceBalanceError("fumées plus chaudes que l'ambiance exigées")
    if not (air_theorique > 0 and H2 >= 0 and humidite >= 0):
        raise FurnaceBalanceError('air théorique > 0, H2 et humidité >= 0 exigés')
    m = 1 + air_theorique * (1 + exces_air(O2_pct))
    eau = LATENT_EAU + CP_VAPEUR * (Tf - Ta)
    return m * CP_FUMEES * (Tf - Ta), humidite * eau, 9 * H2 * eau


def perte_ouvertures(T_four, Ta, ouvertures, emissivite):
    """Rayonnement (W) d'une liste d'ouvertures (aire m2, facteur de forme lu sur la Fig. 4.13)."""
    q = emissivite * SIGMA * ((T_four + 273.15) ** 4 - (Ta + 273.15) ** 4)
    total = 0.0
    for aire, facteur in ouvertures:
        if not (aire >= 0 and 0 < facteur <= 1):
            raise FurnaceBalanceError('ouverture : aire >= 0 et facteur dans ]0 ; 1] exigés')
        total += q * aire * facteur
    return total


def perte_parois(parois, Ta):
    """Perte (W) d'une liste de parois (aire m2, T de surface °C, flux W/m2 ou None = formule)."""
    return sum(a * (flux_paroi(T, Ta) if flux is None else flux) for a, T, flux in parois)


class FurnaceData:
    """Données communes et pertes ; base de ``Object`` et du dimensionnement."""

    def __init__(self):
        self.Timestamp = None
        for p in type(self).INTERFACE['parametres']:
            setattr(self, p['k'], list(p['defaut']) if isinstance(p['defaut'], list) else p['defaut'])
        for c in type(self).INTERFACE['choix']:
            setattr(self, c['k'], c['defaut'])
        self.df = []

    def _communs(self):
        for p in type(self).INTERFACE['parametres']:
            if getattr(self, p['k']) is None and p['k'] not in FACULTATIFS:
                raise FurnaceBalanceError('%s non renseigné' % p['k'])
        if not (self.F_charge_kg_s > 0 and self.cp_charge > 0 and self.PCS_J_kg > 0 and 0 < self.emissivite <= 1):
            raise FurnaceBalanceError('débit, cp, PCS > 0 et émissivité dans ]0 ; 1] exigés')
        if not (self.T_charge_sortie_degC > self.T_charge_entree_degC
                or (self.dH_charge_J_kg > 0 and self.T_charge_sortie_degC == self.T_charge_entree_degC)):
            raise FurnaceBalanceError('la charge doit se réchauffer')
        self.Q_utile_W = (self.F_charge_kg_s * self.cp_charge
                          * (self.T_charge_sortie_degC - self.T_charge_entree_degC))
        if self.dH_charge_J_kg:
            self.Q_utile_W += self.F_charge_kg_s * self.dH_charge_J_kg
            if not self.Q_utile_W > 0:
                raise FurnaceBalanceError('réaction plus exothermique que le chauffage de la charge : bilan non traité')
        self._air_par_kg = (0.0 if self.T_air_degC is None else
                            apport_air_par_kg(self.O2_pct, self.T_air_degC, self.T_amb_degC, self.air_theorique))
        self._par_kg = pertes_par_kg(self.O2_pct, self.T_fumees_degC, self.T_amb_degC, self.air_theorique,
                                     self.H2, self.humidite)
        self.Q_ouvertures_W = perte_ouvertures(self.T_four_degC, self.T_amb_degC, self.ouvertures, self.emissivite)
        if self.relation_parois == PAROI_BEE:
            self.Q_parois_W = perte_parois(self.parois, self.T_amb_degC)
        elif self.relation_parois == PAROI_CONV_RAY:
            self.Q_parois_W = sum(a * (sum(flux_paroi_convection_rayonnement(
                T, self.T_amb_degC, self.emissivite_paroi, self.dimension_paroi_m, self.forme_parois))
                if flux is None else flux) for a, T, flux in self.parois)
        else:
            raise FurnaceBalanceError('relation de paroi inconnue : %r' % (self.relation_parois,))


class Object(FurnaceData):
    # Interface déclarée (energysystemmodels.interface) : purement descriptive, sans effet sur le calcul.
    INTERFACE = {
        'titre': 'Four industriel (bilan)', 'entrees': [], 'sorties': [],
        'parametres': [
            {'k': 'F_combustible_kg_s', 'l': 'Débit de combustible mesuré', 'u': 'kg/s', 'defaut': None},
            {'k': 'F_charge_kg_s', 'l': 'Débit de charge', 'u': 'kg/s', 'defaut': None},
            {'k': 'cp_charge', 'l': 'Chaleur massique moyenne de la charge', 'u': 'J/(kg.K)', 'defaut': None},
            {'k': 'T_charge_entree_degC', 'l': "Charge à l'entrée", 'u': '°C', 'defaut': None},
            {'k': 'T_charge_sortie_degC', 'l': 'Charge à la sortie', 'u': '°C', 'defaut': None},
            {'k': 'PCS_J_kg', 'l': 'Pouvoir calorifique supérieur', 'u': 'J/kg', 'defaut': None},
            {'k': 'air_theorique', 'l': "Air théorique par kg de combustible", 'u': 'kg/kg', 'defaut': None},
            {'k': 'H2', 'l': 'Hydrogène du combustible', 'u': 'kg/kg', 'defaut': None},
            {'k': 'humidite', 'l': 'Eau du combustible', 'u': 'kg/kg', 'defaut': 0.0},
            {'k': 'O2_pct', 'l': 'Oxygène des fumées', 'u': '%', 'defaut': None},
            {'k': 'T_fumees_degC', 'l': 'Fumées après récupérateur', 'u': '°C', 'defaut': None},
            {'k': 'T_four_degC', 'l': 'Température du four', 'u': '°C', 'defaut': None},
            {'k': 'T_amb_degC', 'l': 'Ambiance', 'u': '°C', 'defaut': 25.0},
            {'k': 'emissivite', 'l': 'Émissivité des ouvertures', 'u': '-', 'defaut': 0.8},
            {'k': 'ouvertures', 'l': 'Ouvertures : [(aire m2, facteur Fig. 4.13), ...]', 'u': '', 'defaut': []},
            {'k': 'parois', 'l': 'Parois : [(aire m2, T °C, flux W/m2 ou vide), ...]', 'u': '', 'defaut': []},
            {'k': 'T_air_degC', 'l': "Air de combustion préchauffé (vide : air ambiant)", 'u': '°C', 'defaut': None},
            {'k': 'dH_charge_J_kg', 'l': 'Fusion ou réaction de la charge (> 0 absorbée)', 'u': 'J/kg', 'defaut': 0.0},
            {'k': 'emissivite_paroi', 'l': 'Émissivité des parois (convection et rayonnement)', 'u': '-', 'defaut': None},
            {'k': 'dimension_paroi_m', 'l': 'Hauteur ou diamètre des parois', 'u': 'm', 'defaut': None},
        ],
        'choix': [
            {'k': 'relation_parois', 'l': 'Perte des parois sans flux donné', 'defaut': 'BEE (200 °C au plus)',
             'options': ['BEE (200 °C au plus)', 'convection et rayonnement']},
            {'k': 'forme_parois', 'l': 'Forme des parois (convection et rayonnement)', 'defaut': 'paroi verticale',
             'options': ['paroi verticale', 'cylindre horizontal']},
        ],
        'resultats': [
            {'k': 'rendement_direct', 'l': 'Rendement direct (PCS)', 'u': '-'},
            {'k': 'rendement_indirect', 'l': 'Rendement indirect (PCS)', 'u': '-'},
            {'k': 'ecart_bilan', 'l': 'Direct moins indirect', 'u': '-'},
            {'k': 'Q_utile_W', 'l': 'Chaleur reçue par la charge', 'u': 'W'},
            {'k': 'pertes', 'l': 'Pertes en fraction du PCS', 'u': '-'},
            {'k': 'apport_air', 'l': "Apport de l'air préchauffé, en fraction du PCS", 'u': '-'},
        ],
    }

    @vider_si_refus
    def calculate(self):
        self._communs()
        if self.F_combustible_kg_s is None or not self.F_combustible_kg_s > 0:
            raise FurnaceBalanceError('F_combustible_kg_s > 0 exigé ; pour le calculer : IndustrialFurnaceDesign')
        self.Q_combustible_W = Qc = self.F_combustible_kg_s * self.PCS_J_kg
        f, m, h = (x / self.PCS_J_kg for x in self._par_kg)
        self.pertes = {'fumees': f, 'humidite': m, 'eau_hydrogene': h,
                       'ouvertures': self.Q_ouvertures_W / Qc, 'parois': self.Q_parois_W / Qc}
        self.rendement_direct = self.Q_utile_W / Qc
        self.apport_air = self._air_par_kg / self.PCS_J_kg
        self.rendement_indirect = 1 - sum(self.pertes.values()) + self.apport_air
        if self.rendement_indirect <= 0:
            raise FurnaceBalanceError('pertes supérieures au combustible brûlé : vérifier les mesures')
        self.ecart_bilan = self.rendement_direct - self.rendement_indirect
        self.df = build_df(self, {
            'Combustible (W PCS)': Qc, 'Utile (W)': self.Q_utile_W,
            **{'Perte %s (%%)' % n: 100 * v for n, v in self.pertes.items()},
            **({} if self.T_air_degC is None else {'Apport air préchauffé (%)': 100 * self.apport_air}),
            'Rendement direct (%)': 100 * self.rendement_direct,
            'Rendement indirect (%)': 100 * self.rendement_indirect})


def references():
    from ThermodynamicCycles.References import cite
    return [cite('bee_thermal_utilities_2016', chapter=4, page='99 à 104', note='four de réchauffage'),
            cite('bee_thermal_utilities_2016', chapter=5, section='5.5', page='127', note='perte de paroi')]


def references_options():
    """Sources des options : parois par convection et rayonnement, air préchauffé."""
    from ThermodynamicCycles.References import cite
    return [cite('cengel_2015', chapter=9, table='9-1', page='542', note='éq. 9-21 et 9-25'),
            cite('trinks_2004', chapter=5, section='5.9', page='201 et 202', note='air préchauffé')]
