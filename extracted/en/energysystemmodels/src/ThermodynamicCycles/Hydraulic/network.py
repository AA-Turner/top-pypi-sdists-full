"""network -- solveur de reseau hydraulique en regime permanent (noeuds / branches).

MODELE MANQUANT ajoute en 2026-09. Le backlog
`sprint/SPRINT_HYDRAULIC_NETWORK_SOLVER_BACKLOG.md` le demandait : la
propagation par callbacks (FluidPort) converge sur des chaines et de petits
paralleles, mais ne garantit rien sur un reseau maille ou une boucle fermee.
Le test `test_nodal_law_pump_two_pressure_branches.py` en apportait la preuve
en resolvant << a la main >> un reseau de deux branches par moindres carres.

CE QUE FAIT CE MODULE
---------------------
Formulation NODALE classique (voir p. ex. ASHRAE Handbook-Fundamentals 2021,
ch.3 << Fluid Flow >> pour les lois de bilan, et tout cours de reseaux
maillees pour la methode) :

    inconnues  : debit-masse m_b de chaque branche (SIGNE : m_b > 0 dans le
                 sens from -> to), pression p_n de chaque noeud NON impose ;
    equations  : - pour chaque branche  p_from - p_to - sum_e dp_e(m_b) = 0
                 - pour chaque noeud libre  sum m_entrant - sum m_sortant
                   - soutirage = 0                       (loi des noeuds)
    resolution : Newton (scipy.optimize.root, methode hybr), variables
                 adimensionnees (pressions en bar, debits en kg/s).

Les elements de branche sont de PETITS ADAPTATEURS qui reutilisent la
physique des modeles existants SANS passer par leurs ports (pas de callback,
pas d'impression, pas d'etat cache) :

    PipeElement         Darcy-Weisbach de StraightPipe (+ terme hydrostatique)
    CurvedBendElement   Idel'chik Diag. 6.1 de CurvedBend.zeta_curved_bend
    CoilElement         Idel'chik Diag. 6.2 de Coil.zeta_coil (serpentins
                        R0/D0 >= 3 : lambda_el, pas de zeta_loc)
    LocalLossElement    zeta constant rapporte a un diametre (Crane K, etc.)
    HazenWilliamsPipeElement  eau, eq. (1.30) de Menon 2010 -- la formule dans
                        laquelle les reseaux d'eau sont PUBLIES
    ModelLossElement    zeta RE-EVALUE par un modele Hydraulic a chaque debit
                        (grille, plaque perforee, clapet, papillon, lit de
                        grains : leur zeta depend du Reynolds)
    PumpElement         HMT(Q) interpolee ; `omega`/`omega_ref` transposent
                        la courbe par le theoreme de Rateau (TI B 4 402 p.7)
    KvElement           dp = (Q/Kv)^2 . 1e5   (vannes, terminaux)
    ControlValveElement Kv effectif = Kvs . f(ouverture) (GeneralValve)
    DpRegulatorElement  regulateur de delta p (STAP/STAM) : tient la perte du
                        reste de la branche a la consigne, sinon ouvert
    TAValveElement      Kv lu dans TA_Valve (DN + tours)
    ControlledValveElement  vannes de consigne d'EPANET (2026-11-09) : PRV
                        (pression aval), PSV (pression amont), FCV (debit) ;
                        validees contre EPANET 2.2 via wntr
    EmitterElement      Q = C . p^gamma (buse, sprinkler, fuite), branche vers
                        un noeud atmospherique, comme EPANET (2026-11-09) ;
                        `.orifice(A, Cd)` : fuite de Torricelli (WNTR)
    PowerCurvePumpElement  H = a - b.Q^c sur 1 ou 3 points (EPANET)
    PiecewisePumpElement   courbe multipoint affine par morceaux (EPANET)
    ConstantPowerPumpElement  puissance hydraulique constante (EPANET POWER)
    HeadLossCurveElement   vanne a courbe de perte (GPV d'EPANET)
    PressureBreakerElement brise-charge, perte imposee (PBV d'EPANET)
    Tank(volume_curve=, can_overflow=)  cuve non cylindrique, debordement
    CheckValveElement   clapet anti-retour : ferme = debit NUL exact, decide
                        par ensemble actif dans `solve` (2026-09-24)
    PumpElement         courbe HMT(Q) interpolee EXACTEMENT comme Pump.Object
    TeeElement          Idel'chik Diag. 7.4 / 7.18 / 7.20, coefficient couple
                        au debit d'UNE AUTRE branche (le collecteur)
    FunctionElement     dp = f(m, rho, mu) fournie par l'appelant

Un element rend une PERTE signee : dp(m) = sign(m) . dp(|m|), de sorte qu'un
debit inverse dans une branche reste solvable. Une pompe rend une perte
NEGATIVE (gain de pression) ; pour m <= 0 elle rend -rho.g.H(0) et le signale.

CE QUE CE MODULE NE FAIT PAS
----------------------------
- pas de transitoire. Masse volumique : un LIQUIDE est resolu a rho, mu
  evalues une fois par CoolProp a (P_ref, T), comme toujours. Un GAZ aussi,
  tant que chaque branche perd moins de 10 % de la pression (Crane TP-410
  p.1-8) ; au-dela, le reseau est resolu a nouveau en gaz ISOTHERME a T :
  rho a la pression moyenne de chaque branche plus le terme d'acceleration
  (Rennels 2022 eq. 4.25b), blocage refuse a M2 = sqrt(1/gamma) (p.44).
  Voir `_IsothermalGas` et `_check_constant_density` ;
- pas de bilan thermique (les enthalpies ne sont pas propagees) ;
- pas de detection automatique des boucles pour Hardy-Cross : la formulation
  nodale s'en passe, et le test de validation implemente Hardy-Cross A PART
  pour recouper les deux methodes.

USAGE MINIMAL
-------------
    net = HydraulicNetwork(fluid='water', T_K=333.15)
    net.add_node('N0', fixed_pressure=2.0e5)          # vase d'expansion
    net.add_node('N1'); net.add_node('N2')
    net.add_branch('pompe', 'N0', 'N1', [PumpElement([5, 20, 35], [24, 22, 17])])
    net.add_branch('aller', 'N1', 'N2', [PipeElement(60, 0.08, 0.046e-3)])
    net.add_branch('retour', 'N2', 'N0', [PipeElement(60, 0.08, 0.046e-3)])
    res = net.solve()
    res.flows['aller'], res.pressures['N2'], res.converged
"""

import math
from collections.abc import Mapping

import numpy as np
from scipy import sparse
from scipy.optimize import root
from scipy.sparse.linalg import splu

from ThermodynamicCycles.FluidPort.FluidPort import ThermoPropsSI


G = 9.80665


# ---------------------------------------------------------------------------
# Contexte d'evaluation
# ---------------------------------------------------------------------------

class FlowContext:
    """Etat courant transmis a chaque element : proprietes + debits par branche."""

    #: Modele de gaz isotherme (_IsothermalGas) quand le reseau est un gaz au-
    #: dela de 10 % de perte ; None pour un liquide (chemin historique). Pose
    #: par HydraulicNetwork._context sur l'instance.
    gas = None

    def __init__(self, rho, mu, flows, heads=None, pressures=None, kv_rho_ref=None):
        self.rho = float(rho)
        self.mu = float(mu)
        # Masse volumique de l'EAU a la temperature du reseau quand le fluide
        # n'est PAS de l'eau (eau glycolee...) ; None pour l'eau. Sert a la
        # densite relative des Kv -- voir `kv_density_factor`.
        self.kv_rho_ref = None if kv_rho_ref is None else float(kv_rho_ref)
        self.flows = flows            # dict {nom_branche: m_kgs signe}
        # p_from - p_to par branche (Pa), renseigne par le solveur ; sert aux
        # regulateurs de pression differentielle. None hors resolution.
        self.heads = heads if heads is not None else {}
        # pressions nodales courantes (Pa) : regulateurs a prise de pression
        # deportee (`DpRegulatorElement(sensed=...)`).
        self.pressures = pressures if pressures is not None else {}

    def flow(self, branch_name):
        try:
            return self.flows[branch_name]
        except KeyError:
            raise KeyError("branche inconnue %r dans le contexte ; branches : %s"
                           % (branch_name, ", ".join(sorted(self.flows))))


# ---------------------------------------------------------------------------
# Elements de branche
# ---------------------------------------------------------------------------

class Element:
    """Interface : dp(m, ctx) -> Pa, perte SIGNEE dans le sens from -> to."""

    name = 'element'

    def dp(self, m, ctx):
        raise NotImplementedError

    def section(self):
        """Section de passage de reference (m2), ou None.

        Sert UNIQUEMENT a l'amorcage du solveur (`seed_flows`). Ce n'est pas
        une grandeur physique du resultat : un element qui n'en definit pas
        (pompe, Kv, fonction libre) rend None sans que cela pose probleme.
        """
        return getattr(self, 'area', None)

    def describe(self):
        return self.name


#: Temperature de reference de la densite relative Gf (60 degF), Fisher/
#: Emerson, Control Valve Handbook, 2001, ch.5, page imprimee 111.
KV_REFERENCE_WATER_T_K = (60.0 - 32.0) / 1.8 + 273.15


def kv_density_factor(ctx):
    """Densite relative a appliquer a une loi en Kv.

    Un Kv est un debit d'EAU (m3/h sous 1 bar) : pour un autre liquide,
    dp = Gf . (Q / Kv)^2 avec Gf << liquid specific gravity (ratio of density
    of liquid at flowing temperature to density of water at 60F) >> --
    Fisher/Emerson, *Control Valve Handbook*, 2001, ch.5, page imprimee 111
    (definition relue dans l'exemplaire le 2026-09-24) ; meme Gf que
    `control_valve.q_max_liquid`.
    Reference : l'eau a 60 degF (15,56 degC) sous 1 atm, convention du Gf de
    Fisher. Pour un reseau D'EAU, le facteur n'est PAS applique (il vaut 1) :
    aucun resultat existant ne bouge. Ecart DOCUMENTE, NON CORRIGE : en eau
    chaude, la vraie densite relative (0,966 a 90 degC) n'est donc pas prise en
    compte par les Kv -- corriger ferait bouger tous les reseaux d'eau chaude
    deja valides. Pour une eau glycolee : rho_glycol / rho_eau(15,56 degC),
    soit 1,044 pour du MEG a 30 % a 6 degC.
    EXCEPTION (VB6) : `TAValveElement` et `ControlValveElement` appliquent par
    defaut rho1/rho0 a TOUT fluide, eau comprise, comme `TA_Valve` et
    `GeneralValve` (ANSI/ISA-75.01.01-2002 eq. 1 p. 14 ; `isa_density_factor`).
    Crash-test 2026-09-24 : sans ce facteur, une vanne Kv en glycol 30 % sous-
    estimait sa perte de ~4 %.
    """
    ref = getattr(ctx, 'kv_rho_ref', None)
    return ctx.rho / ref if ref else 1.0


def isa_density_factor(ctx):
    """rho1/rho0 d'ANSI/ISA-75.01.01-2002 (eq. 1 p. 14 ; p. 13 : rho0 = eau a
    15 degC), applique a tout fluide, eau chaude comprise (VB6)."""
    from ThermodynamicCycles.Hydraulic.GeneralValve import rho_eau_15C
    return ctx.rho / rho_eau_15C()


def _signed(m, dp_abs):
    return math.copysign(dp_abs, m) if m != 0.0 else 0.0


class PipeElement(Element):
    """Tuyau droit : Darcy-Weisbach de StraightPipe + rho.g.dz (dz = montee
    dans le sens from -> to, m).

    VALIDATION (09/12/2026, VA99) : Crane TP-410 (2009), Example 7-10 p. 7-6
    (relu ; 400 ft de 6" Sch 80, 90 000 lb/h de vapeur a 600 psig / 850 F) :
    Re 3,65e6 retrouve a 2 % ; dP conduite 32,0 psi pour 31,3 avec le f = 0,015
    de Crane (A-26) et le v de sa table A-18 (+2,2 %, ecart du seul f :
    Swamee-Jain sur acier 0,046 mm). Test : test/Hydraulic/test_element_conduite_crane_7_10.py.
    """

    def __init__(self, L, d, K=0.046e-3, dz=0.0, roughness='Considered',
                 name=None):
        from ThermodynamicCycles.Hydraulic import StraightPipe
        self.L, self.d, self.K, self.dz = float(L), float(d), float(K), float(dz)
        self.roughness = roughness
        self.name = name or 'pipe L=%gm d=%gmm' % (self.L, self.d * 1000)
        self._pipe = StraightPipe.Object()
        self._pipe.Inlet.callback = None
        self._pipe.Outlet.callback = None
        self.area = math.pi * self.d ** 2 / 4.0

    def friction_dp(self, m, ctx):
        V = abs(m) / (ctx.rho * self.area)
        if V == 0.0:
            return 0.0
        Re = ctx.rho * V * self.d / ctx.mu
        return self._pipe.calculate_pressure_loss(
            self.L, self.d, ctx.rho, V, Re, self.roughness, self.K)

    def dp(self, m, ctx):
        return _signed(m, self.friction_dp(m, ctx)) + ctx.rho * G * self.dz

    def reynolds(self, m, ctx):
        V = abs(m) / (ctx.rho * self.area)
        return ctx.rho * V * self.d / ctx.mu

    def velocity(self, m, ctx):
        return m / (ctx.rho * self.area)


class LocalLossElement(Element):
    """Perte singuliere zeta . rho V^2 / 2, V dans le diametre d."""

    def __init__(self, zeta, d, name=None):
        self.zeta, self.d = float(zeta), float(d)
        self.area = math.pi * self.d ** 2 / 4.0
        self.name = name or 'K=%g d=%gmm' % (self.zeta, self.d * 1000)

    def dp(self, m, ctx):
        V = m / (ctx.rho * self.area)
        return _signed(m, self.zeta * 0.5 * ctx.rho * V ** 2)


class _SilentPort:
    """Port de sortie MUET pour un modele pilote hors reseau.

    Un `FluidPort` recalcule TOUTES ses proprietes (flashs CoolProp) et
    reconstruit un DataFrame a CHAQUE ecriture de P. Un element de branche est
    evalue des centaines de fois par la resolution de Newton : y brancher un
    vrai port de sortie couterait des milliers d'appels, pour une pression dont
    le solveur ne fait rien -- la pression aval d'une branche est celle du
    RESEAU, pas celle du modele isole. Ce port encaisse donc les ecritures du
    modele sans effet de bord.
    """

    def __init__(self):
        self.P = None
        self.h = None
        self.F = None
        self.fluid = None
        self.callback = None


class ModelLossElement(Element):
    """Singularite portee par un MODELE `ThermodynamicCycles.Hydraulic`, dont le
    zeta est RE-EVALUE a chaque debit.

    POURQUOI PAS UN `LocalLossElement` A ZETA FIGE
    ----------------------------------------------
    Le zeta de ces singularites depend du Reynolds : 120/Re pour le papillon
    rectangulaire, 22/Re (ou k'_Re) pour une grille sous Re = 1e3, terme
    visqueux 360.(1-eps)^2/(eps^3.Re1) pour un lit de grains -- ou il DOMINE.
    Figer le coefficient sur un etat d'essai serait exactement l'approximation
    silencieuse que ce depot s'interdit.

    COMMENT LE MODELE VOIT LE BON REYNOLDS
    --------------------------------------
    Le modele est instancie UNE fois, hors reseau, sur un etat d'essai (fluide,
    P, T ci-dessous) : il en tire sa propre masse volumique et sa propre
    viscosite par CoolProp. A chaque appel, le debit qu'on lui donne est mis a
    l'echelle par mu_essai / mu_reseau. Comme

        Re = rho.V.L / mu = m.L / (A.mu)

    ne depend PAS de rho, le modele travaille alors exactement au Reynolds du
    reseau, quel que soit l'ecart entre le fluide d'essai et celui du reseau.
    Le zeta obtenu est ensuite applique a la masse volumique et a la vitesse DU
    RESEAU -- jamais a celles de l'etat d'essai.

    LIMITE ASSUMEE : cette equivalence suppose que le zeta du modele ne depend
    du debit QUE par le Reynolds (c'est le cas des sept modeles concernes). Un
    modele dont le coefficient dependrait aussi de rho (compressibilite,
    cavitation) ne peut pas etre porte par cet element.
    """

    def __init__(self, model, fluid='water', T_K=293.15, P_test=3.0e5,
                 name=None):
        self.model = model
        self.name = name or model.__class__.__module__.rsplit('.', 1)[-1]
        # le reseau ne lit que le zeta du modele et gere lui-meme la masse
        # volumique (constante, controlee par _check_constant_density) : pas
        # d'adaptation au fluide dans le modele porte
        model.FLUID_REGIME_ADAPT = False
        model.Inlet.callback = None
        model.Inlet.fluid = fluid
        model.Inlet.h = ThermoPropsSI('H', 'P', P_test, 'T', T_K, fluid)
        model.Inlet.P = P_test
        model.Inlet.callback = None
        model.Outlet = _SilentPort()
        model.Inlet.F = 1.0
        model.calculate()
        mu = getattr(model, 'mu', None)
        if mu is None:
            mu = getattr(model, 'eta', None)
        # mu_test = 0 : le modele n'utilise pas la viscosite (zeta purement
        # geometrique). L'echelle de debit est alors sans objet, pas approchee.
        self.mu_test = float(mu) if mu else 0.0
        self.area = self._model_area(model)

    @staticmethod
    def _model_area(model):
        """Section de reference du modele (m2).

        Deux familles coexistent dans `Hydraulic` : les singularites Idel'chik
        publient `A`, les robinetteries Crane (GateValve, GlobeValve,
        BallValve, ButterflyValve, CheckValve) publient seulement `d_hyd` et
        rapportent leur zeta a la section circulaire correspondante (voir
        leur `calculate`). Crash-test 2026-09-24 : sans ce second cas, AUCUNE
        vanne a boisseau/opercule/papillon ne pouvait entrer dans un reseau
        (AttributeError sur `A`).
        """
        area = getattr(model, 'A', None)
        if area is not None:
            return float(area)
        # d_hyd : robinetteries Crane ; d : Orifice (zeta_total rapporte a la
        # section DE L'ORIFICE, voir Orifice.calculate)
        for attr in ('d_hyd', 'd'):
            d = getattr(model, attr, None)
            if d is not None and float(d) > 0:
                return math.pi * float(d) ** 2 / 4.0
        raise AttributeError(
            "%s : ni `A`, ni `d_hyd`, ni `d` -- section de reference inconnue, le "
            "modele ne peut pas etre porte par ModelLossElement"
            % model.__class__.__module__)

    def _evaluate(self, m, ctx):
        """Place le modele au Reynolds du reseau pour le debit `m`."""
        scale = (self.mu_test / ctx.mu) if self.mu_test > 0 else 1.0
        # Les robinetteries passent en mode << inverse >> (Inlet.P recalcule
        # depuis Outlet.P) des que Outlet.P est renseigne : on remet le port
        # muet a zero pour rester en mode direct, a pression d'essai fixe.
        self.model.Outlet.P = None
        self.model.Inlet.F = abs(m) * scale
        self.model.calculate()

    def zeta(self, m, ctx):
        if m == 0.0:
            return 0.0
        self._evaluate(m, ctx)
        ksi = getattr(self.model, 'ksi_loc', None)
        for attr in ('zeta', 'zeta_total'):
            if ksi is None:
                ksi = getattr(self.model, attr, None)
        if ksi is None:
            raise AttributeError("%s : ni `ksi_loc`, ni `zeta`, ni `zeta_total` apres calculate()"
                                 % self.model.__class__.__module__)
        return float(ksi)

    def dp(self, m, ctx):
        if m == 0.0:
            return 0.0
        V = abs(m) / (ctx.rho * self.area)
        return _signed(m, self.zeta(m, ctx) * 0.5 * ctx.rho * V ** 2)

    def velocity(self, m, ctx):
        return m / (ctx.rho * self.area)

    def reynolds(self, m, ctx):
        """Reynolds DU MODELE (sa longueur caracteristique, pas la notre : un
        lit de grains le rapporte au grain, pas au diametre de colonne)."""
        if m == 0.0:
            return 0.0
        self._evaluate(m, ctx)
        re = getattr(self.model, 'Re', None)
        if re is None:
            re = getattr(self.model, 'Re1', None)
        return float(re) if re is not None else None


#: Conversions vers les unites de la formule publiee (pieds, ft3/s).
_M_EN_PIEDS = 3.280839895
_M3S_EN_FT3S = 35.31466672


class HazenWilliamsPipeElement(Element):
    """Conduite d'EAU selon Hazen-Williams, pour comparer a la litterature.

    Le depot calcule ses pertes par Darcy-Weisbach, qui est plus general (tout
    fluide, tout regime). Hazen-Williams ne vaut que pour l'eau en regime
    turbulent, mais c'est la formule dans laquelle les reseaux d'eau et de
    protection incendie sont PUBLIES -- et donc la seule facon de confronter le
    solveur a une repartition de debit publiee (limite ecrite en it. 8 :
    << aucune source detenue ne publie un reseau maille resolu >>).

    Formule, telle qu'imprimee -- E. Shashi Menon, *Piping Calculations
    Manual*, McGraw-Hill, 2010, **eq. (1.30), p.20** :

        h = 4,73 . L . (Q/C)^1,852 / D^4,87

    avec h en PIEDS de colonne d'eau, L et D en PIEDS, Q en ft3/s, C sans
    dimension (Table 1.3 : 130-140 pour les metaux lisses, 150 pour le PVC,
    100 pour la fonte ancienne).

    L'element travaille en SI et convertit : garder la formule dans ses unites
    d'origine rend la citation VERIFIABLE, la ou un coefficient SI recopie de
    memoire ne le serait pas.
    """

    #: Constante et exposants de l'equation (1.30), non negociables.
    COEFFICIENT = 4.73
    EXPOSANT_DEBIT = 1.852
    EXPOSANT_DIAMETRE = 4.87

    def __init__(self, L, d, C=130.0, name=None):
        if C <= 0:
            raise ValueError('facteur C de Hazen-Williams doit etre > 0')
        self.L, self.d, self.C = float(L), float(d), float(C)
        self.area = math.pi * self.d ** 2 / 4.0
        self.name = name or 'conduite HW L=%gm d=%gmm C=%g' % (
            self.L, self.d * 1000, self.C)

    def head_loss_ft(self, debit_m3s):
        """Perte de charge en PIEDS, eq. (1.30) appliquee telle quelle."""
        L_ft = self.L * _M_EN_PIEDS
        d_ft = self.d * _M_EN_PIEDS
        Q_ft3s = abs(float(debit_m3s)) * _M3S_EN_FT3S
        return (self.COEFFICIENT * L_ft
                * (Q_ft3s / self.C) ** self.EXPOSANT_DEBIT
                / d_ft ** self.EXPOSANT_DIAMETRE)

    def dp(self, m, ctx):
        if m == 0.0:
            return 0.0
        debit_volumique = abs(m) / ctx.rho
        hauteur_m = self.head_loss_ft(debit_volumique) / _M_EN_PIEDS
        return _signed(m, ctx.rho * G * hauteur_m)

    def velocity(self, m, ctx):
        return m / (ctx.rho * self.area)


