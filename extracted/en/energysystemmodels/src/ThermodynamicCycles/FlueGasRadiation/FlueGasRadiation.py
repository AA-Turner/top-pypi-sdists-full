# -*- coding: utf-8 -*-
"""Rayonnement des fumées : émissivité, absorptivité et flux net vers une paroi (COMPORTEMENT).

    Leckner     eps_i = eps0(pL, T) (eps/eps0)(pL, p, T) ; eps = eps_CO2 + eps_H2O - d_eps              éq. 3.36 à 3.41
                alpha = (Tg/Tw)^0,5 eps(pL Tw/Tg, p, Tw), même recouvrement                             éq. 3.42 et 3.43
    trois gaz   eps = somme ai(T) [1 - exp(-ki (pCO2 + pH2O) L)], ai = b0 + b1 T ; alpha = eps(Tw)      K5 éq. 1 et 5
    flux        q = ew/[1 - (1 - ew)(1 - alpha)] sigma (eps Tg^4 - alpha Tw^4)                          K3 éq. 18
                trois gaz : la même forme, gaz par gaz                                                  K5 éq. 6
    faisceau    L = 3,6 V/A, ou table par forme                                      K3 éq. 9 et Table 1 ; Baukal Table 3.4

T en K, pL en bar.cm (Leckner) ou bar.m (trois gaz). N2 et O2 ne rayonnent pas.

SOURCES (``references()``) : Baukal 2000, *Heat Transfer in Industrial Combustion*, § 3.3.2 (relations de Leckner 1972) ;
VDI Heat Atlas 2010, ch. K3 et K5 (trois gaz gris de Johnson et Beér).

VALIDATION (test/Reference/test_flue_gas_radiation.py), calculé / publié
    Cengel et Ghajar 2015, exemples 13-14 et 13-15 p. 807 à 809 (cylindre 5 x 5 m, 1 200 K, 2 atm, paroi 600 K), abaques
        de Hottel ; Leckner : eps 0,421 / 0,45 ; recouvrement 0,049 / 0,048 ; alpha 0,561 / 0,64 ; 5,36 / 5,69 MW (-6 %).
    Lienhard 2000, exemple 10.11 p. 525 (20 % CO2, 1 200 °C, paroi 300 °C, cylindre 0,4 m) ; Leckner : eps 0,093 / 0,098 ;
        24,0 / 25,1 kW/m2 (-4 %) ; alpha 0,119 / 0,168.
    VDI Heat Atlas 2010, K3 exemple 2 p. 987 (vapeur d'eau, 10 bar) : correction de pression 1,395 / 1,399.
    VDI Heat Atlas 2010, K5 Table 1 p. 1003, trois gaz gris : 0,149 et 0,335 / 0,149 et 0,335 (n° 1) ;
        0,119 et 0,255 / 0,120 et 0,257 (n° 3).
    VDI Heat Atlas 2010, K3 exemple 1 p. 986 (cube 1 m, 1 400 °C, paroi 600 °C) : trois gaz gris eps 0,113 / 0,108,
        alpha 0,214 / 0,22 et 242 / 238 kW (+2 %).
    ÉCARTS DÉCLARÉS
    * Même cube avec Leckner : eps 0,136 / 0,108 et 308 / 238 kW (+29 %). Au-dessus de 1 100 °C environ, Leckner dépasse
      les abaques de Hottel repris par le VDI. Les deux méthodes sont offertes, aucune n'est recalée.
    * Baukal, exemples 3.8 et 3.9 p. 102 à 105 : 0,406 / 0,412 et 0,468 / 0,512. L'exemple oublie pH2O dans PE (3,45 au lieu
      de 1,44), ne divise pas (pL)m par pL et lit 0,12 là où l'éq. 3.37 donne 0,142 pour CO2. Le VDI (K3 éq. 11, 12 et 17)
      confirme la forme programmée ici.

LIMITES : gaz isotherme et homogène, sans suie, cendres ni CO, CH4, SO2. Leckner : 100 à 2 200 °C et 0,1 à 500 bar.cm (étendue
des figures 3.11 et 3.12), 1 à 100 bar. Trois gaz : 1 bar, 700 à 1 800 K, pH2O/pCO2 de 0,46 à 2 (la source écrit 0,5 et
l'applique à 0,466). Hors domaine : refus.
"""
import math

from ThermodynamicCycles.results_frame import build_df, vider_si_refus

