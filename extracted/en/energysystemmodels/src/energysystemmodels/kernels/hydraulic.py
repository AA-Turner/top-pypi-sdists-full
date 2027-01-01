"""Adapters around the existing object-oriented hydraulic models."""

from __future__ import annotations

import math
from typing import Any, Mapping

from ThermodynamicCycles.Connect import Fluid_connect
from ThermodynamicCycles.FluidPort.FluidPort import FluidPort
from ThermodynamicCycles.saisie import lire_liste, lire_nombre, verifier_courbe
from ThermodynamicCycles.Hydraulic import (
    ConvergingTee,
    CurvedBend,
    Coil,
    DivergingTee,
    DpRegulator,
    EdgedBend,
    EntranceShaft,
    ErgunPackedBed,
    FreeDischarge,
    GradualContraction,
    GradualExpansion,
    MovableFlap,
    RectangularButterflyValve,
    ScreenGrid,
    StraightPipe,
    SuddenContraction,
    SuddenExpansion,
    TA_Valve,
    ThickGridPlate,
)
from ThermodynamicCycles.Pump import Pump
from ThermodynamicCycles.Sensor import Sensor
from ThermodynamicCycles.Source import Source

from ..domain import ComponentSpec
from .base import (
    ComponentKernel,
    HydraulicState,
    KernelEvaluation,
    KernelRegistry,
)


def _number(parameters, key, default=0.0):
    return lire_nombre(parameters.get(key, default), default, key)


def _number_list(parameters, key, default):
    return lire_liste(parameters.get(key, default), key)


def _first_input(inputs: Mapping[str, HydraulicState]) -> HydraulicState:
    if not inputs:
        raise ValueError("Hydraulic component input is not connected")
    return next(iter(inputs.values()))


def _port_from_state(state: HydraulicState) -> FluidPort:
    port = FluidPort()
    port.callback = None
    port.fluid = state.fluid
    port.F = state.mass_flow
    port.P = state.pressure
    port.h = state.enthalpy
    if state.composition:
        # La composition fait partie de l'ETAT du courant : la laisser dans le
        # `HydraulicState` sans la poser sur le port la perdrait des le premier
        # kernel, et le solveur rendrait un schema multi-constituants devenu
        # corps pur en chemin.
        port.composition = state.composition_dict
        port.composition_basis = state.composition_basis
        if state.fluid == 'composition':
            port.thermo_backend = 'composition'
    return port


def _finite(value):
    """None pour une grandeur non connue (NaN), sinon la valeur."""
    return None if value is None or value != value else value


def _state_from_port(port) -> HydraulicState:
    return HydraulicState(
        fluid=port.fluid,
        mass_flow=float(port.F),
        pressure=float(port.P),
        enthalpy=float(port.h),
        temperature=float(port.T) if port.T is not None else None,
        composition=HydraulicState.freeze_composition(
            getattr(port, 'composition', None)),
        composition_basis=getattr(port, 'composition_basis', None),
    )


def _connect_direct(model, state: HydraulicState) -> None:
    model.Inlet.callback = None
    model.Outlet.callback = None
    inlet = _port_from_state(state)
    Fluid_connect(model.Inlet, inlet)
    model.Inlet.callback = None
    model.Outlet.callback = None
    model.Outlet.P = None


def _single_output(model, state, values=None) -> KernelEvaluation:
    model.calculate()
    output = _state_from_port(model.Outlet)
    metrics = {
        key: value() if callable(value) else value
        for key, value in dict(values or {}).items()
    }
    metrics.setdefault("pressure_in", state.pressure)
    metrics.setdefault("pressure_out", output.pressure)
    metrics.setdefault("delta_p", state.pressure - output.pressure)
    metrics.setdefault("mass_flow", output.mass_flow)
    return KernelEvaluation.create({"output_0": output}, metrics)