class DuctElement(Element):
    """Gaine aeraulique droite : perte lineaire (+ singuliere xi) du modele
    Aeraulic/StraightPipe (Haaland ou Colebrook, epsilon ASHRAE 2021 ch.21
    Table 1 par defaut). Le reseau porte rho et mu (air) : construire
    HydraulicNetwork(rho=1.2, mu=1.8e-5) -- le solveur est le meme, seules les
    proprietes changent. Sections : circulaire (d), rectangulaire (a, b) ou
    oblongue (shape='oblong', a, b)."""

    def __init__(self, L, d=None, a=None, b=None, shape=None, epsilon=0.00009,
                 friction_model='haaland', xi=0.0, name=None):
        from ThermodynamicCycles.Aeraulic import StraightPipe as AeraulicPipe  # classe (re-export)
        self.L = float(L)
        self._duct = AeraulicPipe()
        self._duct.Inlet.callback = None
        self._duct.Outlet.callback = None
        self._duct.L = self.L
        self._duct.epsilon = float(epsilon)
        self._duct.friction_model = friction_model
        self._duct.xi_singular = float(xi)
        if d is not None:
            self._duct.shape = 'circular'
            self._duct.d_hyd = float(d)
            label = 'D=%gmm' % (float(d) * 1000)
        else:
            if a is None or b is None:
                raise ValueError("DuctElement : donner d (rond) ou a et b (rectangulaire/oblong)")
            self._duct.shape = shape or 'rectangular'
            self._duct.a, self._duct.b = float(a), float(b)
            label = '%gx%gmm' % (float(a) * 1000, float(b) * 1000)
        self.name = name or 'gaine L=%gm %s' % (self.L, label)

    def _run(self, m, ctx):
        d = self._duct
        d.rho_override, d.mu_override = ctx.rho, ctx.mu
        d.Inlet.F = abs(m)
        d.Inlet.P = None
        d.calculate()
        return d

    def dp(self, m, ctx):
        if m == 0.0:
            return 0.0
        return _signed(m, self._run(m, ctx).delta_P)

    def velocity(self, m, ctx):
        return self._run(m, ctx).u if m != 0.0 else 0.0

    def gradient(self, m, ctx):
        """Perte lineaire par metre (Pa/m), signe du debit ignore."""
        return self._run(m, ctx).j_linear if m != 0.0 else 0.0

    @property
    def d_hyd(self):
        return self._duct.d_hyd

    def section(self):
        """Section de la gaine : pi.d2/4 (rond) ou a.b (rectangulaire)."""
        d = self._duct
        if d.a is not None and d.b is not None:
            return float(d.a) * float(d.b)
        return math.pi * float(d.d_hyd) ** 2 / 4.0


class CurvedBendElement(Element):
    """Coude courbe, Idel'chik Diagramme 6.1 (CurvedBend.zeta_curved_bend).

    VALIDATION (09/12/2026, VA98) : zeta du reseau = fonction du composant
    `CurvedBend` (validee sur Idel'chik 2008 Diag. 6.1 p. 424-426) a 1e-12,
    3 debits. Test : test/Hydraulic/test_elements_reseau_herites_idelchik.py.
    """

    def __init__(self, d, r_over_d=1.5, angle_deg=90.0, K=0.046e-3,
                 correlation='idelchik', count=1, name=None,
                 apply_reynolds_factor=True):
        self.d, self.r_over_d = float(d), float(r_over_d)
        self.angle_rad = math.radians(float(angle_deg))
        self.K, self.correlation, self.count = float(K), correlation, int(count)
        # Echappatoire documentee : un coude a R0/D0 > 2 tombant dans la bande
        # 3e3 < Re < 1e4 n'a PAS de A2 publie et leve `OutOfTableError`. Le
        # poser a False assume zeta_qu + zeta_fr sans correction de Reynolds.
        self.apply_reynolds_factor = bool(apply_reynolds_factor)
        self.area = math.pi * self.d ** 2 / 4.0
        self.name = name or '%d coude(s) R/D=%g %g deg d=%gmm' % (
            self.count, self.r_over_d, angle_deg, self.d * 1000)
        self.last = None

    def dp(self, m, ctx):
        from ThermodynamicCycles.Hydraulic import CurvedBend
        V = abs(m) / (ctx.rho * self.area)
        if V == 0.0:
            return 0.0
        Re = ctx.rho * V * self.d / ctx.mu
        k_d = self.K / self.d
        lam = CurvedBend._swamee_jain(Re, k_d)
        res = CurvedBend.zeta_curved_bend(
            self.angle_rad, self.r_over_d, Re, lam, rel_roughness=k_d,
            correlation=self.correlation,
            apply_reynolds_factor=self.apply_reynolds_factor)
        self.last = res
        return _signed(m, self.count * res['ksi_total'] * 0.5 * ctx.rho * V ** 2)


class CoilElement(Element):
    """Serpentin lisse, Idel'chik Diagramme 6.2 (Coil.zeta_coil).

    Au-dela de R0/D0 = 3 il n'y a plus de singularite : la perte est un
    frottement majore, `zeta = lambda_el . L_dev / Dh`. `turns` compte les
    spires (1 spire = 2.pi) ; `angle_deg` sert pour un angle quelconque.

    VALIDATION (09/12/2026, VA98) : zeta du reseau = `Coil.zeta_coil`
    (validee sur Idel'chik 2008 Diag. 6.2 p. 426-428) a 1e-12. Test : test/Hydraulic/test_elements_reseau_herites_idelchik.py.
    """

    def __init__(self, d, r_over_d=5.0, turns=None, angle_deg=None,
                 K=0.0015e-3, section='circular', aspect_ratio=None,
                 lambda_source='auto', count=1, name=None):
        if turns is None and angle_deg is None:
            turns = 1.0
        self.d, self.r_over_d = float(d), float(r_over_d)
        self.angle_rad = (2.0 * math.pi * float(turns) if turns is not None
                          else math.radians(float(angle_deg)))
        self.K, self.count = float(K), int(count)
        self.section, self.aspect_ratio = section, aspect_ratio
        self.lambda_source = lambda_source
        self.area = math.pi * self.d ** 2 / 4.0
        self.name = name or '%d serpentin(s) R/D=%g %.0f deg d=%gmm' % (
            self.count, self.r_over_d, math.degrees(self.angle_rad),
            self.d * 1000)
        self.last = None

    def dp(self, m, ctx):
        from ThermodynamicCycles.Hydraulic import Coil
        V = abs(m) / (ctx.rho * self.area)
        if V == 0.0:
            return 0.0
        Re = ctx.rho * V * self.d / ctx.mu
        res = Coil.zeta_coil(
            self.angle_rad, self.r_over_d, Re, section=self.section,
            aspect_ratio=self.aspect_ratio,
            lambda_source=self.lambda_source,
            rel_roughness=self.K / self.d)
        self.last = res
        return _signed(m, self.count * res['ksi_total'] * 0.5 * ctx.rho * V ** 2)


class EdgedBendElement(Element):
    """Coude vif, Idel'chik 2008 Diagr. 6.7 p. 433 (meme calcul que
    EdgedBend.Object, independant de Re). ``zeta_model`` : 'idelchik_6_7'
    (defaut depuis le 09/12/2026, VB5) = C1 . A . zeta_loc lus dans les tables ;
    'historique' = 0.95 sin^2(delta/2) + 2.05 sin^4(delta/2), ancien defaut
    conserve au bit pres.

    VALIDATION (09/12/2026, VA98 puis VB5) : meme fonction que le composant
    (`zeta_coude_vif_idelchik`), donc statut herite de `EdgedBend.Object`.
    Test : test/Hydraulic/test_elements_reseau_herites_idelchik.py.
    """

    def __init__(self, d, angle_deg=90.0, count=1, name=None, zeta_model='idelchik_6_7',
                 a0_over_b0=None):
        self.d, self.count = float(d), int(count)
        if zeta_model == 'idelchik_6_7':
            from ThermodynamicCycles.Hydraulic.EdgedBend import zeta_coude_vif_idelchik
            self.zeta = zeta_coude_vif_idelchik(float(angle_deg), a0_over_b0)
        elif zeta_model == 'historique':
            s = math.sin(math.radians(float(angle_deg)) / 2.0)
            self.zeta = 0.95 * s ** 2 + 2.05 * s ** 4
        else:
            raise ValueError("zeta_model %r inconnu ('idelchik_6_7' ou 'historique')."
                             % (zeta_model,))
        self.zeta_model = zeta_model
        self.area = math.pi * self.d ** 2 / 4.0
        self.name = name or '%d coude(s) vif(s) %g deg d=%gmm' % (
            self.count, angle_deg, self.d * 1000)

    def dp(self, m, ctx):
        V = m / (ctx.rho * self.area)
        return _signed(m, self.count * self.zeta * 0.5 * ctx.rho * V ** 2)


class AshraeFittingElement(Element):
    """Singularite AERAULIQUE comme element nodal (item 14b).

    Enveloppe generique de tout modele derivant de
    `Aeraulic._singular_base.SingularLossBase` : coude vif ASHRAE
    (`EdgedBend`), registre a lames (`BladeDamper`), registre iris
    (`IrisDamper`), filtre (`Filter`), obstruction (`Obstruction`). Le modele
    porte la source -- ASHRAE Handbook Fundamentals, ch. 21 (Duct Design), dont
    les codes de singularite sont tabules dans `ashrae_fittings.json` et
    `ashrae_elbow_factors.json`. L'element ne recalcule rien : il branche.

    C'est ce qui manquait pour que le solveur nodal traite un reseau aeraulique
    complet -- `DuctElement` couvrait les gaines droites depuis l'it. 9, les
    singularites restaient hors du reseau.

        AshraeFittingElement('EdgedBend', d=0.315, code='CD3-1', count=2)
        AshraeFittingElement('Filter', d=0.4, delta_P_nominal=150.0)

    Le reseau doit porter les proprietes de l'air :
    `HydraulicNetwork(rho=1.2, mu=1.8e-5)`.

    `count` repete la singularite a l'identique (n coudes de meme section).
    Tout parametre inconnu du modele leve : une faute de frappe ne doit pas
    etre silencieusement ignoree.
    """

    #: Modeles aerauliques acceptes, par nom de module.
    MODELES = ('EdgedBend', 'BladeDamper', 'IrisDamper', 'Filter',
               'Obstruction')

    def __init__(self, modele, d=None, a=None, b=None, shape=None, count=1,
                 name=None, **parametres):
        from importlib import import_module

        if isinstance(modele, str):
            if modele not in self.MODELES:
                raise ValueError(
                    "modele aeraulique inconnu : %r ; attendu l'un de %s"
                    % (modele, ', '.join(self.MODELES)))
            module = import_module('ThermodynamicCycles.Aeraulic.%s' % modele)
            self._fitting = module.Object()
            self._modele = modele
        else:
            self._fitting = modele
            self._modele = type(modele).__module__.rsplit('.', 1)[-1]

        self.count = int(count)
        if self.count < 1:
            raise ValueError("count doit etre >= 1, recu %r" % (count,))

        self._fitting.Inlet.callback = None
        self._fitting.Outlet.callback = None

        if d is not None:
            self._fitting.shape = shape or 'circular'
            self._fitting.d_hyd = float(d)
            label = 'D=%gmm' % (float(d) * 1000)
        elif a is not None and b is not None:
            self._fitting.shape = shape or 'rectangular'
            self._fitting.a, self._fitting.b = float(a), float(b)
            label = '%gx%gmm' % (float(a) * 1000, float(b) * 1000)
        else:
            raise ValueError(
                "AshraeFittingElement : donner d (rond) ou a et b "
                "(rectangulaire)")

        for cle, valeur in parametres.items():
            if not hasattr(self._fitting, cle):
                raise ValueError(
                    "parametre inconnu pour %s : %r" % (self._modele, cle))
            setattr(self._fitting, cle, valeur)

        self._section = (math.pi * float(d) ** 2 / 4.0 if d is not None
                         else float(a) * float(b))
        self.name = name or '%s x%d %s' % (self._modele, self.count, label)

    def section(self):
        return self._section

    def _run(self, m, ctx):
        f = self._fitting
        f.rho_override = ctx.rho
        f.Inlet.F = abs(m)
        f.Inlet.P = None
        f.calculate()
        return f

    def dp(self, m, ctx):
        if m == 0.0:
            return 0.0
        return _signed(m, self.count * self._run(m, ctx).delta_P)

    def velocity(self, m, ctx):
        return self._run(m, ctx).u if m != 0.0 else 0.0

    def xi(self, m=None, ctx=None):
        """Coefficient de perte du modele, quand il en expose un.

        `Filter` n'en a pas (sa loi est un rapport de debits eleve a une
        puissance) : la methode leve plutot que d'inventer une equivalence.
        """
        if not hasattr(self._fitting, 'xi'):
            raise AttributeError(
                "%s n'expose pas de coefficient xi" % self._modele)
        return self._fitting.xi()

    @property
    def modele(self):
        return self._modele

    @property
    def fitting(self):
        """Le modele enveloppe, pour lire son `df` apres resolution."""
        return self._fitting


class KvElement(Element):
    """dp = (Q_m3h / Kv)^2 . 1e5 (definition du Kv, eau).

    VALIDATION (09/12/2026, VA100) : Crane TP-410 (2009) Example 7-27 p. 7-18
    (250 gpm, S = 0,978, Cv 78,98 a Fp = 1), Kv = 0,865 Cv (Fisher CVH 2001
    ch. 5 p. 113), densite relative de Fisher (p. 111) : dp 9,8 psi retrouve a
    0,5 %. Test : test/Hydraulic/test_elements_kv_crane_7_27.py.
    """

    #: True : rho1/rho0 d'ISA-75.01.01 pour tout fluide (`isa_density_factor`) ;
    #: False : `kv_density_factor` (1 pour l'eau), calcul historique.
    densite_relative = False

    def __init__(self, Kv, name=None):
        self.Kv = float(Kv)
        if self.Kv <= 0:
            raise ValueError("Kv doit etre > 0, recu %r" % (Kv,))
        self.name = name or 'Kv=%g' % self.Kv

    def dp(self, m, ctx):
        Q = abs(m) / ctx.rho * 3600.0
        factor = isa_density_factor(ctx) if self.densite_relative else kv_density_factor(ctx)
        return _signed(m, factor * (Q / self.Kv) ** 2 * 1.0e5)


class HeatExchangeElement(KvElement):
    """Charge thermique d'un circuit (12/11/2026) : une resistance hydraulique
    en Kv qui ECHANGE DE LA CHALEUR avec l'exterieur -- un atelier, une
    batterie, un emetteur, vus du reseau.

    Hydraulique : dp = (Q / Kv)^2 . 1e5, comme tout `KvElement`.

    Thermique : premier principe en regime permanent, sans travail,
    h_sortie = h_entree + Q_th / m. Trois consignes (`mode`) :

        'power'               `value` = puissance CEDEE par le fluide (W) ;
                              negative = le fluide est chauffe
        'delta_t'             `value` = chute de temperature (K) ; negative =
                              echauffement
        'outlet_temperature'  `value` = temperature de sortie (K)
        'ua'                  `value` = UA (W/K) d'un emetteur qui cede sa
                              chaleur a une ambiance a `T_ambient` (K) :
                              P = eps . m . (h_entree - h(T_ambient)),
                              eps = 1 - exp(-NUT), NUT = UA / (m . cp_moyen)
                              -- limite C* = 0 de la relation eps-NUT,
                              Shah & Sekulic 2003, Table 3.3 p.128, prise
                              dans `HEX.TwoStreamSteadyHEX` (pas recopiee)

    Les trois dernieres dependent de l'etat d'entree : la chaleur est calculee
    sur les ENTHALPIES (CoolProp) ; le cp moyen de 'ua' est le rapport
    (h_entree - h_ambiance) / (T_entree - T_ambiance), pas une constante.

    QUELLE CONSIGNE CHOISIR. Une puissance ou une chute de temperature
    IMPOSEE ne depend pas de la temperature de l'eau recue : dans une boucle
    qui recircule sur elle-meme (depart alimente par son propre retour, via
    un bypass), il n'existe alors AUCUN regime permanent -- l'eau perd 20 K a
    chaque tour, sans fin. Le bilan le constate et le dit. Seule 'ua' (et
    'outlet_temperature') s'eteint quand l'eau refroidit : c'est la consigne
    a retenir des qu'un circuit peut recevoir de l'eau de retour.

    Le reseau reste hydrauliquement ISOTHERME : rho et mu sont ceux de la
    source. Le bilan thermique est un post-traitement des debits resolus ;
    l'effet de la temperature sur les pertes de charge n'est PAS reboucle.
    """

    MODES = ('power', 'delta_t', 'outlet_temperature', 'ua')
    #: ecart eau / ambiance (K) sous lequel la consigne 'ua' n'echange rien
    UA_MIN_DELTA_T = 1.0e-3
    CITATION_UA = ('shah_sekulic_2003', dict(chapter=3, table='3.3', page=128,
                                             note="limite C* = 0 : eps = 1 - exp(-NUT)"))

    def __init__(self, Kv, mode='power', value=0.0, name=None, T_ambient=None):
        if mode not in self.MODES:
            raise ValueError("mode inconnu %r ; attendu %s" % (mode, ' | '.join(self.MODES)))
        super().__init__(Kv, name=name or 'charge thermique Kv=%g' % float(Kv))
        self.mode, self.value = mode, float(value)
        if mode == 'outlet_temperature' and not self.value > 0.0:
            raise ValueError("temperature de sortie en kelvins > 0 requise, recu %r"
                             % (value,))
        self.T_ambient = None if T_ambient is None else float(T_ambient)
        if mode == 'ua':
            if not self.value > 0.0:
                raise ValueError("UA > 0 requis (W/K), recu %r" % (value,))
            if self.T_ambient is None or not self.T_ambient > 0.0:
                raise ValueError("temperature d'ambiance en kelvins > 0 requise "
                                 "pour la consigne 'ua', recu %r" % (T_ambient,))

    @property
    def citation(self):
        """Source de la relation eps-NUT de la consigne 'ua'."""
        from ThermodynamicCycles.References import cite
        key, kwargs = self.CITATION_UA
        return cite(key, **kwargs)

    @property
    def state_dependent(self):
        """La chaleur depend-elle de l'etat d'entree (bilan a iterer) ?"""
        return self.mode != 'power'

    def heat_to_fluid_W(self, m_abs, h_in, P_in, fluid, P_out=None):
        """Chaleur RECUE par le fluide (W ; < 0 pour une charge qui preleve),
        au debit `m_abs` (kg/s), pour l'enthalpie d'entree `h_in` (J/kg).

        Les temperatures de consigne sont celles qu'un thermometre lirait :
        l'entree a `P_in`, la sortie a `P_out` (pression apres la perte de
        charge de l'element ; `P_in` par defaut). La chaleur dissipee par le
        frottement -- 0,02 K par bar dans l'eau -- est donc dans le bilan,
        pas en plus de la consigne."""
        if self.mode == 'power':
            return -self.value
        if self.mode == 'ua':
            from ThermodynamicCycles.HEX.TwoStreamSteadyHEX import effectiveness_counterflow
            T_in = ThermoPropsSI('T', 'P', P_in, 'H', h_in, fluid)
            # Eau a la temperature de l'ambiance (a 1 mK pres) : rien a
            # echanger. Le seuil evite un cp moyen 0/0 ; la chaleur ecartee
            # est bornee par m . cp . 1 mK (4 W par kg/s d'eau).
            if m_abs <= 0.0 or abs(T_in - self.T_ambient) < self.UA_MIN_DELTA_T:
                return 0.0
            h_amb = ThermoPropsSI('H', 'P', P_in if P_out is None else P_out,
                                  'T', self.T_ambient, fluid)
            cp_mean = (h_in - h_amb) / (T_in - self.T_ambient)
            if not cp_mean > 0.0:
                raise ValueError("%s : cp moyen non positif entre %.2f K et l'ambiance "
                                 "%.2f K (changement de phase ?)"
                                 % (self.name, T_in, self.T_ambient))
            eps = effectiveness_counterflow(self.value / (m_abs * cp_mean), 0.0)
            return -eps * m_abs * (h_in - h_amb)
        if self.mode == 'delta_t':
            T_in = ThermoPropsSI('T', 'P', P_in, 'H', h_in, fluid)
            T_out = T_in - self.value
        else:
            T_out = self.value
        h_out = ThermoPropsSI('H', 'P', P_in if P_out is None else P_out, 'T', T_out, fluid)
        return m_abs * (h_out - h_in)


class ControlValveElement(KvElement):
    """Vanne de regulation a Kv effectif : Kv = Kvs . f(ouverture), avec la
    caracteristique de GeneralValve ('equal_percentage' : courbe historique
    a constante 3.5 -- source non tracee, voir GeneralValve -- ou 'linear').
    dp = (Q / Kv_eff)^2 . (rho1/rho0) . 1e5, comme GeneralValve.Object.calculate()
    (`densite_relative=False` : ancien calcul, rapport omis pour l'eau).

    VALIDATION (09/12/2026, VA100) -- PARTIELLE : pleine ouverture, Crane
    Ex. 7-27 p. 7-18 retrouve a 0,5 % (meme loi que `KvElement`). La
    caracteristique d'ouverture (constante 3,5 de l'egal-pourcentage) reste
    sans source tracee, comme dans `GeneralValve`. Test : test/Hydraulic/test_elements_kv_crane_7_27.py.
    """

    def __init__(self, Kvs, opening=1.0, characteristic='equal_percentage', name=None,
                 densite_relative=True):
        from ThermodynamicCycles.Hydraulic import GeneralValve
        self.densite_relative = bool(densite_relative)
        self.Kvs, self.opening = float(Kvs), float(opening)
        self.characteristic = characteristic
        if characteristic == 'equal_percentage':
            curve = GeneralValve.Object._equal_percentage_curve
        elif characteristic == 'linear':
            curve = GeneralValve.Object._linear_curve
        else:
            raise ValueError("characteristic inconnue %r ; attendu "
                             "'equal_percentage' | 'linear'" % (characteristic,))
        self._curve = curve
        kv_eff = self.Kvs * curve(self.opening)
        super().__init__(max(kv_eff, 1e-9),
                         name=name or 'vanne reg. Kvs=%g ouv=%.0f%%' % (self.Kvs, 100 * self.opening))
        self.Kv_effective = kv_eff

    #: ouverture minimale retenue : une vanne a 0 % n'a plus de Kv (branche
    #: a isoler), ce que la regulation ne doit pas provoquer en cours de calcul.
    MIN_OPENING = 1e-3

    def set_opening(self, opening):
        """Change l'ouverture (0..1) en cours de simulation -- par exemple sous
        l'action d'un regulateur PID. Le nom de l'element ne change pas."""
        self.opening = min(1.0, max(self.MIN_OPENING, float(opening)))
        self.Kv_effective = self.Kvs * self._curve(self.opening)
        self.Kv = max(self.Kv_effective, 1e-9)


