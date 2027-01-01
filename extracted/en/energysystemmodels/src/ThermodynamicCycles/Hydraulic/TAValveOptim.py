# -*- coding: utf-8 -*-
"""TAValveOptim : reglage optimal des vannes d'equilibrage TA (12/11/2026).

Equilibrage STATIQUE d'un reseau, sur UN fonctionnement donne (pompes en
marche, vannes de regulation figees). L'optimiseur n'agit QUE sur les vannes
TA (`TAValveElement`) et ne fait que CONSEILLER : voir `TAValveOptim`.

L'OPTIMUM -- definition publiee, pas choisie ici
------------------------------------------------
R. Petitjean, « Balancing of Distribution Systems », TA Hydronics Manual
n.2, 2e ed. 2000 (`CITATION`), p.13 « What is optimum balancing? » : un meme
jeu de circuits s'equilibre de plusieurs facons, une seule est optimale --
celle ou les vannes des circuits prennent la PLUS PETITE perte de charge
possible, tout l'exces de pression etant reporte sur la vanne commune (la
« Partner valve », ou vanne principale). Cette vanne REVELE alors le
surdimensionnement de la pompe, « so that pump head and thereby pumping costs
can be minimised ». La plus petite perte admise (p.19, §5.3) est

    dp_R = max(3 kPa, perte de la vanne grande ouverte au debit vise)

3 kPa etant le minimum pour mesurer correctement un debit sur la vanne. Le
circuit qui recoit cette perte minimale est le circuit le plus defavorise
(« index circuit », p.27). C'est ce que calcule l'instrument TA (methode « TA
Balance » du CBI, reprise par le TA-Scope), a partir de mesures sur site ;
ici, le modele du reseau tient lieu de mesures.

METHODE
-------
1. Calcul DIRECT (methode du debit impose). Les vannes de circuit sont
   ouvertes en grand et leur debit vise est IMPOSE dans leur branche ; le
   solveur nodal rend les pressions du reseau tel qu'il serait une fois
   equilibre. L'exces de pression de chaque branche,

       exces = (p_amont - p_aval) - perte de la branche vanne grande ouverte,

   est ce que la vanne doit absorber EN PLUS de sa perte grande ouverte :

       Kv_requis = Kv_max . sqrt(dp_ouverte / (dp_ouverte + exces)).

   Les tours se lisent dans la table constructeur (interpolation lineaire,
   comme `TA_Valve.get_kv_value`). A reglage de la vanne principale donne,
   cette solution est UNIQUE et exacte : il n'y a rien a optimiser.

2. Vanne principale (si l'utilisateur en designe une). Sa fermeture reduit
   l'exces de TOUS les circuits. On cherche (`scipy.optimize.brentq`, racine
   encadree, garantie) son reglage pour lequel la plus petite MARGE des
   circuits, marge = perte de la vanne - dp_R, est nulle : le circuit
   defavorise est alors a sa perte minimale, c'est l'optimum de Petitjean.
   Sans vanne principale, cette marge est le GISEMENT : ce dont la pression
   disponible peut baisser (vitesse de la pompe, rognage de la roue) sans
   desequilibrer -- p.29 : « With a variable speed pump, the main balancing
   valve is not necessary ».

3. Debits vises NON tous atteignables : un circuit manque de pression
   (exces < 0). Il n'y a plus de reglage exact, il faut un critere -- et il
   est publie. P. Fridmann, « Equilibrage des reseaux de distribution »,
   Techniques de l'Ingenieur BE 9 200, 1999 (`CITATION_PROPORTIONAL`),
   §2.3.5.2 p.19-20, « reglage reference » : la colonne defavorisee reste
   GRANDE OUVERTE et toutes les autres sont reglees au MEME RAPPORT DE DEBIT
   Rd = debit mesure / debit souhaite (eq. 33). Le manque est ainsi partage
   par tous au lieu d'etre subi par un seul (`criterion='proportional'`,
   le DEFAUT).
   Il se calcule sans optimiseur : on impose
   Rd x debit vise a tous les circuits (methode du point 1) et l'on cherche
   par `brentq` le Rd qui annule le plus petit exces. Fridmann p.19 encore :
   si le rapport de debit moyen sort de 0,9 a 1,10, c'est la POMPE (ou
   l'organe de tete) qu'il faut ajuster -- `pump_adjustment_advised`.

   `criterion='least_squares'` est l'autre convention, declaree
   comme telle, sans source publiee : minimiser la somme
   des carres des ecarts relatifs (`scipy.optimize.least_squares`, region de
   confiance reflective 'trf', bornes = plage de chaque vanne). Elle sert les
   circuits qui peuvent l'etre et laisse tout le manque au circuit
   defavorise. Les moindres carres restent aussi le repli quand un Kv requis
   sort de la plage d'une vanne, ou quand le rapport commun ne peut pas etre
   encadre (`proportional_error` dit alors pourquoi).

   LES DEUX CRITERES MESURES (12/11/2026, chaufferie a 8 departs, donnees
   par defaut) -- aucun ne domine, d'ou le choix laisse a l'utilisateur :
     * manque PARTAGE (pompes primaires trop faibles, debit total possible
       ~65 % du vise) : le reglage reference met les 8 circuits a Rd = 0,65,
       dissipe 3,7 kW dans les vannes, en 13 resolutions ; les moindres
       carres laissent des ecarts de -8 a -45 %, un debit total de 63 %,
       7,9 kW dissipes, en 90 resolutions ;
     * manque PROPRE a un circuit (limite par sa propre branche, avec un
       bypass qui realimente le distributeur) : le reglage reference ramene
       les 8 circuits a Rd = 0,92 pour ne rendre au circuit defavorise que
       0,7 % de debit ; les moindres carres servent 7 circuits a mieux que
       1,1 % et un seul a -8,8 %.
   Le defaut est le critere PUBLIE. Chez Fridmann il precede le relevement
   de la pompe ou de l'organe de tete (§2.3.5.3) : le rapport dit si ce
   relevement s'impose (`pump_adjustment_advised`) et si les circuits sont
   equilibres a son sens (`ratios_balanced`, rapports egaux a +/- 5 %).

Le reglage est ensuite ARRONDI au pas lisible sur le volant (0,1 tour par
defaut) et le reseau est resolu LIBREMENT avec ces tours : les ecarts publies
sont ceux de cette derniere resolution, mesures, pas ceux du calcul.

CE QUE LE RAPPORT CHIFFRE (`report['energy']`, reglage actuel et conseille)
    valve_dp_Pa        somme des pertes de charge des vannes de circuit
    valve_loss_W       puissance hydraulique qu'elles dissipent, somme Q.dp
    pump_hydraulic_W   puissance hydraulique des pompes en marche
    pump_shaft_W       puissance a l'arbre (None si un rendement manque)
et `excess_head_Pa` : la pression en trop, lue sur la vanne principale quand
il y en a une, sinon le gisement du point 2 ; `recoverable_power_W` en donne
l'ordre de grandeur hydraulique (cette pression fois le debit vise total),
valable si la baisse se fait EN AMONT de toutes les vannes reglees.

CIBLE PAR DEFAUT -- `flow_for_velocity`
    Une vanne sans debit vise recoit le debit qui donne la VITESSE DE
    CONCEPTION dans sa branche : q = v . pi . d^2 / 4. v = 1 m/s par defaut
    (`DEFAULT_DESIGN_VELOCITY`) : c'est un CHOIX DE CONCEPTION de
    l'utilisateur (Zoheir, 12/11/2026), un parametre, pas une valeur tiree
    d'un ouvrage -- aucune des deux sources citees ici ne recommande de
    vitesse. d = diametre interieur du plus long tuyau de la branche s'il y
    en a un, sinon le DN NOMINAL de la vanne (`nominal_diameter`) -- ECART
    DECLARE : le diametre interieur reel d'un tube differe de son DN (un
    DN 50 acier fait ~53 mm), la section est donc approchee de quelques %.
    Ce sont alors le DN et les pertes de charge des branches qui fixent
    l'ouverture des vannes.

CIBLE THERMIQUE (option) -- `flow_for_delta_t`
    Par defaut la cible d'une vanne est un DEBIT (optimisation purement
    hydraulique). En option, la cible est le dT voulu sur l'usage de son
    circuit : `flow_for_delta_t` rend le debit pour lequel la charge
    (`HeatExchangeElement`) fait chuter la temperature du fluide de ce dT,
    par le bilan de la charge elle-meme (premier principe, m.(h_e - h_s) = Q ;
    emetteur UA : sa loi epsilon-NUT). Ce debit devient la cible de la vanne
    et le reste du calcul est INCHANGE. Une vanne TA ne REGULE pas : le dT
    n'est tenu qu'au fonctionnement decrit (besoin, temperature de depart).

LIMITES DECLAREES
  * un seul fonctionnement : rien ne dit que le reglage convient a un autre ;
  * a pompes FIXES, les vannes ne reduisent pas l'energie de pompage : elles
    deplacent la perte. Le gain d'energie vient de la baisse de pression
    disponible que l'equilibrage optimal REVELE, et qui reste a faire ;
  * l'autorite des vannes de regulation (l'autre moitie de l'optimum de
    Petitjean) n'est pas evaluee : le cas traite n'en a pas ;
  * une vanne dont le Kv requis tombe sous sa plage est trop GRANDE pour son
    circuit : elle est laissee a son ouverture minimale et signalee.
"""