SIGMA = 5.670374419e-8          # W/(m2.K4)
#: Baukal Table 3.3 p. 101 : c[i][j], i = puissance de log10(pL), j = puissance de T/1000
C_LECKNER = {
    'H2O': ((-2.2118, -1.1987, 0.035596), (0.85667, 0.93048, -0.14391), (-0.10838, -0.17156, 0.045915)),
    'CO2': ((-3.9893, 2.7669, -2.1081, 0.39163), (1.2710, -1.1090, 1.0195, -0.21897),
            (-0.23678, 0.19731, -0.19544, 0.044644))}
#: VDI K5 Table 2 p. 1003 : (b0, b1 en 1/K, k en 1/(bar.m))
GRAY_GASES = ((0.130, 2.65e-4, 0.0), (0.595, -1.50e-4, 0.824), (0.275, -1.15e-4, 25.907))
#: VDI K3 Table 1 p. 981 (mêmes valeurs dans Baukal Table 3.4 p. 106) : L / dimension, rayonnement vers toute la surface
BEAM_FACTORS = {
    'sphère (diamètre)': 0.63, 'cylindre infini (diamètre)': 0.94, 'cylindre H = D (diamètre)': 0.60,
    'cylindre H = 2D (diamètre)': 0.73, 'cylindre H = D/2 (diamètre)': 0.45, 'cube (côté)': 0.60,
    'parallélépipède 1x1x4 (petit côté)': 0.81, 'lame plane (épaisseur)': 1.76}
LECKNER, GRAY = 'Leckner', 'trois gaz gris'
T_LECKNER, PL_LECKNER, P_LECKNER = (373.0, 2473.0), (0.1, 500.0), (1.0, 100.0)
T_GRAY, RATIO_GRAY, P_GRAY = (700.0, 1800.0), (0.46, 2.0), (0.95, 1.05)


class FlueGasRadiationError(ValueError):
    """Donnée impossible, ou hors du domaine de la relation choisie."""


def mean_beam_length(V, A):
    """Longueur moyenne de faisceau (m) d'un volume quelconque : 0,9 x 4V/A."""
    if not (V > 0 and A > 0):
        raise FlueGasRadiationError('volume et surface > 0 exigés')
    return 3.6 * V / A


def leckner_gas(gas, p_i, L, T, p):
    """(émissivité, émissivité à 1 bar et pression partielle nulle) d'un gaz ; pressions en bar, L en m."""
    x = 100.0 * p_i * L                                # bar.cm
    if x <= 0:
        return 0.0, 0.0
    t, lx = T / 1000.0, math.log10(x)
    eps0 = math.exp(sum(c * t ** j * lx ** i for i, row in enumerate(C_LECKNER[gas]) for j, c in enumerate(row)))
    if gas == 'H2O':
        PE, xm = p + 2.56 * p_i / math.sqrt(t), 13.2 * t * t
        # 1,888 : Baukal imprime 1,88, qui rompt la continuité à 750 K (2,136 pour 2,144)
        a = 2.144 if t < 0.75 else 1.888 - 2.053 * math.log10(t)
        b, c = 1.10 / t ** 1.4, 0.5
    else:
        PE, xm = p + 0.28 * p_i, 0.054 / t ** 2 if t < 0.7 else 0.225 * t * t
        a, b, c = 1 + 0.1 / t ** 1.45, 0.23, 1.47
    ratio = 1 - (a - 1) * (1 - PE) / (a + b - 1 + PE) * math.exp(-c * math.log10(xm / x) ** 2)
    return eps0 * ratio, eps0


def overlap(p_CO2, p_H2O, L):
    """Recouvrement des bandes de CO2 et H2O, éq. 3.40 ; nul sous 1 bar.cm (logarithme négatif)."""
    x = 100.0 * (p_CO2 + p_H2O) * L
    if x <= 1 or not (p_CO2 > 0 and p_H2O > 0):
        return 0.0
    z = p_H2O / (p_CO2 + p_H2O)
    return (z / (10.7 + 101 * z) - 0.0089 * z ** 10.4) * math.log10(x) ** 2.76


def emissivity_leckner(p_CO2, p_H2O, L, T, p=1.01325):
    return (leckner_gas('CO2', p_CO2, L, T, p)[0] + leckner_gas('H2O', p_H2O, L, T, p)[0]
            - overlap(p_CO2, p_H2O, L))


def absorptivity_leckner(p_CO2, p_H2O, L, Tg, Tw, p=1.01325):
    """Absorptivité du gaz à Tg pour le rayonnement d'une paroi à Tw."""
    Lw = L * Tw / Tg
    return (math.sqrt(Tg / Tw) * (leckner_gas('CO2', p_CO2, Lw, Tw, p)[0] + leckner_gas('H2O', p_H2O, Lw, Tw, p)[0])
            - overlap(p_CO2, p_H2O, Lw))


