"""Kernels backend des composants aérauliques (boucle 2026-09-14, item 15b).

Les modèles de ``ThermodynamicCycles.Aeraulic`` deviennent des composants du
backend, au même titre que les modèles hydrauliques : le solveur séquentiel les
évalue, le solveur nodal les traduit en éléments de branche.

⚠️ ``Aeraulic/__init__`` ré-exporte les CLASSES (``from .StraightPipe import
Object as StraightPipe``) là où ``Hydraulic/__init__`` ré-exporte les MODULES.
D'où ``AeraulicStraightPipe()`` ici et ``StraightPipe.Object()`` côté hydraulique :
confondre les deux lève ``type object 'Object' has no attribute 'Object'``.

Les composants aérauliques travaillent avec de l'AIR : le socle
``SingularLossBase`` lit rho par flash P-h sur le port d'entrée, ce qui suppose
un état cohérent. Quand l'appelant impose ``rho`` (paramètre ``rho``, kg/m³), il
court-circuite le flash — c'est le mode retenu par les tests de référence, où
rho et mu sont déclarés explicitement plutôt que laissés implicites.
"""

from __future__ import annotations

from ThermodynamicCycles.Aeraulic import (
    BladeDamper as AeraulicBladeDamper,
    EdgedBend as AeraulicEdgedBend,
    Filter as AeraulicFilter,
    IrisDamper as AeraulicIrisDamper,
    Obstruction as AeraulicObstruction,
    StraightPipe as AeraulicStraightPipe,
    TeeJunction as AeraulicTeeJunction,
)
# `FanSystemEffect` n'est VOLONTAIREMENT pas re-exporte par le paquet (story
# 80-7) : ce n'est pas un composant de reseau. Il s'importe donc en MODULE, et
# son kernel ne rend aucun etat aval -- voir `FanSystemEffectKernel`.
from ThermodynamicCycles.Aeraulic import FanSystemEffect as AeraulicFanSystemEffect
from ThermodynamicCycles.Connect import Fluid_connect
from ThermodynamicCycles.FluidPort.FluidPort import FluidPort
from ThermodynamicCycles.saisie import lire_nombre

from .base import ComponentKernel, HydraulicState, KernelEvaluation, KernelRegistry


def _number(parameters, key, default=0.0):
    return lire_nombre(parameters.get(key, default), default, key)


def _first_input(inputs):
    if not inputs:
        raise ValueError("Composant aeraulique non connecte en entree")
    return next(iter(inputs.values()))


def _connect(model, state):
    """Relie l'état amont au modèle, callbacks coupés (le backend pilote)."""
    model.Inlet.callback = None
    model.Outlet.callback = None
    port = FluidPort()
    port.callback = None
    port.fluid = state.fluid
    port.F = state.mass_flow
    port.P = state.pressure
    port.h = state.enthalpy
    if state.composition:
        port.composition = state.composition_dict
        port.composition_basis = state.composition_basis
    Fluid_connect(model.Inlet, port)
    model.Inlet.callback = None
    model.Outlet.callback = None


def _apply_section(model, parameters, default_d_mm=200.0):
    """Section ronde (``dmm``) ou rectangulaire (``amm`` et ``bmm``)."""
    a_mm, b_mm = _number(parameters, "amm", 0.0), _number(parameters, "bmm", 0.0)
    if a_mm > 0 and b_mm > 0:
        model.shape = "rectangular"
        model.a, model.b = a_mm / 1000.0, b_mm / 1000.0
    else:
        model.shape = "circular"
        model.d_hyd = _number(parameters, "dmm", default_d_mm) / 1000.0
    rho = _number(parameters, "rho", 0.0)
    if rho > 0:
        model.rho_override = rho


def _output(model, state, values=None):
    """Évalue puis publie l'état aval. La pression de sortie est écrite par le
    socle (``Outlet._P``), pas par un flash : sur de l'air à enthalpie de test
    un flash P-h peut être invalide (cf. `_singular_base.calculate`)."""
    model.calculate()
    p_out = getattr(model.Outlet, "_P", None)
    if p_out is None:
        p_out = model.Outlet.P
    output = HydraulicState(
        fluid=state.fluid,
        mass_flow=state.mass_flow,
        pressure=float(p_out),
        enthalpy=state.enthalpy,
        temperature=state.temperature,
        composition=state.composition,          # une gaine ne separe pas
        composition_basis=state.composition_basis,
    )
    metrics = {k: (v() if callable(v) else v) for k, v in dict(values or {}).items()}
    metrics.setdefault("pressure_in", state.pressure)
    metrics.setdefault("pressure_out", output.pressure)
    metrics.setdefault("delta_p", float(model.delta_P))
    metrics.setdefault("mass_flow", output.mass_flow)
    metrics.setdefault("velocity", float(model.u) if model.u is not None else None)
    return KernelEvaluation.create({"output_0": output}, metrics)


