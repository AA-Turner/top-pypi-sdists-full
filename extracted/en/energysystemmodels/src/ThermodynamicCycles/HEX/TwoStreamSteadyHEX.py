"""Unified steady two-stream heat exchanger core.

This core supports three compatible modes used by legacy wrappers:
- ntu: UA imposed, compute outlet states (NUT_HEX)
- lmtd_inverse: outlet temperatures imposed, compute UA (DTLM_HEX)
- pinch_design: pinch imposed, compute area A (Pinch_Monophasic_HEX)
- pinch_balance: both flows given, pinch imposed, ENTHALPY balance -- phase
  change allowed on either side (see `_calculate_pinch_balance`)

Flow arrangement of the `ntu` mode
----------------------------------
The `ntu` mode is COUNTERFLOW by default. Its effectiveness expressions are,
term for term, rows of the table below. Parallelflow came with story 80-17;
crossflow (four mixing cases, the both-unmixed one as its exact series) and
the 1-2 TEMA E shell-and-tube with the 2026-11-09 loop. The historical
counterflow expression is the `Counterflow` row of

    R. K. Shah & D. P. Sekulic, *Fundamentals of Heat Exchanger Design*,
    Wiley, Hoboken, 2003, TABLE 3.3, p.128 -- "eps-NTU Formulas and Limiting
    Values of eps for C* = 1 and NTU -> inf for Various Exchanger Flow
    Arrangements".

Until story 80-17 the class name (`TwoStreamSteadyHEX`, generic) and the
docstring said nothing of it, while the code was already specialised. The
`arrangement` parameter now NAMES that choice instead of hiding it; its
default value `'counterflow'` keeps the historical behaviour bit for bit.

Applying a counterflow relation to a parallelflow device overestimates the
effectiveness by +22.3 % at NTU = 2, C* = 0.5 and by +66.7 % at NTU = 5,
C* = 1 -- the error is moderate on poor exchangers and gross on good ones,
i.e. largest exactly where one tries to optimise. An unimplemented
arrangement therefore RAISES; it never falls back silently.

Fouling
-------
A fouling resistance adds IN SERIES to the clean conductance
(Shah & Sekulic, ch.13 "Fouling and Corrosion", 13.3.1):

    1/(UA)_fouled = 1/(UA)_clean + R_f_hot + R_f_cold

never as a multiplying factor on UA -- a factor would give a wrong
dependence on the fouling level.

`R_f_hot` and `R_f_cold` are expressed in K/W, i.e. ALREADY REFERRED TO THE
SURFACE, so that they compose directly with UA (W/K). The literature
publishes the SPECIFIC resistance `R_f_hat` in m2.K/W (Shah & Sekulic
Table 13.4, p.888, tabulates it in m2.K/kW): use
`fouling_resistance_from_area()` to convert, and never pass a specific
resistance directly -- the error would be a factor A and would pass unnoticed.
"""

import logging
from datetime import datetime
import math
import warnings

import pandas as pd
from CoolProp.CoolProp import PropsSI

from ThermodynamicCycles.FluidPort.FluidPort import FluidPort, ThermoPropsSI
from ThermodynamicCycles.FluidPort import composition as melange
from ThermodynamicCycles.HEX.stream_table import completer, dtlm, lignes_courant
from ThermodynamicCycles.recalcul import oublier, publier


def _tableau(hex_, mode, taille):
    """``df`` de l'échangeur, une ligne libellée par grandeur (SI, températures en °C).

    Les quatre premières lignes gardent la position qu'elles avaient quand le
    tableau n'avait pas de libellés (``df.iloc[2, 0]`` reste la puissance)."""
    lignes = {"Timestamp": hex_.Timestamp, "Mode": mode, "Puissance échangée (W)": hex_.Qth,
              {"UA": "UA (W/K)", "A": "Surface (m²)"}[taille]: getattr(hex_, taille)}
    for nom, port in (("Entrée côté 1", hex_.Inlet1), ("Sortie côté 1", hex_.Outlet1),
                      ("Entrée côté 2", hex_.Inlet2), ("Sortie côté 2", hex_.Outlet2)):
        T = getattr(port, "T", None)
        if T is not None:
            lignes["%s, T (°C)" % nom] = T - 273.15
    for nom, attribut in (("Efficacité (-)", "Eff"), ("NUT (-)", "NUT"),
                          ("DTLM (K)", "DTLM"), ("DTLM (K)", "LMTD")):
        v = getattr(hex_, attribut, None)
        if v is not None:
            lignes[nom] = v
    df = pd.DataFrame({"TwoStreamSteadyHEX": pd.Series(list(lignes.values()), dtype=object).values},
                      index=list(lignes))
    # C1 et C2 ne sont calculés que dans ces deux modes ; ailleurs, m·Cp moyen Q/ΔT
    C = (hex_.C1, hex_.C2) if mode in ("ntu", "lmtd_inverse") else (None, None)
    cote1 = lignes_courant("côté 1", hex_.Inlet1, hex_.Outlet1, hex_.Qth, C[0])
    cote2 = lignes_courant("côté 2", hex_.Inlet2, hex_.Outlet2, hex_.Qth, C[1])
    bilan = {} if None in C else {"Cmin (W/K)": hex_.Cmin, "Rapport Cmin/Cmax (-)": hex_.R}
    T = [c.get("%s côté %d, T (°C)" % (sens, i)) for i, c in ((1, cote1), (2, cote2)) for sens in ("Entrée", "Sortie")]
    if None not in T:
        bilan["Écart entrée 1 - sortie 2 (K)"] = T[0] - T[3]
        bilan["Écart sortie 1 - entrée 2 (K)"] = T[1] - T[2]
        if "DTLM (K)" not in lignes:
            bilan["DTLM à contre-courant (K)"] = dtlm(T[0] - T[3], T[1] - T[2])
    return completer(df, cote1, cote2, bilan)


class UnsupportedArrangementError(ValueError):
    """Flow arrangement not implemented by this core.

    Subclasses ValueError so that existing callers keep catching it, but
    names the cause. Raising is deliberate: silently falling back on
    counterflow is the most expensive failure mode of this component
    (+66.7 % at NTU = 5, C* = 1, with no signal at all).
    """


#: Arrangements implemented by `effectiveness()`, all from Shah & Sekulic
#: 2003 Table 3.3 p.128. Crossflow and 1-2 shell-and-tube added 2026-11-09.
#: The crossflow names say WHICH side is mixed: a bare 'crossflow' is
#: ambiguous (four different formulas) and keeps raising.
ARRANGEMENTS = (
    'counterflow', 'parallelflow',
    'crossflow_both_unmixed', 'crossflow_cmin_mixed', 'crossflow_cmax_mixed',
    'crossflow_both_mixed', 'shell_and_tube_1_2',
)

#: Truncation of the crossflow-unmixed series: terms below this are dropped,
#: and the sum is REFUSED if it has not reached it after `_SERIES_MAX_TERMS`.
_SERIES_TOL = 1e-17
_SERIES_MAX_TERMS = 20000


