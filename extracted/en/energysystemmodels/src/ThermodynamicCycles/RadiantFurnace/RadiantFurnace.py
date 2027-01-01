# -*- coding: utf-8 -*-
"""Foyer existant (four ou chaudière) : température des gaz en sortie et flux aux parois (COMPORTEMENT).

Un seul gaz, bien mélangé, à Tg ; parois refroidies à Tw ; réfractaire éventuel, qui réémet ce qu'il reçoit.

    apport      H = Q_combustible (PCI) + Q_préchauffage ;  T_ad = T0 + H/(F cp)
    bilan       H = F cp (Ts - T0) + Q_rayonné + Q_convecté + Q_pertes                                  VDI K5 éq. 24
    rayonné     sans réfractaire : flux gaz-paroi de ``FlueGasRadiation`` x A_refroidie                 VDI K3 éq. 18, K5 éq. 6
                avec réfractaire : GS sigma (Tg^4 - Tw^4), GS = At/[1/eps + 1/(Cs ew) - 1]                Mullinger éq. 6.18
    convecté    h A_refroidie (Tg - Tw) ;  pertes  U A_réfractaire (Tg - T0)                            K5 éq. 26 ; éq. 6.28
    sortie      bien mélangé : Ts = Tg ;  Hottel : T_ad - Tg = (3/4) (T_ad - Ts)                         K5 éq. 23c ; éq. 6.26

At = surface totale, Cs = part refroidie. Tg est l'unique inconnue ; ``residual`` est l'écart de bilan mesuré, rapporté à H.
cp est la valeur MOYENNE des fumées entre T0 et Ts, donnée par l'utilisateur. ``Outlet`` porte les fumées à Ts (mélange CoolProp
N2, O2, H2O, CO2), à relier par exemple à ``WasteHeatBoiler`` ; il reste vide si la composition n'est pas donnée.

SOURCES (``references()``) : VDI Heat Atlas 2010, ch. K5 § 3 ; Mullinger et Jenkins 2014, *Industrial and Process Furnaces*,
§ 6.2.1 (foyer bien mélangé de Hottel).

VALIDATION (test/Reference/test_radiant_furnace.py), calculé / publié
    VDI K5 § 3.2 p. 1010 et 1011, méthane 117 MW, foyer 5 x 5 x 15 m, parois 700 K, émissivité 0,291 et absorptivité 0,543
        données par la source : Ts 1 567 / 1 567 K ; rayonné 28,38 / 28,38 MW ; convecté 1,76 / 1,76 MW ; rendement 0,258 / 0,258.
    VDI K5 § 3.3 (a) p. 1011 et 1012, charbon, trois gaz gris : 1 625 / 1 625 K ; 28,2 / 28,2 MW ; 1,88 / 1,88 MW.
    Mullinger 2014, exemple 6.1 p. 222 à 226, four à ciment 4 x 60 m, surface d'échange GS 78,26 / 78,26 m2.
        Au gaz naturel (émissivité 0,35) : échangé, pertes comprises, 25,38 / 25,38 MW ; Tg 1 744 / 1 744 K ; pertes 3,96 / 3,96 MW ;
        utile 21,42 / 21,42 MW. Au charbon (émissivité 0,9) : flamme 2 695 / 2 695 K ; 28,37 / 28,11 MW (+0,9 %) ;
        Tg 1 735 / 1 732 K ; pertes 3,94 / 3,93 MW ; utile 24,44 / 24,18 MW.
    ÉCARTS DÉCLARÉS
    * Mullinger, charbon : Q' = 0,4767 imprimé donne 28,48 MW par la formule imprimée, pas 28,11 ; et le terme constant de
      l'équation vaut 0,0394, pas 0,0375 (Q' = 0,4750). Le cas au gaz naturel, sans ces erreurs, tombe juste.
    * Premier cas du VDI avec l'émissivité calculée par Leckner au lieu d'être donnée : 0,354 / 0,291, sortie 1 526 / 1 567 K
      et 31,3 / 28,4 MW rayonnés (+10 %) ; voir ``FlueGasRadiation``.

LIMITES : gaz et parois à température uniforme, sans profil de flux ; suie, cendres et coke non calculés (donner l'émissivité de
flamme : le VDI trouve +45 % de chaleur avec les particules de charbon). Avec réfractaire le gaz est gris (absorptivité =
émissivité). Sortie de Hottel : établie pour 0,02 < D' < 1 (éq. 6.27), refus au-delà. Dissociation négligée.
"""
from scipy.optimize import brentq

from ThermodynamicCycles.FluidPort.FluidPort import FluidPort, ThermoPropsSI
from ThermodynamicCycles.FlueGasRadiation import FlueGasRadiation as R
from ThermodynamicCycles.results_frame import build_df, vider_si_refus