class AeraulicStraightPipeKernel(ComponentKernel):
    """Gaine droite : perte linéaire Darcy + singulière, ASHRAE ch.21."""

    component_type = "aeraulic.straight_pipe"

    def evaluate(self, component, inputs):
        p = component.parameter_dict()
        state = _first_input(inputs)
        model = AeraulicStraightPipe()
        _connect(model, state)
        _apply_section(model, p)
        model.L = _number(p, "length", 10.0)
        model.epsilon = _number(p, "eps", 0.09) / 1000.0
        mu = _number(p, "mu", 0.0)
        if mu > 0:
            model.mu_override = mu
        friction = p.get("choice_friction", p.get("friction_model", "haaland"))
        model.friction_model = friction
        return _output(model, state, {
            "reynolds": lambda: model.Re,
            "lambda": lambda: model.lambda_,
            "j_linear": lambda: model.j_linear,
        })


class AeraulicBendKernel(ComponentKernel):
    """Coude : corrélation d'Idel'chik ou catalogue ASHRAE ch.34."""

    component_type = "aeraulic.bend"

    def evaluate(self, component, inputs):
        p = component.parameter_dict()
        state = _first_input(inputs)
        model = AeraulicEdgedBend()
        _connect(model, state)
        _apply_section(model, p)
        model.angle_deg = _number(p, "angle", 90.0)
        model.model = p.get("choice_model", p.get("model", "idelchik_6_7"))
        if model.model == "ashrae":
            model.ashrae_code = p.get("choice_code", p.get("ashrae_code", "CD3-1"))
            r = _number(p, "rsurd", 0.0)
            if r > 0:
                model.r_over_D = r
                model.r_over_W = r
            hw = _number(p, "hsurw", 0.0)
            if hw > 0:
                model.aspect_ratio = hw
        return _output(model, state, {
            "zeta": lambda: model.C_o,
            "citation": lambda: str(getattr(model, "citation", None) or "Idel'chik"),
        })


class AeraulicTeeKernel(ComponentKernel):
    """Té : UNE voie par composant, comme ASHRAE l'inscrit par section."""

    component_type = "aeraulic.tee"

    def evaluate(self, component, inputs):
        p = component.parameter_dict()
        state = _first_input(inputs)
        model = AeraulicTeeJunction()
        _connect(model, state)
        _apply_section(model, p)
        model.mode = p.get("choice_mode", p.get("mode", "branch"))
        model.model = p.get("choice_model", p.get("model", "constant"))
        if model.model == "ashrae":
            model.ashrae_code = p.get("choice_code", p.get("ashrae_code", "SD5-9"))
            model.q_ratio_branch = _number(p, "qb", 0.3)
            model.area_ratio_branch = _number(p, "ab", 0.25)
            a_s = _number(p, "asc", 0.0)
            if a_s > 0:
                model.area_ratio_straight = a_s
        return _output(model, state, {
            "c_branch": lambda: model.C_branch,
            "c_straight": lambda: model.C_straight,
        })


class AeraulicDamperKernel(ComponentKernel):
    """Registre à lames. Un registre FERMÉ lève : la sentinelle 99999 du
    chapitre marque la fermeture, ce n'est pas un coefficient."""

    component_type = "aeraulic.damper"

    def evaluate(self, component, inputs):
        p = component.parameter_dict()
        state = _first_input(inputs)
        model = AeraulicBladeDamper()
        _connect(model, state)
        code = p.get("choice_code", p.get("ashrae_code", "CD9-1"))
        if code[1:2] == "R":
            side = _number(p, "dmm", 200.0) / 1000.0
            model.shape, model.a, model.b = "rectangular", side, side
            rho = _number(p, "rho", 0.0)
            if rho > 0:
                model.rho_override = rho
        else:
            _apply_section(model, p)
        model.ashrae_code = code
        model.theta_deg = _number(p, "theta", 0.0)
        ratio = _number(p, "dratio", 0.5)
        model.d_ratio = ratio
        model.aspect_ratio = ratio
        model.l_over_r = ratio
        return _output(model, state, {
            "zeta": lambda: model.C_o,
            "clamped": lambda: bool(getattr(model, "clamped", False)),
        })


class AeraulicFilterKernel(ComponentKernel):
    """Filtre CTA : dP = dP_nom · (Qv/Qv_nom)^n, données constructeur."""

    component_type = "aeraulic.filter"

    def evaluate(self, component, inputs):
        p = component.parameter_dict()
        state = _first_input(inputs)
        model = AeraulicFilter()
        _connect(model, state)
        _apply_section(model, p, default_d_mm=400.0)
        model.delta_P_nominal = _number(p, "dpnom", 120.0)
        model.qv_nominal_m3_h = _number(p, "qvnom", 1000.0)
        model.exponent = _number(p, "expo", 2.0)
        return _output(model, state, {"qv_m3h": lambda: model.qv_m3_s * 3600.0})