import math

from ThermodynamicCycles.Hydraulic.network import FlowContext, TAValveElement
from ThermodynamicCycles.line_velocity import mass_flow_for_velocity

#: Source de la definition de l'optimum et de la perte minimale de 3 kPa.
CITATION = ('petitjean_2000_balancing', dict(chapter=5, section='5.3', page=19,
                                             note="dp_R >= 3 kPa ; optimum p.13"))

#: Perte de charge minimale d'une vanne de circuit pour une mesure de debit
#: correcte (Petitjean 2000, §5.3 p.19 : « Minimum of 3 kPa »).
DP_MIN_MEASURE_PA = 3000.0

#: Source du critere quand les debits vises ne sont pas tous atteignables :
#: reglage reference, meme rapport de debit pour toutes les colonnes.
CITATION_PROPORTIONAL = ('fridmann_1999_equilibrage', dict(
    section='2.3.5.2', page=19,
    note="reglage reference : meme rapport de debit, colonne defavorisee "
         "grande ouverte ; rapport moyen hors 0,9-1,10 -> ajuster la pompe"))

#: Plage du rapport de debit moyen hors de laquelle il faut ajuster la pompe
#: ou l'organe de tete (Fridmann 1999, BE 9 200 p.19, encadre, etape 1).
MEAN_FLOW_RATIO_BAND = (0.9, 1.10)

#: Colonnes dites equilibrees si leurs rapports de debit sont egaux a +/- 5 %
#: du rapport moyen (Fridmann 1999, BE 9 200 p.19, encadre, etape 1).
FLOW_RATIO_SPREAD_MAX = 0.05

CRITERIA = ('proportional', 'least_squares')


def _ratio_spread(flows, targets):
    """Plus grand ecart relatif d'un rapport de debit au rapport moyen."""
    mean = sum(flows[t.branch] for t in targets) / sum(t.target for t in targets)
    return max(abs(flows[t.branch] / t.target / mean - 1.0) for t in targets)


def citation(which=None):
    from ThermodynamicCycles.References import cite
    key, kwargs = which or CITATION
    return cite(key, **kwargs)


class BalancingError(ValueError):  # noqa: E302
    """Equilibrage impossible a poser (donnees incoherentes)."""