class SourceKernel(ComponentKernel):
    component_type = "boundary.source"
    FLOW_UNIT_ATTR = {
        "kg/s": "F",
        "kg/h": "F_kgh",
        "m3/s": "F_m3s",
        "m3/h": "F_m3h",
        "Sm3/s": "F_Sm3s",
        "Sm3/h": "F_Sm3h",
        "Nm3/s": "F_Nm3s",
        "Nm3/h": "F_Nm3h",
    }

    @classmethod
    def flow_unit_attr(cls, unit):
        """Variable de ``Source.Object`` pour l'unité, « m3 » ou « m³ ».

        Une unité inconnue est refusée : lue en kg/s, elle faisait prendre
        3,6 m3/h d'eau pour 3,6 kg/s (24/12/2026)."""
        text = str(unit).strip().replace("³", "3").replace("ł", "3")
        if text not in cls.FLOW_UNIT_ATTR:
            raise ValueError("Source : unité de débit inconnue %r (unités reconnues : %s)"
                             % (unit, ", ".join(cls.FLOW_UNIT_ATTR)))
        return cls.FLOW_UNIT_ATTR[text]

    def evaluate(self, component, inputs):
        parameters = component.parameter_dict()
        model = Source.Object()
        model.Outlet.callback = None
        model.fluid = parameters.get("choice_fluid", "water")
        model.Ti_degC = _number(parameters, "t", 15.0)
        model.Pi_bar = _number(parameters, "p", 1.01325)
        unit = str(parameters.get("choice_flow_unit", "kg/s"))
        setattr(
            model,
            self.flow_unit_attr(unit),
            _number(parameters, "f", 0.0),
        )
        model.calculate()
        output = _state_from_port(model.Outlet)
        return KernelEvaluation.create(
            {"output_0": output},
            {
                "mass_flow": output.mass_flow,
                "pressure_out": output.pressure,
                "temperature": model.Ti_degC,
                "temperature_degC": model.Ti_degC,
            },
        )


class StraightPipeKernel(ComponentKernel):
    component_type = "hydraulic.straight_pipe"

    def evaluate(self, component, inputs):
        parameters = component.parameter_dict()
        state = _first_input(inputs)
        model = StraightPipe.Object()
        _connect_direct(model, state)
        model.d_hyd = _number(parameters, "dmm", 40.0) / 1000.0
        model.L = _number(parameters, "length", 10.0)
        model.K = _number(parameters, "rough", 0.0015) * 1e-3
        model.roughness = parameters.get("choice_roughness", "Considered")
        model.alpha = math.radians(_number(parameters, "alpha", 0.0))
        model.include_static_head = str(
            parameters.get("choice_static_head", "No")).strip().lower() in ("yes", "true", "1")
        return _single_output(
            model,
            state,
            {"velocity": lambda: model.V, "reynolds": lambda: model.Re},
        )


class CurvedBendKernel(ComponentKernel):
    component_type = "hydraulic.curved_bend"

    def evaluate(self, component, inputs):
        parameters = component.parameter_dict()
        state = _first_input(inputs)
        model = CurvedBend.Object()
        _connect_direct(model, state)
        model.d_hyd = _number(parameters, "dmm", 40.0) / 1000.0
        model.R_0 = _number(parameters, "rmm", 20.0) / 1000.0
        model.delta = math.radians(_number(parameters, "angle", 90.0))
        model.K = _number(parameters, "rough", 0.0015) * 1e-3
        model.correlation = parameters.get("choice_correlation", "idelchik")
        return _single_output(
            model, state, {"zeta": lambda: model.ksi_loc, "reynolds": lambda: model.Re})


class CoilKernel(ComponentKernel):
    """Serpentin lisse R0/D0 >= 3 (Idel'chik Diagramme 6.2).

    Publie `lambda_el` ET la source dont elle sort : la page en donne deux qui
    ne s'accordent pas, le backend ne doit pas les confondre.
    """

    component_type = "hydraulic.coil"

    def evaluate(self, component, inputs):
        parameters = component.parameter_dict()
        state = _first_input(inputs)
        model = Coil.Object()
        _connect_direct(model, state)
        model.d_hyd = _number(parameters, "dmm", 20.0) / 1000.0
        model.R_0 = _number(parameters, "rmm", 100.0) / 1000.0
        spires = _number(parameters, "turns", 1.0)
        if spires > 0:
            model.turns = spires
        else:
            model.delta = math.radians(_number(parameters, "angle", 360.0))
        model.K = _number(parameters, "rough", 0.0015) * 1e-3
        model.lambda_source = parameters.get("choice_lambda_source", "auto")
        model.section = parameters.get("choice_section", "circular")
        return _single_output(
            model, state, {"lambda_el": lambda: model.lambda_el,
                           "lambda_source": lambda: model.lambda_source_used,
                           "reynolds": lambda: model.Re})


