"""Solver interfaces and a non-physical validation solver.

The validation solver is useful for integration tests and process isolation. It
does not replace the existing physical solvers yet.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import replace
import math

from ThermodynamicCycles.saisie import lire_nombre

from .compiler import compile_system
from .execution import BlockExecutionResult, ExecutionStatus, PlanExecutor
from .kernels.base import HydraulicState, KernelRegistry
from .planning import OrderConstraint
from .results import ComponentResult, SolveRequest, SolveResult, SolveStatus


class Solver(ABC):
    @abstractmethod
    def solve(self, request: SolveRequest) -> SolveResult:
        raise NotImplementedError


def _compile_request(request):
    raw_constraints = dict(request.options).get("order_constraints", ())
    constraints = tuple(
        item
        if isinstance(item, OrderConstraint)
        else OrderConstraint(
            before_component=str(item["before"]),
            after_component=str(item["after"]),
            reason=str(item.get("reason") or "request"),
        )
        for item in raw_constraints
    )
    return compile_system(request.model, constraints)


class ValidationSolver(Solver):
    def solve(self, request: SolveRequest) -> SolveResult:
        try:
            compiled = _compile_request(request)
        except Exception as exc:
            return SolveResult(
                generation=request.generation,
                status=SolveStatus.INVALID_MODEL,
                message=str(exc),
            )
        component_results = []

        def validate_component(component_id):
            component_results.append(
                ComponentResult.create(
                    component_id,
                    {"validation": "ok"},
                )
            )

        report = PlanExecutor().execute(
            compiled.calculation_plan,
            evaluate_component=validate_component,
        )
        status_by_execution = {
            ExecutionStatus.CONVERGED: SolveStatus.CONVERGED,
            ExecutionStatus.NOT_CONVERGED: SolveStatus.NOT_CONVERGED,
            ExecutionStatus.CANCELLED: SolveStatus.CANCELLED,
            ExecutionStatus.FAILED: SolveStatus.FAILED,
        }
        status = status_by_execution[report.status]
        return SolveResult(
            generation=request.generation,
            status=status,
            component_results=tuple(component_results),
            iterations=report.iterations,
            residual_norm=report.residual_norm,
            message=(
                "Graph validation successful"
                if compiled.is_acyclic
                else "Graph contains cyclic components"
            ),
            state=(
                ("component_count", len(compiled.execution_order)),
                ("stage_count", len(compiled.calculation_plan.stages)),
                ("tear_count", len(compiled.calculation_plan.tear_connections)),
            ),
        )


def _without_guess_marker(component):
    """Metadonnees du composant, SANS la marque de debit d'amorcage.

    Un solveur exterieur qui INJECTE un debit d'essai (bissection du permanent,
    point d'essai a deux branches) en devient le proprietaire : le debit n'est
    plus une amorce, c'est la valeur qu'il impose pour cette evaluation-la. La
    marque doit donc tomber, sinon le refus de la propagation sequentielle se
    declencherait a l'interieur meme de la recherche qui s'en sert.
    """
    metadata = dict(component.metadata)
    metadata.pop('flow_value_role', None)
    return tuple(sorted((str(k), v) for k, v in metadata.items()))


def _sources_with_guessed_flow(model):
    """Sources dont le debit saisi n'est qu'un point de depart.

    `adapters/legacy_pyqt` marque `flow_value_role = 'initial_guess'` quand une
    POMPE A COURBE alimente la source : le debit reel resulte alors du
    croisement de la courbe avec la resistance du reseau, il n'est pas une
    donnee. Un solveur qui CHERCHE le debit (permanent, nodal) s'en sert comme
    amorce ; la propagation sequentielle, elle, n'a rien a chercher avec.
    """
    return [c for c in model.components
            if c.type == 'boundary.source'
            and dict(c.metadata).get('flow_value_role') == 'initial_guess']


def _guessed_flow_refusal(sources):
    detail = ', '.join(
        '%s (%s %s)' % (c.id, c.parameter_dict().get('f', '?'),
                        c.parameter_dict().get('choice_flow_unit', ''))
        for c in sources)
    return ('debit d AMORCAGE sur %s : la scene porte une pompe a courbe, le '
            'debit resulte du reseau et non de la source. La propagation '
            'SEQUENTIELLE n a donc aucun debit a propager -- le prendre pour '
            'une donnee envoyait la scene Bat7 a -126 bar (12 m3/h propages '
            'contre 1,16 reels, amplifies au CARRE par les vannes en (Q/Kv)^2). '
            'Utiliser le solveur NODAL (NodalNetworkSolver), qui croise la '
            'courbe de pompe avec la resistance du reseau.' % detail)


def _sequential_diagnosis(component, inputs, cause):
    """Message de refus du solveur SEQUENTIEL, au lieu d'une erreur de flash.

    La propagation sequentielle ne RESOUT PAS la repartition des debits : elle
    transporte le debit de la source dans chaque composant. Des qu'une scene
    comporte plusieurs branches, ou une pompe dont le point de fonctionnement
    resulte du reseau, le debit vu par chaque composant est faux et la perte de
    charge diverge -- une vanne d'equilibrage en (Q/Kv)^2 amplifie l'ecart au
    CARRE (scene Bat7 : 3,33 kg/s propages contre 0,32 kg/s reels, d'ou -126 bar).
    Le symptome remontait jusqu'ici sous la forme d'une erreur CoolProp
    (<< unable to solve 1phase PY flash ... p=-1.26e+07 >>) qui ne disait rien de
    sa cause. Un reseau ramifie ou maille se resout SIMULTANEMENT (formulation
    nodale, ou boucles de Hardy-Cross) : c'est le role de `NodalNetworkSolver`.
    """
    etats = []
    for nom, etat in (inputs or {}).items():
        etats.append('%s : %.4g bar, %.4g kg/s'
                     % (nom, (etat.pressure or 0.0) / 1e5, etat.mass_flow or 0.0))
    return ('composant %s (%s) : la propagation sequentielle ne converge pas. '
            'Entrees -- %s. Ce solveur ne resout pas la repartition des debits ; '
            'sur un reseau a plusieurs branches, utiliser le solveur NODAL '
            "(NodalNetworkSolver). Cause d'origine : %s"
            % (component.id, component.type, ' | '.join(etats) or 'aucune', cause))


class KernelSequentialSolver(Solver):
    """Execute un modele par ses noyaux de composants, recyclages compris
    (coupure, substitution directe relaxee par ``options['relaxation']``).

    VALIDATION
    ----------
    Procede Williams-Otto : Biegler, Grossmann & Westerberg, *Systematic
    Methods of Chemical Process Design* (1997), ch. 8, modele sec. 8.2.1
    p. 245-249 (eq. 8.1-8.7), donnees eq. 8.94 p. 285, resultats sec. 8.5.1
    p. 286-287 (`biegler_grossmann_westerberg_1997`). Substitution directe
    (relaxation 1,0) depuis FR = 2 000 lb/h par constituant :

    * valeur propre asymptotique 0,9000 pour 0,903 publiee (Fig. 8.22) ;
    * Feff B 3 598,9 / E 9 644,3 / P 1 175,0 lb/h pour 3 595,5 / 9 634,9 /
      1 174,0 ; produit P 210,57 pour 210,5 (ecarts <= 0,1 %) ;
    * FR A et C a +4 % (6,64 et 0,961 pour 6,3808 et 0,9233).

    Ecart de l'OUVRAGE, documente, non corrige : la ligne G du tableau p. 287
    (236,19 lb/h) ne ferme pas le bilan global (2 157,76 lb/h entrees,
    1 866,9 sorties) ; le point fixe des eq. 8.2 donne G = 525,6 lb/h et ferme
    le bilan a 1e-8, et c'est cette erreur de G qui decale A et C via la
    normalisation des fractions. Passes a 1e-4 : 66 (residu normalise du
    solveur) contre 96 publiees (critere de l'ouvrage non precise).
    Test : test/Core/test_williams_otto_bgw_1997.py.
    """

    def __init__(self, registry: KernelRegistry):
        self.registry = registry

    def solve(self, request: SolveRequest) -> SolveResult:
        return self.solve_with_progress(request, None)

    def solve_with_progress(self, request: SolveRequest, progress=None) -> SolveResult:
        amorcage = _sources_with_guessed_flow(request.model)
        if amorcage:
            return SolveResult(
                generation=request.generation,
                status=SolveStatus.INVALID_MODEL,
                message=_guessed_flow_refusal(amorcage))
        try:
            compiled = _compile_request(request)
        except Exception as exc:
            return SolveResult(
                generation=request.generation,
                status=SolveStatus.INVALID_MODEL,
                message=str(exc),
            )

        components = request.model.component_map()
        incoming = {component.id: [] for component in request.model.components}
        outgoing = {component.id: [] for component in request.model.components}
        for connection in request.model.connections:
            incoming[connection.target.component_id].append(connection)
            outgoing[connection.source.component_id].append(connection)

        output_states = {}
        component_results = {}
        tear_overrides = {}
        progress_completed = set()
        options = dict(request.options)
        previous = dict(request.previous_state)
        previous_ports = previous.get("port_states", {})

        def state_key(component_id, port):
            return "%s.%s" % (component_id, port)

        def decode_state(value):
            if isinstance(value, HydraulicState):
                return value
            if isinstance(value, dict):
                value = dict(value)
                # composition publiee en dict (JSON) : refigee en tuple trie
                value["composition"] = HydraulicState.freeze_composition(
                    value.get("composition"))
                return HydraulicState(**value)
            return None

        # Estimations initiales EXPLICITES des coupures, cle "composant.port"
        # du port SOURCE de la coupure (2026-11-09).
        explicit_tears = dict(options.get("tear_initial_states") or {})
        # Coupures initialisees a froid par l'alimentation de la boucle :
        # consignees dans les diagnostics, jamais silencieuses.
        cold_starts = []

        for key, value in previous_ports.items():
            state = decode_state(value)
            if state is not None and "." in key:
                component_id, port = key.rsplit(".", 1)
                output_states[(component_id, port)] = state

        def report_component_progress(component_id):
            if component_id in progress_completed:
                return
            progress_completed.add(component_id)
            if progress is not None:
                progress({
                    "phase": "network_evaluation",
                    "completed": len(progress_completed),
                    "total": len(request.model.components),
                    "component_id": component_id,
                })

        def evaluate_component(component_id):
            component = components[component_id]
            kernel = self.registry.get(component.type)
            if (
                component.type != "boundary.source"
                and not getattr(kernel, "standalone", False)
                and not incoming[component_id]
                and not outgoing[component_id]
            ):
                component_results[component_id] = ComponentResult.create(
                    component_id=component_id,
                    valid=False,
                    message="Component is not connected",
                )
                report_component_progress(component_id)
                return
            inputs = {}
            for connection in incoming[component_id]:
                override_key = (
                    connection.target.component_id,
                    connection.target.port,
                )
                if override_key in tear_overrides:
                    inputs[connection.target.port] = tear_overrides[override_key]
                    continue
                source_key = (
                    connection.source.component_id,
                    connection.source.port,
                )
                if source_key not in output_states:
                    raise ValueError(
                        "Input %s.%s is unavailable from %s.%s"
                        % (
                            connection.target.component_id,
                            connection.target.port,
                            connection.source.component_id,
                            connection.source.port,
                        )
                    )
                inputs[connection.target.port] = output_states[source_key]

            try:
                evaluation = kernel.evaluate(component, inputs)
            except Exception as exc:
                raise ValueError(_sequential_diagnosis(component, inputs, exc)) from exc
            if not evaluation.valid:
                raise ValueError(evaluation.message or "Kernel evaluation failed")
            for port_name, state in evaluation.outputs:
                output_states[(component_id, port_name)] = state

            values = evaluation.value_dict()
            primary = evaluation.output_dict().get("output_0")
            if primary is not None:
                values.setdefault("mass_flow", primary.mass_flow)
                values.setdefault("pressure", primary.pressure)
                values.setdefault("enthalpy", primary.enthalpy)
            component_results[component_id] = ComponentResult.create(
                component_id=component_id,
                values=values,
                message=evaluation.message,
            )
            report_component_progress(component_id)

        def composition_gap(old, new):
            """Ecart max des fractions (sans dimension) ; 0 sans composition."""
            a, b = dict(old.composition), dict(new.composition)
            return max((abs(b.get(k, 0.0) - a.get(k, 0.0))
                        for k in set(a) | set(b)), default=0.0)

        def normalized_residual(old, new):
            terms = (
                abs(new.mass_flow - old.mass_flow)
                / max(abs(new.mass_flow), abs(old.mass_flow), 1e-6),
                abs(new.pressure - old.pressure)
                / max(abs(new.pressure), abs(old.pressure), 1e5),
                abs(new.enthalpy - old.enthalpy)
                / max(abs(new.enthalpy), abs(old.enthalpy), 1e5),
                # la composition est une variable de coupure (2026-11-09)
                composition_gap(old, new),
            )
            return max(terms)

        def relaxed_composition(old, new, factor):
            a, b = dict(old.composition), dict(new.composition)
            if not a or not b:
                return new.composition
            return HydraulicState.freeze_composition({
                k: a.get(k, 0.0) + factor * (b.get(k, 0.0) - a.get(k, 0.0))
                for k in set(a) | set(b)})

        def relaxed_state(old, new, factor):
            temperature = new.temperature
            if old.temperature is not None and new.temperature is not None:
                temperature = old.temperature + factor * (
                    new.temperature - old.temperature
                )
            return HydraulicState(
                fluid=new.fluid,
                mass_flow=old.mass_flow + factor * (
                    new.mass_flow - old.mass_flow
                ),
                pressure=old.pressure + factor * (new.pressure - old.pressure),
                enthalpy=old.enthalpy + factor * (
                    new.enthalpy - old.enthalpy
                ),
                temperature=temperature,
                # La composition etait PERDUE ici a chaque iteration (2026-11-09).
                composition=relaxed_composition(old, new, factor),
                composition_basis=new.composition_basis or old.composition_basis,
            )

        def external_feed(block):
            """Premier courant (ordre stable) qui ENTRE dans la boucle depuis
            l'exterieur, deja calcule : estimation de demarrage a froid."""
            members = set(block.component_ids)
            feeds = sorted(
                (c for c in request.model.connections
                 if c.target.component_id in members
                 and c.source.component_id not in members),
                key=lambda c: (c.source.component_id, c.source.port))
            for c in feeds:
                state = output_states.get((c.source.component_id, c.source.port))
                if state is not None:
                    return state_key(c.source.component_id, c.source.port), state
            return None, None

        solver_progress = progress

        def evaluate_recycle(block, token, execution_progress):
            max_iterations = max(1, int(options.get("max_iterations", 50)))
            tolerance = float(options.get("tolerance", 1e-7))
            relaxation = float(options.get("relaxation", 0.7))
            relaxation = min(1.0, max(1e-6, relaxation))

            for tear in block.tear_connections:
                source_key = (tear.source.component_id, tear.source.port)
                target_key = (tear.target.component_id, tear.target.port)
                key = state_key(tear.source.component_id, tear.source.port)
                initial = decode_state(explicit_tears.get(key))
                if initial is None:
                    initial = output_states.get(source_key)
                if initial is None:
                    initial = decode_state(previous_ports.get(key))
                if initial is None:
                    feed_key, initial = external_feed(block)
                    if initial is not None:
                        cold_starts.append(
                            "%s initialise par l'alimentation %s" % (key, feed_key))
                if initial is None:
                    raise ValueError(
                        "Recyclage : aucune estimation pour la coupure %s -- la "
                        "boucle n'a pas d'alimentation exterieure. Fournir "
                        "options['tear_initial_states'][%r] ou "
                        "previous_state['port_states'][%r]." % (key, key, key))
                tear_overrides[target_key] = initial

            residual = math.inf
            for iteration in range(1, max_iterations + 1):
                token.raise_if_cancelled()
                for component_id in block.component_ids:
                    token.raise_if_cancelled()
                    evaluate_component(component_id)

                residual = 0.0
                updates = {}
                for tear in block.tear_connections:
                    source_key = (tear.source.component_id, tear.source.port)
                    target_key = (tear.target.component_id, tear.target.port)
                    new = output_states[source_key]
                    old = tear_overrides[target_key]
                    residual = max(residual, normalized_residual(old, new))
                    updates[target_key] = relaxed_state(old, new, relaxation)
                tear_overrides.update(updates)
                if solver_progress is not None:
                    solver_progress({
                        "phase": "convergence",
                        "criterion": "normalized_recycle_residual",
                        "iteration": iteration,
                        "max_iterations": max_iterations,
                        "residual": residual,
                        "tolerance": tolerance,
                    })
                if residual <= tolerance:
                    return BlockExecutionResult(
                        component_ids=block.component_ids,
                        method=block.method,
                        converged=True,
                        iterations=iteration,
                        residual_norm=residual,
                    )
            return BlockExecutionResult(
                component_ids=block.component_ids,
                method=block.method,
                converged=False,
                iterations=max_iterations,
                residual_norm=residual,
                message="Recycle did not converge",
            )

        report = PlanExecutor().execute(
            compiled.calculation_plan,
            evaluate_component=evaluate_component,
            evaluate_recycle=evaluate_recycle,
        )
        status_by_execution = {
            ExecutionStatus.CONVERGED: SolveStatus.CONVERGED,
            ExecutionStatus.NOT_CONVERGED: SolveStatus.NOT_CONVERGED,
            ExecutionStatus.CANCELLED: SolveStatus.CANCELLED,
            ExecutionStatus.FAILED: SolveStatus.FAILED,
        }
        source_flow = sum(
            result.value_dict().get("mass_flow", 0.0)
            for component_id, result in component_results.items()
            if components[component_id].type == "boundary.source"
        )
        sink_flow = sum(
            result.value_dict().get("mass_flow", 0.0)
            for component_id, result in component_results.items()
            if components[component_id].type == "boundary.sink"
        )
        junction_residual = max(
            (
                abs(result.value_dict().get("mass_balance_residual", 0.0))
                for result in component_results.values()
            ),
            default=0.0,
        )
        negative_pressures = sum(
            state.pressure < 0.0 for state in output_states.values()
        )
        passive_pressure_rises = sum(
            result.value_dict().get("delta_p", 0.0) < -1e-6
            for component_id, result in component_results.items()
            if components[component_id].type
            not in ("boundary.source", "hydraulic.pump")
        )
        boundary_pressure_residual = max(
            (
                abs(
                    result.value_dict().get(
                        "boundary_pressure_residual", 0.0
                    )
                )
                for result in component_results.values()
            ),
            default=0.0,
        )
        mass_tolerance = float(options.get("mass_tolerance", 1e-8))
        pressure_tolerance = float(options.get("pressure_tolerance", 1.0))
        diagnostics = {
            "source_mass_flow": source_flow,
            "sink_mass_flow": sink_flow,
            "global_mass_balance_residual": source_flow - sink_flow,
            "junction_mass_balance_residual_max": junction_residual,
            "negative_pressure_count": negative_pressures,
            # Static pressure may legitimately recover across an expansion;
            # this is an observation, not automatically an invalidity.
            "passive_static_pressure_rise_count": passive_pressure_rises,
            "boundary_pressure_residual_max": boundary_pressure_residual,
            "recycle_cold_start": tuple(cold_starts),
            "physically_consistent": (
                abs(source_flow - sink_flow) <= mass_tolerance
                and junction_residual <= mass_tolerance
                and negative_pressures == 0
                and boundary_pressure_residual <= pressure_tolerance
            ),
        }
        physically_consistent = diagnostics["physically_consistent"]
        result_message = report.message
        if report.status is ExecutionStatus.CONVERGED and not physically_consistent:
            result_message = (
                "Numerical calculation completed, but physical constraints "
                "are inconsistent (maximum boundary-pressure residual "
                "%.6g Pa)" % boundary_pressure_residual
            )
        return SolveResult(
            generation=request.generation,
            status=status_by_execution[report.status],
            component_results=tuple(
                component_results[component_id]
                for component_id in compiled.execution_order
                if component_id in component_results
            ),
            iterations=report.iterations,
            residual_norm=report.residual_norm,
            message=result_message,
            state=(
                ("component_count", len(compiled.execution_order)),
                ("stage_count", len(compiled.calculation_plan.stages)),
                ("failed_component", report.failed_component),
                (
                    "port_states",
                    {
                        state_key(component_id, port): {
                            "fluid": state.fluid,
                            "mass_flow": state.mass_flow,
                            "pressure": state.pressure,
                            "enthalpy": state.enthalpy,
                            "temperature": state.temperature,
                            "composition": dict(state.composition),
                            "composition_basis": state.composition_basis,
                        }
                        for (component_id, port), state in output_states.items()
                    },
                ),
                ("diagnostics", diagnostics),
            ),
        )


def _without_unlinked_signal_nodes(request: SolveRequest) -> SolveRequest:
    """Écarte les nœuds de SIGNAL sans liaison de fluide (afficheurs 920 / 921, générateurs…).

    Même règle que `adapters.nodal_network.build_network` (validation des exemples du
    24/09/2026) : leurs liaisons de commande sont déjà écartées par l'adaptateur, un type
    non traduit (`legacy.opcode.*`) sans aucune liaison de fluide n'appartient pas au réseau.
    Un type non traduit RELIÉ au fluide reste dans le modèle, et reste donc refusé.
    Constat du 25/12/2026 : l'afficheur multi-signaux posé dans « Pompe - deux branches en
    pression » faisait échouer ce solveur (« No admissible two-branch hydraulic state »).
    """
    model = request.model
    linked = set()
    for connection in model.connections:
        linked.add(connection.source.component_id)
        linked.add(connection.target.component_id)
    kept = tuple(c for c in model.components
                 if not (c.type.startswith("legacy.opcode.") and c.id not in linked))
    if len(kept) == len(model.components):
        return request
    return replace(request, model=replace(model, components=kept))


class HydraulicSteadyStateSolver(Solver):
    """Solve the scalar operating flow between two pressure boundaries.

    The existing object kernels remain the source of all pressure-loss
    calculations.  This outer solver only adjusts the source mass flow when
    the source is configured as a pressure boundary.  Flow-imposed models keep
    their exact historical behaviour and are merely diagnosed.

    This first global mode deliberately targets one-source/one-sink acyclic
    networks.  Meshed multi-source networks require a vector Newton solver and
    are rejected explicitly rather than being given a misleading result.
    """

    def __init__(self, registry: KernelRegistry):
        self._sequential = KernelSequentialSolver(registry)

    @staticmethod
    def _is_flow_imposed(component) -> bool:
        parameters = component.parameter_dict()
        value = str(
            parameters.get(
                "choice_boundary", parameters.get("boundary", "")
            )
        ).lower()
        return ("débit" in value or "debit" in value) and "impos" in value

    @staticmethod
    def _source_initial_mass_flow(component) -> float:
        """Convert the saved source flow into a solver initial estimate."""
        parameters = component.parameter_dict()
        try:
            value = max(1e-9, lire_nombre(parameters.get("f", 0.0), 0.0, "f"))
        except (TypeError, ValueError):
            return 1e-9
        unit = str(parameters.get("choice_flow_unit", "kg/s")).lower()
        if "kg/h" in unit:
            return value / 3600.0
        if "m³/h" in unit or "m3/h" in unit:
            return value * 1000.0 / 3600.0
        if "m³/s" in unit or "m3/s" in unit:
            return value * 1000.0
        return value

    @staticmethod
    def _with_mass_flow(model, source_id, mass_flow):
        components = []
        for component in model.components:
            if component.id != source_id:
                components.append(component)
                continue
            parameters = component.parameter_dict()
            parameters["f"] = float(mass_flow)
            parameters["choice_flow_unit"] = "kg/s"
            components.append(replace(
                component,
                parameters=tuple(sorted(
                    (str(key), value) for key, value in parameters.items())),
                metadata=_without_guess_marker(component)))
        return replace(model, components=tuple(components))

    @staticmethod
    def _with_two_branch_flows(
        model, source_id, tee_id, straight_flow, side_flow
    ):
        """Inject a nodal trial point without making either branch imposed.

        The sequential kernels need concrete flows for one evaluation.  The
        outer nonlinear solver owns those trial values and adjusts both branch
        flows until the two terminal pressure equations are satisfied.
        """
        total_flow = float(straight_flow) + float(side_flow)
        components = []
        for component in model.components:
            parameters = component.parameter_dict()
            if component.id == source_id:
                parameters["f"] = total_flow
                parameters["choice_flow_unit"] = "kg/s"
            elif component.id == tee_id:
                parameters["fs"] = float(side_flow)
            else:
                components.append(component)
                continue
            components.append(replace(
                component,
                metadata=_without_guess_marker(component),
                parameters=tuple(sorted(
                    (str(key), value) for key, value in parameters.items()
            ))))
        return replace(model, components=tuple(components))

    @staticmethod
    def _with_source_pressure(model, source_id, pressure_bar):
        components = []
        for component in model.components:
            if component.id != source_id:
                components.append(component)
                continue
            parameters = component.parameter_dict()
            parameters["p"] = float(pressure_bar)
            components.append(replace(component, parameters=tuple(sorted(
                (str(key), value) for key, value in parameters.items()
            ))))
        return replace(model, components=tuple(components))

    @staticmethod
    def _pressure_residual(result):
        diagnostics = dict(result.state).get("diagnostics", {})
        return float(diagnostics.get("boundary_pressure_residual_max", math.inf))

    @staticmethod
    def _signed_sink_residual(result, sink_id):
        item = result.results_by_component().get(sink_id)
        if item is None:
            return math.inf
        return float(item.value_dict().get("boundary_pressure_residual", math.inf))

    def _solve_flow_imposed_pressure(
        self, request, source, sink, progress=None
    ) -> SolveResult:
        """Anchor a fixed-flow network on its downstream pressure boundary."""
        options = dict(request.options)
        tolerance = float(options.get("pressure_tolerance", 1.0))
        max_iterations = max(
            1, int(options.get("pressure_anchor_iterations", 20))
        )
        pressure_bar = float(source.parameter_dict().get("p", 1.01325))
        best = None
        residual = math.inf
        for iteration in range(1, max_iterations + 1):
            model = self._with_source_pressure(
                request.model, source.id, pressure_bar
            )
            def inner_progress(event):
                if progress is not None:
                    payload = dict(event)
                    payload.update({
                        "outer_phase": "pressure_anchoring",
                        "iteration": iteration,
                        "max_iterations": max_iterations,
                    })
                    progress(payload)

            best = self._sequential.solve_with_progress(SolveRequest.create(
                model,
                generation=request.generation,
                options=options,
                previous_state=dict(request.previous_state),
            ), inner_progress)
            residual = self._signed_sink_residual(best, sink.id)
            if progress is not None:
                progress({
                    "phase": "convergence",
                    "criterion": "boundary_pressure_residual_pa",
                    "iteration": iteration,
                    "max_iterations": max_iterations,
                    "residual": abs(residual),
                    "signed_residual": residual,
                    "tolerance": tolerance,
                })
            if not math.isfinite(residual):
                return replace(
                    best,
                    status=SolveStatus.FAILED,
                    iterations=iteration,
                    message="Flow-driven pressure anchoring produced no finite residual",
                )
            if abs(residual) <= tolerance:
                return replace(
                    best,
                    iterations=iteration,
                    residual_norm=abs(residual),
                    message="Flow-driven source pressure converged",
                )
            # A pressure-boundary residual is almost affine in the source
            # pressure. Re-evaluation accounts for the smaller density change.
            pressure_bar = max(0.001, pressure_bar - residual / 1e5)
        return replace(
            best,
            status=SolveStatus.NOT_CONVERGED,
            iterations=max_iterations,
            residual_norm=abs(residual),
            message="Flow-driven source pressure did not converge",
        )

    def solve(self, request: SolveRequest) -> SolveResult:
        return self.solve_with_progress(request, None)

    def solve_with_progress(self, request: SolveRequest, progress=None) -> SolveResult:
        request = _without_unlinked_signal_nodes(request)
        sources = [
            component for component in request.model.components
            if component.type == "boundary.source"
        ]
        sinks = [
            component for component in request.model.components
            if component.type == "boundary.sink"
        ]
        if sources and all(self._is_flow_imposed(item) for item in sources):
            if len(sources) == 1 and len(sinks) == 1:
                return self._solve_flow_imposed_pressure(
                    request, sources[0], sinks[0], progress
                )
            return self._sequential.solve_with_progress(request, progress)
        diverging_tees = [
            component for component in request.model.components
            if component.type == "hydraulic.diverging_tee"
        ]
        pumps = [
            component for component in request.model.components
            if component.type == "hydraulic.pump"
        ]
        straight_pipes = [
            component for component in request.model.components
            if component.type == "hydraulic.straight_pipe"
        ]
        if (
            len(sources) == 1
            and len(sinks) == 2
            and len(diverging_tees) == 1
            and len(pumps) == 1
            and len(straight_pipes) == 2
        ):
            return self._solve_one_pump_two_pressure_branches(
                request, sources[0], diverging_tees[0], sinks, progress
            )
        if len(sources) != 1 or len(sinks) != 1:
            return SolveResult(
                generation=request.generation,
                status=SolveStatus.INVALID_MODEL,
                message=(
                    "Pressure-driven hydraulic mode currently requires "
                    "exactly one source and one sink"
                ),
            )
        source = sources[0]
        sink = sinks[0]

        options = dict(request.options)
        tolerance = float(options.get("pressure_tolerance", 1.0))
        max_iterations = max(1, int(options.get("max_iterations", 60)))
        # Legacy Darcy kernels are undefined at exactly Re=0.
        low = max(1e-9, float(options.get("min_mass_flow", 1e-9)))
        maximum = max(
            low + 1e-9, float(options.get("max_mass_flow", 100.0))
        )

        evaluation_index = [0]

        def evaluate(flow):
            evaluation_index[0] += 1
            current_iteration = evaluation_index[0]

            def inner_progress(event):
                if progress is not None:
                    payload = dict(event)
                    payload.update({
                        "outer_phase": "flow_search",
                        "iteration": current_iteration,
                        "max_iterations": max_iterations + 12,
                    })
                    progress(payload)

            model = self._with_mass_flow(request.model, source.id, flow)
            return self._sequential.solve_with_progress(SolveRequest.create(
                model,
                generation=request.generation,
                options=options,
                previous_state=dict(request.previous_state),
            ), inner_progress)

        def report_pressure_residual(residual):
            if progress is not None and math.isfinite(residual):
                progress({
                    "phase": "convergence",
                    "criterion": "boundary_pressure_residual_pa",
                    "iteration": evaluation_index[0],
                    "max_iterations": max_iterations + 12,
                    "residual": abs(residual),
                    "signed_residual": residual,
                    "tolerance": tolerance,
                })

        low_result = evaluate(low)
        low_residual = self._signed_sink_residual(low_result, sink.id)
        report_pressure_residual(low_residual)
        initial_guess = min(
            maximum,
            max(
                low + 1e-6,
                float(options.get(
                    "initial_mass_flow",
                    self._source_initial_mass_flow(source),
                )),
            ),
        )
        high = min(maximum, max(low + 1e-6, maximum / 1024.0))
        # Branched networks can have a strictly positive minimum admissible
        # flow (for example a tee with an imposed side flow). Move the lower
        # bound upward until the graph produces a finite sink pressure.
        while not math.isfinite(low_residual) and high <= maximum:
            low = high
            low_result = evaluate(low)
            low_residual = self._signed_sink_residual(low_result, sink.id)
            report_pressure_residual(low_residual)
            if math.isfinite(low_residual):
                high = min(
                    maximum,
                    max(initial_guess, low * 2.0, low + 1e-6),
                )
                break
            if high >= maximum:
                return SolveResult(
                    generation=request.generation,
                    status=SolveStatus.FAILED,
                    message="No admissible hydraulic flow produces a finite pressure",
                )
            high = min(maximum, max(high * 2.0, high + 1e-6))
        if math.isfinite(low_residual):
            high = min(
                maximum,
                max(high, initial_guess, low * 2.0, low + 1e-6),
            )
        high_result = None
        high_residual = math.inf
        bracket_evaluations = 1
        while high <= maximum:
            candidate = evaluate(high)
            bracket_evaluations += 1
            candidate_residual = self._signed_sink_residual(candidate, sink.id)
            report_pressure_residual(candidate_residual)
            if math.isfinite(candidate_residual):
                high_result = candidate
                high_residual = candidate_residual
                if low_residual * high_residual <= 0.0:
                    break
            elif math.isfinite(low_residual) and low_residual > 0.0:
                # Above the operating point, excessive losses may make an
                # intermediate pressure non-positive before the sink kernel is
                # reached. This infeasible candidate is a valid upper bound:
                # the available pump head is already insufficient.
                high_result = candidate
                high_residual = -math.inf
                break
            if high >= maximum:
                break
            high = min(maximum, max(high * 2.0, high + 1e-6))
        if high_result is None:
            return SolveResult(
                generation=request.generation,
                status=SolveStatus.FAILED,
                message="No finite hydraulic pressure residual found",
            )
        if low_residual * high_residual > 0.0:
            best = (
                low_result
                if abs(low_residual) <= abs(high_residual)
                else high_result
            )
            return replace(
                best,
                status=SolveStatus.NOT_CONVERGED,
                iterations=bracket_evaluations,
                message=(
                    "Unable to bracket the pressure-driven operating flow "
                    "between %.6g and %.6g kg/s" % (low, maximum)
                ),
            )

        best = low_result
        residual = low_residual
        for iteration in range(1, max_iterations + 1):
            flow = 0.5 * (low + high)
            best = evaluate(flow)
            residual = self._signed_sink_residual(best, sink.id)
            report_pressure_residual(residual)
            if not math.isfinite(residual):
                high = flow
                high_residual = -math.inf
                continue
            if abs(residual) <= tolerance:
                return replace(
                    best,
                    iterations=iteration + bracket_evaluations,
                    residual_norm=abs(residual),
                    message="Pressure-driven hydraulic operating point converged",
                )
            if low_residual * residual <= 0.0:
                high = flow
                high_residual = residual
            else:
                low = flow
                low_residual = residual
        return replace(
            best,
            status=SolveStatus.NOT_CONVERGED,
            iterations=max_iterations + bracket_evaluations,
            residual_norm=abs(residual),
            message="Pressure-driven hydraulic operating point did not converge",
        )

    def _solve_one_pump_two_pressure_branches(
        self, request, source, tee, sinks, progress=None
    ) -> SolveResult:
        """Solve both branch flows from the pump and network curves.

        Unknowns are the straight and side branch mass flows.  For every trial
        point the pump sees their sum; the residual vector contains the two
        downstream pressure-boundary errors.
        """
        try:
            import numpy as np
            from scipy.optimize import least_squares
        except ImportError as exc:
            return SolveResult(
                generation=request.generation,
                status=SolveStatus.FAILED,
                message="Two-branch hydraulic solving requires scipy: %s" % exc,
            )

        options = dict(request.options)
        tolerance = float(options.get("pressure_tolerance", 1.0))
        maximum = max(
            1e-6, float(options.get("max_mass_flow", 100.0))
        )
        total_initial = min(
            maximum,
            max(
                2e-6,
                float(options.get(
                    "initial_mass_flow",
                    self._source_initial_mass_flow(source),
                )),
            ),
        )
        try:
            side_initial = float(tee.parameter_dict().get("fs", 0.5))
        except (TypeError, ValueError):
            side_initial = total_initial / 2.0
        side_initial = min(
            total_initial - 1e-6,
            max(1e-6, side_initial),
        )
        x0 = np.asarray(
            [total_initial - side_initial, side_initial], dtype=float
        )
        evaluation_count = [0]
        best_result = [None]

        def evaluate(branch_flows):
            straight_flow = float(branch_flows[0])
            side_flow = float(branch_flows[1])
            trial_model = self._with_two_branch_flows(
                request.model,
                source.id,
                tee.id,
                straight_flow,
                side_flow,
            )
            evaluation_count[0] += 1

            def inner_progress(event):
                if progress is not None:
                    payload = dict(event)
                    payload.update({
                        "outer_phase": "nodal_flow_search",
                        "iteration": evaluation_count[0],
                    })
                    progress(payload)

            result = self._sequential.solve_with_progress(
                SolveRequest.create(
                    trial_model,
                    generation=request.generation,
                    options=options,
                    previous_state=dict(request.previous_state),
                ),
                inner_progress,
            )
            residuals = [
                self._signed_sink_residual(result, sink.id)
                for sink in sinks
            ]
            if all(math.isfinite(value) for value in residuals):
                best_result[0] = result
            else:
                # Keep the optimizer away from physically invalid trial points.
                residuals = [
                    value if math.isfinite(value) else 1e9
                    for value in residuals
                ]
            maximum_residual = max(abs(value) for value in residuals)
            if progress is not None:
                progress({
                    "phase": "convergence",
                    "criterion": "nodal_boundary_pressure_residual_pa",
                    "iteration": evaluation_count[0],
                    "residual": maximum_residual,
                    "tolerance": tolerance,
                    "branch_flows": [straight_flow, side_flow],
                    "total_mass_flow": straight_flow + side_flow,
                })
            # Scaling to bar gives the optimizer well-conditioned residuals.
            return np.asarray(residuals, dtype=float) / 1e5

        # Point de depart ADMISSIBLE : un debit initial trop fort donne une
        # pression negative dans une branche ; tous les residus valent alors la
        # penalite 1e9, l'optimiseur ne voit aucune pente et abandonne. On
        # reduit le debit (meme repartition) jusqu'a un etat calculable.
        for _ in range(30):
            if best_result[0] is not None:
                break
            evaluate(x0)
            if best_result[0] is None:
                x0 = np.maximum(x0 * 0.5, 1e-9)
        fit = least_squares(
            evaluate,
            x0=x0,
            bounds=(
                np.asarray([1e-9, 1e-9]),
                np.asarray([maximum, maximum]),
            ),
            xtol=1e-11,
            ftol=1e-11,
            gtol=1e-11,
            max_nfev=max(20, int(options.get("max_iterations", 60))),
        )
        final_residuals = evaluate(fit.x) * 1e5
        result = best_result[0]
        if result is None:
            return SolveResult(
                generation=request.generation,
                status=SolveStatus.FAILED,
                iterations=evaluation_count[0],
                message="No admissible two-branch hydraulic state was found",
            )
        residual_norm = float(np.max(np.abs(final_residuals)))
        converged = bool(fit.success and residual_norm <= tolerance)
        return replace(
            result,
            status=(
                SolveStatus.CONVERGED
                if converged
                else SolveStatus.NOT_CONVERGED
            ),
            iterations=evaluation_count[0],
            residual_norm=residual_norm,
            message=(
                "Pump/network operating point and two branch flows converged"
                if converged
                else "Two-branch pump/network operating point did not converge"
            ),
        )
