# -*- coding: utf-8 -*-
"""Nature du fluide reçu par un port et adaptation de la perte de charge.

Un tube ou une singularité calcule sa perte de charge comme pour un liquide :
masse volumique et viscosité prises UNE fois, à l'état d'entrée (P, h). C'est
exact pour un liquide ; pour un gaz ou une vapeur, la masse volumique baisse
le long de l'écoulement, et le calcul sous-estime la perte. Ce module lit
l'état du port, en déduit le régime, et choisit la méthode de la littérature.

RÉGIMES (CoolProp, phase à (P, h))
----------------------------------
* ``liquid`` : liquide, liquide supercritique, liquide saturé (titre 0),
  fluides incompressibles ``INCOMP::`` et solutions. **Le calcul existant
  est rendu tel quel, au bit près** : aucune valeur ne change pour l'eau
  liquide.
* ``gas`` : gaz, vapeur sèche ou surchauffée (titre 1 compris), gaz
  supercritique (air, méthane, azote...).
* ``two_phase`` : 0 < titre < 1 (vapeur humide).
* ``undetermined`` : phase non calculable (mélange sans fonction de phase) :
  le calcul existant est rendu, et le port le dit.

GAZ ET VAPEUR : RÈGLE DE CRANE / RENNELS
----------------------------------------
Crane TP-410 (2013) ch.1 p.1-8 et Rennels (2022) §4.2 p.34 :

* ΔP < 10 % de P₁ : la masse volumique d'entrée (ou de sortie) donne une
  précision raisonnable. **Le calcul existant est rendu tel quel.**
* 10 % < ΔP < 40 % : masse volumique moyenne entre entrée et sortie.
* au-delà : équations de l'écoulement compressible ; le débit d'un gaz dans
  une conduite a un maximum (vitesse du son, Crane p.1-11) qu'aucune baisse
  de la pression aval ne dépasse.

Pour le tube droit, la méthode « propriétés moyennes complète » de Rennels
(eq. 4.10, p.36) est appliquée **par tronçons** courts (chacun loin sous les
10 %), avec les propriétés réelles CoolProp de chaque tronçon : elle couvre
toute la plage subsonique, gaz réel compris, et détecte le blocage sonique.
Pour une singularité (coude, vanne, rétrécissement...), seule la méthode
simple à volume massique moyen (eq. 4.8-4.9, p.35-36) est applicable sans
connaître la section ; elle est bornée à 40 %, au-delà une exception est
levée.

VAPEUR HUMIDE : LOCKHART-MARTINELLI
-----------------------------------
Tube droit : Perry (2008) sect.6 p.6-26/6-27, eq. 6-131 à 6-134, cas
turbulent-turbulent (Y_L = 1 + 20/X + 1/X²), appliquée par tronçons avec le
titre local (détente isenthalpique). Précision annoncée par Perry : environ
50 %, diamètres jusqu'à environ 0,1 m. Une phase laminaire lève une
exception (seule la courbe turbulent-turbulent est publiée sous forme
d'équation).

Réseau maillé (``network.HydraulicNetwork``) : gaz sous 10 % de perte par
branche, masse volumique constante inchangée ; au-delà, gaz isotherme
(Rennels eq. 4.25b, masse volumique à la pression moyenne de chaque branche
plus accélération), gazoduc de Rennels §4.10 retrouvé.

Singularités en diphasique : AUCUNE corrélation dans les sources détenues
(Perry p.6-28 renvoie à Chenoweth et Martin 1955, non détenu). Une exception
est levée, sauf si l'appelant déclare l'hypothèse homogène
(``two_phase_policy='homogeneous'``, le calcul existant, qui est le cas B = 1
de Chisholm 1985 eq. 11), ou fournit un coefficient B
(``two_phase_policy='chisholm'``, ``chisholm_B``) : Chisholm (1985) eq. 6 et
11. Les B des coudes et vannes sont dans le livre de 1983, non détenu.
"""

import logging
import math
import threading

import CoolProp.CoolProp as CP
from CoolProp.CoolProp import PropsSI

from ThermodynamicCycles.References import cite