class EdgedBendKernel(ComponentKernel):
    component_type = "hydraulic.edged_bend"

    def evaluate(self, component, inputs):
        parameters = component.parameter_dict()
        state = _first_input(inputs)
        model = EdgedBend.Object()
        _connect_direct(model, state)
        model.d_hyd = _number(parameters, "dmm", 40.0) / 1000.0
        model.delta = math.radians(_number(parameters, "angle", 90.0))
        # Champs du noeud 550 (VB5) : zmodel 1 (defaut) = Diagr. 6.7, 0 = historique.
        model.zeta_model = ('idelchik_6_7' if _number(parameters, "zmodel", 1.0) >= 0.5
                            else 'historique')
        a0b0 = _number(parameters, "a0b0", 0.0)
        model.a0_over_b0 = a0b0 if a0b0 > 0 else None
        return _single_output(model, state)


class SuddenContractionKernel(ComponentKernel):
    component_type = "hydraulic.sudden_contraction"

    def evaluate(self, component, inputs):
        parameters = component.parameter_dict()
        state = _first_input(inputs)
        model = SuddenContraction.Object()
        _connect_direct(model, state)
        model.d_hyd_small = _number(parameters, "dsmall", 40.0) / 1000.0
        model.d_hyd_large = _number(parameters, "dlarge", 100.0) / 1000.0
        model.roughness = _number(parameters, "rough", 0.0015) / 1000.0
        model.correlation = parameters.get(
            "choice_correlation", parameters.get("correlation", "Idelcik")
        )
        return _single_output(model, state)


class SuddenExpansionKernel(ComponentKernel):
    component_type = "hydraulic.sudden_expansion"

    def evaluate(self, component, inputs):
        parameters = component.parameter_dict()
        state = _first_input(inputs)
        model = SuddenExpansion.Object()
        _connect_direct(model, state)
        model.d_hyd_small = _number(parameters, "dsmall", 40.0) / 1000.0
        model.d_hyd_large = _number(parameters, "dlarge", 100.0) / 1000.0
        model.roughness = _number(parameters, "rough", 0.0015) / 1000.0
        model.correlation = parameters.get(
            "choice_correlation",
            parameters.get("correlation", "Borda-Carnot"),
        )
        return _single_output(model, state)


class GradualExpansionKernel(ComponentKernel):
    component_type = "hydraulic.gradual_expansion"

    def evaluate(self, component, inputs):
        parameters = component.parameter_dict()
        state = _first_input(inputs)
        model = GradualExpansion.Object()
        _connect_direct(model, state)
        model.d_hyd_small = _number(parameters, "dsmall", 40.0) / 1000.0
        model.d_hyd_large = _number(parameters, "dlarge", 100.0) / 1000.0
        model.angle_deg = _number(parameters, "angle", 10.0)
        model.roughness = _number(parameters, "rough", 0.0015) / 1000.0
        model.correlation = parameters.get(
            "choice_correlation", parameters.get("correlation", "idelchik"))
        return _single_output(
            model, state, {"zeta": lambda: model.ksi_loc, "cone_length": lambda: model.length})


class GradualContractionKernel(ComponentKernel):
    component_type = "hydraulic.gradual_contraction"

    def evaluate(self, component, inputs):
        parameters = component.parameter_dict()
        state = _first_input(inputs)
        model = GradualContraction.Object()
        _connect_direct(model, state)
        model.d_hyd_small = _number(parameters, "dsmall", 40.0) / 1000.0
        model.d_hyd_large = _number(parameters, "dlarge", 100.0) / 1000.0
        model.angle_deg = _number(parameters, "angle", 30.0)
        model.roughness = _number(parameters, "rough", 0.0015) / 1000.0
        model.correlation = parameters.get(
            "choice_correlation", parameters.get("correlation", "idelchik"))
        return _single_output(
            model, state, {"zeta": lambda: model.ksi_loc, "cone_length": lambda: model.length})