def emissivity_gray(p_sum, L, T):
    """Émissivité par trois gaz gris, p_sum = pCO2 + pH2O en bar."""
    return sum((b0 + b1 * T) * (1 - math.exp(-k * p_sum * L)) for b0, b1, k in GRAY_GASES)


def flux_real_gas(eps, alpha, Tg, Tw, eps_wall):
    """Flux net gaz -> paroi (W/m2), VDI K3 éq. 18."""
    return eps_wall / (1 - (1 - eps_wall) * (1 - alpha)) * SIGMA * (eps * Tg ** 4 - alpha * Tw ** 4)


def flux_gray_gases(p_sum, L, Tg, Tw, eps_wall):
    """Flux net gaz -> paroi (W/m2) par trois gaz gris, VDI K5 éq. 6."""
    q = 0.0
    for b0, b1, k in GRAY_GASES:
        e = 1 - math.exp(-k * p_sum * L)
        q += eps_wall * e / (1 - (1 - eps_wall) * (1 - e)) * ((b0 + b1 * Tg) * Tg ** 4 - (b0 + b1 * Tw) * Tw ** 4)
    return SIGMA * q


def check_domain(method, p_CO2, p_H2O, L, p, temperatures):
    """Refus hors du domaine de la relation ; temperatures : {nom: K}."""
    if not (p_CO2 >= 0 and p_H2O >= 0 and 0 < p_CO2 + p_H2O <= p * (1 + 1e-9)):
        raise FlueGasRadiationError('CO2 et H2O : fractions >= 0, somme dans ]0 ; 1] exigées')
    if not L > 0:
        raise FlueGasRadiationError('longueur de faisceau > 0 exigée')
    if method == LECKNER:
        T_range, p_range = T_LECKNER, P_LECKNER
        for name, pi in (('CO2', p_CO2), ('H2O', p_H2O)):
            if pi > 0 and not PL_LECKNER[0] <= 100 * pi * L <= PL_LECKNER[1]:
                raise FlueGasRadiationError('%s : pL = %.3g bar.cm, relation de Leckner tracée de %g à %g'
                                            % ((name, 100 * pi * L) + PL_LECKNER))
    elif method == GRAY:
        T_range, p_range = T_GRAY, P_GRAY
        if not (p_CO2 > 0 and RATIO_GRAY[0] <= p_H2O / p_CO2 <= RATIO_GRAY[1]):
            raise FlueGasRadiationError('trois gaz gris : pH2O/pCO2 de %g à %g exigé ; utiliser Leckner' % RATIO_GRAY)
    else:
        raise FlueGasRadiationError('méthode inconnue : %r' % (method,))
    if not p_range[0] <= p <= p_range[1]:
        raise FlueGasRadiationError('%s : pression de %g à %g bar exigée (reçu %.3g)' % ((method,) + p_range + (p,)))
    for name, T in temperatures.items():
        if not T_range[0] <= T <= T_range[1]:
            raise FlueGasRadiationError('%s : %s de %.0f à %.0f K exigée (reçu %.0f K)' % ((method, name) + T_range + (T,)))