CITATION_CRANE_RULE = cite(
    'crane_tp410', chapter='1', page='1-8',
    note="DeltaP < 10 % de P1 : masse volumique d'entree ou de sortie ; "
         "10 a 40 % : masse volumique moyenne ; au-dela : ecoulement "
         "compressible")
CITATION_CRANE_CHOKED = cite(
    'crane_tp410', chapter='1', page='1-11',
    note="debit limite : la vitesse ne depasse pas celle du son en sortie")
CITATION_RENNELS_METHODS = cite(
    'rennels_2022', chapter='4', section='4.2', page='34',
    note="methodes 1 (< 10 %) et 2 (< 40 %, proprietes moyennes)")
CITATION_RENNELS_SIMPLE_AVG = cite(
    'rennels_2022', chapter='4', section='4.3.2.1', page='35-36',
    note="eq. 4.8-4.9 : DeltaP = K w^2 v_moy / (2 g A^2), v_moy = (v1+v2)/2, "
         "volumes estimes a enthalpie constante")
CITATION_RENNELS_COMPREHENSIVE = cite(
    'rennels_2022', chapter='4', section='4.3.2.2', page='36-37',
    note="eq. 4.10 : terme d'acceleration (v2 - v1) et terme d'altitude "
         "(Z2 - Z1)/v_moy")
CITATION_PERRY_COMPRESSIBLE = cite(
    'perry_2008', chapter='6', page='6-22',
    note="compressible des que la masse volumique varie de plus de 5 a 10 %")
CITATION_PERRY_LM = cite(
    'perry_2008', chapter='6', page='6-26/6-27',
    note="Lockhart-Martinelli, eq. 6-131 a 6-134, turbulent-turbulent "
         "Y_L = 1 + 20/X + 1/X^2 ; precision ~50 %, D <= ~0,1 m")
CITATION_CHISHOLM_B = cite(
    'chisholm_1985', page='48-49',
    note="eq. 6 et 11 : Dp = DpLo + (DpGo - DpLo)(B x (1-x) + x^2) pour un "
         "processus independant du Reynolds ; B = 1 : homogene (eq. 5)")
CITATION_PERRY_FITTINGS = cite(
    'perry_2008', chapter='6', page='6-28',
    note="singularites en diphasique : renvoi a Chenoweth et Martin 1955 "
         "(non detenu)")

#: ΔP/P₁ en dessous duquel la masse volumique d'entrée suffit (Crane p.1-8).
INCOMPRESSIBLE_LIMIT = 0.10
#: ΔP/P₁ au-delà duquel la masse volumique moyenne ne suffit plus.
AVERAGE_DENSITY_LIMIT = 0.40
#: Diamètre au-delà duquel Perry ne garantit plus la précision de L-M (m).
LM_MAX_DIAMETER_M = 0.1
#: Coefficient de Chisholm du cas turbulent-turbulent (Perry eq. 6-134).
LM_C_TURBULENT = 20.0

CITATION_MSH = cite('muller_steinhagen_heck_1986', page='298-299',
                    note='eq. 2-7 (Blasius / 64/Re a Re = 1187), restriction eq. 10')
#: Müller-Steinhagen & Heck 1986, eq. 10 : Re_lo = m d / (A mu_l) > 100.
MSH_RE_LO_MIN = 100.0