class AeraulicIrisDamperKernel(ComponentKernel):
    """Registre iris : loi CONSTRUCTEUR Qv[l/s] = Kt.sqrt(dPt[Pa]).

    Kt est une donnee de fabricant, citee a aucune source normative : c'est
    pourquoi elle se saisit. Le mode ``xi`` retombe sur une perte singuliere
    classique quand le Kt n'est pas connu ; les deux ne donnent evidemment pas
    le meme resultat, et rien ici ne les reconcilie.
    """

    component_type = "aeraulic.iris_damper"

    def evaluate(self, component, inputs):
        p = component.parameter_dict()
        state = _first_input(inputs)
        model = AeraulicIrisDamper()
        _connect(model, state)
        _apply_section(model, p)
        model.use_kt_law = p.get("choice_law", p.get("law", "kt")) == "kt"
        model.Kt = _number(p, "kt", 9.1)
        model.xi_manual = _number(p, "ximan", 2.0)
        return _output(model, state, {
            "kt": lambda: model.Kt,
            "kt_law": lambda: bool(model.use_kt_law),
            "qv_l_s": lambda: model.qv_m3_s * 1000.0,
        })


class AeraulicObstructionKernel(ComponentKernel):
    """Obstruction en gaine : coefficient du catalogue ASHRAE ch.34 (CD6-*,
    CR6-*). Selon le code, la table s'indexe sur le taux de vide ou sur un
    rapport de sections : les deux entrees sont offertes et le MODELE leve si
    celle que sa table exige manque -- il ne devine pas."""

    component_type = "aeraulic.obstruction"

    def evaluate(self, component, inputs):
        p = component.parameter_dict()
        state = _first_input(inputs)
        model = AeraulicObstruction()
        _connect(model, state)
        code = p.get("choice_code", p.get("ashrae_code", "CD6-1"))
        if code[1:2] == "R":
            side = _number(p, "dmm", 200.0) / 1000.0
            model.shape, model.a, model.b = "rectangular", side, side
            rho = _number(p, "rho", 0.0)
            if rho > 0:
                model.rho_override = rho
        else:
            _apply_section(model, p)
        model.ashrae_code = code
        model.free_area_ratio = _number(p, "n", 0.5)
        model.area_ratio = _number(p, "a1ao", 0.5)
        return _output(model, state, {
            "zeta": lambda: model.C_o,
            "citation": lambda: str(getattr(model, "citation", None) or "-"),
        })


class FanSystemEffectKernel(ComponentKernel):
    """Effet de systeme ventilateur -- COMPOSANT AUTONOME, sans port fluide.

    Un effet de systeme degrade la courbe du VENTILATEUR ; ce n'est pas une
    resistance de reseau et il ne s'additionne pas aux pertes de gaines (2021
    SI, ch.21, p.21.12). Ce kernel ne rend donc AUCUN etat aval : il publie une
    valeur a retrancher a la courbe constructeur. Le chainer entre deux gaines
    reviendrait a la compter deux fois -- c'est aussi pourquoi le solveur nodal
    l'ecarte du reseau au lieu d'en faire une branche.
    """

    component_type = "aeraulic.fan_system_effect"
    standalone = True          # lu par KernelSequentialSolver : sans connexion
                               # n'est pas un defaut de cablage pour ce type

    AXES = (("lsurdo", "l_over_Do"), ("rsurdo", "r_over_Do"),
            ("absurao", "ab_over_Ao"), ("arearatio", "area_ratio"),
            ("theta", "theta_deg"))

    def evaluate(self, component, inputs):
        p = component.parameter_dict()
        model = AeraulicFanSystemEffect.Object()
        model.ashrae_code = p.get("choice_code", p.get("ashrae_code", "ED7-2"))
        model.Ao = _number(p, "ao", 0.25)
        model.Vo = _number(p, "vo", 10.0)
        model.rho = _number(p, "rho", 1.2)
        model.L = _number(p, "lreel", 1.0)
        for champ, attribut in self.AXES:
            valeur = _number(p, champ, 0.0)
            if valeur > 0:
                setattr(model, attribut, valeur)
        model.calculate()
        return KernelEvaluation.create(values={
            "effective_length": model.Le,
            "l_over_le": model.l_over_Le,
            "zeta": model.C_o,
            "dynamic_pressure": model.p_v,
            "system_effect": model.delta_P_system_effect,
            "citation": str(model.citation or "-"),
        })


AERAULIC_KERNELS = (
    AeraulicStraightPipeKernel,
    AeraulicBendKernel,
    AeraulicTeeKernel,
    AeraulicDamperKernel,
    AeraulicFilterKernel,
    AeraulicIrisDamperKernel,
    AeraulicObstructionKernel,
    FanSystemEffectKernel,
)


def register_aeraulic_kernels(registry: KernelRegistry) -> KernelRegistry:
    """Ajoute les kernels aérauliques à un registre existant."""
    for kernel in AERAULIC_KERNELS:
        registry.register(kernel())
    return registry


def default_aeraulic_registry() -> KernelRegistry:
    return register_aeraulic_kernels(KernelRegistry())