class DpRegulatorKernel(ComponentKernel):
    component_type = "hydraulic.dp_regulator"

    def evaluate(self, component, inputs):
        parameters = component.parameter_dict()
        state = _first_input(inputs)
        model = DpRegulator.Object()
        _connect_direct(model, state)
        model.dn = parameters.get("choice_dn", "STAP-DN25")
        model.dp_setpoint = _number(parameters, "setpoint", 20.0) * 1e3
        pret = _number(parameters, "pret", 0.0)
        model.p_return = pret * 1e5 if pret > 0 else None
        return _single_output(
            model, state, {"kv_max": lambda: model.Kv_max, "dp_open": lambda: model.dp_open,
                           "regulating": lambda: model.regulating})


class TAValveKernel(ComponentKernel):
    component_type = "hydraulic.ta_valve"

    def evaluate(self, component, inputs):
        parameters = component.parameter_dict()
        state = _first_input(inputs)
        model = TA_Valve.Object()
        _connect_direct(model, state)
        model.dn = parameters.get("choice_dn", "STAD-DN20")
        model.nb_tours = _number(parameters, "turns", 2.0)
        model.densite_relative = parameters.get("choice_densrel", "Oui") != "Non (historique)"
        return _single_output(
            model,
            state,
            {"kv": model.get_kv_value()},
        )


class DivergingTeeKernel(ComponentKernel):
    component_type = "hydraulic.diverging_tee"

    def evaluate(self, component, inputs):
        parameters = component.parameter_dict()
        state = _first_input(inputs)
        model = DivergingTee.Object()
        model.Inlet.callback = None
        model.Outlet_St.callback = None
        model.Outlet_S.callback = None
        Fluid_connect(model.Inlet, _port_from_state(state))
        model.Inlet.callback = None
        model.Outlet_St.callback = None
        model.Outlet_S.callback = None
        model.pressure_propagation = "forward"
        model.d_hyd = _number(parameters, "dmm", 40.0) / 1000.0
        # 2026-09 : diametre de la branche (Fs/Fc, Idel'chik 7.18/7.20) ;
        # absent -> egal au collecteur (comportement anterieur).
        dsmm = _number(parameters, "dsmm", 0.0)
        model.d_hyd_side = dsmm / 1000.0 if dsmm > 0 else None
        model.correlation = parameters.get("choice_correlation", "idelchik")
        model.alpha = math.radians(_number(parameters, "angle", 90.0))
        model.Outlet_S.F = _number(parameters, "fs", 0.1)
        model.calculate()
        straight = _state_from_port(model.Outlet_St)
        side = _state_from_port(model.Outlet_S)
        residual = state.mass_flow - straight.mass_flow - side.mass_flow
        return KernelEvaluation.create(
            {"output_0": straight, "output_1": side},
            {
                "mass_flow": state.mass_flow,
                "flow_straight": straight.mass_flow,
                "flow_side": side.mass_flow,
                "mass_balance_residual": residual,
                "delta_p_straight": model.dP_C_to_St,
                "delta_p_side": model.dP_C_to_S,
            },
        )