#: Vitesse de conception par defaut (m/s) : choix de l'utilisateur, parametre.
DEFAULT_DESIGN_VELOCITY = 1.0
#: dT de conception par defaut d'un usage (K), en cible thermique : choix de
#: l'utilisateur (12/11/2026), parametre -- pas une valeur tiree d'un ouvrage.
DEFAULT_DESIGN_DELTA_T = 20.0


def nominal_diameter(element):
    """DN nominal (m) d'une vanne TA, lu dans sa designation (« STAD-DN50 »
    -> 0,050 m). Ce n'est PAS son diametre interieur : voir le module."""
    import re
    found = re.search(r"DN\s*(\d+)", str(getattr(element, "dn", "")), re.IGNORECASE)
    if not found:
        raise BalancingError("DN illisible dans la désignation %r de la vanne"
                             % (getattr(element, "dn", None),))
    return int(found.group(1)) / 1000.0


def branch_diameter(net, branch, valve):
    """Diametre (m) retenu pour la vitesse dans `branch`, et sa provenance :
    ('pipe', d) pour le plus long tuyau de la branche, sinon ('valve_dn', d)."""
    from ThermodynamicCycles.Hydraulic.network import PipeElement
    pipes = [e for e in net.branches[branch].elements if isinstance(e, PipeElement)]
    if pipes:
        return 'pipe', max(pipes, key=lambda e: e.L).d
    return 'valve_dn', nominal_diameter(valve)


def flow_for_velocity(diameter, velocity, rho):
    """Debit massique (kg/s) donnant `velocity` (m/s) dans un tube de
    `diameter` (m) : q = rho . v . pi . d^2 / 4."""
    if not (diameter > 0.0 and velocity > 0.0):
        raise BalancingError("diamètre et vitesse > 0 requis, reçu d=%r v=%r"
                             % (diameter, velocity))
    return mass_flow_for_velocity(diameter, velocity, rho)


def flow_for_delta_t(load, delta_t, h_in, P_in, fluid, P_out=None, flow_guess=1.0):
    """Debit (kg/s) pour lequel la charge `load` (`HeatExchangeElement`)
    change la temperature du fluide de `delta_t` (K, > 0, en valeur absolue),
    pour l'enthalpie d'entree `h_in` (J/kg) aux pressions `P_in` / `P_out`.

    Racine ENCADREE (`brentq`) de |T_entree - T_sortie|(m) - delta_t, l'ecart
    de temperature decroissant avec le debit. Leve `BalancingError` si la
    charge impose deja son ecart de temperature (le debit ne le regle pas) ou
    si le dT vise est hors de portee (emetteur : au plus T_entree - T_amb)."""
    from scipy.optimize import brentq
    from ThermodynamicCycles.FluidPort.FluidPort import ThermoPropsSI
    from ThermodynamicCycles.Hydraulic.network import HeatExchangeElement
    if not isinstance(load, HeatExchangeElement):
        raise BalancingError("cible en ΔT : %r n'est pas une charge thermique" % (load,))
    if load.mode in ('delta_t', 'outlet_temperature'):
        raise BalancingError(
            "cible en ΔT : la charge « %s » impose déjà sa température (mode %s) ; "
            "son ΔT ne dépend pas du débit, la vanne ne peut pas le régler"
            % (load.name, load.mode))
    if not delta_t > 0.0:
        raise BalancingError("ΔT visé > 0 requis, reçu %r" % (delta_t,))
    P_s = P_in if P_out is None else P_out
    T_in = ThermoPropsSI('T', 'P', P_in, 'H', h_in, fluid)

    def gap(m):
        q = load.heat_to_fluid_W(m, h_in, P_in, fluid, P_out=P_out)
        return abs(T_in - ThermoPropsSI('T', 'P', P_s, 'H', h_in + q / m, fluid)) - delta_t

    def safe(m):
        """`gap`, ou None si l'etat de sortie sort du domaine du fluide (debit
        si faible que l'eau gelerait ou bouillirait : ecart plus grand que
        tout dT vise)."""
        try:
            return gap(m)
        except Exception:
            return None

    # hi : un debit ou l'ecart est SOUS le dT vise (toujours calculable)
    hi = max(float(flow_guess), 1e-9)
    for _ in range(80):
        g = safe(hi)
        if g is not None and g <= 0.0:
            break
        hi *= 2.0
    else:
        raise BalancingError("ΔT visé de %.2f K : débit non encadré pour « %s »"
                             % (delta_t, load.name))
    if g == 0.0:
        return hi
    # lo : un debit ou l'ecart, CALCULABLE, depasse le dT vise
    lo = 0.5 * hi
    for _ in range(80):
        g = safe(lo)
        if g is not None and g >= 0.0:
            break
        if g is None:                       # hors domaine : remonter vers hi
            lo = 0.5 * (lo + hi)
        else:                               # encore sous le dT vise : descendre
            hi, lo = lo, 0.5 * lo
    else:
        raise BalancingError(
            "ΔT visé de %.2f K hors de portée de la charge « %s » (entrée à %.2f °C)"
            % (delta_t, load.name, T_in - 273.15))
    try:
        return brentq(gap, lo, hi, xtol=1e-14, rtol=1e-12)
    except Exception as exc:
        raise BalancingError("ΔT visé de %.2f K sur « %s » : %s" % (delta_t, load.name, exc))


class _Valve:
    def __init__(self, key, branch, element):
        if not isinstance(element, TAValveElement):
            raise BalancingError("TAValveOptim ne règle que des vannes TA ; %r est un %s"
                                 % (key, type(element).__name__))
        self.key, self.branch, self.element = key, branch, element
        self.table = element.turns_table()
        self.t_min, self.t_max = self.table[0][0], self.table[-1][0]
        self.kv_min, self.kv_max = self.table[0][1], self.table[-1][1]


class ValveTarget(_Valve):
    """Vanne de CIRCUIT a regler : branche, element, debit vise (kg/s)."""

    def __init__(self, key, branch, element, target_flow):
        if not target_flow > 0.0:
            raise BalancingError("débit visé > 0 requis pour %r, reçu %r" % (key, target_flow))
        super().__init__(key, branch, element)
        self.target = float(target_flow)