def msh_gradient(m_dot, x, rho_l, rho_g, mu_l, mu_g, D):
    """Gradient de pression par frottement (Pa/m), Müller-Steinhagen & Heck,
    Chem. Eng. Process. 20 (1986) 297-308, eq. 2 à 7 (p. 298-299) :

        A = (dp/dL)_lo, B = (dp/dL)_go  (TOUT le débit en liquide / en gaz),
        f = 64/Re si Re < 1187, sinon 0,3164/Re^0,25 (eq. 3-4, Blasius),
        G = A + 2 (B − A) x (eq. 6),  dp/dL = G (1 − x)^(1/3) + B x³ (eq. 7).

    Codé d'après l'article : ``fluids.two_phase.Muller_Steinhagen_Heck`` prend
    le frottement de Colebrook (``friction_factor``) au lieu de celui de
    l'article -- écart mesuré dans les tests. Restriction eq. 10 :
    Re_lo > 100, sinon ``FluidRegimeError``."""
    if not 0.0 <= x <= 1.0:
        raise FluidRegimeError("Müller-Steinhagen & Heck : titre hors de [0, 1]")
    A_s = math.pi * D * D / 4.0
    G = m_dot / A_s

    def grad(rho, mu):
        Re = G * D / mu
        f = 64.0 / Re if Re < 1187.0 else 0.3164 / Re ** 0.25
        return f / D * G * G / (2.0 * rho)

    Re_lo = G * D / mu_l
    if Re_lo <= MSH_RE_LO_MIN:
        raise FluidRegimeError("Müller-Steinhagen & Heck : Re_lo = %.0f <= 100 "
                               "(restriction eq. 10 de l'article)" % Re_lo)
    A, B = grad(rho_l, mu_l), grad(rho_g, mu_g)
    Gm = A + 2.0 * (B - A) * x
    return Gm * (1.0 - x) ** (1.0 / 3.0) + B * x ** 3

G_STANDARD = 9.80665

_LIQUID_PHASES = (0, 3)          # liquide, liquide supercritique
_GAS_PHASES = (1, 2, 4, 5)       # supercritique, gaz supercritique, critique, gaz
_TWO_PHASE = 6


class FluidRegimeError(ValueError):
    """Le régime du fluide sort du domaine de la méthode publiée."""


class ChokedFlowError(FluidRegimeError):
    """Le débit demandé dépasse le débit maximal (vitesse du son atteinte)."""


class TwoPhaseSingularityUnsupportedError(NotImplementedError):
    """Aucune corrélation diphasique de singularité dans les sources détenues."""


class FluidRegime:
    """État lu sur le port : régime, titre, phase CoolProp."""

    __slots__ = ('regime', 'quality', 'phase_index', 'reason')

    def __init__(self, regime, quality=None, phase_index=None, reason=''):
        self.regime = regime
        self.quality = quality
        self.phase_index = phase_index
        self.reason = reason

    @property
    def is_liquid(self):
        return self.regime == 'liquid'

    def __repr__(self):
        return 'FluidRegime(%r, quality=%r)' % (self.regime, self.quality)


def _fluidport_module():
    import importlib
    return importlib.import_module('ThermodynamicCycles.FluidPort.FluidPort')


def _is_pure_coolprop_name(fluid):
    """Vrai si le nom est passé tel quel à CoolProp (fluide pur ou HEOS)."""
    fp = _fluidport_module()
    if fp._mixture_payload_from_fluid(fluid):
        return False
    if fp._solution_payload_from_fluid(fluid):
        return False
    if fp._humid_payload_from_fluid(fluid):
        return False
    return fluid != 'composition'


def detect_regime(fluid, P, h):
    """Régime du fluide à l'état (P [Pa], h [J/kg]).

    Ne lève jamais : un état dont la phase n'est pas calculable rend
    ``undetermined`` (le calcul existant s'applique, et le port le dit).
    """
    if not isinstance(fluid, str) or P is None or h is None:
        return FluidRegime('undetermined', reason='etat incomplet')
    if fluid.upper().startswith('INCOMP::'):
        return FluidRegime('liquid', reason='fluide incompressible CoolProp')
    fp = _fluidport_module()
    if fp._oil.is_oil(fluid):
        return FluidRegime('liquid', reason='huile minerale (oil_properties)')
    if fp._solution_payload_from_fluid(fluid):
        return FluidRegime('liquid', reason='solution (Choi-Okos)')
    humid = fp._humid_payload_from_fluid(fluid)
    if humid and humid.get('backend') == 'humid_gas_mixture':
        return FluidRegime('gas', reason='melange de gaz humide')
    if not _is_pure_coolprop_name(fluid):
        return FluidRegime('undetermined', reason='melange sans fonction de phase')
    try:
        phase = int(round(PropsSI('Phase', 'P', float(P), 'H', float(h), fluid)))
    except Exception as exc:  # backend sans calc_phase
        return FluidRegime('undetermined', reason='phase non calculable : %s' % exc)
    if phase in _LIQUID_PHASES:
        return FluidRegime('liquid', phase_index=phase)
    if phase in _GAS_PHASES:
        return FluidRegime('gas', phase_index=phase)
    if phase == _TWO_PHASE:
        x = float(PropsSI('Q', 'P', float(P), 'H', float(h), fluid))
        if x <= 0.0:
            return FluidRegime('liquid', quality=0.0, phase_index=phase,
                               reason='liquide sature')
        if x >= 1.0:
            return FluidRegime('gas', quality=1.0, phase_index=phase,
                               reason='vapeur saturee seche')
        return FluidRegime('two_phase', quality=x, phase_index=phase)
    return FluidRegime('undetermined', phase_index=phase,
                       reason='phase CoolProp %d' % phase)


