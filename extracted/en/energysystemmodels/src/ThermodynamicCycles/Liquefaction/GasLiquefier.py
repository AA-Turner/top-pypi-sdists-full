# -*- coding: utf-8 -*-
"""Liquéfacteur de gaz, cycles de Linde-Hampson et de Claude (BILAN à consignes).

Le gaz d'appoint (``Inlet``) rejoint le gaz recyclé, est comprimé à ``P_high``, refroidi à contre-courant,
détendu dans une vanne puis séparé ; ``Outlet_liquid`` reçoit le liquide saturé. En régime permanent le débit
d'appoint est le débit de liquide : le débit comprimé vaut ``F_cycle = Inlet.F / y``.

    linde_hampson   un échangeur
    claude          deux échangeurs ; la fraction ``x_expander`` sort du premier à ``T_expander`` et se détend
                    dans une turbine jusqu'à la basse pression (variante Kapitza : sans troisième échangeur)

Fraction liquéfiée, bilan de la boîte froide (Venkatarathnam éq. 1.57, Kerry éq. 2.2 et 2.10) :

    y = [h(sortie gaz BP) - h2 + x (h3 - he)] / [h(sortie gaz BP) - hf]

``h(sortie gaz BP)`` vient du bout chaud : écart ``dT_warm`` (K), ou efficacité ``effectiveness`` =
(h1' - hg)/(h1 - hg) (Flynn, § 7.4.1). Le bout froid est un résultat ; un croisement de températures est refusé.

Travail par kg comprimé, puis ``w_liquid`` = w/y :
    isotherme  [T0 (s1 - s2) - (h1 - h2)] / eta_isothermal   (Kerry éq. 2.3 et 2.12)
    etagee     ``n_stages`` étages de même rapport, rendement ``eta_stage``, retour à T2 après chacun
moins le travail de la turbine si ``recover_work`` = 'oui'.
Minimum réversible : w_min = T0 (s1 - sf) - (h1 - hf) ; ``eta_exergy`` = w_min / w_liquid.

Composants assemblés : Compressor, Mixer, TwoStreamPinchBalanceHEX (profils), Turbine, Expansion_Valve, FlashTank.

SOURCES (``references()``) : Venkatarathnam 2008, § 1.11 à 1.15 ; Dincer et Kanoglu 2010, p. 231 ; Kerry 2007,
§ 2.5 et 2.6 ; Flynn 2005, ch. 6 § 7.

VALIDATION (test/Reference/test_vb146_liquefaction.py), calculé / publié
    Dincer et Kanoglu, tableaux 5.1 et 5.2, p. 231 (Linde idéal, 25 °C, 1 atm, 20 MPa ; 6 gaz) :
        y   air 0,0823/0,0823 ; N2 0,0755/0,0756 ; O2 0,107/0,107 ; Ar 0,122/0,122 ; CH4 0,199/0,199 ;
            F2 0,0765/0,0765
        w_liquid (kJ/kg)   air 5480/5481 ; N2 6203/6193 ; O2 3755/3755 ; Ar 2650/2650 ; CH4 3889/3889 ; F2 4457/4459
        eta_exergy (%)     air 13,4/13,4 ; N2 12,3/12,3 ; O2 16,8/16,8 ; Ar 17,8/17,8 ; CH4 27,8/27,8 ; F2 12,7/12,7
    Venkatarathnam, tableau 1.4 et fig. 1.45, p. 42 à 44 (Kapitza, N2, 40/1 bar, 300 K, x 0,795,
        turbine 184,2 K et 80 %) :
        y 0,1609 / 0,161 ; eta_exergy 48,1 / 48,0 % ; avant la vanne 96,8 / 97,4 K ; titre 0,215 / 0,213 ;
        gaz entre les échangeurs 135,0 / 133,5 K ; pertes : turbine 26,4 / 25,8 %, vanne 2,8 / 2,7 %,
        échangeurs 11,0 et 11,6 / 11,4 et 12,1 %.
    Flynn, Example 6.3, p. 394 (Linde, air, 80 °F, 1 à 200 atm) : y 8,16 / 8,2 % ; 5576 / 5536 kJ/kg liquéfié.
    Bilan seul (``liquid_fraction``) avec les enthalpies imprimées : Kerry, Claude N2, 0,2725 / 0,2725 et Linde
        0,0693 / 0,0693 ; Flynn, Example 6.5, Claude H2, 0,197 / 0,197.
  Écarts déclarés
    Kerry, Linde N2 : avec CoolProp, y 0,0746 et 6335 J/g pour 0,0693 et 6840 J/g (enthalpies lues sur diagramme).
    Venkatarathnam, fig. 1.28 p. 28 (Linde N2, 200 bar, efficacité 0,92) : eta_exergy 5,3 / 6,7 % ; efficacité 1
        (p. 35) : 12,3 / 13,5 %. Non expliqué ; nos valeurs idéales sont celles de Dincer et Kanoglu.
    Les cycles de Claude de Kerry et de Flynn (Ex. 6.5) sont REFUSÉS par la classe : les états imprimés font croiser
        les températures dans l'échangeur froid (18,6 K et 3,2 K) ; ces exemples ne posent que le bilan global.

LIMITES
    * Corps pur CoolProp ou pseudo-pur (Air). Pas de perte de charge ni d'entrée de chaleur.
    * Hydrogène : le travail de conversion ortho-para n'est pas compté.
    * Ni prérefroidissement, ni double pression, ni troisième échangeur du cycle de Claude.
    * Échangeurs à écart imposé : ``UA_warm`` et ``UA_cold`` sont des résultats, pas des données.
"""
import math