class ConvergingTeeKernel(ComponentKernel):
    component_type = "hydraulic.converging_tee"

    def evaluate(self, component, inputs):
        parameters = component.parameter_dict()
        try:
            straight_state = inputs["input_0"]
            side_state = inputs["input_1"]
        except KeyError as exc:
            raise ValueError("Converging tee requires input_0 and input_1") from exc
        if straight_state.fluid != side_state.fluid:
            raise ValueError("Converging tee inputs must use the same fluid")
        model = ConvergingTee.Object()
        for port in (model.Inlet_St, model.Inlet_S, model.Outlet):
            port.callback = None
        Fluid_connect(model.Inlet_St, _port_from_state(straight_state))
        Fluid_connect(model.Inlet_S, _port_from_state(side_state))
        for port in (model.Inlet_St, model.Inlet_S, model.Outlet):
            port.callback = None
        model.pressure_propagation = "forward"
        model.d_hyd = _number(parameters, "dmm", 40.0) / 1000.0
        dsmm = _number(parameters, "dsmm", 0.0)
        model.d_hyd_side = dsmm / 1000.0 if dsmm > 0 else None
        model.correlation = parameters.get("choice_correlation", "idelchik")
        model.alpha = math.radians(_number(parameters, "angle", 90.0))
        model.calculate()
        output = _state_from_port(model.Outlet)
        residual = (
            straight_state.mass_flow + side_state.mass_flow - output.mass_flow
        )
        return KernelEvaluation.create(
            {"output_0": output},
            {
                "mass_flow": output.mass_flow,
                "flow_straight": straight_state.mass_flow,
                "flow_side": side_state.mass_flow,
                "mass_balance_residual": residual,
                "delta_p_straight": model.dP_St_to_C,
                "delta_p_side": model.dP_S_to_C,
            },
        )


class PumpKernel(ComponentKernel):
    component_type = "hydraulic.pump"

    def evaluate(self, component, inputs):
        parameters = component.parameter_dict()
        state = _first_input(inputs)
        model = Pump.Object()
        _connect_direct(model, state)
        mode = str(parameters.get("choice_mode", parameters.get("mode", "")))
        if "impos" in mode.lower():
            # Fixed-flow mode keeps an explicitly imposed discharge pressure.
            model.Pdischarge_bar = _number(parameters, "pdis", 5.0)
            model.F_impose = _number(parameters, "flow", state.mass_flow)
            model.IsenEff = _number(parameters, "etais", 0.7)
        else:
            # Curve mode evaluates H_pump(Q) at the candidate network flow.
            # Imposing Pdischarge here would solve Q against a fixed pressure
            # and prevent the global solver from finding the pump/network
            # intersection.
            model.Pdischarge_bar = None
            model.X_F = _number_list(parameters, "xf", "2,15,30")
            model.Y_hmt = _number_list(parameters, "yhmt", "44,35,20")
            model.Y_eta = _number_list(parameters, "yeta", "0.4,0.8,0.6")
            verifier_courbe("Pompe", débit=model.X_F, HMT=model.Y_hmt, rendement=model.Y_eta)
        model.calculate()
        output = _state_from_port(model.Outlet)
        return KernelEvaluation.create(
            {"output_0": output},
            {
                "mass_flow": output.mass_flow,
                "pressure_in": state.pressure,
                "pressure_out": output.pressure,
                "delta_p": output.pressure - state.pressure,
                # memes noms que le solveur nodal (24/12/2026) : utile, puis a l'arbre
                "hydraulic_power": model.W_hydraulic,
                "shaft_power": _finite(model.W_pump),
                "head": model.hmt,
                "efficiency": _finite(model.eta),
                "volume_flow_m3h": model.F_m3h,
            },
        )


class SinkKernel(ComponentKernel):
    component_type = "boundary.sink"

    def evaluate(self, component, inputs):
        parameters = component.parameter_dict()
        state = _first_input(inputs)
        pressure = _number(parameters, "pimp", 0.0) * 1e5
        displayed = (
            HydraulicState(
                fluid=state.fluid,
                mass_flow=state.mass_flow,
                pressure=pressure,
                enthalpy=state.enthalpy,
                temperature=state.temperature,
                composition=state.composition,
                composition_basis=state.composition_basis,
            )
            if pressure > 0 else state
        )
        return KernelEvaluation.create(
            values={
                "mass_flow": displayed.mass_flow,
                "pressure": displayed.pressure,
                "pressure_in": state.pressure,
                "imposed_pressure": pressure if pressure > 0 else None,
                "boundary_pressure_residual": (
                    state.pressure - pressure if pressure > 0 else 0.0
                ),
                "enthalpy": displayed.enthalpy,
            }
        )