class ThreeWayValveElement(KvElement):
    """UNE voie d'une vanne 3 voies `Valve3Way.Object` (2026-09-24).

    La loi est celle du modele a ports, reutilisee telle quelle
    (`Valve3Way._kv_from_opening`) -- caracteristique lineaire,
    egal-pourcentage, parabolique, ouverture rapide ou table fabricant :

        voie 'direct' (AB-A)  : Kv = Kvs        . phi(alpha)
        voie 'bypass' (AB-B)  : Kv = Kvs_bypass . phi(1 - alpha)

    Dans le reseau nodal, une vanne 3 voies est un NOEUD (la voie commune AB)
    et ses deux voies sont des elements poses sur les deux branches qui y
    arrivent (melange) ou qui en partent (repartition). La repartition des
    debits entre les voies est donc un RESULTAT du solveur, pas une donnee --
    la ou le modele a ports l'impose par `alpha` (debit F.(1-alpha) en
    decharge).

    `closed` : la voie est fermee au sens du modele (Kv plancher de
    `_kv_from_opening`, 1e-6 m3/h) -- l'appelant l'isole alors (debit nul)
    plutot que de laisser une resistance de 1e18 Pa/(kg/s)^2 au solveur.
    """

    WAYS = ('direct', 'bypass')
    KV_FLOOR = 1.0e-6          # plancher de Valve3Way._kv_from_opening

    def __init__(self, valve, way, name=None):
        if way not in self.WAYS:
            raise ValueError("voie %r inconnue ; attendu 'direct' | 'bypass'" % (way,))
        self.valve, self.way = valve, way
        self.alpha = max(0.0, min(1.0, float(valve.alpha)))
        if way == 'direct':
            kv = valve._kv_from_opening(self.alpha, kvs=valve.Kvs)
        else:
            kv = valve._kv_from_opening(1.0 - self.alpha, kvs=valve._kvs_bypass())
        self.closed = kv <= self.KV_FLOOR * 1.000001
        super().__init__(kv, name=name or 'V3V %s alpha=%.2f Kv=%.3g' % (way, self.alpha, kv))

    @classmethod
    def pair(cls, valve, name=None):
        """(voie directe, voie bypass) d'une meme vanne."""
        return (cls(valve, 'direct', name=name and name + ' direct'),
                cls(valve, 'bypass', name=name and name + ' bypass'))


class CheckValveElement(Element):
    """Clapet anti-retour : perte singuliere dans le sens from -> to, debit
    NUL dans l'autre sens.

    POURQUOI UN ELEMENT DEDIE (crash-test 2026-09-24)
    ------------------------------------------------
    Un `LocalLossElement` est SYMETRIQUE : deux pompes inegales en parallele,
    chacune << protegee >> par son clapet, faisaient refouler 48 m3/h a
    contre-sens dans la plus faible, avec un statut `converged=True`. Aucun
    element du solveur n'empechait le retour.

    FORMULATION : ENSEMBLE ACTIF, SANS FUITE FICTIVE
    ------------------------------------------------
    L'element porte seulement la loi du clapet OUVERT (zeta fourni, ou
    re-evalue au debit par un modele `CheckValve.Object` via `model=`).
    L'etat ouvert/ferme est decide par `HydraulicNetwork.solve` :
      1. resolution clapets ouverts ;
      2. toute branche a clapet dont le debit est NEGATIF est fermee : son
         debit est impose a ZERO (exactement, pas de regularisation) ;
      3. un clapet ferme dont la pression amont depasse ce que la branche
         demande a debit nul est rouvert ;
      4. on recommence jusqu'a ce que l'ensemble des clapets fermes ne
         change plus.
    Une premiere version par << resistance inverse 1e10 fois plus grande >>
    faisait diverger Newton des qu'une pompe etait a l'arret : la loi
    quadratique a une derivee nulle en m = 0, precisement la ou se trouve la
    solution d'un clapet ferme.

    VALIDATION (09/12/2026, VA97) : clapet OUVERT porte par un
    `CheckValve.Object` en mode 'crane' : le zeta du reseau est celui de Crane
    TP-410 (2009) p. A-27/A-28 (battant 2" : 100 f_T = 1,9), a 1e-9, a tout
    debit (test/Hydraulic/test_element_clapet_crane.py). Fermeture et
    reouverture : confrontees a EPANET 2.2 (Net1-3, pompes a clapet,
    test/Reference/test_epanet_net1_net2_net3.py) -- reference LOGICIELLE.
    """

    def __init__(self, zeta=None, d=None, model=None, name=None):
        self.model_element = None
        if model is not None:
            self.model_element = ModelLossElement(model, name=name)
            self.area = self.model_element.area
            self.zeta = None
            self.d = math.sqrt(4.0 * self.area / math.pi)
        else:
            if zeta is None or d is None:
                raise ValueError("clapet : donner (zeta, d) ou model=")
            self.zeta, self.d = float(zeta), float(d)
            if self.zeta <= 0 or self.d <= 0:
                raise ValueError("clapet : zeta et d doivent etre > 0 (recu %r, %r)" % (zeta, d))
            self.area = math.pi * self.d ** 2 / 4.0
        self.name = name or ('clapet zeta=%g' % self.zeta if self.zeta else 'clapet')
        self.closed = False          # decide par HydraulicNetwork.solve

    @classmethod
    def from_model(cls, model, name=None):
        """Clapet porte par un `CheckValve.Object` configure (type, d_hyd,
        source) : son zeta direct est re-evalue au debit du reseau."""
        return cls(model=model, name=name)

    def dp(self, m, ctx):
        if self.model_element is not None:
            return self.model_element.dp(m, ctx)
        V = abs(m) / (ctx.rho * self.area)
        return _signed(m, self.zeta * 0.5 * ctx.rho * V * V)


class DpRegulatorElement(Element):
    """Regulateur de pression differentielle (STAP / STAM d'IMI TA, ou tout
    regulateur << delta p constant >>) place dans une branche.

    Il maintient la perte de charge du RESTE de la branche (le circuit
    regule : emetteur, vanne de reglage, tuyauteries) egale a `setpoint_pa`,
    tant que la pression disponible le permet ; sinon il est pleinement
    ouvert et ne vaut plus que sa perte propre dp_open = (Q / Kv_max)^2 . 1e5.

        dp_reg = max( dp_open(m),  (p_from - p_to) - setpoint )

    C'est une equation continue par morceaux : le solveur nodal la resout
    comme n'importe quelle perte, en lui fournissant la tete de branche
    p_from - p_to via FlowContext.heads. Hors resolution (heads absent) ou
    a debit inverse, l'element vaut dp_open. La documentation IMI TA
    (STAP_PN25 / STAM, deja citee par TA_Valve) decrit ce comportement :
    consigne maintenue dans la plage, vanne ouverte en dessous.
    `regulating` dit dans quel regime le dernier calcul s'est fait.

    PRISE DE PRESSION DEPORTEE (`sensed=(noeud_a, noeud_b)`)
    --------------------------------------------------------
    Sans `sensed`, le circuit regule est le RESTE DE LA BRANCHE. C'est faux
    des que le regulateur protege un SOUS-RESEAU -- le cas normal d'un STAP
    en pied de colonne, dont le capillaire est pique sur l'aller et le corps
    pose sur le retour. Crash-test 2026-09-24 : un STAP a 0,40 bar place en
    tete d'un atelier a deux postes en parallele laissait 2,59 bar sur les
    postes, sans rien signaler (le << reste de branche >> n'etait qu'un
    tuyau de 20 m).
    Avec `sensed`, la grandeur reglee est p(noeud_a) - p(noeud_b), n'importe
    ou dans le reseau. Le solveur resout la complementarite

        x = (p_from - p_to) - pertes_du_reste - dp_open   >= 0  (etranglement)
        y = consigne - (p_a - p_b)                        >= 0
        x . y = 0            -> residu de branche : min(x, y)

    (fonction min des problemes de complementarite) : soit le regulateur
    etrangle et tient la consigne (y = 0), soit il est grand ouvert et la
    pression reglee lui est inferieure (x = 0).
    """

    def __init__(self, setpoint_pa, kv_max, name=None, sensed=None):
        self.setpoint = float(setpoint_pa)
        if self.setpoint < 0:
            raise ValueError("setpoint_pa doit etre >= 0, recu %r" % (setpoint_pa,))
        self.kv_max = float(kv_max)
        if self.kv_max <= 0:
            raise ValueError("kv_max doit etre > 0, recu %r" % (kv_max,))
        if sensed is not None:
            sensed = tuple(sensed)
            if len(sensed) != 2 or sensed[0] == sensed[1]:
                raise ValueError("sensed doit etre un couple de deux noeuds "
                                 "distincts, recu %r" % (sensed,))
        self.sensed = sensed
        self.name = name or 'regulateur dp=%.2f bar Kvmax=%g' % (self.setpoint / 1e5, self.kv_max)
        self.regulating = None
        self.dp_open = None
        self.last_dp = None
        self.controlled_dp = None    # p_a - p_b constate (Pa), mode `sensed`

    def sensed_dp_regulated(self, m, ctx, head, dp_rest):
        """Perte absorbee en mode `sensed`, a solution (ou iteration) courante :
        tout ce que la branche ne consomme pas ailleurs, mais au moins dp_open."""
        self.dp_open = self.open_dp(m, ctx)
        a, b = self.sensed
        if a in ctx.pressures and b in ctx.pressures:
            self.controlled_dp = ctx.pressures[a] - ctx.pressures[b]
        if m <= 0.0 or head is None:
            self.regulating = False
            self.last_dp = _signed(m, self.dp_open)
            return self.last_dp
        throttle = head - dp_rest
        # 1 Pa : en deca, l'etranglement n'est pas distinguable du grand ouvert
        self.regulating = throttle - self.dp_open > 1.0
        self.last_dp = max(self.dp_open, throttle)
        return self.last_dp

    def complementarity_residual(self, m, ctx, head, dp_rest):
        """Residu min(x, y) de la branche (Pa) -- voir la docstring de classe."""
        x = head - dp_rest - self.open_dp(m, ctx)
        if m <= 0.0:
            return x
        a, b = self.sensed
        y = self.setpoint - (ctx.pressures[a] - ctx.pressures[b])
        return min(x, y)

    def open_dp(self, m, ctx):
        Q = abs(m) / ctx.rho * 3600.0
        return kv_density_factor(ctx) * (Q / self.kv_max) ** 2 * 1.0e5

    def dp(self, m, ctx):
        # sans tete de branche : pleinement ouvert
        return _signed(m, self.open_dp(m, ctx))

    def dp_regulated(self, m, ctx, head, dp_rest):
        self.dp_open = self.open_dp(m, ctx)
        if m <= 0.0 or head is None:
            self.regulating = False
            self.last_dp = _signed(m, self.dp_open)
            return self.last_dp
        wanted = head - self.setpoint          # ce qu'il faut absorber pour tenir la consigne
        self.regulating = wanted > self.dp_open
        self.last_dp = max(self.dp_open, wanted)
        return self.last_dp


class ControlledValveElement(Element):
    """Vanne AUTOMATIQUE de consigne absolue : PRV, PSV ou FCV (2026-11-09).

    Les trois vannes de regulation d'EPANET absentes de la bibliotheque :

    * ``'PRV'`` reducteur de pression : tient la pression JUSTE EN AVAL de la
      vanne a ``setpoint`` (Pa absolus), sinon grand ouvert ;
    * ``'PSV'`` maintien de pression amont : tient la pression JUSTE EN AMONT
      de la vanne a ``setpoint`` (Pa absolus), sinon grand ouvert ;
    * ``'FCV'`` limiteur de debit : limite le debit a ``setpoint`` (kg/s),
      sinon grand ouvert.

    Grand ouvert, la vanne ne vaut que sa perte propre
    dp_open = (Q / Kv_max)^2 . 1e5 (definition du Kv, comme `KvElement`).

    FORMULATION : la complementarite de `DpRegulatorElement(sensed=...)`,
    deja eprouvee (STAP du crash-test d'usine, anneau de chaleur urbain) :

        x = (p_from - p_to) - pertes_du_reste - dp_open   >= 0  (etranglement)
        y = ecart a la consigne                            >= 0
        x . y = 0      -> residu de branche : min(x, y)

    avec y = consigne - p_aval_vanne (PRV), p_amont_vanne - consigne (PSV),
    debit_consigne - debit (FCV, en kg/s). La pression juste en aval de la
    vanne est p_to + pertes des elements qui la SUIVENT dans la branche, juste
    en amont p_from - pertes des elements qui la PRECEDENT : la vanne n'a pas
    a etre seule sur sa branche.

    DEBIT INVERSE, comme EPANET 2.2 (hydstatus.c, prvstatus/psvstatus/
    fcvstatus) : PRV et PSV se FERMENT (boucle d'ensemble actif des clapets de
    `HydraulicNetwork.solve`, sans fuite fictive) ; la FCV est grande ouverte
    (etat XFCV d'EPANET : << ouverte, ne peut pas fournir le debit >>).

    ECARTS DECLARES A EPANET (hydcoeffs.c prvcoeff/psvcoeff/fcvcoeff) :
    EPANET fixe la charge du noeud aval par une penalite 1e8 et decide de
    l'etat ACTIVE/OPEN/CLOSED par des bandes d'hysteresis (Htol, Qtol) ; ici
    l'etat est le RESULTAT de la complementarite, sans tolerance. EPANET
    refuse une PRV/PSV/FCV raccordee a une bache ou a une autre vanne de
    consigne en serie (project.c valvecheck) ; ce n'est pas impose ici.
    """

    KINDS = ('PRV', 'PSV', 'FCV')

    def __init__(self, kind, setpoint, kv_max, name=None):
        kind = str(kind).upper()
        if kind not in self.KINDS:
            raise ValueError("vanne %r inconnue ; attendu 'PRV' | 'PSV' | 'FCV'" % (kind,))
        self.kind = kind
        self.setpoint = float(setpoint)
        if self.setpoint < 0:
            raise ValueError("consigne %s negative : %r" % (kind, setpoint))
        self.kv_max = float(kv_max)
        if self.kv_max <= 0:
            raise ValueError("kv_max doit etre > 0, recu %r" % (kv_max,))
        unit = 'kg/s' if kind == 'FCV' else 'bar'
        value = self.setpoint if kind == 'FCV' else self.setpoint / 1e5
        self.name = name or '%s consigne %g %s Kvmax=%g' % (kind, value, unit, self.kv_max)
        #: PRV et PSV se ferment a debit inverse ; la FCV non (XFCV d'EPANET)
        self.blocks_reverse_flow = kind in ('PRV', 'PSV')
        self.closed = False          # decide par HydraulicNetwork.solve
        self.regulating = None
        self.dp_open = None
        self.last_dp = None
        self.controlled_value = None  # pression (Pa) ou debit (kg/s) constate

    def open_dp(self, m, ctx):
        Q = abs(m) / ctx.rho * 3600.0
        return kv_density_factor(ctx) * (Q / self.kv_max) ** 2 * 1.0e5

    def dp(self, m, ctx):
        # hors resolution (pas de pressions nodales) : grand ouvert
        return _signed(m, self.open_dp(m, ctx))

    def _gap(self, m, p_from, p_to, dp_before, dp_after):
        """Ecart a la consigne y (Pa, ou kg/s pour la FCV), et la grandeur reglee."""
        if self.kind == 'PRV':
            value = p_to + dp_after
            return self.setpoint - value, value
        if self.kind == 'PSV':
            value = p_from - dp_before
            return value - self.setpoint, value
        return self.setpoint - m, m

    def complementarity_residual(self, m, ctx, p_from, p_to, dp_before, dp_after):
        """Residu min(x, y) de la branche, en bar (en kg/s pour y de la FCV)."""
        x = (p_from - p_to - dp_before - dp_after - self.open_dp(m, ctx)) / 1.0e5
        if m <= 0.0:
            return x                      # grand ouvert (ou ferme par l'ensemble actif)
        y, _ = self._gap(m, p_from, p_to, dp_before, dp_after)
        return min(x, y if self.kind == 'FCV' else y / 1.0e5)

    def regulated_dp(self, m, ctx, p_from, p_to, dp_before, dp_after):
        """Perte absorbee a solution courante : tout ce que la branche ne
        consomme pas ailleurs, mais au moins dp_open."""
        self.dp_open = self.open_dp(m, ctx)
        _, self.controlled_value = self._gap(m, p_from, p_to, dp_before, dp_after)
        if m <= 0.0:
            self.regulating = False
            self.last_dp = _signed(m, self.dp_open)
            return self.last_dp
        throttle = p_from - p_to - dp_before - dp_after
        self.regulating = throttle - self.dp_open > 1.0     # 1 Pa
        self.last_dp = max(self.dp_open, throttle)
        return self.last_dp


class EmitterElement(Element):
    """Emetteur : buse, sprinkler, orifice de lavage ou fuite (2026-11-09).

        Q = C . p^gamma        Q en m3/s, p en m de colonne de fluide

    C'est la loi d'EPANET 2.2 (hydcoeffs.c emittercoeffs / emitterheadloss),
    ou l'emetteur est une conduite VIRTUELLE vers une reserve virtuelle a la
    cote du noeud. Meme construction ici : poser cet element sur une branche
    allant du noeud a un noeud a pression ATMOSPHERIQUE ; la perte de la
    branche est alors la pression relative du noeud,

        dp = rho . g . (Q / C)^(1/gamma)      (Pa, signee)

    `gamma` (exposant) vaut 0,5 pour un orifice (EPANET : EMITTER EXPONENT,
    defaut 0,5). Comme EPANET 2.2, le debit inverse n'est PAS interdit (la
    loi est impaire) ; EPANET 2.3 ajoute l'option qui l'interdit.
    """

    def __init__(self, C, gamma=0.5, name=None, law='head'):
        self.C, self.gamma = float(C), float(gamma)
        if self.C <= 0:
            raise ValueError("coefficient d'emetteur C doit etre > 0, recu %r" % (C,))
        if not 0.0 < self.gamma <= 1.0:
            raise ValueError("exposant d'emetteur hors de ]0 ; 1] : %r" % (gamma,))
        if law not in ('head', 'k_factor'):
            raise ValueError("loi d'emetteur %r inconnue ; attendu 'head' | 'k_factor'" % (law,))
        #: 'head'     : Q (m3/s) = C . h^gamma, h en m de fluide (EPANET) ;
        #: 'k_factor' : Q (L/min) = K . p^gamma, p en bar (catalogues de buses
        #:              et de sprinklers), independant de la masse volumique.
        self.law = law
        self.name = name or 'emetteur C=%g gamma=%g' % (self.C, self.gamma)

    @classmethod
    def k_factor(cls, K_lmin_bar, gamma=0.5, name=None):
        """Buse ou sprinkler de facteur K : Q (L/min) = K . p(bar)^gamma, la
        donnee des catalogues constructeurs (gamma = 0,5 : orifice)."""
        return cls(K_lmin_bar, gamma, law='k_factor',
                   name=name or 'buse K=%g L/min/bar^%g' % (K_lmin_bar, gamma))

    @classmethod
    def orifice(cls, area_m2, Cd, name=None):
        """Fuite ou orifice de Torricelli, Q = Cd . A . sqrt(2 g h) : l'emetteur
        a gamma = 0,5 et C = Cd . A . sqrt(2 g). C'est le modele de fuite de
        WNTR (sim/models/constraint.py leak_constraint). `Cd` n'a PAS de
        valeur par defaut : il depend de la forme de l'orifice et doit etre
        fourni avec sa source."""
        area_m2, Cd = float(area_m2), float(Cd)
        if area_m2 <= 0 or not 0.0 < Cd <= 1.0:
            raise ValueError("orifice : aire > 0 et Cd dans ]0 ; 1] requis, recu %r, %r"
                             % (area_m2, Cd))
        return cls(Cd * area_m2 * math.sqrt(2.0 * G), 0.5,
                   name=name or 'orifice A=%.3g m2 Cd=%g' % (area_m2, Cd))

    def dp(self, m, ctx):
        Q = abs(m) / ctx.rho
        if self.law == 'k_factor':
            return _signed(m, 1.0e5 * (Q * 60000.0 / self.C) ** (1.0 / self.gamma))
        return _signed(m, ctx.rho * G * (Q / self.C) ** (1.0 / self.gamma))


class TAValveElement(KvElement):
    """Vanne d'equilibrage IMI TA : Kv lu dans TA_Valve (DN + nombre de tours).
    dp = (Q / Kv)^2 . (rho1/rho0) . 1e5, comme TA_Valve.Object.calculate()
    (`densite_relative=False` : ancien calcul, rapport omis pour l'eau)."""

    def __init__(self, dn, nb_tours, name=None, densite_relative=True):
        from ThermodynamicCycles.Hydraulic import TA_Valve
        self.densite_relative = bool(densite_relative)
        v = TA_Valve.Object()
        v.Inlet.callback = None
        v.Outlet.callback = None
        v.dn, v.nb_tours = dn, float(nb_tours)
        self.dn, self.nb_tours = dn, float(nb_tours)
        self._valve = v
        super().__init__(v.get_kv_value(), name=name or '%s %g tours' % (dn, nb_tours))

    def turns_table(self):
        """Table constructeur [(tours, Kv)] de ce DN, triee par tours."""
        key = self.dn if isinstance(self.dn, str) else 'DN%s' % self.dn
        return sorted((float(t), float(k)) for t, k in self._valve.kv_values[key])

    def set_turns(self, nb_tours):
        """Change le reglage (equilibrage, `Hydraulic.TAValveOptim`). Le Kv est
        relu dans la table par `TA_Valve.get_kv_value` ; le nom de l'element
        ne change pas."""
        self.nb_tours = float(nb_tours)
        self._valve.nb_tours = self.nb_tours
        self.Kv = float(self._valve.get_kv_value())