# ---------------------------------------------------------------------------
# Singularités
# ---------------------------------------------------------------------------

def adapt_singular_dp(fluid, P_ref, h, dp_incompressible, upstream=False,
                      two_phase_policy='raise', chisholm_B=None):
    """Perte de charge d'une singularité adaptée au fluide.

    ``dp_incompressible`` est la perte calculée par le modèle avec la masse
    volumique à (P_ref, h). ``upstream`` : P_ref est la pression AVAL (le
    modèle remonte l'amont).

    Rend ``(dp, info)``. Pour un liquide, ``dp`` est ``dp_incompressible``
    lui-même (même objet, aucune opération).
    """
    regime = detect_regime(fluid, P_ref, h)
    info = {'regime': regime.regime, 'quality': regime.quality,
            'method': 'incompressible (calcul existant)',
            'dp_incompressible': dp_incompressible, 'citations': []}
    if regime.regime in ('liquid', 'undetermined'):
        if regime.regime == 'undetermined':
            info['method'] = 'incompressible (regime non determine : %s)' % regime.reason
        return dp_incompressible, info

    if regime.regime == 'two_phase':
        if two_phase_policy == 'homogeneous':
            # Chisholm (1985) eq. 5 et 11 : l'homogene est le cas B = 1 ; le
            # modele a deja calcule a la masse volumique homogene (CoolProp).
            info['method'] = ('homogene = Chisholm B = 1 (hypothese DECLAREE '
                              'par l\'appelant)')
            info['citations'] = [CITATION_CHISHOLM_B, CITATION_PERRY_FITTINGS]
            return dp_incompressible, info
        if two_phase_policy == 'chisholm':
            if chisholm_B is None or not chisholm_B > 0:
                raise ValueError(
                    "two_phase_policy='chisholm' : fournir chisholm_B > 0. Les "
                    "valeurs des coudes et vannes sont dans Chisholm (1983, "
                    "livre non detenu) ; l'article de 1985 n'en tabule pas.")
            return _chisholm_singular_dp(fluid, float(P_ref), float(h),
                                         float(dp_incompressible),
                                         float(chisholm_B), regime, info)
        raise TwoPhaseSingularityUnsupportedError(
            "singularite en vapeur humide (titre %.3f) : aucune correlation "
            "diphasique de singularite dans les sources detenues (Perry 2008 "
            "p.6-28 renvoie a Chenoweth et Martin 1955, non detenu ; "
            "methode B de Chisholm 1983 a acquerir). Pour reprendre le calcul "
            "homogene existant, declarer two_phase_policy='homogeneous' ; "
            "avec un coefficient B connu, two_phase_policy='chisholm' et "
            "chisholm_B (Chisholm 1985 eq. 11)."
            % regime.quality)

    # Gaz ou vapeur
    try:
        dp0 = float(dp_incompressible)
    except (TypeError, ValueError):
        return dp_incompressible, info
    P_ref = float(P_ref)
    p_inlet0 = P_ref + dp0 if upstream else P_ref
    ratio0 = dp0 / p_inlet0 if p_inlet0 > 0 else float('inf')
    info['ratio_incompressible'] = ratio0
    info['citations'] = [CITATION_CRANE_RULE, CITATION_RENNELS_METHODS]
    if dp0 <= 0.0 or ratio0 <= INCOMPRESSIBLE_LIMIT:
        info['method'] = 'incompressible, DeltaP/P1 <= 10 % (Crane p.1-8)'
        return dp_incompressible, info

    # Rennels eq. 4.8-4.9 : DeltaP = (K G^2 / 2) * v_moy. Le modèle a calculé
    # dp0 = (K G^2 / 2) * v_ref, d'où DeltaP = dp0 * v_moy / v_ref.
    rho_ref = float(PropsSI('D', 'P', P_ref, 'H', float(h), fluid))
    v_ref = 1.0 / rho_ref

    def gap(dp):
        P_other = P_ref + dp if upstream else P_ref - dp
        v_other = 1.0 / float(PropsSI('D', 'P', P_other, 'H', float(h), fluid))
        return dp - dp0 * 0.5 * (v_ref + v_other) / v_ref

    from scipy.optimize import brentq
    if upstream:
        # pression aval connue : v_amont < v_aval, la solution est dans ]0, dp0]
        dp = brentq(gap, 0.0, dp0, xtol=1e-10 * P_ref, rtol=1e-14)
    else:
        # pression amont connue : la solution est au-dela de dp0 ; on cherche
        # le premier changement de signe avant P_aval = 0.
        if dp0 >= P_ref:
            raise FluidRegimeError(
                "singularite en gaz : la perte incompressible (%.0f Pa) depasse "
                "deja la pression amont (%.0f Pa) -- debit impossible a cette "
                "pression (blocage, Crane p.1-11)." % (dp0, P_ref))
        lo, hi = dp0, None
        for k in range(1, 400):
            trial = dp0 + (0.999 * P_ref - dp0) * k / 399.0
            if gap(trial) >= 0.0:
                hi = trial
                break
            lo = trial
        if hi is None:
            raise FluidRegimeError(
                "singularite en gaz : la masse volumique moyenne (Rennels eq. "
                "4.8-4.9) n'a pas de solution -- en gaz parfait, aucune des que "
                "la perte incompressible depasse ~34 %% de P1 (ici %.0f %%). Le "
                "debit depasse ce que la singularite peut passer a cette "
                "pression (blocage, Crane p.1-11)." % (100 * ratio0))
        dp = brentq(gap, lo, hi, xtol=1e-10 * P_ref, rtol=1e-14)
    p_inlet = P_ref + dp if upstream else P_ref
    ratio = dp / p_inlet
    info['ratio'] = ratio
    if ratio > AVERAGE_DENSITY_LIMIT:
        raise FluidRegimeError(
            "singularite en gaz : DeltaP/P1 = %.0f %% > 40 %%. La masse "
            "volumique moyenne n'est plus valable (Crane p.1-8, Rennels "
            "p.34) et une singularite seule ne donne pas la section qu'exige "
            "l'ecoulement compressible complet. Modeliser le tronçon par un "
            "tube (StraightPipe) ou reduire le debit." % (100 * ratio))
    info['method'] = ('masse volumique moyenne, 10 % < DeltaP/P1 <= 40 % '
                      '(Rennels eq. 4.8-4.9)')
    info['citations'].append(CITATION_RENNELS_SIMPLE_AVG)
    return dp, info