from CoolProp.CoolProp import PropsSI

from ThermodynamicCycles.Compressor import Compressor
from ThermodynamicCycles.Connect import Fluid_connect, hydraulic_network_scope
from ThermodynamicCycles.Expansion_Valve import Expansion_Valve
from ThermodynamicCycles.FlashTank import FlashTank
from ThermodynamicCycles.FluidPort.FluidPort import FluidPort
from ThermodynamicCycles.HEX import TwoStreamPinchBalanceHEX
from ThermodynamicCycles.Mixer import Mixer
from ThermodynamicCycles.Turbine import Turbine
from ThermodynamicCycles.results_frame import build_df, clear_results, vider_si_refus


MAX_STAGES = 50                 # borne de calcul, pas une limite physique


class LiquefactionError(ValueError):
    """Donnée impossible, ou cycle qui ne produit pas de liquide."""


def _positive(**values):
    for k, v in values.items():
        if v is None or not v > 0:
            raise LiquefactionError('%s : valeur > 0 exigée (reçu %r)' % (k, v))


def _fraction(**values):
    for k, v in values.items():
        if v is None or not 0 < v <= 1:
            raise LiquefactionError('%s : valeur de 0 (exclu) à 1 exigée (reçu %r)' % (k, v))


def minimum_work(fluid, T1, P1, T0=None):
    """Travail minimal réversible (J/kg) pour liquéfier le gaz (T1, P1) en liquide saturé à P1."""
    T0 = T1 if T0 is None else T0
    h1, s1 = (PropsSI(k, 'T', T1, 'P', P1, fluid) for k in 'HS')
    hf, sf = (PropsSI(k, 'P', P1, 'Q', 0, fluid) for k in 'HS')
    return T0 * (s1 - sf) - (h1 - hf)


def liquid_fraction(h_return, h2, hf, w_expander=0.0):
    """Fraction liquéfiée, bilan de la boîte froide ; ``w_expander`` = x (h3 - he), par kg comprimé.

    Bilan seul : il ne dit pas si les échangeurs peuvent réaliser le cycle."""
    return (h_return - h2 + w_expander) / (h_return - hf)


def _port(fluid, P, h, F):
    p = FluidPort()
    p.fluid, p.P, p.h, p.F = fluid, P, h, F
    return p