class PumpElement(Element):
    """Pompe centrifuge : HMT(Q) interpolee par le polynome de degre n-1 passant
    par les n points (X_F en m3/h, Y_hmt en m) -- meme interpolation exacte que
    Pump.Object (regression polynomiale de degre n-1 sur n points).

    dp = -rho . g . H(Q) : un GAIN. Pour m <= 0 (debit inverse) : -rho.g.H(0),
    signale par `reversed_flow`. Hors de [min X_F, max X_F] : `extrapolated`.

    VARIATION DE VITESSE (`omega` / `omega_ref`)
    --------------------------------------------
    La courbe fournie est celle de `omega_ref` ; a `omega`, elle est
    transposee par le theoreme de Rateau -- q_V ~ omega, E ~ omega^2 -- via
    `pump_hydraulics.transpose_speed` (TI B 4 402, 1991, p.7). La
    transposition est faite UNE FOIS a la construction, sur les points, avant
    l'ajustement : transposer le polynome ajuste reviendrait au meme pour les
    deux premiers exposants, mais pas pour un appel ulterieur, et le fait
    sur les POINTS est ce que la source decrit.

    ⚠️ `cavitating=True` fait LEVER `CavitationError` : la cavitation invalide
    les lois de similitude (B 4 402, p.11). Reduire la vitesse rapproche
    justement du seuil -- c'est la ou une transposition muette ferait le plus
    de degats.
    """

    #: Ce que mesure la courbe de rendement `Y_eta` :
    #: 'shaft' -- rendement de la POMPE seule (puissance a l'arbre, defaut) ;
    #: 'electrical' -- rendement du GROUPE moto-pompe (puissance electrique
    #: absorbee, P1 des catalogues de groupes monoblocs et circulateurs).
    ETA_BASES = ('shaft', 'electrical')

    def __init__(self, X_F, Y_hmt, name='pompe', omega=None, omega_ref=None,
                 cavitating=False, Y_eta=None, running=True, npsh_required=None,
                 eta_basis='shaft', eta_motor=None, eta_drive=None):
        # PUISSANCE ELECTRIQUE ABSORBEE (12/11/2026)
        # * eta_basis='shaft' : P_elec = P_arbre / (eta_motor . eta_drive),
        #   Crane TP-410 eq. 5-9 (`pump_hydraulics.electrical_power`). Sans
        #   rendement moteur -- ou sans rendement variateur pour une pompe a
        #   vitesse variable -- elle est None : aucune valeur n'est supposee.
        # * eta_basis='electrical' : la courbe EST celle du groupe ;
        #   P_elec = rho.g.Q.H / eta, et la puissance a l'arbre est inconnue.
        # ECART CONNU, NON CHIFFRE : rendements moteur et variateur CONSTANTS
        # (leur baisse a charge et vitesse reduites n'est pas modelisee,
        # source non detenue) ; en base 'electrical', la similitude conserve
        # le rendement du groupe comme s'il etait celui de la pompe. Le gain
        # electrique d'une baisse de vitesse est donc un MAJORANT.
        if eta_basis not in self.ETA_BASES:
            raise ValueError("eta_basis : %r attendu parmi %r" % (eta_basis, self.ETA_BASES))
        for label, eta in (("moteur", eta_motor), ("variateur", eta_drive)):
            if eta is not None and not 0.0 < float(eta) <= 1.0:
                raise ValueError("rendement %s dans ]0 ; 1], recu %r" % (label, eta))
        self.eta_basis = eta_basis
        self.eta_motor = None if eta_motor is None else float(eta_motor)
        self.eta_drive = None if eta_drive is None else float(eta_drive)
        self.electrical_power_W = None
        X_F = [float(x) for x in X_F]
        Y_hmt = [float(y) for y in Y_hmt]
        if len(X_F) != len(Y_hmt) or len(X_F) < 2:
            raise ValueError("X_F et Y_hmt doivent avoir la meme longueur >= 2")

        # POMPE A L'ARRET (crash-test 2026-09-24) : aucun moyen n'existait
        # d'arreter une pompe de secours. `omega=0` RESTE refuse (Rateau ne
        # dit rien a vitesse nulle, contrat verrouille par
        # test_une_vitesse_nulle_ou_negative_est_refusee) : c'est `running`
        # qui arrete la pompe. A l'arret, elle ne fournit AUCUNE hauteur ; ce
        # qu'elle oppose a un debit la traversant n'est pas modelise (roue
        # libre, source non detenue).
        # RETOUR D'EAU (decision de Zoheir, 12/11/2026 -- corrige a la source) :
        # une pompe a l'arret NE SE LAISSE PAS traverser a contre-sens, comme
        # une pompe reelle munie de son clapet de refoulement. Voir la
        # propriete `blocks_reverse_flow`. Avant, sans CheckValveElement dans
        # la branche, la pompe en service d'un groupe en parallele refoulait
        # a travers l'autre (155 m3/h sur une chaufferie a deux pompes
        # primaires), ce que `diagnose` signalait sans l'empecher.
        self.running = bool(running)

        self.omega_ref, self.omega = omega_ref, omega
        self.speed_ratio = 1.0
        # courbe de REFERENCE (celle de omega_ref), gardee pour pouvoir
        # changer de vitesse apres coup (`set_speed_ratio`)
        self._ref_curve = (list(X_F), list(Y_hmt))
        if omega is not None or omega_ref is not None:
            if omega is None or omega_ref is None:
                raise ValueError(
                    "variation de vitesse : omega ET omega_ref sont requis "
                    "(la courbe fournie est celle de omega_ref). Recu "
                    "omega=%r, omega_ref=%r" % (omega, omega_ref))
            from ThermodynamicCycles.Pump import pump_hydraulics
            transpose = pump_hydraulics.transpose_speed(
                omega_ref, omega, flows=X_F, heads=Y_hmt,
                cavitating=cavitating)
            X_F, Y_hmt = transpose['flows'], transpose['heads']
            self.speed_ratio = float(omega) / float(omega_ref)

        self.X_F = X_F
        self.Y_hmt = Y_hmt
        self._poly = np.poly1d(np.polyfit(self.X_F, self.Y_hmt, len(self.X_F) - 1))
        # Rendement : meme interpolation exacte (degre n-1) que Pump.Object,
        # sur les points DEJA transposes en debit (le rendement se conserve
        # en similitude, B 4 402 p.7 -- seul son abscisse se deplace).
        self.Y_eta = None
        self._poly_eta = None
        if Y_eta is not None:
            Y_eta = [float(e) for e in Y_eta]
            if len(Y_eta) != len(self.X_F):
                raise ValueError("Y_eta doit avoir la longueur de X_F")
            if not all(0.0 < e <= 1.0 for e in Y_eta):
                raise ValueError("Y_eta : rendements dans ]0 ; 1], recu %r" % (Y_eta,))
            self.Y_eta = Y_eta
            self._poly_eta = np.poly1d(np.polyfit(self.X_F, Y_eta, len(self.X_F) - 1))
        self.npsh_required = None if npsh_required is None else float(npsh_required)
        self.name = name
        self.extrapolated = False
        self.reversed_flow = False
        self.deadhead = False
        self.head_m = None
        self.Q_m3h = None
        self.eta = None
        self.hydraulic_power_W = None
        self.shaft_power_W = None

    @property
    def variable_speed(self):
        """Vrai si la pompe a ete declaree a vitesse variable (`omega_ref`)."""
        return self.omega_ref is not None

    def set_speed_ratio(self, ratio):
        """Met la pompe a `ratio` x sa vitesse de reference (12/11/2026).

        La courbe de REFERENCE est re-transposee par les lois de similitude
        (theoreme de Rateau, TI B 4 402, 1991, p.7 :  q_V ~ omega,
        E ~ omega^2, donc P ~ omega^3 a rendement conserve) -- la meme
        transposition, sur les memes points, qu'a la construction. Sert a un
        optimiseur qui cherche la vitesse ; `ratio` <= 0 est refuse par
        `transpose_speed`.

        Reserve a `PumpElement` lui-meme, declare avec `omega`/`omega_ref` :
        les courbes derivees (loi de puissance, multipoint) retravaillent
        leurs points a la construction et ne sont pas re-transposables ici."""
        if type(self) is not PumpElement:
            raise NotImplementedError(
                "%s : changement de vitesse apres construction non implemente "
                "(courbe par points de PumpElement seulement)" % type(self).__name__)
        if self.omega_ref is None:
            raise ValueError("pompe %s : pas de vitesse de reference (omega_ref), la "
                             "variation de vitesse n'est pas activee" % self.name)
        from ThermodynamicCycles.Pump import pump_hydraulics
        omega = float(ratio) * float(self.omega_ref)
        transpose = pump_hydraulics.transpose_speed(
            self.omega_ref, omega, flows=self._ref_curve[0], heads=self._ref_curve[1])
        self.X_F, self.Y_hmt = transpose['flows'], transpose['heads']
        self._poly = np.poly1d(np.polyfit(self.X_F, self.Y_hmt, len(self.X_F) - 1))
        if self.Y_eta is not None:
            self._poly_eta = np.poly1d(np.polyfit(self.X_F, self.Y_eta, len(self.X_F) - 1))
        self.omega, self.speed_ratio = omega, float(ratio)

    def efficiency(self, Q_m3h):
        """Rendement a Q (m3/h), ou None si aucune courbe n'est fournie.
        Hors courbe, le polynome peut sortir de ]0 ; 1] : on rend alors None
        plutot qu'un rendement fabrique."""
        if self._poly_eta is None:
            return None
        eta = float(self._poly_eta(Q_m3h))
        return eta if 0.0 < eta <= 1.0 else None

    def head(self, Q_m3h):
        return float(self._poly(max(0.0, Q_m3h)))

    def shutoff_head(self):
        """Hauteur a debit nul -- le << shutoff point >> de Volk (2005, p.141),
        d'ou part la construction de la courbe combinee."""
        return self.head(0.0)

    def flow_at_head(self, head_m, tol=1e-10):
        """Debit (m3/h) que la pompe donne a la hauteur `head_m`.

        L'inverse de `head()`, par dichotomie sur [0, max X_F]. C'est ce que
        la construction graphique de Volk lit sur la courbe : << the flow on
        curve A at that head >> (2005, p.141).

        Rend 0 au-dessus de la hauteur a debit nul -- une pompe ne refoule pas
        contre une hauteur qu'elle ne sait pas produire. C'est cette
        convention qui fait que la courbe combinee de deux pompes INEGALES
        << suit la courbe A pendant un moment >> (Volk, p.144), au lieu de
        prolonger la petite pompe dans un domaine ou elle n'existe pas.

        Au-dela du dernier point de la courbe (hauteur plus basse que
        `head(max X_F)`), le debit est BORNE a max X_F : le polynome y
        extrapolerait en degre n-1, sans borne. Le signalement reste le role
        de `extrapolated`, ici on ne fabrique pas de point hors courbe.
        """
        head_m = float(head_m)
        if head_m >= self.shutoff_head():
            return 0.0
        q_max = max(self.X_F)
        if head_m <= self.head(q_max):
            return q_max
        bas, haut = 0.0, q_max
        while haut - bas > tol:
            milieu = 0.5 * (bas + haut)
            if self.head(milieu) > head_m:
                bas = milieu
            else:
                haut = milieu
        return 0.5 * (bas + haut)

    def dp(self, m, ctx):
        Q = m / ctx.rho * 3600.0
        self.reversed_flow = m < 0.0
        # pompe EN MARCHE a debit nul : clapet ferme ou vanne fermee au refoulement
        self.deadhead = self.running and m == 0.0
        self.Q_m3h = Q
        self.electrical_power_W = None
        if not self.running:
            self.extrapolated = False
            self.head_m = 0.0
            self.eta = self.hydraulic_power_W = self.shaft_power_W = None
            return 0.0
        self.extrapolated = not (min(self.X_F) <= Q <= max(self.X_F))
        self.head_m = self.head(Q)
        self.hydraulic_power_W = G * max(m, 0.0) * self.head_m
        self.eta = self.efficiency(Q)
        absorbed = self.hydraulic_power_W / self.eta if self.eta else None
        if self.eta_basis == 'electrical':
            self.shaft_power_W, self.electrical_power_W = None, absorbed
        else:
            self.shaft_power_W = absorbed
            drive = self.eta_drive if self.variable_speed else 1.0
            if absorbed is not None and self.eta_motor and drive:
                from ThermodynamicCycles.Pump import pump_hydraulics
                self.electrical_power_W = pump_hydraulics.electrical_power(
                    absorbed, self.eta_motor, drive)
        return -ctx.rho * G * self.head_m


# Defini sur la classe de base : vaut pour toutes les pompes du solveur.
def _pump_blocks_reverse_flow(self):
    """Vrai quand la pompe est a l'ARRET : sa branche se ferme a debit inverse.
    `HydraulicNetwork.solve` traite cet attribut par son ensemble actif (debit
    impose a ZERO exactement, comme pour un `CheckValveElement`) ; le sens
    direct reste libre, sans hauteur fournie. Une pompe EN MARCHE refoulee
    par le reseau n'est pas concernee : ce cas reste signale par `diagnose`."""
    return not self.running


PumpElement.blocks_reverse_flow = property(_pump_blocks_reverse_flow)


class PowerCurvePumpElement(PumpElement):
    """Pompe a courbe H = a - b . Q^c (2026-11-09), la << power function >>
    d'EPANET 2.2 (input3.c powercurve, input2.c updatepumpparams) :

    * 3 points (0, h0), (q1, h1), (q2, h2) :
          a = h0,  c = ln((h0-h2)/(h0-h1)) / ln(q2/q1),  b = (h0-h1) / q1^c ;
      refusee si c <= 0 ou c > 20 (bornes d'EPANET) ou si H ne decroit pas ;
    * 1 point (q1, h1) : convention d'EPANET, h0 = 1,33334 . h1 et
      (q2, h2) = (2 . q1, 0) -- une CONVENTION de logiciel, pas une mesure :
      a n'employer que faute de courbe constructeur.

    Q en m3/h, H en m. La similitude de vitesse (`omega`/`omega_ref`) est
    appliquee aux POINTS avant l'ajustement, comme `PumpElement` : c'est
    exactement la mise a l'echelle d'EPANET (a . s^2, b . s^(2-c)).
    Le polynome de degre n-1 de la classe mere n'est pas utilise.
    """

    #: convention d'EPANET 2.2 pour une courbe a UN point (input2.c)
    SINGLE_POINT_SHUTOFF = 1.33334
    SINGLE_POINT_RUNOUT = 2.0

    def __init__(self, X_F, Y_hmt, name='pompe', **kw):
        X = [float(x) for x in X_F]
        Y = [float(y) for y in Y_hmt]
        if len(X) == 1:
            if kw.get('Y_eta') is not None:
                raise ValueError("courbe a 1 point : pas de courbe de rendement "
                                 "(elle n'aurait qu'un point)")
            X = [0.0, X[0], self.SINGLE_POINT_RUNOUT * X[0]]
            Y = [self.SINGLE_POINT_SHUTOFF * Y[0], Y[0], 0.0]
        if len(X) != 3 or X[0] != 0.0:
            raise ValueError("loi de puissance : 1 point, ou 3 points dont le premier "
                             "a debit nul (0, h0) ; recu Q = %r" % (X_F,))
        super().__init__(X, Y, name=name, **kw)
        _, q1, q2 = self.X_F
        h0, h1, h2 = self.Y_hmt
        if not (0.0 < q1 < q2 and h0 > h1 > h2):
            raise ValueError("loi de puissance : il faut 0 < q1 < q2 et h0 > h1 > h2, "
                             "recu Q=%r H=%r" % (self.X_F, self.Y_hmt))
        c = math.log((h0 - h2) / (h0 - h1)) / math.log(q2 / q1)
        if not 0.0 < c <= 20.0:
            raise ValueError("loi de puissance : exposant c = %.4g hors de ]0 ; 20] "
                             "(borne d'EPANET)" % c)
        self.a, self.b, self.c = h0, (h0 - h1) / q1 ** c, c

    def head(self, Q_m3h):
        return self.a - self.b * max(0.0, Q_m3h) ** self.c


class PiecewisePumpElement(PumpElement):
    """Pompe a courbe MULTIPOINT (2026-11-09) : H(Q) affine par morceaux entre
    les points, segments extremes PROLONGES -- la courbe << custom >>
    d'EPANET 2.2 (hydcoeffs.c curvecoeff). Debits strictement croissants et
    hauteurs strictement decroissantes (erreur 227 d'EPANET sinon).

    A preferer au polynome de degre n-1 de `PumpElement` des que la courbe a
    plus de 3 ou 4 points : un polynome de haut degre ondule entre ses points.
    """

    def __init__(self, X_F, Y_hmt, name='pompe', **kw):
        X = [float(x) for x in X_F]
        Y = [float(y) for y in Y_hmt]
        if len(X) < 2:
            raise ValueError("courbe multipoint : 2 points au moins")
        if any(b <= a for a, b in zip(X, X[1:])):
            raise ValueError("courbe multipoint : debits strictement croissants, recu %r" % (X,))
        if any(b >= a for a, b in zip(Y, Y[1:])):
            raise ValueError("courbe multipoint : hauteurs strictement decroissantes "
                             "(erreur 227 d'EPANET), recu %r" % (Y,))
        super().__init__(X, Y, name=name, **kw)

    def head(self, Q_m3h):
        Q = max(0.0, Q_m3h)
        X, Y = self.X_F, self.Y_hmt
        i = 0
        while i < len(X) - 2 and Q > X[i + 1]:
            i += 1
        slope = (Y[i + 1] - Y[i]) / (X[i + 1] - X[i])
        return Y[i] + slope * (Q - X[i])


class ConstantPowerPumpElement(PumpElement):
    """Pompe a PUISSANCE HYDRAULIQUE constante (2026-11-09), la pompe
    << POWER >> d'EPANET 2.2 (input2.c : H = 8,814 . HP / Q en unites US,
    c'est-a-dire P = rho . g . Q . H) :

        H = P / (rho . g . Q)        dp = -P / Q_v = -P . rho / m   (Pa)

    Modele d'avant-projet, quand la seule donnee est une puissance. Hyperbole
    infinie a debit nul : en deca de `m_min` (kg/s, regularisation NUMERIQUE,
    pas une grandeur physique), la loi est prolongee par sa tangente -- comme
    EPANET borne le gradient (hydcoeffs.c pumpcoeff, CONST_HP). Un regime qui
    s'etablit sous `m_min` le signale (`extrapolated`).
    """

    def __init__(self, power_W, name='pompe', running=True, m_min=1.0e-3,
                 npsh_required=None):
        self.power_W = float(power_W)
        if self.power_W <= 0:
            raise ValueError("puissance > 0 requise, recu %r" % (power_W,))
        self.m_min = float(m_min)
        if self.m_min <= 0:
            raise ValueError("m_min > 0 requis, recu %r" % (m_min,))
        self.running = bool(running)
        self.omega = self.omega_ref = None
        self.speed_ratio = 1.0
        self.X_F, self.Y_hmt = [0.0, float('inf')], [float('inf'), 0.0]
        self.Y_eta = self._poly_eta = None
        self.npsh_required = None if npsh_required is None else float(npsh_required)
        self.name = name
        self.extrapolated = self.reversed_flow = self.deadhead = False
        self.head_m = self.Q_m3h = self.eta = None
        self.hydraulic_power_W = self.shaft_power_W = None
        self._rho = None

    def _gain_pa(self, m, rho):
        """Gain de pression (Pa) : P.rho/m, tangente prolongee sous m_min."""
        m0 = self.m_min
        if m >= m0:
            return self.power_W * rho / m
        return self.power_W * rho * (2.0 * m0 - m) / (m0 * m0)

    def head(self, Q_m3h):
        if self._rho is None:
            raise ValueError("pompe a puissance constante : hauteur indefinie "
                             "avant un calcul (masse volumique inconnue)")
        return self._gain_pa(Q_m3h * self._rho / 3600.0, self._rho) / (self._rho * G)

    def shutoff_head(self):
        return float('inf')

    def flow_at_head(self, head_m, tol=1e-10):
        if self._rho is None:
            raise ValueError("pompe a puissance constante : masse volumique inconnue")
        return self.power_W / (self._rho * G * float(head_m)) * 3600.0

    def dp(self, m, ctx):
        self._rho = ctx.rho
        self.Q_m3h = m / ctx.rho * 3600.0
        self.reversed_flow = m < 0.0
        self.deadhead = self.running and m == 0.0
        if not self.running:
            self.extrapolated = False
            self.head_m = 0.0
            self.hydraulic_power_W = self.shaft_power_W = None
            return 0.0
        self.extrapolated = m < self.m_min
        gain = self._gain_pa(m, ctx.rho)
        self.head_m = gain / (ctx.rho * G)
        self.hydraulic_power_W = G * max(m, 0.0) * self.head_m
        return -gain


class HeadLossCurveElement(Element):
    """Vanne a COURBE DE PERTE (2026-11-09), la GPV d'EPANET 2.2 (hydcoeffs.c
    gpvcoeff) : perte de charge h(Q) affine par morceaux entre les points
    d'une courbe (constructeur, essai), segments extremes prolonges.
    Q en m3/h (debits strictement croissants), h en m ; dp = rho.g.h signe.
    """

    def __init__(self, X_Q, Y_h, name=None):
        X = [float(x) for x in X_Q]
        Y = [float(y) for y in Y_h]
        if len(X) != len(Y) or len(X) < 2:
            raise ValueError("courbe de perte : 2 points au moins, de meme longueur")
        if any(b <= a for a, b in zip(X, X[1:])):
            raise ValueError("courbe de perte : debits strictement croissants, recu %r" % (X,))
        # VB34 (23/12/2026) : le signe d'une perte negative etait perdu, et une
        # courbe decroissante rendait un debit sans message
        if any(y < 0.0 for y in Y):
            raise ValueError("courbe de perte : pertes >= 0 requises, recu %r" % (Y,))
        if any(b < a for a, b in zip(Y, Y[1:])):
            raise ValueError("courbe de perte : une perte de charge ne diminue pas quand "
                             "le debit augmente, recu %r" % (Y,))
        self.X, self.Y = X, Y
        self.name = name or 'courbe de perte (%d points)' % len(X)

    def head_loss(self, Q_m3h):
        X, Y = self.X, self.Y
        i = 0
        while i < len(X) - 2 and Q_m3h > X[i + 1]:
            i += 1
        return Y[i] + (Y[i + 1] - Y[i]) / (X[i + 1] - X[i]) * (Q_m3h - X[i])

    def dp(self, m, ctx):
        Q = abs(m) / ctx.rho * 3600.0
        return _signed(m, ctx.rho * G * self.head_loss(Q))


class PressureBreakerElement(Element):
    """Brise-charge (2026-11-09), la PBV d'EPANET 2.2 (hydcoeffs.c pbvcoeff) :
    impose une perte de charge FIXE `setting_pa` dans le sens direct, sauf si
    sa perte propre grande ouverte dp_open = (Q/Kv_max)^2 . 1e5 la depasse :

        dp = max(setting, dp_open)      (m > 0)
        dp = -dp_open                   (m <= 0 : grande ouverte)

    Ecart declare : EPANET impose la perte quel que soit le sens du debit ;
    ici, a debit inverse, l'element est grand ouvert (perte impaire, solvable
    en tout point par le Newton nodal).
    """

    def __init__(self, setting_pa, kv_max, name=None):
        self.setting = float(setting_pa)
        if self.setting < 0:
            raise ValueError("perte imposee >= 0 requise, recu %r" % (setting_pa,))
        self.kv_max = float(kv_max)
        if self.kv_max <= 0:
            raise ValueError("kv_max doit etre > 0, recu %r" % (kv_max,))
        self.name = name or 'brise-charge %.3g bar' % (self.setting / 1e5)

    def open_dp(self, m, ctx):
        Q = abs(m) / ctx.rho * 3600.0
        return kv_density_factor(ctx) * (Q / self.kv_max) ** 2 * 1.0e5

    def dp(self, m, ctx):
        if m > 0.0:
            return max(self.setting, self.open_dp(m, ctx))
        return _signed(m, self.open_dp(m, ctx))