def _chisholm_singular_dp(fluid, P, h, dp_h, B, regime, info):
    """Chisholm (1985) eq. 6 et 11 pour une singularite (K independant du
    Reynolds) : Dp = DpLo + (DpGo - DpLo) (B x (1-x) + x^2).

    Le modele a calcule dp_h = K G^2 / (2 rho_h) a la masse volumique
    homogene ; d'ou DpLo = dp_h rho_h / rho_L et DpGo = dp_h rho_h / rho_G
    (meme flux massique, tout liquide puis tout gaz).
    """
    x = regime.quality
    rho_h = float(PropsSI('D', 'P', P, 'H', h, fluid))
    rho_l = float(PropsSI('D', 'P', P, 'Q', 0, fluid))
    rho_g = float(PropsSI('D', 'P', P, 'Q', 1, fluid))
    dp_lo = dp_h * rho_h / rho_l
    dp_go = dp_h * rho_h / rho_g
    psi = B * x * (1.0 - x) + x * x
    info['method'] = 'Chisholm B = %g (eq. 11), x = %.3f' % (B, x)
    info['citations'] = [CITATION_CHISHOLM_B]
    info['psi'] = psi
    return dp_lo + (dp_go - dp_lo) * psi, info


# ---------------------------------------------------------------------------
# Tube droit
# ---------------------------------------------------------------------------