def effectiveness_counterflow(ntu, c_star):
    """eps-NTU effectiveness of a counterflow exchanger.

    eps = (1 - exp[-NTU(1 - C*)]) / (1 - C* exp[-NTU(1 - C*)])   C* < 1
    eps = NTU / (1 + NTU)                                        C* = 1

    Shah & Sekulic 2003, Table 3.3, p.128, row "Counterflow".

    The `C* = 1` branch is not a numerical convenience: the general form is
    0/0 there. The 1e-9 threshold reproduces the historical behaviour of this
    module exactly.
    """
    if abs(1.0 - c_star) < 1e-9:
        return ntu / (1.0 + ntu)
    expv = math.exp(-ntu * (1.0 - c_star))
    return (1.0 - expv) / (1.0 - c_star * expv)


def effectiveness_parallelflow(ntu, c_star):
    """eps-NTU effectiveness of a parallelflow (co-current) exchanger.

    eps = (1 - exp[-NTU(1 + C*)]) / (1 + C*)

    Shah & Sekulic 2003, Table 3.3, p.128, row "Parallelflow", GENERAL
    formula. Unlike counterflow this expression has no singularity at
    C* = 1, so no special case is needed.

    ERRATUM OF THE PRINTED SOURCE, relied upon here. The `C* = 1` cell of
    that same row prints `eps = 1/2 [1 - exp(-NTU)]`, whereas the general
    formula evaluated at C* = 1 gives `[1 - exp(-2 NTU)]/2`: the factor 2 is
    missing from the exponent of the cell. The two disagree from NTU > 0 on
    (NTU = 1: 0.3161 printed against 0.4323). The GENERAL formula is used.
    Defect of the book, present identically in its text layer and on the page
    rendered at 420 dpi -- not a transcription error.
    """
    return (1.0 - math.exp(-ntu * (1.0 + c_star))) / (1.0 + c_star)


def effectiveness_crossflow_both_unmixed(ntu, c_star):
    """Crossflow, both fluids unmixed -- EXACT series of Table 3.3 p.128:

    eps = 1 - exp(-NTU) - exp[-(1 + C*) NTU] sum_{n>=1} C*^n P_n(NTU)
    P_n(y) = 1/(n+1)! sum_{j=1..n} (n + 1 - j)/j! y^(n+j)

    Summed in log space (y^(n+j) overflows from NTU ~ 50) until a whole
    order n contributes less than 1e-17, after the terms have peaked. Not an
    approximation: a sum that does not reach that tolerance RAISES.
    """
    if ntu <= 0.0:
        return 0.0
    base = 1.0 - math.exp(-ntu)
    if c_star <= 0.0:
        return base
    ln_y, ln_c = math.log(ntu), math.log(c_star)
    pref = -(1.0 + c_star) * ntu
    total = 0.0
    n_min = int(2.0 * ntu) + 10          # terms rise before they decay
    for n in range(1, _SERIES_MAX_TERMS + 1):
        order = 0.0
        lg_n1 = math.lgamma(n + 2)
        for j in range(1, n + 1):
            order += math.exp(pref + n * ln_c + math.log(n + 1 - j)
                              + (n + j) * ln_y - lg_n1 - math.lgamma(j + 1))
        total += order
        if n >= n_min and order < _SERIES_TOL:
            return base - total
    raise ArithmeticError(
        "crossflow both unmixed: series not converged after %d orders "
        "(NTU=%g, C*=%g)" % (_SERIES_MAX_TERMS, ntu, c_star))


def effectiveness_crossflow_cmin_mixed(ntu, c_star):
    """Crossflow, Cmin mixed, Cmax unmixed -- Table 3.3 p.128:
    eps = 1 - exp{-[1 - exp(-NTU C*)] / C*}   (C* = 0 : 1 - exp(-NTU))."""
    if c_star <= 0.0:
        return 1.0 - math.exp(-ntu)
    return 1.0 - math.exp(-(1.0 - math.exp(-ntu * c_star)) / c_star)


def effectiveness_crossflow_cmax_mixed(ntu, c_star):
    """Crossflow, Cmax mixed, Cmin unmixed -- Table 3.3 p.128:
    eps = (1/C*) (1 - exp{-C* [1 - exp(-NTU)]})   (C* = 0 : 1 - exp(-NTU))."""
    if c_star <= 0.0:
        return 1.0 - math.exp(-ntu)
    return (1.0 - math.exp(-c_star * (1.0 - math.exp(-ntu)))) / c_star


def effectiveness_crossflow_both_mixed(ntu, c_star):
    """Crossflow, both fluids mixed -- Table 3.3 p.128:
    eps = [1/(1 - exp(-NTU)) + C*/(1 - exp(-NTU C*)) - 1/NTU]^-1
    (C* = 0 : the middle term tends to 1/NTU, eps = 1 - exp(-NTU))."""
    if ntu <= 0.0:
        return 0.0
    if c_star <= 0.0:
        return 1.0 - math.exp(-ntu)
    return 1.0 / (1.0 / (1.0 - math.exp(-ntu))
                  + c_star / (1.0 - math.exp(-ntu * c_star)) - 1.0 / ntu)


def effectiveness_shell_and_tube_1_2(ntu, c_star):
    """1-2 shell-and-tube, shell fluid mixed, TEMA E shell -- Table 3.3 p.128:
    eps = 2 / [(1 + C*) + (1 + C*^2)^1/2 coth(G/2)],  G = NTU (1 + C*^2)^1/2,
    coth(G/2) = (1 + e^-G)/(1 - e^-G). Also valid for 2n tube passes."""
    if ntu <= 0.0:
        return 0.0
    root = math.sqrt(1.0 + c_star * c_star)
    e = math.exp(-ntu * root)
    return 2.0 / ((1.0 + c_star) + root * (1.0 + e) / (1.0 - e))


_EFFECTIVENESS = {
    'crossflow_both_unmixed': effectiveness_crossflow_both_unmixed,
    'crossflow_cmin_mixed': effectiveness_crossflow_cmin_mixed,
    'crossflow_cmax_mixed': effectiveness_crossflow_cmax_mixed,
    'crossflow_both_mixed': effectiveness_crossflow_both_mixed,
    'shell_and_tube_1_2': effectiveness_shell_and_tube_1_2,
}


def effectiveness(ntu, c_star, arrangement='counterflow'):
    """eps-NTU effectiveness for a named flow arrangement.

    `arrangement` has no permissive fallback: an unknown value raises
    `UnsupportedArrangementError` (see AC4 of story 80-17).
    """
    if arrangement == 'counterflow':
        return effectiveness_counterflow(ntu, c_star)
    if arrangement == 'parallelflow':
        return effectiveness_parallelflow(ntu, c_star)
    if isinstance(arrangement, str) and arrangement in _EFFECTIVENESS:
        return _EFFECTIVENESS[arrangement](ntu, c_star)
    raise UnsupportedArrangementError(
        "arrangement %r not implemented (supported: %s). A bare 'crossflow' "
        "is ambiguous -- name which side is mixed. Nothing is approximated by "
        "counterflow." % (arrangement, ', '.join(ARRANGEMENTS)))


def fouling_resistance_from_area(r_f_specific, area):
    """Convert a SPECIFIC fouling resistance into one referred to the surface.

    R_f [K/W] = R_f_hat [m2.K/W] / A [m2]

    Shah & Sekulic 2003, Table 13.4, p.888, tabulates `R_f_hat` in m2.K/kW
    (soft water 0.18-0.35 TEMA, i.e. 1.8e-4 to 3.5e-4 m2.K/W): divide those
    printed values by 1000 before calling this function.

    This conversion exists so that the unit mismatch cannot pass unnoticed:
    UA is in W/K, the published resistance is per unit area, and confusing
    the two is an error of a factor A with no visible symptom.
    """
    if area <= 0:
        raise ValueError("area must be positive, got %r" % (area,))
    return r_f_specific / area