class TeeElement(Element):
    """Te a sections Fst = Fc (Idel'chik Diag. 7.4 convergent, 7.18/7.20 divergent).

    kind : 'diverging_side' | 'diverging_straight' | 'converging_side'
           | 'converging_straight'
    d_common   : diametre du collecteur (passage droit), m
    d_side     : diametre de la branche, m (None = d_common)
    common     : nom de la branche du reseau portant le debit COMBINE Qc
    side       : nom de la branche du reseau portant le debit LATERAL Qs
    Le coefficient est rapporte a Vc (collecteur) ; la perte est portee par
    la branche sur laquelle l'element est place (passage droit ou laterale).

    VALIDATION (09/12/2026, VA98) : rejoue au sein du reseau (q tire des
    debits de branche) contre Idel'chik 2008 Diag. 7.4 p. 504 (convergent,
    passage droit, 90 deg, a 0,016) et Diag. 7.20 p. 525 (divergent, passage
    droit, Fs/Fc = 0,3, a 1e-3). Test : test/Hydraulic/test_elements_reseau_herites_idelchik.py.
    """

    KINDS = ('diverging_side', 'diverging_straight',
             'converging_side', 'converging_straight')

    def __init__(self, kind, d_common, common, side, d_side=None,
                 alpha_deg=90.0, correlation='idelchik', name=None,
                 straight=None, side_flow=None):
        if kind not in self.KINDS:
            raise ValueError("kind inconnu %r ; attendu %s"
                             % (kind, " | ".join(self.KINDS)))
        if common is None and straight is None:
            raise ValueError("TeeElement : donner `common` (branche du "
                             "collecteur) ou `straight` (passage droit)")
        if side is None and side_flow is None:
            raise ValueError("TeeElement : donner `side` (branche laterale) "
                             "ou `side_flow` (debit lateral constant, kg/s)")
        self.kind = kind
        self.d_common = float(d_common)
        self.d_side = float(d_side) if d_side is not None else self.d_common
        self.common, self.side, self.straight = common, side, straight
        # debit lateral CONSTANT (branche laterale hors reseau, ex. soutirage)
        self.side_flow = None if side_flow is None else float(side_flow)
        self.alpha_rad = math.radians(float(alpha_deg))
        self.correlation = correlation
        self.area_c = math.pi * self.d_common ** 2 / 4.0
        self.area_s = math.pi * self.d_side ** 2 / 4.0
        self.name = name or 'te %s (Qc:%s, Qs:%s)' % (kind, common, side)
        self.last = None

    def section(self):
        """Section de la voie que porte cet element (laterale ou droite)."""
        return self.area_s if self.kind.endswith('side') else self.area_c

    def _zetas(self, q):
        from ThermodynamicCycles.Hydraulic import ConvergingTee, DivergingTee
        fs = self.area_s / self.area_c
        q = min(max(q, 0.0), 1.0)
        if self.kind.startswith('diverging'):
            if self.correlation == 'legacy':
                zs, zst, _ = DivergingTee.zeta_diverging_legacy(q, self.alpha_rad)
            else:
                zs, zst, _ = DivergingTee.zeta_diverging_idelchik(
                    q, fs, self.alpha_rad)
        else:
            if self.correlation == 'legacy':
                zs, zst, _ = ConvergingTee.zeta_converging_legacy(q, self.alpha_rad)
            else:
                zs, zst, _ = ConvergingTee.zeta_converging_idelchik(
                    q, fs, self.alpha_rad)
        return zs, zst

    def dp(self, m, ctx):
        ms = abs(self.side_flow) if self.side is None else abs(ctx.flow(self.side))
        if self.common is None:
            # te alimente directement par un noeud sans branche amont :
            # Qc = Qs + Qst (le passage droit est nomme dans `straight`)
            mc = ms + abs(ctx.flow(self.straight))
        else:
            mc = abs(ctx.flow(self.common))
        if mc == 0.0:
            return 0.0
        q = ms / mc
        Vc = mc / (ctx.rho * self.area_c)
        zs, zst = self._zetas(q)
        zeta = zs if self.kind.endswith('side') else zst
        self.last = dict(q=q, zeta=zeta, Vc=Vc)
        # Le signe suit le debit de la branche porteuse ; zeta peut etre
        # NEGATIF (recuperation de pression statique, Idel'chik 7.4 / 7.20) :
        # ne pas forcer le signe par copysign.
        val = zeta * 0.5 * ctx.rho * Vc ** 2
        return val if m >= 0 else -val


class AshraeTeeElement(Element):
    """Jonction AERAULIQUE ASHRAE comme element nodal (suite de l'item 14b).

    UN ELEMENT = UNE VOIE, comme dans la methode elle-meme. ASHRAE ne
    modelise pas une jonction comme un objet a trois ports : elle l'inscrit
    UNE FOIS PAR SECTION, chacune avec son coefficient et sa propre pression
    dynamique (2001, ch.34 ; 2021, ch.21 p.21.9 eq. 32-33). L'exemple 8 de la
    2001 inscrit ainsi le meme SR5-13 deux fois -- section 7 avec Cs,
    section 8 avec Cb.

    On place donc **un element sur chaque branche du reseau** qui porte une
    voie de la jonction :

        te_b = AshraeTeeElement('branch',   'ED5-1', d_common=0.30,
                                d_branch=0.20, common='C', branch='B')
        te_s = AshraeTeeElement('straight', 'ED5-1', d_common=0.30,
                                d_branch=0.20, common='C', branch='B')

    CE QUE LE RESEAU APPORTE : `Qb/Qc` devient un RESULTAT et non une donnee.
    Le modele `Aeraulic.TeeJunction` exige `q_ratio_branch` ; l'element le lit
    sur le solveur (`ctx.flow`) a chaque iteration. C'est le meme progres que
    pour les tes hydrauliques (it. 8), applique a l'aeraulique.

    L'element ne recalcule aucun coefficient : il configure le modele et lit
    son `delta_P`. Toute la bibliographie -- convention de vitesse de
    reference, contradiction 2001/2021 tranchee, coefficients negatifs --
    reste dans `TeeJunction`, ou elle est documentee et testee.

    ⚠️ `delta_P` peut etre NEGATIF sur une jonction convergente : le jet lent
    gagne de l'energie par melange (2001, ch.34, p.34.11). Le signe est
    conserve tel quel -- forcer `copysign` serait un bug, pas une securite.
    """

    MODES = ('branch', 'straight')

    def __init__(self, mode, ashrae_code, d_common, d_branch, common, branch,
                 junction_type=None, area_ratio_straight=None, name=None):
        from ThermodynamicCycles.Aeraulic.TeeJunction import Object as Tee

        if mode not in self.MODES:
            raise ValueError("mode inconnu %r ; attendu %s"
                             % (mode, " | ".join(self.MODES)))
        self.mode = mode
        self.d_common = float(d_common)
        self.d_branch = float(d_branch)
        self.common, self.branch = common, branch
        self.area_c = math.pi * self.d_common ** 2 / 4.0
        self.area_b = math.pi * self.d_branch ** 2 / 4.0

        self._tee = Tee()
        self._tee.Inlet.callback = None
        self._tee.Outlet.callback = None
        self._tee.model = 'ashrae'
        self._tee.ashrae_code = ashrae_code
        self._tee.junction_type = junction_type
        self._tee.mode = mode
        self._tee.area_ratio_branch = self.area_b / self.area_c
        if area_ratio_straight is not None:
            self._tee.area_ratio_straight = float(area_ratio_straight)
        # La voie porteuse impose la section : C est rapporte a SA vitesse.
        self._tee.shape = 'circular'
        self._tee.d_hyd = self.d_branch if mode == 'branch' else self.d_common

        self.name = name or 'te %s %s (Qb:%s, Qc:%s)' % (
            ashrae_code, mode, branch, common)
        self.last = None

    def section(self):
        """Section de la voie portee : branche si mode='branch', commune
        sinon -- la meme a laquelle ASHRAE rapporte le coefficient."""
        return self.area_b if self.mode == 'branch' else self.area_c

    def ratio(self, ctx):
        """Qb/Qc lu sur le solveur, borne a [0, 1]."""
        mc = abs(ctx.flow(self.common))
        if mc == 0.0:
            return None
        return min(max(abs(ctx.flow(self.branch)) / mc, 0.0), 1.0)

    def _run(self, m, ctx):
        q = self.ratio(ctx)
        if q is None:
            return None
        t = self._tee
        t.q_ratio_branch = q
        t.rho_override = ctx.rho
        t.Inlet.F = abs(m)
        t.Inlet.P = None
        t.calculate()
        self.last = dict(q=q, C=t.xi(), delta_P=t.delta_P,
                         citation=t.citation, clamped=t.clamped)
        return t

    def dp(self, m, ctx):
        if m == 0.0:
            return 0.0
        t = self._run(m, ctx)
        if t is None:
            return 0.0
        # C peut etre negatif (recuperation par melange) : pas de copysign.
        return t.delta_P if m >= 0 else -t.delta_P

    def xi(self, ctx=None):
        """Coefficient de la voie portee, apres un `dp`."""
        return self._tee.xi()

    @property
    def tee(self):
        """Le modele enveloppe, pour lire `C_branch`, `C_straight`, `df`."""
        return self._tee


class AreaChangeElement(Element):
    """Changement de section entre d_in (amont) et d_out (aval), dans le sens
    from -> to. Rend la variation de pression STATIQUE (partie reversible
    0.5 rho (V_out^2 - V_in^2) + perte irreversible), car les noeuds du reseau
    portent des pressions statiques.

    kind : 'sudden'  -> SuddenContraction (Idel'chik 4.9) / SuddenExpansion
                        (Borda-Carnot), selon le sens ;
           'conical' -> GradualContraction / GradualExpansion (tables
                        Idel'chik 5.23 / 5.2 ; `angle_deg` = angle total).
    La perte est rapportee a la vitesse dans la PETITE section.

    VALIDATION (09/12/2026, VA96) : Idel'chik, *Handbook of Hydraulic
    Resistance* 4e ed. (2008), relu, dans les DEUX sens d'ecoulement :
    Diagram 4.1 p. 246 (elargissement, 6 points a 0,01), 4.9 p. 254-255
    (contraction, 4 points a 0,0025), 5.2 (diffuseur, noeud n = 4, 10 deg,
    Re 2e5 : 0,096 exact) et 5.23 (confuseur, n0 = 0,64, 90 deg : 0,094
    exact). Test : test/Hydraulic/test_element_changement_section_idelchik.py.
    """

    def __init__(self, d_in, d_out, kind='sudden', angle_deg=None,
                 K=0.046e-3, name=None):
        self.d_in, self.d_out = float(d_in), float(d_out)
        self.kind, self.angle_deg, self.K = kind, angle_deg, float(K)
        if kind not in ('sudden', 'conical'):
            raise ValueError("kind inconnu %r ; attendu 'sudden' | 'conical'" % (kind,))
        if kind == 'conical' and angle_deg is None:
            raise ValueError("angle_deg requis pour kind='conical'")
        self.a_in = math.pi * self.d_in ** 2 / 4.0
        self.a_out = math.pi * self.d_out ** 2 / 4.0
        self.name = name or '%s %d->%d mm' % (kind, self.d_in * 1000, self.d_out * 1000)
        self.zeta = None

    def section(self):
        """La PETITE section : c'est elle qui contraint le debit."""
        return math.pi * min(self.d_in, self.d_out) ** 2 / 4.0

    def _zeta(self, m, ctx):
        from ThermodynamicCycles.Hydraulic import diffuser_tables
        from ThermodynamicCycles.Hydraulic.Hooper1988PipeSizeChange import darcy_friction_factor
        d_small = min(self.d_in, self.d_out)
        d_large = max(self.d_in, self.d_out)
        a_small = math.pi * d_small ** 2 / 4.0
        a_large = math.pi * d_large ** 2 / 4.0
        ratio = a_small / a_large
        V_small = abs(m) / (ctx.rho * a_small)
        Re_small = ctx.rho * V_small * d_small / ctx.mu if V_small > 0 else 0.0
        # sens effectif compte tenu du signe du debit
        contracting = (self.d_out < self.d_in) == (m >= 0)
        if self.kind == 'sudden':
            if contracting:
                return 0.5 * (1.0 - ratio) ** 0.75          # SuddenContraction
            return (1.0 - ratio) ** 2                        # SuddenExpansion
        if contracting:
            return diffuser_tables.confuser_zeta_table(ratio, self.angle_deg)[0]
        return diffuser_tables.diffuser_zeta_table(1.0 / ratio, self.angle_deg,
                                                   max(Re_small, 1.0))[0]

    def dp(self, m, ctx):
        if m == 0.0:
            return 0.0
        d_small = min(self.d_in, self.d_out)
        a_small = math.pi * d_small ** 2 / 4.0
        V_small = abs(m) / (ctx.rho * a_small)
        # sections amont / aval dans le sens EFFECTIF de l'ecoulement
        a_up, a_down = (self.a_in, self.a_out) if m > 0 else (self.a_out, self.a_in)
        V_up = abs(m) / (ctx.rho * a_up)
        V_down = abs(m) / (ctx.rho * a_down)
        self.zeta = self._zeta(m, ctx)
        loss = self.zeta * 0.5 * ctx.rho * V_small ** 2
        # p_amont - p_aval = 0.5 rho (V_aval^2 - V_amont^2) + perte
        # (negatif pour un elargissement : la pression statique remonte)
        dp_dir = 0.5 * ctx.rho * (V_down ** 2 - V_up ** 2) + loss
        return dp_dir if m > 0 else -dp_dir


class FunctionElement(Element):
    """dp = fn(m_signe, rho, mu) fournie par l'appelant (Pa, signee)."""

    def __init__(self, fn, name='fonction'):
        self.fn, self.name = fn, name

    def dp(self, m, ctx):
        return float(self.fn(m, ctx.rho, ctx.mu))


# ---------------------------------------------------------------------------
# Reseau
# ---------------------------------------------------------------------------

class _IsothermalGas:
    """Reseau de gaz isotherme : masse volumique a la pression MOYENNE de
    chaque branche, plus le terme d'acceleration.

    Rennels, Pipe Flow 2e ed. (2022) eq. 4.25b p.43-44, pertes singulieres
    incluses dans K (§4.10) :

        P1^2 - P2^2 = (m^2 R T / A^2) (2 ln(P1/P2) + K)

    soit, avec rho_moy = rho((P1 + P2)/2, T) :

        P1 - P2 = K G^2 / (2 rho_moy) + (G^2 / rho_moy) ln(P1/P2)

    Le premier terme est ce que rendent les elements quand on leur donne
    rho_moy (Crane TP-410 eq. 1-28) ; le second est l'acceleration. Gaz reel :
    rho par CoolProp a (P_moy, T), donc facteur Z compris (Crane eq. 1-38 a
    1-41). Valable pour M2 <= sqrt(1/gamma) (Rennels p.44).
    """

    def __init__(self, fluid, T_K, P_sat=None):
        self.fluid, self.T_K = fluid, float(T_K)
        #: vapeur saturee seche (phase='saturated_vapour') : pression de
        #: saturation a T_K ; au-dessus, la vapeur condenserait -> refus
        self.P_sat = P_sat
        self._cache = {}

    def rho(self, P):
        P = max(float(P), 1.0)
        key = round(P, 6)
        if key not in self._cache:
            if self.P_sat is not None and P >= self.P_sat * (1.0 - 1e-6):
                # au-dessus de P_sat : seulement des iteres du solveur ; la
                # solution est controlee par `check_saturation`
                self._cache[key] = ThermoPropsSI('D', 'P', self.P_sat, 'Q', 1, self.fluid)
            else:
                self._cache[key] = ThermoPropsSI('D', 'P', P, 'T', self.T_K, self.fluid)
        return self._cache[key]

    def check_saturation(self, pressures):
        """Vapeur saturee : aucune pression du resultat au-dessus de P_sat."""
        if self.P_sat is None:
            return
        for n, P in pressures.items():
            if P == P and P > self.P_sat * (1.0 + 1e-6):
                from ThermodynamicCycles.Hydraulic import fluid_regime
                raise fluid_regime.FluidRegimeError(
                    "reseau de vapeur saturee : pression %.0f Pa au noeud %s, "
                    "au-dessus de la saturation (%.0f Pa) a T = %.2f K -- la "
                    "vapeur condenserait, cas non modelise" % (P, n, self.P_sat, self.T_K))

    @staticmethod
    def branch_area(br):
        """Section unique de la branche (m2) ; None si aucun element n'en
        porte ; refus si les sections different (Rennels : conduite de
        section constante)."""
        areas = {round(float(e.area), 12) for e in br.elements
                 if getattr(e, 'area', None)}
        if not areas:
            return None
        if len(areas) > 1:
            from ThermodynamicCycles.Hydraulic import fluid_regime
            raise fluid_regime.FluidRegimeError(
                "HydraulicNetwork en gaz : la branche %r melange plusieurs "
                "sections ; l'equation isotherme (Rennels eq. 4.25b) vaut pour "
                "une section constante -- decouper la branche." % br.name)
        return areas.pop()

    def prepare(self, br, m, pressures, ctx):
        """(contexte de branche a rho_moy, perte d'acceleration en Pa)."""
        p1 = pressures[br.from_node]
        p2 = pressures[br.to_node]
        rho_avg = self.rho(0.5 * (p1 + p2))
        c = FlowContext(rho_avg, ctx.mu, ctx.flows, ctx.heads, ctx.pressures,
                        kv_rho_ref=ctx.kv_rho_ref)
        area = self.branch_area(br)
        if area is None or m == 0.0:
            return c, 0.0
        p_up, p_down = (p1, p2) if m > 0 else (p2, p1)
        G = m / area
        acc = G * G / rho_avg * math.log(max(p_up, 1.0) / max(p_down, 1.0))
        return c, (acc if m > 0 else -acc)


class _RecordingDict(Mapping):
    """VUE d'un dictionnaire qui retient les cles LUES (dependances d'une
    equation). `in` ne compte pas comme une lecture, comme auparavant.

    Crash-test 2026-09-28 : c'etait une COPIE du dictionnaire (sous-classe de
    dict) -- une copie de tous les debits par branche et par evaluation de la
    jacobienne, soit un cout en n^2 (3,5 s sur 26 pour une ville de 2 000
    noeuds). Une vue suffit : les valeurs lues sont les memes.
    """

    def __init__(self, data):
        self._data = data
        self.seen = set()

    def __getitem__(self, key):
        self.seen.add(key)
        return self._data[key]

    def get(self, key, default=None):
        self.seen.add(key)
        return self._data.get(key, default)

    def __contains__(self, key):
        return key in self._data

    def __iter__(self):
        return iter(self._data)

    def __len__(self):
        return len(self._data)


class _LazyHeads:
    """p_from - p_to calcule A LA DEMANDE : seules les pressions reellement
    utilisees sont lues (et donc enregistrees comme dependances)."""

    def __init__(self, branches, pressures):
        self._branches, self._p = branches, pressures

    def __bool__(self):
        return True

    def __getitem__(self, b):
        br = self._branches[b]
        return self._p[br.from_node] - self._p[br.to_node]

    def get(self, b, default=None):
        return self[b] if b in self._branches else default


class Node:
    def __init__(self, name, fixed_pressure=None, demand=0.0):
        self.name = name
        self.fixed_pressure = None if fixed_pressure is None else float(fixed_pressure)
        self.demand = float(demand)      # kg/s soutires au noeud (> 0 = sortie)


class Branch:
    def __init__(self, name, from_node, to_node, elements, fixed_flow=None):
        self.name = name
        self.from_node, self.to_node = from_node, to_node
        self.elements = list(elements)
        # Debit IMPOSE (kg/s, sens from -> to) : l'equation de pression de la
        # branche est remplacee par m = fixed_flow. Usage : pompe a debit
        # impose (elle absorbe l'ecart de pression), soutirage mesure.
        self.fixed_flow = None if fixed_flow is None else float(fixed_flow)
        if not self.elements:
            raise ValueError("la branche %r n'a aucun element" % (name,))

    def sensed_regulator(self):
        """Le regulateur a prise deportee de la branche, ou None (un seul admis)."""
        regs = [e for e in self.elements
                if isinstance(e, DpRegulatorElement) and e.sensed is not None]
        if len(regs) > 1:
            raise ValueError("branche %r : un seul regulateur a prise deportee "
                             "par branche" % (self.name,))
        return regs[0] if regs else None

    def controlled_valve(self):
        """La vanne de consigne (PRV/PSV/FCV) de la branche, ou None (une seule)."""
        valves = [e for e in self.elements if isinstance(e, ControlledValveElement)]
        if len(valves) > 1:
            raise ValueError("branche %r : une seule vanne PRV/PSV/FCV par branche"
                             % (self.name,))
        return valves[0] if valves else None

    def losses_around(self, valve, m, ctx):
        """(pertes des elements AVANT `valve`, pertes des elements APRES), Pa."""
        i = self.elements.index(valve)
        return (sum(e.dp(m, ctx) for e in self.elements[:i]),
                sum(e.dp(m, ctx) for e in self.elements[i + 1:]))

    def dp(self, m, ctx):
        valve = self.controlled_valve()
        if valve is not None:
            before, after = self.losses_around(valve, m, ctx)
            p = ctx.pressures or {}
            if self.from_node in p and self.to_node in p:
                return before + after + valve.regulated_dp(
                    m, ctx, p[self.from_node], p[self.to_node], before, after)
            return before + after + valve.dp(m, ctx)
        regs = [e for e in self.elements if isinstance(e, DpRegulatorElement)]
        rest = sum(e.dp(m, ctx) for e in self.elements if e not in regs)
        if not regs:
            return rest
        head = ctx.heads.get(self.name) if ctx.heads else None
        total = rest
        for r in regs:
            if r.sensed is not None:
                total += r.sensed_dp_regulated(m, ctx, head, rest)
            else:
                total += r.dp_regulated(m, ctx, head, rest)
        return total

    def breakdown(self, m, ctx):
        out = []
        for e in self.elements:
            if (isinstance(e, (DpRegulatorElement, ControlledValveElement))
                    and e.last_dp is not None):
                out.append((e.describe(), e.last_dp))
            else:
                out.append((e.describe(), e.dp(m, ctx)))
        return out


class NetworkResult:
    def __init__(self, flows, pressures, branch_dp, breakdown, residual_max,
                 iterations, converged, message, rho, mu):
        self.flows = flows                # {branche: kg/s}
        self.pressures = pressures        # {noeud: Pa}
        self.branch_dp = branch_dp        # {branche: Pa}
        self.breakdown = breakdown        # {branche: [(element, Pa), ...]}
        self.residual_max = residual_max
        self.iterations = iterations
        self.converged = converged
        self.message = message
        self.rho, self.mu = rho, mu
        # Remplis par HydraulicNetwork.diagnose() a la fin de solve().
        # `converged` ne dit QUE que les equations sont satisfaites ; il ne
        # dit rien de la plausibilite physique (crash-test 2026-09-24 : un
        # point haut a -1,6 bar ABSOLU sortait << converged=True >> sans un
        # mot). `physically_ok` le dit, et `warnings` explique pourquoi.
        self.warnings = []
        self.diagnostics = {}
        self.pumps = []
        self.physically_ok = None
        self.discontinuities = []

    def table(self):
        lines = ["%-14s %12s %12s %12s" % ("branche", "m (kg/s)", "Q (m3/h)", "dP (bar)")]
        for b, m in self.flows.items():
            lines.append("%-14s %12.5f %12.3f %12.5f"
                         % (b, m, m / self.rho * 3600.0, self.branch_dp[b] / 1e5))
        lines.append("%-14s %12s" % ("noeud", "P (bar)"))
        for n, p in self.pressures.items():
            lines.append("%-14s %12.5f" % (n, p / 1e5))
        return "\n".join(lines)