_LOCAL = threading.local()


def _abstract_state(fluid):
    """AbstractState CoolProp par fluide et par thread (un flash, trois
    sorties) ; None si le fluide ne s'y prete pas (repli sur PropsSI)."""
    cache = getattr(_LOCAL, 'states', None)
    if cache is None:
        cache = _LOCAL.states = {}
    if fluid not in cache:
        backend, name = ('HEOS', fluid)
        if '::' in fluid:
            backend, name = fluid.split('::', 1)
        try:
            cache[fluid] = CP.AbstractState(backend, name)
        except Exception:
            cache[fluid] = None
    return cache[fluid]


def _props(fluid, pair, a, b, key_a, key_b):
    st = _abstract_state(fluid)
    if st is not None:
        try:
            st.update(pair, a, b)
            return st.rhomass(), st.viscosity(), st.speed_sound()
        except Exception:
            logging.getLogger(__name__).debug("Erreur contournée : propriétés : passage à PropsSI", exc_info=True)
    rho = float(PropsSI('D', key_a[0], key_a[1], key_b[0], key_b[1], fluid))
    mu = float(PropsSI('V', key_a[0], key_a[1], key_b[0], key_b[1], fluid))
    c = float(PropsSI('A', key_a[0], key_a[1], key_b[0], key_b[1], fluid))
    return rho, mu, c


def _props_ph(fluid, P, h):
    """(rho, mu, c) a (P, h)."""
    return _props(fluid, CP.HmassP_INPUTS, h, P, ('P', P), ('H', h))


def _props_pt(fluid, P, T):
    """(rho, mu, c) a (P, T)."""
    return _props(fluid, CP.PT_INPUTS, P, T, ('P', P), ('T', T))


def _segment_count(ratio_hint):
    """Tronçons tels que chacun perde de l'ordre de 0,5 % de la pression."""
    return int(min(2000, max(50, math.ceil(ratio_hint / 0.005))))