GIVEN = 'émissivité donnée'
MIXED, HOTTEL = 'bien mélangé', 'Hottel (4/3)'
D_REDUCED = (0.02, 1.0)                 # domaine de d = 4/3, Mullinger p. 220
SIGMA = R.SIGMA


class RadiantFurnaceError(ValueError):
    """Donnée impossible, ou foyer hors du domaine du modèle."""


def exchange_area(A_cooled, A_refractory, eps_gas, eps_wall):
    """Surface d'échange totale gaz-paroi (m2) avec réfractaire rayonnant, Mullinger éq. 6.18."""
    A = A_cooled + A_refractory
    return A / (1 / eps_gas + A / (A_cooled * eps_wall) - 1)


def check_common(m):
    """Contrôle des données communes au foyer existant et au dimensionnement."""
    for k in ('Q_fuel_W', 'F_gas_kg_s', 'cp_gas', 'P_gas'):
        if not getattr(m, k) > 0:
            raise RadiantFurnaceError('%s > 0 exigé' % k)
    for k in ('h_conv', 'U_loss', 'y_O2'):
        if not getattr(m, k) >= 0:
            raise RadiantFurnaceError('%s >= 0 exigé' % k)
    if not 0 < m.eps_wall <= 1:
        raise RadiantFurnaceError('émissivité de paroi dans ]0 ; 1] exigée')
    if m.exit_model not in (MIXED, HOTTEL):
        raise RadiantFurnaceError('modèle de sortie inconnu : %r' % (m.exit_model,))
    if m.radiation == GIVEN:
        if m.eps_gas_given is None or not 0 < m.eps_gas_given < 1:
            raise RadiantFurnaceError('émissivité du gaz ou de la flamme dans ]0 ; 1[ exigée')
        if m.alpha_gas_given is not None and not 0 < m.alpha_gas_given < 1:
            raise RadiantFurnaceError('absorptivité du gaz dans ]0 ; 1[ exigée')
    elif m.radiation not in (R.LECKNER, R.GRAY):
        raise RadiantFurnaceError('méthode de rayonnement inconnue : %r' % (m.radiation,))
    elif m.y_CO2 is None or m.y_H2O is None:
        raise RadiantFurnaceError('y_CO2 et y_H2O exigés, ou « %s »' % GIVEN)
    if m.y_CO2 is not None and m.y_H2O is not None and m.y_CO2 + m.y_H2O + m.y_O2 > 1:
        raise RadiantFurnaceError('CO2 + H2O + O2 au-dessus de 1')
    m._T0, m._Tw = m.T_ref_degC + 273.15, m.T_wall_degC + 273.15
    m._H, m._C = m.Q_fuel_W + m.Q_preheat_W, m.F_gas_kg_s * m.cp_gas
    m._Tad = m._T0 + m._H / m._C
    m._d = 4.0 / 3.0 if m.exit_model == HOTTEL else 1.0
    if m._Tad <= max(m._Tw, m._T0):
        raise RadiantFurnaceError('flamme à %.0f °C, pas plus chaude que la paroi' % (m._Tad - 273.15))


def heat_rates(m, Tg, A_cooled, A_refractory, L):
    """(rayonné, convecté, pertes, émissivité, absorptivité) pour des gaz à Tg (K)."""
    p, Tw = m.P_gas / 1e5, m._Tw
    if m.radiation == GIVEN:
        eps, alpha = m.eps_gas_given, m.alpha_gas_given
        alpha = eps if alpha is None else alpha
    else:
        pc, pw = m.y_CO2 * p, m.y_H2O * p
        if m.radiation == R.GRAY:
            eps, alpha = R.emissivity_gray(pc + pw, L, Tg), R.emissivity_gray(pc + pw, L, Tw)
        else:
            eps, alpha = R.emissivity_leckner(pc, pw, L, Tg, p), R.absorptivity_leckner(pc, pw, L, Tg, Tw, p)
    if A_refractory > 0:
        alpha = eps                                    # gaz gris, hypothèse de l'éq. 6.17
        Q_rad = exchange_area(A_cooled, A_refractory, eps, m.eps_wall) * SIGMA * (Tg ** 4 - Tw ** 4)
    elif m.radiation == R.GRAY:
        Q_rad = A_cooled * R.flux_gray_gases(pc + pw, L, Tg, Tw, m.eps_wall)
    else:
        Q_rad = A_cooled * R.flux_real_gas(eps, alpha, Tg, Tw, m.eps_wall)
    return Q_rad, m.h_conv * A_cooled * (Tg - Tw), m.U_loss * A_refractory * (Tg - m._T0), eps, alpha