class HydraulicNetwork:
    """Reseau maille : Newton sur les pressions nodales et les debits.

    VALIDATION (test/Reference/test_vb132_hydraulic_network.py, 23/12/2026)
    Todini & Rossman, J. Hydraulic Engineering 139 (2013) 511-526, Fig. 4 et
    Tables 4-5 p. 520 (page 10 du PDF) : 7 conduites, 4 noeuds, 3 mailles, solution
    EXACTE imprimee. Resistances de Hazen-Williams de la Table 4, charge de
    100 m au noeud 0 : debits 80, 20, 10, 40, 20, 10, 10 l/s retrouves a
    4e-8 l/s pres, charges 99, 98, 97, 96 m a 2e-8 m pres.
    Autres validations du solveur : EPANET Net1 a Net3
    (test/Reference/test_epanet_net1_net2_net3.py), Menon eq. (2.38)
    (test/Hydraulic/test_hazen_williams_menon.py).
    """

    def __init__(self, fluid='water', T_K=293.15, P_ref=3.0e5, rho=None, mu=None,
                 phase=None):
        """``phase`` (02/12/2026, defaut None = calcul historique) :
        'saturated_vapour' pour un reseau de VAPEUR SATUREE SECHE a P_ref
        (T_K est alors IMPOSEE a T_sat(P_ref) ; rho, mu de la vapeur a Q = 1).
        Hypotheses declarees : reseau isotherme a T_sat(P_ref) (la vapeur
        detendue reste seche, legerement surchauffee), pas de condensation
        par les deperditions (voir ``Hydraulic.SteamLine``). Sans ``phase``,
        un etat (P_ref, T_K) sur la courbe de saturation est REFUSE (liquide
        ou vapeur ? CoolProp ne peut pas trancher)."""
        self.fluid, self.T_K, self.P_ref = fluid, float(T_K), float(P_ref)
        if phase not in (None, 'saturated_vapour'):
            raise ValueError("phase : None ou 'saturated_vapour'")
        self.phase = phase
        self._P_sat = None
        if phase == 'saturated_vapour':
            self.T_K = ThermoPropsSI('T', 'P', self.P_ref, 'Q', 1, fluid)
            self._P_sat = self.P_ref
            st = ('P', self.P_ref, 'Q', 1)
        else:
            st = ('P', self.P_ref, 'T', self.T_K)
        try:
            self.rho = float(rho) if rho is not None else ThermoPropsSI('D', *st, fluid)
            self.mu = float(mu) if mu is not None else ThermoPropsSI('V', *st, fluid)
        except ValueError as e:
            if phase is None and 'aturation' in str(e):
                from ThermodynamicCycles.Hydraulic import fluid_regime
                raise fluid_regime.FluidRegimeError(
                    "HydraulicNetwork : (P_ref = %.0f Pa, T = %.3f K) est sur la "
                    "courbe de saturation de %s -- liquide ou vapeur ? Pour un "
                    "reseau de vapeur saturee seche : phase='saturated_vapour'."
                    % (self.P_ref, self.T_K, fluid)) from e
            raise
        # Gf de Fisher : eau a 60 degF = 15,56 degC (voir kv_density_factor)
        self.kv_rho_ref = None if self.is_water() else ThermoPropsSI(
            'D', 'P', 101325.0, 'T', KV_REFERENCE_WATER_T_K, 'water')
        self.nodes = {}
        self.branches = {}
        self._order = []
        self.tanks = {}              # baches a niveau variable (add_tank)
        self._gas_model = None       # gaz isotherme (_IsothermalGas), voir solve
        # 'auto' (creuse au-dela de SPARSE_JACOBIAN_THRESHOLD inconnues),
        # 'sparse' ou 'dense' (differences finies de scipy, chemin historique)
        self.jacobian_mode = 'auto'

    def _context(self, flows, heads=None, pressures=None):
        ctx = FlowContext(self.rho, self.mu, flows, heads, pressures,
                          kv_rho_ref=self.kv_rho_ref)
        ctx.gas = self._gas_model
        return ctx

    def _branch_context(self, br, m, pressures, ctx):
        """Contexte d'une branche (rho_moy en gaz isotherme, sinon commun)."""
        if ctx.gas is None:
            return ctx
        return ctx.gas.prepare(br, m, pressures, ctx)[0]

    def _branch_dp_total(self, br, m, pressures, ctx):
        """Perte de la branche : historique pour un liquide, a rho_moy plus
        acceleration pour un gaz isotherme."""
        if ctx.gas is None or br.fixed_flow is not None:
            return br.dp(m, ctx)
        c, acc = ctx.gas.prepare(br, m, pressures, ctx)
        return br.dp(m, c) + acc

    def is_water(self):
        return str(self.fluid).strip().lower() in ('water', 'h2o', 'incomp::water')

    def freezing_temperature(self):
        """Temperature de congelation (K) d'un liquide INCOMPRESSIBLE CoolProp
        (eau glycolee MEG / MPG, saumures...), None sinon. Donnee CoolProp
        (sortie `T_freeze`), jamais estimee ici."""
        if 'INCOMP::' not in str(self.fluid).upper():
            return None
        try:
            from CoolProp.CoolProp import PropsSI
            t = float(PropsSI('T_freeze', self.fluid))
        except Exception:
            return None
        return t if math.isfinite(t) and t > 0 else None

    # -- construction --------------------------------------------------------
    def add_node(self, name, fixed_pressure=None, demand=0.0):
        if name in self.nodes:
            raise ValueError("noeud %r deja defini" % (name,))
        self.nodes[name] = Node(name, fixed_pressure, demand)
        return self.nodes[name]

    def add_branch(self, name, from_node, to_node, elements, fixed_flow=None):
        if name in self.branches:
            raise ValueError("branche %r deja definie" % (name,))
        for n in (from_node, to_node):
            if n not in self.nodes:
                raise ValueError("noeud %r inconnu (branche %r)" % (n, name))
        if from_node == to_node:
            raise ValueError("branche %r : from == to" % (name,))
        self.branches[name] = Branch(name, from_node, to_node, elements, fixed_flow)
        self._order.append(name)
        return self.branches[name]

    # -- verifications structurelles ----------------------------------------
    def check(self):
        fixed = [n for n in self.nodes.values() if n.fixed_pressure is not None]
        if not fixed:
            raise ValueError("aucun noeud a pression imposee : le niveau de "
                             "pression est indetermine (ajouter un vase "
                             "d'expansion / une frontiere)")
        # Connexite : un reseau peut etre forme de plusieurs ILOTS -- une
        # pompe arretee ou une conduite fermee isole couramment un reservoir
        # (EPANET Net3 a t = 0 : << Lake >> seul derriere la pompe 10
        # fermee). Chaque ilot doit porter un noeud a pression imposee, sinon
        # son niveau de pression est indetermine.
        adj = {n: set() for n in self.nodes}
        for b in self.branches.values():
            adj[b.from_node].add(b.to_node)
            adj[b.to_node].add(b.from_node)
        for island in self._components(adj):
            if not any(self.nodes[n].fixed_pressure is not None for n in island):
                raise ValueError("ilot sans pression imposee : noeuds %s -- niveau "
                                 "de pression indetermine" % sorted(island))
        # noeud libre sans branche
        for n in self.nodes.values():
            if n.fixed_pressure is None and not adj[n.name]:
                raise ValueError("noeud libre %r sans branche" % (n.name,))
        # vannes de consigne : une par branche, jamais avec un regulateur dp
        for br in self.branches.values():
            if br.controlled_valve() is not None and any(
                    isinstance(e, DpRegulatorElement) for e in br.elements):
                raise ValueError("branche %r : une vanne PRV/PSV/FCV et un regulateur "
                                 "de dp ne peuvent pas partager une branche" % (br.name,))
        # prises de pression des regulateurs
        for br in self.branches.values():
            reg = br.sensed_regulator()
            if reg is not None:
                for n in reg.sensed:
                    if n not in self.nodes:
                        raise ValueError("regulateur %r (branche %r) : noeud de "
                                         "prise %r inconnu" % (reg.name, br.name, n))

    @staticmethod
    def _components(adj):
        """Composantes connexes d'un graphe {noeud: voisins}."""
        seen, out = set(), []
        for start in adj:
            if start in seen:
                continue
            comp, stack = set(), [start]
            while stack:
                n = stack.pop()
                if n in comp:
                    continue
                comp.add(n)
                stack.extend(adj[n] - comp)
            seen |= comp
            out.append(comp)
        return out

    def floating_nodes(self):
        """Noeuds libres dont la pression est INDETERMINEE : relies au reste du
        reseau uniquement par des branches a debit impose (vanne fermee,
        clapet ferme...). Une branche a debit impose ne transmet aucune
        information de pression. Ces noeuds sont retires des inconnues et
        leur pression est rendue NaN (signalee par `diagnose`).

        Un tel ilot parcouru par des branches ACTIVES (debit libre) a des
        debits determines mais des pressions definies a une constante pres :
        cas refuse explicitement plutot que resolu arbitrairement."""
        adj = {n: set() for n in self.nodes}
        for b in self.branches.values():
            if b.fixed_flow is None:
                adj[b.from_node].add(b.to_node)
                adj[b.to_node].add(b.from_node)
        floating = set()
        for island in self._components(adj):
            if any(self.nodes[n].fixed_pressure is not None for n in island):
                continue
            if len(island) > 1:
                raise ValueError("ilot %s isole par des branches fermees et parcouru "
                                 "par des branches actives : pressions indeterminees "
                                 "a une constante pres" % sorted(island))
            (n,) = island
            # son bilan de masse n'est plus une equation : il doit etre nul
            # par les seuls debits imposes, sinon la masse ne serait pas conservee
            net_in = -self.nodes[n].demand
            for b in self.branches.values():
                if b.to_node == n:
                    net_in += b.fixed_flow
                if b.from_node == n:
                    net_in -= b.fixed_flow
            if abs(net_in) > 1e-12:
                raise ValueError("noeud %r isole (branches fermees) avec un bilan de "
                                 "masse non nul (%.3g kg/s) : consommation sur un noeud "
                                 "coupe du reseau" % (n, net_in))
            floating |= island
        return floating

    # -- resolution ----------------------------------------------------------
    def _unpack(self, x, free_nodes):
        nb = len(self._order)
        flows = {b: float(x[i]) for i, b in enumerate(self._order)}
        pressures = {n.name: n.fixed_pressure for n in self.nodes.values()
                     if n.fixed_pressure is not None}
        for j, n in enumerate(free_nodes):
            pressures[n] = float(x[nb + j]) * 1.0e5
        for n in self.nodes:                 # noeuds isoles : pression indeterminee
            if n not in pressures:
                pressures[n] = float('nan')
        return flows, pressures

    def residuals(self, x, free_nodes):
        flows, pressures = self._unpack(x, free_nodes)
        heads = {b: pressures[self.branches[b].from_node] - pressures[self.branches[b].to_node]
                 for b in self._order}
        ctx = self._context(flows, heads, pressures)
        res = [self._branch_residual(self.branches[b], flows, pressures, heads, ctx)
               for b in self._order]
        incidence = self._incidence()
        for n in free_nodes:
            s = -self.nodes[n].demand
            for b, sign in incidence.get(n, ()):
                if sign > 0:
                    s += flows[b]
                else:
                    s -= flows[b]
            res.append(s)
        return np.asarray(res)

    def _incidence(self):
        """{noeud: [(branche, +1 entrant | -1 sortant), ...]} dans l'ordre des
        branches.

        Crash-test 2026-09-28 (grands reseaux) : la loi des noeuds parcourait
        TOUTES les branches pour CHAQUE noeud -- cout noeuds x branches, soit
        1 s sur 3,5 pour une ville de 227 noeuds. La liste d'incidence rend ce
        cout lineaire. L'ordre des termes est celui de l'ancienne double
        boucle (branches dans l'ordre de `_order`, entrant puis sortant) : la
        somme flottante est IDENTIQUE au bit pres.
        """
        inc = {}
        for b in self._order:
            br = self.branches[b]
            inc.setdefault(br.to_node, []).append((b, 1))
            inc.setdefault(br.from_node, []).append((b, -1))
        return inc

    @staticmethod
    def _branch_residual(br, flows, pressures, heads, ctx):
        """Residu de l'equation de la branche `br` (bar, ou kg/s si debit impose)."""
        b = br.name
        if br.fixed_flow is not None:
            return flows[b] - br.fixed_flow
        acc = 0.0
        if getattr(ctx, 'gas', None) is not None:
            # gaz isotherme : rho a la pression moyenne de la branche
            ctx, acc = ctx.gas.prepare(br, flows[b], pressures, ctx)
        valve = br.controlled_valve()
        if valve is not None:
            before, after = br.losses_around(valve, flows[b], ctx)
            return valve.complementarity_residual(
                flows[b], ctx, pressures[br.from_node], pressures[br.to_node],
                before, after)
        reg = br.sensed_regulator()
        if reg is not None:
            rest = sum(e.dp(flows[b], ctx) for e in br.elements
                       if not isinstance(e, DpRegulatorElement))
            return reg.complementarity_residual(flows[b], ctx, heads[b], rest) / 1.0e5
        return (pressures[br.from_node] - pressures[br.to_node]
                - br.dp(flows[b], ctx) - acc) / 1.0e5

    # -- jacobienne creuse ---------------------------------------------------
    #: Au-dela de ce nombre d'inconnues, `jacobian_mode='auto'` passe a la
    #: jacobienne creuse. En deca, le chemin historique (differences finies
    #: denses de scipy) est garde BIT A BIT : aucun reseau existant ne change.
    SPARSE_JACOBIAN_THRESHOLD = 60

    def jacobian(self, x, free_nodes, rel_step=1.0e-7):
        """Jacobienne creuse (voir `jacobian_sparse`), rendue DENSE pour
        `scipy.optimize.root`, qui n'accepte que des tableaux."""
        return self.jacobian_sparse(x, free_nodes, rel_step).toarray()

    def jacobian_sparse(self, x, free_nodes, rel_step=1.0e-7):
        """Jacobienne des residus par differences finies CREUSES.

        Crash-test 2026-09-24 (anneau de chaleur urbain de 120 quartiers,
        363 branches) : les differences finies DENSES de `root(method='hybr')`
        reevaluent TOUT le reseau pour chaque inconnue -- cout en n^2, 36 s.
        Or l'equation d'une branche ne depend que de son debit, des pressions
        de ses deux noeuds et de ce que ses elements lisent dans le contexte
        (debit du collecteur pour un te, pressions de prise d'un regulateur).
        Ces dependances sont RELEVEES a l'execution (dictionnaires
        enregistreurs), pas declarees a la main : un element futur qui lit un
        autre debit est pris en compte sans modification ici.
        Les lignes de noeud (loi des noeuds) sont lineaires : +/-1 exacts.
        """
        nb = len(self._order)
        n = nb + len(free_nodes)
        pidx = {node: nb + j for j, node in enumerate(free_nodes)}
        bidx = {b: i for i, b in enumerate(self._order)}
        rows, cols, vals = [], [], []
        x = np.asarray(x, dtype=float)
        flows, pressures = self._unpack(x, free_nodes)

        for i, b in enumerate(self._order):
            br = self.branches[b]
            if br.fixed_flow is not None:
                rows.append(i); cols.append(i); vals.append(1.0)
                continue
            rec_f, rec_p = _RecordingDict(flows), _RecordingDict(pressures)
            heads = _LazyHeads(self.branches, rec_p)
            ctx = self._context(rec_f, heads, rec_p)
            f0 = self._branch_residual(br, rec_f, rec_p, heads, ctx)
            deps = {i}
            deps.update(bidx[k] for k in rec_f.seen if k in bidx)
            deps.update(pidx[k] for k in rec_p.seen if k in pidx)
            for node in (br.from_node, br.to_node):
                if node in pidx:
                    deps.add(pidx[node])
            for j in deps:
                h = rel_step * max(1.0, abs(x[j]))
                # perturbation EN PLACE puis restauration : copier tout le
                # dictionnaire pour chaque derivee coutait n^2 (crash-test
                # 2026-09-28). Valeur perturbee identique a l'ancienne copie.
                if j < nb:
                    key, store, dx = self._order[j], flows, h
                else:
                    key, store, dx = free_nodes[j - nb], pressures, h * 1.0e5
                old = store[key]
                store[key] = old + dx
                try:
                    hd = _LazyHeads(self.branches, pressures)
                    c = self._context(flows, hd, pressures)
                    fj = self._branch_residual(br, flows, pressures, hd, c)
                finally:
                    store[key] = old
                rows.append(i); cols.append(j)
                vals.append((fj - f0) / h)
        incidence = self._incidence()
        for j, node in enumerate(free_nodes):
            for b, sign in incidence.get(node, ()):
                rows.append(nb + j); cols.append(bidx[b]); vals.append(float(sign))
        # les doublons (+1 et -1 d'une meme branche sur un meme noeud : cas
        # impossible, from != to) seraient SOMMES, comme l'ancien `+=`
        return sparse.csc_matrix((vals, (rows, cols)), shape=(n, n))

    @staticmethod
    def _element_section(e):
        """Section de reference d'un element, meme si un attribut homonyme
        masque la methode : `CoilElement.section` est la FORME de section
        ('circular'...) du modele Idel'chik -- `seed_flows` plantait sur tout
        reseau a serpentin (crash-test 2026-09-24, << 'str' object is not
        callable >>). L'attribut est garde : il est public et documente."""
        section = getattr(e, 'section', None)
        if callable(section):
            return section()
        return getattr(e, 'area', None)

    def branch_section(self, name):
        """Section contraignante d'une branche (m2), ou None.

        La plus PETITE des sections declarees par ses elements : c'est elle
        qui gouverne le debit que la branche peut passer.
        """
        sections = [self._element_section(e) for e in self.branches[name].elements]
        sections = [x for x in sections if x is not None and x > 0]
        return min(sections) if sections else None

    def seed_flows(self, total=None):
        """Debits initiaux repartis au PRORATA DES SECTIONS (item 66).

        POURQUOI CE N'EST PAS UN CHOIX DE MODELISATION. Un amorcage ne change
        pas la solution : il change seulement le chemin qui y mene. Le test
        `test_l_amorcage_ne_change_pas_la_solution` le verifie -- si ce
        n'etait pas vrai, ce serait une donnee d'entree deguisee.

        POURQUOI IL FAUT MIEUX QUE L'UNIFORME. Le defaut historique donne le
        MEME debit a toutes les branches. Sur une jonction, cela pose
        Qb = Qc des la premiere iteration, la ou les coefficients ASHRAE
        divergent et ou le catalogue ne tabule rien (it. 61) : le solveur
        echoue avant d'avoir commence. Repartir au prorata des sections place
        d'emblee le rapport de debits dans le domaine tabule.

        `total` : debit total a repartir (kg/s). Par defaut, la somme des
        soutirages declares aux noeuds ; a defaut, 1 kg/s.
        """
        if total is None:
            total = sum(max(n.demand, 0.0) for n in self.nodes.values())
        if total <= 0:
            total = 1.0

        fixes = {b: self.branches[b].fixed_flow for b in self._order
                 if self.branches[b].fixed_flow is not None}
        libres = [b for b in self._order if b not in fixes]
        if not libres:
            return dict(fixes)

        sections = {b: self.branch_section(b) for b in libres}
        connues = {b: a for b, a in sections.items() if a is not None}
        if connues:
            moyenne = sum(connues.values()) / len(connues)
        else:
            moyenne = 1.0
        # une branche sans section declaree (pompe seule, Kv seul) recoit la
        # section moyenne : elle ne doit ni disparaitre ni ecraser les autres
        poids = {b: (sections[b] if sections[b] is not None else moyenne)
                 for b in libres}
        somme = sum(poids.values())

        amorce = dict(fixes)
        restant = total - sum(abs(v) for v in fixes.values())
        if restant <= 0:
            restant = total
        for b in libres:
            amorce[b] = restant * poids[b] / somme
        return amorce

    def _check_valve_branches(self):
        """Branches qui se FERMENT a debit inverse : clapets, et PRV/PSV
        (`ControlledValveElement.blocks_reverse_flow`, comme EPANET)."""
        return [b for b in self._order
                if any(isinstance(e, CheckValveElement)
                       or getattr(e, 'blocks_reverse_flow', False)
                       for e in self.branches[b].elements)]

    def solve(self, initial_flow=0.5, initial_flows=None, tol=1e-8, max_iter=500):
        """Resout le reseau. Rend un NetworkResult.

        Chaque resolution a ensemble fixe est un Newton (`scipy.optimize.root`,
        methode hybr puis Levenberg-Marquardt) : voir `_solve_once`.

        Avec des clapets (`CheckValveElement`), boucle d'ENSEMBLE ACTIF
        (docstring de CheckValveElement) : les branches a clapet refoulant a
        contre-sens sont fermees -- debit impose nul --, celles que la
        pression rouvrirait sont rouvertes, jusqu'a stabilite. Le resultat
        final est celui d'une resolution complete a ensemble fixe : il n'y a
        ni fuite fictive ni tolerance sur le debit de retour.
        """
        cv_branches = self._check_valve_branches()
        if not cv_branches:
            result = self._solve_once(initial_flow, initial_flows, tol, max_iter)
            if not result.converged:
                result = self._solve_on_discontinuity(result, initial_flow, tol,
                                                      max_iter) or result
            self.diagnose(result)
            return self._check_constant_density(result, tol, max_iter)

        saved = {b: self.branches[b].fixed_flow for b in cv_branches}
        closed = set()
        seen = set()
        result = None
        try:
            for _ in range(2 * len(cv_branches) + 2):
                for b in cv_branches:
                    self.branches[b].fixed_flow = 0.0 if b in closed else saved[b]
                if result is None:
                    result = self._solve_once(initial_flow, initial_flows, tol, max_iter)
                else:
                    result = self._solve_once(initial_flow, dict(result.flows), tol, max_iter)
                new_closed = set(closed)
                ctx0 = self._context({b: 0.0 for b in self._order})
                for b in cv_branches:
                    br = self.branches[b]
                    if b not in closed:
                        if result.flows[b] < 0.0:
                            new_closed.add(b)
                    else:
                        # debit nul impose : le clapet se rouvre si la tete
                        # disponible depasse ce que la branche demande a m = 0
                        # (hauteur a debit nul d'une pompe, colonne statique)
                        head = result.pressures[br.from_node] - result.pressures[br.to_node]
                        need = sum(e.dp(0.0, ctx0) for e in br.elements
                                   if not isinstance(e, DpRegulatorElement))
                        if head - need > 1.0:          # 1 Pa : au-dela du bruit numerique
                            new_closed.discard(b)
                key = frozenset(new_closed)
                if new_closed == closed or key in seen:
                    break
                seen.add(frozenset(closed))
                closed = new_closed
        finally:
            for b in cv_branches:
                self.branches[b].fixed_flow = saved[b]
        if not result.converged:
            saved = {b: self.branches[b].fixed_flow for b in cv_branches}
            try:
                for b in cv_branches:
                    self.branches[b].fixed_flow = 0.0 if b in closed else saved[b]
                result = self._solve_on_discontinuity(result, initial_flow, tol,
                                                      max_iter) or result
            finally:
                for b in cv_branches:
                    self.branches[b].fixed_flow = saved[b]
        for b in cv_branches:
            for e in self.branches[b].elements:
                if isinstance(e, (CheckValveElement, ControlledValveElement)):
                    e.closed = b in closed
        self.diagnose(result)
        result.diagnostics['closed_check_valve_branches'] = sorted(closed)
        return self._check_constant_density(result, tol, max_iter)

    def _check_constant_density(self, result, tol=1e-8, max_iter=500):
        """Masse volumique du reseau selon la nature du fluide.

        Liquide : rien ne change (masse volumique constante, exacte).
        Gaz : Crane TP-410 (2013) p.1-8 admet la masse volumique d'une seule
        extremite sous 10 % de perte -- le resultat a masse volumique
        constante est alors rendu tel quel. Au-dela, le reseau est RESOLU A
        NOUVEAU en gaz isotherme (`_IsothermalGas`, Rennels eq. 4.25b), en
        partant des debits obtenus, puis le blocage est controle.
        """
        from ThermodynamicCycles.Hydraulic import fluid_regime
        if self._gas_model is not None:
            result.diagnostics['fluid_regime'] = 'gas'
            result.diagnostics['compressible_model'] = (
                'gaz isotherme, rho a la pression moyenne de branche + '
                'acceleration (Rennels eq. 4.25b)')
            self._gas_model.check_saturation(result.pressures)
            self._check_gas_limits(result)
            return result
        try:
            if self.phase == 'saturated_vapour':
                # vapeur seche : h_g + 1 J/kg, lue en gaz (comme SteamLine)
                h = ThermoPropsSI('H', 'P', self.P_ref, 'Q', 1, self.fluid) + 1.0
            else:
                h = ThermoPropsSI('H', 'P', self.P_ref, 'T', self.T_K, self.fluid)
        except Exception:
            return result
        reg = fluid_regime.detect_regime(self.fluid, self.P_ref, h)
        result.diagnostics['fluid_regime'] = reg.regime
        if reg.regime != 'gas' or not result.pressures:
            return result
        worst = self._worst_dp_over_p(result)[0]
        result.diagnostics['max_dp_over_p'] = worst
        if worst <= fluid_regime.INCOMPRESSIBLE_LIMIT:
            return result
        self._gas_model = _IsothermalGas(self.fluid, self.T_K, self._P_sat)
        return self.solve(initial_flows=dict(result.flows), tol=tol, max_iter=max_iter)

    def _worst_dp_over_p(self, result):
        worst, where = 0.0, None
        for b in self._order:
            br = self.branches[b]
            p1 = result.pressures.get(br.from_node)
            p2 = result.pressures.get(br.to_node)
            if p1 is None or p2 is None or p1 != p1 or p2 != p2:
                continue
            hi = max(p1, p2)
            if hi > 0 and abs(p1 - p2) / hi > worst:
                worst, where = abs(p1 - p2) / hi, b
        return worst, where

    def _check_gas_limits(self, result):
        """Blocage : Mach en aval <= sqrt(1/gamma) (Rennels 2022 p.44) ;
        au-dela, l'equation isotherme n'a plus de sens et le reseau le dit."""
        from ThermodynamicCycles.Hydraulic import fluid_regime
        result.diagnostics['max_dp_over_p'] = self._worst_dp_over_p(result)[0]
        worst_m, where = 0.0, None
        for b in self._order:
            br = self.branches[b]
            area = self._gas_model.branch_area(br)
            m = result.flows.get(b, 0.0)
            if area is None or not m:
                continue
            p_down = min(result.pressures[br.from_node], result.pressures[br.to_node])
            if p_down <= 0.0:
                raise fluid_regime.ChokedFlowError(
                    "HydraulicNetwork en gaz : pression nulle ou negative en "
                    "aval de la branche %r" % b)
            rho = ThermoPropsSI('D', 'P', p_down, 'T', self.T_K, self.fluid)
            c = ThermoPropsSI('A', 'P', p_down, 'T', self.T_K, self.fluid)
            k = (ThermoPropsSI('Cpmass', 'P', p_down, 'T', self.T_K, self.fluid)
                 / ThermoPropsSI('Cvmass', 'P', p_down, 'T', self.T_K, self.fluid))
            mach_ratio = abs(m) / (rho * area) / c * math.sqrt(k)  # M2 / sqrt(1/k)
            if mach_ratio > worst_m:
                worst_m, where = mach_ratio, b
        result.diagnostics['max_mach_over_isothermal_limit'] = worst_m
        if worst_m >= 1.0:
            raise fluid_regime.ChokedFlowError(
                "HydraulicNetwork en gaz : la branche %r atteint la limite "
                "isotherme M2 = sqrt(1/gamma) (Rennels 2022 p.44) -- debit "
                "superieur au debit maximal de la conduite." % where)

    def _solve_once(self, initial_flow=0.5, initial_flows=None, tol=1e-8, max_iter=500):
        """Resout le reseau. Rend un NetworkResult.

        `initial_flow` : debit initial commun (kg/s), ou la chaine
        **'sections'** pour repartir au prorata des sections (`seed_flows`) --
        indispensable des qu'une jonction ASHRAE est presente, ses
        coefficients n'etant pas tabules a Qb/Qc = 0 ou 1.
        `initial_flows` : dict par branche, prioritaire sur les deux.
        """
        self.check()
        if initial_flow == 'sections':
            # amorcage par repartition de sections (item 66, it. 62) : les
            # valeurs explicites de `initial_flows` restent prioritaires.
            amorce = self.seed_flows()
            amorce.update(initial_flows or {})
            initial_flows, initial_flow = amorce, 0.5
        floating = self.floating_nodes()
        free_nodes = [n for n in self.nodes
                      if self.nodes[n].fixed_pressure is None and n not in floating]
        nb, nn = len(self._order), len(free_nodes)
        p_fixed = [n.fixed_pressure for n in self.nodes.values()
                   if n.fixed_pressure is not None]
        x0 = np.zeros(nb + nn)
        for i, b in enumerate(self._order):
            x0[i] = (initial_flows or {}).get(b, initial_flow)
        x0[nb:] = float(np.mean(p_fixed)) / 1.0e5

        use_sparse = (self.jacobian_mode == 'sparse' or
                      (self.jacobian_mode == 'auto'
                       and nb + nn > self.SPARSE_JACOBIAN_THRESHOLD))
        jac = self.jacobian if use_sparse else None
        sol = self._newton_sparse(x0, free_nodes, tol) if use_sparse else None
        if sol is None:
            sol = root(self.residuals, x0, args=(free_nodes,), method='hybr', jac=jac,
                       options={'xtol': 1e-12, 'maxfev': max_iter * (nb + nn + 1)})
        x = sol.x
        r = self.residuals(x, free_nodes)
        residual_max = float(np.max(np.abs(r))) if len(r) else 0.0
        # Residus adimensionnes : bar pour les mailles, kg/s pour les noeuds.
        converged = bool(residual_max < tol)
        if not converged:
            # second essai : Levenberg-Marquardt depuis la solution partielle
            sol2 = root(self.residuals, x, args=(free_nodes,), method='lm', jac=jac,
                        options={'xtol': 1e-14, 'ftol': 1e-14, 'maxiter': 5000})
            r2 = self.residuals(sol2.x, free_nodes)
            if np.max(np.abs(r2)) < residual_max:
                x, r, sol = sol2.x, r2, sol2
                residual_max = float(np.max(np.abs(r)))
            converged = bool(residual_max < tol)

        if not converged:
            # REDEMARRAGES (crash-test 2026-09-24, anneau de chaleur urbain) :
            # un regulateur de dp (residu min(x, y), non derivable au coude)
            # peut bloquer hybr puis LM depuis une amorce donnee, alors que la
            # meme solution est atteinte depuis une autre. On repart donc
            # d'amorces differentes -- uniquement si tout a echoue : un cas
            # qui convergeait ne passe jamais ici, rien ne change pour lui.
            # Le statut reste MESURE : on garde le plus petit residu obtenu.
            starts = []
            for guess in (0.5, 'sections', 2.0, 0.05):
                x1 = np.array(x0, dtype=float)
                if guess == 'sections':
                    amorce = self.seed_flows()
                    for i, b in enumerate(self._order):
                        x1[i] = amorce.get(b, 0.5)
                else:
                    x1[:nb] = guess
                    for i, b in enumerate(self._order):
                        if self.branches[b].fixed_flow is not None:
                            x1[i] = self.branches[b].fixed_flow
                starts.append(x1)
            for x1 in starts:
                if np.allclose(x1, x0):
                    continue
                for method in ('hybr', 'lm'):
                    opts = ({'xtol': 1e-12, 'maxfev': max_iter * (nb + nn + 1)}
                            if method == 'hybr' else
                            {'xtol': 1e-14, 'ftol': 1e-14, 'maxiter': 5000})
                    sol3 = root(self.residuals, x1, args=(free_nodes,),
                                method=method, jac=jac, options=opts)
                    r3 = self.residuals(sol3.x, free_nodes)
                    if np.max(np.abs(r3)) < residual_max:
                        x, r, sol = sol3.x, r3, sol3
                        residual_max = float(np.max(np.abs(r)))
                    if residual_max < tol:
                        break
                if residual_max < tol:
                    break
            converged = bool(residual_max < tol)

        flows, pressures = self._unpack(x, free_nodes)
        for n in floating:
            pressures[n] = float('nan')      # indeterminee : noeud isole
        # un debit IMPOSE vaut exactement sa consigne dans le RESULTAT (pas le
        # -1e-17 que rend Newton) : un clapet ferme ne doit pas se lire << a
        # contre-sens >>. Surtout pas dans _unpack : le residu m - consigne
        # deviendrait identiquement nul et la jacobienne singuliere.
        for b in self._order:
            if self.branches[b].fixed_flow is not None:
                flows[b] = self.branches[b].fixed_flow
        heads = {b: pressures[self.branches[b].from_node] - pressures[self.branches[b].to_node]
                 for b in self._order}
        ctx = self._context(flows, heads, pressures)
        branch_dp = {b: self._branch_dp_total(self.branches[b], flows[b], pressures, ctx)
                     for b in self._order}
        breakdown = {b: self.branches[b].breakdown(
            flows[b], self._branch_context(self.branches[b], flows[b], pressures, ctx))
            for b in self._order}
        nfev = int(getattr(sol, 'nfev', 0))
        # Le message DIT ce qui a ete mesure (2026-11-09). Il reprenait la
        # remarque interne de scipy, qui contredisait le statut : « The
        # iteration is not making good progress » s'affichait a cote de
        # « converge » sur un reseau trivial deja resolu (residu ~1e-15), hybr
        # se plaignant de ne plus pouvoir progresser. La remarque du solveur
        # n'est gardee que si le reseau N'A PAS converge : elle y renseigne.
        # Le compte rendu de NOTRE Newton creux (SimpleNamespace), lui, dit ce
        # qu'il a mesure : il est toujours garde.
        message = "Résidu max %.1e %s tolérance %.0e (%d évaluations)." % (
            residual_max, "<" if converged else ">=", tol, nfev)
        from types import SimpleNamespace
        note = str(getattr(sol, 'message', '')).strip()
        if note and (not converged or isinstance(sol, SimpleNamespace)):
            message += " Solveur : %s" % note
        result = NetworkResult(flows, pressures, branch_dp, breakdown, residual_max,
                               nfev, converged, message, self.rho, self.mu)
        return result

    def _newton_sparse(self, x0, free_nodes, tol, max_newton=60):
        """Newton amorti a jacobienne ET factorisation creuses.

        Crash-test 2026-09-28 (grands reseaux) : la jacobienne etait deja
        EVALUEE en creux (2026-09-24), mais rendue dense a `root(hybr)`, dont
        MINPACK factorise et met a jour (Broyden) une matrice pleine : cout en
        n^3. Mesure : ville en grille de 227 / 402 noeuds en 3,5 / 20 s,
        installation sprinkler de 363 noeuds en 40 s -- pour des resultats
        pourtant justes (EPANET a 2e-4 pres). Une factorisation LU creuse
        (`splu`, SuperLU) coute ici quasi lineairement.

        Pas amorti par rebroussement (condition d'Armijo sur ||r||^2) : le pas
        de Newton plein peut sortir d'une courbe de pompe ou enjamber un
        coude de regulateur. Rend un objet a la `OptimizeResult` si le residu
        passe sous `tol`, sinon None : l'appelant retombe alors sur le chemin
        historique (hybr puis Levenberg-Marquardt), a partir de la MEME
        amorce -- un cas que ce Newton ne resout pas n'est donc pas degrade.
        """
        from types import SimpleNamespace
        x = np.array(x0, dtype=float)
        r = self.residuals(x, free_nodes)
        nfev = 1
        f = 0.5 * float(r @ r)
        for it in range(1, max_newton + 1):
            if float(np.max(np.abs(r))) < tol:
                # POLISSAGE : sous `tol`, Newton converge quadratiquement ; 3
                # pas de plus (acceptes seulement s'ils reduisent le residu)
                # rendent la precision du chemin historique (~1e-14) au lieu
                # d'un arret juste sous la tolerance.
                for _ in range(3):
                    try:
                        with np.errstate(all='ignore'):
                            step = splu(self.jacobian_sparse(x, free_nodes)).solve(-r)
                    except (RuntimeError, ValueError):
                        break
                    x_new = x + step
                    r_new = self.residuals(x_new, free_nodes)
                    nfev += 1
                    if not (np.max(np.abs(r_new)) < 0.1 * np.max(np.abs(r))):
                        break
                    x, r = x_new, r_new
                    it += 1
                return SimpleNamespace(x=x, nfev=nfev, message=(
                    'Newton creux : %d iterations' % (it - 1)))
            try:
                with np.errstate(all='ignore'):
                    step = splu(self.jacobian_sparse(x, free_nodes)).solve(-r)
            except (RuntimeError, ValueError):
                return None                   # jacobienne singuliere
            if not np.all(np.isfinite(step)):
                return None
            t = 1.0
            while True:
                x_new = x + t * step
                r_new = self.residuals(x_new, free_nodes)
                nfev += 1
                f_new = 0.5 * float(r_new @ r_new)
                if np.isfinite(f_new) and f_new <= (1.0 - 1.0e-4 * t) * f:
                    break
                t *= 0.5
                if t < 1.0e-6:
                    return None               # pas de descente : on rend la main
            x, r, f = x_new, r_new, f_new
        if float(np.max(np.abs(r))) < tol:
            return SimpleNamespace(x=x, nfev=nfev, message=(
                'Newton creux : %d iterations' % max_newton))
        return None

    def _jump_location(self, br, m, ctx, rel=1e-5, factor=10.0):
        """Debit (m_gauche, m_droite) d'un SAUT de dp(m) au voisinage de m, ou
        None. Un saut : la variation sur l'intervalle domine d'un facteur
        `factor` celle qu'aurait la loi continue (pente mesuree a cote)."""
        h = rel * max(1.0, abs(m))
        a, b = m - h, m + h
        jump = abs(br.dp(b, ctx) - br.dp(a, ctx))
        smooth = abs(br.dp(b + 2 * h, ctx) - br.dp(b, ctx)) / 2.0
        if jump < factor * max(smooth, 1e-12):
            return None
        for _ in range(60):                  # dichotomie sur le saut
            c = 0.5 * (a + b)
            if abs(br.dp(c, ctx) - br.dp(a, ctx)) >= abs(br.dp(b, ctx) - br.dp(c, ctx)):
                b = c
            else:
                a = c
        return a, b

    def _solve_on_discontinuity(self, result, initial_flow, tol, max_iter):
        """Solution GENERALISEE quand Newton cale sur une discontinuite de
        correlation (2026-09-24).

        Cas qui l'a revele : grille aleatoire 6x6, un coude DN65 a Re = 1e4
        pile, frontiere des formes << A2/Re + zeta_qu >> (3e3 < Re < 1e4) et
        turbulente d'Idel'chik, Diag. 6.1 : dp saute de 192,305 a 193,090 Pa.
        Aucune racine exacte n'existe ; le solveur rendait converged=False.

        Methode : localiser le debit du saut (dichotomie), IMPOSER ce debit a
        la branche, resoudre exactement le reste, puis VERIFIER que la tete de
        la branche est encadree par les deux valeurs du saut --
        dp(m-) <= p_from - p_to <= dp(m+). C'est la definition d'une solution
        pour une loi discontinue monotone (comme un clapet ferme). La
        correlation n'est PAS lissee : ce serait modifier la source.
        Rend le nouveau resultat, ou None si ce n'est pas le cas.
        """
        ctx = self._context(result.flows)
        jumps = {}
        for b in self._order:
            br = self.branches[b]
            if br.fixed_flow is not None:
                continue
            loc = self._jump_location(br, result.flows[b], ctx)
            if loc is not None:
                jumps[b] = loc
        if not jumps:
            return None
        saved = {b: self.branches[b].fixed_flow for b in jumps}
        try:
            for b, (lo, hi) in jumps.items():
                self.branches[b].fixed_flow = 0.5 * (lo + hi)
            res = self._solve_once(initial_flow, dict(result.flows), tol, max_iter)
        finally:
            for b, v in saved.items():
                self.branches[b].fixed_flow = v
        if not res.converged:
            return None
        ctx = self._context(res.flows)
        found = []
        for b, (lo, hi) in jumps.items():
            br = self.branches[b]
            head = res.pressures[br.from_node] - res.pressures[br.to_node]
            d_lo, d_hi = br.dp(lo, ctx), br.dp(hi, ctx)
            if not min(d_lo, d_hi) - 1e-6 <= head <= max(d_lo, d_hi) + 1e-6:
                return None
            found.append(dict(branch=b, m=0.5 * (lo + hi), head_Pa=head,
                              dp_minus_Pa=d_lo, dp_plus_Pa=d_hi))
            # en solution generalisee, la perte de la branche EST la tete
            # encadree (valeur prise dans le saut) : la loi des mailles tient
            res.branch_dp[b] = head
        res.discontinuities = found
        return res

    # -- diagnostics physiques ----------------------------------------------
    def saturation_pressure(self):
        """Pression de vapeur saturante du liquide a T (Pa), par CoolProp ;
        None si le fluide n'a pas de saturation a cette temperature (gaz,
        melange sans modele de bulle)."""
        try:
            return float(ThermoPropsSI('P', 'T', self.T_K, 'Q', 0, self.fluid))
        except Exception:
            return None

    def diagnose(self, result):
        """Controles de plausibilite sur un resultat (crash-test 2026-09-24).

        Ne modifie ni debits ni pressions : renseigne `result.warnings`,
        `result.diagnostics`, `result.pumps` et `result.physically_ok`.

        Controles :
          * pression ABSOLUE minimale le long de CHAQUE branche (profil element
            par element, pas seulement aux noeuds) : < 0 -> non physique ;
            < p_sat(T) -> vaporisation / cavitation, le calcul monophasique
            n'est plus valable ;
          * pompe : hors courbe (extrapolation), debit inverse, pompe a
            l'arret traversee a contre-sens sans clapet ;
          * NPSH disponible a l'aspiration de chaque pompe
            (`pump_hydraulics.npsh_available`), marge si le NPSH requis
            constructeur est fourni ;
          * regulateur de dp : regime (regule / grand ouvert) ;
          * clapet : ferme (debit inverse bloque).
        """
        from ThermodynamicCycles.Pump import pump_hydraulics as ph
        warnings = []
        p_sat = self.saturation_pressure()
        heads = {b: result.pressures[self.branches[b].from_node]
                 - result.pressures[self.branches[b].to_node] for b in self._order}
        ctx = self._context(result.flows, heads, result.pressures)

        p_min, where = None, None
        pumps, regulators, check_valves = [], [], []
        for b in self._order:
            br = self.branches[b]
            m = result.flows[b]
            p = result.pressures[br.from_node]
            candidates = [(p, br.from_node)]
            has_check = any(isinstance(e, CheckValveElement) for e in br.elements)
            # gaz isotherme : elements a la masse volumique de la branche
            cb = self._branch_context(br, m, result.pressures, ctx)
            for e in br.elements:
                p_in = p
                if isinstance(e, (DpRegulatorElement, ControlledValveElement)):
                    br.dp(m, cb)
                    p = p - e.last_dp
                else:
                    p = p - e.dp(m, cb)
                candidates.append((p, '%s / %s' % (b, e.describe())))
                if isinstance(e, PumpElement):
                    rep = dict(branch=b, name=e.name, running=e.running,
                               Q_m3h=e.Q_m3h, head_m=e.head_m, eta=e.eta,
                               hydraulic_power_W=e.hydraulic_power_W,
                               shaft_power_W=e.shaft_power_W,
                               electrical_power_W=getattr(e, 'electrical_power_W', None),
                               speed_ratio=e.speed_ratio,
                               extrapolated=e.extrapolated,
                               reversed_flow=e.reversed_flow,
                               p_suction_Pa=p_in, npsh_available_m=None,
                               npsh_margin_m=None)
                    if p_sat is not None:
                        rep['npsh_available_m'] = ph.npsh_available(p_in, p_sat, self.rho)
                        if e.npsh_required is not None:
                            rep['npsh_margin_m'] = ph.npsh_margin(
                                rep['npsh_available_m'], e.npsh_required)
                    pumps.append(rep)
                    rep['deadhead'] = e.deadhead
                    if e.deadhead:
                        warnings.append("pompe %s (branche %s) en marche a DEBIT NUL (clapet ferme "
                                        "ou refoulement isole) : HMT a debit nul %.2f m insuffisante "
                                        "ou circuit ferme -- fonctionnement a vanne fermee"
                                        % (e.name, b, e.shutoff_head()))
                    elif e.running and e.extrapolated:
                        warnings.append("pompe %s (branche %s) hors de sa courbe : Q = %.2f m3/h "
                                        "hors [%g ; %g] -- HMT extrapolee"
                                        % (e.name, b, e.Q_m3h, min(e.X_F), max(e.X_F)))
                    if e.running and e.reversed_flow:
                        warnings.append("pompe %s (branche %s) traversee a contre-sens "
                                        "(%.2f m3/h) : elle ne debite pas contre la "
                                        "pression du reseau%s"
                                        % (e.name, b, e.Q_m3h,
                                           "" if has_check else " -- aucun clapet dans la branche"))
                    if rep['npsh_margin_m'] is not None and rep['npsh_margin_m'] <= 0:
                        warnings.append("pompe %s : NPSH disponible %.2f m <= NPSH requis %.2f m "
                                        "-- cavitation" % (e.name, rep['npsh_available_m'],
                                                          e.npsh_required))
                if isinstance(e, DpRegulatorElement):
                    regulators.append(dict(branch=b, name=e.name, regulating=e.regulating,
                                           setpoint_Pa=e.setpoint, dp_absorbed_Pa=e.last_dp,
                                           controlled_dp_Pa=e.controlled_dp,
                                           sensed=e.sensed))
                if isinstance(e, CheckValveElement):
                    check_valves.append(dict(branch=b, name=e.name, closed=bool(e.closed)))
            for pc, lieu in candidates:
                if pc != pc:                 # NaN : noeud isole, pression indeterminee
                    continue
                if p_min is None or pc < p_min:
                    p_min, where = pc, lieu

        if p_min is not None and p_min < 0:
            warnings.append("pression ABSOLUE negative (%.3f bar) en %s : resultat non "
                            "physique (le liquide se vaporise bien avant)" % (p_min / 1e5, where))
        elif p_min is not None and p_sat is not None and p_min < p_sat:
            warnings.append("pression %.4f bar < p_sat(%.1f degC) = %.4f bar en %s : "
                            "vaporisation / cavitation, le calcul monophasique n'est plus valable"
                            % (p_min / 1e5, self.T_K - 273.15, p_sat / 1e5, where))

        for d in getattr(result, 'discontinuities', []) or []:
            warnings.append("branche %s : solution sur une DISCONTINUITE de correlation "
                            "(perte %.3f -> %.3f Pa au debit %.5g kg/s, tete %.3f Pa "
                            "encadree) -- solution generalisee, pas une racine exacte"
                            % (d['branch'], d['dp_minus_Pa'], d['dp_plus_Pa'], d['m'],
                               d['head_Pa']))
        isolated = sorted(n for n, p in result.pressures.items() if p != p)
        if isolated:
            warnings.append("noeuds isoles par des branches fermees, pression "
                            "indeterminee (NaN) : %s" % ", ".join(isolated))
        # Eau glycolee et saumures : CoolProp ne donne pas de pression de
        # vapeur pour les liquides INCOMP. La cavitation n'est alors PAS
        # verifiee -- on le dit, on ne l'estime pas (invariant n.2).
        unverified = []
        if p_sat is None and p_min is not None and p_min >= 0:
            unverified.append('cavitation')
            warnings.append("pression de vapeur de %s indisponible (CoolProp) : cavitation "
                            "et NPSH disponible NON verifies" % self.fluid)
        t_freeze = self.freezing_temperature()
        frozen = t_freeze is not None and self.T_K <= t_freeze
        if frozen:
            warnings.append("%s GELE a %.1f degC (congelation a %.1f degC, CoolProp) : "
                            "resultat non physique" % (self.fluid, self.T_K - 273.15,
                                                        t_freeze - 273.15))

        result.warnings = warnings
        result.pumps = pumps
        result.diagnostics = dict(p_min_Pa=p_min, p_min_location=where, p_sat_Pa=p_sat,
                                  regulators=regulators, check_valves=check_valves,
                                  T_freeze_K=t_freeze,
                                  freeze_margin_K=(None if t_freeze is None
                                                   else self.T_K - t_freeze),
                                  unverified=unverified)
        vapour = p_min is not None and (p_min < 0 or (p_sat is not None and p_min < p_sat))
        reversed_pump = any(pp['running'] and pp['reversed_flow'] for pp in pumps)
        result.physically_ok = bool(result.converged and not vapour and not reversed_pump
                                    and not frozen)
        return result

    # -- utilitaires ---------------------------------------------------------
    def node_balance(self, result):
        """Bilan de masse a chaque noeud (kg/s) : doit etre ~0 aux noeuds libres."""
        out = {}
        for n in self.nodes.values():
            s = -n.demand
            for b in self._order:
                br = self.branches[b]
                if br.to_node == n.name:
                    s += result.flows[b]
                if br.from_node == n.name:
                    s -= result.flows[b]
            out[n.name] = s
        return out

    def loop_closure(self, result, branch_signs):
        """Somme signee des dp le long d'une boucle donnee comme
        [(branche, +1|-1), ...] : doit etre ~0 (loi des mailles)."""
        return sum(s * result.branch_dp[b] for b, s in branch_signs)

    def pressure_profile(self, result, branch_name):
        """Pressions le long d'une branche : [(element, P_apres_element)], en
        partant de P(from) et en retranchant les dp element par element."""
        br = self.branches[branch_name]
        heads = {b: result.pressures[self.branches[b].from_node]
                 - result.pressures[self.branches[b].to_node] for b in self._order}
        ctx = self._context(result.flows, heads, result.pressures)
        m = result.flows[branch_name]
        p = result.pressures[br.from_node]
        out = []
        # gaz isotherme : chaque element a la masse volumique MOYENNE de la
        # branche (profil intermediaire approche), puis l'acceleration en
        # derniere etape, qui ramene exactement a P(to).
        cb, acc = (ctx, 0.0) if ctx.gas is None else ctx.gas.prepare(
            br, m, result.pressures, ctx)
        for e in br.elements:
            if isinstance(e, (DpRegulatorElement, ControlledValveElement)):
                br.dp(m, cb)             # rafraichit last_dp avec la tete courante
                p = p - e.last_dp
            else:
                p = p - e.dp(m, cb)
            out.append((e.describe(), p))
        if acc:
            p = p - acc
            out.append(('acceleration du gaz (Rennels eq. 4.25b)', p))
        return out

    # -- bilan thermique (a debits connus) ----------------------------------
    #: Debit relatif (au plus grand debit du reseau) sous lequel une branche
    #: est tenue pour immobile dans le bilan thermique : seuil NUMERIQUE, tres
    #: en dessous de la tolerance du solveur, pas une donnee physique.
    STAGNANT_FLOW_RATIO = 1.0e-12

    def propagate_enthalpy(self, result, fixed_node_enthalpy, branch_heat=None):
        """Enthalpies nodales a debits CONNUS (post-traitement lineaire).

        Hypotheses : les elements sont isenthalpiques (frottement dissipe dans
        le fluide, comme les modeles a ports), un apport thermique optionnel
        `branch_heat` (W, > 0 = chauffe) est ajoute a la sortie de la branche.
        Aux noeuds : melange adiabatique, h = sum(m_in h_in) / sum(m_in).
        Un noeud sans debit entrant garde l'enthalpie de ses branches
        sortantes indeterminee -> il DOIT figurer dans `fixed_node_enthalpy`.
        Exception : un noeud STAGNANT (aucun debit entrant ni sortant, ex.
        piquage laisse libre) n'alimente rien ; son enthalpie est rendue NaN.
        Un debit sous `STAGNANT_FLOW_RATIO` fois le plus grand debit du
        reseau est une poussiere numerique du solveur (mesure : -2,5e-29 kg/s
        dans une antenne morte) et compte pour nul.

        Rend (h_noeuds, h_sortie_branches) en J/kg. Le systeme est lineaire
        en h : resolu directement (les boucles fermees ne posent aucun
        probleme tant qu'un noeud au moins est fixe).
        """
        heat = dict(branch_heat or {})
        eps = self.STAGNANT_FLOW_RATIO * max(
            (abs(m) for m in result.flows.values()), default=0.0)
        flows = {b: (0.0 if abs(m) <= eps else m) for b, m in result.flows.items()}
        # Crash-test 2026-09-24 : sans enthalpie imposee, une boucle fermee
        # donne un systeme SINGULIER (l'enthalpie n'est definie qu'a une
        # constante pres, et n'existe pas du tout si l'apport net est non nul)
        # -- np.linalg.solve rendait -2e19 J/kg sans lever. Refus explicite.
        if not fixed_node_enthalpy:
            raise ValueError("propagate_enthalpy : aucune enthalpie imposee. Fixer "
                             "au moins un noeud (bache, vase, source) dans "
                             "fixed_node_enthalpy -- sans lui le systeme est singulier")
        unknown = set(fixed_node_enthalpy) - set(self.nodes)
        if unknown:
            raise ValueError("propagate_enthalpy : noeuds inconnus %s" % sorted(unknown))
        names = list(self.nodes)
        idx = {n: i for i, n in enumerate(names)}
        n = len(names)
        A = np.zeros((n, n))
        rhs = np.zeros(n)
        stagnant = []
        for node in names:
            i = idx[node]
            if node in fixed_node_enthalpy:
                A[i, i] = 1.0
                rhs[i] = float(fixed_node_enthalpy[node])
                continue
            total = 0.0
            for b in self._order:
                br = self.branches[b]
                m = flows[b]
                # branche entrant dans `node` (sens effectif)
                if (br.to_node == node and m > 0) or (br.from_node == node and m < 0):
                    src = br.from_node if m > 0 else br.to_node
                    q = abs(m)
                    total += q
                    A[i, idx[src]] -= q
                    rhs[i] += heat.get(b, 0.0)      # q * (Q_b / q)
            if total == 0.0:
                # Noeud STAGNANT (12/11/2026) : aucun debit n'y entre NI n'en
                # sort -- piquage laisse libre, antenne fermee. Son enthalpie
                # est indeterminee et n'influence rien : elle est rendue NaN
                # (jamais une valeur inventee) et le bilan du reste du reseau
                # se fait. Un noeud qui DEBITE sans rien recevoir reste refuse.
                if all(flows[b] == 0.0 for b in self._order
                       if node in (self.branches[b].from_node, self.branches[b].to_node)):
                    A[i, i] = 1.0
                    stagnant.append(node)
                    continue
                raise ValueError("noeud %r sans debit entrant : fixer son "
                                 "enthalpie dans fixed_node_enthalpy" % (node,))
            A[i, i] += total
        # Un noeud fixe ne suffit pas s'il n'alimente pas toute la boucle :
        # une maille isolee de tout noeud fixe reste singuliere.
        if np.linalg.matrix_rank(A) < n:
            raise ValueError("propagate_enthalpy : systeme singulier -- une partie "
                             "du reseau ne recoit aucun debit d'un noeud a enthalpie "
                             "imposee (boucle fermee sur elle-meme)")
        h = np.linalg.solve(A, rhs)
        h_nodes = {node: float(h[idx[node]]) for node in names}
        for node in stagnant:
            h_nodes[node] = float('nan')
        h_out = {}
        for b in self._order:
            br = self.branches[b]
            m = flows[b]
            src = br.from_node if m >= 0 else br.to_node
            if m == 0.0 and (math.isnan(h_nodes[br.from_node])
                             or math.isnan(h_nodes[br.to_node])):
                h_out[b] = float('nan')         # branche immobile vers un noeud stagnant
                continue
            h_out[b] = h_nodes[src] + (heat.get(b, 0.0) / abs(m) if m != 0 else 0.0)
        return h_nodes, h_out

    # -- baches a niveau variable (simulation dans le temps) -----------------
    def _tank_pressure(self, tank):
        return tank.P_top + self.rho * G * tank.level


    def add_tank(self, name, area, level, level_min=0.0, level_max=float('inf'),
                 P_top=101325.0, volume_curve=None, can_overflow=False):
        """Ajoute une bache a niveau variable (noeud a pression imposee par son
        niveau). Voir `Tank` et `simulate`."""
        tank = Tank(name, area, level, level_min, level_max, P_top,
                    volume_curve=volume_curve, can_overflow=can_overflow)
        self.add_node(name, fixed_pressure=self._tank_pressure(tank))
        self.tanks[name] = tank
        return tank


    def simulate(self, duration, dt, method='heun', controls=None, initial_flow=0.5,
                 observer=None):
        """Simulation dans le temps par regimes permanents successifs.

        A chaque pas : les consignes `controls(t, net)` sont appliquees (marche /
        arret de pompe, ouverture de vanne, consommations...) ; elles peuvent lire
        `net.last_result`, le regime resolu au pas precedent (None au depart),
        comme le ferait un regulateur echantillonne. Chaque bache impose
        sa pression P_top + rho.g.niveau, le reseau est RESOLU, puis les niveaux
        evoluent selon  A . dh/dt = Q_entrant - Q_sortant  (debit volumique net
        arrivant au noeud de la bache).

        `method` : 'euler' (explicite, celui d'EPANET : debits du debut de pas) ou
        'heun' (predicteur-correcteur, ordre 2 : deux resolutions par pas).
        Arret EXPLICITE (`completed=False`, evenement date) si un regime ne
        converge pas ou si une bache sort de [level_min ; level_max].
        L'energie des pompes est integree (methode des trapezes).
        `observer(t, net, res)` : appele apres chaque regime enregistre (etat des
        elements a cet instant), pour l'historique des composants.
        """
        if method not in ('euler', 'heun'):
            raise ValueError("method %r inconnue ; attendu 'euler' | 'heun'" % (method,))
        if dt <= 0 or duration <= 0:
            raise ValueError("duration et dt doivent etre > 0")
        out = SimulationResult()
        t = 0.0
        flows = None
        self.last_result = None

        def regime(t_now, flows_guess):
            for tank in self.tanks.values():
                self.nodes[tank.name].fixed_pressure = self._tank_pressure(tank)
            res = self.solve(initial_flow=initial_flow, initial_flows=flows_guess)
            # dernier regime resolu, lu par les consignes (mesure d'un regulateur)
            self.last_result = res
            return res

        def net_inflow(res):
            bal = self.node_balance(res)
            return {n: bal[n] / res.rho for n in self.tanks}     # m3/s

        def powers(res):
            p = {}
            for pr in res.pumps:
                w = pr.get('shaft_power_W') or pr.get('hydraulic_power_W') or 0.0
                p[pr['name']] = float(w) if pr.get('running', True) else 0.0
            return p

        if controls:
            controls(t, self)
        res = regime(t, flows)
        if not res.converged:
            out.events.append((t, "regime initial non converge : %s" % res.message))
            return out
        out.record(t, self, res)
        if observer:
            observer(t, self, res)
        p_prev = powers(res)
        for k, w in p_prev.items():
            out.pump_power_W.setdefault(k, []).append(w)
            out.pump_energy_kWh.setdefault(k, 0.0)

        while t < duration - 1e-9:
            step = min(dt, duration - t)
            q1 = net_inflow(res)
            levels0 = {n: tk.level for n, tk in self.tanks.items()}
            if method == 'euler':
                for n, tk in self.tanks.items():
                    tk.level = tk.advance(levels0[n], q1[n], step)
            else:
                for n, tk in self.tanks.items():
                    tk.level = tk.advance(levels0[n], q1[n], step)
                pred = regime(t + step, dict(res.flows))
                if not pred.converged:
                    out.events.append((t + step, "predicteur non converge : %s" % pred.message))
                    return out
                q2 = net_inflow(pred)
                for n, tk in self.tanks.items():
                    tk.level = tk.advance(levels0[n], 0.5 * (q1[n] + q2[n]), step)
            t += step
            for n, tk in self.tanks.items():
                if tk.can_overflow and tk.level > tk.level_max:
                    # plein : le niveau reste au maximum, l'exces est deverse
                    spill = tk.volume(tk.level) - tk.volume(tk.level_max)
                    out.overflow_m3[n] = out.overflow_m3.get(n, 0.0) + spill
                    tk.level = tk.level_max
                if tk.level < tk.level_min - 1e-12:
                    out.events.append((t, "bache %s VIDE : niveau %.4f m < minimum %.4f m"
                                       % (n, tk.level, tk.level_min)))
                elif tk.level > tk.level_max + 1e-12:
                    out.events.append((t, "bache %s DEBORDE : niveau %.4f m > maximum %.4f m"
                                       % (n, tk.level, tk.level_max)))
            if out.events:
                return out
            if controls:
                controls(t, self)
            res = regime(t, dict(res.flows))
            if not res.converged:
                out.events.append((t, "regime non converge : %s" % res.message))
                return out
            out.record(t, self, res)
            if observer:
                observer(t, self, res)
            out.steps += 1
            p_now = powers(res)
            for k in set(p_prev) | set(p_now):
                e = 0.5 * (p_prev.get(k, 0.0) + p_now.get(k, 0.0)) * step / 3.6e6
                out.pump_energy_kWh[k] = out.pump_energy_kWh.get(k, 0.0) + e
                out.pump_power_W.setdefault(k, []).append(p_now.get(k, 0.0))
            p_prev = p_now
        out.completed = True
        return out

    # -- deperditions des tuyaux (couplage thermique) ------------------------
    def propagate_enthalpy_with_losses(self, result, fixed_node_enthalpy,
                                       insulation, branch_heat=None,
                                       tol_W=0.1, max_iter=50):
        """Bilan thermique avec DEPERDITIONS (ou gains) des tuyaux calorifuges.

        Reutilise le modele existant `HeatTransfer.PipeInsulationAnalysis`
        (Cengel & Ghajar 2015 : convection naturelle exterieure Churchill-Chu,
        Dittus-Boelter / laminaire cote fluide, rayonnement, conduction du tube
        et de l'isolant) -- rien n'est reimplemente ici (invariant n.6).

        `insulation` : {branche: dict} ou dict accepte les arguments du modele
        (`insulation`, `insulation_thickness`, `material`, `emissivity`,
        `Tamb`, `humidity`). La LONGUEUR est la somme des `PipeElement` de la
        branche, le DN celui du catalogue du modele dont le diametre interieur
        est le plus proche de celui du plus long tuyau.

        Meme convention que le noeud Tuyau de PyqtSimulator : la perte est
        evaluee a la temperature d'ENTREE du fluide dans la branche. La perte
        dependant de la temperature et la temperature de la perte, le systeme
        est resolu par substitutions successives ; la convergence est MESUREE
        (variation maximale des pertes entre deux passes, en W) et rendue.

        Rend (h_noeuds, h_sortie_branches, pertes_W, info) ; pertes_W > 0 est
        une PERTE du fluide, < 0 un GAIN (eau glacee dans un local chaud) ;
        info = {'iterations', 'converged', 'delta_W'}.
        """
        from HeatTransfer import PipeInsulationAnalysis as PIA
        base = dict(branch_heat or {})
        unknown = set(insulation) - set(self.branches)
        if unknown:
            raise ValueError("deperditions : branches inconnues %s" % sorted(unknown))
        geometry = {}
        for b in insulation:
            pipes = [e for e in self.branches[b].elements if isinstance(e, PipeElement)]
            if not pipes:
                raise ValueError("deperditions : la branche %r ne porte aucun PipeElement" % b)
            longest = max(pipes, key=lambda e: e.L)
            dn = min(PIA.Object.DN_TABLE,
                     key=lambda k: abs(PIA.Object.DN_TABLE[k]['di'] - longest.d))
            geometry[b] = (sum(e.L for e in pipes), dn)

        losses = {b: 0.0 for b in insulation}
        delta, it = None, 0
        for it in range(1, max_iter + 1):
            heat = dict(base)
            for b, q in losses.items():
                heat[b] = heat.get(b, 0.0) - q
            h_nodes, h_out = self.propagate_enthalpy(result, fixed_node_enthalpy, heat)
            new = {}
            for b, spec in insulation.items():
                br = self.branches[b]
                m = result.flows[b]
                if m == 0.0:
                    new[b] = 0.0            # fluide immobile : hors du domaine du modele
                    continue
                src = br.from_node if m > 0 else br.to_node
                T_in = ThermoPropsSI('T', 'P', result.pressures[src], 'H', h_nodes[src],
                                     self.fluid) - 273.15
                L, dn = geometry[b]
                kwargs = dict(spec)
                model = PIA.Object(fluid=self.fluid, T_fluid=T_in,
                                   F_m3h=abs(m) / result.rho * 3600.0, DN=dn,
                                   L_tube=L, P_fluid=result.pressures[src], **kwargs)
                import contextlib as _cl
                import io as _io
                import warnings as _w
                with _cl.redirect_stdout(_io.StringIO()), _w.catch_warnings():
                    _w.simplefilter('ignore')
                    model.calculate()
                new[b] = float(model.q_total)
            delta = max((abs(new[b] - losses[b]) for b in new), default=0.0)
            losses = new
            if delta < tol_W:
                break
        heat = dict(base)
        for b, q in losses.items():
            heat[b] = heat.get(b, 0.0) - q
        h_nodes, h_out = self.propagate_enthalpy(result, fixed_node_enthalpy, heat)
        info = {'iterations': it, 'converged': bool(delta is not None and delta < tol_W),
                'delta_W': delta}
        return h_nodes, h_out, losses, info