def march_gas_pipe(fluid, P1, h1, m_dot, D, L, friction, dz=0.0,
                   process='adiabatic', n_segments=None):
    """Pression de sortie d'un tube en gaz réel, par tronçons (P₁ connue).

    Chaque tronçon applique Rennels eq. 4.10 (p.36), écrite en flux massique
    G = ṁ/A :  P_a - P_b = G² [λ (ΔL/D) v_moy / 2 + (v_b - v_a)]
                           + g Δz / v_moy
    avec les propriétés réelles CoolProp. ``process`` : 'adiabatic'
    (enthalpie d'arrêt constante, tube court calorifugé) ou 'isothermal'
    (température constante, longue conduite), Crane p.1-8.

    ``friction(Re)`` rend le coefficient de Darcy λ.
    Lève ChokedFlowError si la vitesse atteint celle du son (Crane p.1-11).
    Rend ``(P2, info)``.
    """
    if process not in ('adiabatic', 'isothermal'):
        raise ValueError("process : 'adiabatic' ou 'isothermal'")
    A = math.pi * D * D / 4.0
    G = m_dot / A
    T1 = float(PropsSI('T', 'P', P1, 'H', h1, fluid))
    rho1, mu1, c1 = _props_ph(fluid, P1, h1)
    v1 = 1.0 / rho1
    if G * v1 >= c1:
        raise ChokedFlowError(
            "vitesse d'entree %.1f m/s >= vitesse du son %.1f m/s (Crane p.1-11)"
            % (G * v1, c1))
    h_stag = h1 + 0.5 * (G * v1) ** 2
    if n_segments is None:
        lam1 = friction(G * D / mu1)
        ratio_hint = lam1 * L / D * 0.5 * G * G * v1 / P1
        n_segments = _segment_count(ratio_hint)
    dL = L / n_segments
    dz_seg = dz / n_segments

    def state(P, v_guess):
        """(v, mu, c, h) au point de pression P."""
        if process == 'isothermal':
            rho, mu, c = _props_pt(fluid, P, T1)
            return 1.0 / rho, mu, c, float(PropsSI('H', 'P', P, 'T', T1, fluid))
        v = v_guess
        for _ in range(20):
            h = h_stag - 0.5 * (G * v) ** 2
            rho, mu, c = _props_ph(fluid, P, h)
            v_new = 1.0 / rho
            if abs(v_new - v) <= 1e-12 * v:
                v = v_new
                break
            v = v_new
        return v, mu, c, h

    P, v, mu, h = P1, v1, mu1, h1
    for _ in range(n_segments):
        lam = friction(G * D / mu)
        dp = lam * dL / D * 0.5 * G * G * v
        for _ in range(60):
            Pb = P - dp
            if Pb <= 0.0:
                raise ChokedFlowError(
                    "la pression tombe a zero dans le tube : debit superieur au "
                    "debit maximal (Crane p.1-11)")
            vb, mub, cb, hb = state(Pb, v)
            v_avg = 0.5 * (v + vb)
            lam = friction(G * D / (0.5 * (mu + mub)))
            dp_new = (G * G * (lam * dL / D * 0.5 * v_avg + (vb - v))
                      + G_STANDARD * dz_seg / v_avg)
            if abs(dp_new - dp) <= 1e-11 * P:
                dp = dp_new
                break
            dp = dp_new
        else:
            raise FluidRegimeError("tronçon de tube en gaz : non convergence")
        Pb = P - dp
        vb, mub, cb, hb = state(Pb, v)
        if G * vb >= cb:
            raise ChokedFlowError(
                "vitesse du son atteinte dans le tube (%.1f m/s a %.0f Pa) : "
                "debit superieur au debit maximal (Crane p.1-11)"
                % (G * vb, Pb))
        P, v, mu, h = Pb, vb, mub, hb
    info = {
        'method': ('gaz reel par %d troncons, %s (Rennels eq. 4.10)'
                   % (n_segments, 'adiabatique' if process == 'adiabatic'
                      else 'isotherme')),
        'n_segments': n_segments, 'process': process,
        'V_out': G * v, 'rho_out': 1.0 / v, 'h_out': h,
        'mach_out': G * v / float(PropsSI('A', 'P', P, 'H', h, fluid)),
        'citations': [CITATION_CRANE_RULE, CITATION_CRANE_CHOKED,
                      CITATION_RENNELS_COMPREHENSIVE],
    }
    return P, info


def _saturation_props(fluid, P, h):
    """(titre, rho_L, rho_G, mu_L, mu_G) a (P, h), phases a saturation."""
    st = _abstract_state(fluid)
    if st is not None:
        try:
            st.update(CP.HmassP_INPUTS, h, P)
            x = st.Q()
            st.update(CP.PQ_INPUTS, P, 0.0)
            rho_l, mu_l = st.rhomass(), st.viscosity()
            st.update(CP.PQ_INPUTS, P, 1.0)
            rho_g, mu_g = st.rhomass(), st.viscosity()
            return x, rho_l, rho_g, mu_l, mu_g
        except Exception:
            logging.getLogger(__name__).debug("Erreur contournée : saturation : passage à PropsSI", exc_info=True)
    return (float(PropsSI('Q', 'P', P, 'H', h, fluid)),
            float(PropsSI('D', 'P', P, 'Q', 0, fluid)),
            float(PropsSI('D', 'P', P, 'Q', 1, fluid)),
            float(PropsSI('V', 'P', P, 'Q', 0, fluid)),
            float(PropsSI('V', 'P', P, 'Q', 1, fluid)))