class SensorKernel(ComponentKernel):
    component_type = "instrument.sensor"

    def evaluate(self, component, inputs):
        parameters = component.parameter_dict()
        state = _first_input(inputs)
        model = Sensor.Object()
        model.Inlet = _port_from_state(state)
        model.measurement_type = parameters.get(
            "choice_measurement",
            parameters.get("measurement", "Température"),
        )
        # Sélection multiple du nœud (« multi_measurement ») : elle ne vaut que si elle
        # s'accorde avec le choix simple, comme à l'ouverture d'une scène.
        selection = parameters.get("multi_measurement")
        multi_units = {}
        if isinstance(selection, (list, tuple)) and selection:
            names = [item[0] if isinstance(item, (list, tuple)) else item for item in selection]
            if Sensor.principal_measurement(names) == Sensor.principal_measurement(model.measurement_type):
                model.measurements = names
                multi_units = {item[0]: item[1] for item in selection
                               if isinstance(item, (list, tuple)) and len(item) > 1}
        # Unité choisie dans le nœud (2026-11-09). Sans elle, le capteur
        # calculé par le solveur nodal affichait TOUJOURS l'unité par défaut
        # (m³/h, kg/s...) quoi que l'utilisateur ait choisi -- le moteur
        # historique, lui, la transmettait (nodes/sensor.py).
        model.display_unit = parameters.get(
            "choice_display_unit", parameters.get("display_unit"))
        model.display_units = multi_units
        model.normal_temperature_K = (
            _number(parameters, "normal_t", 0.0) + 273.15
        )
        model.normal_pressure_Pa = (
            _number(parameters, "normal_p", 1.01325) * 1e5
        )
        model.calculate()
        return KernelEvaluation.create(
            values={
                "measurement_value": model.value,
                "measurement_unit": model.unit,
                "measurement_type": model.measurement_type,
                "temperature": model.temperature_degC,
                "temperature_degC": model.temperature_degC,
                "pressure_bar": model.pressure_bar,
                "mass_flow": state.mass_flow,
                "volume_flow": model.volume_flow_m3h,
                "normal_flow": model.normal_volume_flow_Nm3h,
                "humidity": model.relative_humidity_percent,
                "pressure": state.pressure,
                "enthalpy": state.enthalpy,
            }
        )


# ---------------------------------------------------------------------------
# Singularites deployees par la boucle du 2026-09-14 (op codes 950 a 956)
#
# UN SEUL endroit decrit le passage parametres -> modele : ces fabriques. Le
# kernel sequentiel les appelle, le solveur NODAL les appelle aussi
# (`adapters/nodal_network._element_for`). Dupliquer ce cablage aurait garanti
# que les deux solveurs finissent par diverger sur un defaut.
# ---------------------------------------------------------------------------


def _handbook(model, parameters):
    """Corrections handbook d'Idel'chik (facteur de Reynolds/rugosite/section).

    0 vaut << non renseigne >> et laisse le modele a None : c'est la convention
    des champs de noeud, ou un multiplicateur nul n'aurait aucun sens physique.
    """
    model.apply_handbook_corrections = _number(parameters, "hbcorr", 0.0) >= 0.5
    rough = _number(parameters, "hbrough", 0.0)
    model.handbook_roughness_multiplier = rough if rough > 0 else None
    aspect = _number(parameters, "hbaspect", 0.0)
    model.handbook_aspect_ratio = aspect if aspect > 0 else None
    return model


def _build_entrance_shaft(p):
    m = EntranceShaft.Object()
    m.d_hyd = _number(p, "dmm", 200.0) / 1000.0
    m.scheme = int(_number(p, "scheme", 4.0))
    m.h_over_D = _number(p, "hsurd", 0.5)
    return _handbook(m, p)


def _build_ergun_packed_bed(p):
    m = ErgunPackedBed.Object()
    m.d_hyd = _number(p, "dmm", 100.0) / 1000.0
    m.epsilon_prime = _number(p, "poro", 0.40)
    m.dgr = _number(p, "dgrmm", 10.0) / 1000.0
    m.Bprime = _number(p, "bprime", 1.8)
    m.l0 = _number(p, "l0", 1.0)
    m.phi1 = _number(p, "phi1", 1.0)
    return m