class Object:
    INTERFACE = {
        'titre': 'Liquéfacteur de gaz', 'entrees': ['Inlet'], 'sorties': ['Outlet_liquid'],
        'parametres': [
            {'k': 'P_high', 'l': 'Haute pression', 'u': 'Pa', 'defaut': None},
            {'k': 'T_compressed', 'l': 'Température après compression (vide = gaz entrant)', 'u': 'K', 'defaut': None},
            {'k': 'dT_warm', 'l': 'Écart au bout chaud', 'u': 'K', 'defaut': None},
            {'k': 'effectiveness', 'l': "Efficacité de l'échangeur (au lieu de l'écart)", 'u': '', 'defaut': None},
            {'k': 'x_expander', 'l': 'Fraction envoyée à la turbine (claude)', 'u': '', 'defaut': None},
            {'k': 'T_expander', 'l': 'Température à la turbine (claude)', 'u': 'K', 'defaut': None},
            {'k': 'eta_expander', 'l': 'Rendement isentropique de la turbine (claude)', 'u': '', 'defaut': None},
            {'k': 'eta_isothermal', 'l': 'Rendement isotherme (isotherme)', 'u': '', 'defaut': 1.0},
            {'k': 'n_stages', 'l': "Nombre d'étages (etagee)", 'u': '', 'defaut': None},
            {'k': 'eta_stage', 'l': "Rendement isentropique d'un étage (etagee)", 'u': '', 'defaut': None},
            {'k': 'T0', 'l': 'Température ambiante (vide = gaz entrant)', 'u': 'K', 'defaut': None}],
        'choix': [
            {'k': 'cycle', 'l': 'Cycle', 'options': ['linde_hampson', 'claude'], 'defaut': 'linde_hampson'},
            {'k': 'compression', 'l': 'Compression', 'options': ['isotherme', 'etagee'], 'defaut': 'isotherme'},
            {'k': 'recover_work', 'l': 'Travail de la turbine récupéré', 'options': ['oui', 'non'],
             'defaut': 'oui'}],
        'resultats': [
            {'k': 'y', 'l': 'Fraction liquéfiée', 'u': 'kg/kg comprimé'},
            {'k': 'F_cycle', 'l': 'Débit comprimé', 'u': 'kg/s'},
            {'k': 'w_net', 'l': 'Travail net par kg comprimé', 'u': 'J/kg'},
            {'k': 'w_liquid', 'l': 'Travail net par kg liquéfié', 'u': 'J/kg'},
            {'k': 'w_min', 'l': 'Travail minimal réversible', 'u': 'J/kg'},
            {'k': 'eta_exergy', 'l': 'Rendement par rapport au minimum réversible', 'u': ''},
            {'k': 'W_net', 'l': 'Puissance nette', 'u': 'W'},
            {'k': 'W_expander', 'l': 'Puissance de la turbine', 'u': 'W'},
            {'k': 'T_valve', 'l': 'Température avant la vanne', 'u': 'K'},
            {'k': 'q_valve', 'l': 'Titre vapeur après la vanne', 'u': ''},
            {'k': 'T_intermediate', 'l': 'Gaz BP entre les échangeurs (claude)', 'u': 'K'},
            {'k': 'q_expander', 'l': 'Titre en sortie de turbine (1 = vapeur)', 'u': ''},
            {'k': 'dT_min_warm', 'l': "Écart minimal, échangeur chaud", 'u': 'K'},
            {'k': 'dT_min_cold', 'l': "Écart minimal, échangeur froid (claude)", 'u': 'K'},
            {'k': 'UA_warm', 'l': "UA de l'échangeur chaud", 'u': 'W/K'},
            {'k': 'UA_cold', 'l': "UA de l'échangeur froid (claude)", 'u': 'W/K'}]}

    def __init__(self):
        self.Timestamp = None
        self.Inlet, self.Outlet_liquid = FluidPort(), FluidPort()
        self.cycle, self.compression, self.recover_work = 'linde_hampson', 'isotherme', 'oui'
        self.P_high = self.T_compressed = self.dT_warm = self.effectiveness = None
        self.x_expander = self.T_expander = self.eta_expander = None
        self.eta_isothermal = 1.0
        self.n_stages = self.eta_stage = self.T0 = None
        #: états du cycle : nom -> (T K, P Pa, h J/kg, s J/(kg K), débit par kg comprimé)
        self.states = None
        #: part du travail net : liquide produit et destruction d'exergie par organe (somme = 1)
        self.exergy_shares = None
        self.df = []

    # ---------------------------------------------------------------- organes
    def _state(self, name, P, h, m):
        T, s = (PropsSI(k, 'P', P, 'H', h, self.Inlet.fluid) for k in 'TS')
        self.states[name] = (T, P, h, s, m)
        return T

    def _exchanger(self, name, hot, cold, q):
        """Profil à contre-courant pour la puissance q (J par kg comprimé) : (écart minimal, UA)."""
        hx = TwoStreamPinchBalanceHEX()
        hx.n_segments = 100
        f = self.Inlet.fluid
        (ph, hh, mh), (pc, hc, mc) = hot, cold
        points = hx._balance_points(q, mh, mc, hh, hc, hx._saturation_enthalpies(ph, f),
                                    hx._saturation_enthalpies(pc, f))
        t1, t2 = hx._balance_profile(q, points, mh, mc, hh, hc, ph, pc, f, f)
        dts = [a - b for a, b in zip(t1, t2)]
        if min(dts) < -1e-6:
            k = dts.index(min(dts))
            raise LiquefactionError('%s : croisement de températures (%.1f K, gaz comprimé à %.1f K) ; le bilan seul '
                                    'donnerait %.4f kg liquéfié par kg' % (name, dts[k], t1[k], 1 - mc))
        UA = 0.0
        for k in range(len(dts) - 1):
            a, b, dq = dts[k], dts[k + 1], points[k + 1] - points[k]
            if min(a, b) <= 1e-6:
                return max(0.0, min(dts)), math.inf            # écart nul : surface infinie
            UA += dq / (a if abs(a - b) < 1e-9 * a else (a - b) / math.log(a / b))
        return min(dts), UA

    def _compression_work(self, h_in, h1, s1, h2, s2, T0):
        """Travail (J/kg comprimé) ; h_in : gaz réellement aspiré, mélange de l'appoint et du recyclage."""
        if self.compression == 'isotherme':
            _fraction(eta_isothermal=self.eta_isothermal)
            return (T0 * (s1 - s2) - (h1 - h2)) / self.eta_isothermal
        _fraction(eta_stage=self.eta_stage)
        _positive(n_stages=self.n_stages)
        if int(self.n_stages) != self.n_stages:
            raise LiquefactionError("nombre d'étages entier exigé")
        if self.n_stages > MAX_STAGES:
            raise LiquefactionError('%.4g étages de compression : %d au plus' % (self.n_stages, MAX_STAGES))
        f, P1, n = self.Inlet.fluid, self.Inlet.P, int(self.n_stages)
        r, w, h, P = (self.P_high / P1) ** (1 / n), 0.0, h_in, P1
        for _ in range(n):
            c = Compressor.Object()
            Fluid_connect(c.Inlet, _port(f, P, h, 1.0))
            c.eta_is, c.HP_bar = self.eta_stage, P * r / 1e5
            c.calculate()
            w += c.Outlet.h - h
            P *= r
            h = PropsSI('H', 'T', self.states['2'][0], 'P', P, f)
        return w

    # ---------------------------------------------------------------- calcul
    @vider_si_refus
    def calculate(self):
        clear_results(self)
        self.states, self.exergy_shares = {}, None
        try:
            with hydraulic_network_scope():                     # ports internes hors du réseau de l'appelant
                self._solve()
        except Exception:
            self.states = self.exergy_shares = None
            raise

    def _solve(self):
        f, P1, h1, F = self.Inlet.fluid, self.Inlet.P, self.Inlet.h, self.Inlet.F
        _positive(P_basse=P1, debit_gaz=F, P_high=self.P_high)
        for k, options in (('cycle', ('linde_hampson', 'claude')), ('compression', ('isotherme', 'etagee')),
                           ('recover_work', ('oui', 'non'))):
            if getattr(self, k) not in options:
                raise LiquefactionError('%s : %s' % (k, ' ou '.join(options)))
        if self.P_high <= P1:
            raise LiquefactionError('haute pression inférieure ou égale à la pression du gaz')
        if P1 >= PropsSI('PCRIT', f):
            raise LiquefactionError('pression du gaz supercritique : pas de séparation liquide-vapeur')
        if (self.dT_warm is None) == (self.effectiveness is None):
            raise LiquefactionError("donner l'écart au bout chaud OU l'efficacité de l'échangeur")
        hf, hg = (PropsSI('H', 'P', P1, 'Q', q, f) for q in (0, 1))
        if h1 <= hg:
            raise LiquefactionError('le gaz entrant est saturé ou déjà liquide')
        T1 = self._state('1', P1, h1, 1.0)
        T0 = T1 if self.T0 is None else self.T0
        T2 = T1 if self.T_compressed is None else self.T_compressed
        _positive(T0=T0, T_compressed=T2)
        h2 = PropsSI('H', 'T', T2, 'P', self.P_high, f)
        self._state('2', self.P_high, h2, 1.0)

        # bout chaud : gaz basse pression rendu au compresseur
        if self.dT_warm is not None:
            if self.dT_warm < 0:
                raise LiquefactionError('écart au bout chaud négatif')
            h_return = PropsSI('H', 'T', T2 - self.dT_warm, 'P', P1, f)
        else:
            _fraction(effectiveness=self.effectiveness)
            h_return = hg + self.effectiveness * (PropsSI('H', 'T', T2, 'P', P1, f) - hg)

        # turbine
        x, h3, w_expander, turbine = 0.0, None, 0.0, None
        if self.cycle == 'claude':
            _fraction(eta_expander=self.eta_expander)
            _positive(x_expander=self.x_expander, T_expander=self.T_expander)
            x = self.x_expander
            if x >= 1:
                raise LiquefactionError('fraction envoyée à la turbine : moins de 1')
            if self.T_expander >= T2:
                raise LiquefactionError('la turbine doit être alimentée sous la température après compression')
            h3 = PropsSI('H', 'T', self.T_expander, 'P', self.P_high, f)
            turbine = Turbine.Object()
            Fluid_connect(turbine.Inlet, _port(f, self.P_high, h3, x))
            turbine.LP, turbine.IsenEff = P1, self.eta_expander
            turbine.calculate()
            w_expander = turbine.Q_turb                         # J par kg comprimé

        y = liquid_fraction(h_return, h2, hf, w_expander)
        if y <= 0:
            raise LiquefactionError("aucun liquide : la détente ne refroidit pas assez (gaz trop chaud devant sa "
                                    "température d'inversion, pression trop basse ou écart trop grand)")
        if y >= 1 - x:
            raise LiquefactionError('plus de liquide que de gaz envoyé à la vanne : fraction de turbine trop grande')

        # échangeurs, du chaud vers le froid ; tous les débits par kg comprimé
        h_valve = h2
        if self.cycle == 'claude':
            self._state('3', self.P_high, h3, 1.0)
            self._state('e', P1, turbine.Outlet.h, x)
            m = Mixer.Object()
            Fluid_connect(m.Inlet1, turbine.Outlet)
            Fluid_connect(m.Inlet2, _port(f, P1, hg, 1 - x - y))
            m.calculate()
            h_cold = m.Outlet.h
            q_warm = h2 - h3
            h_mid = h_return - q_warm / (1 - y)
            if h_mid <= h_cold:
                raise LiquefactionError('échangeur chaud : refroidissement impossible jusqu\'à %.1f K'
                                        % self.T_expander)
            self.T_intermediate = self._state('i', P1, h_mid, 1 - y)
            self._state('c', P1, h_cold, 1 - y)
            q_cold = (1 - y) * (h_mid - h_cold)
            h_valve = h3 - q_cold / (1 - x)
            warm = self._exchanger('échangeur chaud', (self.P_high, h2, 1.0), (P1, h_mid, 1 - y), q_warm)
            cold = self._exchanger('échangeur froid', (self.P_high, h3, 1 - x), (P1, h_cold, 1 - y), q_cold)
        else:
            q_warm = (1 - y) * (h_return - hg)
            h_valve = h2 - q_warm
            warm, cold = self._exchanger('échangeur', (self.P_high, h2, 1.0), (P1, hg, 1 - y), q_warm), None

        # vanne et séparateur : le titre doit redonner y (contrôle du bilan)
        valve = Expansion_Valve.Object()
        Fluid_connect(valve.Inlet, _port(f, self.P_high, h_valve, 1 - x))
        valve.Outlet.P = P1
        valve.calculate()
        flash = FlashTank.Object()
        Fluid_connect(flash.Inlet, valve.Outlet)
        flash.calculate()
        if abs(flash.Outlet_liquid.F - y) > 1e-6:
            raise LiquefactionError('bilan non fermé au séparateur : %.6f contre %.6f' % (flash.Outlet_liquid.F, y))
        self.T_valve = self._state('4', self.P_high, h_valve, 1 - x)
        self._state('5', P1, h_valve, 1 - x)
        self._state('f', P1, hf, y)
        self._state('g', P1, hg, 1 - x - y)
        self._state('r', P1, h_return, 1 - y)

        # travail et exergie
        s = {k: v[3] for k, v in self.states.items()}
        h_in = y * h1 + (1 - y) * h_return
        w_comp = self._compression_work(h_in, h1, s['1'], h2, s['2'], T0)
        recovered = w_expander if self.recover_work == 'oui' else 0.0
        self.y, self.F_cycle, self.q_valve = y, F / y, flash.x
        self.w_net = w_comp - recovered
        self.w_liquid = self.w_net / y
        self.w_min = T0 * (s['1'] - s['f']) - (h1 - hf)
        self.eta_exergy = self.w_min / self.w_liquid
        self.W_net, self.W_expander = self.w_net * self.F_cycle, w_expander * self.F_cycle
        self.dT_min_warm, self.UA_warm = warm[0], warm[1] * self.F_cycle
        loss = {'vanne': (1 - x) * (s['5'] - s['4'])}
        if self.cycle == 'claude':
            self.dT_min_cold, self.UA_cold = cold[0], cold[1] * self.F_cycle
            he = turbine.Outlet.h
            self.q_expander = min(1.0, (he - hf) / (hg - hf))
            loss['turbine'] = x * (s['e'] - s['3'])
            loss['melange'] = (1 - y) * s['c'] - x * s['e'] - (1 - x - y) * s['g']
            loss['echangeur chaud'] = s['3'] - s['2'] + (1 - y) * (s['r'] - s['i'])
            loss['echangeur froid'] = (1 - x) * (s['4'] - s['3']) + (1 - y) * (s['i'] - s['c'])
        else:
            loss['echangeur chaud'] = s['4'] - s['2'] + (1 - y) * (s['r'] - s['g'])
        shares = {'liquide': self.eta_exergy, **{k: T0 * v / self.w_net for k, v in loss.items()}}
        if self.recover_work == 'non' and w_expander:
            shares['travail non recupere'] = w_expander / self.w_net
        shares['compression et retour'] = 1.0 - sum(shares.values())
        self.exergy_shares = shares

        self.Outlet_liquid.fluid, self.Outlet_liquid.P, self.Outlet_liquid.h, self.Outlet_liquid.F = f, P1, hf, F
        self.df = build_df(self, {
            'Cycle': self.cycle, 'Fluide': f, 'Fraction liquéfiée': y, 'Débit comprimé (kg/s)': self.F_cycle,
            'Travail net (kJ/kg comprimé)': self.w_net / 1000, 'Travail net (kJ/kg liquéfié)': self.w_liquid / 1000,
            'Minimum réversible (kJ/kg)': self.w_min / 1000, 'Rendement exergétique': self.eta_exergy,
            'Avant la vanne (K)': self.T_valve, 'Titre après la vanne': self.q_valve})


def references():
    from ThermodynamicCycles.References import cite
    return [cite('venkatarathnam_2008', section='1.11 à 1.15', table='1.4 et 1.5', page='28, 40 à 44'),
            cite('dincer_kanoglu_2010', table='5.1 et 5.2', page='230 et 231', note='Example 5.2'),
            cite('kerry_2007', section='2.5 et 2.6', note='éq. 2.1 à 2.12 ; pages 54 et 58 à 60 du fichier'),
            cite('flynn_2005', chapter='6', section='7.4 à 7.6', page='390 à 397', note='Examples 6.3 et 6.5')]