class PartnerValve(_Valve):
    """Vanne PRINCIPALE (« Partner valve ») : commune aux circuits, elle
    reprend l'exces de pression. Pas de debit vise : le sien est la somme."""


def turns_for_kv(table, kv):
    """Tours donnant `kv` dans une table [(tours, Kv)] croissante, par
    interpolation lineaire. Hors plage : borne la plus proche."""
    if kv <= table[0][1]:
        return table[0][0]
    if kv >= table[-1][1]:
        return table[-1][0]
    for (t0, k0), (t1, k1) in zip(table, table[1:]):
        if k0 <= kv <= k1:
            return t0 if k1 == k0 else t0 + (t1 - t0) * (kv - k0) / (k1 - k0)
    raise BalancingError("table Kv non croissante : %r" % (table,))


def _round(value, step, lo, hi):
    if step:
        value = round(value / step) * step
    return min(hi, max(lo, value))


def _round_open(value, step, lo, hi):
    """Arrondi vers l'OUVERTURE (vanne principale, VB46, 23/12/2026) : fermee
    d'une fraction de pas, elle oterait de la pression au circuit defavorise."""
    if step:
        value = math.ceil(value / step - 1e-6) * step
    return min(hi, max(lo, value))


def energy_summary(net, targets, res):
    """Pertes des vannes de circuit et puissances des pompes dans `res`."""
    ctx = FlowContext(net.rho, net.mu, res.flows)
    dps = {t.key: abs(t.element.dp(res.flows[t.branch], ctx)) for t in targets}
    losses = {t.key: abs(res.flows[t.branch]) / net.rho * dps[t.key] for t in targets}
    running = [p for p in res.pumps if p.get('running')]
    shaft = [p.get('shaft_power_W') for p in running]
    electrical = [p.get('electrical_power_W') for p in running]
    return {
        'valve_dp_Pa': sum(dps.values()),
        'valve_loss_W': sum(losses.values()),
        'valve_loss_by_valve_W': losses,
        'pump_hydraulic_W': sum(float(p.get('hydraulic_power_W') or 0.0) for p in running),
        'pump_shaft_W': None if any(s is None for s in shaft) else sum(shaft),
        # electrique absorbee : seulement si elle est connue pour TOUTES
        'pump_electrical_W': (None if not electrical or any(s is None for s in electrical)
                              else sum(electrical)),
    }


#: Plus petit rapport de vitesse EXPLORE quand aucune vitesse minimale n'est
#: donnee : borne NUMERIQUE de la recherche, pas une limite de machine (celle
#: du moteur et du variateur est une donnee constructeur, a saisir).
SPEED_RATIO_SEARCH_FLOOR = 0.1
#: Resolution des dichotomies de vitesse (fraction de plage) : 0,05 Hz sur
#: 50 Hz, sous le pas d'affichage d'un variateur. Choix numerique.
SPEED_SEARCH_RESOLUTION = 1.0e-3