def _build_free_discharge(p):
    m = FreeDischarge.Object()
    m.d_hyd = _number(p, "dmm", 100.0) / 1000.0
    m.velocity_profile = p.get("choice_profile", p.get("profile", "uniform"))
    m.m_profile = _number(p, "mprof", 7.0)
    return m


def _build_movable_flap(p):
    m = MovableFlap.Object()
    m.d_hyd = _number(p, "dmm", 200.0) / 1000.0
    m.flap_type = p.get("choice_flap", p.get("flap", "single_top_hinged"))
    m.alpha_deg = _number(p, "alpha", 45.0)
    m.l_over_b = _number(p, "lsurb", 1.0)
    return _handbook(m, p)


def _build_rect_butterfly_valve(p):
    m = RectangularButterflyValve.Object()
    m.d_hyd = _number(p, "dmm", 100.0) / 1000.0
    m.delta_deg = _number(p, "delta", 0.0)
    m.zeta_model = p.get("choice_zeta", p.get("zeta_model", "legacy"))
    m.curve = int(_number(p, "choice_curve", _number(p, "curve", 1)))
    return m


def _build_screen_grid(p):
    m = ScreenGrid.Object()
    m.d_hyd = _number(p, "dmm", 100.0) / 1000.0
    m.porosity = _number(p, "poro", 0.6)
    m.shape_factor = _number(p, "shape", 1.0)
    m.zeta_model = p.get("choice_zeta", p.get("zeta_model", "idelchik"))   # VB7
    m.k0 = _number(p, "k0", 1.3)
    d_wire = _number(p, "dwire", 0.0)
    m.d_wire = d_wire / 1000.0 if d_wire > 0 else None
    return _handbook(m, p)


def _build_thick_grid_plate(p):
    m = ThickGridPlate.Object()
    m.d_hyd = _number(p, "dmm", 100.0) / 1000.0
    m.free_area_ratio = _number(p, "far", 0.60)
    m.l_over_dh = _number(p, "lsurdh", 0.20)
    m.lambda_fric = _number(p, "lamfric", 0.02)
    tau = _number(p, "tauover", 0.0)
    m.tau_override = tau if tau > 0 else None
    return _handbook(m, p)


#: type backend -> (fabrique du modele, metriques supplementaires publiees)
SINGULARITY_SPECS = {
    "hydraulic.entrance_shaft": (_build_entrance_shaft, {"zeta_base": "ksi_loc_base"}),
    "hydraulic.ergun_packed_bed": (_build_ergun_packed_bed,
                                   {"lambda_bed": "lambda_bed",
                                    "characteristic_length": "del_char"}),
    "hydraulic.free_discharge": (_build_free_discharge, {}),
    "hydraulic.movable_flap": (_build_movable_flap, {"zeta_base": "ksi_loc_base"}),
    "hydraulic.rect_butterfly_valve": (_build_rect_butterfly_valve,
                                       {"zeta_laminar": "ksi_loc_lam",
                                        "zeta_quadratic": "ksi_loc_quad"}),
    "hydraulic.screen_grid": (_build_screen_grid, {"zeta_base": "ksi_loc_base"}),
    "hydraulic.thick_grid_plate": (_build_thick_grid_plate,
                                   {"zeta_base": "ksi_loc_base", "tau": "tau"}),
}


def singularity_model(component_type, parameters):
    """Modele configure (non connecte) pour un type de singularite."""
    try:
        builder = SINGULARITY_SPECS[component_type][0]
    except KeyError:
        raise KeyError("Pas de modele de singularite pour %r" % component_type)
    return builder(dict(parameters))


def _first_attr(model, names):
    for name in names:
        value = getattr(model, name, None)
        if value is not None:
            return float(value)
    return None