def check_solution(m, Tg, A_cooled, A_refractory, L, eps):
    """Domaine des relations, contrôlé à la solution (pas pendant l'itération)."""
    if A_refractory > 0 and m.radiation == GIVEN and m.alpha_gas_given is not None:
        raise RadiantFurnaceError('avec réfractaire le gaz est gris : laisser vide alpha_gas_given')
    if A_refractory > 0 and m.radiation == R.GRAY:
        raise RadiantFurnaceError('trois gaz gris avec réfractaire : non traité par la source ; Leckner ou émissivité donnée')
    if m.radiation != GIVEN:
        p = m.P_gas / 1e5
        R.check_domain(m.radiation, m.y_CO2 * p, m.y_H2O * p, L, p, {'température du gaz': Tg, 'température de paroi': m._Tw})
    if m.exit_model == HOTTEL:
        GS = exchange_area(A_cooled, A_refractory, eps, m.eps_wall)
        D = m._H / (SIGMA * GS * m._Tad ** 3 * (m._Tad - m._T0))
        if not D_REDUCED[0] < D < D_REDUCED[1]:
            raise RadiantFurnaceError("charge réduite D' = %.3g : sortie de Hottel établie de %g à %g ; utiliser « %s »"
                                      % ((D,) + D_REDUCED + (MIXED,)))


def publish(m, Tg, A_cooled, rates):
    """Résultats et port de sortie communs."""
    Q_rad, Q_conv, Q_loss, eps, alpha = rates
    Q = Q_rad + Q_conv + Q_loss
    T_out = m._Tad - Q / m._C
    m.T_gas_degC, m.T_out_degC, m.T_adiabatic_degC = Tg - 273.15, T_out - 273.15, m._Tad - 273.15
    m.Q_rad_W, m.Q_conv_W, m.Q_loss_W = Q_rad, Q_conv, Q_loss
    m.Q_walls_W = Q_rad + Q_conv
    m.q_wall = m.Q_walls_W / A_cooled
    m.efficiency = m.Q_walls_W / m._H
    m.eps_gas, m.alpha_gas = eps, alpha
    m.residual = abs(m._d * m._C * (m._Tad - Tg) - Q) / m._H
    if m.y_CO2 is not None and m.y_H2O is not None:
        y = {'Nitrogen': 1 - m.y_CO2 - m.y_H2O - m.y_O2, 'Oxygen': m.y_O2, 'Water': m.y_H2O, 'CarbonDioxide': m.y_CO2}
        fluid = 'HEOS::' + '&'.join('%s[%.10g]' % (n, x) for n, x in y.items() if x > 1e-12)
        out = m.Outlet
        out.fluid = fluid
        out.h, out.F, out.P = ThermoPropsSI('H', 'P', m.P_gas, 'T', T_out, fluid), m.F_gas_kg_s, m.P_gas


def results_table(m, extra=()):
    return build_df(m, {
        **dict(extra), 'Fumées en sortie (°C)': m.T_out_degC, 'Gaz rayonnant (°C)': m.T_gas_degC,
        'Flamme adiabatique (°C)': m.T_adiabatic_degC, 'Reçu par les parois refroidies (kW)': m.Q_walls_W / 1e3,
        'Flux moyen (kW/m2)': m.q_wall / 1e3, 'Pertes du réfractaire (kW)': m.Q_loss_W / 1e3,
        'Rendement du foyer (%)': 100 * m.efficiency, 'Émissivité du gaz (-)': m.eps_gas, 'Résidu (-)': m.residual})


class FurnaceModel:
    """Construction commune : attributs de l'INTERFACE et port de sortie."""

    def __init__(self):
        self.Timestamp = None
        for c in self.INTERFACE['parametres'] + self.INTERFACE['choix']:
            setattr(self, c['k'], c['defaut'])
        for r in self.INTERFACE['resultats']:
            setattr(self, r['k'], None)
        self.Outlet = FluidPort()
        self.df = []