class TAValveOptim:
    """Donne le reglage OPTIMAL des vannes TA -- et rien d'autre.

    POMPES A VITESSE VARIABLE (`speed_pumps`, 12/11/2026)
    ----------------------------------------------------
    Fermer des vannes devant une pompe a vitesse fixe DISSIPE la pression en
    trop. Si des pompes a vitesse variable sont confiees a l'optimiseur
    (`PumpElement` declares avec `omega`/`omega_ref`), il cherche d'abord la
    vitesse de CHACUNE, dans sa plage (`speed_range` : un couple commun ou un
    par pompe), qui tient les debits vises pour la plus petite puissance de
    pompage : chaque circuit garde sa perte minimale, aucune pompe ne peut
    plus ralentir seule (`_set_minimum_speed`) -- meme condition que pour la
    vanne principale (Petitjean 2000, p.13 et p.29 : « With a variable speed pump,
    the main balancing valve is not necessary », l'exces est repris par la
    vitesse). La courbe est transposee par les lois de similitude
    (`PumpElement.set_speed_ratio`, TI B 4 402 p.7) ; les vannes sont ensuite
    reglees a cette vitesse. Rapport dans `rapport['speed']`.

    Limites declarees : a plusieurs pompes l'optimum de puissance est LOCAL ;
    puissances a l'ARBRE (ni moteur ni variateur) ; si le reseau manque de
    pression meme a vitesse maximale, TOUTES les pompes y sont laissees ;
    comme les vannes, les vitesses sont REMISES a leur valeur apres le calcul.

    L'optimiseur CONSEILLE, il ne regle pas : il fait ses simulations en
    deplacant provisoirement les vannes du reseau qu'on lui confie, puis les
    REMET exactement ou elles etaient (tours, Kv, debits imposes). Appliquer
    le reglage conseille reste la decision de l'utilisateur.

        rapport = TAValveOptim(net, cibles, partner=vanne_principale).optimize()
        rapport['valves'][cle]['turns']           # tours conseilles
        rapport['valves'][cle]['current_turns']   # tours actuels, inchanges
        rapport['valves'][cle]['current_error']   # ecart actuel au debit vise
        rapport['valves'][cle]['error']           # ecart avec le reglage conseille
        rapport['index']                          # circuit le plus defavorise
        rapport['excess_head_Pa']                 # pression en trop revelee
        rapport['energy']                         # pertes et puissances, avant / apres

    `tolerance` : ecart relatif au debit vise sous lequel un circuit est dit
    equilibre. `turn_step` : pas du volant (None = pas d'arrondi). `dp_min` :
    perte minimale d'une vanne de circuit (3 kPa, Petitjean 2000 p.19).
    `criterion` : que faire si un circuit manque de pression -- 'proportional'
    (meme rapport de debit pour tous, Fridmann 1999 p.19) ou 'least_squares'.
    Voir la docstring du module pour la methode et ses limites.
    """

    def __init__(self, net, targets, partner=None, tolerance=0.01, turn_step=0.1,
                 dp_min=DP_MIN_MEASURE_PA, initial_flow=1.0, criterion='proportional',
                 speed_pumps=None, speed_range=(SPEED_RATIO_SEARCH_FLOOR, 1.0),
                 speed_step=None):
        if criterion not in CRITERIA:
            raise BalancingError("critère inconnu %r ; attendu : %s"
                                 % (criterion, ", ".join(CRITERIA)))
        self.criterion = criterion
        self.speed_pumps = list(speed_pumps or [])
        n = len(self.speed_pumps)
        # plage et pas : communs (un couple, un nombre) ou UN PAR POMPE (listes)
        ranges = list(speed_range)
        if not (ranges and isinstance(ranges[0], (tuple, list))):
            ranges = [tuple(speed_range)] * n
        steps = list(speed_step) if isinstance(speed_step, (tuple, list)) else [speed_step] * n
        if len(ranges) != n or len(steps) != n:
            raise BalancingError("plage ou pas de vitesse : une valeur commune, ou une "
                                 "par pompe (%d pompes)" % n)
        self.speed_ranges = [(float(lo), float(hi)) for lo, hi in ranges]
        for lo, hi in self.speed_ranges:
            if not 0.0 < lo <= hi:
                raise BalancingError("plage de vitesse invalide : %r" % ((lo, hi),))
        self.speed_steps = steps
        self.net, self.targets, self.partner = net, list(targets), partner
        self.tolerance, self.turn_step = float(tolerance), turn_step
        self.dp_min, self.initial_flow = float(dp_min), float(initial_flow)
        self._solves = 0

    # ------------------------------------------------------------------
    def optimize(self):
        net, targets, partner = self.net, self.targets, self.partner
        if not targets:
            raise BalancingError("aucune vanne à régler (aucun débit visé)")
        valves = targets + ([partner] if partner is not None else [])
        branches = [v.branch for v in valves]
        if len(set(branches)) != len(branches):
            raise BalancingError("deux vannes à régler dans la même branche : leur "
                                 "répartition est indéterminée")
        for t in targets:
            if net.branches[t.branch].fixed_flow is not None:
                raise BalancingError("la branche de %r porte déjà un débit imposé" % (t.key,))
        saved = [(v, v.element.nb_tours) for v in valves]
        saved_speeds = [(p, p.speed_ratio) for p in self.speed_pumps]
        self._solves = 0
        try:
            current = self._solve()
            energy_now = energy_summary(net, targets, current)
            report = self._search()
            # mesure avec le reglage conseille ENCORE en place (avant remise)
            report["energy"] = {"current": energy_now,
                                "recommended": energy_summary(net, targets, report["result"])}
        finally:
            for v, turns in saved:
                v.element.set_turns(turns)
            for t in targets:
                net.branches[t.branch].fixed_flow = None
            for p, r in saved_speeds:
                p.set_speed_ratio(r)
        for v, turns in saved:
            entry = (report["partner"] if v is partner else report["valves"][v.key])
            entry["current_turns"] = turns
            if v is not partner:
                entry["current_flow"] = current.flows[v.branch]
                entry["current_error"] = current.flows[v.branch] / v.target - 1.0
        report["current_result"] = current
        report["current_max_error"] = max(
            abs(v["current_error"]) for v in report["valves"].values())
        head = report["excess_head_Pa"]
        report["recoverable_power_W"] = (
            None if head is None else head * sum(t.target for t in targets) / net.rho)
        total = sum(t.target for t in targets)
        report["current_mean_flow_ratio"] = sum(
            current.flows[t.branch] for t in targets) / total
        report["current_flow_ratio_spread"] = _ratio_spread(current.flows, targets)
        report["flow_ratio_spread"] = _ratio_spread(report["result"].flows, targets)
        # equilibre AU SENS DE FRIDMANN : memes rapports de debit a +/- 5 %
        report["ratios_balanced"] = bool(
            report["converged"] and report["flow_ratio_spread"] <= FLOW_RATIO_SPREAD_MAX)
        lo, hi = MEAN_FLOW_RATIO_BAND
        report["pump_adjustment_advised"] = not (lo <= report["mean_flow_ratio"] <= hi)
        report["solves"] = self._solves
        report["citation"] = str(citation())
        report["criterion_citation"] = (
            str(citation(CITATION_PROPORTIONAL))
            if report["method"] == "proportional" else None)
        return report

    # ------------------------------------------------------------------
    def _solve(self, flows0=None):
        self._solves += 1
        return self.net.solve(initial_flow=self.initial_flow, initial_flows=flows0)

    def _direct(self, ratio=1.0):
        """Debits `ratio` x vises imposes, vannes de circuit grandes ouvertes
        (la vanne principale reste ou elle est). Rend {cle: (exces,
        dp_ouverte)}."""
        net = self.net
        for t in self.targets:
            t.element.set_turns(t.t_max)
            net.branches[t.branch].fixed_flow = ratio * t.target
        try:
            res = self._solve()
            if not res.converged:
                raise BalancingError("résolution à débits imposés non convergée")
            ctx = FlowContext(net.rho, net.mu, res.flows)
            out = {}
            for t in self.targets:
                br = net.branches[t.branch]
                excess = (res.pressures[br.from_node] - res.pressures[br.to_node]
                          - res.branch_dp[t.branch])
                out[t.key] = (excess, t.element.dp(ratio * t.target, ctx))
            return out
        finally:
            for t in self.targets:
                net.branches[t.branch].fixed_flow = None

    def _common_ratio(self):
        """Rapport de debit commun Rd < 1 pour lequel le circuit le plus
        defavorise, grande ouverte, n'a plus ni exces ni manque (Fridmann
        1999, p.19 : reglage reference). Leve si Rd ne peut etre encadre."""
        from scipy.optimize import brentq

        def worst(r):
            return min(e for e, _d in self._direct(r).values())

        hi = 1.0
        for _ in range(10):                     # jusqu'a Rd = 1/1024
            lo = 0.5 * hi
            if worst(lo) >= 0.0:
                return brentq(worst, lo, hi, xtol=1e-6)
            hi = lo
        raise BalancingError("aucun rapport de débit commun n'annule le manque de "
                             "pression (cherché jusqu'à %.4f)" % hi)

    def _set_minimum_speed(self, flow_ratio=None):
        """Vitesse de CHAQUE pompe de `speed_pumps` : celles qui tiennent les
        debits vises pour la plus petite puissance de pompage. Les pompes y
        sont LAISSEES pour la suite du calcul (remises par `optimize`).

        Trois temps, tous du cote ou les debits vises sont tenus :
        1. une meme fraction de plage pour toutes (dichotomie) : point de
           depart TENABLE ;
        2. a plusieurs pompes, minimisation de la puissance totale (electrique
           absorbee quand elle est connue, sinon a l'arbre, sinon hydraulique) sous la
           contrainte « chaque circuit garde sa perte minimale » (SLSQP,
           debits vises imposes) -- retenue seulement si elle est tenable ET
           ne consomme pas plus que le depart ;
        3. descente pompe par pompe (dichotomie) : aucune ne peut plus
           ralentir seule sans priver un circuit.
        L'optimum du temps 2 est LOCAL (pas de preuve de globalite).
        Une pompe n'est jamais ralentie au point de sortir de sa courbe par
        la droite (debit au-dela du dernier point transpose).

        `flow_ratio` (reseau qui MANQUE de pression, reglage reference) : les
        debits tenus sont `flow_ratio` x vises, et la condition devient
        « aucun circuit ne manque de pression, vanne grande ouverte » -- les
        pompes des circuits favorises ralentissent, celles dont depend le
        circuit de reference restent ou elles sont. Tolerance : 1 % de
        dp_min, le rapport commun n'annulant le manque qu'a la precision de
        sa recherche."""
        pumps = self.speed_pumps
        los = [lo for lo, _hi in self.speed_ranges]
        his = [hi for _lo, hi in self.speed_ranges]
        current = [p.speed_ratio for p in pumps]
        state = {"mixed": False}

        def evaluate(rs):
            """(marge minimale Pa, puissance W) aux vitesses `rs` ; marge
            -inf si les debits vises n'y sont pas resolubles."""
            for p, r in zip(pumps, rs):
                p.set_speed_ratio(float(r))
            try:
                if flow_ratio is None:
                    worst = min(self._margins(self._direct()).values())
                else:
                    worst = (min(e for e, _d in self._direct(flow_ratio).values())
                             + 0.01 * self.dp_min)
            except Exception:
                return float("-inf"), float("inf")
            power = 0.0
            for p, r, hi in zip(pumps, rs, his):
                # Une pompe RALENTIE ne sort pas de sa courbe par la droite :
                # au-dela du dernier point, la hauteur n'est qu'un polynome
                # extrapole, que la recherche exploiterait. Compte comme une
                # marge (10 x dp_min pour 100 % de la plage de debit).
                if r < hi - 1e-9 and p.Q_m3h is not None:
                    q_max = max(p.X_F)
                    worst = min(worst, (q_max - p.Q_m3h) / q_max * 10.0 * self.dp_min)
            for p in pumps:
                # ce qu'on sait de mieux : electrique absorbee, sinon a
                # l'arbre, sinon hydraulique (et c'est signale)
                known = getattr(p, "electrical_power_W", None)
                if known is None:
                    known = p.shaft_power_W
                if known is None:
                    state["mixed"] = True
                    known = p.hydraulic_power_W or 0.0
                power += known
            return worst, power

        def lowest(point):
            """Plus petit t de [0, 1] tel que point(t) soit tenable, sachant
            que point(1) l'est (dichotomie, cote tenable)."""
            if evaluate(point(0.0))[0] >= 0.0:
                return 0.0
            a, b = 0.0, 1.0
            while b - a > SPEED_SEARCH_RESOLUTION:
                m = 0.5 * (a + b)
                if evaluate(point(m))[0] >= 0.0:
                    b = m
                else:
                    a = m
            return b

        limit, method = None, "common"
        w_hi = evaluate(his)[0]
        if w_hi <= 0.0:
            exact = list(his)
            if w_hi < 0.0:
                limit = "pression insuffisante même à la vitesse maximale"
        else:
            if flow_ratio is not None:
                limit = ("pression insuffisante : débits réduits au même rapport, "
                         "pompes des circuits favorisés ralenties")
            def common(t):
                return [lo + t * (hi - lo) for lo, hi in zip(los, his)]
            exact = common(lowest(common))
            if len(pumps) > 1:
                method = "per_pump"
                if flow_ratio is None:
                    # (en manque de pression, les pompes partagees restent a
                    # fond et les autres n'agissent que sur LEUR circuit : la
                    # descente pompe par pompe suffit, sans minimisation)
                    exact = self._minimum_power_speeds(exact, los, his, evaluate, lowest)
                for k in range(len(pumps)):
                    top = exact[k]

                    def alone(t, k=k, top=top):
                        rs = list(exact)
                        rs[k] = los[k] + t * (top - los[k])
                        return rs
                    exact[k] = los[k] + lowest(alone) * (top - los[k])
        if flow_ratio is not None:
            # la tolerance laisse glisser de quelques milliemes les pompes du
            # circuit de reference : elles RESTENT a leur vitesse maximale
            exact = [hi if e >= hi - 5.0e-3 else e for e, hi in zip(exact, his)]
        ratios = list(exact)
        for k, step in enumerate(self.speed_steps):
            if step:
                # arrondi au pas AU-DESSUS : la vitesse conseillee tient les debits
                ratios[k] = min(his[k], math.ceil(exact[k] / step - 1e-9) * step)
        _worst, power = evaluate(ratios)
        limits = [("vitesse maximale : pression insuffisante" if flow_ratio is not None
                   and e >= hi - 1e-9 else
                   "vitesse minimale atteinte" if e <= lo + 1e-9 and lo < hi else
                   None if flow_ratio is not None else limit)
                  for e, lo, hi in zip(exact, los, his)]
        return {"ratios": ratios, "ratios_exact": exact, "ratio": max(ratios),
                "ratio_exact": max(exact), "current_ratios": current,
                "limit": limit, "limits": limits, "ranges": list(self.speed_ranges),
                "method": method, "power_objective_mixed": state["mixed"],
                "flow_ratio": flow_ratio}

    def _minimum_power_speeds(self, start, los, his, evaluate, lowest):
        """Temps 2 de `_set_minimum_speed` : vitesses de moindre puissance
        autour du point tenable `start`. Rend `start` si la minimisation
        n'apporte rien de tenable."""
        from scipy.optimize import minimize
        _w0, p0 = evaluate(start)
        if not p0 > 0.0 or p0 == float("inf"):
            return list(start)
        cache = {}

        def both(x):
            key = tuple(round(float(v), 9) for v in x)
            if key not in cache:
                cache.clear()
                w, p = evaluate(x)
                cache[key] = (max(w, -1.0e9) / self.dp_min, min(p / p0, 1.0e3))
            return cache[key]

        try:
            opt = minimize(lambda x: both(x)[1], list(start), method="SLSQP",
                           bounds=list(zip(los, his)),
                           constraints=[{"type": "ineq", "fun": lambda x: both(x)[0]}],
                           options={"maxiter": 25, "ftol": 1.0e-5, "eps": 1.0e-4})
            found = [min(hi, max(lo, float(v))) for v, lo, hi in zip(opt.x, los, his)]
        except Exception:
            return list(start)
        # ramene du cote tenable, le long du segment vers le depart (tenable)
        t = lowest(lambda u: [f + u * (s - f) for f, s in zip(found, start)])
        found = [f + t * (s - f) for f, s in zip(found, start)]
        w, p = evaluate(found)
        return found if w >= 0.0 and p <= p0 else list(start)

    def _margins(self, direct):
        """Marge de chaque circuit : perte que prendrait sa vanne, moins la
        perte minimale admise dp_R = max(dp_min, perte grande ouverte)."""
        return {k: (e + d) - max(self.dp_min, d) for k, (e, d) in direct.items()}

    def _search(self):
        targets, partner = self.targets, self.partner
        info = {t.key: {"limit": None} for t in targets}
        partner_info = None
        direct_error = None
        direct_ok = True
        ratio, proportional_error = None, None
        turns = {}
        speed_info = None
        partner_start = partner.element.nb_tours if partner is not None else None
        try:
            # --- pompes a vitesse variable : la vitesse reprend l'exces ------
            if self.speed_pumps:
                speed_info = self._set_minimum_speed()
            # --- vanne principale : marge minimale des circuits ramenee a 0 --
            if partner is not None:
                partner_info = {"limit": None}

                def worst(tp):
                    partner.element.set_turns(tp)
                    return min(self._margins(self._direct()).values())

                if worst(partner.t_max) <= 0.0:
                    tp = partner.t_max           # pas d'exces : grande ouverte
                elif worst(partner.t_min) >= 0.0:
                    tp = partner.t_min
                    partner_info["limit"] = ("vanne principale en butée basse : il reste "
                                             "de la pression en trop")
                else:
                    from scipy.optimize import brentq
                    tp = brentq(worst, partner.t_min, partner.t_max, xtol=1e-4)
                partner_info["turns_exact"] = tp
                tp = _round_open(tp, self.turn_step, partner.t_min, partner.t_max)
                partner.element.set_turns(tp)
                partner_info["turns"] = tp
            # --- vannes de circuit : calcul direct ---------------------------
            direct = self._direct()
            margins = self._margins(direct)
            used = direct
            if self.criterion == "proportional" and any(
                    e < 0.0 for e, _d in direct.values()):
                # --- manque de pression : meme rapport de debit pour tous ----
                try:
                    ratio = self._common_ratio()
                    if speed_info is not None and len(self.speed_pumps) > 1:
                        # le rapport commun est fixe par le circuit de
                        # reference, a vitesse maximale ; les AUTRES circuits
                        # ont de la pression en trop que leurs pompes rendent
                        actuelles = speed_info["current_ratios"]
                        speed_info = self._set_minimum_speed(flow_ratio=ratio)
                        speed_info["current_ratios"] = actuelles
                    used = self._direct(ratio)
                except Exception as exc:
                    ratio, proportional_error = None, str(exc)
            worst_key = min(used, key=lambda k: used[k][0])
            for t in targets:
                info[t.key].update(excess_Pa=direct[t.key][0],
                                   dp_min_Pa=max(self.dp_min, direct[t.key][1]),
                                   margin_Pa=margins[t.key])
                excess, dp_open = used[t.key]
                if ratio is not None:
                    info[t.key]["flow_ratio"] = ratio
                    if t.key == worst_key:
                        turns[t.key] = t.t_max      # colonne de reference
                        info[t.key]["limit"] = "pression insuffisante"
                        continue
                    excess = max(0.0, excess)
                if excess < 0.0:
                    turns[t.key] = t.t_max
                    info[t.key]["limit"] = "pression insuffisante"
                    direct_ok = False
                    continue
                kv = t.kv_max * math.sqrt(dp_open / (dp_open + excess))
                if kv < t.kv_min:
                    info[t.key]["limit"] = (
                        "vanne trop grande (Kv requis %.3g < Kv min %.3g)" % (kv, t.kv_min))
                    direct_ok = False
                turns[t.key] = turns_for_kv(t.table, kv)
                info[t.key]["kv_required"] = kv
        except BalancingError:
            raise
        except Exception as exc:
            # reseau sur-contraint par les debits imposes (ex. source a debit
            # impose) : pas de calcul direct, on part du reglage grand ouvert
            direct_ok, direct_error, ratio = False, str(exc), None
            turns = {t.key: t.t_max for t in targets}
            margins = {}
            if partner is not None and (partner_info is None or "turns" not in partner_info):
                # la vanne principale n'a pas pu etre reglee : elle reste a son
                # reglage actuel et la CAUSE est dite (avant : KeyError 'turns'
                # plus loin, qui masquait l'erreur d'origine)
                partner.element.set_turns(partner_start)
                partner_info = {"limit": "vanne principale non réglée : %s" % exc,
                                "turns": partner_start, "turns_exact": partner_start}

        def apply(values):
            for t in targets:
                t.element.set_turns(values[t.key])

        def errors(res):
            return [res.flows[t.branch] / t.target - 1.0 for t in targets]

        apply(turns)
        res = self._solve()
        method = "direct" if ratio is None else "proportional"
        # ecart au debit que le calcul direct visait (Rd x debit vise)
        aimed = max(abs((1.0 + e) / (ratio or 1.0) - 1.0) for e in errors(res))

        # --- moindres carres bornes, si le direct n'est pas exact -----------
        if not direct_ok or aimed > self.tolerance:
            if ratio is not None:
                # le rapport commun n'est pas tenable (une vanne sort de sa
                # plage a ce debit reduit) : dit, et diagnostic remis sur les
                # debits vises eux-memes
                proportional_error = (
                    "rapport de débit commun %.3f non tenable : %s" % (ratio, "; ".join(
                        str(i["limit"]) for i in info.values()
                        if i["limit"] and i["limit"] != "pression insuffisante")
                        or "écart %.3g au débit réduit" % aimed))
                if speed_info is not None and speed_info.get("flow_ratio") is not None:
                    # les vitesses reduites l'etaient POUR ce rapport commun :
                    # sans lui, retour a la vitesse maximale, et c'est dit
                    for p, (_lo, hi) in zip(self.speed_pumps, self.speed_ranges):
                        p.set_speed_ratio(hi)
                    tops = [hi for _lo, hi in self.speed_ranges]
                    speed_info.update(
                        ratios=tops, ratios_exact=list(tops), ratio=max(tops),
                        ratio_exact=max(tops), flow_ratio=None, method="common",
                        limit="pression insuffisante même à la vitesse maximale",
                        limits=["pression insuffisante même à la vitesse maximale"] * len(tops))
                for t in targets:
                    info[t.key].pop("flow_ratio", None)
                    info[t.key].pop("kv_required", None)
                    info[t.key]["limit"] = ("pression insuffisante"
                                            if direct[t.key][0] < 0.0 else None)
                ratio = None
            from scipy.optimize import least_squares
            method = "least_squares"
            last = {"flows": dict(res.flows)}

            def residuals(x):
                for t, v in zip(targets, x):
                    t.element.set_turns(float(v))
                r = self._solve(last["flows"])
                if r.converged:
                    last["flows"] = dict(r.flows)
                return errors(r)

            lo = [t.t_min for t in targets]
            hi = [t.t_max for t in targets]
            x0 = [min(h - 1e-9, max(l + 1e-9, turns[t.key]))
                  for t, l, h in zip(targets, lo, hi)]
            opt = least_squares(residuals, x0, bounds=(lo, hi), method="trf",
                                diff_step=1e-3, xtol=1e-6, ftol=1e-10, max_nfev=60)
            turns = {t.key: float(v) for t, v in zip(targets, opt.x)}

        # --- arrondi au pas du volant, resolution LIBRE, ecarts mesures -----
        final = {t.key: _round(turns[t.key], self.turn_step, t.t_min, t.t_max)
                 for t in targets}
        apply(final)
        res = self._solve()
        ctx = FlowContext(self.net.rho, self.net.mu, res.flows)
        errs = errors(res)
        valves, measured_margins = {}, {}
        for t, e in zip(targets, errs):
            m = res.flows[t.branch]
            dp = abs(t.element.dp(m, ctx))
            dp_open = dp * (t.element.Kv / t.kv_max) ** 2
            measured_margins[t.key] = dp - max(self.dp_min, dp_open)
            valves[t.key] = dict(info[t.key], turns=final[t.key], turns_exact=turns[t.key],
                                 kv=t.element.Kv, flow=m, target=t.target, error=e,
                                 dp_Pa=dp, fully_open=final[t.key] >= t.t_max - 1e-9,
                                 balanced=abs(e) <= self.tolerance, index=False)
        feasible = all(v["limit"] is None for v in valves.values())
        index = min(margins, key=margins.get) if margins else None
        if index is not None:
            valves[index]["index"] = True
        excess_head = None
        if partner is not None:
            mp = res.flows[partner.branch]
            dp_p = abs(partner.element.dp(mp, ctx))
            dp_p_open = dp_p * (partner.element.Kv / partner.kv_max) ** 2
            partner_info.update(kv=partner.element.Kv, flow=mp, dp_Pa=dp_p,
                                fully_open=partner_info["turns"] >= partner.t_max - 1e-9)
            excess_head = dp_p - dp_p_open
        elif feasible:
            excess_head = max(0.0, min(measured_margins.values()))
        return {
            "valves": valves, "partner": partner_info, "method": method,
            "balanced": bool(res.converged and all(v["balanced"] for v in valves.values())),
            "converged": bool(res.converged),
            "max_error": max(abs(e) for e in errs),
            "index": index, "excess_head_Pa": excess_head,
            "dp_min_Pa": self.dp_min, "result": res, "direct_error": direct_error,
            "criterion": self.criterion, "flow_ratio": ratio, "speed": speed_info,
            "proportional_error": proportional_error,
            "mean_flow_ratio": (sum(res.flows[t.branch] for t in targets)
                                / sum(t.target for t in targets)),
        }


#: Convention du depot (`Module.Object`) : la classe du modele.
Object = TAValveOptim