def march_two_phase_pipe(fluid, P1, h1, m_dot, D, L, friction_dp,
                         n_segments=None, method='lockhart_martinelli'):
    """Pression de sortie d'un tube en vapeur humide (Lockhart-Martinelli).

    Perry (2008) eq. 6-131 à 6-134 : (ΔP/L)_TP = Y_L (ΔP/L)_L,
    X² = (ΔP/L)_L/(ΔP/L)_G, Y_L = 1 + 20/X + 1/X² (turbulent-turbulent).
    Chaque phase « seule » s'écoule avec son propre débit dans toute la
    section, à ses propriétés de saturation. Titre local par détente
    isenthalpique, tronçon par tronçon.

    ``friction_dp(dL, rho, V, Re)`` : perte d'un tronçon en monophasique
    (la loi du tube lui-même). Rend ``(P2, info)``.

    ``method`` (02/12/2026, défaut inchangé) : 'lockhart_martinelli' ou
    'muller_steinhagen_heck' (``msh_gradient``, tube lisse, Blasius de
    l'article ; accepte une phase liquide peu chargée tant que Re_lo > 100).
    """
    if method not in ('lockhart_martinelli', 'muller_steinhagen_heck'):
        raise ValueError("method : 'lockhart_martinelli' ou 'muller_steinhagen_heck'")
    A = math.pi * D * D / 4.0
    if n_segments is None:
        n_segments = 100
    dL = L / n_segments
    P = P1
    x_in = None
    for _ in range(n_segments):
        x, rho_l, rho_g, mu_l, mu_g = _saturation_props(fluid, P, h1)
        if not 0.0 < x < 1.0:
            raise FluidRegimeError(
                "le titre sort de ]0, 1[ dans le tube (x = %.4f a %.0f Pa) : "
                "changement de regime non suivi" % (x, P))
        if x_in is None:
            x_in = x
        if method == 'muller_steinhagen_heck':
            P = P - msh_gradient(m_dot, x, rho_l, rho_g, mu_l, mu_g, D) * dL
            if P <= 0.0:
                raise FluidRegimeError(
                    "vapeur humide : la pression tombe a zero dans le tube")
            continue
        m_l = m_dot * (1.0 - x)
        m_g = m_dot * x
        V_l = m_l / (rho_l * A)
        V_g = m_g / (rho_g * A)
        Re_l = rho_l * V_l * D / mu_l
        Re_g = rho_g * V_g * D / mu_g
        if Re_l < 4000 or Re_g < 4000:
            raise FluidRegimeError(
                "Lockhart-Martinelli : phase %s laminaire ou transitoire "
                "(Re_L = %.0f, Re_G = %.0f) ; seule la correlation "
                "turbulent-turbulent (Perry eq. 6-134) est publiee sous forme "
                "d'equation." % ('liquide' if Re_l < 4000 else 'gazeuse',
                                 Re_l, Re_g))
        dp_l = friction_dp(dL, rho_l, V_l, Re_l)
        dp_g = friction_dp(dL, rho_g, V_g, Re_g)
        X = math.sqrt(dp_l / dp_g)
        Y_l = 1.0 + LM_C_TURBULENT / X + 1.0 / (X * X)
        dp = Y_l * dp_l
        P = P - dp
        if P <= 0.0:
            raise FluidRegimeError(
                "vapeur humide : la pression tombe a zero dans le tube")
    x_out = float(PropsSI('Q', 'P', P, 'H', h1, fluid))
    if method == 'muller_steinhagen_heck':
        info = {
            'method': ('Muller-Steinhagen & Heck 1986 par %d troncons (eq. 7, '
                       'tube lisse)' % n_segments),
            'n_segments': n_segments, 'quality_in': x_in, 'quality_out': x_out,
            'citations': [CITATION_MSH],
        }
        return P, info
    info = {
        'method': ('Lockhart-Martinelli turbulent-turbulent par %d troncons '
                   '(Perry eq. 6-134), precision ~50 %%' % n_segments),
        'n_segments': n_segments, 'quality_in': x_in, 'quality_out': x_out,
        'citations': [CITATION_PERRY_LM],
    }
    return P, info