class SingularityKernel(ComponentKernel):
    """Kernel generique des singularites a un port d'entree et un de sortie.

    La vitesse de reference n'a pas le meme NOM d'un modele a l'autre (`V`,
    `w0` en decharge libre, `w1` en fut vide pour un lit de grains) mais c'est
    toujours celle a laquelle le modele rapporte son zeta : elle est publiee
    sous `velocity`, sans renommer les attributs des modeles.
    """

    def evaluate(self, component, inputs):
        parameters = component.parameter_dict()
        state = _first_input(inputs)
        builder, extras = SINGULARITY_SPECS[self.component_type]
        model = builder(parameters)
        _connect_direct(model, state)
        values = {
            "velocity": lambda: _first_attr(model, ("V", "w0", "w1")),
            "reynolds": lambda: _first_attr(model, ("Re", "Re1")),
            "zeta": lambda: _first_attr(model, ("ksi_loc",)),
        }
        for label, attribute in extras.items():
            values[label] = (lambda a=attribute: _first_attr(model, (a,)))
        return _single_output(model, state, values)


class EntranceShaftKernel(SingularityKernel):
    """Prise d'entree en puits (schema 1 a 6, enfoncement h/D)."""

    component_type = "hydraulic.entrance_shaft"


class ErgunPackedBedKernel(SingularityKernel):
    """Lit de grains (Ergun) : terme visqueux + terme inertiel."""

    component_type = "hydraulic.ergun_packed_bed"


class FreeDischargeKernel(SingularityKernel):
    """Decharge libre : zeta = 1 exactement a profil uniforme."""

    component_type = "hydraulic.free_discharge"


class MovableFlapKernel(SingularityKernel):
    """Clapet a volet mobile (trois constructions tabulees)."""

    component_type = "hydraulic.movable_flap"


class RectButterflyValveKernel(SingularityKernel):
    """Papillon rectangulaire : part laminaire 120/Re + part quadratique.

    Delegue a ``RectangularButterflyValve.Object``. VALIDATION (option
    ``choice_zeta = 'idelchik_9_18'``, courbe ``choice_curve``) : Idel'chik
    (2008) Diagram 9.18 p. 647, 34 valeurs du tableau zeta_quad rendues
    exactement ; le defaut 'legacy' en ecarte de +50 a +684 % (documente dans
    le modele). Test : test/ThermodynamicCycles/Hydraulic/
    test_rect_butterfly_idelchik_9_18.py.
    """

    component_type = "hydraulic.rect_butterfly_valve"


class ScreenGridKernel(SingularityKernel):
    """Grille / tamis (correlation 'legacy' ou 'idelchik')."""

    component_type = "hydraulic.screen_grid"


class ThickGridPlateKernel(SingularityKernel):
    """Plaque perforee epaisse : tau depend de l'epaisseur relative l/dh."""

    component_type = "hydraulic.thick_grid_plate"


#: Les classes sont declarees UNE PAR UNE, et non fabriquees par `type()` : un
#: kernel voyage vers le processus isole des tests par pickle, qui exige un
#: nom de classe resoluble dans son module (une classe fabriquee y arrive sous
#: `abc.<Nom>` et la deserialisation echoue).
SINGULARITY_KERNELS = (
    EntranceShaftKernel,
    ErgunPackedBedKernel,
    FreeDischargeKernel,
    MovableFlapKernel,
    RectButterflyValveKernel,
    ScreenGridKernel,
    ThickGridPlateKernel,
)

assert set(SINGULARITY_SPECS) == {k.component_type for k in SINGULARITY_KERNELS}


def default_hydraulic_registry() -> KernelRegistry:
    registry = KernelRegistry()
    for kernel in (
        SourceKernel(),
        StraightPipeKernel(),
        CurvedBendKernel(),
        CoilKernel(),
        EdgedBendKernel(),
        SuddenContractionKernel(),
        SuddenExpansionKernel(),
        GradualExpansionKernel(),
        GradualContractionKernel(),
        DpRegulatorKernel(),
        TAValveKernel(),
        DivergingTeeKernel(),
        ConvergingTeeKernel(),
        PumpKernel(),
        SinkKernel(),
        SensorKernel(),
    ) + tuple(kernel() for kernel in SINGULARITY_KERNELS):
        registry.register(kernel)
    # Les composants aerauliques partagent les solveurs : un reseau de gaines se
    # resout comme un reseau d'eau, seules rho et mu changent (boucle 2026-09-14).
    from .aeraulic import register_aeraulic_kernels
    register_aeraulic_kernels(registry)
    return registry
