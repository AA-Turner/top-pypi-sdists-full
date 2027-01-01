"""Frontend-free component-kernel contracts."""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Any, Dict, Mapping, Optional, Tuple

from ..domain import ComponentSpec, KeyValues, freeze_mapping, thaw_mapping


@dataclass(frozen=True)
class HydraulicState:
    fluid: Any
    mass_flow: float
    pressure: float
    enthalpy: float
    temperature: Optional[float] = None
    #: Composition du courant, figee en TUPLE trie pour rester hachable et
    #: picklable : cet etat traverse un processus isole (`ProcessBackend`) et
    #: sert de cle de comparaison. Un dict y serait mutable et non hachable.
    composition: Tuple[Tuple[str, float], ...] = ()
    #: 'mole' ou 'mass'. Explicite, jamais devinee : un melange gazeux se donne
    #: en mol%, un liquide en wt% (Seader, *Separation Process Principles*,
    #: 3e ed., Wiley 2011, section 1.7.2, p.24).
    composition_basis: Optional[str] = None

    @property
    def composition_dict(self):
        """Composition sous forme de dictionnaire (vide s'il n'y en a pas)."""
        return dict(self.composition)

    @staticmethod
    def freeze_composition(composition):
        """Dictionnaire -> tuple trie. Rend () pour une composition absente."""
        if not composition:
            return ()
        return tuple(sorted((str(k), float(v)) for k, v in dict(composition).items()))

    def to_legacy_payload(self):
        """Return the historical [fluid, kg/s, bar, kJ/kg] representation."""
        return [
            self.fluid,
            self.mass_flow,
            self.pressure / 1e5,
            self.enthalpy / 1e3,
        ]


@dataclass(frozen=True)
class KernelEvaluation:
    outputs: Tuple[Tuple[str, HydraulicState], ...] = ()
    values: KeyValues = ()
    valid: bool = True
    message: str = ""

    @classmethod
    def create(
        cls,
        outputs: Optional[Mapping[str, HydraulicState]] = None,
        values: Optional[Mapping[str, Any]] = None,
        valid: bool = True,
        message: str = "",
    ) -> "KernelEvaluation":
        return cls(
            outputs=tuple(sorted((outputs or {}).items())),
            values=freeze_mapping(values),
            valid=bool(valid),
            message=str(message),
        )

    def output_dict(self) -> Dict[str, HydraulicState]:
        return dict(self.outputs)

    def value_dict(self) -> Dict[str, Any]:
        return thaw_mapping(self.values)


class ComponentKernel(ABC):
    component_type = ""
    #: Un composant AUTONOME se calcule sans etre relie (effet de systeme
    #: ventilateur : il degrade la courbe du ventilateur, il n'est pas une
    #: resistance de reseau). Le solveur sequentiel ne le declare donc pas
    #: << non connecte >>.
    standalone = False

    @abstractmethod
    def evaluate(
        self,
        component: ComponentSpec,
        inputs: Mapping[str, HydraulicState],
    ) -> KernelEvaluation:
        raise NotImplementedError


class KernelRegistry:
    def __init__(self) -> None:
        self._kernels: Dict[str, ComponentKernel] = {}

    def register(self, kernel: ComponentKernel) -> None:
        component_type = str(kernel.component_type)
        if not component_type:
            raise ValueError("Kernel component_type cannot be empty")
        if component_type in self._kernels:
            raise ValueError("Kernel already registered for %r" % component_type)
        self._kernels[component_type] = kernel

    def get(self, component_type: str) -> ComponentKernel:
        try:
            return self._kernels[component_type]
        except KeyError:
            raise KeyError("No kernel registered for %r" % component_type)

    def supports(self, component_type: str) -> bool:
        return component_type in self._kernels

    @property
    def component_types(self) -> Tuple[str, ...]:
        return tuple(sorted(self._kernels))