# ---------------------------------------------------------------------------
# Baches a niveau variable : simulation dans le temps (regimes permanents
# successifs), 2026-09-24
# ---------------------------------------------------------------------------

class Tank:
    """Bache / reservoir a surface libre, section constante `area` (m2).

    Pression au noeud (fond de bache, la ou se raccordent les tuyauteries) :
        p = P_top + rho . g . niveau
    `P_top` : pression du ciel de bache (atmospherique pour une bache ouverte,
    pression de gaz pour un reservoir sous pression). Le niveau est borne par
    [level_min ; level_max] : le franchir ARRETE la simulation (evenement),
    il n'est jamais ecrete en silence.
    """

    def __init__(self, name, area, level, level_min=0.0, level_max=float('inf'),
                 P_top=101325.0, volume_curve=None, can_overflow=False):
        # COURBE DE VOLUME (2026-11-09) : cuve non cylindrique (cone, cuve
        # couchee, bassin), comme EPANET 2.2 (input1.c, hydraul.c tankvolume /
        # tankgrade) : V(niveau) affine par morceaux, niveaux et volumes
        # strictement croissants ; le niveau doit rester DANS la courbe.
        # Sans courbe : section constante `area`, arithmetique inchangee.
        self.volume_curve = None
        if volume_curve is not None:
            pts = [(float(h), float(v)) for h, v in volume_curve]
            if len(pts) < 2 or any(b[0] <= a[0] or b[1] <= a[1]
                                   for a, b in zip(pts, pts[1:])):
                raise ValueError("bache %r : courbe de volume a niveaux ET volumes "
                                 "strictement croissants, 2 points au moins" % (name,))
            if level_max == float('inf'):
                # la courbe DEFINIT la cuve : son sommet en est le niveau maximal
                level_max = pts[-1][0]
            if not (pts[0][0] <= level_min and level_max <= pts[-1][0]):
                raise ValueError("bache %r : [level_min ; level_max] doit tenir dans "
                                 "la courbe de volume [%g ; %g] m"
                                 % (name, pts[0][0], pts[-1][0]))
            self.volume_curve = pts
        elif area is None or area <= 0:
            raise ValueError("bache %r : section > 0 requise, recu %r" % (name, area))
        if not level_min <= level <= level_max:
            raise ValueError("bache %r : niveau initial %g hors de [%g ; %g]"
                             % (name, level, level_min, level_max))
        self.name = name
        self.area = None if area is None else float(area)
        self.level = float(level)
        self.level_min, self.level_max = float(level_min), float(level_max)
        self.P_top = float(P_top)
        # DEBORDEMENT (2026-11-09), option d'EPANET 2.2 (CanOverflow) : plein,
        # le niveau reste a level_max et l'exces DEVERSE est compte, au lieu
        # d'arreter la simulation. Defaut : arret, comme avant.
        self.can_overflow = bool(can_overflow)
        if self.can_overflow and self.level_max == float('inf'):
            raise ValueError("bache %r : debordement sans niveau maximal" % (name,))

    def volume(self, level):
        """Volume (m3) au niveau `level`, mesure depuis le fond de la courbe
        (ou depuis le niveau 0 pour une section constante)."""
        if self.volume_curve is None:
            return self.area * level
        pts = self.volume_curve
        i = 0
        while i < len(pts) - 2 and level > pts[i + 1][0]:
            i += 1
        (h0, v0), (h1, v1) = pts[i], pts[i + 1]
        return v0 + (v1 - v0) * (level - h0) / (h1 - h0)

    def level_of(self, volume):
        """Niveau (m) du volume `volume` (inverse de `volume`)."""
        if self.volume_curve is None:
            return volume / self.area
        pts = self.volume_curve
        i = 0
        while i < len(pts) - 2 and volume > pts[i + 1][1]:
            i += 1
        (h0, v0), (h1, v1) = pts[i], pts[i + 1]
        return h0 + (h1 - h0) * (volume - v0) / (v1 - v0)

    def advance(self, level0, q, step):
        """Niveau apres `step` s a debit volumique net entrant `q` (m3/s).
        Section constante : EXACTEMENT l'expression historique de `simulate`."""
        if self.volume_curve is None:
            return level0 + q / self.area * step
        return self.level_of(self.volume(level0) + q * step)


class SimulationResult:
    """Series temporelles d'une simulation a niveaux variables."""

    def __init__(self):
        self.times = []              # s
        self.levels = {}             # {bache: [m]}
        self.flows = {}              # {branche: [kg/s]}
        self.pressures = {}          # {noeud: [Pa]}
        self.pump_power_W = {}       # {pompe: [W]} (arbre si rendement, sinon hydraulique)
        self.pump_energy_kWh = {}    # {pompe: kWh cumules}
        self.overflow_m3 = {}        # {bache: m3 deverses} (can_overflow)
        self.events = []             # [(t, texte)]
        self.warnings = []           # avertissements des regimes resolus (sans doublon)
        self.completed = False
        self.steps = 0

    def record(self, t, net, res):
        self.times.append(t)
        for name, tank in net.tanks.items():
            self.levels.setdefault(name, []).append(tank.level)
        for b, m in res.flows.items():
            self.flows.setdefault(b, []).append(m)
        for n, p in res.pressures.items():
            self.pressures.setdefault(n, []).append(p)
        for w in res.warnings:
            if w not in self.warnings:
                self.warnings.append(w)