class TwoStreamSteadyHEX:
    """Échangeur à deux fluides en régime permanent : ``ntu`` (UA donné, sorties calculées),
    ``lmtd_inverse`` (sorties données, UA calculé), ``pinch_design`` et ``pinch_balance`` (pincement donné).

    VALIDATION du mode ``ntu`` (test/Reference/test_vb176_echangeur_nut_cengel.py, 25/12/2026, VB176)
    Y. A. Çengel et A. J. Ghajar, Heat and Mass Transfer, 5e éd. SI, McGraw-Hill, 2015, ch. 11
    (``cengel_2015``) :
    * Example 11-8 p. 680-681, double tube à contre-courant, eau géothermale 2 kg/s à 160 °C contre eau
      1,2 kg/s à 20 °C, surface publiée 5,11 m2 sous 640 W/m2.K : efficacité 0,4286 pour 0,428, NUT 0,652
      pour 0,651, puissance 301,06 kW pour 301,0 (0,02 %), sorties 79,99 et 124,90 °C pour 80 et 125.
      Le cp est celui de CoolProp à l'entrée (4,334 kJ/kg.K à 160 °C pour 4,31 dans le livre).
    * Example 11-9 p. 682-683, calandre 1 passe / 8 passes de tubes (``shell_and_tube_1_2``), huile
      Ch = 0,639 kW/K à 150 °C contre eau Cc = 0,836 kW/K à 20 °C, NUT 0,854 : efficacité 0,462 pour 0,47
      LU par le livre sur la Fig. 11-27c, puissance 38,38 kW pour 39,1 (−1,8 %), eau 65,93 °C pour 66,8,
      huile 89,94 °C (à cp constant) pour 88,8. L'écart est la lecture d'abaque : le livre renvoie lui-même
      à la relation de sa Table 11-4 (p. 677) « more accurately ».
    Tolérances du test : 1e-3 sur l'efficacité et la puissance (11-8) ; 0,01 sur l'efficacité, 2,5 % sur
    la puissance, 1,0 et 1,2 K sur les sorties (11-9).
    Autres modes, même ouvrage : Example 11-4 p. 668-669 (``lmtd_inverse`` et ``pinch_design``,
    test/ThermodynamicCycles/HEX/test_lmtd_inverse_cengel_11_4.py, test_pincement_cengel_11_3_11_4.py).
    Formules d'efficacité : Shah & Sekulic 2003, Table 3.3 (test_eps_ntu_arrangements.py,
    test_eps_ntu_courants_croises.py).

    ÉCART CONNU, DOCUMENTÉ, NON CORRIGÉ (cp constant pris à l'entrée, défaut ``property_model =
    'constant_cp'``) : la puissance est ε Cmin ΔT, mais chaque sortie est écrite en enthalpie et sa
    température relue sur le cp RÉEL du fluide. Sur l'Example 11-9 joué avec ``INCOMP::T66`` (cp de
    2,01 kJ/kg.K à 150 °C, décroissant), ``Outlet1.T`` vaut 86,39 °C quand le bilan à cp constant du livre
    donne 89,94 °C : 3,55 K sur 60 K de refroidissement. ``property_model='segmented'`` lève l'écart, à
    contre-courant seulement.

    VALIDATION de la limite haute (test/Reference/test_vb178_echangeur_bilan_cengel.py, 25/12/2026, VB178)
    Çengel et Ghajar 2015, Example 11-7 p. 673-674 (``cengel_2015``) : eau chaude 2 kg/s à 70 °C contre eau
    froide 8 kg/s à 10 °C, contre-courant, UA très grand (NUT > 100) : efficacité 1, Qmax = 502,76 kW pour
    502 (+0,15 % : cp de CoolProp à 70 °C, 4,190 pour 4,18 kJ/kg.K), eau froide à 25,01 °C pour 25.
    Tolérances : 3e-3 et 0,05 K. Faute d'impression du livre p. 674 : « 8.38 kW/K » pour Ch = 8,36.
    ÉCART CONNU, MÊME CAUSE, NON CORRIGÉ : à l'efficacité 1 la sortie chaude relue sur l'enthalpie vaut
    9,90 °C, 0,10 K SOUS l'entrée froide (10 °C imprimés par le livre, à cp constant) : le cp d'entrée
    (4,190) dépasse le cp moyen de l'eau entre 10 et 70 °C (4,183). Verrouillé par le même test.
    """
    INTERFACE = {'titre': 'Échangeur à deux fluides (régime permanent)', 'entrees': ['Inlet1', 'Inlet2'], 'sorties': ['Outlet1', 'Outlet2'], 'parametres': [{'k': 'UA', 'l': 'Conductance globale', 'u': 'W/K', 'defaut': 5000.0}, {'k': 'P_drop', 'l': 'Perte de charge côté 1', 'u': 'Pa', 'defaut': 0.0}, {'k': 'P_drop_2', 'l': 'Perte de charge côté 2', 'u': 'Pa', 'defaut': 0.0}, {'k': 'R_f_hot', 'l': 'Résistance d’encrassement côté chaud', 'u': 'm2.K/W', 'defaut': 0.0}, {'k': 'R_f_cold', 'l': 'Résistance d’encrassement côté froid', 'u': 'm2.K/W', 'defaut': 0.0}], 'choix': [{'k': 'mode', 'l': 'Méthode', 'options': ['ntu', 'dtlm'], 'defaut': 'ntu'}, {'k': 'arrangement', 'l': 'Disposition des écoulements', 'options': ['counterflow', 'parallel', 'crossflow'], 'defaut': 'counterflow'}], 'resultats': [{'k': 'Eff', 'l': 'Efficacité', 'u': ''}, {'k': 'DTLM', 'l': 'Écart de température logarithmique moyen', 'u': 'K'}, {'k': 'UA_eff', 'l': 'Conductance effective', 'u': 'W/K'}, {'k': 'C1', 'l': 'Débit de capacité côté 1', 'u': 'W/K'}, {'k': 'C2', 'l': 'Débit de capacité côté 2', 'u': 'W/K'}]}

    def __init__(self, mode="ntu"):
        self.Timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        self.Inlet1 = FluidPort()
        self.Outlet1 = FluidPort()
        self.Inlet2 = FluidPort()
        self.Outlet2 = FluidPort()

        self.mode = mode

        # Shared parameters
        self.P_drop = 0.0        # Pa, side 1
        # Pa, side 2 (2026-11-10). Until then Outlet2.P = Inlet2.P whatever
        # the exchanger: a recuperator could not carry the pressure drop of
        # its second stream. 0.0 keeps the historical behaviour bit for bit.
        self.P_drop_2 = 0.0

        # NTU mode parameters/outputs
        self.UA = None
        # Story 80-17. 'counterflow' = historical behaviour, bit for bit.
        # Shah & Sekulic 2003, Table 3.3, p.128. An unknown value RAISES.
        self.arrangement = "counterflow"
        # Fouling resistances, K/W (already referred to the surface -- see the
        # module docstring and fouling_resistance_from_area). 0.0 => UA
        # unchanged, so the default behaviour is untouched.
        self.R_f_hot = 0.0
        self.R_f_cold = 0.0
        self.UA_eff = None  # conductance actually used by the NTU mode
        # Property model of the NTU mode (10/11/2026, CLAUDE.md trap `HEX`).
        # 'constant_cp' : historical, bit for bit -- cp of each stream taken at
        #     its INLET, i.e. assumption 9 of Shah & Sekulic 2003, p.101
        #     ("the specific heat of each fluid is constant throughout the
        #     exchanger").
        # 'segmented'   : what the same page prescribes when an assumption
        #     fails: integrate the balances numerically over small segments in
        #     which it holds (equal-heat segments, see `_segmented_heat`):
        #     local properties, phase change followed; counterflow only.
        self.property_model = "constant_cp"
        self.n_segments_ntu = 40
        # UA from GEOMETRY (2026-12-02, item 23 a, CLAUDE.md trap `HEX`).
        # None => UA imposed as before (bit for bit). A
        # ``HeatTransfer.DoublePipe.DoublePipe`` => UA computed from the port
        # fluids (CoolProp) at the mean temperature of each stream, iterated
        # on the outlets (VDI Heat Atlas 2010, G1/G2/C2). ``geometry_side1`` :
        # where stream 1 flows, 'tube' or 'annulus'. No wall-temperature
        # correction (Pr_w) is applied -- declared.
        self.geometry = None
        self.geometry_side1 = "tube"
        self.geometry_max_iter = 30
        self.geometry_rtol = 1e-9
        self.geometry_status = None
        self.geometry_residual = None
        # True => P_drop / P_drop_2 CALCULATED from the geometry (tube :
        # fluids Colebrook ; annulus : VDI L1.2 § 2) at the converged mean
        # temperatures, replacing the imposed values. False (default) : the
        # imposed P_drop / P_drop_2 are kept.
        self.geometry_pressure_drop = False
        # Effectiveness measured on ENTHALPIES, both models:
        # Q / Q_max, Q_max = min(m1 (h1_in - h1(T2_in)), m2 (h2(T1_in) - h2_in)).
        # With constant cp it equals Eff ; with variable cp it is the one a
        # textbook defines (e.g. Moran 2003, regenerator, Ex. 9.5).
        self.Eff_enthalpy = None
        self.segmented_converged = None
        self.segmented_residual = None     # |UA_required - UA| / UA, measured
        self.C1 = None
        self.C2 = None
        self.Cmin = None
        self.Cmax = None
        self.R = None
        self.Eff = None
        self.NUT = None
        self.Qth = None

        # LMTD inverse mode parameters/outputs
        self.T1o = None
        self.T2o = None
        self.DTLM = None
        # Tolérance NUMÉRIQUE (relative) sur le bilan quand Inlet2.F est imposé.
        self.balance_rtol = 1e-3

        # Pinch design mode parameters/outputs
        self.U = 200.0
        self.pinch = 5.0
        self.pinch_loc = "auto"
        self.A = None
        self.Q_flow = None
        self.LMTD = None
        self.dT_left = None
        self.dT_right = None

        # Pinch balance mode (enthalpy based) parameters/outputs
        self.n_segments = 40
        # Dew and bubble points of each stream added to the profile (VB40,
        # 2026-12-23). False = historical profile, `n_segments + 1` points of
        # equal heat only, bit for bit: an internal pinch then falls between
        # two points and the duty is overestimated.
        self.saturation_points = True
        self.dT_min = None
        self.pinch_location = None

        self.df = pd.DataFrame()

    def calculate(self):
        if self.mode == "ntu":
            self._calculate_ntu()
        elif self.mode == "lmtd_inverse":
            self._calculate_lmtd_inverse()
        elif self.mode == "pinch_design":
            self._calculate_pinch_design()
        elif self.mode == "pinch_balance":
            self._calculate_pinch_balance()
        else:
            raise ValueError(f"Unsupported TwoStreamSteadyHEX mode: {self.mode}")

    def _set_common_outlets(self):
        self.Outlet1.P = self.Inlet1.P - self.P_drop
        self.Outlet2.P = self.Inlet2.P - self.P_drop_2
        # An imposed drop larger than the inlet pressure is a data error, not
        # a state to hand over to the property backend.
        for cote, sortie, chute in ((1, self.Outlet1, self.P_drop),
                                    (2, self.Outlet2, self.P_drop_2)):
            if sortie.P is not None and sortie.P <= 0.0:
                raise ValueError(
                    "TwoStreamSteadyHEX: pressure drop of side %d (%g Pa) is not "
                    "smaller than its inlet pressure: outlet at %g Pa."
                    % (cote, chute, sortie.P))
        self.Outlet1.fluid = self.Inlet1.fluid
        self.Outlet2.fluid = self.Inlet2.fluid
        # Les deux courants restent SEPARES par la paroi : chacun garde sa
        # composition, aucun ne recoit celle de l'autre.
        melange.carry(self.Inlet1, self.Outlet1)
        melange.carry(self.Inlet2, self.Outlet2)

    def _cp(self, p, h, fluid):
        return ThermoPropsSI("C", "P", p, "H", h, fluid)

    def _temp(self, p, h, fluid):
        return ThermoPropsSI("T", "P", p, "H", h, fluid)

    @staticmethod
    def _h_at_limit(p, t, fluid, cooled):
        """Enthalpy of a stream brought to the inlet temperature `t` of the
        other one (bound of the duty). When `t` IS its saturation temperature
        (same fluid at the same pressure), (P, T) does not define the state and
        CoolProp refuses it: the bound is then complete condensation (cooled
        stream, bubble point) or complete evaporation (dew point)."""
        try:
            return ThermoPropsSI("H", "P", p, "T", t, fluid)
        except ValueError:
            q = 0 if cooled else 1
            try:
                t_sat = ThermoPropsSI("T", "P", p, "Q", q, fluid)
            except Exception:
                t_sat = math.inf
            if abs(t_sat - t) > 1e-3:
                raise
            return ThermoPropsSI("H", "P", p, "Q", q, fluid)

    def _fouled_conductance(self):
        """Clean UA composed IN SERIES with the fouling resistances.

        1/(UA)_fouled = 1/(UA)_clean + R_f_hot + R_f_cold
        Shah & Sekulic 2003, ch.13, 13.3.1.

        With both resistances at 0 the clean UA is returned WITHOUT any
        arithmetic, so the historical result is preserved bit for bit
        (AC1) -- computing 1/(1/UA + 0) would already be a rounding.
        """
        r_f = self.R_f_hot + self.R_f_cold
        if r_f == 0.0:
            return self.UA
        if self.UA <= 0:
            raise ValueError(
                "fouling requires a positive clean UA, got %r" % (self.UA,))
        total_resistance = 1.0 / self.UA + r_f
        if total_resistance <= 0:
            # Only reachable with a negative R_f. The conductance would be
            # infinite or negative: it is refused rather than published.
            raise ValueError(
                "fouled conductance is null or negative: 1/UA + R_f = %r "
                "(UA=%r, R_f_hot=%r, R_f_cold=%r)"
                % (total_resistance, self.UA, self.R_f_hot, self.R_f_cold))
        return 1.0 / total_resistance

    def _calculate_ntu(self):
        if self.geometry is None:
            return self._calculate_ntu_core()
        return self._calculate_ntu_geometry()

    def _props_at(self, port, T):
        from HeatTransfer.DoublePipe import FluidProps
        f, P = port.fluid, port.P
        return FluidProps(m_dot=port.F, rho=ThermoPropsSI("D", "P", P, "T", T, f),
                          mu=ThermoPropsSI("V", "P", P, "T", T, f),
                          k=ThermoPropsSI("L", "P", P, "T", T, f),
                          cp=ThermoPropsSI("C", "P", P, "T", T, f))

    def _calculate_ntu_geometry(self):
        """UA from the geometry, iterated on the mean temperatures (residual
        on UA MEASURED ; never a hard-coded convergence)."""
        if not hasattr(self.geometry, "UA_streams") and self.geometry_side1 not in ("tube", "annulus"):
            raise ValueError("geometry_side1 %r : 'tube' or 'annulus'" % (self.geometry_side1,))
        T1 = self._temp(self.Inlet1.P, self.Inlet1.h, self.Inlet1.fluid)
        T2 = self._temp(self.Inlet2.P, self.Inlet2.h, self.Inlet2.fluid)
        Tm1, Tm2 = T1, T2
        ua_prev, self.geometry_residual, self.geometry_status = None, None, "not_converged"
        for _ in range(self.geometry_max_iter):
            p1, p2 = self._props_at(self.Inlet1, Tm1), self._props_at(self.Inlet2, Tm2)
            if hasattr(self.geometry, "UA_streams"):      # plaques (VDI N6)
                self.UA = self.geometry.UA_streams(p1, p2)
            else:                                          # double tube
                tube, ann = (p1, p2) if self.geometry_side1 == "tube" else (p2, p1)
                self.UA = self.geometry.UA(tube, ann)
            self._calculate_ntu_core()
            Tm1 = 0.5 * (T1 + self._temp(self.Outlet1.P, self.Outlet1.h, self.Outlet1.fluid))
            Tm2 = 0.5 * (T2 + self._temp(self.Outlet2.P, self.Outlet2.h, self.Outlet2.fluid))
            if ua_prev is not None:
                self.geometry_residual = abs(self.UA - ua_prev) / self.UA
                if self.geometry_residual < self.geometry_rtol:
                    self.geometry_status = "converged"
                    break
            ua_prev = self.UA
        if self.geometry_status != "converged":
            raise ValueError("TwoStreamSteadyHEX: UA from geometry not converged "
                             "(residual %r)" % (self.geometry_residual,))
        if self.geometry_pressure_drop:
            from HeatTransfer.DoublePipe import dp_annulus, dp_tube
            p1, p2 = self._props_at(self.Inlet1, Tm1), self._props_at(self.Inlet2, Tm2)
            if hasattr(self.geometry, "pressure_drop"):
                self.P_drop = self.geometry.pressure_drop(p1, 1)
                self.P_drop_2 = self.geometry.pressure_drop(p2, 2)
            elif self.geometry_side1 == "tube":
                self.P_drop, self.P_drop_2 = dp_tube(self.geometry, p1), dp_annulus(self.geometry, p2)
            else:
                self.P_drop, self.P_drop_2 = dp_annulus(self.geometry, p1), dp_tube(self.geometry, p2)
            self._calculate_ntu_core()

    def _calculate_ntu_core(self):
        self._set_common_outlets()

        f1 = self.Inlet1.fluid
        f2 = self.Inlet2.fluid
        p1 = self.Inlet1.P
        p2 = self.Inlet2.P
        h1 = self.Inlet1.h
        h2 = self.Inlet2.h
        m1 = self.Inlet1.F or 0.0
        m2 = self.Inlet2.F or 0.0

        if m1 <= 0 or m2 <= 0:
            raise ValueError("NUT mode requires non-zero mass flow on both streams")
        if self.UA is None:
            raise ValueError("NUT mode requires UA")

        cp1 = self._cp(p1, h1, f1)
        cp2 = self._cp(p2, h2, f2)
        t1 = self._temp(p1, h1, f1)
        t2 = self._temp(p2, h2, f2)

        self.C1 = m1 * cp1
        self.C2 = m2 * cp2
        self.Cmin = min(self.C1, self.C2)
        self.Cmax = max(self.C1, self.C2)
        self.R = self.Cmin / self.Cmax if self.Cmax > 0 else 0.0

        self.UA_eff = self._fouled_conductance()
        self.NUT = self.UA_eff / self.Cmin if self.Cmin > 0 else 0.0
        self.Eff = effectiveness(self.NUT, self.R, self.arrangement)

        if self.property_model == "constant_cp":
            self.Qth = self.Eff * self.Cmin * (t1 - t2)
        elif self.property_model == "segmented":
            self.Qth = self._segmented_heat()
        else:
            raise ValueError("property_model %r unknown ('constant_cp' or "
                             "'segmented')" % (self.property_model,))
        self.Outlet1.h = h1 - self.Qth / m1
        self.Outlet2.h = h2 + self.Qth / m2
        self.phase_change_warning = None
        if self.property_model == "constant_cp":
            self._warn_phase_change((p1, f1, h1, t1, self.Outlet1.h, t1 - self.Qth / self.C1),
                                    (p2, f2, h2, t2, self.Outlet2.h, t2 + self.Qth / self.C2))
        self.Outlet1.F = m1
        self.Outlet2.F = m2
        try:
            self.Eff_enthalpy = self._enthalpy_effectiveness(t1, t2)
        except ValueError:
            # p.ex. h(P, T) demande pile sur une saturation : grandeur de
            # diagnostic seulement, elle ne doit jamais casser le calcul.
            self.Eff_enthalpy = None

        self.Outlet1.calculate_properties()
        self.Outlet2.calculate_properties()

        self.df = _tableau(self, "ntu", "UA")

    def _segmented_heat(self):
        """Heat leaving stream 1 (W, signed), counterflow, local properties.

        Shah & Sekulic 2003, p.101: when the constant-property assumption
        fails, integrate over small segments in which it holds.

        The exchanger is cut into `n_segments_ntu` segments of EQUAL HEAT.
        For a trial duty q the enthalpies at the segment ends are then
        explicit, the temperatures follow from (P, h) -- so a phase change on
        either side is followed -- and the conductance that duty REQUIRES is
        the segment-wise log-mean sum

            UA_req(q) = sum_k (q/n) / dT_lm,k

        (same expression as the area of `_calculate_pinch_balance`). UA_req
        grows monotonically from 0 (q = 0) to infinity (approach -> 0), so
        the single unknown q is found by Brent on UA_req(q) = UA.

        Until 2026-11-10 this was delegated to
        TwoStreamDiscretizedCounterflowHEX (equal-UA cells, two nested
        solvers): same limit, measured 1 to 8 s per call against a few tenths
        here. The two are cross-checked in
        test/ThermodynamicCycles/HEX/test_hex_modele_segmente.py.

        Declared: no pressure drop along the profile; the approach is seen on
        n + 1 points only."""
        if self.arrangement != "counterflow":
            raise UnsupportedArrangementError(
                "property_model='segmented' is implemented for 'counterflow' only "
                "; got %r" % (self.arrangement,))
        from scipy.optimize import brentq

        n = max(1, int(self.n_segments_ntu))
        t1 = self._temp(self.Inlet1.P, self.Inlet1.h, self.Inlet1.fluid)
        t2 = self._temp(self.Inlet2.P, self.Inlet2.h, self.Inlet2.fluid)
        self.segmented_residual = None
        self.segmented_converged = None
        self.segmented_at_limit = False
        if t1 == t2:
            self.segmented_residual, self.segmented_converged = 0.0, True
            return 0.0
        sign = 1.0 if t1 > t2 else -1.0
        hot, cold = ((self.Inlet1, self.Inlet2) if sign > 0
                     else (self.Inlet2, self.Inlet1))
        fh, ph, hh, mh = hot.fluid, hot.P, hot.h, hot.F
        fc, pc, hc, mc = cold.fluid, cold.P, cold.h, cold.F
        th_in, tc_in = max(t1, t2), min(t1, t2)
        q_max = min(mh * (hh - self._h_at_limit(ph, tc_in, fh, cooled=True)),
                    mc * (self._h_at_limit(pc, th_in, fc, cooled=False) - hc))
        if not q_max > 0.0:
            raise ValueError("TwoStreamSteadyHEX segmented: no heat can be "
                             "exchanged (Q_max = %r W)" % (q_max,))
        ua = self.UA_eff

        def ua_required(q):
            """Conductance needed for duty q ; inf if the profiles cross."""
            total, d_prev = 0.0, None
            for k in range(n + 1):
                qk = q * k / n            # k = 0 : hot inlet / cold outlet
                d = (self._temp(ph, hh - qk / mh, fh)
                     - self._temp(pc, hc + (q - qk) / mc, fc))
                if d <= 0.0:
                    return math.inf
                if d_prev is not None:
                    lm = d if abs(d - d_prev) < 1e-12 * d else (d - d_prev) / math.log(d / d_prev)
                    total += (q / n) / lm
                d_prev = d
            return total

        def gap(q):
            # bounded, monotone image of UA_req - UA : in [-1/2, +1/2]
            req = ua_required(q)
            return 0.5 if math.isinf(req) else req / (req + ua) - 0.5

        if ua <= 0.0:
            self.segmented_residual, self.segmented_converged = 0.0, True
            return 0.0
        q = brentq(gap, 0.0, q_max, xtol=1e-13 * q_max, rtol=1e-14, maxiter=500)
        # MEASURED status: relative gap between the conductance the solution
        # requires and the one imposed.
        req = ua_required(q)
        self.segmented_residual = (math.inf if math.isinf(req)
                                   else abs(req - ua) / ua)
        # Near the exchange limit UA_req(q) is vertical: its residual is no
        # longer small although q itself is known. UA_req being monotone, q is
        # also accepted when UA is bracketed by q (1 -/+ 1e-9).
        self.segmented_at_limit = bool(
            self.segmented_residual > 1e-8
            and ua_required(q * (1.0 - 1e-9)) <= ua <= ua_required(min(q * (1.0 + 1e-9), q_max)))
        self.segmented_converged = bool(self.segmented_residual <= 1e-8
                                        or self.segmented_at_limit)
        if not self.segmented_converged:
            raise ValueError(
                "TwoStreamSteadyHEX segmented: not converged (UA required "
                "differs from UA imposed by %.3g relative); the result would "
                "not be measured." % (self.segmented_residual,))
        return sign * q

    def _enthalpy_effectiveness(self, t1, t2):
        """Q / Q_max on enthalpies (None when the inlet temperatures coincide)."""
        if t1 == t2 or self.Qth is None:
            return None
        f1, f2 = self.Inlet1.fluid, self.Inlet2.fluid
        p1, p2 = self.Inlet1.P, self.Inlet2.P
        m1, m2 = self.Inlet1.F, self.Inlet2.F
        q1 = m1 * abs(self.Inlet1.h - self._h_at_limit(p1, t2, f1, cooled=t2 < t1))
        q2 = m2 * abs(self._h_at_limit(p2, t1, f2, cooled=t1 < t2) - self.Inlet2.h)
        q_max = min(q1, q2)
        return abs(self.Qth) / q_max if q_max > 0 else None

    def _calculate_lmtd_inverse(self):
        # Debit 2 deduit au tour precedent (VB61). Ici seulement : dimensionner
        # puis passer en mode NUT garde le debit deduit.
        oublier(self)
        self._set_common_outlets()

        if self.T1o is None or self.T2o is None:
            raise ValueError("LMTD inverse mode requires T1o and T2o")

        f1 = self.Inlet1.fluid
        f2 = self.Inlet2.fluid
        p1 = self.Outlet1.P
        p2 = self.Outlet2.P

        self.Outlet1.T = self.T1o + 273.15
        self.Outlet2.T = self.T2o + 273.15
        self.Outlet1.h = ThermoPropsSI("H", "P", p1, "T", self.Outlet1.T, f1)
        self.Outlet2.h = ThermoPropsSI("H", "P", p2, "T", self.Outlet2.T, f2)

        self.Outlet1.F = self.Inlet1.F
        self.Qth = self.Inlet1.F * (self.Outlet1.h - self.Inlet1.h)

        dh2 = self.Outlet2.h - self.Inlet2.h
        if not self.Inlet2.F:
            if abs(dh2) < 1e-12:
                raise ValueError("Cannot infer stream 2 flow: outlet and inlet enthalpy are equal")
            publier(self, 'F', abs(self.Qth / dh2), cible=self.Inlet2)
        else:
            # Corrigé le 28/09/2026 : avec les deux débits ET les deux
            # températures de sortie imposés, le problème est surdéterminé ;
            # le bilan du flux 2 n'était pas vérifié (eau 1 kg/s 80 → 45 °C
            # contre eau 1 kg/s 20 → 50 °C : 146,5 kW cédés, 125,6 kW reçus,
            # publié sans exception).
            Q2 = self.Inlet2.F * dh2
            ecart = abs(self.Qth + Q2)
            if ecart > self.balance_rtol * max(abs(self.Qth), abs(Q2)):
                F2_bilan = abs(self.Qth / dh2) if abs(dh2) > 1e-12 else float("nan")
                raise ValueError(
                    "LMTD inverse mode: energy balance not satisfied with both "
                    f"flows imposed -- stream 1 exchanges {self.Qth / 1e3:.3f} kW, "
                    f"stream 2 {Q2 / 1e3:.3f} kW (gap {ecart / 1e3:.3f} kW > "
                    f"balance_rtol = {self.balance_rtol}). Set Inlet2.F = None to "
                    f"deduce it from the balance ({F2_bilan:.6g} kg/s), or change T2o."
                )
        self.Outlet2.F = self.Inlet2.F

        self.Inlet1.calculate_properties()
        self.Inlet2.calculate_properties()
        self.Outlet1.calculate_properties()
        self.Outlet2.calculate_properties()

        self.C1 = self.Inlet1.F * self.Inlet1.cp
        self.C2 = self.Inlet2.F * self.Inlet2.cp
        self.Cmin = min(self.C1, self.C2)
        self.Cmax = max(self.C1, self.C2)
        self.R = self.Cmin / self.Cmax if self.Cmax > 0 else 0.0

        dT1 = self.Inlet1.T - self.Outlet2.T
        dT2 = self.Outlet1.T - self.Inlet2.T

        if abs(dT1 - dT2) < 1e-9:
            self.DTLM = 0.5 * (dT1 + dT2)
        else:
            if dT1 <= 0 or dT2 <= 0:
                raise ValueError("Invalid LMTD: temperature cross-over detected")
            self.DTLM = (dT1 - dT2) / math.log(dT1 / dT2)

        self.UA = abs(self.Qth / self.DTLM) if abs(self.DTLM) > 0 else None
        self.Q_flow = self.Qth

        self.df = _tableau(self, "lmtd_inverse", "UA")

    def _solve_pinch_for_loc(self, t1a, t2a, m1, m2, cp1, cp2, loc):
        if loc == "left":
            t1b = t2a + self.pinch
            q = m1 * cp1 * (t1a - t1b)
            if q <= 0:
                return None
            t2b = t2a + q / (m2 * cp2)
            dt_l = t1b - t2a
            dt_r = t1a - t2b
        elif loc == "right":
            t2b = t1a - self.pinch
            q = m2 * cp2 * (t2b - t2a)
            if q <= 0:
                return None
            t1b = t1a - q / (m1 * cp1)
            dt_l = t1b - t2a
            dt_r = t1a - t2b
        else:
            return None

        if dt_l < self.pinch - 1e-6 or dt_r < self.pinch - 1e-6:
            return None

        if abs(dt_l - dt_r) < 1e-9:
            lmtd = 0.5 * (dt_l + dt_r)
        else:
            if dt_l <= 0 or dt_r <= 0:
                return None
            lmtd = (dt_l - dt_r) / math.log(dt_l / dt_r)

        if lmtd <= 0:
            return None

        a = q / (self.U * lmtd)
        return (a, q, lmtd, dt_l, dt_r, t1b, t2b)

    def _check_pinch_inputs(self):
        """Entrees communes aux deux modes a pincement ; efface les resultats
        du calcul precedent, qu'un refus ne doit pas laisser en place."""
        self.A = self.Q_flow = self.Qth = self.LMTD = None
        self.dT_left = self.dT_right = self.dT_min = None
        self.pinch_location = None
        self.df = pd.DataFrame()
        if self.U is None or not self.U > 0:
            raise ValueError("Échangeur sous pincement : U = %r W/(m².K) ; un "
                             "coefficient global strictement positif est attendu"
                             % (self.U,))
        if self.pinch is None or not self.pinch >= 0:
            raise ValueError("Échangeur sous pincement : pincement = %r K ; une "
                             "valeur positive ou nulle est attendue"
                             % (self.pinch,))

    @staticmethod
    def _saturation_enthalpies(p, fluid):
        """(h de bulle, h de rosee) du fluide a la pression `p`, ou None s'il
        n'a pas de changement d'etat (supercritique, incompressible, huile).

        Un melange, ou un fluide sous-critique dont la saturation n'est pas
        calculable, le SIGNALE par un RuntimeWarning."""
        try:
            hb = ThermoPropsSI("H", "P", p, "Q", 0, fluid)
            hd = ThermoPropsSI("H", "P", p, "Q", 1, fluid)
            if math.isfinite(hb) and math.isfinite(hd) and hd > hb:
                return hb, hd
        except Exception:
            logging.getLogger(__name__).debug("Erreur contournée : saturation non calculable", exc_info=True)
        if isinstance(fluid, dict):
            suspect = fluid.get("backend") == "mixture"
        else:
            try:
                suspect = p < PropsSI("PCRIT", fluid)
            except Exception:
                suspect = "&" in str(fluid)
        if suspect:
            warnings.warn("Échangeur sous pincement : points de bulle et de rosée "
                          "de %s non calculables à %.4g Pa ; un changement d'état "
                          "n'est ni placé dans le profil ni contrôlé."
                          % (fluid, p), RuntimeWarning, stacklevel=4)
        return None

    def _warn_phase_change(self, *streams):
        """eps-NUT a cp constant : la chaleur latente est absente du calcul.
        Le resultat est garde (ancien comportement), la raison est dite."""
        for name, stream in zip(("1", "2"), streams):
            if isinstance(stream[1], dict) or "&" in str(stream[1]):
                continue                # melange : bulle et rosee hors de portee ici
            try:
                self._refuse_phase_change(name, *stream)
            except ValueError as exc:
                self.phase_change_warning = (
                    "Échangeur ε-NUT à cp constant : " + str(exc).split(" : ", 1)[-1].split(" Employer")[0]
                    + " Employer property_model='segmented'.")
                warnings.warn(self.phase_change_warning, stacklevel=4)

    def _refuse_phase_change(self, name, p, fluid, h_in, t_in, h_out, t_out):
        """`pinch_design` prend le cp d'entree : refuse un flux qui change
        d'etat, sur l'enthalpie de sortie ou sur la temperature du modele."""
        sat = self._saturation_enthalpies(p, fluid)
        if sat is None:
            return
        hb, hd = sat
        tb, td = self._temp(p, hb, fluid), self._temp(p, hd, fluid)
        eps_h, eps_t = 1e-6 * (hd - hb), 1e-6
        if h_in >= hd - eps_h:                          # vapeur a l'entree
            crossed = h_out < hd - eps_h or t_out < td - eps_t
        elif h_in <= hb + eps_h:                        # liquide a l'entree
            crossed = h_out > hb + eps_h or t_out > tb + eps_t
        else:                                           # diphasique a l'entree
            crossed = True
        if crossed:
            raise ValueError(
                "Pincement à cp constant : le flux %s (%s, %.4g bar) change d'état "
                "entre %.2f °C et %.2f °C (saturation à %.2f °C) ; le cp d'entrée "
                "ne vaut plus. Employer TwoStreamPinchBalanceHEX (bilan "
                "d'enthalpie)." % (name, fluid, p / 1e5, t_in - 273.15,
                                   t_out - 273.15, tb - 273.15))

    def _calculate_pinch_design(self):
        self._check_pinch_inputs()
        self._set_common_outlets()

        f1 = self.Inlet1.fluid
        f2 = self.Inlet2.fluid
        p1 = self.Inlet1.P
        p2 = self.Inlet2.P
        h1a = self.Inlet1.h
        h2a = self.Inlet2.h
        m1 = self.Inlet1.F or 0.0
        m2 = self.Inlet2.F or 0.0

        t1a = self._temp(p1, h1a, f1)
        t2a = self._temp(p2, h2a, f2)
        if t1a <= t2a + self.pinch:
            raise ValueError("Pinch mode infeasible: hot inlet too close to cold inlet")

        cp1 = self._cp(p1, h1a, f1)
        cp2 = self._cp(p2, h2a, f2)

        if self.pinch_loc == "auto":
            s1 = self._solve_pinch_for_loc(t1a, t2a, m1, m2, cp1, cp2, "left")
            s2 = self._solve_pinch_for_loc(t1a, t2a, m1, m2, cp1, cp2, "right")
            candidates = [s for s in (s1, s2) if s is not None]
            if not candidates:
                raise ValueError("Pinch mode has no physical solution")
            sol = max(candidates, key=lambda s: s[0])
        else:
            sol = self._solve_pinch_for_loc(t1a, t2a, m1, m2, cp1, cp2, self.pinch_loc)
            if sol is None:
                raise ValueError("Pinch mode infeasible for selected pinch_loc")

        q, t1b, t2b = sol[1], sol[5], sol[6]
        self._refuse_phase_change("chaud", p1, f1, h1a, t1a, h1a - q / m1, t1b)
        self._refuse_phase_change("froid", p2, f2, h2a, t2a, h2a + q / m2, t2b)

        self.A, self.Q_flow, self.LMTD, self.dT_left, self.dT_right, _, _ = sol
        self.Qth = self.Q_flow

        self.Outlet1.h = h1a - self.Q_flow / m1
        self.Outlet2.h = h2a + self.Q_flow / m2
        self.Outlet1.F = m1
        self.Outlet2.F = m2
        self.Outlet1.calculate_properties()
        self.Outlet2.calculate_properties()

        self.df = _tableau(self, "pinch_design", "A")

    def _balance_points(self, q, m1, m2, h1a, h2a, sat1, sat2):
        """Cumulated heats, from the hot inlet, where the profile is sampled:
        `n_segments + 1` points of EQUAL heat, plus the points where a stream
        reaches its bubble or dew enthalpy (`sat1`, `sat2`; None = none)."""
        n = max(1, int(self.n_segments))
        qs = [q * k / n for k in range(n + 1)]
        extra = ([m1 * (h1a - h) for h in sat1 or ()]
                 + [q - m2 * (h - h2a) for h in sat2 or ()])
        # an inlet or outlet already saturated is an end point, not a new one
        extra = [x for x in extra if 1e-9 * q < x < q * (1.0 - 1e-9)]
        return sorted(qs + extra) if extra else qs

    def _balance_profile(self, q, qs, m1, m2, h1a, h2a, p1, p2, f1, f2):
        """Counterflow temperature profiles for a duty `q`, at the heats `qs`
        (enthalpy, not cp, so a phase change on either side is followed).
        Point 0 = hot inlet / cold outlet."""
        t1, t2 = [], []
        for qk in qs:
            t1.append(self._temp(p1, h1a - qk / m1, f1))
            t2.append(self._temp(p2, h2a + (q - qk) / m2, f2))
        return t1, t2

    def _calculate_pinch_balance(self):
        """Rating by enthalpy balance under a minimum approach (pinch).

        Both flows are GIVEN by the network (nothing is deduced from the
        balance, unlike `lmtd_inverse`). The duty is the largest one for which
        the counterflow approach T_hot - T_cold stays >= `pinch` at every
        sampled point of the profile -- an internal pinch (dew or bubble point)
        is therefore caught, not only the two ends. Temperatures come from
        (P, h) through the property backend: a condensing or evaporating
        stream is handled, which `pinch_design` (cp taken at the inlet) cannot.

        The dew and bubble points of each stream belong to the profile
        (VB40, 2026-12-23): between them the temperature has a kink, where an
        internal pinch sits. Ammonia 0.1 kg/s, 110 C, condensing at 35 C,
        against water 1 kg/s at 15 C, pinch 3 K: 92.05 kW by hand and at any
        `n_segments`; without these points (`saturation_points = False`,
        historical) 100.9 kW with 10 segments, 92.8 with 40.

        Declared simplifications: no pressure drop is applied along the
        profile (the outlet of side 1 still receives `P_drop`), and the
        approach is checked at these points only: a pinch due to a strongly
        variable cp (near-critical fluid) is still located to one segment.
        The area uses the segment-wise log-mean: A = sum dQ / (U dT_lm).
        """
        self._check_pinch_inputs()
        self._set_common_outlets()

        f1, f2 = self.Inlet1.fluid, self.Inlet2.fluid
        p1, p2 = self.Inlet1.P, self.Inlet2.P
        h1a, h2a = self.Inlet1.h, self.Inlet2.h
        m1 = self.Inlet1.F or 0.0
        m2 = self.Inlet2.F or 0.0
        if m1 <= 0 or m2 <= 0:
            raise ValueError("Pinch balance mode requires non-zero mass flow on both streams")

        t1a = self._temp(p1, h1a, f1)
        t2a = self._temp(p2, h2a, f2)
        if t1a < t2a:
            raise ValueError("Pinch balance mode: stream 1 must be the HOT stream "
                             f"(T1 = {t1a - 273.15:.2f} C < T2 = {t2a - 273.15:.2f} C)")
        if t1a - t2a <= self.pinch:
            raise ValueError("Pinch balance mode infeasible: inlet temperature difference "
                             f"{t1a - t2a:.3f} K <= pinch {self.pinch} K")

        # Upper bound: neither stream may reach the inlet temperature of the other.
        q_max = min(m1 * (h1a - self._h_at_limit(p1, t2a, f1, cooled=True)),
                    m2 * (self._h_at_limit(p2, t1a, f2, cooled=False) - h2a))

        sat1 = sat2 = None
        if self.saturation_points:
            sat1 = self._saturation_enthalpies(p1, f1)
            sat2 = self._saturation_enthalpies(p2, f2)

        serre = [0]                  # rank of the last point found below the pinch

        def feasible(q):
            """True if the approach stays >= pinch at every point. The first
            violation is enough: the last one found is looked at first (same
            answer, half the property calls)."""
            qs = self._balance_points(q, m1, m2, h1a, h2a, sat1, sat2)
            debut = min(serre[0], len(qs) - 1)
            for k in [debut] + [k for k in range(len(qs)) if k != debut]:
                t1, t2 = self._balance_profile(q, [qs[k]], m1, m2, h1a, h2a, p1, p2, f1, f2)
                if not t1[0] - t2[0] >= self.pinch:
                    serre[0] = k
                    return False
            return True

        lo, hi = 0.0, q_max
        for _ in range(60):          # the approach decreases with q (counterflow)
            mid = 0.5 * (lo + hi)
            if feasible(mid):
                lo = mid
            else:
                hi = mid
        q = lo

        qs = self._balance_points(q, m1, m2, h1a, h2a, sat1, sat2)
        t1, t2 = self._balance_profile(q, qs, m1, m2, h1a, h2a, p1, p2, f1, f2)
        dts = [a - b for a, b in zip(t1, t2)]
        self.dT_min = min(dts)
        k_min = dts.index(self.dT_min)
        n = len(dts) - 1
        self.pinch_location = ("hot_inlet" if k_min == 0
                               else "hot_outlet" if k_min == n else "internal")
        self.dT_left, self.dT_right = dts[-1], dts[0]

        area = 0.0
        for k in range(n):
            da, db = dts[k], dts[k + 1]
            if self.pinch <= 0.0 or min(da, db) <= 0.0:
                # Pincement nul (échangeur idéal, `pinch = 0`) : la surface qui
                # amène l'écart à zéro est infinie -- pas log(0), ni une surface
                # finie qui ne dépendrait que de l'arrêt de la bissection (269 m²
                # pour le R-134a, erreur pour le R-717 avant le 19/12/2026 ; VB96,
                # Meunier 2010 tab. 4.6, échangeur liquide-vapeur idéal). La
                # puissance, elle, est celle de la bissection ; les cas à
                # pincement > 0 ne passent jamais par cette branche.
                area = math.inf
                break
            lm = da if abs(da - db) < 1e-9 else (da - db) / math.log(da / db)
            dq = q / n if n == max(1, int(self.n_segments)) else qs[k + 1] - qs[k]
            area += dq / (self.U * lm)
        self.A = area
        self.Q_flow = q
        self.Qth = q
        self.LMTD = q / (self.U * area) if area > 0 else None

        self.Outlet1.h = h1a - q / m1
        self.Outlet2.h = h2a + q / m2
        self.Outlet1.F = m1
        self.Outlet2.F = m2
        self.Outlet1.calculate_properties()
        self.Outlet2.calculate_properties()

        self.df = _tableau(self, "pinch_balance", "A")