class Object:
    # Interface déclarée (energysystemmodels.interface) : purement descriptive, sans effet sur le calcul.
    INTERFACE = {
        'titre': 'Rayonnement des fumées (CO2, H2O) vers une paroi', 'entrees': [], 'sorties': [],
        'parametres': [
            {'k': 'y_CO2', 'l': 'CO2 des fumées humides', 'u': 'mol/mol', 'defaut': None},
            {'k': 'y_H2O', 'l': 'H2O des fumées humides', 'u': 'mol/mol', 'defaut': None},
            {'k': 'P_gas', 'l': 'Pression absolue', 'u': 'Pa', 'defaut': 101325.0},
            {'k': 'T_gas_degC', 'l': 'Température des fumées', 'u': '°C', 'defaut': None},
            {'k': 'T_wall_degC', 'l': 'Température de la paroi', 'u': '°C', 'defaut': None},
            {'k': 'eps_wall', 'l': 'Émissivité de la paroi', 'u': '-', 'defaut': None},
            {'k': 'dimension', 'l': 'Dimension de la forme choisie', 'u': 'm', 'defaut': None},
            {'k': 'V_gas', 'l': 'Volume de gaz (forme quelconque)', 'u': 'm3', 'defaut': None},
            {'k': 'A_wall', 'l': 'Surface de paroi (vide : flux seul)', 'u': 'm2', 'defaut': None},
        ],
        'choix': [
            {'k': 'method', 'l': 'Émissivité du gaz', 'options': ['Leckner', 'trois gaz gris'], 'defaut': 'Leckner'},
            {'k': 'shape', 'l': 'Forme du volume de gaz', 'defaut': 'quelconque (3,6 V/A)',
             'options': ['quelconque (3,6 V/A)', 'longueur de faisceau donnée', 'sphère (diamètre)',
                         'cylindre infini (diamètre)', 'cylindre H = D (diamètre)', 'cylindre H = 2D (diamètre)',
                         'cylindre H = D/2 (diamètre)', 'cube (côté)', 'parallélépipède 1x1x4 (petit côté)',
                         'lame plane (épaisseur)']},
        ],
        'resultats': [
            {'k': 'L_beam', 'l': 'Longueur moyenne de faisceau', 'u': 'm'},
            {'k': 'eps_gas', 'l': 'Émissivité du gaz', 'u': '-'},
            {'k': 'alpha_gas', 'l': 'Absorptivité du gaz', 'u': '-'},
            {'k': 'q_net', 'l': 'Flux net vers la paroi', 'u': 'W/m2'},
            {'k': 'h_rad', 'l': "Coefficient d'échange équivalent", 'u': 'W/(m2.K)'},
            {'k': 'Q_net', 'l': 'Puissance rayonnée nette', 'u': 'W'},
        ],
    }

    def __init__(self):
        self.Timestamp = None
        for c in self.INTERFACE['parametres'] + self.INTERFACE['choix']:
            setattr(self, c['k'], c['defaut'])
        for r in self.INTERFACE['resultats']:
            setattr(self, r['k'], None)
        self.df = []

    def _beam(self):
        if self.shape == 'quelconque (3,6 V/A)':
            if self.V_gas is None or self.A_wall is None:
                raise FlueGasRadiationError('forme quelconque : V_gas et A_wall exigés')
            return mean_beam_length(self.V_gas, self.A_wall)
        if self.dimension is None or not self.dimension > 0:
            raise FlueGasRadiationError('dimension > 0 exigée pour la forme « %s »' % self.shape)
        if self.shape == 'longueur de faisceau donnée':
            return self.dimension
        if self.shape not in BEAM_FACTORS:
            raise FlueGasRadiationError('forme inconnue : %r' % (self.shape,))
        return BEAM_FACTORS[self.shape] * self.dimension

    @vider_si_refus
    def calculate(self):
        if not 0 < self.eps_wall <= 1:
            raise FlueGasRadiationError('émissivité de paroi dans ]0 ; 1] exigée')
        if self.A_wall is not None and not self.A_wall > 0:
            raise FlueGasRadiationError('surface de paroi > 0 exigée')
        L = self._beam()
        Tg, Tw, p = self.T_gas_degC + 273.15, self.T_wall_degC + 273.15, self.P_gas / 1e5
        pc, pw = self.y_CO2 * p, self.y_H2O * p
        check_domain(self.method, pc, pw, L, p, {'température du gaz': Tg, 'température de paroi': Tw})
        if self.method == LECKNER:
            eps, alpha = emissivity_leckner(pc, pw, L, Tg, p), absorptivity_leckner(pc, pw, L, Tg, Tw, p)
            q = flux_real_gas(eps, alpha, Tg, Tw, self.eps_wall)
        else:
            eps, alpha = emissivity_gray(pc + pw, L, Tg), emissivity_gray(pc + pw, L, Tw)
            q = flux_gray_gases(pc + pw, L, Tg, Tw, self.eps_wall)
        self.L_beam, self.eps_gas, self.alpha_gas, self.q_net = L, eps, alpha, q
        self.h_rad = q / (Tg - Tw) if Tg != Tw else None
        Q_net = None if self.A_wall is None else q * self.A_wall
        self.Q_net = Q_net
        self.df = build_df(self, {
            'Longueur de faisceau (m)': L, 'Émissivité du gaz (-)': eps, 'Absorptivité du gaz (-)': alpha,
            'Flux net (kW/m2)': q / 1e3, 'Puissance (kW)': None if Q_net is None else Q_net / 1e3})


def references():
    from ThermodynamicCycles.References import cite
    return [cite('baukal_2000', chapter=3, section='3.3.2', table='3.3', page='100 à 106 du fichier', note='Leckner 1972'),
            cite('vdi_heat_atlas_2010', chapter='K3', section='éq. 9 et 18', table='1', page='981 à 987'),
            cite('vdi_heat_atlas_2010', chapter='K5', section='éq. 1 à 6', table='2', page='1002 à 1004')]