class Object(FurnaceModel):
    # Interface déclarée (energysystemmodels.interface) : purement descriptive, sans effet sur le calcul.
    INTERFACE = {
        'titre': 'Foyer de four ou de chaudière (existant)', 'entrees': [], 'sorties': ['Outlet'],
        'parametres': [
            {'k': 'Q_fuel_W', 'l': 'Chaleur libérée par le combustible (PCI)', 'u': 'W', 'defaut': None},
            {'k': 'Q_preheat_W', 'l': "Chaleur sensible de l'air et du combustible", 'u': 'W', 'defaut': 0.0},
            {'k': 'F_gas_kg_s', 'l': 'Débit de fumées', 'u': 'kg/s', 'defaut': None},
            {'k': 'cp_gas', 'l': 'Chaleur massique moyenne des fumées', 'u': 'J/(kg.K)', 'defaut': None},
            {'k': 'T_ref_degC', 'l': 'Ambiance et référence', 'u': '°C', 'defaut': 25.0},
            {'k': 'A_cooled', 'l': 'Surface refroidie (charge, tubes)', 'u': 'm2', 'defaut': None},
            {'k': 'A_refractory', 'l': 'Surface réfractaire', 'u': 'm2', 'defaut': 0.0},
            {'k': 'T_wall_degC', 'l': 'Température de la surface refroidie', 'u': '°C', 'defaut': None},
            {'k': 'eps_wall', 'l': 'Émissivité de la surface refroidie', 'u': '-', 'defaut': None},
            {'k': 'h_conv', 'l': 'Convection vers la surface refroidie', 'u': 'W/(m2.K)', 'defaut': 0.0},
            {'k': 'U_loss', 'l': 'Déperdition du réfractaire', 'u': 'W/(m2.K)', 'defaut': 0.0},
            {'k': 'L_beam', 'l': 'Longueur moyenne de faisceau', 'u': 'm', 'defaut': None},
            {'k': 'y_CO2', 'l': 'CO2 des fumées humides', 'u': 'mol/mol', 'defaut': None},
            {'k': 'y_H2O', 'l': 'H2O des fumées humides', 'u': 'mol/mol', 'defaut': None},
            {'k': 'y_O2', 'l': 'O2 des fumées humides', 'u': 'mol/mol', 'defaut': 0.0},
            {'k': 'P_gas', 'l': 'Pression du foyer', 'u': 'Pa', 'defaut': 101325.0},
            {'k': 'eps_gas_given', 'l': 'Émissivité du gaz ou de la flamme, si donnée', 'u': '-', 'defaut': None},
            {'k': 'alpha_gas_given', 'l': 'Absorptivité, si donnée (vide : gaz gris)', 'u': '-', 'defaut': None},
        ],
        'choix': [
            {'k': 'radiation', 'l': 'Émissivité du gaz', 'options': ['Leckner', 'trois gaz gris', 'émissivité donnée'],
             'defaut': 'Leckner'},
            {'k': 'exit_model', 'l': 'Température de sortie', 'options': ['bien mélangé', 'Hottel (4/3)'],
             'defaut': 'bien mélangé'},
        ],
        'resultats': [
            {'k': 'T_out_degC', 'l': 'Fumées en sortie de foyer', 'u': '°C'},
            {'k': 'T_gas_degC', 'l': 'Gaz rayonnant', 'u': '°C'},
            {'k': 'T_adiabatic_degC', 'l': 'Flamme adiabatique', 'u': '°C'},
            {'k': 'Q_walls_W', 'l': 'Reçu par la surface refroidie', 'u': 'W'},
            {'k': 'Q_rad_W', 'l': 'dont rayonné par le gaz', 'u': 'W'},
            {'k': 'Q_conv_W', 'l': 'dont convecté', 'u': 'W'},
            {'k': 'Q_loss_W', 'l': 'Pertes du réfractaire', 'u': 'W'},
            {'k': 'q_wall', 'l': 'Flux moyen sur la surface refroidie', 'u': 'W/m2'},
            {'k': 'efficiency', 'l': 'Rendement du foyer', 'u': '-'},
            {'k': 'eps_gas', 'l': 'Émissivité du gaz', 'u': '-'},
            {'k': 'alpha_gas', 'l': 'Absorptivité du gaz', 'u': '-'},
            {'k': 'residual', 'l': 'Résidu du bilan', 'u': '-'},
        ],
    }

    @vider_si_refus
    def calculate(self):
        check_common(self)
        A, Ar, L = self.A_cooled, self.A_refractory, self.L_beam
        if not (A > 0 and Ar >= 0):
            raise RadiantFurnaceError('surface refroidie > 0 et surface réfractaire >= 0 exigées')
        if self.radiation != GIVEN and (L is None or not L > 0):
            raise RadiantFurnaceError('longueur moyenne de faisceau > 0 exigée (3,6 V/A)')

        def balance(Tg):
            return self._d * self._C * (self._Tad - Tg) - sum(heat_rates(self, Tg, A, Ar, L)[:3])

        low = max(self._Tw, self._T0)
        if balance(low) <= 0:
            raise RadiantFurnaceError('pertes supérieures à la chaleur apportée : le gaz tomberait sous la paroi')
        Tg = brentq(balance, low, self._Tad, xtol=1e-9)
        rates = heat_rates(self, Tg, A, Ar, L)
        check_solution(self, Tg, A, Ar, L, rates[3])
        publish(self, Tg, A, rates)
        self.df = results_table(self)


def references():
    from ThermodynamicCycles.References import cite
    return [cite('vdi_heat_atlas_2010', chapter='K5', section='§ 3.1 à 3.3', page='1009 à 1012'),
            cite('mullinger_jenkins_2014', chapter=6, section='§ 6.2.1', page='218 à 226', note='éq. 6.17 à 6.34')
            ] + R.references()
